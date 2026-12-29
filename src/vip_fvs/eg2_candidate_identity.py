"""Trusted, closed-schema pre-call binding for the versioned EG2 candidate."""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
import math
import os
from pathlib import Path
import stat
from threading import Lock, get_ident
from types import MappingProxyType
from typing import Callable, Mapping

from gate0.canonical_json import canonical_bytes


_OP06_OUTPUT = "/Users/yusuf/VIP-Workspace/evidence/vip_op06_b12/attempt-001"
_TOP_LEVEL_FIELDS = frozenset({
    "schema_id", "task_id", "campaign_id", "operational_scope", "resource_ceilings",
    "source_commit", "source_tree", "source_implementation_digests", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest",
    "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
    "lexical_interpreter", "lexical_interpreter_sha256", "runtime_identity",
    "environment_prefix", "model_root", "python_version", "platform", "device", "weight_dtype",
    "effective_modality_config_sha256", "point_profile_id", "point_profile_fingerprint",
    "video_profile_id", "video_profile_fingerprint", "point_space_id",
    "point_generation_id", "point_revision_id", "point_config_sha256", "video_space_id",
    "video_generation_id", "video_revision_id", "video_config_sha256",
    "fixture_inventory_sha256", "expected_coverage_sha256", "command", "output_root",
    "attempt_id",
})
_LOCAL_V2_SERVING_BINDING_FIELDS = frozenset({
    "schema_id", "task_id", "operational_scope", "application_commit", "application_tree",
    "application_implementation_digests", "model_root", "runtime_identity", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "qualification_preflight_sha256", "qualification_receipt_sha256",
    "historical_binding_sha256", "representation_version", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint", "reservation_root",
    "reservation_root_sha256",
})
_OPERATIONAL_BINDING_FIELDS = _TOP_LEVEL_FIELDS | {"operational_execution"}
_LOCAL_EXPLORATORY_BINDING_FIELDS = _TOP_LEVEL_FIELDS | {"exploratory_execution"}
_LOCAL_EXPLORATORY_SECTIONS = frozenset({"source", "workload", "execution", "authorization", "handling"})
_LOCAL_EXPLORATORY_SUBFIELDS = {
    "source": frozenset({"source_id", "source_revision_id", "source_sha256", "authorization_ref"}),
    "workload": frozenset({"manifest_sha256", "workload_sha256", "query", "query_sha256", "windows_sha256"}),
    "execution": frozenset({
        "command", "configuration_sha256", "runtime_identity", "attempt_id", "preflight_sha256",
    }),
    "authorization": frozenset({"owner_permission_ref", "architect_directive_id"}),
    "handling": frozenset({"evidence_namespace", "retention_until", "network_access", "admission"}),
}
_OPERATIONAL_EXECUTION_FIELDS = frozenset({
    "qualification_evidence", "build_authority", "release", "source_workload", "execution",
})
_OPERATIONAL_SUBFIELDS = {
    "qualification_evidence": frozenset({"receipt_raw_sha256", "receipt_canonical_sha256",
                                          "historical_binding_sha256", "technical_identity_sha256"}),
    "build_authority": frozenset({"envelope_sha256", "operation", "source_commit", "source_tree",
                                  "source_implementation_digests"}),
    "release": frozenset({"release_sha256", "operational_scope_sha256", "issuer_id",
                          "status_snapshot_sha256", "valid_from", "expires_at", "revoked", "test_only"}),
    "source_workload": frozenset({"source_id", "corpus_id", "authorization_refs", "workload_sha256",
                                  "reservation_id", "evidence_namespace"}),
    "execution": frozenset({"command", "configuration_sha256", "operational_validator_sha256"}),
}
_VERIFIED_STATUS_FIELDS = frozenset({
    "operational_scope_sha256", "release_sha256", "issuer_id", "status_snapshot_sha256", "issuer_status",
    "valid_from", "expires_at", "revoked", "consumed", "attempt_id", "workload_sha256",
    "reservation_id", "evidence_namespace", "source_id", "corpus_id", "authorization_refs",
    "source_commit", "source_tree", "source_implementation_digests", "operational_validator_sha256",
    "test_only", "execution_identity_sha256", "runtime_representation_identity_sha256",
    "source_window_authorization_sha256", "build_authority_sha256", "resource_ceilings",
})
_OPERATIONAL_SCOPE_DOMAIN = b"VIP07:EG2-OPERATIONAL-SCOPE:v1\x00"
_LOCAL_EXPLORATORY_BINDING_DOMAIN = b"VIP07:EG2-LOCAL-EXPLORATORY-BINDING:v1\x00"
_LOCAL_EXPLORATORY_CONFIGURATION_DOMAIN = b"VIP07:EG2-LOCAL-EXPLORATORY-CONFIG:v1\x00"
_EXECUTION_IDENTITY_DOMAIN = b"VIP07:EG2-EXECUTION-IDENTITY:v1\x00"
_RUNTIME_REPRESENTATION_IDENTITY_DOMAIN = b"VIP07:EG2-RUNTIME-REPRESENTATION-IDENTITY:v1\x00"
_SOURCE_WINDOW_AUTHORIZATION_DOMAIN = b"VIP07:EG2-SOURCE-WINDOW-AUTHORIZATION:v1\x00"
_RUNTIME_REPRESENTATION_FIELDS = frozenset({
    "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
    "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
    "lexical_interpreter", "lexical_interpreter_sha256", "runtime_identity", "environment_prefix",
    "model_root", "python_version", "platform", "device", "weight_dtype",
    "effective_modality_config_sha256", "point_profile_id", "point_profile_fingerprint",
    "video_profile_id", "video_profile_fingerprint", "point_space_id", "point_generation_id",
    "point_revision_id", "point_config_sha256", "video_space_id", "video_generation_id",
    "video_revision_id", "video_config_sha256",
})
_OPERATIONAL_SCOPE_RELEASE_EXCLUSIONS = frozenset({
    "release_sha256", "operational_scope_sha256", "valid_from", "expires_at", "revoked", "test_only",
})
_PROJECTED_RELEASE_FIELDS = frozenset({"issuer_id", "status_snapshot_sha256"})
_SOURCE_WINDOW_AUTHORIZATION_FIELDS = frozenset({
    "source_id", "corpus_id", "authorization_refs", "workload_sha256",
})
_RESOURCE_FIELDS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_DIGEST_FIELDS = frozenset({
    "model_inventory_sha256", "weights_sha256", "processor_digest",
    "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
    "lexical_interpreter_sha256", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint", "point_space_id",
    "point_generation_id", "point_config_sha256", "video_space_id", "video_generation_id",
    "video_config_sha256", "fixture_inventory_sha256", "expected_coverage_sha256",
})
_REQUIRED_LIMITS = {
    "max_model_loads": 1, "max_encoded_inputs": 16, "max_wall_clock_seconds": 60,
    "max_rss_bytes": 6 * 1024**3, "max_mps_driver_bytes": 8 * 1024**3, "max_temp_bytes": 64 * 1024**2,
}
_PINNED_MODEL = {
    "model_revision": "f9972ac22e696a105c482202646979e33e4b5a1e",
    "model_inventory_sha256": "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50",
    "weights_sha256": "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    "processor_digest": "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
    "runtime_lock_sha256": "f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
    "package_set_sha256": "84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b",
    "runtime_identity": "eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
    "lexical_interpreter": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python",
    "lexical_interpreter_sha256": "747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01",
    "environment_prefix": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000",
    "model_root": "/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors",
    "python_version": "3.13.18", "platform": "darwin-arm64", "device": "mps", "weight_dtype": "bfloat16",
}
_SOURCE_IMPLEMENTATIONS = {"local_semantic", "model_loader", "qualification", "observer"}
_HEX_DIGITS = frozenset("0123456789abcdef")
_VERIFIED_STATUS_DIGEST_FIELDS = (
    "release_sha256", "operational_scope_sha256", "status_snapshot_sha256", "workload_sha256",
    "operational_validator_sha256", "execution_identity_sha256",
    "runtime_representation_identity_sha256", "source_window_authorization_sha256",
    "build_authority_sha256",
)
_VERIFIED_STATUS_TEXT_FIELDS = (
    "issuer_id", "issuer_status", "valid_from", "expires_at", "attempt_id",
    "reservation_id", "evidence_namespace", "source_id", "corpus_id",
)
_OPERATIONAL_RELEASE_SNAPSHOT_KEYS = (
    "release_sha256", "operational_scope_sha256", "issuer_id", "status_snapshot_sha256",
    "valid_from", "expires_at", "revoked", "test_only",
)
_OPERATIONAL_WORKLOAD_SNAPSHOT_KEYS = (
    "workload_sha256", "reservation_id", "evidence_namespace", "source_id",
    "corpus_id", "authorization_refs",
)
_OPERATIONAL_BUILD_SNAPSHOT_KEYS = (
    "source_commit", "source_tree", "source_implementation_digests",
)


def _require_binding(condition: bool, error_code: str) -> None:
    if not condition:
        raise ValueError(error_code)


def _is_digest(value: object, *, length: int = 64) -> bool:
    if not isinstance(value, str) or len(value) != length:
        return False
    return set(value) <= _HEX_DIGITS


def _is_git_oid(value: object) -> bool:
    return _is_digest(value, length=40)


def _has_mapping_fields(value: object, fields: frozenset[str] | set[str]) -> bool:
    return isinstance(value, Mapping) and set(value) == fields


def _has_dict_fields(value: object, fields: frozenset[str] | set[str]) -> bool:
    return isinstance(value, dict) and set(value) == fields


def _has_exact_dict_fields(value: object, fields: frozenset[str] | set[str]) -> bool:
    return type(value) is dict and set(value) == fields


def _is_nonblank_str(value: object, *, exact_type: bool = False) -> bool:
    is_str = (type(value) is str) if exact_type else isinstance(value, str)
    return is_str and bool(value.strip())


def _is_exact_nonblank_str(value: object) -> bool:
    return _is_nonblank_str(value, exact_type=True)


def _is_nonempty_str_list(value: object) -> bool:
    if not isinstance(value, list) or not value:
        return False
    return all(isinstance(item, str) and bool(item) for item in value)


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _all_fields_satisfy(
    mapping: Mapping[str, object],
    fields: tuple[str, ...] | frozenset[str],
    predicate: Callable[[object], bool],
) -> bool:
    return all(predicate(mapping.get(name)) for name in fields)


def _require_valid_fields(
    mapping: Mapping[str, object],
    fields: tuple[str, ...],
    predicate: Callable[[object], bool],
    error_prefix: str,
) -> None:
    for field in fields:
        if not predicate(mapping.get(field)):
            raise ValueError(f"{error_prefix}:{field.upper()}")


def _is_valid_implementation_digests(value: object) -> bool:
    if not _has_dict_fields(value, _SOURCE_IMPLEMENTATIONS):
        return False
    return all(_is_digest(item) for item in value.values())


def _is_positive_resource_ceilings(value: object, *, exact_dict: bool = False) -> bool:
    checker = _has_exact_dict_fields if exact_dict else _has_dict_fields
    if not checker(value, _RESOURCE_FIELDS):
        return False
    return all(_is_positive_int(item) for item in value.values())


def _is_canonical_abs_path(value: object, *, exact_str: bool = True) -> bool:
    is_str = (type(value) is str) if exact_str else isinstance(value, str)
    if not is_str:
        return False
    path = Path(value)
    return path.is_absolute() and str(path) == value


def _is_nonroot_canonical_abs_path(value: object, *, exact_str: bool = True) -> bool:
    if not _is_canonical_abs_path(value, exact_str=exact_str):
        return False
    path = Path(value)
    return path != path.parent and not ({".", ".."} & set(path.parts))


def _mappings_agree_on_keys(
    left: Mapping[str, object], right: Mapping[str, object], keys: tuple[str, ...],
) -> bool:
    return all(left.get(key) == right.get(key) for key in keys)


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:DUPLICATE_KEY")
        result[key] = value
    return result


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def _reject_nonfinite_constant(error_code: str) -> Callable[[str], object]:
    def _fail(_value: str) -> object:
        raise ValueError(error_code)
    return _fail


