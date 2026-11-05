"""Fail-closed receipt and JUnit consistency validation."""
from __future__ import annotations

import hashlib
import re
from typing import Any

from .contract import (
    AUTHORIZATION, ATTRIBUTION, COUNT_FIELDS, RECEIPT_FIELDS, REPOSITORY,
    REQUIRED_ARTIFACTS, SCHEMA, SCOPE, TEST_PATH, WORKFLOW, ReceiptValidationError,
)
from .junit import _junit_population


def _strict_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return value


def _validate_receipt_header(receipt: dict[str, Any]) -> None:
    if not isinstance(receipt, dict) or set(receipt) != RECEIPT_FIELDS:
        raise ReceiptValidationError("receipt fields are missing or unexpected")
    if receipt["schema_version"] != SCHEMA or receipt["scope"] != SCOPE or receipt["lane"] != "canonical":
        raise ReceiptValidationError("receipt schema, scope, or owner lane mismatch")
    if receipt["status"] != "PASS":
        raise ReceiptValidationError("receipt status is not PASS")
    if receipt["test_execution_status"] != "PASS":
        raise ReceiptValidationError("test execution status is not PASS")


def _validate_repository_and_selection(receipt: dict[str, Any]) -> None:
    if receipt["repository"] != REPOSITORY or receipt["workflow_path"] != WORKFLOW:
        raise ReceiptValidationError("wrong repository or workflow identity")
    if receipt["focused_test_path"] != TEST_PATH:
        raise ReceiptValidationError("wrong focused test selection")


def _validate_job_identity(receipt: dict[str, Any]) -> None:
    if not isinstance(receipt["logical_job_key"], str) or not receipt["logical_job_key"]:
        raise ReceiptValidationError("logical job key is required independently of numeric job ID")
    job_id = receipt["github_job_id"]
    if job_id is not None and (type(job_id) is not int or job_id <= 0):
        raise ReceiptValidationError("numeric job ID must be a positive observed integer or null")
    if type(receipt["github_run_id"]) is not int or receipt["github_run_id"] <= 0:
        raise ReceiptValidationError("GitHub run ID must be a positive integer")


def _validate_git_identity(receipt: dict[str, Any]) -> None:
    fields = ("checkout_commit_sha", "checkout_tree_sha", "pr_source_head_sha", "pr_base_sha", "workflow_blob_sha", "test_blob_sha")
    for field in fields:
        if not isinstance(receipt[field], str) or re.fullmatch(r"[0-9a-f]{40}", receipt[field]) is None:
            raise ReceiptValidationError(f"invalid Git SHA: {field}")
    merge_sha = receipt["pr_merge_sha"]
    if not isinstance(merge_sha, str) or re.fullmatch(r"[0-9a-f]{40}", merge_sha) is None:
        raise ReceiptValidationError("invalid PR merge SHA")
    if merge_sha != receipt["checkout_commit_sha"]:
        raise ReceiptValidationError("PR merge SHA differs from actual checkout commit")
    if merge_sha == receipt["pr_source_head_sha"]:
        raise ReceiptValidationError("PR merge SHA cannot be substituted with source head SHA")


def _validate_receipt_identity(receipt: dict[str, Any], expected_identity: dict[str, Any]) -> None:
    for field, value in expected_identity.items():
        if receipt.get(field) != value:
            raise ReceiptValidationError(f"receipt identity mismatch: {field}")
    _validate_repository_and_selection(receipt)
    _validate_job_identity(receipt)
    _validate_git_identity(receipt)
    if receipt["implementation_blobs"] != expected_identity.get("implementation_blobs"):
        raise ReceiptValidationError("implementation blob identity mismatch")


