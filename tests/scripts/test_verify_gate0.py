"""Unit tests for scripts/verify-gate0.py fail-closed flag handling and static checks."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts/verify-gate0.py"
UNIMPLEMENTED_FLAGS = (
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
)


def _load_verifier_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("verify_gate0_module", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_cli(*flags: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *flags],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def _init_git_repo(repo_dir: Path, files: dict[str, str]) -> None:
    subprocess.run(["git", "init", "-q", str(repo_dir)], check=True)
    for rel_path, content in files.items():
        target = repo_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "."], check=True)


def _write_valid_fixture_catalog(root: Path) -> Path:
    fixtures_dir = root / "tests/gate0/fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    source_catalog = REPO_ROOT / "tests/gate0/fixtures/catalog.json"
    target = fixtures_dir / "catalog.json"
    target.write_text(source_catalog.read_text(encoding="utf-8"), encoding="utf-8")
    return fixtures_dir


@pytest.mark.parametrize("flag", UNIMPLEMENTED_FLAGS)
def test_unimplemented_flag_exits_30_with_not_implemented_diagnostic(flag: str) -> None:
    result = _run_cli(flag)
    assert result.returncode == 30
    assert f"VERIFY_NOT_IMPLEMENTED: {flag} has no verifier implementation" in result.stderr
    assert "PASS" not in result.stdout


def test_multiple_unimplemented_flags_report_each_before_any_pass() -> None:
    result = _run_cli("--synthetic-only", "--sampling", "--ranking", "--determinism")
    assert result.returncode == 30
    assert result.stdout == ""
    for flag in ("--sampling", "--ranking", "--determinism"):
        assert f"VERIFY_NOT_IMPLEMENTED: {flag} has no verifier implementation" in result.stderr


def test_synthetic_only_passes_on_repository_fixture_catalog() -> None:
    result = _run_cli("--synthetic-only")
    assert result.returncode == 0, result.stderr
    assert "synthetic_only=PASS" in result.stdout


def test_synthetic_only_fails_when_catalog_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_verifier_module()
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--synthetic-only"])
    captured = capsys.readouterr()
    assert code == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "synthetic_only=PASS" not in captured.out


@pytest.mark.parametrize(
    "payload",
    [
        "{not-valid-json",
        json.dumps({"fixtures": [{"id": "cfr_4s"}]}),
        json.dumps({"fixtures": "not-a-list"}),
    ],
)
def test_synthetic_only_fails_on_corrupted_or_incomplete_catalog(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    payload: str,
) -> None:
    mod = _load_verifier_module()
    fixtures_dir = tmp_path / "tests/gate0/fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    (fixtures_dir / "catalog.json").write_text(payload, encoding="utf-8")
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--synthetic-only"])
    captured = capsys.readouterr()
    assert code == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "synthetic_only=PASS" not in captured.out


def test_synthetic_only_fails_when_forbidden_policy_json_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_verifier_module()
    fixtures_dir = _write_valid_fixture_catalog(tmp_path)
    nested = fixtures_dir / "nested"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "policy.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--synthetic-only"])
    captured = capsys.readouterr()
    assert code == 30
    assert "policy.json" in captured.err
    assert "synthetic_only=PASS" not in captured.out


def test_secrets_passes_on_repository_and_ignores_task_packet_strings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo_result = _run_cli("--secrets", "--redaction")
    assert repo_result.returncode == 0, repo_result.stderr
    assert "secrets=PASS" in repo_result.stdout
    assert "redaction=PASS" in repo_result.stdout

    mod = _load_verifier_module()
    _init_git_repo(tmp_path, {"notes.txt": "task-packet-20261007-0002 and desk-lamp-12345678901234567890\n"})
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--secrets"])
    captured = capsys.readouterr()
    assert code == 0, captured.err
    assert "secrets=PASS" in captured.out


def test_secrets_catches_real_standalone_sk_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_verifier_module()
    fake_secret = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2"
    _init_git_repo(tmp_path, {"leaked.env": f"API_KEY={fake_secret}\n"})
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--secrets"])
    captured = capsys.readouterr()
    assert code == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "secrets=PASS" not in captured.out


def test_secrets_fails_closed_when_git_ls_files_exits_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    mod = _load_verifier_module()
    monkeypatch.setattr(mod, "_repo_root", lambda: tmp_path)
    code = mod.main(["--secrets"])
    captured = capsys.readouterr()
    assert code == 30
    assert "VERIFY_INVALID:" in captured.err
    assert "git ls-files failed" in captured.err
    assert "secrets=PASS" not in captured.out
