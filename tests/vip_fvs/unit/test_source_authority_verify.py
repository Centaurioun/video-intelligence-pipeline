from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from datetime import datetime
import hashlib
import hmac
import socket
from pathlib import Path

import pytest

from vip_fvs.source_authority.contracts import (
    ALGORITHM,
    CacheReadScope,
    DiscoverMember,
    DiscoverScope,
    GrantEnvelope,
    GrantPayload,
    ExpectedGrantScope,
    ProcessScope,
    ProjectionReadScope,
    TrustAnchor,
    fingerprint_public_key,
)
from vip_fvs.source_authority.verify import (
    VerificationDenied,
    VerificationUnavailable,
    VerifiedGrant,
    TrustStore,
    verify_grant,
)


NOW = "2026-11-16T12:30:00Z"
KEY = b"test-only-public-key"
FINGERPRINT = fingerprint_public_key(KEY)
PROPOSAL_DIGEST = "b" * 64
MANIFEST_DIGEST = "c" * 64
GENERATION_DIGEST = "d" * 64


class DeterministicFakeVerifier:
    """Test-only signature double. This is not a public-key verifier."""

    @staticmethod
    def make_signature(public_key: bytes, message: bytes) -> bytes:
        return b"TEST_ONLY:" + hashlib.sha256(b"not-p256\x00" + public_key + message).digest()

    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        return hmac.compare_digest(signature, self.make_signature(public_key, message))


def payload(purpose="DISCOVER", scope=None, operations=None, **changes) -> GrantPayload:
    if scope is None:
        scope = DiscoverScope(PROPOSAL_DIGEST, (
            DiscoverMember("proposal-occurrence-1", "/synthetic/archive", "dance/clip.mp4", "custody-ref-synthetic-1"),
            DiscoverMember("proposal-occurrence-2", "/synthetic/archive", "dance/second.mp4", "custody-ref-synthetic-2"),
        ))
    if operations is None:
        operations = {"DISCOVER": ("DISCOVER", "HASH", "PROBE"), "PROCESS": ("PROCESS",), "CACHE_READ": ("CACHE_READ",), "PROJECTION_READ": ("PROJECTION_READ",)}[purpose]
    artifacts = {
        "DISCOVER": ("source_manifest", "discovery_authorization"),
        "PROCESS": ("index_generation",),
        "CACHE_READ": ("vector_rows",),
        "PROJECTION_READ": ("ranked_results", "preview_reference"),
    }[purpose]
    if purpose == "PROCESS" and scope is None:
        scope = ProcessScope(MANIFEST_DIGEST, ("revision-1",), "attempt-1", "generation-1", "model-1", "processor-1", "space-1", ("output-1",))
    values = {
        "schema_version": "vip_fvs.source_authority.grant.v1",
        "signature_domain": "vip-source-authority/grant/v1",
        "grant_id": "grant-" + purpose.lower(),
        "issuer_ref": "owner-key-test-only",
        "issuer_fingerprint": FINGERPRINT,
        "issued_at": "2026-11-16T12:00:00Z",
        "expires_at": "2026-11-16T13:00:00Z",
        "purpose": purpose,
        "operations": operations,
        "artifact_types": artifacts,
        "boundary": "LOCAL_ONLY",
        "retention_scope": "SOURCE_REFERENCE",
        "scope": scope,
    }
    values.update(changes)
    return GrantPayload(**values)


def expected(payload_value: GrantPayload) -> ExpectedGrantScope:
    return ExpectedGrantScope(
        purpose=payload_value.purpose,
        operations=payload_value.operations,
        artifact_types=payload_value.artifact_types,
        retention_scope=payload_value.retention_scope,
        scope=payload_value.scope,
    )


def signed(payload_value: GrantPayload, verifier=None, key=KEY) -> GrantEnvelope:
    verifier = verifier or DeterministicFakeVerifier()
    return GrantEnvelope(ALGORITHM, payload_value, verifier.make_signature(key, payload_value.to_signing_bytes()))


