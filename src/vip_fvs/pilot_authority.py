"""Canonical, separately trusted authorization for bounded real pilots.

This module validates authority only. It performs no filesystem, media, model,
provider, or index access. Callers must supply an out-of-band digest and an
explicit trust/status snapshot.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import threading
import time
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import ALGORITHM
from vip_fvs.source_authority.signature_check import TrustStore, resolve_anchor, verify_signature
from vip_fvs.source_authority.verification_policy import VerificationDenied, _parse_time

SCHEMA_VERSION = "vip_fvs.pilot_authority.v1"
SIGNATURE_DOMAIN_PREFIX = b"VIP-FVS-REAL-PILOT-AUTHORITY/v1\x00"
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_VERIFIED_AUTHORITY_SEAL = object()
_VERIFIED_OUTPUT_ATTESTATION_SEAL = object()
_RUN_BUDGETS: dict[str, "PilotRunBudget"] = {}
_RUN_BUDGETS_LOCK = threading.Lock()
PILOT_PHASE_SCHEMA_VERSION = "vip_fvs.pilot_phase_authority.v2"
PILOT_PHASE_SIGNATURE_DOMAIN = b"VIP-FVS-PILOT-PHASE-AUTHORITY/v2\x00"
PILOT_OPERATIONAL_RELEASE_SCHEMA = "vip_fvs.pilot_operational_release.v1"
PILOT_OPERATIONAL_RELEASE_DOMAIN = b"VIP-FVS-PILOT-OPERATIONAL-RELEASE/v1\x00"
PILOT_OUTPUT_ATTESTATION_SCHEMA = "vip_fvs.pilot_output_attestation.v2"
PILOT_OUTPUT_ATTESTATION_DOMAIN = b"VIP-FVS-PILOT-OUTPUT-ATTESTATION/v1\x00"
_PAYLOAD_FIELDS = frozenset({
    "schema_version", "authority_id", "issuer_ref", "issuer_fingerprint",
    "issued_at", "expires_at", "status_ref", "operation", "denied_operations",
    "corpus", "queries", "runtime", "index", "limits", "handling",
})


class PilotAuthorityError(ValueError):
    """Malformed, untrusted, expired, revoked, or out-of-scope pilot authority."""


class PilotAuthorityUnavailable(RuntimeError):
    """A production signature verifier or current issuer status is unavailable."""


@dataclass(frozen=True)
class PilotBuildAuthority:
    """Closed pre-build scope that is independent of future index artifacts."""
    authority_id: str
    digest: str
    payload: Mapping[str, Any]
    run_budget: "PilotRunBudget" = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)
    test_only: bool = True
    trust_config_sha256: str | None = None
    envelope_bytes: bytes | None = field(default=None, repr=False, compare=False)
    expected_payload: Mapping[str, Any] | None = field(default=None, repr=False, compare=False)
    operational_release: "VerifiedPilotOperationalRelease | None" = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotBuildAuthority is verifier-issued")


@dataclass(frozen=True)
class PilotRetrievalAuthority:
    """Post-build scope bound to one verified build authority and pilot receipt."""
    authority_id: str
    digest: str
    build_authority_sha256: str
    payload: Mapping[str, Any]
    build_authority: PilotBuildAuthority = field(repr=False, compare=False)
    run_budget: "PilotRunBudget" = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)
    test_only: bool = True
    trust_config_sha256: str | None = None
    envelope_bytes: bytes | None = field(default=None, repr=False, compare=False)
    expected_payload: Mapping[str, Any] | None = field(default=None, repr=False, compare=False)
    operational_release: "VerifiedPilotOperationalRelease | None" = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotRetrievalAuthority is verifier-issued")


_PILOT_OUTPUT_ATTESTATION_FIELDS = frozenset({
    "schema_id", "attestation_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at",
    "status_ref", "release_sha256", "build_authority_sha256", "attempt_id", "workload_sha256",
    "reservation_id", "output_evidence_sha256", "build_checkpoint_sha256", "verification_result",
})


@dataclass(frozen=True)
class VerifiedPilotOutputAttestation:
    """Independent, pinned-role signed statement about one completed BUILD output."""

    attestation_id: str
    digest: str
    payload: Mapping[str, Any]
    envelope_bytes: bytes = field(repr=False, compare=False)
    operational_release: "VerifiedPilotOperationalRelease" = field(repr=False, compare=False)
    build_authority: PilotBuildAuthority = field(repr=False, compare=False)
    observed_output: object = field(repr=False, compare=False)
    trust_config_sha256: str
    expected_payload: Mapping[str, Any] = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_OUTPUT_ATTESTATION_SEAL:
            raise TypeError("VerifiedPilotOutputAttestation is verifier-issued")
        object.__setattr__(self, "payload", _deep_freeze(self.payload))
        object.__setattr__(self, "expected_payload", _deep_freeze(self.expected_payload))


@dataclass(frozen=True)
class PilotBudgetSnapshot:
    authority_id: str
    authority_sha256: str
    limits: Mapping[str, Any]
    query_invocations: int
    asset_count: int
    window_count: int
    elapsed_seconds: float
    refusal_count: int
    refusal_reasons: tuple[str, ...]
    terminal: bool
    stop_reason: str | None


class PilotRunBudget:
    """One in-memory, authority-bound budget shared by startup and retrieval."""

    __slots__ = ("authority_id", "authority_sha256", "limits", "query_sha256", "allow_open_queries",
                 "started_monotonic_ns", "_allowed_sources", "_assets", "_windows", "_queries",
                 "_refusals", "_refusal_reasons", "_terminal_reason", "_lock", "_operation_lock", "_seal")
    _SEAL = object()

    def __init__(self, authority_id: str, authority_sha256: str, limits: Mapping[str, Any],
                 query_sha256: str | None, source_sha256s: tuple[str, ...], *,
                 allow_open_queries: bool = False, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("PilotRunBudget is authority-issued")
        if type(allow_open_queries) is not bool:
            raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
        if allow_open_queries:
            if query_sha256 is not None:
                raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
            bound_query_sha256: str | None = None
        else:
            if type(query_sha256) is not str or _DIGEST.fullmatch(query_sha256) is None:
                raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
            bound_query_sha256 = query_sha256
        object.__setattr__(self, "authority_id", authority_id)
        object.__setattr__(self, "authority_sha256", authority_sha256)
        object.__setattr__(self, "limits", MappingProxyType(dict(limits)))
        object.__setattr__(self, "query_sha256", bound_query_sha256)
        object.__setattr__(self, "allow_open_queries", allow_open_queries)
        object.__setattr__(self, "started_monotonic_ns", time.monotonic_ns())
        object.__setattr__(self, "_allowed_sources", frozenset(source_sha256s))
        object.__setattr__(self, "_assets", None)
        object.__setattr__(self, "_windows", 0)
        object.__setattr__(self, "_queries", 0)
        object.__setattr__(self, "_refusals", 0)
        object.__setattr__(self, "_refusal_reasons", [])
        object.__setattr__(self, "_terminal_reason", None)
        object.__setattr__(self, "_lock", threading.Lock())
        object.__setattr__(self, "_operation_lock", threading.Lock())
        object.__setattr__(self, "_seal", self._SEAL)

    def __setattr__(self, _name, _value):
        raise AttributeError("PilotRunBudget is immutable outside its accounting methods")

    def _elapsed_ns(self) -> int:
        return max(0, time.monotonic_ns() - self.started_monotonic_ns)

    def _stop_if_expired(self) -> bool:
        if self._terminal_reason is not None:
            return True
        if self._elapsed_ns() >= self.limits["max_runtime_seconds"] * 1_000_000_000:
            object.__setattr__(self, "_terminal_reason", "MAX_RUNTIME_SECONDS_EXCEEDED")
            return True
        return False

    def record_refusal(self, reason: str) -> None:
        """Record a bounded reason code without capturing query text or paths."""
        code = reason if (type(reason) is str and reason
                          and all(char.isupper() or char.isdigit() or char in "_:-" for char in reason)) else "UNCLASSIFIED_REFUSAL"
        with self._lock:
            object.__setattr__(self, "_refusals", self._refusals + 1)
            if len(self._refusal_reasons) < 128:
                self._refusal_reasons.append(code[:96])

    def terminate(self, reason: str) -> None:
        """Latch revocation/change refusals for the rest of this in-process run."""
        code = reason if (type(reason) is str and reason
                          and all(char.isupper() or char.isdigit() or char in "_:-" for char in reason)) else "AUTHORITY_INVALID"
        with self._lock:
            if self._terminal_reason is None:
                object.__setattr__(self, "_terminal_reason", code[:96])
            object.__setattr__(self, "_refusals", self._refusals + 1)
            if len(self._refusal_reasons) < 128:
                self._refusal_reasons.append(code[:96])

    def check_runtime(self, stage: str) -> None:
        del stage  # Stage names are supplied by callers for audit readability only.
        with self._lock:
            if self._stop_if_expired():
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append(self._terminal_reason or "RUN_BUDGET_TERMINAL")
                raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")

    def bind_assets(self, asset_ids: tuple[tuple[str, str], ...]) -> None:
        """Bind complete canonical (source digest, source revision) identities once."""
        canonical = tuple(sorted(set(asset_ids)))
        with self._lock:
            if self._stop_if_expired():
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append(self._terminal_reason or "RUN_BUDGET_TERMINAL")
                raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")
            if (not canonical or any(source not in self._allowed_sources or not revision
                                     for source, revision in canonical)
                    or {source for source, _ in canonical} != self._allowed_sources
                    or len(canonical) > self.limits["max_assets"]):
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append("PILOT_RUN_BUDGET_ASSET_SCOPE_EXCEEDED")
                raise ValueError("PILOT_RUN_BUDGET_ASSET_SCOPE_EXCEEDED")
            if self._assets is not None and self._assets != canonical:
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append("PILOT_RUN_BUDGET_ASSETS_ALREADY_BOUND")
                raise ValueError("PILOT_RUN_BUDGET_ASSETS_ALREADY_BOUND")
            object.__setattr__(self, "_assets", canonical)

    def reserve_query(self, query_sha256: str) -> None:
        """Atomically consume a query unit before any query encoding begins."""
        self._operation_lock.acquire()
        try:
            with self._lock:
                if self._stop_if_expired():
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append(self._terminal_reason or "RUN_BUDGET_TERMINAL")
                    raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")
                if self._assets is None:
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
                    raise ValueError("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
                if self.allow_open_queries:
                    if type(query_sha256) is not str or _DIGEST.fullmatch(query_sha256) is None:
                        object.__setattr__(self, "_refusals", self._refusals + 1)
                        if len(self._refusal_reasons) < 128:
                            self._refusal_reasons.append("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
                        raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
                elif query_sha256 != self.query_sha256:
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
                    raise ValueError("PILOT_RUN_BUDGET_QUERY_SCOPE_EXCEEDED")
                if self._queries >= self.limits["max_queries"]:
                    object.__setattr__(self, "_terminal_reason", "MAX_QUERIES_EXCEEDED")
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append("PILOT_RUN_BUDGET_QUERY_LIMIT_EXCEEDED")
                    raise ValueError("PILOT_RUN_BUDGET_QUERY_LIMIT_EXCEEDED")
                object.__setattr__(self, "_queries", self._queries + 1)
        except BaseException:
            self._operation_lock.release()
            raise

    def bind_windows(self, count: int) -> None:
        """Account for the complete signed window workload once per run."""
        with self._lock:
            if self._stop_if_expired():
                raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")
            maximum = self.limits.get("max_windows")
            if type(count) is not int or count <= 0 or (maximum is not None and count > maximum):
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append("PILOT_RUN_BUDGET_WINDOW_SCOPE_EXCEEDED")
                raise ValueError("PILOT_RUN_BUDGET_WINDOW_SCOPE_EXCEEDED")
            if self._windows != 0:
                object.__setattr__(self, "_refusals", self._refusals + 1)
                if len(self._refusal_reasons) < 128:
                    self._refusal_reasons.append("PILOT_RUN_BUDGET_BUILD_ALREADY_RESERVED")
                raise ValueError("PILOT_RUN_BUDGET_BUILD_ALREADY_RESERVED")
            object.__setattr__(self, "_windows", count)
    def finish_query(self) -> None:
        """Complete a successful reserved query or fail terminally on deadline."""
        try:
            with self._lock:
                if self._stop_if_expired():
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append(self._terminal_reason or "RUN_BUDGET_TERMINAL")
                    raise ValueError(f"PILOT_RUN_BUDGET_TERMINAL:{self._terminal_reason}")
                if self._terminal_reason is None and self._queries >= self.limits["max_queries"]:
                    object.__setattr__(self, "_terminal_reason", "MAX_QUERIES_EXCEEDED")
        finally:
            self._operation_lock.release()

    def abort_query(self) -> None:
        """Retain a failed reservation and release exclusive run ownership."""
        try:
            with self._lock:
                was_terminal = self._terminal_reason is not None
                if self._stop_if_expired() and not was_terminal:
                    object.__setattr__(self, "_refusals", self._refusals + 1)
                    if len(self._refusal_reasons) < 128:
                        self._refusal_reasons.append("MAX_RUNTIME_SECONDS_EXCEEDED")
                if self._terminal_reason is None and self._queries >= self.limits["max_queries"]:
                    object.__setattr__(self, "_terminal_reason", "MAX_QUERIES_EXCEEDED")
        finally:
            self._operation_lock.release()

    def snapshot(self) -> PilotBudgetSnapshot:
        with self._lock:
            self._stop_if_expired()
            return PilotBudgetSnapshot(
                self.authority_id, self.authority_sha256, MappingProxyType(dict(self.limits)), self._queries,
                len(self._assets or ()), self._windows, self._elapsed_ns() / 1_000_000_000,
                self._refusals, tuple(self._refusal_reasons),
                self._terminal_reason is not None, self._terminal_reason,
            )


@dataclass(frozen=True)
class IssuerStatus:
    issuer_ref: str
    fingerprint: str
    status_ref: str
    status: str
    checked_at: str
    sequence: int | None = None
    authenticated_sha256: str | None = None
    config_sha256: str | None = None
    release_sha256: str | None = None
    attempt_id: str | None = None
    expires_at: str | None = None


@dataclass(frozen=True)
class PilotTrustSnapshot:
    """Caller-owned trust anchors and a current, independently obtained status snapshot."""

    trust_store: TrustStore
    issuer_status: Mapping[str, IssuerStatus]
    config_sha256: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.trust_store, TrustStore):
            raise TypeError("trust_store must be a source-authority TrustStore")
        object.__setattr__(self, "issuer_status", MappingProxyType(dict(self.issuer_status)))


def _trust_is_test_only(trust: PilotTrustSnapshot) -> bool:
    """Fail closed while operational issuer anchors remain caller-owned inputs."""
    # R234 has no independently established operational issuer registry. A
    # caller-supplied TrustStore cannot establish production provenance even
    # when it carries the platform signature adapter, so all such proofs stay
    # test-only until a root-owned trust configuration is introduced.
    return True


_OPERATIONAL_RELEASE_FIELDS = frozenset({
    "schema_version", "release_id", "issuer_ref", "issuer_fingerprint", "issued_at",
    "valid_from", "expires_at", "status_ref", "status_snapshot_sha256", "operational_scope_sha256",
    "operation", "build_authority_sha256", "source_id", "corpus_id", "authorization_refs",
    "workload_sha256", "attempt_id", "reservation_id", "evidence_namespace", "source_commit",
    "source_tree", "source_implementation_digests", "operational_validator_sha256",
    "execution_identity_sha256", "runtime_representation_identity_sha256",
    "source_window_authorization_sha256", "resource_ceilings",
})
_OPERATIONAL_RELEASE_RESOURCE_FIELDS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_VERIFIED_OPERATIONAL_RELEASE_SEAL = object()


@dataclass(frozen=True)
class VerifiedPilotOperationalRelease:
    """Verifier-issued one-run release; no constructor or free-form ref grants authority."""

    release_id: str
    digest: str
    envelope_bytes: bytes = field(repr=False, compare=False)
    payload: Mapping[str, Any]
    trust_snapshot: PilotTrustSnapshot = field(repr=False, compare=False)
    status_revalidator: Any = field(repr=False, compare=False)
    test_only: bool = False
    current_status: IssuerStatus | None = field(default=None, repr=False, compare=False)
    trust_config_sha256: str | None = field(default=None, repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL:
            raise TypeError("VerifiedPilotOperationalRelease is verifier-issued")
        if type(self.envelope_bytes) is not bytes:
            raise TypeError("VerifiedPilotOperationalRelease must retain signed envelope bytes")
        object.__setattr__(self, "payload", _deep_freeze(self.payload))


def _operational_release_status_snapshot(payload: Mapping[str, Any], trust: PilotTrustSnapshot) -> dict[str, Any]:
    return {
        "issuer_ref": payload["issuer_ref"], "fingerprint": payload["issuer_fingerprint"],
        "status_ref": payload["status_ref"], "status": "ACTIVE",
        "checked_at": trust.issuer_status[payload["issuer_ref"]].checked_at,
    }


def _validate_operational_release_payload(payload: Mapping[str, Any], now: str | datetime) -> None:
    if type(payload) is not dict or set(payload) != _OPERATIONAL_RELEASE_FIELDS:
        raise PilotAuthorityError("operational release fields are not closed")
    if payload["schema_version"] != PILOT_OPERATIONAL_RELEASE_SCHEMA:
        raise PilotAuthorityError("unsupported operational release schema")
    for key in ("release_id", "issuer_ref", "status_ref", "operation", "source_id", "corpus_id",
                "attempt_id", "reservation_id", "evidence_namespace"):
        _text(payload[key], key)
    namespace = Path(payload["evidence_namespace"])
    if (not namespace.is_absolute() or str(namespace) != payload["evidence_namespace"]
            or namespace == namespace.parent or any(part in {".", ".."} for part in namespace.parts)):
        raise PilotAuthorityError("operational release evidence namespace must be canonical absolute path")
    _digest(payload["issuer_fingerprint"], "issuer_fingerprint")
    for key in ("status_snapshot_sha256", "operational_scope_sha256", "build_authority_sha256", "workload_sha256",
                "operational_validator_sha256", "execution_identity_sha256",
                "runtime_representation_identity_sha256", "source_window_authorization_sha256"):
        _digest(payload[key], key)
    for key in ("source_commit", "source_tree"):
        if type(payload[key]) is not str or not re.fullmatch(r"[0-9a-f]{40}", payload[key]):
            raise PilotAuthorityError(f"{key} must be lowercase SHA-1 hex")
    implementations = payload["source_implementation_digests"]
    if (type(implementations) is not dict
            or set(implementations) != {"local_semantic", "model_loader", "qualification", "observer"}
            or any(not _DIGEST.fullmatch(digest) for digest in implementations.values())):
        raise PilotAuthorityError("operational release implementation commitments are invalid")
    refs = payload["authorization_refs"]
    if type(refs) is not list or not refs or any(type(ref) is not str or not ref for ref in refs):
        raise PilotAuthorityError("operational release source authorization refs are invalid")
    ceilings = payload["resource_ceilings"]
    if (type(ceilings) is not dict or set(ceilings) != _OPERATIONAL_RELEASE_RESOURCE_FIELDS
            or any(type(value) is not int or value <= 0 for value in ceilings.values())
            or ceilings["max_model_loads"] != 1):
        raise PilotAuthorityError("operational release resource ceilings are invalid")
    if payload["operation"] != "BUILD":
        raise PilotAuthorityError("operational release operation must be BUILD")
    for key in ("issued_at", "valid_from", "expires_at"):
        _text(payload[key], key)
    try:
        issued, start, end, current = (_parse_time(payload["issued_at"]), _parse_time(payload["valid_from"]),
                                       _parse_time(payload["expires_at"]), _parse_time(now))
    except VerificationDenied as exc:
        raise PilotAuthorityError("operational release time is invalid") from exc
    if issued > current or start > current or end <= current or end <= start:
        raise PilotAuthorityError("operational release is not currently valid")


def _verify_operational_release_signature(
    envelope_bytes: bytes, *, expected_digest: str, trust_snapshot: PilotTrustSnapshot,
    now: str | datetime, expected_payload: Mapping[str, Any],
) -> tuple[dict[str, Any], str]:
    if type(envelope_bytes) is not bytes or not _DIGEST.fullmatch(expected_digest or ""):
        raise PilotAuthorityError("operational release bytes and independent digest are required")
    if not isinstance(trust_snapshot, PilotTrustSnapshot) or trust_snapshot.trust_store.verifier is None:
        raise PilotAuthorityUnavailable("operational release trust verifier is unavailable")
    try:
        document = json.loads(envelope_bytes.decode("utf-8", "strict"), object_pairs_hook=_object,
                              parse_constant=_reject_constant)
        if type(document) is not dict or set(document) != {"algorithm", "payload", "signature"}:
            raise PilotAuthorityError("operational release envelope fields are invalid")
        if document["algorithm"] != ALGORITHM or canonical_bytes(document) != envelope_bytes:
            raise PilotAuthorityError("operational release envelope is not canonical")
        payload = document["payload"]
        _validate_operational_release_payload(payload, now)
        digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
        if digest != expected_digest or dict(expected_payload) != payload:
            raise PilotAuthorityError("operational release digest or independent scope mismatch")
        anchor = trust_snapshot.trust_store.anchors.get(payload["issuer_ref"])
        status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
        if anchor is None:
            raise PilotAuthorityError("unknown operational release issuer")
        if (not isinstance(status, IssuerStatus) or status.issuer_ref != payload["issuer_ref"]
                or status.fingerprint != payload["issuer_fingerprint"]
                or status.status_ref != payload["status_ref"] or status.status != "ACTIVE"):
            raise PilotAuthorityUnavailable("operational release issuer status is unavailable or inactive")
        if _parse_time(status.checked_at) > _parse_time(now):
            raise PilotAuthorityError("operational release issuer status is from the future")
        signing_adapter = type("OperationalReleaseSigningAdapter", (), {
            "issuer_ref": payload["issuer_ref"], "issuer_fingerprint": payload["issuer_fingerprint"],
            "to_signing_bytes": lambda _self: PILOT_OPERATIONAL_RELEASE_DOMAIN + canonical_bytes(payload),
        })()
        anchor = resolve_anchor(signing_adapter, trust_snapshot.trust_store)
        signature = __import__("base64").b64decode(document["signature"], validate=True)
        verify_signature(trust_snapshot.trust_store.verifier, anchor, signing_adapter, signature)
        if payload["status_snapshot_sha256"] != hashlib.sha256(canonical_bytes(
                _operational_release_status_snapshot(payload, trust_snapshot))).hexdigest():
            raise PilotAuthorityError("operational release status snapshot digest mismatch")
        return payload, digest
    except (PilotAuthorityUnavailable, PilotAuthorityError):
        raise
    except (VerificationDenied, KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotAuthorityError("operational release verification failed closed") from exc


def verify_pilot_operational_release(
    envelope_bytes: bytes, *, expected_digest: str, trust_snapshot: PilotTrustSnapshot,
    now: str | datetime, expected_payload: Mapping[str, Any],
    current_trust_snapshot: Any,
) -> VerifiedPilotOperationalRelease:
    """Verify an exact one-run BUILD release using independent digest/scope/trust inputs."""
    if not callable(current_trust_snapshot):
        raise PilotAuthorityUnavailable("current operational issuer status provider is required")
    payload, digest = _verify_operational_release_signature(
        envelope_bytes, expected_digest=expected_digest, trust_snapshot=trust_snapshot,
        now=now, expected_payload=expected_payload,
    )
    return VerifiedPilotOperationalRelease(
        payload["release_id"], digest, envelope_bytes, payload, trust_snapshot, current_trust_snapshot,
        _trust_is_test_only(trust_snapshot), trust_snapshot.issuer_status[payload["issuer_ref"]],
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def _pilot_issuer_status_from_operational_status(status: object) -> IssuerStatus:
    from vip_fvs.pilot_operational_status import VerifiedOperationalStatus

    if type(status) is not VerifiedOperationalStatus or status.test_only:
        raise PilotAuthorityUnavailable("independently verified operational issuer status is required")
    return IssuerStatus(
        status.issuer_ref, status.claims["fingerprint"], status.claims["status_ref"],
        status.status, status.checked_at, status.sequence, status.authenticated_sha256,
        status.config_sha256, status.release_sha256, status.attempt_id, status.expires_at,
    )


def verify_pinned_pilot_operational_release(
    envelope_bytes: bytes, *, expected_digest: str, now: str | datetime,
    expected_payload: Mapping[str, Any],
) -> VerifiedPilotOperationalRelease:
    """Verify a release using only fixed deployment trust and signed status inputs."""
    from vip_fvs.pilot_operational_status import load_current_operational_status
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
    )

    config = load_pinned_operational_trust_config()
    if (type(config) is not VerifiedOperationalTrustConfig
            or type(config.trust_store) is not TrustStore):
        # Parsed config contents themselves are never authority. The sealed
        # root-loader object is the sole path that can move past this guard.
        raise PilotAuthorityUnavailable("independent operational trust deployment is unavailable")
    from vip_fvs.pilot_trust_config import require_pinned_operational_role

    require_pinned_operational_role(config, "BUILD")
    initial_status = load_current_operational_status(
        expected_release_sha256=expected_digest,
        expected_attempt_id=str(expected_payload.get("attempt_id", "")),
    )
    status = _pilot_issuer_status_from_operational_status(initial_status)
    initial_snapshot = PilotTrustSnapshot(
        config.trust_store, {status.issuer_ref: status}, config.parsed.config_sha256,
    )
    payload, digest = _verify_operational_release_signature(
        envelope_bytes, expected_digest=expected_digest, trust_snapshot=initial_snapshot,
        now=now, expected_payload=expected_payload,
    )
    if (payload["issuer_ref"] != config.parsed.issuer_ref
            or payload["issuer_fingerprint"] != config.parsed.fingerprint_sha256):
        raise PilotAuthorityError("operational release issuer does not match pinned configuration")

    def refresh_status() -> PilotTrustSnapshot:
        fresh_config = load_pinned_operational_trust_config()
        if (type(fresh_config) is not VerifiedOperationalTrustConfig
                or fresh_config.parsed.config_sha256 != config.parsed.config_sha256):
            raise PilotAuthorityUnavailable("independently approved operational trust config changed")
        fresh_status = load_current_operational_status(
            expected_release_sha256=digest, expected_attempt_id=payload["attempt_id"],
        )
        current = _pilot_issuer_status_from_operational_status(fresh_status)
        return PilotTrustSnapshot(
            fresh_config.trust_store, {current.issuer_ref: current}, fresh_config.parsed.config_sha256,
        )

    return VerifiedPilotOperationalRelease(
        payload["release_id"], digest, envelope_bytes, payload, initial_snapshot,
        refresh_status, False, status, config.parsed.config_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def revalidate_pilot_operational_release(
    release: VerifiedPilotOperationalRelease, *, now: str | datetime,
) -> VerifiedPilotOperationalRelease:
    """Revalidate expiry, revocation/status and immutable release identity at each use."""
    if type(release) is not VerifiedPilotOperationalRelease:
        raise PilotAuthorityError("verified operational release required")
    fresh = release.status_revalidator()
    if not isinstance(fresh, PilotTrustSnapshot):
        raise PilotAuthorityUnavailable("current operational issuer status is unavailable")
    payload = _deep_thaw(release.payload)
    # Reverify the retained signed envelope with the fresh trust/status snapshot.
    # A status refresh alone cannot turn stale or modified claims into a new proof.
    status = fresh.issuer_status.get(payload["issuer_ref"])
    old_status = release.trust_snapshot.issuer_status.get(payload["issuer_ref"])
    current_anchor = fresh.trust_store.anchors.get(payload["issuer_ref"])
    original_anchor = release.trust_snapshot.trust_store.anchors.get(payload["issuer_ref"])
    if (not isinstance(status, IssuerStatus) or status.status != "ACTIVE"
            or status.issuer_ref != payload["issuer_ref"]
            or status.fingerprint != payload["issuer_fingerprint"]
            or current_anchor is None or original_anchor is None
            or current_anchor.fingerprint != original_anchor.fingerprint
            or current_anchor.fingerprint != payload["issuer_fingerprint"]
            or _parse_time(status.checked_at) > _parse_time(now)):
        raise PilotAuthorityUnavailable("operational issuer status is no longer active")
    if release.test_only:
        if isinstance(old_status, IssuerStatus) and old_status.status_ref != status.status_ref:
            raise PilotAuthorityUnavailable("test-only issuer status reference changed")
    else:
        if (status.sequence is None or type(status.sequence) is not int or status.sequence < 1
                or not _DIGEST.fullmatch(status.authenticated_sha256 or "")
                or status.config_sha256 != release.trust_config_sha256
                or status.release_sha256 != release.digest or status.attempt_id != payload["attempt_id"]
                or status.expires_at is None or _parse_time(status.expires_at) <= _parse_time(now)
                or not isinstance(old_status, IssuerStatus) or old_status.sequence is None):
            raise PilotAuthorityUnavailable("operational issuer status binding is invalid")
        if fresh.config_sha256 != release.trust_config_sha256:
            raise PilotAuthorityUnavailable("operational trust config changed during revalidation")
        if status.sequence < old_status.sequence:
            raise PilotAuthorityUnavailable("operational issuer status sequence rollback")
        if (status.sequence == old_status.sequence
                and status.authenticated_sha256 != old_status.authenticated_sha256):
            raise PilotAuthorityUnavailable("operational issuer status same-sequence contradiction")
    if not release.test_only and fresh.config_sha256 != release.trust_config_sha256:
        raise PilotAuthorityUnavailable("operational issuer trust was downgraded or changed")
    _fresh_payload, digest = _verify_operational_release_signature(
        release.envelope_bytes, expected_digest=release.digest, trust_snapshot=release.trust_snapshot,
        now=now, expected_payload=payload,
    )
    return VerifiedPilotOperationalRelease(
        release.release_id, digest, release.envelope_bytes, _fresh_payload, release.trust_snapshot,
        release.status_revalidator, release.test_only, status, release.trust_config_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def revalidate_operational_release_status(
    release: object,
) -> VerifiedPilotOperationalRelease:
    """Exact scope callback: return a fresh sealed proof after current status checks."""
    return revalidate_pilot_operational_release(release, now=datetime.now().astimezone())


_OPERATIONAL_RELEASE_STATUS_PROJECTION_FIELDS = frozenset({
    "operational_scope_sha256", "release_sha256", "issuer_id", "status_snapshot_sha256", "issuer_status",
    "valid_from", "expires_at", "revoked", "consumed", "test_only", "attempt_id",
    "workload_sha256", "reservation_id", "evidence_namespace", "source_id", "corpus_id",
    "authorization_refs", "source_commit", "source_tree", "source_implementation_digests",
    "operational_validator_sha256",
    "build_authority_sha256", "execution_identity_sha256",
    "runtime_representation_identity_sha256", "source_window_authorization_sha256",
    "resource_ceilings",
})


def verify_operational_release_snapshot(proof: object) -> Mapping[str, Any]:
    """Return an immutable current-claims projection only from a signed proof object."""
    if type(proof) is not VerifiedPilotOperationalRelease or proof._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL:
        raise PilotAuthorityError("verified operational release proof required")
    proof = revalidate_pilot_operational_release(proof, now=datetime.now().astimezone())
    payload = _deep_thaw(proof.payload)
    status = proof.current_status or proof.trust_snapshot.issuer_status.get(payload["issuer_ref"])
    if not isinstance(status, IssuerStatus) or status.status != "ACTIVE":
        raise PilotAuthorityUnavailable("operational release issuer status is not active")
    projection = {
        "operational_scope_sha256": payload["operational_scope_sha256"],
        "release_sha256": proof.digest,
        "issuer_id": payload["issuer_ref"],
        "status_snapshot_sha256": payload["status_snapshot_sha256"],
        "issuer_status": "ACTIVE_VERIFIED",
        "valid_from": payload["valid_from"], "expires_at": payload["expires_at"],
        "revoked": False, "consumed": False,
        "test_only": proof.test_only,
        "attempt_id": payload["attempt_id"], "workload_sha256": payload["workload_sha256"],
        "reservation_id": payload["reservation_id"], "evidence_namespace": payload["evidence_namespace"],
        "source_id": payload["source_id"], "corpus_id": payload["corpus_id"],
        "authorization_refs": payload["authorization_refs"],
        "source_commit": payload["source_commit"], "source_tree": payload["source_tree"],
        "source_implementation_digests": payload["source_implementation_digests"],
        "operational_validator_sha256": payload["operational_validator_sha256"],
        "build_authority_sha256": payload["build_authority_sha256"],
        "execution_identity_sha256": payload["execution_identity_sha256"],
        "runtime_representation_identity_sha256": payload["runtime_representation_identity_sha256"],
        "source_window_authorization_sha256": payload["source_window_authorization_sha256"],
        "resource_ceilings": payload["resource_ceilings"],
    }
    if set(projection) != _OPERATIONAL_RELEASE_STATUS_PROJECTION_FIELDS:
        raise PilotAuthorityError("operational release proof projection is incomplete")
    return MappingProxyType(_deep_freeze(projection))


def issue_local_policy_verified_output_attestation(
    attestation: object,
    policy: object,
    *,
    execution_identity_sha256: str,
    build_authority_sha256: str,
    source_window_authorization_sha256: str,
    runtime_representation_identity_sha256: str,
    expected_generation_id: str,
    expected_revision_id: str,
    expected_output_evidence_sha256: str,
    expected_seal_sha256: str,
) -> VerifiedPilotOutputAttestation:
    """Wrap a verified LOCAL_POLICY output attestation into a sealed VerifiedPilotOutputAttestation."""
    from vip_fvs.local_policy_authority import (
        LocalPolicyOutputAttestation,
        VerifiedLocalPolicyAuthority,
        verify_local_policy_output_attestation,
    )

    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise PilotAuthorityError("verified LOCAL_POLICY authority required")
    if type(attestation) is not LocalPolicyOutputAttestation:
        raise PilotAuthorityError("verified LOCAL_POLICY output attestation required")
    verified = verify_local_policy_output_attestation(
        attestation,
        policy,
        expected_generation_id=expected_generation_id,
        expected_revision_id=expected_revision_id,
        expected_output_evidence_sha256=expected_output_evidence_sha256,
        expected_seal_sha256=expected_seal_sha256,
    )
    for name, value in (
        ("execution_identity_sha256", execution_identity_sha256),
        ("build_authority_sha256", build_authority_sha256),
        ("source_window_authorization_sha256", source_window_authorization_sha256),
        ("runtime_representation_identity_sha256", runtime_representation_identity_sha256),
    ):
        if type(value) is not str or not _DIGEST.fullmatch(value):
            raise PilotAuthorityError(f"invalid LOCAL_POLICY commitment digest: {name}")

    attestation_ref = f"LOCAL_POLICY:{verified.policy_id}:{verified.inspector_id}"
    payload = {
        "schema_id": verified.schema_id,
        "authority_mode": "LOCAL_POLICY",
        "attestation_id": attestation_ref,
        "policy_id": verified.policy_id,
        "policy_sha256": verified.policy_sha256,
        "policy_path": str(policy.policy_path),
        "generation_id": verified.generation_id,
        "revision_id": verified.revision_id,
        "output_evidence_sha256": verified.output_evidence_sha256,
        "seal_sha256": verified.seal_sha256,
        "inspection_verdict": verified.inspection_verdict,
        "inspector_id": verified.inspector_id,
        "inspected_at": verified.inspected_at,
        "execution_identity_sha256": execution_identity_sha256,
        "build_authority_sha256": build_authority_sha256,
        "source_window_authorization_sha256": source_window_authorization_sha256,
        "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
    }
    return VerifiedPilotOutputAttestation(
        attestation_id=attestation_ref,
        digest=verified.attestation_sha256,
        payload=payload,
        envelope_bytes=canonical_bytes(payload),
        operational_release=None,  # type: ignore[arg-type]
        build_authority=None,  # type: ignore[arg-type]
        observed_output=verified,
        trust_config_sha256=policy.policy_sha256,
        expected_payload=dict(payload),
        _seal=_VERIFIED_OUTPUT_ATTESTATION_SEAL,
    )


def verify_actual_pilot_operational_authority(authorization: object) -> dict[str, object]:
    """Project a refreshed BUILD release plus separate signed output attestation (HARDWARE_SE or LOCAL_POLICY)."""
    from vip_fvs.local_policy_authority import (
        LocalPolicyOutputAttestation,
        assert_no_emergency_stop,
        load_pinned_local_policy_authority,
        verify_local_policy_output_attestation,
    )

    if type(authorization) is VerifiedPilotOperationalRelease and authorization.test_only:
        raise PilotAuthorityError("test-only operational proof cannot admit actual pilot output")

    # LOCAL_POLICY branch: sealed VerifiedPilotOutputAttestation carrying authority_mode == "LOCAL_POLICY"
    if (
        type(authorization) is VerifiedPilotOutputAttestation
        and authorization._seal is _VERIFIED_OUTPUT_ATTESTATION_SEAL
        and authorization.payload.get("authority_mode") == "LOCAL_POLICY"
    ):
        payload = authorization.payload
        observed = authorization.observed_output
        if type(observed) is not LocalPolicyOutputAttestation:
            raise PilotAuthorityError("LOCAL_POLICY output attestation object required")
        try:
            policy = load_pinned_local_policy_authority(
                payload["policy_path"], payload["policy_sha256"],
            )
            assert_no_emergency_stop(policy)
            verified_att = verify_local_policy_output_attestation(
                observed,
                policy,
                expected_generation_id=payload["generation_id"],
                expected_revision_id=payload["revision_id"],
                expected_output_evidence_sha256=payload["output_evidence_sha256"],
                expected_seal_sha256=payload["seal_sha256"],
            )
        except Exception as exc:
            raise PilotAuthorityError(f"LOCAL_POLICY operational authority invalid: {exc}") from exc
        if verified_att.attestation_sha256 != authorization.digest:
            raise PilotAuthorityError("LOCAL_POLICY output attestation digest mismatch")
        claims = {
            "authorization_digest": verified_att.attestation_sha256,
            "authorization_ref": payload["attestation_id"],
            "execution_identity_sha256": payload["execution_identity_sha256"],
            "build_authority_sha256": payload["build_authority_sha256"],
            "source_window_authorization_sha256": payload["source_window_authorization_sha256"],
            "runtime_representation_identity_sha256": payload["runtime_representation_identity_sha256"],
            "output_evidence_sha256": verified_att.output_evidence_sha256,
        }
        return MappingProxyType(claims)

    # Direct LocalPolicyOutputAttestation verification (outside video_persistence.py)
    if type(authorization) is LocalPolicyOutputAttestation:
        from vip_fvs.local_policy_authority import (
            LOCAL_POLICY_ATTESTATION_SCHEMA_ID,
            _ATTESTATION_SEAL,
            _attestation_core_digest,
        )
        if (
            authorization._seal is not _ATTESTATION_SEAL
            or authorization.schema_id != LOCAL_POLICY_ATTESTATION_SCHEMA_ID
            or authorization.authority_mode != "LOCAL_POLICY"
            or authorization.inspection_verdict != "PASS"
        ):
            raise PilotAuthorityError("LOCAL_POLICY output attestation is unsealed or inspection_verdict must be PASS")
        core = {
            "schema_id": authorization.schema_id,
            "authority_mode": authorization.authority_mode,
            "policy_id": authorization.policy_id,
            "policy_sha256": authorization.policy_sha256,
            "generation_id": authorization.generation_id,
            "revision_id": authorization.revision_id,
            "output_evidence_sha256": authorization.output_evidence_sha256,
            "seal_sha256": authorization.seal_sha256,
            "inspection_verdict": authorization.inspection_verdict,
            "inspector_id": authorization.inspector_id,
            "inspected_at": authorization.inspected_at,
        }
        if _attestation_core_digest(core) != authorization.attestation_sha256:
            raise PilotAuthorityError("LOCAL_POLICY output attestation digest mismatch")
        return MappingProxyType({
            "authority_mode": "LOCAL_POLICY",
            "authorization_digest": authorization.attestation_sha256,
            "authorization_ref": f"LOCAL_POLICY:{authorization.policy_id}:{authorization.inspector_id}",
            "policy_id": authorization.policy_id,
            "policy_sha256": authorization.policy_sha256,
            "generation_id": authorization.generation_id,
            "revision_id": authorization.revision_id,
            "output_evidence_sha256": authorization.output_evidence_sha256,
            "seal_sha256": authorization.seal_sha256,
            "inspection_verdict": authorization.inspection_verdict,
        })

    if type(authorization) is not VerifiedPilotOutputAttestation:
        raise PilotAuthorityError("verified actual-pilot output attestation required")
    proof = revalidate_pinned_pilot_output_attestation(authorization)
    release = proof.operational_release
    release_claims = verify_operational_release_snapshot(revalidate_pilot_operational_release(
        release, now=datetime.now().astimezone(),
    ))
    if release_claims["test_only"] is not False:
        raise PilotAuthorityError("test-only operational proof cannot admit actual pilot output")
    payload = proof.payload
    claims = {
        "authorization_digest": proof.digest,
        "authorization_ref": payload["attestation_id"],
        "execution_identity_sha256": release.payload["execution_identity_sha256"],
        "build_authority_sha256": release.payload["build_authority_sha256"],
        "source_window_authorization_sha256": release.payload["source_window_authorization_sha256"],
        "runtime_representation_identity_sha256": release.payload["runtime_representation_identity_sha256"],
        "output_evidence_sha256": payload["output_evidence_sha256"],
    }
    return MappingProxyType(claims)


def consume_operational_reservation(
    proof: object, *, reservation_dir: str,
) -> bool:
    """Consume the proof's exact durable run reservation once; failures are not refunded."""
    if type(proof) is not VerifiedPilotOperationalRelease:
        raise PilotAuthorityError("verified operational release proof required")
    projection = verify_operational_release_snapshot(proof)
    from vip_fvs.pilot_execution import consume_operational_reservation as consume

    try:
        return consume(projection, reservation_dir=reservation_dir)
    except Exception as exc:
        from vip_fvs.pilot_execution import PilotAttemptError

        if isinstance(exc, PilotAttemptError):
            raise PilotAuthorityError(str(exc)) from exc
        raise


