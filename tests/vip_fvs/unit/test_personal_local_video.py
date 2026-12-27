"""Closed, independently pinned Personal Local contract records."""
from __future__ import annotations

import hashlib
import json

import pytest

from vip_fvs.personal_local_video import (
    PersonalLocalBatchGrant,
    PersonalLocalConsentRecord,
    PersonalLocalCompletionReceipt,
    PersonalLocalContractError,
    PersonalLocalAttemptRecord,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
)
from gate0.canonical_json import canonical_bytes


def _pinned(cls, payload):
    raw = canonical_bytes(payload)
    return cls.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


def _preview_payload():
    return {
        "schema_id": "vip.personal-local.preview.v1",
        "preview_id": "preview-1",
        "source_identity": "source-A",
        "source_revision_id": "source-rev-3",
        "source_sha256": "a" * 64,
        "workload_manifest_sha256": "b" * 64,
        "prepared_input_sha256": "c" * 64,
        "ordered_coverage_sha256": "d" * 64,
        "temporal_binding_sha256": "e" * 64,
        "application_identity": "vip-local",
        "model_identity": "eg2-local",
        "processor_identity": "processor-r1",
        "runtime_identity": "runtime-r1",
        "technical_commitments": {
            "model": {"identity": "eg2-local", "revision": "rev-1", "weights_sha256": "1" * 64,
                      "artifact_inventory_sha256": "2" * 64},
            "processor": {"identity": "processor-r1", "revision": "rev-2",
                           "artifact_inventory_sha256": "3" * 64},
            "runtime": {"identity": "runtime-r1", "version": "2.15", "runtime_lock_sha256": "8" * 64,
                         "implementation_sha256": "4" * 64,
                         "package_set_sha256": "5" * 64},
            "application": {"identity": "vip-local", "version": "1.0", "implementation_sha256": "6" * 64},
            "modality_profile": {"identity": "video-window-v1", "point_fingerprint": "7" * 64,
                                 "video_fingerprint": "9" * 64},
        },
        "operations": ["build", "query"],
        "model_root": "/tmp/vip-model",
        "output_root": "/tmp/vip-personal-local",
        "attempt_namespace": "attempts-v1",
        "query": "find the blue door",
        "top_k": 3,
        "constructor_budget": 1,
        "encoding_budget": 12,
        "max_wall_clock_seconds": 60,
        "resource_ceilings": {"max_rss_bytes": 1000, "max_mps_driver_bytes": 1000,
                               "max_temp_bytes": 1000, "max_encoded_inputs": 12,
                               "max_constructors": 1},
        "retention_policy": {"retain_source_media": True, "retain_prepared_inputs": False,
                             "retain_vectors": True, "retain_debug_artifacts": False,
                             "expires_after_days": 30},
    }


def test_batch_grant_derives_only_its_pinned_member_attempt_consent():
    preview = _pinned(PersonalLocalWorkloadPreview, _preview_payload())
    grant_payload = {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID,
        "grant_id": "one-folder-consent",
        "proposal_sha256": "f" * 64,
        "profile_sha256": "9" * 64,
        "limits_sha256": "8" * 64,
        "accepted_at": "2026-12-17T12:00:00Z",
        "active_session_id": "session-a",
        "accepted": True,
        "members": [{
            "source_identity": preview.source_identity,
            "source_revision_id": preview.source_revision_id,
            "source_sha256": preview.source_sha256,
            "preview_sha256": preview.sha256,
            "attempt_ids": ["attempt-A", "attempt-A-restart"],
        }, {
            "source_identity": "source-B",
            "source_revision_id": "source-rev-B",
            "source_sha256": "1" * 64,
            "preview_sha256": "2" * 64,
            "attempt_ids": ["attempt-B", "attempt-B-restart"],
        }],
    }
    grant = _pinned(PersonalLocalBatchGrant, grant_payload)
    consent = grant.derive_member_consent(
        preview=preview, attempt_id="attempt-A", authorized_at="2026-12-17T12:01:00Z",
    )
    assert consent.schema_id == PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID
    assert consent.preview_sha256 == preview.sha256
    assert consent.attempt_id == "attempt-A"
    assert consent.authorization_reference == f"personal-local-batch-sha256:{grant.sha256}"
    with pytest.raises(PersonalLocalContractError, match="BATCH_MEMBER_NOT_AUTHORIZED"):
        grant.derive_member_consent(
            preview=preview, attempt_id="attempt-B", authorized_at="2026-12-17T12:01:00Z",
        )
    changed = dict(_preview_payload(), source_revision_id="changed-revision")
    changed_preview = _pinned(PersonalLocalWorkloadPreview, changed)
    with pytest.raises(PersonalLocalContractError, match="BATCH_MEMBER_NOT_AUTHORIZED"):
        grant.derive_member_consent(
            preview=changed_preview, attempt_id="attempt-A", authorized_at="2026-12-17T12:01:00Z",
        )


