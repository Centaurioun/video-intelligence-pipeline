"""Receipt-first, isolated runtime composition for an explicitly authorized pilot.

This adapter deliberately does not create authority or controlled-runtime tokens.
The caller supplies an independently verified authority decision and a pinned
R223 qualification receipt; the existing controlled loader remains the only
production construction seam.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Callable, Mapping
from types import MappingProxyType

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import (
    PINNED_EG2_MODEL_REVISION,
    _build_direct_modality_eg2_profiles,
    load_controlled_local_eg2_runtime,
)
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget


class PilotRuntimeError(ValueError):
    """Raised when a receipt-first pilot runtime cannot be proven safe to load."""


class VerifiedPilotAuthority:
    """Opaque result type issued only after an authority verifier succeeds."""

    __slots__ = ("authority_id", "authority_sha256", "scope_sha256", "runtime_scope", "index_scope", "run_budget")
    _SEAL = object()

    def __init__(self, authority_id: str, authority_sha256: str, scope_sha256: str,
                 *, runtime_scope: Mapping[str, object] | None = None,
                 index_scope: Mapping[str, object] | None = None,
                 run_budget: PilotRunBudget | None = None, _seal: object | None = None):
        if _seal is not self._SEAL:
            raise TypeError("VerifiedPilotAuthority is verifier-issued")
        object.__setattr__(self, "authority_id", authority_id)
        object.__setattr__(self, "authority_sha256", authority_sha256)
        object.__setattr__(self, "scope_sha256", scope_sha256)
        object.__setattr__(self, "runtime_scope", MappingProxyType(dict(runtime_scope or {})))
        object.__setattr__(self, "index_scope", MappingProxyType(dict(index_scope or {})))
        object.__setattr__(self, "run_budget", run_budget)

    def __setattr__(self, _name: str, _value: object) -> None:
        raise AttributeError("VerifiedPilotAuthority is immutable")


def _issue_verified_authority(authority_id: str, authority_sha256: str,
                              scope_sha256: str,
                              runtime_scope: Mapping[str, object] | None = None,
                              index_scope: Mapping[str, object] | None = None,
                              run_budget: PilotRunBudget | None = None) -> VerifiedPilotAuthority:
    """Private constructor for an independently trusted authority verifier."""
    return VerifiedPilotAuthority(authority_id, authority_sha256, scope_sha256,
                                  runtime_scope=runtime_scope, index_scope=index_scope,
                                  run_budget=run_budget,
                                  _seal=VerifiedPilotAuthority._SEAL)


def issue_runtime_authority_from_pilot(authority: object) -> VerifiedPilotAuthority:
    """Bind startup to the exact digest and runtime commitments of a verified pilot authority."""
    from .pilot_authority import PilotAuthority

    if type(authority) is not PilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    return _issue_verified_authority(
        authority.authority_id, authority.digest,
        hashlib.sha256(_canonical({
            "corpus": _plain(authority.corpus), "queries": _plain(authority.queries),
            "runtime": _plain(authority.runtime), "index": _plain(authority.index),
        })).hexdigest(),
        runtime_scope=authority.runtime,
        index_scope=authority.index,
        run_budget=authority.run_budget,
    )


@dataclass(frozen=True)
class PilotRuntime:
    point_runtime: object
    video_runtime: object
    authority_id: str
    authority_sha256: str
    qualification_receipt_sha256: str
    qualification_receipt_canonical_sha256: str
    precall_binding_sha256: str
    point_profile_fingerprint: str
    video_profile_fingerprint: str
    preconstruction_result: object
    run_budget: PilotRunBudget
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _PILOT_RUNTIME_SEAL:
            raise TypeError("PilotRuntime is issued only by load_receipt_first_pilot_runtime")


_PILOT_RUNTIME_SEAL = object()


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _plain(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value


def _digest(value: object) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(char in "0123456789abcdef" for char in value))


def _budgeted_call(budget: PilotRunBudget, call: Callable[[], object], refusal_code: str) -> object:
    before = budget.snapshot().refusal_count
    try:
        return call()
    except Exception:
        if budget.snapshot().refusal_count == before:
            budget.record_refusal(refusal_code)
        raise


def pilot_schema_compatibility_digest() -> str:
    """Commit the exact existing authenticated persistence reader and shared ranker source."""
    repo_root = Path(__file__).resolve().parents[2]
    paths = {
        "authenticated_reader": repo_root / "experiments/persistent_local_index/video_persistence.py",
        "shared_ranker": Path(__file__).with_name("video_retrieval.py"),
    }
    source_digests: dict[str, str] = {}
    for name, path in paths.items():
        if path.is_symlink() or not path.is_file():
            raise PilotRuntimeError("PILOT_SCHEMA_COMPATIBILITY_SOURCE_UNAVAILABLE")
        source_digests[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    contract = {
        "schema_contract": "vip07.r228.synthetic-video-schema-compatibility.v1",
        "qualification_mode": "SYNTHETIC",
        "manifest_schema_id": "vip07.video-manifest.v1",
        "generation_schema_id": "vip07.video-generation.v1",
        "space_schema_id": "vip07.video-space.v1",
        "policy_schema_id": "vip07.video-policy.v1",
        "seal_schema_id": "vip07.video-seal-receipt.v1",
        "admission_schema_id": "vip07.video-admission-receipt.v1",
        "reader": "persistent_local_index.video_persistence.read_admitted_video_revision",
        "ranker": "vip_fvs.video_retrieval._score_video_window_snapshot",
        "implementation_sha256": source_digests,
    }
    return hashlib.sha256(_canonical(contract)).hexdigest()


def _load_qualification_receipt(path: str | Path, *, expected_raw_sha256: str,
                                expected_canonical_sha256: str) -> dict[str, object]:
    source = Path(path)
    if source.is_symlink() or not source.is_file():
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_PATH_INVALID")
    raw = source.read_bytes()
    if not _digest(expected_raw_sha256) or hashlib.sha256(raw).hexdigest() != expected_raw_sha256:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_RAW_DIGEST_MISMATCH")
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID") from exc
    if not isinstance(receipt, dict):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID")
    if not _digest(expected_canonical_sha256) or hashlib.sha256(_canonical(receipt)).hexdigest() != expected_canonical_sha256:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_CANONICAL_DIGEST_MISMATCH")
    if (receipt.get("schema_id") != "vip07.real-eg2-direct-modality-qualification-receipt.v2"
            or receipt.get("campaign_id") != "vip07-r223-eg2-shared-retrieval-007"
            or receipt.get("disposition") != "QUALIFIED_REAL_EG2"
            or receipt.get("is_qualified_real_eg2") is not True
            or receipt.get("is_test_double") is not False
            or receipt.get("operational_scope") != "SYNTHETIC_ONLY"
            or receipt.get("internal_model_consumption") != "NOT_OBSERVED"):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_NOT_ACCEPTED_R223")
    predicates = receipt.get("qualification_predicates")
    if not isinstance(predicates, dict) or predicates.get("failed_predicate_ids") != []:
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")
    inner = predicates.get("predicates")
    if not isinstance(inner, dict) or not inner or any(value is not True for value in inner.values()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")
    return receipt


def _receipt_identity(receipt: Mapping[str, object], binding: EG2CandidatePrecallBinding,
                      profiles: tuple[object, object]) -> None:
    record = binding.canonical_record()
    expected_profiles = {
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
    }
    receipt_profiles = receipt.get("profiles")
    expected = {
        "candidate_binding_sha256": binding.sha256,
        "model_loads": 1,
        "model_loaded": True,
        "profile_id": record["point_profile_id"],
        "profile_fingerprint": expected_profiles["point_profile_fingerprint"],
    }
    if any(receipt.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_IDENTITY_MISMATCH")
    if not isinstance(receipt_profiles, dict) or any(
        receipt_profiles.get(key) != value for key, value in expected_profiles.items()
    ):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PROFILE_PAIR_MISMATCH")
    if any(record.get(key) != value for key, value in expected_profiles.items()):
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_PAIR_MISMATCH")
    for key in (
        "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
        "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
        "lexical_interpreter_sha256", "runtime_identity", "effective_modality_config_sha256",
    ):
        # The qualification receipt's committed artifact inventory is checked against
        # the full identity in the trusted binding before the loader is entered.
        if not record.get(key):
            raise PilotRuntimeError("PILOT_BINDING_RUNTIME_IDENTITY_INCOMPLETE")
    inv = receipt.get("artifact_inventory")
    if not isinstance(inv, list) or not inv:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISSING")
    observed_inventory = hashlib.sha256(_canonical(inv)).hexdigest()
    if observed_inventory != record["model_inventory_sha256"]:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISMATCH")


def _authority_runtime_identity(authority: VerifiedPilotAuthority, record: Mapping[str, object],
                                profiles: tuple[object, object]) -> None:
    """Require the independently verified operation scope to pin this exact R223 runtime."""
    scope = getattr(authority, "runtime_scope", None)
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISSING")
    pair_digest = hashlib.sha256(_canonical({
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
    })).hexdigest()
    code_digest = hashlib.sha256(_canonical(record["source_implementation_digests"])).hexdigest()
    expected = {
        "representation_pair_digest": pair_digest,
        "model_inventory_digest": record["model_inventory_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_digest": record["tokenizer_inventory_sha256"],
        "lock_digest": record["runtime_lock_sha256"],
        "package_set_digest": record["package_set_sha256"],
        "code_identity_digest": code_digest,
    }
    if any(scope.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_AUTHORITY_RUNTIME_SCOPE_MISMATCH")


def _authority_index_identity(authority: VerifiedPilotAuthority, profiles: tuple[object, object]) -> None:
    scope = authority.index_scope
    if not isinstance(scope, Mapping):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_MISSING")
    if scope.get("video_profile_fingerprint") != profiles[1].profile_fingerprint:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_PROFILE_MISMATCH")
    if scope.get("schema_compatibility_digest") != pilot_schema_compatibility_digest():
        raise PilotRuntimeError("PILOT_AUTHORITY_SCHEMA_COMPATIBILITY_MISMATCH")
    for key in ("video_window_generation_id", "video_space_id", "admission_receipt_sha256"):
        if not _digest(scope.get(key)):
            raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")
    if type(scope.get("video_window_revision_id")) is not str or not scope["video_window_revision_id"]:
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")
    windows = scope.get("window_fingerprints")
    if (type(windows) is not tuple or not windows
            or any(not _digest(item) for item in windows) or len(windows) != len(set(windows))):
        raise PilotRuntimeError("PILOT_AUTHORITY_INDEX_SCOPE_INVALID")


def load_receipt_first_pilot_runtime(
    *,
    receipt_path: str | Path,
    expected_receipt_raw_sha256: str,
    expected_receipt_canonical_sha256: str,
    precall_binding: EG2CandidatePrecallBinding,
    expected_binding_sha256: str,
    direct_modality_identity: DirectModalityEG2Identity,
    expected_profile_fingerprints: tuple[str, str],
    model_root: str | Path,
    authority_verifier: Callable[[], VerifiedPilotAuthority],
    preconstruction_verifier: Callable[[VerifiedPilotAuthority, tuple[object, object]], object],
    loader_factory: Callable[..., tuple[object, object]] = load_controlled_local_eg2_runtime,
) -> PilotRuntime:
    """Validate all pinned evidence and authority before entering the model loader.

    ``loader_factory`` is injectable for model-free control-flow tests. Tests must
    use nonqualifying wrappers; only the default path calls the controlled loader.
    """
    if type(precall_binding) is not EG2CandidatePrecallBinding:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_REQUIRED")
    if not _digest(expected_binding_sha256) or precall_binding.sha256 != expected_binding_sha256:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_DIGEST_MISMATCH")
    record = precall_binding.canonical_record()
    if (record.get("model_revision") != PINNED_EG2_MODEL_REVISION
            or record.get("operational_scope") != "SYNTHETIC_ONLY"
            or record.get("task_id") != "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE"):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_NOT_R223")
    if type(direct_modality_identity) is not DirectModalityEG2Identity:
        raise PilotRuntimeError("PILOT_DIRECT_MODALITY_IDENTITY_REQUIRED")
    profiles = _build_direct_modality_eg2_profiles(direct_modality_identity)
    actual_fingerprints = tuple(profile.profile_fingerprint for profile in profiles)
    if expected_profile_fingerprints != actual_fingerprints:
        raise PilotRuntimeError("PILOT_PROFILE_FINGERPRINTS_MISMATCH")
    if (record.get("point_profile_fingerprint"), record.get("video_profile_fingerprint")) != actual_fingerprints:
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_FINGERPRINTS_MISMATCH")
    receipt = _load_qualification_receipt(
        receipt_path, expected_raw_sha256=expected_receipt_raw_sha256,
        expected_canonical_sha256=expected_receipt_canonical_sha256,
    )
    _receipt_identity(receipt, precall_binding, profiles)
    if not callable(authority_verifier):
        raise PilotRuntimeError("PILOT_AUTHORITY_VERIFIER_REQUIRED")
    authority = authority_verifier()
    if (type(authority) is not VerifiedPilotAuthority
            or not authority.authority_id.strip() or not _digest(authority.authority_sha256)
            or not _digest(authority.scope_sha256)):
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if (type(authority.run_budget) is not PilotRunBudget
            or authority.run_budget.authority_id != authority.authority_id
            or authority.run_budget.authority_sha256 != authority.authority_sha256):
        raise PilotRuntimeError("PILOT_RUN_BUDGET_AUTHORITY_MISMATCH")
    try:
        authority.run_budget.check_runtime("before-preconstruction")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    _budgeted_call(authority.run_budget,
                   lambda: _authority_runtime_identity(authority, record, profiles),
                   "PILOT_AUTHORITY_RUNTIME_SCOPE_REJECTED")
    _budgeted_call(authority.run_budget,
                   lambda: _authority_index_identity(authority, profiles),
                   "PILOT_AUTHORITY_INDEX_SCOPE_REJECTED")
    if not callable(preconstruction_verifier):
        authority.run_budget.record_refusal("PILOT_PRECONSTRUCTION_VERIFIER_REQUIRED")
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_VERIFIER_REQUIRED")
    preconstruction_result = _budgeted_call(
        authority.run_budget,
        lambda: preconstruction_verifier(authority, profiles),
        "PILOT_PRECONSTRUCTION_SCOPE_REJECTED",
    )
    if not isinstance(authority.authority_id, str) or not authority.authority_id.strip():
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    if authority.run_budget.snapshot().asset_count <= 0:
        authority.run_budget.record_refusal("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
        raise PilotRuntimeError("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
    try:
        authority.run_budget.check_runtime("before-runtime-startup")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    point_runtime, video_runtime = _budgeted_call(
        authority.run_budget,
        lambda: loader_factory(
            model_root=model_root,
            model_revision=PINNED_EG2_MODEL_REVISION,
            weights_sha256=record["weights_sha256"],
            processor_digest=record["processor_digest"],
            processor_observations_out=processor_observations,
            artifact_inventory_sha256=record["model_inventory_sha256"],
            representation_version="direct-modality-v2",
            direct_modality_identity=direct_modality_identity,
            expected_profile_fingerprints=actual_fingerprints,
            precall_binding=precall_binding,
            expected_binding_digest=expected_binding_sha256,
            expected_binding_values=record,
            model_entry_observations_out=model_entry_observations,
        ),
        "PILOT_RUNTIME_STARTUP_FAILED",
    )
    try:
        authority.run_budget.check_runtime("after-runtime-startup")
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc
    if (point_runtime is video_runtime
            or getattr(getattr(point_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[0]
            or getattr(getattr(video_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[1]):
        raise PilotRuntimeError("PILOT_RUNTIME_WRAPPER_PAIR_MISMATCH")
    return PilotRuntime(
        point_runtime, video_runtime, authority.authority_id, authority.authority_sha256,
        expected_receipt_raw_sha256, expected_receipt_canonical_sha256,
        precall_binding.sha256, actual_fingerprints[0], actual_fingerprints[1],
        preconstruction_result,
        authority.run_budget,
        _seal=_PILOT_RUNTIME_SEAL,
    )


__all__ = ["PilotRuntime", "PilotRuntimeError", "VerifiedPilotAuthority", "load_receipt_first_pilot_runtime"]
