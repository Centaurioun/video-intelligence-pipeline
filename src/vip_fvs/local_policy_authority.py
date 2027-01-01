"""Minimum-viable LOCAL_POLICY authority for owner-authorized local execution.

Implements VIP-RUL-380 Decisions 1–7:
- Explicit mode selection only: ``LOCAL_POLICY`` vs ``HARDWARE_SE``.
  Never falls back from ``HARDWARE_SE`` to ``LOCAL_POLICY``.
- Closed-schema ``vip_fvs.local_policy_authority.v1`` loaded via ``O_NOFOLLOW``
  with exact pinned SHA-256 verification.
- File-based emergency stop checked before startup and before every operation.
- Independent-inspection-backed local-policy output attestation with explicit
  ``authority_mode: "LOCAL_POLICY"`` provenance.
- Append-only, ``fcntl.flock``-serialized, hash-chained ``audit-ledger.jsonl``.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import Any, Literal


AuthorityMode = Literal["LOCAL_POLICY", "HARDWARE_SE"]
VALID_AUTHORITY_MODES = frozenset({"LOCAL_POLICY", "HARDWARE_SE"})
LOCAL_POLICY_SCHEMA_ID = "vip_fvs.local_policy_authority.v1"
LOCAL_POLICY_ATTESTATION_SCHEMA_ID = "vip_fvs.local_policy_output_attestation.v1"
ALLOWED_OPERATIONS = frozenset({"BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"})
DEFAULT_EMERGENCY_STOP_PATHS = (
    Path.home() / "VIP-Workspace/policy/EMERGENCY_STOP",
    Path("/Library/Application Support/Centaurioun/VIP/emergency-stop.json"),
)

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_ISO_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
_LOCAL_POLICY_SEAL = object()
_ATTESTATION_SEAL = object()

_TOP_LEVEL_FIELDS = frozenset({
    "schema_id",
    "policy_id",
    "authority_mode",
    "owner_directive_ref",
    "principal_architect_ruling_ref",
    "valid_from",
    "expires_at",
    "allowed_corpus",
    "allowed_operations",
    "allowed_workspaces",
    "pinned_identities",
    "resource_ceilings",
    "attempt_budget",
    "containment",
    "audit_ledger_path",
})
_CORPUS_FIELDS = frozenset({
    "corpus_id",
    "source_root",
    "declared_inventory_sha256",
    "allowed_source_sha256s",
})
_PINNED_IDENTITY_FIELDS = frozenset({
    "model_revision",
    "weights_sha256",
    "processor_digest",
    "model_inventory_sha256",
    "runtime_lock_sha256",
    "representation_version",
    "source_implementation_digests",
})
_SOURCE_IMPL_FIELDS = frozenset({
    "local_semantic",
    "model_loader",
    "qualification",
    "observer",
})
_RESOURCE_CEILING_FIELDS = frozenset({
    "max_model_loads",
    "max_encoded_inputs",
    "max_wall_clock_seconds",
    "max_rss_bytes",
    "max_mps_driver_bytes",
    "max_temp_bytes",
    "max_cumulative_derived_bytes",
})
_ATTEMPT_BUDGET_FIELDS = frozenset({
    "max_attempts",
    "max_queries",
})
_CONTAINMENT_FIELDS = frozenset({
    "require_offline_env",
    "require_source_immutability",
    "emergency_stop_paths",
})


def _canonical_json(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")


def _deep_freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_deep_freeze(item) for item in value)
    return value


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for key, value in pairs:
        if key in parsed:
            raise ValueError("LOCAL_POLICY_DUPLICATE_FIELD")
        parsed[key] = value
    return parsed


def _reject_json_constant(_value: str) -> Any:
    raise ValueError("LOCAL_POLICY_INVALID_JSON_NUMBER")


def _validate_canonical_abs_path(value: object, *, code: str) -> Path:
    if type(value) is not str or not value or "\x00" in value:
        raise ValueError(code)
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts or str(path) != value:
        raise ValueError(code)
    return path


def _parse_utc(value: object, *, code: str) -> datetime:
    if type(value) is not str or _ISO_UTC.fullmatch(value) is None:
        raise ValueError(code)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(code) from exc


def _read_regular_file_nofollow(path: object, *, max_bytes: int, code: str) -> bytes:
    file_path = _validate_canonical_abs_path(path, code=f"{code}_PATH_INVALID")
    fd = -1
    try:
        fd = os.open(file_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > max_bytes:
            raise ValueError(f"{code}_FILE_INVALID")
        with os.fdopen(fd, "rb", closefd=True) as stream:
            fd = -1
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError(f"{code}_FILE_TOO_LARGE")
        return raw
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"{code}_FILE_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def resolve_authority_mode(
    mode: object,
    *,
    has_local_policy_inputs: bool = False,
    has_hardware_se_inputs: bool = False,
) -> AuthorityMode:
    """Explicit authority mode selector; fails closed on missing, invalid, or mixed mode."""
    if mode is None or (type(mode) is str and not mode.strip()):
        raise ValueError("AUTHORITY_MODE_REQUIRED")
    if type(mode) is not str or mode not in VALID_AUTHORITY_MODES:
        raise ValueError("AUTHORITY_MODE_INVALID")
    if has_local_policy_inputs and has_hardware_se_inputs:
        raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
    if mode == "LOCAL_POLICY" and has_hardware_se_inputs:
        raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
    if mode == "HARDWARE_SE" and has_local_policy_inputs:
        raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
    return mode  # type: ignore[return-value]


@dataclass(frozen=True)
class VerifiedLocalPolicyAuthority:
    """Immutable verified LOCAL_POLICY authority proof."""

    policy_id: str
    policy_sha256: str
    authority_mode: AuthorityMode
    policy_path: Path
    payload: Mapping[str, Any] = field(repr=False)
    allowed_operations: frozenset[str]
    allowed_workspaces: tuple[Path, ...]
    allowed_source_sha256s: frozenset[str]
    emergency_stop_paths: tuple[Path, ...]
    audit_ledger_path: Path
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _LOCAL_POLICY_SEAL:
            raise TypeError("VerifiedLocalPolicyAuthority is verifier-issued")


def _is_hex64(value: object) -> bool:
    return type(value) is str and _HEX64.fullmatch(value) is not None


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _validate_policy_validity_window(doc: Mapping[str, Any], now_utc: datetime | None) -> None:
    now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    valid_from = _parse_utc(doc["valid_from"], code="LOCAL_POLICY_TIME_INVALID")
    expires_at = _parse_utc(doc["expires_at"], code="LOCAL_POLICY_TIME_INVALID")
    if expires_at <= valid_from:
        raise ValueError("LOCAL_POLICY_TIME_INVALID")
    if now < valid_from:
        raise ValueError("LOCAL_POLICY_NOT_YET_VALID")
    if now >= expires_at:
        raise ValueError("LOCAL_POLICY_EXPIRED")


def _parse_and_validate_policy_header(raw: bytes, now_utc: datetime | None) -> dict[str, Any]:
    try:
        doc = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LOCAL_POLICY_INVALID_JSON") from exc
    if type(doc) is not dict:
        raise ValueError("LOCAL_POLICY_INVALID_JSON")
    if set(doc) - _TOP_LEVEL_FIELDS:
        raise ValueError("LOCAL_POLICY_UNKNOWN_FIELDS")
    if _TOP_LEVEL_FIELDS - set(doc):
        raise ValueError("LOCAL_POLICY_FIELDS_MISSING")
    if doc["schema_id"] != LOCAL_POLICY_SCHEMA_ID:
        raise ValueError("LOCAL_POLICY_SCHEMA_INVALID")
    resolve_authority_mode(doc["authority_mode"], has_local_policy_inputs=True)
    if doc["authority_mode"] != "LOCAL_POLICY":
        raise ValueError("AUTHORITY_MODE_INVALID")
    text_fields = ("policy_id", "owner_directive_ref", "principal_architect_ruling_ref")
    if not all(_is_nonempty_str(doc[field_name]) for field_name in text_fields):
        raise ValueError("LOCAL_POLICY_FIELD_INVALID")
    _validate_policy_validity_window(doc, now_utc)
    return doc


def _validate_allowed_corpus(corpus: object) -> frozenset[str]:
    if type(corpus) is not dict or set(corpus) != _CORPUS_FIELDS:
        raise ValueError("LOCAL_POLICY_CORPUS_INVALID")
    if not _is_nonempty_str(corpus["corpus_id"]):
        raise ValueError("LOCAL_POLICY_CORPUS_INVALID")
    _validate_canonical_abs_path(corpus["source_root"], code="LOCAL_POLICY_CORPUS_INVALID")
    if not _is_hex64(corpus["declared_inventory_sha256"]):
        raise ValueError("LOCAL_POLICY_CORPUS_INVALID")
    sources = corpus["allowed_source_sha256s"]
    if type(sources) is not list or not sources or not all(_is_hex64(s) for s in sources):
        raise ValueError("LOCAL_POLICY_CORPUS_INVALID")
    return frozenset(sources)


def _validate_allowed_operations(ops: object) -> frozenset[str]:
    if (
        type(ops) is not list
        or not ops
        or any(type(op) is not str or op not in ALLOWED_OPERATIONS for op in ops)
        or len(set(ops)) != len(ops)
    ):
        raise ValueError("LOCAL_POLICY_OPERATIONS_INVALID")
    return frozenset(ops)


def _validate_allowed_workspaces(workspaces_raw: object) -> tuple[Path, ...]:
    if type(workspaces_raw) is not list or not workspaces_raw:
        raise ValueError("LOCAL_POLICY_WORKSPACES_INVALID")
    return tuple(
        _validate_canonical_abs_path(ws, code="LOCAL_POLICY_WORKSPACES_INVALID")
        for ws in workspaces_raw
    )


def _validate_pinned_identities(ident: object) -> None:
    if type(ident) is not dict or set(ident) != _PINNED_IDENTITY_FIELDS:
        raise ValueError("LOCAL_POLICY_IDENTITIES_INVALID")
    if type(ident["model_revision"]) is not str or _HEX40.fullmatch(ident["model_revision"]) is None:
        raise ValueError("LOCAL_POLICY_IDENTITIES_INVALID")
    digest_keys = ("weights_sha256", "processor_digest", "model_inventory_sha256", "runtime_lock_sha256")
    if not all(_is_hex64(ident[key]) for key in digest_keys):
        raise ValueError("LOCAL_POLICY_IDENTITIES_INVALID")
    if not _is_nonempty_str(ident["representation_version"]):
        raise ValueError("LOCAL_POLICY_IDENTITIES_INVALID")
    impl_digests = ident["source_implementation_digests"]
    if (
        type(impl_digests) is not dict
        or set(impl_digests) != _SOURCE_IMPL_FIELDS
        or not all(_is_hex64(v) for v in impl_digests.values())
    ):
        raise ValueError("LOCAL_POLICY_IDENTITIES_INVALID")


def _validate_resource_ceilings(ceilings: object) -> None:
    if (
        type(ceilings) is not dict
        or set(ceilings) != _RESOURCE_CEILING_FIELDS
        or any(type(v) is not int or v <= 0 for v in ceilings.values())
        or ceilings["max_model_loads"] != 1
    ):
        raise ValueError("LOCAL_POLICY_RESOURCE_CEILINGS_INVALID")


def _validate_attempt_budget(budget: object) -> None:
    if (
        type(budget) is not dict
        or set(budget) != _ATTEMPT_BUDGET_FIELDS
        or any(type(v) is not int or v <= 0 for v in budget.values())
    ):
        raise ValueError("LOCAL_POLICY_ATTEMPT_BUDGET_INVALID")


def _validate_containment(containment: object) -> tuple[Path, ...]:
    if type(containment) is not dict or set(containment) != _CONTAINMENT_FIELDS:
        raise ValueError("LOCAL_POLICY_CONTAINMENT_INVALID")
    if containment["require_offline_env"] is not True or containment["require_source_immutability"] is not True:
        raise ValueError("LOCAL_POLICY_CONTAINMENT_INVALID")
    stop_paths_raw = containment["emergency_stop_paths"]
    if type(stop_paths_raw) is not list or not stop_paths_raw:
        raise ValueError("LOCAL_POLICY_CONTAINMENT_INVALID")
    return tuple(
        _validate_canonical_abs_path(p, code="LOCAL_POLICY_CONTAINMENT_INVALID")
        for p in stop_paths_raw
    )


def load_pinned_local_policy_authority(
    policy_path: str | Path,
    expected_sha256: str,
    *,
    now_utc: datetime | None = None,
) -> VerifiedLocalPolicyAuthority:
    """Load and verify a closed-schema, digest-pinned LOCAL_POLICY authority file."""
    if not _is_hex64(expected_sha256):
        raise ValueError("LOCAL_POLICY_SHA256_INVALID")
    raw = _read_regular_file_nofollow(
        os.fspath(policy_path), max_bytes=1_048_576, code="LOCAL_POLICY",
    )
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ValueError("LOCAL_POLICY_SHA256_MISMATCH")

    doc = _parse_and_validate_policy_header(raw, now_utc)
    allowed_source_sha256s = _validate_allowed_corpus(doc["allowed_corpus"])
    allowed_operations = _validate_allowed_operations(doc["allowed_operations"])
    allowed_workspaces = _validate_allowed_workspaces(doc["allowed_workspaces"])
    _validate_pinned_identities(doc["pinned_identities"])
    _validate_resource_ceilings(doc["resource_ceilings"])
    _validate_attempt_budget(doc["attempt_budget"])
    emergency_stop_paths = _validate_containment(doc["containment"])
    audit_ledger_path = _validate_canonical_abs_path(
        doc["audit_ledger_path"], code="LOCAL_POLICY_AUDIT_LEDGER_PATH_INVALID",
    )

    return VerifiedLocalPolicyAuthority(
        policy_id=doc["policy_id"],
        policy_sha256=actual_sha256,
        authority_mode="LOCAL_POLICY",
        policy_path=Path(os.fspath(policy_path)),
        payload=_deep_freeze(doc),
        allowed_operations=allowed_operations,
        allowed_workspaces=allowed_workspaces,
        allowed_source_sha256s=allowed_source_sha256s,
        emergency_stop_paths=emergency_stop_paths,
        audit_ledger_path=audit_ledger_path,
        _seal=_LOCAL_POLICY_SEAL,
    )


def assert_no_emergency_stop(policy: VerifiedLocalPolicyAuthority) -> None:
    """Fail closed immediately if any configured or default emergency-stop file exists."""
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    candidates = tuple(dict.fromkeys((*policy.emergency_stop_paths, *DEFAULT_EMERGENCY_STOP_PATHS)))
    assert_no_emergency_stop_paths(candidates)


def assert_no_emergency_stop_paths(paths: Sequence[str | Path] = DEFAULT_EMERGENCY_STOP_PATHS) -> None:
    """Check stop markers without loading or validating an authority policy."""
    try:
        candidates = tuple(dict.fromkeys(Path(path) for path in paths))
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_INSPECTION_FAILED") from exc
    for stop_path in candidates:
        try:
            stop_path.lstat()
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_INSPECTION_FAILED") from exc
        else:
            raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")


class EmergencyStopMonitor:
    """Pollable emergency-stop guard for pre-window / pre-query mid-execution checks."""

    def __init__(self, policy: VerifiedLocalPolicyAuthority) -> None:
        if type(policy) is not VerifiedLocalPolicyAuthority:
            raise TypeError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
        self._policy = policy
        self._paths: tuple[Path, ...] | None = None

    @classmethod
    def for_personal_local(
        cls, paths: Sequence[str | Path] = DEFAULT_EMERGENCY_STOP_PATHS,
    ) -> "EmergencyStopMonitor":
        """Monitor the canonical local marker without constructing a policy authority."""
        monitor = cls.__new__(cls)
        monitor._policy = None
        monitor._paths = tuple(Path(path) for path in paths)
        return monitor

    def check(self) -> None:
        if self._paths is not None:
            assert_no_emergency_stop_paths(self._paths)
        else:
            assert_no_emergency_stop(self._policy)


def require_local_policy_operation(policy: VerifiedLocalPolicyAuthority, operation: str) -> None:
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    if type(operation) is not str or operation not in policy.allowed_operations:
        raise ValueError("LOCAL_POLICY_OPERATION_NOT_AUTHORIZED")


def require_local_policy_corpus(
    policy: VerifiedLocalPolicyAuthority,
    *,
    corpus_id: str,
    source_sha256s: Sequence[str],
    declared_inventory_sha256: str | None = None,
) -> None:
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    corpus = policy.payload["allowed_corpus"]
    if corpus_id != corpus["corpus_id"]:
        raise ValueError("LOCAL_POLICY_CORPUS_NOT_AUTHORIZED")
    if (
        declared_inventory_sha256 is not None
        and declared_inventory_sha256 != corpus["declared_inventory_sha256"]
    ):
        raise ValueError("LOCAL_POLICY_CORPUS_NOT_AUTHORIZED")
    if not source_sha256s or any(s not in policy.allowed_source_sha256s for s in source_sha256s):
        raise ValueError("LOCAL_POLICY_CORPUS_NOT_AUTHORIZED")


def require_local_policy_workspace(policy: VerifiedLocalPolicyAuthority, target_path: str | Path) -> Path:
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    raw = os.fspath(target_path)
    if type(raw) is not str or not raw or "\x00" in raw:
        raise ValueError("LOCAL_POLICY_WORKSPACE_NOT_AUTHORIZED")
    candidate = Path(raw)
    if not candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("LOCAL_POLICY_WORKSPACE_NOT_AUTHORIZED")
    resolved = candidate.resolve(strict=False)
    for ws in policy.allowed_workspaces:
        ws_resolved = ws.resolve(strict=False)
        if resolved == ws_resolved or ws_resolved in resolved.parents:
            return resolved
    raise ValueError("LOCAL_POLICY_WORKSPACE_NOT_AUTHORIZED")


def require_local_policy_offline_env(
    policy: VerifiedLocalPolicyAuthority,
    env: Mapping[str, str] | None = None,
) -> None:
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    source = os.environ if env is None else env
    if (
        source.get("HF_HUB_OFFLINE") != "1"
        or source.get("TRANSFORMERS_OFFLINE") != "1"
        or source.get("PYTHONNOUSERSITE") != "1"
    ):
        raise ValueError("LOCAL_POLICY_OFFLINE_ENV_REQUIRED")


def _is_bounded_nonneg_int(value: object, limit: int) -> bool:
    return type(value) is int and 0 <= value <= limit


def _is_bounded_nonneg_float(value: object, limit: int | float) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and 0 <= value <= limit
    )


def require_local_policy_resource_and_budget(
    policy: VerifiedLocalPolicyAuthority,
    *,
    model_loads: int = 1,
    encoded_inputs: int = 0,
    elapsed_seconds: float = 0.0,
    peak_rss_bytes: int = 0,
    mps_driver_bytes: int = 0,
    temp_bytes: int = 0,
    cumulative_derived_bytes: int = 0,
    attempts_used: int = 0,
    queries_used: int = 0,
) -> None:
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    ceilings = policy.payload["resource_ceilings"]
    budget = policy.payload["attempt_budget"]
    memory_and_storage = (
        (peak_rss_bytes, ceilings["max_rss_bytes"]),
        (mps_driver_bytes, ceilings["max_mps_driver_bytes"]),
        (temp_bytes, ceilings["max_temp_bytes"]),
        (cumulative_derived_bytes, ceilings["max_cumulative_derived_bytes"]),
    )
    if (
        not _is_bounded_nonneg_int(model_loads, ceilings["max_model_loads"])
        or not _is_bounded_nonneg_int(encoded_inputs, ceilings["max_encoded_inputs"])
        or not _is_bounded_nonneg_float(elapsed_seconds, ceilings["max_wall_clock_seconds"])
        or not all(_is_bounded_nonneg_int(val, lim) for val, lim in memory_and_storage)
    ):
        raise ValueError("LOCAL_POLICY_RESOURCE_CEILING_EXCEEDED")
    if (
        not _is_bounded_nonneg_int(attempts_used, budget["max_attempts"])
        or not _is_bounded_nonneg_int(queries_used, budget["max_queries"])
    ):
        raise ValueError("LOCAL_POLICY_ATTEMPT_BUDGET_EXCEEDED")


@dataclass(frozen=True)
class LocalPolicyOutputAttestation:
    """Independent-inspection-backed output attestation under LOCAL_POLICY."""

    schema_id: str
    authority_mode: AuthorityMode
    policy_id: str
    policy_sha256: str
    generation_id: str
    revision_id: str
    output_evidence_sha256: str
    seal_sha256: str
    inspection_verdict: str
    inspector_id: str
    inspected_at: str
    attestation_sha256: str
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _ATTESTATION_SEAL:
            raise TypeError("LocalPolicyOutputAttestation is verifier-issued")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_id": self.schema_id,
            "authority_mode": self.authority_mode,
            "policy_id": self.policy_id,
            "policy_sha256": self.policy_sha256,
            "generation_id": self.generation_id,
            "revision_id": self.revision_id,
            "output_evidence_sha256": self.output_evidence_sha256,
            "seal_sha256": self.seal_sha256,
            "inspection_verdict": self.inspection_verdict,
            "inspector_id": self.inspector_id,
            "inspected_at": self.inspected_at,
            "attestation_sha256": self.attestation_sha256,
        }


def _attestation_core_digest(core: Mapping[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(dict(core))).hexdigest()


def create_local_policy_output_attestation(
    policy: VerifiedLocalPolicyAuthority,
    *,
    generation_id: str,
    revision_id: str,
    output_evidence_sha256: str,
    seal_sha256: str,
    inspection_verdict: str,
    inspector_id: str,
    inspected_at: str | None = None,
) -> LocalPolicyOutputAttestation:
    """Create a LOCAL_POLICY output attestation only after an explicit PASS inspection."""
    require_local_policy_operation(policy, "OUTPUT_ATTESTATION")
    assert_no_emergency_stop(policy)
    if inspection_verdict != "PASS":
        raise ValueError("LOCAL_POLICY_INSPECTION_VERDICT_NOT_PASS")
    if (
        type(generation_id) is not str
        or not generation_id.strip()
        or type(revision_id) is not str
        or not revision_id.strip()
        or type(output_evidence_sha256) is not str
        or _HEX64.fullmatch(output_evidence_sha256) is None
        or type(seal_sha256) is not str
        or _HEX64.fullmatch(seal_sha256) is None
        or type(inspector_id) is not str
        or not inspector_id.strip()
    ):
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    ts = inspected_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _parse_utc(ts, code="LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    core = {
        "schema_id": LOCAL_POLICY_ATTESTATION_SCHEMA_ID,
        "authority_mode": "LOCAL_POLICY",
        "policy_id": policy.policy_id,
        "policy_sha256": policy.policy_sha256,
        "generation_id": generation_id,
        "revision_id": revision_id,
        "output_evidence_sha256": output_evidence_sha256,
        "seal_sha256": seal_sha256,
        "inspection_verdict": "PASS",
        "inspector_id": inspector_id,
        "inspected_at": ts,
    }
    return LocalPolicyOutputAttestation(
        **core,
        attestation_sha256=_attestation_core_digest(core),
        _seal=_ATTESTATION_SEAL,
    )


def verify_local_policy_output_attestation(
    attestation: object,
    policy: VerifiedLocalPolicyAuthority,
    *,
    expected_generation_id: str,
    expected_revision_id: str,
    expected_output_evidence_sha256: str,
    expected_seal_sha256: str,
) -> LocalPolicyOutputAttestation:
    """Verify independent-inspection attestation bindings and LOCAL_POLICY provenance."""
    require_local_policy_operation(policy, "OUTPUT_ATTESTATION")
    assert_no_emergency_stop(policy)
    if type(attestation) is not LocalPolicyOutputAttestation or attestation._seal is not _ATTESTATION_SEAL:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    if (
        attestation.schema_id != LOCAL_POLICY_ATTESTATION_SCHEMA_ID
        or attestation.authority_mode != "LOCAL_POLICY"
        or attestation.policy_id != policy.policy_id
        or attestation.policy_sha256 != policy.policy_sha256
        or attestation.inspection_verdict != "PASS"
        or attestation.generation_id != expected_generation_id
        or attestation.revision_id != expected_revision_id
        or attestation.output_evidence_sha256 != expected_output_evidence_sha256
        or attestation.seal_sha256 != expected_seal_sha256
    ):
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    core = {
        "schema_id": attestation.schema_id,
        "authority_mode": attestation.authority_mode,
        "policy_id": attestation.policy_id,
        "policy_sha256": attestation.policy_sha256,
        "generation_id": attestation.generation_id,
        "revision_id": attestation.revision_id,
        "output_evidence_sha256": attestation.output_evidence_sha256,
        "seal_sha256": attestation.seal_sha256,
        "inspection_verdict": attestation.inspection_verdict,
        "inspector_id": attestation.inspector_id,
        "inspected_at": attestation.inspected_at,
    }
    if _attestation_core_digest(core) != attestation.attestation_sha256:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")
    return attestation


def append_local_policy_audit_entry(
    policy: VerifiedLocalPolicyAuthority,
    *,
    event_type: str,
    operation: str,
    outcome: str,
    details: Mapping[str, object] | None = None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Append one hash-chained audit record to ``audit-ledger.jsonl`` under ``fcntl.flock``."""
    if type(policy) is not VerifiedLocalPolicyAuthority:
        raise ValueError("LOCAL_POLICY_VERIFIED_AUTHORITY_REQUIRED")
    if (
        type(event_type) is not str
        or not event_type.strip()
        or type(operation) is not str
        or not operation.strip()
        or type(outcome) is not str
        or not outcome.strip()
    ):
        raise ValueError("LOCAL_POLICY_AUDIT_ENTRY_INVALID")

    ledger_path = policy.audit_ledger_path
    parent = ledger_path.parent
    if parent.is_symlink():
        raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_INVALID")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if ledger_path.is_symlink():
        raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_INVALID")

    lock_path = parent / f".{ledger_path.name}.lock"
    if lock_path.is_symlink():
        raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_INVALID")
    lock_flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    lock_fd = os.open(lock_path, lock_flags, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        prev_seq = 0
        prev_hash = "0" * 64
        if ledger_path.exists():
            entries = verify_local_policy_audit_ledger(ledger_path)
            if entries:
                prev_seq = entries[-1]["seq"]
                prev_hash = entries[-1]["entry_sha256"]

        ts = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        core = {
            "seq": prev_seq + 1,
            "prev_entry_sha256": prev_hash,
            "timestamp_utc": ts,
            "authority_mode": "LOCAL_POLICY",
            "policy_id": policy.policy_id,
            "policy_sha256": policy.policy_sha256,
            "event_type": event_type,
            "operation": operation,
            "outcome": outcome,
            "details": dict(details or {}),
        }
        entry = {**core, "entry_sha256": hashlib.sha256(_canonical_json(core)).hexdigest()}
        line = _canonical_json(entry) + b"\n"

        append_flags = os.O_CREAT | os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(ledger_path, append_flags, 0o600)
        try:
            offset = 0
            while offset < len(line):
                offset += os.write(fd, line[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
        return entry
    finally:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        finally:
            os.close(lock_fd)


def verify_local_policy_audit_ledger(ledger_path: str | Path) -> list[dict[str, Any]]:
    """Verify monotonic sequence and cryptographic hash-chain integrity of ``audit-ledger.jsonl``."""
    path = Path(ledger_path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_CORRUPT")
    raw = _read_regular_file_nofollow(str(path), max_bytes=16 * 1024 * 1024, code="LOCAL_POLICY_AUDIT_LEDGER")
    entries: list[dict[str, Any]] = []
    expected_prev = "0" * 64
    expected_seq = 1
    for line in raw.splitlines():
        if not line:
            continue
        try:
            entry = json.loads(
                line.decode("utf-8", "strict"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_CORRUPT") from exc
        if type(entry) is not dict or "entry_sha256" not in entry:
            raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_CORRUPT")
        entry_sha = entry["entry_sha256"]
        core = {k: v for k, v in entry.items() if k != "entry_sha256"}
        if (
            entry.get("seq") != expected_seq
            or entry.get("prev_entry_sha256") != expected_prev
            or entry.get("authority_mode") != "LOCAL_POLICY"
            or hashlib.sha256(_canonical_json(core)).hexdigest() != entry_sha
        ):
            raise ValueError("LOCAL_POLICY_AUDIT_LEDGER_CORRUPT")
        entries.append(entry)
        expected_prev = entry_sha
        expected_seq += 1
    return entries


__all__ = [
    "ALLOWED_OPERATIONS",
    "AuthorityMode",
    "DEFAULT_EMERGENCY_STOP_PATHS",
    "EmergencyStopMonitor",
    "LOCAL_POLICY_ATTESTATION_SCHEMA_ID",
    "LOCAL_POLICY_SCHEMA_ID",
    "LocalPolicyOutputAttestation",
    "VALID_AUTHORITY_MODES",
    "VerifiedLocalPolicyAuthority",
    "append_local_policy_audit_entry",
    "assert_no_emergency_stop",
    "create_local_policy_output_attestation",
    "load_pinned_local_policy_authority",
    "require_local_policy_corpus",
    "require_local_policy_offline_env",
    "require_local_policy_operation",
    "require_local_policy_resource_and_budget",
    "require_local_policy_workspace",
    "resolve_authority_mode",
    "verify_local_policy_audit_ledger",
    "verify_local_policy_output_attestation",
]
