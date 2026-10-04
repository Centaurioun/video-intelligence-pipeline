"""Fail-closed validation for the one authorized H3-E02 dependency materialization."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

TASK_ID = "H3-E02"
CONTROLLER_BASE = "0f5b2c22965870578a4f57bd5fdcf84569c07a89"
DEPENDENCY_SHA = "5a092cd27f7eebfa61c6e2736e537aa0f2899d24"
MERGE_SHA = "75034492ed565a68df1d1aedf47f7da400a1c804"
EXECUTION_BASE = "435050190ed520704d8b4d1cdd83718a0623b54c"
GENERATION_HEAD = "cb1739fe380cf707d3717a9a630c07f4a0a86abd"
RECONCILIATION_REF = ".orchestration/remaining-work/runs/H3-E02/dependency-materialization-reconciliation.json"
RECONCILIATION_SHA256 = "d06b605fa8fdfb1d432d1b8777fc23b6126d82c893d5bba90f8c9cae2c3e0b2f"
EXPECTED_OVERLAY = ".orchestration/remaining-work/prompts/H3-E02/overlay-successor-004.json"


def is_materialized_base_candidate(
    task_id: str,
    overlay: dict,
    *,
    overlay_ref: str | None = None,
) -> bool:
    """Identify records carrying a pinned marker for the one historical E02 exception."""
    if task_id == TASK_ID and overlay_ref == EXPECTED_OVERLAY:
        return True
    refs = overlay.get("dependency_materialization_reconciliation_ref")
    return any((
        overlay.get("base_sha") == EXECUTION_BASE,
        overlay.get("candidate_sha") == DEPENDENCY_SHA,
        overlay.get("candidate_tree") == "994030816eca9db050a3ba53945baeb31b6c11a3",
        overlay.get("dependency_heads") == {"H3-E01": DEPENDENCY_SHA},
        overlay.get("reconciled_at_head") == EXECUTION_BASE,
        isinstance(refs, dict)
        and (refs.get("path") == RECONCILIATION_REF or refs.get("sha256") == RECONCILIATION_SHA256),
    ))


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], text=True, capture_output=True)


def _blob(root: Path, revision: str, path: str) -> str | None:
    result = _git(root, "rev-parse", "--verify", f"{revision}:{path}")
    return result.stdout.strip() if result.returncode == 0 else None


def validate_materialized_base(
    root: Path,
    task_id: str,
    node: dict,
    overlay: dict,
    *,
    current_controller_sha: str,
    generated_at_head: str | None = None,
    overlay_ref: str | None = None,
) -> str | None:
    """Return a stable failure code, or None when the exact pinned topology matches."""
    if not is_materialized_base_candidate(task_id, overlay, overlay_ref=overlay_ref):
        return None
    if "dependency_materialization_reconciliation_ref" not in overlay:
        return "materialized_base_metadata_missing"
    if task_id != TASK_ID:
        return "materialized_base_metadata_on_nonmaterialized_task"
    if overlay_ref != EXPECTED_OVERLAY:
        return "materialized_base_overlay_binding_mismatch"
    if current_controller_sha != CONTROLLER_BASE:
        return "materialized_base_controller_base_mismatch"
    if overlay.get("base_sha") != EXECUTION_BASE:
        return "materialized_base_execution_base_mismatch"
    if generated_at_head != GENERATION_HEAD:
        return "materialized_base_generated_at_head_mismatch"

    refs = overlay.get("dependency_materialization_reconciliation_ref")
    if not isinstance(refs, dict) or refs != {
        "disposition": "KEEP_CURRENT_CONTROLLER_WHOLE_FILE",
        "overrides": refs.get("overrides") if isinstance(refs, dict) else None,
        "path": RECONCILIATION_REF,
        "sha256": RECONCILIATION_SHA256,
    }:
        return "materialized_base_reconciliation_binding_mismatch"
    if overlay.get("dependency_heads") != {"H3-E01": DEPENDENCY_SHA}:
        return "materialized_base_dependency_mismatch"
    if overlay.get("candidate_sha") != DEPENDENCY_SHA or overlay.get("candidate_tree") != "994030816eca9db050a3ba53945baeb31b6c11a3":
        return "materialized_base_dependency_tree_mismatch"
    if node.get("dependencies") != [{"node_id": "H3-E01", "kind": "HARD_BUILD_DEPENDENCY"}]:
        return "materialized_base_atlas_dependency_mismatch"
    record_path = root / RECONCILIATION_REF
    try:
        raw = record_path.read_bytes()
        record = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "materialized_base_reconciliation_unavailable"
    if hashlib.sha256(raw).hexdigest() != RECONCILIATION_SHA256:
        return "materialized_base_reconciliation_digest_mismatch"
    if not isinstance(record, dict):
        return "materialized_base_reconciliation_invalid"
    if (
        record.get("schema_version") != "remaining-work-dependency-materialization-reconciliation.v1"
        or record.get("task_id") != TASK_ID
        or record.get("controller_base_sha") != CONTROLLER_BASE
        or record.get("dependency_sha") != DEPENDENCY_SHA
        or record.get("dependency_tree") != "994030816eca9db050a3ba53945baeb31b6c11a3"
        or record.get("materialization_merge_commit") != MERGE_SHA
        or record.get("materialization_merge_tree") != "4515616ccfbc58cfba26a632369945530aaad772"
        or record.get("auto_merge_tree") != "c7af2032fdbc5d0931f159c6462337d36cc7afcf"
        or record.get("semantic_disposition") != "KEEP_CURRENT_CONTROLLER_WHOLE_FILE"
        or overlay.get("reconciled_at_head") != EXECUTION_BASE
        or record.get("task_id") != task_id
        or record.get("extra_conflict_policy") != "STOP"
        or record.get("field_level_merge") is not False
        or record.get("product_conflict_exception") is not False
        or record.get("conflict_paths") != record.get("simulated_conflict_paths")
        or record.get("product_conflicts") != []
        or record.get("source_test_conflict_paths") != []
        or record.get("preservation") != {
            "controller_blobs_preserved_whole_file": True,
            "dependency_commit_is_merge_parent": True,
            "exact_dependency_ancestry": True,
            "historical_e01_evidence_reachable": True,
            "product_and_test_changes_materialized_without_conflicts": True,
        }
    ):
        return "materialized_base_reconciliation_evidence_mismatch"

    if not isinstance(refs.get("overrides"), dict) or refs["overrides"] != record.get("controller_winning_blobs"):
        return "materialized_base_controller_blob_manifest_mismatch"
    merge = _git(root, "cat-file", "-e", f"{MERGE_SHA}^{{commit}}")
    if merge.returncode != 0:
        return "materialized_base_merge_commit_missing"
    for path, blob in record["controller_winning_blobs"].items():
        if _blob(root, CONTROLLER_BASE, path) != blob or _blob(root, MERGE_SHA, path) != blob:
            return "materialized_base_controller_blob_mismatch"
    product_test_blobs = record.get("source_test_merge_blobs")
    if not isinstance(product_test_blobs, dict) or not product_test_blobs:
        return "materialized_base_product_blob_manifest_missing"
    for path, blob in product_test_blobs.items():
        if _blob(root, MERGE_SHA, path) != blob:
            return "materialized_base_product_blob_mismatch"

    parent_line = _git(root, "rev-list", "--parents", "-n", "1", MERGE_SHA)
    if parent_line.returncode != 0 or parent_line.stdout.strip().split()[1:] != [CONTROLLER_BASE, DEPENDENCY_SHA]:
        return "materialized_base_merge_parent_mismatch"
    merge_tree = _git(root, "rev-parse", f"{MERGE_SHA}^{{tree}}")
    if merge_tree.returncode != 0 or merge_tree.stdout.strip() != record.get("materialization_merge_tree"):
        return "materialized_base_merge_tree_mismatch"

    merge_tree_result = _git(root, "merge-tree", "--write-tree", CONTROLLER_BASE, DEPENDENCY_SHA)
    if merge_tree_result.returncode not in (0, 1):
        return "materialized_base_conflict_simulation_unavailable"
    lines = merge_tree_result.stdout.splitlines()
    conflict_paths = sorted(line.rsplit(" in ", 1)[-1].strip() for line in lines if line.startswith("CONFLICT "))
    if lines[0].strip() != record.get("auto_merge_tree") or conflict_paths != sorted(record["conflict_paths"]):
        return "materialized_base_conflict_set_mismatch"

    for sha in (CONTROLLER_BASE, DEPENDENCY_SHA):
        if _git(root, "merge-base", "--is-ancestor", sha, EXECUTION_BASE).returncode != 0:
            return "materialized_base_execution_ancestry_mismatch"
    if _git(root, "merge-base", "--is-ancestor", MERGE_SHA, EXECUTION_BASE).returncode != 0:
        return "materialized_base_merge_not_in_execution_ancestry"
    if _git(root, "merge-base", "--is-ancestor", EXECUTION_BASE, GENERATION_HEAD).returncode != 0:
        return "materialized_base_generation_ancestry_mismatch"
    return None
