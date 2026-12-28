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


def _thaw_verified_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw_verified_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_verified_value(item) for item in value]
    return value


def _is_deeply_immutable(value: object) -> bool:
    if isinstance(value, Mapping):
        return type(value) is MappingProxyType and all(_is_deeply_immutable(item) for item in value.values())
    if isinstance(value, tuple):
        return all(_is_deeply_immutable(item) for item in value)
    return value is None or type(value) in {str, int, float, bool}


def _operational_scope_projection(record: Mapping[str, object]) -> dict[str, object]:
    """Closed v1 projection: all binding fields, with only release-derived exclusions removed."""
    execution = record.get("operational_execution")
    if set(record) != _OPERATIONAL_BINDING_FIELDS or not isinstance(execution, Mapping):
        raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
    if set(execution) != _OPERATIONAL_EXECUTION_FIELDS:
        raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
    projection = {key: record[key] for key in _TOP_LEVEL_FIELDS}
    operational: dict[str, object] = {}
    for section, fields in _OPERATIONAL_SUBFIELDS.items():
        value = execution.get(section)
        if not isinstance(value, Mapping) or set(value) != fields:
            raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
        if section == "release":
            if fields - _OPERATIONAL_SCOPE_RELEASE_EXCLUSIONS != {
                "issuer_id", "status_snapshot_sha256",
            }:
                raise ValueError("EG2_OPERATIONAL_SCOPE_INVALID")
            operational[section] = {
                "issuer_id": value["issuer_id"],
                "status_snapshot_sha256": value["status_snapshot_sha256"],
            }
        else:
            operational[section] = dict(value)
    projection["operational_execution"] = operational
    return projection


def operational_scope_sha256(record: Mapping[str, object]) -> str:
    """Return the R237 domain-separated digest of the closed R234 scope projection."""
    return hashlib.sha256(
        _OPERATIONAL_SCOPE_DOMAIN + canonical_bytes(_operational_scope_projection(record))
    ).hexdigest()


def _domain_digest(domain: bytes, projection: Mapping[str, object]) -> str:
    return hashlib.sha256(domain + canonical_bytes(dict(projection))).hexdigest()


def local_exploratory_configuration_sha256(record: Mapping[str, object]) -> str:
    """Hash the complete exploratory binding except its self-referential config digest."""
    if (not isinstance(record, Mapping) or set(record) != _LOCAL_EXPLORATORY_BINDING_FIELDS
            or record.get("schema_id") != "vip07.eg2-local-exploratory-binding.v1"):
        raise ValueError("EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID")
    execution = record.get("exploratory_execution")
    if (not isinstance(execution, Mapping) or set(execution) != _LOCAL_EXPLORATORY_SECTIONS
            or not isinstance(execution.get("execution"), Mapping)
            or set(execution["execution"]) != _LOCAL_EXPLORATORY_SUBFIELDS["execution"]):
        raise ValueError("EG2_LOCAL_EXPLORATORY_CONFIGURATION_INVALID")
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
    if not isinstance(section, Mapping) or set(section) != _OPERATIONAL_SUBFIELDS["execution"]:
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
    fields = {"source_id", "corpus_id", "authorization_refs", "workload_sha256"}
    if not isinstance(workload, Mapping) or not fields <= set(workload):
        raise ValueError("EG2_SOURCE_WINDOW_AUTHORIZATION_INVALID")
    return _domain_digest(_SOURCE_WINDOW_AUTHORIZATION_DOMAIN, {
        key: workload[key] for key in fields
    })


def _typed_resource_ceilings_equal(actual: object, expected: object) -> bool:
    return (
        isinstance(actual, dict) and isinstance(expected, dict)
        and set(actual) == _RESOURCE_FIELDS and set(expected) == _RESOURCE_FIELDS
        and all(type(actual[key]) is type(expected[key]) and actual[key] == expected[key]
                for key in _RESOURCE_FIELDS)
    )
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
    "max_model_loads": 1,
    "max_encoded_inputs": 16,
    "max_wall_clock_seconds": 60,
    "max_rss_bytes": 6 * 1024**3,
    "max_mps_driver_bytes": 8 * 1024**3,
    "max_temp_bytes": 64 * 1024**2,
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
    "python_version": "3.13.18",
    "platform": "darwin-arm64",
    "device": "mps",
    "weight_dtype": "bfloat16",
}


@dataclass(frozen=True, init=False)
class VerifiedOperationalReleaseStatus:
    """Immutable verifier-issued projection of current release and reservation state."""

    _canonical_payload: str

    @classmethod
    def _from_verifier_projection(
        cls, proof: object, *, verifier: Callable[[object], object],
    ):
        from . import pilot_authority
        if (verifier is not pilot_authority.verify_operational_release_snapshot
                or type(proof) is not pilot_authority.VerifiedPilotOperationalRelease):
            raise ValueError("EG2_OPERATIONAL_RELEASE_UNVERIFIED")
        snapshot = verifier(proof)
        if type(snapshot) is not MappingProxyType or set(snapshot) != _VERIFIED_STATUS_FIELDS:
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        if not all(_is_deeply_immutable(item) for item in snapshot.values()):
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        snapshot = _thaw_verified_value(snapshot)
        for name in ("release_sha256", "operational_scope_sha256", "status_snapshot_sha256", "workload_sha256",
                     "operational_validator_sha256", "execution_identity_sha256",
                     "runtime_representation_identity_sha256", "source_window_authorization_sha256",
                     "build_authority_sha256"):
            if not _is_digest(snapshot.get(name)):
                raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        if any(not isinstance(snapshot.get(name), str) or not snapshot[name].strip()
               for name in ("issuer_id", "issuer_status", "valid_from", "expires_at", "attempt_id",
                            "reservation_id", "evidence_namespace", "source_id", "corpus_id")):
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        if (snapshot.get("revoked") is not False or snapshot.get("consumed") is not False
                or not isinstance(snapshot.get("test_only"), bool)
                or not isinstance(snapshot.get("authorization_refs"), list)
                or not snapshot["authorization_refs"]
                or not all(isinstance(item, str) and item for item in snapshot["authorization_refs"])
                or not _is_digest(snapshot.get("source_commit"), length=40)
                or not _is_digest(snapshot.get("source_tree"), length=40)):
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        source_digests = snapshot.get("source_implementation_digests")
        if (not isinstance(source_digests, dict) or set(source_digests) != _SOURCE_IMPLEMENTATIONS
                or any(not _is_digest(item) for item in source_digests.values())):
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
        ceilings = snapshot.get("resource_ceilings")
        if (not isinstance(ceilings, dict) or set(ceilings) != _RESOURCE_FIELDS
                or any(type(value) is not int or value <= 0 for value in ceilings.values())
                or ceilings["max_model_loads"] != 1):
            raise ValueError("EG2_OPERATIONAL_RELEASE_STATUS_INVALID")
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
    from . import pilot_authority
    if (verifier is not pilot_authority.verify_operational_release_snapshot
            or type(proof) is not pilot_authority.VerifiedPilotOperationalRelease):
        raise ValueError("EG2_OPERATIONAL_RELEASE_UNVERIFIED")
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


