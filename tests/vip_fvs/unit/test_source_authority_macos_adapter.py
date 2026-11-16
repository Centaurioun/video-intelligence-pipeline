from __future__ import annotations

import base64
import hashlib
import json
import os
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
from vip_fvs.source_authority import macos as macos_module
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

    def __call__(self, argv, *, input, capture_output, timeout, check, shell):
        self.calls.append((argv, input, shell))
        return subprocess.CompletedProcess(argv, self.returncode, self.response, b"")


def verifier(tmp_path: Path, runner: Runner) -> MacOSSignatureVerifier:
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic executable identity fixture")
    helper.chmod(0o755)
    return MacOSSignatureVerifier(
        helper,
        identity=IDENTITY,
        runner=runner,
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )


def test_auth2_missing_helper_refuses(tmp_path: Path):
    runner = Runner()
    instance = MacOSSignatureVerifier(
        tmp_path / "missing",
        identity=IDENTITY,
        runner=runner,
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_UNAVAILABLE
    assert runner.calls == []


def test_auth2_helper_receives_package1_message_bytes_unchanged(tmp_path: Path):
    runner = Runner()
    assert verifier(tmp_path, runner).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is True
    argv, request_bytes, shell = runner.calls[0]
    request = json.loads(request_bytes)
    assert argv == [str(tmp_path / "source-authority")]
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
def test_auth2_malformed_helper_responses_refuse(tmp_path: Path, response: bytes):
    with pytest.raises(NativeAuthorityError):
        verifier(tmp_path, Runner(response)).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)


def test_auth2_invalid_signature_is_false_not_success(tmp_path: Path):
    runner = Runner(b'{"version":1,"ok":true,"valid":false}')
    assert verifier(tmp_path, runner).verify(PUBLIC_KEY, MESSAGE, SIGNATURE) is False


def test_auth2_invalid_helper_identity_refuses_before_execution(tmp_path: Path):
    runner = Runner()
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"untrusted executable")
    helper.chmod(0o755)
    instance = MacOSSignatureVerifier(
        helper,
        identity=IDENTITY,
        runner=runner,
        identity_checker=lambda _path, _identity: False,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID
    assert runner.calls == []


def test_auth2_writable_helper_deployment_path_refuses_before_identity_check(tmp_path: Path):
    runner = Runner()
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic executable")
    helper.chmod(0o755)
    identity_checks = []
    instance = MacOSSignatureVerifier(
        helper,
        identity=IDENTITY,
        runner=runner,
        identity_checker=lambda _path, _identity: identity_checks.append(True),
        deployment_path_checker=lambda _path: False,
        platform="darwin",
    )
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID
    assert identity_checks == []
    assert runner.calls == []


def test_auth2_extended_acl_on_helper_path_refuses(monkeypatch):
    monkeypatch.setattr(macos_module, "_has_extended_acl", lambda _path: True)
    assert macos_module._root_protected_deployment_path(Path("/")) is False


def test_auth2_non_macos_host_refuses_without_fallback(tmp_path: Path):
    runner = Runner()
    with pytest.raises(NativeAuthorityError) as error:
        MacOSSignatureVerifier(
            tmp_path / "source-authority",
            identity=IDENTITY,
            runner=runner,
            identity_checker=lambda _path, _identity: True,
            deployment_path_checker=lambda _path: True,
            platform="Linux",
        ).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.UNSUPPORTED_HOST
    assert runner.calls == []


def test_auth2_package1_canonical_bytes_verify_through_native_helper(tmp_path: Path):
    if sys.platform != "darwin" or shutil.which("xcrun") is None:
        pytest.skip("native Security.framework integration requires macOS and Xcode")
    root = Path(__file__).resolve().parents[3]
    package = root / "native/source-authority"
    scratch_path = tmp_path / "swift-build"
    build = subprocess.run(
        ["xcrun", "swift", "build", "--package-path", str(package), "--scratch-path", str(scratch_path)],
        capture_output=True,
        timeout=120,
        check=False,
        shell=False,
    )
    assert build.returncode == 0, build.stderr.decode("utf-8", errors="replace")[-2000:]
    helper = scratch_path / "debug/source-authority"
    instance = MacOSSignatureVerifier(
        helper,
        identity=IDENTITY,
        identity_checker=lambda _path, _identity: True,  # Explicit test-only helper identity bypass.
        deployment_path_checker=lambda _path: True,  # Explicit test-only deployment path bypass.
        platform=sys.platform,
    )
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

    capability_run = subprocess.run(
        [str(helper)],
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
    adapter_capability = instance.capabilities()
    assert adapter_capability["secure_enclave_signing"] == "NOT_OBSERVED"

    with pytest.raises(NativeAuthorityError) as identity_error:
        MacOSSignatureVerifier(helper, identity=IDENTITY).verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE, VECTOR_SIGNATURE)
    assert identity_error.value.code is NativeErrorCode.HELPER_IDENTITY_INVALID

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
        [str(helper)],
        input=json.dumps(bad_algorithm, sort_keys=True, separators=(",", ":")).encode("ascii"),
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert refusal.returncode != 0
    assert json.loads(refusal.stdout) == {"version": 1, "ok": False, "code": "UNSUPPORTED_ENCODING_OR_ALGORITHM"}
    duplicate = subprocess.run(
        [str(helper)],
        input=b'{"operation":"capabilities","operation":"enroll","version":1}',
        capture_output=True,
        timeout=10,
        check=False,
        shell=False,
    )
    assert duplicate.returncode != 0
    assert json.loads(duplicate.stdout)["code"] == "INVALID_INPUT"
    assert instance.verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE + b"x", VECTOR_SIGNATURE) is False
    changed_signature = bytearray(VECTOR_SIGNATURE)
    changed_signature[-1] ^= 1
    assert instance.verify(VECTOR_PUBLIC_KEY, VECTOR_MESSAGE, bytes(changed_signature)) is False
    assert hashlib.sha256(b"VIP-SOURCE-AUTHORITY-KEY/v1\x00" + VECTOR_PUBLIC_KEY).hexdigest() == VECTOR_FINGERPRINT


