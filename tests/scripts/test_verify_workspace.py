"""Regression and contract verification tests for scripts/verify-workspace.sh.

Covers V-1, V-2, and V-3 requirements:
1. Canonical main verification (default mode).
2. Valid isolated feature worktree (--feature-worktree mode).
3. Wrong repository / invalid worktree context.
4. Detached HEAD with and without required identity evidence.
5. Entire external reference set absent.
6. Partial external source availability.
7. Reference source/curated file mismatch.
8. .env.local absent and properly ignored.
9. .env.local present but tracked or not ignored.
10. Preservation of existing --require-pushed behavior.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify-workspace.sh"


def run_git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def run_verifier(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    script = cwd / "scripts" / "verify-workspace.sh"
    if not script.is_file():
        script = VERIFY_SCRIPT
    env = os.environ.copy()
    return subprocess.run(
        [str(script), *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        env=env,
    )


@pytest.fixture(scope="module")
def base_test_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a fast, isolated local clone of REPO_ROOT to serve as base repository."""
    base_dir = tmp_path_factory.mktemp("base-repo") / "repo"
    run_git(REPO_ROOT, "clone", "--shared", str(REPO_ROOT), str(base_dir))
    run_git(base_dir, "remote", "set-url", "origin", "https://github.com/Centaurioun/video-intelligence-pipeline.git")
    # Checkout branch 'main' in the clone
    run_git(base_dir, "checkout", "-B", "main")
    # Copy current candidate verify-workspace.sh into the clone
    shutil.copy2(VERIFY_SCRIPT, base_dir / "scripts" / "verify-workspace.sh")
    return base_dir


@pytest.fixture
def isolated_worktree(base_test_repo: Path, tmp_path: Path):
    """Create a fast, isolated temporary Git worktree from base_test_repo."""
    wt_dir = tmp_path / "wt-feature"
    branch_name = f"test-feature-{tmp_path.name}"
    run_git(base_test_repo, "worktree", "add", "-b", branch_name, str(wt_dir), "HEAD")
    # Ensure wt_dir has the current candidate verify-workspace.sh under test
    shutil.copy2(VERIFY_SCRIPT, wt_dir / "scripts" / "verify-workspace.sh")
    try:
        yield wt_dir, branch_name
    finally:
        run_git(base_test_repo, "worktree", "remove", "--force", str(wt_dir), check=False)
        run_git(base_test_repo, "branch", "-D", branch_name, check=False)


def test_01_canonical_main_verification(base_test_repo: Path, isolated_worktree):
    wt_dir, _ = isolated_worktree

    # Positive: on branch main in base_test_repo, check for 'local branch is main'
    proc_main = run_verifier(base_test_repo)
    assert "PASS  verification mode: canonical-main" in proc_main.stdout
    assert "PASS  local branch is main" in proc_main.stdout

    # Negative: running default mode on a feature branch must fail closed
    proc_feature = run_verifier(wt_dir)
    assert proc_feature.returncode != 0
    assert "FAIL  local branch is not main" in (proc_feature.stdout + proc_feature.stderr)


def test_02_valid_isolated_feature_worktree(isolated_worktree):
    wt_dir, branch_name = isolated_worktree
    proc = run_verifier(wt_dir, "--feature-worktree")
    combined = proc.stdout + proc.stderr
    assert "PASS  verification mode: feature-worktree" in combined
    assert f"PASS  feature worktree branch is {branch_name}" in combined
    assert "PASS  isolated feature worktree context and HEAD verified" in combined
    assert proc.returncode == 0
    assert "Verification passed with 1 check(s) SKIPPED / NOT_OBSERVED" in proc.stdout


