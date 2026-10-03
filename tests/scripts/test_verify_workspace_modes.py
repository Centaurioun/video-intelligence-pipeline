from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERIFY = ROOT / "scripts" / "verify-workspace.sh"
PREFLIGHT = ROOT / "scripts" / "preflight-remaining-work-launch.py"
REFERENCE_BUILDER = ROOT / "scripts" / "build-reference-pack.py"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        text=True,
        capture_output=True,
    ).stdout.strip()


def run_verify(worktree: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(worktree / "scripts/verify-workspace.sh"), *args],
        cwd=worktree,
        text=True,
        capture_output=True,
    )


def make_atlas_repo(tmp_path: Path) -> tuple[Path, Path, str]:
    root = tmp_path / "canonical"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Workspace verifier test")

    task_id = "H3-X01"
    core_rel = f".orchestration/remaining-work/prompts/{task_id}/core.md"
    core_json_rel = f".orchestration/remaining-work/prompts/{task_id}/core.json"
    core_bytes = b"# H3-X01\nBounded isolated task.\n"
    (root / core_rel).parent.mkdir(parents=True)
    (root / core_rel).write_bytes(core_bytes)
    core_digest = hashlib.sha256(core_bytes).hexdigest()
    core_meta = {
        "dependencies": [],
        "write_domain": ["scripts/verify-workspace.sh", "tests/scripts/test_verify_workspace_modes.py"],
        "consumed_contracts": [],
        "executor_mode": "PARALLEL_PORTFOLIO",
        "resource_class": "LIGHTWEIGHT_CPU_TEST",
        "read_scope": ["scripts/verify-workspace.sh"],
    }
    (root / core_json_rel).write_text(json.dumps({"prompt_core": {**core_meta, "sha256": core_digest}}))
    (root / ".orchestration/remaining-work/atlas").mkdir(parents=True)
    (root / ".orchestration/remaining-work/atlas/atlas.json").write_text(json.dumps({
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 1},
        "nodes": [{
            "id": task_id,
            "state": "READY",
            "dependencies": [],
            "write_domain": core_meta["write_domain"],
            "consumed_contracts": [],
            "executor_mode": "PARALLEL_PORTFOLIO",
            "resource_class": "LIGHTWEIGHT_CPU_TEST",
            "prompt_core_ref": core_rel,
            "prompt_core_sha256": core_digest,
            "overlay_ref": ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        }],
    }))
    (root / ".orchestration/remaining-work/atlas/contract-registry.json").write_text(
        json.dumps({"entries": []})
    )
    (root / ".orchestration/remaining-work/prompts/index.json").write_text(
        json.dumps({"entries": [{"task_id": task_id, "sha256": core_digest}]})
    )

    (root / "scripts").mkdir()
    shutil.copyfile(VERIFY, root / "scripts/verify-workspace.sh")
    shutil.copyfile(PREFLIGHT, root / "scripts/preflight-remaining-work-launch.py")
    for helper in ("remaining_work_contracts.py", "remaining_work_authority.py", "remaining_work_materialized_base.py"):
        shutil.copyfile(ROOT / "scripts" / helper, root / "scripts" / helper)
    (root / "scripts/verify-workspace.sh").chmod(0o755)

    overlay = root / ".orchestration/remaining-work/prompts/H3-X01/overlay.json"
    git(root, "add", ".")
    git(root, "commit", "-m", "atlas task fixture")
    base_sha = git(root, "rev-parse", "HEAD")
    overlay.write_text(json.dumps({
        "task_id": task_id,
        "base_sha": base_sha,
        "dependency_heads": {},
        "branch": "execution/h3-x01",
        "open_problem_ids": [],
        "contract_deltas": [],
        "resource_leases": {"LIGHTWEIGHT_CPU_TEST": 1},
    }))
    git(root, "add", str(overlay.relative_to(root)))
    git(root, "commit", "-m", "task overlay")
    worktree = tmp_path / "task-worktree"
    head_sha = git(root, "rev-parse", "HEAD")
    git(root, "worktree", "add", "-b", "execution/h3-x01", str(worktree), head_sha)
    return root, worktree, base_sha


