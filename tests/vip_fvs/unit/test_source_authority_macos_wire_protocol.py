"""Focused unit and macOS integration tests for source-authority helper wire framing and version refusals."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from vip_fvs.source_authority import macos_runtime as macos_runtime_module
from vip_fvs.source_authority.macos import (
    HelperIdentity,
    MacOSSignatureVerifier,
    NativeAuthorityError,
    NativeErrorCode,
)
from vip_fvs.source_authority.macos_protocol import MAX_RESPONSE_BYTES, decode_response
from vip_fvs.source_authority.macos_runtime import HelperRuntime


MESSAGE = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00wire protocol fixture"
PUBLIC_KEY = b"\x04" + bytes(range(1, 65))
SIGNATURE = b"\x30\x06\x02\x01\x01\x02\x01\x01"
IDENTITY = HelperIdentity(
    bundle_identifier="com.example.vip.source-authority",
    team_identifier="A1B2C3D4E5",
)


class _StaticRunner:
    def __init__(self, response: bytes, returncode: int = 0) -> None:
        self.response = response
        self.returncode = returncode

    def __call__(self, argv, **_kwargs):
        return subprocess.CompletedProcess(argv, self.returncode, self.response, b"")


def _make_runtime(tmp_path: Path, response: bytes, returncode: int = 0) -> HelperRuntime:
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic executable identity fixture")
    helper.chmod(0o755)
    return HelperRuntime(
        executable=helper,
        identity=IDENTITY,
        runner=_StaticRunner(response, returncode=returncode),
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )


def _padded_verify_frame(total_bytes: int) -> bytes:
    base = b'{"version":1,"ok":true,"valid":true}'
    padding = b" " * (total_bytes - len(base) - 1)
    frame = base[:-1] + padding + b"}\n"
    assert len(frame) == total_bytes
    return frame


@pytest.fixture(scope="module")
def native_helper(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if sys.platform != "darwin":
        pytest.skip("native Security.framework integration requires macOS")
    if shutil.which("xcrun") is None:
        pytest.skip("native Security.framework integration requires Xcode")
    root = Path(__file__).resolve().parents[3]
    package = root / "native/source-authority"
    scratch_path = tmp_path_factory.mktemp("source-authority-wire-swift")
    build = subprocess.run(
        ["xcrun", "swift", "build", "--package-path", str(package), "--scratch-path", str(scratch_path)],
        capture_output=True,
        timeout=120,
        check=False,
        shell=False,
    )
    assert build.returncode == 0, build.stderr.decode("utf-8", errors="replace")[-2000:]
    return scratch_path / "debug/source-authority"


def test_auth2_response_frame_bound_accepts_4096_and_rejects_4097(tmp_path: Path):
    assert macos_runtime_module._MAX_STREAM_BYTES == MAX_RESPONSE_BYTES == 4_096

    exact_frame = _padded_verify_frame(MAX_RESPONSE_BYTES)
    assert MacOSSignatureVerifier(_make_runtime(tmp_path, exact_frame)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is True

    oversized_frame = _padded_verify_frame(MAX_RESPONSE_BYTES + 1)
    with pytest.raises(NativeAuthorityError) as protocol_error:
        MacOSSignatureVerifier(_make_runtime(tmp_path, oversized_frame)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert protocol_error.value.code is NativeErrorCode.MALFORMED_RESPONSE

    emit_script = "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"
    exact_run = macos_runtime_module._run_helper(
        [sys.executable, "-c", emit_script],
        input=exact_frame,
        capture_output=True,
        timeout=5,
        check=False,
        shell=False,
    )
    assert len(exact_run.stdout) == MAX_RESPONSE_BYTES
    assert decode_response(exact_run, {"version", "ok", "valid"})["valid"] is True

    with pytest.raises(NativeAuthorityError) as runtime_error:
        macos_runtime_module._run_helper(
            [sys.executable, "-c", emit_script],
            input=oversized_frame,
            capture_output=True,
            timeout=5,
            check=False,
            shell=False,
        )
    assert runtime_error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_auth2_unsupported_version_refusal_is_preserved_and_unknown_falls_back(tmp_path: Path):
    version_runtime = _make_runtime(tmp_path, b'{"version":1,"ok":false,"code":"UNSUPPORTED_VERSION"}\n', returncode=2)
    with pytest.raises(NativeAuthorityError) as version_error:
        MacOSSignatureVerifier(version_runtime).capabilities()
    assert version_error.value.code is NativeErrorCode.UNSUPPORTED_VERSION

    unknown_runtime = _make_runtime(tmp_path, b'{"version":1,"ok":false,"code":"UNKNOWN_FUTURE_CODE"}\n', returncode=2)
    with pytest.raises(NativeAuthorityError) as unknown_error:
        MacOSSignatureVerifier(unknown_runtime).capabilities()
    assert unknown_error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_auth2_native_helper_unsupported_version_refusal_is_typed(native_helper: Path):
    refusal = subprocess.run(
        [str(native_helper)],
        input=b'{"operation":"capabilities","version":2}',
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert refusal.returncode == 2
    assert refusal.stdout.endswith(b"\n")
    assert len(refusal.stdout) <= MAX_RESPONSE_BYTES
    with pytest.raises(NativeAuthorityError) as error:
        decode_response(refusal, {"version", "ok"})
    assert error.value.code is NativeErrorCode.UNSUPPORTED_VERSION
