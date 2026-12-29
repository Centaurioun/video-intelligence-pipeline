from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from test_ordinary_v2_build_authority import (
    NOW, _build_scope, _release, _source_rights, _trust,
)


def _sealed_fixture(monkeypatch, tmp_path, *, qualification_mode="SYNTHETIC", vector=None,
                    runtime_identity=None):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    spec = replace(VideoBuildSpec.synthetic_fixture(), qualification_mode=qualification_mode,
                   runtime_identity=runtime_identity or VideoBuildSpec.synthetic_fixture().runtime_identity)
    identity = build_video_identity(spec)
    inventory = identity.declared_inventory[0]
    rights = _source_rights(
        monkeypatch, source_revision=inventory["source_revision_id"],
        source_sha256=inventory["source_sha256"],
    )
    trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    fingerprint = identity.expected_coverage[0]["window_fingerprint"]
    scope = replace(
        _build_scope(rights.envelope_sha256, trust.status_sha256),
        source_revision=inventory["source_revision_id"], source_sha256=inventory["source_sha256"],
        workload_sha256=hashlib.sha256(b"synthetic-workload").hexdigest(),
        window_fingerprints=(fingerprint,), prepared_frame_ids=("frame-0",),
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        output_root=str(tmp_path),
    )
    release, _, _, _ = _release(monkeypatch, rights=rights, scope=scope)
    reservation = _reserve_ordinary_v2_build_for_test(
        release, reservation_root=tmp_path / "reservations", now_utc=NOW,
    )
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        expected = spec.expected_coverage[0]
        window = OrderedVideoWindow(
            expected["source_sha256"], expected["stream_index"], expected["start_pts"],
            expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
            expected["construction_id"], expected["sampling_policy_id"], expected["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
        )
        receipt = ProcessorReceipt(fingerprint, ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, expected["occurrence_bindings"],
                            np.asarray([1.0, 0.0] if vector is None else vector, dtype=np.float32))
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    return paths, identity, rights, scope, reservation, seal, window, spec


def _personal_local_attempt(monkeypatch, tmp_path, attempt_id="attempt-success", *, runtime=None, profile=None):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    from vip_fvs.ordinary_v2_output_evidence import (
        inspect_sealed_personal_local_output, personal_local_prepared_input_commitments,
    )
    from vip_fvs.personal_local_video import (
        PersonalLocalConsentRecord, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        PersonalLocalExecutionAccounting, open_personal_local_construction_gate,
    )

    output_root = tmp_path / "output"
    attempt_root = output_root / "attempts-v1" / attempt_id
    spec = replace(VideoBuildSpec.synthetic_fixture(), qualification_mode="PERSONAL_LOCAL",
                   runtime_identity=profile.profile_fingerprint if profile is not None
                   else VideoBuildSpec.synthetic_fixture().runtime_identity)
    identity = build_video_identity(spec)
    expected = spec.expected_coverage[0]
    window = OrderedVideoWindow(
        expected["source_sha256"], expected["stream_index"], expected["start_pts"],
        expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
        expected["construction_id"], expected["sampling_policy_id"], expected["sampling_policy_version"],
        (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
    )
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(identity, (window,))
    inventory_entry = identity.declared_inventory[0]
    preview_payload = contracts._preview_payload()
    preview_payload.update({
        "source_identity": inventory_entry["occurrence_id"],
        "source_revision_id": inventory_entry["source_revision_id"],
        "source_sha256": inventory_entry["source_sha256"],
        "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha,
        "temporal_binding_sha256": temporal_sha,
        "output_root": str(output_root), "attempt_namespace": "attempts-v1",
        "model_root": str(output_root / "model"),
    })
    if profile is not None:
        preview_payload["technical_commitments"]["modality_profile"]["video_fingerprint"] = profile.profile_fingerprint
    preview = contracts._pinned(PersonalLocalWorkloadPreview, preview_payload)
    startup = contracts._pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity, "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments, "model_root": preview.model_root,
        "output_root": preview.output_root, "attempt_namespace": preview.attempt_namespace,
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings, "retention_policy": preview.retention_policy,
    })
    consent = contracts._pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "consent-" + attempt_id,
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-" + attempt_id, "accepted": True,
    })
    accounting = PersonalLocalExecutionAccounting()
    gate, reservation = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        created_at="2026-12-12T12:01:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        accounting=accounting,
    )
    gate.claim_constructor()
    if runtime is not None:
        accounting.build_attempt()
        encoded = runtime.encode_video_windows((window,))
        accounting.build_success()
        vector = encoded.vectors[0]
    else:
        vector = None
    paths, persisted_identity, _, _, _, _, _, _ = _sealed_fixture(
        monkeypatch, attempt_root, qualification_mode="PERSONAL_LOCAL", vector=vector,
        runtime_identity=profile.profile_fingerprint if profile is not None else None,
    )
    observed = inspect_sealed_personal_local_output(
        paths, independently_pinned_identity=persisted_identity, prepared_windows=(window,),
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
    )
    return (paths, persisted_identity, (window,), startup, preview, consent, reservation,
            observed, attempt_root, contracts, gate, accounting)


