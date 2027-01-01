"""Deterministic split assignments with random opaque review IDs and closure proofs.

The partition is stable for a fixed input and seed. Opaque identifiers are
random per materialization; raw item/relation identifiers stay in the local
crosswalk and never appear in the review manifest.
"""
from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

_SCHEMA = "vip.retrieval_quality.split_manifest.v2"
_SPLITS = {"development", "holdout"}
_TARGET_DEVELOPMENT_RATIO = 0.7
_EXACT_DP_MAX_COMPONENTS = 64
_EXACT_DP_MAX_WORK = 200_000
_PARTITION_STRATEGY = "size_balanced_dp_with_reserve_greedy_fallback"
_TIE_BREAKING = "component_digest_order"
_ALLOCATION_POLICY = {
    "target_development_ratio": _TARGET_DEVELOPMENT_RATIO,
    "partition_strategy": _PARTITION_STRATEGY,
    "require_both_splits_when_multiple_components": True,
    "tie_breaking": _TIE_BREAKING,
}
_MANIFEST_FIELDS = {
    "schema",
    "seed",
    "allocation_policy",
    "sources",
    "queries",
    "source_relationships",
    "query_family_relationships",
    "source_relationship_evidence_digest",
    "query_family_evidence_digest",
    "independent_holdout_available",
    "digest",
}


def _digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def _opaque() -> str:
    return secrets.token_hex(16)


def _validate_group_row(row, kind, seen):
    item = _group_item_id(row, kind)
    _require_new_item(item, seen, kind)
    relations = _group_relation_ids(row, kind)
    return {"item_id": item, "relation_ids": sorted(set(relations))}


def _group_item_id(row, kind):
    if not isinstance(row, Mapping) or not row.get("item_id") or not row.get("relation_ids"):
        raise ValueError(f"{kind} relationship evidence is incomplete")
    if row.get("relationships_complete") is not True:
        raise ValueError(f"unresolved {kind} relationship evidence")
    return str(row["item_id"])


def _require_new_item(item, seen, kind):
    if item in seen:
        raise ValueError(f"duplicate {kind} item_id")


