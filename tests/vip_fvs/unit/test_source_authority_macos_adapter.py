from __future__ import annotations

import base64
import ctypes
from dataclasses import replace
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from vip_fvs.source_authority.macos import (
    HelperIdentity,
    MacOSSignatureVerifier,
    NativeAuthorityError,
    NativeErrorCode,
)
from vip_fvs.source_authority import macos_identity as macos_identity_module
from vip_fvs.source_authority import macos_runtime as macos_runtime_module
from vip_fvs.source_authority import macos_deployment as macos_deployment_module
from vip_fvs.source_authority.macos_protocol import MAX_RESPONSE_BYTES, decode_response
from vip_fvs.source_authority.macos_runtime import HelperRuntime
from vip_fvs.source_authority.contracts import (
    DiscoverMember,
    DiscoverScope,
    ExpectedGrantScope,
    GrantEnvelope,
    GrantPayload,
    TrustAnchor,
    fingerprint_public_key,
)
from vip_fvs.source_authority.signature_check import TrustStore
from vip_fvs.source_authority.verify import verify_grant


MESSAGE = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00exact package 1 bytes"
PUBLIC_KEY = b"\x04" + bytes(range(1, 65))
SIGNATURE = b"\x30\x06\x02\x01\x01\x02\x01\x01"
IDENTITY = HelperIdentity(
    bundle_identifier="com.example.vip.source-authority",
    team_identifier="A1B2C3D4E5",
)
VECTOR_FINGERPRINT = "64aa35ec7861e7c2f9cc6f491a03e26b70e7a89915fb54ff3ef89736286f5c97"
VECTOR_PUBLIC_KEY = base64.b64decode("BJVFOHEpJfIUmym9Xjyig+qHpaMhKhRz7SmX8yzSsyIHpKAn24bUioUD3hNbuwQWmTdT9L57BsZ9HoCQMaobf+4=")
VECTOR_SIGNATURE = base64.b64decode("MEUCIQCaWfoQPjBhHPsaiGi6gxJ5Csp+/s/Foeb4vmv8xGZrFQIgJ2GNpcvA+cE9YSrFgjgekJ5gtxsVXNMoVYYKdLhCqA0=")
VECTOR_PAYLOAD = b'{"artifact_types":["source_manifest","discovery_authorization"],"boundary":"LOCAL_ONLY","expires_at":"2026-11-16T13:00:00Z","grant_id":"grant-vector-1","issued_at":"2026-11-16T12:00:00Z","issuer_fingerprint":"64aa35ec7861e7c2f9cc6f491a03e26b70e7a89915fb54ff3ef89736286f5c97","issuer_ref":"test-only-p256-fixture","operations":["DISCOVER","HASH","PROBE"],"purpose":"DISCOVER","retention_scope":"SOURCE_REFERENCE","schema_version":"vip_fvs.source_authority.grant.v1","scope":{"members":[{"custody_ref":"custody-1","occurrence_id":"occ-1","relative_locator":"folder/clip.mp4","root":"/synthetic/root"}],"proposal_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},"signature_domain":"vip-source-authority/grant/v1"}'
VECTOR_MESSAGE = b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00" + VECTOR_PAYLOAD


class Runner:
    def __init__(self, response: bytes = b'{"version":1,"ok":true,"valid":true}') -> None:
        self.response = response
        self.calls: list[tuple[list[str], bytes, bool]] = []
        self.returncode = 0

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs["input"], kwargs["shell"]))
        return subprocess.CompletedProcess(argv, self.returncode, self.response, b"")


@pytest.fixture
def helper_runtime(tmp_path: Path) -> HelperRuntime:
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic executable identity fixture")
    helper.chmod(0o755)
    return HelperRuntime(
        executable=helper,
        identity=IDENTITY,
        runner=Runner(),
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )


def test_auth2_missing_helper_refuses(helper_runtime: HelperRuntime):
    runtime = replace(helper_runtime, executable=Path(helper_runtime.executable).with_name("missing"))
    instance = MacOSSignatureVerifier(runtime)
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_UNAVAILABLE
    assert runtime.runner.calls == []