def test_preview_is_closed_canonical_and_independently_pinned():
    payload = _preview_payload()
    preview = _pinned(PersonalLocalWorkloadPreview, payload)
    assert preview.to_canonical_bytes() == canonical_bytes(payload)
    assert preview.sha256 == hashlib.sha256(canonical_bytes(payload)).hexdigest()

    extra = {**payload, "strict_capability": {"fabricated": True}}
    raw = canonical_bytes(extra)
    with pytest.raises(PersonalLocalContractError, match="FIELD_SET"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest()
        )


def test_preview_rejects_type_confusion_noncanonical_bytes_and_wrong_external_pin():
    payload = {**_preview_payload(), "top_k": True}
    raw = canonical_bytes(payload)
    with pytest.raises(PersonalLocalContractError, match="TYPE"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest()
        )
    valid = canonical_bytes(_preview_payload())
    with pytest.raises(PersonalLocalContractError, match="DIGEST"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(valid, expected_sha256="0" * 64)
    with pytest.raises(PersonalLocalContractError, match="CANONICAL"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            json.dumps(_preview_payload(), indent=2).encode(),
            expected_sha256=hashlib.sha256(json.dumps(_preview_payload(), indent=2).encode()).hexdigest(),
        )
    duplicate = b'{"schema_id":"x","schema_id":"y"}'
    with pytest.raises(PersonalLocalContractError, match="DUPLICATE_KEY"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            duplicate, expected_sha256=hashlib.sha256(duplicate).hexdigest()
        )
    nonfinite = b'{"value":NaN}'
    with pytest.raises(PersonalLocalContractError, match="CANONICAL_VALUE"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            nonfinite, expected_sha256=hashlib.sha256(nonfinite).hexdigest()
        )


def test_preview_constructor_ceiling_cannot_exceed_one():
    payload = _preview_payload()
    payload["constructor_budget"] = 2
    payload["resource_ceilings"]["max_constructors"] = 2
    raw = canonical_bytes(payload)
    with pytest.raises(PersonalLocalContractError, match="CONSTRUCTOR_BUDGET_MISMATCH"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )

def test_startup_consent_and_completion_are_separate_closed_schemas():
    startup_payload = {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": "b" * 64,
        "application_identity": "vip-local",
        "runtime_identity": "runtime-r1",
        "technical_commitments": _preview_payload()["technical_commitments"],
        "model_root": "/tmp/vip-model",
        "output_root": "/tmp/vip-personal-local",
        "attempt_namespace": "attempts-v1",
        "max_wall_clock_seconds": 60,
        "resource_ceilings": _preview_payload()["resource_ceilings"],
        "retention_policy": _preview_payload()["retention_policy"],
    }
    startup = _pinned(PersonalLocalStartupConfig, startup_payload)
    assert startup.workload_manifest_sha256 == "b" * 64

    preview = _pinned(PersonalLocalWorkloadPreview, _preview_payload())
    consent_payload = {
        "schema_id": "vip.personal-local.consent.v1",
        "consent_id": "consent-1",
        "preview_sha256": preview.sha256,
        "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-1",
        "accepted": True,
    }
    consent = _pinned(PersonalLocalConsentRecord, consent_payload)
    assert consent.preview_sha256 == preview.sha256

    completion_payload = {
        "schema_id": "vip.personal-local.completion.v1",
        "completion_id": "completion-1",
        "consent_sha256": consent.sha256,
        "attempt_id": "attempt-1",
        "terminal_disposition": "SUCCEEDED",
        "source_identity": "source-A",
        "source_revision_id": "source-rev-3",
        "source_sha256": "a" * 64,
        "workload_manifest_sha256": "b" * 64,
        "artifact_inventory_sha256": "f" * 64,
        "encoded_input_count": 3,
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 2,
                                 "build_encoding_successes": 2, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 2,
                                 "elapsed_wall_clock_ms": 1000},
        "temporal_binding_sha256": "e" * 64,
        "technical_commitments": _preview_payload()["technical_commitments"],
        "resource_observations": {"rss_bytes": 900, "mps_driver_bytes": None,
                                   "temp_bytes": 10, "classification": "SAMPLED"},
    }
    completion = _pinned(PersonalLocalCompletionReceipt, completion_payload)
    assert completion.consent_sha256 == consent.sha256

    attempt_payload = {
        "schema_id": "vip.personal-local.attempt.v1",
        "attempt_id": "attempt-1",
        "preview_sha256": preview.sha256,
        "consent_sha256": consent.sha256,
        "output_namespace": "personal-local/session-1",
        "state": "RESERVED",
        "created_at": "2026-12-12T12:00:01Z",
    }
    attempt = _pinned(PersonalLocalAttemptRecord, attempt_payload)
    assert attempt.state == "RESERVED"

    for cls, payload in (
        (PersonalLocalStartupConfig, startup_payload),
        (PersonalLocalConsentRecord, consent_payload),
        (PersonalLocalAttemptRecord, attempt_payload),
        (PersonalLocalCompletionReceipt, completion_payload),
    ):
        changed = {**payload, "strict_grant": "must-not-be-accepted"}
        raw = canonical_bytes(changed)
        with pytest.raises(PersonalLocalContractError, match="FIELD_SET"):
            cls.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


