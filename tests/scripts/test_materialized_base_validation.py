from __future__ import annotations

import sys
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from remaining_work_materialized_base import (  # noqa: E402
    A03_OVERLAY,
    A03_PROFILE_ID,
    A03_RECORD,
    A03_PATHS,
    A03_OWNER_AUTH_REF,
    is_materialized_base_candidate,
    _read_bound_json,
    validate_materialized_base,
)
import remaining_work_materialized_base as materialized_base  # noqa: E402


def test_a03_profile_requires_exact_task_and_overlay_binding() -> None:
    overlay = {"task_id": "H3-A03", "profile_id": A03_PROFILE_ID}

    assert is_materialized_base_candidate("H3-A03", overlay, overlay_ref=A03_OVERLAY)
    assert not is_materialized_base_candidate("H3-A03", overlay, overlay_ref="other.json")
    assert not is_materialized_base_candidate("H3-A04", overlay, overlay_ref=A03_OVERLAY)


def test_a03_profile_rejects_missing_record_before_git_admission(tmp_path: Path) -> None:
    overlay = {
        "task_id": "H3-A03",
        "profile_id": A03_PROFILE_ID,
        "profile_version": "1.0.1",
        "controller_base_sha": "1" * 40,
        "dependency_heads": {"H3-A02": "49b62f27fa70f499fac3cab3c3c9dded1054bd2a"},
        "materialization_commit": "2" * 40,
        "base_sha": "2" * 40,
        "generated_at_head": "0" * 40,
        "dependency_materialization_reconciliation_ref": {
            "path": A03_RECORD,
            "sha256": "0" * 64,
        },
    }

    assert validate_materialized_base(
        tmp_path,
        "H3-A03",
        {"dependencies": [{"node_id": "H3-A02", "kind": "HARD_BUILD_DEPENDENCY"}]},
        overlay,
        current_controller_sha="1" * 40,
        generated_at_head="0" * 40,
        overlay_ref=A03_OVERLAY,
    ) == "materialized_base_reconciliation_unavailable"


