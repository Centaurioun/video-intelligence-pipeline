"""Closed, digest-pinned contracts for the bounded Personal Local workflow.

These records describe local application observations.  They are deliberately
separate from Strict Authority proof, grant, capability and trust contracts.
"""
from __future__ import annotations

from ._implementation_sources import BUILD_MODULES

import hashlib
import os
import time
from pathlib import Path
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

from ._personal_local_video_records import (
    _SHA256,
    _ATTEMPT_ID,
    _I64_MIN,
    _I64_MAX,
    _MAX_CANONICAL_RECORD_BYTES,
    _TECHNICAL_KEYS,
    _TECHNICAL_DIGEST_KEYS,
    _RESOURCE_KEYS,
    _RETENTION_KEYS,
    _ACCOUNTING_KEYS,
    _RESOURCE_OBSERVATION_METRIC_KEYS,
    _RESOURCE_OBSERVATION_ALL_KEYS,
    _BATCH_MEMBER_FIELDS,
    _ATTEMPT_STATES,
    _TERMINAL_DISPOSITIONS,
    _ALLOWED_FAILURE_CLASSIFICATIONS,
    PersonalLocalContractError,
    _is_nonempty_str,
    _is_nonempty_stripped_str,
    _is_sha256_str,
    _is_attempt_id_str,
    _is_positive_strict_int,
    _is_nonnegative_strict_int,
    _is_positive_finite_number,
    _is_finite_strict_number,
    _is_safe_absolute_pure_path,
    _parse_timestamp,
    _object_without_duplicate_keys,
    _freeze,
    _verify_raw_canonical_envelope_digest,
    _decode_verified_canonical_dict,
    _RecordMeta,
    _PinnedRecord,
    _validate_technical_section,
    _validate_technical_commitments,
    _validate_resource_ceilings,
    _validate_retention_policy,
    _validate_preview_scalars_and_paths,
    _validate_preview_budgets_and_paths,
    _validate_preview_cross_bindings,
    PersonalLocalWorkloadPreview,
    _validate_startup_scalars_and_paths,
    PersonalLocalStartupConfig,
    _is_valid_delegated_reference,
    _validate_delegated_consent_fields,
    _validate_direct_consent_fields,
    PersonalLocalConsentRecord,
    _is_valid_batch_attempt_id_list,
    _is_valid_batch_member_entry,
    _batch_member_matches_request,
    PersonalLocalBatchGrant,
    PersonalLocalAttemptRecord,
    _is_nonnegative_accounting_mapping,
    _is_valid_completion_accounting,
    _validate_completion_resource_observations,
    _validate_resource_observation_metrics,
    PersonalLocalCompletionReceipt,
    _SHARED_STARTUP_PREVIEW_FIELDS,
    require_personal_local_startup_matches_preview,
)
from ._personal_local_video_fs import (
    _directory_open_flags,
    _step_directory_component,
    _walk_directory_components,
    _open_directory_darwin_fallback,
    _traverse_directory_with_platform_fallback,
    _open_personal_local_directory,
    _attempt_directory,
    _locked_attempt_directory,
    _write_once,
    _write_once_at,
    _stat_file_identity_tuple,
    _require_bounded_regular_single_link,
    _read_bounded_fd_bytes,
    _read_regular_file_at,
)
from ._personal_local_video_attempts import (
    _PinnedConsentContext,
    _AttemptPinRef,
    _validate_pinned_consent_context,
    _build_consent_consumption_marker,
    _consume_consent_and_create_attempt_dir,
    _persist_initial_attempt_files,
    reserve_personal_local_attempt,
    _load_verified_reservation_at,
    _is_valid_terminal_document,
    _verify_succeeded_completion_at,
    _parse_and_verify_terminal_state,
    get_personal_local_attempt_state,
    _require_reserved_attempt_state,
    finish_personal_local_attempt,
    publish_personal_local_failure_evidence,
    _require_verified_observed_output,
    claim_personal_local_attempt_constructor,
)
from ._personal_local_video_gates import (
    _PERSONAL_LOCAL_GATE_SEAL,
    _require_positive_accounting_delta,
    PersonalLocalExecutionAccounting,
    _LoaderValidationRequest,
    _loader_request_matches_startup_commitments,
    _direct_identity_matches_loader_commitments,
    _validate_gate_loader_request,
    PersonalLocalConstructionGate,
    open_personal_local_construction_gate,
    _PERSONAL_LOCAL_QUERY_SEAL,
    PersonalLocalQueryEvidence,
)
from ._personal_local_video_publication import (
    _CompletionPublicationRequest,
    _require_completion_input_types,
    _completion_matches_preview_and_output,
    _validate_completion_resource_and_wall_limits,
    _validate_completion_publication_preconditions,
    _reopen_and_verify_output_unchanged,
    _query_evidence_matches_output,
    _verify_attempt_journal_for_completion,
    _write_completion_and_succeeded_terminal,
    _publish_verified_completion_locked,
    publish_personal_local_completion,
    _SessionInitSpec,
    _is_claimed_gate_for_accounting,
    _gate_and_runtime_match_session_spec,
    _validate_session_init_spec,
    _resolve_session_query_snapshot,
    _resolve_session_query_parameters,
    _build_session_query_evidence_payload,
    _session_query_evidence_is_consistent,
    _publication_accounting_matches_live_counters,
    _live_publication_counters_valid,
    PersonalLocalSession,
    open_personal_local_video_session,
)
from ._personal_local_video_workflow import (
    _build_preview_payload_dict,
    preview_personal_local_video_workload,
    _WorkflowRunRequest,
    _WorkflowMutableProgress,
    _utc_now_iso_z,
    _emit_workflow_event,
    _validate_workflow_record_types,
    _prepare_verified_workflow_identity_and_windows,
    _acquire_controlled_workflow_runtime,
    _require_workflow_within_wall_clock,
    _encode_single_workflow_window,
    _encode_and_finalize_workflow_revision,
    _verify_public_result_projection,
    _build_sampled_completion_receipt,
    _publish_and_verify_workflow_success,
    _record_workflow_abort_best_effort,
    _execute_reserved_workflow,
    _PLAYBACK_COORD_KEYS,
    _extract_single_occurrence_binding,
    _are_valid_i64_playback_coords,
    _is_valid_playback_source_identity,
    _player_mapping_matches_base_identity,
    _try_extract_verified_player_seek_bounds,
    build_personal_local_playback_link,
)
from ._personal_local_video_workflow import (
    _validate_workflow_preconditions_impl,
    run_personal_local_video_workflow_impl,
)


