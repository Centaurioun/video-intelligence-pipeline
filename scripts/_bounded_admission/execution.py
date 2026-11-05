"""Pytest execution and fail-closed receipt generation for PR #258."""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

from .contract import (
    AUTHORIZATION, ATTRIBUTION, COUNT_FIELDS, EXPECTED_NODE_IDS_SHA256,
    REQUIRED_ARTIFACTS, SCHEMA, SCOPE, TEST_PATH, ReceiptValidationError,
)
from .identity import _identity
from .junit import (
    _empty_junit, _junit_population, _parse_collect_output, _sha256,
    load_expected_nodes, required_file_blockers, validate_artifact_files,
)
from .validation import validate_receipt_payload


@dataclass
class _RunState:
    expected_node_ids: list[str]
    identity: dict[str, Any]
    blockers: list[str]
    collected_node_ids: list[str] = field(default_factory=list)
    executed_node_ids: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=lambda: {key: 0 for key in COUNT_FIELDS})
    collection_exit_code: int | None = None
    pytest_exit_code: int | None = None


def _preflight(repo_root: Path) -> _RunState:
    blockers = required_file_blockers(repo_root)
    expected: list[str] = []
    try:
        expected = load_expected_nodes(repo_root)
    except ReceiptValidationError as exc:
        blockers.append(f"EXPECTED_NODE_BASELINE_INVALID:{exc}")
    identity, context_blockers = _identity(repo_root)
    blockers.extend(context_blockers)
    return _RunState(expected, identity, blockers)


def _run_collection(repo_root: Path, expected: list[str]) -> tuple[list[str], int, list[str]]:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", TEST_PATH],
        cwd=repo_root, env={**os.environ, "PYTHONPATH": "src:experiments:scripts"},
        text=True, capture_output=True,
    )
    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    collected = _parse_collect_output(result.stdout)
    blockers = []
    if result.returncode != 0:
        blockers.append("COLLECTION_ERROR")
    elif collected != expected:
        blockers.append("COLLECTED_NODE_SET_MISMATCH")
    return collected, result.returncode, blockers


def _run_selected_nodes(
    repo_root: Path, junit_path: Path, expected: list[str], collected_count: int,
) -> tuple[list[str], int, dict[str, int], list[str]]:
    command = [sys.executable, "-m", "pytest", "-q", "--junitxml", str(junit_path), *expected]
    result = subprocess.run(
        command, cwd=repo_root, env={**os.environ, "PYTHONPATH": "src:experiments:scripts"},
        text=True, capture_output=True,
    )
    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    blockers = [] if result.returncode == 0 else [f"PYTEST_EXIT_CODE:{result.returncode}"]
    executed: list[str] = []
    counts = {key: 0 for key in COUNT_FIELDS}
    if not junit_path.is_file():
        blockers.append("JUNIT_MISSING")
        return executed, result.returncode, counts, blockers
    try:
        executed, junit_counts = _junit_population(junit_path.read_bytes())
    except ReceiptValidationError as exc:
        blockers.append(f"JUNIT_INVALID:{exc}")
        return executed, result.returncode, counts, blockers
    counts.update(junit_counts)
    counts["executed"] = len(executed)
    counts["deselected"] = max(0, collected_count - len(executed))
    return executed, result.returncode, counts, blockers


def _complete_execution(state: _RunState) -> tuple[list[str], bool]:
    not_run = [node for node in state.expected_node_ids if node not in state.executed_node_ids]
    state.counts["collected"] = len(state.collected_node_ids)
    state.counts["executed"] = len(state.executed_node_ids)
    state.counts["passed"] = max(
        0, state.counts["executed"] - state.counts["failed"]
        - state.counts["errors"] - state.counts["skipped"],
    )
    complete = (
        state.counts["executed"] == len(state.expected_node_ids)
        and state.counts["passed"] == len(state.expected_node_ids)
        and not any(state.counts[key] for key in ("failed", "errors", "skipped", "deselected"))
        and not not_run
    )
    return not_run, complete


def _receipt_status(
    blockers: list[str], pytest_exit_code: int | None, execution_counts_complete: bool,
) -> tuple[str, str]:
    if pytest_exit_code is None:
        return _not_run_status(blockers)
    return _completed_status(blockers, pytest_exit_code, execution_counts_complete)


