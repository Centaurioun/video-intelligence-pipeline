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
_BASE_PATH_TOOLS = (
    "bash", "basename", "cat", "cut", "dirname", "env", "find", "git",
    "grep", "python3", "ruby", "sed", "sha256sum", "shasum", "tr", "uname", "wc",
)


def _write_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)
    return path


def _resolve_tool(tool: str) -> str | None:
    return sys.executable if tool == "python3" else shutil.which(tool)


def _replace_symlink(dst: Path, target: str) -> None:
    dst.unlink(missing_ok=True)
    os.symlink(target, dst)


def _link_base_tool(bin_dir: Path, tool: str, skipped: set[str]) -> None:
    if tool in skipped:
        return
    dst = bin_dir / tool
    if dst.exists():
        return
    resolved = _resolve_tool(tool)
    if resolved is not None:
        os.symlink(resolved, dst)


def _build_filtered_path(
    bin_dir: Path,
    exclude_tools: set[str],
    overrides: dict[str, str] | None = None,
) -> str:
    """Create a minimal PATH directory omitting selected tools and applying overrides."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    override_map = overrides or {}
    skipped = exclude_tools | override_map.keys()
    for tool in _BASE_PATH_TOOLS:
        _link_base_tool(bin_dir, tool, skipped)
    for name, target in override_map.items():
        _replace_symlink(bin_dir / name, target)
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


def verifier_output(proc: subprocess.CompletedProcess[str]) -> str:
    return proc.stdout + proc.stderr


def _env_with(base_env: dict[str, str], **extra: str) -> dict[str, str]:
    return {**base_env, **extra}


def _prepend_bin(
    tmp_path: Path, name: str, base_env: dict[str, str], scripts: dict[str, str]
) -> dict[str, str]:
    bin_dir = tmp_path / name
    bin_dir.mkdir(parents=True, exist_ok=True)
    for tool, content in scripts.items():
        _write_executable(bin_dir / tool, content)
    return _env_with(base_env, PATH=f"{bin_dir}:{base_env['PATH']}")


def _assert_verifier_fails(
    cwd: Path, expected_text: str, *args: str, env: dict[str, str] | None = None
) -> str:
    proc = run_verifier(cwd, *args, env=env)
    output = verifier_output(proc)
    assert proc.returncode != 0
    assert expected_text in output
    return output


@pytest.fixture(autouse=True)
def _hermetic_network_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Block accidental live gh, ssh, or remote git invocations when fixtures are omitted."""
    guard_dir = tmp_path / "hermetic-guard-bin"
    guard_dir.mkdir(parents=True, exist_ok=True)
    _write_executable(guard_dir / "gh", "#!/usr/bin/env bash\necho 'hermetic test guard: live gh invocation blocked' >&2\nexit 126\n")
    _write_executable(guard_dir / "ssh", "#!/usr/bin/env bash\necho 'hermetic test guard: live ssh invocation blocked' >&2\nexit 126\n")
    _write_executable(
        guard_dir / "git",
        '#!/usr/bin/env bash\ncase "${1:-}" in ls-remote|fetch|pull|push) '
        'echo "hermetic test guard: remote git operation \'$1\' blocked" >&2; exit 126 ;; esac\n'
        f'exec "{REAL_GIT}" "$@"\n',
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
    default_gh_json = '{"isPrivate":false,"visibility":"PUBLIC","defaultBranchRef":{"name":"main"},"url":"https://github.com/Centaurioun/video-intelligence-pipeline"}'
    _write_executable(
        bin_dir / "gh",
        '#!/usr/bin/env bash\n'
        '[[ -n "${MOCK_GH_FAIL:-}" ]] && exit 1\n'
        '[[ -n "${MOCK_GH_EMPTY:-}" ]] && exit 0\n'
        'case "$*" in *"repo view"*)\n'
        f"  if [[ -n \"${{MOCK_GH_JSON:-}}\" ]]; then printf '%s\\n' \"$MOCK_GH_JSON\"; else printf '%s\\n' '{default_gh_json}'; fi; exit 0 ;;\n"
        '  *) exit 1 ;;\nesac\n',
    )
    _write_executable(
        bin_dir / "git",
        '#!/usr/bin/env bash\ncase "${1:-}" in\n'
        '  ls-remote) [[ -n "${MOCK_GIT_LS_REMOTE_FAIL:-}" ]] && exit 2\n'
        "    if [[ -n \"${MOCK_GIT_LS_REMOTE_OUT:-}\" ]]; then printf '%s\\n' \"$MOCK_GIT_LS_REMOTE_OUT\"; "
        "else printf '18e909dc99e8e229496485b8ab69dc71fa1db9df\\trefs/heads/main\\n'; fi; exit 0 ;;\n"
        '  fetch|pull|push) echo "hermetic test guard: remote git operation \'$1\' blocked" >&2; exit 126 ;;\n'
        f'esac\nexec "{REAL_GIT}" "$@"\n',
    )
    return {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}"}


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
    _assert_verifier_fails(wt_dir, "FAIL  local branch is not main", env=mock_github_env)

    # Expected-HEAD identity checks on canonical-main:
    main_head = run_git(base_test_repo, "rev-parse", "HEAD").stdout.strip()
    main_parent = run_git(base_test_repo, "rev-parse", "HEAD~1").stdout.strip()

    # 1. Matching exact SHA via flag passes
    proc_head_good = run_verifier(base_test_repo, "--expected-head", main_head, env=mock_github_env)
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_head_good.stdout
    assert "does not match expected-head" not in verifier_output(proc_head_good)
    assert "expected HEAD must be an exact 40-character" not in verifier_output(proc_head_good)

    # 2. Matching exact SHA via explicit --mode canonical-main passes
    proc_mode_good = run_verifier(base_test_repo, "--mode", "canonical-main", "--expected-head", main_head, env=mock_github_env)
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_mode_good.stdout
    assert "does not match expected-head" not in verifier_output(proc_mode_good)
    assert "expected HEAD must be an exact 40-character" not in verifier_output(proc_mode_good)

    # 3. Non-SHA or malformed revision expressions fail closed
    for bad_head in ("HEAD", "main", "HEAD~1", main_head[:7], main_head.upper(), main_head[:39], main_head + "0", main_head[:-1] + "g"):
        _assert_verifier_fails(
            base_test_repo,
            "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA",
            "--expected-head", bad_head, env=mock_github_env,
        )

    # 4. Non-existent 40-character hexadecimal SHA fails closed
    _assert_verifier_fails(base_test_repo, "expected HEAD commit does not exist", "--expected-head", "0" * 40, env=mock_github_env)

    # 5. Mismatched commit SHA fails closed
    _assert_verifier_fails(base_test_repo, "does not match expected-head", "--expected-head", main_parent, env=mock_github_env)

    # 6. EXPECTED_HEAD environment variable in canonical-main mode
    proc_env_good = run_verifier(base_test_repo, env=_env_with(mock_github_env, EXPECTED_HEAD=main_head))
    assert f"PASS  canonical main HEAD matches expected: {main_head}" in proc_env_good.stdout
    assert "does not match expected-head" not in verifier_output(proc_env_good)
    assert "expected HEAD must be an exact 40-character" not in verifier_output(proc_env_good)

    _assert_verifier_fails(
        base_test_repo,
        "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA",
        env=_env_with(mock_github_env, EXPECTED_HEAD="HEAD"),
    )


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
        _assert_verifier_fails(wt_dir, "FAIL  origin is unexpected or missing", "--feature-worktree", env=mock_github_env)
    finally:
        run_git(wt_dir, "remote", "set-url", "origin", orig_url)

    # Negative 2: Directory not registered as a git worktree
    fake_wt = tmp_path / "fake-repo"
    (fake_wt / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, fake_wt / "scripts" / "verify-workspace.sh")
    _assert_verifier_fails(fake_wt, "not a valid Git worktree", "--feature-worktree", env=mock_github_env)

    # Negative 3: Canonical main directory rejects --feature-worktree mode
    _assert_verifier_fails(base_test_repo, "feature-worktree mode requires an isolated feature worktree", "--feature-worktree", env=mock_github_env)

    # Negative 4: Spoofed worktree (forward pointer to real worktree gitdir, but backlink mismatch)
    spoof_dir = tmp_path / "spoof-wt"
    spoof_dir.mkdir(parents=True)
    git_dir_out = run_git(wt_dir, "rev-parse", "--git-dir").stdout.strip()
    (spoof_dir / ".git").write_text(f"gitdir: {git_dir_out}\n")
    (spoof_dir / "scripts").mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, spoof_dir / "scripts" / "verify-workspace.sh")
    _assert_verifier_fails(spoof_dir, "bidirectional worktree link verification failed", "--feature-worktree", env=mock_github_env)

    # Negative 5: Worktree checking out branch 'main' rejects --feature-worktree mode
    wt_main_dir = tmp_path / "wt-main"
    run_git(base_test_repo, "checkout", "-b", "temp-switch-branch")
    try:
        run_git(base_test_repo, "worktree", "add", str(wt_main_dir), "main")
        shutil.copy2(VERIFY_SCRIPT, wt_main_dir / "scripts" / "verify-workspace.sh")
        _assert_verifier_fails(wt_main_dir, "feature-worktree mode cannot be used on branch main", "--feature-worktree", env=mock_github_env)
    finally:
        run_git(base_test_repo, "worktree", "remove", "--force", str(wt_main_dir), check=False)
        run_git(base_test_repo, "checkout", "main")
        run_git(base_test_repo, "branch", "-D", "temp-switch-branch", check=False)


