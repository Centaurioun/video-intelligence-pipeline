import pytest
from gate0.labels import build_gold_events, build_queries, label_version_digest, ranking_inputs
from gate0.split import freeze_relation_split, relation_components

def test_transitive_relation_components_are_source_disjoint_and_deterministic():
    edges = [("r3", "r2"), ("r1", "r2"), ("r5", "r6")]
    components = relation_components(["r1", "r2", "r3", "r4", "r5", "r6"], edges)
    assert components == (("r1", "r2", "r3"), ("r4",), ("r5", "r6"))
    manifest = freeze_relation_split(["r1", "r2", "r3", "r4", "r5", "r6"], edges, "a" * 64, evaluation_components=("r1",), development_components=("r4", "r5"))
    assert {row["payload"]["allocation"] for row in manifest} == {"DEVELOPMENT", "EVALUATION"}
    assert all(row["payload"]["leakage_status"] == "VALID" for row in manifest)

def test_split_rejects_cross_split_relation_after_freeze():
    with pytest.raises(ValueError, match="LEAKAGE_DETECTED"):
        freeze_relation_split(["r1", "r2"], [("r1", "r2")], "b" * 64, evaluation_components=("r1",), development_components=("r2",))

def test_queries_have_exact_32_evaluation_and_8_development_cardinality():
    specs = [(f"q{i}", f"query {i}", ("APPEARANCE", "POSITIVE")) for i in range(24)] + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)] + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    split_by_id = {f"q{i}": "EVALUATION" for i in range(24)} | {f"a{i}": "EVALUATION" for i in range(8)} | {f"d{i}": "DEVELOPMENT" for i in range(8)}
    rows = build_queries(specs, split_by_id, query_version="q-v1")
    assert len(rows) == 40
    assert sum(row["payload"]["split"] == "EVALUATION" for row in rows) == 32
    assert sum(row["payload"]["split"] == "DEVELOPMENT" for row in rows) == 8
    assert sum(row["payload"]["presence"] == "POSITIVE" and row["payload"]["split"] == "EVALUATION" for row in rows) == 24

def test_gold_join_is_typed_and_ranking_inputs_are_blinded():
    specs = [(f"q{i}", f"query {i}", ("APPEARANCE", "POSITIVE")) for i in range(24)] + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)] + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    queries = build_queries(specs, {**{f"q{i}": "EVALUATION" for i in range(24)}, **{f"a{i}": "EVALUATION" for i in range(8)}, **{f"d{i}": "DEVELOPMENT" for i in range(8)}}, "q-v1")
    gold = build_gold_events([{"query_id": "q0", "revision_id": "r1", "reviewer_id": "u1", "grade": 2, "rationale": "visible", "evidence_class": "VISUALLY_OBSERVED", "stream_index": 0, "start": (0, 1), "end": (1, 1)}, {"query_id": "q0", "revision_id": "r1", "reviewer_id": "u2", "grade": 2, "rationale": "visible", "evidence_class": "VISUALLY_OBSERVED", "stream_index": 0, "start": (0, 1), "end": (1, 1)}], queries, "gold-v1")
    assert gold[0]["payload"]["query_id"] == "q0"
    assert "gold_events" not in ranking_inputs(queries)
    with pytest.raises(ValueError, match="reviewer"):
        build_gold_events([{"query_id": "q0", "revision_id": "r1", "grade": 2}], queries, "gold-v1")

def test_label_version_changes_when_query_or_gold_changes():
    assert label_version_digest([{"query_id": "q1", "text": "a"}]) != label_version_digest([{"query_id": "q1", "text": "b"}])


def _full_queries():
    specs = [(f"q{i}", f"query {i}", ("APPEARANCE", "POSITIVE")) for i in range(24)] + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)] + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    split = {**{f"q{i}": "EVALUATION" for i in range(24)}, **{f"a{i}": "EVALUATION" for i in range(8)}, **{f"d{i}": "DEVELOPMENT" for i in range(8)}}
    return build_queries(specs, split, "q-v1")

def test_post_freeze_cross_split_relation_invalidates_without_mutating_version():
    from gate0.split import validate_post_freeze_relations
    rows = freeze_relation_split(["r1", "r2", "r3"], [("r1", "r2")], "c" * 64, evaluation_components=("r1",), development_components=("r3",))
    members = {row["payload"]["relation_component_id"]: ("r1", "r2") if row["payload"]["allocation"] == "EVALUATION" else ("r3",) for row in rows}
    result = validate_post_freeze_relations(rows, members, [("r2", "r3")])
    assert not result.valid and result.requires_new_version and result.split_version == "split-v1"
    assert all(row["payload"]["leakage_status"] == "VALID" for row in rows)

def test_gold_requires_exactly_two_reviewers_per_typed_assertion_and_adjudication():
    queries = _full_queries()
    event = {"query_id": "q0", "revision_id": "r1", "grade": 2, "rationale": "visible", "evidence_class": "VISUALLY_OBSERVED", "stream_index": 0, "start": (0, 1), "end": (1, 1)}
    with pytest.raises(ValueError, match="exactly two"):
        build_gold_events([dict(event, reviewer_id="u1")], queries, "gold-v1")
    with pytest.raises(ValueError, match="agreement|adjudication"):
        build_gold_events([dict(event, reviewer_id="u1"), dict(event, reviewer_id="u2", grade=1)], queries, "gold-v1")
    rows = build_gold_events([dict(event, reviewer_id="u1"), dict(event, reviewer_id="u2")], queries, "gold-v1")
    assert len(rows) == 2

def test_ranking_projection_contains_only_query_execution_fields():
    projected = ranking_inputs(_full_queries())
    assert set(projected) == {"queries"}
    assert set(projected["queries"][0]) == {"query_id", "text", "query_version", "query_version_digest"}
    assert not any(key in projected["queries"][0] for key in ("presence", "family", "split", "gold_events"))