def _validate_node_lists(receipt: dict[str, Any], expected_node_ids: list[str]) -> None:
    if receipt["expected_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("receipt expected nodes differ from the pinned baseline")
    for field in ("expected_node_ids", "collected_node_ids", "executed_node_ids"):
        values = receipt[field]
        if not isinstance(values, list) or any(not isinstance(node, str) for node in values):
            raise ReceiptValidationError(f"{field} must be a list of node IDs")
        if len(values) != len(set(values)):
            raise ReceiptValidationError(f"{field} contains duplicate nodes")
    if receipt["collected_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("collected nodes differ from exact expected set")
    if receipt["executed_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("executed nodes differ from exact expected set")


def _validate_node_evidence(
    receipt: dict[str, Any], junit_bytes: bytes, *, expected_node_ids: list[str],
    expected_node_ids_sha256: str,
) -> dict[str, int]:
    if hashlib.sha256(junit_bytes).hexdigest() != receipt["junit_sha256"]:
        raise ReceiptValidationError("JUnit SHA-256 mismatch")
    if receipt["expected_nodes_sha256"] != expected_node_ids_sha256:
        raise ReceiptValidationError("pinned expected-node digest mismatch")
    _validate_node_lists(receipt, expected_node_ids)
    junit_nodes, junit_counts = _junit_population(junit_bytes)
    if len(junit_nodes) != len(set(junit_nodes)):
        raise ReceiptValidationError("JUnit contains duplicate node IDs")
    if junit_nodes != expected_node_ids:
        raise ReceiptValidationError("JUnit population differs from exact expected node set")
    return junit_counts


def _validate_execution_results(
    receipt: dict[str, Any], expected_node_ids: list[str], junit_counts: dict[str, int],
) -> None:
    counts = receipt["counts"]
    if not isinstance(counts, dict) or set(counts) != COUNT_FIELDS:
        raise ReceiptValidationError("receipt counter fields are missing or unexpected")
    for name, count in counts.items():
        _strict_int(count, f"count {name}")
    if counts["collected"] != len(expected_node_ids) or counts["executed"] != len(expected_node_ids):
        raise ReceiptValidationError("receipt collected/executed totals are incomplete")
    for name in ("passed", "failed", "errors", "skipped"):
        if counts[name] != junit_counts[name]:
            raise ReceiptValidationError(f"JUnit/receipt counter mismatch: {name}")
    if counts["deselected"] != 0:
        raise ReceiptValidationError("deselected nodes are not accepted")
    failed = any(counts[name] for name in ("failed", "errors", "skipped", "deselected"))
    if counts["passed"] != len(expected_node_ids) or failed:
        raise ReceiptValidationError("PASS requires every expected node to pass without skip or deselection")
    if type(receipt["pytest_exit_code"]) is not int or receipt["pytest_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest exit code")
    if type(receipt["collection_exit_code"]) is not int or receipt["collection_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest collection exit code")
    if receipt["blockers"] != [] or receipt["not_run_node_ids"] != []:
        raise ReceiptValidationError("PASS cannot contain blockers or NOT RUN nodes")


def _validate_receipt_boundaries(receipt: dict[str, Any]) -> None:
    if receipt["required_artifacts"] != REQUIRED_ARTIFACTS:
        raise ReceiptValidationError("required evidence artifact list mismatch")
    if receipt["authorization"] != AUTHORIZATION:
        raise ReceiptValidationError("authorization boundary is missing or promoted")
    if receipt["evidence_attribution"] != ATTRIBUTION:
        raise ReceiptValidationError("receipt incorrectly attributes another evidence lane")


def validate_receipt_payload(
    receipt: dict[str, Any], junit_bytes: bytes, *, expected_node_ids: list[str],
    expected_node_ids_sha256: str, expected_identity: dict[str, Any],
) -> None:
    _validate_receipt_header(receipt)
    _validate_receipt_identity(receipt, expected_identity)
    junit_counts = _validate_node_evidence(
        receipt, junit_bytes, expected_node_ids=expected_node_ids,
        expected_node_ids_sha256=expected_node_ids_sha256,
    )
    _validate_execution_results(receipt, expected_node_ids, junit_counts)
    _validate_receipt_boundaries(receipt)
