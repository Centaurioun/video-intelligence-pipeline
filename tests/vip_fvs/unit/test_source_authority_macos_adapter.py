from __future__ import annotations

import base64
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
from vip_fvs.source_authority import macos_runtime as macos_runtime_module
from vip_fvs.source_authority import macos_deployment as macos_deployment_module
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


def test_owner_key_pin_refusal_remains_typed_across_native_protocol():
    response = b'{"code":"OWNER_KEY_PIN_INVALID","ok":false,"version":1}'
    completed = subprocess.CompletedProcess(["source-authority"], 1, response, b"")
    with pytest.raises(NativeAuthorityError) as error:
        from vip_fvs.source_authority.macos_protocol import decode_response
        decode_response(completed, {"version", "ok"})
    assert error.value.code is NativeErrorCode.OWNER_KEY_PIN_INVALID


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


def test_apple_development_identity_requires_all_pinned_security_facts():
    from vip_fvs.source_authority.macos_identity import validate_apple_development_facts

    identity = HelperIdentity(
        bundle_identifier="org.centaurioun.vip.SourceAuthorityHelper",
        team_identifier="ABCDE12345", signer_profile="APPLE_DEVELOPMENT_LOCAL_V1",
        leaf_certificate_sha256="a" * 64, executable_sha256="b" * 64,
        entitlements={}, code_signing_options=("CS_REQUIRE_LV", "CS_RUNTIME"),
        path="/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper",
    )
    facts = {
        "executable_sha256": "b" * 64, "leaf_certificate_sha256": "a" * 64,
        "bundle_identifier": identity.bundle_identifier, "team_identifier": identity.team_identifier,
        "entitlements": {}, "code_flags": 0x00002000 | 0x00010000,
    }
    assert validate_apple_development_facts(identity, **facts)
    for key, value in (
        ("executable_sha256", "c" * 64), ("leaf_certificate_sha256", "c" * 64),
        ("bundle_identifier", "org.attacker.Helper"), ("team_identifier", "ZZZZZ99999"),
        ("entitlements", {"network": True}), ("entitlements", {"<nonstandard>": True}),
        ("code_flags", 0x00010000),
    ):
        changed = dict(facts)
        changed[key] = value
        assert not validate_apple_development_facts(identity, **changed)


def test_apple_development_requirement_pins_certificate_class_explicitly():
    from types import SimpleNamespace
    from vip_fvs.source_authority.macos_identity import _create_requirement

    observed = []
    cf = SimpleNamespace(
        CFStringCreateWithCString=lambda _allocator, value, _encoding: observed.append(value.decode()) or 1,
        CFRelease=lambda _ref: None,
    )

    class Security:
        @staticmethod
        def SecRequirementCreateWithString(_text, _flags, out):
            out._obj.value = 2
            return 0

    identity = SimpleNamespace(
        bundle_identifier="org.centaurioun.vip.SourceAuthorityHelper", team_identifier="ABCDE12345",
        signer_profile="APPLE_DEVELOPMENT_LOCAL_V1",
    )
    requirement = _create_requirement(Security, cf, identity)

    assert requirement.value == 2
    assert 'certificate leaf[subject.CN] = "Apple Development: "*' in observed[0]
    assert 'certificate 1[field.1.2.840.113635.100.6.2.1] exists' in observed[0]


@pytest.mark.parametrize(
    "dictionary_present,dictionary_count,blob_present,expected",
    [
        (False, None, False, {}),
        (True, 0, True, {}),
        (True, 1, True, {"<present>": True}),
    ],
)
def test_native_entitlement_interpreter_requires_complete_consistent_observation(
    dictionary_present, dictionary_count, blob_present, expected
):
    from vip_fvs.source_authority.macos_identity import _interpret_entitlement_observation

    assert _interpret_entitlement_observation(
        dictionary_present=dictionary_present,
        dictionary_count=dictionary_count,
        blob_present=blob_present,
    ) == expected


@pytest.mark.parametrize(
    "dictionary_present,dictionary_count,blob_present",
    [
        (False, None, True),
        (True, 0, False),
        (True, -1, True),
        (True, "0", True),
    ],
)
def test_native_entitlement_interpreter_rejects_unavailable_or_malformed_observation(
    dictionary_present, dictionary_count, blob_present
):
    from vip_fvs.source_authority.macos_identity import _interpret_entitlement_observation

    with pytest.raises(ValueError):
        _interpret_entitlement_observation(
            dictionary_present=dictionary_present,
            dictionary_count=dictionary_count,
            blob_present=blob_present,
        )


def test_security_framework_requests_signing_and_requirement_information():
    from vip_fvs.source_authority.macos_identity import _copy_signing_information

    observed = []
    security = type("Security", (), {
        "SecCodeCopySigningInformation": staticmethod(
            lambda _code, flags, _output: observed.append(flags) or 0
        ),
    })
    assert _copy_signing_information(security, 1, 2) == 0
    assert observed == [(1 << 1) | (1 << 2)]