def _not_run_status(blockers: list[str]) -> tuple[str, str]:
    if not blockers:
        return "NOT RUN", "NOT RUN"
    if "COLLECTED_NODE_SET_MISMATCH" in blockers:
        return "FAIL", "NOT RUN"
    return "BLOCKED", "NOT RUN"


def _completed_status(
    blockers: list[str], pytest_exit_code: int, execution_counts_complete: bool,
) -> tuple[str, str]:
    execution_passed = pytest_exit_code == 0 and execution_counts_complete and not blockers
    if execution_passed:
        return "PASS", "PASS"
    return "FAIL", "FAIL"


def _receipt_payload(state: _RunState, not_run: list[str], status: str, execution_status: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA, "lane": "canonical", "scope": SCOPE, "status": status,
        "test_execution_status": execution_status,
        **state.identity,
        "expected_nodes_sha256": EXPECTED_NODE_IDS_SHA256,
        "expected_node_ids": state.expected_node_ids, "focused_test_path": TEST_PATH,
        "collected_node_ids": state.collected_node_ids,
        "executed_node_ids": state.executed_node_ids, "counts": state.counts,
        "collection_exit_code": state.collection_exit_code,
        "pytest_exit_code": state.pytest_exit_code,
        "junit_sha256": "", "blockers": sorted(set(state.blockers)),
        "not_run_node_ids": not_run, "required_artifacts": REQUIRED_ARTIFACTS,
        "authorization": AUTHORIZATION, "evidence_attribution": ATTRIBUTION,
    }


def _write_receipt(receipt: dict[str, Any], junit_path: Path, receipt_path: Path) -> None:
    receipt["junit_sha256"] = _sha256(junit_path)
    receipt_path.write_text(json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


def _self_validate_pass(
    receipt: dict[str, Any], junit_path: Path, receipt_path: Path, state: _RunState,
) -> bool:
    try:
        validate_receipt_payload(
            receipt, junit_path.read_bytes(), expected_node_ids=state.expected_node_ids,
            expected_node_ids_sha256=EXPECTED_NODE_IDS_SHA256, expected_identity=state.identity,
        )
    except ReceiptValidationError as exc:
        receipt["status"] = "FAIL"
        receipt["blockers"] = sorted(set([*receipt["blockers"], f"SELF_VALIDATION_FAILED:{exc}"]))
        receipt_path.write_text(
            json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8",
        )
        return False
    return True


def run_receipt(repo_root: Path, junit_path: Path, receipt_path: Path) -> int:
    repo_root = repo_root.resolve()
    state = _preflight(repo_root)
    junit_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    junit_path.write_bytes(_empty_junit())
    if not state.blockers:
        state.collected_node_ids, state.collection_exit_code, new_blockers = _run_collection(
            repo_root, state.expected_node_ids,
        )
        state.blockers.extend(new_blockers)
    if not state.blockers:
        (state.executed_node_ids, state.pytest_exit_code, state.counts,
         new_blockers) = _run_selected_nodes(
            repo_root, junit_path, state.expected_node_ids, len(state.collected_node_ids),
        )
        state.blockers.extend(new_blockers)
    not_run, complete = _complete_execution(state)
    if state.pytest_exit_code == 0 and not complete:
        state.blockers.append("EXECUTION_COUNTS_NOT_ACCEPTABLE")
    status, execution_status = _receipt_status(state.blockers, state.pytest_exit_code, complete)
    receipt = _receipt_payload(state, not_run, status, execution_status)
    _write_receipt(receipt, junit_path, receipt_path)
    if status != "PASS":
        return 1
    if not _self_validate_pass(receipt, junit_path, receipt_path, state):
        return 1
    return 0


def verify_receipt(repo_root: Path, junit_path: Path, receipt_path: Path) -> None:
    validate_artifact_files(receipt_path, junit_path)
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    identity, blockers = _identity(repo_root.resolve())
    if blockers:
        raise ReceiptValidationError("verification context blocked: " + ", ".join(sorted(set(blockers))))
    expected = load_expected_nodes(repo_root.resolve())
    validate_receipt_payload(
        receipt, junit_path.read_bytes(), expected_node_ids=expected,
        expected_node_ids_sha256=EXPECTED_NODE_IDS_SHA256, expected_identity=identity,
    )