def test_auth2_unconfigured_helper_identity_refuses(tmp_path: Path):
    runner = Runner()
    helper = tmp_path / "source-authority"
    helper.write_bytes(b"synthetic executable")
    helper.chmod(0o755)
    instance = MacOSSignatureVerifier(
        helper,
        identity=None,
        runner=runner,
        identity_checker=lambda _path, _identity: True,
        deployment_path_checker=lambda _path: True,
        platform="darwin",
    )
    with pytest.raises(NativeAuthorityError) as error:
        instance.verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.HELPER_IDENTITY_UNCONFIGURED
    assert runner.calls == []


def test_auth2_nonzero_helper_refusal_cannot_become_success(tmp_path: Path):
    runner = Runner(b'{"version":1,"ok":false,"code":"CANCELLED"}')
    runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as error:
        verifier(tmp_path, runner).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)
    assert error.value.code is NativeErrorCode.CANCELLED


def test_auth2_duplicate_response_fields_refuse(tmp_path: Path):
    runner = Runner(b'{"version":1,"version":1,"ok":true,"valid":true}')
    with pytest.raises(NativeAuthorityError):
        verifier(tmp_path, runner).verify(PUBLIC_KEY, MESSAGE, SIGNATURE)


def test_auth2_maximum_message_fits_bounded_wire_request(tmp_path: Path):
    runner = Runner()
    message = b"x" * 65_536
    assert verifier(tmp_path, runner).verify(PUBLIC_KEY, message, SIGNATURE) is True
    assert len(runner.calls[0][1]) <= 100_000


def test_auth2_secure_enclave_refusal_is_typed(tmp_path: Path):
    runner = Runner(b'{"version":1,"ok":false,"code":"UNSUPPORTED_SECURE_ENCLAVE"}')
    runner.returncode = 2
    with pytest.raises(NativeAuthorityError) as error:
        verifier(tmp_path, runner).capabilities()
    assert error.value.code is NativeErrorCode.UNSUPPORTED_SECURE_ENCLAVE


def test_auth2_public_key_fingerprint_and_sign_requests_are_exact(tmp_path: Path):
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
    assert verifier(tmp_path, public_runner).public_key(key_ref) == VECTOR_PUBLIC_KEY
    assert json.loads(public_runner.calls[0][1])["operation"] == "public-key"

    signature = VECTOR_SIGNATURE
    sign_runner = Runner(json.dumps({
        "version": 1,
        "ok": True,
        "signature_encoding": "X962_DER",
        "signature": base64.b64encode(signature).decode("ascii"),
    }, separators=(",", ":")).encode())
    summary = {"grant_id": "grant-vector-1", "purpose": "DISCOVER", "scope_summary": "1 synthetic source occurrence"}
    assert verifier(tmp_path, sign_runner).sign(VECTOR_MESSAGE, summary, key_ref) == signature
    request = json.loads(sign_runner.calls[0][1])
    assert request["operation"] == "sign"
    assert base64.b64decode(request["message"], validate=True) == VECTOR_MESSAGE
    assert {key: request[key] for key in summary} == summary


def test_auth2_enroll_protocol_response_is_not_an_owner_attestation(tmp_path: Path):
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
    enrolled = verifier(tmp_path, runner).enroll()
    assert enrolled.key_reference == key_ref
    assert enrolled.fingerprint == VECTOR_FINGERPRINT
    assert json.loads(runner.calls[0][1])["operation"] == "enroll"