@dataclass(frozen=True)
class PilotAuthority:
    """Validated immutable envelope; ``digest`` is of the canonical signed payload."""

    authority_id: str
    issuer_ref: str
    issuer_fingerprint: str
    issued_at: str
    expires_at: str
    status_ref: str
    operation: str
    denied_operations: tuple[str, ...]
    corpus: Mapping[str, Any]
    queries: Mapping[str, Any]
    runtime: Mapping[str, Any]
    index: Mapping[str, Any]
    limits: Mapping[str, Any]
    handling: Mapping[str, Any]
    digest: str
    run_budget: PilotRunBudget = field(repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _VERIFIED_AUTHORITY_SEAL:
            raise TypeError("PilotAuthority can only be issued by verify_pilot_authority")


@dataclass(frozen=True)
class _SigningPayload:
    values: Mapping[str, Any]

    def to_signing_bytes(self) -> bytes:
        return SIGNATURE_DOMAIN_PREFIX + canonical_bytes(dict(self.values))


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PilotAuthorityError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise PilotAuthorityError(f"invalid JSON constant: {value}")


def _text(value: Any, name: str) -> str:
    if type(value) is not str or not value or "\x00" in value:
        raise PilotAuthorityError(f"{name} must be non-empty text")
    return value


def _digest(value: Any, name: str) -> str:
    if type(value) is not str or not _DIGEST.fullmatch(value):
        raise PilotAuthorityError(f"{name} must be lowercase SHA-256 hex")
    return value


def _deep_freeze(value: Any) -> Any:
    if type(value) is dict:
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(_deep_freeze(item) for item in value)
    return value


def _deep_thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _deep_thaw(item) for key, item in value.items()}
    if type(value) in (tuple, list):
        return [_deep_thaw(item) for item in value]
    return value


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if type(value) is not dict or not value or any(type(k) is not str for k in value):
        raise PilotAuthorityError(f"{name} must be a non-empty object")
    return _deep_freeze(value)