def verify_local_exploratory_grant(
    raw: bytes, *, expected_sha256: str, binding: "EG2CandidatePrecallBinding",
) -> VerifiedLocalExploratoryGrant:
    """Verify exact canonical claims against a separately supplied Architect grant digest.

    This digest pin is not a signature or general trust service. The caller must obtain
    ``expected_sha256`` separately from the binding and grant artifact under the exact
    Architect execution directive; the execution design assumes a cooperative local host.
    """
    if (type(binding) is not EG2CandidatePrecallBinding
            or binding.canonical_record().get("schema_id") != "vip07.eg2-local-exploratory-binding.v1"
            or type(raw) is not bytes or not _is_digest(expected_sha256)):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_UNAVAILABLE")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_DIGEST_MISMATCH")
    try:
        payload = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_reject_duplicate_pairs,
                             parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid constant")))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_INVALID") from exc
    if (type(payload) is not dict or set(payload) != _LOCAL_EXPLORATORY_GRANT_FIELDS
            or canonical_bytes(payload) != raw):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_INVALID")
    record = binding.canonical_record()
    scope = record["exploratory_execution"]
    command = record["command"]
    expected_claims = {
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
        "command_sha256": hashlib.sha256(canonical_bytes(command)).hexdigest(),
        "configuration_sha256": scope["execution"]["configuration_sha256"],
        "runtime_identity": record["runtime_identity"],
        "resource_ceilings": record["resource_ceilings"],
    }
    if payload.get("test_only") is not False:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_TEST_ONLY_REFUSED")
    if (not isinstance(payload.get("grant_id"), str) or not payload["grant_id"].strip()
            or any(payload.get(key) != value for key, value in expected_claims.items())
            or not _aware_time(payload.get("valid_from"))
            or not _aware_time(payload.get("expires_at"))
            or _aware_time(payload["valid_from"]) >= _aware_time(payload["expires_at"])):
        raise ValueError("LOCAL_EXPLORATORY_GRANT_SCOPE_MISMATCH")
    limits = payload.get("resource_ceilings")
    if (type(limits) is not dict or set(limits) != _RESOURCE_FIELDS
            or any(type(value) is not int or value <= 0 for value in limits.values())):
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


@contextmanager
def local_exploratory_scope(
    binding: "EG2CandidatePrecallBinding", grant: VerifiedLocalExploratoryGrant, *,
    consume_reservation: Callable[[VerifiedLocalExploratoryGrant], object],
    now_utc: Callable[[], datetime],
):
    """Carry a verified one-shot local grant to the frozen loader's delegated validator."""
    if _LOCAL_EXPLORATORY_SCOPE.get() is not None:
        raise ValueError("LOCAL_EXPLORATORY_SCOPE_NESTED")
    if (type(binding) is not EG2CandidatePrecallBinding
            or type(grant) is not VerifiedLocalExploratoryGrant
            or grant._seal is not _LOCAL_EXPLORATORY_GRANT_SEAL
            or not callable(consume_reservation) or not callable(now_utc)):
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


def _verify_local_exploratory_scope_state(
    state: _LocalExploratoryScopeState, binding: "EG2CandidatePrecallBinding",
) -> None:
    if (type(binding) is not EG2CandidatePrecallBinding
            or binding.sha256 != state.binding_sha256
            or state.grant._seal is not _LOCAL_EXPLORATORY_GRANT_SEAL):
        raise ValueError("LOCAL_EXPLORATORY_BINDING_MISMATCH")
    payload = state.grant.canonical_record()
    if payload.get("binding_sha256") != state.binding_sha256:
        raise ValueError("LOCAL_EXPLORATORY_BINDING_MISMATCH")
    now = _aware_time(state.now_utc().isoformat())
    start = _aware_time(payload.get("valid_from"))
    end = _aware_time(payload.get("expires_at"))
    if now is None or start is None or end is None or not start <= now < end:
        raise ValueError("LOCAL_EXPLORATORY_GRANT_EXPIRED_OR_INACTIVE")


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


@contextmanager
def _operational_release_scope(
    binding: "EG2CandidatePrecallBinding", *, status_revalidator: Callable[[], object],
    consume_reservation: Callable[[object], object], now_utc: Callable[[], datetime],
    test_harness_only: bool,
):
    if _OPERATIONAL_RELEASE_SCOPE.get() is not None:
        raise ValueError("EG2_OPERATIONAL_SCOPE_NESTED")
    if (type(binding) is not EG2CandidatePrecallBinding
            or binding.canonical_record().get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
            or not _authority_entrypoint(status_revalidator, "revalidate_operational_release_status")
            or not _authority_entrypoint(consume_reservation, "consume_operational_reservation")
            or not callable(now_utc)):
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