def anchor(key=KEY, fingerprint=FINGERPRINT, verifier=None) -> TrustStore:
    return TrustStore(
        {"owner-key-test-only": TrustAnchor("owner-key-test-only", fingerprint, key)},
        verifier if verifier is not None else DeterministicFakeVerifier(),
    )


def verify(payload_value=None, **overrides):
    payload_value = payload_value or payload()
    envelope = overrides.get("envelope") or signed(payload_value)
    trust = overrides.get("trust")
    if not isinstance(trust, TrustStore):
        anchors = trust if trust is not None else anchor().anchors
        trust = TrustStore(anchors, overrides.get("verifier") or DeterministicFakeVerifier())
    return verify_grant(
        envelope.to_bytes(),
        trust,
        overrides.get("now", NOW),
        overrides.get("expected_scope") if overrides.get("expected_scope") is not None else expected(payload_value),
    )


def test_auth1_06_altered_signed_bytes_or_signature_refuse():
    original = payload()
    envelope = signed(original)
    changed = replace(original, grant_id="grant-other")
    with pytest.raises(VerificationDenied, match="signature"):
        verify(envelope=replace(envelope, payload=changed))
    bad_signature = replace(envelope, signature=b"not-the-signature")
    with pytest.raises(VerificationDenied, match="signature"):
        verify(envelope=bad_signature)


def test_auth1_07_unknown_or_replaced_issuer_key_refuses():
    grant = signed(payload())
    with pytest.raises(VerificationDenied, match="unknown issuer"):
        verify(envelope=grant, trust={})
    with pytest.raises(VerificationDenied, match="fingerprint"):
        verify(envelope=grant, trust=anchor(key=b"replacement-key"))


@pytest.mark.parametrize("signature", [b"", b"invalid"])
def test_auth1_08_missing_or_unverifiable_signature_fails_closed(signature):
    if signature:
        envelope = replace(signed(payload()), signature=signature)
        with pytest.raises(VerificationDenied):
            verify(envelope=envelope)
    else:
        with pytest.raises(ValueError):
            GrantEnvelope(ALGORITHM, payload(), signature)


def test_auth1_09_expired_grant_is_refused_at_expiry_boundary():
    with pytest.raises(VerificationDenied, match="expired"):
        verify(now="2026-11-16T13:00:00Z")


@pytest.mark.parametrize("now", ["not-a-time", "2026-11-16T12:30:00", "2026-11-16T12:30:00+00:00", datetime(2026, 11, 16, 12, 30)])
def test_auth1_10_malformed_noncanonical_or_naive_use_time_is_refused(now):
    with pytest.raises(VerificationDenied, match="time"):
        verify(now=now)


@pytest.mark.parametrize("members", [
    (DiscoverMember("proposal-occurrence-1", "/synthetic/archive", "dance/clip.mp4", "custody-ref-synthetic-1"),),
    (
        DiscoverMember("proposal-occurrence-1", "/synthetic/archive", "dance/clip.mp4", "custody-ref-synthetic-1"),
        DiscoverMember("proposal-occurrence-2", "/synthetic/archive", "dance/second.mp4", "custody-ref-synthetic-2"),
        DiscoverMember("proposal-occurrence-3", "/synthetic/archive", "dance/third.mp4", "custody-ref-synthetic-3"),
    ),
    (
        DiscoverMember("proposal-occurrence-2", "/synthetic/archive", "dance/second.mp4", "custody-ref-synthetic-2"),
        DiscoverMember("proposal-occurrence-1", "/synthetic/archive", "dance/clip.mp4", "custody-ref-synthetic-1"),
    ),
])
def test_auth1_11_missing_added_or_reordered_occurrences_refuse(members):
    grant = payload()
    wrong = replace(grant, scope=DiscoverScope(PROPOSAL_DIGEST, members))
    with pytest.raises(VerificationDenied, match="scope"):
        verify(wrong, expected_scope=expected(grant))


