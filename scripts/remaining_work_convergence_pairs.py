"""Pair, adjudication, and precedence validation for G01 matrices."""

from __future__ import annotations

import re
from collections import defaultdict, deque
from collections.abc import Mapping
from itertools import combinations
from pathlib import Path
from pathlib import PurePosixPath

from scripts.remaining_work_convergence import (
    ConvergenceMatrixError,
    ROOT_TASK_IDS,
    verify_matrix_identity_and_evidence,
)
from scripts.remaining_work_convergence_evidence import GitEvidenceError, verify_evidence_ref


_APPROVED_DISPOSITIONS = frozenset(
    {
        "NO_OVERLAP",
        "MECHANICAL_ORDER_ONLY",
        "CONTRACT_RECONCILIATION_REQUIRED",
        "VERIFY_BLOCKED",
        "REPAIR_BLOCKED",
        "PARKED_AUTHORITY",
    }
)
_OBJECT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_ROOT_SET = frozenset(ROOT_TASK_IDS)


def _fail(code: str, message: str) -> None:
    raise ConvergenceMatrixError(code, message)


def _is_nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _ordered_unique_strings(value: object) -> bool:
    return (
        isinstance(value, list)
        and all(_is_nonblank(item) for item in value)
        and value == sorted(set(value))
    )


def _immutable_git_evidence(refs: object) -> bool:
    """Check the immutable locator envelope; Task 4 resolves it against Git."""

    if not isinstance(refs, list) or not refs:
        return False
    for ref in refs:
        if not isinstance(ref, Mapping):
            return False
        locator = ref.get("locator")
        if not isinstance(locator, Mapping) or locator.get("type") != "GIT_BLOB":
            return False
        path = locator.get("path")
        if (
            not isinstance(path, str)
            or not path
            or "\x00" in path
            or "\\" in path
            or PurePosixPath(path).is_absolute()
            or any(part in {"", ".", ".."} for part in path.split("/"))
        ):
            return False
        if not isinstance(locator.get("object_id"), str) or not _OBJECT_ID.fullmatch(locator["object_id"]):
            return False
        if not isinstance(ref.get("source_revision"), str) or not _OBJECT_ID.fullmatch(ref["source_revision"]):
            return False
        if not isinstance(ref.get("sha256"), str) or not _SHA256.fullmatch(ref["sha256"]):
            return False
        if not _is_nonblank(ref.get("source_identity")):
            return False
    return True


