"""Isolated synthetic subprocess tests. Run only the reviewed node IDs."""
import os
import subprocess
import sys

import pytest

from vip_fvs.source_authority import macos_runtime as runtime
from vip_fvs.source_authority.macos_protocol import NativeAuthorityError, NativeErrorCode


OUTPUT = "import os; os.write(1, b'x' * 200000)"
SLEEP = "import os,sys,time; open(sys.argv[1],'w').write(str(os.getpid())); time.sleep(10)"
INHERITED = (
    "import subprocess,sys; "
    "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(3)']); "
    "open(sys.argv[1],'w').write(str(p.pid)); print('{}')"
)


@pytest.fixture(autouse=True)
def synthetic_boundary(monkeypatch):
    original_popen = subprocess.Popen

    def deny(*args, **kwargs):
        pytest.fail("native or unapproved subprocess operation in synthetic test")

    def guarded_popen(argv, **kwargs):
        assert isinstance(argv, list) and argv[:2] == [sys.executable, "-c"]
        assert len(argv) in (3, 4) and argv[2] in (OUTPUT, SLEEP, INHERITED)
        assert kwargs.get("shell") is False
        return original_popen(argv, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", guarded_popen)
    for name in ("run", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, deny)
    for name in ("resolve_helper", "check_code_identity", "root_protected_deployment_path"):
        monkeypatch.setattr(runtime, name, deny)


def test_timeouts_and_runner_compatibility():
    calls = []
    def runner(argv, **kwargs):
        calls.append(kwargs)
        return subprocess.CompletedProcess(argv, 0, b"{}", b"")
    profile = runtime.HelperRuntime(None, None, runner=runner)
    for operation in ("verify", "sign", "enroll", "public-key"):
        runtime.invoke_helper(profile, "/synthetic/helper", ('{"operation":"' + operation + '"}').encode())
    assert [call["timeout"] for call in calls] == [10, 120, 120, 120]
    assert all("env" not in call and call["shell"] is False for call in calls)


def test_invalid_timeouts():
    for value in (True, None, "10", 0, -1, float("nan"), float("inf")):
        for field in ("non_interactive_timeout", "interactive_timeout"):
            with pytest.raises(ValueError):
                runtime.HelperRuntime(None, None, **{field: value})


def test_output_bound():
    with pytest.raises(NativeAuthorityError) as error:
        runtime._run_helper([sys.executable, "-c", OUTPUT], input=b"", capture_output=True,
                            timeout=2, check=False, shell=False, env={"PATH": "/usr/bin:/bin"})
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_timeout_reaps(tmp_path):
    pid_file = tmp_path / "helper.pid"
    with pytest.raises(subprocess.TimeoutExpired):
        runtime._run_helper([sys.executable, "-c", SLEEP, str(pid_file)], input=b"",
                            capture_output=True, timeout=0.5, check=False, shell=False,
                            env={"PATH": "/usr/bin:/bin"})
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_file.read_text()), 0)


def test_inherited_pipe(tmp_path):
    import time
    pid_file = tmp_path / "child.pid"
    start = time.monotonic()
    try:
        result = runtime._run_helper([sys.executable, "-c", INHERITED, str(pid_file)], input=b"",
                                     capture_output=True, timeout=3, check=False, shell=False,
                                     env={"PATH": "/usr/bin:/bin"})
        assert result.stdout.strip() == b"{}"
        assert time.monotonic() - start < 1.5
    finally:
        if pid_file.exists():
            try:
                os.kill(int(pid_file.read_text()), 15)
            except ProcessLookupError:
                pass
