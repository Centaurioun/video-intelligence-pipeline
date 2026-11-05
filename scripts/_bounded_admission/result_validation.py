"""Receipt execution counts, success state and attribution boundaries."""
from __future__ import annotations

from typing import Any

from .contract import (
    AUTHORIZATION, ATTRIBUTION, COUNT_FIELDS, REQUIRED_ARTIFACTS,
    ReceiptValidationError,
)


def _strict_int(value: Any, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ReceiptValidationError(f"{field} must be a nonnegative integer")
    return value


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
