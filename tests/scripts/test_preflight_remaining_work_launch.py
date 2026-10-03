from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "preflight-remaining-work-launch.py"


def load_mod():
    spec = importlib.util.spec_from_file_location("preflight_remaining_work_launch", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(repo: Path, *args: str, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def make_packet_repo(tmp_path, *, open_problems=None, bad_contract=False, relevant_delta=False):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test User")

    core_ref = ".orchestration/remaining-work/prompts/H3-X01/core.md"
    core = repo / core_ref
    core.parent.mkdir(parents=True)
    core_text = "# H3-X01\nDo bounded work.\n"
    core.write_text(core_text)
    digest = hashlib.sha256(core_text.encode()).hexdigest()
    prompt_core = {
        "version": "h3-x01-core-v1.0.0",
        "sha256": digest,
        "goal": "Do bounded work.",
        "dependencies": [],
        "expected_deliverables": ["bounded result"],
        "read_scope": [
            "AGENTS.md",
            ".orchestration/remaining-work/CONTROLLER_START_HERE.md",
            ".orchestration/remaining-work/atlas/atlas.json",
            "src/task.py",
        ],
        "write_domain": ["src/task.py"],
        "consumed_contracts": [{"id": "contract_x", "fingerprint": "a" * 40}],
        "prohibited_scope": ["canonical-main integration"],
        "focused_tests": ["pytest -q"],
        "verification_hooks": ["verification-before-completion"],
        "h4_decomposition_guidance": ["one writer"],
        "parallelism_contract": [
            "DISPATCH_INDEPENDENT_H4_CONCURRENTLY",
            "ROOT_IS_CONTROL_PLANE",
            "RECYCLE_TERMINAL_CHILD_SLOTS",
            "EXCLUSIVE_WRITER_OWNERSHIP",
            "ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER",
            "VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD",
            "NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT",
        ],
        "failure_policy": {"systematic_debugging_on_unexpected_failure": True},
        "receipt_contract": {"required_fields": ["TASK"]},
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
    }
    core.with_name("core.json").write_text(json.dumps({
        "schema_version": "remaining-work-frozen-core.v1",
        "task_id": "H3-X01",
        "prompt_core": prompt_core,
    }))

    (repo / "src").mkdir()
    (repo / "src/task.py").write_text("VALUE=1\n")
    (repo / "AGENTS.md").write_text("authority\n")
    (repo / ".orchestration/remaining-work").mkdir(parents=True, exist_ok=True)
    (repo / ".orchestration/remaining-work/CONTROLLER_START_HERE.md").write_text("controller\n")
    (repo / ".orchestration/remaining-work/atlas").mkdir(parents=True, exist_ok=True)
    atlas = {
        "schema_version": "remaining-work-atlas.v1",
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 16},
        "nodes": [{
            "id": "H3-X01",
            "level": "H3",
            "title": "X",
            "state": "READY",
            "dependencies": [],
            "candidate_generation": None,
            "write_domain": ["src/task.py"],
            "consumed_contracts": [{"id": "contract_x", "fingerprint": "a" * 40}],
            "executor_mode": "PARALLEL_PORTFOLIO",
            "resource_class": "LIGHTWEIGHT_CPU_TEST",
            "prompt_core_ref": core_ref,
            "prompt_core_sha256": digest,
        }],
    }
    (repo / ".orchestration/remaining-work/atlas/atlas.json").write_text(json.dumps(atlas))
    fingerprint = "b" * 40 if bad_contract else "a" * 40
    (repo / ".orchestration/remaining-work/atlas/contract-registry.json").write_text(json.dumps({
        "entries": [{"id": "contract_x", "fingerprint": fingerprint, "kind": "GIT_COMMIT", "source": "test"}]
    }))
    (repo / ".orchestration/remaining-work/prompts/index.json").write_text(json.dumps({
        "entries": [{"task_id": "H3-X01", "sha256": digest}]
    }))

    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()

    if relevant_delta:
        (repo / "src/task.py").write_text("VALUE=2\n")
        git(repo, "add", "src/task.py")
        git(repo, "commit", "-m", "relevant change")

    overlay = core.with_name("overlay.json")
    overlay.write_text(json.dumps({
        "schema_version": "remaining-work-launch-overlay.v1",
        "task_id": "H3-X01",
        "version": "x-overlay-v1",
        "base_sha": base,
        "dependency_heads": {},
        "branch": "execution/h3-x01",
        "worktree": None,
        "open_problem_ids": open_problems or [],
        "contract_deltas": [],
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 16},
        "resolved_model_identity": "gpt-5.6-luna | reasoning=medium | family=LUNA",
        "reconciled_at_head": base,
    }))
    git(repo, "add", str(overlay.relative_to(repo)))
    git(repo, "commit", "-m", "overlay")
    return repo, overlay.relative_to(repo), base


def test_packet_preflight_passes_descendant_main_with_only_launch_metadata(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "PASS"
    assert got["base_sha"] == base
    assert got["workspace_action"] == "CREATE_ISOLATED_WORKTREE"


def test_packet_preflight_rejects_task_relevant_main_delta_as_stale(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, relevant_delta=True)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "STALE_IN_FLIGHT"
    assert any("task_relevant_main_delta" in p for p in got["problems"])


def test_packet_preflight_rejects_contract_fingerprint_drift(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, bad_contract=True)
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "DIRTY_BY_CONTRACT_DELTA"


def test_packet_preflight_rejects_open_problem_before_build(tmp_path):
    m = load_mod()
    repo, overlay, _ = make_packet_repo(tmp_path, open_problems=["P-1"])
    got = m.packet_preflight(repo, "H3-X01", overlay)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "open_problems_present" in got["problems"]


def test_workspace_preflight_rejects_dirty_isolated_worktree_without_cleanup(tmp_path):
    m = load_mod()
    repo, overlay, base = make_packet_repo(tmp_path)
    wt = tmp_path / "wt"
    git(repo, "worktree", "add", "-b", "execution/h3-x01", str(wt), base)
    (wt / "dirty.txt").write_text("do not delete")
    got = m.workspace_preflight(repo, "H3-X01", overlay, wt)
    assert got["status"] == "FAIL"
    assert got["recommended_state"] == "BLOCKED"
    assert "worktree_not_clean" in got["problems"]
    assert (wt / "dirty.txt").exists()
