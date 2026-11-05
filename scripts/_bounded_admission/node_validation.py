"""Exact receipt-node and JUnit population matching."""
from __future__ import annotations

import hashlib
from typing import Any

from .contract import ReceiptValidationError
from .junit import _junit_population


def _validate_node_evidence(
    receipt: dict[str, Any], junit_bytes: bytes, expected_node_ids: list[str],
    expected_node_ids_sha256: str,
) -> dict[str, int]:
    _validate_junit_digest(receipt, junit_bytes)
    _validate_node_digest(receipt, expected_node_ids_sha256)
    _validate_node_lists(receipt, expected_node_ids)
    return _validate_junit_nodes(junit_bytes, expected_node_ids)


def _validate_junit_digest(receipt: dict[str, Any], junit_bytes: bytes) -> None:
    if hashlib.sha256(junit_bytes).hexdigest() != receipt["junit_sha256"]:
        raise ReceiptValidationError("JUnit SHA-256 mismatch")


def _validate_node_digest(receipt: dict[str, Any], expected_digest: str) -> None:
    if receipt["expected_nodes_sha256"] != expected_digest:
        raise ReceiptValidationError("pinned expected-node digest mismatch")


def _validate_node_lists(receipt: dict[str, Any], expected: list[str]) -> None:
    if receipt["expected_node_ids"] != expected:
        raise ReceiptValidationError("receipt expected nodes differ from the pinned baseline")
    for field in ("expected_node_ids", "collected_node_ids", "executed_node_ids"):
        _validate_unique_node_list(receipt[field], field)
    for field, description in (
        ("collected_node_ids", "collected nodes"),
        ("executed_node_ids", "executed nodes"),
    ):
        if receipt[field] != expected:
            raise ReceiptValidationError(f"{description} differ from exact expected set")


def _validate_unique_node_list(values: Any, field: str) -> None:
    if not isinstance(values, list) or any(not isinstance(node, str) for node in values):
        raise ReceiptValidationError(f"{field} must be a list of node IDs")
    if len(values) != len(set(values)):
        raise ReceiptValidationError(f"{field} contains duplicate nodes")


def _validate_junit_nodes(junit_bytes: bytes, expected: list[str]) -> dict[str, int]:
    junit_nodes, junit_counts = _junit_population(junit_bytes)
    if len(junit_nodes) != len(set(junit_nodes)):
        raise ReceiptValidationError("JUnit contains duplicate node IDs")
    if junit_nodes != expected:
        raise ReceiptValidationError("JUnit population differs from exact expected node set")
    return junit_counts