def test_default_mode_keeps_canonical_main_requirement(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    result = run_verify(worktree)
    assert result.returncode != 0
    assert "local branch is not main" in result.stderr
    assert root.exists()


def test_task_mode_requires_and_runs_exact_atlas_workspace_preflight(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-X01",
        "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        "--preflight-root", str(root),
    )
    assert "TASK-MODE PASS task=H3-X01" in result.stdout
    assert "local branch is not main" not in result.stderr


def test_python_c_preflight_requires_explicit_root_for_atlas_fixture(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    preflight_script = git(root, "show", "main:scripts/preflight-remaining-work-launch.py")

    result = subprocess.run(
        [
            "python3",
            "-c",
            preflight_script,
            "workspace",
            "--task-id", "H3-X01",
            "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
            "--worktree", str(worktree),
        ],
        cwd=root,
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert "--root is required when invoked with python -c" in result.stderr
    assert "NameError" not in result.stderr


def test_task_mode_rejects_failed_preflight(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-UNKNOWN",
        "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        "--preflight-root", str(root),
    )
    assert result.returncode != 0
    assert "TASK-MODE FAIL" in result.stderr
    assert "task_missing_from_atlas" in result.stderr


def test_task_mode_rejects_caller_supplied_preflight_script(tmp_path):
    _, worktree, _ = make_atlas_repo(tmp_path)
    fake_root = tmp_path / "fake-preflight-root"
    (fake_root / "scripts").mkdir(parents=True)
    fake = fake_root / "scripts/preflight-remaining-work-launch.py"
    fake.write_text("import json; print(json.dumps({'status': 'PASS'}))\n")
    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-X01",
        "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        "--preflight-root", str(fake_root),
    )
    assert result.returncode != 0
    assert "TASK-MODE PASS" not in result.stdout
    assert "TASK-MODE FAIL" in result.stderr


def test_task_mode_rejects_external_overlay_not_bound_by_atlas(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    declared = root / ".orchestration/remaining-work/prompts/H3-X01/overlay.json"
    forged = tmp_path / "forged-overlay.json"
    payload = json.loads(declared.read_text())
    forged.write_text(json.dumps(payload))
    canonical_preflight = root / "scripts/preflight-remaining-work-launch.py"
    canonical_preflight.write_text("import json; print(json.dumps({'status': 'PASS'}))\n")
    git(root, "add", str(canonical_preflight.relative_to(root)))
    git(root, "commit", "-m", "permissive preflight fixture")

    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-X01",
        "--overlay", str(forged),
        "--preflight-root", str(root),
    )

    assert result.returncode != 0
    assert "TASK-MODE PASS" not in result.stdout
    assert "reason=overlay_ref_mismatch" in result.stderr


def test_task_mode_rejects_dirty_canonical_preflight_inputs(tmp_path):
    root, worktree, _ = make_atlas_repo(tmp_path)
    atlas = root / ".orchestration/remaining-work/atlas/atlas.json"
    atlas.write_text(atlas.read_text() + "\n")
    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-X01",
        "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        "--preflight-root", str(root),
    )
    assert result.returncode != 0
    assert "TASK-MODE PASS" not in result.stdout
    assert "canonical_preflight_root_dirty" in result.stderr


def test_task_mode_cannot_satisfy_require_pushed(tmp_path):
    _, worktree, _ = make_atlas_repo(tmp_path)
    result = run_verify(
        worktree,
        "--task-mode",
        "--task-id", "H3-X01",
        "--overlay", ".orchestration/remaining-work/prompts/H3-X01/overlay.json",
        "--preflight-root", str(worktree),
        "--require-pushed",
    )
    assert result.returncode == 2
    assert "cannot be combined" in result.stderr


def test_task_only_options_are_rejected_without_task_mode(tmp_path):
    _, worktree, _ = make_atlas_repo(tmp_path)
    result = run_verify(worktree, "--task-id", "H3-X01")
    assert result.returncode == 2
    assert "task-only options require --task-mode" in result.stderr


def run_reference_check(tmp_path: Path, monkeypatch, *, external: bytes | None, curated: bytes | None):
    spec = importlib.util.spec_from_file_location("build_reference_pack_test", REFERENCE_BUILDER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = tmp_path
    module.EXTERNAL = tmp_path / "external"
    module.PACK = tmp_path / "reference-pack"
    module.SELECTION = module.PACK / "selection-manifest.json"
    module.PACK.mkdir()
    module.SELECTION.write_text(json.dumps({"version": 1, "references": [{
        "id": "fixture",
        "files": [{"source_path": "selected.txt"}],
    }]}))
    if external is not None:
        source = module.EXTERNAL / "fixture/selected.txt"
        source.parent.mkdir(parents=True)
        source.write_bytes(external)
    if curated is not None:
        destination = module.PACK / "fixture/source/selected.txt"
        destination.parent.mkdir(parents=True)
        destination.write_bytes(curated)
    monkeypatch.setattr("sys.argv", [str(REFERENCE_BUILDER), "--check"])
    return module.main()


def test_reference_pack_match_has_verified_status(tmp_path, capsys, monkeypatch):
    result = run_reference_check(tmp_path, monkeypatch, external=b"same\n", curated=b"same\n")
    assert result == 0
    assert "STATUS VERIFIED_MATCH" in capsys.readouterr().out


def test_reference_pack_missing_source_is_not_reported_as_match(tmp_path, capsys, monkeypatch):
    result = run_reference_check(tmp_path, monkeypatch, external=None, curated=b"same\n")
    assert result == 2
    assert "STATUS INPUT_NOT_AVAILABLE" in capsys.readouterr().out


def test_reference_pack_actual_hash_mismatch_is_hard_failure(tmp_path, capsys, monkeypatch):
    result = run_reference_check(tmp_path, monkeypatch, external=b"source\n", curated=b"different\n")
    assert result == 1
    assert "STATUS MISMATCH" in capsys.readouterr().out


def run_env_local_verifier(tmp_path: Path, *, ignored: bool, present: bool, tracked: bool):
    repo = tmp_path / "env-repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.invalid")
    git(repo, "config", "user.name", "Workspace verifier test")
    if ignored:
        (repo / ".gitignore").write_text("prototypes/google-video-analyzer/.env.local\n")
    (repo / "scripts").mkdir()
    shutil.copyfile(VERIFY, repo / "scripts/verify-workspace.sh")
    (repo / "scripts/verify-workspace.sh").chmod(0o755)
    (repo / "prototypes/google-video-analyzer").mkdir(parents=True)
    env_path = repo / "prototypes/google-video-analyzer/.env.local"
    if present:
        env_path.write_text("FAKE_TOKEN=not-a-secret\n")
    git(repo, "add", "scripts", ".gitignore" if ignored else "scripts")
    if tracked:
        git(repo, "add", "-f", str(env_path.relative_to(repo)))
    git(repo, "commit", "-m", "verifier fixture")
    result = subprocess.run(
        ["bash", str(repo / "scripts/verify-workspace.sh")],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    return result.stdout + result.stderr


def test_env_local_absent_but_ignored_is_safe(tmp_path):
    output = run_env_local_verifier(tmp_path, ignored=True, present=False, tracked=False)
    assert "PASS  prototype .env.local path is ignored (presence optional)" in output


def test_env_local_present_and_ignored_is_safe(tmp_path):
    output = run_env_local_verifier(tmp_path, ignored=True, present=True, tracked=False)
    assert "PASS  prototype .env.local path is ignored (presence optional)" in output


def test_env_local_present_without_ignore_rule_fails(tmp_path):
    output = run_env_local_verifier(tmp_path, ignored=False, present=True, tracked=False)
    assert "FAIL  prototype .env.local path is not covered by an ignore rule" in output


def test_env_local_tracked_fails_even_when_ignore_rule_exists(tmp_path):
    output = run_env_local_verifier(tmp_path, ignored=True, present=True, tracked=True)
    assert "FAIL  prototype .env.local is tracked" in output
