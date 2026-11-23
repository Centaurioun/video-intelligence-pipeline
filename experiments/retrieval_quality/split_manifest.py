"""Deterministic split assignments with random opaque review IDs and closure proofs.

The partition is stable for a fixed input and seed. Opaque identifiers are
random per materialization; raw item/relation identifiers are returned only in
the separate restricted local crosswalk, never in the review manifest.
"""
from __future__ import annotations

import hashlib
import json
import secrets
from typing import Any, Mapping, Sequence

_SCHEMA = "vip.retrieval_quality.split_manifest.v1"


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _opaque() -> str:
    return secrets.token_hex(16)


def _validate_group_rows(rows: Sequence[Mapping[str, Any]], kind: str) -> list[dict[str, Any]]:
    if not rows:
        raise ValueError(f"{kind} groups must not be empty")
    seen, normalized = set(), []
    for row in rows:
        if not isinstance(row, Mapping) or not row.get("item_id") or not row.get("relation_ids"):
            raise ValueError(f"{kind} relationship evidence is incomplete")
        if row.get("relationships_complete") is not True:
            raise ValueError(f"unresolved {kind} relationship evidence")
        item = str(row["item_id"])
        if item in seen:
            raise ValueError(f"duplicate {kind} item_id")
        seen.add(item)
        rels = row["relation_ids"]
        if not isinstance(rels, list) or any(not isinstance(x, str) or not x for x in rels):
            raise ValueError(f"invalid {kind} relation_ids")
        normalized.append({"item_id": item, "relation_ids": sorted(set(rels))})
    return normalized


def _components(rows: list[dict[str, Any]]) -> list[list[str]]:
    parents = {row["item_id"]: row["item_id"] for row in rows}
    relation_members: dict[str, list[str]] = {}

    def find(item):
        while parents[item] != item:
            parents[item] = parents[parents[item]]
            item = parents[item]
        return item

    def union(left, right):
        a, b = find(left), find(right)
        if a != b:
            parents[max(a, b)] = min(a, b)

    for row in rows:
        for relation in row["relation_ids"]:
            relation_members.setdefault(relation, []).append(row["item_id"])
    for members in relation_members.values():
        for item in members[1:]:
            union(members[0], item)
    groups: dict[str, list[str]] = {}
    for item in sorted(parents):
        groups.setdefault(find(item), []).append(item)
    return list(groups.values())


def _build_section(rows: list[dict[str, Any]], *, seed: int, kind: str):
    components = _components(rows)
    components.sort(key=lambda group: _digest({"seed": seed, "kind": kind, "members": sorted(group)}))
    target = max(1, round(len(rows) * 0.7)) if len(rows) > 1 else 1
    assigned, component_ids = {}, {}
    development_count = 0
    for members in components:
        split = "development" if development_count < target else "holdout"
        if split == "development":
            development_count += len(members)
        opaque_group = _opaque()
        for item in members:
            assigned[item] = split
            component_ids[item] = opaque_group
    item_ids = {row["item_id"]: _opaque() for row in rows}
    relation_ids: dict[str, str] = {}
    proofs = []
    for row in rows:
        for relation in row["relation_ids"]:
            relation_ids.setdefault(relation, _opaque())
    for opaque_relation, relation in sorted((opaque, raw) for raw, opaque in relation_ids.items()):
        members = sorted(row["item_id"] for row in rows if relation in row["relation_ids"])
        proofs.append({"relation_id": opaque_relation, "member_item_ids": sorted(item_ids[x] for x in members)})
    assignments = [{"item_id": item_ids[row["item_id"]], "group_id": component_ids[row["item_id"]], "split": assigned[row["item_id"]]} for row in rows]
    assignments.sort(key=lambda row: row["item_id"])
    proof = {"assignments": assignments, "relationships": proofs}
    return proof, {row["item_id"]: item_ids[row["item_id"]] for row in rows}, relation_ids


