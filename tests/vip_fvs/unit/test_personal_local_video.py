"""Closed, independently pinned Personal Local contract records."""
from __future__ import annotations

import hashlib
import json

import pytest

from vip_fvs.personal_local_video import (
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
        "encoded_input_count": 2,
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
    consent.require_preview(preview)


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