def _read_nofollow_regular_file(
    path: Path, *, unavailable_error: str, invalid_error: str,
) -> bytes:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError(unavailable_error) from exc
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(invalid_error)
        return stream.read()


def _thaw_verified_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_verified_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_verified_value(item) for item in value]
    return value


def _is_deeply_immutable(value: object) -> bool:
    if type(value) is MappingProxyType:
        return all(_is_deeply_immutable(item) for item in value.values())
    if isinstance(value, tuple):
        return all(_is_deeply_immutable(item) for item in value)
    return value is None or type(value) in {str, int, float, bool}


def _project_operational_section(
    section: str, fields: frozenset[str], value: object,
) -> dict[str, object]:
    if not _has_mapping_fields(value, fields):
        raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
    if section != "release":
        return dict(value)
    if fields - _OPERATIONAL_SCOPE_RELEASE_EXCLUSIONS != _PROJECTED_RELEASE_FIELDS:
        raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
    return {
        "issuer_id": value["issuer_id"],
        "status_snapshot_sha256": value["status_snapshot_sha256"],
    }


def _operational_scope_projection(record: Mapping[str, object]) -> dict[str, object]:
    """Closed v1 projection: all binding fields, with only release-derived exclusions removed."""
    execution = record.get("operational_execution")
    if set(record) != _OPERATIONAL_BINDING_FIELDS or not _has_mapping_fields(execution, _OPERATIONAL_EXECUTION_FIELDS):
        raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
    projection = {key: record[key] for key in _TOP_LEVEL_FIELDS}
    projection["operational_execution"] = {
        section: _project_operational_section(section, fields, execution.get(section))
        for section, fields in _OPERATIONAL_SUBFIELDS.items()
    }
    return projection


def operational_scope_sha256(record: Mapping[str, object]) -> str:
    """Return the R237 domain-separated digest of the closed R234 scope projection."""
    return hashlib.sha256(
        _OPERATIONAL_SCOPE_DOMAIN + canonical_bytes(_operational_scope_projection(record))
    ).hexdigest()


def _domain_digest(domain: bytes, projection: Mapping[str, object]) -> str:
    return hashlib.sha256(domain + canonical_bytes(dict(projection))).hexdigest()


def _validate_exploratory_config_record(record: Mapping[str, object]) -> Mapping[str, object]:
    _require_binding(
        _has_mapping_fields(record, _LOCAL_EXPLORATORY_BINDING_FIELDS),
        "EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID",
    )
    _require_binding(
        record.get("schema_id") == "vip07.eg2-local-exploratory-binding.v1",
        "EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID",
    )
    execution = record.get("exploratory_execution")
    _require_binding(
        _has_mapping_fields(execution, _LOCAL_EXPLORATORY_SECTIONS),
        "EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID",
    )
    _require_binding(
        _has_mapping_fields(execution.get("execution"), _LOCAL_EXPLORATORY_SUBFIELDS["execution"]),
        "EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID",
    )
    return execution


def local_exploratory_configuration_sha256(record: Mapping[str, object]) -> str:
    """Hash the complete exploratory binding except its self-referential config digest."""
    execution = _validate_exploratory_config_record(record)
    projection = dict(record)
    projected_execution = dict(execution)
    execution_fields = dict(execution["execution"])
    execution_fields.pop("configuration_sha256", None)
    projected_execution["execution"] = execution_fields
    projection["exploratory_execution"] = projected_execution
    return hashlib.sha256(
        _LOCAL_EXPLORATORY_CONFIGURATION_DOMAIN + canonical_bytes(projection)
    ).hexdigest()


def operational_execution_identity_sha256(record: Mapping[str, object]) -> str:
    execution = record.get("operational_execution")
    section = execution.get("execution") if isinstance(execution, Mapping) else None
    if not _has_mapping_fields(section, _OPERATIONAL_SUBFIELDS["execution"]):
        raise ValueError("EG2_EXECUTION_IDENTITY_INVALID")
    return _domain_digest(_EXECUTION_IDENTITY_DOMAIN, {
        "command": section["command"],
        "configuration_sha256": section["configuration_sha256"],
        "operational_validator_sha256": section["operational_validator_sha256"],
    })


def operational_runtime_representation_identity_sha256(record: Mapping[str, object]) -> str:
    if not _RUNTIME_REPRESENTATION_FIELDS <= set(record):
        raise ValueError("EG2_RUNTIME_REPRESENTATION_IDENTITY_INVALID")
    projection = {key: record[key] for key in _RUNTIME_REPRESENTATION_FIELDS}
    return _domain_digest(_RUNTIME_REPRESENTATION_IDENTITY_DOMAIN, projection)


def operational_source_window_authorization_sha256(record: Mapping[str, object]) -> str:
    execution = record.get("operational_execution")
    workload = execution.get("source_workload") if isinstance(execution, Mapping) else None
    if not isinstance(workload, Mapping) or not _SOURCE_WINDOW_AUTHORIZATION_FIELDS <= set(workload):
        raise ValueError("EG2_SOURCE_WINDOW_AUTHORIZATION_INVALID")
    return _domain_digest(_SOURCE_WINDOW_AUTHORIZATION_DOMAIN, {
        key: workload[key] for key in _SOURCE_WINDOW_AUTHORIZATION_FIELDS
    })


def _typed_resource_ceilings_equal(actual: object, expected: object) -> bool:
    if not _has_dict_fields(actual, _RESOURCE_FIELDS) or not _has_dict_fields(expected, _RESOURCE_FIELDS):
        return False
    return all(
        type(actual[key]) is type(expected[key]) and actual[key] == expected[key]
        for key in _RESOURCE_FIELDS
    )


def _require_verified_release_proof(proof: object, verifier: Callable[[object], object]) -> None:
    from . import pilot_authority
    if (verifier is not pilot_authority.verify_operational_release_snapshot
            or type(proof) is not pilot_authority.VerifiedPilotOperationalRelease):
        raise ValueError("EG2_OPERATIONAL_RELEASE_UNVERIFIED")


def _thaw_verified_status_snapshot(raw_snapshot: object) -> dict[str, object]:
    if type(raw_snapshot) is not MappingProxyType or set(raw_snapshot) != _VERIFIED_STATUS_FIELDS:
        raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
    if not all(_is_deeply_immutable(item) for item in raw_snapshot.values()):
        raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
    return _thaw_verified_value(raw_snapshot)


def _has_valid_status_flags_and_commits(snapshot: Mapping[str, object]) -> bool:
    if snapshot.get("revoked") is not False or snapshot.get("consumed") is not False:
        return False
    if not isinstance(snapshot.get("test_only"), bool):
        return False
    if not _is_nonempty_str_list(snapshot.get("authorization_refs")):
        return False
    return _all_fields_satisfy(snapshot, ("source_commit", "source_tree"), _is_git_oid)


def _has_valid_status_collections(snapshot: Mapping[str, object]) -> bool:
    if not _is_valid_implementation_digests(snapshot.get("source_implementation_digests")):
        return False
    ceilings = snapshot.get("resource_ceilings")
    return _is_positive_resource_ceilings(ceilings) and ceilings["max_model_loads"] == 1


def _validate_verified_status_snapshot(snapshot: dict[str, object]) -> None:
    _require_binding(
        _all_fields_satisfy(snapshot, _VERIFIED_STATUS_DIGEST_FIELDS, _is_digest),
        "EG2_OPERATIONAL_RELEASE_STATUS_INVALID",
    )
    _require_binding(
        _all_fields_satisfy(snapshot, _VERIFIED_STATUS_TEXT_FIELDS, _is_nonblank_str),
        "EG2_OPERATIONAL_RELEASE_STATUS_INVALID",
    )
    _require_binding(_has_valid_status_flags_and_commits(snapshot), "EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
    _require_binding(_has_valid_status_collections(snapshot), "EG2_OPERATIONAL_RELEASE_STATUS_INVALID")


@dataclass(frozen=True, init=False)
class VerifiedOperationalReleaseStatus:
    """Immutable verifier-issued projection of current release and reservation state."""

    _canonical_payload: str

    @classmethod
    def _from_verifier_projection(
        cls, proof: object, *, verifier: Callable[[object], object],
    ):
        _require_verified_release_proof(proof, verifier)
        snapshot = _thaw_verified_status_snapshot(verifier(proof))
        _validate_verified_status_snapshot(snapshot)
        instance = object.__new__(cls)
        object.__setattr__(instance, "_canonical_payload", _canonical_json(snapshot))
        return instance

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)

    @property
    def test_only(self) -> bool:
        return bool(self.canonical_record()["test_only"])


def issue_verified_operational_release_status(
    proof: object, *, verifier: Callable[[object], object],
) -> VerifiedOperationalReleaseStatus:
    """Mint status only from the authority module's sealed verified proof."""
    _require_verified_release_proof(proof, verifier)
    return VerifiedOperationalReleaseStatus._from_verifier_projection(proof, verifier=verifier)


def _authority_entrypoint(callback: object, name: str) -> bool:
    while isinstance(callback, partial):
        callback = callback.func
    from . import pilot_authority
    return callable(callback) and callback is getattr(pilot_authority, name, None)


@dataclass
class _OperationalReleaseScopeState:
    binding_digest: str
    status_revalidator: Callable[[], object]
    now_utc: Callable[[], datetime]
    consume_reservation: Callable[[object], object]
    owner_thread: int
    lock: Lock
    test_harness_only: bool = False
    consumed: bool = False

    def consume(self, binding: "EG2CandidatePrecallBinding") -> None:
        with self.lock:
            if self.consumed:
                raise ValueError("EG2_OPERATIONAL_ATTEMPT_CONSUMED")
            self.consumed = True
            proof, _status = _verify_operational_scope_state(self, binding)
            if self.consume_reservation(proof) is not True:
                raise ValueError("EG2_OPERATIONAL_ATTEMPT_CONSUMED")


_OPERATIONAL_RELEASE_SCOPE: ContextVar[_OperationalReleaseScopeState | None] = ContextVar(
    "vip_fvs_operational_release_scope", default=None,
)
_LOCAL_EXPLORATORY_SCOPE: ContextVar["_LocalExploratoryScopeState | None"] = ContextVar(
    "vip_fvs_local_exploratory_scope", default=None,
)


@dataclass(frozen=True, init=False)
class VerifiedLocalExploratoryGrant:
    """Closed, digest-pinned one-run grant; the expected digest is supplied out of band."""

    _canonical_payload: str
    _seal: object

    def __init__(self, *_args, **_kwargs):
        raise TypeError("VerifiedLocalExploratoryGrant is verifier-issued")

    @classmethod
    def _issue(cls, payload: Mapping[str, object]):
        instance = object.__new__(cls)
        object.__setattr__(instance, "_canonical_payload", _canonical_json(dict(payload)))
        object.__setattr__(instance, "_seal", _LOCAL_EXPLORATORY_GRANT_SEAL)
        return instance

    def canonical_record(self) -> dict[str, object]:
        if self._seal is not _LOCAL_EXPLORATORY_GRANT_SEAL:
            raise ValueError("LOCAL_EXPLORATORY_GRANT_UNVERIFIED")
        return json.loads(self._canonical_payload)


_LOCAL_EXPLORATORY_GRANT_SEAL = object()
_LOCAL_EXPLORATORY_GRANT_FIELDS = frozenset({
    "schema_id", "grant_id", "directive_id", "owner_permission_ref", "classification",
    "test_only", "binding_sha256", "source_sha256", "source_revision_id", "workload_sha256",
    "manifest_sha256", "query_sha256", "attempt_id", "evidence_namespace", "command_sha256",
    "configuration_sha256", "runtime_identity", "resource_ceilings", "valid_from", "expires_at",
})


def _is_exploratory_precall_binding(binding: object) -> bool:
    if type(binding) is not EG2CandidatePrecallBinding:
        return False
    return binding.canonical_record().get("schema_id") == "vip07.eg2-local-exploratory-binding.v1"


def _is_sealed_exploratory_grant(grant: object) -> bool:
    return type(grant) is VerifiedLocalExploratoryGrant and grant._seal is _LOCAL_EXPLORATORY_GRANT_SEAL