def test_auth2_helper_receives_package1_message_bytes_unchanged(helper_runtime: HelperRuntime):
    assert MacOSSignatureVerifier(helper_runtime).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is True
    runner = helper_runtime.runner
    argv, request_bytes, shell = runner.calls[0]
    request = json.loads(request_bytes)
    assert argv == [str(helper_runtime.executable)]
    assert shell is False
    assert request["message"] == base64.b64encode(MESSAGE).decode("ascii")
    assert base64.b64decode(request["message"], validate=True) == MESSAGE
    assert request["algorithm"] == "ECDSA_P256_SHA256"
    assert request["public_key_encoding"] == "X963"
    assert request["signature_encoding"] == "X962_DER"


@pytest.mark.parametrize(
    "response",
    [
        b'{"version":2,"ok":true,"valid":true}',
        b'{"version":1,"ok":true,"valid":true,"unexpected":1}',
        b"not-json",
        b'{"version":1,"ok":true,"valid":"true"}',
    ],
)
def test_auth2_malformed_helper_responses_refuse(helper_runtime: HelperRuntime, response: bytes):
    with pytest.raises(NativeAuthorityError):
        MacOSSignatureVerifier(replace(helper_runtime, runner=Runner(response))).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)


def test_auth2_invalid_signature_is_false_not_success(helper_runtime: HelperRuntime):
    runtime = replace(helper_runtime, runner=Runner(b'{"version":1,"ok":true,"valid":false}'))
    assert MacOSSignatureVerifier(runtime).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is False


def test_auth2_invalid_helper_identity_refuses_before_execution(helper_runtime: HelperRuntime):
    runtime = replace(helper_runtime, identity_checker=lambda _path, _identity: False)
    instance = MacOSSignatureVerifier(runtime)
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID
    assert runtime.runner.calls == []


def test_auth2_writable_helper_deployment_path_refuses_before_identity_check(helper_runtime: HelperRuntime):
    identity_checks = []
    runtime = replace(
        helper_runtime,
        identity_checker=lambda _path, _identity: identity_checks.append(True),
        deployment_path_checker=lambda _path: False,
    )
    instance = MacOSSignatureVerifier(runtime)
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID
    assert identity_checks == []
    assert runtime.runner.calls == []


def test_auth2_extended_acl_on_helper_path_refuses(monkeypatch):
    monkeypatch.setattr(macos_deployment_module, "_has_extended_acl", lambda _path: True)
    assert macos_deployment_module.root_protected_deployment_path(Path("/")) is False


def test_auth2_non_macos_host_refuses_without_fallback(helper_runtime: HelperRuntime):
    runtime = replace(helper_runtime, platform="Linux")
    with pytest.raises(NativeAuthorityError) as error:
        MacOSSignatureVerifier(runtime).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.UNSUPPORTED_HOST
    assert runtime.runner.calls == []


