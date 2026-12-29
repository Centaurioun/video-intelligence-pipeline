"""Controlled runtime construction and fake-constructor harness helpers."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
import json
import os
from pathlib import Path
from typing import Callable, Iterator, Mapping


from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import (
    PINNED_EG2_MODEL_REVISION,
    _build_direct_modality_eg2_profiles,
    load_controlled_local_eg2_runtime,
)
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget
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


def _validate_actual_startup_proofs(
    *,
    binding: object,
    expected_values: Mapping[str, object],
    operational_release: object,
    binding_record: Mapping[str, object],
    authority: object,
    budget: object,
) -> None:
    from . import pilot_authority

    if (
        type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
        or type(binding) is not EG2CandidatePrecallBinding
        or type(authority) is not VerifiedPilotAuthority
        or type(budget) is not PilotRunBudget
        or authority.run_budget is not budget
    ):
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_PROOF_INVALID")
    execution = binding_record["operational_execution"]
    try:
        release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_RELEASE_UNVERIFIED") from exc
    checks = (
        execution["build_authority"].get("operation") == "BUILD",
        execution["release"].get("test_only") is False,
        release_status.get("test_only") is False,
        execution["release"].get("test_only") is release_status.get("test_only"),
        release_status.get("release_sha256") == execution["release"].get("release_sha256"),
        release_status.get("operational_scope_sha256") == execution["release"].get("operational_scope_sha256"),
        expected_values.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1",
    )
    if not all(checks):
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_BINDING_INVALID")


def _build_stage_c_limits(operational_release: object, telemetry_path: Path) -> dict[str, object]:
    if telemetry_path.exists() or telemetry_path.is_symlink():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TELEMETRY_ALREADY_EXISTS")
    ceilings = operational_release.payload.get("resource_ceilings")
    if not isinstance(ceilings, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    stage_limits = {
        "max_text_inputs": ceilings["max_encoded_inputs"],
        "max_image_inputs": ceilings["max_encoded_inputs"],
        "max_video_inputs": ceilings["max_encoded_inputs"],
        "max_rss_bytes": ceilings["max_rss_bytes"],
        "max_mps_driver_bytes": ceilings["max_mps_driver_bytes"],
        "max_temp_disk_bytes": ceilings["max_temp_bytes"],
        "temp_root": str(telemetry_path.parent),
    }
    for key, value in stage_limits.items():
        if key != "temp_root" and (type(value) is not int or value <= 0):
            raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    return stage_limits


@contextmanager
def _temporary_stage_c_env(telemetry_path: Path, stage_limits: Mapping[str, object]) -> Iterator[None]:
    prior_telemetry = os.environ.get("VIP_FVS_STAGE_C_TELEMETRY_OUT")
    prior_limits = os.environ.get("VIP_FVS_STAGE_C_LIMITS_JSON")
    os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"] = str(telemetry_path)
    os.environ["VIP_FVS_STAGE_C_LIMITS_JSON"] = json.dumps(
        stage_limits, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    )
    try:
        yield
    finally:
        if prior_telemetry is None:
            os.environ.pop("VIP_FVS_STAGE_C_TELEMETRY_OUT", None)
        else:
            os.environ["VIP_FVS_STAGE_C_TELEMETRY_OUT"] = prior_telemetry
        if prior_limits is None:
            os.environ.pop("VIP_FVS_STAGE_C_LIMITS_JSON", None)
        else:
            os.environ["VIP_FVS_STAGE_C_LIMITS_JSON"] = prior_limits


def load_actual_pilot_runtime_impl(
    *,
    binding: EG2CandidatePrecallBinding,
    expected_values: Mapping[str, object],
    operational_release: object,
    reservation_dir: str | Path,
    model_root: str | Path,
    binding_record: Mapping[str, object],
    direct_modality_identity: DirectModalityEG2Identity,
    profiles: tuple[object, object],
    expected_profile_fingerprints: tuple[str, str],
    expected_binding_sha256: str,
    authority: VerifiedPilotAuthority,
    budget: PilotRunBudget,
    schema_digest_fn: Callable[[], str],
) -> tuple[object, object]:
    """Enter the frozen, single qualified loader under the R234 one-shot scope."""
    from . import eg2_candidate_identity, pilot_authority
    from .local_semantic import CheckedRealEG2Runtime

    _validate_actual_startup_proofs(
        binding=binding,
        expected_values=expected_values,
        operational_release=operational_release,
        binding_record=binding_record,
        authority=authority,
        budget=budget,
    )
    try:
        budget.check_runtime("before-actual-model-startup")
        _authority_runtime_identity(authority, binding_record, profiles)
        validate_authority_build_index_identity(authority, binding_record, schema_digest_fn)
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_AUTHORITY_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_AUTHORITY_INVALID") from exc

    telemetry_path = _stage_c_telemetry_path(operational_release)
    stage_limits = _build_stage_c_limits(operational_release, telemetry_path)
    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    status_revalidator = partial(pilot_authority.revalidate_operational_release_status, operational_release)
    consume_reservation = partial(pilot_authority.consume_operational_reservation, reservation_dir=str(reservation_dir))
    try:
        with _temporary_stage_c_env(telemetry_path, stage_limits):
            with eg2_candidate_identity.operational_release_scope(
                binding,
                status_revalidator=status_revalidator,
                consume_reservation=consume_reservation,
                now_utc=lambda: datetime.now(timezone.utc),
            ):
                point_runtime, video_runtime = load_controlled_local_eg2_runtime(
                    model_root=model_root,
                    model_revision=str(binding_record["model_revision"]),
                    weights_sha256=str(binding_record["weights_sha256"]),
                    processor_digest=str(binding_record["processor_digest"]),
                    processor_observations_out=processor_observations,
                    artifact_inventory_sha256=str(binding_record["model_inventory_sha256"]),
                    representation_version="direct-modality-v2",
                    direct_modality_identity=direct_modality_identity,
                    expected_profile_fingerprints=expected_profile_fingerprints,
                    precall_binding=binding,
                    expected_binding_digest=expected_binding_sha256,
                    expected_binding_values=expected_values,
                    model_entry_observations_out=model_entry_observations,
                )
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_FAILED")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_FAILED") from exc
    valid_pair = (
        type(point_runtime) is CheckedRealEG2Runtime
        and type(video_runtime) is CheckedRealEG2Runtime
        and point_runtime is not video_runtime
        and point_runtime.is_test_double is False
        and video_runtime.is_test_double is False
        and point_runtime.video_encoder is video_runtime.video_encoder
    )
    if not valid_pair:
        budget.terminate("ACTUAL_RUNTIME_PAIR_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_RUNTIME_PAIR_INVALID")
    return point_runtime, video_runtime


def _validate_mode_and_release(
    execution_mode: str,
    operational_release: object | None,
    model_free_factory: ModelFreeRuntimeFactory | None,
    precall_binding: object,
) -> bool:
    if execution_mode == "ACTUAL_PILOT":
        if operational_release is None:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
        from . import pilot_authority

        if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_REQUIRED")
        try:
            release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
        except Exception as exc:
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_UNVERIFIED") from exc
        if release_status.get("test_only") is not False:
            raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_RELEASE")
        if (
            type(precall_binding) is EG2CandidatePrecallBinding
            and release_status.get("test_only")
            != precall_binding.canonical_record().get("operational_execution", {}).get("release", {}).get("test_only")
        ):
            raise PilotRuntimeError("PILOT_OPERATIONAL_RELEASE_CLASSIFICATION_MISMATCH")
        if operational_release.payload.get("operation") != "BUILD":
            raise PilotRuntimeError("PILOT_OPERATIONAL_BUILD_RELEASE_REQUIRED")
        if model_free_factory is not None:
            raise PilotRuntimeError("PILOT_ACTUAL_MODEL_FREE_FACTORY_FORBIDDEN")
        return True
    if execution_mode != "MODEL_FREE":
        raise PilotRuntimeError("PILOT_EXECUTION_MODE_INVALID")
    if type(model_free_factory) is not ModelFreeRuntimeFactory:
        raise PilotRuntimeError("PILOT_MODEL_FREE_FACTORY_REQUIRED")
    if operational_release is not None:
        raise PilotRuntimeError("PILOT_MODEL_FREE_RELEASE_MUST_BE_ABSENT")
    return False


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
        if (
            record.get("schema_id") != "vip07.eg2-operational-pilot-binding.v1"
            or record.get("operational_scope") != "REAL_EG2_PILOT"
            or record.get("task_id") != "VIP07-R234-OPERATIONAL-LOADER-AUTHORITY-AND-PILOT-EXECUTION-BOUNDARY"
        ):
            raise PilotRuntimeError("PILOT_OPERATIONAL_PRECALL_BINDING_REQUIRED")
        qualification = record["operational_execution"]["qualification_evidence"]
        if (
            qualification.get("receipt_raw_sha256") != expected_receipt_raw_sha256
            or qualification.get("receipt_canonical_sha256") != expected_receipt_canonical_sha256
        ):
            raise PilotRuntimeError("PILOT_OPERATIONAL_QUALIFICATION_EVIDENCE_MISMATCH")
    elif (
        record.get("model_revision") != PINNED_EG2_MODEL_REVISION
        or record.get("operational_scope") != "SYNTHETIC_ONLY"
        or record.get("task_id") != "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE"
    ):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_NOT_R223")
    return record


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
    if (
        type(authority) is not VerifiedPilotAuthority
        or not isinstance(authority.authority_id, str)
        or not authority.authority_id.strip()
        or not _digest(authority.authority_sha256)
        or not _digest(authority.scope_sha256)
    ):
        raise PilotRuntimeError("PILOT_AUTHORITY_NOT_INDEPENDENTLY_VERIFIED")
    if actual_mode and authority.test_only:
        raise PilotRuntimeError("ACTUAL_PILOT_TEST_ONLY_BUILD_AUTHORITY")
    if (
        type(authority.run_budget) is not PilotRunBudget
        or authority.run_budget.authority_id != authority.authority_id
        or authority.run_budget.authority_sha256 != authority.authority_sha256
    ):
        raise PilotRuntimeError("PILOT_RUN_BUDGET_AUTHORITY_MISMATCH")
    return authority


def _check_budget_stage(budget: PilotRunBudget, stage: str) -> None:
    try:
        budget.check_runtime(stage)
    except ValueError as exc:
        raise PilotRuntimeError(str(exc)) from exc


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
        try:
            validate_authority_build_index_identity(authority, record, schema_digest_fn)
        except Exception as exc:
            budget.record_refusal("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED")
            raise PilotRuntimeError("PILOT_AUTHORITY_BUILD_INDEX_SCOPE_REJECTED") from exc
        valid_build = (
            type(preconstruction_result) is VerifiedPilotBuildPreconstruction
            and preconstruction_result.authority_sha256 == authority.authority_sha256
            and preconstruction_result.binding_sha256 == precall_binding.sha256
            and preconstruction_result.release_sha256 == operational_release.digest
            and preconstruction_result.workload_sha256
            == record["operational_execution"]["source_workload"]["workload_sha256"]
        )
        if not valid_build:
            budget.record_refusal("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")
            raise PilotRuntimeError("PILOT_BUILD_PRECONSTRUCTION_RESULT_INVALID")
    else:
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
    if budget.snapshot().asset_count <= 0:
        budget.record_refusal("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")
        raise PilotRuntimeError("PILOT_RUN_BUDGET_ASSETS_NOT_BOUND")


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
    authority = _resolve_verified_authority(
        actual_mode=actual_mode,
        authority_verifier=authority_verifier,
        precall_binding=precall_binding,
        operational_release=operational_release,
        record=record,
        profiles=profiles,
        schema_digest_fn=schema_digest_fn,
    )
    _verify_preconstruction_for_mode(
        actual_mode=actual_mode,
        authority=authority,
        record=record,
        profiles=profiles,
        precall_binding=precall_binding,
        operational_release=operational_release,
        preconstruction_result=preconstruction_result,
        schema_digest_fn=schema_digest_fn,
    )
    _check_budget_stage(authority.run_budget, "before-runtime-startup")
    if actual_mode:
        point_runtime, video_runtime = load_actual_pilot_runtime_impl(
            binding=precall_binding,
            expected_values=_operational_expected_values(record),
            operational_release=operational_release,
            reservation_dir=record["operational_execution"]["source_workload"]["evidence_namespace"],
            model_root=model_root,
            binding_record=record,
            direct_modality_identity=direct_modality_identity,
            profiles=profiles,
            expected_profile_fingerprints=expected_profile_fingerprints,
            expected_binding_sha256=expected_binding_sha256,
            authority=authority,
            budget=authority.run_budget,
            schema_digest_fn=schema_digest_fn,
        )
    else:
        point_runtime, video_runtime = _budgeted_call(
            authority.run_budget,
            lambda: model_free_factory(profiles=profiles),
            "PILOT_MODEL_FREE_STARTUP_FAILED",
        )
    _check_budget_stage(authority.run_budget, "after-runtime-startup")
    if (
        point_runtime is video_runtime
        or getattr(getattr(point_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[0]
        or getattr(getattr(video_runtime, "profile", None), "profile_fingerprint", None) != actual_fingerprints[1]
    ):
        raise PilotRuntimeError("PILOT_RUNTIME_WRAPPER_PAIR_MISMATCH")
    return PilotRuntime(
        point_runtime,
        video_runtime,
        authority.authority_id,
        authority.authority_sha256,
        expected_receipt_raw_sha256,
        expected_receipt_canonical_sha256,
        precall_binding.sha256,
        actual_fingerprints[0],
        actual_fingerprints[1],
        preconstruction_result,
        authority.run_budget,
        operational_binding=precall_binding if actual_mode else None,
        operational_release=operational_release if actual_mode else None,
        phase_build_authority=authority.phase_build_authority if actual_mode else None,
        stage_c_telemetry_path=_stage_c_telemetry_path(operational_release) if actual_mode else None,
        _seal=_PILOT_RUNTIME_SEAL,
    )