def _require_exploratory_grant_envelope(
    raw: object, expected_sha256: object, binding: object,
) -> None:
    if not _is_exploratory_precall_binding(binding):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_UNAVAILABLE")
    if type(raw) is not bytes or not _is_digest(expected_sha256):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_UNAVAILABLE")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_DIGEST_MISMATCH")


def _parse_exploratory_grant_payload(raw: bytes) -> dict[str, object]:
    try:
        payload = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=_reject_nonfinite_constant("invalid constant"),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_INVALID") from exc
    if not _has_exact_dict_fields(payload, _LOCAL_EXPLORATORY_GRANT_FIELDS):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_INVALID")
    if canonical_bytes(payload) != raw:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_INVALID")
    return payload


def _expected_exploratory_grant_claims(binding: "EG2CandidatePrecallBinding") -> dict[str, object]:
    record = binding.canonical_record()
    scope = record["exploratory_execution"]
    return {
        "schema_id": "vip07.local-exploratory-one-run-grant.v1",
        "directive_id": scope["authorization"]["architect_directive_id"],
        "owner_permission_ref": scope["authorization"]["owner_permission_ref"],
        "classification": "LOCAL_EXPLORATORY",
        "test_only": False,
        "binding_sha256": binding.sha256,
        "source_sha256": scope["source"]["source_sha256"],
        "source_revision_id": scope["source"]["source_revision_id"],
        "workload_sha256": scope["workload"]["workload_sha256"],
        "manifest_sha256": scope["workload"]["manifest_sha256"],
        "query_sha256": scope["workload"]["query_sha256"],
        "attempt_id": record["attempt_id"],
        "evidence_namespace": scope["handling"]["evidence_namespace"],
        "command_sha256": hashlib.sha256(canonical_bytes(record["command"])).hexdigest(),
        "configuration_sha256": scope["execution"]["configuration_sha256"],
        "runtime_identity": record["runtime_identity"],
        "resource_ceilings": record["resource_ceilings"],
    }


def _has_valid_grant_window(payload: Mapping[str, object]) -> bool:
    valid_from = _aware_time(payload.get("valid_from"))
    expires_at = _aware_time(payload.get("expires_at"))
    if valid_from is None or expires_at is None:
        return False
    return valid_from < expires_at


def _exploratory_grant_claims_match(
    payload: Mapping[str, object], expected_claims: Mapping[str, object],
) -> bool:
    if not _is_nonblank_str(payload.get("grant_id")):
        return False
    if any(payload.get(key) != value for key, value in expected_claims.items()):
        return False
    return _has_valid_grant_window(payload)


def verify_local_exploratory_grant(
    raw: bytes, *, expected_sha256: str, binding: "EG2CandidatePrecallBinding",
) -> VerifiedLocalExploratoryGrant:
    """Verify exact canonical claims against a separately supplied Architect grant digest."""
    _require_exploratory_grant_envelope(raw, expected_sha256, binding)
    payload = _parse_exploratory_grant_payload(raw)
    if payload.get("test_only") is not False:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_TEST_ONLY_REFUSED")
    if not _exploratory_grant_claims_match(payload, _expected_exploratory_grant_claims(binding)):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_SCOPE_MISMATCH")
    if not _is_positive_resource_ceilings(payload.get("resource_ceilings"), exact_dict=True):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_RESOURCE_LIMITS_INVALID")
    return VerifiedLocalExploratoryGrant._issue(payload)


def _aware_time(value: object) -> datetime | None:
    if type(value) is not str:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else None


@dataclass
class _LocalExploratoryScopeState:
    binding_sha256: str
    grant: VerifiedLocalExploratoryGrant
    consume_reservation: Callable[[VerifiedLocalExploratoryGrant], object]
    now_utc: Callable[[], datetime]
    owner_thread: int
    lock: Lock
    consumed: bool = False

    def consume(self, binding: "EG2CandidatePrecallBinding") -> None:
        with self.lock:
            if get_ident() != self.owner_thread:
                raise ValueError("LOCAL_EXPLORATORY_SCOPE_THREAD_MISMATCH")
            if self.consumed:
                raise ValueError("LOCAL_EXPLORATORY_GRANT_CONSUMED")
            _verify_local_exploratory_scope_state(self, binding)
            self.consumed = True
            if self.consume_reservation(self.grant) is not True:
                raise ValueError("LOCAL_EXPLORATORY_GRANT_CONSUMED")


def _is_valid_exploratory_scope_args(
    binding: object, grant: object, consume_reservation: object, now_utc: object,
) -> bool:
    if type(binding) is not EG2CandidatePrecallBinding or not _is_sealed_exploratory_grant(grant):
        return False
    return callable(consume_reservation) and callable(now_utc)


@contextmanager
def local_exploratory_scope(
    binding: "EG2CandidatePrecallBinding", grant: VerifiedLocalExploratoryGrant, *,
    consume_reservation: Callable[[VerifiedLocalExploratoryGrant], object],
    now_utc: Callable[[], datetime],
):
    """Carry a verified one-shot local grant to the frozen loader's delegated validator."""
    if _LOCAL_EXPLORATORY_SCOPE.get() is not None:
        raise ValueError("LOCAL_EXPLORATORY_SCOPE_NESTED")
    if not _is_valid_exploratory_scope_args(binding, grant, consume_reservation, now_utc):
        raise ValueError("LOCAL_EXPLORATORY_AUTHORIZATION_UNAVAILABLE")
    state = _LocalExploratoryScopeState(
        binding.sha256, grant, consume_reservation, now_utc, get_ident(), Lock(),
    )
    _verify_local_exploratory_scope_state(state, binding)
    token = _LOCAL_EXPLORATORY_SCOPE.set(state)
    try:
        yield
    finally:
        _LOCAL_EXPLORATORY_SCOPE.reset(token)


def _is_within_aware_window(
    now: datetime | None, start: datetime | None, end: datetime | None,
) -> bool:
    if now is None or start is None:
        return False
    return end is not None and start <= now < end


def _verify_local_exploratory_scope_state(
    state: _LocalExploratoryScopeState, binding: "EG2CandidatePrecallBinding",
) -> None:
    if type(binding) is not EG2CandidatePrecallBinding or binding.sha256 != state.binding_sha256:
        raise ValueError("LOCAL_EXPLORATORY_BINDING_MISMATCH")
    _require_binding(_is_sealed_exploratory_grant(state.grant), "LOCAL_EXPLORATORY_BINDING_MISMATCH")
    payload = state.grant.canonical_record()
    _require_binding(
        payload.get("binding_sha256") == state.binding_sha256,
        "LOCAL_EXPLORATORY_BINDING_MISMATCH",
    )
    now = _aware_time(state.now_utc().isoformat())
    _require_binding(
        _is_within_aware_window(now, _aware_time(payload.get("valid_from")), _aware_time(payload.get("expires_at"))),
        "LOCAL_EXPLORATORY_GRANT_EXPIRED_OR_INACTIVE",
    )


def ensure_local_exploratory_scope_active(binding: "EG2CandidatePrecallBinding") -> None:
    """Recheck the bound grant interval immediately before each later operation."""
    state = _LOCAL_EXPLORATORY_SCOPE.get()
    if state is None:
        raise ValueError("LOCAL_EXPLORATORY_AUTHORIZATION_UNAVAILABLE")
    if get_ident() != state.owner_thread:
        raise ValueError("LOCAL_EXPLORATORY_SCOPE_THREAD_MISMATCH")
    _verify_local_exploratory_scope_state(state, binding)


def operational_release_scope(
    binding: "EG2CandidatePrecallBinding", *,
    status_revalidator: Callable[[], object],
    consume_reservation: Callable[[object], object],
    now_utc: Callable[[], datetime],
    _test_only_harness_token: object | None = None,
):
    """Bind live verifier authority and one atomic attempt to a frozen-loader call."""
    from . import pilot_runtime
    test_harness_only = (
        _test_only_harness_token is not None
        and _test_only_harness_token is getattr(pilot_runtime, "_TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN", None)
    )
    return _operational_release_scope(
        binding, status_revalidator=status_revalidator, consume_reservation=consume_reservation,
        now_utc=now_utc, test_harness_only=test_harness_only,
    )


def _is_operational_precall_binding(binding: object) -> bool:
    if type(binding) is not EG2CandidatePrecallBinding:
        return False
    return binding.canonical_record().get("schema_id") == "vip07.eg2-operational-pilot-binding.v1"


def _is_valid_operational_scope_args(
    binding: object, status_revalidator: object, consume_reservation: object, now_utc: object,
) -> bool:
    if not _is_operational_precall_binding(binding) or not callable(now_utc):
        return False
    return (
        _authority_entrypoint(status_revalidator, "revalidate_operational_release_status")
        and _authority_entrypoint(consume_reservation, "consume_operational_reservation")
    )


@contextmanager
def _operational_release_scope(
    binding: "EG2CandidatePrecallBinding", *, status_revalidator: Callable[[], object],
    consume_reservation: Callable[[object], object], now_utc: Callable[[], datetime],
    test_harness_only: bool,
):
    if _OPERATIONAL_RELEASE_SCOPE.get() is not None:
        raise ValueError("EG2_OPERATIONAL_SCOPE_NESTED")
    if not _is_valid_operational_scope_args(binding, status_revalidator, consume_reservation, now_utc):
        raise ValueError("EG2_OPERATIONAL_RELEASE_UNAVAILABLE")
    state = _OperationalReleaseScopeState(
        binding_digest=binding.sha256, status_revalidator=status_revalidator, now_utc=now_utc,
        consume_reservation=consume_reservation, owner_thread=get_ident(), lock=Lock(),
        test_harness_only=test_harness_only,
    )
    _verify_operational_scope_state(state, binding)
    token = _OPERATIONAL_RELEASE_SCOPE.set(state)
    try:
        yield
    finally:
        _OPERATIONAL_RELEASE_SCOPE.reset(token)


def _as_aware_datetime(value: object) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("EG2_OPERATIONAL_RELEASE_TIME_INVALID")
    return value.astimezone(timezone.utc)


def _snapshot_is_active_for_scope(snapshot: Mapping[str, object], test_harness_only: bool) -> bool:
    if snapshot.get("issuer_status") != "ACTIVE_VERIFIED":
        return False
    if snapshot.get("revoked") is not False or snapshot.get("consumed") is not False:
        return False
    return not (snapshot.get("test_only") is True and not test_harness_only)


def _snapshot_matches_validator_digest(
    snapshot: Mapping[str, object], execution: Mapping[str, object],
) -> bool:
    validator_digest = execution["execution"]["operational_validator_sha256"]
    current_validator_digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return (
        snapshot.get("operational_validator_sha256") == validator_digest
        and validator_digest == current_validator_digest
    )


def _snapshot_matches_binding_sections(
    snapshot: Mapping[str, object], record: Mapping[str, object],
) -> bool:
    execution = record["operational_execution"]
    if snapshot.get("attempt_id") != record.get("attempt_id"):
        return False
    if not _mappings_agree_on_keys(snapshot, execution["release"], _OPERATIONAL_RELEASE_SNAPSHOT_KEYS):
        return False
    if not _mappings_agree_on_keys(snapshot, execution["source_workload"], _OPERATIONAL_WORKLOAD_SNAPSHOT_KEYS):
        return False
    if not _mappings_agree_on_keys(snapshot, execution["build_authority"], _OPERATIONAL_BUILD_SNAPSHOT_KEYS):
        return False
    return _snapshot_matches_validator_digest(snapshot, execution)


def _snapshot_matches_derived_identities(
    snapshot: Mapping[str, object], record: Mapping[str, object],
) -> bool:
    build = record["operational_execution"]["build_authority"]
    if snapshot.get("execution_identity_sha256") != operational_execution_identity_sha256(record):
        return False
    if snapshot.get("runtime_representation_identity_sha256") != operational_runtime_representation_identity_sha256(record):
        return False
    if snapshot.get("source_window_authorization_sha256") != operational_source_window_authorization_sha256(record):
        return False
    if snapshot.get("build_authority_sha256") != build.get("envelope_sha256"):
        return False
    return _typed_resource_ceilings_equal(snapshot.get("resource_ceilings"), record.get("resource_ceilings"))