def _is_valid_seed(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _group_relation_ids(row, kind):
    relations = row["relation_ids"]
    if not isinstance(relations, list) or not relations:
        raise ValueError(f"invalid {kind} relation_ids")
    if any(not isinstance(value, str) or not value for value in relations):
        raise ValueError(f"invalid {kind} relation_ids")
    return relations


def _validate_group_rows(rows: Sequence[Mapping[str, Any]], kind: str) -> list[dict[str, Any]]:
    if not rows:
        raise ValueError(f"{kind} groups must not be empty")
    seen, normalized = set(), []
    for row in rows:
        value = _validate_group_row(row, kind, seen)
        seen.add(value["item_id"])
        normalized.append(value)
    return normalized


class _UnionFind:
    def __init__(self, values):
        self.parent = {value: value for value in values}

    def find(self, value):
        while self.parent[value] != value:
            self.parent[value] = self.parent[self.parent[value]]
            value = self.parent[value]
        return value

    def union(self, left, right):
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            self.parent[max(left_root, right_root)] = min(left_root, right_root)

    def groups(self):
        grouped = {}
        for value in sorted(self.parent):
            grouped.setdefault(self.find(value), []).append(value)
        return list(grouped.values())


def _relation_members(rows):
    members = {}
    for row in rows:
        for relation in row["relation_ids"]:
            members.setdefault(relation, []).append(row["item_id"])
    return members


def _components(rows):
    union_find = _UnionFind(row["item_id"] for row in rows)
    for members in _relation_members(rows).values():
        for item in members[1:]:
            union_find.union(members[0], item)
    return union_find.groups()


def _exact_balanced_subset(sizes: Sequence[int], target: int) -> set[int]:
    count = len(sizes)
    total = sum(sizes)
    dp: dict[int, int] = {0: 0}
    for index, size in enumerate(sizes):
        bit = 1 << (count - 1 - index)
        next_dp = dict(dp)
        for current_sum, mask in dp.items():
            candidate_sum = current_sum + size
            candidate_mask = mask | bit
            if candidate_sum not in next_dp or candidate_mask > next_dp[candidate_sum]:
                next_dp[candidate_sum] = candidate_mask
        dp = next_dp
    _, best_mask = min(
        ((size_sum, mask) for size_sum, mask in dp.items() if 0 < size_sum < total),
        key=lambda item: (abs(item[0] - target), -item[1]),
    )
    return {index for index in range(count) if best_mask & (1 << (count - 1 - index))}


@dataclass
class _GreedyState:
    target: int
    remaining_size: int
    dev_size: int = 0
    dev_count: int = 0
    holdout_count: int = 0


def _should_assign_development(size: int, undecided_after: int, state: _GreedyState) -> bool:
    can_dev = state.holdout_count > 0 or undecided_after > 0
    can_holdout = state.dev_count > 0 or undecided_after > 0
    if not can_holdout:
        return True
    if not can_dev:
        return False
    if state.dev_size + size <= state.target:
        return True
    if state.dev_size >= state.target:
        return False
    dist_if_dev = (state.dev_size + size) - state.target
    best_without = min(state.target, state.dev_size + state.remaining_size)
    return dist_if_dev <= (state.target - best_without)


def _reserve_greedy_subset(sizes: Sequence[int], target: int) -> set[int]:
    count = len(sizes)
    order = sorted(range(count), key=lambda index: (-sizes[index], index))
    dev_indices: set[int] = set()
    state = _GreedyState(target=target, remaining_size=sum(sizes))
    for position, index in enumerate(order):
        size = sizes[index]
        state.remaining_size -= size
        undecided_after = count - position - 1
        if _should_assign_development(size, undecided_after, state):
            dev_indices.add(index)
            state.dev_size += size
            state.dev_count += 1
        else:
            state.holdout_count += 1
    return dev_indices


def _select_development_components(sizes: Sequence[int], target: int) -> set[int]:
    if len(sizes) <= 1:
        return {0}
    if len(sizes) <= _EXACT_DP_MAX_COMPONENTS and len(sizes) * sum(sizes) <= _EXACT_DP_MAX_WORK:
        return _exact_balanced_subset(sizes, target)
    return _reserve_greedy_subset(sizes, target)


def _component_assignments(rows, seed, kind):
    components = _components(rows)
    components.sort(key=lambda group: _digest({"seed": seed, "kind": kind, "members": sorted(group)}))
    sizes = [len(members) for members in components]
    target = round(len(rows) * _TARGET_DEVELOPMENT_RATIO)
    development_indices = _select_development_components(sizes, target)
    assigned, group_ids = {}, {}
    for index, members in enumerate(components):
        allocation = "development" if index in development_indices else "holdout"
        group_id = _opaque()
        for item in members:
            assigned[item] = allocation
            group_ids[item] = group_id
    return assigned, group_ids


def _opaque_mappings(rows):
    item_ids = {row["item_id"]: _opaque() for row in rows}
    relation_ids = {}
    for row in rows:
        for relation in row["relation_ids"]:
            relation_ids.setdefault(relation, _opaque())
    return item_ids, relation_ids


def _relation_proof(rows, item_ids, relation_ids):
    proof = []
    opaque_relations = sorted((opaque, raw) for raw, opaque in relation_ids.items())
    for opaque_relation, relation in opaque_relations:
        members = [item_ids[row["item_id"]] for row in rows if relation in row["relation_ids"]]
        proof.append({"relation_id": opaque_relation, "member_item_ids": sorted(members)})
    return proof


def _assignment_rows(rows, item_ids, group_ids, assigned):
    result = [{"item_id": item_ids[row["item_id"]], "group_id": group_ids[row["item_id"]],
               "split": assigned[row["item_id"]]} for row in rows]
    result.sort(key=lambda row: row["item_id"])
    return result


def _build_section(rows, *, seed: int, kind: str):
    assigned, group_ids = _component_assignments(rows, seed, kind)
    item_ids, relation_ids = _opaque_mappings(rows)
    return ({"assignments": _assignment_rows(rows, item_ids, group_ids, assigned),
             "relationships": _relation_proof(rows, item_ids, relation_ids)},
            {raw: item_ids[raw] for raw in item_ids}, relation_ids)


def build_split_bundle(source_groups, query_groups, *, seed: int) -> tuple[dict[str, object], dict[str, object]]:
    """Return (safe manifest, restricted crosswalk); never publish the crosswalk."""
    if not _is_valid_seed(seed):
        raise ValueError("seed must be an integer")
    sources = _validate_group_rows(source_groups, "source")
    queries = _validate_group_rows(query_groups, "query")
    source_proof, source_items, source_relations = _build_section(sources, seed=seed, kind="source")
    query_proof, query_items, query_relations = _build_section(queries, seed=seed, kind="query")
    source_splits = {row["split"] for row in source_proof["assignments"]}
    query_splits = {row["split"] for row in query_proof["assignments"]}
    record: dict[str, object] = {
        "schema": _SCHEMA, "seed": seed,
        "allocation_policy": dict(_ALLOCATION_POLICY),
        "sources": source_proof["assignments"], "queries": query_proof["assignments"],
        "source_relationships": source_proof["relationships"], "query_family_relationships": query_proof["relationships"],
        "source_relationship_evidence_digest": _digest(source_proof["relationships"]),
        "query_family_evidence_digest": _digest(query_proof["relationships"]),
        "independent_holdout_available": len(source_splits) == 2 and len(query_splits) == 2,
    }
    record["digest"] = _digest(record)
    crosswalk = {"sources": source_items, "queries": query_items,
                 "source_relationships": source_relations, "query_families": query_relations,
                 "handling": "LOCAL_ONLY_DO_NOT_PUBLISH"}
    validate_split_manifest(record)
    return record, crosswalk


def build_split_manifest(source_groups, query_groups, *, seed: int) -> dict[str, object]:
    """Return only the safe manifest; use build_split_bundle for local crosswalk."""
    return build_split_bundle(source_groups, query_groups, seed=seed)[0]


@dataclass
class _SectionValidation:
    section: str
    item_ids: set[str] = field(default_factory=set)
    group_by_item: dict[str, str] = field(default_factory=dict)
    split_by_item: dict[str, str] = field(default_factory=dict)
    union_find: _UnionFind | None = None


def _valid_opaque_id(value):
    return isinstance(value, str) and len(value) == 32 and all(char in "0123456789abcdef" for char in value)


def _validated_assignment(row, section):
    fields = {"group_id", "item_id", "split"}
    _require_assignment_fields(row, fields, section)
    _require_valid_split(row["split"], section)
    if not _valid_opaque_id(row["item_id"]) or not _valid_opaque_id(row["group_id"]):
        raise ValueError(f"invalid opaque {section} ID")
    return row["item_id"], row["group_id"], row["split"]


def _require_assignment_fields(row, fields, section):
    if not isinstance(row, Mapping) or set(row) != fields:
        raise ValueError(f"invalid {section} assignment")


def _require_valid_split(value, section):
    if value not in _SPLITS:
        raise ValueError(f"invalid {section} assignment")


def _assignment_state(assignments, section):
    if not isinstance(assignments, list) or not assignments:
        raise ValueError(f"{section} assignments are empty")
    state = _SectionValidation(section)
    for row in assignments:
        item, group, split = _validated_assignment(row, section)
        if item in state.item_ids:
            raise ValueError(f"duplicate {section} item")
        state.item_ids.add(item)
        state.group_by_item[item] = group
        state.split_by_item[item] = split
    state.union_find = _UnionFind(state.item_ids)
    return state


def _relationship_edge(edge, state):
    expected_fields = {"relation_id", "member_item_ids"}
    _validate_relationship_edge_fields(edge, expected_fields, state.section)
    relation_id, members = edge["relation_id"], edge["member_item_ids"]
    if not _valid_opaque_id(relation_id):
        raise ValueError(f"invalid opaque {state.section} relationship ID")
    _validate_relationship_member_ids(members, state)
    return relation_id, members


def _validate_relationship_edge_fields(edge, expected, section):
    if not isinstance(edge, Mapping) or set(edge) != expected:
        raise ValueError(f"invalid {section} relationship proof")


def _validate_relationship_member_ids(members, state):
    if not isinstance(members, list) or not members:
        raise ValueError(f"invalid {state.section} relationship members")
    if any(value not in state.item_ids for value in members) or len(set(members)) != len(members):
        raise ValueError(f"invalid {state.section} relationship members")


def _join_relationship_members(relationships, state):
    if not isinstance(relationships, list) or not relationships:
        raise ValueError(f"{state.section} relationship proof must not be empty")
    seen_relations: set[str] = set()
    covered_items: set[str] = set()
    for edge in relationships:
        relation_id, members = _relationship_edge(edge, state)
        if relation_id in seen_relations:
            raise ValueError(f"duplicate {state.section} relation_id")
        seen_relations.add(relation_id)
        covered_items.update(members)
        for member in members[1:]:
            state.union_find.union(members[0], member)
    if covered_items != state.item_ids:
        raise ValueError(f"{state.section} relationship proof does not cover all assigned items")


def _component_groups(state):
    components = {}
    for item in state.item_ids:
        components.setdefault(state.union_find.find(item), set()).add(item)
    return components.values()


def _validate_component_assignments(state):
    seen_group_ids = set()
    for members in _component_groups(state):
        group_id = _component_group_id(members, state)
        _require_unique_component_group(group_id, seen_group_ids, state.section)


def _component_group_id(members, state):
    groups = {state.group_by_item[item] for item in members}
    splits = {state.split_by_item[item] for item in members}
    if len(groups) != 1 or len(splits) != 1:
        raise ValueError(f"leakage across {state.section} relationship component")
    return next(iter(groups))


def _require_unique_component_group(group_id, seen, section):
    if group_id in seen:
        raise ValueError(f"distinct {section} components share group ID")
    seen.add(group_id)


def _validate_section(assignments, relationships, section):
    state = _assignment_state(assignments, section)
    _join_relationship_members(relationships, state)
    _validate_component_assignments(state)
    return state.split_by_item


def _validate_manifest_header(record):
    _validate_schema_name(record)
    _validate_manifest_fields(record)
    _validate_seed(record)
    _validate_allocation_policy(record)
    _validate_manifest_digest(record)


def _validate_schema_name(record):
    if not isinstance(record, Mapping) or record.get("schema") != _SCHEMA:
        raise ValueError("split manifest schema mismatch")


def _validate_manifest_fields(record):
    if set(record) != _MANIFEST_FIELDS:
        raise ValueError("split manifest fields mismatch")


def _validate_allocation_policy(record):
    policy = record.get("allocation_policy")
    if not isinstance(policy, Mapping) or set(policy) != set(_ALLOCATION_POLICY):
        raise ValueError("split manifest allocation_policy mismatch")
    ratio = policy["target_development_ratio"]
    valid_ratio = not isinstance(ratio, bool) and ratio == _TARGET_DEVELOPMENT_RATIO
    valid_strategy = policy["partition_strategy"] == _PARTITION_STRATEGY
    valid_splits = policy["require_both_splits_when_multiple_components"] is True
    valid_ties = policy["tie_breaking"] == _TIE_BREAKING
    if not (valid_ratio and valid_strategy and valid_splits and valid_ties):
        raise ValueError("split manifest allocation_policy mismatch")


def _validate_seed(record):
    if not _is_valid_seed(record.get("seed")):
        raise ValueError("split seed must be an integer")


def _validate_manifest_digest(record):
    expected_digest = _digest({key: value for key, value in record.items() if key != "digest"})
    if record.get("digest") != expected_digest:
        raise ValueError("split manifest digest mismatch")


def _validate_evidence_digest(record, digest_field, content_field):
    value = record.get(digest_field)
    valid_digest = isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)
    if not valid_digest:
        raise ValueError(f"{digest_field} must be a SHA-256 digest")
    if _digest(record.get(content_field)) != value:
        raise ValueError(f"{content_field} evidence digest mismatch")


def _validate_manifest_sections(record):
    source_splits = _validate_section(record.get("sources"), record.get("source_relationships"), "source")
    query_splits = _validate_section(record.get("queries"), record.get("query_family_relationships"), "query")
    expected = len(set(source_splits.values())) == 2 and len(set(query_splits.values())) == 2
    if record.get("independent_holdout_available") is not expected:
        raise ValueError("independent holdout availability does not match assignments")


def validate_split_manifest(record: Mapping[str, Any]) -> None:
    _validate_manifest_header(record)
    _validate_evidence_digest(record, "source_relationship_evidence_digest", "source_relationships")
    _validate_evidence_digest(record, "query_family_evidence_digest", "query_family_relationships")
    _validate_manifest_sections(record)
