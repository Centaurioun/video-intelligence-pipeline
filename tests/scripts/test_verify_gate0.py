"""Unit and CLI regression tests for scripts/verify-gate0.py.

Covers:
- Explicit flag dispatch table completeness and fail-closed VERIFY_NOT_IMPLEMENTED.
- All 11 previously silent domain flags plus --synthetic-only delegating to their
  governing tests/gate0/ pytest suites with target deduplication and PYTHONPATH=src.
- Anchored sk- secret regex (no false positives on task-packet-* identifiers,
  still rejects standalone sk-... tokens and other secret families).
- Fail-closed git ls-files error handling (non-zero returncode and OSError).
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify-gate0.py"

MEDIA_SAMPLING_TESTS = (
    "tests/gate0/media/test_pts.py",
    "tests/gate0/media/test_windows.py",
    "tests/gate0/media/test_sampler.py",
    "tests/gate0/media/test_ffprobe_adapter.py",
)
RETENTION_ROLLBACK_TESTS = (
    "tests/gate0/unit/test_failure_retention.py",
    "tests/gate0/unit/test_rollback.py",
)

EXPECTED_DELEGATED_MAP = {
    "synthetic_only": ("tests/gate0/integration/test_synthetic_acceptance.py",),
    "sampling": MEDIA_SAMPLING_TESTS,
    "target_conservation": MEDIA_SAMPLING_TESTS,
    "selected_stream": MEDIA_SAMPLING_TESTS,
    "representations": ("tests/gate0/unit/test_arms.py",),
    "ranking": ("tests/gate0/unit/test_ranking.py",),
    "determinism": ("tests/gate0/unit/test_ranking.py",),
    "metrics": ("tests/gate0/unit/test_metrics_decision.py",),
    "decision_precedence": ("tests/gate0/unit/test_metrics_decision.py",),
    "retention": RETENTION_ROLLBACK_TESTS,
    "rollback": RETENTION_ROLLBACK_TESTS,
    "invalidation": RETENTION_ROLLBACK_TESTS,
}


def _load_verifier() -> ModuleType:
    spec = importlib.util.spec_from_file_location("verify_gate0_under_test", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _init_temp_git_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    for rel, content in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", rel], check=True)
    return repo


# ---------------------------------------------------------------------------
# Explicit dispatch table & fail-closed VERIFY_NOT_IMPLEMENTED
# ---------------------------------------------------------------------------


def test_every_registered_flag_has_a_concrete_handler() -> None:
    mod = _load_verifier()
    assert set(mod.REGISTERED_CHECK_FLAGS) == set(mod.FLAG_HANDLERS)
    for flag in mod.REGISTERED_CHECK_FLAGS:
        assert mod._has_registered_handler(flag), f"flag {flag!r} lacks a registered handler"


def test_unregistered_handler_fails_closed_with_verify_not_implemented(monkeypatch, capsys) -> None:
    mod = _load_verifier()
    monkeypatch.delitem(mod.FLAG_HANDLERS, "sampling")
    rc = mod.main(["--sampling"])
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_NOT_IMPLEMENTED" in captured.err
    assert "--sampling" in captured.err
    assert "sampling=PASS" not in captured.out


def test_invalid_handler_category_fails_closed_with_verify_not_implemented(monkeypatch, capsys) -> None:
    mod = _load_verifier()
    monkeypatch.setitem(mod.FLAG_HANDLERS, "ranking", "unwired")
    rc = mod.main(["--ranking"])
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_NOT_IMPLEMENTED" in captured.err
    assert "--ranking" in captured.err
    assert "ranking=PASS" not in captured.out


# ---------------------------------------------------------------------------
# Delegated pytest mapping, deduplication, PYTHONPATH, and fail-closed errors
# ---------------------------------------------------------------------------


def test_delegated_pytest_mapping_matches_gate0_plan() -> None:
    mod = _load_verifier()
    assert mod.DELEGATED_PYTEST_TARGETS == EXPECTED_DELEGATED_MAP


@pytest.mark.parametrize(
    ("cli_flags", "expected_targets", "expected_tokens"),
    [
        (
            ["--sampling", "--target-conservation", "--selected-stream"],
            list(MEDIA_SAMPLING_TESTS),
            ["sampling=PASS", "target_conservation=PASS", "selected_stream=PASS"],
        ),
        (
            ["--representations"],
            ["tests/gate0/unit/test_arms.py"],
            ["representations=PASS"],
        ),
        (
            ["--ranking", "--determinism"],
            ["tests/gate0/unit/test_ranking.py"],
            ["ranking=PASS", "determinism=PASS"],
        ),
        (
            ["--metrics", "--decision-precedence"],
            ["tests/gate0/unit/test_metrics_decision.py"],
            ["metrics=PASS", "decision_precedence=PASS"],
        ),
        (
            ["--retention", "--rollback", "--invalidation"],
            list(RETENTION_ROLLBACK_TESTS),
            ["retention=PASS", "rollback=PASS", "invalidation=PASS"],
        ),
        (
            ["--synthetic-only"],
            ["tests/gate0/integration/test_synthetic_acceptance.py"],
            ["synthetic_only=PASS"],
        ),
    ],
)
def test_delegated_flags_deduplicate_targets_and_set_pythonpath(
    monkeypatch, capsys, cli_flags: list[str], expected_targets: list[str], expected_tokens: list[str]
) -> None:
    mod = _load_verifier()
    calls: list[tuple[list[str], dict[str, str], Path]] = []

    def fake_run(cmd, *, cwd, env, capture_output, text, check):
        calls.append((list(cmd), dict(env), Path(cwd)))
        return subprocess.CompletedProcess(cmd, 0, stdout="1 passed\n", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    rc = mod.main(cli_flags)
    captured = capsys.readouterr()

    assert rc == 0, captured.err
    assert len(calls) == 1
    cmd, env, cwd = calls[0]
    assert cmd[:4] == [sys.executable, "-m", "pytest", "-q"]
    assert cmd[4:] == expected_targets
    assert cwd == REPO_ROOT
    assert str(REPO_ROOT / "src") in env["PYTHONPATH"].split(os.pathsep)
    for token in expected_tokens:
        assert token in captured.out


@pytest.mark.parametrize(
    "flag",
    [
        "--synthetic-only",
        "--sampling",
        "--target-conservation",
        "--selected-stream",
        "--representations",
        "--ranking",
        "--determinism",
        "--metrics",
        "--decision-precedence",
        "--retention",
        "--rollback",
        "--invalidation",
    ],
)
def test_delegated_flag_fails_closed_when_pytest_fails(monkeypatch, capsys, flag: str) -> None:
    mod = _load_verifier()

    def failing_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="1 failed\n", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", failing_run)
    rc = mod.main([flag])
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID:" in captured.err
    assert f"{flag.lstrip('-').replace('-', '_')}=PASS" not in captured.out


def test_delegated_flag_fails_closed_when_pytest_unavailable(monkeypatch, capsys) -> None:
    mod = _load_verifier()

    def missing_pytest(cmd, **kwargs):
        raise FileNotFoundError("pytest interpreter unavailable")

    monkeypatch.setattr(mod.subprocess, "run", missing_pytest)
    rc = mod.main(["--synthetic-only"])
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "unavailable" in captured.err
    assert "synthetic_only=PASS" not in captured.out


def test_delegated_flag_fails_closed_when_target_file_missing(tmp_path: Path, capsys) -> None:
    mod = _load_verifier()
    rc = mod.main(["--synthetic-only"], repo_root=tmp_path)
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "missing delegated pytest target" in captured.err
    assert "synthetic_only=PASS" not in captured.out


# ---------------------------------------------------------------------------
# Anchored --secrets regex and git ls-files fail-closed behavior
# ---------------------------------------------------------------------------


def test_secret_pattern_ignores_embedded_sk_identifiers() -> None:
    mod = _load_verifier()
    benign_samples = [
        "task-packet-20261007-0002",
        "task-packet-20261007-0002-extended-identifier",
        "my_sk-" + "a" * 24,
        "ask-" + "b" * 24,
        "foo-sk-" + "c" * 24,
        "123sk-" + "d" * 24,
    ]
    for sample in benign_samples:
        assert mod.SECRET_PATTERN.search(sample) is None, f"unexpected false positive on {sample!r}"


def test_secret_pattern_matches_real_secret_shapes() -> None:
    mod = _load_verifier()
    # Construct synthetic test shapes dynamically so this tracked test file
    # itself never contains literal secret-matching tokens.
    positive_samples = [
        "sk-" + "a" * 24,
        "API_KEY=" + "sk-" + "B" * 22,
        '"' + "sk-" + "0" * 20 + '"',
        "AIza" + "A" * 24,
        "AKIA" + "0" * 16,
        "github_pat_" + "z" * 24,
        "-----BEGIN " + "PRIVATE KEY-----",
        "-----BEGIN RSA " + "PRIVATE KEY-----",
    ]
    for sample in positive_samples:
        assert mod.SECRET_PATTERN.search(sample) is not None, f"missed positive pattern {sample!r}"


def test_secrets_passes_on_temp_repo_with_task_packet_identifier(tmp_path: Path, capsys) -> None:
    mod = _load_verifier()
    repo = _init_temp_git_repo(
        tmp_path,
        {"notes.txt": "tracked reference: task-packet-20261007-0002-verification\n"},
    )
    rc = mod.main(["--secrets", "--redaction"], repo_root=repo)
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "secrets=PASS" in captured.out
    assert "redaction=PASS" in captured.out


def test_secrets_rejects_temp_repo_with_standalone_sk_token(tmp_path: Path, capsys) -> None:
    mod = _load_verifier()
    fake_token = "sk-" + "x" * 24
    repo = _init_temp_git_repo(tmp_path, {"leaked.env": f"OPENAI_API_KEY={fake_token}\n"})
    rc = mod.main(["--secrets"], repo_root=repo)
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID: tracked secret pattern found" in captured.err
    assert "secrets=PASS" not in captured.out


def test_secrets_fails_closed_when_git_ls_files_returns_nonzero(tmp_path: Path, capsys) -> None:
    mod = _load_verifier()
    non_git_dir = tmp_path / "not-a-git-repo"
    non_git_dir.mkdir()
    rc = mod.main(["--secrets"], repo_root=non_git_dir)
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID: git ls-files failed" in captured.err
    assert "secrets=PASS" not in captured.out


def test_secrets_fails_closed_when_git_binary_unavailable(monkeypatch, capsys) -> None:
    mod = _load_verifier()

    def missing_git(cmd, **kwargs):
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(mod.subprocess, "run", missing_git)
    rc = mod.main(["--secrets"])
    captured = capsys.readouterr()
    assert rc == 30
    assert "VERIFY_INVALID: git ls-files failed" in captured.err
    assert "secrets=PASS" not in captured.out


# ---------------------------------------------------------------------------
# End-to-end CLI regression tests against the real repository
# ---------------------------------------------------------------------------


def test_cli_secrets_and_redaction_pass_on_repo() -> None:
    result = _run_cli("--secrets", "--redaction")
    assert result.returncode == 0, result.stderr
    assert "secrets=PASS" in result.stdout
    assert "redaction=PASS" in result.stdout


def test_cli_synthetic_only_sampling_ranking_determinism_pass() -> None:
    result = _run_cli("--synthetic-only", "--sampling", "--ranking", "--determinism")
    assert result.returncode == 0, result.stderr
    for token in ("synthetic_only=PASS", "sampling=PASS", "ranking=PASS", "determinism=PASS"):
        assert token in result.stdout


def test_cli_remaining_domain_flags_pass() -> None:
    result = _run_cli(
        "--target-conservation",
        "--selected-stream",
        "--representations",
        "--metrics",
        "--decision-precedence",
        "--retention",
        "--rollback",
        "--invalidation",
    )
    assert result.returncode == 0, result.stderr
    for token in (
        "target_conservation=PASS",
        "selected_stream=PASS",
        "representations=PASS",
        "metrics=PASS",
        "decision_precedence=PASS",
        "retention=PASS",
        "rollback=PASS",
        "invalidation=PASS",
    ):
        assert token in result.stdout