def test_a03_bound_json_requires_safe_path_and_matching_digest(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.json"
    evidence.write_text('{"status":"ACTIVE"}', encoding="utf-8")
    import hashlib

    digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
    assert _read_bound_json(tmp_path, {"path": "evidence.json", "sha256": digest}) == {"status": "ACTIVE"}
    assert _read_bound_json(tmp_path, {"path": "evidence.json", "sha256": "0" * 64}) is None
    assert _read_bound_json(tmp_path, {"path": "../evidence.json", "sha256": digest}) is None
    assert _read_bound_json(tmp_path, {}) is None


def test_a03_profile_accepts_exact_bound_materialization(tmp_path: Path, monkeypatch) -> None:
    def git(*args: str, cwd: Path = tmp_path, input: str | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd, check=True, text=True, input=input, capture_output=True).stdout.strip()

    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    for path in A03_PATHS:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("common\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "common")
    common = git("rev-parse", "HEAD")

    for branch, value in (("controller", "controller\n"), ("dependency", "dependency\n")):
        git("checkout", "-q", "-b", branch, common)
        for path in A03_PATHS:
            (tmp_path / path).write_text(value, encoding="utf-8")
        git("add", ".")
        git("commit", "-qm", branch)
    controller = git("rev-parse", "controller")
    dependency = git("rev-parse", "dependency")
    controller_tree = git("rev-parse", f"{controller}^{{tree}}")
    dependency_tree = git("rev-parse", f"{dependency}^{{tree}}")
    monkeypatch.setattr(materialized_base, "A03_DEPENDENCY_SHA", dependency)
    monkeypatch.setattr(materialized_base, "A03_DEPENDENCY_TREE", dependency_tree)
    monkeypatch.setattr(materialized_base, "A03_HISTORICAL_CANDIDATE", "a" * 40)
    monkeypatch.setattr(materialized_base, "A03_HISTORICAL_SOURCE_BLOBS", {
        path: git("rev-parse", f"{controller}:{path}") for path in sorted(A03_PATHS)
        if path != "tests/gate0/unit/test_evidence_projection.py"
    })
    git("checkout", "-q", "controller")
    merge = subprocess.run(["git", "merge-tree", "--write-tree", controller, dependency], cwd=tmp_path, text=True, capture_output=True)
    merge_lines = merge.stdout.splitlines()
    conflicts = sorted(line.rsplit(" in ", 1)[-1].strip() for line in merge_lines if line.startswith("CONFLICT "))
    materialization_tree = git("write-tree")
    materialization = git("commit-tree", materialization_tree, "-p", controller, "-p", dependency, input="materialize\n")
    git("checkout", "-q", "-b", "materialized", materialization)

    auth_source = ROOT / "docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json"
    auth_target = tmp_path / A03_OWNER_AUTH_REF["path"]
    auth_target.parent.mkdir(parents=True, exist_ok=True)
    auth_target.write_bytes(auth_source.read_bytes())
    common_ref = {"path": A03_RECORD, "sha256": "pending"}
    path_manifest = {}
    for path in sorted(A03_PATHS):
        controller_blob = git("rev-parse", f"{controller}:{path}")
        dependency_blob = git("rev-parse", f"{dependency}:{path}")
        result_blob = git("rev-parse", f"{materialization}:{path}")
        receipt_path = f".orchestration/reviews/{Path(path).name}.json"
        receipt = {
            "schema_version": "remaining-work-a03-path-review.v1", "task_id": "H3-A03",
            "controller_blob": controller_blob, "dependency_blob": dependency_blob, "result_blob": result_blob,
            "materialization_commit": materialization,
            "frozen_core_sha256": "17799539525c6f9c4f213ebbabe0e6cd77b636447259acfaf8bd0233456b54db",
            "disposition": "ACCEPT", "reviewer": "independent-test-reviewer",
        }
        receipt_target = tmp_path / receipt_path
        receipt_target.parent.mkdir(parents=True, exist_ok=True)
        receipt_target.write_text(json.dumps(receipt), encoding="utf-8")
        receipt_digest = hashlib.sha256(receipt_target.read_bytes()).hexdigest()
        path_manifest[path] = {
            "controller_blob": controller_blob, "dependency_blob": dependency_blob, "result_blob": result_blob,
            "disposition": "REVIEWED_COMBINATION",
            "review_binding": {
                "input_blobs": [controller_blob, dependency_blob], "result_blob": result_blob,
                "materialization_commit": materialization,
                "frozen_core_sha256": receipt["frozen_core_sha256"],
                "receipt_ref": {"path": receipt_path, "sha256": receipt_digest},
                "reviewer": receipt["reviewer"], "disposition": receipt["disposition"],
            },
        }
    record = {
        "schema_version": "remaining-work-a03-materialized-base-reconciliation.v1", "task_id": "H3-A03",
        "profile_id": "H3_A03_MATERIALIZED_BASE_V1", "profile_version": "1.0.1",
        "controller_base_sha": controller, "controller_base_tree": controller_tree,
        "dependency_sha": dependency, "dependency_tree": dependency_tree,
        "materialization_commit": materialization, "materialization_tree": materialization_tree,
        "ordered_parents": [controller, dependency], "merge_base_sha": common,
        "automatic_merge_tree": merge_lines[0], "conflict_paths": conflicts,
        "historical_candidate_sha": materialized_base.A03_HISTORICAL_CANDIDATE,
        "path_manifest": path_manifest,
    }
    record_target = tmp_path / A03_RECORD
    record_target.parent.mkdir(parents=True, exist_ok=True)
    record_target.write_text(json.dumps(record), encoding="utf-8")
    common_ref["sha256"] = hashlib.sha256(record_target.read_bytes()).hexdigest()
    grant_paths = sorted(A03_PATHS | {".orchestration/remaining-work/runs/H3-A03"})

    def add_bound_artifact(path: str, value: dict) -> dict:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value), encoding="utf-8")
        return {"path": path, "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}

    task_grant_ref = add_bound_artifact(".orchestration/grants/a03.json", {
        "schema_version": "remaining-work-task-grant.v1", "task_id": "H3-A03", "status": "ACTIVE",
        "base_sha": controller, "dependency_sha": dependency, "write_domain": grant_paths,
    })
    path_lease_ref = add_bound_artifact(".orchestration/leases/a03-path.json", {
        "schema_version": "remaining-work-path-lease.v1", "task_id": "H3-A03", "status": "ACTIVE",
        "base_sha": controller, "paths": grant_paths,
    })
    resource_lease_ref = add_bound_artifact(".orchestration/leases/a03-resource.json", {
        "schema_version": "remaining-work-resource-lease.v1", "task_id": "H3-A03", "status": "ACTIVE",
        "resource_class": "LIGHTWEIGHT_CPU_TEST", "capacity": 1, "expires_at": "2099-01-01T00:00:00Z",
    })
    git("add", ".")
    git("commit", "-qm", "bind A03 admission evidence")
    generated = git("rev-parse", "HEAD")
    overlay = {
        "task_id": "H3-A03", "profile_id": "H3_A03_MATERIALIZED_BASE_V1", "profile_version": "1.0.1",
        "controller_base_sha": controller, "base_sha": materialization, "materialization_commit": materialization,
        "materialization_tree": materialization_tree, "generated_at_head": generated,
        "dependency_heads": {"H3-A02": dependency}, "dependency_materialization_reconciliation_ref": common_ref,
        "open_problem_ids": [], "contract_deltas": [],
        "contract_fingerprints": {"canonical_contracts": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
                                   "gate0_task4_successor_amendment": "bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96",
                                   "gate0_projection_successor_spec": "d3d7a4611e375317e651049bceb345fe0d879744",
                                   "gate0_projection_successor_plan": "5770a349b2b052e201d9c49b78092cb41bb38d39"},
        "implementation_authorization_ref": A03_OWNER_AUTH_REF,
        "task_grant_ref": task_grant_ref, "exclusive_path_lease_ref": path_lease_ref,
        "resource_lease_ref": resource_lease_ref,
    }
    node = {"dependencies": [{"node_id": "H3-A02", "kind": "HARD_BUILD_DEPENDENCY"}], "consumed_contracts": [
        {"id": key, "fingerprint": value} for key, value in overlay["contract_fingerprints"].items()]}
    validate = lambda value: validate_materialized_base(  # noqa: E731
        tmp_path, "H3-A03", node, value,
        current_controller_sha=controller, generated_at_head=generated, overlay_ref=A03_OVERLAY,
    )
    assert validate(overlay) is None
    for field, failure in (("task_grant_ref", "materialized_base_task_grant_invalid"),
                           ("exclusive_path_lease_ref", "materialized_base_path_lease_invalid"),
                           ("resource_lease_ref", "materialized_base_resource_lease_invalid")):
        forged = {**overlay, field: {}}
        assert validate(forged) == failure
    assert validate({**overlay, "contract_fingerprints": {}}) == "materialized_base_admission_authority_missing"
    assert validate({**overlay, "open_problem_ids": ["H3-A03-LAUNCH-LINEAGE-001"]}) == "materialized_base_admission_authority_missing"

    reviewed_path = sorted(A03_PATHS)[0]
    receipt_ref = record["path_manifest"][reviewed_path]["review_binding"]["receipt_ref"]
    receipt_target = tmp_path / receipt_ref["path"]
    receipt_target.write_text('{"reviewer":"forged"}', encoding="utf-8")
    assert validate(overlay) == "materialized_base_path_review_binding_mismatch"
