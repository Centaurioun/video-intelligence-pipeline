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
10. Invalid-option rejection and preservation of --require-pushed behavior
    across focused tests 11–17.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify-workspace.sh"
REAL_GIT = shutil.which("git")
assert REAL_GIT, "Real git binary not found in PATH"
SUBPROCESS_TIMEOUT_S = 60


def _write_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)
    return path


def _build_filtered_path(
    bin_dir: Path,
    exclude_tools: set[str],
    overrides: dict[str, str] | None = None,
) -> str:
    """Create a minimal PATH directory omitting selected tools and applying overrides."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    base_tools = (
        "bash",
        "basename",
        "cat",
        "cut",
        "dirname",
        "env",
        "find",
        "git",
        "grep",
        "python3",
        "ruby",
        "sed",
        "sha256sum",
        "shasum",
        "tr",
        "wc",
    )
    for tool in base_tools:
        if tool in exclude_tools or (overrides and tool in overrides):
            continue
        resolved = sys.executable if tool == "python3" else shutil.which(tool)
        if resolved and not (bin_dir / tool).exists():
            os.symlink(resolved, bin_dir / tool)
    for name, target in (overrides or {}).items():
        dst = bin_dir / name
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        os.symlink(target, dst)
    return str(bin_dir)


def _find_pyyaml_python() -> str | None:
    """Return a local python3 interpreter with PyYAML installed, if available."""
    for candidate in ("/usr/bin/python3", shutil.which("python3") or ""):
        if not candidate or not Path(candidate).is_file():
            continue
        probe = subprocess.run(
            [candidate, "-c", "import yaml"],
            capture_output=True,
            check=False,
            timeout=10,
        )
        if probe.returncode == 0:
            return candidate
    return None


def run_git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [REAL_GIT, "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=check,
        timeout=SUBPROCESS_TIMEOUT_S,
    )


def run_verifier(cwd: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    script = cwd / "scripts" / "verify-workspace.sh"
    if not script.is_file():
        script = VERIFY_SCRIPT
    run_env = os.environ.copy()
    if env is not None:
        run_env.update(env)
    return subprocess.run(
        [str(script), *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        env=run_env,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
    )


@pytest.fixture(autouse=True)
def _hermetic_network_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Block accidental live gh, ssh, or remote git invocations when fixtures are omitted."""
    guard_dir = tmp_path / "hermetic-guard-bin"
    guard_dir.mkdir(parents=True, exist_ok=True)
    _write_executable(
        guard_dir / "gh",
        "#!/usr/bin/env bash\n"
        "echo 'hermetic test guard: live gh invocation blocked' >&2\n"
        "exit 126\n",
    )
    _write_executable(
        guard_dir / "ssh",
        "#!/usr/bin/env bash\n"
        "echo 'hermetic test guard: live ssh invocation blocked' >&2\n"
        "exit 126\n",
    )
    _write_executable(
        guard_dir / "git",
        "#!/usr/bin/env bash\n"
        "case \"${1:-}\" in\n"
        "  ls-remote|fetch|pull|push)\n"
        "    echo \"hermetic test guard: remote git operation '$1' blocked\" >&2\n"
        "    exit 126\n"
        "    ;;\n"
        "esac\n"
        f"exec \"{REAL_GIT}\" \"$@\"\n",
    )
    monkeypatch.setenv("PATH", f"{guard_dir}:{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GIT_SSH_COMMAND", "/bin/false")
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    monkeypatch.setenv("GH_PROMPT_DISABLED", "1")


@pytest.fixture
def mock_github_env(tmp_path: Path) -> dict[str, str]:
    """Provide a mock bin directory isolating gh and git ls-remote from network calls."""
    bin_dir = tmp_path / "mock-bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    _write_executable(
        bin_dir / "gh",
        "#!/usr/bin/env bash\n"
        "if [[ -n \"${MOCK_GH_FAIL:-}\" ]]; then\n"
        "  exit 1\n"
        "fi\n"
        "if [[ -n \"${MOCK_GH_EMPTY:-}\" ]]; then\n"
        "  exit 0\n"
        "fi\n"
        "case \"$*\" in\n"
        "  *\"repo view\"*)\n"
        "    if [[ -n \"${MOCK_GH_JSON:-}\" ]]; then\n"
        "      printf '%s\\n' \"$MOCK_GH_JSON\"\n"
        "    else\n"
        "      printf '%s\\n' '{\"isPrivate\":false,\"visibility\":\"PUBLIC\",\"defaultBranchRef\":{\"name\":\"main\"},\"url\":\"https://github.com/Centaurioun/video-intelligence-pipeline\"}'\n"
        "    fi\n"
        "    exit 0\n"
        "    ;;\n"
        "  *)\n"
        "    exit 1\n"
        "    ;;\n"
        "esac\n",
    )

    _write_executable(
        bin_dir / "git",
        "#!/usr/bin/env bash\n"
        "case \"${1:-}\" in\n"
        "  ls-remote)\n"
        "    if [[ -n \"${MOCK_GIT_LS_REMOTE_FAIL:-}\" ]]; then\n"
        "      exit 2\n"
        "    fi\n"
        "    if [[ -n \"${MOCK_GIT_LS_REMOTE_OUT:-}\" ]]; then\n"
        "      printf '%s\\n' \"$MOCK_GIT_LS_REMOTE_OUT\"\n"
        "    else\n"
        "      printf '18e909dc99e8e229496485b8ab69dc71fa1db9df\\trefs/heads/main\\n'\n"
        "    fi\n"
        "    exit 0\n"
        "    ;;\n"
        "  fetch|pull|push)\n"
        "    echo \"hermetic test guard: remote git operation '$1' blocked\" >&2\n"
        "    exit 126\n"
        "    ;;\n"
        "esac\n"
        f"exec \"{REAL_GIT}\" \"$@\"\n",
    )

    return {
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
    }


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
    shutil.copy2(REPO_ROOT / "scripts" / "verify-repository-visibility.py",
                 base_dir / "scripts" / "verify-repository-visibility.py")
    shutil.copy2(REPO_ROOT / "docs" / "decisions" / "repository-publication-policy.json",
                 base_dir / "docs" / "decisions" / "repository-publication-policy.json")
    return base_dir