def test_inspector_reconciles_sealed_unadmitted_synthetic_output(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    paths, identity, rights, scope, reservation, seal, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    observed = inspect_sealed_ordinary_v2_build_output(
        paths, expected_scope=scope, independently_pinned_workload=identity,
        source_rights_proof=rights, now_utc=NOW,
    )
    assert observed.generation_id == identity.video_generation_id
    assert observed.revision_id == identity.video_revision_id
    assert observed.expected_attempt_id == scope.attempt_id
    assert observed.expected_signed_reservation_id == scope.reservation_id
    assert observed.provenance_disposition == "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    assert observed.coverage_state == "COMPLETE"
    assert observed.test_only is True
    assert observed.semantic_quality == "NOT_OBSERVED"
    assert observed.seal_sha256 == hashlib.sha256(
        b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + paths.seal_receipt.read_bytes()
    ).hexdigest()
    assert not paths.admission_receipt.exists()


def test_video_identity_carries_personal_local_profile_without_strict_admission(monkeypatch, tmp_path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, read_admitted_video_revision,
    )
    from types import SimpleNamespace

    identity = build_video_identity(replace(
        VideoBuildSpec.synthetic_fixture(), qualification_mode="PERSONAL_LOCAL",
    ))
    assert identity.generation["qualification_mode"] == "PERSONAL_LOCAL"
    assert identity.manifest["generation"]["qualification_mode"] == "PERSONAL_LOCAL"
    with pytest.raises(ValueError, match="VIDEO_ADMISSION_MODE_INVALID"):
        read_admitted_video_revision(
            object(), SimpleNamespace(expected_qualification_mode="PERSONAL_LOCAL"),
        )


def test_personal_local_output_is_reopened_and_bound_to_profile(monkeypatch, tmp_path):
    paths, identity, _, _, _, _, _, observed, _, _, _, _ = _personal_local_attempt(
        monkeypatch, tmp_path, "attempt-001",
    )
    assert observed.generation_id == identity.video_generation_id
    assert observed.revision_id == identity.video_revision_id
    assert observed.persisted_window_count == 1
    assert observed.artifact_inventory_sha256
    assert not paths.admission_receipt.exists()
    with pytest.raises(TypeError, match="inspector-issued"):
        replace(observed, artifact_inventory_sha256="0" * 64)


def test_personal_local_snapshot_open_reconciles_all_artifacts(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import read_personal_local_video_snapshot
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     observed, _, _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "attempt-snapshot-open")
    snapshot, reopened = read_personal_local_video_snapshot(
        paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
        startup=startup, preview=preview, consent=consent, attempt_id="attempt-snapshot-open",
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
    )
    assert reopened._payload_sha256 == observed._payload_sha256
    assert len(snapshot.records) == len(snapshot.vectors) == 1
    metadata = snapshot.records[0].metadata
    assert (metadata["start_pts"], metadata["end_pts_exclusive"],
            metadata["timebase_num"], metadata["timebase_den"]) == (0, 2, 1, 30)


def test_personal_local_output_inspection_refuses_tampered_artifact(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied
    paths, identity, prepared_windows, startup, preview, consent, reservation, _, _, _, _, _ = _personal_local_attempt(
        monkeypatch, tmp_path, "attempt-tamper",
    )
    paths.vectors.write_bytes(paths.vectors.read_bytes() + b"tamper")
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PERSONAL_LOCAL_OUTPUT_INVALID"):
        __import__("vip_fvs.ordinary_v2_output_evidence", fromlist=["inspect_sealed_personal_local_output"]).inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-tamper",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )


@pytest.mark.parametrize("field", ["temporal_binding_sha256", "ordered_coverage_sha256"])
def test_personal_local_preview_temporal_or_coverage_change_is_refused(monkeypatch, tmp_path, field):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, require_personal_local_preview_identity,
    )
    _, identity, prepared_windows, _, preview, _, _, _, _, _, _, _ = _personal_local_attempt(
        monkeypatch, tmp_path, "attempt-preview-" + field,
    )
    payload = __import__("json").loads(preview.to_canonical_bytes())
    payload[field] = "0" * 64
    changed = contracts._pinned(type(preview), payload)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PREVIEW_COMMITMENT_MISMATCH"):
        require_personal_local_preview_identity(changed, identity, prepared_windows)


def test_personal_local_output_cannot_be_substituted_across_attempts(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_personal_local_output,
    )
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     _, _, _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "attempt-bound-a")
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="RESERVATION_UNVERIFIED"):
        inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-bound-b",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )


