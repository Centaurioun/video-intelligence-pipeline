"""Lane R1 regression coverage: DEFECT 1 - config-declared launcher path injection.

``src/gate0/launcher_attestation.main`` observed each declared binary with
``os.popen(f"{path} --version 2>/dev/null")``. ``path`` derives from
``config/gate0/default.json`` (``sandbox.bwrap_path`` /
``sandbox.interpreter_path``) and from the transported attestation, so it is
attacker-influenced data reaching a shell: ``bwrap_path`` of
``"/tmp/x;touch PWNED;echo"`` executed ``touch PWNED``.

These tests prove the injection is gone. They are host-independent: no test
depends on a shell being present, on a binary's real version, or on network
access. Each payload is a real path segment that a POSIX shell would split and
interpret, alongside the ``;``/``&&``/``$(...)``/backtick/quote/newline
metacharacters named in the defect report.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import types
from pathlib import Path

import pytest

import gate0.launcher_attestation as launcher

ROOT = Path(__file__).resolve().parents[3]

# Every payload contains at least one POSIX shell metacharacter. ``$()`` and
# backticks are command substitution, ``;``/``&&``/``|`` are command
# separators, quotes and a newline exercise the argument split, and the touch
# target is a distinct marker file the shell would create only if it parsed the
# payload (never if the path is delivered as one argv element).
PAYLOADS = (
    "x;touch INJECTED_SEMICOLON;echo",
    "x&&touch INJECTED_AND;echo",
    "x$(touch INJECTED_SUBST);echo",
    "x`touch INJECTED_BACKTICK`;echo",
    "x'touch INJECTED_SQUOTE';echo",
    'x"touch INJECTED_DQUOTE";echo',
    "x|touch INJECTED_PIPE;echo",
    "x;touch INJECTED_NEWLINE\necho",
)

def _materialise(payload: str, tmp_path: Path, *, executable: bool) -> Path:
    """Create a real file whose *name* contains the payload's metacharacters."""
    path = tmp_path / payload
    path.write_text(
        "#!/bin/sh\necho probe-version\n" if executable else "not a program\n",
        encoding="utf-8",
    )
    path.chmod(0o755 if executable else 0o644)
    return path


def _markers(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.glob("INJECTED_*"))


def _run_capture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, payload: str) -> tuple[list[list[str]], list[bool]]:
    """Point ``subprocess.run`` at a recorder and observe one declared path.

    Returns the argv of every launch plus a per-call ``shell`` flag, so a test
    can prove both that the path stayed one argv element and that no shell was
    ever requested.
    """
    captured: list[list[str]] = []
    shell_flags: list[bool] = []

    def fake_run(args, *positional, **kwargs):
        captured.append([str(item) for item in args])
        shell_flags.append(bool(kwargs.get("shell", False)))
        return types.SimpleNamespace(returncode=0, stdout=b"probe-version\n", stderr=b"")

    monkeypatch.setattr(launcher.subprocess, "run", fake_run)
    binary = _materialise(payload, tmp_path, executable=True)
    version, digest = launcher.probe_binary_command_identity(binary)
    assert version == "probe-version"
    assert digest == hashlib.sha256(binary.read_bytes()).hexdigest()
    return captured, shell_flags


