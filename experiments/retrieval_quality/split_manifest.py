"""Deterministic leakage-resistant split construction from synthetic or reviewed groups."""
from __future__ import annotations

import hashlib
import json
import random
from typing import Any, Mapping, Sequence

_SCHEMA = "vip.retrieval_quality.split_manifest.v1"


def _digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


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
    rel_to_items: dict[str, list[str]] = {}
    def find(x):
        while parents[x] != x:
            parents[x] = parents[parents[x]]; x = parents[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parents[max(ra, rb)] = min(ra, rb)
    for row in rows:
        for relation in row["relation_ids"]:
            rel_to_items.setdefault(relation, []).append(row["item_id"])
    for items in rel_to_items.values():
        for other in items[1:]: union(items[0], other)
    groups: dict[str, list[str]] = {}
    for item in sorted(parents): groups.setdefault(find(item), []).append(item)
    return list(groups.values())


def _assign(rows: list[dict[str, Any]], seed: int, kind: str) -> dict[str, tuple[str, str]]:
    groups = _components(rows)
    rng = random.Random(f"{seed}:{kind}")
    rng.shuffle(groups)
    assignments = {}
    dev_target = max(1, round(len(rows) * .7)) if len(rows) > 1 else 1
    dev_count = 0
    for group in groups:
        split = "development" if dev_count < dev_target else "holdout"
        if split == "development": dev_count += len(group)
        opaque_group = _digest({"kind": kind, "members": sorted(group)})[:24]
        for item in group: assignments[item] = (split, opaque_group)
    # With only one indivisible component, a holdout cannot be claimed.
    return assignments


def build_split_manifest(source_groups, query_groups, *, seed: int) -> dict[str, object]:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    sources = _validate_group_rows(source_groups, "source")
    queries = _validate_group_rows(query_groups, "query")
    source_assign = _assign(sources, seed, "source")
    query_assign = _assign(queries, seed, "query")
    record = {"schema": _SCHEMA, "seed": seed,
              "sources": [{"group_id": group, "item_id": _digest({"kind": "source-item", "id": item}), "split": split} for item, (split, group) in sorted(source_assign.items())],
              "queries": [{"group_id": group, "item_id": _digest({"kind": "query-item", "id": item}), "split": split} for item, (split, group) in sorted(query_assign.items())],
              "independent_holdout_available": len({split for split, _ in source_assign.values()}) == 2 and len({split for split, _ in query_assign.values()}) == 2}
    record["digest"] = _digest(record)
    validate_split_manifest(record)
    return record


def validate_split_manifest(record: Mapping[str, Any]) -> None:
    if not isinstance(record, Mapping) or record.get("schema") != _SCHEMA:
        raise ValueError("split manifest schema mismatch")
    if record.get("digest") != _digest({k: v for k, v in record.items() if k != "digest"}):
        raise ValueError("split manifest digest mismatch")
    for section in ("sources", "queries"):
        rows = record.get(section)
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{section} split is empty")
        seen = set(); groups: dict[str, set[str]] = {}
        for row in rows:
            if set(row) != {"group_id", "item_id", "split"} or row["split"] not in {"development", "holdout"}:
                raise ValueError(f"invalid {section} row")
            if row["item_id"] in seen: raise ValueError(f"duplicate {section} item")
            seen.add(row["item_id"]); groups.setdefault(row["group_id"], set()).add(row["split"])
        if any(len(splits) != 1 for splits in groups.values()):
            raise ValueError(f"leakage across {section} split")