PERSONAL_LOCAL_APPLICATION_IDENTITY = "video-intelligence-pipeline"
PERSONAL_LOCAL_APPLICATION_VERSION = "1"
_PERSONAL_LOCAL_IMPLEMENTATION_PATHS = (
    *BUILD_MODULES,
    "src/vip_fvs/cli.py",
    "src/vip_fvs/eg2_model_loader.py",
    "src/vip_fvs/eg2_candidate_identity.py",
    "src/vip_fvs/ordinary_v2_build_authority.py",
    "src/vip_fvs/local_semantic.py",
    "src/vip_fvs/ordinary_v2_admission.py",
    "src/vip_fvs/source_authority/contracts.py",
    "src/vip_fvs/local_v2_authority.py",
    "src/vip_fvs/eg2_qualification.py",
    "src/vip_fvs/ordinary_v2_build.py",
    "src/vip_fvs/ordinary_v2_output_evidence.py",
    "src/vip_fvs/eg2_runtime.py",
    "src/vip_fvs/video_retrieval.py",
    "src/vip_fvs/video_serving.py",
    "src/gate0/canonical_json.py",
    "experiments/persistent_local_index/storage.py",
    "experiments/persistent_local_index/video_persistence.py",
)


def _read_regular_source_sha256(path: Path, error_message: str) -> str:
    if path.is_symlink() or not path.is_file():
        raise OSError(error_message)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_personal_local_application_implementation_sha256(
    repository_root: Path | None = None,
) -> str:
    """Digest the source modules that implement the consented Personal Local app."""
    root = repository_root or Path(__file__).resolve().parents[2]
    try:
        observed = {
            relative: _read_regular_source_sha256(
                root / relative, "Personal Local implementation source is unavailable"
            )
            for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
        }
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_UNAVAILABLE") from exc
    return hashlib.sha256(canonical_bytes(observed)).hexdigest()