def _parse(raw: bytes) -> tuple[dict[str, Any], bytes]:
    if type(raw) is not bytes:
        raise PilotAuthorityError("authority envelope must be bytes")
    try:
        doc = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object,
                         parse_constant=_reject_constant)
    except PilotAuthorityError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise PilotAuthorityError("invalid UTF-8 JSON authority envelope") from exc
    if type(doc) is not dict or set(doc) != {"algorithm", "payload", "signature"}:
        raise PilotAuthorityError("invalid authority envelope fields")
    if doc["algorithm"] != ALGORITHM:
        raise PilotAuthorityError("unsupported signature algorithm")
    payload = doc["payload"]
    if type(payload) is not dict or set(payload) != _PAYLOAD_FIELDS:
        raise PilotAuthorityError("invalid authority payload fields")
    sig = doc["signature"]
    if type(sig) is not str:
        raise PilotAuthorityError("signature must be base64 text")
    import base64
    try:
        signature = base64.b64decode(sig, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise PilotAuthorityError("invalid signature encoding") from exc
    if not signature:
        raise PilotAuthorityError("signature must be non-empty")
    if canonical_bytes(doc) != raw:
        raise PilotAuthorityError("authority envelope is not canonical JSON")
    return payload, signature


def _validate_payload(payload: dict[str, Any], now: str | datetime) -> None:
    if payload["schema_version"] != SCHEMA_VERSION:
        raise PilotAuthorityError("unsupported pilot authority schema")
    for name in ("authority_id", "issuer_ref", "status_ref"):
        _text(payload[name], name)
    _digest(payload["issuer_fingerprint"], "issuer_fingerprint")
    _text(payload["issued_at"], "issued_at")
    _text(payload["expires_at"], "expires_at")
    _text(payload["operation"], "operation")
    if payload["operation"] != "EXPLORATORY_REAL_PILOT":
        raise PilotAuthorityError("operation is not an exploratory real pilot")
    denied = payload["denied_operations"]
    required_denials = {"ORDINARY_ADMISSION", "PRODUCTION_USE", "EXPORT", "TRAINING"}
    if type(denied) is not list or any(type(v) is not str for v in denied) or not required_denials.issubset(denied) or len(set(denied)) != len(denied):
        raise PilotAuthorityError("denied_operations must include all prohibited uses")
    for name in ("corpus", "queries", "runtime", "index", "limits", "handling"):
        _mapping(payload[name], name)
    for section, keys in {
        "corpus": ("manifest_digest", "asset_scope_digest", "rights_evidence_digest", "group_split_digest"),
        "queries": ("manifest_digest", "crosswalk_digest", "ordered_judgments_digest", "ordered_pool_digest",
                    "query_sha256"),
        "runtime": ("representation_pair_digest", "model_inventory_digest", "processor_digest", "tokenizer_inventory_digest", "lock_digest", "package_set_digest", "code_identity_digest"),
        "index": ("point_generation_digest", "video_window_generation_digest", "schema_compatibility_digest",
                  "video_window_generation_id", "video_space_id", "video_profile_fingerprint",
                  "admission_receipt_sha256"),
    }.items():
        for key in keys:
            _digest(payload[section].get(key), f"{section}.{key}")
    for key in ("max_queries", "max_assets", "max_runtime_seconds"):
        value = payload["limits"].get(key)
        if type(value) is not int or value <= 0:
            raise PilotAuthorityError(f"limits.{key} must be a positive integer")
    _text(payload["handling"].get("retention_until"), "handling.retention_until")
    try:
        _parse_time(payload["handling"]["retention_until"])
    except (VerificationDenied, KeyError) as exc:
        raise PilotAuthorityError("handling.retention_until must be canonical UTC seconds") from exc
    recipients = payload["handling"].get("recipients")
    if type(recipients) is not list or not recipients or any(type(item) is not str or not item for item in recipients):
        raise PilotAuthorityError("handling.recipients must be a non-empty list of names")
    sources = payload["corpus"].get("source_sha256s")
    if (type(sources) is not list or not sources
            or any(not isinstance(item, str) or not _DIGEST.fullmatch(item) for item in sources)
            or len(sources) != len(set(sources))):
        raise PilotAuthorityError("corpus.source_sha256s must be a unique digest allowlist")
    if len(sources) > payload["limits"]["max_assets"]:
        raise PilotAuthorityError("corpus source allowlist exceeds limits.max_assets")
    windows = payload["index"].get("window_fingerprints")
    if (type(windows) is not list or not windows
            or any(not isinstance(item, str) or not _DIGEST.fullmatch(item) for item in windows)
            or len(windows) != len(set(windows))):
        raise PilotAuthorityError("index.window_fingerprints must be an ordered unique digest list")
    for name, value in (
        ("queries.query_sha256", payload["queries"].get("query_sha256")),
        ("index.video_window_generation_id", payload["index"].get("video_window_generation_id")),
        ("index.admission_receipt_sha256", payload["index"].get("admission_receipt_sha256")),
        ("index.video_space_id", payload["index"].get("video_space_id")),
        ("index.video_profile_fingerprint", payload["index"].get("video_profile_fingerprint")),
    ):
        _digest(value, name)
    # The frozen R228 query population is the one exact byte string committed by
    # query_sha256. Repeated invocations consume the separate max_queries budget.
    query_population = (payload["queries"]["query_sha256"],)
    if len(query_population) > payload["limits"]["max_queries"]:
        raise PilotAuthorityError("frozen query population exceeds limits.max_queries")
    _text(payload["index"].get("video_window_revision_id"), "index.video_window_revision_id")
    if _parse_time(payload["expires_at"]) <= _parse_time(payload["issued_at"]):
        raise PilotAuthorityError("expires_at must follow issued_at")
    try:
        if _parse_time(now) < _parse_time(payload["issued_at"]):
            raise PilotAuthorityError("authority is not yet valid")
        if _parse_time(now) >= _parse_time(payload["expires_at"]):
            raise PilotAuthorityError("authority expired")
    except VerificationDenied as exc:
        raise PilotAuthorityError(str(exc)) from exc


def verify_pilot_authority(
    envelope_bytes: bytes,
    *,
    expected_digest: str,
    trust_snapshot: PilotTrustSnapshot,
    now: str | datetime,
    expected_scope: Mapping[str, Mapping[str, Any]],
) -> PilotAuthority:
    """Verify the signed authority against independent digest, trust, status and scope.

    ``expected_digest`` and ``expected_scope`` must come from the caller's trusted
    release context, never from the envelope, request, or environment. The status
    snapshot is mandatory; absence of a production verifier/status fails closed.
    """
    try:
        _digest(expected_digest, "expected_digest")
        if not isinstance(trust_snapshot, PilotTrustSnapshot):
            raise PilotAuthorityUnavailable("explicit issuer trust snapshot is required")
        trust_store = trust_snapshot.trust_store
        if trust_store.verifier is None:
            raise PilotAuthorityUnavailable("production signature verifier is unavailable")
        payload, signature = _parse(envelope_bytes)
        _validate_payload(payload, now)
        digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
        if digest != expected_digest:
            raise PilotAuthorityError("authority digest does not match independent expected digest")
        if not isinstance(expected_scope, Mapping) or set(expected_scope) != {"corpus", "queries", "runtime", "index"}:
            raise PilotAuthorityError("expected_scope must pin corpus, queries, runtime, and index exactly")
        for section in ("corpus", "queries", "runtime", "index"):
            expected = expected_scope.get(section) if isinstance(expected_scope, Mapping) else None
            if type(expected) is not dict or dict(payload[section]) != expected:
                raise PilotAuthorityError(f"{section} scope mismatch")
        grant_payload = _SigningPayload(payload)
        anchor = trust_store.anchors.get(payload["issuer_ref"])
        if anchor is None:
            raise PilotAuthorityError("unknown issuer")
        # Reuse source-authority fingerprint/anchor and signature semantics.
        source_payload = type("PilotSigningAdapter", (), {
            "issuer_ref": payload["issuer_ref"],
            "issuer_fingerprint": payload["issuer_fingerprint"],
            "to_signing_bytes": grant_payload.to_signing_bytes,
        })()
        anchor = resolve_anchor(source_payload, trust_store)
        status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
        if not isinstance(status, IssuerStatus):
            raise PilotAuthorityUnavailable("current issuer status is unavailable")
        if (status.issuer_ref != payload["issuer_ref"] or status.fingerprint != payload["issuer_fingerprint"]
                or status.status_ref != payload["status_ref"] or status.status != "ACTIVE"):
            raise PilotAuthorityError("issuer is not currently active for this authority")
        try:
            if _parse_time(status.checked_at) > _parse_time(now):
                raise PilotAuthorityError("issuer status snapshot is from the future")
        except VerificationDenied as exc:
            raise PilotAuthorityError(str(exc)) from exc
        verify_signature(trust_store.verifier, anchor, source_payload, signature)
        with _RUN_BUDGETS_LOCK:
            run_budget = _RUN_BUDGETS.get(digest)
            if run_budget is None:
                run_budget = PilotRunBudget(
                    payload["authority_id"], digest, payload["limits"],
                    payload["queries"]["query_sha256"], tuple(payload["corpus"]["source_sha256s"]),
                    _seal=PilotRunBudget._SEAL,
                )
                _RUN_BUDGETS[digest] = run_budget
            elif (run_budget.authority_id != payload["authority_id"]
                  or dict(run_budget.limits) != payload["limits"]
                  or run_budget.query_sha256 != payload["queries"]["query_sha256"]):
                raise PilotAuthorityError("existing run budget does not match verified authority")
        return PilotAuthority(
            authority_id=payload["authority_id"], issuer_ref=payload["issuer_ref"],
            issuer_fingerprint=payload["issuer_fingerprint"], issued_at=payload["issued_at"],
            expires_at=payload["expires_at"], status_ref=payload["status_ref"],
            operation=payload["operation"], denied_operations=tuple(payload["denied_operations"]),
            corpus=_mapping(payload["corpus"], "corpus"), queries=_mapping(payload["queries"], "queries"),
            runtime=_mapping(payload["runtime"], "runtime"), index=_mapping(payload["index"], "index"),
            limits=_mapping(payload["limits"], "limits"), handling=_mapping(payload["handling"], "handling"),
            digest=digest, run_budget=run_budget, _seal=_VERIFIED_AUTHORITY_SEAL,
        )
    except PilotAuthorityUnavailable:
        raise
    except PilotAuthorityError:
        raise
    except (VerificationDenied, KeyError, TypeError, ValueError) as exc:
        raise PilotAuthorityError("pilot authority verification failed closed") from exc


def _phase_payload(envelope_bytes: bytes, expected_digest: str, trust_snapshot: PilotTrustSnapshot,
                   now: str | datetime, *, phase: str) -> tuple[dict[str, Any], str]:
    if type(envelope_bytes) is not bytes or not _DIGEST.fullmatch(expected_digest or ""):
        raise PilotAuthorityError("pilot phase envelope and independent digest are required")
    if not isinstance(trust_snapshot, PilotTrustSnapshot) or trust_snapshot.trust_store.verifier is None:
        raise PilotAuthorityUnavailable("production signature verifier and issuer status are required")
    try:
        doc = json.loads(envelope_bytes.decode("utf-8", "strict"), object_pairs_hook=_object,
                         parse_constant=_reject_constant)
        if type(doc) is not dict or set(doc) != {"algorithm", "payload", "signature"}:
            raise PilotAuthorityError("pilot phase envelope fields are invalid")
        if doc["algorithm"] != ALGORITHM or canonical_bytes(doc) != envelope_bytes:
            raise PilotAuthorityError("pilot phase envelope is not canonical")
        payload = doc["payload"]
        if type(payload) is not dict:
            raise PilotAuthorityError("pilot phase payload is invalid")
        base = {"schema_version", "phase", "authority_id", "issuer_ref", "issuer_fingerprint",
                "issued_at", "expires_at", "status_ref", "operation", "corpus", "sampling",
                "representation", "planned_index", "queries", "limits", "handling"}
        extra = ({"build_authority_sha256", "pilot_admission_receipt_sha256", "artifact_inventory",
                  "sealed_index"} if phase == "RETRIEVAL" else set())
        if set(payload) != base | extra or payload.get("phase") != phase:
            raise PilotAuthorityError("pilot phase payload fields or phase are invalid")
        if payload.get("schema_version") != PILOT_PHASE_SCHEMA_VERSION:
            raise PilotAuthorityError("pilot phase schema is unsupported")
        for name in ("authority_id", "issuer_ref", "issued_at", "expires_at", "status_ref", "operation"):
            _text(payload.get(name), name)
        _digest(payload.get("issuer_fingerprint"), "issuer_fingerprint")
        if payload["operation"] != f"PILOT_{phase}":
            raise PilotAuthorityError("pilot phase operation mismatch")
        for key in ("corpus", "sampling", "representation", "planned_index", "queries", "limits", "handling"):
            _mapping(payload.get(key), key)
        exact_sections = {
            "corpus": {"assets", "declared_inventory_sha256", "rights_evidence_digest"},
            "sampling": {"window_construction_id", "sampling_policy_id", "sampling_policy_version"},
            "representation": {"profile_fingerprint", "technical_identity_sha256"},
            "planned_index": {"identity", "window_fingerprints"},
            "queries": {"query_sha256"},
            "limits": {"max_assets", "max_windows", "max_queries", "max_runtime_seconds"},
            "handling": {"retention_until", "recipients"},
        }
        for section, fields in exact_sections.items():
            if set(payload[section]) != fields:
                raise PilotAuthorityError(f"pilot phase {section} fields are not closed")
        _digest(payload["corpus"]["declared_inventory_sha256"], "declared_inventory_sha256")
        _digest(payload["corpus"]["rights_evidence_digest"], "rights_evidence_digest")
        assets = payload["corpus"]["assets"]
        if (type(assets) is not list or not assets
                or any(type(item) is not dict or set(item) != {"source_sha256", "source_revision_id", "authorization_ref"}
                       or not _DIGEST.fullmatch(item.get("source_sha256", ""))
                       or type(item.get("source_revision_id")) is not str or not item["source_revision_id"]
                       or type(item.get("authorization_ref")) is not str or not item["authorization_ref"]
                       for item in assets)):
            raise PilotAuthorityError("pilot phase exact asset/revision scope is invalid")
        if len({(item["source_sha256"], item["source_revision_id"]) for item in assets}) != len(assets):
            raise PilotAuthorityError("pilot phase exact asset/revision scope is duplicated")
        for section, key in (("representation", "profile_fingerprint"), ("queries", "query_sha256")):
            _digest(payload[section][key], f"{section}.{key}")
        _digest(payload["representation"]["technical_identity_sha256"],
                "representation.technical_identity_sha256")
        sampling = payload["sampling"]
        for key in ("window_construction_id", "sampling_policy_id"):
            _text(sampling[key], f"sampling.{key}")
        if type(sampling["sampling_policy_version"]) is not int or sampling["sampling_policy_version"] < 1:
            raise PilotAuthorityError("pilot sampling policy version is invalid")
        windows = payload["planned_index"]["window_fingerprints"]
        if (type(windows) is not list or not windows
                or any(type(value) is not str or not _DIGEST.fullmatch(value) for value in windows)
                or len(windows) != len(set(windows))):
            raise PilotAuthorityError("pilot expected window coverage is invalid")
        _mapping(payload["planned_index"].get("identity"), "planned_index.identity")
        if set(payload["planned_index"]["identity"]) != {
            "generation_id", "revision_id", "space_id", "policy_id", "declared_inventory_sha256",
            "expected_coverage_sha256",
        }:
            raise PilotAuthorityError("planned index identity fields are not closed")
        for key in ("generation_id", "space_id", "policy_id", "declared_inventory_sha256",
                    "expected_coverage_sha256"):
            _digest(payload["planned_index"]["identity"][key], f"planned_index.identity.{key}")
        _text(payload["planned_index"]["identity"]["revision_id"], "planned_index.identity.revision_id")
        _text(payload["handling"]["retention_until"], "handling.retention_until")
        recipients = payload["handling"]["recipients"]
        if type(recipients) is not list or not recipients or any(type(item) is not str or not item for item in recipients):
            raise PilotAuthorityError("pilot handling recipients are invalid")
        for key in ("max_assets", "max_windows", "max_queries", "max_runtime_seconds"):
            if type(payload["limits"].get(key)) is not int or payload["limits"][key] <= 0:
                raise PilotAuthorityError(f"pilot phase limits.{key} must be a positive integer")
        if (payload["limits"]["max_assets"] < len(assets)
                or payload["limits"]["max_windows"] < len(windows)):
            raise PilotAuthorityError("pilot phase signed resource ceiling is below its frozen scope")
        if phase == "BUILD":
            forbidden = {"seal", "artifact", "admission_receipt", "post_build"}
            if any(any(token in str(key).lower() for token in forbidden)
                   for section in ("corpus", "sampling", "representation", "planned_index", "queries", "limits", "handling")
                   for key in payload[section]):
                raise PilotAuthorityError("build authority cannot commit to future artifacts")
        else:
            _digest(payload.get("build_authority_sha256"), "build_authority_sha256")
            _digest(payload.get("pilot_admission_receipt_sha256"), "pilot_admission_receipt_sha256")
            inventory = _mapping(payload.get("artifact_inventory"), "artifact_inventory")
            if set(inventory) != {"manifest", "database", "vectors", "seal"}:
                raise PilotAuthorityError("pilot artifact inventory fields are not closed")
            for key, value in inventory.items():
                _digest(value, f"artifact_inventory.{key}")
            sealed = _mapping(payload.get("sealed_index"), "sealed_index")
            if set(sealed) != set(payload["planned_index"]["identity"]) | {"immutable_manifest_sha256"}:
                raise PilotAuthorityError("sealed index fields are not closed")
            for key, value in payload["planned_index"]["identity"].items():
                if sealed[key] != value:
                    raise PilotAuthorityError("sealed index differs from planned index identity")
            _digest(sealed["immutable_manifest_sha256"], "sealed_index.immutable_manifest_sha256")
        digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
        if digest != expected_digest:
            raise PilotAuthorityError("pilot phase digest differs from independent commitment")
        signature = __import__("base64").b64decode(doc["signature"], validate=True)
        anchor = trust_snapshot.trust_store.anchors.get(payload["issuer_ref"])
        if anchor is None:
            raise PilotAuthorityError("unknown pilot phase issuer")
        status = trust_snapshot.issuer_status.get(payload["issuer_ref"])
        if (not isinstance(status, IssuerStatus) or status.fingerprint != payload["issuer_fingerprint"]
                or status.status_ref != payload["status_ref"] or status.status != "ACTIVE"):
            raise PilotAuthorityError("pilot phase issuer is not active")
        if _parse_time(status.checked_at) > _parse_time(now):
            raise PilotAuthorityError("pilot phase issuer status is from the future")
        source_payload = type("PilotPhaseSigningAdapter", (), {
            "issuer_ref": payload["issuer_ref"], "issuer_fingerprint": payload["issuer_fingerprint"],
            "to_signing_bytes": lambda _self: PILOT_PHASE_SIGNATURE_DOMAIN + canonical_bytes(payload),
        })()
        anchor = resolve_anchor(source_payload, trust_snapshot.trust_store)
        verify_signature(trust_snapshot.trust_store.verifier, anchor, source_payload, signature)
        if _parse_time(payload["issued_at"]) > _parse_time(now) or _parse_time(payload["expires_at"]) <= _parse_time(now):
            raise PilotAuthorityError("pilot phase authority is not currently valid")
        return payload, digest
    except PilotAuthorityError:
        raise
    except (VerificationDenied, KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotAuthorityError("pilot phase authority verification failed closed") from exc


def verify_pilot_build_authority(envelope_bytes: bytes, *, expected_digest: str,
                                 trust_snapshot: PilotTrustSnapshot, now: str | datetime,
                                 expected_payload: Mapping[str, Any]) -> PilotBuildAuthority:
    payload, digest = _phase_payload(envelope_bytes, expected_digest, trust_snapshot, now, phase="BUILD")
    if dict(expected_payload) != payload:
        raise PilotAuthorityError("pilot build authority differs from independent expected payload")
    # R231/R232 phase authorities share the existing R230 accounting primitive.
    # The BUILD digest is the run key, so later RETRIEVAL signatures cannot reset it.
    run_key = f"pilot-phase:{digest}"
    with _RUN_BUDGETS_LOCK:
        run_budget = _RUN_BUDGETS.get(run_key)
        if run_budget is None:
            limits = payload["limits"]
            run_budget = PilotRunBudget(
                payload["authority_id"], digest, limits, payload["queries"]["query_sha256"],
                tuple(item["source_sha256"] for item in payload["corpus"]["assets"]),
                _seal=PilotRunBudget._SEAL,
            )
            _RUN_BUDGETS[run_key] = run_budget
        elif (run_budget.authority_id != payload["authority_id"]
              or dict(run_budget.limits) != payload["limits"]
              or run_budget.query_sha256 != payload["queries"]["query_sha256"]):
            raise PilotAuthorityError("existing phase run budget differs from BUILD authority")
    return PilotBuildAuthority(payload["authority_id"], digest, _deep_freeze(payload), run_budget,
                               _seal=_VERIFIED_AUTHORITY_SEAL, test_only=True,
                               envelope_bytes=envelope_bytes,
                               expected_payload=_deep_freeze(dict(expected_payload)))


def verify_pinned_pilot_build_authority(
    envelope_bytes: bytes, *, expected_digest: str, expected_payload: Mapping[str, Any],
    operational_release: VerifiedPilotOperationalRelease, now: str | datetime,
) -> PilotBuildAuthority:
    """Verify BUILD phase authority under the explicit root-pinned BUILD role."""
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
        require_pinned_operational_role,
    )

    if (type(operational_release) is not VerifiedPilotOperationalRelease
            or operational_release._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL):
        raise PilotAuthorityError("pinned BUILD phase requires a verified operational release")
    if operational_release.test_only:
        raise PilotAuthorityError("test-only operational release cannot establish BUILD authority")
    release = revalidate_pilot_operational_release(operational_release, now=now)
    config = load_pinned_operational_trust_config()
    if (type(config) is not VerifiedOperationalTrustConfig
            or config.parsed.config_sha256 != release.trust_config_sha256):
        raise PilotAuthorityUnavailable("pinned operational trust configuration changed")
    require_pinned_operational_role(config, "BUILD")
    status = release.current_status
    if not isinstance(status, IssuerStatus):
        raise PilotAuthorityUnavailable("current release-bound issuer status is unavailable")
    snapshot = PilotTrustSnapshot(config.trust_store, {status.issuer_ref: status}, config.parsed.config_sha256)
    verified = verify_pilot_build_authority(
        envelope_bytes, expected_digest=expected_digest, trust_snapshot=snapshot,
        now=now, expected_payload=expected_payload,
    )
    if (status.issuer_ref != verified.payload.get("issuer_ref")
            or release.payload.get("operation") != "BUILD"
            or release.payload.get("build_authority_sha256") != verified.digest):
        raise PilotAuthorityError("operational release does not bind this BUILD phase authority")
    return PilotBuildAuthority(
        verified.authority_id, verified.digest, verified.payload, verified.run_budget,
        _seal=_VERIFIED_AUTHORITY_SEAL, test_only=False,
        trust_config_sha256=config.parsed.config_sha256,
        envelope_bytes=envelope_bytes, expected_payload=_deep_freeze(dict(expected_payload)),
        operational_release=release,
    )


def revalidate_pinned_pilot_build_authority(
    authority: PilotBuildAuthority, *, now: str | datetime | None = None,
) -> PilotBuildAuthority:
    """Refresh BUILD release status, role and retained phase signature."""
    if (type(authority) is not PilotBuildAuthority or authority._seal is not _VERIFIED_AUTHORITY_SEAL
            or authority.test_only or type(authority.envelope_bytes) is not bytes
            or not isinstance(authority.expected_payload, Mapping)
            or type(authority.operational_release) is not VerifiedPilotOperationalRelease):
        raise PilotAuthorityError("pinned BUILD phase proof required")
    if now is None:
        now = datetime.now().astimezone()
    refreshed = verify_pinned_pilot_build_authority(
        authority.envelope_bytes, expected_digest=authority.digest,
        expected_payload=_plain_authority_value(authority.expected_payload),
        operational_release=authority.operational_release, now=now,
    )
    if (refreshed.digest != authority.digest or refreshed.run_budget is not authority.run_budget
            or refreshed.trust_config_sha256 != authority.trust_config_sha256):
        raise PilotAuthorityError("pinned BUILD phase authority changed during refresh")
    return refreshed


def verify_pilot_retrieval_authority(envelope_bytes: bytes, *, expected_digest: str,
                                     trust_snapshot: PilotTrustSnapshot, now: str | datetime,
                                     expected_payload: Mapping[str, Any],
                                     build_authority: PilotBuildAuthority) -> PilotRetrievalAuthority:
    payload, digest = _phase_payload(envelope_bytes, expected_digest, trust_snapshot, now, phase="RETRIEVAL")
    if type(build_authority) is not PilotBuildAuthority or payload.get("build_authority_sha256") != build_authority.digest:
        raise PilotAuthorityError("pilot retrieval authority references another build")
    base_sections = ("corpus", "sampling", "representation", "planned_index", "queries", "limits", "handling")
    if any(canonical_bytes(payload[key]) != canonical_bytes(_plain_authority_value(build_authority.payload[key]))
           for key in base_sections):
        raise PilotAuthorityError("pilot retrieval authority widens or changes build scope")
    if dict(expected_payload) != payload:
        raise PilotAuthorityError("pilot retrieval authority differs from independent expected payload")
    if build_authority.run_budget.authority_sha256 != build_authority.digest:
        raise PilotAuthorityError("pilot build run budget is not bound to its authority")
    return PilotRetrievalAuthority(payload["authority_id"], digest, build_authority.digest,
                                   _deep_freeze(payload), build_authority, build_authority.run_budget,
                                   _seal=_VERIFIED_AUTHORITY_SEAL, test_only=True,
                                   envelope_bytes=envelope_bytes, expected_payload=_deep_freeze(dict(expected_payload)))


def verify_pinned_pilot_retrieval_authority(
    envelope_bytes: bytes, *, expected_digest: str, expected_payload: Mapping[str, Any],
    build_authority: PilotBuildAuthority, operational_release: VerifiedPilotOperationalRelease,
    now: str | datetime,
) -> PilotRetrievalAuthority:
    """Verify RETRIEVAL under its explicit role in the root-pinned local config.

    Caller-supplied PilotTrustSnapshot proofs remain test-only. Status is reused
    only after it has been refreshed through the exact release/attempt-bound
    status path, and the RETRIEVAL phase signature is separately checked under
    the same pinned issuer and explicit role grant.
    """
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
        require_pinned_operational_role,
    )

    if (type(build_authority) is not PilotBuildAuthority
            or build_authority._seal is not _VERIFIED_AUTHORITY_SEAL
            or type(operational_release) is not VerifiedPilotOperationalRelease
            or operational_release._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL):
        raise PilotAuthorityError("pinned retrieval requires verifier-issued BUILD and release proofs")
    if operational_release.test_only or build_authority.test_only:
        raise PilotAuthorityError("test-only operational proof cannot authorize retrieval")
    current_release = revalidate_pilot_operational_release(operational_release, now=now)
    if (current_release.payload.get("operation") != "BUILD"
            or current_release.payload.get("build_authority_sha256") != build_authority.digest):
        raise PilotAuthorityError("operational BUILD release does not match retrieval BUILD authority")
    config = load_pinned_operational_trust_config()
    if (type(config) is not VerifiedOperationalTrustConfig
            or config.parsed.config_sha256 != current_release.trust_config_sha256):
        raise PilotAuthorityUnavailable("pinned operational trust configuration changed")
    require_pinned_operational_role(config, "RETRIEVAL")
    status = current_release.current_status
    if not isinstance(status, IssuerStatus):
        raise PilotAuthorityUnavailable("current release-bound issuer status is unavailable")
    snapshot = PilotTrustSnapshot(
        config.trust_store, {status.issuer_ref: status}, config.parsed.config_sha256,
    )
    verified = verify_pilot_retrieval_authority(
        envelope_bytes, expected_digest=expected_digest, trust_snapshot=snapshot,
        now=now, expected_payload=expected_payload, build_authority=build_authority,
    )
    if status.issuer_ref != verified.payload.get("issuer_ref"):
        raise PilotAuthorityError("retrieval phase issuer differs from pinned release status")
    return PilotRetrievalAuthority(
        verified.authority_id, verified.digest, verified.build_authority_sha256, verified.payload,
        verified.build_authority, verified.run_budget, _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False, trust_config_sha256=config.parsed.config_sha256,
        envelope_bytes=envelope_bytes, expected_payload=_deep_freeze(dict(expected_payload)),
        operational_release=current_release,
    )