def _verify_operational_scope_state(
    state: _OperationalReleaseScopeState, binding: "EG2CandidatePrecallBinding",
) -> tuple[object, VerifiedOperationalReleaseStatus]:
    if state.owner_thread != get_ident():
        raise ValueError("EG2_OPERATIONAL_SCOPE_THREAD_MISMATCH")
    if state.binding_digest != binding.sha256:
        raise ValueError("EG2_OPERATIONAL_BINDING_MISMATCH")
    from . import pilot_authority
    proof = state.status_revalidator()
    if type(proof) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise ValueError("EG2_OPERATIONAL_RELEASE_UNAVAILABLE")
    status = issue_verified_operational_release_status(
        proof, verifier=pilot_authority.verify_operational_release_snapshot,
    )
    snapshot = status.canonical_record()
    record = binding.canonical_record()
    execution = record["operational_execution"]
    release = execution["release"]
    workload = execution["source_workload"]
    build = execution["build_authority"]
    validator_digest = execution["execution"]["operational_validator_sha256"]
    current_validator_digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if (snapshot.get("issuer_status") != "ACTIVE_VERIFIED" or snapshot.get("revoked") is not False
            or snapshot.get("consumed") is not False
            or (snapshot.get("test_only") is True and not state.test_harness_only)
            or any(snapshot.get(key) != release.get(key) for key in
                   ("release_sha256", "operational_scope_sha256", "issuer_id", "status_snapshot_sha256",
                    "valid_from", "expires_at", "revoked", "test_only"))
            or snapshot.get("attempt_id") != record.get("attempt_id")
            or snapshot.get("workload_sha256") != workload.get("workload_sha256")
            or snapshot.get("reservation_id") != workload.get("reservation_id")
            or snapshot.get("evidence_namespace") != workload.get("evidence_namespace")
            or snapshot.get("source_id") != workload.get("source_id")
            or snapshot.get("corpus_id") != workload.get("corpus_id")
            or snapshot.get("authorization_refs") != workload.get("authorization_refs")
            or snapshot.get("source_commit") != build.get("source_commit")
            or snapshot.get("source_tree") != build.get("source_tree")
            or snapshot.get("source_implementation_digests") != build.get("source_implementation_digests")
            or snapshot.get("operational_validator_sha256") != validator_digest
            or validator_digest != current_validator_digest):
        raise ValueError("EG2_OPERATIONAL_RELEASE_MISMATCH")
    if (snapshot.get("execution_identity_sha256") != operational_execution_identity_sha256(record)
            or snapshot.get("runtime_representation_identity_sha256")
            != operational_runtime_representation_identity_sha256(record)
            or snapshot.get("source_window_authorization_sha256")
            != operational_source_window_authorization_sha256(record)
            or snapshot.get("build_authority_sha256") != build.get("envelope_sha256")
            or not _typed_resource_ceilings_equal(snapshot.get("resource_ceilings"), record.get("resource_ceilings"))):
        raise ValueError("EG2_OPERATIONAL_RELEASE_MISMATCH")
    now = _as_aware_datetime(state.now_utc())
    start = _as_aware_datetime(release.get("valid_from"))
    end = _as_aware_datetime(release.get("expires_at"))
    if not start <= now < end:
        raise ValueError("EG2_OPERATIONAL_RELEASE_INACTIVE")
    return proof, status
_SOURCE_IMPLEMENTATIONS = {
    "local_semantic", "model_loader", "qualification", "observer",
}


def _is_digest(value: object, *, length: int = 64) -> bool:
    return (isinstance(value, str) and len(value) == length
            and all(character in "0123456789abcdef" for character in value))


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:DUPLICATE_KEY")
        result[key] = value
    return result


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