def test_03_wrong_repository_or_invalid_worktree_context(base_test_repo: Path, isolated_worktree, tmp_path: Path):
    wt_dir, _ = isolated_worktree

    # Negative 1: Wrong origin remote
    orig_url = run_git(wt_dir, "remote", "get-url", "origin").stdout.strip()
    try:
        run_git(wt_dir, "remote", "set-url", "origin", "https://github.com/adversary/unrelated-repo.git")
        proc = run_verifier(wt_dir, "--feature-worktree")
        assert proc.returncode != 0
        assert "FAIL  origin is unexpected or missing" in (proc.stdout + proc.stderr)
    finally:
        run_git(wt_dir, "remote", "set-url", "origin", orig_url)

    # Negative 2: Directory not registered as a git worktree
    fake_wt = tmp_path / "fake-repo"
    (fake_wt / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, fake_wt / "scripts" / "verify-workspace.sh")
    proc_fake = run_verifier(fake_wt, "--feature-worktree")
    assert proc_fake.returncode != 0
    assert "not a valid Git worktree" in (proc_fake.stdout + proc_fake.stderr)

    # Negative 3: Canonical main directory rejects --feature-worktree mode
    # Feature-worktree mode requires an isolated worktree, not canonical main
    proc_canonical = run_verifier(base_test_repo, "--feature-worktree")
    assert proc_canonical.returncode != 0
    assert "feature-worktree mode requires an isolated feature worktree" in (proc_canonical.stdout + proc_canonical.stderr)


def test_04_detached_head_with_and_without_identity_evidence(isolated_worktree):
    wt_dir, _ = isolated_worktree
    head_sha = run_git(wt_dir, "rev-parse", "HEAD").stdout.strip()

    # Detach HEAD in worktree
    run_git(wt_dir, "checkout", "--detach", head_sha)

    # Without identity evidence: MUST fail closed
    proc_no_id = run_verifier(wt_dir, "--feature-worktree")
    assert proc_no_id.returncode != 0
    assert "lacks required identity evidence" in (proc_no_id.stdout + proc_no_id.stderr)

    # With mismatched identity evidence: MUST fail closed
    proc_bad_id = run_verifier(wt_dir, "--feature-worktree", "--expected-head", "0" * 40)
    assert proc_bad_id.returncode != 0
    assert ("does not match expected" in (proc_bad_id.stdout + proc_bad_id.stderr) or
            "does not exist" in (proc_bad_id.stdout + proc_bad_id.stderr))

    # With correct identity evidence: MUST pass
    proc_good_id = run_verifier(wt_dir, "--feature-worktree", "--expected-head", head_sha)
    assert proc_good_id.returncode == 0
    assert f"PASS  isolated feature worktree has verified detached HEAD: {head_sha}" in proc_good_id.stdout


def test_05_entire_external_reference_set_absent(isolated_worktree):
    wt_dir, _ = isolated_worktree
    # In isolated worktree, external/ is empty or absent.
    external_dir = wt_dir / "external"
    if external_dir.exists():
        shutil.rmtree(external_dir)

    # In canonical-main mode, missing external references must fail closed
    proc_canonical = run_verifier(wt_dir)
    assert proc_canonical.returncode != 0
    assert "FAIL  reference-pack source/map integrity check failed" in (proc_canonical.stdout + proc_canonical.stderr)

    # In feature-worktree mode, absent external references must report SKIPPED / NOT_OBSERVED, not PASS
    proc_feature = run_verifier(wt_dir, "--feature-worktree")
    combined = proc_feature.stdout + proc_feature.stderr
    assert "SKIPPED  reference-pack source/map integrity: SKIPPED / NOT_OBSERVED" in combined
    assert "PASS  reference-pack source/map integrity" not in combined
    assert "check(s) SKIPPED / NOT_OBSERVED" in proc_feature.stdout
    assert proc_feature.returncode == 0


def test_06_partial_external_source_availability(isolated_worktree):
    wt_dir, _ = isolated_worktree
    # Create only 1 external source file out of 132
    one_file = wt_dir / "external" / "videoduplicatefinder" / "README.md"
    one_file.parent.mkdir(parents=True, exist_ok=True)
    one_file.write_text("partial test content\n")

    # Both modes must fail closed on partial external source availability
    proc = run_verifier(wt_dir, "--feature-worktree")
    assert proc.returncode != 0
    assert "partially available" in (proc.stdout + proc.stderr)


