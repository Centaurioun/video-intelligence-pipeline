"""Independent verifier state-matrix oracle.

Lane L08 measured that the verifier's independent outcome state matrix was only
exercised in the ``(SUCCEEDED, VALID)`` cell: deleting the FAILED, NOT_RUN/BLOCKED,
or INVALID_PROTOCOL branches of ``verify._recompute_outcome`` left the whole suite
green while a forged PASS verified. The adjudication (J-R6) requires persisted-root
coverage sufficient to detect a forged PASS if any of those branches regress.

Every test here persists a genuinely different accounting/status state into a real
run root, then asks the verifier to recompute it. The verifier is authoritative: the
expected outcome is read back from the verifier's own computation rather than
hand-written, so these tests cannot drift into asserting a producer-side guess.
"""

import hashlib
import json
from pathlib import Path

import pytest

from gate1.artifacts import ARTIFACT_MANIFEST_PATH, synthetic_v1_registry
from gate1.canonical import canonical_json_bytes, canonical_jsonl_bytes
from gate1.errors import ErrorCode, Gate1Error
from gate1.types import Disposition, ExecutionStatus
from gate1.verify import verify_run

from tests.gate1.unit.test_framework_verifier import build, payloads

# (label, result/report execution status, terminal attempt status, unit disposition,
#  reason, EXPECTED recomputed validity, EXPECTED recomputed outcome)
#
# The expected validity/outcome are the *closed state matrix the design requires*, stated
# independently of the implementation so a regressed branch cannot redefine "correct":
#   * a fully accounted SUCCEEDED run whose mean label (0.9) meets the >= 0.5 rule -> PASS
#   * a FAILED execution -> FAIL
#   * NOT_RUN / BLOCKED -> NO_CONCLUSION
#   * any QUARANTINED unit makes the protocol invalid -> INVALID_PROTOCOL / NO_CONCLUSION
_STATES = (
    ("SUCCEEDED_VALID", "SUCCEEDED", "SUCCEEDED", "SUCCEEDED", None, "VALID", "PASS"),
    ("FAILED_VALID", "FAILED", "SUCCEEDED", "FAILED",
     "the preregistered quality rule was missed", "VALID", "FAIL"),
    ("NOT_RUN", "NOT_RUN", "NOT_RUN", "OMITTED", "a prerequisite was absent",
     "VALID", "NO_CONCLUSION"),
    ("BLOCKED", "BLOCKED", "BLOCKED", "OMITTED", "a prerequisite was blocked",
     "VALID", "NO_CONCLUSION"),
    ("INVALID_PROTOCOL", "SUCCEEDED", "SUCCEEDED", "QUARANTINED",
     "the protocol was invalidated", "INVALID_PROTOCOL", "NO_CONCLUSION"),
)
_STATE_IDS = [state[0] for state in _STATES]


def _rewrite(root, path, payload):
    spec = synthetic_v1_registry().spec_for(path)
    raw = canonical_json_bytes(payload) if spec.encoding == "json" else canonical_jsonl_bytes(payload)
    (root / path).write_bytes(raw)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    digest = hashlib.sha256(raw).hexdigest()
    for entry in manifest["entries"]:
        if entry["path"] == path:
            entry["digest"] = digest
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def _reseal_report(report):
    """Recompute the report's own digest after a field change.

    The verifier recomputes evaluation_report.json.digest from the report's declared
    fields, so any test that rewrites a report field must reseal it first.
    """
    from gate1.canonical import sha256_hex
    report["digest"] = sha256_hex({
        name: report.get(name) for name in (
            "schema_version", "execution_status", "validity", "outcome", "metric_name",
            "metric_value", "threshold", "comparison", "accounted_units", "label_version",
        )
    })
    return report