@pytest.fixture(scope="module")
def native_helper(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if sys.platform != "darwin" or shutil.which("xcrun") is None:
        pytest.skip("native Security.framework integration requires macOS and Xcode")
    root = Path(__file__).resolve().parents[3]
    package = root / "native/source-authority"
    scratch_path = tmp_path_factory.mktemp("source-authority-swift")
    build = subprocess.run(
        ["xcrun", "swift", "build", "--package-path", str(package), "--scratch-path", str(scratch_path)],
        capture_output=True,
        timeout=120,
        check=False,
        shell=False,
    )
    assert build.returncode == 0, build.stderr.decode("utf-8", errors="replace")[-2000:]

    return scratch_path / "debug/source-authority"


def native_verifier(helper: Path) -> MacOSSignatureVerifier:
    return MacOSSignatureVerifier(HelperRuntime(
        executable=helper,
        identity=IDENTITY,
        identity_checker=lambda _path, _identity: True,  # Explicit test-only helper identity bypass.
        deployment_path_checker=lambda _path: True,  # Explicit test-only deployment path bypass.
        platform=sys.platform,
    ))


def test_auth2_package1_canonical_bytes_verify_through_native_helper(native_helper: Path):
    instance = native_verifier(native_helper)
    assert instance.verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE, VECTOR_SIGNATURE) is True
    package1_payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1",
        signature_domain="vip-source-authority/grant/v1",
        grant_id="grant-vector-1",
        issuer_ref="test-only-p256-fixture",
        issuer_fingerprint=fingerprint_public_key(VECTOR_PUBLIC_KEY),
        issued_at="2026-11-16T12:00:00Z",
        expires_at="2026-11-16T13:00:00Z",
        purpose="DISCOVER",
        operations=("DISCOVER", "HASH", "PROBE"),
        artifact_types=("source_manifest", "discovery_authorization"),
        boundary="LOCAL_ONLY",
        retention_scope="SOURCE_REFERENCE",
        scope=DiscoverScope(
            "b" * 64,
            (DiscoverMember("occ-1", "/synthetic/root", "folder/clip.mp4", "custody-1"),),
        ),
    )
    assert package1_payload.to_signing_bytes() == VECTOR_MESSAGE
    assert instance.verify(VECTOR_PUBLIC_KEY, package1_payload.to_signing_bytes(), VECTOR_SIGNATURE) is True
    expected_scope = ExpectedGrantScope(
        purpose="DISCOVER",
        operations=package1_payload.operations,
        artifact_types=package1_payload.artifact_types,
        retention_scope=package1_payload.retention_scope,
        scope=package1_payload.scope,
    )
    trust = TrustStore(
        {"test-only-p256-fixture": TrustAnchor("test-only-p256-fixture", VECTOR_FINGERPRINT, VECTOR_PUBLIC_KEY)},
        instance,
    )
    verified = verify_grant(
        GrantEnvelope("ECDSA_P256_SHA256", package1_payload, VECTOR_SIGNATURE).to_bytes(),
        trust,
        "2026-11-16T12:30:00Z",
        expected_scope,
    )
    assert verified.signature_verified is True
    assert verified.authority_status == "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
    assert verified.revocation_checked is False


def test_auth2_native_helper_capabilities_and_identity_fail_closed(native_helper: Path):
    capability_run = subprocess.run(
        [str(native_helper)],
        input=b'{"operation":"capabilities","version":1}',
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert capability_run.returncode == 0
    capability = json.loads(capability_run.stdout)
    assert capability["version"] == 1 and capability["ok"] is True
    assert type(capability["secure_enclave_host_candidate"]) is bool
    assert type(capability["user_presence_capability"]) is bool
    assert capability["secure_enclave_signing"] == "NOT_OBSERVED"
    adapter_capability = native_verifier(native_helper).capabilities()
    assert adapter_capability["secure_enclave_signing"] == "NOT_OBSERVED"

    with pytest.raises(NativeAuthorityError) as identity_error:
        MacOSSignatureVerifier(HelperRuntime(native_helper, IDENTITY)).verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE, VECTOR_SIGNATURE)
    assert identity_error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID


def test_auth2_native_helper_rejects_unsupported_and_duplicate_requests(native_helper: Path):
    instance = native_verifier(native_helper)
    bad_algorithm = {
        "algorithm": "ECDSA_P256_SHA1",
        "message": base64.b64encode(VECTOR_MESSAGE).decode("ascii"),
        "operation": "verify",
        "public_key": base64.b64encode(VECTOR_PUBLIC_KEY).decode("ascii"),
        "public_key_encoding": "X963",
        "signature": base64.b64encode(VECTOR_SIGNATURE).decode("ascii"),
        "signature_encoding": "X962_DER",
        "version": 1,
    }
    refusal = subprocess.run(
        [str(native_helper)],
        input=json.dumps(bad_algorithm, sort_keys=True, separators=(",", ":")).encode("ascii"),
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert refusal.returncode != 0
    assert json.loads(refusal.stdout) == {"version": 1, "ok": False, "code": "UNSUPPORTED_ENCODING_OR_ALGORITHM"}
    duplicate = subprocess.run(
        [str(native_helper)],
        input=b'{"operation":"capabilities","operation":"enroll","version":1}',
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert duplicate.returncode != 0
    assert json.loads(duplicate.stdout)["code"] == "INVALID_INPUT"


def test_auth2_native_helper_rejects_changed_message_and_signature(native_helper: Path):
    instance = native_verifier(native_helper)
    assert instance.verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE + b"x", VECTOR_SIGNATURE) is False
    changed_signature = bytearray(VECTOR_SIGNATURE)
    changed_signature[-1] ^= 1
    assert instance.verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE, bytes(changed_signature)) is False
    assert hashlib.sha256(b"VIP-SOURCE-AUTHORITY-KEY/v1\x00" + VECTOR_PUBLIC_KEY).hexdigest() == VECTOR_FINGERPRINT


