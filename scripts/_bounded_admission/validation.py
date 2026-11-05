"""Coordinate fail-closed receipt identity and execution-result checks."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .contract import _validate_receipt_boundaries
from .identity_validation import _validate_receipt_header, _validate_receipt_identity
from .node_validation import _validate_node_evidence
from .result_validation import _strict_int, _validate_execution_results


@dataclass(frozen=True)
class ReceiptValidationContext:
    expected_node_ids: list[str]
    expected_node_ids_sha256: str
    expected_identity: dict[str, Any]


def validate_receipt_payload(
    receipt: dict[str, Any], junit_bytes: bytes, context: ReceiptValidationContext,
) -> None:
    _validate_receipt_header(receipt)
    _validate_receipt_identity(receipt, context.expected_identity)
    junit_counts = _validate_node_evidence(
        receipt, junit_bytes, context.expected_node_ids,
        context.expected_node_ids_sha256,
    )
    _validate_execution_results(receipt, context.expected_node_ids, junit_counts)
    _validate_receipt_boundaries(receipt)
