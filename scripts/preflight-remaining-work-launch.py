#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from remaining_work_contracts import authorized_self_transition, produced_blob_mismatches
from remaining_work_authority import validate_implementation_authority

BUILD_STATES = {"BUILD_GREEN", "VERIFY_READY", "VERIFYING", "VERIFIED"}
SOFT_BUILD_STATES = BUILD_STATES | {"REPAIRING"}
LANE_FOR_STATE = {"READY": "BUILD", "VERIFY_READY": "VERIFY", "REPAIRING": "REPAIR"}
ALLOWED_CONTROL_PREFIXES = (
    ".orchestration/remaining-work/prompts/",
    ".orchestration/remaining-work/launch-packs/",
    ".orchestration/remaining-work/verification/",
    ".orchestration/remaining-work/bootstrap/",
    ".orchestration/remaining-work/reconciliation/",
    "docs/project/",
)
ALLOWED_CONTROL_EXACT = {".orchestration/remaining-work/controller-state.json"}
E02_RECONCILIATION_DEPENDENCY_SHA = "5a092cd27f7eebfa61c6e2736e537aa0f2899d24"
E02_RECONCILIATION_DEPENDENCY_TREE = "994030816eca9db050a3ba53945baeb31b6c11a3"
E02_RECONCILIATION_CONTROLLER_BASE_SHA = "0f5b2c22965870578a4f57bd5fdcf84569c07a89"
E02_RECONCILIATION_RECORD_REF = ".orchestration/remaining-work/runs/H3-E02/dependency-materialization-reconciliation.json"
E02_RECONCILIATION_CONFLICT_BLOBS = {
    ".orchestration/remaining-work/atlas/atlas.json": {
        "controller": "61c6dac477427cc44ab9b782bc06c517daa67b69",
        "dependency": "6889365ecbf10de6d9c7fdf743e6bab93452aa05",
    },
    ".orchestration/remaining-work/atlas/contract-registry.json": {
        "controller": "ec94c2ac5e2a13fe09acad0ee8a2759ab59ac8a8",
        "dependency": "fa6394848059cdc2503c8bbec555ebbefd523ee9",
    },
    ".orchestration/remaining-work/prompts/H3-E01/overlay-repair-001.json": {
        "controller": "49464509e1998d510766acb0d157e31a34707401",
        "dependency": "e8a3d4ba415bb01d2fb6f0f9721fdfbda5fcb248",
    },
    ".orchestration/remaining-work/prompts/H3-E02/overlay-successor-001.json": {
        "controller": "4316e3ff05f124ceff052d6cdbd1149f8b7b2e48",
        "dependency": "5137faa55d5c8de55e46c0428bfea605a5470c2a",
    },
    ".orchestration/remaining-work/prompts/H3-E03/overlay-successor-001.json": {
        "controller": "7a737e235ce2836d58636bec19ebfbf200bb8f5a",
        "dependency": "6c7504a5d4b2956533ea72eec0e287b739a3260b",
    },
    ".orchestration/remaining-work/runs/H3-E01/verification/contract-delta-reconciliation.json": {
        "controller": "2f9b73ee36dda6efd84aaa15101169109efcf5c1",
        "dependency": "1542948aa089c016b09927724230ab962f598774",
    },
    ".orchestration/remaining-work/runs/H3-E01/verification/problem-reconciliation.json": {
        "controller": "f299d525a53b4ecdcde532d2e4e571d904a90f26",
        "dependency": "d4447fa93aaa2c6ad712bc2778176ac9e0505dce",
    },
    ".orchestration/remaining-work/runs/H3-E01/verification/repair-verification.json": {
        "controller": "210a56559a7cd61a01442da69f662e3e09b0b309",
        "dependency": "5554baff62fbd145efbcd6c76bcafe462eac10a5",
    },
}
E02_RECONCILIATION_CONFLICT_PATHS = tuple(sorted(E02_RECONCILIATION_CONFLICT_BLOBS))


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(root: Path, *args: str, check: bool = True):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def _result(task_id: str, status: str, *, recommended_state=None, checks=None, problems=None, **extra):
    out = {
        "task_id": task_id,
        "status": status,
        "recommended_state": recommended_state,
        "checks": checks or {},
        "problems": problems or [],
    }
    out.update(extra)
    return out