def test_consent_is_bound_to_complete_preview_commitment():
    preview = _pinned(PersonalLocalWorkloadPreview, _preview_payload())
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1",
        "consent_id": "consent-1",
        "preview_sha256": preview.sha256,
        "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-1",
        "accepted": True,
    })
    changed_payload = {**_preview_payload(), "query": "different query"}
    changed_preview = _pinned(PersonalLocalWorkloadPreview, changed_payload)
    with pytest.raises(PersonalLocalContractError, match="CONSENT_STALE"):
        consent.require_preview(changed_preview)


def test_personal_local_session_reuses_one_runtime_and_reconciles_query_accounting(tmp_path):
    from types import MappingProxyType
    import numpy as np
    from test_video_retrieval import _profile, _snapshot
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from vip_fvs.local_semantic import resolve_synthetic_eg2_runtime
    from vip_fvs.personal_local_video import (
        PersonalLocalExecutionAccounting, PersonalLocalSession, open_personal_local_construction_gate,
    )

    profile = _profile()
    calls = []

    def text_encoder(texts):
        calls.append(("query", tuple(texts)))
        return np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))

    def video_encoder(windows):
        calls.append(("build", len(windows)))
        receipts = tuple(ProcessorReceipt(
            __import__("vip_fvs.eg2_runtime", fromlist=["ordered_video_window_fingerprint"]).ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
            "preflight", None, None,
        ) for window in windows)
        return VideoEmbeddingBatch(np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(windows), 1)), receipts)

    runtime = resolve_synthetic_eg2_runtime(profile=profile, text_encoder=text_encoder,
                                             video_encoder=video_encoder)
    preview_payload = _preview_payload()
    preview_payload["technical_commitments"]["modality_profile"]["video_fingerprint"] = profile.profile_fingerprint
    preview_payload["output_root"] = str(tmp_path / "personal-local")
    preview = _pinned(PersonalLocalWorkloadPreview, preview_payload)
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity, "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments, "model_root": preview.model_root,
        "output_root": preview.output_root, "attempt_namespace": preview.attempt_namespace,
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings, "retention_policy": preview.retention_policy,
    })
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "session-consent",
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-1", "accepted": True,
    })
    accounting = PersonalLocalExecutionAccounting()
    gate, reservation = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id="session-run",
        created_at="2026-12-12T12:01:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        accounting=accounting,
    )
    gate.claim_constructor()
    freshness_checks = []
    snapshot = _snapshot(profile)
    session = PersonalLocalSession(
        startup=startup, preview=preview, consent=consent, runtime=runtime, accounting=accounting,
        construction_gate=gate,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        snapshot=snapshot, output_revalidator=lambda: freshness_checks.append("checked"),
    )
    window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                (OrderedVideoFrame("f0", 0, "b" * 64, None),))
    session.encode_build_window(window)
    result, evidence = session.query()
    assert len(result.hits) == 3
    assert calls == [("build", 1), ("query", (preview.query,))]
    assert freshness_checks == ["checked", "checked"]
    assert evidence.runtime_object_id == id(runtime)
    assert evidence.attempt_id == reservation.attempt_id
    assert evidence.reservation_sha256 == reservation.sha256
    assert evidence.generation_id == snapshot.generation_id
    assert evidence.revision_id == snapshot.revision_id
    assert evidence.artifact_inventory_sha256 == ""
    accounting_record = session.execution_accounting(persisted_window_count=1)
    assert accounting_record["physical_constructor_entries"] == 1
    assert accounting_record["build_encoding_attempts"] == accounting_record["build_encoding_successes"] == 1
    assert accounting_record["query_encoding_attempts"] == accounting_record["query_encoding_successes"] == 1
    immutable_accounting = MappingProxyType(accounting_record)
    with pytest.raises(PersonalLocalContractError, match="QUERY_EVIDENCE_INVALID"):
        session.require_publication_evidence(query_evidence=evidence, execution_accounting=immutable_accounting)
    assert session.execution_accounting(persisted_window_count=1) is accounting_record
    with pytest.raises(PersonalLocalContractError, match="QUERY_ALREADY_EXECUTED"):
        session.query(_snapshot(profile))
    consent.require_preview(preview)


