"""Read-only structural inspection of one sealed, unadmitted ordinary V2 revision.

Inspection proves byte and persistence consistency only. It cannot sign output
attestation, publish admission, load a model, or assert semantic quality.
"""
from __future__ import annotations

from ._ordinary_v2_evidence_build_reconcile import (
    _check_locked_ordinary_build_directory,
    _read_and_validate_ordinary_payloads,
    _reconcile_build_execution_accounting,
    _reconcile_evidence_authority_fields,
    _reconcile_evidence_reservation_and_claims,
    _reconcile_evidence_workload_and_model,
    _reconcile_published_or_provisional_evidence,
    _validate_build_release_and_reservation_expectations,
    _validate_ordinary_build_core_inputs,
    _validate_ordinary_build_evidence_expectations,
    _validate_ordinary_build_rights_and_clock,
    _validate_ordinary_build_workload_and_root,
    _validate_provisional_build_evidence,
    _verify_operational_resource_observations,
    inspect_sealed_ordinary_v2_build_output,
)
from ._ordinary_v2_evidence_personal_local import (
    _inspect_locked_personal_local_artifacts,
    _read_fresh_personal_local_inventory,
    _require_persistent_search_retention,
    _serialize_prepared_windows,
    _validate_personal_local_authority,
    _validate_personal_local_paths_and_profile,
    _verify_personal_local_attempt_namespace,
    _verify_personal_local_finalization_files,
    _verify_personal_local_reservation_files,
    inspect_sealed_personal_local_output,
    personal_local_prepared_input_commitments,
    require_personal_local_preview_identity,
)
from ._ordinary_v2_evidence_snapshots import (
    _assemble_persistent_snapshot,
    _build_profile_neutral_snapshot,
    _check_aggregate_artifact_size_bounds,
    _check_aggregate_row_bounds,
    _load_locked_persistent_records,
    _read_persistent_payloads,
    _read_video_window_records,
    _slice_vectors,
    _verify_persistent_attempt_and_completion,
    _verify_persistent_attempt_directories,
    _verify_persistent_attempt_files,
    _verify_persistent_identity_and_bounds,
    _verify_persistent_terminal_record,
    read_personal_local_video_snapshot,
    read_persistent_personal_local_video_snapshot,
)
from ._ordinary_v2_evidence_stable_read import (
    _bounded_artifact_size,
    _bounded_descriptor_size,
    _open_regular_nofollow,
    _open_regular_nofollow_nlink,
    _read_fd_stable,
    _read_fd_stable_bounded,
    _read_published_evidence_stable,
    _read_stable,
    _read_stable_bounded,
    _stat_identity,
    _verify_stable_path_read,
)
from ._ordinary_v2_evidence_types import (
    ObservedOrdinaryV2BuildOutput,
    ObservedPersonalLocalOutput,
    OrdinaryV2OutputInspectionDenied,
    _CEILING_FIELDS,
    _CORE_ARTIFACT_FILES,
    _EXPECTED_FILES,
    _HEX_CHARS,
    _MODEL_SCOPE_FIELDS,
    _OBSERVATION_CEILING_PAIRS,
    _OBSERVATION_SEAL,
    _OrdinaryBuildEvidenceExpectations,
    _OrdinaryInspectionContext,
    _PERSONAL_LOCAL_OBSERVATION_SEAL,
    _PersonalLocalAuthorityBundle,
    _PersistentReadRequest,
    _SEAL_RECEIPT_DOMAIN_PREFIX,
    _build_observed_personal_local_output,
    _compute_ordinary_artifact_inventory,
    _compute_personal_local_inventory,
    _expected_resource_ceilings,
    _is_aware_datetime,
    _is_hex64,
    _parse_canonical,
    _require_safe_empty_staging,
)


__all__ = [
    "OrdinaryV2OutputInspectionDenied",
    "ObservedOrdinaryV2BuildOutput",
    "inspect_sealed_ordinary_v2_build_output",
]