def revalidate_pinned_pilot_retrieval_authority(
    authority: PilotRetrievalAuthority, *, now: str | datetime | None = None,
) -> PilotRetrievalAuthority:
    """Refresh release status, config role and the exact retained RETRIEVAL signature."""
    if (type(authority) is not PilotRetrievalAuthority or authority._seal is not _VERIFIED_AUTHORITY_SEAL
            or authority.test_only or type(authority.envelope_bytes) is not bytes
            or not isinstance(authority.expected_payload, Mapping)
            or type(authority.operational_release) is not VerifiedPilotOperationalRelease):
        raise PilotAuthorityError("pinned retrieval proof required")
    if now is None:
        now = datetime.now().astimezone()
    refreshed = verify_pinned_pilot_retrieval_authority(
        authority.envelope_bytes, expected_digest=authority.digest,
        expected_payload=_plain_authority_value(authority.expected_payload),
        build_authority=authority.build_authority,
        operational_release=authority.operational_release, now=now,
    )
    if (refreshed.digest != authority.digest
            or refreshed.build_authority is not authority.build_authority
            or refreshed.run_budget is not authority.run_budget
            or refreshed.trust_config_sha256 != authority.trust_config_sha256):
        raise PilotAuthorityError("pinned retrieval authority changed during refresh")
    return refreshed


