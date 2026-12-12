"""Durable one-shot reservation behavior for Personal Local attempts."""
from __future__ import annotations

import hashlib

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.personal_local_video import (
    PersonalLocalConsentRecord,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
    claim_personal_local_attempt_constructor,
    finish_personal_local_attempt,
    get_personal_local_attempt_state,
    reserve_personal_local_attempt,
)


def _pinned(cls, payload):
    raw = canonical_bytes(payload)
    return cls.from_canonical_bytes(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


def _records(root):
    tech = {
        "model": {"identity": "m", "revision": "r", "weights_sha256": "1" * 64,
                  "artifact_inventory_sha256": "2" * 64},
        "processor": {"identity": "p", "revision": "r", "artifact_inventory_sha256": "3" * 64},
        "runtime": {"identity": "rt", "version": "1", "runtime_lock_sha256": "8" * 64,
                    "implementation_sha256": "4" * 64,
                    "package_set_sha256": "5" * 64},
        "application": {"identity": "app", "version": "1", "implementation_sha256": "6" * 64},
        "modality_profile": {"identity": "video-window", "point_fingerprint": "7" * 64,
                              "video_fingerprint": "9" * 64},
    }
    ceilings = {"max_rss_bytes": 4096, "max_mps_driver_bytes": 4096, "max_temp_bytes": 4096,
                "max_encoded_inputs": 2, "max_constructors": 1}
    retention = {"retain_source_media": True, "retain_prepared_inputs": False,
                 "retain_vectors": True, "retain_debug_artifacts": False, "expires_after_days": 30}
    preview = _pinned(PersonalLocalWorkloadPreview, {
        "schema_id": "vip.personal-local.preview.v1", "preview_id": "p1", "source_identity": "s1",
        "source_revision_id": "sr1", "source_sha256": "a" * 64,
        "workload_manifest_sha256": "b" * 64, "prepared_input_sha256": "c" * 64,
        "ordered_coverage_sha256": "d" * 64, "temporal_binding_sha256": "e" * 64,
        "application_identity": "app", "model_identity": "m", "processor_identity": "p",
        "runtime_identity": "rt", "technical_commitments": tech,
        "operations": ["build", "query"], "model_root": str(root / "model"),
        "output_root": str(root), "query": "q", "top_k": 1,
        "attempt_namespace": "attempts-v1",
        "constructor_budget": 1, "encoding_budget": 2, "max_wall_clock_seconds": 30,
        "resource_ceilings": ceilings, "retention_policy": retention,
    })
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1", "workload_manifest_sha256": "b" * 64,
        "application_identity": "app", "runtime_identity": "rt", "technical_commitments": tech,
        "model_root": str(root / "model"), "output_root": str(root),
        "attempt_namespace": "attempts-v1", "max_wall_clock_seconds": 30,
        "resource_ceilings": ceilings, "retention_policy": retention,
    })
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "c1",
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "s1", "accepted": True,
    })
    return preview, startup, consent


def _reserve(startup, preview, consent, attempt_id, created_at):
    return reserve_personal_local_attempt(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        created_at=created_at, expected_startup_sha256=startup.sha256,
        expected_preview_sha256=preview.sha256, expected_consent_sha256=consent.sha256,
    )


