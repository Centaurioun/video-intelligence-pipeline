"""Create-once persistence and release-pinned C03 trust registry loading.

This module implements mechanisms only.  The production registry artifact is
reserved for a separately reviewed release and is deliberately not bundled.
"""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
from typing import Any, Callable, Mapping

from . import enumeration_contracts as contracts


REGISTRY_PATH = Path("schemas/c03/enumeration_trust_registry.v1.json")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)
_MAX_GENERATION = (1 << 63) - 1
_AUTHENTICATION_SEAL = object()
_AUTHORITY_THREAD_LOCKS: dict[str, threading.RLock] = {}
_AUTHORITY_THREAD_LOCKS_GUARD = threading.Lock()
_TYPED_IDENTITY_FIELDS = {
    "attempt": "attempt_id",
    "decision": "decision_id",
    "receipt": "receipt_id",
    "revocation": "revocation_id",
}


def _typed_identity_field(kind: str) -> str:
    try:
        return _TYPED_IDENTITY_FIELDS[kind]
    except KeyError as exc:
        raise ValueError("unknown typed record kind") from exc


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


class RegistryDriftError(ValueError):
    """The loaded registry does not match its immutable release pin."""

    code = "REGISTRY_DRIFT"

    def __init__(self, message: str = "REGISTRY_DRIFT") -> None:
        super().__init__(message)


class DurableRecordUnresolvedError(ValueError):
    code = "DURABLE_RECORD_UNRESOLVED"

    def __init__(self, message: str = "DURABLE_RECORD_UNRESOLVED") -> None:
        super().__init__(message)


@dataclass(frozen=True)
class TrustRegistryReleasePin:
    expected_registry_generation: int
    expected_registry_digest: str

    def __post_init__(self) -> None:
        if (isinstance(self.expected_registry_generation, bool)
                or not isinstance(self.expected_registry_generation, int)
                or not 1 <= self.expected_registry_generation <= _MAX_GENERATION):
            raise ValueError("expected_registry_generation must be a positive signed-63-bit integer")
        if not isinstance(self.expected_registry_digest, str) or _DIGEST.fullmatch(self.expected_registry_digest) is None:
            raise ValueError("expected_registry_digest must be a lowercase SHA-256 digest")


@dataclass(frozen=True, init=False)
class TrustRegistry:
    registry_generation: int
    registry_digest: str
    producers: tuple[contracts.ProducerRegistryEntry, ...]
    issuers: tuple[contracts.IssuerRegistryEntry, ...]
    synthetic: bool
    production_loaded: bool

    def __init__(self, registry_generation: int, registry_digest: str,
                 producers: tuple[contracts.ProducerRegistryEntry, ...],
                 issuers: tuple[contracts.IssuerRegistryEntry, ...], synthetic: bool,
                 production_loaded: bool = False, *, _seal: object) -> None:
        if _seal is not _AUTHENTICATION_SEAL:
            raise TypeError("TrustRegistry values must come from the registry loader")
        object.__setattr__(self, "registry_generation", registry_generation)
        object.__setattr__(self, "registry_digest", registry_digest)
        object.__setattr__(self, "producers", producers)
        object.__setattr__(self, "issuers", issuers)
        object.__setattr__(self, "synthetic", synthetic)
        object.__setattr__(self, "production_loaded", production_loaded)

    def require_producer(self, producer_id: str) -> contracts.ProducerRegistryEntry:
        entry = next((item for item in self.producers if item.producer_id == producer_id), None)
        if entry is None:
            raise ValueError("UNKNOWN_PRODUCER")
        if entry.status != "ACCEPTED":
            raise ValueError("PRODUCER_REVOKED")
        return entry

    def validate_producer(self, *, producer_id: str, implementation_id: str,
                          implementation_digest: str, configuration_digest: str) -> contracts.ProducerRegistryEntry:
        entry = self.require_producer(producer_id)
        if (entry.implementation_id != implementation_id
                or entry.implementation_digest != implementation_digest
                or configuration_digest not in entry.allowed_configuration_digests):
            raise ValueError("PRODUCER_CONFIG_MISMATCH")
        return entry

    def require_issuer(self, issuer_id: str, role: str) -> contracts.IssuerRegistryEntry:
        entry = next((item for item in self.issuers if item.issuer_id == issuer_id), None)
        if entry is None:
            raise ValueError("UNKNOWN_ISSUER")
        if entry.status != "ACCEPTED":
            raise ValueError("ISSUER_REVOKED")
        if role not in entry.roles:
            raise ValueError("WRONG_ISSUER_ROLE")
        return entry

    def require_production_authority(self) -> None:
        if self.synthetic or not self.production_loaded:
            raise ValueError("synthetic registry cannot be used as production authority")