def _revalidate_operational_status(
    state: _OperationalReleaseScopeState,
) -> tuple[object, VerifiedOperationalReleaseStatus]:
    from . import pilot_authority
    proof = state.status_revalidator()
    if type(proof) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise ValueError("EG2_OPERATIONAL_RELEASE_UNAVAILABLE")
    status = issue_verified_operational_release_status(
        proof, verifier=pilot_authority.verify_operational_release_snapshot,
    )
    return proof, status


def _require_matching_operational_snapshot(
    snapshot: Mapping[str, object], record: Mapping[str, object], test_harness_only: bool,
) -> None:
    if not _snapshot_is_active_for_scope(snapshot, test_harness_only):
        raise ValueError("EG2_OPERATIONAL_RELEASE_MISMATCH")
    if not _snapshot_matches_binding_sections(snapshot, record):
        raise ValueError("EG2_OPERATIONAL_RELEASE_MISMATCH")
    if not _snapshot_matches_derived_identities(snapshot, record):
        raise ValueError("EG2_OPERATIONAL_RELEASE_MISMATCH")


def _verify_operational_scope_state(
    state: _OperationalReleaseScopeState, binding: "EG2CandidatePrecallBinding",
) -> tuple[object, VerifiedOperationalReleaseStatus]:
    if state.owner_thread != get_ident():
        raise ValueError("EG2_OPERATIONAL_SCOPE_THREAD_MISMATCH")
    if state.binding_digest != binding.sha256:
        raise ValueError("EG2_OPERATIONAL_BINDING_MISMATCH")
    proof, status = _revalidate_operational_status(state)
    record = binding.canonical_record()
    _require_matching_operational_snapshot(status.canonical_record(), record, state.test_harness_only)
    release = record["operational_execution"]["release"]
    now = _as_aware_datetime(state.now_utc())
    if not (_as_aware_datetime(release.get("valid_from")) <= now < _as_aware_datetime(release.get("expires_at"))):
        raise ValueError("EG2_OPERATIONAL_RELEASE_INACTIVE")
    return proof, status


_PRECALL_SCHEMA_FIELD_SETS = frozenset({
    _TOP_LEVEL_FIELDS, _OPERATIONAL_BINDING_FIELDS, _LOCAL_EXPLORATORY_BINDING_FIELDS,
})
_SCOPED_PRECALL_MODES: dict[frozenset[str], tuple[tuple[str, str, str], str]] = {
    _OPERATIONAL_BINDING_FIELDS: (
        (
            "vip07.eg2-operational-pilot-binding.v1",
            "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY",
            "REAL_EG2_PILOT",
        ),
        "operational",
    ),
    _LOCAL_EXPLORATORY_BINDING_FIELDS: (
        (
            "vip07.eg2-local-exploratory-binding.v1",
            "VIP07-R251-ISOLATED-LOCAL-EXPLORATORY-EXECUTION",
            "LOCAL_EXPLORATORY",
        ),
        "exploratory",
    ),
}
_SYNTHETIC_CAMPAIGNS: tuple[tuple[tuple[str, str, str, str], str], ...] = (
    (
        (
            "VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION",
            "vip07-r221-eg2-shared-retrieval-006",
            "attempt-006",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006",
        ),
        "r221",
    ),
    (
        (
            "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
            "vip07-r223-eg2-shared-retrieval-007",
            "attempt-007",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007",
        ),
        "r223",
    ),
    (("VIP-OP06-B12", "vip-op06-b12", "attempt-001", _OP06_OUTPUT), "op06"),
)
_SYNTHETIC_EVIDENCE_PARENTS = {
    "r221": "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006",
    "r223": "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007",
    "op06": _OP06_OUTPUT,
}
_PRECALL_REQUIRED_TEXT_FIELDS = (
    "model_revision", "lexical_interpreter", "runtime_identity", "point_revision_id",
    "video_revision_id", "output_root", "campaign_id", "environment_prefix",
    "model_root", "python_version", "platform", "device", "weight_dtype",
)
_EXPLORATORY_COMMAND_FLAGS = (
    "--manifest", "--binding", "--grant", "--preflight", "--receipt", "--qualification-binding",
)
_EXECUTION_MODES = frozenset({"preflight-only", "actual-qualification"})
_LOCAL_V2_SERVING_DIGEST_FIELDS = (
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "qualification_preflight_sha256", "qualification_receipt_sha256",
    "historical_binding_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
    "video_profile_fingerprint", "reservation_root_sha256",
)
_LOCAL_V2_SERVING_PINNED_FIELDS = (
    "model_root", "runtime_identity", "model_revision", "model_inventory_sha256",
    "weights_sha256", "processor_digest", "runtime_lock_sha256", "package_set_sha256",
)


def _single_flag_value(command: list[str], flag: str) -> str | None:
    if command.count(flag) != 1:
        return None
    index = command.index(flag)
    return command[index + 1] if index + 1 < len(command) else None


def _classify_synthetic_precall_mode(value: Mapping[str, object]) -> str | None:
    if (value.get("schema_id"), value.get("operational_scope")) != (
        "vip07.eg2-candidate-precall-binding.v3", "SYNTHETIC_ONLY",
    ):
        return None
    candidate = (
        value.get("task_id"), value.get("campaign_id"),
        value.get("attempt_id"), value.get("output_root"),
    )
    for expected, mode in _SYNTHETIC_CAMPAIGNS:
        if candidate == expected:
            return mode
    return None


def _classify_precall_mode(value: dict[str, object]) -> str:
    scoped_spec = _SCOPED_PRECALL_MODES.get(frozenset(value))
    if scoped_spec is not None:
        expected_identity, mode = scoped_spec
        if (value.get("schema_id"), value.get("task_id"), value.get("operational_scope")) != expected_identity:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:AUTHORITY")
        return mode
    synthetic_mode = _classify_synthetic_precall_mode(value)
    if synthetic_mode is None:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:AUTHORITY")
    return synthetic_mode


def _validate_operational_section_digests(
    section_value: Mapping[str, object], section: str,
) -> None:
    for key, item in section_value.items():
        if key.endswith("sha256") and not _is_digest(item):
            raise ValueError(f"EG2_PRECALL_BINDING_INVALID:OPERATIONAL_{section.upper()}_DIGEST")


def _validate_operational_sections(execution: Mapping[str, object]) -> None:
    for section, required in _OPERATIONAL_SUBFIELDS.items():
        section_value = execution.get(section)
        if not _has_dict_fields(section_value, required):
            raise ValueError(f"EG2_PRECALL_BINDING_INVALID:OPERATIONAL_{section.upper()}")
        _validate_operational_section_digests(section_value, section)


def _is_valid_operational_build(build: Mapping[str, object]) -> bool:
    if not _is_digest(build.get("envelope_sha256")):
        return False
    if not _all_fields_satisfy(build, ("source_commit", "source_tree"), _is_git_oid):
        return False
    return _is_valid_implementation_digests(build.get("source_implementation_digests"))


def _is_valid_operational_release(release: Mapping[str, object]) -> bool:
    if not _all_fields_satisfy(release, ("issuer_id", "valid_from", "expires_at"), _is_nonblank_str):
        return False
    return type(release.get("revoked")) is bool and type(release.get("test_only")) is bool


def _is_valid_operational_authority(execution: Mapping[str, object]) -> bool:
    if execution["build_authority"].get("operation") != "BUILD":
        return False
    if execution["release"].get("revoked") is not False:
        return False
    if not _is_nonempty_str_list(execution["source_workload"].get("authorization_refs")):
        return False
    return _is_nonempty_str_list(execution["execution"].get("command"))


def _validate_operational_workload(workload: Mapping[str, object]) -> None:
    workload_keys = ("source_id", "corpus_id", "reservation_id", "evidence_namespace")
    if not _all_fields_satisfy(workload, workload_keys, _is_nonblank_str):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_SOURCE_WORKLOAD")
    if not _is_nonroot_canonical_abs_path(workload["evidence_namespace"], exact_str=False):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_EVIDENCE_NAMESPACE")


def _validate_precall_operational_execution(value: Mapping[str, object]) -> None:
    execution = value.get("operational_execution")
    _require_binding(
        _has_dict_fields(execution, _OPERATIONAL_EXECUTION_FIELDS),
        "EG2_PRECALL_BINDING_INVALID:OPERATIONAL_FIELDS",
    )
    _validate_operational_sections(execution)
    _require_binding(
        _is_valid_operational_build(execution["build_authority"]),
        "EG2_PRECALL_BINDING_INVALID:OPERATIONAL_BUILD",
    )
    _require_binding(
        _is_valid_operational_release(execution["release"]),
        "EG2_PRECALL_BINDING_INVALID:OPERATIONAL_RELEASE",
    )
    _validate_operational_workload(execution["source_workload"])
    _require_binding(
        _is_valid_operational_authority(execution),
        "EG2_PRECALL_BINDING_INVALID:OPERATIONAL_AUTHORITY",
    )


def _is_valid_exploratory_source(source: Mapping[str, object]) -> bool:
    text_keys = ("source_id", "source_revision_id", "authorization_ref")
    if not _all_fields_satisfy(source, text_keys, _is_exact_nonblank_str):
        return False
    return _is_digest(source.get("source_sha256"))


def _is_valid_exploratory_workload(workload: Mapping[str, object]) -> bool:
    digest_keys = ("manifest_sha256", "workload_sha256", "query_sha256", "windows_sha256")
    if not _all_fields_satisfy(workload, digest_keys, _is_digest):
        return False
    query = workload.get("query")
    if not _is_exact_nonblank_str(query):
        return False
    return hashlib.sha256(query.encode("utf-8")).hexdigest() == workload["query_sha256"]


def _is_valid_exploratory_local_execution(
    local_execution: Mapping[str, object], value: Mapping[str, object],
) -> bool:
    if not isinstance(local_execution.get("command"), list) or local_execution["command"] != value.get("command"):
        return False
    if not _is_digest(local_execution.get("configuration_sha256")):
        return False
    return _mappings_agree_on_keys(local_execution, value, ("runtime_identity", "attempt_id"))


def _is_valid_exploratory_handling(
    handling: Mapping[str, object], value: Mapping[str, object],
) -> bool:
    namespace_value = handling.get("evidence_namespace")
    if not _is_nonroot_canonical_abs_path(namespace_value, exact_str=True):
        return False
    if handling.get("network_access") is not False or handling.get("admission") != "NONE":
        return False
    return _aware_time(handling.get("retention_until")) is not None and namespace_value == value.get("output_root")


def _validate_exploratory_section_shapes(sections: Mapping[str, object]) -> None:
    for section, required in _LOCAL_EXPLORATORY_SUBFIELDS.items():
        if not _has_dict_fields(sections.get(section), required):
            raise ValueError(f"EG2_PRECALL_BINDING_INVALID:EXPLORATORY_{section.upper()}")


def _validate_precall_exploratory_execution(value: Mapping[str, object]) -> None:
    sections = value.get("exploratory_execution")
    _require_binding(
        _has_dict_fields(sections, _LOCAL_EXPLORATORY_SECTIONS),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_FIELDS",
    )
    _validate_exploratory_section_shapes(sections)
    _require_binding(
        _is_valid_exploratory_source(sections["source"]),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_SOURCE",
    )
    _require_binding(
        _is_valid_exploratory_workload(sections["workload"]),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_WORKLOAD",
    )
    _require_binding(
        _is_valid_exploratory_local_execution(sections["execution"], value),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_EXECUTION",
    )
    _require_binding(
        _all_fields_satisfy(
            sections["authorization"], ("owner_permission_ref", "architect_directive_id"), _is_exact_nonblank_str,
        ),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_AUTHORIZATION",
    )
    _require_binding(
        _is_valid_exploratory_handling(sections["handling"], value),
        "EG2_PRECALL_BINDING_INVALID:EXPLORATORY_HANDLING",
    )


def _are_valid_precall_resource_ceilings(limits: object, mode: str) -> bool:
    if not _has_dict_fields(limits, _RESOURCE_FIELDS):
        return False
    if mode not in {"operational", "exploratory"}:
        return limits == _REQUIRED_LIMITS
    if not _is_positive_resource_ceilings(limits) or limits["max_model_loads"] != 1:
        return False
    return mode != "exploratory" or limits["max_encoded_inputs"] == 4


