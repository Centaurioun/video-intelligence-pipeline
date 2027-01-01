import copy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

import experiments.retrieval_quality.split_manifest as split_module
from experiments.retrieval_quality.split_manifest import (
    build_split_bundle,
    build_split_manifest,
    validate_split_manifest,
)


def groups(prefix, n, *, relation=None):
    return [{"item_id": f"{prefix}{i}", "relation_ids": [f"{prefix}-group-{i}" if relation is None else relation(i)], "relationships_complete": True} for i in range(n)]


def _refresh(record):
    for field, proof in (("source_relationship_evidence_digest", "source_relationships"), ("query_family_evidence_digest", "query_family_relationships")):
        record[field] = hashlib.sha256(json.dumps(record[proof], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    record["digest"] = hashlib.sha256(json.dumps({k: v for k, v in record.items() if k != "digest"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def test_split_assignment_is_seed_deterministic_but_review_ids_are_random_opaque():
    sources = groups("s", 8, relation=lambda i: "session-a" if i in (0, 1) else f"session-{i}")
    queries = groups("q", 8, relation=lambda i: "family-a" if i in (2, 3) else f"family-{i}")
    first, crosswalk_a = build_split_bundle(sources, queries, seed=17)
    second, crosswalk_b = build_split_bundle(sources, queries, seed=17)
    def assignments(manifest, crosswalk, section):
        return {raw: next(row["split"] for row in manifest[section] if row["item_id"] == opaque) for raw, opaque in crosswalk[section].items()}
    assert assignments(first, crosswalk_a, "sources") == assignments(second, crosswalk_b, "sources")
    assert assignments(first, crosswalk_a, "queries") == assignments(second, crosswalk_b, "queries")
    assert crosswalk_a["handling"] == "LOCAL_ONLY_DO_NOT_PUBLISH"
    assert first["sources"][0]["item_id"] != second["sources"][0]["item_id"]
    serialized = json.dumps(first)
    assert not any(row["item_id"] in serialized for row in sources + queries)
    source_assign = assignments(first, crosswalk_a, "sources")
    query_assign = assignments(first, crosswalk_a, "queries")
    assert source_assign["s0"] == source_assign["s1"]
    assert query_assign["q2"] == query_assign["q3"]
    validate_split_manifest(first)


def test_unresolved_duplicate_and_tampered_split_fail_closed():
    sources, queries = groups("s", 3), groups("q", 3)
    bad = copy.deepcopy(sources); bad[0]["relationships_complete"] = False
    with pytest.raises(ValueError, match="unresolved"):
        build_split_manifest(bad, queries, seed=1)
    with pytest.raises(ValueError, match="duplicate"):
        build_split_manifest(sources + [dict(sources[0])], queries, seed=1)
    record = build_split_manifest(sources, queries, seed=1)
    record["sources"][0]["split"] = "holdout" if record["sources"][0]["split"] == "development" else "development"
    with pytest.raises(ValueError, match="digest"):
        validate_split_manifest(record)


def test_relation_proof_detects_cross_split_edges_even_with_recomputed_digests():
    sources = groups("s", 8, relation=lambda i: "shared-session" if i in (0, 7) else f"session-{i}")
    queries = groups("q", 8)
    record, crosswalk = build_split_bundle(sources, queries, seed=8)
    item_ids = {raw: opaque for raw, opaque in crosswalk["sources"].items()}
    left, right = item_ids["s0"], item_ids["s7"]
    rows = {row["item_id"]: row for row in record["sources"]}
    # Force a related pair to cross, then recompute ordinary digests to ensure
    # the closure validator—not only checksum comparison—rejects it.
    rows[right]["split"] = "holdout" if rows[left]["split"] == "development" else "development"
    _refresh(record)
    with pytest.raises(ValueError, match="relationship component"):
        validate_split_manifest(record)


def test_transitive_source_relations_and_false_holdout_claim_fail_closed():
    source_rows = [
        {"item_id": "a", "relation_ids": ["duplicate-ab"], "relationships_complete": True},
        {"item_id": "b", "relation_ids": ["duplicate-ab", "session-bc"], "relationships_complete": True},
        {"item_id": "c", "relation_ids": ["session-bc"], "relationships_complete": True},
        {"item_id": "d", "relation_ids": ["session-d"], "relationships_complete": True},
    ]
    record, crosswalk = build_split_bundle(source_rows, groups("q", 4), seed=3)
    linked = [crosswalk["sources"][item] for item in ("a", "b", "c")]
    rows = {row["item_id"]: row for row in record["sources"]}
    assert len({rows[item]["group_id"] for item in linked}) == 1
    assert len({rows[item]["split"] for item in linked}) == 1
    all_development = copy.deepcopy(record)
    for section in ("sources", "queries"):
        for row in all_development[section]: row["split"] = "development"
    all_development["independent_holdout_available"] = True
    _refresh(all_development)
    with pytest.raises(ValueError, match="availability"):
        validate_split_manifest(all_development)


def test_published_relationship_order_uses_opaque_ids_not_raw_relation_sort(monkeypatch):
    tokens = iter(["a" * 32, "b" * 32, "f" * 32, "0" * 32, "c" * 32, "d" * 32, "e" * 32])
    monkeypatch.setattr(split_module.secrets, "token_hex", lambda _size: next(tokens))
    sources = [{"item_id": "source", "relation_ids": ["raw-alpha", "raw-zeta"], "relationships_complete": True}]
    manifest, crosswalk = build_split_bundle(sources, groups("q", 1), seed=7)
    opaque = [row["relation_id"] for row in manifest["source_relationships"]]
    assert opaque == sorted(opaque)
    assert set(crosswalk["source_relationships"]) == {"raw-alpha", "raw-zeta"}


def _raw_assignments(manifest, crosswalk, section):
    by_opaque = {row["item_id"]: row["split"] for row in manifest[section]}
    return {raw: by_opaque[opaque] for raw, opaque in crosswalk[section].items()}


def _two_plus_eight_groups(prefix):
    return groups(prefix, 10, relation=lambda i: f"{prefix}-small" if i < 2 else f"{prefix}-large")


def test_skewed_two_plus_eight_components_always_allocate_80_20_across_20_seeds():
    sources = _two_plus_eight_groups("s")
    queries = _two_plus_eight_groups("q")
    for seed in range(20):
        first, crosswalk_a = build_split_bundle(sources, queries, seed=seed)
        second, crosswalk_b = build_split_bundle(sources, queries, seed=seed)
        assert first["schema"] == "vip.retrieval_quality.split_manifest.v2"
        assert first["independent_holdout_available"] is True
        source_splits = _raw_assignments(first, crosswalk_a, "sources")
        query_splits = _raw_assignments(first, crosswalk_a, "queries")
        assert source_splits == _raw_assignments(second, crosswalk_b, "sources")
        assert query_splits == _raw_assignments(second, crosswalk_b, "queries")
        assert sum(split == "development" for split in source_splits.values()) == 8
        assert sum(split == "holdout" for split in source_splits.values()) == 2
        assert sum(split == "development" for split in query_splits.values()) == 8
        assert sum(split == "holdout" for split in query_splits.values()) == 2
        assert {source_splits[f"s{i}"] for i in range(2)} == {"holdout"}
        assert {source_splits[f"s{i}"] for i in range(2, 10)} == {"development"}
        validate_split_manifest(first)


def test_single_component_fixture_assigns_all_development_and_no_holdout():
    sources = groups("s", 5, relation=lambda _i: "only-source-component")
    queries = groups("q", 3, relation=lambda _i: "only-query-component")
    manifest = build_split_manifest(sources, queries, seed=4)
    assert manifest["independent_holdout_available"] is False
    assert all(row["split"] == "development" for row in manifest["sources"])
    assert all(row["split"] == "development" for row in manifest["queries"])
    validate_split_manifest(manifest)


def test_tie_breaking_follows_component_digest_order():
    sources = groups("s", 10, relation=lambda i: "comp-a" if i < 5 else "comp-b")
    queries = groups("q", 10, relation=lambda i: "q-0" if i < 3 else ("q-1" if i < 6 else "q-2"))
    for seed in range(10):
        manifest, crosswalk = build_split_bundle(sources, queries, seed=seed)
        source_splits = _raw_assignments(manifest, crosswalk, "sources")
        comp_a_digest = split_module._digest({"seed": seed, "kind": "source", "members": [f"s{i}" for i in range(5)]})
        comp_b_digest = split_module._digest({"seed": seed, "kind": "source", "members": [f"s{i}" for i in range(5, 10)]})
        expected_dev = "s0" if comp_a_digest < comp_b_digest else "s5"
        expected_holdout = "s5" if expected_dev == "s0" else "s0"
        assert source_splits[expected_dev] == "development"
        assert source_splits[expected_holdout] == "holdout"

        query_splits = _raw_assignments(manifest, crosswalk, "queries")
        q0_digest = split_module._digest({"seed": seed, "kind": "query", "members": [f"q{i}" for i in range(3)]})
        q1_digest = split_module._digest({"seed": seed, "kind": "query", "members": [f"q{i}" for i in range(3, 6)]})
        assert query_splits["q6"] == "development"
        assert query_splits["q0"] == ("development" if q0_digest < q1_digest else "holdout")
        assert query_splits["q3"] == ("holdout" if q0_digest < q1_digest else "development")


def test_large_component_count_uses_deterministic_reserve_greedy_fallback():
    uniform_sources = groups("s", 70)
    skewed_queries = groups("q", 269, relation=lambda i: "q-giant" if i < 200 else f"q-unit-{i}")
    first, crosswalk_a = build_split_bundle(uniform_sources, skewed_queries, seed=11)
    second, crosswalk_b = build_split_bundle(uniform_sources, skewed_queries, seed=11)
    source_splits = _raw_assignments(first, crosswalk_a, "sources")
    query_splits = _raw_assignments(first, crosswalk_a, "queries")
    assert source_splits == _raw_assignments(second, crosswalk_b, "sources")
    assert query_splits == _raw_assignments(second, crosswalk_b, "queries")
    assert sum(split == "development" for split in source_splits.values()) == 49
    assert sum(split == "holdout" for split in source_splits.values()) == 21
    assert sum(split == "development" for split in query_splits.values()) == 200
    assert sum(split == "holdout" for split in query_splits.values()) == 69
    assert first["independent_holdout_available"] is True
    validate_split_manifest(first)


def test_split_manifest_v2_schema_validates_output_and_rejects_empty_relationships():
    schema_root = Path(__file__).resolve().parents[2] / "schemas/retrieval_quality"
    v2_schema = json.loads((schema_root / "split_manifest_v2.schema.json").read_text(encoding="utf-8"))
    v1_schema = json.loads((schema_root / "split_manifest_v1.schema.json").read_text(encoding="utf-8"))
    assert v1_schema["properties"]["schema"]["const"] == "vip.retrieval_quality.split_manifest.v1"

    manifest = build_split_manifest(_two_plus_eight_groups("s"), _two_plus_eight_groups("q"), seed=5)
    validator = jsonschema.Draft202012Validator(v2_schema)
    validator.validate(manifest)

    for rel_field in ("source_relationships", "query_family_relationships"):
        empty_rel = copy.deepcopy(manifest)
        empty_rel[rel_field] = []
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(empty_rel)

    bad_policy = copy.deepcopy(manifest)
    bad_policy["allocation_policy"] = {"target_development_ratio": 0.5}
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(bad_policy)

    v1_tagged = copy.deepcopy(manifest)
    v1_tagged["schema"] = "vip.retrieval_quality.split_manifest.v1"
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(v1_tagged)


def test_validate_split_manifest_rejects_empty_partial_and_duplicate_relationships_with_recomputed_digests():
    manifest = build_split_manifest(groups("s", 4), groups("q", 4), seed=9)

    for rel_field in ("source_relationships", "query_family_relationships"):
        stripped = copy.deepcopy(manifest)
        stripped[rel_field] = []
        _refresh(stripped)
        with pytest.raises(ValueError, match="must not be empty"):
            validate_split_manifest(stripped)

    partial = copy.deepcopy(manifest)
    partial["source_relationships"] = partial["source_relationships"][:-1]
    _refresh(partial)
    with pytest.raises(ValueError, match="cover all assigned items"):
        validate_split_manifest(partial)

    duplicate_rel = copy.deepcopy(manifest)
    duplicate_rel["query_family_relationships"].append(copy.deepcopy(duplicate_rel["query_family_relationships"][0]))
    _refresh(duplicate_rel)
    with pytest.raises(ValueError, match="duplicate query relation_id"):
        validate_split_manifest(duplicate_rel)

    tampered_policy = copy.deepcopy(manifest)
    tampered_policy["allocation_policy"]["target_development_ratio"] = 0.5
    _refresh(tampered_policy)
    with pytest.raises(ValueError, match="allocation_policy"):
        validate_split_manifest(tampered_policy)

    v1_record = copy.deepcopy(manifest)
    v1_record["schema"] = "vip.retrieval_quality.split_manifest.v1"
    _refresh(v1_record)
    with pytest.raises(ValueError, match="schema mismatch"):
        validate_split_manifest(v1_record)