def _dependency_satisfied(state: str, kind: str) -> bool:
    if kind == "INDEPENDENT":
        return True
    if kind == "SOFT_BUILD_DEPENDENCY":
        return state in SOFT_BUILD_STATES
    if kind == "HARD_BUILD_DEPENDENCY":
        return state in BUILD_STATES
    if kind == "HARD_VERIFY_DEPENDENCY":
        return state == "VERIFIED"
    return False


def _repo_path(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.split("#", 1)[0]
    if "@" in raw and raw.startswith(("docs/", "src/", "tests/", "experiments/", "schemas/", "scripts/", ".orchestration/")):
        raw = raw.split("@", 1)[0]
    if raw == "AGENTS.md" or raw.startswith(("docs/", "src/", "tests/", "experiments/", "schemas/", "scripts/", ".orchestration/")):
        return raw.rstrip("/")
    return None


def _paths_overlap(a: str, b: str) -> bool:
    aa, bb = a.rstrip("/"), b.rstrip("/")
    return aa == bb or aa.startswith(bb + "/") or bb.startswith(aa + "/")


def _resolve_current_main(root: Path) -> tuple[str, str]:
    origin = _git(root, "rev-parse", "--verify", "origin/main", check=False)
    if origin.returncode == 0:
        return "origin/main", origin.stdout.strip()
    local = _git(root, "rev-parse", "--verify", "main", check=False)
    if local.returncode == 0:
        return "main", local.stdout.strip()
    raise RuntimeError("cannot_resolve_canonical_main")


def validate_e02_reconciliation_declaration(record: dict) -> str | None:
    """Validate the one owner-adjudicated E02 conflict set without broad merge rules."""
    if record.get("task_id") != "H3-E02":
        return "reconciliation_task_mismatch"
    if record.get("dependency_sha") != E02_RECONCILIATION_DEPENDENCY_SHA:
        return "reconciliation_dependency_sha_mismatch"
    if record.get("conflict_paths") != list(E02_RECONCILIATION_CONFLICT_PATHS):
        return "reconciliation_conflict_set_mismatch"
    if record.get("semantic_disposition") != "KEEP_CURRENT_CONTROLLER_WHOLE_FILE":
        return "reconciliation_disposition_mismatch"
    if record.get("field_level_merge") is not False:
        return "reconciliation_field_merge_forbidden"
    if record.get("controller_winning_blobs") != {
        path: blobs["controller"] for path, blobs in E02_RECONCILIATION_CONFLICT_BLOBS.items()
    }:
        return "reconciliation_controller_blob_mismatch"
    if record.get("dependency_blobs") != {
        path: blobs["dependency"] for path, blobs in E02_RECONCILIATION_CONFLICT_BLOBS.items()
    }:
        return "reconciliation_dependency_blob_mismatch"
    if record.get("product_conflicts") or record.get("product_conflict_exception"):
        return "reconciliation_product_conflict_exception_forbidden"
    return None


def _merge_tree_conflict_paths(output: str) -> list[str]:
    paths = []
    for line in output.splitlines():
        if line.startswith("CONFLICT (") and ": " in line and " in " in line:
            paths.append(line.rsplit(" in ", 1)[1])
    return sorted(set(paths))


def validate_e02_product_test_materialization(
    record: dict,
    dependency_paths: list[str],
    auto_merge_blobs: dict[str, str | None],
    materialized_blobs: dict[str, str | None],
) -> str | None:
    """Require every E01 source/test delta to match Git's exact conflict-free merge result."""
    expected_paths = sorted(dependency_paths)
    if record.get("source_test_paths_from_dependency") != expected_paths:
        return "reconciliation_product_test_path_set_mismatch"
    expected_blobs = record.get("source_test_merge_blobs")
    if not isinstance(expected_blobs, dict) or sorted(expected_blobs) != expected_paths:
        return "reconciliation_product_test_blob_set_mismatch"
    if expected_blobs != auto_merge_blobs or materialized_blobs != auto_merge_blobs:
        return "reconciliation_product_test_bytes_mismatch"
    return None


def validate_e02_reconciliation_trees(
    record: dict, auto_merge_tree: str, materialized_tree: str
) -> str | None:
    if record.get("auto_merge_tree") != auto_merge_tree:
        return "reconciliation_auto_merge_tree_mismatch"
    if record.get("materialization_merge_tree") != materialized_tree:
        return "reconciliation_materialization_tree_mismatch"
    return None


def validate_e02_reconciliation_binding(root: Path, overlay: dict) -> str | None:
    """Verify E02's immutable reconciliation record, conflict simulation and ancestry."""
    ref = overlay.get("dependency_materialization_reconciliation_ref")
    if not isinstance(ref, dict) or ref.get("path") != E02_RECONCILIATION_RECORD_REF:
        return "reconciliation_binding_missing_or_wrong_path"
    if ref.get("disposition") != "KEEP_CURRENT_CONTROLLER_WHOLE_FILE":
        return "reconciliation_binding_disposition_mismatch"
    record_path = root / E02_RECONCILIATION_RECORD_REF
    try:
        raw = record_path.read_bytes()
        record = json.loads(raw)
    except Exception:
        return "reconciliation_record_missing_or_invalid"
    if not isinstance(record, dict):
        return "reconciliation_record_missing_or_invalid"
    if not isinstance(ref.get("sha256"), str) or hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        return "reconciliation_record_sha256_mismatch"
    if record.get("schema_version") != "remaining-work-dependency-materialization-reconciliation.v1":
        return "reconciliation_schema_mismatch"
    problem = validate_e02_reconciliation_declaration(record)
    if problem:
        return problem
    if record.get("dependency_tree") != E02_RECONCILIATION_DEPENDENCY_TREE:
        return "reconciliation_dependency_tree_mismatch"
    if record.get("controller_base_sha") != E02_RECONCILIATION_CONTROLLER_BASE_SHA:
        return "reconciliation_controller_base_mismatch"

    simulation = _git(
        root,
        "merge-tree",
        "--write-tree",
        E02_RECONCILIATION_CONTROLLER_BASE_SHA,
        E02_RECONCILIATION_DEPENDENCY_SHA,
        check=False,
    )
    actual_conflicts = _merge_tree_conflict_paths(simulation.stdout + simulation.stderr)
    if actual_conflicts != list(E02_RECONCILIATION_CONFLICT_PATHS):
        return "reconciliation_conflict_simulation_mismatch"
    if record.get("simulated_conflict_paths") != actual_conflicts:
        return "reconciliation_conflict_set_mismatch"

    for path, blobs in E02_RECONCILIATION_CONFLICT_BLOBS.items():
        for rev, key in (
            (E02_RECONCILIATION_CONTROLLER_BASE_SHA, "controller"),
            (E02_RECONCILIATION_DEPENDENCY_SHA, "dependency"),
        ):
            actual = _git(root, "rev-parse", f"{rev}:{path}", check=False)
            if actual.returncode or actual.stdout.strip() != blobs[key]:
                return f"reconciliation_{key}_blob_mismatch"
        materialized = _git(root, "rev-parse", f"{record.get('materialization_merge_commit')}:{path}", check=False)
        if materialized.returncode or materialized.stdout.strip() != blobs["controller"]:
            return "reconciliation_materialized_controller_blob_mismatch"

    merge_sha = record.get("materialization_merge_commit")
    parents = _git(root, "rev-list", "--parents", "-n", "1", str(merge_sha), check=False)
    if parents.returncode:
        return "reconciliation_materialization_commit_missing"
    parent_ids = parents.stdout.strip().split()[1:]
    if parent_ids != [E02_RECONCILIATION_CONTROLLER_BASE_SHA, E02_RECONCILIATION_DEPENDENCY_SHA]:
        return "reconciliation_materialization_parents_mismatch"
    merge_tree = _git(root, "rev-parse", f"{merge_sha}^{{tree}}", check=False)
    if merge_tree.returncode:
        return "reconciliation_materialization_tree_mismatch"
    auto_merge_tree = next((line.strip() for line in simulation.stdout.splitlines() if line.strip()), "")
    if not auto_merge_tree or len(auto_merge_tree) not in (40, 64):
        return "reconciliation_auto_merge_tree_missing"
    tree_problem = validate_e02_reconciliation_trees(
        record, auto_merge_tree, merge_tree.stdout.strip()
    )
    if tree_problem:
        return tree_problem
    dependency_source_test_paths = _git(
        root,
        "diff",
        "--name-only",
        f"{E02_RECONCILIATION_CONTROLLER_BASE_SHA}..{E02_RECONCILIATION_DEPENDENCY_SHA}",
        "--",
        "src",
        "tests",
        check=False,
    )
    if dependency_source_test_paths.returncode:
        return "reconciliation_product_test_diff_unavailable"
    paths = sorted(path for path in dependency_source_test_paths.stdout.splitlines() if path)
    auto_blobs: dict[str, str | None] = {}
    materialized_blobs: dict[str, str | None] = {}
    for path in paths:
        auto_blob = _git(root, "rev-parse", f"{auto_merge_tree}:{path}", check=False)
        result_blob = _git(root, "rev-parse", f"{merge_sha}:{path}", check=False)
        auto_blobs[path] = auto_blob.stdout.strip() if auto_blob.returncode == 0 else None
        materialized_blobs[path] = result_blob.stdout.strip() if result_blob.returncode == 0 else None
    product_test_problem = validate_e02_product_test_materialization(
        record, paths, auto_blobs, materialized_blobs
    )
    if product_test_problem:
        return product_test_problem
    base_sha = overlay.get("base_sha")
    for ancestor in (E02_RECONCILIATION_DEPENDENCY_SHA, merge_sha):
        check = _git(root, "merge-base", "--is-ancestor", str(ancestor), str(base_sha), check=False)
        if check.returncode:
            return "reconciliation_dependency_not_materialized"
    return None


def packet_preflight(
    root: Path,
    task_id: str,
    overlay_path: Path,
    *,
    operation_class: str | None = None,
) -> dict:
    root = Path(root).resolve()
    overlay_path = Path(overlay_path)
    if not overlay_path.is_absolute():
        overlay_path = root / overlay_path
    checks = {}

    try:
        atlas = _load(root / ".orchestration/remaining-work/atlas/atlas.json")
        index = _load(root / ".orchestration/remaining-work/prompts/index.json")
        registry = _load(root / ".orchestration/remaining-work/atlas/contract-registry.json")
        overlay = _load(overlay_path)
    except Exception as exc:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=[f"load_error:{exc}"])

    by_id = {n.get("id"): n for n in atlas.get("nodes", []) if isinstance(n, dict)}
    node = by_id.get(task_id)
    if node is None:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["task_missing_from_atlas"])
    if overlay.get("task_id") != task_id:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["overlay_task_mismatch"])

    lane = LANE_FOR_STATE.get(node.get("state"))
    if lane is None:
        state = node.get("state")
        recommendation = "STALE_IN_FLIGHT" if state == "STALE_IN_FLIGHT" else "BLOCKED"
        return _result(task_id, "FAIL", recommended_state=recommendation, problems=[f"task_not_launchable:{state}"])
    checks["lane"] = lane

    if lane in {"VERIFY", "REPAIR"}:
        candidate_sha = (node.get("candidate_generation") or {}).get("sha")
        if not candidate_sha:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["candidate_generation_missing"])
        if _git(root, "cat-file", "-e", f"{candidate_sha}^{{commit}}", check=False).returncode != 0:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["candidate_commit_missing"])
        checks["candidate_generation"] = candidate_sha

    core_ref = node.get("prompt_core_ref")
    core_path = root / core_ref
    try:
        core_bytes = core_path.read_bytes()
        meta = _load(core_path.with_name("core.json"))["prompt_core"]
    except Exception as exc:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=[f"core_load_error:{exc}"])

    digest = hashlib.sha256(core_bytes).hexdigest()
    idx = next((e for e in index.get("entries", []) if e.get("task_id") == task_id), None)
    declared = {
        node.get("prompt_core_sha256"),
        meta.get("sha256"),
        idx.get("sha256") if idx else None,
    }
    checks["core_hash"] = digest
    if declared != {digest}:
        return _result(task_id, "FAIL", recommended_state="DIRTY_BY_CONTRACT_DELTA", checks=checks, problems=["core_hash_mismatch"])

    for field in ("dependencies", "write_domain", "consumed_contracts"):
        if meta.get(field) != node.get(field):
            return _result(task_id, "FAIL", recommended_state="DIRTY_BY_CONTRACT_DELTA", checks=checks, problems=[f"core_atlas_{field}_mismatch"])
    if meta.get("executor_mode") != node.get("executor_mode") or meta.get("resource_class") != node.get("resource_class"):
        return _result(task_id, "FAIL", recommended_state="DIRTY_BY_CONTRACT_DELTA", checks=checks, problems=["executor_or_resource_mismatch"])

    lane_operation = {
        "BUILD": "IMPLEMENTATION_AND_TEST_EXECUTION",
        "VERIFY": "VERIFICATION_AND_EVIDENCE_ADOPTION",
        "REPAIR": "IMPLEMENTATION_AND_TEST_EXECUTION",
    }.get(lane, lane)
    requested_operation = operation_class or lane_operation
    if node.get("implementation_authorization_required") is True:
        node_authority_ref = node.get("implementation_authorization_ref")
        if not isinstance(node_authority_ref, dict):
            return _result(
                task_id,
                "FAIL",
                recommended_state="BLOCKED",
                checks=checks,
                problems=["implementation_authorization_ref_missing"],
            )
        if overlay.get("implementation_authorization_ref") != node_authority_ref:
            return _result(
                task_id,
                "FAIL",
                recommended_state="BLOCKED",
                checks=checks,
                problems=["implementation_authorization_overlay_mismatch"],
            )
        declared_operation = overlay.get("requested_operation_class")
        if declared_operation != lane_operation:
            return _result(
                task_id,
                "FAIL",
                recommended_state="BLOCKED",
                checks=checks,
                problems=["implementation_authorization_operation_mismatch"],
            )
    authority_problem, authority_digest = validate_implementation_authority(
        root, node, meta, digest, requested_operation
    )
    if authority_problem:
        return _result(
            task_id,
            "FAIL",
            recommended_state="BLOCKED",
            checks=checks,
            problems=[authority_problem],
        )
    if node.get("implementation_authorization_required") is True:
        checks["implementation_authority"] = "MATCH"
        checks["implementation_authorization_sha256"] = authority_digest

    registry_by_id = {e.get("id"): e for e in registry.get("entries", []) if isinstance(e, dict)}
    if produced_blob_mismatches(root, node, registry_by_id):
        return _result(
            task_id,
            "FAIL",
            recommended_state="DIRTY_BY_CONTRACT_DELTA",
            checks=checks,
            problems=["produced_contract_fingerprint_mismatch"],
        )
    for contract in node.get("consumed_contracts") or []:
        current = registry_by_id.get(contract.get("id"))
        current_fingerprint = current.get("fingerprint") if current else None
        if current is None or (
            current_fingerprint != contract.get("fingerprint")
            and not authorized_self_transition(
                root,
                node,
                contract,
                current_fingerprint,
                registry_by_id,
            )
        ):
            return _result(
                task_id,
                "FAIL",
                recommended_state="DIRTY_BY_CONTRACT_DELTA",
                checks=checks,
                problems=[f"contract_fingerprint_mismatch:{contract.get('id')}"],
            )
    checks["contract_fingerprints"] = "MATCH"

    dependency_heads = overlay.get("dependency_heads") or {}
    expected_dependency_ids = set()
    for dep in node.get("dependencies") or []:
        dep_id, kind = dep.get("node_id"), dep.get("kind")
        if kind == "INDEPENDENT":
            continue
        expected_dependency_ids.add(dep_id)
        upstream = by_id.get(dep_id)
        if upstream is None or not _dependency_satisfied(upstream.get("state"), kind):
            return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=[f"dependency_not_ready:{dep_id}:{kind}"])
        candidate_sha = (upstream.get("candidate_generation") or {}).get("sha")
        if not candidate_sha or dependency_heads.get(dep_id) != candidate_sha:
            return _result(task_id, "FAIL", recommended_state="STALE_IN_FLIGHT", checks=checks, problems=[f"dependency_head_mismatch:{dep_id}"])
        if _git(root, "cat-file", "-e", f"{candidate_sha}^{{commit}}", check=False).returncode != 0:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=[f"dependency_commit_missing:{dep_id}"])
    if set(dependency_heads) != expected_dependency_ids:
        return _result(task_id, "FAIL", recommended_state="STALE_IN_FLIGHT", checks=checks, problems=["dependency_head_set_mismatch"])
    checks["dependencies"] = "MATCH"

    node_problem_ids = set(node.get("problem_ids") or [])
    overlay_problem_ids = set(overlay.get("open_problem_ids") or [])
    if node_problem_ids != overlay_problem_ids:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["problem_set_mismatch"])
    if lane in {"BUILD", "VERIFY"} and overlay_problem_ids:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["open_problems_present"])
    if lane in {"BUILD", "VERIFY"} and (overlay.get("contract_deltas") or []):
        return _result(task_id, "FAIL", recommended_state="DIRTY_BY_CONTRACT_DELTA", checks=checks, problems=["contract_deltas_present"])
    checks["problems_and_deltas"] = "CLEAR_OR_LANE_APPROPRIATE"

    resource_class = node.get("resource_class")
    overlay_leases = overlay.get("resource_leases") or {}
    atlas_leases = atlas.get("resource_leases") or {}
    lease = overlay_leases.get(resource_class)
    atlas_lease = atlas_leases.get(resource_class)
    if not isinstance(lease, int) or lease <= 0:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=[f"resource_lease_unavailable:{resource_class}"])
    if lease != atlas_lease:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=[f"resource_lease_mismatch:{resource_class}"])
    checks["resource_lease"] = lease

    base_sha = overlay.get("base_sha")
    if not isinstance(base_sha, str) or not base_sha:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["missing_base_sha"])
    if _git(root, "cat-file", "-e", f"{base_sha}^{{commit}}", check=False).returncode != 0:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["base_commit_missing"])
    if task_id == "H3-E02":
        reconciliation_problem = validate_e02_reconciliation_binding(root, overlay)
        if reconciliation_problem:
            return _result(
                task_id,
                "FAIL",
                recommended_state="BLOCKED",
                checks=checks,
                problems=[reconciliation_problem],
            )
        checks["dependency_materialization_reconciliation"] = "MATCH"

    try:
        current_main_ref, current_main_sha = _resolve_current_main(root)
    except RuntimeError as exc:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=[str(exc)])
    checks["current_main_ref"] = current_main_ref
    checks["current_main_sha"] = current_main_sha

    if _git(root, "merge-base", "--is-ancestor", base_sha, current_main_sha, check=False).returncode != 0:
        return _result(task_id, "FAIL", recommended_state="STALE_IN_FLIGHT", checks=checks, problems=["base_not_ancestor_of_current_main"])

    if base_sha != current_main_sha:
        diff = _git(root, "diff", "--name-only", f"{base_sha}..{current_main_sha}", check=False)
        if diff.returncode != 0:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", checks=checks, problems=["cannot_diff_base_to_main"])
        changed = [line for line in diff.stdout.splitlines() if line]
        scopes = [p.rstrip("/") for p in node.get("write_domain") or []]
        for item in meta.get("read_scope") or []:
            repo_path = _repo_path(item)
            if repo_path and repo_path not in {
                ".orchestration/remaining-work/CONTROLLER_START_HERE.md",
                ".orchestration/remaining-work/atlas/atlas.json",
            }:
                scopes.append(repo_path)
        relevant = []
        for path in changed:
            if path in ALLOWED_CONTROL_EXACT or path.startswith(ALLOWED_CONTROL_PREFIXES):
                continue
            if any(_paths_overlap(path, scope) for scope in scopes):
                relevant.append(path)
        if relevant:
            return _result(
                task_id,
                "FAIL",
                recommended_state="STALE_IN_FLIGHT",
                checks=checks,
                problems=["task_relevant_main_delta:" + ",".join(sorted(relevant))],
            )
    checks["base_to_main_relevant_delta"] = "NONE"

    return _result(
        task_id,
        "PASS",
        checks=checks,
        lane=lane,
        base_sha=base_sha,
        current_main_sha=current_main_sha,
        branch=overlay.get("branch"),
        workspace_action="CREATE_ISOLATED_WORKTREE" if overlay.get("worktree") is None else "VERIFY_DECLARED_WORKTREE",
    )