def test_auth1_12_literal_root_or_relative_locator_mismatch_refuses():
    grant = payload()
    original = grant.scope.members[0]
    altered_scope = DiscoverScope(PROPOSAL_DIGEST, (replace(original, root="/synthetic/other"), *grant.scope.members[1:]))
    altered = replace(grant, scope=altered_scope)
    with pytest.raises(VerificationDenied, match="scope"):
        verify(altered, expected_scope=expected(grant))


def test_auth1_13_discover_never_authorizes_process():
    discover = payload()
    process_scope = ProcessScope(MANIFEST_DIGEST, ("revision-1",), "attempt-1", "generation-1", "model-1", "processor-1", "space-1", ("output-1",))
    process_expected = ExpectedGrantScope("PROCESS", ("PROCESS",), ("index_generation",), "SOURCE_REFERENCE", process_scope)
    with pytest.raises(VerificationDenied, match="purpose"):
        verify(discover, expected_scope=process_expected)


def test_auth1_14_process_requires_exact_manifest_attempt_and_model_space_bindings():
    scope = ProcessScope(MANIFEST_DIGEST, ("revision-1", "revision-2"), "attempt-1", "generation-1", "model-1", "processor-1", "space-1", ("output-1",))
    grant = payload("PROCESS", scope=scope)
    wrong = ExpectedGrantScope("PROCESS", ("PROCESS",), ("index_generation",), "SOURCE_REFERENCE", replace(scope, attempt_id="attempt-2"))
    with pytest.raises(VerificationDenied, match="scope"):
        verify(grant, expected_scope=wrong)


@pytest.mark.parametrize("purpose,scope,wrong_expected", [
    ("CACHE_READ", CacheReadScope("generation-1", GENERATION_DIGEST, ("revision-1",)), ProjectionReadScope("generation-1", GENERATION_DIGEST, ("revision-1",), ("ranked_results",))),
    ("PROJECTION_READ", ProjectionReadScope("generation-1", GENERATION_DIGEST, ("revision-1",), ("ranked_results",)), CacheReadScope("generation-1", GENERATION_DIGEST, ("revision-1",))),
])
def test_auth1_15_cache_and_projection_permissions_are_independent(purpose, scope, wrong_expected):
    grant = payload(purpose, scope=scope)
    wrong = ExpectedGrantScope(wrong_expected.__class__.__name__.replace("Scope", ""), ("CACHE_READ",), grant.artifact_types, grant.retention_scope, wrong_expected)
    with pytest.raises(VerificationDenied):
        verify(grant, expected_scope=wrong)


def test_auth1_16_cross_domain_replay_refuses():
    grant = payload()
    with pytest.raises(ValueError, match="domain"):
        verify(replace(grant, signature_domain="other-domain/v1"))


def test_auth1_17_fake_verifier_is_explicit_and_verified_result_is_immutable_and_non_authoritative():
    result = verify(payload())
    assert isinstance(result, VerifiedGrant)
    assert result.payload.purpose == "DISCOVER"
    assert result.signature_verified is True
    assert result.authority_status == "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
    assert result.revocation_checked is False
    with pytest.raises(FrozenInstanceError):
        result.payload.grant_id = "changed"  # type: ignore[misc]


def test_auth1_18_missing_production_verifier_cannot_succeed():
    grant = signed(payload())
    unconfigured = TrustStore(anchor().anchors)
    with pytest.raises(VerificationUnavailable):
        verify_grant(grant.to_bytes(), unconfigured, NOW, expected(payload()))


def test_auth1_19_validation_does_not_open_selected_source_or_use_network(monkeypatch, tmp_path):
    selected = tmp_path / "not-present.mp4"
    def forbidden(*_args, **_kwargs):
        raise AssertionError("Package 1 must not access source files or network")
    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    grant = signed(payload())
    assert verify(grant.payload, envelope=grant).signature_verified
    assert not selected.exists()


def test_operations_remain_separate_from_purpose_and_artifact_target():
    grant = payload()
    assert grant.purpose == "DISCOVER"
    assert grant.operations == ("DISCOVER", "HASH", "PROBE")
    assert grant.artifact_types == ("source_manifest", "discovery_authorization")
