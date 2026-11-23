import copy
import hashlib
import json

import pytest

from experiments.retrieval_quality.split_manifest import build_split_manifest, validate_split_manifest


def groups(prefix, n, *, relation=None):
    return [{"item_id": f"{prefix}{i}", "relation_ids": [f"{prefix}-group-{i}" if relation is None else relation(i)], "relationships_complete": True} for i in range(n)]


def _opaque(kind, item):
    return hashlib.sha256(json.dumps({"kind": kind, "id": item}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def test_split_is_deterministic_and_groups_related_sources_and_paraphrases():
    sources = groups("s", 8, relation=lambda i: "session-a" if i in (0, 1) else f"session-{i}")
    queries = groups("q", 8, relation=lambda i: "family-a" if i in (2, 3) else f"family-{i}")
    a = build_split_manifest(sources, queries, seed=17)
    assert a == build_split_manifest(sources, queries, seed=17)
    for rows in (a["sources"], a["queries"]):
        assert all(len({row["split"] for row in rows if row["group_id"] == gid}) == 1 for gid in {row["group_id"] for row in rows})
        assert all(len(row["item_id"]) == 64 for row in rows)
    source_by_item = {row["item_id"]: row for row in a["sources"]}
    assert source_by_item[_opaque("source-item", "s0")]["group_id"] == source_by_item[_opaque("source-item", "s1")]["group_id"]
    query_by_item = {row["item_id"]: row for row in a["queries"]}
    assert query_by_item[_opaque("query-item", "q2")]["group_id"] == query_by_item[_opaque("query-item", "q3")]["group_id"]
    validate_split_manifest(a)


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


def test_transitive_source_relations_form_one_indivisible_component():
    source_rows = [
        {"item_id": "a", "relation_ids": ["duplicate-ab"], "relationships_complete": True},
        {"item_id": "b", "relation_ids": ["duplicate-ab", "session-bc"], "relationships_complete": True},
        {"item_id": "c", "relation_ids": ["session-bc"], "relationships_complete": True},
        {"item_id": "d", "relation_ids": ["session-d"], "relationships_complete": True},
    ]
    record = build_split_manifest(source_rows, groups("q", 4), seed=3)
    by_item = {row["item_id"]: row for row in record["sources"]}
    linked = [by_item[_opaque("source-item", item)] for item in ("a", "b", "c")]
    assert len({row["group_id"] for row in linked}) == 1
    assert len({row["split"] for row in linked}) == 1
