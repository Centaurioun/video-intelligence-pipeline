import json
from pathlib import Path

import pytest

from gate0.evaluation import evaluate, load_reviewer_input, reviewer_judgments, _input_digest_for, _mapping_digest_for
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
    rows = rows if rows is not None else _review_rows()
    token_map = ({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})
    payload = {"schema_version": "gate0.reviewer-input.v1", "input_digest": _input_digest_for("gate0.reviewer-input.v1", rows), "blind_mapping_digest": _mapping_digest_for(token_map),
               "rows": rows}
    path = tmp_path / "judgments.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_reviewer_input_requires_exact_two_tokens_and_two_reviewers(tmp_path):
    path = _input(tmp_path)
    envelope = load_reviewer_input(path, authorized_root=tmp_path, token_map=(
        {"blind_arm_token": "arm-a", "arm_id": "metadata-floor"},
        {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"},
    ), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    assert len(envelope.rows) == 96
    assert {row.blind_arm_token for row in envelope.rows} == {"arm-a", "arm-b"}


def test_duplicate_or_unknown_token_is_rejected(tmp_path):
    rows = _review_rows() + [dict(_review_rows()[0], blind_arm_token="arm-c")]
    with pytest.raises(ValueError, match="token|duplicate"):
        load_reviewer_input(_input(tmp_path, rows), authorized_root=tmp_path,
            token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))


def test_metrics_use_fixed_24_denominator_and_decision_precedence(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    result = evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64)
    assert result.metrics["hit_at_10.semantic"].numerator == 24
    assert result.metrics["hit_at_10.semantic"].denominator == 24
    assert result.metrics["paired_lift.semantic_minus_metadata"].numerator == 0
    assert decide_gate(result, validity="VALID", policy_status="ALLOW", repeat_status="EQUAL") == "FAIL"
    assert decide_gate(result, validity="INVALID_PROTOCOL", policy_status="ALLOW", repeat_status="EQUAL") == "INVALID_PROTOCOL"
    assert decide_gate(result, validity="NOT_RUN", policy_status="BLOCKED_PREREQUISITE", repeat_status="NOT_RUN") == "NOT_RUN"
    assert report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1", "reviewer-2"), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL") .gate_decision == "FAIL"


def test_unresolved_review_status_and_tampered_digest_are_rejected(tmp_path):
    rows = _review_rows()
    rows[0] = dict(rows[0], review_status="UNREVIEWED")
    path = _input(tmp_path, rows)
    token_map = ({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})
    envelope = load_reviewer_input(path, authorized_root=tmp_path, token_map=token_map, expected_mapping_digest=_mapping_digest_for(token_map))
    with pytest.raises(ValueError, match="final"):
        reviewer_judgments(envelope, token_map=token_map)


def test_incomplete_family_and_target_coverage_are_rejected(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    with pytest.raises(ValueError, match="24|six"):
        evaluate([row for row in _rows() if row.get("query_id") != "q0"], judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64)
    with pytest.raises(ValueError, match="coverage"):
        evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64, coverage={"planned": 2, "succeeded": 1})


def test_typed_ranked_candidate_and_gold_join_controls_hit(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    candidates = [{"query_id":"q0","window_id":"w0","arm_id":"offline-development-arm","rank":1,"revision_id":"rev-1","start":0,"end":1,"mapping_ref":"map-1","origin":{"numerator":0,"denominator":1},"time_base":{"numerator":1,"denominator":1}}]
    gold = [{"query_id":"q0","window_id":"other","revision_id":"rev-1","grade":2,"start":5,"end":6,"uncertainty":{"start":0,"end":0}}]
    result = evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64, ranked_candidates=candidates, gold_events=gold)
    assert result.per_query["q0"]["semantic"] == 0


def test_missing_mapping_or_uncertainty_evidence_is_invalid(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    candidate = {"query_id":"q0","window_id":"w0","arm_id":"offline-development-arm","rank":1,"revision_id":"rev-1","start":0,"end":1}
    gold = [{"query_id":"q0","revision_id":"rev-1","grade":2,"start":0,"end":1,"uncertainty":{"start":0,"end":0}}]
    with pytest.raises(ValueError, match="mapping"):
        evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64, ranked_candidates=[candidate], gold_events=gold)


@pytest.mark.parametrize("field,value", [("mapping_ref", ""), ("origin", {"numerator": 0}),
                                          ("time_base", {"numerator": 0, "denominator": 1})])
def test_malformed_mapping_origin_or_time_base_is_invalid_protocol(tmp_path, field, value):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    candidate = {"query_id":"q0","window_id":"w0","arm_id":"offline-development-arm","rank":1,"revision_id":"rev-1","start":0,"end":1,"mapping_ref":"map-1","origin":{"numerator":0,"denominator":1},"time_base":{"numerator":1,"denominator":1}}
    candidate[field] = value
    gold = [{"query_id":"q0","revision_id":"rev-1","grade":2,"start":0,"end":1,"uncertainty":{"start":0,"end":0}}]
    with pytest.raises(ValueError, match="protocol|mapping|origin|time-base"):
        evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64, ranked_candidates=[candidate], gold_events=gold)


def test_malformed_gold_uncertainty_is_invalid_protocol(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    candidate = {"query_id":"q0","window_id":"w0","arm_id":"offline-development-arm","rank":1,"revision_id":"rev-1","start":0,"end":1,"mapping_ref":"map-1","origin":{"numerator":0,"denominator":1},"time_base":{"numerator":1,"denominator":1}}
    gold = [{"query_id":"q0","revision_id":"rev-1","grade":2,"start":0,"end":1,"uncertainty":{"start":-1,"end":0}}]
    with pytest.raises(ValueError, match="uncertainty|protocol"):
        evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64, ranked_candidates=[candidate], gold_events=gold)


def test_missing_family_metric_set_is_invalid_protocol(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    result = evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64)
    incomplete = dict(result.metrics)
    incomplete.pop("family_hit_at_10.semantic.appearance")
    from dataclasses import replace
    assert decide_gate(replace(result, metrics=incomplete), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL") == "INVALID_PROTOCOL"


def test_report_binds_metrics_digest_and_gate_owner(tmp_path):
    envelope = load_reviewer_input(_input(tmp_path), authorized_root=tmp_path,
        token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}), expected_mapping_digest=_mapping_digest_for(({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"})))
    judgments = reviewer_judgments(envelope, token_map=({"blind_arm_token": "arm-a", "arm_id": "metadata-floor"}, {"blind_arm_token": "arm-b", "arm_id": "offline-development-arm"}))
    result = evaluate(_rows(), judgments, ranking_digest="r" * 64, baseline_digest="m" * 64, gold_version_digest="g" * 64, query_version_digest="q" * 64)
    projection = report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1", "reviewer-2"), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL", run_manifest={"run_id": "run-1", "gate_owner_id": "owner"})
    assert len(projection.metrics_digest) == 64
    with pytest.raises(ValueError, match="binding"):
        report(result, run_id="run-1", authority="owner", reviewers=(), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL", run_manifest={"run_id": "run-1", "gate_owner_id": "other"})