def test_attempt_reservation_is_durable_exclusive_and_prevents_replay(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-001", "2026-12-12T12:01:00Z")
    assert reservation.state == "RESERVED"
    assert get_personal_local_attempt_state(startup=startup, attempt_id="attempt-001",
                                           expected_startup_sha256=startup.sha256,
                                           expected_attempt_sha256=reservation.sha256) == "RESERVED"
    with pytest.raises(PersonalLocalContractError, match="CONSENT_ALREADY_CONSUMED"):
        _reserve(startup, preview, consent, "attempt-001", "2026-12-12T12:02:00Z")
    with pytest.raises(PersonalLocalContractError, match="CONSENT_ALREADY_CONSUMED"):
        _reserve(startup, preview, consent, "attempt-001-replay", "2026-12-12T12:02:00Z")

    # Reparse the durable canonical records as a fresh-process restart would.
    restarted = (
        PersonalLocalWorkloadPreview.from_canonical_bytes(
            preview.to_canonical_bytes(), expected_sha256=preview.sha256,
        ),
        PersonalLocalStartupConfig.from_canonical_bytes(
            startup.to_canonical_bytes(), expected_sha256=startup.sha256,
        ),
        PersonalLocalConsentRecord.from_canonical_bytes(
            consent.to_canonical_bytes(), expected_sha256=consent.sha256,
        ),
    )
    with pytest.raises(PersonalLocalContractError, match="CONSENT_ALREADY_CONSUMED"):
        _reserve(restarted[1], restarted[0], restarted[2], "attempt-after-restart", "2026-12-12T12:03:00Z")


def test_concurrent_distinct_attempt_ids_cannot_reuse_one_consent(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    preview, startup, consent = _records(tmp_path / "output")

    def reserve(attempt_id):
        try:
            return _reserve(startup, preview, consent, attempt_id, "2026-12-12T12:01:00Z")
        except PersonalLocalContractError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(reserve, ("attempt-race-a", "attempt-race-b"))
    successes = [item for item in (first, second) if not isinstance(item, Exception)]
    failures = [item for item in (first, second) if isinstance(item, PersonalLocalContractError)]
    assert len(successes) == 1
    assert len(failures) == 1 and "CONSENT_ALREADY_CONSUMED" in str(failures[0])


def test_failure_is_terminal_and_does_not_refund_or_reuse_attempt(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-002", "2026-12-12T12:01:00Z")
    finish_personal_local_attempt(startup=startup, attempt_id="attempt-002", disposition="FAILED",
                                  finished_at="2026-12-12T12:02:00Z",
                                  expected_startup_sha256=startup.sha256,
                                  expected_attempt_sha256=reservation.sha256)
    assert get_personal_local_attempt_state(startup=startup, attempt_id="attempt-002",
                                           expected_startup_sha256=startup.sha256,
                                           expected_attempt_sha256=reservation.sha256) == "FAILED"
    with pytest.raises(PersonalLocalContractError, match="CONSENT_ALREADY_CONSUMED"):
        _reserve(startup, preview, consent, "attempt-002", "2026-12-12T12:03:00Z")
    with pytest.raises(PersonalLocalContractError, match="ATTEMPT_TERMINAL"):
        finish_personal_local_attempt(startup=startup, attempt_id="attempt-002", disposition="INTERRUPTED",
                                      finished_at="2026-12-12T12:03:00Z",
                                      expected_startup_sha256=startup.sha256,
                                      expected_attempt_sha256=reservation.sha256)


def test_unfinished_reservation_is_interrupted_and_never_queryable(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-003", "2026-12-12T12:01:00Z")
    finish_personal_local_attempt(startup=startup, attempt_id="attempt-003", disposition="INTERRUPTED",
                                  finished_at="2026-12-12T12:02:00Z",
                                  expected_startup_sha256=startup.sha256,
                                  expected_attempt_sha256=reservation.sha256)
    assert get_personal_local_attempt_state(startup=startup, attempt_id="attempt-003",
                                           expected_startup_sha256=startup.sha256,
                                           expected_attempt_sha256=reservation.sha256) == "INTERRUPTED"


def test_success_publication_requires_inspector_issued_output(tmp_path):
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, publish_personal_local_completion,
    )

    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-004", "2026-12-12T12:01:00Z")
    receipt = _pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-4",
        "consent_sha256": consent.sha256, "attempt_id": "attempt-004",
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": "f" * 64, "encoded_input_count": 1,
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 0,
                                 "build_encoding_successes": 0, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 0,
                                 "elapsed_wall_clock_ms": 1},
        "temporal_binding_sha256": preview.temporal_binding_sha256,
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    with pytest.raises(PersonalLocalContractError, match="OUTPUT_NOT_INDEPENDENTLY_VERIFIED"):
        publish_personal_local_completion(
            startup=startup, preview=preview, consent=consent, attempt_id="attempt-004",
            completion=receipt, observed_output=object(), finished_at="2026-12-12T12:02:00Z",
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256, expected_attempt_sha256=reservation.sha256,
        )
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id="attempt-004", expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=reservation.sha256,
    ) == "RESERVED"


def test_attempt_paths_and_acceptance_commitments_are_checked_before_reservation(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    with pytest.raises(PersonalLocalContractError, match="ATTEMPT_ID_INVALID"):
        _reserve(startup, preview, consent, "../escape", "2026-12-12T12:01:00Z")
    changed = {**startup.to_mapping(), "output_root": str(tmp_path / "other")}
    changed_raw = canonical_bytes(changed)
    changed_startup = PersonalLocalStartupConfig.from_canonical_bytes(
        changed_raw, expected_sha256=hashlib.sha256(changed_raw).hexdigest()
    )
    with pytest.raises(PersonalLocalContractError, match="STARTUP_PREVIEW_MISMATCH"):
        _reserve(changed_startup, preview, consent, "attempt-004", "2026-12-12T12:01:00Z")
    assert not (tmp_path / "other").exists()
    namespace_changed = {**startup.to_mapping(), "attempt_namespace": "attacker-namespace"}
    namespace_raw = canonical_bytes(namespace_changed)
    namespace_startup = PersonalLocalStartupConfig.from_canonical_bytes(
        namespace_raw, expected_sha256=hashlib.sha256(namespace_raw).hexdigest(),
    )
    with pytest.raises(PersonalLocalContractError, match="STARTUP_PREVIEW_MISMATCH"):
        _reserve(namespace_startup, preview, consent, "attempt-005", "2026-12-12T12:01:00Z")
    assert not (tmp_path / "output" / "attacker-namespace").exists()


def test_attempt_journal_rejects_symlinked_output_ancestor(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(target, target_is_directory=True)
    preview, startup, consent = _records(linked / "output")
    with pytest.raises(PersonalLocalContractError, match="ATTEMPT_DIRECTORY_INVALID"):
        _reserve(startup, preview, consent, "attempt-symlink", "2026-12-12T12:01:00Z")
    assert list(target.iterdir()) == []


def test_attempt_journal_rejects_symlinked_terminal_file(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-terminal-link", "2026-12-12T12:01:00Z")
    directory = tmp_path / "output" / "attempts-v1" / "attempt-terminal-link"
    external = tmp_path / "external-terminal.json"
    external.write_text("{}")
    (directory / "terminal.json").symlink_to(external)
    with pytest.raises(PersonalLocalContractError, match="ATTEMPT_FILE_INVALID"):
        get_personal_local_attempt_state(
            startup=startup, attempt_id="attempt-terminal-link",
            expected_startup_sha256=startup.sha256,
            expected_attempt_sha256=reservation.sha256,
        )


def test_attempt_journal_rejects_substituted_reservation_and_incomplete_directory(tmp_path):
    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-substitution", "2026-12-12T12:01:00Z")
    reservation_path = tmp_path / "output" / "attempts-v1" / "attempt-substitution" / "reservation.json"
    reservation_path.write_text("{}")
    with pytest.raises(PersonalLocalContractError):
        get_personal_local_attempt_state(
            startup=startup, attempt_id="attempt-substitution",
            expected_startup_sha256=startup.sha256,
            expected_attempt_sha256=reservation.sha256,
        )


def test_constructor_claim_and_terminal_transition_are_serialized(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    preview, startup, consent = _records(tmp_path / "output")
    reservation = _reserve(startup, preview, consent, "attempt-state-race", "2026-12-12T12:01:00Z")
    barrier = Barrier(2)

    def claim():
        barrier.wait()
        try:
            claim_personal_local_attempt_constructor(
                startup=startup, attempt_id="attempt-state-race",
                expected_startup_sha256=startup.sha256,
                expected_attempt_sha256=reservation.sha256,
            )
            return True
        except PersonalLocalContractError:
            return False

    def interrupt():
        barrier.wait()
        finish_personal_local_attempt(
            startup=startup, attempt_id="attempt-state-race", disposition="INTERRUPTED",
            finished_at="2026-12-12T12:02:00Z",
            expected_startup_sha256=startup.sha256,
            expected_attempt_sha256=reservation.sha256,
        )
        return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        claim_result, terminal_result = tuple(pool.map(lambda fn: fn(), (claim, interrupt)))
    assert terminal_result is True
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id="attempt-state-race",
        expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=reservation.sha256,
    ) == "INTERRUPTED"
    claim_path = tmp_path / "output" / "attempts-v1" / "attempt-state-race" / "constructor-claim.json"
    assert claim_path.exists() is claim_result
    with pytest.raises(PersonalLocalContractError):
        claim_personal_local_attempt_constructor(
            startup=startup, attempt_id="attempt-state-race",
            expected_startup_sha256=startup.sha256,
            expected_attempt_sha256=reservation.sha256,
        )

    incomplete = tmp_path / "output" / "attempts-v1" / "attempt-incomplete"
    incomplete.mkdir()
    with pytest.raises(PersonalLocalContractError, match="ATTEMPT_NOT_RESERVED"):
        get_personal_local_attempt_state(
            startup=startup, attempt_id="attempt-incomplete",
            expected_startup_sha256=startup.sha256,
            expected_attempt_sha256="0" * 64,
        )
