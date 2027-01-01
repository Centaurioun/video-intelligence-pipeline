import copy
import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

from experiments.retrieval_quality.split_manifest import (
    build_split_bundle,
    build_split_manifest,
    validate_split_manifest,
)

_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "schemas"
    / "retrieval_quality"
    / "split_manifest_v1.schema.json"
)
_SCHEMA = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
_SCHEMA_VALIDATOR = jsonschema.Draft202012Validator(_SCHEMA)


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
    import experiments.retrieval_quality.split_manifest as split_module

    tokens = iter(["a" * 32, "b" * 32, "f" * 32, "0" * 32, "c" * 32, "d" * 32, "e" * 32])
    monkeypatch.setattr(split_module.secrets, "token_hex", lambda _size: next(tokens))
    sources = [{"item_id": "source", "relation_ids": ["raw-alpha", "raw-zeta"], "relationships_complete": True}]
    manifest, crosswalk = build_split_bundle(sources, groups("q", 1), seed=7)
    opaque = [row["relation_id"] for row in manifest["source_relationships"]]
    assert opaque == sorted(opaque)
    assert set(crosswalk["source_relationships"]) == {"raw-alpha", "raw-zeta"}


def test_skewed_two_component_fixture_reserves_holdout_across_all_seeds():
    sources = groups("s", 10, relation=lambda i: "small-component" if i < 2 else "large-component")
    queries = groups("q", 10, relation=lambda i: "q-small" if i < 2 else "q-large")
    for seed in range(20):
        manifest, crosswalk = build_split_bundle(sources, queries, seed=seed)
        assert manifest["independent_holdout_available"] is True
        source_splits = {row["split"] for row in manifest["sources"]}
        query_splits = {row["split"] for row in manifest["queries"]}
        assert source_splits == {"development", "holdout"}
        assert query_splits == {"development", "holdout"}
        source_by_id = {row["item_id"]: row["split"] for row in manifest["sources"]}
        small_splits = {source_by_id[crosswalk["sources"][f"s{i}"]] for i in range(2)}
        large_splits = {source_by_id[crosswalk["sources"][f"s{i}"]] for i in range(2, 10)}
        assert len(small_splits) == 1
        assert len(large_splits) == 1
        assert small_splits != large_splits
        validate_split_manifest(manifest)
        _SCHEMA_VALIDATOR.validate(manifest)


def test_single_component_fixture_falls_back_to_development_only():
    sources = groups("s", 5, relation=lambda _i: "single-source-component")
    queries = groups("q", 4)
    manifest = build_split_manifest(sources, queries, seed=11)
    assert manifest["independent_holdout_available"] is False
    assert {row["split"] for row in manifest["sources"]} == {"development"}
    validate_split_manifest(manifest)
    _SCHEMA_VALIDATOR.validate(manifest)


def test_empty_partial_and_duplicate_relationship_proofs_fail_closed():
    sources = groups("s", 4, relation=lambda i: "pair-a" if i < 2 else f"solo-{i}")
    queries = groups("q", 4)
    base = build_split_manifest(sources, queries, seed=5)

    empty_sources = copy.deepcopy(base)
    empty_sources["source_relationships"] = []
    for idx, row in enumerate(empty_sources["sources"]):
        row["group_id"] = f"{idx:032x}"
    _refresh(empty_sources)
    with pytest.raises(ValueError, match="relationship proof is missing"):
        validate_split_manifest(empty_sources)

    empty_queries = copy.deepcopy(base)
    empty_queries["query_family_relationships"] = []
    for idx, row in enumerate(empty_queries["queries"]):
        row["group_id"] = f"{idx:032x}"
    _refresh(empty_queries)
    with pytest.raises(ValueError, match="relationship proof is missing"):
        validate_split_manifest(empty_queries)

    partial = copy.deepcopy(base)
    for edge in partial["source_relationships"]:
        if len(edge["member_item_ids"]) == 2:
            edge["member_item_ids"] = edge["member_item_ids"][:1]
            break
    _refresh(partial)
    with pytest.raises(ValueError, match="does not cover all assigned items"):
        validate_split_manifest(partial)

    duplicate = copy.deepcopy(base)
    duplicate["source_relationships"].append(copy.deepcopy(duplicate["source_relationships"][0]))
    _refresh(duplicate)
    with pytest.raises(ValueError, match="duplicate source relationship ID"):
        validate_split_manifest(duplicate)


def test_split_manifest_v1_schema_rejects_empty_relationship_arrays():
    manifest = build_split_manifest(groups("s", 4), groups("q", 4), seed=2)
    _SCHEMA_VALIDATOR.validate(manifest)

    for field in ("source_relationships", "query_family_relationships"):
        tampered = copy.deepcopy(manifest)
        tampered[field] = []
        _refresh(tampered)
        with pytest.raises(jsonschema.ValidationError):
            _SCHEMA_VALIDATOR.validate(tampered)
