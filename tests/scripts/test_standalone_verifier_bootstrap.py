"""Clean-environment regression tests for standalone verifier src bootstrap.

Verifies that standalone CLI verifiers under ``scripts/`` execute without
``PYTHONPATH`` set in the environment, resolve ``ROOT / "src"`` regardless of
the caller's current working directory, and do not duplicate ``sys.path``
entries on repeated in-process imports.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
SRC_DIR = REPO_ROOT / "src"

STANDALONE_VERIFIERS = (
    pytest.param(
        SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
        ("usage: verify_gate0_d2_inputs.py", "--package", "D-2"),
        id="verify_gate0_d2_inputs",
    ),
    pytest.param(
        SCRIPTS_DIR / "verify-remaining-work-atlas.py",
        (
            "usage: verify-remaining-work-atlas.py",
            "Verify Remaining Work Atlas",
            "--atlas",
        ),
        id="verify-remaining-work-atlas",
    ),
)


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return env


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_repo_root(
    script_path: Path,
    expected_snippets: tuple[str, ...],
) -> None:
    proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=REPO_ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0, (
        f"Expected exit 0 for {script_path.name} --help without PYTHONPATH; "
        f"got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr
    for snippet in expected_snippets:
        assert snippet in proc.stdout


@pytest.mark.parametrize(("script_path", "expected_snippets"), STANDALONE_VERIFIERS)
def test_standalone_verifier_help_without_pythonpath_from_outside_repo(
    script_path: Path,
    expected_snippets: tuple[str, ...],
    tmp_path: Path,
) -> None:
    proc = subprocess.run(
        [sys.executable, str(script_path), "--help"],
        cwd=tmp_path,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    assert proc.returncode == 0, (
        f"Expected exit 0 for {script_path.name} --help from {tmp_path}; "
        f"got {proc.returncode}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    )
    assert "ModuleNotFoundError" not in proc.stderr
    for snippet in expected_snippets:
        assert snippet in proc.stdout


@pytest.mark.parametrize(
    ("script_path", "expected_entries"),
    (
        pytest.param(
            SCRIPTS_DIR / "verify_gate0_d2_inputs.py",
            (str(SRC_DIR),),
            id="verify_gate0_d2_inputs",
        ),
        pytest.param(
            SCRIPTS_DIR / "verify-remaining-work-atlas.py",
            (str(SRC_DIR), str(SCRIPTS_DIR)),
            id="verify-remaining-work-atlas",
        ),
    ),
)
def test_standalone_verifier_repeated_import_does_not_duplicate_sys_path(
    script_path: Path,
    expected_entries: tuple[str, ...],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    baseline_path = [p for p in sys.path if p not in expected_entries]
    monkeypatch.setattr(sys, "path", list(baseline_path))

    for attempt in range(2):
        module_name = f"_test_bootstrap_{script_path.stem.replace('-', '_')}_{attempt}"
        spec = importlib.util.spec_from_file_location(module_name, script_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

    for entry in expected_entries:
        assert sys.path.count(entry) == 1, (
            f"Expected {entry!r} exactly once in sys.path after repeated imports, "
            f"found {sys.path.count(entry)}"
        )