def test_personal_local_output_rejects_unapproved_root(monkeypatch, tmp_path):
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied, inspect_sealed_personal_local_output
    (_, identity, prepared_windows, startup, preview, consent, reservation,
     _, _, _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "attempt-alternative-root")
    alternative = video_revision_paths(tmp_path / "unapproved-root", identity.video_generation_id,
                                       identity.video_revision_id)
    alternative.root.mkdir(parents=True)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="ATTEMPT_NAMESPACE_MISMATCH"):
        inspect_sealed_personal_local_output(
            alternative, independently_pinned_identity=identity, prepared_windows=prepared_windows,
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-alternative-root",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )


def test_personal_local_output_rejects_symlinked_attempt_ancestor(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied, inspect_sealed_personal_local_output
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     _, attempt_root, _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "attempt-symlink-ancestor")
    namespace = attempt_root.parent
    parked = namespace.with_name(namespace.name + "-parked")
    namespace.rename(parked)
    namespace.symlink_to(parked, target_is_directory=True)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="RESERVATION_UNVERIFIED"):
        inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-symlink-ancestor",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )


def test_completion_refuses_artifact_mutated_after_inspection(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt, publish_personal_local_completion
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     observed, _, contracts, _, _) = _personal_local_attempt(monkeypatch, tmp_path)
    completion = contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-mutated",
        "consent_sha256": consent.sha256, "attempt_id": "attempt-success", "terminal_disposition": "SUCCEEDED",
        "source_identity": preview.source_identity, "source_revision_id": preview.source_revision_id,
        "source_sha256": preview.source_sha256, "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": 2, "temporal_binding_sha256": preview.temporal_binding_sha256,
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                 "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 1,
                                 "elapsed_wall_clock_ms": 1000},
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    paths.vectors.write_bytes(paths.vectors.read_bytes() + b"late-mutation")
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PERSONAL_LOCAL_OUTPUT_INVALID"):
        publish_personal_local_completion(
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-success",
            completion=completion, observed_output=observed, paths=paths,
            independently_pinned_identity=identity, prepared_windows=prepared_windows,
            finished_at="2026-12-12T12:02:00Z", expected_startup_sha256=startup.sha256,
            expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
            expected_attempt_sha256=reservation.sha256,
        )


def test_verified_output_cannot_publish_without_session_issued_query(monkeypatch, tmp_path):
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, PersonalLocalContractError, get_personal_local_attempt_state,
        publish_personal_local_completion,
    )
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     observed, _, contracts, _, _) = _personal_local_attempt(monkeypatch, tmp_path)
    attempt_id = "attempt-success"
    completion = contracts._pinned(contracts.PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-success",
        "consent_sha256": consent.sha256, "attempt_id": attempt_id, "terminal_disposition": "SUCCEEDED",
        "source_identity": preview.source_identity, "source_revision_id": preview.source_revision_id,
        "source_sha256": preview.source_sha256, "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": 2,
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                 "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 1,
                                 "elapsed_wall_clock_ms": 1000},
        "temporal_binding_sha256": observed.temporal_binding_sha256,
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    with pytest.raises(PersonalLocalContractError, match="QUERY_NOT_ACCEPTED"):
        publish_personal_local_completion(
            startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
            completion=completion, observed_output=observed, paths=paths,
            independently_pinned_identity=identity, prepared_windows=prepared_windows,
            finished_at="2026-12-12T12:02:00Z",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id=attempt_id, expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=reservation.sha256,
    ) == "RESERVED"