@dataclass(frozen=True)
class EG2CandidatePrecallBinding:
    """An immutable canonical commitment; the digest is trusted out of band."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "EG2CandidatePrecallBinding":
        if not isinstance(value, dict) or frozenset(value) not in {
            _TOP_LEVEL_FIELDS, _OPERATIONAL_BINDING_FIELDS, _LOCAL_EXPLORATORY_BINDING_FIELDS,
        }:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SCHEMA_FIELDS")
        operational = set(value) == _OPERATIONAL_BINDING_FIELDS
        exploratory = set(value) == _LOCAL_EXPLORATORY_BINDING_FIELDS
        legacy_identity = (
            value.get("task_id"), value.get("campaign_id"), value.get("attempt_id"),
            value.get("output_root"),
        ) == (
            "VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION",
            "vip07-r221-eg2-shared-retrieval-006", "attempt-006",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006",
        )
        r223_identity = (
            value.get("task_id"), value.get("campaign_id"), value.get("attempt_id"),
            value.get("output_root"),
        ) == (
            "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
            "vip07-r223-eg2-shared-retrieval-007", "attempt-007",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007",
        )
        op06_identity = (
            value.get("task_id"), value.get("campaign_id"), value.get("attempt_id"),
            value.get("output_root"),
        ) == ("VIP-OP06-B12", "vip-op06-b12", "attempt-001", _OP06_OUTPUT)
        operational_identity = (
            value.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1"
            and value.get("task_id") == "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY"
            and value.get("operational_scope") == "REAL_EG2_PILOT"
        )
        exploratory_identity = (
            value.get("schema_id") == "vip07.eg2-local-exploratory-binding.v1"
            and value.get("task_id") == "VIP07-R251-ISOLATED-LOCAL-EXPLORATORY-EXECUTION"
            and value.get("operational_scope") == "LOCAL_EXPLORATORY"
        )
        synthetic_identity = (
            value.get("schema_id") == "vip07.eg2-candidate-precall-binding.v3"
            and (legacy_identity or r223_identity or op06_identity)
            and value.get("operational_scope") == "SYNTHETIC_ONLY"
        )
        if ((operational and not operational_identity)
                or (exploratory and not exploratory_identity)
                or (not operational and not exploratory and not synthetic_identity)):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:AUTHORITY")
        if operational:
            execution = value.get("operational_execution")
            if not isinstance(execution, dict) or set(execution) != _OPERATIONAL_EXECUTION_FIELDS:
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_FIELDS")
            for section, required in _OPERATIONAL_SUBFIELDS.items():
                section_value = execution.get(section)
                if not isinstance(section_value, dict) or set(section_value) != required:
                    raise ValueError(f"EG2_PRECALL_BINDING_INVALID:OPERATIONAL_{section.upper()}")
                for key, item in section_value.items():
                    if key.endswith("sha256") and not _is_digest(item):
                        raise ValueError(f"EG2_PRECALL_BINDING_INVALID:OPERATIONAL_{section.upper()}_DIGEST")
            build = execution["build_authority"]
            operational_source_digests = build.get("source_implementation_digests")
            if (not _is_digest(build.get("envelope_sha256"))
                    or not _is_digest(build.get("source_commit"), length=40)
                    or not _is_digest(build.get("source_tree"), length=40)
                    or not isinstance(operational_source_digests, dict)
                    or set(operational_source_digests) != _SOURCE_IMPLEMENTATIONS
                    or any(not _is_digest(item) for item in operational_source_digests.values())):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_BUILD")
            release = execution["release"]
            if (not all(isinstance(release.get(key), str) and release[key].strip()
                         for key in ("issuer_id", "valid_from", "expires_at"))
                    or type(release.get("revoked")) is not bool
                    or type(release.get("test_only")) is not bool):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_RELEASE")
            workload = execution["source_workload"]
            if not all(isinstance(workload.get(key), str) and workload[key].strip()
                       for key in ("source_id", "corpus_id", "reservation_id", "evidence_namespace")):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_SOURCE_WORKLOAD")
            namespace = Path(workload["evidence_namespace"])
            if (not namespace.is_absolute() or str(namespace) != workload["evidence_namespace"]
                    or namespace == namespace.parent
                    or any(part in {".", ".."} for part in namespace.parts)):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_EVIDENCE_NAMESPACE")
            if (execution["build_authority"].get("operation") != "BUILD"
                    or execution["release"].get("revoked") is not False
                    or not isinstance(execution["source_workload"].get("authorization_refs"), list)
                    or not execution["source_workload"]["authorization_refs"]
                    or not all(isinstance(x, str) and x for x in execution["source_workload"]["authorization_refs"])
                    or not isinstance(execution["execution"].get("command"), list)
                    or not execution["execution"]["command"]
                    or not all(isinstance(x, str) and x for x in execution["execution"]["command"])):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_AUTHORITY")
        if any(value.get(name) != pinned for name, pinned in _PINNED_MODEL.items()):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:PINNED_MODEL_OR_RUNTIME")
        if exploratory:
            execution = value.get("exploratory_execution")
            if (not isinstance(execution, dict) or set(execution) != _LOCAL_EXPLORATORY_SECTIONS):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_FIELDS")
            sections = execution
            for section, required in _LOCAL_EXPLORATORY_SUBFIELDS.items():
                section_value = sections.get(section)
                if not isinstance(section_value, dict) or set(section_value) != required:
                    raise ValueError(f"EG2_PRECALL_BINDING_INVALID:EXPLORATORY_{section.upper()}")
            source = sections["source"]
            if (not all(type(source.get(key)) is str and source[key].strip()
                        for key in ("source_id", "source_revision_id", "authorization_ref"))
                    or not _is_digest(source.get("source_sha256"))):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_SOURCE")
            workload = sections["workload"]
            query = workload.get("query")
            if (not all(_is_digest(workload.get(key)) for key in (
                    "manifest_sha256", "workload_sha256", "query_sha256", "windows_sha256"))
                    or type(query) is not str or not query.strip()
                    or hashlib.sha256(query.encode("utf-8")).hexdigest() != workload["query_sha256"]):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_WORKLOAD")
            local_execution = sections["execution"]
            if (not isinstance(local_execution.get("command"), list)
                    or local_execution["command"] != value.get("command")
                    or not _is_digest(local_execution.get("configuration_sha256"))
                    or local_execution.get("runtime_identity") != value.get("runtime_identity")
                    or local_execution.get("attempt_id") != value.get("attempt_id")):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_EXECUTION")
            authorization = sections["authorization"]
            if (not all(type(authorization.get(key)) is str and authorization[key].strip()
                        for key in ("owner_permission_ref", "architect_directive_id"))):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_AUTHORIZATION")
            handling = sections["handling"]
            namespace_value = handling.get("evidence_namespace")
            namespace = Path(namespace_value) if type(namespace_value) is str else Path(".")
            if (not namespace.is_absolute() or str(namespace) != namespace_value
                    or namespace == namespace.parent
                    or any(part in {".", ".."} for part in namespace.parts)
                    or type(handling.get("network_access")) is not bool
                    or handling.get("network_access") is not False
                    or handling.get("admission") != "NONE"
                    or _aware_time(handling.get("retention_until")) is None
                    or namespace_value != value.get("output_root")):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_HANDLING")
        limits = value.get("resource_ceilings")
        if (not isinstance(limits, dict) or set(limits) != _RESOURCE_FIELDS
                or (not (operational or exploratory) and limits != _REQUIRED_LIMITS)
                or ((operational or exploratory) and (
                    any(type(limits[name]) is not int or limits[name] <= 0 for name in _RESOURCE_FIELDS)
                    or limits["max_model_loads"] != 1
                    or (exploratory and limits["max_encoded_inputs"] != 4)
                ))):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:RESOURCE_CEILINGS")
        if not _is_digest(value.get("source_commit"), length=40):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_COMMIT")
        if not _is_digest(value.get("source_tree"), length=40):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_TREE")
        source_digests = value.get("source_implementation_digests")
        if (not isinstance(source_digests, dict) or set(source_digests) != _SOURCE_IMPLEMENTATIONS
                or any(not _is_digest(digest) for digest in source_digests.values())):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_IMPLEMENTATION_DIGESTS")
        if (value.get("point_profile_id") != "vip07-real-eg2-point-direct-modality-v2"
                or value.get("video_profile_id") != "vip07-real-eg2-video-direct-modality-v2"):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:PROFILE_PAIR")
        if any(not _is_digest(value.get(name)) for name in _DIGEST_FIELDS):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:DIGEST")
        for name in ("model_revision", "lexical_interpreter", "runtime_identity", "point_revision_id",
                     "video_revision_id", "output_root", "campaign_id", "environment_prefix",
                     "model_root", "python_version", "platform", "device", "weight_dtype"):
            if not isinstance(value.get(name), str) or not value[name].strip():
                raise ValueError(f"EG2_PRECALL_BINDING_INVALID:{name.upper()}")
        if not isinstance(value.get("command"), list) or not value["command"] or any(
            not isinstance(part, str) or not part for part in value["command"]
        ):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:COMMAND")
        mode_index = value["command"].index("--execution-mode") if "--execution-mode" in value["command"] else -1
        command_mode = value["command"][mode_index + 1] if 0 <= mode_index < len(value["command"]) - 1 else None
        if exploratory:
            bound_args = value["command"][3:]
            expected_flags = (
                "--manifest", "--binding", "--grant", "--preflight", "--receipt", "--qualification-binding",
            )
            if (value["command"][0] != value["lexical_interpreter"]
                    or value["command"][1:3] != ["-m", "vip_fvs.local_exploratory"]
                    or len(bound_args) != 12
                    or tuple(bound_args[::2]) != expected_flags
                    or any(not Path(path).is_absolute() or str(Path(path)) != path
                           for path in bound_args[1::2])):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_COMMAND")
            if value["exploratory_execution"]["execution"]["configuration_sha256"] != local_exploratory_configuration_sha256(value):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPLORATORY_CONFIGURATION_DIGEST")
        else:
            expected_evidence_parent = (
                "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007"
                if r223_identity else "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006"
            )
            if op06_identity:
                expected_evidence_parent = _OP06_OUTPUT
                command = value["command"]
                for flag, key in (("--campaign-id", "campaign_id"), ("--work-root", "output_root")):
                    if command.count(flag) != 1 or command[command.index(flag) + 1:][:1] != [value[key]]:
                        raise ValueError("EG2_PRECALL_BINDING_INVALID:OP06_COMMAND")
            if (value["command"][0] != value["lexical_interpreter"]
                    or (not operational and value["output_root"] != expected_evidence_parent)
                    or value["command"][1:4] != ["-m", "vip_fvs.eg2_qualification", "--representation-version"]
                    or "direct-modality-v2" not in value["command"]
                    or value["command"].count("--execution-mode") != 1
                    or command_mode not in {"preflight-only", "actual-qualification"}
                    or "--precall-binding" not in value["command"]
                    or "--execution-release" not in value["command"]):
                raise ValueError("EG2_PRECALL_BINDING_INVALID:EXECUTION")
        if operational and value["operational_execution"]["release"]["operational_scope_sha256"] != operational_scope_sha256(value):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:OPERATIONAL_SCOPE_DIGEST")
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "EG2CandidatePrecallBinding":
        try:
            value = json.loads(raw, object_pairs_hook=_reject_duplicate_pairs,
                               parse_constant=lambda _value: (_ for _ in ()).throw(
                                   ValueError("EG2_PRECALL_BINDING_INVALID:NONFINITE")))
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


@dataclass(frozen=True)
class LocalV2ServingPrecallBinding:
    """Purpose-specific current-serving commitment kept separate from historical qualification."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "LocalV2ServingPrecallBinding":
        if not isinstance(value, dict) or set(value) != _LOCAL_V2_SERVING_BINDING_FIELDS:
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:FIELDS")
        if (value.get("schema_id") != "vip07.eg2-local-v2-serving-binding.v1"
                or value.get("task_id") != "VIP07-R261-LOCAL-V2-PRODUCT-SERVING-IMPLEMENTATION"
                or value.get("operational_scope") != "LOCAL_V2_SERVING"):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:IDENTITY")
        for field in (
            "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
            "package_set_sha256", "qualification_preflight_sha256", "qualification_receipt_sha256",
            "historical_binding_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
            "video_profile_fingerprint", "reservation_root_sha256",
        ):
            if not _is_digest(value.get(field)):
                raise ValueError(f"EG2_LOCAL_V2_SERVING_BINDING_INVALID:{field.upper()}")
        for field in ("application_commit", "application_tree"):
            if not _is_digest(value.get(field), length=40):
                raise ValueError(f"EG2_LOCAL_V2_SERVING_BINDING_INVALID:{field.upper()}")
        implementation_digests = value.get("application_implementation_digests")
        if (not isinstance(implementation_digests, dict)
                or set(implementation_digests) != _SOURCE_IMPLEMENTATIONS
                or any(not _is_digest(item) for item in implementation_digests.values())):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:IMPLEMENTATION_DIGESTS")
        if (value.get("representation_version") != "direct-modality-v2"
                or any(value.get(name) != _PINNED_MODEL[name] for name in (
                    "model_root", "runtime_identity", "model_revision", "model_inventory_sha256",
                    "weights_sha256", "processor_digest", "runtime_lock_sha256", "package_set_sha256",
                ))):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:PINNED_RUNTIME")
        reservation_root = value.get("reservation_root")
        if (type(reservation_root) is not str or not Path(reservation_root).is_absolute()
                or str(Path(reservation_root)) != reservation_root):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_INVALID:RESERVATION_ROOT")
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
    try:
        fd = os.open(source, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_UNAVAILABLE") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_PATH_INVALID")
        raw = stream.read()
    if hashlib.sha256(raw).hexdigest() != expected_digest:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_DIGEST_MISMATCH")
    return LocalV2ServingPrecallBinding.from_json(raw)


