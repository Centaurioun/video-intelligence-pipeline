import json
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow, OsEvidenceError, RawOsRecord, capture_os_denials, classify_stage,
    normalized_evidence_digest, parse_sandbox_violation, select_single_candidate,
)

FIXTURES = Path("tests/gate0/fixtures/os-evidence")


def _text(name: str) -> str:
    return (FIXTURES / name).read_text()


def _records(name: str) -> tuple[RawOsRecord, ...]:
    rows = [json.loads(line) for line in _text(name).splitlines() if line.strip()]
    return tuple(RawOsRecord(**row) for row in rows)


def _window() -> CaptureWindow:
    return CaptureWindow("2026-09-13 18:18:52+00:00", "2026-09-13 18:18:54+00:00",
                         1, 2_000_000_000, "BOOT-1")


def test_parser_requires_full_anchored_match_and_never_maps_deny_token_to_errno():
    record = RawOsRecord("r1", "2026-09-13 18:18:52.638", "kernel", "com.apple.sandbox.reporting",
                         "violation", "Sandbox: Python(42180) deny(1) network-outbound remote:*:53",
                         "verbatim")
    parsed = parse_sandbox_violation(record)
    assert parsed is not None
    assert parsed.child_pid == 42180 and parsed.operation == "network-outbound"
    assert parsed.action_token == "1"
    assert not hasattr(parsed, "errno")
    assert parse_sandbox_violation(RawOsRecord("r2", "t", "kernel", "com.apple.sandbox.reporting",
                                               "violation", "Sandbox: deny(1)", "verbatim")) is None


@pytest.mark.parametrize("target,expected", [
    ("/private/var/run/mDNSResponder", "RESOLVER_SUPPORT"),
    ("remote:*:53", "RESOLVER_SUPPORT"),
    ("remote:*:443", "TRANSPORT"),
    ("remote:*:*", "NOT_OBSERVED"),
    ("local:*:*", "NOT_OBSERVED"),
])
def test_stage_derivation_is_a_closed_mapping(target, expected):
    record = RawOsRecord("r", "t", "kernel", "com.apple.sandbox.reporting", "violation",
                         f"Sandbox: Python(42180) deny(1) network-outbound {target}", "verbatim")
    assert classify_stage(parse_sandbox_violation(record)) == expected


def test_single_candidate_selection_accepts_one_resolver_cluster():
    selection = select_single_candidate(_records("resolver_mdns.ndjson"), child_pid=42180, window=_window())
    assert selection.observed_stage == "RESOLVER_SUPPORT" and selection.candidate_count == 1


def test_connector_deny_is_rejected_as_non_candidate():
    selection = select_single_candidate(_records("transport_443.ndjson"), child_pid=42180, window=_window())
    assert selection.candidate_count == 0
    assert selection.observed_stage == "NOT_OBSERVED"
    assert selection.failure_code == "ATTRIBUTION_MULTIPLE_CANDIDATES"


def test_coalesced_same_millisecond_records_fail_closed():
    selection = select_single_candidate(_records("five_probe_coalesced_same_ms.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.observed_stage == "NOT_OBSERVED"
    assert selection.failure_code in {"ATTRIBUTION_MULTIPLE_CANDIDATES", "ATTRIBUTION_LINKAGE_BROKEN"}


def test_forged_non_kernel_sender_is_excluded():
    selection = select_single_candidate(_records("forged_non_kernel_sender.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.candidate_count == 0 and selection.observed_stage == "NOT_OBSERVED"


def test_pid_substring_collision_is_not_admitted():
    selection = select_single_candidate(_records("pid_substring_collision.ndjson"),
                                        child_pid=42180, window=_window())
    assert selection.candidate_count == 0


def test_normalized_digest_ignores_timestamp_and_pid_but_tracks_rule_class():
    a = _records("resolver_mdns.ndjson")
    shifted = tuple(RawOsRecord(r.record_id, "2099-01-01 00:00:00.000", r.sender, r.subsystem,
                                r.category, r.event_message.replace("(42180)", "(99999)"),
                                r.verbatim_line) for r in a)
    assert normalized_evidence_digest(a) == normalized_evidence_digest(shifted)
    assert normalized_evidence_digest(a) != normalized_evidence_digest(_records("transport_443.ndjson"))


def test_capture_requires_window_and_injects_the_command_runner():
    calls = []

    def runner(argv):
        calls.append(tuple(argv))
        return 0, "", ""

    with pytest.raises(OsEvidenceError, match="OS_EVIDENCE_WINDOW_INVALID"):
        capture_os_denials(probe_execution_id="p1", child_pid=42180,
                           window=CaptureWindow("", "", 0, 0, ""), command_runner=runner)
    assert calls == []


def test_loss_reporting_marks_query_unknown():
    def runner(argv):
        return 0, "", _text("loss_reported.ndjson")

    capture = capture_os_denials(probe_execution_id="p1", child_pid=42180, window=_window(),
                                 command_runner=runner, settle_attempts=1)
    assert capture.loss_reported is True
    assert capture.query_status == "UNKNOWN"


def test_empty_window_yields_no_candidate():
    selection = select_single_candidate(_records("empty_window.ndjson"), child_pid=42180, window=_window())
    assert selection.observed_stage == "NOT_OBSERVED"
    assert selection.candidate_count == 0
    assert selection.failure_code == "ATTRIBUTION_LINKAGE_BROKEN"


def test_redacted_unparseable_and_schema_drift_evidence_fails_closed():
    for name in ("private_redacted.ndjson", "unparseable_target.ndjson"):
        selection = select_single_candidate(_records(name), child_pid=42180, window=_window())
        assert selection.observed_stage == "NOT_OBSERVED", name
        assert selection.candidate_count == 0, name
        assert selection.failure_code == "ATTRIBUTION_LINKAGE_BROKEN", name

    def drift_runner(argv):
        return 0, json.dumps({"record_id": "drift-1", "timestamp": "2026-09-13 18:18:53.000"}), ""

    capture = capture_os_denials(probe_execution_id="p1", child_pid=42180, window=_window(),
                                 command_runner=drift_runner, settle_attempts=1)
    assert capture.loss_reported is True
    assert capture.query_status == "UNKNOWN"