def test_04_detached_head_with_and_without_identity_evidence(isolated_worktree, mock_github_env):
    wt_dir, branch_name = isolated_worktree
    head_sha = run_git(wt_dir, "rev-parse", "HEAD").stdout.strip()
    parent_sha = run_git(wt_dir, "rev-parse", "HEAD~1").stdout.strip()
    bad_exprs = (
        "HEAD", "main", branch_name, "HEAD~1", "HEAD^0",
        head_sha[:7], head_sha.upper(), head_sha[:39], head_sha + "a",
        head_sha[:-1] + "g", "g" * 40, "not-a-sha",
    )
    bad_sha_msg = "expected HEAD must be an exact 40-character lowercase hexadecimal commit SHA"

    # Part A: Feature branch mode (attached branch)
    for bad_expr in bad_exprs:
        _assert_verifier_fails(wt_dir, bad_sha_msg, "--feature-worktree", "--expected-head", bad_expr, env=mock_github_env)

    # Valid SHA on feature branch that matches HEAD: passes
    proc_branch_good = run_verifier(wt_dir, "--feature-worktree", "--expected-head", head_sha, env=mock_github_env)
    assert proc_branch_good.returncode == 0
    assert f"PASS  feature worktree branch is {branch_name} (HEAD matches expected: {head_sha})" in proc_branch_good.stdout

    # Valid matching SHA via EXPECTED_HEAD environment variable in feature branch mode: passes
    proc_env_branch = run_verifier(wt_dir, "--feature-worktree", env=_env_with(mock_github_env, EXPECTED_HEAD=head_sha))
    assert proc_env_branch.returncode == 0
    assert f"PASS  feature worktree branch is {branch_name} (HEAD matches expected: {head_sha})" in proc_env_branch.stdout

    # Non-existent and mismatched SHAs on feature branch: fail closed
    _assert_verifier_fails(wt_dir, "expected HEAD commit does not exist", "--feature-worktree", "--expected-head", "0" * 40, env=mock_github_env)
    _assert_verifier_fails(wt_dir, "does not match expected-head", "--feature-worktree", "--expected-head", parent_sha, env=mock_github_env)

    # Part B: Detached HEAD mode
    run_git(wt_dir, "checkout", "--detach", head_sha)
    _assert_verifier_fails(wt_dir, "lacks required identity evidence", "--feature-worktree", env=mock_github_env)

    for bad_expr in bad_exprs:
        _assert_verifier_fails(wt_dir, bad_sha_msg, "--feature-worktree", "--expected-head", bad_expr, env=mock_github_env)

    _assert_verifier_fails(wt_dir, "expected HEAD commit does not exist", "--feature-worktree", "--expected-head", "0" * 40, env=mock_github_env)
    _assert_verifier_fails(wt_dir, "does not match expected identity evidence", "--feature-worktree", "--expected-head", parent_sha, env=mock_github_env)

    # With correct identity evidence via CLI flag and EXPECTED_HEAD env: MUST pass
    proc_good_id = run_verifier(wt_dir, "--feature-worktree", "--expected-head", head_sha, env=mock_github_env)
    assert proc_good_id.returncode == 0
    assert f"PASS  isolated feature worktree has verified detached HEAD: {head_sha}" in proc_good_id.stdout

    proc_env = run_verifier(wt_dir, "--feature-worktree", env=_env_with(mock_github_env, EXPECTED_HEAD=head_sha))
    assert proc_env.returncode == 0
    assert f"PASS  isolated feature worktree has verified detached HEAD: {head_sha}" in proc_env.stdout

    # With invalid EXPECTED_HEAD environment variable (e.g. HEAD): MUST fail closed
    _assert_verifier_fails(wt_dir, bad_sha_msg, "--feature-worktree", env=_env_with(mock_github_env, EXPECTED_HEAD="HEAD"))


