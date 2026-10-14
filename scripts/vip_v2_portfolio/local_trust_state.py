"""Profile A local consistency store for signed VIP V2 revocation snapshots.

This provider detects local corruption, forks, and replay while retained newer
records remain present. Its capability is LOCAL_CONSISTENCY_ONLY;
WHOLE_STATE_ROLLBACK_NOT_CERTIFIED. It is not a hardware monotonic root.

Each transaction is a canonical JSON record, named by its snapshot sequence
and transaction digest. A transaction digest is SHA-256 over canonical JSON
with the ``transaction_digest`` member omitted. The first record is GENESIS:
it may start at any positive signed snapshot sequence and has no predecessor;
it makes no claim about a prior high-water value. Later UPDATE records advance
the snapshot sequence by exactly one and identify the prior transaction digest.
All records are retained; Profile A v1 has no pruning operation.

Writers hold an exclusive flock. They write and fsync ``.pending``, rename it
to its immutable transaction filename and fsync the transactions directory,
then write/fsync a checkpoint temporary file, atomically replace
``checkpoint.json``, and fsync the state directory. Recovery can finish only a
single fully verified successor. Ambiguous evidence fails closed. File and
directory fsync requests are checked, but this does not certify power-loss
atomicity for every APFS/storage configuration or protect against restoration
of the entire local state to an older consistent point.

The checkpoint stores a prior Profile A ``ClockObservation`` beside the trust
head. It uses the OS UTC wall clock as an explicit assumption and checks
same-boot monotonic consistency; it does not authenticate UTC or protect the
state from whole-state rollback. A boot boundary is recorded as assumed.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
from vip_v2_portfolio.profile_a_time import (
    LOCAL_OS_CLOCK_ASSUMED,
    ClockObservation,
    ProfileATimeError,
    ResolvedLocalTime,
    resolve_local_time,
)

from vip_v2_portfolio import owner_grant_trust as trust


CAPABILITY_STATUS = "LOCAL_CONSISTENCY_ONLY"
ROLLBACK_STATUS = "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
STATE_SCHEMA = "VIP_V2_LOCAL_TRUST_STATE_V2"
TRANSACTION_SCHEMA = "VIP_V2_LOCAL_TRUST_TRANSACTION_V1"
_TX_FILENAME = re.compile(r"(?P<sequence>[0-9]{20})-(?P<digest>[0-9a-f]{64})\.json\Z")


class LocalTrustStateError(ValueError):
    """Local trust records are invalid, ambiguous, or not durably writable."""


class SimulatedCrash(RuntimeError):
    """Test-only injected crash point; production code never raises it itself."""


def _canonical(value: object) -> bytes:
    try:
        return trust.canonical_json(value)  # type: ignore[arg-type]
    except Exception as exc:
        raise LocalTrustStateError("record cannot be canonically serialized") from exc


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _verify_snapshot_signature(
    snapshot: bytes,
    signature: bytes,
    *,
    anchors: trust.TrustAnchors,
    ssh_keygen: str,
) -> None:
    trust._verify_ssh_signature(
        snapshot,
        signature,
        namespace=trust.REVOCATION_SIGNATURE_NAMESPACE,
        principal=anchors.revocation_issuer,
        allowed_signers=anchors.revocation_allowed_signers,
        ssh_keygen=ssh_keygen,
    )


def _decode_record(raw: bytes, *, label: str) -> dict[str, object]:
    try:
        decoded = json.loads(raw.decode("utf-8"), object_pairs_hook=trust._reject_duplicate_pairs)
    except Exception as exc:
        raise LocalTrustStateError(f"{label} is not valid canonical JSON") from exc
    if not isinstance(decoded, dict) or _canonical(decoded) != raw:
        raise LocalTrustStateError(f"{label} is not a canonical JSON object")
    return decoded


@dataclass(frozen=True, slots=True)
class _Transaction:
    kind: str
    sequence: int
    snapshot: bytes
    signature: bytes
    snapshot_digest: str
    predecessor_sequence: int | None
    predecessor_digest: str | None
    transaction_digest: str
    revoked_grants: frozenset[str]
    revoked_attempts: frozenset[str]


class LocalTrustStateStore:
    """Single-process and cross-process locked Profile A local state store."""

    def __init__(
        self,
        state_dir: str | Path,
        *,
        anchors: trust.TrustAnchors,
        ssh_keygen: str = "/usr/bin/ssh-keygen",
    ) -> None:
        self.state_dir = Path(state_dir)
        if not self.state_dir.is_absolute():
            raise LocalTrustStateError("state directory path must be absolute")
        self.transactions_dir = self.state_dir / "transactions"
        self.checkpoint_path = self.state_dir / "checkpoint.json"
        self.pending_path = self.state_dir / ".pending"
        self.checkpoint_pending_path = self.state_dir / ".checkpoint.pending"
        self.lock_path = self.state_dir / ".lock"
        self.anchors = anchors
        self.ssh_keygen = ssh_keygen

    def _mkdir_state(self) -> None:
        if self.state_dir.is_symlink():
            raise LocalTrustStateError("state path cannot be a symbolic link")
        if self.state_dir.exists() and (self.state_dir.is_symlink() or not self.state_dir.is_dir()):
            raise LocalTrustStateError("state path must be a real directory")
        if not self.state_dir.exists():
            if not self.state_dir.parent.is_dir():
                raise LocalTrustStateError("state directory parent must already exist")
            self.state_dir.mkdir(mode=0o700)
            self._fsync_directory(self.state_dir.parent)
        if self.transactions_dir.exists() and (
            self.transactions_dir.is_symlink() or not self.transactions_dir.is_dir()
        ):
            raise LocalTrustStateError("transactions path must be a real directory")
        if not self.transactions_dir.exists():
            self.transactions_dir.mkdir(mode=0o700)
            self._fsync_directory(self.state_dir)
        self._check_private_directory(self.state_dir)
        self._check_private_directory(self.transactions_dir)

    @staticmethod
    def _check_private_directory(path: Path) -> None:
        mode = path.stat().st_mode
        if mode & 0o077:
            raise LocalTrustStateError(f"state directory permissions are too broad: {path.name}")

    def _fsync_directory(self, directory: Path) -> None:
        descriptor = -1
        try:
            descriptor = os.open(directory, os.O_RDONLY)
            os.fsync(descriptor)
        except OSError as exc:
            raise LocalTrustStateError(f"directory sync unavailable for {directory.name}") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def _write_new_synced(self, path: Path, data: bytes) -> None:
        descriptor = -1
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = -1
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError as exc:
            raise LocalTrustStateError(f"unexpected existing staging file: {path.name}") from exc
        except OSError as exc:
            raise LocalTrustStateError(f"file sync/write failed for {path.name}") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def _fsync_file(self, path: Path) -> None:
        descriptor = -1
        try:
            descriptor = os.open(path, os.O_RDONLY)
            os.fsync(descriptor)
        except OSError as exc:
            raise LocalTrustStateError(f"file sync unavailable for {path.name}") from exc
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    @contextmanager
    def _locked(self, *, create: bool):
        if create:
            self._mkdir_state()
        elif self.state_dir.is_symlink():
            raise LocalTrustStateError("state path cannot be a symbolic link")
        elif not self.state_dir.exists():
            yield None
            return
        elif self.state_dir.is_symlink() or not self.state_dir.is_dir():
            raise LocalTrustStateError("state path must be a real directory")
        if self.transactions_dir.is_symlink():
            raise LocalTrustStateError("transactions path cannot be a symbolic link")
        if not self.transactions_dir.exists():
            if create:
                self.transactions_dir.mkdir(mode=0o700)
                self._fsync_directory(self.state_dir)
            else:
                raise LocalTrustStateError("transactions directory is missing")
        self._check_private_directory(self.state_dir)
        self._check_private_directory(self.transactions_dir)
        if self.lock_path.is_symlink():
            raise LocalTrustStateError("lock path cannot be a symbolic link")
        if self.lock_path.exists() and not self.lock_path.is_file():
            raise LocalTrustStateError("lock path must be a regular file")
        if self.lock_path.exists() and self.lock_path.stat().st_mode & 0o077:
            raise LocalTrustStateError("lock file permissions are too broad")
        descriptor = os.open(
            self.lock_path,
            os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "r+b", closefd=True) as stream:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            try:
                yield stream
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    def _validate_snapshot(
        self,
        snapshot: bytes,
        signature: bytes,
        *,
        now: datetime | None,
        check_freshness: bool,
    ) -> tuple[int, str, frozenset[str], frozenset[str]]:
        raw = trust._parse_canonical_object(snapshot, label="revocation snapshot")
        sequence = raw.get("sequence")
        if type(sequence) is not int or sequence <= 0:
            raise trust.OwnerGrantVerificationError("revocation snapshot sequence is invalid")
        digest = _sha256(snapshot)
        if check_freshness:
            if now is None:
                raise trust.OwnerGrantVerificationError("validated trusted time is required")
            sequence, _, grants, attempts = trust._validate_snapshot(raw, now=now)
        else:
            generated = trust._parse_utc_seconds(raw.get("generated_at"), field="generated_at")
            sequence, _, grants, attempts = trust._validate_snapshot(raw, now=generated)
        try:
            _verify_snapshot_signature(snapshot, signature, anchors=self.anchors, ssh_keygen=self.ssh_keygen)
        except trust.OwnerGrantVerificationError as exc:
            raise LocalTrustStateError("revocation snapshot signature verification failed") from exc
        return sequence, digest, grants, attempts

    def _record(self, raw: bytes, *, now: datetime | None, check_freshness: bool) -> _Transaction:
        record = _decode_record(raw, label="transaction")
        kind = record.get("kind")
        sequence = record.get("sequence")
        common = {
            "schema", "kind", "sequence", "snapshot_b64", "signature_b64", "snapshot_digest",
            "transaction_digest",
        }
        required = common if kind == "GENESIS" else common | {"predecessor"}
        if set(record) != required or record.get("schema") != TRANSACTION_SCHEMA:
            raise LocalTrustStateError("transaction schema or fields are invalid")
        if kind not in {"GENESIS", "UPDATE"} or type(sequence) is not int or sequence <= 0:
            raise LocalTrustStateError("transaction kind or sequence is invalid")
        try:
            snapshot = base64.b64decode(record["snapshot_b64"], validate=True)
            signature = base64.b64decode(record["signature_b64"], validate=True)
        except (ValueError, TypeError) as exc:
            raise LocalTrustStateError("transaction snapshot/signature encoding is invalid") from exc
        if (
            base64.b64encode(snapshot).decode("ascii") != record["snapshot_b64"]
            or base64.b64encode(signature).decode("ascii") != record["signature_b64"]
        ):
            raise LocalTrustStateError("transaction snapshot/signature encoding is noncanonical")
        digest = record.get("transaction_digest")
        without_digest = {key: value for key, value in record.items() if key != "transaction_digest"}
        if not isinstance(digest, str) or _sha256(_canonical(without_digest)) != digest:
            raise LocalTrustStateError("transaction digest mismatch")
        snapshot_sequence, snapshot_digest, grants, attempts = self._validate_snapshot(
            snapshot, signature, now=now, check_freshness=check_freshness
        )
        if snapshot_sequence != sequence or record.get("snapshot_digest") != snapshot_digest:
            raise LocalTrustStateError("transaction snapshot identity mismatch")
        predecessor = record.get("predecessor")
        if kind == "GENESIS":
            predecessor_sequence = predecessor_digest = None
        else:
            if not isinstance(predecessor, dict) or set(predecessor) != {"sequence", "transaction_digest"}:
                raise LocalTrustStateError("update predecessor identity is invalid")
            predecessor_sequence = predecessor["sequence"]
            predecessor_digest = predecessor["transaction_digest"]
            if type(predecessor_sequence) is not int or predecessor_sequence <= 0:
                raise LocalTrustStateError("update predecessor sequence is invalid")
            if not isinstance(predecessor_digest, str) or re.fullmatch(r"[0-9a-f]{64}", predecessor_digest) is None:
                raise LocalTrustStateError("update predecessor digest is invalid")
        return _Transaction(
            kind, sequence, snapshot, signature, snapshot_digest,
            predecessor_sequence, predecessor_digest, digest, grants, attempts,
        )

    def _make_transaction(self, snapshot: bytes, signature: bytes, *, predecessor: _Transaction | None) -> bytes:
        sequence, snapshot_digest, _, _ = self._validate_snapshot(
            snapshot,
            signature,
            now=None,
            check_freshness=False,
        )
        if predecessor is None:
            kind = "GENESIS"
            predecessor_raw = None
        else:
            kind = "UPDATE"
            if sequence != predecessor.sequence + 1:
                raise LocalTrustStateError("snapshot sequence must advance exactly one step")
            predecessor_raw = {
                "sequence": predecessor.sequence,
                "transaction_digest": predecessor.transaction_digest,
            }
        record: dict[str, object] = {
            "schema": TRANSACTION_SCHEMA,
            "kind": kind,
            "sequence": sequence,
            "snapshot_b64": base64.b64encode(snapshot).decode("ascii"),
            "signature_b64": base64.b64encode(signature).decode("ascii"),
            "snapshot_digest": snapshot_digest,
        }
        if predecessor_raw is not None:
            record["predecessor"] = predecessor_raw
        record["transaction_digest"] = _sha256(_canonical(record))
        return _canonical(record)

    def _transactions(self, *, now: datetime | None, check_freshness: bool) -> list[_Transaction]:
        entries: list[tuple[int, str, Path]] = []
        for child in self.transactions_dir.iterdir():
            match = _TX_FILENAME.fullmatch(child.name)
            if match is None or child.is_symlink() or not child.is_file():
                raise LocalTrustStateError("unexpected transaction directory entry")
            entries.append((int(match.group("sequence")), match.group("digest"), child))
        entries.sort(key=lambda item: item[0])
        records: list[_Transaction] = []
        prior: _Transaction | None = None
        for sequence, named_digest, path in entries:
            tx = self._record(path.read_bytes(), now=now, check_freshness=check_freshness)
            if tx.sequence != sequence or tx.transaction_digest != named_digest:
                raise LocalTrustStateError("transaction filename does not bind its content")
            if prior is None:
                if tx.kind != "GENESIS":
                    raise LocalTrustStateError("transaction history has no genesis")
            elif (
                tx.kind != "UPDATE"
                or tx.sequence != prior.sequence + 1
                or tx.predecessor_sequence != prior.sequence
                or tx.predecessor_digest != prior.transaction_digest
            ):
                raise LocalTrustStateError("transaction history contains a gap, replay, or fork")
            prior = tx
            records.append(tx)
        return records

    def _read_checkpoint(self) -> dict[str, object] | None:
        if not self.checkpoint_path.exists() and not self.checkpoint_path.is_symlink():
            return None
        if self.checkpoint_path.is_symlink() or not self.checkpoint_path.is_file():
            raise LocalTrustStateError("checkpoint must be a regular file")
        return self._decode_checkpoint(self.checkpoint_path.read_bytes(), label="checkpoint")

    @staticmethod
    def _clock_record(observation: ClockObservation, resolved: ResolvedLocalTime) -> dict[str, object]:
        return {
            "wall_utc": observation.wall_utc.isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "monotonic_ns": observation.monotonic_ns,
            "boot_id": observation.boot_id,
            "assurance": resolved.assurance,
            "continuity": resolved.continuity,
        }

    def _decode_checkpoint(self, raw: bytes, *, label: str) -> dict[str, object]:
        value = _decode_record(raw, label=label)
        required = {
            "schema", "head_sequence", "head_transaction_digest", "capability_status",
            "rollback_status", "clock_observation",
        }
        if (
            set(value) != required
            or value.get("schema") != STATE_SCHEMA
            or value.get("capability_status") != CAPABILITY_STATUS
            or value.get("rollback_status") != ROLLBACK_STATUS
            or type(value.get("head_sequence")) is not int
            or value["head_sequence"] <= 0
            or not isinstance(value.get("head_transaction_digest"), str)
            or re.fullmatch(r"[0-9a-f]{64}", value["head_transaction_digest"]) is None
        ):
            raise LocalTrustStateError(f"{label} schema or capability status is invalid")
        clock = value.get("clock_observation")
        if not isinstance(clock, dict) or set(clock) != {"wall_utc", "monotonic_ns", "boot_id", "assurance", "continuity"}:
            raise LocalTrustStateError(f"{label} clock observation is invalid")
        try:
            if not isinstance(clock["wall_utc"], str):
                raise ValueError("clock timestamp must be text")
            wall = datetime.fromisoformat(str(clock["wall_utc"]).replace("Z", "+00:00"))
            observation = ClockObservation(wall, clock["monotonic_ns"], clock["boot_id"])
            from vip_v2_portfolio.profile_a_time import _validate_observation
            _validate_observation(observation)
            if clock["wall_utc"] != wall.isoformat(timespec="microseconds").replace("+00:00", "Z"):
                raise ValueError("clock timestamp is not canonical")
        except Exception as exc:
            raise LocalTrustStateError(f"{label} clock observation is malformed") from exc
        if clock.get("assurance") != LOCAL_OS_CLOCK_ASSUMED or clock.get("continuity") not in {
            "INITIAL_BASELINE", "SAME_BOOT", "BOOT_BOUNDARY_ASSUMED"
        }:
            raise LocalTrustStateError(f"{label} clock classification is invalid")
        return value

    @staticmethod
    def _checkpoint_observation(checkpoint: dict[str, object]) -> ClockObservation:
        clock = checkpoint["clock_observation"]
        return ClockObservation(
            datetime.fromisoformat(clock["wall_utc"].replace("Z", "+00:00")),
            clock["monotonic_ns"],
            clock["boot_id"],
        )

    def _checkpoint_bytes(self, transaction: _Transaction, observation: ClockObservation, resolved: ResolvedLocalTime) -> bytes:
        return _canonical({
            "schema": STATE_SCHEMA,
            "head_sequence": transaction.sequence,
            "head_transaction_digest": transaction.transaction_digest,
            "capability_status": CAPABILITY_STATUS,
            "rollback_status": ROLLBACK_STATUS,
            "clock_observation": self._clock_record(observation, resolved),
        })

    def _replace_checkpoint(self, transaction: _Transaction, observation: ClockObservation, resolved: ResolvedLocalTime) -> None:
        data = self._checkpoint_bytes(transaction, observation, resolved)
        checkpoint_staging_exists = self.checkpoint_pending_path.exists() or self.checkpoint_pending_path.is_symlink()
        transaction_staging_exists = self.pending_path.exists() or self.pending_path.is_symlink()
        if checkpoint_staging_exists and transaction_staging_exists:
            raise LocalTrustStateError("checkpoint and transaction staging coexist ambiguously")
        if checkpoint_staging_exists:
            raise LocalTrustStateError("unexpected checkpoint staging file")
        self._write_new_synced(self.checkpoint_pending_path, data)
        os.replace(self.checkpoint_pending_path, self.checkpoint_path)
        self._fsync_directory(self.state_dir)

    def _state(self, tx: _Transaction, records: list[_Transaction], resolved: ResolvedLocalTime) -> trust.AuthenticatedTrustState:
        return trust.AuthenticatedTrustState(
            high_water_sequence=tx.sequence,
            high_water_digest=tx.snapshot_digest,
            known_revoked_grant_ids=frozenset().union(*(row.revoked_grants for row in records)),
            known_revoked_attempt_ids=frozenset().union(*(row.revoked_attempts for row in records)),
            capability_status=CAPABILITY_STATUS,
            rollback_status=ROLLBACK_STATUS,
            resolved_local_time=resolved,
        )

    def _records_and_head(self) -> tuple[list[_Transaction], _Transaction | None]:
        records = self._transactions(now=None, check_freshness=False)
        return records, records[-1] if records else None

    def _advance_locked(self, observation: ClockObservation, *, bootstrap_authorizer: Callable[[bytes, bytes, ClockObservation], object] | None = None, require_fresh_active: bool = True, persist_observation: bool = True) -> tuple[_Transaction | None, list[_Transaction], ResolvedLocalTime | None]:
        records, head = self._records_and_head()
        checkpoint = self._read_checkpoint()
        previous = self._checkpoint_observation(checkpoint) if checkpoint is not None else None
        try:
            resolved = resolve_local_time(observation, previous)
        except ProfileATimeError as exc:
            raise LocalTrustStateError("Profile A local clock continuity refused") from exc
        bootstrap_authorized = False
        checkpoint_staging_exists = self.checkpoint_pending_path.exists() or self.checkpoint_pending_path.is_symlink()
        transaction_staging_exists = self.pending_path.exists() or self.pending_path.is_symlink()
        if checkpoint_staging_exists and transaction_staging_exists:
            raise LocalTrustStateError("checkpoint and transaction staging coexist ambiguously")

        if checkpoint_staging_exists:
            if self.checkpoint_pending_path.is_symlink() or not self.checkpoint_pending_path.is_file():
                raise LocalTrustStateError("checkpoint staging record is invalid")
            candidate = self._decode_checkpoint(self.checkpoint_pending_path.read_bytes(), label="checkpoint staging")
            if head is None or (candidate["head_sequence"], candidate["head_transaction_digest"]) != (head.sequence, head.transaction_digest):
                raise LocalTrustStateError("checkpoint staging does not identify the unique transaction head")
            if checkpoint is None and head.kind == "GENESIS":
                if bootstrap_authorizer is None or bootstrap_authorizer(head.snapshot, head.signature, observation) is not True:
                    raise LocalTrustStateError("staged genesis checkpoint requires explicit bootstrap authorization")
            candidate_observation = self._checkpoint_observation(candidate)
            try:
                candidate_time = resolve_local_time(candidate_observation, previous)
                resolved = resolve_local_time(observation, candidate_observation)
            except ProfileATimeError as exc:
                raise LocalTrustStateError("staged checkpoint clock transition is invalid") from exc
            if candidate["clock_observation"]["assurance"] != candidate_time.assurance or candidate["clock_observation"]["continuity"] != candidate_time.continuity:
                raise LocalTrustStateError("staged checkpoint clock classification does not match transition")
            self._validate_snapshot(head.snapshot, head.signature, now=resolved.now_utc, check_freshness=True)
            self._fsync_file(self.checkpoint_pending_path)
            os.replace(self.checkpoint_pending_path, self.checkpoint_path)
            self._fsync_directory(self.state_dir)
            checkpoint = self._read_checkpoint()
            previous = self._checkpoint_observation(checkpoint)
            resolved = resolve_local_time(observation, previous)

        if transaction_staging_exists:
            if self.pending_path.is_symlink() or not self.pending_path.is_file():
                raise LocalTrustStateError("pending transaction must be a regular file")
            pending = self._record(self.pending_path.read_bytes(), now=None, check_freshness=False)
            if head is None:
                if pending.kind != "GENESIS":
                    raise LocalTrustStateError("only a genesis transaction can initialize empty state")
                self._validate_snapshot(pending.snapshot, pending.signature, now=resolved.now_utc, check_freshness=True)
                if bootstrap_authorizer is None or bootstrap_authorizer(pending.snapshot, pending.signature, observation) is not True:
                    raise LocalTrustStateError("interrupted genesis lacks explicit bootstrap authorization")
                bootstrap_authorized = True
            elif (
                pending.kind != "UPDATE"
                or pending.sequence != head.sequence + 1
                or pending.predecessor_sequence != head.sequence
                or pending.predecessor_digest != head.transaction_digest
            ):
                raise LocalTrustStateError("pending transaction is not the unique successor")
            self._validate_snapshot(pending.snapshot, pending.signature, now=resolved.now_utc, check_freshness=True)
            target = self.transactions_dir / f"{pending.sequence:020d}-{pending.transaction_digest}.json"
            if target.exists():
                raise LocalTrustStateError("pending transaction conflicts with retained history")
            os.replace(self.pending_path, target)
            self._fsync_directory(self.transactions_dir)
            records, head = self._records_and_head()

        if head is None:
            if checkpoint is not None:
                raise LocalTrustStateError("checkpoint has no complete transaction history")
            return None, records, resolved
        checkpoint_head: _Transaction | None = None
        if checkpoint is None:
            if head.kind != "GENESIS" or len(records) != 1:
                raise LocalTrustStateError("missing checkpoint cannot identify a unique genesis")
            self._validate_snapshot(head.snapshot, head.signature, now=resolved.now_utc, check_freshness=True)
            if not bootstrap_authorized and (bootstrap_authorizer is None or bootstrap_authorizer(head.snapshot, head.signature, observation) is not True):
                raise LocalTrustStateError("genesis requires explicit bootstrap authorization")
        else:
            matches = [row for row in records if row.sequence == checkpoint["head_sequence"] and row.transaction_digest == checkpoint["head_transaction_digest"]]
            if len(matches) != 1:
                raise LocalTrustStateError("checkpoint does not identify retained history")
            old_head = matches[0]
            checkpoint_head = old_head
            successors = [row for row in records if row.sequence > old_head.sequence]
            if len(successors) > 1 or (successors and (successors[0].sequence != old_head.sequence + 1 or successors[0].predecessor_digest != old_head.transaction_digest)):
                raise LocalTrustStateError("checkpoint has ambiguous or forked successor history")
            if head != old_head and len(successors) != 1:
                raise LocalTrustStateError("checkpoint does not match history head")
        if require_fresh_active or head != checkpoint_head:
            self._validate_snapshot(head.snapshot, head.signature, now=resolved.now_utc, check_freshness=True)
        needs_recovery = checkpoint_head != head or checkpoint is None
        if needs_recovery or persist_observation:
            self._fsync_file(self.transactions_dir / f"{head.sequence:020d}-{head.transaction_digest}.json")
            self._fsync_directory(self.transactions_dir)
            self._replace_checkpoint(head, observation, resolved)
        return head, records, resolved

    def initialize_snapshot(self, snapshot: bytes, signature: bytes, *, current_observation: ClockObservation, bootstrap_authorizer: Callable[[bytes, bytes, ClockObservation], object], crash_at: str | None = None) -> trust.AuthenticatedTrustState:
        return self.commit_snapshot(snapshot, signature, current_observation=current_observation, bootstrap_authorizer=bootstrap_authorizer, crash_at=crash_at)

    def commit_snapshot(self, snapshot: bytes, signature: bytes, *, current_observation: ClockObservation, bootstrap_authorizer: Callable[[bytes, bytes, ClockObservation], object] | None = None, crash_at: str | None = None) -> trust.AuthenticatedTrustState:
        with self._locked(create=True):
            current, records, resolved = self._advance_locked(current_observation, bootstrap_authorizer=bootstrap_authorizer, require_fresh_active=False, persist_observation=False)
            self._validate_snapshot(snapshot, signature, now=resolved.now_utc, check_freshness=True)
            if current is None and (bootstrap_authorizer is None or bootstrap_authorizer(snapshot, signature, current_observation) is not True):
                raise LocalTrustStateError("genesis requires explicit bootstrap authorization")
            sequence = trust._parse_canonical_object(snapshot, label="revocation snapshot")["sequence"]
            if current is not None and sequence != current.sequence + 1:
                raise LocalTrustStateError("snapshot sequence is stale, replayed, or noncontiguous")
            raw = self._make_transaction(snapshot, signature, predecessor=current)
            tx = self._record(raw, now=None, check_freshness=False)
            self._write_new_synced(self.pending_path, raw)
            if crash_at == "after_pending_sync":
                raise SimulatedCrash(crash_at)
            destination = self.transactions_dir / f"{tx.sequence:020d}-{tx.transaction_digest}.json"
            if destination.exists():
                raise LocalTrustStateError("transaction sequence already exists")
            os.replace(self.pending_path, destination)
            self._fsync_directory(self.transactions_dir)
            if crash_at == "after_transaction_sync":
                raise SimulatedCrash(crash_at)
            self._replace_checkpoint(tx, current_observation, resolved)
            if crash_at == "after_checkpoint_sync":
                raise SimulatedCrash(crash_at)
            records, _ = self._records_and_head()
            return self._state(tx, records, resolved)

    def recover(self, *, current_observation: ClockObservation, bootstrap_authorizer: Callable[[bytes, bytes, ClockObservation], object] | None = None) -> trust.AuthenticatedTrustState | None:
        with self._locked(create=False):
            if not self.state_dir.exists():
                return None
            head, records, resolved = self._advance_locked(current_observation, bootstrap_authorizer=bootstrap_authorizer)
            if head is None or resolved is None:
                return None
            return self._state(head, records, resolved)

    def to_evidence(self) -> trust.TrustStateEvidence:
        with self._locked(create=False):
            if not self.state_dir.exists():
                raise LocalTrustStateError("local trust state is not initialized")
            checkpoint = self._read_checkpoint()
            records, head = self._records_and_head()
            if checkpoint is None or head is None or checkpoint["head_sequence"] != head.sequence or checkpoint["head_transaction_digest"] != head.transaction_digest:
                raise LocalTrustStateError("local checkpoint and transaction head differ")
            state = self._state(head, records, ResolvedLocalTime(self._checkpoint_observation(checkpoint).wall_utc, LOCAL_OS_CLOCK_ASSUMED, checkpoint["clock_observation"]["continuity"], checkpoint["clock_observation"]["continuity"] == "BOOT_BOUNDARY_ASSUMED"))
            return trust.TrustStateEvidence(
                revocation_snapshot=head.snapshot,
                revocation_signature=head.signature,
                high_water_sequence=head.sequence,
                high_water_digest=head.snapshot_digest,
                known_revoked_grant_ids=state.known_revoked_grant_ids,
                known_revoked_attempt_ids=state.known_revoked_attempt_ids,
                proof=self.checkpoint_path.read_bytes(),
                capability_status=CAPABILITY_STATUS,
                rollback_status=ROLLBACK_STATUS,
                clock_observation=self._checkpoint_observation(checkpoint),
            )

    def trust_state_verifier(self) -> Callable[[trust.TrustStateEvidence, ClockObservation], trust.AuthenticatedTrustState]:
        def verify(evidence: trust.TrustStateEvidence, observation: ClockObservation) -> trust.AuthenticatedTrustState:
            with self._locked(create=False):
                if not self.state_dir.exists():
                    raise trust.OwnerGrantVerificationError("local trust state is absent")
                before = self._read_checkpoint()
                if before is None or evidence.proof != self.checkpoint_path.read_bytes() or evidence.clock_observation != self._checkpoint_observation(before):
                    raise trust.OwnerGrantVerificationError("local trust checkpoint changed since evidence was read")
                try:
                    resolved = resolve_local_time(observation, self._checkpoint_observation(before))
                except ProfileATimeError as exc:
                    raise trust.OwnerGrantVerificationError("Profile A clock continuity refused") from exc
                records, head = self._records_and_head()
                if head is None or head.sequence != evidence.high_water_sequence or head.snapshot_digest != evidence.high_water_digest or head.snapshot != evidence.revocation_snapshot or head.signature != evidence.revocation_signature:
                    raise trust.OwnerGrantVerificationError("local trust evidence differs from retained head")
                if (before["head_sequence"], before["head_transaction_digest"]) != (head.sequence, head.transaction_digest):
                    raise trust.OwnerGrantVerificationError("local trust checkpoint head differs from retained history head")
                self._validate_snapshot(head.snapshot, head.signature, now=resolved.now_utc, check_freshness=True)
                verified = self._state(head, records, resolved)
                if evidence.known_revoked_grant_ids != verified.known_revoked_grant_ids or evidence.known_revoked_attempt_ids != verified.known_revoked_attempt_ids:
                    raise trust.OwnerGrantVerificationError("revocation evidence differs from retained history")
                self._replace_checkpoint(head, observation, resolved)
                return verified
        return verify

    def verify_local_state(self, *, current_observation: ClockObservation, bootstrap_authorizer: Callable[[bytes, bytes, ClockObservation], object] | None = None) -> trust.AuthenticatedTrustState:
        resolved = self.recover(current_observation=current_observation, bootstrap_authorizer=bootstrap_authorizer)
        if resolved is None:
            raise LocalTrustStateError("local trust state is not initialized")
        return resolved

    @staticmethod
    def assert_not_revoked(evidence: trust.TrustStateEvidence, *, grant_id: str, attempt_id: str) -> None:
        if grant_id in evidence.known_revoked_grant_ids or attempt_id in evidence.known_revoked_attempt_ids:
            raise trust.OwnerGrantVerificationError("owner grant or attempt is revoked")