def _validate_precall_common_fields(value: Mapping[str, object]) -> None:
    _require_valid_fields(value, ("source_commit", "source_tree"), _is_git_oid, "EG2_PRECALL_BINDING_INVALID")
    _require_binding(
        _is_valid_implementation_digests(value.get("source_implementation_digests")),
        "EG2_PRECALL_BINDING_INVALID:SOURCE_IMPLEMENTATION_DIGESTS",
    )
    _require_binding(
        (value.get("point_profile_id"), value.get("video_profile_id")) == (
            "vip07-real-eg2-point-direct-modality-v2",
            "vip07-real-eg2-video-direct-modality-v2",
        ),
        "EG2_PRECALL_BINDING_INVALID:PROFILE_PAIR",
    )
    _require_binding(
        _all_fields_satisfy(value, _DIGEST_FIELDS, _is_digest),
        "EG2_PRECALL_BINDING_INVALID:DIGEST",
    )
    _require_valid_fields(value, _PRECALL_REQUIRED_TEXT_FIELDS, _is_nonblank_str, "EG2_PRECALL_BINDING_INVALID")
    _require_binding(_is_nonempty_str_list(value.get("command")), "EG2_PRECALL_BINDING_INVALID:COMMAND")


def _is_valid_exploratory_command(command: list[str], interpreter: str) -> bool:
    if command[0] != interpreter or command[1:3] != ["-m", "vip_fvs.local_exploratory"]:
        return False
    bound_args = command[3:]
    if len(bound_args) != 12 or tuple(bound_args[::2]) != _EXPLORATORY_COMMAND_FLAGS:
        return False
    return all(_is_canonical_abs_path(path, exact_str=False) for path in bound_args[1::2])


def _validate_op06_command_flags(value: Mapping[str, object]) -> None:
    command = value["command"]
    for flag, key in (("--campaign-id", "campaign_id"), ("--work-root", "output_root")):
        if _single_flag_value(command, flag) != value[key]:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:OP06_COMMAND")


def _has_required_qualification_flags(command: list[str]) -> bool:
    if "direct-modality-v2" not in command or _single_flag_value(command, "--execution-mode") not in _EXECUTION_MODES:
        return False
    return "--precall-binding" in command and "--execution-release" in command


def _is_valid_qualification_command(value: Mapping[str, object], mode: str) -> bool:
    command = value["command"]
    if command[0] != value["lexical_interpreter"]:
        return False
    if mode != "operational" and value["output_root"] != _SYNTHETIC_EVIDENCE_PARENTS[mode]:
        return False
    if command[1:4] != ["-m", "vip_fvs.eg2_qualification", "--representation-version"]:
        return False
    return _has_required_qualification_flags(command)


def _validate_exploratory_command_and_digest(value: Mapping[str, object]) -> None:
    if not _is_valid_exploratory_command(value["command"], value["lexical_interpreter"]):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_COMMAND")
    if value["exploratory_execution"]["execution"]["configuration_sha256"] != local_exploratory_configuration_sha256(value):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_CONFIGURATION_DIGEST")


def _validate_precall_command_and_digests(value: Mapping[str, object], mode: str) -> None:
    if mode == "exploratory":
        _validate_exploratory_command_and_digest(value)
        return
    if mode == "op06":
        _validate_op06_command_flags(value)
    if not _is_valid_qualification_command(value, mode):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXECUTION")
    if mode == "operational" and value["operational_execution"]["release"]["operational_scope_sha256"] != operational_scope_sha256(value):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_SCOPE_DIGEST")


def _validate_precall_mode_sections(value: Mapping[str, object], mode: str) -> None:
    if mode == "operational":
        _validate_precall_operational_execution(value)
    if not _mappings_agree_on_keys(value, _PINNED_MODEL, tuple(_PINNED_MODEL)):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:PINNED_MODEL_OR_RUNTIME")
    if mode == "exploratory":
        _validate_precall_exploratory_execution(value)


@dataclass(frozen=True)
class EG2CandidatePrecallBinding:
    """An immutable canonical commitment; the digest is trusted out of band."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "EG2CandidatePrecallBinding":
        if not isinstance(value, dict) or frozenset(value) not in _PRECALL_SCHEMA_FIELD_SETS:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SCHEMA_FIELDS")
        mode = _classify_precall_mode(value)
        _validate_precall_mode_sections(value, mode)
        if not _are_valid_precall_resource_ceilings(value.get("resource_ceilings"), mode):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:RESOURCE_CEILINGS")
        _validate_precall_common_fields(value)
        _validate_precall_command_and_digests(value, mode)
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "EG2CandidatePrecallBinding":
        try:
            value = json.loads(
                raw,
                object_pairs_hook=_reject_duplicate_pairs,
                parse_constant=_reject_nonfinite_constant("EG2_PRECALL_BINDING_INVALID:NONFINITE"),
            )
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:JSON") from exc
        return cls.from_mapping(value)

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)

    @property
    def sha256(self) -> str:
        schema_id = self.canonical_record().get("schema_id")
        if schema_id == "vip07.eg2-operational-pilot-binding.v1":
            return hashlib.sha256(canonical_bytes(self.canonical_record())).hexdigest()
        if schema_id == "vip07.eg2-local-exploratory-binding.v1":
            return hashlib.sha256(
                _LOCAL_EXPLORATORY_BINDING_DOMAIN + canonical_bytes(self.canonical_record())
            ).hexdigest()
        return hashlib.sha256(self._canonical_payload.encode("ascii")).hexdigest()

    @property
    def campaign_id(self) -> str:
        return str(self.canonical_record()["campaign_id"])


def load_trusted_precall_binding(path: str | Path, *, expected_digest: str) -> EG2CandidatePrecallBinding:
    """Read a regular non-symlink binding and verify its externally supplied digest."""
    source = Path(path)
    if source.is_symlink() or not source.is_file():
        raise ValueError("EG2_PRECALL_BINDING_PATH_INVALID")
    binding = EG2CandidatePrecallBinding.from_json(source.read_bytes())
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_PRECALL_BINDING_DIGEST_MISMATCH")
    return binding


def _validate_local_v2_serving_digests(value: Mapping[str, object]) -> None:
    _require_valid_fields(
        value, _LOCAL_V2_SERVING_DIGEST_FIELDS, _is_digest, "EG2_LOCAL_V2_SERVING_BINDING_INVALID",
    )
    _require_valid_fields(
        value, ("application_commit", "application_tree"), _is_git_oid, "EG2_LOCAL_V2_SERVING_BINDING_INVALID",
    )
    if not _is_valid_implementation_digests(value.get("application_implementation_digests")):
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:IMPLEMENTATION_DIGESTS")


def _matches_local_v2_serving_pinned_runtime(value: Mapping[str, object]) -> bool:
    if value.get("representation_version") != "direct-modality-v2":
        return False
    return _mappings_agree_on_keys(value, _PINNED_MODEL, _LOCAL_V2_SERVING_PINNED_FIELDS)


@dataclass(frozen=True)
class LocalV2ServingPrecallBinding:
    """Purpose-specific current-serving commitment kept separate from historical qualification."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "LocalV2ServingPrecallBinding":
        _require_binding(
            _has_dict_fields(value, _LOCAL_V2_SERVING_BINDING_FIELDS),
            "EG2_LOCAL_V2_SERVING_BINDING_INVALID:FIELDS",
        )
        _require_binding(
            (value.get("schema_id"), value.get("task_id"), value.get("operational_scope")) == (
                "vip07.eg2-local-v2-serving-binding.v1",
                "VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION",
                "LOCAL_V2_SERVING",
            ),
            "EG2_LOCAL_V2_SERVING_BINDING_INVALID:IDENTITY",
        )
        _validate_local_v2_serving_digests(value)
        _require_binding(
            _matches_local_v2_serving_pinned_runtime(value),
            "EG2_LOCAL_V2_SERVING_BINDING_INVALID:PINNED_RUNTIME",
        )
        _require_binding(
            _is_canonical_abs_path(value.get("reservation_root"), exact_str=True),
            "EG2_LOCAL_V2_SERVING_BINDING_INVALID:RESERVATION_ROOT",
        )
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "LocalV2ServingPrecallBinding":
        if type(raw) is bytes:
            raw = raw.decode("utf-8", "strict")
        if type(raw) is not str:
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:JSON")
        try:
            value = json.loads(raw, object_pairs_hook=_reject_duplicate_pairs)
        except (json.JSONDecodeError, RecursionError) as exc:
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:JSON") from exc
        binding = cls.from_mapping(value)
        if binding.sha256_bytes != raw.encode("utf-8"):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:NONCANONICAL")
        return binding

    @property
    def sha256_bytes(self) -> bytes:
        return self._canonical_payload.encode("utf-8")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.sha256_bytes).hexdigest()

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)


def load_local_v2_serving_binding(path: str | Path, *, expected_digest: str) -> LocalV2ServingPrecallBinding:
    source = Path(path)
    if not _is_digest(expected_digest):
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_UNAVAILABLE")
    raw = _read_nofollow_regular_file(
        source,
        unavailable_error="EG2_LOCAL_V2_SERVING_BINDING_UNAVAILABLE",
        invalid_error="EG2_LOCAL_V2_SERVING_BINDING_PATH_INVALID",
    )
    if hashlib.sha256(raw).hexdigest() != expected_digest:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_DIGEST_MISMATCH")
    return LocalV2ServingPrecallBinding.from_json(raw)


def validate_local_v2_serving_binding(
    binding: LocalV2ServingPrecallBinding, *, expected_digest: str,
    expected_values: Mapping[str, object],
) -> LocalV2ServingPrecallBinding:
    if type(binding) is not LocalV2ServingPrecallBinding or binding.sha256 != expected_digest:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_DIGEST_MISMATCH")
    if not _has_mapping_fields(expected_values, _LOCAL_V2_SERVING_BINDING_FIELDS):
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_EXPECTED_FIELDS_INVALID")
    if binding.canonical_record() != dict(expected_values):
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_MISMATCH")
    return binding


def validate_mode_bound_release(
    binding: EG2CandidatePrecallBinding, *, requested_mode: str, release_mode: object,
) -> None:
    """Require CLI, immutable binding command, and release to agree on the mode."""
    if requested_mode not in _EXECUTION_MODES:
        raise ValueError("EG2_EXECUTION_MODE_INVALID")
    bound_mode = _single_flag_value(binding.canonical_record()["command"], "--execution-mode")
    if bound_mode != requested_mode or release_mode != requested_mode:
        raise ValueError("EG2_EXECUTION_MODE_BINDING_MISMATCH")


def validate_qualification_candidate(
    binding: EG2CandidatePrecallBinding, *, expected_digest: str, expected_values: Mapping[str, object],
) -> None:
    """Check OP06 metadata only. Model construction requires a separate B12 claim."""
    if type(binding) is not EG2CandidatePrecallBinding:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:TYPE")
    record = binding.canonical_record()
    if record.get("task_id") != "VIP-OP06-B12":
        validate_trusted_precall_binding(binding, expected_digest=expected_digest, expected_values=expected_values)
        return
    validated = EG2CandidatePrecallBinding.from_mapping(record)
    _require_binding(validated.sha256 == expected_digest, "EG2_PRECALL_BINDING_MISMATCH")
    if not isinstance(expected_values, Mapping) or record != expected_values:
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")


def _expected_precall_dotted_paths(*, operational: bool) -> set[str]:
    prefix = "operational_execution" if operational else "exploratory_execution"
    subfields = _OPERATIONAL_SUBFIELDS if operational else _LOCAL_EXPLORATORY_SUBFIELDS
    excluded = "release" if operational else ""
    expected_paths = set(_TOP_LEVEL_FIELDS)
    for section, fields in subfields.items():
        if section != excluded:
            expected_paths.update(f"{prefix}.{section}.{field}" for field in fields)
    return expected_paths


def _lookup_dotted_path(record: Mapping[str, object], path: str) -> object:
    current: object = record
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _validate_synthetic_expected_values(
    record: Mapping[str, object], expected_values: Mapping[str, object],
) -> None:
    if set(expected_values) - _TOP_LEVEL_FIELDS:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if any(record.get(name) != expected for name, expected in expected_values.items()):
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")