def _pair_vector(document: Mapping[str, object]) -> list[tuple[str, str]]:
    rows = document.get("pairwise")
    if document.get("root_task_ids") != list(ROOT_TASK_IDS) or not isinstance(rows, list):
        _fail("PAIR_VECTOR_MISMATCH", "pairwise data requires the exact ordered six-root vector")
    expected = list(combinations(ROOT_TASK_IDS, 2))
    supplied: list[tuple[str, str]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            _fail("PAIR_VECTOR_MISMATCH", "each pair row must be an object")
        left, right = row.get("task_id_a"), row.get("task_id_b")
        if not isinstance(left, str) or not isinstance(right, str):
            _fail("PAIR_VECTOR_MISMATCH", "pair endpoints must be task IDs")
        supplied.append((left, right))
    if supplied != expected:
        _fail("PAIR_VECTOR_MISMATCH", "pair endpoints must equal the exact 15 normalized pairs in canonical order")
    return expected


def _candidate_id_sets(document: Mapping[str, object]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    candidates = document.get("candidates")
    if not isinstance(candidates, list):
        _fail("ADJUDICATION_REFERENCE_INVALID", "candidate records are required to resolve Problem and delta IDs")
    problems: dict[str, set[str]] = defaultdict(set)
    deltas: dict[str, set[str]] = defaultdict(set)
    seen_problems: set[str] = set()
    seen_deltas: set[str] = set()
    for candidate in candidates:
        if (
            not isinstance(candidate, Mapping)
            or not isinstance(candidate.get("task_id"), str)
            or candidate.get("task_id") not in _ROOT_SET
        ):
            _fail("ADJUDICATION_REFERENCE_INVALID", "candidate task identity is invalid")
        task_id = candidate["task_id"]
        for field, key, seen, target in (
            ("problems", "problem_id", seen_problems, problems),
            ("deltas", "delta_id", seen_deltas, deltas),
        ):
            records = candidate.get(field)
            if not isinstance(records, list):
                _fail("ADJUDICATION_REFERENCE_INVALID", f"candidate {field} must be an array")
            for record in records:
                if not isinstance(record, Mapping) or not _is_nonblank(record.get(key)):
                    _fail("ADJUDICATION_REFERENCE_INVALID", f"candidate {field} require non-empty IDs")
                identifier = record[key]
                if identifier in seen:
                    _fail("ADJUDICATION_REFERENCE_INVALID", f"duplicate {key} {identifier!r}")
                seen.add(identifier)
                target[task_id].add(identifier)
    return problems, deltas


def _validate_pair_evidence(row: Mapping[str, object]) -> None:
    refs = row.get("supporting_evidence_refs")
    statuses = (row.get("git_conflict_status"), row.get("semantic_contract_conflict_status"))
    if not _immutable_git_evidence(refs):
        _fail("PAIR_EVIDENCE_INVALID", "pair requires immutable, digest-bound Git evidence references")
    for status in statuses:
        if not isinstance(status, Mapping) or not _is_nonblank(status.get("status")):
            _fail("PAIR_EVIDENCE_INVALID", "pair observation status must be explicit")
        if status["status"] == "NOT_OBSERVED" and not _is_nonblank(status.get("reason")):
            _fail("PAIR_EVIDENCE_INVALID", "NOT_OBSERVED pair status requires a non-empty reason")


def validate_pairwise_and_adjudications(document) -> None:
    """Require exact pair coverage and one valid, pair-scoped adjudication each."""

    if not isinstance(document, Mapping):
        _fail("PAIR_VECTOR_MISMATCH", "matrix document must be an object")
    expected_pairs = _pair_vector(document)
    pair_rows = document["pairwise"]
    pair_by_adjudication: dict[str, tuple[str, str]] = {}
    for row, pair in zip(pair_rows, expected_pairs, strict=True):
        assert isinstance(row, Mapping)
        _validate_pair_evidence(row)
        if not _ordered_unique_strings(row.get("path_overlap")):
            _fail("PAIR_EVIDENCE_INVALID", "path_overlap must be a sorted unique string set")
        overlaps = row.get("shared_contract_overlap")
        if not isinstance(overlaps, list):
            _fail("PAIR_EVIDENCE_INVALID", "shared_contract_overlap must be an array")
        overlap_ids: list[str] = []
        for overlap in overlaps:
            if not isinstance(overlap, Mapping) or not _is_nonblank(overlap.get("contract_id")):
                _fail("PAIR_EVIDENCE_INVALID", "shared contract overlap requires contract IDs and fingerprints")
            fingerprint = overlap.get("fingerprint")
            if not isinstance(fingerprint, str) or not _OBJECT_ID.fullmatch(fingerprint):
                _fail("PAIR_EVIDENCE_INVALID", "shared contract overlap fingerprint must be a full Git object ID")
            overlap_ids.append(overlap["contract_id"])
        if overlap_ids != sorted(set(overlap_ids)):
            _fail("PAIR_EVIDENCE_INVALID", "shared_contract_overlap must be sorted and unique by contract ID")
        adjudication_id = row.get("adjudication_id")
        if not _is_nonblank(adjudication_id) or adjudication_id in pair_by_adjudication:
            _fail("ADJUDICATION_REFERENCE_INVALID", "each pair must reference a unique adjudication ID")
        pair_by_adjudication[adjudication_id] = pair

    problems_by_task, deltas_by_task = _candidate_id_sets(document)
    adjudications = document.get("adjudications")
    if not isinstance(adjudications, list):
        _fail("ADJUDICATION_COVERAGE_INVALID", "adjudications must be an array")
    ids = [item.get("adjudication_id") if isinstance(item, Mapping) else None for item in adjudications]
    if any(not _is_nonblank(identifier) for identifier in ids) or len(ids) != len(set(ids)):
        _fail("ADJUDICATION_ID_INVALID", "adjudication IDs must be non-empty and unique")
    if ids != sorted(ids):
        _fail("ADJUDICATION_ID_INVALID", "adjudications must be sorted by adjudication_id")
    if set(ids) != set(pair_by_adjudication):
        if len(ids) == len(pair_by_adjudication):
            _fail("ADJUDICATION_REFERENCE_INVALID", "pair references must resolve to exactly one adjudication")
        _fail("ADJUDICATION_COVERAGE_INVALID", "there must be exactly one adjudication for every pair and no extras")

    for item in adjudications:
        assert isinstance(item, Mapping)
        identifier = item["adjudication_id"]
        pair = pair_by_adjudication.get(identifier)
        if pair is None:
            _fail("ADJUDICATION_REFERENCE_INVALID", f"unknown adjudication {identifier!r}")
        scope = item.get("subject_task_ids")
        if (
            not isinstance(scope, list)
            or len(scope) != 2
            or any(not isinstance(task_id, str) for task_id in scope)
            or any(task_id not in _ROOT_SET for task_id in scope)
            or scope != sorted(set(scope))
            or tuple(scope) != pair
        ):
            _fail("ADJUDICATION_SCOPE_INVALID", f"adjudication {identifier!r} scope must equal its normalized pair")
        disposition = item.get("disposition")
        if (
            not isinstance(disposition, str)
            or disposition not in _APPROVED_DISPOSITIONS
            or not _is_nonblank(item.get("owner_id"))
        ):
            _fail("ADJUDICATION_INVALID", f"adjudication {identifier!r} has an unsupported disposition or missing owner")
        action = item.get("allowed_mechanical_action")
        if action != "NONE" and not isinstance(action, Mapping):
            _fail("ADJUDICATION_ACTION_INVALID", f"adjudication {identifier!r} requires a bounded action or NONE")
        if disposition == "MECHANICAL_ORDER_ONLY" and action == "NONE":
            _fail("ADJUDICATION_ACTION_INVALID", f"adjudication {identifier!r} requires an explicit mechanical action")
        if isinstance(action, Mapping):
            paths = action.get("paths")
            if not _ordered_unique_strings(paths) or not _immutable_git_evidence(action.get("supporting_evidence_refs")):
                _fail("ADJUDICATION_ACTION_INVALID", f"adjudication {identifier!r} action must be bounded and evidence-backed")
            inputs = action.get("input_refs")
            if not isinstance(inputs, list) or (inputs and not _immutable_git_evidence(inputs)):
                _fail("ADJUDICATION_ACTION_INVALID", f"adjudication {identifier!r} action inputs must be immutable Git evidence")
            outputs = action.get("expected_output_digests")
            if not isinstance(outputs, list) or any(
                not isinstance(output, Mapping)
                or not _is_nonblank(output.get("path"))
                or not isinstance(output.get("sha256"), str)
                or not _SHA256.fullmatch(output["sha256"])
                for output in outputs
            ):
                _fail("ADJUDICATION_ACTION_INVALID", f"adjudication {identifier!r} action output digests are invalid")
        if not _immutable_git_evidence(item.get("evidence_refs")):
            _fail("ADJUDICATION_EVIDENCE_INVALID", f"adjudication {identifier!r} requires immutable evidence")

        for field, allowed_by_task in (("problem_ids", problems_by_task), ("delta_ids", deltas_by_task)):
            values = item.get(field)
            if not _ordered_unique_strings(values):
                _fail("ADJUDICATION_REFERENCE_INVALID", f"{field} must be sorted, unique, and non-empty when present")
            allowed = allowed_by_task[pair[0]] | allowed_by_task[pair[1]]
            if any(value not in allowed for value in values):
                _fail("ADJUDICATION_REFERENCE_INVALID", f"{field} must reference evidence owned by the adjudicated pair")

        pair_row = pair_rows[expected_pairs.index(pair)]
        if disposition == "NO_OVERLAP" and (pair_row["path_overlap"] or pair_row["shared_contract_overlap"]):
            _fail("NO_OVERLAP_CONTRADICTED", f"adjudication {identifier!r} claims NO_OVERLAP despite recorded overlap")


def validate_integration_order(document) -> None:
    """Validate stable precedence constraints as a DAG without adding edges."""

    if not isinstance(document, Mapping) or document.get("root_task_ids") != list(ROOT_TASK_IDS):
        _fail("INTEGRATION_ORDER_INVALID", "integration order requires the exact ordered six-root vector")
    integration_order = document.get("integration_order")
    constraints = integration_order.get("constraints") if isinstance(integration_order, Mapping) else None
    if not isinstance(constraints, list):
        _fail("INTEGRATION_ORDER_INVALID", "integration_order.constraints must be an array")
    adjudications = document.get("adjudications")
    known_adjudications = {
        item.get("adjudication_id")
        for item in adjudications
        if isinstance(item, Mapping) and _is_nonblank(item.get("adjudication_id"))
    } if isinstance(adjudications, list) else set()
    ids: list[str] = []
    edges: list[tuple[str, str]] = []
    graph: dict[str, set[str]] = {task_id: set() for task_id in ROOT_TASK_IDS}
    indegree = {task_id: 0 for task_id in ROOT_TASK_IDS}
    for item in constraints:
        if not isinstance(item, Mapping):
            _fail("INTEGRATION_ORDER_INVALID", "each integration constraint must be an object")
        identifier = item.get("constraint_id")
        before, after = item.get("before_task_id"), item.get("after_task_id")
        if (
            not _is_nonblank(identifier)
            or not isinstance(before, str)
            or not isinstance(after, str)
            or before not in _ROOT_SET
            or after not in _ROOT_SET
            or before == after
        ):
            _fail("INTEGRATION_ORDER_INVALID", "constraint ID and distinct endpoints in the exact root set are required")
        if not _is_nonblank(item.get("reason")) or not _is_nonblank(item.get("related_pair_id")):
            _fail("INTEGRATION_ORDER_INVALID", "constraints require a reason and related pair/adjudication ID")
        if isinstance(adjudications, list) and item["related_pair_id"] not in known_adjudications:
            _fail("INTEGRATION_ORDER_INVALID", "constraint related_pair_id must reference a known pair adjudication")
        ids.append(identifier)
        edge = (before, after)
        edges.append(edge)
        if edge in {(a, b) for a, b in edges[:-1]}:
            _fail("INTEGRATION_ORDER_INVALID", "duplicate precedence constraints are not allowed")
        if after not in graph[before]:
            graph[before].add(after)
            indegree[after] += 1
        if not _immutable_git_evidence(item.get("evidence_refs")):
            _fail("INTEGRATION_ORDER_EVIDENCE_INVALID", f"constraint {identifier!r} requires immutable evidence")
    if len(ids) != len(set(ids)) or ids != sorted(ids):
        _fail("INTEGRATION_ORDER_INVALID", "constraint IDs must be unique and sorted")

    ready = deque(task_id for task_id in ROOT_TASK_IDS if indegree[task_id] == 0)
    visited = 0
    while ready:
        task_id = ready.popleft()
        visited += 1
        for successor in graph[task_id]:
            indegree[successor] -= 1
            if indegree[successor] == 0:
                ready.append(successor)
    if visited != len(ROOT_TASK_IDS):
        _fail("INTEGRATION_ORDER_INVALID", "integration precedence constraints contain a directed cycle")


def _verify_mechanical_action_evidence(document: Mapping[str, object], repo_root: Path) -> None:
    """Resolve nested action refs omitted from Task 4's general evidence walk."""

    adjudications = document.get("adjudications")
    if not isinstance(adjudications, list):
        return  # Task 4 has already rejected malformed structure.
    for item in adjudications:
        if not isinstance(item, Mapping):
            continue
        action = item.get("allowed_mechanical_action")
        if not isinstance(action, Mapping):
            continue
        for field in ("input_refs", "supporting_evidence_refs"):
            refs = action.get(field)
            if not isinstance(refs, list):
                continue  # Task 4's schema validation reports the structural refusal.
            for ref in refs:
                if not isinstance(ref, Mapping):
                    continue
                locator = ref.get("locator")
                if not isinstance(locator, Mapping):
                    continue
                task3_ref = {
                    "locator": {
                        "type": "git_blob",
                        "path": locator.get("path"),
                        "blob_sha": locator.get("object_id"),
                    },
                    "source_revision": ref.get("source_revision"),
                    "sha256": ref.get("sha256"),
                }
                try:
                    verify_evidence_ref(repo_root, task3_ref)
                except (GitEvidenceError, OSError, ValueError) as exc:
                    _fail(
                        "ADJUDICATION_ACTION_EVIDENCE_INVALID",
                        f"mechanical action {action.get('action_id')!r} {field} failed immutable Git verification: {exc}",
                    )


def verify_complete_matrix(document, raw_bytes, repo_root) -> None:
    """Run Task 4 immutable identity checks, then Task 5 semantic checks."""

    verify_matrix_identity_and_evidence(document, raw_bytes, repo_root)
    if isinstance(document, Mapping):
        _verify_mechanical_action_evidence(document, Path(repo_root))
    validate_pairwise_and_adjudications(document)
    validate_integration_order(document)
