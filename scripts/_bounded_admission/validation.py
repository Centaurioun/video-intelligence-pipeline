"""Fail-closed receipt and JUnit consistency validation."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from .contract import (
    AUTHORIZATION, ATTRIBUTION, COUNT_FIELDS, REQUIRED_ARTIFACTS,
    ReceiptValidationError,
)
from .identity_validation import _validate_receipt_header, _validate_receipt_identity
from .junit import _junit_population


@dataclass(frozen=True)
class ReceiptValidationContext:
    expected_node_ids: list[str]
    expected_node_ids_sha256: str
    expected_identity: dict[str, Any]


def _strict_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return value


def _validate_node_lists(receipt: dict[str, Any], expected_node_ids: list[str]) -> None:
    if receipt["expected_node_ids"] != expected_node_ids:
        raise ReceiptValidationError("receipt expected nodes differ from the pinned baseline")
    for field in ("expected_node_ids", "collected_node_ids", "executed_node_ids"):
        _validate_unique_node_list(receipt[field], field)
    for field, description in (
        ("collected_node_ids", "collected nodes"),
        ("executed_node_ids", "executed nodes"),
    ):
        if receipt[field] != expected_node_ids:
            raise ReceiptValidationError(f"{description} differ from exact expected set")


def _validate_unique_node_list(values: Any, field: str) -> None:
    if not isinstance(values, list) or any(not isinstance(node, str) for node in values):
        raise ReceiptValidationError(f"{field} must be a list of node IDs")
    if len(values) != len(set(values)):
        raise ReceiptValidationError(f"{field} contains duplicate nodes")


def _validate_node_evidence(
    receipt: dict[str, Any], junit_bytes: bytes, context: ReceiptValidationContext,
) -> dict[str, int]:
    _validate_junit_digest(receipt, junit_bytes)
    _validate_node_digest(receipt, context.expected_node_ids_sha256)
    _validate_node_lists(receipt, context.expected_node_ids)
    return _validate_junit_nodes(junit_bytes, context.expected_node_ids)


def _validate_junit_digest(receipt: dict[str, Any], junit_bytes: bytes) -> None:
    if hashlib.sha256(junit_bytes).hexdigest() != receipt["junit_sha256"]:
        raise ReceiptValidationError("JUnit SHA-256 mismatch")


def _validate_node_digest(receipt: dict[str, Any], expected_node_ids_sha256: str) -> None:
    if receipt["expected_nodes_sha256"] != expected_node_ids_sha256:
        raise ReceiptValidationError("pinned expected-node digest mismatch")


def _validate_junit_nodes(junit_bytes: bytes, expected_node_ids: list[str]) -> dict[str, int]:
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
    _validate_counter_shape(counts)
    _validate_counter_totals(counts, expected_node_ids, junit_counts)
    _validate_all_nodes_passed(counts, len(expected_node_ids))
    _validate_success_exit_codes(receipt)
    _validate_no_blockers_or_unrun(receipt)


def _validate_counter_shape(counts: Any) -> None:
    if not isinstance(counts, dict) or set(counts) != COUNT_FIELDS:
        raise ReceiptValidationError("receipt counter fields are missing or unexpected")
    for name, count in counts.items():
        _strict_int(count, f"count {name}")


def _validate_counter_totals(
    counts: dict[str, int], expected_node_ids: list[str], junit_counts: dict[str, int],
) -> None:
    if counts["collected"] != len(expected_node_ids) or counts["executed"] != len(expected_node_ids):
        raise ReceiptValidationError("receipt collected/executed totals are incomplete")
    for name in ("passed", "failed", "errors", "skipped"):
        if counts[name] != junit_counts[name]:
            raise ReceiptValidationError(f"JUnit/receipt counter mismatch: {name}")


def _validate_all_nodes_passed(counts: dict[str, int], expected_count: int) -> None:
    if counts["deselected"] != 0:
        raise ReceiptValidationError("deselected nodes are not accepted")
    failures = ("failed", "errors", "skipped", "deselected")
    if counts["passed"] != expected_count or any(counts[name] for name in failures):
        raise ReceiptValidationError("PASS requires every expected node to pass without skip or deselection")


def _validate_success_exit_codes(receipt: dict[str, Any]) -> None:
    if type(receipt["pytest_exit_code"]) is not int or receipt["pytest_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest exit code")
    if type(receipt["collection_exit_code"]) is not int or receipt["collection_exit_code"] != 0:
        raise ReceiptValidationError("PASS requires a zero pytest collection exit code")


def _validate_no_blockers_or_unrun(receipt: dict[str, Any]) -> None:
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
    receipt: dict[str, Any], junit_bytes: bytes, context: ReceiptValidationContext,
) -> None:
    _validate_receipt(receipt, junit_bytes, context)


def _validate_receipt(
    receipt: dict[str, Any], junit_bytes: bytes, context: ReceiptValidationContext,
) -> None:
    _validate_receipt_header(receipt)
    _validate_receipt_identity(receipt, context.expected_identity)
    junit_counts = _validate_node_evidence(receipt, junit_bytes, context)
    _validate_execution_results(receipt, context.expected_node_ids, junit_counts)
    _validate_receipt_boundaries(receipt)