def build_split_bundle(source_groups, query_groups, *, seed: int) -> tuple[dict[str, object], dict[str, object]]:
    """Return (safe manifest, restricted crosswalk); never publish the crosswalk."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    sources = _validate_group_rows(source_groups, "source")
    queries = _validate_group_rows(query_groups, "query")
    source_proof, source_items, source_relations = _build_section(sources, seed=seed, kind="source")
    query_proof, query_items, query_relations = _build_section(queries, seed=seed, kind="query")
    source_splits = {row["split"] for row in source_proof["assignments"]}
    query_splits = {row["split"] for row in query_proof["assignments"]}
    record: dict[str, object] = {
        "schema": _SCHEMA, "seed": seed,
        "sources": source_proof["assignments"], "queries": query_proof["assignments"],
        "source_relationships": source_proof["relationships"], "query_family_relationships": query_proof["relationships"],
        "source_relationship_evidence_digest": _digest(source_proof["relationships"]),
        "query_family_evidence_digest": _digest(query_proof["relationships"]),
        "independent_holdout_available": len(source_splits) == 2 and len(query_splits) == 2,
    }
    record["digest"] = _digest(record)
    crosswalk = {
        "sources": source_items, "queries": query_items,
        "source_relationships": source_relations, "query_families": query_relations,
        "handling": "LOCAL_ONLY_DO_NOT_PUBLISH",
    }
    validate_split_manifest(record)
    return record, crosswalk


def build_split_manifest(source_groups, query_groups, *, seed: int) -> dict[str, object]:
    """Return only the safe manifest; use build_split_bundle for local crosswalk."""
    return build_split_bundle(source_groups, query_groups, seed=seed)[0]


def _assignment_maps(assignments, section):
    if not isinstance(assignments, list) or not assignments:
        raise ValueError(f"{section} assignments are empty")
    ids, group_by_id, split_by_id = set(), {}, {}
    for row in assignments:
        if not isinstance(row, Mapping) or set(row) != {"group_id", "item_id", "split"} or row["split"] not in {"development", "holdout"}:
            raise ValueError(f"invalid {section} assignment")
        if not isinstance(row["item_id"], str) or len(row["item_id"]) != 32 or any(c not in "0123456789abcdef" for c in row["item_id"]):
            raise ValueError(f"invalid opaque {section} item ID")
        if not isinstance(row["group_id"], str) or len(row["group_id"]) != 32 or any(c not in "0123456789abcdef" for c in row["group_id"]):
            raise ValueError(f"invalid opaque {section} group ID")
        if row["item_id"] in ids:
            raise ValueError(f"duplicate {section} item")
        ids.add(row["item_id"]); group_by_id[row["item_id"]] = row["group_id"]; split_by_id[row["item_id"]] = row["split"]
    return ids, group_by_id, split_by_id


def _root_finder(ids):
    parent = {item: item for item in ids}

    def find(item):
        while parent[item] != item:
            parent[item] = parent[parent[item]]; item = parent[item]
        return item

    return parent, find


def _join_relationship_members(relationships, ids, parent, find, section):
    if not isinstance(relationships, list):
        raise ValueError(f"{section} relationship proof is missing")
    for edge in relationships:
        if not isinstance(edge, Mapping) or set(edge) != {"relation_id", "member_item_ids"}:
            raise ValueError(f"invalid {section} relationship proof")
        relation_id, members = edge["relation_id"], edge["member_item_ids"]
        if not isinstance(relation_id, str) or len(relation_id) != 32 or any(c not in "0123456789abcdef" for c in relation_id):
            raise ValueError(f"invalid opaque {section} relationship ID")
        if not isinstance(members, list) or not members or any(x not in ids for x in members) or len(set(members)) != len(members):
            raise ValueError(f"invalid {section} relationship members")
        anchor = members[0]
        for member in members[1:]:
            if find(anchor) != find(member):
                parent[max(find(anchor), find(member))] = min(find(anchor), find(member))


def _validate_component_assignments(ids, group_by_id, split_by_id, find, section):
    components: dict[str, set[str]] = {}
    for item in ids:
        components.setdefault(find(item), set()).add(item)
    component_group_ids = set()
    for members in components.values():
        groups = {group_by_id[item] for item in members}
        splits = {split_by_id[item] for item in members}
        if len(groups) != 1 or len(splits) != 1:
            raise ValueError(f"leakage across {section} relationship component")
        gid = next(iter(groups))
        if gid in component_group_ids:
            raise ValueError(f"distinct {section} components share group ID")
        component_group_ids.add(gid)
    return split_by_id


def _validate_section(assignments, relationships, section: str):
    ids, group_by_id, split_by_id = _assignment_maps(assignments, section)
    parent, find = _root_finder(ids)
    _join_relationship_members(relationships, ids, parent, find, section)
    return _validate_component_assignments(ids, group_by_id, split_by_id, find, section)


def validate_split_manifest(record: Mapping[str, Any]) -> None:
    if not isinstance(record, Mapping) or record.get("schema") != _SCHEMA:
        raise ValueError("split manifest schema mismatch")
    if not isinstance(record.get("seed"), int) or isinstance(record.get("seed"), bool):
        raise ValueError("split seed must be an integer")
    if record.get("digest") != _digest({k: v for k, v in record.items() if k != "digest"}):
        raise ValueError("split manifest digest mismatch")
    for field in ("source_relationship_evidence_digest", "query_family_evidence_digest"):
        value = record.get(field)
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError(f"{field} must be a SHA-256 digest")
    if _digest(record["source_relationships"]) != record["source_relationship_evidence_digest"]:
        raise ValueError("source relationship evidence digest mismatch")
    if _digest(record["query_family_relationships"]) != record["query_family_evidence_digest"]:
        raise ValueError("query family evidence digest mismatch")
    source_splits = _validate_section(record.get("sources"), record.get("source_relationships"), "source")
    query_splits = _validate_section(record.get("queries"), record.get("query_family_relationships"), "query")
    expected = len(set(source_splits.values())) == 2 and len(set(query_splits.values())) == 2
    if record.get("independent_holdout_available") is not expected:
        raise ValueError("independent holdout availability does not match assignments")
