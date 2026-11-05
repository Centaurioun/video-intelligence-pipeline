"""Fixed identities and authorization boundaries for PR #258 evidence."""
from __future__ import annotations

from typing import Any


REPOSITORY = "Centaurioun/video-intelligence-pipeline"
SCOPE = "PR258_BOUNDED_ADMISSION"
SCHEMA = "bounded-admission-receipt.v1"
WORKFLOW = ".github/workflows/python-synthetic-smoke.yml"
TEST_PATH = "tests/vip_fvs/unit/test_bounded_admission.py"
NODE_BASELINE_PATH = "tests/contracts/bounded_admission_expected_nodeids.json"
LOCK_PATH = "requirements/gate0.lock"
SOURCE_PATHS = (
    "src/vip_fvs/_bounded_admission_fs.py",
    "src/vip_fvs/bounded_admission.py",
)
ORIGINAL_SOURCE_BLOBS = {
    "src/vip_fvs/_bounded_admission_fs.py": "bc1db5388d419057d0e7cc375283605e8832dd3d",
    "src/vip_fvs/bounded_admission.py": "995f7435979035c86f4735577d9d57d2d2041b40",
}
ORIGINAL_TEST_BLOB = "5ecbbd33d9d136984424cdcb787669b83be4db84"
EXPECTED_NODE_IDS_SHA256 = "4fd239a941011e352cd3e28d7f1413d36881f009a7bae9c3d6255e86ac7fec3f"
REQUIRED_ARTIFACTS = ["bounded-admission-junit.xml", "bounded-admission-receipt.json"]
AUTHORIZATION = {
    "scope": "SYNTHETIC_ONLY",
    "trusted_root_is_independent_source_authorization": False,
    "source_authorization": "CALLER_POLICY_REQUIRED",
    "source_occurrence_id": "NOT_FABRICATED",
    "source_revision_id": "NOT_FABRICATED",
    "real_media_provenance": "NOT_OBSERVED",
    "human_editorial_approval": "NOT_OBSERVED",
    "source_native_pts": "NOT_MEASURED",
    "gate_acceptance": "NOT_CLAIMED",
    "production_export_approval": "NOT_AUTHORIZED",
}
ATTRIBUTION = {
    "canonical_history": "NOT_INCLUDED",
    "lab_results": "NOT_INCLUDED",
    "combined_pass": False,
}
RECEIPT_FIELDS = {
    "schema_version", "lane", "scope", "status", "test_execution_status", "repository",
    "checkout_commit_sha", "checkout_tree_sha", "pr_source_head_sha",
    "pr_base_sha", "pr_merge_sha", "workflow_path", "workflow_blob_sha",
    "implementation_blobs", "test_blob_sha", "dependency_lock_sha256",
    "python_version", "pytest_version", "github_run_id", "github_job_id",
    "logical_job_key", "expected_nodes_sha256", "expected_node_ids",
    "focused_test_path", "collected_node_ids", "executed_node_ids", "counts", "pytest_exit_code",
    "collection_exit_code", "junit_sha256", "blockers", "not_run_node_ids", "required_artifacts",
    "authorization", "evidence_attribution",
}
COUNT_FIELDS = {"collected", "executed", "passed", "failed", "errors", "skipped", "deselected"}


class ReceiptValidationError(ValueError):
    """The receipt cannot support a fail-closed PASS."""


def _validate_receipt_boundaries(receipt: dict[str, Any]) -> None:
    if receipt["required_artifacts"] != REQUIRED_ARTIFACTS:
        raise ReceiptValidationError("required evidence artifact list mismatch")
    if receipt["authorization"] != AUTHORIZATION:
        raise ReceiptValidationError("authorization boundary is missing or promoted")
    if receipt["evidence_attribution"] != ATTRIBUTION:
        raise ReceiptValidationError("receipt incorrectly attributes another evidence lane")