def test_session_enforces_combined_encoding_budget_before_query_encoder(tmp_path):
    from types import MappingProxyType
    import numpy as np
    from test_video_retrieval import _profile, _snapshot
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from vip_fvs.local_semantic import resolve_synthetic_eg2_runtime
    from vip_fvs.personal_local_video import (
        PersonalLocalExecutionAccounting, PersonalLocalSession, open_personal_local_construction_gate,
    )

    profile = _profile()
    encoder_calls = []
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: (encoder_calls.append(("query", len(texts)))
                                    or np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))),
        video_encoder=lambda windows: VideoEmbeddingBatch(
            (encoder_calls.append(("build", len(windows)))
             or np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(windows), 1))),
            tuple(ProcessorReceipt(
                __import__("vip_fvs.eg2_runtime", fromlist=["ordered_video_window_fingerprint"])
                    .ordered_video_window_fingerprint(window),
                tuple(frame.frame_id for frame in window.frames),
                tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
                "preflight", None, None,
            ) for window in windows),
        ),
    )
    preview_payload = _preview_payload()
    preview_payload["encoding_budget"] = preview_payload["resource_ceilings"]["max_encoded_inputs"] = 1
    preview_payload["technical_commitments"]["modality_profile"]["video_fingerprint"] = profile.profile_fingerprint
    preview_payload["output_root"] = str(tmp_path / "personal-local")
    preview = _pinned(PersonalLocalWorkloadPreview, preview_payload)
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1", "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity, "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments, "model_root": preview.model_root,
        "output_root": preview.output_root, "attempt_namespace": preview.attempt_namespace,
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings, "retention_policy": preview.retention_policy,
    })
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "consent-budget",
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-budget", "accepted": True,
    })
    accounting = PersonalLocalExecutionAccounting()
    gate, _ = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id="budget-run",
        created_at="2026-12-12T12:01:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        accounting=accounting,
    )
    gate.claim_constructor()
    window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                (OrderedVideoFrame("f0", 0, "b" * 64, None),))
    session = PersonalLocalSession(
        startup=startup, preview=preview, consent=consent, runtime=runtime, accounting=accounting,
        construction_gate=gate, expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256,
    )
    session.encode_build_window(window)
    with pytest.raises(PersonalLocalContractError, match="ENCODING_BUDGET_EXCEEDED"):
        session.query(_snapshot(profile))
    assert encoder_calls == [("build", 1)]