def test_auth2_unconfigured_helper_identity_refuses(helper_runtime: HelperRuntime):
    runtime = replace(helper_runtime, identity=None)
    instance = MacOSSignatureVerifier(runtime)
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_UNCONFIGURED
    assert runtime.runner.calls == []


def test_auth2_nonzero_helper_refusal_cannot_become_success(helper_runtime: HelperRuntime):
    runner = Runner(b'{"version":1,"ok":false,"code":"CANCELLED"}')
    runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as error:
        MacOSSignatureVerifier(replace(helper_runtime, runner=runner)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.CANCELLED


def test_auth2_duplicate_response_fields_refuse(helper_runtime: HelperRuntime):
    runner = Runner(b'{"version":1,"version":1,"ok":true,"valid":true}')
    with pytest.raises(NativeAuthorityError):
        MacOSSignatureVerifier(replace(helper_runtime, runner=runner)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)


def test_auth2_maximum_message_fits_bounded_wire_request(helper_runtime: HelperRuntime):
    runner = helper_runtime.runner
    message = b"x" * 65_536
    assert MacOSSignatureVerifier(helper_runtime).verify(PUBLIC_KEY, message, SIGNATURE) is True
    assert len(runner.calls[0][1]) <= 100_000


def test_auth2_secure_enclave_refusal_is_typed(helper_runtime: HelperRuntime):
    runner = Runner(b'{"version":1,"ok":false,"code":"UNSUPPORTED_SECURE_ENCLAVE"}')
    runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as error:
        MacOSSignatureVerifier(replace(helper_runtime, runner=runner)).capabilities()
    assert error.value.code is NativeErrorCode.UNSUPPORTED_SECURE_ENCLAVE


def test_auth2_public_key_fingerprint_and_sign_requests_are_exact(helper_runtime: HelperRuntime):
    key_ref = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
    public_runner = Runner(json.dumps({
        "version": 1,
        "ok": True,
        "algorithm": "ECDSA_P256_SHA256",
        "key_ref": key_ref,
        "public_key_encoding": "X963",
        "public_key": base64.b64encode(VECTOR_PUBLIC_KEY).decode("ascii"),
        "fingerprint": VECTOR_FINGERPRINT,
    }, separators=(",", ":")).encode())
    assert MacOSSignatureVerifier(replace(helper_runtime, runner=public_runner)).public_key(key_ref) == VECTOR_PUBLIC_KEY
    assert json.loads(public_runner.calls[0][1])["operation"] == "public-key"

    signature = VECTOR_SIGNATURE
    sign_runner = Runner(json.dumps({
        "version": 1,
        "ok": True,
        "signature_encoding": "X962_DER",
        "signature": base64.b64encode(signature).decode("ascii"),
    }, separators=(",", ":")).encode())
    summary = {"grant_id": "grant-vector-1", "purpose": "DISCOVER", "scope_summary": "1 synthetic source occurrence"}
    assert MacOSSignatureVerifier(replace(helper_runtime, runner=sign_runner)).sign(VECTOR_MESSAGE, summary, key_ref) == signature
    request = json.loads(sign_runner.calls[0][1])
    assert request["operation"] == "sign"
    assert base64.b64decode(request["message"], validate=True) == VECTOR_MESSAGE
    assert {key: request[key] for key in summary} == summary


def test_auth2_enroll_protocol_response_is_not_an_owner_attestation(helper_runtime: HelperRuntime):
    key_ref = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
    runner = Runner(json.dumps({
        "version": 1,
        "ok": True,
        "key_ref": key_ref,
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_encoding": "X963",
        "public_key": base64.b64encode(VECTOR_PUBLIC_KEY).decode("ascii"),
        "fingerprint": VECTOR_FINGERPRINT,
    }, separators=(",", ":")).encode())
    enrolled = MacOSSignatureVerifier(replace(helper_runtime, runner=runner)).enroll()
    assert enrolled.key_reference == key_ref
    assert enrolled.fingerprint == VECTOR_FINGERPRINT
    assert json.loads(runner.calls[0][1])["operation"] == "enroll"


class CapturingRunner:
    def __init__(self, response: bytes) -> None:
        self.response = response
        self.calls: list[tuple[list[str], dict[str, object]]] = []
        self.returncode = 0

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, self.returncode, self.response, b"")