@pytest.fixture
def isolated_worktree(base_test_repo: Path, tmp_path: Path):
    """Create a fast, isolated temporary Git worktree from base_test_repo."""
    wt_dir = tmp_path / "wt-feature"
    branch_name = f"test-feature-{tmp_path.name}"
    run_git(base_test_repo, "worktree", "add", "-b", branch_name, str(wt_dir), "HEAD")
    # Ensure wt_dir has the current candidate verify-workspace.sh under test
    shutil.copy2(VERIFY_SCRIPT, wt_dir / "scripts" / "verify-workspace.sh")
    shutil.copy2(REPO_ROOT / "scripts" / "verify-repository-visibility.py",
                 wt_dir / "scripts" / "verify-repository-visibility.py")
    shutil.copy2(REPO_ROOT / "docs" / "decisions" / "repository-publication-policy.json",
                 wt_dir / "docs" / "decisions" / "repository-publication-policy.json")
    try:
        yield wt_dir, branch_name
    finally:
        run_git(base_test_repo, "worktree", "remove", "--force", str(wt_dir), check=False)
        run_git(base_test_repo, "branch", "-D", branch_name, check=False)


def test_01_canonical_main_verification(base_test_repo: Path, isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree

    # Positive: on branch main in base_test_repo, check for 'local branch is main'
    proc_main = run_verifier(base_test_repo, env=mock_github_env)
    assert "PASS  verification mode: canonical-main" in proc_main.stdout
    assert "PASS  local branch is main" in proc_main.stdout

    # Negative: running default mode on a feature branch must fail closed
    proc_feature = run_verifier(wt_dir, env=mock_github_env)
    assert proc_feature.returncode != 0
    assert "FAIL  local branch is not main" in (proc_feature.stdout + proc_feature.stderr)

    # Expected-HEAD identity checks on canonical-main:
    main_head = run_git(base_test_repo, "rev-parse", "HEAD").stdout.strip()
    main_parent = run_git(base_test_repo, "rev-parse", "HEAD~1").stdout.strip()

    # 1. Matching exact SHA via flag passes
    proc_head_good = run_verifier(base_test_repo, "--expected-head", main_head, env=mock_github_env)
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_head_good.stdout
    assert "does not match expected-head" not in (proc_head_good.stdout + proc_head_good.stderr)
    assert "expected HEAD must be an exact 40-character" not in (proc_head_good.stdout + proc_head_good.stderr)

    # 2. Matching exact SHA via explicit --mode canonical-main passes
    proc_mode_good = run_verifier(base_test_repo, "--mode", "canonical-main", "--expected-head", main_head, env=mock_github_env)
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_mode_good.stdout
    assert "does not match expected-head" not in (proc_mode_good.stdout + proc_mode_good.stderr)
    assert "expected HEAD must be an exact 40-character" not in (proc_mode_good.stdout + proc_mode_good.stderr)

    # 3. Non-SHA or malformed revision expressions fail closed
    for bad_head in ("HEAD", "main", "HEAD~1", main_head[:7], main_head.upper(), main_head[:39], main_head + "0", main_head[:-1] + "g"):
        proc_bad = run_verifier(base_test_repo, "--expected-head", bad_head, env=mock_github_env)
        assert proc_bad.returncode != 0
        assert "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA" in (proc_bad.stdout + proc_bad.stderr)

    # 4. Non-existent 40-character hexadecimal SHA fails closed
    proc_nonexist = run_verifier(base_test_repo, "--expected-head", "0" * 40, env=mock_github_env)
    assert proc_nonexist.returncode != 0
    assert "expected HEAD commit does not exist" in (proc_nonexist.stdout + proc_nonexist.stderr)

    # 5. Mismatched commit SHA fails closed
    proc_mismatch = run_verifier(base_test_repo, "--expected-head", main_parent, env=mock_github_env)
    assert proc_mismatch.returncode != 0
    assert "does not match expected-head" in (proc_mismatch.stdout + proc_mismatch.stderr)

    # 6. EXPECTED_HEAD environment variable in canonical-main mode
    env_good = os.environ.copy()
    env_good.update(mock_github_env)
    env_good["EXPECTED_HEAD"] = main_head
    proc_env_good = run_verifier(base_test_repo, env=env_good)
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_env_good.stdout
    assert "does not match expected-head" not in (proc_env_good.stdout + proc_env_good.stderr)
    assert "expected HEAD must be an exact 40-character" not in (proc_env_good.stdout + proc_env_good.stderr)

    env_bad = os.environ.copy()
    env_bad.update(mock_github_env)
    env_bad["EXPECTED_HEAD"] = "HEAD"
    proc_env_bad = run_verifier(base_test_repo, env=env_bad)
    assert proc_env_bad.returncode != 0
    assert "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA" in (proc_env_bad.stdout + proc_env_bad.stderr)


def test_02_valid_isolated_feature_worktree(isolated_worktree, mock_github_env):
    wt_dir, branch_name = isolated_worktree
    proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    combined = proc.stdout + proc.stderr
    assert "PASS  verification mode: feature-worktree" in combined
    assert f"PASS  feature worktree branch is {branch_name}" in combined
    assert "PASS  isolated feature worktree context and HEAD verified" in combined
    assert proc.returncode == 0
    assert "Verification passed with 1 check(s) SKIPPED / NOT_OBSERVED" in proc.stdout


def test_03_wrong_repository_or_invalid_worktree_context(
    base_test_repo: Path, isolated_worktree, mock_github_env, tmp_path: Path
):
    wt_dir, _branch_name = isolated_worktree

    # Negative 1: Wrong origin remote
    orig_url = run_git(wt_dir, "remote", "get-url", "origin").stdout.strip()
    try:
        run_git(wt_dir, "remote", "set-url", "origin", "https://github.com/adversary/unrelated-repo.git")
        proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        assert proc.returncode != 0
        assert "FAIL  origin is unexpected or missing" in (proc.stdout + proc.stderr)
    finally:
        run_git(wt_dir, "remote", "set-url", "origin", orig_url)

    # Negative 2: Directory not registered as a git worktree
    fake_wt = tmp_path / "fake-repo"
    (fake_wt / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, fake_wt / "scripts" / "verify-workspace.sh")
    proc_fake = run_verifier(fake_wt, "--feature-worktree", env=mock_github_env)
    assert proc_fake.returncode != 0
    assert "not a valid Git worktree" in (proc_fake.stdout + proc_fake.stderr)

    # Negative 3: Canonical main directory rejects --feature-worktree mode
    # Feature-worktree mode requires an isolated worktree, not canonical main
    proc_canonical = run_verifier(base_test_repo, "--feature-worktree", env=mock_github_env)
    assert proc_canonical.returncode != 0
    assert "feature-worktree mode requires an isolated feature worktree" in (proc_canonical.stdout + proc_canonical.stderr)

    # Negative 4: Spoofed worktree (forward pointer to real worktree gitdir, but backlink mismatch)
    spoof_dir = tmp_path / "spoof-wt"
    spoof_dir.mkdir(parents=True)
    git_dir_out = run_git(wt_dir, "rev-parse", "--git-dir").stdout.strip()
    (spoof_dir / ".git").write_text(f"gitdir: {git_dir_out}\n")
    (spoof_dir / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, spoof_dir / "scripts" / "verify-workspace.sh")
    proc_spoof = run_verifier(spoof_dir, "--feature-worktree", env=mock_github_env)
    assert proc_spoof.returncode != 0
    assert "bidirectional worktree link verification failed" in (proc_spoof.stdout + proc_spoof.stderr)

    # Negative 5: Worktree checking out branch 'main' rejects --feature-worktree mode
    # Feature-worktree mode is explicitly for feature branches, not main
    wt_main_dir = tmp_path / "wt-main"
    # Create temporary detached branch or switch base to allow checkout of main
    run_git(base_test_repo, "checkout", "-b", "temp-switch-branch")
    try:
        run_git(base_test_repo, "worktree", "add", str(wt_main_dir), "main")
        shutil.copy2(VERIFY_SCRIPT, wt_main_dir / "scripts" / "verify-workspace.sh")
        proc_main_wt = run_verifier(wt_main_dir, "--feature-worktree", env=mock_github_env)
        assert proc_main_wt.returncode != 0
        assert "feature-worktree mode cannot be used on branch main" in (proc_main_wt.stdout + proc_main_wt.stderr)
    finally:
        run_git(base_test_repo, "worktree", "remove", "--force", str(wt_main_dir), check=False)
        run_git(base_test_repo, "checkout", "main")
        run_git(base_test_repo, "branch", "-D", "temp-switch-branch", check=False)


def test_04_detached_head_with_and_without_identity_evidence(isolated_worktree, mock_github_env):
    wt_dir, branch_name = isolated_worktree
    head_sha = run_git(wt_dir, "rev-parse", "HEAD").stdout.strip()
    parent_sha = run_git(wt_dir, "rev-parse", "HEAD~1").stdout.strip()

    # Part A: Feature branch mode (attached branch)
    # Reject revision expressions, branch names, malformed SHAs
    for bad_expr in (
        "HEAD", "main", branch_name, "HEAD~1", "HEAD^0",
        head_sha[:7], head_sha.upper(), head_sha[:39], head_sha + "a",
        head_sha[:-1] + "g", "g" * 40, "not-a-sha",
    ):
        proc_bad = run_verifier(wt_dir, "--feature-worktree", "--expected-head", bad_expr, env=mock_github_env)
        assert proc_bad.returncode != 0
        assert "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA" in (proc_bad.stdout + proc_bad.stderr)

    # Valid SHA on feature branch that matches HEAD: passes
    proc_branch_good = run_verifier(wt_dir, "--feature-worktree", "--expected-head", head_sha, env=mock_github_env)
    assert proc_branch_good.returncode == 0
    assert f"PASS  feature worktree branch is {branch_name} (HEAD matches expected: {head_sha})" in proc_branch_good.stdout

    # Valid matching SHA via EXPECTED_HEAD environment variable in feature branch mode: passes
    env_branch = os.environ.copy()
    env_branch.update(mock_github_env)
    env_branch["EXPECTED_HEAD"] = head_sha
    proc_env_branch = run_verifier(wt_dir, "--feature-worktree", env=env_branch)
    assert proc_env_branch.returncode == 0
    assert f"PASS  feature worktree branch is {branch_name} (HEAD matches expected: {head_sha})" in proc_env_branch.stdout

    # Non-existent 40-character hexadecimal SHA on feature branch: fails closed
    proc_branch_nonexist = run_verifier(wt_dir, "--feature-worktree", "--expected-head", "0" * 40, env=mock_github_env)
    assert proc_branch_nonexist.returncode != 0
    assert "expected HEAD commit does not exist" in (proc_branch_nonexist.stdout + proc_branch_nonexist.stderr)

    # Valid SHA on feature branch that exists but does not match HEAD: fails closed
    proc_branch_mismatch = run_verifier(wt_dir, "--feature-worktree", "--expected-head", parent_sha, env=mock_github_env)
    assert proc_branch_mismatch.returncode != 0
    assert "does not match expected-head" in (proc_branch_mismatch.stdout + proc_branch_mismatch.stderr)

    # Part B: Detached HEAD mode
    # Detach HEAD in worktree
    run_git(wt_dir, "checkout", "--detach", head_sha)

    # Without identity evidence: MUST fail closed
    proc_no_id = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc_no_id.returncode != 0
    assert "lacks required identity evidence" in (proc_no_id.stdout + proc_no_id.stderr)

    # Reject revision expressions and invalid SHAs in detached HEAD mode
    for bad_expr in (
        "HEAD", "main", branch_name, "HEAD~1", "HEAD^0",
        head_sha[:7], head_sha.upper(), head_sha[:39], head_sha + "a",
        head_sha[:-1] + "g", "g" * 40, "not-a-sha",
    ):
        proc_bad = run_verifier(wt_dir, "--feature-worktree", "--expected-head", bad_expr, env=mock_github_env)
        assert proc_bad.returncode != 0
        assert "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA" in (proc_bad.stdout + proc_bad.stderr)

    # With non-existent commit sha (40 hex chars but non-existent): MUST fail closed
    proc_bad_id = run_verifier(wt_dir, "--feature-worktree", "--expected-head", "0" * 40, env=mock_github_env)
    assert proc_bad_id.returncode != 0
    assert "expected HEAD commit does not exist" in (proc_bad_id.stdout + proc_bad_id.stderr)

    # With mismatched commit sha (exists in repo, but not HEAD): MUST fail closed
    proc_detached_mismatch = run_verifier(wt_dir, "--feature-worktree", "--expected-head", parent_sha, env=mock_github_env)
    assert proc_detached_mismatch.returncode != 0
    assert "does not match expected identity evidence" in (proc_detached_mismatch.stdout + proc_detached_mismatch.stderr)

    # With correct identity evidence via CLI flag: MUST pass
    proc_good_id = run_verifier(wt_dir, "--feature-worktree", "--expected-head", head_sha, env=mock_github_env)
    assert proc_good_id.returncode == 0
    assert f"PASS  isolated feature worktree has verified detached HEAD: {head_sha}" in proc_good_id.stdout

    # With correct identity evidence via EXPECTED_HEAD environment variable: MUST pass
    env_override = os.environ.copy()
    env_override.update(mock_github_env)
    env_override["EXPECTED_HEAD"] = head_sha
    proc_env = run_verifier(wt_dir, "--feature-worktree", env=env_override)
    assert proc_env.returncode == 0
    assert f"PASS  isolated feature worktree has verified detached HEAD: {head_sha}" in proc_env.stdout

    # With invalid EXPECTED_HEAD environment variable (e.g. HEAD): MUST fail closed
    env_bad = os.environ.copy()
    env_bad.update(mock_github_env)
    env_bad["EXPECTED_HEAD"] = "HEAD"
    proc_bad_env = run_verifier(wt_dir, "--feature-worktree", env=env_bad)
    assert proc_bad_env.returncode != 0
    assert "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA" in (proc_bad_env.stdout + proc_bad_env.stderr)


def test_05_entire_external_reference_set_absent(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    # In isolated worktree, external/ is empty or absent.
    external_dir = wt_dir / "external"
    if external_dir.exists():
        shutil.rmtree(external_dir)

    # In canonical-main mode, missing external references must fail closed
    proc_canonical = run_verifier(wt_dir, env=mock_github_env)
    assert proc_canonical.returncode != 0
    assert "FAIL  reference-pack source/map integrity check failed" in (proc_canonical.stdout + proc_canonical.stderr)

    # In feature-worktree mode, absent external references must report SKIPPED / NOT_OBSERVED, not PASS
    proc_feature = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    combined = proc_feature.stdout + proc_feature.stderr
    assert "SKIPPED  reference-pack source/map integrity: SKIPPED / NOT_OBSERVED" in combined
    assert "PASS  reference-pack source/map integrity" not in combined
    assert "check(s) SKIPPED / NOT_OBSERVED" in proc_feature.stdout
    assert proc_feature.returncode == 0

    # Negative: Empty manifest (references: []) must fail closed, NOT skip
    selection_file = wt_dir / "reference-pack" / "selection-manifest.json"
    orig_text = selection_file.read_text(encoding="utf-8")
    try:
        selection_file.write_text(json.dumps({"version": 1, "references": []}))
        proc_empty = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        assert proc_empty.returncode != 0
        assert "reference-pack selection manifest contains no files" in (proc_empty.stdout + proc_empty.stderr)
    finally:
        selection_file.write_text(orig_text)


def test_06_partial_external_source_availability(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    # Case A: Partial reference sources (1 out of 132 files)
    one_file = wt_dir / "external" / "videoduplicatefinder" / "README.md"
    one_file.parent.mkdir(parents=True, exist_ok=True)
    one_file.write_text("partial test content\n")

    proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc.returncode != 0
    assert "partially available" in (proc.stdout + proc.stderr)

    # Clean up
    shutil.rmtree(wt_dir / "external")

    # Case B: Inconsistent external directory (contains files/dirs but 0 reference sources match)
    unrelated_file = wt_dir / "external" / "unrelated_pkg" / "dummy.txt"
    unrelated_file.parent.mkdir(parents=True, exist_ok=True)
    unrelated_file.write_text("unrelated file\n")

    proc_inconsistent = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc_inconsistent.returncode != 0
    assert "external reference set is inconsistent" in (proc_inconsistent.stdout + proc_inconsistent.stderr)
    shutil.rmtree(wt_dir / "external")


def test_07_reference_source_curated_file_mismatch(isolated_worktree, mock_github_env):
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

    proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc.returncode != 0
    assert "FAIL  reference-pack source/map integrity check failed" in (proc.stdout + proc.stderr)


def test_08_env_local_absent_and_properly_ignored(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    if env_local.exists():
        env_local.unlink()

    # Must pass when .env.local is absent and ignored
    proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc.returncode == 0
    assert "PASS  prototype .env.local is absent and properly ignored" in proc.stdout


def test_09_env_local_present_but_tracked_or_not_ignored(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    env_local.write_text("GEMINI_API_KEY=fake-secret-key-123456789\n")

    # Case A: Tracked in Git
    run_git(wt_dir, "add", "-f", str(env_local))
    proc_tracked = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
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

    proc_not_ignored = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc_not_ignored.returncode != 0
    assert "FAIL  prototype .env.local is not covered by gitignore" in (proc_not_ignored.stdout + proc_not_ignored.stderr)

    # Restore gitignore
    gitignore.write_text(gitignore_content)
    run_git(wt_dir, "checkout", "HEAD", "--", ".gitignore", "prototypes/google-video-analyzer/.gitignore", check=False)

    # Case C: Symbolic link at .env.local must fail closed
    env_local.unlink()
    env_local.symlink_to("/nonexistent/target")
    proc_symlink = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc_symlink.returncode != 0
    assert "must not be a symbolic link" in (proc_symlink.stdout + proc_symlink.stderr)
    env_local.unlink()

    # Case D: Directory at .env.local must fail closed
    env_local.mkdir()
    proc_dir = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc_dir.returncode != 0
    assert "is a directory" in (proc_dir.stdout + proc_dir.stderr)
    env_local.rmdir()


def github_metadata_env(
    mock_github_env: dict[str, str], metadata: dict[str, object]
) -> dict[str, str]:
    env = dict(mock_github_env)
    env["MOCK_GH_JSON"] = json.dumps(metadata)
    return env


def verifier_output(proc: subprocess.CompletedProcess[str]) -> str:
    return proc.stdout + proc.stderr


def test_10_invalid_option_rejection_is_preserved(isolated_worktree):
    wt_dir, _ = isolated_worktree
    proc = run_verifier(wt_dir, "--bogus-flag")

    assert proc.returncode == 2
    assert "usage:" in verifier_output(proc)


def test_11_require_pushed_canonical_main_behavior(base_test_repo: Path, mock_github_env):
    proc_pushed = run_verifier(base_test_repo, "--require-pushed", env=mock_github_env)
    assert "PASS  remote main exists and is the GitHub default branch" in proc_pushed.stdout
    assert "PASS  GitHub repository visibility matches policy: PUBLIC" in proc_pushed.stdout
    assert "FAIL  remote main/default-branch verification failed" not in verifier_output(proc_pushed)

    env_ls_fail = dict(mock_github_env)
    env_ls_fail["MOCK_GIT_LS_REMOTE_FAIL"] = "1"
    proc_remote_missing = run_verifier(base_test_repo, "--require-pushed", env=env_ls_fail)
    assert proc_remote_missing.returncode != 0
    assert "FAIL  remote main/default-branch verification failed" in verifier_output(proc_remote_missing)

    proc_without_requirement = run_verifier(base_test_repo, env=env_ls_fail)
    assert "remote main exists and is the GitHub default branch" not in proc_without_requirement.stdout
    assert "FAIL  remote main/default-branch verification failed" not in verifier_output(proc_without_requirement)


def test_12_require_pushed_succeeds_in_feature_worktree(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    proc = run_verifier(wt_dir, "--feature-worktree", "--require-pushed", env=mock_github_env)

    assert proc.returncode == 0
    assert "PASS  remote main exists and is the GitHub default branch" in proc.stdout
    assert "PASS  GitHub repository visibility matches policy: PUBLIC" in proc.stdout
    assert "Verification passed with 1 check(s) SKIPPED / NOT_OBSERVED" in proc.stdout


def test_13_require_pushed_rejects_non_main_or_missing_default_branch(
    isolated_worktree, mock_github_env
):
    wt_dir, _ = isolated_worktree
    default_branches = (
        {"name": "develop"},
        None,
    )

    for default_branch in default_branches:
        env = github_metadata_env(mock_github_env, {
            "isPrivate": True,
            "visibility": "PRIVATE",
            "defaultBranchRef": default_branch,
            "url": "https://github.com/Centaurioun/video-intelligence-pipeline",
        })
        proc = run_verifier(wt_dir, "--feature-worktree", "--require-pushed", env=env)

        assert proc.returncode != 0
        assert "FAIL  remote main/default-branch verification failed" in verifier_output(proc)


def test_14_require_pushed_rejects_unavailable_remote_main(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env = dict(mock_github_env)
    env["MOCK_GIT_LS_REMOTE_FAIL"] = "1"
    proc = run_verifier(wt_dir, "--feature-worktree", "--require-pushed", env=env)

    assert proc.returncode != 0
    assert "FAIL  remote main/default-branch verification failed" in verifier_output(proc)


def test_15_require_pushed_rejects_private_repository(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env = github_metadata_env(mock_github_env, {
        "isPrivate": True,
        "visibility": "PRIVATE",
        "defaultBranchRef": {"name": "main"},
        "url": "https://github.com/Centaurioun/video-intelligence-pipeline",
    })
    proc = run_verifier(wt_dir, "--feature-worktree", "--require-pushed", env=env)

    assert proc.returncode != 0
    assert "FAIL  GitHub repository visibility could not be verified against policy" in verifier_output(proc)


@pytest.mark.parametrize("metadata_case", ("cli failure", "empty output", "malformed JSON", "invalid shape"))
def test_16_require_pushed_fails_closed_on_invalid_github_metadata(
    isolated_worktree, mock_github_env, metadata_case: str
):
    wt_dir, _ = isolated_worktree
    env = dict(mock_github_env)
    if metadata_case == "cli failure":
        env["MOCK_GH_FAIL"] = "1"
    elif metadata_case == "empty output":
        env["MOCK_GH_EMPTY"] = "1"
    elif metadata_case == "malformed JSON":
        env["MOCK_GH_JSON"] = "{invalid json content"
    else:
        env["MOCK_GH_JSON"] = "[]"

    proc = run_verifier(wt_dir, "--feature-worktree", "--require-pushed", env=env)
    output = verifier_output(proc)

    assert proc.returncode != 0
    assert "FAIL  GitHub repository visibility could not be verified against policy" in output
    assert "FAIL  remote main/default-branch verification failed" in output
    assert "Traceback" not in output
    assert "JSONDecodeError" not in output
    assert "AttributeError" not in output


def test_17_require_pushed_is_optional_in_feature_worktree(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env = dict(mock_github_env)
    env["MOCK_GIT_LS_REMOTE_FAIL"] = "1"
    proc = run_verifier(wt_dir, "--feature-worktree", env=env)

    assert proc.returncode == 0
    assert "remote main exists and is the GitHub default branch" not in proc.stdout


def test_18_verify_workspace_succeeds_without_ripgrep(
    isolated_worktree, mock_github_env, tmp_path: Path
):
    """Regression test: verify-workspace.sh must work cleanly when rg is absent from PATH."""
    wt_dir, _ = isolated_worktree
    no_rg_bin = tmp_path / "no-rg-bin"
    no_rg_bin.mkdir(parents=True, exist_ok=True)
    rg_stub = no_rg_bin / "rg"
    rg_stub.write_text("#!/usr/bin/env bash\necho 'rg: command not found' >&2\nexit 127\n")
    rg_stub.chmod(0o755)

    env = dict(mock_github_env)
    env["PATH"] = f"{no_rg_bin}:{mock_github_env['PATH']}"

    proc = run_verifier(wt_dir, "--feature-worktree", env=env)
    output = verifier_output(proc)

    assert proc.returncode == 0
    assert "rg: command not found" not in output
    assert "PASS  workspace guidance reflects the approved assertion-level evidence taxonomy" in output
    assert "PASS  no tracked credential environment file is present" in output


def test_19_multiline_regex_and_negated_grep_fail_closed(
    isolated_worktree, mock_github_env, tmp_path: Path
):
    """Regex checks must reject control chars / invalid UTF-8 and fail closed on grep errors."""
    wt_dir, _ = isolated_worktree

    # Control characters between NOT_OBSERVED and 'not' must not match.
    agents = wt_dir / "AGENTS.md"
    orig_agents = agents.read_bytes()
    try:
        agents.write_bytes(
            orig_agents.replace(
                b"`NOT_OBSERVED` is an availability/status condition, not",
                b"`NOT_OBSERVED` \x07\x1b is an availability/status condition, not",
            )
        )
        proc_ctrl = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        assert proc_ctrl.returncode != 0
        assert "FAIL  workspace guidance evidence taxonomy is stale or incomplete" in verifier_output(proc_ctrl)
    finally:
        agents.write_bytes(orig_agents)

    # Missing file on a negated grep check must fail closed, never pass.
    bench = wt_dir / "docs" / "research" / "astra" / "05-benchmark.md"
    orig_bench = bench.read_bytes()
    try:
        bench.unlink()
        proc_missing = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        assert proc_missing.returncode != 0
        assert "FAIL  Gate-0 sampling schedule contains a 2-FPS arithmetic inconsistency" in verifier_output(proc_missing)
    finally:
        bench.write_bytes(orig_bench)

    # Tool error (grep exit 2) on a negated grep check must fail closed.
    bad_grep_bin = tmp_path / "bad-grep-bin"
    bad_grep_bin.mkdir()
    _write_executable(bad_grep_bin / "grep", "#!/usr/bin/env bash\nexit 2\n")
    env_bad_grep = dict(mock_github_env)
    env_bad_grep["PATH"] = f"{bad_grep_bin}:{mock_github_env['PATH']}"
    proc_grep_err = run_verifier(wt_dir, "--feature-worktree", env=env_bad_grep)
    assert proc_grep_err.returncode != 0
    assert "FAIL  Gate-0 sampling schedule contains a 2-FPS arithmetic inconsistency" in verifier_output(proc_grep_err)


def test_20_checksum_fallback_and_strict_validation(
    isolated_worktree, mock_github_env, tmp_path: Path
):
    """Checksum helper must fall back only when shasum is absent and reject malformed lines."""
    wt_dir, _ = isolated_worktree
    chk = wt_dir / "docs" / "audits" / "AUTHORITATIVE_REPORT_INTEGRITY.sha256"
    orig_chk = chk.read_bytes()
    mock_gh = Path(mock_github_env["PATH"].split(":")[0]) / "gh"

    # 1. Preferred shasum absent -> sha256sum fallback succeeds on valid checksum.
    no_shasum_path = _build_filtered_path(
        tmp_path / "no-shasum-bin",
        exclude_tools={"shasum"},
        overrides={"gh": str(mock_gh)},
    )
    proc_fb_ok = run_verifier(wt_dir, "--feature-worktree", env={"PATH": no_shasum_path})
    assert proc_fb_ok.returncode == 0
    assert "PASS  authoritative v1.0 report matches pre-bootstrap SHA-256" in proc_fb_ok.stdout

    # 2. Malformed extra line must fail closed on both shasum and sha256sum (--strict).
    try:
        chk.write_bytes(orig_chk + b"MALFORMED GARBAGE LINE\n")
        proc_shasum_bad = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        assert proc_shasum_bad.returncode != 0
        assert "FAIL  authoritative v1.0 report hash mismatch" in verifier_output(proc_shasum_bad)

        proc_fb_bad = run_verifier(wt_dir, "--feature-worktree", env={"PATH": no_shasum_path})
        assert proc_fb_bad.returncode != 0
        assert "FAIL  authoritative v1.0 report hash mismatch" in verifier_output(proc_fb_bad)
    finally:
        chk.write_bytes(orig_chk)

    # 3. Preferred shasum verification failure must NEVER fall back to sha256sum.
    marker = tmp_path / "sha256sum-called.marker"
    fail_bin = tmp_path / "fail-shasum-bin"
    fail_bin.mkdir()
    _write_executable(fail_bin / "shasum", "#!/usr/bin/env bash\nexit 1\n")
    _write_executable(
        fail_bin / "sha256sum",
        f"#!/usr/bin/env bash\ntouch \"{marker}\"\nexit 0\n",
    )
    env_fail_pref = dict(mock_github_env)
    env_fail_pref["PATH"] = f"{fail_bin}:{mock_github_env['PATH']}"
    proc_no_fb = run_verifier(wt_dir, "--feature-worktree", env=env_fail_pref)
    assert proc_no_fb.returncode != 0
    assert "FAIL  authoritative v1.0 report hash mismatch" in verifier_output(proc_no_fb)
    assert not marker.exists(), "sha256sum fallback must not run when shasum failed verification"


def test_21_manifest_yaml_ruby_and_pyyaml_parity(
    isolated_worktree, mock_github_env, tmp_path: Path
):
    """Ruby and PyYAML manifest validators must enforce identical references structure."""
    wt_dir, _ = isolated_worktree
    manifest = wt_dir / "reference-pack" / "manifest.yaml"
    orig_manifest = manifest.read_bytes()
    mock_gh = Path(mock_github_env["PATH"].split(":")[0]) / "gh"
    pyyaml_python = _find_pyyaml_python()

    invalid_payloads = (
        'references: "123456789012345"\n',
        "references:\n" + "".join(f"  k{i}: {i}\n" for i in range(15)),
    )

    try:
        for payload in invalid_payloads:
            manifest.write_text(payload, encoding="utf-8")
            proc_ruby = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
            assert proc_ruby.returncode != 0
            assert "FAIL  manifest.yaml does not parse or lacks 15 references" in verifier_output(proc_ruby)
    finally:
        manifest.write_bytes(orig_manifest)

    if pyyaml_python is not None:
        no_ruby_path = _build_filtered_path(
            tmp_path / "no-ruby-bin",
            exclude_tools={"ruby"},
            overrides={"gh": str(mock_gh), "python3": pyyaml_python},
        )
        proc_py_ok = run_verifier(wt_dir, "--feature-worktree", env={"PATH": no_ruby_path})
        assert proc_py_ok.returncode == 0
        assert "PASS  manifest.yaml parses and records 15 references" in proc_py_ok.stdout

        try:
            manifest.write_text(invalid_payloads[0], encoding="utf-8")
            proc_py_bad = run_verifier(wt_dir, "--feature-worktree", env={"PATH": no_ruby_path})
            assert proc_py_bad.returncode != 0
            assert "FAIL  manifest.yaml does not parse or lacks 15 references" in verifier_output(proc_py_bad)
        finally:
            manifest.write_bytes(orig_manifest)


def test_22_credential_scan_unusual_paths_errors_and_hermetic_guard(
    isolated_worktree, mock_github_env, tmp_path: Path
):
    """Credential scan must detect quoted/unusual paths without leaking contents, and fail closed on errors."""
    wt_dir, _ = isolated_worktree
    secret_sentinel = "SUPER_SECRET_SENTINEL_VALUE_DO_NOT_LEAK"
    unusual_paths = (
        wt_dir / ".env.café",
        wt_dir / "dir with spaces" / ".env.prod",
        wt_dir / 'dir/.env."quoted"',
    )
    try:
        for path in unusual_paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"API_KEY={secret_sentinel}\n", encoding="utf-8")
            run_git(wt_dir, "add", "-f", str(path.relative_to(wt_dir)))

        proc_detected = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
        out_detected = verifier_output(proc_detected)
        assert proc_detected.returncode != 0
        assert "FAIL  tracked credential environment file(s):" in out_detected
        assert ".env.café" in out_detected
        assert secret_sentinel not in out_detected
    finally:
        for path in unusual_paths:
            run_git(wt_dir, "rm", "-f", "--cached", str(path.relative_to(wt_dir)), check=False)
            if path.exists():
                path.unlink()

    # Enumeration failure (git ls-files -z exits 128) must be distinguished from clean/detected.
    bad_git_bin = tmp_path / "bad-ls-files-bin"
    bad_git_bin.mkdir()
    _write_executable(
        bad_git_bin / "git",
        "#!/usr/bin/env bash\n"
        "if [[ \"${1:-}\" == \"ls-files\" && \"${2:-}\" == \"-z\" ]]; then\n"
        "  exit 128\n"
        "fi\n"
        f"exec \"{REAL_GIT}\" \"$@\"\n",
    )
    env_ls_err = dict(mock_github_env)
    env_ls_err["PATH"] = f"{bad_git_bin}:{mock_github_env['PATH']}"
    proc_err = run_verifier(wt_dir, "--feature-worktree", env=env_ls_err)
    assert proc_err.returncode != 0
    assert "FAIL  tracked credential environment file scan failed (enumeration/tool error)" in verifier_output(proc_err)

    # Omitting mock_github_env must hit the hermetic guard, never live gh.
    proc_guard = run_verifier(wt_dir, "--feature-worktree")
    assert proc_guard.returncode != 0
    assert "FAIL  GitHub repository visibility could not be verified against policy" in verifier_output(proc_guard)