def verify_pinned_pilot_output_attestation(
    envelope_bytes: bytes, *, expected_digest: str, expected_payload: Mapping[str, Any],
    operational_release: VerifiedPilotOperationalRelease, build_authority: PilotBuildAuthority,
    observed_output: object, now: str | datetime,
) -> VerifiedPilotOutputAttestation:
    """Verify a separate output attestation using only pinned trust and its explicit role."""
    from vip_fvs.pilot_output_evidence import ObservedPilotBuildOutput, _OBSERVATION_SEAL
    from vip_fvs.pilot_trust_config import (
        VerifiedOperationalTrustConfig, load_pinned_operational_trust_config,
        require_pinned_operational_role,
    )

    if (type(observed_output) is not ObservedPilotBuildOutput
            or observed_output._seal is not _OBSERVATION_SEAL):
        raise PilotAuthorityError("independently observed completed BUILD output is required")
    if (type(operational_release) is not VerifiedPilotOperationalRelease
            or operational_release._seal is not _VERIFIED_OPERATIONAL_RELEASE_SEAL
            or type(build_authority) is not PilotBuildAuthority
            or build_authority._seal is not _VERIFIED_AUTHORITY_SEAL):
        raise PilotAuthorityError("verified BUILD and operational release proofs are required")
    if operational_release.test_only:
        raise PilotAuthorityError("test-only operational proof cannot attest actual pilot output")
    current_release = revalidate_pilot_operational_release(operational_release, now=now)
    if (current_release.payload.get("operation") != "BUILD"
            or current_release.payload.get("build_authority_sha256") != build_authority.digest):
        raise PilotAuthorityError("output attestation release does not match verified BUILD")
    build_payload = build_authority.payload
    checkpoint = observed_output.execution_checkpoint
    if (not _DIGEST.fullmatch(observed_output.execution_checkpoint_sha256 or "")
            or not isinstance(checkpoint, Mapping)
            or checkpoint.get("phase_state") != "BUILD_COMPLETED"):
        raise PilotAuthorityError("independently verified completed BUILD checkpoint is required")
    resource_ceilings = current_release.payload["resource_ceilings"]
    telemetry = checkpoint.get("stage_c_telemetry")
    checkpoint_budget = checkpoint.get("budget_snapshot")
    observed_inputs = (telemetry.get("image_inputs"), telemetry.get("video_inputs"),
                       telemetry.get("text_inputs")) if isinstance(telemetry, Mapping) else ()
    if (not isinstance(telemetry, Mapping) or not isinstance(checkpoint_budget, Mapping)
            or len(observed_inputs) != 3
            or any(type(value) is not int or value < 0 for value in observed_inputs)
            or checkpoint.get("release_sha256") != current_release.digest
            or checkpoint.get("build_authority_sha256") != build_authority.digest
            or checkpoint.get("attempt_id") != current_release.payload["attempt_id"]
            or checkpoint.get("reservation_id") != current_release.payload["reservation_id"]
            or checkpoint.get("workload_sha256") != current_release.payload["workload_sha256"]
            or checkpoint.get("execution_identity_sha256") != current_release.payload["execution_identity_sha256"]
            or checkpoint.get("runtime_representation_identity_sha256")
                != current_release.payload["runtime_representation_identity_sha256"]
            or checkpoint.get("source_window_manifest_sha256")
                != current_release.payload["source_window_authorization_sha256"]
            or tuple(checkpoint.get("ordered_window_fingerprints", ()))
                != tuple(build_authority.payload["planned_index"]["window_fingerprints"])
            or dict(checkpoint.get("resource_ceilings", {})) != dict(resource_ceilings)
            or checkpoint_budget.get("authority_sha256") != build_authority.digest
            or checkpoint_budget.get("window_count") != len(build_authority.payload["planned_index"]["window_fingerprints"])
            or checkpoint_budget.get("query_invocations") != 0
            or telemetry.get("model_loads") != 1 or telemetry.get("is_test_double") is not False
            or telemetry.get("terminal_stopped") is not False or telemetry.get("stop_reason") is not None
            or sum(observed_inputs) > resource_ceilings["max_encoded_inputs"]):
        raise PilotAuthorityError("completed BUILD checkpoint does not match operational authority")
    # Re-open the original attempt, consumed reservation, immutable checkpoint
    # and sealed artifacts immediately before accepting the independent signature.
    try:
        from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output
        refreshed_observation = inspect_sealed_pilot_build_output(
            observed_output.revision_paths, generation_id=observed_output.generation_id,
            revision_id=observed_output.revision_id,
            execution_evidence_dir=observed_output.execution_evidence_dir,
            attempt_id=checkpoint["attempt_id"],
            expected_checkpoint_sha256=observed_output.execution_checkpoint_sha256,
        )
    except Exception as exc:
        raise PilotAuthorityError("completed BUILD evidence changed during verification") from exc
    if (refreshed_observation.execution_output_evidence_sha256
            != observed_output.execution_output_evidence_sha256
            or refreshed_observation.execution_checkpoint_sha256 != observed_output.execution_checkpoint_sha256):
        raise PilotAuthorityError("completed BUILD evidence changed during verification")
    planned = build_payload.get("planned_index")
    planned_identity = planned.get("identity") if isinstance(planned, Mapping) else None
    phase_assets = build_payload.get("corpus", {}).get("assets", ())
    output_assets = tuple(sorted(observed_output.assets))
    expected_assets = tuple(sorted((
        item["source_sha256"], item["source_revision_id"], item["authorization_ref"],
    ) for item in phase_assets))
    if (not isinstance(planned_identity, Mapping)
            or (observed_output.generation_id, observed_output.revision_id, observed_output.space_id,
                observed_output.policy_id, observed_output.declared_inventory_sha256,
                observed_output.expected_coverage_sha256)
            != (planned_identity.get("generation_id"), planned_identity.get("revision_id"),
                planned_identity.get("space_id"), planned_identity.get("policy_id"),
                planned_identity.get("declared_inventory_sha256"), planned_identity.get("expected_coverage_sha256"))
            or observed_output.window_fingerprints != tuple(planned["window_fingerprints"])
            or output_assets != expected_assets
            or observed_output.runtime_identity != build_payload.get("representation", {}).get("profile_fingerprint")
            or tuple(sorted({item["authorization_ref"] for item in phase_assets}))
            != tuple(sorted(current_release.payload["authorization_refs"]))):
        raise PilotAuthorityError("observed output does not match the signed BUILD phase scope")
    config = load_pinned_operational_trust_config()
    if (type(config) is not VerifiedOperationalTrustConfig
            or config.parsed.config_sha256 != current_release.trust_config_sha256):
        raise PilotAuthorityUnavailable("pinned operational trust configuration changed")
    require_pinned_operational_role(config, "OUTPUT_ATTESTATION")
    if type(envelope_bytes) is not bytes or not _DIGEST.fullmatch(expected_digest or ""):
        raise PilotAuthorityError("output attestation envelope and independent digest are required")
    try:
        document = json.loads(envelope_bytes.decode("utf-8", "strict"), object_pairs_hook=_object,
                              parse_constant=_reject_constant)
        if (type(document) is not dict or set(document) != {"algorithm", "payload", "signature"}
                or document["algorithm"] != ALGORITHM or canonical_bytes(document) != envelope_bytes):
            raise PilotAuthorityError("output attestation envelope is invalid")
        payload = document["payload"]
        if type(payload) is not dict or set(payload) != _PILOT_OUTPUT_ATTESTATION_FIELDS:
            raise PilotAuthorityError("output attestation fields are not closed")
        if payload.get("schema_id") != PILOT_OUTPUT_ATTESTATION_SCHEMA:
            raise PilotAuthorityError("unsupported output attestation schema")
        if dict(expected_payload) != payload:
            raise PilotAuthorityError("output attestation differs from independent expected claims")
        digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
        if digest != expected_digest:
            raise PilotAuthorityError("output attestation digest mismatch")
        release_payload = current_release.payload
        required = {
            "issuer_ref": config.parsed.issuer_ref,
            "issuer_fingerprint": config.parsed.fingerprint_sha256,
            "status_ref": (current_release.current_status.status_ref
                           if current_release.current_status is not None else None),
            "release_sha256": current_release.digest,
            "build_authority_sha256": build_authority.digest,
            "attempt_id": release_payload["attempt_id"],
            "workload_sha256": release_payload["workload_sha256"],
            "reservation_id": release_payload["reservation_id"],
            "output_evidence_sha256": observed_output.execution_output_evidence_sha256,
            "build_checkpoint_sha256": observed_output.execution_checkpoint_sha256,
            "verification_result": "VERIFIED",
        }
        if any(payload.get(key) != value for key, value in required.items()):
            raise PilotAuthorityError("output attestation does not match the observed BUILD output")
        _text(payload.get("attestation_id"), "attestation_id")
        issued, expires = _parse_time(payload.get("issued_at")), _parse_time(payload.get("expires_at"))
        current = _parse_time(now)
        if (issued > current or expires <= current or expires <= issued
                or issued < _parse_time(config.parsed.effective_at)
                or expires > _parse_time(config.parsed.expires_at)):
            raise PilotAuthorityError("output attestation is outside current validity")
        status = current_release.current_status
        if (not isinstance(status, IssuerStatus) or status.status != "ACTIVE"
                or status.expires_at is None or _parse_time(status.expires_at) <= current):
            raise PilotAuthorityUnavailable("current output attestation issuer status is unavailable")
        signature = __import__("base64").b64decode(document["signature"], validate=True)
        anchor = config.trust_store.anchors.get(payload["issuer_ref"])
        if anchor is None:
            raise PilotAuthorityError("unknown output attestation issuer")
        source_payload = type("PilotOutputAttestationSigningAdapter", (), {
            "issuer_ref": payload["issuer_ref"],
            "issuer_fingerprint": payload["issuer_fingerprint"],
            "to_signing_bytes": lambda _self: PILOT_OUTPUT_ATTESTATION_DOMAIN + canonical_bytes(payload),
        })()
        anchor = resolve_anchor(source_payload, config.trust_store)
        verify_signature(config.trust_store.verifier, anchor, source_payload, signature)
    except PilotAuthorityError:
        raise
    except (VerificationDenied, KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotAuthorityError("output attestation verification failed closed") from exc
    return VerifiedPilotOutputAttestation(
        payload["attestation_id"], digest, _deep_freeze(payload), envelope_bytes,
        current_release, build_authority, observed_output, config.parsed.config_sha256,
        _deep_freeze(dict(expected_payload)),
        _seal=_VERIFIED_OUTPUT_ATTESTATION_SEAL,
    )


def revalidate_pinned_pilot_output_attestation(
    proof: VerifiedPilotOutputAttestation, *, now: str | datetime | None = None,
) -> VerifiedPilotOutputAttestation:
    """Refresh release status, role and the retained independent output signature."""
    if (type(proof) is not VerifiedPilotOutputAttestation
            or proof._seal is not _VERIFIED_OUTPUT_ATTESTATION_SEAL):
        raise PilotAuthorityError("verified output attestation required")
    if now is None:
        now = datetime.now().astimezone()
    try:
        from vip_fvs.pilot_output_evidence import inspect_sealed_pilot_build_output
        observation = proof.observed_output
        current_observation = inspect_sealed_pilot_build_output(
            observation.revision_paths, generation_id=observation.generation_id,
            revision_id=observation.revision_id,
            execution_evidence_dir=observation.execution_evidence_dir,
            attempt_id=proof.operational_release.payload["attempt_id"],
            expected_checkpoint_sha256=observation.execution_checkpoint_sha256,
        )
    except Exception as exc:
        raise PilotAuthorityError("completed BUILD evidence is no longer valid") from exc
    refreshed = verify_pinned_pilot_output_attestation(
        proof.envelope_bytes, expected_digest=proof.digest,
        expected_payload=_plain_authority_value(proof.expected_payload),
        operational_release=proof.operational_release,
        build_authority=proof.build_authority,
        observed_output=current_observation, now=now,
    )
    if (refreshed.digest != proof.digest
            or refreshed.trust_config_sha256 != proof.trust_config_sha256):
        raise PilotAuthorityError("output attestation changed during refresh")
    return refreshed


def _plain_authority_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _plain_authority_value(item) for key, item in value.items()}
    if type(value) in (list, tuple):
        return [_plain_authority_value(item) for item in value]
    return value


def resolve_pilot_authority_mode(
    mode: object,
    *,
    has_local_policy_inputs: bool = False,
    has_hardware_se_inputs: bool = False,
) -> str:
    """Select explicit authority mode (LOCAL_POLICY or HARDWARE_SE) without fallback."""
    from vip_fvs.local_policy_authority import resolve_authority_mode

    return resolve_authority_mode(
        mode,
        has_local_policy_inputs=has_local_policy_inputs,
        has_hardware_se_inputs=has_hardware_se_inputs,
    )