@pytest.mark.parametrize("payload", PAYLOADS, ids=[p[:18] for p in PAYLOADS])
def test_declared_path_payload_is_never_shell_interpreted(payload: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    captured, shell_flags = _run_capture(monkeypatch, tmp_path, payload)
    assert _markers(tmp_path) == []
    assert shell_flags == [False]
    # The whole injected payload stayed ONE argv element; nothing split it.
    assert captured == [[str(tmp_path / payload), "--version"]]


@pytest.mark.parametrize("payload", PAYLOADS, ids=[p[:18] for p in PAYLOADS])
def test_real_probe_executes_the_exact_declared_path_element(payload: str, tmp_path: Path):
    """The production probe must run the path as ONE argv element, never a string."""
    binary = _materialise(payload, tmp_path, executable=True)
    version, digest = launcher.probe_binary_command_identity(binary)
    assert version == "probe-version"
    assert digest == hashlib.sha256(binary.read_bytes()).hexdigest()
    assert _markers(tmp_path) == []


@pytest.mark.parametrize("payload", PAYLOADS, ids=[p[:18] for p in PAYLOADS])
def test_non_executable_payload_reports_not_observed_without_executing_anything(payload: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    binary = _materialise(payload + "-n", tmp_path, executable=False)
    monkeypatch.setattr(launcher.subprocess, "run", lambda *a, **k: pytest.fail("a non-executable path was executed"))
    assert launcher.probe_binary_command_identity(binary) == ("NOT_OBSERVED", hashlib.sha256(binary.read_bytes()).hexdigest())
    assert _markers(tmp_path) == []


def test_missing_declared_path_raises_oserror(tmp_path: Path):
    with pytest.raises(OSError):
        launcher.probe_binary_command_identity(tmp_path / "absent;touch INJECTED_MISSING;echo")


def test_failed_probe_is_deterministically_not_observed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        launcher.subprocess, "run",
        lambda *a, **k: types.SimpleNamespace(returncode=1, stdout=b"", stderr=b"boom"),
    )
    binary = _materialise("failing-binary", tmp_path, executable=True)
    version, digest = launcher.probe_binary_command_identity(binary)
    assert version == "NOT_OBSERVED"
    assert digest == hashlib.sha256(binary.read_bytes()).hexdigest()


def test_launcher_module_contains_no_shell_execution_primitive():
    """Static guard: the module must not regain a shell-string execution path."""
    source = (ROOT / "src/gate0/launcher_attestation.py").read_text(encoding="utf-8")
    for forbidden in ("os.popen", "shell=True", "os.system", "subprocess.getoutput", "subprocess.call("):
        assert forbidden not in source, forbidden
    assert "subprocess.run(" in source


def test_the_removed_shell_expression_would_have_executed_the_injection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """RED witness for DEFECT 1: the removed expression really injected.

    This runs the verbatim removed expression. It must stay unused by production
    code (asserted by the static guard above) and it must keep executing the
    payload, which is why replacing it with a list-form probe is load-bearing.
    """
    monkeypatch.chdir(tmp_path)
    binary = _materialise("x;touch INJECTED_REMOVED_SHELL_EXPRESSION;echo", tmp_path, executable=True)
    marker = tmp_path / "INJECTED_REMOVED_SHELL_EXPRESSION"
    os.popen(f"{binary} --version 2>/dev/null").read()  # the defect, verbatim
    assert marker.exists(), "the removed expression no longer injects"


def test_probe_version_marker_strips_python_prefix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        launcher.subprocess, "run",
        lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=b"Python 3.11.9\nextra\n", stderr=b""),
    )
    binary = _materialise("python-ish", tmp_path, executable=True)
    assert launcher.probe_binary_command_identity(binary)[0] == "3.11.9"


def test_mixed_synthetic_and_real_outcomes_are_refused():
    """A synthetic side never excuses a real-observed side (per-binary scope)."""
    outcomes = [(None, launcher.BIND_SYNTHETIC), (None, launcher.BIND_OBSERVED)]
    assert launcher.combine_binding_outcomes(outcomes) == launcher.BINARY_IDENTITY_MIXED_REFUSAL
    assert launcher.combine_binding_outcomes(
        [(None, launcher.BIND_SYNTHETIC), (None, launcher.BIND_SYNTHETIC)]) is None
    assert launcher.combine_binding_outcomes(
        [(None, launcher.BIND_OBSERVED), (None, launcher.BIND_OBSERVED)]) is None
    assert launcher.combine_binding_outcomes(
        [(None, launcher.BIND_SYNTHETIC), (None, launcher.BIND_SHAPE_BOUND)]) is None


def test_an_explicit_refusal_keeps_its_specific_reason():
    outcomes = [(launcher.BINARY_IDENTITY_REFUSAL, launcher.BIND_OBSERVED),
                (launcher.BINARY_IDENTITY_NOT_OBSERVED_REFUSAL, launcher.BIND_NOT_OBSERVED)]
    assert launcher.combine_binding_outcomes(outcomes) == launcher.BINARY_IDENTITY_REFUSAL
