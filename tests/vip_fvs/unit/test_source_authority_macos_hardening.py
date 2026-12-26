"""Focused synthetic regression and adversarial tests for macOS adapter hardening."""
from __future__ import annotations

import base64
import ctypes
import json
import subprocess
import sys
from pathlib import Path

import pytest

from vip_fvs.source_authority import macos_identity as identity_mod
from vip_fvs.source_authority import macos_runtime as runtime_mod
from vip_fvs.source_authority.macos import (
    HelperIdentity,
    MacOSSignatureVerifier,
    NativeAuthorityError,
    NativeErrorCode,
)
from vip_fvs.source_authority.macos_runtime import HelperRuntime

IDENTITY = HelperIdentity(
    bundle_identifier="com.example.vip.source-authority",
    team_identifier="A1B2C3D4E5",
)
KEY_REF = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
VECTOR_SIGNATURE = base64.b64decode(
    "MEUCIQCaWfoQPjBhHPsaiGi6gxJ5Csp+/s/Foeb4vmv8xGZrFQIgJ2GNpcvA+cE9YSrFgjgekJ5gtxsVXNMoVYYKdLhCqA0="
)
VALID_SUMMARY = {
    "grant_id": "grant-1",
    "purpose": "DISCOVER",
    "scope_summary": "1 synthetic clip",
}


class _RecordingRunner:
    def __init__(self, response: bytes) -> None:
        self.response = response
        self.calls: list[dict[str, object]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append({"argv": argv, **kwargs})
        return subprocess.CompletedProcess(argv, 0, self.response, b"")


class _AdversarialCF:
    def __init__(
        self,
        *,
        flags_value: int = 0x12000,
        flags_type_id: int = 77,
        number_type_id: int = 77,
        number_ok: bool = True,
    ) -> None:
        self.flags_value = flags_value
        self.flags_type_id = flags_type_id
        self.number_type_id = number_type_id
        self.number_ok = number_ok
        self.released: list[object] = []

    def CFURLCreateFromFileSystemRepresentation(self, _alloc, _raw, _length, _is_dir):
        return 101

    def CFStringCreateWithCString(self, _alloc, _raw, _encoding):
        return 201

    def CFDictionaryGetValue(self, _info, _key):
        return 301

    def CFGetTypeID(self, _ref):
        return self.flags_type_id

    def CFNumberGetTypeID(self):
        return self.number_type_id

    def CFNumberGetValue(self, _num_ref, _num_type, out_ptr):
        if self.number_ok:
            ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_int64))[0] = self.flags_value
        return self.number_ok

    def CFRelease(self, ref):
        self.released.append(ref)


