"""Unit tests for scripts/verify-gate0.py fail-closed flag handling and static checks."""
from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts/verify-gate0.py"
VALID_CATALOG_TEXT = (REPO_ROOT / "tests/gate0/fixtures/catalog.json").read_text(encoding="utf-8")
FAKE_SK_SECRET = "sk-" + "A1b2C3d4E5f6G7h8I9j0K1l2"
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


@dataclass(frozen=True)
class _VerifierHarness:
    root: Path
    module: ModuleType
    capsys: pytest.CaptureFixture[str]

    def run(self, *flags: str) -> tuple[int, str, str]:
        code = self.module.main(list(flags))
        captured = self.capsys.readouterr()
        return code, captured.out, captured.err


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


def _write_files(root: Path, files: dict[str, str]) -> None:
    for rel_path, content in files.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def _init_git_repo(repo_dir: Path, files: dict[str, str]) -> None:
    subprocess.run(["git", "init", "-q", str(repo_dir)], check=True)
    _write_files(repo_dir, files)
    subprocess.run(["git", "-C", str(repo_dir), "add", "."], check=True)


@pytest.fixture
def verifier_harness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> _VerifierHarness:
    module = _load_verifier_module()
    monkeypatch.setattr(module, "_repo_root", lambda: tmp_path)
    return _VerifierHarness(root=tmp_path, module=module, capsys=capsys)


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


@dataclass(frozen=True)
class _FailClosedCase:
    flag: str
    files: dict[str, str]
    init_git: bool
    expected_err: tuple[str, ...]


STATIC_FAILURE_CASES = [
    pytest.param(
        _FailClosedCase("--synthetic-only", {}, False, ("VERIFY_INVALID:",)),
        id="synthetic-missing-catalog",
    ),
    pytest.param(
        _FailClosedCase(
            "--synthetic-only",
            {"tests/gate0/fixtures/catalog.json": "{not-valid-json"},
            False,
            ("VERIFY_INVALID:",),
        ),
        id="synthetic-invalid-json",
    ),
    pytest.param(
        _FailClosedCase(
            "--synthetic-only",
            {"tests/gate0/fixtures/catalog.json": json.dumps({"fixtures": [{"id": "cfr_4s"}]})},
            False,
            ("VERIFY_INVALID:",),
        ),
        id="synthetic-incomplete-catalog",
    ),
    pytest.param(
        _FailClosedCase(
            "--synthetic-only",
            {"tests/gate0/fixtures/catalog.json": json.dumps({"fixtures": "not-a-list"})},
            False,
            ("VERIFY_INVALID:",),
        ),
        id="synthetic-non-list-fixtures",
    ),
    pytest.param(
        _FailClosedCase(
            "--synthetic-only",
            {
                "tests/gate0/fixtures/catalog.json": VALID_CATALOG_TEXT,
                "tests/gate0/fixtures/nested/policy.json": "{}",
            },
            False,
            ("policy.json",),
        ),
        id="synthetic-forbidden-policy-json",
    ),
    pytest.param(
        _FailClosedCase(
            "--secrets",
            {"leaked.env": f"API_KEY={FAKE_SK_SECRET}\n"},
            True,
            ("VERIFY_INVALID:",),
        ),
        id="secrets-standalone-sk-key",
    ),
    pytest.param(
        _FailClosedCase(
            "--secrets",
            {},
            False,
            ("VERIFY_INVALID:", "git ls-files failed"),
        ),
        id="secrets-git-ls-files-nonzero",
    ),
]


@pytest.mark.parametrize("case", STATIC_FAILURE_CASES)
def test_static_check_fails_closed(
    verifier_harness: _VerifierHarness,
    case: _FailClosedCase,
) -> None:
    if case.init_git:
        _init_git_repo(verifier_harness.root, case.files)
    elif case.files:
        _write_files(verifier_harness.root, case.files)
    code, stdout, stderr = verifier_harness.run(case.flag)
    assert code == 30
    for fragment in case.expected_err:
        assert fragment in stderr
    pass_token = f"{case.flag.lstrip('-').replace('-', '_')}=PASS"
    assert pass_token not in stdout


def test_secrets_passes_on_repository_and_ignores_task_packet_strings(
    verifier_harness: _VerifierHarness,
) -> None:
    repo_result = _run_cli("--secrets", "--redaction")
    assert repo_result.returncode == 0, repo_result.stderr
    assert "secrets=PASS" in repo_result.stdout
    assert "redaction=PASS" in repo_result.stdout

    _init_git_repo(
        verifier_harness.root,
        {"notes.txt": "task-packet-20261007-0002 and desk-lamp-12345678901234567890\n"},
    )
    code, stdout, stderr = verifier_harness.run("--secrets")
    assert code == 0, stderr
    assert "secrets=PASS" in stdout