def test_auth2_invoke_helper_scrubs_dyld_and_untrusted_env(monkeypatch):
    monkeypatch.setenv("DYLD_INSERT_LIBRARIES", "/tmp/evil.dylib")
    monkeypatch.setenv("DYLD_LIBRARY_PATH", "/tmp/evil-libs")
    monkeypatch.setenv("DYLD_FRAMEWORK_PATH", "/tmp/evil-frameworks")
    monkeypatch.setenv("UNTRUSTED_PARENT_VAR", "should-not-leak")
    monkeypatch.setenv("PATH", "/tmp/evil-bin:/usr/bin")
    monkeypatch.setenv("HOME", "/Users/tester")
    monkeypatch.setenv("TERM", "xterm-256color")

    script = (
        "import json, os; "
        "print(json.dumps({k: v for k, v in os.environ.items() "
        "if k in ('PATH', 'HOME', 'TERM', 'UNTRUSTED_PARENT_VAR') or k.startswith('DYLD_')}))"
    )
    result = macos_runtime_module._run_helper(
        [sys.executable, "-c", script],
        input=b"",
        capture_output=True,
        timeout=5,
        check=False,
        shell=False,
    )
    assert result.returncode == 0
    env = json.loads(result.stdout)
    assert isinstance(env, dict)
    assert not any(key.startswith("DYLD_") for key in env)
    assert "UNTRUSTED_PARENT_VAR" not in env
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["HOME"] == "/Users/tester"
    assert env["TERM"] == "xterm-256color"


def test_auth2_timeout_separation_for_interactive_and_non_interactive_ops(helper_runtime: HelperRuntime):
    key_ref = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
    summary = {"grant_id": "grant-vector-1", "purpose": "DISCOVER", "scope_summary": "1 synthetic source occurrence"}

    verify_runner = CapturingRunner(b'{"version":1,"ok":true,"valid":true}')
    assert MacOSSignatureVerifier(replace(helper_runtime, runner=verify_runner)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is True
    assert verify_runner.calls[0][1]["timeout"] == 10.0

    cap_runner = CapturingRunner(json.dumps({
        "version": 1,
        "ok": True,
        "macos_supported": True,
        "secure_enclave_host_candidate": True,
        "user_presence_capability": True,
        "secure_enclave_signing": "NOT_OBSERVED",
    }, separators=(",", ":")).encode())
    MacOSSignatureVerifier(replace(helper_runtime, runner=cap_runner)).capabilities()
    assert cap_runner.calls[0][1]["timeout"] == 10.0

    pubkey_runner = CapturingRunner(json.dumps({
        "version": 1,
        "ok": True,
        "algorithm": "ECDSA_P256_SHA256",
        "key_ref": key_ref,
        "public_key_encoding": "X963",
        "public_key": base64.b64encode(VECTOR_PUBLIC_KEY).decode("ascii"),
        "fingerprint": VECTOR_FINGERPRINT,
    }, separators=(",", ":")).encode())
    MacOSSignatureVerifier(replace(helper_runtime, runner=pubkey_runner)).public_key(key_ref)
    assert pubkey_runner.calls[0][1]["timeout"] == 120.0

    sign_runner = CapturingRunner(json.dumps({
        "version": 1,
        "ok": True,
        "signature_encoding": "X962_DER",
        "signature": base64.b64encode(VECTOR_SIGNATURE).decode("ascii"),
    }, separators=(",", ":")).encode())
    MacOSSignatureVerifier(replace(helper_runtime, runner=sign_runner)).sign(VECTOR_MESSAGE, summary, key_ref)
    assert sign_runner.calls[0][1]["timeout"] == 120.0

    enroll_runner = CapturingRunner(json.dumps({
        "version": 1,
        "ok": True,
        "key_ref": key_ref,
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_encoding": "X963",
        "public_key": base64.b64encode(VECTOR_PUBLIC_KEY).decode("ascii"),
        "fingerprint": VECTOR_FINGERPRINT,
    }, separators=(",", ":")).encode())
    MacOSSignatureVerifier(replace(helper_runtime, runner=enroll_runner)).enroll()
    assert enroll_runner.calls[0][1]["timeout"] == 120.0

    custom_sign_runner = CapturingRunner(sign_runner.response)
    custom_runtime = replace(helper_runtime, runner=custom_sign_runner, non_interactive_timeout=15.0, interactive_timeout=180.0)
    MacOSSignatureVerifier(custom_runtime).sign(VECTOR_MESSAGE, summary, key_ref)
    assert custom_sign_runner.calls[0][1]["timeout"] == 180.0

    with pytest.raises(ValueError):
        replace(helper_runtime, non_interactive_timeout=0.0)


class _FakeCF:
    def __init__(self, signing_flags: int) -> None:
        self.signing_flags = signing_flags
        self.strings: list[bytes] = []
        self.released: list[object] = []

    def CFURLCreateFromFileSystemRepresentation(self, _alloc, _path_bytes, _length, _is_dir):
        return 101

    def CFStringCreateWithCString(self, _alloc, raw_bytes, _encoding):
        self.strings.append(raw_bytes)
        return 200 + len(self.strings)

    def CFDictionaryGetValue(self, _info, _key):
        return 301

    def CFGetTypeID(self, _ref):
        return 77

    def CFNumberGetTypeID(self):
        return 77

    def CFNumberGetValue(self, _num_ref, _num_type, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_int64))[0] = self.signing_flags
        return True

    def CFRelease(self, ref):
        self.released.append(ref)


