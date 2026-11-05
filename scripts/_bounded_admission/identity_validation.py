"""Receipt envelope and hosted execution identity validation."""
from __future__ import annotations

import re
from typing import Any

from .contract import (
    RECEIPT_FIELDS, REPOSITORY, SCHEMA, SCOPE, TEST_PATH, WORKFLOW,
    ReceiptValidationError,
)


def _validate_receipt_header(receipt: dict[str, Any]) -> None:
    _validate_receipt_shape(receipt)
    _validate_contract_identity(receipt)
    _validate_pass_status(receipt)


def _validate_receipt_shape(receipt: dict[str, Any]) -> None:
    if not isinstance(receipt, dict) or set(receipt) != RECEIPT_FIELDS:
        raise ReceiptValidationError("receipt fields are missing or unexpected")


def _validate_contract_identity(receipt: dict[str, Any]) -> None:
    identity = (receipt["schema_version"], receipt["scope"], receipt["lane"])
    if identity != (SCHEMA, SCOPE, "canonical"):
        raise ReceiptValidationError("receipt schema, scope, or owner lane mismatch")


def _validate_pass_status(receipt: dict[str, Any]) -> None:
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
    _validate_logical_job_key(receipt["logical_job_key"])
    _validate_numeric_job_id(receipt["github_job_id"])
    _validate_run_id(receipt["github_run_id"])


def _validate_logical_job_key(value: Any) -> None:
    if not isinstance(value, str) or not value:
        raise ReceiptValidationError("logical job key is required independently of numeric job ID")


def _validate_numeric_job_id(value: Any) -> None:
    if value is None:
        return
    if type(value) is not int or value <= 0:
        raise ReceiptValidationError("numeric job ID must be a positive observed integer or null")


def _validate_run_id(value: Any) -> None:
    if type(value) is not int or value <= 0:
        raise ReceiptValidationError("GitHub run ID must be a positive integer")


def _validate_git_identity(receipt: dict[str, Any]) -> None:
    fields = (
        "checkout_commit_sha", "checkout_tree_sha", "pr_source_head_sha",
        "pr_base_sha", "workflow_blob_sha", "test_blob_sha",
    )
    _validate_sha_fields(receipt, fields)
    _validate_merge_checkout_identity(receipt)


def _validate_sha_fields(receipt: dict[str, Any], fields: tuple[str, ...]) -> None:
    for field in fields:
        if not _valid_sha(receipt[field]):
            raise ReceiptValidationError(f"invalid Git SHA: {field}")


def _validate_merge_checkout_identity(receipt: dict[str, Any]) -> None:
    merge_sha = receipt["pr_merge_sha"]
    if not _valid_sha(merge_sha):
        raise ReceiptValidationError("invalid PR merge SHA")
    if merge_sha != receipt["checkout_commit_sha"]:
        raise ReceiptValidationError("PR merge SHA differs from actual checkout commit")
    if merge_sha == receipt["pr_source_head_sha"]:
        raise ReceiptValidationError("PR merge SHA cannot be substituted with source head SHA")


def _valid_sha(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _validate_receipt_identity(receipt: dict[str, Any], expected_identity: dict[str, Any]) -> None:
    for field, value in expected_identity.items():
        if receipt.get(field) != value:
            raise ReceiptValidationError(f"receipt identity mismatch: {field}")
    _validate_repository_and_selection(receipt)
    _validate_job_identity(receipt)
    _validate_git_identity(receipt)
    if receipt["implementation_blobs"] != expected_identity.get("implementation_blobs"):
        raise ReceiptValidationError("implementation blob identity mismatch")