def validate_local_v2_serving_binding(
    binding: LocalV2ServingPrecallBinding, *, expected_digest: str,
    expected_values: Mapping[str, object],
) -> LocalV2ServingPrecallBinding:
    if type(binding) is not LocalV2ServingPrecallBinding or binding.sha256 != expected_digest:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_DIGEST_MISMATCH")
    if not isinstance(expected_values, Mapping) or set(expected_values) != _LOCAL_V2_SERVING_BINDING_FIELDS:
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_EXPECTED_FIELDS_INVALID")
    if binding.canonical_record() != dict(expected_values):
        raise ValueError("EG2_LOCAL_V2_SERVING_BINDING_MISMATCH")
    return binding


def validate_mode_bound_release(
    binding: EG2CandidatePrecallBinding, *, requested_mode: str, release_mode: object,
) -> None:
    """Require CLI, immutable binding command, and release to agree on the mode."""
    if requested_mode not in {"preflight-only", "actual-qualification"}:
        raise ValueError("EG2_EXECUTION_MODE_INVALID")
    command = binding.canonical_record()["command"]
    try:
        mode_index = command.index("--execution-mode")
        bound_mode = command[mode_index + 1]
    except (ValueError, IndexError) as exc:
        raise ValueError("EG2_EXECUTION_MODE_BINDING_MISMATCH") from exc
    if command.count("--execution-mode") != 1 or bound_mode != requested_mode or release_mode != requested_mode:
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
    if validated.sha256 != expected_digest or not isinstance(expected_values, Mapping) or record != expected_values:
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")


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
    operational = record.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1"
    exploratory = record.get("schema_id") == "vip07.eg2-local-exploratory-binding.v1"
    if not isinstance(expected_values, Mapping):
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if not operational and not exploratory and set(expected_values) - _TOP_LEVEL_FIELDS:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if operational or exploratory:
        expected_paths = set(_TOP_LEVEL_FIELDS)
        if operational:
            for section, fields in _OPERATIONAL_SUBFIELDS.items():
                if section == "release":
                    continue  # Independently checked against the verifier-issued status below.
                expected_paths.update(f"operational_execution.{section}.{field}" for field in fields)
        else:
            for section, fields in _LOCAL_EXPLORATORY_SUBFIELDS.items():
                expected_paths.update(f"exploratory_execution.{section}.{field}" for field in fields)
        if set(expected_values) != expected_paths:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
        def observed(path: str) -> object:
            current: object = record
            for part in path.split("."):
                if not isinstance(current, Mapping) or part not in current:
                    return None
                current = current[part]
            return current
        if any(observed(name) != expected for name, expected in expected_values.items()):
            raise ValueError("EG2_PRECALL_BINDING_MISMATCH")
    elif any(record.get(name) != expected for name, expected in expected_values.items()):
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")
    if not operational:
        if not exploratory:
            raise ValueError("EG2_PRECALL_BINDING_RETIRED")
        local_scope = _LOCAL_EXPLORATORY_SCOPE.get()
        if local_scope is None:
            raise ValueError("LOCAL_EXPLORATORY_AUTHORIZATION_UNAVAILABLE")
        _verify_local_exploratory_scope_state(local_scope, binding)
        # One-shot authority is consumed before returning to the unchanged loader.
        local_scope.consume(binding)
    if operational:
        release_scope = _OPERATIONAL_RELEASE_SCOPE.get()
        if release_scope is None:
            raise ValueError("EG2_OPERATIONAL_RELEASE_UNAVAILABLE")
        _verify_operational_scope_state(release_scope, binding)
        # Shared across copied contexts; consumption survives constructor failure.
        release_scope.consume(binding)
    if before_load is not None:
        before_load()
    return binding