def _validate_scoped_expected_values(
    record: Mapping[str, object], expected_values: Mapping[str, object], *, operational: bool,
) -> None:
    if set(expected_values) != _expected_precall_dotted_paths(operational=operational):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if any(_lookup_dotted_path(record, name) != expected for name, expected in expected_values.items()):
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")


def _validate_expected_precall_values(
    record: Mapping[str, object], expected_values: object, schema_id: object,
) -> None:
    if not isinstance(expected_values, Mapping):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if schema_id == "vip07.eg2-operational-pilot-binding.v1":
        _validate_scoped_expected_values(record, expected_values, operational=True)
    elif schema_id == "vip07.eg2-local-exploratory-binding.v1":
        _validate_scoped_expected_values(record, expected_values, operational=False)
    else:
        _validate_synthetic_expected_values(record, expected_values)


def _consume_precall_scope(binding: EG2CandidatePrecallBinding, schema_id: object) -> None:
    if schema_id == "vip07.eg2-operational-pilot-binding.v1":
        release_scope = _OPERATIONAL_RELEASE_SCOPE.get()
        if release_scope is None:
            raise ValueError("EG2_OPERATIONAL_RELEASE_UNAVAILABLE")
        _verify_operational_scope_state(release_scope, binding)
        # Shared across copied contexts; consumption survives constructor failure.
        release_scope.consume(binding)
        return
    if schema_id != "vip07.eg2-local-exploratory-binding.v1":
        raise ValueError("EG2_PRECALL_BINDING_RETIRED")
    local_scope = _LOCAL_EXPLORATORY_SCOPE.get()
    if local_scope is None:
        raise ValueError("LOCAL_EXPLORATORY_AUTHORIZATION_UNAVAILABLE")
    _verify_local_exploratory_scope_state(local_scope, binding)
    # One-shot authority is consumed before returning to the unchanged loader.
    local_scope.consume(binding)


def validate_trusted_precall_binding(
    binding: EG2CandidatePrecallBinding,
    *,
    expected_digest: str,
    expected_values: Mapping[str, object],
    before_load: Callable[[], object] | None = None,
) -> EG2CandidatePrecallBinding:
    """Compare trusted expected values before optionally crossing a load boundary."""
    if type(binding) is not EG2CandidatePrecallBinding:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:TYPE")
    record = binding.canonical_record()
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_PRECALL_BINDING_DIGEST_MISMATCH")
    schema_id = record.get("schema_id")
    _validate_expected_precall_values(record, expected_values, schema_id)
    _consume_precall_scope(binding, schema_id)
    if before_load is not None:
        before_load()
    return binding


_ORDINARY_V2_BUILD_BINDING_DOMAIN = b"VIP07:ORDINARY-V2-BUILD-PRECALL:v1\x00"
_ORDINARY_V2_BUILD_BINDING_FIELDS = frozenset({
    "schema_id", "build_scope", "issuer_ref", "grant_id", "release_sha256",
    "trust_config_sha256", "status_snapshot_sha256", "reservation_id",
    "reservation_record_sha256", "test_only",
})
_ORDINARY_V2_BUILD_DIGEST_FIELDS = (
    "release_sha256", "trust_config_sha256", "status_snapshot_sha256",
    "reservation_id", "reservation_record_sha256",
)


def _is_non_nul_exact_str(value: object) -> bool:
    if type(value) is not str or not value:
        return False
    return "\x00" not in value


def _normalize_ordinary_scope_sequences(raw_scope: Mapping[str, object]) -> dict[str, object]:
    scope_values = dict(raw_scope)
    for sequence_field in ("window_fingerprints", "prepared_frame_ids"):
        if isinstance(scope_values.get(sequence_field), list):
            scope_values[sequence_field] = tuple(scope_values[sequence_field])
    return scope_values


def _validate_ordinary_build_scope(raw_scope: object, test_only: object) -> None:
    from .source_authority.contracts import OrdinaryV2BuildScope

    if not isinstance(raw_scope, dict):
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE")
    try:
        scope = OrdinaryV2BuildScope(**_normalize_ordinary_scope_sequences(raw_scope))
    except (TypeError, ValueError) as exc:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE") from exc
    if canonical_bytes(scope.to_dict()) != canonical_bytes(raw_scope) or type(test_only) is not bool:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE")


def _has_sealed_ordinary_build_authority(release: object, reservation: object) -> bool:
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )

    if type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL:
        return False
    return type(reservation) is OrdinaryV2BuildReservation and reservation._seal is _RESERVATION_SEAL


def _expected_ordinary_build_record(release: object, reservation: object) -> dict[str, object]:
    return {
        "schema_id": "vip07.ordinary-v2-build-precall.v1",
        "build_scope": release.payload.scope.to_dict(),
        "issuer_ref": release.payload.issuer_ref,
        "grant_id": release.payload.grant_id,
        "release_sha256": release.release_sha256,
        "trust_config_sha256": release.trust_config_sha256,
        "status_snapshot_sha256": release.status_sha256,
        "reservation_id": reservation.reservation_id,
        "reservation_record_sha256": reservation.record_sha256,
        "test_only": release.test_only,
    }