def test_personal_local_build_query_immutable_completion_and_terminal_readback(monkeypatch, tmp_path):
    import numpy as np
    from vip_fvs.eg2_runtime import ProcessorReceipt, VideoEmbeddingBatch, ordered_video_window_fingerprint
    from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, get_personal_local_attempt_state,
        open_personal_local_video_session, publish_personal_local_completion,
    )

    profile = SyntheticEG2Profile(
        profile_id="personal-local-synthetic-v1", model_identity="synthetic-model-v1",
        processor_identity="synthetic-processor-v1", encoder_contract_id="synthetic-encoder-v1",
        preprocessing_id="synthetic-preprocess-v1", dimension=2, normalization_tolerance=1e-6,
        sampling_policy_id="synthetic-sampling-v1", window_construction_id="synthetic-window-v1",
        stream_selection_policy_id="synthetic-stream-v1", source_time_policy_id="source-pts-v1",
    )

    def video_encoder(windows):
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
            "preflight", None, None,
        ) for window in windows)
        return VideoEmbeddingBatch(
            np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(windows), 1)), receipts,
        )

    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1)),
        video_encoder=video_encoder,
    )
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     observed, _, contracts, gate, accounting) = _personal_local_attempt(
        monkeypatch, tmp_path, "attempt-positive-publication", runtime=runtime, profile=profile,
    )
    session = open_personal_local_video_session(
        paths=paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
        startup=startup, preview=preview, consent=consent, attempt_id=reservation.attempt_id,
        runtime=runtime, accounting=accounting, construction_gate=gate,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
    )
    result, query_evidence = session.query()
    assert result.generation_id == identity.video_generation_id
    assert len(result.hits) == 1
    assert query_evidence.runtime_object_id == id(runtime)
    assert query_evidence.artifact_inventory_sha256 == observed.artifact_inventory_sha256
    assert query_evidence.attempt_id == reservation.attempt_id
    assert query_evidence.reservation_sha256 == reservation.sha256
    accounting_record = session.execution_accounting(persisted_window_count=observed.persisted_window_count)
    assert accounting_record["physical_constructor_entries"] == 1
    assert accounting_record["build_encoding_attempts"] == accounting_record["build_encoding_successes"] == 1
    assert accounting_record["query_encoding_attempts"] == accounting_record["query_encoding_successes"] == 1
    assert type(accounting_record).__name__ == "mappingproxy"

    completion = contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-positive",
        "consent_sha256": consent.sha256, "attempt_id": reservation.attempt_id,
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": 2, "temporal_binding_sha256": preview.temporal_binding_sha256,
        "execution_accounting": dict(accounting_record),
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    publish_personal_local_completion(
        startup=startup, preview=preview, consent=consent, attempt_id=reservation.attempt_id,
        completion=completion, observed_output=observed, paths=paths,
        independently_pinned_identity=identity, prepared_windows=prepared_windows,
        execution_session=session, query_evidence=query_evidence,
        finished_at="2026-12-12T12:02:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        expected_attempt_sha256=reservation.sha256,
    )
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id=reservation.attempt_id,
        expected_startup_sha256=startup.sha256, expected_attempt_sha256=reservation.sha256,
    ) == "SUCCEEDED"


def test_inspector_refuses_preexisting_admission_and_extra_files(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_ordinary_v2_build_output,
    )

    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    (paths.root / "unexpected.bin").write_bytes(b"unexpected")
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="INVENTORY_NOT_CLOSED"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )


def test_inspector_refuses_source_or_workload_substitution(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_ordinary_v2_build_output,
    )

    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="SOURCE_RIGHTS_EXPECTATION_MISMATCH"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=replace(scope, source_id="other-source"),
            independently_pinned_workload=identity, source_rights_proof=rights, now_utc=NOW,
        )
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="WORKLOAD_EXPECTATION_MISMATCH"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=replace(scope, revision_id="00000000-0000-4000-8000-000000000000"),
            independently_pinned_workload=identity, source_rights_proof=rights, now_utc=NOW,
        )