def test_personal_local_deadline_starts_before_session_open(tmp_path, monkeypatch):
    import numpy as np
    import vip_fvs.personal_local_video as personal_local_video
    from test_video_retrieval import _profile, _snapshot
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from vip_fvs.local_semantic import resolve_synthetic_eg2_runtime
    from vip_fvs.personal_local_video import (
        PersonalLocalExecutionAccounting, PersonalLocalSession, open_personal_local_construction_gate,
    )

    clock = {"now": 100.0}
    monkeypatch.setattr(personal_local_video.time, "monotonic", lambda: clock["now"])
    profile = _profile()
    calls = []

    def video_encoder(windows):
        calls.append("build")
        return VideoEmbeddingBatch(np.asarray([[1.0, 0.0]], dtype=np.float32), tuple(ProcessorReceipt(
            __import__("vip_fvs.eg2_runtime", fromlist=["ordered_video_window_fingerprint"])
                .ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
            "preflight", None, None,
        ) for window in windows))

    def text_encoder(texts):
        calls.append("query")
        return np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))

    runtime = resolve_synthetic_eg2_runtime(profile=profile, text_encoder=text_encoder,
                                             video_encoder=video_encoder)
    payload = _preview_payload()
    payload["technical_commitments"]["modality_profile"]["video_fingerprint"] = profile.profile_fingerprint
    payload["output_root"] = str(tmp_path / "deadline-index")
    preview = _pinned(PersonalLocalWorkloadPreview, payload)
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1", "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity, "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments, "model_root": preview.model_root,
        "output_root": preview.output_root, "attempt_namespace": preview.attempt_namespace,
        "max_wall_clock_seconds": 1, "resource_ceilings": preview.resource_ceilings,
        "retention_policy": preview.retention_policy,
    })
    payload["max_wall_clock_seconds"] = 1
    preview = _pinned(PersonalLocalWorkloadPreview, payload)
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "deadline-consent",
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "deadline-session", "accepted": True,
    })
    startup_payload = __import__("json").loads(startup.to_canonical_bytes())
    startup_payload["max_wall_clock_seconds"] = 1
    startup = _pinned(PersonalLocalStartupConfig, startup_payload)
    accounting = PersonalLocalExecutionAccounting()
    gate, _ = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id="deadline-run",
        created_at="2026-12-12T12:01:00Z", expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
        accounting=accounting,
    )
    gate.claim_constructor()
    clock["now"] = 100.5
    session = PersonalLocalSession(
        startup=startup, preview=preview, consent=consent, runtime=runtime, accounting=accounting,
        construction_gate=gate, expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, snapshot=_snapshot(profile),
    )
    window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                (OrderedVideoFrame("f0", 0, "b" * 64, None),))
    session.encode_build_window(window)
    clock["now"] = 101.1
    with pytest.raises(PersonalLocalContractError, match="WORKFLOW_DEADLINE_EXCEEDED"):
        session.query()
    assert calls == ["build"]


def test_encoding_budget_reservation_is_atomic_across_concurrent_operations():
    from concurrent.futures import ThreadPoolExecutor
    from vip_fvs.personal_local_video import PersonalLocalExecutionAccounting

    accounting = PersonalLocalExecutionAccounting()

    def reserve(index):
        try:
            if index % 2:
                accounting.reserve_query_encoding(budget=1)
            else:
                accounting.reserve_build_encoding(budget=1)
            return True
        except PersonalLocalContractError as exc:
            assert "ENCODING_BUDGET_EXCEEDED" in str(exc)
            return False

    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(pool.map(reserve, range(40)))
    assert sum(outcomes) == 1
    snapshot = accounting.completion_snapshot(persisted_window_count=0)
    assert snapshot["build_encoding_attempts"] + snapshot["query_encoding_attempts"] == 1


def test_accepted_records_are_immutable_and_cancelled_consent_is_not_a_record():
    preview = _pinned(PersonalLocalWorkloadPreview, _preview_payload())
    with pytest.raises(AttributeError, match="immutable"):
        preview._raw = b"{}"

    cancelled = {
        "schema_id": "vip.personal-local.consent.v1",
        "consent_id": "consent-cancelled",
        "preview_sha256": preview.sha256,
        "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "session-1",
        "accepted": False,
    }
    raw = canonical_bytes(cancelled)
    with pytest.raises(PersonalLocalContractError, match="NOT_ACCEPTED"):
        PersonalLocalConsentRecord.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest()
        )


