"""Preview creation, end-to-end workflow execution, and playback link projection."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Mapping

from gate0.canonical_json import canonical_bytes

from ._personal_local_video_attempts import (
    _PinnedConsentContext,
    _validate_pinned_consent_context,
    finish_personal_local_attempt,
    get_personal_local_attempt_state,
    publish_personal_local_failure_evidence,
)
from ._personal_local_video_fs import _attempt_directory
from ._personal_local_video_gates import (
    PersonalLocalConstructionGate,
    PersonalLocalExecutionAccounting,
    open_personal_local_construction_gate,
)
from ._personal_local_video_publication import (
    PersonalLocalSession,
    open_personal_local_video_session,
    publish_personal_local_completion,
)
from ._personal_local_video_records import (
    PersonalLocalAttemptRecord,
    PersonalLocalCompletionReceipt,
    PersonalLocalConsentRecord,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
    _I64_MAX,
    _I64_MIN,
    _is_finite_strict_number,
    _is_nonempty_str,
    _is_nonempty_stripped_str,
    _is_positive_strict_int,
)

def _build_preview_payload_dict(
    startup: PersonalLocalStartupConfig,
    source: Mapping[str, Any],
    commitments: tuple[str, str, str],
    query_params: tuple[str, str, int],
) -> dict[str, Any]:
    prepared_sha, coverage_sha, temporal_sha = commitments
    preview_id, query, top_k = query_params
    tech = startup.technical_commitments
    return {
        "schema_id": PersonalLocalWorkloadPreview.SCHEMA_ID,
        "preview_id": preview_id,
        "source_identity": source["occurrence_id"],
        "source_revision_id": source["source_revision_id"],
        "source_sha256": source["source_sha256"],
        "workload_manifest_sha256": startup.workload_manifest_sha256,
        "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha,
        "temporal_binding_sha256": temporal_sha,
        "application_identity": startup.application_identity,
        "model_identity": tech["model"]["identity"],
        "processor_identity": tech["processor"]["identity"],
        "runtime_identity": startup.runtime_identity,
        "operations": ["build", "query"],
        "model_root": startup.model_root,
        "output_root": startup.output_root,
        "attempt_namespace": startup.attempt_namespace,
        "query": query,
        "top_k": top_k,
        "constructor_budget": 1,
        "encoding_budget": startup.resource_ceilings["max_encoded_inputs"],
        "max_wall_clock_seconds": startup.max_wall_clock_seconds,
        "technical_commitments": tech,
        "resource_ceilings": startup.resource_ceilings,
        "retention_policy": startup.retention_policy,
    }


def preview_personal_local_video_workload(
    *,
    workload: object,
    artifact_root: Path,
    startup: PersonalLocalStartupConfig,
    expected_workload_sha256: str,
    expected_pts_timebase_evidence_sha256: str,
    query: str,
    top_k: int,
    preview_id: str,
    expected_startup_sha256: str,
) -> PersonalLocalWorkloadPreview:
    """Create a closed preview from independently validated workload inputs and startup pins."""
    from dataclasses import replace
    from persistent_local_index.video_persistence import build_video_identity
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import personal_local_prepared_input_commitments

    startup.validate_independently(expected_sha256=expected_startup_sha256)
    if startup.workload_manifest_sha256 != expected_workload_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_WORKLOAD_PIN_MISMATCH")
    if not _is_nonempty_stripped_str(query) or not _is_positive_strict_int(top_k):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_QUERY_INVALID")
    if not _is_nonempty_str(preview_id):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_ID_INVALID")
    spec, windows = prepare_personal_local_video_inputs(
        workload,
        expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        artifact_root=artifact_root,
    )
    if not windows:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_PREPARED_INPUTS_EMPTY")
    modality = startup.technical_commitments["modality_profile"]
    personal_spec = replace(
        spec, qualification_mode="PERSONAL_LOCAL", runtime_identity=modality["video_fingerprint"],
    )
    identity = build_video_identity(personal_spec)
    commitments = personal_local_prepared_input_commitments(identity, windows)
    payload = _build_preview_payload_dict(
        startup, identity.declared_inventory[0], commitments, (preview_id, query, top_k),
    )
    raw = canonical_bytes(payload)
    return PersonalLocalWorkloadPreview.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


@dataclass(frozen=True)
class _WorkflowRunRequest:
    consent_ctx: _PinnedConsentContext
    workload: object
    artifact_root: Path
    attempt_id: str
    created_at: str
    direct_modality_identity: object
    expected_workload_sha256: str
    expected_pts_timebase_evidence_sha256: str
    on_event: object
    synthetic_test_runtime: object


@dataclass
class _WorkflowMutableProgress:
    persisted_window_count: int = 0
    failure_evidence_published: bool = False


def _utc_now_iso_z() -> str:
    from datetime import timezone

    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _emit_workflow_event(
    req: _WorkflowRunRequest,
    event: str,
    completed_windows: int | None = None,
    total_windows: int | None = None,
) -> None:
    if req.on_event is None:
        return
    assert callable(req.on_event)
    prev = req.consent_ctx.preview
    req.on_event({
        "event": event,
        "source_identity": prev.source_identity,
        "source_revision_id": prev.source_revision_id,
        "attempt_id": req.attempt_id,
        "phase": "BUILD",
        "completed_windows": completed_windows,
        "total_windows": total_windows,
    })


def _validate_workflow_record_types(ctx: _PinnedConsentContext) -> None:
    if type(ctx.startup) is not PersonalLocalStartupConfig:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")
    if type(ctx.preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")
    if type(ctx.consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_INPUT_TYPE_INVALID")


def _validate_workflow_preconditions_impl(
    req: _WorkflowRunRequest,
    *,
    verify_technical_identity_fn: Callable[..., None],
) -> None:
    ctx = req.consent_ctx
    _validate_workflow_record_types(ctx)
    if req.on_event is not None and not callable(req.on_event):
        raise PersonalLocalContractError("PERSONAL_LOCAL_EVENT_OBSERVER_INVALID")
    _validate_pinned_consent_context(ctx)
    if (
        req.expected_workload_sha256 != ctx.preview.workload_manifest_sha256
        or req.expected_workload_sha256 != ctx.startup.workload_manifest_sha256
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_MISMATCH")
    verify_technical_identity_fn(
        technical_commitments=ctx.preview.technical_commitments,
        direct_modality_identity=req.direct_modality_identity,
        application_identity=ctx.startup.application_identity,
        model_root=ctx.preview.model_root,
    )


def _prepare_verified_workflow_identity_and_windows(
    req: _WorkflowRunRequest,
) -> tuple[Any, Any]:
    from dataclasses import replace
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from .ordinary_v2_build import prepare_personal_local_video_inputs
    from .ordinary_v2_output_evidence import (
        personal_local_prepared_input_commitments,
        require_personal_local_preview_identity,
    )

    spec, windows = prepare_personal_local_video_inputs(
        req.workload,
        expected_workload_sha256=req.expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=req.expected_pts_timebase_evidence_sha256,
        artifact_root=req.artifact_root,
    )
    if type(spec) is not VideoBuildSpec or not windows:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    prev = req.consent_ctx.preview
    modality = prev.technical_commitments["modality_profile"]
    personal_spec = replace(
        spec, qualification_mode="PERSONAL_LOCAL", runtime_identity=modality["video_fingerprint"],
    )
    identity = build_video_identity(personal_spec)
    require_personal_local_preview_identity(prev, identity, windows)
    actual_commitments = personal_local_prepared_input_commitments(identity, windows)
    expected_commitments = (
        prev.prepared_input_sha256,
        prev.ordered_coverage_sha256,
        prev.temporal_binding_sha256,
    )
    if actual_commitments != expected_commitments:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")
    return identity, windows


def _acquire_controlled_workflow_runtime(
    req: _WorkflowRunRequest,
    gate: PersonalLocalConstructionGate,
) -> Any:
    from .eg2_model_loader import load_controlled_local_eg2_runtime, verify_eg2_model_bundle
    from .local_semantic import CheckedSyntheticEG2Runtime

    prev = req.consent_ctx.preview
    tech = prev.technical_commitments
    modality = tech["modality_profile"]
    if req.synthetic_test_runtime is not None:
        if type(req.synthetic_test_runtime) is not CheckedSyntheticEG2Runtime:
            raise PersonalLocalContractError("PERSONAL_LOCAL_TEST_RUNTIME_INVALID")
        gate.claim_constructor()
        runtime = req.synthetic_test_runtime
    else:
        verified_bundle = verify_eg2_model_bundle(prev.model_root)
        _, runtime = load_controlled_local_eg2_runtime(
            model_root=prev.model_root,
            model_revision=tech["model"]["revision"],
            weights_sha256=tech["model"]["weights_sha256"],
            processor_digest=tech["processor"]["artifact_inventory_sha256"],
            verified_model_bundle=verified_bundle,
            artifact_inventory_sha256=tech["model"]["artifact_inventory_sha256"],
            representation_version="direct-modality-v2",
            direct_modality_identity=req.direct_modality_identity,
            expected_profile_fingerprints=(modality["point_fingerprint"], modality["video_fingerprint"]),
            personal_local_gate=gate,
            personal_local_application_identity=tech["application"]["identity"],
            personal_local_application_version=tech["application"]["version"],
            personal_local_application_implementation_sha256=tech["application"]["implementation_sha256"],
            processor_observations_out=[],
            model_entry_observations_out=[],
        )
    if req.synthetic_test_runtime is None and type(runtime.profile).__name__ != "RealEG2Profile":
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONTROLLED_RUNTIME_MISMATCH")
    if runtime.profile.profile_fingerprint != modality["video_fingerprint"]:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONTROLLED_RUNTIME_MISMATCH")
    return runtime


def _require_workflow_within_wall_clock(
    accounting: PersonalLocalExecutionAccounting,
    max_wall_clock_seconds: float,
) -> None:
    if time.monotonic() - accounting.started_monotonic > max_wall_clock_seconds:
        raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")


def _encode_single_workflow_window(
    runtime: Any,
    window: Any,
    accounting: PersonalLocalExecutionAccounting,
    preview: PersonalLocalWorkloadPreview,
) -> Any:
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    accounting.reserve_build_encoding(budget=preview.encoding_budget)
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    batch = runtime.encode_video_windows((window,))
    _require_workflow_within_wall_clock(accounting, preview.max_wall_clock_seconds)
    if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
    accounting.build_success()
    return batch


def _encode_and_finalize_workflow_revision(
    req: _WorkflowRunRequest,
    identity: Any,
    windows: Any,
    runtime_and_accounting: tuple[Any, PersonalLocalExecutionAccounting, _WorkflowMutableProgress],
) -> tuple[Path, Any]:
    from persistent_local_index.video_persistence import (
        append_video_window,
        begin_video_finalization,
        open_video_revision,
        resume_video_finalization,
        video_revision_paths,
    )

    runtime, accounting, progress = runtime_and_accounting
    ctx = req.consent_ctx
    root = _attempt_directory(ctx.startup, req.attempt_id)
    paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
    total = len(windows)
    with open_video_revision(paths, identity, create=True) as store:
        for window_index, window in enumerate(windows, 1):
            batch = _encode_single_workflow_window(runtime, window, accounting, ctx.preview)
            expected = next(
                item for item in identity.expected_coverage
                if item["window_fingerprint"] == batch.receipts[0].window_fingerprint
            )
            append_video_window(
                store, window, batch.receipts[0], expected["occurrence_bindings"], batch.vectors[0],
            )
            progress.persisted_window_count += 1
            _emit_workflow_event(req, "WINDOW_COMPLETED", window_index, total)
        begin_video_finalization(store)
    resume_video_finalization(paths, identity)
    return root, paths


def _verify_public_result_projection(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    progress: _WorkflowMutableProgress,
    result: Any,
) -> None:
    reservation_sha256 = session._construction_gate._reservation.sha256
    from .video_serving import project_personal_local_video_window_search_result

    try:
        projected_result = project_personal_local_video_window_search_result(result)
        json.dumps(projected_result, allow_nan=False, sort_keys=True, separators=(",", ":"))
    except Exception:
        execution = session._accounting.completion_snapshot(
            persisted_window_count=session._verified_output.persisted_window_count,
        )
        publish_personal_local_failure_evidence(
            startup=req.consent_ctx.startup,
            attempt_id=req.attempt_id,
            failure_phase="PUBLIC_RESULT_PROJECTION",
            failure_code="PUBLIC_RESULT_PROJECTION_REJECTED",
            execution_accounting=execution,
            expected_startup_sha256=req.consent_ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
        progress.failure_evidence_published = True
        raise


def _build_sampled_completion_receipt(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    attempt_root: Path,
) -> PersonalLocalCompletionReceipt:
    import uuid
    from .eg2_model_loader import sample_local_mps_resources

    observed = session._verified_output
    resource_sample = sample_local_mps_resources(session._accounting.started_monotonic, attempt_root)
    session._require_before_deadline()
    execution = session.execution_accounting(persisted_window_count=observed.persisted_window_count)
    prev = req.consent_ctx.preview
    completion_record = {
        "schema_id": PersonalLocalCompletionReceipt.SCHEMA_ID,
        "completion_id": str(uuid.uuid4()),
        "consent_sha256": req.consent_ctx.consent.sha256,
        "attempt_id": req.attempt_id,
        "terminal_disposition": "SUCCEEDED",
        "source_identity": prev.source_identity,
        "source_revision_id": prev.source_revision_id,
        "source_sha256": prev.source_sha256,
        "workload_manifest_sha256": prev.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": execution["build_encoding_successes"] + execution["query_encoding_successes"],
        "temporal_binding_sha256": prev.temporal_binding_sha256,
        "technical_commitments": prev.technical_commitments,
        "resource_observations": {
            "rss_bytes": resource_sample.peak_rss_bytes,
            "mps_driver_bytes": resource_sample.mps_driver_bytes,
            "temp_bytes": resource_sample.temp_bytes,
            "classification": "SAMPLED",
        },
        "execution_accounting": dict(execution),
    }
    completion_raw = canonical_bytes(completion_record)
    return PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=hashlib.sha256(completion_raw).hexdigest(),
    )


def _publish_and_verify_workflow_success(
    req: _WorkflowRunRequest,
    session: PersonalLocalSession,
    completion: PersonalLocalCompletionReceipt,
    artifacts: tuple[Any, Any, Any, str],
) -> None:
    paths, identity, windows, reservation_sha256 = artifacts
    ctx = req.consent_ctx
    publish_personal_local_completion(
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=req.attempt_id,
        completion=completion,
        observed_output=session._verified_output,
        paths=paths,
        independently_pinned_identity=identity,
        prepared_windows=windows,
        execution_session=session,
        query_evidence=session._query_evidence,
        finished_at=_utc_now_iso_z(),
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=reservation_sha256,
    )
    final_state = get_personal_local_attempt_state(
        startup=ctx.startup,
        attempt_id=req.attempt_id,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_attempt_sha256=reservation_sha256,
    )
    if final_state != "SUCCEEDED":
        raise PersonalLocalContractError("PERSONAL_LOCAL_SUCCESS_TERMINAL_READBACK_FAILED")


def _record_workflow_abort_best_effort(
    req: _WorkflowRunRequest,
    abort_info: tuple[str, str],
    accounting: PersonalLocalExecutionAccounting,
    progress: _WorkflowMutableProgress,
) -> None:
    reservation_sha256, disposition = abort_info
    ctx = req.consent_ctx
    try:
        state = get_personal_local_attempt_state(
            startup=ctx.startup,
            attempt_id=req.attempt_id,
            expected_startup_sha256=ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
        if state != "RESERVED":
            return
        if not progress.failure_evidence_published:
            snapshot = accounting.completion_snapshot(
                persisted_window_count=progress.persisted_window_count,
            )
            publish_personal_local_failure_evidence(
                startup=ctx.startup,
                attempt_id=req.attempt_id,
                failure_phase="PRODUCER",
                failure_code=disposition,
                execution_accounting=snapshot,
                expected_startup_sha256=ctx.expected_startup_sha256,
                expected_attempt_sha256=reservation_sha256,
            )
        finish_personal_local_attempt(
            startup=ctx.startup,
            attempt_id=req.attempt_id,
            disposition=disposition,
            finished_at=_utc_now_iso_z(),
            expected_startup_sha256=ctx.expected_startup_sha256,
            expected_attempt_sha256=reservation_sha256,
        )
    except Exception:
        pass


def _execute_reserved_workflow(
    req: _WorkflowRunRequest,
    gate_and_reservation: tuple[PersonalLocalConstructionGate, PersonalLocalAttemptRecord],
    accounting: PersonalLocalExecutionAccounting,
    progress: _WorkflowMutableProgress,
) -> tuple[object, PersonalLocalCompletionReceipt]:
    gate, reservation = gate_and_reservation
    _emit_workflow_event(req, "STARTED")
    identity, windows = _prepare_verified_workflow_identity_and_windows(req)
    runtime = _acquire_controlled_workflow_runtime(req, gate)
    root, paths = _encode_and_finalize_workflow_revision(
        req, identity, windows, (runtime, accounting, progress),
    )
    ctx = req.consent_ctx
    session = open_personal_local_video_session(
        paths=paths,
        independently_pinned_identity=identity,
        prepared_windows=windows,
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=req.attempt_id,
        runtime=runtime,
        accounting=accounting,
        construction_gate=gate,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=reservation.sha256,
    )
    result, _ = session.query()
    _verify_public_result_projection(req, session, progress, result)
    completion = _build_sampled_completion_receipt(req, session, root)
    _publish_and_verify_workflow_success(
        req, session, completion, (paths, identity, windows, reservation.sha256),
    )
    _emit_workflow_event(req, "SUCCEEDED", len(windows), len(windows))
    return result, completion


def run_personal_local_video_workflow_impl(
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
    verify_technical_identity_fn: Callable[..., None],
) -> tuple[object, PersonalLocalCompletionReceipt]:
    """Run one consented local BUILD, persist, reopen, query and publish workflow.

    Ordinary execution uses the controlled EG2 loader. A type-checked
    ``CheckedSyntheticEG2Runtime`` may substitute only in generated tests and
    still consumes the one-constructor gate. Callers provide pinned records
    and verified prepared-input provenance, never a model factory.
    """
    req = _WorkflowRunRequest(
        consent_ctx=_PinnedConsentContext(
            startup=startup,
            preview=preview,
            consent=consent,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
        ),
        workload=workload,
        artifact_root=artifact_root,
        attempt_id=attempt_id,
        created_at=created_at,
        direct_modality_identity=direct_modality_identity,
        expected_workload_sha256=expected_workload_sha256,
        expected_pts_timebase_evidence_sha256=expected_pts_timebase_evidence_sha256,
        on_event=on_event,
        synthetic_test_runtime=_synthetic_test_runtime,
    )
    _validate_workflow_preconditions_impl(req, verify_technical_identity_fn=verify_technical_identity_fn)
    # Resolve the public binding at call time for instrumented workflows.
    from . import personal_local_video as video

    accounting = video.PersonalLocalExecutionAccounting()
    progress = _WorkflowMutableProgress()
    gate, reservation = open_personal_local_construction_gate(
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        created_at=created_at,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
        accounting=accounting,
    )
    try:
        return _execute_reserved_workflow(req, (gate, reservation), accounting, progress)
    except BaseException as exc:
        disposition = "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED"
        _emit_workflow_event(req, disposition)
        _record_workflow_abort_best_effort(req, (reservation.sha256, disposition), accounting, progress)
        raise


_PLAYBACK_COORD_KEYS = (
    "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
)


def _extract_single_occurrence_binding(projected_hit: dict[str, Any]) -> dict[str, Any]:
    bindings = projected_hit.get("occurrence_bindings")
    if type(bindings) is not list or len(bindings) != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_SOURCE_BINDING_INVALID")
    if type(bindings[0]) is not dict:
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_SOURCE_BINDING_INVALID")
    return bindings[0]


def _are_valid_i64_playback_coords(coords: Mapping[str, Any]) -> bool:
    if any(type(value) is not int for value in coords.values()):
        return False
    if not (0 <= coords["stream_index"] <= _I64_MAX):
        return False
    if not (_I64_MIN <= coords["start_pts"] <= _I64_MAX):
        return False
    if not (_I64_MIN <= coords["end_pts_exclusive"] <= _I64_MAX):
        return False
    if coords["end_pts_exclusive"] <= coords["start_pts"]:
        return False
    return 1 <= coords["timebase_num"] <= _I64_MAX and 1 <= coords["timebase_den"] <= _I64_MAX


def _is_valid_playback_source_identity(
    source: Mapping[str, Any],
    binding: Mapping[str, Any],
) -> bool:
    if not all(_is_nonempty_str(source[key]) for key in source):
        return False
    return binding.get("source_sha256") == source["source_sha256"]


def _player_mapping_matches_base_identity(
    player_mapping: object,
    expected_identity_and_coords: dict[str, object],
) -> bool:
    expected_fields = set(expected_identity_and_coords) | {
        "player_seek_start_seconds", "player_seek_end_seconds",
    }
    if type(player_mapping) is not dict or set(player_mapping) != expected_fields:
        return False
    return all(player_mapping[k] == v for k, v in expected_identity_and_coords.items())


def _try_extract_verified_player_seek_bounds(
    player_mapping: object,
    expected_identity_and_coords: dict[str, object],
) -> tuple[float, float] | None:
    if not _player_mapping_matches_base_identity(player_mapping, expected_identity_and_coords):
        return None
    assert isinstance(player_mapping, dict)
    start = player_mapping["player_seek_start_seconds"]
    end = player_mapping["player_seek_end_seconds"]
    if not _is_finite_strict_number(start) or not _is_finite_strict_number(end):
        return None
    assert isinstance(start, (int, float)) and isinstance(end, (int, float))
    return (float(start), float(end)) if 0 <= start < end else None


def build_personal_local_playback_link(
    projected_hit: object,
    *,
    player_mapping: object = None,
) -> dict[str, object]:
    """Preserve source-native coordinates; accept player seek coordinates only from exact mapping."""
    if type(projected_hit) is not dict or projected_hit.get("representation_kind") != "VIDEO_WINDOW":
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_HIT_INVALID")
    binding = _extract_single_occurrence_binding(projected_hit)
    source: dict[str, object] = {
        "source_identity": binding.get("occurrence_id"),
        "source_revision_id": binding.get("source_revision_id"),
        "source_sha256": projected_hit.get("source_sha256"),
    }
    coords: dict[str, object] = {key: projected_hit.get(key) for key in _PLAYBACK_COORD_KEYS}
    if not _are_valid_i64_playback_coords(coords) or not _is_valid_playback_source_identity(source, binding):
        raise PersonalLocalContractError("PERSONAL_LOCAL_PLAYBACK_TEMPORAL_IDENTITY_INVALID")
    base_identity = {**source, **coords}
    link: dict[str, object] = {
        **base_identity,
        "seek_available": False,
        "player_seek_start_seconds": None,
        "player_seek_end_seconds": None,
    }
    seek_bounds = _try_extract_verified_player_seek_bounds(player_mapping, base_identity)
    if seek_bounds is not None:
        link.update({
            "seek_available": True,
            "player_seek_start_seconds": seek_bounds[0],
            "player_seek_end_seconds": seek_bounds[1],
        })
    return link