def _parse_registry(raw_bytes: bytes) -> tuple[int, str, tuple[contracts.ProducerRegistryEntry, ...], tuple[contracts.IssuerRegistryEntry, ...], bool]:
    if not isinstance(raw_bytes, bytes):
        raise TypeError("raw_bytes must be bytes")
    try:
        data = json.loads(raw_bytes.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("trust registry must be UTF-8 JSON") from exc
    except ValueError as exc:
        raise ValueError(f"trust registry JSON invalid: {exc}") from exc
    if not isinstance(data, Mapping):
        raise ValueError("trust registry must be an object")
    expected = {"schema_version", "registry_generation", "producers", "issuers"}
    if set(data) != expected:
        raise ValueError("trust registry has missing or unknown fields")
    if data["schema_version"] != "vip_fvs.enumeration_trust_registry.v1":
        raise ValueError("trust registry schema_version mismatch")
    generation = data["registry_generation"]
    if isinstance(generation, bool) or not isinstance(generation, int) or not 1 <= generation <= _MAX_GENERATION:
        raise ValueError("registry_generation must be a positive signed-63-bit integer")
    if not isinstance(data["producers"], list) or not isinstance(data["issuers"], list):
        raise ValueError("producers and issuers must be arrays")
    producers = tuple(contracts.ProducerRegistryEntry.from_dict(item) for item in data["producers"])
    issuers = tuple(contracts.IssuerRegistryEntry.from_dict(item) for item in data["issuers"])
    body = contracts.registry_body(registry_generation=generation, producers=producers, issuers=issuers)
    digest = contracts.canonical_digest(body)
    synthetic = _registry_is_synthetic(producers, issuers)
    return generation, digest, producers, issuers, synthetic


def load_trust_registry_from_bytes(
    raw_bytes: bytes,
    *,
    expected_generation: int | None = None,
    expected_digest: str | None = None,
) -> tuple[int, str, tuple[contracts.ProducerRegistryEntry, ...], tuple[contracts.IssuerRegistryEntry, ...]]:
    generation, digest, producers, issuers, synthetic = _parse_registry(raw_bytes)
    registry = TrustRegistry(generation, digest, producers, issuers, synthetic,
                             _seal=_AUTHENTICATION_SEAL)
    if expected_generation is not None or expected_digest is not None:
        if expected_generation is None or expected_digest is None:
            raise ValueError("both expected_generation and expected_digest are required")
        verify_registry_pin(registry, TrustRegistryReleasePin(expected_generation, expected_digest))
    return generation, digest, producers, issuers


def verify_registry_pin(registry: TrustRegistry | tuple[int, str, tuple[contracts.ProducerRegistryEntry, ...], tuple[contracts.IssuerRegistryEntry, ...]],
                        pin: TrustRegistryReleasePin | None) -> TrustRegistry:
    if pin is None:
        raise RegistryDriftError("REGISTRY_DRIFT: release pin is absent")
    if isinstance(registry, tuple) and len(registry) == 4:
        generation, digest, producers, issuers = registry
        registry = TrustRegistry(generation, digest, producers, issuers,
                                 _registry_is_synthetic(producers, issuers),
                                 _seal=_AUTHENTICATION_SEAL)
    if not isinstance(registry, TrustRegistry):
        raise TypeError("registry must be a validated registry result")
    if (registry.registry_generation != pin.expected_registry_generation
            or registry.registry_digest != pin.expected_registry_digest):
        raise RegistryDriftError()
    return registry


def load_production_registry(path: str | os.PathLike[str] = REGISTRY_PATH,
                             release_pin: TrustRegistryReleasePin | None = None) -> TrustRegistry:
    if release_pin is None:
        raise RegistryDriftError("REGISTRY_DRIFT: release pin is absent")
    try:
        raw = Path(path).read_bytes()
    except OSError as exc:
        raise DurableRecordUnresolvedError("DURABLE_RECORD_UNRESOLVED: registry artifact is absent") from exc
    generation, digest, producers, issuers = load_trust_registry_from_bytes(raw)
    registry = TrustRegistry(generation, digest, producers, issuers,
                             _registry_is_synthetic(producers, issuers), True,
                             _seal=_AUTHENTICATION_SEAL)
    registry.require_production_authority()
    return verify_registry_pin(registry, release_pin)


def _registry_is_synthetic(producers: tuple[contracts.ProducerRegistryEntry, ...],
                           issuers: tuple[contracts.IssuerRegistryEntry, ...]) -> bool:
    return not producers and not issuers or any(
        item.producer_id.startswith(("synthetic-", "test-")) or item.implementation_id.startswith("mock-")
        for item in producers
    ) or any(item.issuer_id.startswith(("synthetic-", "test-")) for item in issuers)


class EnumerationStore:
    """Filesystem create-once store. Record names are never trusted as paths."""

    def __init__(self, root: str | os.PathLike[str], *,
                 release_pin: TrustRegistryReleasePin | None = None,
                 registry_path: str | os.PathLike[str] = REGISTRY_PATH,
                 authenticated_writer_provider: Callable[[], str] | None = None,
                 producer_identity_provider: Callable[[], tuple[str, str, str, str]] | None = None) -> None:
        self.root = Path(root)
        self.release_pin = release_pin
        self.registry_path = Path(registry_path)
        self._authenticated_writer_provider = authenticated_writer_provider
        self._producer_identity_provider = producer_identity_provider
        if not self.root.exists():
            self.root.mkdir(parents=True, exist_ok=True)

    def record_path(self, record_id: str) -> Path:
        if not isinstance(record_id, str) or not record_id:
            raise ValueError("record_id must be a non-empty exact string")
        name = hashlib.sha256(record_id.encode("utf-8")).hexdigest() + ".json"
        return self.root / "records" / name

    def create_once_bytes(self, record_id: str, canonical_bytes: bytes) -> bytes:
        if not isinstance(canonical_bytes, bytes):
            raise TypeError("canonical_bytes must be bytes")
        try:
            value = json.loads(canonical_bytes.decode("utf-8"), object_pairs_hook=_unique_object)
            if not isinstance(value, Mapping) or contracts.canonical_json_bytes(value) != canonical_bytes:
                raise ValueError("record bytes are not canonical JSON")
        except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
            raise ValueError("record bytes are not canonical JSON") from exc
        path = self.record_path(record_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            existing = self.resolve_bytes(record_id)
            if existing != canonical_bytes:
                raise ValueError("IDENTITY_PAYLOAD_CONFLICT")
            return existing
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(canonical_bytes)
                stream.flush()
                os.fsync(stream.fileno())
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except BaseException:
            # Keep a partial artifact visible; never silently repair/replace it.
            raise
        return canonical_bytes

    def resolve_bytes(self, record_id: str) -> bytes:
        try:
            raw = self.record_path(record_id).read_bytes()
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
            if not isinstance(value, Mapping) or contracts.canonical_json_bytes(value) != raw:
                raise ValueError("noncanonical record")
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise DurableRecordUnresolvedError() from exc
        return raw

    def _put_typed(self, kind: str, identity: str, value: Any) -> Any:
        if not hasattr(value, "to_dict"):
            raise TypeError("value must be an immutable enumeration contract value")
        actual_identity = getattr(value, _typed_identity_field(kind), None)
        if actual_identity != identity:
            raise ValueError("record identity mismatch")
        raw = contracts.canonical_json_bytes(value.to_dict())
        return self.create_once_bytes(f"{kind}:{identity}", raw)

    def _get_typed(self, kind: str, identity: str, record_type: Any) -> Any:
        identity_field = _typed_identity_field(kind)
        try:
            body = json.loads(self.resolve_bytes(f"{kind}:{identity}").decode("utf-8"), object_pairs_hook=_unique_object)
            record = record_type.from_dict(body)
            actual_identity = getattr(record, identity_field, None)
            if actual_identity != identity:
                raise ValueError("record identity mismatch")
            return record
        except (TypeError, ValueError, KeyError) as exc:
            raise DurableRecordUnresolvedError() from exc

    def put_attempt(self, attempt: contracts.CompletedEnumerationAttempt) -> bytes:
        if type(attempt) is not contracts.CompletedEnumerationAttempt:
            raise TypeError("attempt must be a CompletedEnumerationAttempt")
        if self._producer_identity_provider is None:
            raise RegistryDriftError("REGISTRY_DRIFT: trusted producer context is absent")
        trusted_producer = self._producer_identity_provider()
        if not isinstance(trusted_producer, tuple) or len(trusted_producer) != 4:
            raise TypeError("trusted producer provider returned an invalid identity")
        producer_id, implementation_id, implementation_digest, configuration_digest = trusted_producer
        if (attempt.producer_id != producer_id
                or attempt.configuration_digest != configuration_digest):
            raise ValueError("PRODUCER_CONFIG_MISMATCH")
        self._require_pinned_registry().validate_producer(
            producer_id=producer_id,
            implementation_id=implementation_id,
            implementation_digest=implementation_digest,
            configuration_digest=configuration_digest,
        )
        return self._put_typed("attempt", attempt.attempt_id, attempt)

    def get_attempt(self, attempt_id: str) -> contracts.CompletedEnumerationAttempt:
        return self._get_typed("attempt", attempt_id, contracts.CompletedEnumerationAttempt)

    def put_artifact(self, envelope: contracts.EnumerationArtifactEnvelope,
                     artifact: contracts.CompletedEnumerationArtifact) -> bytes:
        reference = contracts.enumeration_artifact_ref(envelope)
        contracts.validate_artifact_envelope_binding(artifact, envelope, reference)
        pair = {"envelope": envelope.to_dict(), "payload": artifact.to_dict()}
        return self.create_once_bytes(reference.artifact_id, contracts.canonical_json_bytes(pair))

    def get_artifact(self, artifact_id: str) -> tuple[contracts.EnumerationArtifactEnvelope,
                                                       contracts.CompletedEnumerationArtifact]:
        try:
            pair = json.loads(self.resolve_bytes(artifact_id).decode("utf-8"), object_pairs_hook=_unique_object)
            envelope = contracts.EnumerationArtifactEnvelope.from_dict(pair["envelope"])
            artifact = contracts.CompletedEnumerationArtifact.from_dict(pair["payload"])
            reference = contracts.enumeration_artifact_ref(envelope)
            if reference.artifact_id != artifact_id:
                raise ValueError("artifact identity mismatch")
            contracts.validate_artifact_envelope_binding(artifact, envelope, reference)
            return envelope, artifact
        except (KeyError, TypeError, ValueError) as exc:
            raise DurableRecordUnresolvedError() from exc

    def put_policy_decision(self, decision: contracts.ScopePolicyDecision) -> bytes:
        if type(decision) is not contracts.ScopePolicyDecision:
            raise TypeError("decision must be a ScopePolicyDecision")
        authenticated_writer = self._authenticated_writer()
        registry = self._require_pinned_registry()
        if decision.issuer_id != authenticated_writer:
            raise ValueError("authenticated writer does not match policy issuer")
        entry = registry.require_issuer(authenticated_writer, contracts.POLICY_ROLE)
        if decision.policy_config_digest not in entry.allowed_policy_config_digests:
            raise ValueError("POLICY_CONFIG_MISMATCH")
        result = self._put_typed("decision", decision.decision_id, decision)
        # The empty marker is the resolved UNREVOKED status stream. It is written
        # only after the create-once decision succeeds and is itself create-once.
        self._ensure_revocation_stream(decision.decision_id)
        self._record_authority_event("decision", decision.decision_id)
        return result

    def get_policy_decision(self, decision_id: str) -> contracts.ScopePolicyDecision:
        return self._get_typed("decision", decision_id, contracts.ScopePolicyDecision)

    def put_revocation(self, revocation: contracts.RevocationRecord) -> bytes:
        if type(revocation) is not contracts.RevocationRecord:
            raise TypeError("revocation must be a RevocationRecord")
        authenticated_writer = self._authenticated_writer()
        registry = self._require_pinned_registry()
        if revocation.issuer_id != authenticated_writer:
            raise ValueError("authenticated writer does not match revocation issuer")
        registry.require_issuer(authenticated_writer, contracts.POLICY_ROLE)
        with self._authority_lock(exclusive=True):
            decision = self.get_policy_decision(revocation.decision_id)
            contracts.validate_revocation_binding(decision, revocation)
            self._ensure_revocation_stream(revocation.decision_id)
            for path in (self.root / "records").glob("*.json"):
                try:
                    body = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
                except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                    raise DurableRecordUnresolvedError() from exc
                if (isinstance(body, Mapping) and body.get("schema_version") == contracts.REVOCATION_SCHEMA
                        and body.get("decision_id") == revocation.decision_id
                        and body.get("revocation_id") != revocation.revocation_id):
                    raise ValueError("IDENTITY_PAYLOAD_CONFLICT")
            record_id = f"revocation:{revocation.revocation_id}"
            if (self.record_path(record_id).exists()
                    and not self._authority_event_path("revocation", revocation.revocation_id).exists()):
                raise DurableRecordUnresolvedError()
            result = self._put_typed("revocation", revocation.revocation_id, revocation)
            self._record_authority_event_locked("revocation", revocation.revocation_id)
            return result

    def get_revocation(self, revocation_id: str) -> contracts.RevocationRecord:
        return self._get_typed("revocation", revocation_id, contracts.RevocationRecord)

    def get_revocation_status(self, decision_id: str) -> str:
        stream_id = self._revocation_stream_id(decision_id)
        self.resolve_bytes("decision:" + decision_id)
        raw = self.resolve_bytes(stream_id)
        if raw == b'{"status":"UNREVOKED"}':
            status_marker = True
        else:
            raise DurableRecordUnresolvedError()
        matches: list[contracts.RevocationRecord] = []
        records_dir = self.root / "records"
        if records_dir.exists():
            for path in records_dir.glob("*.json"):
                try:
                    body = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
                    if isinstance(body, Mapping) and body.get("schema_version") == contracts.REVOCATION_SCHEMA:
                        record = contracts.RevocationRecord.from_dict(body)
                        if record.decision_id == decision_id:
                            matches.append(record)
                except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                    raise DurableRecordUnresolvedError() from exc
        if not matches:
            return "UNREVOKED" if status_marker else "UNRESOLVED"
        if len(matches) != 1 or not self._has_authority_event("revocation", matches[0].revocation_id):
            raise DurableRecordUnresolvedError()
        return "REVOKED"

    def put_receipt(self, receipt: contracts.CompletedEnumerationReceipt) -> bytes:
        if type(receipt) is not contracts.CompletedEnumerationReceipt:
            raise TypeError("receipt must be a CompletedEnumerationReceipt")
        authenticated_writer = self._authenticated_writer()
        registry = self._require_pinned_registry()
        if receipt.receipt_issuer_id != authenticated_writer:
            raise ValueError("authenticated writer does not match receipt issuer")
        registry.require_issuer(authenticated_writer, contracts.RECEIPT_ROLE)
        policy_issuer = registry.require_issuer(receipt.scope_policy_issuer_id, contracts.POLICY_ROLE)
        producer = registry.require_producer(receipt.producer_id)
        if receipt.configuration_digest not in producer.allowed_configuration_digests:
            raise ValueError("PRODUCER_CONFIG_MISMATCH")
        del policy_issuer
        return self._put_typed("receipt", receipt.receipt_id, receipt)

    def get_receipt(self, receipt_id: str) -> contracts.CompletedEnumerationReceipt:
        return self._get_typed("receipt", receipt_id, contracts.CompletedEnumerationReceipt)

    def _require_pinned_registry(self) -> TrustRegistry:
        return load_production_registry(self.registry_path, self.release_pin)

    def _authenticated_writer(self) -> str:
        if self._authenticated_writer_provider is None:
            raise ValueError("authenticated writer context is absent")
        identity = self._authenticated_writer_provider()
        if not isinstance(identity, str) or not identity:
            raise ValueError("authenticated writer context is invalid")
        return identity

    def _record_authority_event(self, kind: str, identity: str) -> bytes:
        with self._authority_lock(exclusive=True):
            return self._record_authority_event_locked(kind, identity)

    def _record_authority_event_locked(self, kind: str, identity: str) -> bytes:
        if kind not in {"decision", "revocation"} or not identity:
            raise ValueError("invalid authority event")
        event_id = f"{kind}:{identity}"
        event_dir = self.root / "authority-events"
        event_dir.mkdir(parents=True, exist_ok=True)
        path = self._authority_event_path(kind, identity)
        if path.exists():
            try:
                existing = path.read_bytes()
                body = json.loads(existing, object_pairs_hook=_unique_object)
                if (not isinstance(body, Mapping) or body.get("kind") != kind
                        or body.get("id") != identity
                        or set(body) != {"authority_generation", "kind", "id"}
                        or contracts.canonical_json_bytes(body) != existing):
                    raise ValueError("corrupt authority event")
                self._authority_generation_unlocked()
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise DurableRecordUnresolvedError() from exc
            return existing
        generation = self._authority_generation_unlocked() + 1
        raw = contracts.canonical_json_bytes({"authority_generation": generation, "kind": kind, "id": identity})
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            try:
                existing = path.read_bytes()
            except OSError as exc:
                raise DurableRecordUnresolvedError() from exc
            if existing != raw:
                raise ValueError("IDENTITY_PAYLOAD_CONFLICT")
            return existing
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        directory_fd = os.open(event_dir, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        self._write_generation_head(generation)
        return raw

    def _authority_event_path(self, kind: str, identity: str) -> Path:
        event_id = f"{kind}:{identity}"
        return self.root / "authority-events" / (hashlib.sha256(event_id.encode("utf-8")).hexdigest() + ".json")

    @contextmanager
    def _authority_lock(self, *, exclusive: bool):
        lock_key = str(self.root.resolve())
        with _AUTHORITY_THREAD_LOCKS_GUARD:
            thread_lock = _AUTHORITY_THREAD_LOCKS.setdefault(lock_key, threading.RLock())
        thread_lock.acquire()
        path = self.root / ".authority.lock"
        try:
            fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
        finally:
            thread_lock.release()

    def _has_authority_event(self, kind: str, identity: str) -> bool:
        path = self._authority_event_path(kind, identity)
        if not path.exists():
            return False
        self.authority_generation
        try:
            body = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise DurableRecordUnresolvedError() from exc
        return isinstance(body, Mapping) and body.get("kind") == kind and body.get("id") == identity

    def _write_generation_head(self, generation: int) -> None:
        path = self.root / "authority-generation.json"
        raw = contracts.canonical_json_bytes({"authority_generation": generation})
        fd, temporary = tempfile.mkstemp(prefix="authority-generation-", dir=self.root)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
            directory_fd = os.open(self.root, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @property
    def authority_generation(self) -> int:
        with self._authority_lock(exclusive=False):
            return self._authority_generation_unlocked()

    def _authority_generation_unlocked(self) -> int:
        directory = self.root / "authority-events"
        generations: list[int] = []
        for path in directory.glob("*.json") if directory.exists() else ():
            try:
                body = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise DurableRecordUnresolvedError() from exc
            if (not isinstance(body, Mapping)
                    or set(body) != {"authority_generation", "kind", "id"}
                    or body.get("kind") not in {"decision", "revocation"}
                    or not isinstance(body.get("id"), str)
                    or isinstance(body.get("authority_generation"), bool)
                    or not isinstance(body.get("authority_generation"), int)):
                raise DurableRecordUnresolvedError()
            identity = body.get("id")
            event_id = f"{body['kind']}:{identity}" if isinstance(identity, str) and identity else ""
            expected_name = hashlib.sha256(event_id.encode("utf-8")).hexdigest() + ".json" if event_id else ""
            if path.name != expected_name or contracts.canonical_json_bytes(body) != path.read_bytes():
                raise DurableRecordUnresolvedError()
            generations.append(body["authority_generation"])
        if sorted(generations) != list(range(2, 2 + len(generations))):
            raise ValueError("AUTHORITY_GENERATION_CHANGED")
        generation = max(generations, default=1)
        head_path = self.root / "authority-generation.json"
        if head_path.exists():
            try:
                head = json.loads(head_path.read_bytes(), object_pairs_hook=_unique_object)
                head_generation = head["authority_generation"]
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise DurableRecordUnresolvedError() from exc
            if (set(head) != {"authority_generation"} or isinstance(head_generation, bool)
                    or not isinstance(head_generation, int)):
                raise DurableRecordUnresolvedError()
            if head_generation > generation:
                raise ValueError("AUTHORITY_GENERATION_CHANGED")
            if head_generation < generation:
                self._write_generation_head(generation)
        elif generation > 1:
            self._write_generation_head(generation)
        if generation > _MAX_GENERATION:
            raise ValueError("AUTHORITY_GENERATION_CHANGED")
        return generation

    @staticmethod
    def _revocation_stream_id(decision_id: str) -> str:
        return "revocation-stream:" + decision_id

    def _ensure_revocation_stream(self, decision_id: str) -> None:
        stream_id = self._revocation_stream_id(decision_id)
        path = self.record_path(stream_id)
        if not path.exists():
            self.create_once_bytes(stream_id, b'{"status":"UNREVOKED"}')
            return
        raw = self.resolve_bytes(stream_id)
        if raw != b'{"status":"UNREVOKED"}':
            raise DurableRecordUnresolvedError()

    def snapshot_authority(self) -> "AuthoritySnapshot":
        # Serialize the complete read/validation pass with event writers. The
        # generation must describe exactly the events checked below.
        with self._authority_lock(exclusive=False):
            return self._snapshot_authority_locked()

    def _snapshot_authority_locked(self) -> "AuthoritySnapshot":
        registry = self._require_pinned_registry()
        directory = self.root / "authority-events"
        event_identities: set[tuple[str, str]] = set()
        if directory.exists():
            for path in directory.glob("*.json"):
                try:
                    event = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
                    if event["kind"] == "decision":
                        decision = self.get_policy_decision(event["id"])
                        self.get_revocation_status(decision.decision_id)
                    else:
                        self.get_revocation(event["id"])
                    event_identities.add((event["kind"], event["id"]))
                except ValueError as exc:
                    if "AUTHORITY_GENERATION_CHANGED" in str(exc):
                        raise
                    raise DurableRecordUnresolvedError() from exc
                except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
                    raise DurableRecordUnresolvedError() from exc
        records = self.root / "records"
        if records.exists():
            for path in records.glob("*.json"):
                try:
                    body = json.loads(path.read_bytes(), object_pairs_hook=_unique_object)
                    if isinstance(body, Mapping) and body.get("schema_version") == contracts.POLICY_SCHEMA:
                        decision = contracts.ScopePolicyDecision.from_dict(body)
                        if ("decision", decision.decision_id) not in event_identities:
                            raise ValueError("AUTHORITY_GENERATION_CHANGED")
                    elif isinstance(body, Mapping) and body.get("schema_version") == contracts.REVOCATION_SCHEMA:
                        revocation = contracts.RevocationRecord.from_dict(body)
                        if ("revocation", revocation.revocation_id) not in event_identities:
                            raise ValueError("AUTHORITY_GENERATION_CHANGED")
                except ValueError as exc:
                    if "AUTHORITY_GENERATION_CHANGED" in str(exc):
                        raise
                    raise DurableRecordUnresolvedError() from exc
                except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
                    raise DurableRecordUnresolvedError() from exc
        generation = self._authority_generation_unlocked()
        return AuthoritySnapshot(generation, registry.registry_generation, registry.registry_digest)


@dataclass(frozen=True)
class AuthoritySnapshot:
    authority_generation: int
    registry_generation: int
    trust_registry_digest: str