def test_records_cannot_be_constructed_deleted_or_subclassed_without_validation():
    with pytest.raises(TypeError, match="from_canonical_bytes"):
        PersonalLocalWorkloadPreview(canonical_bytes(_preview_payload()))
    preview = _pinned(PersonalLocalWorkloadPreview, _preview_payload())
    with pytest.raises(AttributeError, match="immutable"):
        del preview._raw
    with pytest.raises(TypeError, match="sealed"):
        class ForgedPreview(PersonalLocalWorkloadPreview):
            pass


def test_missing_or_unknown_nested_contract_fields_are_rejected():
    payload = _preview_payload()
    del payload["technical_commitments"]["model"]["weights_sha256"]
    raw = canonical_bytes(payload)
    with pytest.raises(PersonalLocalContractError, match="TECHNICAL"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())

    payload = _preview_payload()
    payload["resource_ceilings"]["unbounded"] = True
    raw = canonical_bytes(payload)
    with pytest.raises(PersonalLocalContractError, match="RESOURCE"):
        PersonalLocalWorkloadPreview.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


def test_startup_must_reconcile_to_preview_acceptance_commitments():
    from vip_fvs.personal_local_video import require_personal_local_startup_matches_preview

    preview_payload = _preview_payload()
    startup_payload = {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": preview_payload["workload_manifest_sha256"],
        "application_identity": "vip-local",
        "runtime_identity": "runtime-r1",
        "technical_commitments": preview_payload["technical_commitments"],
        "model_root": preview_payload["model_root"],
        "output_root": preview_payload["output_root"],
        "attempt_namespace": "attempts-v1",
        "max_wall_clock_seconds": preview_payload["max_wall_clock_seconds"],
        "resource_ceilings": preview_payload["resource_ceilings"],
        "retention_policy": preview_payload["retention_policy"],
    }
    preview = _pinned(PersonalLocalWorkloadPreview, preview_payload)
    startup = _pinned(PersonalLocalStartupConfig, startup_payload)
    require_personal_local_startup_matches_preview(startup, preview)

    changed = {**startup_payload, "output_root": "/tmp/other-index"}
    changed_startup = _pinned(PersonalLocalStartupConfig, changed)
    with pytest.raises(PersonalLocalContractError, match="STARTUP_PREVIEW_MISMATCH"):
        require_personal_local_startup_matches_preview(changed_startup, preview)

    namespace_changed = {**startup_payload, "attempt_namespace": "different-attempts"}
    namespace_startup = _pinned(PersonalLocalStartupConfig, namespace_changed)
    with pytest.raises(PersonalLocalContractError, match="STARTUP_PREVIEW_MISMATCH"):
        require_personal_local_startup_matches_preview(namespace_startup, preview)


def test_open_personal_local_directory_handles_sandbox_eperm_and_refuses_symlinks(
    tmp_path, monkeypatch
):
    import errno
    import os
    import sys
    from vip_fvs import personal_local_video as plv

    if sys.platform != "darwin":
        pytest.skip("Darwin-specific App Sandbox ancestor EPERM fallback")

    real_parent = tmp_path / "plv_parent"
    real_dir = real_parent / "existing"
    real_dir.mkdir(parents=True)
    real_open = os.open

    def sandbox_eperm_open(path, flags, *args, **kwargs):
        if os.fspath(path) == os.sep and kwargs.get("dir_fd") is None:
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(plv.os, "open", sandbox_eperm_open)
    fd = plv._open_personal_local_directory(real_dir, create=False)
    os.close(fd)

    created_dir = real_parent / "new_ns" / "attempt_1"
    fd_created = plv._open_personal_local_directory(created_dir, create=True)
    os.close(fd_created)
    assert created_dir.is_dir()

    alias_dir = tmp_path / "alias_dir"
    alias_dir.symlink_to(real_dir, target_is_directory=True)
    with pytest.raises(PersonalLocalContractError, match="PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID"):
        plv._open_personal_local_directory(alias_dir, create=False)

    alias_parent = tmp_path / "alias_parent"
    alias_parent.symlink_to(real_parent, target_is_directory=True)
    with pytest.raises(PersonalLocalContractError, match="PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID"):
        plv._open_personal_local_directory(alias_parent / "existing", create=False)
