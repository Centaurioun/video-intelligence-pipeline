import inspect
import os
import subprocess
import sys
from pathlib import Path

import pytest

from gate1.control import REAL_PREREQUISITE_STATUS, Mode, require_synthetic_mode
from gate1.errors import Gate1Error

REPO_ROOT = Path(__file__).parents[3]

_FORBIDDEN_EVENTS = (
    "open", "import", "os.mkdir", "os.rename", "os.remove", "os.listdir", "os.scandir",
    "socket.__new__", "socket.socket", "socket.connect", "socket.getaddrinfo", "os.system", "subprocess.Popen",
)

# Import first, then install the audit hook, then call the guard: any forbidden effect
# triggered by the guard itself (path, filesystem, network, lazily imported SDK) is recorded.
_AUDIT_PROGRAM = """
import pathlib as _pl
import socket as _sock
import sys
from gate1.control import require_synthetic_mode
from gate1.errors import Gate1Error

forbidden = set({forbidden!r})
events = []
def hook(event, args):
    if event in forbidden:
        events.append(event)
sys.addaudithook(hook)

# Path.exists/stat/resolve and socket.socket raise no audit event, so count them directly.
sentinels = {{"n": 0}}
def _wrap(original):
    def counted(*args, **kwargs):
        sentinels["n"] += 1
        return original(*args, **kwargs)
    return counted
for _name in ("exists", "stat", "resolve", "read_bytes", "mkdir", "write_bytes"):
    if hasattr(_pl.Path, _name):
        setattr(_pl.Path, _name, _wrap(getattr(_pl.Path, _name)))
_sock.socket = _wrap(_sock.socket)

raised = False
try:
    require_synthetic_mode({mode!r})
except Gate1Error as exc:
    raised = "MODE_OUT_OF_SCOPE" in str(exc)
snapshot = list(events)
print("RESULT", raised, sorted(set(snapshot)), sentinels["n"])
"""


def guard_audit(mode):
    program = _AUDIT_PROGRAM.format(forbidden=_FORBIDDEN_EVENTS, mode=mode)
    result = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True, text=True, cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": "src"},
    )
    assert result.returncode == 0, result.stderr
    line = [row for row in result.stdout.splitlines() if row.startswith("RESULT")][0]
    _, raised, events, sentinels = line.split(" ", 3)
    return raised == "True", events.strip(), int(sentinels)


@pytest.mark.parametrize("mode", ["REAL", "FUTURE", "", "synthetic", "SYNTHETIC ", "MAYBE"])
def test_non_synthetic_mode_has_no_side_effect(mode):
    raised, events, sentinels = guard_audit(mode)
    assert raised is True, mode
    assert events == "[]", f"{mode}: forbidden effects {events}"
    assert sentinels == 0, f"{mode}: {sentinels} path/socket sentinel call(s)"


@pytest.mark.parametrize("mode", ["REAL", "FUTURE", "MAYBE", "", "synthetic", None, 1, b"SYNTHETIC"])
def test_non_synthetic_mode_is_rejected(mode):
    with pytest.raises(Gate1Error, match="MODE_OUT_OF_SCOPE"):
        require_synthetic_mode(mode)


def test_real_mode_rejected_before_input_open_and_output_creation(tmp_path):
    raised, events, sentinels = guard_audit("REAL")
    assert raised is True
    assert events == "[]" and sentinels == 0
    # The guard takes no destination, so it cannot create one; confirm nothing appeared.
    assert not (tmp_path / "out").exists()


def test_unknown_mode_rejected_before_input_open_and_output_creation():
    raised, events, sentinels = guard_audit("UNKNOWN_MODE")
    assert raised is True and events == "[]" and sentinels == 0


def test_synthetic_mode_is_accepted_without_side_effect():
    raised, events, sentinels = guard_audit("SYNTHETIC")
    assert raised is False
    assert events == "[]" and sentinels == 0
    assert require_synthetic_mode("SYNTHETIC") is None


def test_mode_guard_has_no_sha_or_eligibility_input():
    parameters = list(inspect.signature(require_synthetic_mode).parameters)
    assert parameters == ["raw_mode"]
    for term in ("sha", "eligibility", "receipt", "commit", "git", "object"):
        assert not any(term in name.lower() for name in parameters)


def test_control_module_source_has_no_provider_or_network_imports():
    import gate1.control as control

    source = Path(control.__file__).read_text()
    for forbidden in ("socket", "requests", "urllib", "httpx", "openai", "anthropic", "boto3", "subprocess"):
        assert forbidden not in source


def test_provider_sdk_namespaces_are_unreachable_from_control():
    program = (
        "import sys;"
        "import gate1.control as control;"
        "control.require_synthetic_mode('SYNTHETIC');"
        "roots={'openai','anthropic','httpx','requests','boto3','google'};"
        "leaked=[m for m in sys.modules if m.split('.')[0] in roots];"
        "assert not leaked, leaked;"
        "print('NO_PROVIDER_SDK')"
    )
    result = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True, text=True, cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": "src"},
    )
    assert result.returncode == 0, result.stderr
    assert "NO_PROVIDER_SDK" in result.stdout


def test_synthetic_mode_parks_real_prerequisite_not_observed():
    assert REAL_PREREQUISITE_STATUS == "NOT_OBSERVED"


def test_mode_literal_declares_only_synthetic():
    import typing

    assert typing.get_args(Mode) == ("SYNTHETIC",)