def test_07_reference_source_curated_file_mismatch(isolated_worktree):
    wt_dir, _ = isolated_worktree
    # Populate all external reference sources matching curated files
    selection_file = wt_dir / "reference-pack" / "selection-manifest.json"
    manifest = json.loads(selection_file.read_text(encoding="utf-8"))

    # Populate external/ for all references
    for ref in manifest.get("references", []):
        ref_id = ref.get("id")
        for f in ref.get("files", []):
            rel_path = f["source_path"]
            curated_path = wt_dir / "reference-pack" / ref_id / "source" / rel_path
            target_path = wt_dir / "external" / ref_id / rel_path
            target_path.parent.mkdir(parents=True, exist_ok=True)
            if curated_path.is_file():
                shutil.copy2(curated_path, target_path)
            else:
                target_path.write_text(f"mapped source for {ref_id} {rel_path}\n")

    # Tamper with an existing curated file (twelve_labs_claude_plugin has copy_source: true)
    target_curated = wt_dir / "reference-pack" / "twelve_labs_claude_plugin" / "source" / "README.md"
    target_curated.write_text("tampered content that differs from external source\n")

    proc = run_verifier(wt_dir, "--feature-worktree")
    assert proc.returncode != 0
    assert "FAIL  reference-pack source/map integrity check failed" in (proc.stdout + proc.stderr)


def test_08_env_local_absent_and_properly_ignored(isolated_worktree):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    if env_local.exists():
        env_local.unlink()

    # Must pass when .env.local is absent and ignored
    proc = run_verifier(wt_dir, "--feature-worktree")
    assert proc.returncode == 0
    assert "PASS  prototype .env.local is absent and properly ignored" in proc.stdout


def test_09_env_local_present_but_tracked_or_not_ignored(isolated_worktree):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    env_local.write_text("GEMINI_API_KEY=fake-secret-key-123456789\n")

    # Case A: Tracked in Git
    run_git(wt_dir, "add", "-f", str(env_local))
    proc_tracked = run_verifier(wt_dir, "--feature-worktree")
    assert proc_tracked.returncode != 0
    assert "FAIL  prototype .env.local is tracked in Git" in (proc_tracked.stdout + proc_tracked.stderr)

    # Unstage
    run_git(wt_dir, "reset", "HEAD", str(env_local))

    # Case B: Not covered by gitignore
    proto_gitignore = wt_dir / "prototypes" / "google-video-analyzer" / ".gitignore"
    if proto_gitignore.exists():
        run_git(wt_dir, "rm", "-f", "prototypes/google-video-analyzer/.gitignore")
    gitignore = wt_dir / ".gitignore"
    gitignore_content = gitignore.read_text(encoding="utf-8")
    tampered_gitignore = "\n".join(
        line for line in gitignore_content.splitlines()
        if not line.startswith(".env")
    )
    gitignore.write_text(tampered_gitignore)

    proc_not_ignored = run_verifier(wt_dir, "--feature-worktree")
    assert proc_not_ignored.returncode != 0
    assert "FAIL  prototype .env.local is not covered by gitignore" in (proc_not_ignored.stdout + proc_not_ignored.stderr)


def test_10_preservation_of_existing_require_pushed_behavior(isolated_worktree):
    wt_dir, _ = isolated_worktree

    # Invalid option rejection
    proc_invalid = run_verifier(wt_dir, "--bogus-flag")
    assert proc_invalid.returncode == 2
    assert "usage:" in (proc_invalid.stdout + proc_invalid.stderr)

    # --require-pushed preserved
    proc_pushed = run_verifier(wt_dir, "--feature-worktree", "--require-pushed")
    assert "usage:" not in (proc_pushed.stdout + proc_pushed.stderr)
