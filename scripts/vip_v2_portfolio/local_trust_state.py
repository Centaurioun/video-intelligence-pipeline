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

Snapshot age checks use an injected trusted-time evidence verifier. A UTC
anchor is advanced only by nonnegative monotonic elapsed time when origin and
current boot identities match. Monotonic values are meaningful only within
that boot. A restart requires newly validated time evidence; this module does
not provide a production trusted-time source.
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
from typing import BinaryIO

from vip_v2_portfolio import owner_grant_trust as trust


CAPABILITY_STATUS = "LOCAL_CONSISTENCY_ONLY"
ROLLBACK_STATUS = "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
STATE_SCHEMA = "VIP_V2_LOCAL_TRUST_STATE_V1"
TRANSACTION_SCHEMA = "VIP_V2_LOCAL_TRUST_TRANSACTION_V1"
_TX_FILENAME = re.compile(r"(?P<sequence>[0-9]{20})-(?P<digest>[0-9a-f]{64})\.json\Z")


class LocalTrustStateError(ValueError):
    """Local trust records are invalid, ambiguous, or not durably writable."""


class SimulatedCrash(RuntimeError):
    """Test-only injected crash point; production code never raises it itself."""


TrustedTimeEvidence = trust.TrustedTimeEvidence
TimeEvidenceVerifier = trust.TrustedTimeEvidenceVerifier
resolve_trusted_utc = trust.resolve_trusted_utc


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
        time_evidence_verifier: TimeEvidenceVerifier | None,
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
        self.time_evidence_verifier = time_evidence_verifier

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

    def _read_checkpoint(self) -> tuple[int, str] | None:
        if not self.checkpoint_path.exists() and not self.checkpoint_path.is_symlink():
            return None
        if self.checkpoint_path.is_symlink() or not self.checkpoint_path.is_file():
            raise LocalTrustStateError("checkpoint must be a regular file")
        checkpoint = _decode_record(self.checkpoint_path.read_bytes(), label="checkpoint")
        required = {"schema", "head_sequence", "head_transaction_digest", "capability_status", "rollback_status"}
        if (
            set(checkpoint) != required
            or checkpoint.get("schema") != STATE_SCHEMA
            or checkpoint.get("capability_status") != CAPABILITY_STATUS
            or checkpoint.get("rollback_status") != ROLLBACK_STATUS
            or type(checkpoint.get("head_sequence")) is not int
            or not isinstance(checkpoint.get("head_transaction_digest"), str)
        ):
            raise LocalTrustStateError("checkpoint schema or capability status is invalid")
        return checkpoint["head_sequence"], checkpoint["head_transaction_digest"]

    def _checkpoint_bytes(self, transaction: _Transaction) -> bytes:
        return _canonical({
            "schema": STATE_SCHEMA,
            "head_sequence": transaction.sequence,
            "head_transaction_digest": transaction.transaction_digest,
            "capability_status": CAPABILITY_STATUS,
            "rollback_status": ROLLBACK_STATUS,
        })

    def _recover_lockedless(self, *, now: datetime | None) -> _Transaction | None:
        records = self._transactions(now=None, check_freshness=False)
        head = records[-1] if records else None
        checkpoint = self._read_checkpoint()
        pending_exists = self.pending_path.exists() or self.pending_path.is_symlink()
        checkpoint_pending = self.checkpoint_pending_path.exists() or self.checkpoint_pending_path.is_symlink()
        if checkpoint_pending:
            if self.checkpoint_pending_path.is_symlink() or not self.checkpoint_pending_path.is_file():
                raise LocalTrustStateError("checkpoint staging record is invalid")
            pending_checkpoint = _decode_record(self.checkpoint_pending_path.read_bytes(), label="checkpoint staging")
            if head is None or pending_checkpoint != json.loads(self._checkpoint_bytes(head)):
                raise LocalTrustStateError("checkpoint staging does not identify the unique transaction head")
            if pending_exists:
                raise LocalTrustStateError("checkpoint and transaction staging coexist ambiguously")
            self._fsync_file(self.checkpoint_pending_path)
        if pending_exists:
            if self.pending_path.is_symlink() or not self.pending_path.is_file():
                raise LocalTrustStateError("pending transaction must be a regular file")
            pending = self._record(self.pending_path.read_bytes(), now=None, check_freshness=False)
            if checkpoint is not None and head is not None and checkpoint != (head.sequence, head.transaction_digest):
                raise LocalTrustStateError("pending transaction coexists with an uncheckpointed durable successor")
            if head is None:
                if pending.kind != "GENESIS" or pending.predecessor_sequence is not None:
                    raise LocalTrustStateError("only a unique genesis may recover an empty store")
            elif (
                pending.kind != "UPDATE"
                or pending.sequence != head.sequence + 1
                or pending.predecessor_sequence != head.sequence
                or pending.predecessor_digest != head.transaction_digest
            ):
                raise LocalTrustStateError("pending transaction is not the unique successor")
            final = self.transactions_dir / f"{pending.sequence:020d}-{pending.transaction_digest}.json"
            if final.exists() or (head is not None and pending.sequence != head.sequence + 1):
                raise LocalTrustStateError("pending transaction conflicts with retained history")
            self._fsync_file(self.pending_path)
            os.replace(self.pending_path, final)
            self._fsync_directory(self.transactions_dir)
            records = self._transactions(now=None, check_freshness=False)
            head = records[-1]
        if head is None:
            if checkpoint is not None or checkpoint_pending:
                raise LocalTrustStateError("checkpoint has no complete transaction history")
            return None
        if checkpoint is not None:
            checkpoint_sequence, checkpoint_digest = checkpoint
            checkpoint_matches_history = any(
                tx.sequence == checkpoint_sequence and tx.transaction_digest == checkpoint_digest
                for tx in records
            )
            if not checkpoint_matches_history:
                raise LocalTrustStateError("checkpoint does not identify retained transaction history")
            checkpoint_tx = next(
                tx for tx in records if tx.sequence == checkpoint_sequence and tx.transaction_digest == checkpoint_digest
            )
            successors = [tx for tx in records if tx.sequence > checkpoint_sequence]
            if len(successors) > 1:
                raise LocalTrustStateError("more than one durable successor requires recovery")
            if successors and (
                successors[0].sequence != checkpoint_tx.sequence + 1
                or successors[0].predecessor_digest != checkpoint_tx.transaction_digest
            ):
                raise LocalTrustStateError("durable successor does not bind checkpoint predecessor")
            if checkpoint_tx != head and not successors:
                raise LocalTrustStateError("checkpoint is inconsistent with transaction head")
            if checkpoint_tx == head and not checkpoint_pending:
                self._fsync_file(self.checkpoint_path)
                self._fsync_file(self.transactions_dir / f"{head.sequence:020d}-{head.transaction_digest}.json")
                self._fsync_directory(self.transactions_dir)
                self._fsync_directory(self.state_dir)
                return head
        elif records[0].kind != "GENESIS":
            raise LocalTrustStateError("checkpoint is absent from non-genesis history")
        # A unique durable transaction beyond the checkpoint, or a genesis
        # without a checkpoint, is the only recoverable forward transition.
        if checkpoint_pending:
            self._fsync_file(self.checkpoint_pending_path)
            self._fsync_file(self.transactions_dir / f"{head.sequence:020d}-{head.transaction_digest}.json")
            self._fsync_directory(self.transactions_dir)
            os.replace(self.checkpoint_pending_path, self.checkpoint_path)
            self._fsync_directory(self.state_dir)
        else:
            self._fsync_file(self.transactions_dir / f"{head.sequence:020d}-{head.transaction_digest}.json")
            self._fsync_directory(self.transactions_dir)
            self._replace_checkpoint(head)
        return head

    def _replace_checkpoint(self, transaction: _Transaction) -> None:
        data = self._checkpoint_bytes(transaction)
        if self.checkpoint_pending_path.exists():
            raise LocalTrustStateError("unexpected checkpoint staging file")
        self._write_new_synced(self.checkpoint_pending_path, data)
        os.replace(self.checkpoint_pending_path, self.checkpoint_path)
        self._fsync_directory(self.state_dir)

    def _state(self, tx: _Transaction, records: list[_Transaction]) -> trust.AuthenticatedTrustState:
        return trust.AuthenticatedTrustState(
            high_water_sequence=tx.sequence,
            high_water_digest=tx.snapshot_digest,
            known_revoked_grant_ids=frozenset().union(*(row.revoked_grants for row in records)),
            known_revoked_attempt_ids=frozenset().union(*(row.revoked_attempts for row in records)),
            capability_status=CAPABILITY_STATUS,
            rollback_status=ROLLBACK_STATUS,
        )

    def commit_snapshot(
        self,
        snapshot: bytes,
        signature: bytes,
        *,
        time_evidence: TrustedTimeEvidence | None,
        crash_at: str | None = None,
    ) -> trust.AuthenticatedTrustState:
        now = resolve_trusted_utc(time_evidence, verifier=self.time_evidence_verifier)
        with self._locked(create=True):
            current = self._recover_lockedless(now=now)
            sequence, _, _, _ = self._validate_snapshot(
                snapshot, signature, now=now, check_freshness=True
            )
            predecessor = None
            if current is not None:
                predecessor = current
                if sequence != current.sequence + 1:
                    raise LocalTrustStateError("snapshot sequence is stale, replayed, or noncontiguous")
            raw = self._make_transaction(snapshot, signature, predecessor=predecessor)
            tx = self._record(raw, now=now, check_freshness=True)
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
            checkpoint_raw = self._checkpoint_bytes(tx)
            if self.checkpoint_pending_path.exists():
                raise LocalTrustStateError("unexpected checkpoint staging file")
            self._write_new_synced(self.checkpoint_pending_path, checkpoint_raw)
            os.replace(self.checkpoint_pending_path, self.checkpoint_path)
            if crash_at == "after_checkpoint_replace":
                raise SimulatedCrash(crash_at)
            self._fsync_directory(self.state_dir)
            if crash_at == "after_checkpoint_sync":
                raise SimulatedCrash(crash_at)
            records = self._transactions(now=None, check_freshness=False)
            return self._state(tx, records)

    def recover(self, *, time_evidence: TrustedTimeEvidence | None) -> trust.AuthenticatedTrustState | None:
        now = resolve_trusted_utc(time_evidence, verifier=self.time_evidence_verifier)
        with self._locked(create=False):
            if not self.state_dir.exists():
                return None
            head = self._recover_lockedless(now=now)
            if head is None:
                return None
            sequence, _, _, _ = self._validate_snapshot(
                head.snapshot, head.signature, now=now, check_freshness=True
            )
            if sequence != head.sequence:
                raise LocalTrustStateError("recovered snapshot sequence mismatch")
            return self._state(head, self._transactions(now=None, check_freshness=False))

    def _evidence_and_state_locked(self, *, now: datetime) -> tuple[trust.TrustStateEvidence, trust.AuthenticatedTrustState] | None:
        head = self._recover_lockedless(now=now)
        if head is None:
            return None
        self._validate_snapshot(head.snapshot, head.signature, now=now, check_freshness=True)
        records = self._transactions(now=None, check_freshness=False)
        resolved = self._state(head, records)
        evidence = trust.TrustStateEvidence(
            revocation_snapshot=head.snapshot,
            revocation_signature=head.signature,
            high_water_sequence=head.sequence,
            high_water_digest=head.snapshot_digest,
            known_revoked_grant_ids=resolved.known_revoked_grant_ids,
            known_revoked_attempt_ids=resolved.known_revoked_attempt_ids,
            proof=self.checkpoint_path.read_bytes(),
            capability_status=CAPABILITY_STATUS,
            rollback_status=ROLLBACK_STATUS,
        )
        return evidence, resolved

    def to_evidence(self, *, time_evidence: TrustedTimeEvidence | None) -> trust.TrustStateEvidence:
        now = resolve_trusted_utc(time_evidence, verifier=self.time_evidence_verifier)
        with self._locked(create=False):
            if not self.state_dir.exists():
                raise LocalTrustStateError("local trust state is not initialized")
            result = self._evidence_and_state_locked(now=now)
            if result is None:
                raise LocalTrustStateError("local trust state is not initialized")
            return result[0]

    def trust_state_verifier(
        self,
        *,
        time_evidence: TrustedTimeEvidence | None,
    ) -> Callable[[trust.TrustStateEvidence], trust.AuthenticatedTrustState]:
        """Create the caller callback consumed by ``verify_owner_grant``."""
        def verify(evidence: trust.TrustStateEvidence) -> trust.AuthenticatedTrustState:
            now = resolve_trusted_utc(time_evidence, verifier=self.time_evidence_verifier)
            with self._locked(create=False):
                if not self.state_dir.exists():
                    raise trust.OwnerGrantVerificationError("local trust state is absent")
                result = self._evidence_and_state_locked(now=now)
                if result is None or evidence != result[0]:
                    raise trust.OwnerGrantVerificationError("local trust evidence differs from retained state")
                return result[1]
        return verify

    def verify_local_state(self, *, time_evidence: TrustedTimeEvidence | None) -> trust.AuthenticatedTrustState:
        resolved = self.recover(time_evidence=time_evidence)
        if resolved is None:
            raise LocalTrustStateError("local trust state is not initialized")
        return resolved

    @staticmethod
    def assert_not_revoked(
        evidence: trust.TrustStateEvidence,
        *,
        grant_id: str,
        attempt_id: str,
    ) -> None:
        if grant_id in evidence.known_revoked_grant_ids or attempt_id in evidence.known_revoked_attempt_ids:
            raise trust.OwnerGrantVerificationError("owner grant or attempt is revoked")