def test_operational_build_evidence_reconciles_execution_accounting_and_samples():
    from dataclasses import replace
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, _reconcile_build_execution_accounting,
    )

    scope = replace(_build_scope("a" * 64, "b" * 64),
                    window_fingerprints=("c" * 64,), prepared_frame_ids=("frame-0",))
    record = {
        "classification": "OPERATIONAL", "terminal_disposition": "SUCCEEDED",
        "encoded_input_count": 1, "constructor_count": 1,
        "resource_ceilings": {name: getattr(scope, name) for name in (
            "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
            "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
        )},
        "resource_observations": {"rss_bytes": 10, "mps_driver_bytes": 20, "temp_bytes": 30},
    }
    _reconcile_build_execution_accounting(record, scope)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID"):
        _reconcile_build_execution_accounting({**record, "encoded_input_count": 0}, scope)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID"):
        _reconcile_build_execution_accounting({
            **record, "resource_observations": {"rss_bytes": 10, "mps_driver_bytes": 20, "temp_bytes": 10**30}
        }, scope)


def test_observation_cannot_be_caller_constructed():
    from vip_fvs.ordinary_v2_output_evidence import ObservedOrdinaryV2BuildOutput

    with pytest.raises(TypeError, match="inspector-issued"):
        ObservedOrdinaryV2BuildOutput(
            "a" * 64, "rev", "attempt", "reservation", "b" * 64,
            {}, "c" * 64, "d" * 64, "e" * 64, "f" * 64, "COMPLETE", True,
        )


def _published_personal_local_reader_inputs(monkeypatch, tmp_path, attempt_id="attempt-persisted-read"):
    from vip_fvs.eg2_runtime import ProcessorReceipt, VideoEmbeddingBatch, ordered_video_window_fingerprint
    from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, open_personal_local_video_session, publish_personal_local_completion,
    )

    profile = SyntheticEG2Profile(
        profile_id="personal-local-synthetic-v1", model_identity="synthetic-model-v1",
        processor_identity="synthetic-processor-v1", encoder_contract_id="synthetic-encoder-v1",
        preprocessing_id="synthetic-preprocess-v1", dimension=2, normalization_tolerance=1e-6,
        sampling_policy_id="synthetic-sampling-v1", window_construction_id="synthetic-window-v1",
        stream_selection_policy_id="synthetic-stream-v1", source_time_policy_id="source-pts-v1",
    )

    def video_encoder(windows):
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
            "preflight", None, None,
        ) for window in windows)
        return VideoEmbeddingBatch(
            np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(windows), 1)), receipts,
        )

    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1)),
        video_encoder=video_encoder,
    )
    (paths, identity, prepared_windows, startup, preview, consent, reservation,
     observed, _, contracts, gate, accounting) = _personal_local_attempt(
        monkeypatch, tmp_path, attempt_id, runtime=runtime, profile=profile,
    )
    session = open_personal_local_video_session(
        paths=paths, independently_pinned_identity=identity, prepared_windows=prepared_windows,
        startup=startup, preview=preview, consent=consent, attempt_id=reservation.attempt_id,
        runtime=runtime, accounting=accounting, construction_gate=gate,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
    )
    _, query_evidence = session.query()
    accounting_record = session.execution_accounting(persisted_window_count=observed.persisted_window_count)
    completion = contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-" + attempt_id,
        "consent_sha256": consent.sha256, "attempt_id": reservation.attempt_id,
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": 2, "temporal_binding_sha256": preview.temporal_binding_sha256,
        "execution_accounting": dict(accounting_record),
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                  "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    publish_personal_local_completion(
        startup=startup, preview=preview, consent=consent, attempt_id=reservation.attempt_id,
        completion=completion, observed_output=observed, paths=paths,
        independently_pinned_identity=identity, prepared_windows=prepared_windows,
        execution_session=session, query_evidence=query_evidence,
        finished_at="2026-12-12T12:02:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        expected_attempt_sha256=reservation.sha256,
    )
    return paths, {
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "completion_raw": completion.to_canonical_bytes(),
        "expected_completion_sha256": completion.sha256,
        "expected_artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "startup_raw": startup.to_canonical_bytes(),
        "expected_startup_sha256": startup.sha256,
        "attempt_id": reservation.attempt_id,
        "expected_reservation_sha256": reservation.sha256,
    }