def workspace_preflight(root: Path, task_id: str, overlay_path: Path, worktree: Path) -> dict:
    root = Path(root).resolve()
    worktree = Path(worktree).resolve()
    overlay_path = Path(overlay_path)
    if not overlay_path.is_absolute():
        overlay_path = root / overlay_path

    packet = packet_preflight(root, task_id, overlay_path)
    if packet.get("status") != "PASS":
        return packet

    try:
        overlay = _load(overlay_path)
        atlas = _load(root / ".orchestration/remaining-work/atlas/atlas.json")
    except Exception as exc:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=[f"load_error:{exc}"])

    node = next((n for n in atlas.get("nodes", []) if n.get("id") == task_id), None)
    if node is None:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["task_missing_from_atlas"])
    lane = LANE_FOR_STATE.get(node.get("state"))

    if not worktree.exists():
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["worktree_missing"])
    if _git(worktree, "rev-parse", "--is-inside-work-tree", check=False).returncode != 0:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["not_a_git_worktree"])

    status = _git(worktree, "status", "--porcelain", check=False)
    if status.returncode != 0 or status.stdout.strip():
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["worktree_not_clean"])

    branch = _git(worktree, "branch", "--show-current", check=False).stdout.strip()
    expected_branch = overlay.get("branch")
    head_sha = _git(worktree, "rev-parse", "HEAD", check=False).stdout.strip()
    workspace_checks = {}

    if lane == "VERIFY":
        candidate_sha = (node.get("candidate_generation") or {}).get("sha")
        if head_sha != candidate_sha:
            return _result(task_id, "FAIL", recommended_state="STALE_IN_FLIGHT", problems=["verify_head_not_exact_candidate"])
        if branch and branch != expected_branch:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=[f"branch_mismatch:{branch}:{expected_branch}"])
        workspace_checks["candidate_generation"] = candidate_sha
    else:
        if not branch or branch != expected_branch:
            return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=[f"branch_mismatch:{branch}:{expected_branch}"])

    if lane in {"BUILD", "REPAIR"} and worktree == root:
        return _result(task_id, "FAIL", recommended_state="BLOCKED", problems=["write_lane_requires_isolated_worktree"])

    base_sha = overlay.get("base_sha")
    if lane in {"BUILD", "REPAIR"} and _git(
        worktree, "merge-base", "--is-ancestor", base_sha, head_sha, check=False
    ).returncode != 0:
        return _result(task_id, "FAIL", recommended_state="STALE_IN_FLIGHT", problems=["workspace_head_not_descendant_of_base"])

    dependency_materialization = {}
    for dep_id, dep_sha in (overlay.get("dependency_heads") or {}).items():
        if _git(worktree, "merge-base", "--is-ancestor", dep_sha, head_sha, check=False).returncode != 0:
            return _result(
                task_id,
                "FAIL",
                recommended_state="STALE_IN_FLIGHT",
                problems=[f"dependency_not_materialized:{dep_id}"],
            )
        dependency_materialization[dep_id] = dep_sha
    workspace_checks["dependency_materialization"] = dependency_materialization

    return _result(
        task_id,
        "PASS",
        checks=workspace_checks,
        lane=lane,
        base_sha=base_sha,
        head_sha=head_sha,
        branch=branch,
        worktree=str(worktree),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed Remaining Work launch preflight")
    parser.add_argument("phase", choices=["packet", "workspace"])
    parser.add_argument("--root", default=None)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--overlay", required=True)
    parser.add_argument("--worktree")
    parser.add_argument("--operation-class")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    if args.phase == "packet":
        result = packet_preflight(
            root,
            args.task_id,
            Path(args.overlay),
            operation_class=args.operation_class,
        )
    else:
        if not args.worktree:
            parser.error("--worktree is required for workspace phase")
        result = workspace_preflight(root, args.task_id, Path(args.overlay), Path(args.worktree))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
