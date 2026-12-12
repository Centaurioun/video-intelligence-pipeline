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
        "model_identity": "eg2-local",
        "processor_identity": "processor-r1",
        "runtime_identity": "runtime-r1",
        "operations": ["build", "query"],
        "output_root": "/tmp/vip-personal-local",
        "query": "find the blue door",
        "top_k": 3,
        "constructor_budget": 1,
        "encoding_budget": 12,
        "max_wall_clock_seconds": 60,
        "resource_ceilings": {"max_rss_bytes": 1000},
        "retention_policy": {"retain_source": True, "retain_vectors": True},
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


def test_startup_consent_and_completion_are_separate_closed_schemas():
    startup_payload = {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": "b" * 64,
        "application_identity": "vip-desktop-local",
        "runtime_identity": "runtime-r1",
        "output_root": "/tmp/vip-personal-local",
        "attempt_namespace": "attempts-v1",
        "max_wall_clock_seconds": 60,
        "max_rss_bytes": 1000,
        "retention_policy": {"retain_vectors": True},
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
        "source_sha256": "a" * 64,
        "artifact_inventory_sha256": "f" * 64,
        "encoded_input_count": 2,
        "temporal_binding_sha256": "e" * 64,
        "resource_observations": {"rss_bytes": 900, "classification": "SAMPLED"},
    }
    completion = _pinned(PersonalLocalCompletionReceipt, completion_payload)
    assert completion.consent_sha256 == consent.sha256

    attempt_payload = {
        "schema_id": "vip.personal-local.attempt.v1",
        "attempt_id": "attempt-1",
        "preview_sha256": preview.sha256,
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