class _FakeSecurity:
    def __init__(self, copy_info_status: int = 0) -> None:
        self.copy_info_status = copy_info_status
        self.validity_flags: list[int] = []
        self.copy_info_flags: list[int] = []

    def SecRequirementCreateWithString(self, _req_str, _flags, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = 401
        return 0

    def SecStaticCodeCreateWithPath(self, _url, _flags, out_ptr):
        ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = 501
        return 0

    def SecStaticCodeCheckValidity(self, _code, flags, _requirement):
        self.validity_flags.append(flags)
        return 0

    def SecCodeCopySigningInformation(self, _code, flags, out_ptr):
        self.copy_info_flags.append(flags)
        if self.copy_info_status == 0:
            ctypes.cast(out_ptr, ctypes.POINTER(ctypes.c_void_p))[0] = 601
        return self.copy_info_status


def test_auth2_identity_check_requires_strict_flags_developer_id_oids_and_hardened_runtime():
    hardened_and_libval = (
        macos_identity_module.K_SEC_CODE_SIGNATURE_RUNTIME
        | macos_identity_module.K_SEC_CODE_SIGNATURE_LIBRARY_VALIDATION
    )
    cf_ok = _FakeCF(hardened_and_libval)
    sec_ok = _FakeSecurity()
    assert macos_identity_module._check_static_code(sec_ok, cf_ok, Path("/usr/local/bin/helper"), IDENTITY) is True
    assert sec_ok.validity_flags == [macos_identity_module.STRICT_VALIDATION_FLAGS]
    assert macos_identity_module.STRICT_VALIDATION_FLAGS == (
        macos_identity_module.K_SEC_CS_CHECK_ALL_ARCHITECTURES
        | macos_identity_module.K_SEC_CS_CHECK_NESTED_CODE
        | macos_identity_module.K_SEC_CS_STRICT_VALIDATE
    )
    assert sec_ok.copy_info_flags == [macos_identity_module.K_SEC_CS_SIGNING_INFORMATION]

    requirement_text = cf_ok.strings[0].decode("ascii")
    assert f'identifier "{IDENTITY.bundle_identifier}"' in requirement_text
    assert "anchor apple generic" in requirement_text
    assert "certificate 1[field.1.2.840.113635.100.6.2.6]" in requirement_text
    assert "certificate leaf[field.1.2.840.113635.100.6.1.13]" in requirement_text
    assert f'certificate leaf[subject.OU] = "{IDENTITY.team_identifier}"' in requirement_text

    # Missing library validation, missing Hardened Runtime, zero flags, or signing-info error must fail closed.
    assert macos_identity_module._check_static_code(
        _FakeSecurity(), _FakeCF(macos_identity_module.K_SEC_CODE_SIGNATURE_RUNTIME), Path("/usr/local/bin/helper"), IDENTITY
    ) is False
    assert macos_identity_module._check_static_code(
        _FakeSecurity(), _FakeCF(macos_identity_module.K_SEC_CODE_SIGNATURE_LIBRARY_VALIDATION), Path("/usr/local/bin/helper"), IDENTITY
    ) is False
    assert macos_identity_module._check_static_code(
        _FakeSecurity(), _FakeCF(0), Path("/usr/local/bin/helper"), IDENTITY
    ) is False
    assert macos_identity_module._check_static_code(
        _FakeSecurity(copy_info_status=-67062), _FakeCF(hardened_and_libval), Path("/usr/local/bin/helper"), IDENTITY
    ) is False


@pytest.mark.parametrize(
    "unsafe_char",
    [
        "\u007f",  # DEL
        "\u0080",  # C1 start
        "\u009b",  # C1 CSI
        "\u009f",  # C1 end
        "\u061c",  # Arabic Letter Mark
        "\u200e",  # LRM
        "\u200f",  # RLM
        "\u202a",  # LRE
        "\u202e",  # RLO
        "\u2066",  # LRI
        "\u2069",  # PDI
    ],
)
def test_auth2_sign_rejects_del_c1_and_bidi_controls_before_runner(helper_runtime: HelperRuntime, unsafe_char: str):
    key_ref = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
    valid_summary = {"grant_id": "grant-vector-1", "purpose": "DISCOVER", "scope_summary": "1 synthetic source occurrence"}
    runner = CapturingRunner(b'{"version":1,"ok":true,"signature_encoding":"X962_DER","signature":"AA=="}')
    verifier = MacOSSignatureVerifier(replace(helper_runtime, runner=runner))

    unsafe_message = VECTOR_MESSAGE + unsafe_char.encode("utf-8")
    with pytest.raises(NativeAuthorityError) as msg_error:
        verifier.sign(unsafe_message, valid_summary, key_ref)
    assert msg_error.value.code is NativeErrorCode.INVALID_INPUT
    assert runner.calls == []

    unsafe_summary = {**valid_summary, "scope_summary": f"1 clip {unsafe_char} safe"}
    with pytest.raises(NativeAuthorityError) as summary_error:
        verifier.sign(VECTOR_MESSAGE, unsafe_summary, key_ref)
    assert summary_error.value.code is NativeErrorCode.INVALID_INPUT
    assert runner.calls == []


def test_auth2_sign_rejects_non_utf8_message_before_runner(helper_runtime: HelperRuntime):
    key_ref = "vip.source-authority.owner.12345678-1234-1234-1234-123456789abc"
    valid_summary = {"grant_id": "grant-vector-1", "purpose": "DISCOVER", "scope_summary": "1 synthetic source occurrence"}
    runner = CapturingRunner(b'{"version":1,"ok":true,"signature_encoding":"X962_DER","signature":"AA=="}')
    verifier = MacOSSignatureVerifier(replace(helper_runtime, runner=runner))

    with pytest.raises(NativeAuthorityError) as error:
        verifier.sign(b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00\xff", valid_summary, key_ref)
    assert error.value.code is NativeErrorCode.INVALID_INPUT
    assert runner.calls == []


def _framed_verify_response(total_bytes: int) -> bytes:
    prefix = b'{"version":1,"ok":true,"valid":true'
    suffix = b"}\n"
    padding = total_bytes - len(prefix) - len(suffix)
    assert padding >= 0
    return prefix + (b" " * padding) + suffix


def test_auth2_wire_framing_accepts_4096_bytes_with_newline_and_rejects_4097(helper_runtime: HelperRuntime):
    assert macos_runtime_module._MAX_STREAM_BYTES == MAX_RESPONSE_BYTES == 4_096

    exact_frame = _framed_verify_response(MAX_RESPONSE_BYTES)
    assert len(exact_frame) == 4_096 and exact_frame.endswith(b"\n")
    assert MacOSSignatureVerifier(replace(helper_runtime, runner=Runner(exact_frame))).verify(
        PUBLIC_KEY, MESSAGE, SIGNATURE
    ) is True

    oversized_frame = _framed_verify_response(MAX_RESPONSE_BYTES + 1)
    assert len(oversized_frame) == 4_097 and oversized_frame.endswith(b"\n")
    with pytest.raises(NativeAuthorityError) as protocol_error:
        MacOSSignatureVerifier(replace(helper_runtime, runner=Runner(oversized_frame))).verify(
            PUBLIC_KEY, MESSAGE, SIGNATURE
        )
    assert protocol_error.value.code is NativeErrorCode.MALFORMED_RESPONSE

    emit_exact = f"import os; os.write(1, {exact_frame!r})"
    exact_run = macos_runtime_module._run_helper(
        [sys.executable, "-c", emit_exact],
        input=b"",
        capture_output=True,
        timeout=5,
        check=False,
        shell=False,
    )
    assert exact_run.returncode == 0
    assert exact_run.stdout == exact_frame
    assert decode_response(exact_run, {"version", "ok", "valid"}) == {"version": 1, "ok": True, "valid": True}

    emit_oversized = f"import os; os.write(1, {oversized_frame!r})"
    with pytest.raises(NativeAuthorityError) as runtime_error:
        macos_runtime_module._run_helper(
            [sys.executable, "-c", emit_oversized],
            input=b"",
            capture_output=True,
            timeout=5,
            check=False,
            shell=False,
        )
    assert runtime_error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_auth2_unsupported_version_refusal_is_preserved_and_unknown_code_falls_back(helper_runtime: HelperRuntime):
    version_runner = Runner(b'{"code":"UNSUPPORTED_VERSION","ok":false,"version":1}\n')
    version_runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as version_error:
        MacOSSignatureVerifier(replace(helper_runtime, runner=version_runner)).capabilities()
    assert version_error.value.code is NativeErrorCode.UNSUPPORTED_VERSION

    unknown_runner = Runner(b'{"code":"FUTURE_UNRECOGNIZED_REFUSAL","ok":false,"version":1}\n')
    unknown_runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as unknown_error:
        MacOSSignatureVerifier(replace(helper_runtime, runner=unknown_runner)).capabilities()
    assert unknown_error.value.code is NativeErrorCode.NATIVE_FAILURE


def test_auth2_native_helper_rejects_unsupported_version(native_helper: Path):
    refusal = subprocess.run(
        [str(native_helper)],
        input=b'{"operation":"capabilities","version":2}',
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert refusal.returncode == 2
    assert len(refusal.stdout) <= MAX_RESPONSE_BYTES
    assert refusal.stdout.endswith(b"\n")
    assert json.loads(refusal.stdout) == {"version": 1, "ok": False, "code": "UNSUPPORTED_VERSION"}
    with pytest.raises(NativeAuthorityError) as error:
        decode_response(
            refusal,
            {
                "version",
                "ok",
                "macos_supported",
                "secure_enclave_host_candidate",
                "user_presence_capability",
                "secure_enclave_signing",
            },
        )
    assert error.value.code is NativeErrorCode.UNSUPPORTED_VERSION


def test_helper_retries_transient_pipe_backpressure_without_losing_bytes(monkeypatch):
    from unittest.mock import Mock

    real = macos_runtime_module.os
    proxy = Mock(wraps=real)
    proxy.environ = real.environ
    # Reads also drain stderr and EOF. Retry only the first readiness event.
    from itertools import chain, repeat
    from unittest.mock import DEFAULT
    for op in ("read", "write"):
        getattr(proxy, op).side_effect = chain([BlockingIOError()], repeat(DEFAULT))
    monkeypatch.setattr(macos_runtime_module, "os", proxy)
    result = macos_runtime_module._run_helper(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
        input=b"probe", capture_output=True, timeout=5, check=False, shell=False,
    )
    assert result.returncode == 0
    assert result.stdout == b"probe"
    assert proxy.write.call_count >= 2 and proxy.read.call_count >= 2