_ORDINARY_V2_BUILD_BINDING_DOMAIN = b"VIP07:ORDINARY-V2-BUILD-PRECALL:v1\x00"
_ORDINARY_V2_BUILD_BINDING_FIELDS = frozenset({
    "schema_id", "build_scope", "issuer_ref", "grant_id", "release_sha256",
    "trust_config_sha256", "status_snapshot_sha256", "reservation_id",
    "reservation_record_sha256", "test_only",
})


@dataclass(frozen=True)
class OrdinaryV2BuildPrecallBinding:
    """Closed identity commitment checked against signed authority at construction time."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "OrdinaryV2BuildPrecallBinding":
        from .source_authority.contracts import OrdinaryV2BuildScope

        if not isinstance(value, dict) or set(value) != _ORDINARY_V2_BUILD_BINDING_FIELDS:
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:FIELDS")
        if value.get("schema_id") != "vip07.ordinary-v2-build-precall.v1":
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:AUTHORITY")
        if not isinstance(value.get("build_scope"), dict):
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE")
        scope_values = dict(value["build_scope"])
        for sequence_field in ("window_fingerprints", "prepared_frame_ids"):
            if isinstance(scope_values.get(sequence_field), list):
                scope_values[sequence_field] = tuple(scope_values[sequence_field])
        try:
            scope = OrdinaryV2BuildScope(**scope_values)
        except (TypeError, ValueError) as exc:
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE") from exc
        if (not isinstance(value["build_scope"], dict)
                or canonical_bytes(scope.to_dict()) != canonical_bytes(value["build_scope"])
                or type(value["test_only"]) is not bool):
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:BUILD_SCOPE")
        for field in ("release_sha256", "trust_config_sha256", "status_snapshot_sha256", "reservation_id",
                      "reservation_record_sha256"):
            if not _is_digest(value[field]):
                raise ValueError(f"EG2_ORDINARY_BUILD_BINDING_INVALID:{field.upper()}")
        for field in ("issuer_ref", "grant_id"):
            if type(value[field]) is not str or not value[field] or "\x00" in value[field]:
                raise ValueError(f"EG2_ORDINARY_BUILD_BINDING_INVALID:{field.upper()}")
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "OrdinaryV2BuildPrecallBinding":
        try:
            value = json.loads(
                raw, object_pairs_hook=_reject_duplicate_pairs,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("NONFINITE")),
            )
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:JSON") from exc
        return cls.from_mapping(value)

    @classmethod
    def from_verified_authority(cls, release: object, reservation: object) -> "OrdinaryV2BuildPrecallBinding":
        from .ordinary_v2_build_authority import (
            OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
            _RELEASE_SEAL, _RESERVATION_SEAL,
        )

        if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
                or type(reservation) is not OrdinaryV2BuildReservation or reservation._seal is not _RESERVATION_SEAL
                or reservation.release_sha256 != release.release_sha256):
            raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:AUTHORITY")
        return cls.from_mapping({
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
        })

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(
            _ORDINARY_V2_BUILD_BINDING_DOMAIN + canonical_bytes(self.canonical_record())
        ).hexdigest()


def _validate_ordinary_v2_build_binding(
    binding: OrdinaryV2BuildPrecallBinding,
    *, expected_digest: str, expected_values: Mapping[str, object], release: object,
    reservation: object, now_utc: datetime, allow_test_only: bool,
) -> OrdinaryV2BuildPrecallBinding:
    from .local_v2_authority import LocalV2TrustSnapshot, _TRUST_SEAL
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, _RESERVATION_ROOT, _reservation_identity,
        _checked_reservation_root, _revalidate_ordinary_v2_source_rights,
    )
    from .source_authority.contracts import ExpectedGrantScope
    from .source_authority.verify import verify_grant

    if type(binding) is not OrdinaryV2BuildPrecallBinding:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:TYPE")
    record = binding.canonical_record()
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_DIGEST_MISMATCH")
    if not isinstance(expected_values, Mapping):
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:EXPECTED_VALUES")
    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or type(reservation) is not OrdinaryV2BuildReservation or reservation._seal is not _RESERVATION_SEAL):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
    scope = release.payload.scope
    if dict(expected_values) != scope.to_dict():
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_INVALID:EXPECTED_VALUES")
    expected_record = {
        "schema_id": "vip07.ordinary-v2-build-precall.v1", "build_scope": scope.to_dict(),
        "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
        "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
        "status_snapshot_sha256": release.status_sha256, "reservation_id": reservation.reservation_id,
        "reservation_record_sha256": reservation.record_sha256, "test_only": release.test_only,
    }
    if canonical_bytes(record) != canonical_bytes(expected_record):
        raise ValueError("EG2_ORDINARY_BUILD_BINDING_MISMATCH")
    if (reservation.release_sha256 != release.release_sha256
            or reservation.attempt_id != scope.attempt_id
            or reservation.test_only != release.test_only
            or reservation.reservation_id != _reservation_identity(release)):
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_MISMATCH")
    if release.test_only and not allow_test_only:
        raise ValueError("EG2_ORDINARY_BUILD_TEST_ONLY_REFUSED")
    now = _as_aware_datetime(now_utc)
    rights = release._source_rights
    try:
        scope_start = datetime.strptime(scope.valid_from, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        scope_expiry = datetime.strptime(scope.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        outer_expiry = datetime.strptime(release.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        rights_expiry = datetime.strptime(rights.payload.expires_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError) as exc:
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_VALIDITY_INVALID") from exc
    if (now < scope_start or now >= scope_expiry or now >= outer_expiry or now >= rights_expiry):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_EXPIRED")
    trust = release._trust_snapshot
    if (type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL
            or trust.purpose != "ORDINARY_V2_BUILD" or trust.config_sha256 != release.trust_config_sha256
            or trust.status_sha256 != release.status_sha256 or now >= trust.valid_until
            or release.payload.grant_id in trust.revoked_grant_ids):
        raise ValueError("EG2_ORDINARY_BUILD_TRUST_STATUS_INVALID")
    if (type(rights) is not VerifiedSourceRights or rights._seal is not _PROOF_SEAL
            or rights.payload.expires_at <= now.strftime("%Y-%m-%dT%H:%M:%SZ")
            or rights.envelope_sha256 != scope.source_rights_grant_sha256
            or "READ_FOR_INDEX" not in rights.payload.scope.permitted_operations):
        raise ValueError("EG2_ORDINARY_BUILD_SOURCE_RIGHTS_INVALID")
    try:
        _revalidate_ordinary_v2_source_rights(rights, now_utc=now)
    except Exception as exc:
        raise ValueError("EG2_ORDINARY_BUILD_SOURCE_RIGHTS_STATUS_INVALID") from exc
    expected_scope = ExpectedGrantScope(
        release.payload.purpose, release.payload.operations, release.payload.artifact_types,
        release.payload.retention_scope, scope,
    )
    try:
        verified = verify_grant(release.envelope_bytes, trust.trust_store, now, expected_scope)
    except Exception as exc:
        raise ValueError("EG2_ORDINARY_BUILD_RELEASE_REVALIDATION_FAILED") from exc
    if verified.payload != release.payload:
        raise ValueError("EG2_ORDINARY_BUILD_RELEASE_CHANGED")
    root = Path(reservation.record_path).parent
    if (not reservation.record_path or Path(reservation.record_path) != root / (reservation.reservation_id + ".json")
            or (not release.test_only and root != _RESERVATION_ROOT)):
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_ROOT_MISMATCH")
    _checked_reservation_root(root, create=False)
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        fd = os.open(reservation.reservation_id + ".json", os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_INVALID")
            reservation_raw = stream.read()
    finally:
        os.close(root_fd)
    if hashlib.sha256(reservation_raw).hexdigest() != reservation.record_sha256:
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_CHANGED")
    try:
        reservation_record = json.loads(reservation_raw.decode("utf-8", "strict"), object_pairs_hook=_reject_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_INVALID") from exc
    expected_reservation = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id, "signed_reservation_id": scope.reservation_id,
        "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
        "status_sha256": release.status_sha256, "attempt_id": scope.attempt_id,
        "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
        "reserved_at": reservation.reserved_at, "test_only": release.test_only,
    }
    if reservation_record != expected_reservation or canonical_bytes(reservation_record) != reservation_raw:
        raise ValueError("EG2_ORDINARY_BUILD_RESERVATION_RECORD_MISMATCH")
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
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, require_production_ordinary_v2_build_release,
    )

    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or type(reservation) is not OrdinaryV2BuildReservation or reservation._seal is not _RESERVATION_SEAL):
        raise ValueError("EG2_ORDINARY_BUILD_AUTHORITY_UNAVAILABLE")
    require_production_ordinary_v2_build_release(release)
    token = _ORDINARY_V2_BUILD_LOADER_AUTHORITY.set((release, reservation, False))
    try:
        yield
    finally:
        _ORDINARY_V2_BUILD_LOADER_AUTHORITY.reset(token)


@contextmanager
def _ordinary_v2_build_test_scope(release: object, reservation: object):
    """Private fixture-only route; TEST_ONLY authority remains unqualifying."""
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )

    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or not release.test_only or type(reservation) is not OrdinaryV2BuildReservation
            or reservation._seal is not _RESERVATION_SEAL or not reservation.test_only
            or reservation.release_sha256 != release.release_sha256):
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
    "schema_id",
    "release_id",
    "attempt_id",
    "authority_binding_sha256",
    "harness_sha256",
    "model_revision",
    "weights_sha256",
    "processor_digest",
    "model_inventory_sha256",
    "representation_version",
    "point_profile_fingerprint",
    "video_profile_fingerprint",
    "workload_id",
    "real_media",
    "persistent_index",
    "network_egress",
    "containment_profile_sha256",
    "max_rss_bytes",
    "max_mps_bytes",
    "max_scratch_bytes",
    "deadline_seconds",
    "attempt_marker_path",
})
_B12_DIGEST_FIELDS = (
    "authority_binding_sha256",
    "harness_sha256",
    "weights_sha256",
    "processor_digest",
    "model_inventory_sha256",
    "point_profile_fingerprint",
    "video_profile_fingerprint",
    "containment_profile_sha256",
)
_B12_AUTHORITY_MATCH_REQUIRED_FIELDS = (
    "release_id",
    "attempt_id",
    "model_revision",
    "weights_sha256",
    "processor_digest",
    "model_inventory_sha256",
)
_B12_AUTHORITY_MATCH_OPTIONAL_FIELDS = (
    "representation_version",
    "workload_id",
    "point_profile_fingerprint",
    "video_profile_fingerprint",
    "harness_sha256",
    "containment_profile_sha256",
    "real_media",
    "persistent_index",
    "network_egress",
)


def _validate_b12_fields(record: Mapping[str, object]) -> None:
    if record.get("schema_id") != B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:SCHEMA_ID")
    if record.get("representation_version") != "direct-modality-v2":
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:REPRESENTATION_VERSION")
    if record.get("workload_id") != _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:WORKLOAD_ID")
    if record.get("real_media") is not False:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:REAL_MEDIA_FORBIDDEN")
    if record.get("persistent_index") is not False:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:PERSISTENT_INDEX_FORBIDDEN")
    if record.get("network_egress") is not False:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:NETWORK_EGRESS_FORBIDDEN")
    for field in ("release_id", "attempt_id", "model_revision"):
        val = record.get(field)
        if type(val) is not str or not val.strip() or val != val.strip() or "\x00" in val:
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{field.upper()}")
    for field in _B12_DIGEST_FIELDS:
        if not _is_digest(record.get(field)):
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{field.upper()}")
    for field, ceiling in (("max_rss_bytes", 6 << 30), ("max_mps_bytes", 8 << 30),
                           ("max_scratch_bytes", 64 << 20)):
        val = record.get(field)
        if type(val) is not int or not 0 < val <= ceiling:
            raise ValueError(f"EG2_B12_QUALIFICATION_BINDING_INVALID:{field.upper()}")
    deadline = record.get("deadline_seconds")
    if type(deadline) not in (int, float) or not math.isfinite(deadline) or not 0 < deadline <= 60:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:DEADLINE_SECONDS")
    if record["release_id"] == "VIP-OP06-B12" and (
        record["max_rss_bytes"], record["max_mps_bytes"], record["max_scratch_bytes"], deadline
    ) != (6 << 30, 8 << 30, 64 << 20, 60):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:RESOURCE_CEILINGS")
    marker = record.get("attempt_marker_path")
    if type(marker) is not str or not marker or "\x00" in marker:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:ATTEMPT_MARKER_PATH")
    marker_path = Path(marker)
    if (not marker_path.is_absolute() or str(marker_path) != marker
            or marker_path == marker_path.parent
            or any(part in {".", ".."} for part in marker_path.parts)):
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


def validate_b12_synthetic_qualification_binding(
    payload: object,
) -> B12SyntheticQualificationPrecallBinding:
    """Strict closed-schema JSON/mapping validator for B12 synthetic qualification."""
    if type(payload) is bytes:
        try:
            payload = payload.decode("utf-8", "strict")
        except UnicodeDecodeError as exc:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:JSON") from exc
    if type(payload) is str:
        try:
            payload = json.loads(
                payload,
                object_pairs_hook=_reject_duplicate_pairs,
                parse_constant=lambda _value: (_ for _ in ()).throw(
                    ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:NONFINITE")
                ),
            )
        except (json.JSONDecodeError, RecursionError, TypeError) as exc:
            raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:JSON") from exc
        except ValueError as exc:
            if "DUPLICATE_KEY" in str(exc):
                raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:DUPLICATE_KEY") from exc
            raise
    if not isinstance(payload, Mapping):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:TYPE")
    keys = frozenset(payload.keys())
    if _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS - keys:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:MISSING_FIELDS")
    if keys - _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS:
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_INVALID:UNKNOWN_FIELDS")
    _validate_b12_fields(payload)
    return B12SyntheticQualificationPrecallBinding(**{
        key: payload[key] for key in _B12_SYNTHETIC_QUALIFICATION_BINDING_FIELDS
    })


def _b12_canonical_json_sha256(obj: Mapping[str, object]) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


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
    try:
        fd = os.open(authority_binding_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_UNAVAILABLE") from exc
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID")
        raw = stream.read()
    try:
        authority_obj = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_NONFINITE")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID") from exc
    if type(authority_obj) is not dict:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_FILE_INVALID")
    computed_digest = _b12_canonical_json_sha256(authority_obj)
    if computed_digest != expected_trusted_binding_sha256 or computed_digest != binding.authority_binding_sha256:
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_DIGEST_MISMATCH")
    binding_record = binding.canonical_record()
    required = _B12_AUTHORITY_MATCH_REQUIRED_FIELDS
    if binding.release_id == "VIP-OP06-B12":
        required = tuple(key for key in binding_record if key not in {"schema_id", "authority_binding_sha256"})
    for field in required:
        if field not in authority_obj or authority_obj[field] != binding_record[field]:
            raise ValueError(f"EG2_B12_QUALIFICATION_AUTHORITY_FIELD_MISMATCH:{field.upper()}")
    for field in _B12_AUTHORITY_MATCH_OPTIONAL_FIELDS:
        if field in authority_obj and authority_obj[field] != binding_record[field]:
            raise ValueError(f"EG2_B12_QUALIFICATION_AUTHORITY_FIELD_MISMATCH:{field.upper()}")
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
        if not isinstance(release_payload, Mapping):
            raise ValueError("EG2_B12_QUALIFICATION_RELEASE_INVALID")
        if release_payload.get("release_id") != binding.release_id:
            raise ValueError("EG2_B12_QUALIFICATION_RELEASE_MISMATCH")
        if "attempt_id" in release_payload and release_payload.get("attempt_id") != binding.attempt_id:
            raise ValueError("EG2_B12_QUALIFICATION_RELEASE_MISMATCH")
        if ("authority_binding_sha256" in release_payload
                and release_payload.get("authority_binding_sha256") != binding.authority_binding_sha256):
            raise ValueError("EG2_B12_QUALIFICATION_RELEASE_MISMATCH")
        if "revoked" in release_payload and release_payload.get("revoked") is not False:
            raise ValueError("EG2_B12_QUALIFICATION_RELEASE_REVOKED")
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
    state = _B12_SYNTHETIC_QUALIFICATION_SCOPE.get()
    if (state is None or type(state) is not _B12QualificationScopeState
            or state.seal is not _B12_QUALIFICATION_SEAL):
        raise ValueError("EG2_B12_QUALIFICATION_AUTHORITY_UNAVAILABLE")
    if (binding != state.binding or binding.sha256 != state.binding.sha256
            or binding.authority_binding_sha256 != state.expected_trusted_binding_sha256):
        raise ValueError("EG2_B12_QUALIFICATION_BINDING_MISMATCH")
    if (binding.model_revision != expected_model_revision
            or binding.weights_sha256 != expected_weights_sha256
            or binding.processor_digest != expected_processor_digest
            or binding.model_inventory_sha256 != expected_inventory_sha256
            or binding.point_profile_fingerprint != expected_point_fingerprint
            or binding.video_profile_fingerprint != expected_video_fingerprint):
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
    marker_path = Path(binding.attempt_marker_path)
    with state.lock:
        if state.claimed:
            raise ValueError("EG2_B12_QUALIFICATION_ALREADY_CLAIMED")
        state.claimed = True
        parent = marker_path.parent
        if parent.is_symlink():
            raise ValueError("EG2_B12_QUALIFICATION_MARKER_DIR_INVALID")
        if not parent.exists():
            parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not parent.is_dir():
            raise ValueError("EG2_B12_QUALIFICATION_MARKER_DIR_INVALID")
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(marker_path, flags, 0o600)
        except FileExistsError as exc:
            raise ValueError("EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED") from exc
        except OSError as exc:
            raise ValueError("EG2_B12_QUALIFICATION_MARKER_UNAVAILABLE") from exc
        payload = _canonical_json({
            "schema_id": "vip07.b12-synthetic-qualification-claim.v1",
            "release_id": binding.release_id,
            "attempt_id": binding.attempt_id,
            "authority_binding_sha256": binding.authority_binding_sha256,
            "binding_sha256": binding.sha256,
        }).encode("utf-8")
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    return binding