def _arm_database_fd_hook(monkeypatch, db_path, on_read):
    import os
    from vip_fvs import ordinary_v2_output_evidence as evidence

    opened_db_fds: list[int] = []
    closed_fds: set[int] = set()
    armed_fds: dict[int, os.stat_result] = {}
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_close = os.close

    def hooked_open(path):
        fd, info = real_open(path)
        if path == db_path:
            opened_db_fds.append(fd)
            armed_fds[fd] = info
        return fd, info

    def hooked_read(fd, length):
        data = real_read(fd, length)
        before = armed_fds.pop(fd, None)
        if before is not None:
            on_read(db_path, before)
        return data

    def hooked_close(fd):
        closed_fds.add(fd)
        armed_fds.pop(fd, None)
        real_close(fd)

    monkeypatch.setattr(evidence, "_open_regular_nofollow", hooked_open)
    monkeypatch.setattr(os, "read", hooked_read)
    monkeypatch.setattr(os, "close", hooked_close)
    return opened_db_fds, closed_fds


@pytest.mark.parametrize("mode", ["replace", "unlink", "symlink", "hardlink_post_open", "append", "overwrite_same_size"])
def test_inspect_sealed_ordinary_v2_build_output_rejects_database_fd_mutation(monkeypatch, tmp_path, mode):
    import os
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, inspect_sealed_ordinary_v2_build_output,
    )

    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    original_bytes = paths.database.read_bytes()
    staging_tmp = tmp_path / "db-swap.tmp"
    alias = tmp_path / "db-alias.sqlite"
    symlink_target = tmp_path / "db-sym-target.sqlite"

    def mutate(db_path, before):
        if mode == "replace":
            staging_tmp.write_bytes(original_bytes)
            os.utime(staging_tmp, ns=(before.st_atime_ns, before.st_mtime_ns))
            os.replace(staging_tmp, db_path)
        elif mode == "unlink":
            os.unlink(db_path)
        elif mode == "symlink":
            symlink_target.write_bytes(original_bytes)
            os.unlink(db_path)
            os.symlink(symlink_target, db_path)
        elif mode == "hardlink_post_open":
            os.link(db_path, alias)
        elif mode == "append":
            with open(db_path, "ab") as handle:
                handle.write(b"extra")
        elif mode == "overwrite_same_size":
            with open(db_path, "r+b") as handle:
                handle.write(b"X" * min(16, len(original_bytes)))
            os.utime(db_path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000))

    opened_db_fds, closed_fds = _arm_database_fd_hook(monkeypatch, paths.database, mutate)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


class _StatWithCtimeBump:
    def __init__(self, base, *, ctime_ns: int) -> None:
        for attr in (
            "st_mode", "st_ino", "st_dev", "st_nlink", "st_uid", "st_gid",
            "st_size", "st_atime", "st_mtime", "st_ctime",
            "st_atime_ns", "st_mtime_ns",
        ):
            setattr(self, attr, getattr(base, attr))
        self.st_ctime_ns = ctime_ns