@dataclass(frozen=True)
class OrdinaryV2BuildPrecallBinding:
    """Closed identity commitment checked against signed authority at construction time."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "OrdinaryV2BuildPrecallBinding":
        if not _has_dict_fields(value, _ORDINARY_V2_BUILD_BINDING_FIELDS):
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:FIELDS")
        if value.get("schema_id") != "vip07.ordinary-v2-build-precall.v1":
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:AUTHORITY")
        _validate_ordinary_build_scope(value.get("build_scope"), value.get("test_only"))
        _require_valid_fields(
            value, _ORDINARY_V2_BUILD_DIGEST_FIELDS, _is_digest, "EG2_ORDINARY_BUILD_BINDING_INVALID",
        )
        _require_valid_fields(
            value, ("issuer_ref", "grant_id"), _is_non_nul_exact_str, "EG2_ORDINARY_BUILD_BINDING_INVALID",
        )
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "OrdinaryV2BuildPrecallBinding":
        try:
            value = json.loads(
                raw,
                object_pairs_hook=_reject_duplicate_pairs,
                parse_constant=_reject_nonfinite_constant("NONFINITE"),
            )
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:JSON") from exc
        return cls.from_mapping(value)

    @classmethod
    def from_verified_authority(cls, release: object, reservation: object) -> "OrdinaryV2BuildPrecallBinding":
        if not _has_sealed_ordinary_build_authority(release, reservation):
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:AUTHORITY")
        if reservation.release_sha256 != release.release_sha256:
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:AUTHORITY")
        return cls.from_mapping(_expected_ordinary_build_record(release, reservation))

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(
            _ORDINARY_V2_BUILD_BINDING_DOMAIN + canonical_bytes(self.canonical_record())
        ).hexdigest()


def _ordinary_reservation_matches_release(release: object, reservation: object) -> bool:
    from .ordinary_v2_build_authority import _reservation_identity

    if reservation.release_sha256 != release.release_sha256:
        return False
    if reservation.attempt_id != release.payload.scope.attempt_id:
        return False
    if reservation.test_only != release.test_only:
        return False
    return reservation.reservation_id == _reservation_identity(release)


def _check_ordinary_build_commitment(
    record: Mapping[str, object],
    expected_values: Mapping[str, object],
    release: object,
    reservation: object,
) -> None:
    if dict(expected_values) != release.payload.scope.to_dict():
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:EXPECTED_VALUES")
    if canonical_bytes(record) != canonical_bytes(_expected_ordinary_build_record(release, reservation)):
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_MISMATCH")
    if not _ordinary_reservation_matches_release(release, reservation):
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_MISMATCH")


def _parse_utc_z_timestamp(raw: str) -> datetime:
    return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _verify_ordinary_build_validity_window(release: object, now: datetime) -> None:
    scope = release.payload.scope
    rights = release._source_rights
    try:
        scope_start = _parse_utc_z_timestamp(scope.valid_from)
        earliest_expiry = min(
            _parse_utc_z_timestamp(scope.expires_at),
            _parse_utc_z_timestamp(release.payload.expires_at),
            _parse_utc_z_timestamp(rights.payload.expires_at),
        )
    except (TypeError, ValueError) as exc:
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_VALIDITY_INVALID") from exc
    if not (scope_start <= now < earliest_expiry):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_EXPIRED")


def _is_valid_ordinary_trust_snapshot(release: object, now: datetime) -> bool:
    from .local_v2_authority import LocalV2TrustSnapshot, _TRUST_SEAL

    trust = release._trust_snapshot
    if type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL:
        return False
    if trust.purpose != "ORDINARY_V2_BUILD" or now >= trust.valid_until:
        return False
    if (trust.config_sha256, trust.status_sha256) != (release.trust_config_sha256, release.status_sha256):
        return False
    return release.payload.grant_id not in trust.revoked_grant_ids


def _is_valid_ordinary_source_rights(release: object, now: datetime) -> bool:
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL

    rights = release._source_rights
    if type(rights) is not VerifiedSourceRights or rights._seal is not _PROOF_SEAL:
        return False
    if rights.payload.expires_at <= now.strftime("%Y-%m-%dT%H:%M:%SZ"):
        return False
    if rights.envelope_sha256 != release.payload.scope.source_rights_grant_sha256:
        return False
    return "READ_FOR_INDEX" in rights.payload.scope.permitted_operations


def _revalidate_ordinary_build_grants(release: object, now: datetime) -> None:
    from .ordinary_v2_build_authority import _revalidate_ordinary_v2_source_rights
    from .source_authority.contracts import ExpectedGrantScope
    from .source_authority.verify import verify_grant

    _verify_ordinary_build_validity_window(release, now)
    _require_binding(_is_valid_ordinary_trust_snapshot(release, now), "EG2_ORDINARY_BUILD_TRUST_STATUS_INVALID")
    _require_binding(_is_valid_ordinary_source_rights(release, now), "EG2_ORDINARY_BUILD_SOURCE_RIGHTS_INVALID")
    try:
        _revalidate_ordinary_v2_source_rights(release._source_rights, now_utc=now)
    except Exception as exc:
        raise ValueError("EG2_ORDINARY_BUILD_SOURCE_RIGHTS_STATUS_INVALID") from exc
    expected_scope = ExpectedGrantScope(
        release.payload.purpose, release.payload.operations, release.payload.artifact_types,
        release.payload.retention_scope, release.payload.scope,
    )
    try:
        verified = verify_grant(release.envelope_bytes, release._trust_snapshot.trust_store, now, expected_scope)
    except Exception as exc:
        raise ValueError("EG2_ORDINARY_BUILD_RELEASE_REVALIDATION_FAILED") from exc
    _require_binding(verified.payload == release.payload, "EG2_ORDINARY_BUILD_RELEASE_CHANGED")


def _is_valid_private_regular_stat(info: os.stat_result) -> bool:
    if not stat.S_ISREG(info.st_mode):
        return False
    return info.st_uid == os.getuid() and not (info.st_mode & 0o077)


def _read_owned_private_reservation_bytes(root: Path, filename: str) -> bytes:
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    root_fd = os.open(root, dir_flags)
    try:
        fd = os.open(filename, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        with os.fdopen(fd, "rb") as stream:
            if not _is_valid_private_regular_stat(os.fstat(stream.fileno())):
                raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_INVALID")
            return stream.read()
    finally:
        os.close(root_fd)


def _expected_ordinary_reservation_record(release: object, reservation: object) -> dict[str, object]:
    scope = release.payload.scope
    return {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1",
        "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id,
        "signed_reservation_id": scope.reservation_id,
        "release_sha256": release.release_sha256,
        "trust_config_sha256": release.trust_config_sha256,
        "status_sha256": release.status_sha256,
        "attempt_id": scope.attempt_id,
        "issuer_ref": release.payload.issuer_ref,
        "grant_id": release.payload.grant_id,
        "reserved_at": reservation.reserved_at,
        "test_only": release.test_only,
    }


def _has_valid_ordinary_reservation_root(
    release: object, reservation: object, expected_root: Path,
) -> bool:
    if not reservation.record_path:
        return False
    record_path = Path(reservation.record_path)
    root = record_path.parent
    if record_path != root / f"{reservation.reservation_id}.json":
        return False
    return bool(release.test_only) or root == expected_root


def _verify_ordinary_build_reservation_file(release: object, reservation: object) -> None:
    from .ordinary_v2_build_authority import _RESERVATION_ROOT, _checked_reservation_root

    _require_binding(
        _has_valid_ordinary_reservation_root(release, reservation, _RESERVATION_ROOT),
        "EG2_ORDINARY_BUILD_RESERVATION_ROOT_MISMATCH",
    )
    root = Path(reservation.record_path).parent
    _checked_reservation_root(root, create=False)
    reservation_raw = _read_owned_private_reservation_bytes(root, f"{reservation.reservation_id}.json")
    _require_binding(
        hashlib.sha256(reservation_raw).hexdigest() == reservation.record_sha256,
        "EG2_ORDINARY_BUILD_RESERVATION_RECORD_CHANGED",
    )
    try:
        reservation_record = json.loads(
            reservation_raw.decode("utf-8", "strict"),
            object_pairs_hook=_reject_duplicate_pairs,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_INVALID") from exc
    expected_reservation = _expected_ordinary_reservation_record(release, reservation)
    if reservation_record != expected_reservation or canonical_bytes(reservation_record) != reservation_raw:
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_MISMATCH")


def _require_ordinary_build_binding_inputs(
    binding: object, expected_digest: object, expected_values: object,
) -> dict[str, object]:
    if type(binding) is not OrdinaryV2BuildPrecallBinding:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:TYPE")
    record = binding.canonical_record()
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_DIGEST_MISMATCH")
    if not isinstance(expected_values, Mapping):
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:EXPECTED_VALUES")
    return record


def _validate_ordinary_v2_build_binding(
    binding: OrdinaryV2BuildPrecallBinding,
    *, expected_digest: str, expected_values: Mapping[str, object], release: object,
    reservation: object, now_utc: datetime, allow_test_only: bool,
) -> OrdinaryV2BuildPrecallBinding:
    record = _require_ordinary_build_binding_inputs(binding, expected_digest, expected_values)
    if not _has_sealed_ordinary_build_authority(release, reservation):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
    _check_ordinary_build_commitment(record, expected_values, release, reservation)
    if release.test_only and not allow_test_only:
        raise ValueError("EG2_ORDINARY_BUILD_TEST_ONLY_REFUSED")
    _revalidate_ordinary_build_grants(release, _as_aware_datetime(now_utc))
    _verify_ordinary_build_reservation_file(release, reservation)
    return binding


def validate_ordinary_v2_build_binding(
    binding: OrdinaryV2BuildPrecallBinding,
    *, expected_digest: str, expected_values: Mapping[str, object], release: object,
    reservation: object, now_utc: datetime,
) -> OrdinaryV2BuildPrecallBinding:
    return _validate_ordinary_v2_build_binding(
        binding, expected_digest=expected_digest, expected_values=expected_values, release=release,
        reservation=reservation, now_utc=now_utc, allow_test_only=False,
    )


def _validate_ordinary_v2_build_binding_for_test(
    binding: OrdinaryV2BuildPrecallBinding,
    *, expected_digest: str, expected_values: Mapping[str, object], release: object,
    reservation: object, now_utc: datetime,
) -> OrdinaryV2BuildPrecallBinding:
    return _validate_ordinary_v2_build_binding(
        binding, expected_digest=expected_digest, expected_values=expected_values, release=release,
        reservation=reservation, now_utc=now_utc, allow_test_only=True,
    )


_ORDINARY_V2_BUILD_LOADER_AUTHORITY: ContextVar[tuple[object, object, bool] | None] = ContextVar(
    "vip_ordinary_v2_build_loader_authority", default=None,
)


def _current_ordinary_v2_build_loader_authority() -> tuple[object, object, bool] | None:
    return _ORDINARY_V2_BUILD_LOADER_AUTHORITY.get()


@contextmanager
def ordinary_v2_build_loader_scope(release: object, reservation: object):
    """Internal scope for already verified production authority in the BUILD child."""
    from .ordinary_v2_build_authority import require_production_ordinary_v2_build_release

    if not _has_sealed_ordinary_build_authority(release, reservation):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
    require_production_ordinary_v2_build_release(release)
    token = _ORDINARY_V2_BUILD_LOADER_AUTHORITY.set((release, reservation, False))
    try:
        yield
    finally:
        _ORDINARY_V2_BUILD_LOADER_AUTHORITY.reset(token)


def _is_valid_ordinary_test_fixture(release: object, reservation: object) -> bool:
    if not _has_sealed_ordinary_build_authority(release, reservation):
        return False
    if not release.test_only or not reservation.test_only:
        return False
    return reservation.release_sha256 == release.release_sha256


@contextmanager
def _ordinary_v2_build_test_scope(release: object, reservation: object):
    """Private fixture-only route; TEST_ONLY authority remains unqualifying."""
    if not _is_valid_ordinary_test_fixture(release, reservation):
        raise ValueError("EG2_ORDINARY_BUILD_TEST_FIXTURE_INVALID")
    token = _ORDINARY_V2_BUILD_LOADER_AUTHORITY.set((release, reservation, True))
    try:
        yield
    finally:
        _ORDINARY_V2_BUILD_LOADER_AUTHORITY.reset(token)


B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA = "vip07.b12-synthetic-qualification-binding.v1"
_B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID = "b12-synthetic-1text-2rgb"
_B12_SYNTHETIC_QUALIFICATION_BINDING_DOMAIN = b"VIP07:B12-SYNTHETIC-QUALIFICATION-BINDING:v1\x00"
_B12_QUALIFICATION_SEAL = object()
_B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS = frozenset({
    "schema_id", "release_id", "attempt_id", "authority_binding_sha256", "harness_sha256",
    "model_revision", "weights_sha256", "processor_digest", "model_inventory_sha256",
    "representation_version", "point_profile_fingerprint", "video_profile_fingerprint",
    "workload_id", "real_media", "persistent_index", "network_egress",
    "containment_profile_sha256", "max_rss_bytes", "max_mps_bytes", "max_scratch_bytes",
    "deadline_seconds", "attempt_marker_path",
})
_B12_DIGEST_FIELDS = (
    "authority_binding_sha256", "harness_sha256", "weights_sha256", "processor_digest",
    "model_inventory_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
    "containment_profile_sha256",
)
_B12_AUTHORITY_MATCH_REQUIRED_FIELDS = (
    "release_id", "attempt_id", "model_revision", "weights_sha256",
    "processor_digest", "model_inventory_sha256",
)
_B12_AUTHORITY_MATCH_OPTIONAL_FIELDS = (
    "representation_version", "workload_id", "point_profile_fingerprint",
    "video_profile_fingerprint", "harness_sha256", "containment_profile_sha256",
    "real_media", "persistent_index", "network_egress",
)
_B12_REQUIRED_STR_CONSTANTS = (
    ("schema_id", B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA, "SCHEMA_ID"),
    ("representation_version", "direct-modality-v2", "REPRESENTATION_VERSION"),
    ("workload_id", _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID, "WORKLOAD_ID"),
)
_B12_FORBIDDEN_BOOLEAN_FLAGS = (
    ("real_media", "REAL_MEDIA_FORBIDDEN"),
    ("persistent_index", "PERSISTENT_INDEX_FORBIDDEN"),
    ("network_egress", "NETWORK_EGRESS_FORBIDDEN"),
)
_B12_BYTE_CEILINGS = (
    ("max_rss_bytes", 6 << 30), ("max_mps_bytes", 8 << 30), ("max_scratch_bytes", 64 << 20),
)
_B12_OP06_CEILING_TUPLE = (6 << 30, 8 << 30, 64 << 20, 60)


def _is_trimmed_non_nul_str(value: object) -> bool:
    if not _is_non_nul_exact_str(value):
        return False
    stripped = value.strip()
    return bool(stripped) and value == stripped


def _is_valid_b12_deadline(deadline: object) -> bool:
    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        return False
    return 0 < deadline <= 60


def _validate_b12_string_constants(record: Mapping[str, object]) -> None:
    for field, expected, code in _B12_REQUIRED_STR_CONSTANTS:
        if record.get(field) != expected:
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{code}")


def _validate_b12_forbidden_flags(record: Mapping[str, object]) -> None:
    for field, code in _B12_FORBIDDEN_BOOLEAN_FLAGS:
        if record.get(field) is not False:
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{code}")


def _validate_b12_byte_ceilings(record: Mapping[str, object]) -> None:
    for field, ceiling in _B12_BYTE_CEILINGS:
        val = record.get(field)
        if type(val) is not int or not (0 < val <= ceiling):
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{field.upper()}")


def _validate_b12_resource_ceilings(record: Mapping[str, object]) -> None:
    _validate_b12_byte_ceilings(record)
    deadline = record.get("deadline_seconds")
    if not _is_valid_b12_deadline(deadline):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:DEADLINE_SECONDS")
    if record["release_id"] == "VIP-OP06-B12" and (
        record["max_rss_bytes"], record["max_mps_bytes"], record["max_scratch_bytes"], deadline,
    ) != _B12_OP06_CEILING_TUPLE:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:RESOURCE_CEILINGS")


def _validate_b12_fields(record: Mapping[str, object]) -> None:
    _validate_b12_string_constants(record)
    _validate_b12_forbidden_flags(record)
    _require_valid_fields(
        record, ("release_id", "attempt_id", "model_revision"),
        _is_trimmed_non_nul_str, "EG2_B12_QUALIFICATION_BINDING_INVALID",
    )
    _require_valid_fields(
        record, _B12_DIGEST_FIELDS, _is_digest, "EG2_B12_QUALIFICATION_BINDING_INVALID",
    )
    _validate_b12_resource_ceilings(record)
    marker = record.get("attempt_marker_path")
    if not _is_non_nul_exact_str(marker) or not _is_nonroot_canonical_abs_path(marker, exact_str=True):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:ATTEMPT_MARKER_PATH")


@dataclass(frozen=True)
class B12SyntheticQualificationPrecallBinding:
    """Dedicated hardened synthetic-only B12 qualification authority binding."""

    schema_id: str
    release_id: str
    attempt_id: str
    authority_binding_sha256: str
    harness_sha256: str
    model_revision: str
    weights_sha256: str
    processor_digest: str
    model_inventory_sha256: str
    representation_version: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    workload_id: str
    real_media: bool
    persistent_index: bool
    network_egress: bool
    containment_profile_sha256: str
    max_rss_bytes: int
    max_mps_bytes: int
    max_scratch_bytes: int
    deadline_seconds: int | float
    attempt_marker_path: str

    def __post_init__(self) -> None:
        _validate_b12_fields(self.canonical_record())

    def canonical_record(self) -> dict[str, object]:
        return {
            "schema_id": self.schema_id,
            "release_id": self.release_id,
            "attempt_id": self.attempt_id,
            "authority_binding_sha256": self.authority_binding_sha256,
            "harness_sha256": self.harness_sha256,
            "model_revision": self.model_revision,
            "weights_sha256": self.weights_sha256,
            "processor_digest": self.processor_digest,
            "model_inventory_sha256": self.model_inventory_sha256,
            "representation_version": self.representation_version,
            "point_profile_fingerprint": self.point_profile_fingerprint,
            "video_profile_fingerprint": self.video_profile_fingerprint,
            "workload_id": self.workload_id,
            "real_media": self.real_media,
            "persistent_index": self.persistent_index,
            "network_egress": self.network_egress,
            "containment_profile_sha256": self.containment_profile_sha256,
            "max_rss_bytes": self.max_rss_bytes,
            "max_mps_bytes": self.max_mps_bytes,
            "max_scratch_bytes": self.max_scratch_bytes,
            "deadline_seconds": self.deadline_seconds,
            "attempt_marker_path": self.attempt_marker_path,
        }

    @property
    def sha256(self) -> str:
        return hashlib.sha256(
            _B12_SYNTHETIC_QUALIFICATION_BINDING_DOMAIN + canonical_bytes(self.canonical_record())
        ).hexdigest()

    @classmethod
    def from_mapping(cls, payload: object) -> "B12SyntheticQualificationPrecallBinding":
        return validate_b12_synthetic_qualification_binding(payload)

    @classmethod
    def from_json(cls, raw: str | bytes) -> "B12SyntheticQualificationPrecallBinding":
        if type(raw) not in (str, bytes):
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:JSON")
        return validate_b12_synthetic_qualification_binding(raw)


def _parse_b12_json_string(raw_text: str) -> object:
    try:
        return json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=_reject_nonfinite_constant("EG2_B12_QUALIFICATION_BINDING_INVALID:NONFINITE"),
        )
    except (json.JSONDecodeError, RecursionError, TypeError) as exc:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:JSON") from exc
    except ValueError as exc:
        if "DUPLICATE_KEY" in str(exc):
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:DUPLICATE_KEY") from exc
        raise


def _decode_b12_binding_payload(payload: object) -> object:
    if type(payload) is bytes:
        try:
            payload = payload.decode("utf-8", "strict")
        except UnicodeDecodeError as exc:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:JSON") from exc
    if type(payload) is str:
        return _parse_b12_json_string(payload)
    return payload


def validate_b12_synthetic_qualification_binding(
    payload: object,
) -> B12SyntheticQualificationPrecallBinding:
    """Strict closed-schema JSON/mapping validator for B12 synthetic qualification."""
    decoded = _decode_b12_binding_payload(payload)
    if not isinstance(decoded, Mapping):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE")
    keys = frozenset(decoded.keys())
    if _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS - keys:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:MISSING_FIELDS")
    if keys - _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:UNKNOWN_FIELDS")
    _validate_b12_fields(decoded)
    return B12SyntheticQualificationPrecallBinding(**{
        key: decoded[key] for key in _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS
    })


def _b12_canonical_json_sha256(obj: Mapping[str, object]) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _parse_b12_authority_json(raw: bytes) -> dict[str, object]:
    try:
        authority_obj = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=_reject_nonfinite_constant("EG2_B12_QUALIFICATION_AUTHORITY_FILE_NONFINITE"),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID") from exc
    if type(authority_obj) is not dict:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID")
    return authority_obj


def _b12_required_authority_fields(binding_record: Mapping[str, object], release_id: str) -> tuple[str, ...]:
    if release_id != "VIP-OP06-B12":
        return _B12_AUTHORITY_MATCH_REQUIRED_FIELDS
    return tuple(key for key in binding_record if key not in {"schema_id", "authority_binding_sha256"})


def _b12_authority_field_matches(
    authority_obj: Mapping[str, object],
    binding_record: Mapping[str, object],
    field: str,
    require_present: bool,
) -> bool:
    if field not in authority_obj:
        return not require_present
    return authority_obj[field] == binding_record[field]


def _require_matching_b12_authority_fields(
    authority_obj: Mapping[str, object],
    binding_record: Mapping[str, object],
    fields: tuple[str, ...],
    *,
    require_present: bool,
) -> None:
    for field in fields:
        if not _b12_authority_field_matches(authority_obj, binding_record, field, require_present):
            raise ValueError(f"EG2_B12_QUALIFICATION_AUTHORITY_FIELD_MISMATCH:{field.upper()}")


def _verify_b12_authority_fields(
    binding: B12SyntheticQualificationPrecallBinding, authority_obj: Mapping[str, object],
) -> None:
    binding_record = binding.canonical_record()
    required = _b12_required_authority_fields(binding_record, binding.release_id)
    _require_matching_b12_authority_fields(authority_obj, binding_record, required, require_present=True)
    _require_matching_b12_authority_fields(
        authority_obj, binding_record, _B12_AUTHORITY_MATCH_OPTIONAL_FIELDS, require_present=False,
    )


def _verify_b12_authority_binding_file(
    *,
    binding: B12SyntheticQualificationPrecallBinding,
    authority_binding_path: Path,
    expected_trusted_binding_sha256: str,
) -> dict[str, object]:
    if not _is_digest(expected_trusted_binding_sha256):
        raise ValueError("EG2_B12_QUALIFICATION_TRUSTED_DIGEST_INVALID")
    if binding.authority_binding_sha256 != expected_trusted_binding_sha256:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH")
    raw = _read_nofollow_regular_file(
        authority_binding_path,
        unavailable_error="EG2_B12_QUALIFICATION_AUTHORITY_FILE_UNAVAILABLE",
        invalid_error="EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID",
    )
    authority_obj = _parse_b12_authority_json(raw)
    if _b12_canonical_json_sha256(authority_obj) != expected_trusted_binding_sha256:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH")
    _verify_b12_authority_fields(binding, authority_obj)
    return authority_obj


@dataclass
class _B12QualificationScopeState:
    seal: object
    binding: B12SyntheticQualificationPrecallBinding
    authority_binding_path: Path
    expected_trusted_binding_sha256: str
    lock: Lock
    claimed: bool = False


_B12_SYNTHETIC_QUALIFICATION_SCOPE: ContextVar[_B12QualificationScopeState | None] = ContextVar(
    "vip_fvs_b12_synthetic_qualification_scope", default=None,
)


def _validate_b12_release_payload(
    binding: B12SyntheticQualificationPrecallBinding, release_payload: object,
) -> None:
    if not isinstance(release_payload, Mapping):
        raise ValueError("EG2_B12_QUALIFICATION_RELEASE_INVALID")
    mismatch = "EG2_B12_QUALIFICATION_RELEASE_MISMATCH"
    _require_binding(release_payload.get("release_id") == binding.release_id, mismatch)
    if "attempt_id" in release_payload:
        _require_binding(release_payload.get("attempt_id") == binding.attempt_id, mismatch)
    if "authority_binding_sha256" in release_payload:
        _require_binding(
            release_payload.get("authority_binding_sha256") == binding.authority_binding_sha256,
            mismatch,
        )
    if "revoked" in release_payload:
        _require_binding(release_payload.get("revoked") is False, "EG2_B12_QUALIFICATION_RELEASE_REVOKED")


@contextmanager
def b12_synthetic_qualification_loader_scope(
    *,
    binding: B12SyntheticQualificationPrecallBinding,
    authority_binding_path: str | Path,
    expected_trusted_binding_sha256: str,
    release_payload: Mapping[str, object] | None = None,
):
    """Sealed one-shot construction scope anchored to an external B12 authority binding file."""
    if _B12_SYNTHETIC_QUALIFICATION_SCOPE.get() is not None:
        raise ValueError("EG2_B12_QUALIFICATION_SCOPE_NESTED")
    if type(binding) is not B12SyntheticQualificationPrecallBinding:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE")
    validate_b12_synthetic_qualification_binding(binding.canonical_record())
    source_path = Path(authority_binding_path)
    _verify_b12_authority_binding_file(
        binding=binding,
        authority_binding_path=source_path,
        expected_trusted_binding_sha256=expected_trusted_binding_sha256,
    )
    if release_payload is not None:
        _validate_b12_release_payload(binding, release_payload)
    state = _B12QualificationScopeState(
        seal=_B12_QUALIFICATION_SEAL,
        binding=binding,
        authority_binding_path=source_path,
        expected_trusted_binding_sha256=expected_trusted_binding_sha256,
        lock=Lock(),
        claimed=False,
    )
    token = _B12_SYNTHETIC_QUALIFICATION_SCOPE.set(state)
    try:
        yield
    finally:
        _B12_SYNTHETIC_QUALIFICATION_SCOPE.reset(token)


def _require_sealed_b12_scope_state(
    binding: B12SyntheticQualificationPrecallBinding,
) -> _B12QualificationScopeState:
    state = _B12_SYNTHETIC_QUALIFICATION_SCOPE.get()
    if type(state) is not _B12QualificationScopeState or state.seal is not _B12_QUALIFICATION_SEAL:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_UNAVAILABLE")
    if binding != state.binding or binding.sha256 != state.binding.sha256:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_MISMATCH")
    _require_binding(
        binding.authority_binding_sha256 == state.expected_trusted_binding_sha256,
        "EG2_B12_QUALIFICATION_BINDING_MISMATCH",
    )
    return state


def _validate_b12_claim_state(
    binding: B12SyntheticQualificationPrecallBinding,
    *,
    expected_model_revision: str,
    expected_weights_sha256: str,
    expected_processor_digest: str,
    expected_inventory_sha256: str | None,
    expected_point_fingerprint: str,
    expected_video_fingerprint: str,
) -> _B12QualificationScopeState:
    if type(binding) is not B12SyntheticQualificationPrecallBinding:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE")
    validate_b12_synthetic_qualification_binding(binding.canonical_record())
    state = _require_sealed_b12_scope_state(binding)
    if (
        binding.model_revision,
        binding.weights_sha256,
        binding.processor_digest,
        binding.model_inventory_sha256,
        binding.point_profile_fingerprint,
        binding.video_profile_fingerprint,
    ) != (
        expected_model_revision,
        expected_weights_sha256,
        expected_processor_digest,
        expected_inventory_sha256,
        expected_point_fingerprint,
        expected_video_fingerprint,
    ):
        raise ValueError("EG2_B12_QUALIFICATION_RUNTIME_MISMATCH")
    _verify_b12_authority_binding_file(
        binding=binding,
        authority_binding_path=state.authority_binding_path,
        expected_trusted_binding_sha256=state.expected_trusted_binding_sha256,
    )
    return state


def validate_b12_synthetic_qualification_claim_ready(
    binding: B12SyntheticQualificationPrecallBinding,
    *,
    expected_model_revision: str,
    expected_weights_sha256: str,
    expected_processor_digest: str,
    expected_inventory_sha256: str | None,
    expected_point_fingerprint: str,
    expected_video_fingerprint: str,
) -> B12SyntheticQualificationPrecallBinding:
    """Non-consuming pre-construction validation for B12 synthetic qualification."""
    state = _validate_b12_claim_state(
        binding,
        expected_model_revision=expected_model_revision,
        expected_weights_sha256=expected_weights_sha256,
        expected_processor_digest=expected_processor_digest,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_point_fingerprint=expected_point_fingerprint,
        expected_video_fingerprint=expected_video_fingerprint,
    )
    if state.claimed:
        raise ValueError("EG2_B12_QUALIFICATION_ALREADY_CLAIMED")
    if os.path.lexists(binding.attempt_marker_path):
        raise ValueError("EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED")
    return binding


def _prepare_b12_marker_parent(parent: Path) -> None:
    if parent.is_symlink():
        raise ValueError("EG2_B12_QUALIFICATION_MARKER_DIR_INVALID")
    if not parent.exists():
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not parent.is_dir():
        raise ValueError("EG2_B12_QUALIFICATION_MARKER_DIR_INVALID")


def _write_b12_claim_marker(marker_path: Path, payload: bytes) -> None:
    _prepare_b12_marker_parent(marker_path.parent)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(marker_path, flags, 0o600)
    except FileExistsError as exc:
        raise ValueError("EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED") from exc
    except OSError as exc:
        raise ValueError("EG2_B12_QUALIFICATION_MARKER_UNAVAILABLE") from exc
    with os.fdopen(fd, "wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def consume_b12_synthetic_qualification_claim(
    binding: B12SyntheticQualificationPrecallBinding,
    *,
    expected_model_revision: str,
    expected_weights_sha256: str,
    expected_processor_digest: str,
    expected_inventory_sha256: str | None,
    expected_point_fingerprint: str,
    expected_video_fingerprint: str,
) -> B12SyntheticQualificationPrecallBinding:
    """Atomically consume in-memory and durable cross-process one-shot B12 claim."""
    state = _validate_b12_claim_state(
        binding,
        expected_model_revision=expected_model_revision,
        expected_weights_sha256=expected_weights_sha256,
        expected_processor_digest=expected_processor_digest,
        expected_inventory_sha256=expected_inventory_sha256,
        expected_point_fingerprint=expected_point_fingerprint,
        expected_video_fingerprint=expected_video_fingerprint,
    )
    payload = _canonical_json({
        "schema_id": "vip07.b12-synthetic-qualification-claim.v1",
        "release_id": binding.release_id,
        "attempt_id": binding.attempt_id,
        "authority_binding_sha256": binding.authority_binding_sha256,
        "binding_sha256": binding.sha256,
    }).encode("utf-8")
    with state.lock:
        if state.claimed:
            raise ValueError("EG2_B12_QUALIFICATION_ALREADY_CLAIMED")
        state.claimed = True
        _write_b12_claim_marker(Path(binding.attempt_marker_path), payload)
    return binding
