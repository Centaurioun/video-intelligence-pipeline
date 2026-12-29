"""Receipt-first pilot runtime validation and startup orchestration."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import (
    PINNED_EG2_MODEL_REVISION,
    _build_direct_modality_eg2_profiles,
)
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget
from ._pilot_runtime_actual import load_actual_pilot_runtime_impl
from ._pilot_runtime_evidence import (
    _load_qualification_receipt,
    _operational_expected_values,
    _receipt_identity,
)
from ._pilot_runtime_types import (
    ModelFreeRuntimeFactory,
    PilotRuntime,
    PilotRuntimeError,
    VerifiedPilotAuthority,
    VerifiedPilotBuildPreconstruction,
    VerifiedPilotPreconstruction,
    _PILOT_RUNTIME_SEAL,
    _budgeted_call,
    _digest,
    _stage_c_telemetry_path,
)
from ._pilot_runtime_validation import (
    _authority_runtime_identity,
    issue_runtime_authority_from_pilot_build_impl,
    validate_authority_build_index_identity,
    validate_authority_index_identity,
)


def _check_release_binding_classification(
    release_status: Mapping[str, object],
    precall_binding: object,
) -> None:
    if type(precall_binding) is not EG2CandidatePrecallBinding:
        return
    binding_test_only = (
        precall_binding.canonical_record().get("operational_execution", {}).get("release", {}).get("test_only")
    )
    if release_status.get("test_only") != binding_test_only:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_CLASSIFICATION_MISMATCH")


def _validate_actual_mode_release(
    operational_release: object | None,
    model_free_factory: ModelFreeRuntimeFactory | None,
    precall_binding: object,
) -> None:
    from . import pilot_authority

    if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
    try:
        release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_UNVERIFIED") from exc
    if release_status.get("test_only") is not False:
        raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_RELEASE")
    _check_release_binding_classification(release_status, precall_binding)
    if operational_release.payload.get("operation") != "BUILD":
        raise PilotRuntimeError("PILOT_OPERATIONAL_BUILD_RELEASE_REQUIRED")
    if model_free_factory is not None:
        raise PilotRuntimeError("PILOT_ACTUAL_MODEL_FREE_FACTORY_FORBIDDEN")


def _validate_mode_and_release(
    execution_mode: str,
    operational_release: object | None,
    model_free_factory: ModelFreeRuntimeFactory | None,
    precall_binding: object,
) -> bool:
    if execution_mode == "ACTUAL_PILOT":
        _validate_actual_mode_release(operational_release, model_free_factory, precall_binding)
        return True
    if execution_mode != "MODEL_FREE":
        raise PilotRuntimeError("PILOT_EXECUTION_MODE_INVALID")
    if type(model_free_factory) is not ModelFreeRuntimeFactory:
        raise PilotRuntimeError("PILOT_MODEL_FREE_FACTORY_REQUIRED")
    if operational_release is not None:
        raise PilotRuntimeError("PILOT_MODEL_FREE_RELEASE_MUST_BE_ABSENT")
    return False


def _validate_actual_binding_record(
    record: Mapping[str, object],
    expected_receipt_raw_sha256: str,
    expected_receipt_canonical_sha256: str,
) -> None:
    expected_headers = (
        record.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1",
        record.get("operational_scope") == "REAL_EG2_PILOT",
        record.get("task_id") == "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY",
    )
    if not all(expected_headers):
        raise PilotRuntimeError("PILOT_OPERATIONAL_PRECALL_BINDING_REQUIRED")
    qualification = record["operational_execution"]["qualification_evidence"]
    if (
        qualification.get("receipt_raw_sha256") != expected_receipt_raw_sha256
        or qualification.get("receipt_canonical_sha256") != expected_receipt_canonical_sha256
    ):
        raise PilotRuntimeError("PILOT_OPERATIONAL_QUALIFICATION_EVIDENCE_MISMATCH")


def _validate_synthetic_binding_record(record: Mapping[str, object]) -> None:
    expected_headers = (
        record.get("model_revision") == PINNED_EG2_MODEL_REVISION,
        record.get("operational_scope") == "SYNTHETIC_ONLY",
        record.get("task_id") == "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
    )
    if not all(expected_headers):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_NOT_R223")


def _validate_binding_for_mode(
    actual_mode: bool,
    precall_binding: object,
    expected_binding_sha256: str,
    expected_receipt_raw_sha256: str,
    expected_receipt_canonical_sha256: str,
) -> Mapping[str, object]:
    if type(precall_binding) is not EG2CandidatePrecallBinding:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_REQUIRED")
    if not _digest(expected_binding_sha256) or precall_binding.sha256 != expected_binding_sha256:
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_DIGEST_MISMATCH")
    record = precall_binding.canonical_record()
    if actual_mode:
        _validate_actual_binding_record(record, expected_receipt_raw_sha256, expected_receipt_canonical_sha256)
    else:
        _validate_synthetic_binding_record(record)
    return record


def _validate_verified_authority_fields(authority: object, actual_mode: bool) -> VerifiedPilotAuthority:
    if type(authority) is not VerifiedPilotAuthority:
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    valid_identity = (
        isinstance(authority.authority_id, str) and bool(authority.authority_id.strip()),
        _digest(authority.authority_sha256),
        _digest(authority.scope_sha256),
    )
    if not all(valid_identity):
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if actual_mode and authority.test_only:
        raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_BUILD_AUTHORITY")
    budget = authority.run_budget
    valid_budget = (
        type(budget) is PilotRunBudget,
        getattr(budget, "authority_id", None) == authority.authority_id,
        getattr(budget, "authority_sha256", None) == authority.authority_sha256,
    )
    if not all(valid_budget):
        raise PilotRuntimeError("PILOT_RUN_BUDGET_AUTHORITY_MISMATCH")
    return authority


def _resolve_verified_authority(
    *,
    actual_mode: bool,
    authority_verifier: Callable[[], VerifiedPilotAuthority],
    precall_binding: EG2CandidatePrecallBinding,
    operational_release: object | None,
    record: Mapping[str, object],
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> VerifiedPilotAuthority:
    if not callable(authority_verifier):
        raise PilotRuntimeError("PILOT_AUTHORITY_VERIFIER_REQUIRED")
    authority = authority_verifier()
    if actual_mode:
        from .pilot_authority import PilotBuildAuthority

        if type(authority) is not PilotBuildAuthority:
            raise PilotRuntimeError("PILOT_BUILD_PHASE_AUTHORITY_REQUIRED")
        authority = issue_runtime_authority_from_pilot_build_impl(
            authority,
            precall_binding,
            operational_release,
            record["operational_execution"]["qualification_evidence"]["technical_identity_sha256"],
            profiles,
            schema_digest_fn,
        )
    return _validate_verified_authority_fields(authority, actual_mode)


def _check_budget_stage(budget: PilotRunBudget, stage: str) -> None:
    try:
        budget.check_runtime(stage)
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc


def _verify_actual_preconstruction(
    authority: VerifiedPilotAuthority,
    record: Mapping[str, object],
    precall_binding: EG2CandidatePrecallBinding,
    operational_release: object | None,
    preconstruction_result: object,
    schema_digest_fn: Callable[[], str],
) -> None:
    budget = authority.run_budget
    try:
        validate_authority_build_index_identity(authority, record, schema_digest_fn)
    except Exception as exc:
        budget.record_refusal("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED")
        raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED") from exc
    checks = (
        type(preconstruction_result) is VerifiedPilotBuildPreconstruction,
        getattr(preconstruction_result, "authority_sha256", None) == authority.authority_sha256,
        getattr(preconstruction_result, "binding_sha256", None) == precall_binding.sha256,
        getattr(preconstruction_result, "release_sha256", None) == operational_release.digest,
        getattr(preconstruction_result, "workload_sha256", None)
        == record["operational_execution"]["source_workload"]["workload_sha256"],
    )
    if not all(checks):
        budget.record_refusal("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")
        raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")


def _verify_model_free_preconstruction(
    authority: VerifiedPilotAuthority,
    profiles: tuple[object, object],
    preconstruction_result: object,
    schema_digest_fn: Callable[[], str],
) -> None:
    budget = authority.run_budget
    _budgeted_call(
        budget,
        lambda: validate_authority_index_identity(authority, profiles, schema_digest_fn),
        "PILOT_AUTHORITY_INDEX_SCOPE_REJECTED",
    )
    if (
        type(preconstruction_result) is not VerifiedPilotPreconstruction
        or preconstruction_result.authority_sha256 != authority.authority_sha256
    ):
        budget.record_refusal("PILOT_PRECONSTRUCTION_RESULT_INVALID")
        raise PilotRuntimeError("PILOT_PRECONSTRUCTION_RESULT_INVALID")


def _verify_preconstruction_for_mode(
    *,
    actual_mode: bool,
    authority: VerifiedPilotAuthority,
    record: Mapping[str, object],
    profiles: tuple[object, object],
    precall_binding: EG2CandidatePrecallBinding,
    operational_release: object | None,
    preconstruction_result: object,
    schema_digest_fn: Callable[[], str],
) -> None:
    budget = authority.run_budget
    _check_budget_stage(budget, "before-preconstruction")
    _budgeted_call(
        budget,
        lambda: _authority_runtime_identity(authority, record, profiles),
        "PILOT_AUTHORITY_RUNTIME_SCOPE_REJECTED",
    )
    if actual_mode:
        _verify_actual_preconstruction(
            authority, record, precall_binding, operational_release, preconstruction_result, schema_digest_fn
        )
    else:
        _verify_model_free_preconstruction(authority, profiles, preconstruction_result, schema_digest_fn)
    if budget.snapshot().asset_count <= 0:
        budget.record_refusal("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
        raise PilotRuntimeError("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")


def _validate_profiles_and_receipt(
    direct_modality_identity: DirectModalityEG2Identity,
    expected_profile_fingerprints: tuple[str, str],
    record: Mapping[str, object],
    precall_binding: EG2CandidatePrecallBinding,
    receipt_path: str | Path,
    expected_receipt_raw_sha256: str,
    expected_receipt_canonical_sha256: str,
) -> tuple[tuple[object, object], tuple[str, str]]:
    if type(direct_modality_identity) is not DirectModalityEG2Identity:
        raise PilotRuntimeError("PILOT_DIRECT_MODALITY_IDENTITY_REQUIRED")
    profiles = _build_direct_modality_eg2_profiles(direct_modality_identity)
    actual_fingerprints = tuple(profile.profile_fingerprint for profile in profiles)
    if expected_profile_fingerprints != actual_fingerprints:
        raise PilotRuntimeError("PILOT_PROFILE_FINGERPRINTS_MISMATCH")
    if (record.get("point_profile_fingerprint"), record.get("video_profile_fingerprint")) != actual_fingerprints:
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_FINGERPRINTS_MISMATCH")
    receipt = _load_qualification_receipt(
        receipt_path,
        expected_raw_sha256=expected_receipt_raw_sha256,
        expected_canonical_sha256=expected_receipt_canonical_sha256,
    )
    _receipt_identity(receipt, precall_binding, profiles)
    return profiles, actual_fingerprints


def _validate_wrapper_pair(
    point_runtime: object,
    video_runtime: object,
    actual_fingerprints: tuple[str, str],
) -> None:
    point_fp = getattr(getattr(point_runtime, "profile", None), "profile_fingerprint", None)
    video_fp = getattr(getattr(video_runtime, "profile", None), "profile_fingerprint", None)
    if point_runtime is video_runtime or (point_fp, video_fp) != actual_fingerprints:
        raise PilotRuntimeError("PILOT_RUNTIME_WRAPPER_PAIR_MISMATCH")


def load_receipt_first_pilot_runtime_impl(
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
    preconstruction_result: object,
    execution_mode: str,
    model_free_factory: ModelFreeRuntimeFactory | None,
    operational_release: object | None,
    schema_digest_fn: Callable[[], str],
) -> PilotRuntime:
    """Validate pinned evidence before either model-free or operational startup."""
    actual_mode = _validate_mode_and_release(execution_mode, operational_release, model_free_factory, precall_binding)
    record = _validate_binding_for_mode(
        actual_mode, precall_binding, expected_binding_sha256,
        expected_receipt_raw_sha256, expected_receipt_canonical_sha256,
    )
    profiles, actual_fingerprints = _validate_profiles_and_receipt(
        direct_modality_identity, expected_profile_fingerprints, record, precall_binding,
        receipt_path, expected_receipt_raw_sha256, expected_receipt_canonical_sha256,
    )
    authority = _resolve_verified_authority(
        actual_mode=actual_mode, authority_verifier=authority_verifier, precall_binding=precall_binding,
        operational_release=operational_release, record=record, profiles=profiles, schema_digest_fn=schema_digest_fn,
    )
    _verify_preconstruction_for_mode(
        actual_mode=actual_mode, authority=authority, record=record, profiles=profiles,
        precall_binding=precall_binding, operational_release=operational_release,
        preconstruction_result=preconstruction_result, schema_digest_fn=schema_digest_fn,
    )
    _check_budget_stage(authority.run_budget, "before-runtime-startup")
    if actual_mode:
        point_runtime, video_runtime = load_actual_pilot_runtime_impl(
            binding=precall_binding, expected_values=_operational_expected_values(record),
            operational_release=operational_release,
            reservation_dir=record["operational_execution"]["source_workload"]["evidence_namespace"],
            model_root=model_root, binding_record=record, direct_modality_identity=direct_modality_identity,
            profiles=profiles, expected_profile_fingerprints=expected_profile_fingerprints,
            expected_binding_sha256=expected_binding_sha256, authority=authority,
            budget=authority.run_budget, schema_digest_fn=schema_digest_fn,
        )
    else:
        point_runtime, video_runtime = _budgeted_call(
            authority.run_budget, lambda: model_free_factory(profiles=profiles), "PILOT_MODEL_FREE_STARTUP_FAILED",
        )
    _check_budget_stage(authority.run_budget, "after-runtime-startup")
    _validate_wrapper_pair(point_runtime, video_runtime, actual_fingerprints)
    return PilotRuntime(
        point_runtime, video_runtime, authority.authority_id, authority.authority_sha256,
        expected_receipt_raw_sha256, expected_receipt_canonical_sha256, precall_binding.sha256,
        actual_fingerprints[0], actual_fingerprints[1], preconstruction_result, authority.run_budget,
        operational_binding=precall_binding if actual_mode else None,
        operational_release=operational_release if actual_mode else None,
        phase_build_authority=authority.phase_build_authority if actual_mode else None,
        stage_c_telemetry_path=_stage_c_telemetry_path(operational_release) if actual_mode else None,
        _seal=_PILOT_RUNTIME_SEAL,
    )