@pytest.mark.parametrize(
    "native_values,dictionary_count,expected,raises",
    [
        ({"kSecCodeInfoEntitlementsDict": None, "kSecCodeInfoEntitlements": None}, 0, {}, False),
        ({"kSecCodeInfoEntitlementsDict": 10, "kSecCodeInfoEntitlements": 20}, 0, {}, False),
        ({"kSecCodeInfoEntitlementsDict": None, "kSecCodeInfoEntitlements": 20}, 0, None, True),
        ({"kSecCodeInfoEntitlementsDict": 10, "kSecCodeInfoEntitlements": None}, 0, None, True),
        ({"kSecCodeInfoEntitlementsDict": 11, "kSecCodeInfoEntitlements": 20}, 0, None, True),
        ({"kSecCodeInfoEntitlementsDict": 10, "kSecCodeInfoEntitlements": 20}, 1, {"<present>": True}, False),
    ],
)
def test_native_signing_information_adapter_interprets_entitlements_fail_closed(
    monkeypatch, native_values, dictionary_count, expected, raises
):
    from types import SimpleNamespace
    from vip_fvs.source_authority import macos_identity

    monkeypatch.setattr(
        macos_identity, "_signing_value", lambda _security, _cf, _info, key: native_values[key]
    )
    cf = SimpleNamespace(
        CFGetTypeID=lambda value: 7 if value == 10 else 9,
        CFDictionaryGetTypeID=lambda: 7,
        CFDataGetTypeID=lambda: 9,
        CFDictionaryGetCount=lambda _value: dictionary_count,
    )
    if raises:
        with pytest.raises(ValueError):
            macos_identity._native_entitlements(object(), cf, object())
    else:
        observed = macos_identity._native_entitlements(object(), cf, object())
        assert observed == expected


@pytest.mark.parametrize("validity_status,signing_status,expect_signing", [(1, 0, False), (0, 7, True)])
def test_native_adapter_refuses_validity_or_signing_information_failure(
    monkeypatch, tmp_path, validity_status, signing_status, expect_signing
):
    import ctypes
    from vip_fvs.source_authority import macos_identity

    helper = tmp_path / "synthetic-helper"
    helper.write_bytes(b"synthetic bytes")
    helper.chmod(0o755)
    identity = HelperIdentity(
        bundle_identifier="org.centaurioun.vip.SourceAuthorityHelper", team_identifier="ABCDE12345",
        signer_profile="APPLE_DEVELOPMENT_LOCAL_V1", leaf_certificate_sha256="a" * 64,
        executable_sha256=hashlib.sha256(b"synthetic bytes").hexdigest(), entitlements={},
        code_signing_options=("CS_REQUIRE_LV", "CS_RUNTIME"), path=str(helper.absolute()),
    )
    calls = []
    security = type("Security", (), {
        "SecStaticCodeCreateWithPath": staticmethod(
            lambda _url, _flags, output: setattr(output._obj, "value", 2) or 0
        ),
        "SecStaticCodeCheckValidity": staticmethod(
            lambda _code, flags, _requirement: calls.append(("validity", flags)) or validity_status
        ),
        "SecCodeCopySigningInformation": staticmethod(
            lambda _code, flags, _output: calls.append(("signing", flags)) or signing_status
        ),
    })
    cf = type("CF", (), {
        "CFURLCreateFromFileSystemRepresentation": staticmethod(lambda *_: ctypes.c_void_p(1)),
        "CFRelease": staticmethod(lambda _ref: None),
    })
    monkeypatch.setattr(macos_identity, "_create_requirement", lambda *_: ctypes.c_void_p(3))
    assert not macos_identity._check_apple_development_code(security, cf, helper, identity)
    signing_calls = [entry for entry in calls if entry[0] == "signing"]
    assert bool(signing_calls) is expect_signing
    if signing_calls:
        assert signing_calls == [("signing", (1 << 1) | (1 << 2))]


def test_pinned_apple_development_helper_path_is_not_resolved_through_symlink(tmp_path):
    from types import SimpleNamespace

    real = tmp_path / "real-helper"
    real.write_bytes(b"synthetic")
    real.chmod(0o755)
    link = tmp_path / "helper-link"
    link.symlink_to(real)
    identity = SimpleNamespace(
        bundle_identifier="org.centaurioun.vip.SourceAuthorityHelper", team_identifier="ABCDE12345",
        signer_profile="APPLE_DEVELOPMENT_LOCAL_V1", path=str(link.absolute()),
    )
    runtime = HelperRuntime(
        link, identity, identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True, platform="darwin",
    )
    with pytest.raises(NativeAuthorityError, match="pinned deployment path"):
        macos_runtime_module.resolve_helper(runtime)


def test_operational_identity_ignores_injected_deployment_and_identity_checkers(monkeypatch, tmp_path):
    helper = tmp_path / "owner-helper"
    helper.write_bytes(b"synthetic executable")
    helper.chmod(0o755)
    invoked = []
    identity = HelperIdentity(
        bundle_identifier="org.centaurioun.vip.SourceAuthorityHelper", team_identifier="ABCDE12345",
        signer_profile="APPLE_DEVELOPMENT_LOCAL_V1", leaf_certificate_sha256="a" * 64,
        executable_sha256="b" * 64, entitlements={}, code_signing_options=("CS_REQUIRE_LV", "CS_RUNTIME"),
        path=str(helper.absolute()),
    )
    runtime = HelperRuntime(
        helper, identity, identity_checker=lambda *_: invoked.append("identity") or True,
        deployment_path_checker=lambda *_: invoked.append("path") or True, platform="darwin",
    )
    monkeypatch.setattr(macos_runtime_module, "root_protected_deployment_path", lambda _path: False)
    with pytest.raises(NativeAuthorityError, match="writable by an untrusted user"):
        macos_runtime_module.resolve_helper(runtime)
    assert invoked == []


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