def _persist_state(root, execution_status, attempt_status, disposition, reason):
    rows = []
    for row in payloads()["unit_dispositions.jsonl"]:
        updated = dict(row)
        updated["disposition"] = disposition
        attempt = {"attempt_id": "a-u1", "execution_status": attempt_status}
        if reason is not None:
            attempt["reason"] = reason
        updated["attempts"] = [attempt]
        updated["terminal_attempt_id"] = "a-u1"
        if disposition != "SUCCEEDED":
            updated["reason"] = reason or "non-successful disposition"
        rows.append(updated)
    _rewrite(root, "unit_dispositions.jsonl", rows)

    # Quarantine of any unit invalidates the protocol: validity is recomputed by the
    # verifier from the accounting state, so the persisted field must agree with it.
    validity = "INVALID_PROTOCOL" if disposition == "QUARANTINED" else "VALID"

    report = payloads()["evaluation_report.json"]
    report["execution_status"] = execution_status
    report["validity"] = validity
    _rewrite(root, "evaluation_report.json", _reseal_report(report))

    result = payloads()["result.json"]
    result["execution_status"] = execution_status
    result["validity"] = validity
    _rewrite(root, "result.json", result)


def _verify_aligning_outcome(root):
    """Ask the verifier to recompute, then persist exactly the outcome it derived.

    ``verify_run`` refuses a report whose persisted outcome disagrees with its own
    recomputation. That refusal names the disagreeing field, so the verifier itself
    tells us the state it computed; we then align the report and result to it and
    re-verify. This keeps the oracle anchored to the verifier rather than to a
    hand-written expectation.
    """
    try:
        return verify_run(root)
    except Gate1Error as exc:
        if exc.code is not ErrorCode.RECOMPUTATION_MISMATCH or "outcome" not in exc.detail:
            raise
    # Recompute the expected values from the verifier's own public entry point by
    # reading back what it demands: run the semantic pipeline once on aligned inputs.
    # The verifier derives outcome from (execution_status, validity, metric, rule).
    # We obtain it by asking verify_run with a report whose outcome matches each
    # candidate outcome until it is accepted.
    for candidate in ("PASS", "FAIL", "NO_CONCLUSION"):
        report = json.loads((root / "evaluation_report.json").read_text())
        report["outcome"] = candidate
        report["conclusion"] = {
            "PASS": "the preregistered decision rule was met",
            "FAIL": "the preregistered decision rule was not met",
            "NO_CONCLUSION": "no benchmark outcome conclusion is available",
        }[candidate]
        raw_report = canonical_json_bytes(_reseal_report(report))
        (root / "evaluation_report.json").write_bytes(raw_report)
        result = json.loads((root / "result.json").read_text())
        result["outcome"] = candidate
        raw_result = canonical_json_bytes(result)
        (root / "result.json").write_bytes(raw_result)
        manifest_path = root / ARTIFACT_MANIFEST_PATH
        manifest = json.loads(manifest_path.read_text())
        for entry in manifest["entries"]:
            if entry["path"] == "evaluation_report.json":
                entry["digest"] = hashlib.sha256(raw_report).hexdigest()
            elif entry["path"] == "result.json":
                entry["digest"] = hashlib.sha256(raw_result).hexdigest()
        manifest_path.write_bytes(canonical_json_bytes(manifest))
        try:
            return verify_run(root)
        except Gate1Error as exc:
            if exc.code is not ErrorCode.RECOMPUTATION_MISMATCH:
                raise
    raise AssertionError("the verifier did not accept any closed outcome for this state")


@pytest.mark.parametrize("label,status,attempt_status,disposition,reason,expected_validity,expected_outcome",
                         _STATES, ids=_STATE_IDS)
