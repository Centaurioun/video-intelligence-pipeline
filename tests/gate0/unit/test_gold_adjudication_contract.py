"""Adversarial synthetic tests for the shared Gate-0 gold/adjudication contract."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from gate0.evaluation import _resolve_gold_events, evaluate
from gate0.labels import build_gold_events, build_queries

ROOT = Path(__file__).resolve().parents[3]
GOLD_SCHEMA = json.loads((ROOT / "schemas/gate0/gold_events.json").read_text(encoding="utf-8"))
GOLD_VALIDATOR = jsonschema.Draft202012Validator(GOLD_SCHEMA)
FAMILIES = ("APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT")
CANONICAL_EVIDENCE = (
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
)


def _rat(num: int, den: int = 1) -> dict[str, int]:
    return {"numerator": num, "denominator": den}


def _eval_queries(*, include_absent: bool = True) -> list[dict]:
    rows = [
        {"query_id": f"q{i}", "family": FAMILIES[i // 6], "presence": "POSITIVE"}
        for i in range(24)
    ]
    if include_absent:
        rows.extend({"query_id": f"a{i}", "family": "APPEARANCE", "presence": "ABSENT"} for i in range(8))
    return rows


def _built_queries() -> tuple[dict, ...]:
    specs = (
        [(f"q{i}", f"query {i}", (FAMILIES[i // 6], "POSITIVE")) for i in range(24)]
        + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)]
        + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    )
    split = {
        **{f"q{i}": "EVALUATION" for i in range(24)},
        **{f"a{i}": "EVALUATION" for i in range(8)},
        **{f"d{i}": "DEVELOPMENT" for i in range(8)},
    }
    return build_queries(specs, split, "q-v1")


def _gold_event(reviewer_id: str, **overrides) -> dict:
    row = {
        "query_id": "q0",
        "revision_id": "rev-1",
        "reviewer_id": reviewer_id,
        "grade": 2,
        "rationale": "visible moment",
        "stream_index": 0,
        "start": _rat(0),
        "end": _rat(4),
        "uncertainty": {"start": _rat(0), "end": _rat(0)},
    }
    row.update(overrides)
    return row


def _candidate(**overrides) -> dict:
    row = {
        "query_id": "q0",
        "window_id": "w0",
        "arm_id": "offline-development-arm",
        "rank": 1,
        "revision_id": "rev-1",
        "stream_index": 0,
        "time_domain": "SEMANTIC_SECONDS",
        "start": _rat(0),
        "end": _rat(4),
        "mapping_ref": "map-1",
        "origin": _rat(0),
        "time_base": _rat(1),
    }
    row.update(overrides)
    return row


def _judgment(query_id: str = "q0", window_id: str = "w0", arm_id: str = "offline-development-arm", grade: int = 2) -> dict:
    return {"query_id": query_id, "window_id": window_id, "arm_id": arm_id, "grade": grade}


def _eval(queries, judgments, **kwargs):
    return evaluate(
        queries,
        judgments,
        ranking_digest="r" * 64,
        baseline_digest="m" * 64,
        gold_version_digest="g" * 64,
        query_version_digest="q" * 64,
        validity=kwargs.get("validity", "VALID"),
        ranked_candidates=kwargs.get("candidates"),
        gold_events=kwargs.get("gold"),
        coverage=kwargs.get("coverage"),
    )


def test_equal_raw_grades_reject_unreferenced_and_unanimous_overrides_in_both_paths():
    queries = _built_queries()
    unreferenced = [
        _gold_event("u1", grade=0, adjudicated_grade=2),
        _gold_event("u2", grade=0, adjudicated_grade=2),
    ]
    with pytest.raises(ValueError, match="adjudication"):
        build_gold_events(unreferenced, queries, "gold-v1")
    with pytest.raises(ValueError, match="adjudication"):
        _resolve_gold_events(unreferenced)

    unanimous_override = [
        _gold_event("u1", grade=0, adjudicated_grade=2, adjudication_ref="adj-1"),
        _gold_event("u2", grade=0, adjudicated_grade=2, adjudication_ref="adj-1"),
    ]
    with pytest.raises(ValueError, match="unanimous|adjudication"):
        build_gold_events(unanimous_override, queries, "gold-v1")
    with pytest.raises(ValueError, match="unanimous|adjudication"):
        _resolve_gold_events(unanimous_override)

    ref_without_grade = [
        _gold_event("u1", grade=2, adjudication_ref="adj-1"),
        _gold_event("u2", grade=2, adjudication_ref="adj-1"),
    ]
    with pytest.raises(ValueError, match="adjudication"):
        build_gold_events(ref_without_grade, queries, "gold-v1")
    with pytest.raises(ValueError, match="adjudication"):
        _resolve_gold_events(ref_without_grade)

    confirmatory = [
        _gold_event("u1", grade=2, adjudicated_grade=2, adjudication_ref="adj-confirm-1"),
        _gold_event("u2", grade=2, adjudicated_grade=2, adjudication_ref="adj-confirm-1"),
    ]
    built = build_gold_events(confirmatory, queries, "gold-v1")
    resolved = _resolve_gold_events([row["payload"] for row in built])
    assert [grade for _, grade in resolved] == [2, 2]


@pytest.mark.parametrize("bad_ref", ["", "   ", "Adj-1", "adj 1", "not_valid!", 123, True])
def test_malformed_adjudication_ref_rejected_in_construction_and_evaluation(bad_ref):
    events = [
        _gold_event("u1", grade=2, adjudicated_grade=0, adjudication_ref=bad_ref),
        _gold_event("u2", grade=0, adjudicated_grade=0, adjudication_ref=bad_ref),
    ]
    with pytest.raises(ValueError, match="adjudication_ref"):
        build_gold_events(events, _built_queries(), "gold-v1")
    with pytest.raises(ValueError, match="adjudication_ref"):
        _resolve_gold_events(events)


def test_adjudication_ref_cannot_bind_multiple_distinct_assertions():
    events = [
        _gold_event("u1", query_id="q0", grade=2, adjudicated_grade=0, adjudication_ref="adj-shared"),
        _gold_event("u2", query_id="q0", grade=0, adjudicated_grade=0, adjudication_ref="adj-shared"),
        _gold_event("u1", query_id="q1", grade=0, adjudicated_grade=2, adjudication_ref="adj-shared"),
        _gold_event("u2", query_id="q1", grade=1, adjudicated_grade=2, adjudication_ref="adj-shared"),
    ]
    with pytest.raises(ValueError, match="bound to multiple"):
        build_gold_events(events, _built_queries(), "gold-v1")
    with pytest.raises(ValueError, match="bound to multiple"):
        _resolve_gold_events(events)


def test_direct_evaluation_rejects_bypass_reviewers_and_boolean_grades():
    # Single attributed reviewer or duplicate reviewer cannot bypass two-reviewer rule.
    with pytest.raises(ValueError, match="two distinct reviewers"):
        _resolve_gold_events([_gold_event("u1", grade=2)])
    with pytest.raises(ValueError, match="two distinct reviewers"):
        _resolve_gold_events([_gold_event("u1", grade=2), _gold_event("u1", grade=2)])
    with pytest.raises(ValueError, match="two distinct reviewers"):
        _resolve_gold_events([_gold_event("u1", grade=2), _gold_event("", grade=2)])
    # Single unattributed row cannot carry adjudication metadata.
    unattributed_adj = _gold_event("u1", grade=0, adjudicated_grade=2, adjudication_ref="adj-1")
    del unattributed_adj["reviewer_id"]
    with pytest.raises(ValueError, match="two distinct reviewers"):
        _resolve_gold_events([unattributed_adj])
    # Boolean grade rejected in direct evaluation.
    with pytest.raises(ValueError, match="invalid grade"):
        _resolve_gold_events([_gold_event("u1", grade=True), _gold_event("u2", grade=1)])


@pytest.mark.parametrize(
    "field,val_a,val_b",
    [
        ("stream_index", 0, 1),
        ("time_domain", "SEMANTIC_SECONDS", "SOURCE_PTS"),
        ("origin", _rat(0), _rat(1)),
        ("time_base", _rat(1, 30), _rat(1, 60)),
    ],
)
def test_distinct_stream_domain_origin_timebase_stay_separate_and_do_not_cross_match(field, val_a, val_b):
    # One row of A and one row of B cannot form a two-reviewer pair.
    mixed = [_gold_event("u1", **{field: val_a}), _gold_event("u2", **{field: val_b})]
    with pytest.raises(ValueError, match="two distinct reviewers"):
        build_gold_events(mixed, _built_queries(), "gold-v1")
    with pytest.raises(ValueError, match="two distinct reviewers"):
        _resolve_gold_events(mixed)

    # Candidate with val_a must NOT match gold with val_b.
    gold_b = [_gold_event("u1", **{field: val_b}), _gold_event("u2", **{field: val_b})]
    cand_a = _candidate(**{field: val_a})
    res_mismatch = _eval(_eval_queries(), [_judgment()], candidates=[cand_a], gold=gold_b)
    assert res_mismatch.per_query["q0"]["semantic"] == 0

    # Candidate with matching val_b DOES match gold with val_b.
    cand_b = _candidate(**{field: val_b})
    res_match = _eval(_eval_queries(), [_judgment()], candidates=[cand_b], gold=gold_b)
    assert res_match.per_query["q0"]["semantic"] == 1


def test_equivalent_rationals_group_together_and_half_open_boundaries_preserve_uncertainty():
    pair = [
        _gold_event(
            "u1",
            start=(1, 2),
            end=(3, 2),
            origin=(0, 1),
            time_base=_rat(1, 1000),
            uncertainty={"start": _rat(0), "end": _rat(0)},
        ),
        _gold_event(
            "u2",
            start=_rat(2, 4),
            end=_rat(6, 4),
            origin=_rat(0, 5),
            time_base=_rat(2, 2000),
            uncertainty={"start": _rat(0), "end": _rat(0)},
        ),
    ]
    built = build_gold_events(pair, _built_queries(), "gold-v1")
    assert len(built) == 2

    # Half-open boundary: [0, 1/2) touches [1/2, 3/2) without overlap.
    touching = _candidate(start=_rat(0), end=_rat(1, 2), time_base=_rat(1, 1000))
    res_touch = _eval(_eval_queries(), [_judgment()], candidates=[touching], gold=[r["payload"] for r in built])
    assert res_touch.per_query["q0"]["semantic"] == 0

    # Expanding gold start by 1/100000 creates exact overlap.
    expanded = [
        _gold_event("u1", start=_rat(1, 2), end=_rat(3, 2), time_base=_rat(1, 1000), uncertainty={"start": _rat(1, 100000), "end": _rat(0)}),
        _gold_event("u2", start=_rat(2, 4), end=_rat(6, 4), time_base=_rat(2, 2000), uncertainty={"start": _rat(1, 100000), "end": _rat(0)}),
    ]
    res_exp = _eval(_eval_queries(), [_judgment()], candidates=[touching], gold=expanded)
    assert res_exp.per_query["q0"]["semantic"] == 1


def test_order_independent_aggregation_fixed_denominators_and_failed_omitted_queries():
    judgments_a = [
        _judgment("q0", "w0", "offline-development-arm", 2),
        _judgment("q0", "w1", "offline-development-arm", 0),
        _judgment("q6", "w6", "metadata-floor", 2),
        _judgment("q6", "w7", "metadata-floor", 0),
    ]
    judgments_b = list(reversed(judgments_a))
    res_a = _eval(_eval_queries(), judgments_a, coverage={"planned": 24, "succeeded": 20, "failed": 2, "omitted": 2, "quarantined": 0})
    res_b = _eval(_eval_queries(), judgments_b, coverage={"planned": 24, "succeeded": 20, "failed": 2, "omitted": 2, "quarantined": 0})
    assert res_a.per_query == res_b.per_query
    assert res_a.metrics["hit_at_10.semantic"].numerator == 1
    assert res_a.metrics["hit_at_10.semantic"].denominator == 24
    assert res_a.metrics["hit_at_10.metadata"].numerator == 1
    assert res_a.metrics["hit_at_10.metadata"].denominator == 24
    assert res_a.metrics["paired_lift.semantic_minus_metadata"].numerator == 0
    assert res_a.metrics["paired_lift.semantic_minus_metadata"].denominator == 24
    for fam in FAMILIES:
        assert res_a.metrics[f"family_hit_at_10.semantic.{fam.lower()}"].denominator == 6

    # Failed / omitted / non-finite / out-of-top-10 candidates count 0.
    bad_candidates = [
        _candidate(coverage_status="FAILED"),
        _candidate(window_id="w1", score_status="NON_FINITE"),
        _candidate(window_id="w2", rank=11),
        _candidate(window_id="w3", rank=True),
    ]
    gold = [_gold_event("u1"), _gold_event("u2")]
    res_bad = _eval(_eval_queries(), [_judgment("q0", "w0"), _judgment("q0", "w1"), _judgment("q0", "w2"), _judgment("q0", "w3")], candidates=bad_candidates, gold=gold)
    assert res_bad.per_query["q0"]["semantic"] == 0
    assert res_bad.metrics["hit_at_10.semantic"].denominator == 24

    # Negative or boolean coverage counts rejected.
    with pytest.raises(ValueError, match="coverage"):
        _eval(_eval_queries(), judgments_a, coverage={"planned": 2, "succeeded": 3, "failed": -1})
    with pytest.raises(ValueError, match="coverage"):
        _eval(_eval_queries(), judgments_a, coverage={"planned": True, "succeeded": 1})


def test_empty_absent_population_and_historical_serialization_and_evidence_classes():
    # Empty absent population emits None denominator and NOT_RUN (never denominator 1).
    res = _eval(_eval_queries(include_absent=False), [_judgment()], validity="VALID")
    for metric_id in ("absent_query_diagnostic.metadata", "absent_query_diagnostic.semantic"):
        assert res.metrics[metric_id].denominator is None
        assert res.metrics[metric_id].benchmark_status == "NOT_RUN"
        assert res.metrics[metric_id].validity == "NOT_RUN"

    # Historical serialization: agreed pair omits adjudicated_grade and adjudication_ref and passes schema.
    for ev_class in CANONICAL_EVIDENCE:
        built = build_gold_events(
            [_gold_event("u1", grade=2, evidence_class=ev_class), _gold_event("u2", grade=2, evidence_class=ev_class)],
            _built_queries(),
            "gold-v1",
        )
        for row in built:
            assert list(GOLD_VALIDATOR.iter_errors(row)) == []
            assert "adjudicated_grade" not in row["payload"]
            assert "adjudication_ref" not in row["payload"]
            assert row["payload"]["evidence_class"] == ev_class

    # Adjudicated grade=2 must NOT upgrade evidence_class (e.g. EDITORIAL_INFERENCE stays EDITORIAL_INFERENCE).
    upgraded = build_gold_events(
        [
            _gold_event("u1", grade=0, adjudicated_grade=2, adjudication_ref="adj-ev-1", evidence_class="EDITORIAL_INFERENCE"),
            _gold_event("u2", grade=1, adjudicated_grade=2, adjudication_ref="adj-ev-1", evidence_class="EDITORIAL_INFERENCE"),
        ],
        _built_queries(),
        "gold-v1",
    )
    assert all(row["payload"]["evidence_class"] == "EDITORIAL_INFERENCE" for row in upgraded)
    with pytest.raises(ValueError, match="GOLD_EVIDENCE_CLASS_NOT_CANONICAL"):
        _resolve_gold_events([_gold_event("u1", evidence_class="NOT_OBSERVED"), _gold_event("u2", evidence_class="NOT_OBSERVED")])