def test_05_entire_external_reference_set_absent(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    external_dir = wt_dir / "external"
    if external_dir.exists():
        shutil.rmtree(external_dir)

    # In canonical-main mode, missing external references must fail closed
    _assert_verifier_fails(wt_dir, "FAIL  reference-pack source/map integrity check failed", env=mock_github_env)

    # In feature-worktree mode, absent external references must report SKIPPED / NOT_OBSERVED, not PASS
    proc_feature = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    combined = verifier_output(proc_feature)
    assert "SKIPPED  reference-pack source/map integrity: SKIPPED / NOT_OBSERVED" in combined
    assert "PASS  reference-pack source/map integrity" not in combined
    assert "check(s) SKIPPED / NOT_OBSERVED" in proc_feature.stdout
    assert proc_feature.returncode == 0

    # Negative: Empty manifest (references: []) must fail closed, NOT skip
    selection_file = wt_dir / "reference-pack" / "selection-manifest.json"
    orig_text = selection_file.read_text(encoding="utf-8")
    try:
        selection_file.write_text(json.dumps({"version": 1, "references": []}))
        _assert_verifier_fails(wt_dir, "reference-pack selection manifest contains no files", "--feature-worktree", env=mock_github_env)
    finally:
        selection_file.write_text(orig_text)


def test_06_partial_external_source_availability(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    # Case A: Partial reference sources (1 out of 132 files)
    one_file = wt_dir / "external" / "videoduplicatefinder" / "README.md"
    one_file.parent.mkdir(parents=True, exist_ok=True)
    one_file.write_text("partial test content\n")
    _assert_verifier_fails(wt_dir, "partially available", "--feature-worktree", env=mock_github_env)
    shutil.rmtree(wt_dir / "external")

    # Case B: Inconsistent external directory (contains files/dirs but 0 reference sources match)
    unrelated_file = wt_dir / "external" / "unrelated_pkg" / "dummy.txt"
    unrelated_file.parent.mkdir(parents=True, exist_ok=True)
    unrelated_file.write_text("unrelated file\n")
    _assert_verifier_fails(wt_dir, "external reference set is inconsistent", "--feature-worktree", env=mock_github_env)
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
    _assert_verifier_fails(wt_dir, "FAIL  reference-pack source/map integrity check failed", "--feature-worktree", env=mock_github_env)


def test_08_env_local_absent_and_properly_ignored(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    if env_local.exists():
        env_local.unlink()

    proc = run_verifier(wt_dir, "--feature-worktree", env=mock_github_env)
    assert proc.returncode == 0
    assert "PASS  prototype .env.local is absent and properly ignored" in proc.stdout


def test_09_env_local_present_but_tracked_or_not_ignored(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env_local = wt_dir / "prototypes" / "google-video-analyzer" / ".env.local"
    env_local.write_text("GEMINI_API_KEY=fake-secret-key-123456789\n")

    # Case A: Tracked in Git
    run_git(wt_dir, "add", "-f", str(env_local))
    _assert_verifier_fails(wt_dir, "FAIL  prototype .env.local is tracked in Git", "--feature-worktree", env=mock_github_env)
    run_git(wt_dir, "reset", "HEAD", str(env_local))

    # Case B: Not covered by gitignore
    proto_gitignore = wt_dir / "prototypes" / "google-video-analyzer" / ".gitignore"
    if proto_gitignore.exists():
        run_git(wt_dir, "rm", "-f", "prototypes/google-video-analyzer/.gitignore")
    gitignore = wt_dir / ".gitignore"
    gitignore_content = gitignore.read_text(encoding="utf-8")
    gitignore.write_text("\n".join(line for line in gitignore_content.splitlines() if not line.startswith(".env")))
    _assert_verifier_fails(wt_dir, "FAIL  prototype .env.local is not covered by gitignore", "--feature-worktree", env=mock_github_env)

    gitignore.write_text(gitignore_content)
    run_git(wt_dir, "checkout", "HEAD", "--", ".gitignore", "prototypes/google-video-analyzer/.gitignore", check=False)

    # Case C: Symbolic link at .env.local must fail closed
    env_local.unlink()
    env_local.symlink_to("/nonexistent/target")
    _assert_verifier_fails(wt_dir, "must not be a symbolic link", "--feature-worktree", env=mock_github_env)
    env_local.unlink()

    # Case D: Directory at .env.local must fail closed
    env_local.mkdir()
    _assert_verifier_fails(wt_dir, "is a directory", "--feature-worktree", env=mock_github_env)
    env_local.rmdir()


def github_metadata_env(mock_github_env: dict[str, str], metadata: dict[str, object]) -> dict[str, str]:
    return _env_with(mock_github_env, MOCK_GH_JSON=json.dumps(metadata))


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

    env_ls_fail = _env_with(mock_github_env, MOCK_GIT_LS_REMOTE_FAIL="1")
    _assert_verifier_fails(base_test_repo, "FAIL  remote main/default-branch verification failed", "--require-pushed", env=env_ls_fail)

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


def test_13_require_pushed_rejects_non_main_or_missing_default_branch(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    for default_branch in ({"name": "develop"}, None):
        env = github_metadata_env(mock_github_env, {
            "isPrivate": True,
            "visibility": "PRIVATE",
            "defaultBranchRef": default_branch,
            "url": "https://github.com/Centaurioun/video-intelligence-pipeline",
        })
        _assert_verifier_fails(wt_dir, "FAIL  remote main/default-branch verification failed", "--feature-worktree", "--require-pushed", env=env)


def test_14_require_pushed_rejects_unavailable_remote_main(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env = _env_with(mock_github_env, MOCK_GIT_LS_REMOTE_FAIL="1")
    _assert_verifier_fails(wt_dir, "FAIL  remote main/default-branch verification failed", "--feature-worktree", "--require-pushed", env=env)


def test_15_require_pushed_rejects_private_repository(isolated_worktree, mock_github_env):
    wt_dir, _ = isolated_worktree
    env = github_metadata_env(mock_github_env, {
        "isPrivate": True,
        "visibility": "PRIVATE",
        "defaultBranchRef": {"name": "main"},
        "url": "https://github.com/Centaurioun/video-intelligence-pipeline",
    })
    _assert_verifier_fails(
        wt_dir,
        "FAIL  GitHub repository visibility could not be verified against policy",
        "--feature-worktree", "--require-pushed", env=env,
    )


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
    proc = run_verifier(wt_dir, "--feature-worktree", env=_env_with(mock_github_env, MOCK_GIT_LS_REMOTE_FAIL="1"))
    assert proc.returncode == 0
    assert "remote main exists and is the GitHub default branch" not in proc.stdout


def test_18_verify_workspace_succeeds_without_ripgrep(isolated_worktree, mock_github_env, tmp_path: Path):
    """Regression test: verify-workspace.sh must work cleanly when rg is absent from PATH."""
    wt_dir, _ = isolated_worktree
    env = _prepend_bin(tmp_path, "no-rg-bin", mock_github_env, {
        "rg": "#!/usr/bin/env bash\necho 'rg: command not found' >&2\nexit 127\n",
    })
    proc = run_verifier(wt_dir, "--feature-worktree", env=env)
    output = verifier_output(proc)
    assert proc.returncode == 0
    assert "rg: command not found" not in output
    assert "PASS  workspace guidance reflects the approved assertion-level evidence taxonomy" in output
    assert "PASS  no tracked credential environment file is present" in output


def test_19_multiline_regex_and_negated_grep_fail_closed(isolated_worktree, mock_github_env, tmp_path: Path):
    """Regex checks must reject control chars / invalid UTF-8 and fail closed on grep errors."""
    wt_dir, _ = isolated_worktree

    # Control characters between NOT_OBSERVED and 'not' must not match.
    agents = wt_dir / "AGENTS.md"
    orig_agents = agents.read_bytes()
    try:
        agents.write_bytes(orig_agents.replace(
            b"`NOT_OBSERVED` is an availability/status condition, not",
            b"`NOT_OBSERVED` \x07\x1b is an availability/status condition, not",
        ))
        _assert_verifier_fails(wt_dir, "FAIL  workspace guidance evidence taxonomy is stale or incomplete", "--feature-worktree", env=mock_github_env)
    finally:
        agents.write_bytes(orig_agents)

    # Missing file on a negated grep check must fail closed, never pass.
    bench = wt_dir / "docs" / "research" / "astra" / "05-benchmark.md"
    orig_bench = bench.read_bytes()
    try:
        bench.unlink()
        _assert_verifier_fails(wt_dir, "FAIL  Gate-0 sampling schedule contains a 2-FPS arithmetic inconsistency", "--feature-worktree", env=mock_github_env)
    finally:
        bench.write_bytes(orig_bench)

    # Tool error (grep exit 2) on a negated grep check must fail closed.
    env_bad_grep = _prepend_bin(tmp_path, "bad-grep-bin", mock_github_env, {"grep": "#!/usr/bin/env bash\nexit 2\n"})
    _assert_verifier_fails(wt_dir, "FAIL  Gate-0 sampling schedule contains a 2-FPS arithmetic inconsistency", "--feature-worktree", env=env_bad_grep)


def test_20_checksum_fallback_and_strict_validation(isolated_worktree, mock_github_env, tmp_path: Path):
    """Checksum helper must fall back only when shasum is absent and reject malformed lines."""
    wt_dir, _ = isolated_worktree
    chk = wt_dir / "docs" / "audits" / "AUTHORITATIVE_REPORT_INTEGRITY.sha256"
    orig_chk = chk.read_bytes()
    mock_gh = Path(mock_github_env["PATH"].split(":")[0]) / "gh"

    # 1. Preferred shasum absent -> sha256sum fallback succeeds on valid checksum.
    no_shasum_path = _build_filtered_path(tmp_path / "no-shasum-bin", exclude_tools={"shasum"}, overrides={"gh": str(mock_gh)})
    proc_fb_ok = run_verifier(wt_dir, "--feature-worktree", env={"PATH": no_shasum_path})
    assert proc_fb_ok.returncode == 0
    assert "PASS  authoritative v1.0 report matches pre-bootstrap SHA-256" in proc_fb_ok.stdout

    # 2. Malformed extra line must fail closed on both shasum and sha256sum (--strict).
    try:
        chk.write_bytes(orig_chk + b"MALFORMED GARBAGE LINE\n")
        _assert_verifier_fails(wt_dir, "FAIL  authoritative v1.0 report hash mismatch", "--feature-worktree", env=mock_github_env)
        _assert_verifier_fails(wt_dir, "FAIL  authoritative v1.0 report hash mismatch", "--feature-worktree", env={"PATH": no_shasum_path})
    finally:
        chk.write_bytes(orig_chk)

    # 3. Preferred shasum verification failure must NEVER fall back to sha256sum.
    marker = tmp_path / "sha256sum-called.marker"
    env_fail_pref = _prepend_bin(tmp_path, "fail-shasum-bin", mock_github_env, {
        "shasum": "#!/usr/bin/env bash\nexit 1\n",
        "sha256sum": f'#!/usr/bin/env bash\ntouch "{marker}"\nexit 0\n',
    })
    _assert_verifier_fails(wt_dir, "FAIL  authoritative v1.0 report hash mismatch", "--feature-worktree", env=env_fail_pref)
    assert not marker.exists(), "sha256sum fallback must not run when shasum failed verification"


def test_21_manifest_yaml_ruby_and_pyyaml_parity(isolated_worktree, mock_github_env, tmp_path: Path):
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
            _assert_verifier_fails(wt_dir, "FAIL  manifest.yaml does not parse or lacks 15 references", "--feature-worktree", env=mock_github_env)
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
            _assert_verifier_fails(wt_dir, "FAIL  manifest.yaml does not parse or lacks 15 references", "--feature-worktree", env={"PATH": no_ruby_path})
        finally:
            manifest.write_bytes(orig_manifest)


def test_22_credential_scan_unusual_paths_errors_and_hermetic_guard(isolated_worktree, mock_github_env, tmp_path: Path):
    """Credential scan must detect quoted/unusual paths without leaking contents, and fail closed on errors."""
    wt_dir, _ = isolated_worktree
    secret_sentinel = "SUPER_SECRET_SENTINEL_VALUE_DO_NOT_LEAK"
    unusual_paths = (wt_dir / ".env.café", wt_dir / "dir with spaces" / ".env.prod", wt_dir / 'dir/.env."quoted"')
    try:
        for path in unusual_paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"API_KEY={secret_sentinel}\n", encoding="utf-8")
            run_git(wt_dir, "add", "-f", str(path.relative_to(wt_dir)))

        out_detected = _assert_verifier_fails(wt_dir, "FAIL  tracked credential environment file(s):", "--feature-worktree", env=mock_github_env)
        assert ".env.café" in out_detected
        assert secret_sentinel not in out_detected
    finally:
        for path in unusual_paths:
            run_git(wt_dir, "rm", "-f", "--cached", str(path.relative_to(wt_dir)), check=False)
            path.unlink(missing_ok=True)

    # Enumeration failure (git ls-files -z exits 128) must be distinguished from clean/detected.
    env_ls_err = _prepend_bin(tmp_path, "bad-ls-files-bin", mock_github_env, {
        "git": f'#!/usr/bin/env bash\n[[ "${{1:-}}" == "ls-files" && "${{2:-}}" == "-z" ]] && exit 128\nexec "{REAL_GIT}" "$@"\n',
    })
    _assert_verifier_fails(wt_dir, "FAIL  tracked credential environment file scan failed (enumeration/tool error)", "--feature-worktree", env=env_ls_err)

    # Omitting mock_github_env must hit the hermetic guard, never live gh.
    _assert_verifier_fails(wt_dir, "FAIL  GitHub repository visibility could not be verified against policy", "--feature-worktree")