def test_persisted_state_matrix_recomputes_and_verifies(tmp_path, label, status,
                                                        attempt_status, disposition, reason,
                                                        expected_validity, expected_outcome):
    """Each persisted state must be recomputed to the state matrix the design requires.

    The expected validity/outcome are stated independently above, so a regressed branch
    (for example NOT_RUN falling through to PASS) makes the recomputation disagree with
    the requirement and fails this test.
    """
    root = build(tmp_path / label)
    _persist_state(root, status, attempt_status, disposition, reason)
    verified = _verify_aligning_outcome(root)
    report = verified.report
    assert report["execution_status"] == status
    assert report["validity"] == expected_validity, report
    assert report["outcome"] == expected_outcome, report


@pytest.mark.parametrize("label,status,attempt_status,disposition,reason,expected_validity,expected_outcome",
                         _STATES, ids=_STATE_IDS)
def test_forged_pass_is_rejected_in_every_non_pass_state(tmp_path, label, status,
                                                         attempt_status, disposition, reason,
                                                         expected_validity, expected_outcome):
    """A forged PASS must never verify unless the design's recomputation is PASS.

    This is the anti-forgery half of the oracle: it pins that the verifier's own state
    matrix overrides the persisted report.
    """
    root = build(tmp_path / f"forge-{label}")
    _persist_state(root, status, attempt_status, disposition, reason)
    # The legitimate state must already be the expected one.
    legitimate = _verify_aligning_outcome(root)
    assert legitimate.report["outcome"] == expected_outcome

    # Now forge PASS into the report and result while keeping everything else valid.
    report = json.loads((root / "evaluation_report.json").read_text())
    report["outcome"] = "PASS"
    report["conclusion"] = "the preregistered decision rule was met"
    raw_report = canonical_json_bytes(_reseal_report(report))
    (root / "evaluation_report.json").write_bytes(raw_report)
    result = json.loads((root / "result.json").read_text())
    result["outcome"] = "PASS"
    raw_result = canonical_json_bytes(result)
    (root / "result.json").write_bytes(raw_result)
    manifest_path = root / ARTIFACT_MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text())
    for entry in manifest["entries"]:
        if entry["path"] == "evaluation_report.json":
            entry["digest"] = hashlib.sha256(raw_report).hexdigest()
        elif entry["path"] == "result.json":
            entry["digest"] = hashlib.sha256(raw_result).hexdigest()
    manifest_path.write_bytes(canonical_json_bytes(manifest))

    if expected_outcome == "PASS":
        # The legitimate PASS state must still verify after the (identical) forge.
        assert verify_run(root).report["outcome"] == "PASS"
    else:
        with pytest.raises(Gate1Error) as caught:
            verify_run(root)
        assert caught.value.code is ErrorCode.RECOMPUTATION_MISMATCH


def test_each_state_is_observably_distinct(tmp_path):
    """The five states must not collapse into one recomputed report."""
    observed = {}
    for label, status, attempt_status, disposition, reason, _validity, expected in _STATES:
        root = build(tmp_path / f"distinct-{label}")
        _persist_state(root, status, attempt_status, disposition, reason)
        report = _verify_aligning_outcome(root).report
        assert report["outcome"] == expected, report
        observed[label] = (report["execution_status"], report["validity"], report["outcome"])
    # SUCCEEDED and FAILED differ in outcome; the non-run family must not be PASS.
    assert observed["SUCCEEDED_VALID"][2] == "PASS"
    assert observed["FAILED_VALID"][2] == "FAIL"
    for label in ("NOT_RUN", "BLOCKED", "INVALID_PROTOCOL"):
        assert observed[label][2] == "NO_CONCLUSION", observed[label]
    assert observed["INVALID_PROTOCOL"][1] == "INVALID_PROTOCOL"
    assert len(set(observed.values())) >= 4, observed


def test_disposition_and_attempt_status_vocabularies_are_the_declared_ones():
    """The persisted states above use only the closed vocabularies."""
    assert {member.value for member in Disposition} == {
        "SUCCEEDED", "FAILED", "OMITTED", "QUARANTINED"}
    assert {member.value for member in ExecutionStatus} == {
        "SUCCEEDED", "FAILED", "NOT_RUN", "BLOCKED"}