class _AdversarialSecurity:
    def __init__(
        self,
        *,
        req_handle: int = 401,
        code_handle: int = 501,
        validity_status: int = 0,
        info_handle: int = 601,
    ) -> None:
        self.req_handle = req_handle
        self.code_handle = code_handle
        self.validity_status = validity_status
        self.info_handle = info_handle

    def SecRequirementCreateWithString(self, _req, _flags, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = self.req_handle
        return 0

    def SecStaticCodeCreateWithPath(self, _url, _flags, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = self.code_handle
        return 0

    def SecStaticCodeCheckValidity(self, _code, _flags, _req):
        return self.validity_status

    def SecCodeCopySigningInformation(self, _code, _flags, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = self.info_handle
        return 0


def _make_runtime(tmp_path: Path, runner) -> HelperRuntime:
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic")
    helper.chmod(0o755)
    return HelperRuntime(
        executable=helper,
        identity=IDENTITY,
        runner=runner,
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )


@pytest.mark.parametrize(
    ("bundle_id", "team_id"),
    [
        ('bad"quote', "A1B2C3D4E5"),
        ("bad space", "A1B2C3D4E5"),
        ("", "A1B2C3D4E5"),
        ("com.example.vip", "short"),
        ("com.example.vip", "a1b2c3d4e5"),
        ("com.example.vip", "A1B2C3D4E!"),
    ],
)
def test_helper_identity_rejects_invalid_bundle_or_team(bundle_id: str, team_id: str):
    with pytest.raises(ValueError):
        HelperIdentity(bundle_identifier=bundle_id, team_identifier=team_id)


def test_missing_or_broken_frameworks_fail_closed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(identity_mod.sys, "platform", "darwin")
    monkeypatch.setattr(identity_mod, "find_library", lambda _name: None)
    assert identity_mod.check_code_identity(Path("/usr/local/bin/helper"), IDENTITY) is False

    monkeypatch.setattr(identity_mod, "find_library", lambda name: f"/missing/{name}")
    monkeypatch.setattr(identity_mod.ctypes, "CDLL", lambda _path: (_ for _ in ()).throw(OSError("missing")))
    assert identity_mod.check_code_identity(Path("/usr/local/bin/helper"), IDENTITY) is False

    class _IncompleteLibrary:
        pass

    monkeypatch.setattr(identity_mod.ctypes, "CDLL", lambda _path: _IncompleteLibrary())
    assert identity_mod.check_code_identity(Path("/usr/local/bin/helper"), IDENTITY) is False


@pytest.mark.parametrize(
    ("security", "cf"),
    [
        (_AdversarialSecurity(req_handle=0), _AdversarialCF()),
        (_AdversarialSecurity(code_handle=0), _AdversarialCF()),
        (_AdversarialSecurity(validity_status=-67050), _AdversarialCF()),
        (_AdversarialSecurity(info_handle=0), _AdversarialCF()),
        (_AdversarialSecurity(), _AdversarialCF(flags_type_id=99, number_type_id=77)),
        (_AdversarialSecurity(), _AdversarialCF(number_ok=False)),
        (_AdversarialSecurity(), _AdversarialCF(flags_value=-1)),
    ],
)
def test_mocked_framework_invalid_or_unavailable_evidence_fails_closed(security, cf):
    # Mocked framework tests establish Python control flow only, not macOS SDK behavior.
    assert identity_mod._check_static_code(security, cf, Path("/usr/local/bin/helper"), IDENTITY) is False


def test_explicit_env_injection_is_scrubbed_by_run_helper():
    injected_env = {
        "PATH": "/tmp/evil-bin:/usr/bin",
        "DYLD_INSERT_LIBRARIES": "/tmp/evil.dylib",
        "LD_PRELOAD": "/tmp/evil.so",
        "LD_LIBRARY_PATH": "/tmp/evil-lib",
        "PYTHONPATH": "/tmp/evil-py",
        "PYTHONSTARTUP": "/tmp/evil-startup.py",
        "PYTHONHOME": "/tmp/evil-home",
        "USER": "spoofed-root",
        "LC_ALL": "C",
        "HOME": "/Users/tester",
        "TMPDIR": "/tmp/tester-tmp",
        "TERM": "xterm-256color",
        "LANG": "en_US.UTF-8",
        "LC_CTYPE": "C.UTF-8",
    }
    script = "import json, os; print(json.dumps(dict(os.environ)))"
    result = runtime_mod._run_helper(
        [sys.executable, "-c", script],
        input=b"",
        capture_output=True,
        timeout=5,
        check=False,
        shell=False,
        env=injected_env,
    )
    assert result.returncode == 0
    child_env = json.loads(result.stdout)
    assert child_env["PATH"] == "/usr/bin:/bin"
    assert child_env["HOME"] == "/Users/tester"
    assert child_env["TMPDIR"] == "/tmp/tester-tmp"
    assert child_env["TERM"] == "xterm-256color"
    assert child_env["LANG"] == "en_US.UTF-8"
    assert child_env["LC_CTYPE"] == "C.UTF-8"
    for forbidden in (
        "DYLD_INSERT_LIBRARIES",
        "LD_PRELOAD",
        "LD_LIBRARY_PATH",
        "PYTHONPATH",
        "PYTHONSTARTUP",
        "PYTHONHOME",
        "USER",
        "LC_ALL",
    ):
        assert forbidden not in child_env


def test_sign_allows_ordinary_unicode_and_preserves_canonical_bytes(tmp_path: Path):
    response = json.dumps(
        {
            "version": 1,
            "ok": True,
            "signature_encoding": "X962_DER",
            "signature": base64.b64encode(VECTOR_SIGNATURE).decode("ascii"),
        },
        separators=(",", ":"),
    ).encode()
    runner = _RecordingRunner(response)
    verifier = MacOSSignatureVerifier(_make_runtime(tmp_path, runner))
    payload = '{"grant_id":"grant-1","purpose":"DISCOVER","scope":{"note":"café 🎬 日本語 — clip"}}'
    message = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00" + payload.encode("utf-8")
    summary = {**VALID_SUMMARY, "scope_summary": "café 🎬 日本語 — clip"}

    assert verifier.sign(message, summary, KEY_REF) == VECTOR_SIGNATURE
    sent = json.loads(runner.calls[0]["input"])
    assert base64.b64decode(sent["message"], validate=True) == message
    assert sent["scope_summary"] == summary["scope_summary"]


@pytest.mark.parametrize(
    "unsafe_seq",
    [
        "\x00",
        "\x08",
        "\r",
        "\n",
        "\x1b[31m",
        "\x7f",
        "\u0085",
        "\u009b31m",
        "\u2028",
        "\u2029",
        "\u202e",
        "\u2066",
    ],
)
def test_sign_rejects_controls_escape_sequences_and_misleading_boundaries(tmp_path: Path, unsafe_seq: str):
    runner = _RecordingRunner(b'{"version":1,"ok":true,"signature_encoding":"X962_DER","signature":"AA=="}')
    verifier = MacOSSignatureVerifier(_make_runtime(tmp_path, runner))
    base_message = b'VIP-SOURCE-AUTHORITY-GRANT/v1\x00{"grant_id":"grant-1","purpose":"DISCOVER","scope":{}}'

    with pytest.raises(NativeAuthorityError) as msg_err:
        verifier.sign(base_message + unsafe_seq.encode("utf-8"), VALID_SUMMARY, KEY_REF)
    assert msg_err.value.code is NativeErrorCode.INVALID_INPUT
    assert runner.calls == []

    with pytest.raises(NativeAuthorityError) as sum_err:
        verifier.sign(base_message, {**VALID_SUMMARY, "scope_summary": f"clip {unsafe_seq} ok"}, KEY_REF)
    assert sum_err.value.code is NativeErrorCode.INVALID_INPUT
    assert runner.calls == []