def _verify_application_commitment_section(
    app_section: Mapping[str, Any],
    application_identity: str,
    repository_root: Path | None,
) -> None:
    expected_pairs = (
        (application_identity, PERSONAL_LOCAL_APPLICATION_IDENTITY),
        (app_section["identity"], application_identity),
        (app_section["version"], PERSONAL_LOCAL_APPLICATION_VERSION),
        (
            app_section["implementation_sha256"],
            current_personal_local_application_implementation_sha256(repository_root),
        ),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise PersonalLocalContractError("PERSONAL_LOCAL_APPLICATION_IDENTITY_MISMATCH")


def _technical_commitments_match_direct_identity(
    technical: Mapping[str, Any],
    direct_identity: Any,
    python_version: str,
    loader_sha256: str,
) -> bool:
    runtime = technical["runtime"]
    model = technical["model"]
    processor = technical["processor"]
    expected_pairs = (
        (runtime["version"], python_version),
        (runtime["identity"], direct_identity.runtime_identity),
        (runtime["runtime_lock_sha256"], direct_identity.runtime_lock_sha256),
        (runtime["package_set_sha256"], direct_identity.package_set_sha256),
        (runtime["implementation_sha256"], loader_sha256),
        (model["identity"], direct_identity.representation_id),
        (model["revision"], direct_identity.model_revision),
        (model["weights_sha256"], direct_identity.weights_sha256),
        (model["artifact_inventory_sha256"], direct_identity.model_inventory_sha256),
        (processor["identity"], direct_identity.processor_identity),
        (processor["artifact_inventory_sha256"], direct_identity.processor_digest),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _current_host_runtime_record(sys_mod: Any, platform_mod: Any) -> dict[str, str]:
    return {
        "lexical_interpreter": str(Path(sys_mod.executable).absolute()),
        "environment_prefix": str(Path(sys_mod.prefix).resolve()),
        "python_version": sys_mod.version.split()[0],
        "platform": f"{platform_mod.system().lower()}-{platform_mod.machine().lower()}",
    }


def verify_personal_local_technical_identity(
    *,
    technical_commitments: object,
    direct_modality_identity: object,
    application_identity: str,
    model_root: str | Path,
    repository_root: Path | None = None,
) -> None:
    """Independently verify the consented app, runtime, model, and processor pins.

    This composes only profile-neutral technical checks. It does not load model
    weights, resolve helpers, inspect Strict trust, or consume authority proofs.
    """
    import platform
    import sys

    from .local_semantic import DirectModalityEG2Identity
    from .ordinary_v2_build import (
        OrdinaryV2BuildDenied,
        _require_build_implementation_identities,
        _verify_build_model_inventory,
        _verify_current_build_runtime_identity,
    )

    if type(direct_modality_identity) is not DirectModalityEG2Identity or not isinstance(
        technical_commitments, Mapping
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_INVALID")
    try:
        _verify_application_commitment_section(
            technical_commitments["application"], application_identity, repository_root,
        )
        root = repository_root or Path(__file__).resolve().parents[2]
        implementation_digests = {
            relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
            for relative in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
        }
        _require_build_implementation_identities(implementation_digests)
        loader_sha256 = _read_regular_source_sha256(
            root / "src/vip_fvs/eg2_model_loader.py",
            "controlled loader implementation source is unavailable",
        )
        host_record = _current_host_runtime_record(sys, platform)
        if not _technical_commitments_match_direct_identity(
            technical_commitments, direct_modality_identity, host_record["python_version"], loader_sha256,
        ):
            raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_COMMITMENT_MISMATCH")
        _verify_current_build_runtime_identity(host_record, direct_modality_identity, root)
        _verify_build_model_inventory(model_root, technical_commitments["model"]["artifact_inventory_sha256"])
    except PersonalLocalContractError:
        raise
    except (KeyError, TypeError, ValueError, OSError, OrdinaryV2BuildDenied) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_TECHNICAL_IDENTITY_MISMATCH") from exc



def _validate_workflow_preconditions(req: _WorkflowRunRequest) -> None:
    _validate_workflow_preconditions_impl(
        req,
        verify_technical_identity_fn=verify_personal_local_technical_identity,
    )


def run_personal_local_video_workflow(
    *,
    workload: object,
    artifact_root: Path,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    direct_modality_identity: object,
    expected_workload_sha256: str,
    expected_pts_timebase_evidence_sha256: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    on_event: object = None,
    _synthetic_test_runtime: object = None,
) -> tuple[object, PersonalLocalCompletionReceipt]:
    """Run one consented local BUILD, persist, reopen, query and publish workflow.

    Ordinary execution uses the controlled EG2 loader. A type-checked
    ``CheckedSyntheticEG2Runtime`` may substitute only in generated tests and
    still consumes the one-constructor gate. Callers provide pinned records
    and verified prepared-input provenance, never a model factory.
    """
    return run_personal_local_video_workflow_impl(
        workload=workload,
        artifact_root=artifact_root,
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        created_at=created_at,
        direct_modality_identity=direct_modality_identity,
        expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
        on_event=on_event,
        _synthetic_test_runtime=_synthetic_test_runtime,
        verify_technical_identity_fn=verify_personal_local_technical_identity,
    )