def test_inspect_sealed_ordinary_v2_build_output_detects_database_ctime_only_change(monkeypatch, tmp_path):
    import os
    from vip_fvs import ordinary_v2_output_evidence as evidence

    paths, identity, rights, scope, _, _, _, _ = _sealed_fixture(monkeypatch, tmp_path)
    opened_db_fds: list[int] = []
    closed_fds: set[int] = set()
    read_seen: set[int] = set()
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_fstat = os.fstat
    real_close = os.close

    def track_open(path):
        fd, info = real_open(path)
        if path == paths.database:
            opened_db_fds.append(fd)
        return fd, info

    def track_read(fd, length):
        if fd in opened_db_fds:
            read_seen.add(fd)
        return real_read(fd, length)

    def bumped_ctime_fstat(fd):
        st = real_fstat(fd)
        if fd in read_seen:
            return _StatWithCtimeBump(st, ctime_ns=st.st_ctime_ns + 1)
        return st

    monkeypatch.setattr(evidence, "_open_regular_nofollow", track_open)
    monkeypatch.setattr(os, "read", track_read)
    monkeypatch.setattr(os, "fstat", bumped_ctime_fstat)
    monkeypatch.setattr(os, "close", lambda fd: (closed_fds.add(fd), real_close(fd))[1])

    with pytest.raises(evidence.OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        evidence.inspect_sealed_ordinary_v2_build_output(
            paths, expected_scope=scope, independently_pinned_workload=identity,
            source_rights_proof=rights, now_utc=NOW,
        )
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


@pytest.mark.parametrize("use_bounds", [False, True], ids=["unbounded", "bounded"])
@pytest.mark.parametrize("mode", ["replace", "unlink", "symlink", "hardlink_post_open"])
def test_persistent_snapshot_reader_rejects_database_fd_mutation(monkeypatch, tmp_path, use_bounds, mode):
    import os
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, read_persistent_personal_local_video_snapshot,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    paths, reader_args = _published_personal_local_reader_inputs(monkeypatch, tmp_path)
    original_bytes = paths.database.read_bytes()
    staging_tmp = tmp_path / "db-swap.tmp"
    alias = tmp_path / "db-alias.sqlite"
    symlink_target = tmp_path / "db-sym-target.sqlite"

    def mutate(db_path, before):
        if mode == "replace":
            staging_tmp.write_bytes(original_bytes)
            os.utime(staging_tmp, ns=(before.st_atime_ns, before.st_mtime_ns))
            os.replace(staging_tmp, db_path)
        elif mode == "unlink":
            os.unlink(db_path)
        elif mode == "symlink":
            symlink_target.write_bytes(original_bytes)
            os.unlink(db_path)
            os.symlink(symlink_target, db_path)
        elif mode == "hardlink_post_open":
            os.link(db_path, alias)

    opened_db_fds, closed_fds = _arm_database_fd_hook(monkeypatch, paths.database, mutate)
    bounds = PersonalLocalLibraryReadBounds(2_000_000, 4_000_000, 1, 1, 2_000_000) if use_bounds else None
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=bounds)
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


def test_persistent_snapshot_reader_unbounded_detects_database_ctime_only_change(monkeypatch, tmp_path):
    import os
    from vip_fvs import ordinary_v2_output_evidence as evidence

    paths, reader_args = _published_personal_local_reader_inputs(monkeypatch, tmp_path, "attempt-ctime-unbounded")
    opened_db_fds: list[int] = []
    closed_fds: set[int] = set()
    read_seen: set[int] = set()
    real_open = evidence._open_regular_nofollow
    real_read = os.read
    real_fstat = os.fstat
    real_close = os.close

    def track_open(path):
        fd, info = real_open(path)
        if path == paths.database:
            opened_db_fds.append(fd)
        return fd, info

    def track_read(fd, length):
        if fd in opened_db_fds:
            read_seen.add(fd)
        return real_read(fd, length)

    def bumped_ctime_fstat(fd):
        st = real_fstat(fd)
        if fd in read_seen:
            return _StatWithCtimeBump(st, ctime_ns=st.st_ctime_ns + 1)
        return st

    monkeypatch.setattr(evidence, "_open_regular_nofollow", track_open)
    monkeypatch.setattr(os, "read", track_read)
    monkeypatch.setattr(os, "fstat", bumped_ctime_fstat)
    monkeypatch.setattr(os, "close", lambda fd: (closed_fds.add(fd), real_close(fd))[1])

    with pytest.raises(evidence.OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_CHANGED_DURING_READ"):
        evidence.read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=None)
    assert opened_db_fds and set(opened_db_fds).issubset(closed_fds)


@pytest.mark.parametrize("use_bounds", [False, True], ids=["unbounded", "bounded"])
def test_persistent_snapshot_reader_rejects_preexisting_hardlink_on_database(monkeypatch, tmp_path, use_bounds):
    import os
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, read_persistent_personal_local_video_snapshot,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    paths, reader_args = _published_personal_local_reader_inputs(
        monkeypatch, tmp_path, f"attempt-hardlink-{use_bounds}",
    )
    os.link(paths.database, tmp_path / "preexisting-db-hardlink.sqlite")
    bounds = PersonalLocalLibraryReadBounds(2_000_000, 4_000_000, 1, 1, 2_000_000) if use_bounds else None
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="OUTPUT_FILE_NOT_REGULAR"):
        read_persistent_personal_local_video_snapshot(paths, **reader_args, aggregate_read_bounds=bounds)
