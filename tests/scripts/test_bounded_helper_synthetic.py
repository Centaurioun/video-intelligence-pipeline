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
BOTH_OK = (
    "import os,threading; "
    "t=threading.Thread(target=lambda: os.write(2,b'e'*3000)); "
    "t.start(); os.write(1,b'o'*3000); t.join()"
)
BOTH_OVERFLOW = (
    "import os,threading; "
    "t=threading.Thread(target=lambda: os.write(2,b'e'*5000)); "
    "t.start(); os.write(1,b'o'*3000); t.join()"
)


@pytest.fixture(autouse=True)
def synthetic_boundary(monkeypatch):
    original_popen = subprocess.Popen

    def deny(*args, **kwargs):
        pytest.fail("native or unapproved subprocess operation in synthetic test")

    def guarded_popen(argv, **kwargs):
        assert isinstance(argv, list) and argv[:2] == [sys.executable, "-c"]
        assert len(argv) in (3, 4) and argv[2] in (OUTPUT, SLEEP, INHERITED, BOTH_OK, BOTH_OVERFLOW)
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


def test_invalid_request_never_starts_helper(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("invalid request reached process creation")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(runtime, "resolve_helper", forbidden)
    profile = runtime.HelperRuntime(None, None, runner=forbidden)
    for value in ('{"operation":"verify"}', bytearray(b'{"operation":"verify"}'),
                  memoryview(b'{"operation":"verify"}'), None, 42):
        with pytest.raises(NativeAuthorityError) as error:
            runtime.invoke_helper(profile, "/synthetic/helper", value)
        assert error.value.code is NativeErrorCode.INVALID_INPUT
        with pytest.raises(NativeAuthorityError) as error:
            runtime._run_helper(["/synthetic/helper"], input=value, capture_output=True,
                                timeout=2, check=False, shell=False)
        assert error.value.code is NativeErrorCode.INVALID_INPUT


def test_request_bytes_are_forwarded_unchanged():
    request = b'{"operation":"verify","payload":"\\u00e9"}'
    def runner(argv, **kwargs):
        assert kwargs["input"] is request
        return subprocess.CompletedProcess(argv, 0, b"{}", b"")
    runtime.invoke_helper(runtime.HelperRuntime(None, None, runner=runner), "/synthetic/helper", request)


def test_hr03_process_creation_failure_is_typed(monkeypatch):
    def fail_spawn(*args, **kwargs):
        raise OSError("synthetic spawn failure")
    monkeypatch.setattr(subprocess, "Popen", fail_spawn)
    with pytest.raises(NativeAuthorityError) as error:
        runtime.invoke_helper(runtime.HelperRuntime(None, None), "/synthetic/helper",
                              b'{"operation":"verify"}')
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_hr04_exception_immediately_after_spawn_cleans_up(monkeypatch):
    import io
    from types import SimpleNamespace
    events = []
    class Process:
        stdin, stdout, stderr = io.BytesIO(), io.BytesIO(), io.BytesIO()
        def terminate(self):
            events.append("terminate")
        def wait(self, timeout):
            events.append(("wait", timeout))
    process = Process()
    def fail_clock():
        raise RuntimeError("synthetic clock failure")
    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: process)
    monkeypatch.setattr(runtime, "time", SimpleNamespace(monotonic=fail_clock))
    with pytest.raises(RuntimeError, match="synthetic clock failure"):
        runtime._run_helper(["/synthetic/helper"], input=b"{}", capture_output=True,
                            timeout=2, check=False, shell=False)
    assert events == ["terminate", ("wait", 1)]
    assert all(stream.closed for stream in (process.stdin, process.stdout, process.stderr))


def test_hr05_concurrent_streams_and_stderr_bound():
    options = dict(input=b"", capture_output=True, timeout=2, check=False, shell=False)
    result = runtime._run_helper([sys.executable, "-c", BOTH_OK], **options)
    assert result.returncode == 0
    assert result.stdout == b"o" * 3000
    assert result.stderr == b"e" * 3000
    with pytest.raises(NativeAuthorityError) as error:
        runtime._run_helper([sys.executable, "-c", BOTH_OVERFLOW], **options)
    assert error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_hr06_termination_escalates_and_reaps():
    events = []
    class Process:
        def terminate(self):
            events.append("terminate")
        def wait(self, timeout):
            events.append(("wait", timeout))
            if len(events) == 2:
                raise subprocess.TimeoutExpired("synthetic", timeout)
        def kill(self):
            events.append("kill")
    runtime._stop_process(Process())
    assert events == ["terminate", ("wait", 1), "kill", ("wait", 1)]


def test_hr07_runner_api_is_preserved():
    request = b'{"operation":"verify"}'
    def runner(argv, **kwargs):
        assert argv == ["/synthetic/helper"]
        assert kwargs == {"input": request, "capture_output": True, "timeout": 10,
                          "check": False, "shell": False}
        return subprocess.CompletedProcess(argv, 0, b"{}", b"")
    result = runtime.invoke_helper(runtime.HelperRuntime(None, None, runner=runner),
                                   "/synthetic/helper", request)
    assert result.stdout == b"{}"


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
