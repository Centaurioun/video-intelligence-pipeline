#!/usr/bin/env python3
"""Fail-closed validation for the canonical historical pytest-node inventory."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any


OWNER_REPOSITORY = "Centaurioun/video-intelligence-pipeline"
CANONICAL_BASE_SHA = "bee314b92981b9ae7ea38d83fe2dbae120c474e4"
EXPECTED_PULL_REQUEST_BASE_SHA = "269cbaacfb8e5dfb1689025372c148c6b615aed8"
TASK1_HEAD_SHA = "5acfc076287555d669de7da9ccb044d48c132301"
TASK2_PULL_REQUEST_NUMBER = 265
TASK2_HEAD_REF = "codex/canonical-history-task2-20261105"
EXPECTED_NODE_COUNT = 33
EXPECTED_NODEIDS_SHA256 = "8248fbf704f0ebba5e877a26106ab9e8b77a9b7a92fd5695a7f4e2820002b016"
ORACLE_PATH = "tests/contracts/canonical_history_expected_nodeids.json"
WORKFLOW_PATH = ".github/workflows/canonical-history-regressions.yml"
ORACLE_PROVENANCE = {
    "repository": "Centaurioun/video-intelligence-pipeline-2",
    "design_path": "docs/ai-studio-tasks/POST_MEGA17_TEST_LANE_SEPARATION_DESIGN.md",
    "design_commit": "5b713e9452e447701af49fa04cca89dffe473b5a",
    "design_blob": "7fae19f14c03e09e838a79b3837f6eee86f64722",
    "section": "5.3",
}
ARCHIVE_REF = "archive/history/branch-preservation-v3-20261008"
ARCHIVE_CANONICAL_REF = "refs/remotes/origin/archive/history/branch-preservation-v3-20261008"
ARCHIVE_COMMIT = "0dce7a2a4c5b429fac94ebba0088b85e99c6296c"
ARCHIVE_BLOB = "d3d7a4611e375317e651049bceb345fe0d879744"


class ManifestValidationError(ValueError):
    """Raised when manifest identity, ownership, or pinned dependencies fail."""


@dataclass(frozen=True)
class ReceiptValidation:
    disposition: str
    blockers: tuple[str, ...]


def validate_execution_receipt(receipt: Any, *, expected_python: str) -> ReceiptValidation:
    """Fail closed unless a run receipt proves the exact canonical-history execution."""
    if not isinstance(receipt, dict):
        return ReceiptValidation("BLOCKED", ("receipt is not an object",))
    expected = _read_oracle(Path(__file__).resolve().parents[1] / ORACLE_PATH)
    root = Path(__file__).resolve().parents[1]
    blockers = _validate_receipt_identity(receipt, expected, expected_python, root)
    blockers.extend(_validate_dependency_inventory(receipt))
    blockers.extend(_validate_execution_evidence(receipt, expected))
    blockers.extend(_validate_run_identity(receipt, root))
    return ReceiptValidation("PASS" if not blockers else "BLOCKED", tuple(blockers))


def _validate_receipt_identity(
    receipt: dict[str, Any],
    expected_nodeids: list[str],
    expected_python: str,
    root: Path,
) -> list[str]:
    blockers = _validate_expected_context(receipt, expected_nodeids)
    blockers.extend(_validate_checkout_workflow(receipt, root))
    blockers.extend(_validate_artifact_digests(receipt, root))
    blockers.extend(_validate_python_version(receipt, expected_python))
    blockers.extend(_validate_digest_formats(receipt))
    return blockers


def _validate_expected_context(receipt: dict[str, Any], expected_nodeids: list[str]) -> list[str]:
    blockers: list[str] = []
    expected_fields = {
        "workflow_path": WORKFLOW_PATH,
        "repository": OWNER_REPOSITORY,
        "canonical_base_sha": CANONICAL_BASE_SHA,
        "expected_nodeids": expected_nodeids,
        "collected_nodeids": expected_nodeids,
    }
    for field, value in expected_fields.items():
        if receipt.get(field) != value:
            blockers.append(f"{field} mismatch")

    return blockers


def _validate_checkout_workflow(receipt: dict[str, Any], root: Path) -> list[str]:
    blockers: list[str] = []
    actual_checkout = _run_git(root, "rev-parse", "HEAD").decode("ascii", errors="replace").strip()
    actual_tree = _run_git(root, "rev-parse", "HEAD^{tree}").decode("ascii", errors="replace").strip()
    if receipt.get("checkout_sha") != actual_checkout:
        blockers.append("checkout_sha identity mismatch")
    if receipt.get("checkout_tree_sha") != actual_tree:
        blockers.append("checkout_tree_sha identity mismatch")
    try:
        workflow_blob = _run_git(root, "rev-parse", f"{actual_checkout}:{WORKFLOW_PATH}").decode("ascii", errors="replace").strip()
        working_tree_blob = _run_git(root, "hash-object", WORKFLOW_PATH).decode("ascii", errors="replace").strip()
    except ManifestValidationError:
        workflow_blob = working_tree_blob = None
    if receipt.get("workflow_sha") != workflow_blob or workflow_blob is None:
        blockers.append("workflow blob identity mismatch")
    if working_tree_blob != workflow_blob:
        blockers.append("working-tree workflow differs from checkout commit")

    return blockers


def _validate_artifact_digests(receipt: dict[str, Any], root: Path) -> list[str]:
    blockers: list[str] = []
    for field, relative_path in (
        ("manifest_sha256", "docs/testing/POST_MEGA17_CANONICAL_HISTORY_TEST_MANIFEST.json"),
        ("oracle_sha256", ORACLE_PATH),
        ("lockfile_sha256", "requirements/gate0.lock"),
    ):
        try:
            actual_digest = hashlib.sha256((root / relative_path).read_bytes()).hexdigest()
        except OSError:
            actual_digest = None
        if receipt.get(field) != actual_digest:
            blockers.append(f"{field} identity mismatch")

    return blockers


def _validate_python_version(receipt: dict[str, Any], expected_python: str) -> list[str]:
    blockers: list[str] = []
    version = receipt.get("python_version")
    if not isinstance(version, str) or not (version == expected_python or version.startswith(expected_python + ".")):
        blockers.append("Python interpreter identity mismatch")

    return blockers


def _validate_digest_formats(receipt: dict[str, Any]) -> list[str]:
    return _invalid_digest_fields(
        receipt,
        ("workflow_sha", "checkout_sha", "checkout_tree_sha"),
        40,
    ) + _invalid_digest_fields(
        receipt,
        ("manifest_sha256", "oracle_sha256", "lockfile_sha256"),
        64,
    )


def _invalid_digest_fields(receipt: dict[str, Any], fields: tuple[str, ...], length: int) -> list[str]:
    return [
        f"{field} missing or malformed"
        for field in fields
        if not _is_hex_digest(receipt.get(field), length)
    ]


def _is_hex_digest(value: Any, length: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


def _dependency_inventory_shape_error(dependencies: Any) -> str | None:
    error = "installed dependency inventory missing, duplicated, or unsorted"
    if not isinstance(dependencies, list):
        return error
    if any(not isinstance(item, str) for item in dependencies):
        return error
    if dependencies != sorted(set(dependencies)):
        return error
    return None


def _dependency_consistency_blockers(receipt: dict[str, Any], dependencies: list[str]) -> list[str]:
    blockers: list[str] = []
    dependency_bytes = (json.dumps(dependencies, separators=(",", ":")) + "\n").encode("utf-8")
    if hashlib.sha256(dependency_bytes).hexdigest() != receipt.get("installed_dependencies_sha256"):
        blockers.append("installed dependency inventory digest mismatch")
    versions = {
        item.partition("==")[0]: item.partition("==")[2]
        for item in dependencies
        if "==" in item
    }
    blockers.extend(_missing_required_dependencies(versions))
    if versions.get("pytest") and receipt.get("pytest_version") != f"pytest {versions['pytest']}":
        blockers.append("pytest version and installed dependency inventory disagree")
    return blockers


def _missing_required_dependencies(versions: dict[str, str]) -> list[str]:
    required = ("pytest", "jsonschema", "numpy", "pillow")
    return [f"installed dependency missing: {name}" for name in required if not versions.get(name)]


def _dependency_digest_format_error(receipt: dict[str, Any]) -> str | None:
    if not _is_hex_digest(receipt.get("installed_dependencies_sha256"), 64):
        return "installed dependency digest missing or malformed"
    return None


def _validate_dependency_inventory(receipt: dict[str, Any]) -> list[str]:
    dependencies = receipt.get("installed_dependencies")
    shape_error = _dependency_inventory_shape_error(dependencies)
    blockers = [shape_error] if shape_error else _dependency_consistency_blockers(receipt, dependencies)
    digest_error = _dependency_digest_format_error(receipt)
    if digest_error:
        blockers.append(digest_error)
    return blockers


def _validate_execution_evidence(receipt: dict[str, Any], expected_nodeids: list[str]) -> list[str]:
    return (
        _validate_run_id_fields(receipt)
        + _validate_run_configuration(receipt)
        + _validate_node_results(receipt, expected_nodeids)
        + _validate_runner_state(receipt)
        + _validate_zero_test_counts(receipt)
        + _validate_execution_counts(receipt)
    )


def _validate_run_id_fields(receipt: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for field in ("run_id", "job_id"):
        if not isinstance(receipt.get(field), str) or re.fullmatch(r"[0-9]+", receipt[field]) is None:
            blockers.append(f"{field} missing")

    return blockers


def _validate_run_configuration(receipt: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if not isinstance(receipt.get("pytest_version"), str) or not receipt["pytest_version"].startswith("pytest "):
        blockers.append("pytest version missing")
    if receipt.get("event_name") not in {"pull_request", "workflow_dispatch"}:
        blockers.append("run does not belong to an authorized workflow event")

    return blockers


def _validate_node_results(receipt: dict[str, Any], expected_nodeids: list[str]) -> list[str]:
    results = receipt.get("node_results")
    if not isinstance(results, dict):
        return ["node-level execution results mismatch or contain non-PASS result"]
    if set(results) != set(expected_nodeids):
        return ["node-level execution results mismatch or contain non-PASS result"]
    if any(value != "PASS" for value in results.values()):
        return ["node-level execution results mismatch or contain non-PASS result"]
    return []


def _validate_runner_state(receipt: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if receipt.get("collection_error") is not False or receipt.get("runner_started") is not True:
        blockers.append("collection error or runner did not start")
    if receipt.get("junit_present") is not True or receipt.get("junit_consistent") is not True:
        blockers.append("JUnit evidence missing or inconsistent")

    return blockers


def _validate_zero_test_counts(receipt: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for field in ("failures", "errors", "skips", "deselected"):
        if receipt.get(field) != 0:
            blockers.append(f"{field} is not zero")

    return blockers


def _validate_execution_counts(receipt: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if receipt.get("pytest_exit_code") != 0 or receipt.get("executed_count") != EXPECTED_NODE_COUNT:
        blockers.append("pytest did not execute all 33 nodes successfully")
    return blockers


def pull_request_event_identity() -> dict[str, Any] | None:
    """Read immutable PR identity fields from the runner-provided event payload."""
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        return None
    try:
        payload = json.loads(Path(event_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("pull_request"), dict):
        return None
    pull_request = payload["pull_request"]
    base = pull_request.get("base")
    head = pull_request.get("head")
    if not isinstance(base, dict) or not isinstance(head, dict):
        return None
    base_repo = base.get("repo")
    head_repo = head.get("repo")
    if not isinstance(base_repo, dict) or not isinstance(head_repo, dict):
        return None
    return {
        "pr_number": payload.get("number"),
        "pr_base_repository": base_repo.get("full_name"),
        "pr_base_ref": base.get("ref"),
        "pr_base_sha": base.get("sha"),
        "pr_head_repository": head_repo.get("full_name"),
        "pr_head_ref": head.get("ref"),
        "pr_head_sha": head.get("sha"),
    }


def _validate_pr_event_binding(receipt: dict[str, Any]) -> list[str]:
    event_identity = pull_request_event_identity()
    if event_identity is None:
        return ["GitHub pull_request event identity unavailable"]
    blockers = _validate_event_receipt_match(receipt, event_identity)
    blockers.extend(_validate_authorized_event_identity(event_identity))
    if event_identity.get("pr_head_sha") != receipt.get("candidate_sha"):
        blockers.append("PR head and candidate SHA mismatch")
    return blockers


def _validate_event_receipt_match(
    receipt: dict[str, Any], event_identity: dict[str, Any]
) -> list[str]:
    for field, event_value in event_identity.items():
        receipt_value = receipt.get(field)
        if type(receipt_value) is not type(event_value) or receipt_value != event_value:
            return ["pull_request receipt differs from GitHub event identity"]
    return []


def _validate_authorized_event_identity(event_identity: dict[str, Any]) -> list[str]:
    expected_identity = {
        "pr_number": TASK2_PULL_REQUEST_NUMBER,
        "pr_base_repository": OWNER_REPOSITORY,
        "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_PULL_REQUEST_BASE_SHA,
        "pr_head_repository": OWNER_REPOSITORY,
        "pr_head_ref": TASK2_HEAD_REF,
    }
    blockers = []
    for field, expected_value in expected_identity.items():
        event_value = event_identity.get(field)
        if type(event_value) is not type(expected_value) or event_value != expected_value:
            blockers.append(f"unauthorized pull_request {field}")
    return blockers


def _validate_pr_merge_checkout(receipt: dict[str, Any], root: Path) -> list[str]:
    blockers: list[str] = []
    merge_sha = receipt.get("pr_merge_sha")
    if not isinstance(merge_sha, str) or re.fullmatch(r"[0-9a-f]{40}", merge_sha) is None:
        actual_tree = None
        parents: list[str] = []
    else:
        try:
            actual_tree = _run_git(root, "rev-parse", f"{merge_sha}^{{tree}}").decode("ascii").strip()
            parents = _run_git(root, "rev-list", "--parents", "-n", "1", merge_sha).decode("ascii").split()
        except ManifestValidationError:
            actual_tree = None
            parents = []

    if actual_tree != receipt.get("checkout_tree_sha"):
        blockers.append("PR merge checkout tree identity mismatch")
    expected_parents = [merge_sha, receipt.get("pr_base_sha"), receipt.get("pr_head_sha")]
    if parents != expected_parents:
        blockers.append("PR merge commit parents do not match base and head")
    return blockers


def _validate_task1_base_ancestry(receipt: dict[str, Any], root: Path) -> list[str]:
    base_sha = receipt.get("pr_base_sha")
    if not isinstance(base_sha, str) or re.fullmatch(r"[0-9a-f]{40}", base_sha) is None:
        return ["Task 1 HEAD is not an ancestor of PR base"]
    try:
        _run_git(root, "merge-base", "--is-ancestor", TASK1_HEAD_SHA, base_sha)
    except ManifestValidationError:
        return ["Task 1 HEAD is not an ancestor of PR base"]
    return []


def _validate_pr_run_object_ids(receipt: dict[str, Any]) -> list[str]:
    blockers = []
    for field in ("pr_base_sha", "pr_head_sha", "pr_merge_sha", "candidate_sha"):
        if not isinstance(receipt.get(field), str) or re.fullmatch(r"[0-9a-f]{40}", receipt[field]) is None:
            blockers.append(f"{field} missing or malformed")
    if receipt.get("pr_base_sha") != EXPECTED_PULL_REQUEST_BASE_SHA:
        blockers.append("stale or mismatched PR base SHA")
    if receipt.get("pr_head_sha") != receipt.get("candidate_sha"):
        blockers.append("PR head and candidate SHA mismatch")
    return blockers


def _validate_pr_run_environment(receipt: dict[str, Any]) -> list[str]:
    blockers = []
    workflow_run_id = os.environ.get("GITHUB_RUN_ID")
    if not workflow_run_id or receipt.get("run_id") != workflow_run_id:
        blockers.append("receipt run ID does not match current GitHub run")
    if not receipt.get("pr_merge_sha") or receipt.get("checkout_sha") != receipt.get("pr_merge_sha"):
        blockers.append("PR merge checkout identity mismatch")
    expected_merge_sha = os.environ.get("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA")
    if not expected_merge_sha or receipt.get("pr_merge_sha") != expected_merge_sha:
        blockers.append("PR merge SHA does not match current GitHub checkout")
    return blockers


def _validate_pull_request_run_identity(receipt: dict[str, Any], root: Path) -> list[str]:
    blockers = _validate_pr_run_object_ids(receipt)
    blockers.extend(_validate_pr_event_binding(receipt))
    blockers.extend(_validate_pr_run_environment(receipt))
    blockers.extend(_validate_pr_merge_checkout(receipt, root))
    blockers.extend(_validate_task1_base_ancestry(receipt, root))
    return blockers


def _validate_run_identity(receipt: dict[str, Any], root: Path | None = None) -> list[str]:
    if receipt.get("event_name") != "pull_request":
        if receipt.get("candidate_sha") != receipt.get("checkout_sha"):
            return ["workflow-dispatch candidate and checkout SHA mismatch"]
        return []
    root = root or Path(__file__).resolve().parents[1]
    return _validate_pull_request_run_identity(receipt, root)


# Each catalog entry is (repository-relative path, Git object type, full object ID).
EXPECTED_ARTIFACTS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "A04-BASE": (
        (".orchestration/remaining-work/prompts/H3-A04", "tree", "ea057c01b346821affa7c7034e70301b4b58d586"),
        (".orchestration/remaining-work/prompts/H3-A04/core.md", "blob", "e8d9627ca904df95c0f92f901bd7af7ae1a81e0e"),
        (".orchestration/remaining-work/prompts/H3-A04/core.json", "blob", "67e10666b23f00ae5c2537dd49a76f45b5909c8e"),
    ),
    "A04-V101": (
        (".orchestration/remaining-work/prompts/H3-A04/v1.0.1", "tree", "5cbcf60cde84f497b2b11c0c86cd0354e972882c"),
        (".orchestration/remaining-work/prompts/H3-A04/v1.0.1/core.md", "blob", "5692c46bb742ba4189e84178f1d52872f4078c23"),
        (".orchestration/remaining-work/prompts/H3-A04/v1.0.1/core.json", "blob", "2c0266784cc794ba8faa364e7851b48b5dd29c67"),
    ),
    "C05-V101": (
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.1", "tree", "ff5861bdd2a5bf5cebdcb2fdce16a482c27a6fa1"),
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.1/core.md", "blob", "cfca61b9d548fedb292fb69893291543a25938ea"),
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.1/core.json", "blob", "567229f5dfd1c70672669d3f17920b1eab855dfb"),
    ),
    "C05-V102": (
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.2", "tree", "3cd44414f5f11f4628ebe2f5d5b22853d4526110"),
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.2/core.md", "blob", "0d87e024234488232f161773f314b73ac1db0a33"),
        (".orchestration/remaining-work/prompts/H3-C05/v1.0.2/core.json", "blob", "b4ad22ada8b9f88acfd4c10a9dfebfe5edb3a5b0"),
    ),
    "ATLAS-INDEX": (
        (".orchestration/remaining-work/atlas/atlas.json", "blob", "29565bc63cb4e2d107b56ebd071f4744912dab35"),
        (".orchestration/remaining-work/prompts/index.json", "blob", "bfa809a6f5d4cf1b72a35cc28b11c392554dad23"),
    ),
    "DECISIONS": (
        ("docs/decisions/2026-10-26-h3-a04-option-b-owner-adoption-v101.md", "blob", "9ea3f9e62412fdab0bc871ed581f2b7e1facfc4a"),
        ("docs/decisions/2026-10-26-h3-c05-owner-adoption-v102.md", "blob", "34ff5db4dbcf6891c4380d87000bb0ce2dc8b20f"),
    ),
    "G2-EXEC": (
        ("docs/agent-runs/2026-10-25-gate2-reliability-execution", "tree", "053323754451385be73381ed5e80f9f90b17b97d"),
    ),
    "G2-EVIDENCE": (
        ("docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence", "tree", "d5a6ad5fa24395094b2ff62e2a5a38504e9bb670"),
        ("docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/BUNDLE_MANIFEST.json", "blob", "5cba3ec6c9de424aef985f6bb4bdae6e55166e67"),
        ("docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2/receipt.json", "blob", "927188590b3153f9cfbbba7071ce7f210a5e8274"),
        ("docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/run-v2-confirmation/receipt.json", "blob", "b51a7ef7bf277aed03620b11cd861e9684789a5f"),
    ),
    "G2-RECON": (
        ("docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation", "tree", "a614db4f4514488c0e276a788c2d70eefd54f4fc"),
        ("docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md", "blob", "7a2fa4ed519e99477b4747c319853e7b164a688f"),
        ("docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/report-values.json", "blob", "69d45bda990d50d79a13ec2c3e77f31e287086cd"),
    ),
    "G2-M001": (
        (".orchestration/remaining-work/runs/H3-F03/measurement/metrics-001", "tree", "f51dbadbb4a9245df0a38c94669ab1bf7e63a7c2"),
        (".orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/measurement.json", "blob", "67d76bdbff95c3f785bf16e08e8b32884fcd8b90"),
    ),
    "G2-M003": (
        (".orchestration/remaining-work/runs/H3-F03/measurement/metrics-003", "tree", "746781310f92f54c5a8ae6142e5b52f1dbdee8a2"),
        (".orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/measurement.json", "blob", "92b7a55dbe16740ab337309f20bc3fdccdc9681b"),
    ),
    "G2-SOURCE": (
        ("src/gate2/measure.py", "blob", "c8d68e019d7b4340346f02162fd2e0cc8c7c936d"),
        ("src/gate2/verify.py", "blob", "dd997e3977a8665ec8d5ce63e012e6eb4fa89444"),
    ),
}
EXPECTED_GIT_OBJECTS = {
    ARCHIVE_COMMIT: "commit",
    ARCHIVE_BLOB: "blob",
    "345f9526d54f4fbd582c15f4b0f613bc8ab3996e": "commit",
    "daea7e43cfae051a56927daaf51da5e2a221759d": "tree",
    "d8c42ba7c276e8df86991904efaf0dc09ed5fd01": "commit",
    "720459d545f387688bd1eae1c9a5656d39b75aee": "tree",
}
EXPECTED_REFS = {ARCHIVE_REF: (ARCHIVE_CANONICAL_REF, ARCHIVE_COMMIT)}


def _ids(path: str, names: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(f"{path}::{name}" for name in names)


# Explicit node-to-dependency ownership is independent of the manifest payload.
_NODE_REQUIREMENTS: dict[str, tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]] = {}


@dataclass(frozen=True)
class NodeRequirements:
    artifacts: tuple[str, ...] = ()
    objects: tuple[str, ...] = ()
    refs: tuple[str, ...] = ()


def _assign(path: str, names: tuple[str, ...], requirements: NodeRequirements) -> None:
    for node_id in _ids(path, names):
        _NODE_REQUIREMENTS[node_id] = (requirements.artifacts, requirements.objects, requirements.refs)


_assign("tests/gate0/unit/test_evidence_projection.py", ("test_capture_frozen_fixture_and_guarantee_limits",), NodeRequirements(objects=(ARCHIVE_COMMIT, ARCHIVE_BLOB), refs=(ARCHIVE_REF,)))
_assign("tests/gate0/unit/test_evidence_seal.py", ("test_tasks12_13_14_16_s9_inventory_is_exact", "test_task15_has_no_successor_behavior_delta"), NodeRequirements(objects=(ARCHIVE_COMMIT, ARCHIVE_BLOB), refs=(ARCHIVE_REF,)))
_assign("tests/gate0/unit/test_h3_a04_governing_core_v101.py", ("test_a04_old_frozen_core_remains_byte_identical",), NodeRequirements(artifacts=("A04-BASE",)))
_assign("tests/gate0/unit/test_h3_a04_governing_core_v101.py", ("test_a04_option_b_core_integrity_and_exact_one_shot_semantics",), NodeRequirements(artifacts=("A04-V101",)))
_assign("tests/gate0/unit/test_h3_adopted_core_atlas_index.py", ("test_owner_adopted_cores_are_exactly_bound_in_atlas_and_prompt_index",), NodeRequirements(artifacts=("A04-V101", "C05-V102", "ATLAS-INDEX")))
_assign("tests/gate0/unit/test_h3_c05_governing_core_v102.py", ("test_c05_old_frozen_core_remains_byte_identical",), NodeRequirements(artifacts=("C05-V101",)))
_assign("tests/gate0/unit/test_h3_c05_governing_core_v102.py", ("test_c05_adopted_core_is_digest_bound_and_consistent_with_producers",), NodeRequirements(artifacts=("C05-V102",)))
_assign("tests/gate0/unit/test_h3_c05_governing_core_v102.py", ("test_c05_read_only_contract_and_restricted_authority",), NodeRequirements(artifacts=("C05-V102", "DECISIONS")))
_assign("tests/gate2/integration/test_report_receipt_reconciliation.py", ("test_evidence_manifest_still_verifies", "test_check_rejects_mutated_carrier_copy"), NodeRequirements(artifacts=("G2-EVIDENCE",)))
_assign("tests/gate2/integration/test_report_receipt_reconciliation.py", ("test_report_values_match_receipts_and_carriers", "test_report_tables_match_carriers", "test_new_report_related_test_count_matches_report", "test_check_rejects_reverted_report_value"), NodeRequirements(artifacts=("G2-EXEC", "G2-RECON")))
_assign("tests/gate2/integration/test_report_receipt_reconciliation.py", ("test_receipts_are_the_committed_ones", "test_reconciliation_record_is_complete"), NodeRequirements(artifacts=("G2-EVIDENCE", "G2-RECON")))
_assign("tests/gate2/integration/test_scale_restart_decision.py", ("test_receipt_binds_exact_dependencies_and_synthetic_scope", "test_only_carried_metrics_are_measured_and_unavailable_metrics_are_explicit", "test_workload_bounds_and_freeze_are_recorded_before_measurements"), NodeRequirements(artifacts=("G2-M001",)))
_assign("tests/gate2/integration/test_scale_restart_decision.py", ("test_rebuilt_metrics_003_binds_git_objects_frozen_preregistration_and_exact_carriers",), NodeRequirements(artifacts=("G2-M003", "G2-SOURCE"), objects=("345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "daea7e43cfae051a56927daaf51da5e2a221759d", "d8c42ba7c276e8df86991904efaf0dc09ed5fd01", "720459d545f387688bd1eae1c9a5656d39b75aee")))
_assign("tests/gate2/integration/test_synthetic_run_execution.py", ("test_bounded_run_measures_every_preregistered_metric", "test_interruption_resumes_from_journal_without_duplicate_writes", "test_integrity_verification_detects_tampered_artifacts", "test_repeated_runs_reproduce_identity_but_not_wall_clock", "test_cli_run_executes_and_reports_disposition"), NodeRequirements(objects=("345f9526d54f4fbd582c15f4b0f613bc8ab3996e", "daea7e43cfae051a56927daaf51da5e2a221759d", "d8c42ba7c276e8df86991904efaf0dc09ed5fd01", "720459d545f387688bd1eae1c9a5656d39b75aee")))
_assign("tests/gate2/integration/test_synthetic_run_evidence_bundle.py", ("test_both_runs_self_verified_at_execution_time", "test_fault_injection_evidence_was_derived_from_executed_observations", "test_every_preregistered_metric_has_a_matching_committed_carrier", "test_identity_is_reproducible_across_independent_invocations", "test_durable_journals_are_complete_and_ordered", "test_disposition_justifies_no_additional_mechanism", "test_real_scale_evidence_remains_not_observed"), NodeRequirements(artifacts=("G2-EVIDENCE",)))


EXPECTED_TEST_SOURCE_BLOBS = {
    "tests/gate0/unit/test_evidence_projection.py": "b6fd06d73d8ef9984d105402793598a7b160e052",
    "tests/gate0/unit/test_evidence_seal.py": "e79a4c126bcd27c793ec5f65d5e57885034c829a",
    "tests/gate0/unit/test_h3_a04_governing_core_v101.py": "35e06f421d7ceeabaa68e433b675b7f9f57be481",
    "tests/gate0/unit/test_h3_adopted_core_atlas_index.py": "2624ba19b788aa904c71ec994dbe0cede2ca5adf",
    "tests/gate0/unit/test_h3_c05_governing_core_v102.py": "cd0196e03e289758dd1baa1f758f0bce9814a9ba",
    "tests/gate2/integration/test_report_receipt_reconciliation.py": "d1159f47fc071725ed0161c5c18d07122b8571c2",
    "tests/gate2/integration/test_scale_restart_decision.py": "d40fe01f9a6f671c529377e87b3e860eed6bba71",
    "tests/gate2/integration/test_synthetic_run_execution.py": "e336697d4a8c7d81d3efb1dc9b8796dbad53613c",
    "tests/gate2/integration/test_synthetic_run_evidence_bundle.py": "47cfdd410379a15bb7fe04a1a89de178d8c87325",
}

ROOT_FIELDS = {
    "schema_version", "lane_id", "owner_repository", "canonical_base_sha",
    "python_versions", "expected_node_count", "expected_nodeids_sha256",
    "oracle_path", "oracle_provenance", "artifact_catalog",
    "git_object_catalog", "ref_catalog", "nodes",
}
NODE_FIELDS = {
    "node_id", "owner_repository", "test_path", "test_source_blob",
    "required_artifacts", "required_git_objects", "required_refs", "prior_status",
}
OID_RE = re.compile(r"^[0-9a-f]{40}$")


def _fail(message: str) -> None:
    raise ManifestValidationError(message)


def _canonical_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _safe_relative_path(value: Any, *, label: str) -> tuple[str, ...]:
    _validate_path_text(value, label)
    path = PurePosixPath(value)
    _validate_relative_parts(path, value, label)
    _validate_canonical_path(path, value, label)
    return path.parts


def _validate_path_text(value: Any, label: str) -> None:
    if not isinstance(value, str):
        _fail(f"{label}: invalid relative path")
    if not value:
        _fail(f"{label}: invalid relative path")
    if "\\" in value:
        _fail(f"{label}: invalid relative path")
    if "\x00" in value:
        _fail(f"{label}: invalid relative path")


def _validate_canonical_path(path: PurePosixPath, value: str, label: str) -> None:
    if path.as_posix() != value:
        _fail(f"{label}: non-canonical relative path {value!r}")


def _validate_relative_parts(path: PurePosixPath, value: str, label: str) -> None:
    if path.is_absolute():
        _fail(f"{label}: unsafe relative path {value!r}")
    parts = path.parts
    _validate_relative_components(parts, value, label)


def _validate_relative_components(parts: tuple[str, ...], value: str, label: str) -> None:
    if not parts:
        _fail(f"{label}: unsafe relative path {value!r}")
    if ":" in parts[0] or any(part in {"", ".", ".."} for part in parts):
        _fail(f"{label}: unsafe relative path {value!r}")


def _run_git(repo_root: Path, *args: str) -> bytes:
    env = os.environ.copy()
    env.update({
        "GIT_LITERAL_PATHSPECS": "1",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
    })
    try:
        result = subprocess.run(
            ["git", *args], cwd=repo_root, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        _fail(f"git command unavailable or timed out: {exc}")
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        _fail(f"git {' '.join(args)} failed: {detail or result.returncode}")
    return result.stdout


def _object_type(repo_root: Path, object_id: str, expected_type: str, *, label: str) -> None:
    if not isinstance(object_id, str) or not OID_RE.fullmatch(object_id):
        _fail(f"{label}: invalid full Git object ID")
    actual = _run_git(repo_root, "cat-file", "-t", object_id).decode("ascii", errors="replace").strip()
    if actual != expected_type:
        _fail(f"{label}: expected {expected_type}, found {actual!r}")


def _parse_tree_entry(record: bytes, *, label: str) -> tuple[str, str, str, str]:
    try:
        metadata, name = record.split(b"\t", 1)
        mode, kind, object_id = metadata.split(b" ", 2)
        return (mode.decode("ascii"), kind.decode("ascii"), object_id.decode("ascii"), name.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        _fail(f"{label}: malformed Git tree entry")


def _tree_child(repo_root: Path, tree_oid: str, name: str, *, label: str) -> tuple[str, str, str]:
    listing = _run_git(repo_root, "ls-tree", "-z", tree_oid, "--", name)
    entries = [_parse_tree_entry(row, label=label) for row in listing.split(b"\0") if row]
    matches = [entry for entry in entries if entry[3] == name]
    if len(matches) != 1:
        _fail(f"{label}: path component is missing or ambiguous: {name!r}")
    mode, kind, object_id, _ = matches[0]
    return mode, kind, object_id


def _tree_path_object(repo_root: Path, base_tree: str, path_value: Any, *, label: str) -> tuple[str, str]:
    parts = _safe_relative_path(path_value, label=label)
    tree_oid = base_tree
    for index, part in enumerate(parts):
        mode, kind, object_id = _tree_child(repo_root, tree_oid, part, label=label)
        is_final = index == len(parts) - 1
        if is_final:
            return _final_tree_object(mode, kind, object_id, label=label)
        tree_oid = _child_tree_object((mode, kind, object_id), part=part, label=label)
    _fail(f"{label}: empty path")


def _final_tree_object(mode: str, kind: str, object_id: str, *, label: str) -> tuple[str, str]:
    if mode == "120000" or kind not in {"blob", "tree"}:
        _fail(f"{label}: symlink or unsupported Git entry")
    return kind, object_id


def _child_tree_object(entry: tuple[str, str, str], *, part: str, label: str) -> str:
    mode, kind, object_id = entry
    if kind != "tree" or mode != "040000":
        _fail(f"{label}: non-tree or symlink path component: {part!r}")
    return object_id


def _read_oracle(path: Path) -> list[str]:
    _reject_symlink_path(path)
    value = _load_json(path, label="independent oracle")
    return _validate_oracle_value(value)


def _reject_symlink_path(path: Path) -> None:
    current = path
    while current != current.parent:
        if current.is_symlink():
            _fail("independent oracle path contains a symlink")
        current = current.parent


def _validate_oracle_value(value: Any) -> list[str]:
    _validate_oracle_shape(value)
    _validate_oracle_identity(value)
    return value


def _validate_oracle_shape(value: Any) -> None:
    if not isinstance(value, list) or len(value) != EXPECTED_NODE_COUNT:
        _fail("independent oracle must be a 33-item JSON array")
    if any(not isinstance(item, str) or not item for item in value):
        _fail("independent oracle contains an invalid node ID")


def _validate_oracle_identity(value: list[str]) -> None:
    if value != sorted(value) or len(value) != len(set(value)):
        _fail("independent oracle must be sorted and unique")
    actual_digest = hashlib.sha256(_canonical_json_bytes(value)).hexdigest()
    if actual_digest != EXPECTED_NODEIDS_SHA256:
        _fail("independent oracle digest mismatch")


def _load_json(path: Path, *, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        _fail(f"{label}: cannot read valid JSON: {exc}")


def _assert_fields(value: Any, expected: set[str], *, label: str) -> None:
    if not isinstance(value, dict):
        _fail(f"{label}: expected JSON object")
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        _fail(f"{label}: fields mismatch (missing={missing}, extra={extra})")


def _catalog_entries(catalog: Any) -> dict[str, tuple[tuple[str, str, str], ...]]:
    if not isinstance(catalog, dict):
        _fail("artifact catalog must be an object")
    if set(catalog) != set(EXPECTED_ARTIFACTS):
        _fail("artifact catalog keys differ from pinned contract")
    result: dict[str, tuple[tuple[str, str, str], ...]] = {}
    for group, raw_entries in catalog.items():
        result[group] = _catalog_group_entries(group, raw_entries)
    return result


def _catalog_group_entries(group: str, raw_entries: Any) -> tuple[tuple[str, str, str], ...]:
    if not isinstance(raw_entries, list):
        _fail(f"artifact catalog {group}: expected list")
    entries = [_artifact_entry(group, index, raw) for index, raw in enumerate(raw_entries)]
    if len(entries) != len(set(entries)):
        _fail(f"artifact catalog {group}: duplicate pinned path")
    expected_entries = tuple(sorted(EXPECTED_ARTIFACTS[group]))
    if tuple(sorted(entries)) != expected_entries:
        _fail(f"artifact catalog {group}: pinned path/object set mismatch")
    return tuple(entries)


def _artifact_entry(group: str, index: int, raw: Any) -> tuple[str, str, str]:
    label = f"artifact {group}[{index}]"
    _assert_fields(raw, {"path", "object_type", "object_id"}, label=label)
    path = raw["path"]
    _safe_relative_path(path, label=label)
    object_type = raw["object_type"]
    object_id = raw["object_id"]
    if object_type not in {"blob", "tree"}:
        _fail(f"{label}: invalid object type")
    if not isinstance(object_id, str) or not OID_RE.fullmatch(object_id):
        _fail(f"{label}: invalid object ID")
    return path, object_type, object_id


def _catalog_objects(catalog: Any) -> dict[str, str]:
    if not isinstance(catalog, list):
        _fail("Git object catalog must be a list")
    result: dict[str, str] = {}
    for index, item in enumerate(catalog):
        oid, kind = _object_catalog_entry(index, item)
        if oid in result:
            _fail(f"Git object catalog[{index}]: duplicate object")
        result[oid] = kind
    if result != EXPECTED_GIT_OBJECTS:
        _fail("Git object catalog differs from pinned contract")
    return result


def _object_catalog_entry(index: int, item: Any) -> tuple[str, str]:
    label = f"Git object catalog[{index}]"
    _assert_fields(item, {"object_id", "object_type"}, label=label)
    oid, kind = item["object_id"], item["object_type"]
    if not isinstance(oid, str) or not OID_RE.fullmatch(oid):
        _fail(f"{label}: invalid object ID")
    if kind not in {"blob", "tree", "commit"}:
        _fail(f"{label}: invalid object type")
    return oid, kind


def _catalog_refs(catalog: Any) -> dict[str, tuple[str, str]]:
    if not isinstance(catalog, list):
        _fail("ref catalog must be a list")
    result = {}
    for index, item in enumerate(catalog):
        name, full_ref, oid = _ref_catalog_entry(index, item)
        if name in result:
            _fail(f"ref catalog[{index}]: duplicate ref")
        result[name] = (full_ref, oid)
    if result != EXPECTED_REFS:
        _fail("ref catalog differs from pinned contract")
    return result


def _ref_catalog_entry(index: int, item: Any) -> tuple[str, str, str]:
    label = f"ref catalog[{index}]"
    _assert_fields(item, {"name", "canonical_ref", "object_id"}, label=label)
    name, full_ref, oid = item["name"], item["canonical_ref"], item["object_id"]
    _validate_ref_names(label, name, full_ref)
    _validate_ref_oid(label, oid)
    return name, full_ref, oid


def _validate_ref_names(label: str, name: Any, full_ref: Any) -> None:
    _validate_ref_name(label, name)
    _validate_canonical_ref(label, full_ref)


def _validate_ref_name(label: str, name: Any) -> None:
    if not isinstance(name, str) or not name:
        _fail(f"{label}: invalid ref name")


def _validate_canonical_ref(label: str, full_ref: Any) -> None:
    if not isinstance(full_ref, str) or not full_ref:
        _fail(f"{label}: invalid canonical ref")
    if full_ref.startswith("-") or ".." in full_ref.split("/"):
        _fail(f"{label}: unsafe canonical ref")


def _validate_ref_oid(label: str, oid: Any) -> None:
    if not isinstance(oid, str) or not OID_RE.fullmatch(oid):
        _fail(f"{label}: invalid object ID")


def _validate_node_requirements(node: dict[str, Any], node_id: str) -> None:
    expected = _NODE_REQUIREMENTS.get(node_id)
    if expected is None:
        _fail(f"node is not authorized by the dependency contract: {node_id}")
    expected_artifacts, expected_objects, expected_refs = expected
    for field, wanted in (
        ("required_artifacts", expected_artifacts),
        ("required_git_objects", expected_objects),
        ("required_refs", expected_refs),
    ):
        values = node[field]
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            _fail(f"node {node_id}: {field} must be a string array")
        if len(values) != len(set(values)) or set(values) != set(wanted):
            _fail(f"node {node_id}: {field} differs from pinned dependency contract")


def _resolve_repo_root(repo_root: str | Path) -> Path:
    try:
        root = Path(repo_root).resolve(strict=True)
        top = Path(_run_git(root, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve(strict=True)
    except (OSError, ManifestValidationError) as exc:
        _fail(f"repo root unavailable: {exc}")
    if top != root:
        _fail("repo-root must be the Git worktree root")
    return root


def _validate_manifest_header(manifest: Any) -> None:
    _assert_fields(manifest, ROOT_FIELDS, label="manifest")
    _validate_manifest_identity(manifest)
    _validate_manifest_oracle(manifest)


def _validate_manifest_identity(manifest: dict[str, Any]) -> None:
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        _fail("manifest schema version must be integer 1")
    if manifest["lane_id"] != "canonical-history":
        _fail("manifest schema or lane identity mismatch")
    if manifest["owner_repository"] != OWNER_REPOSITORY or manifest["canonical_base_sha"] != CANONICAL_BASE_SHA:
        _fail("manifest owner repository or canonical base mismatch")
    if manifest["python_versions"] != [3.11, 3.14] or manifest["expected_node_count"] != EXPECTED_NODE_COUNT:
        _fail("manifest interpreter or expected node count mismatch")


def _validate_manifest_oracle(manifest: dict[str, Any]) -> None:
    if manifest["expected_nodeids_sha256"] != EXPECTED_NODEIDS_SHA256 or manifest["oracle_path"] != ORACLE_PATH:
        _fail("manifest oracle identity mismatch")
    if manifest["oracle_provenance"] != ORACLE_PROVENANCE:
        _fail("manifest oracle provenance mismatch")


def _validate_nodes(nodes: Any, oracle: list[str]) -> dict[str, dict[str, Any]]:
    if not isinstance(nodes, list):
        _fail("manifest nodes must be an array")
    by_id: dict[str, dict[str, Any]] = {}
    for index, node in enumerate(nodes):
        node_id = _validate_node_record(index, node)
        if node_id in by_id:
            _fail(f"nodes[{index}]: duplicate node ID")
        by_id[node_id] = node

    node_ids = set(by_id)
    if len(node_ids) != EXPECTED_NODE_COUNT or node_ids != set(oracle):
        _fail("manifest node IDs are not exactly equal to the independent oracle")
    if set(by_id) != set(_NODE_REQUIREMENTS):
        _fail("oracle node set differs from the pinned ownership/dependency contract")
    return by_id


def _validate_node_record(index: int, node: Any) -> str:
    _assert_fields(node, NODE_FIELDS, label=f"nodes[{index}]")
    node_id = node["node_id"]
    if not isinstance(node_id, str) or not node_id:
        _fail(f"nodes[{index}]: invalid node ID")
    _validate_node_owner_status(node, node_id)
    test_path = _validate_node_path(node, node_id)
    _validate_node_source_pin(node, node_id, test_path)
    _validate_node_requirements(node, node_id)
    return node_id


def _validate_node_owner_status(node: dict[str, Any], node_id: str) -> None:
    if node["owner_repository"] != OWNER_REPOSITORY:
        _fail(f"node {node_id}: owner repository mismatch")
    if node["prior_status"] != "UNRESOLVED":
        _fail(f"node {node_id}: prior status must remain UNRESOLVED")


def _validate_node_path(node: dict[str, Any], node_id: str) -> str:
    separator = node_id.find("::")
    if separator <= 0 or separator == len(node_id) - 2:
        _fail(f"node {node_id}: invalid pytest node ID")
    test_path = node_id[:separator]
    if node["test_path"] != test_path:
        _fail(f"node {node_id}: source path does not match node ID")
    _safe_relative_path(test_path, label=f"node {node_id} source")
    return test_path


def _validate_node_source_pin(node: dict[str, Any], node_id: str, test_path: str) -> None:
    source_blob = node["test_source_blob"]
    if not isinstance(source_blob, str) or not OID_RE.fullmatch(source_blob):
        _fail(f"node {node_id}: invalid test-source blob ID")
    expected_blob = EXPECTED_TEST_SOURCE_BLOBS.get(test_path)
    if expected_blob is None or source_blob != expected_blob:
        _fail(f"node {node_id}: test-source blob differs from pinned contract")


def _resolve_base_tree(repo_root: Path) -> str:
    _object_type(repo_root, CANONICAL_BASE_SHA, "commit", label="canonical base")
    base_tree = _run_git(repo_root, "rev-parse", "--verify", f"{CANONICAL_BASE_SHA}^{{tree}}").decode("ascii").strip()
    _object_type(repo_root, base_tree, "tree", label="canonical base tree")
    return base_tree


def _validate_source_blobs(repo_root: Path, base_tree: str, nodes: dict[str, dict[str, Any]]) -> None:
    for node_id, node in nodes.items():
        actual_type, actual_id = _tree_path_object(repo_root, base_tree, node["test_path"], label=f"node {node_id} source")
        if actual_type != "blob" or actual_id != node["test_source_blob"]:
            _fail(f"node {node_id}: source path does not match pinned Git blob")


def _validate_artifacts(repo_root: Path, base_tree: str, catalog: Any) -> None:
    artifacts = _catalog_entries(catalog)
    for group, entries in artifacts.items():
        for path, expected_type, expected_id in entries:
            actual_type, actual_id = _tree_path_object(repo_root, base_tree, path, label=f"artifact {group}")
            if (actual_type, actual_id) != (expected_type, expected_id):
                _fail(f"artifact {group}: pinned path identity mismatch for {path}")


def _validate_git_objects(repo_root: Path, catalog: Any) -> None:
    objects = _catalog_objects(catalog)
    for object_id, object_type in objects.items():
        _object_type(repo_root, object_id, object_type, label="pinned Git object")


def _validate_refs(repo_root: Path, catalog: Any) -> None:
    refs = _catalog_refs(catalog)
    for name, (full_ref, expected_id) in refs.items():
        actual_id = _run_git(repo_root, "show-ref", "--verify", "--hash", full_ref).decode("ascii").strip()
        if actual_id != expected_id:
            _fail(f"required ref {name}: missing or resolves to a different object")
        _object_type(repo_root, actual_id, "commit", label=f"required ref {name}")


def validate_manifest(manifest_path: str | Path, repo_root: str | Path) -> list[str]:
    """Validate exact node ownership and every pinned dependency; return sorted IDs."""
    root = _resolve_repo_root(repo_root)
    manifest = _load_json(Path(manifest_path), label="manifest")
    _validate_manifest_header(manifest)
    oracle = _read_oracle(root / ORACLE_PATH)
    nodes = _validate_nodes(manifest["nodes"], oracle)
    base_tree = _resolve_base_tree(root)
    _validate_source_blobs(root, base_tree, nodes)
    _validate_artifacts(root, base_tree, manifest["artifact_catalog"])
    _validate_git_objects(root, manifest["git_object_catalog"])
    _validate_refs(root, manifest["ref_catalog"])
    return sorted(nodes)


def pinned_node_ids() -> list[str]:
    """Return the independent node-ID contract for informative blocked receipts."""
    return sorted(_NODE_REQUIREMENTS)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="manifest JSON path (relative to repo root or absolute)")
    parser.add_argument("--repo-root", required=True, help="canonical VIP Git worktree root")
    parser.add_argument("--emit-nodeids", action="store_true", help="emit validated node IDs as a JSON array")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.repo_root)
    manifest_path = Path(args.manifest)
    if not manifest_path.is_absolute():
        manifest_path = root / manifest_path
    try:
        node_ids = validate_manifest(manifest_path, root)
    except ManifestValidationError as exc:
        print(f"canonical-history manifest validation failed: {exc}", file=sys.stderr)
        return 2
    if args.emit_nodeids:
        sys.stdout.write(json.dumps(node_ids, ensure_ascii=False, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
