import json
from pathlib import Path

import pytest

from gate0.evaluation import evaluate, load_reviewer_input, reviewer_judgments
from gate0.stages.report import decide_gate, report


def _rows():
    rows = []
    families = ("APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT")
    for i in range(24):
        rows.append({"query_id": f"q{i}", "family": families[i // 6], "presence": "POSITIVE"})
    for i in range(8):
        rows.append({"query_id": f"a{i}", "family": "APPEARANCE", "presence": "ABSENT"})
    return rows


def _review_rows(hit=True):
    out = []
    for i in range(24):
        for token, arm in (("arm-a", "metadata-floor"), ("arm-b", "offline-development-arm")):
            grade = 2 if hit else 0
            for reviewer in ("reviewer-1", "reviewer-2"):
                out.append({"assertion_id": f"assertion-{i}", "query_id": f"q{i}", "window_id": f"w{i}", "blind_arm_token": token,
                    "reviewer_id": reviewer, "grade": grade, "ambiguity": "NONE", "review_status": "ACCEPTED",
                    "assertion": {"version": "v1", "text": f"query {i}", "digest": "d" * 64}})
    return out


def _input(tmp_path, rows=None):
    payload = {"schema_version": "gate0.reviewer-input.v1", "input_digest": "0" * 64, "blind_mapping_digest": "b" * 64,
               "rows": rows if rows is not None else _review_rows()}
    path = tmp_path / "judgments.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_reviewer_input_requires_exact_two_tokens_and_two_reviewers(tmp_path):
    path = _input(tmp_path)
    envelope = load_reviewer_input(path, authorized_root=tmp_path, token_map=(
        {"blind_arm_token": "arm-a", "arm_id": "metadata-floor"},
        {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"},
    ), expected_mapping_digest="b" * 64)
    assert len(envelope.rows) == 96
    assert {row.blind_arm_token for row in envelope.rows} == {"arm-a", "arm-b"}


def test_duplicate_or_unknown_token_is_rejected(tmp_path):
    rows = _review_rows() + [dict(_review_rows()[0], blind_arm_token="arm-c")]
    with pytest.raises(ValueError, match="token|duplicate"):
        load_reviewer_input(_input(tmp_path, rows), authorized_root=tmp_path,
            token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest="b" * 64)


def test_metrics_use_fixed_24_denominator_and_decision_precedence(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest="b" * 64)
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    result = evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64)
    assert result.metrics["hit_at_10.semantic"].numerator == 24
    assert result.metrics["hit_at_10.semantic"].denominator == 24
    assert result.metrics["paired_lift.semantic_minus_metadata"].numerator == 0
    assert decide_gate(result, validity="VALID", policy_status="ALLOW", repeat_status="EQUAL") == "FAIL"
    assert decide_gate(result, validity="INVALID_PROTOCOL", policy_status="ALLOW", repeat_status="EQUAL") == "INVALID_PROTOCOL"
    assert decide_gate(result, validity="NOT_RUN", policy_status="BLOCKED_PREREQUISITE", repeat_status="NOT_RUN") == "NOT_RUN"
    assert report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1", "reviewer-2"), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL") .gate_decision == "FAIL"
