"""Controlled actual operational pilot runtime loading and Stage-C environment setup."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
import json
import os
from pathlib import Path
from typing import Callable, Iterator, Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import load_controlled_local_eg2_runtime, verify_eg2_model_bundle
from .local_semantic import DirectModalityEG2Identity
from .pilot_authority import PilotRunBudget
from ._pilot_runtime_types import (
    PilotRuntimeError,
    VerifiedPilotAuthority,
    _stage_c_telemetry_path,
)
from ._pilot_runtime_validation import (
    _authority_runtime_identity,
    validate_authority_build_index_identity,
)


def _check_actual_startup_proof_types(
    operational_release: object,
    binding: object,
    authority: object,
    budget: object,
) -> None:
    from . import pilot_authority

    valid = (
        type(operational_release) is pilot_authority.VerifiedPilotOperationalRelease,
        type(binding) is EG2CandidatePrecallBinding,
        type(authority) is VerifiedPilotAuthority,
        type(budget) is PilotRunBudget,
    )
    if not all(valid) or authority.run_budget is not budget:
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_PROOF_INVALID")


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

    _check_actual_startup_proof_types(operational_release, binding, authority, budget)
    execution = binding_record["operational_execution"]
    try:
        release_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    except Exception as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_RELEASE_UNVERIFIED") from exc
    release_meta = execution["release"]
    checks = (
        execution["build_authority"].get("operation") == "BUILD",
        release_meta.get("test_only") is False,
        release_status.get("test_only") is False,
        release_meta.get("test_only") is release_status.get("test_only"),
        release_status.get("release_sha256") == release_meta.get("release_sha256"),
        release_status.get("operational_scope_sha256") == release_meta.get("operational_scope_sha256"),
        expected_values.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1",
    )
    if not all(checks):
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_BINDING_INVALID")


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _build_stage_c_limits(operational_release: object, telemetry_path: Path) -> dict[str, object]:
    if telemetry_path.exists() or telemetry_path.is_symlink():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TELEMETRY_ALREADY_EXISTS")
    ceilings = operational_release.payload.get("resource_ceilings")
    if not isinstance(ceilings, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    numeric_limits = {
        "max_text_inputs": ceilings["max_encoded_inputs"],
        "max_image_inputs": ceilings["max_encoded_inputs"],
        "max_video_inputs": ceilings["max_encoded_inputs"],
        "max_rss_bytes": ceilings["max_rss_bytes"],
        "max_mps_driver_bytes": ceilings["max_mps_driver_bytes"],
        "max_temp_disk_bytes": ceilings["max_temp_bytes"],
    }
    if any(not _is_positive_int(value) for value in numeric_limits.values()):
        raise PilotRuntimeError("PILOT_OPERATIONAL_RESOURCE_CEILINGS_INVALID")
    return {**numeric_limits, "temp_root": str(telemetry_path.parent)}


def _restore_env_var(name: str, prior: str | None) -> None:
    if prior is None:
        os.environ.pop(name, None)
    else:
        os.environ[name] = prior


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
        _restore_env_var("VIP_FVS_STAGE_C_TELEMETRY_OUT", prior_telemetry)
        _restore_env_var("VIP_FVS_STAGE_C_LIMITS_JSON", prior_limits)


def _verify_actual_startup_authority(
    authority: VerifiedPilotAuthority,
    budget: PilotRunBudget,
    binding_record: Mapping[str, object],
    profiles: tuple[object, object],
    schema_digest_fn: Callable[[], str],
) -> None:
    try:
        budget.check_runtime("before-actual-model-startup")
        _authority_runtime_identity(authority, binding_record, profiles)
        validate_authority_build_index_identity(authority, binding_record, schema_digest_fn)
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_AUTHORITY_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_AUTHORITY_INVALID") from exc


def _is_valid_actual_runtime_pair(point_runtime: object, video_runtime: object) -> bool:
    from .local_semantic import CheckedRealEG2Runtime

    checks = (
        type(point_runtime) is CheckedRealEG2Runtime,
        type(video_runtime) is CheckedRealEG2Runtime,
        point_runtime is not video_runtime,
        getattr(point_runtime, "is_test_double", True) is False,
        getattr(video_runtime, "is_test_double", True) is False,
        getattr(point_runtime, "video_encoder", None) is getattr(video_runtime, "video_encoder", object()),
    )
    return all(checks)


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

    _validate_actual_startup_proofs(
        binding=binding,
        expected_values=expected_values,
        operational_release=operational_release,
        binding_record=binding_record,
        authority=authority,
        budget=budget,
    )
    _verify_actual_startup_authority(authority, budget, binding_record, profiles, schema_digest_fn)
    telemetry_path = _stage_c_telemetry_path(operational_release)
    stage_limits = _build_stage_c_limits(operational_release, telemetry_path)
    status_revalidator = partial(pilot_authority.revalidate_operational_release_status, operational_release)
    consume_reservation = partial(pilot_authority.consume_operational_reservation, reservation_dir=str(reservation_dir))
    try:
        verified_bundle = verify_eg2_model_bundle(model_root)
        with (
            _temporary_stage_c_env(telemetry_path, stage_limits),
            eg2_candidate_identity.operational_release_scope(
                binding,
                status_revalidator=status_revalidator,
                consume_reservation=consume_reservation,
                now_utc=lambda: datetime.now(timezone.utc),
            ),
        ):
            point_runtime, video_runtime = load_controlled_local_eg2_runtime(
                model_root=model_root,
                model_revision=str(binding_record["model_revision"]),
                weights_sha256=str(binding_record["weights_sha256"]),
                processor_digest=str(binding_record["processor_digest"]),
                processor_observations_out=[],
                verified_model_bundle=verified_bundle,
                artifact_inventory_sha256=str(binding_record["model_inventory_sha256"]),
                representation_version="direct-modality-v2",
                direct_modality_identity=direct_modality_identity,
                expected_profile_fingerprints=expected_profile_fingerprints,
                precall_binding=binding,
                expected_binding_digest=expected_binding_sha256,
                expected_binding_values=expected_values,
                model_entry_observations_out=[],
            )
    except Exception as exc:
        budget.terminate("ACTUAL_STARTUP_FAILED")
        raise PilotRuntimeError("PILOT_OPERATIONAL_STARTUP_FAILED") from exc
    if not _is_valid_actual_runtime_pair(point_runtime, video_runtime):
        budget.terminate("ACTUAL_RUNTIME_PAIR_INVALID")
        raise PilotRuntimeError("PILOT_OPERATIONAL_RUNTIME_PAIR_INVALID")
    return point_runtime, video_runtime
