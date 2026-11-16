from __future__ import annotations

from dataclasses import replace
import json

import pytest

from vip_fvs.source_authority.contracts import (
    ALGORITHM,
    SIGNING_DOMAIN_PREFIX,
    DiscoverMember,
    DiscoverScope,
    GrantContractError,
    GrantEnvelope,
    GrantPayload,
    ProcessScope,
    CacheReadScope,
    ProjectionReadScope,
    parse_envelope,
)


FINGERPRINT = "a" * 64
PROPOSAL_DIGEST = "b" * 64
MANIFEST_DIGEST = "c" * 64
GENERATION_DIGEST = "d" * 64


def discover_payload(**changes) -> GrantPayload:
    values = {
        "schema_version": "vip_fvs.source_authority.grant.v1",
        "signature_domain": "vip-source-authority/grant/v1",
        "grant_id": "grant-discover-1",
        "issuer_ref": "owner-key-1",
        "issuer_fingerprint": FINGERPRINT,
        "issued_at": "2026-11-16T12:00:00Z",
        "expires_at": "2026-11-16T13:00:00Z",
        "purpose": "DISCOVER",
        "operations": ("DISCOVER", "HASH", "PROBE"),
        "artifact_types": ("source_manifest", "discovery_authorization"),
        "boundary": "LOCAL_ONLY",
        "retention_scope": "SOURCE_REFERENCE",
        "scope": DiscoverScope(
            proposal_digest=PROPOSAL_DIGEST,
            members=(DiscoverMember(
                occurrence_id="proposal-occurrence-1",
                root="/synthetic/archive",
                relative_locator="dance/clip.mp4",
                custody_ref="custody-ref-synthetic-1",
            ),),
        ),
    }
    values.update(changes)
    return GrantPayload(**values)


def test_auth1_01_payload_serialization_is_exact_and_deterministic():
    payload = discover_payload()
    expected = (
        b'VIP-SOURCE-AUTHORITY-GRANT/v1\x00'
        b'{"artifact_types":["source_manifest","discovery_authorization"],'
        b'"boundary":"LOCAL_ONLY","expires_at":"2026-11-16T13:00:00Z",'
        b'"grant_id":"grant-discover-1","issued_at":"2026-11-16T12:00:00Z",'
        b'"issuer_fingerprint":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",'
        b'"issuer_ref":"owner-key-1","operations":["DISCOVER","HASH","PROBE"],'
        b'"purpose":"DISCOVER","retention_scope":"SOURCE_REFERENCE",'
        b'"schema_version":"vip_fvs.source_authority.grant.v1",'
        b'"scope":{"members":[{"custody_ref":"custody-ref-synthetic-1",'
        b'"occurrence_id":"proposal-occurrence-1","relative_locator":"dance/clip.mp4",'
        b'"root":"/synthetic/archive"}],'
        b'"proposal_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},'
        b'"signature_domain":"vip-source-authority/grant/v1"}'
    )
    assert payload.to_signing_bytes() == expected
    assert payload.to_signing_bytes() == payload.to_signing_bytes()
    assert SIGNING_DOMAIN_PREFIX == b"VIP-SOURCE-AUTHORITY-GRANT/v1\x00"


def test_auth1_03_non_ascii_locator_is_encoded_as_literal_utf8_without_normalization():
    literal = "舞台/café.mp4"
    payload = discover_payload(scope=DiscoverScope(
        proposal_digest=PROPOSAL_DIGEST,
        members=(DiscoverMember("proposal-occurrence-1", "/synthetic/archive", literal, "custody-ref-synthetic-1"),),
    ))
    assert literal.encode("utf-8") in payload.to_signing_bytes()
    assert b"\\u" not in payload.to_signing_bytes()


@pytest.mark.parametrize("purpose,scope,operations", [
    ("DISCOVER", DiscoverScope(PROPOSAL_DIGEST, (DiscoverMember("o1", "/root", "a.mp4", "custody-ref-1"),)), ("DISCOVER", "HASH", "PROBE")),
    ("PROCESS", ProcessScope(MANIFEST_DIGEST, ("rev-1",), "attempt-1", "generation-1", "model-1", "processor-1", "space-1", ("index-output",)), ("PROCESS",)),
    ("CACHE_READ", CacheReadScope("generation-1", GENERATION_DIGEST, ("rev-1",)), ("CACHE_READ",)),
    ("PROJECTION_READ", ProjectionReadScope("generation-1", GENERATION_DIGEST, ("rev-1",), ("result-projection",)), ("PROJECTION_READ",)),
])
def test_all_four_permission_purposes_have_distinct_typed_scope_contracts(purpose, scope, operations):
    payload = discover_payload(purpose=purpose, scope=scope, operations=operations)
    assert payload.to_dict()["purpose"] == purpose
    assert tuple(payload.to_dict()["operations"]) == operations
    assert payload.scope == scope


def test_discover_scope_contains_no_pre_discovery_content_digest():
    encoded = discover_payload().to_signing_bytes()
    assert b"content_digest" not in encoded
    assert b"source_sha256" not in encoded


@pytest.mark.parametrize("bad_locator", ["../escape.mp4", "/absolute.mp4", "./clip.mp4", "a//clip.mp4", "file:///clip.mp4", "a\\clip.mp4"])
def test_discover_scope_rejects_nonliteral_or_traversing_locator(bad_locator):
    with pytest.raises(GrantContractError):
        discover_payload(scope=DiscoverScope(
            proposal_digest=PROPOSAL_DIGEST,
            members=(DiscoverMember("proposal-occurrence-1", "/synthetic/archive", bad_locator, "custody-ref-synthetic-1"),),
        ))


def test_scope_constructors_preserve_order_and_reject_duplicate_members():
    entries = (
        DiscoverMember("proposal-occurrence-2", "/synthetic/archive", "b.mp4", "custody-ref-2"),
        DiscoverMember("proposal-occurrence-1", "/synthetic/archive", "a.mp4", "custody-ref-1"),
    )
    payload = discover_payload(scope=DiscoverScope(PROPOSAL_DIGEST, entries))
    assert payload.scope.members == entries
    with pytest.raises(GrantContractError, match="unique"):
        discover_payload(scope=DiscoverScope(PROPOSAL_DIGEST, (entries[0], entries[0])))


@pytest.mark.parametrize("members", [(None,), ("not-a-member",), ({"occurrence_id": "o1"},)])
def test_discover_scope_refuses_programmatic_non_member_values(members):
    with pytest.raises(GrantContractError, match="member"):
        DiscoverScope(PROPOSAL_DIGEST, members)


def test_process_scope_refuses_non_string_manifest_digest():
    with pytest.raises(GrantContractError, match="manifest_digest"):
        ProcessScope(None, ("rev-1",), "attempt-1", "generation-1", "model-1", "processor-1", "space-1", ("output-1",))


def test_cache_scope_refuses_non_string_generation_digest():
    with pytest.raises(GrantContractError, match="generation_digest"):
        CacheReadScope("generation-1", None, ("rev-1",))


@pytest.mark.parametrize("changes", [
    {"schema_version": "vip_fvs.source_authority.grant.v99"},
    {"signature_domain": "other-domain/v1"},
    {"purpose": "PROCESS"},
    {"operations": ("DISCOVER", "PROCESS")},
    {"operations": ("PROCESS",)},
    {"boundary": "REMOTE_ALLOWED"},
    {"issuer_fingerprint": "A" * 64},
])
def test_payload_rejects_unsupported_version_domain_purpose_and_boundary(changes):
    with pytest.raises(GrantContractError):
        discover_payload(**changes)


def test_auth1_04_envelope_rejects_unknown_fields_and_algorithm():
    envelope = GrantEnvelope(ALGORITHM, discover_payload(), b"synthetic-signature")
    document = json.loads(envelope.to_bytes())
    document["unexpected"] = "no"
    with pytest.raises(GrantContractError, match="field"):
        parse_envelope(json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    document = json.loads(envelope.to_bytes())
    document["algorithm"] = "RSA-SHA512"
    with pytest.raises(GrantContractError, match="algorithm"):
        parse_envelope(json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def test_auth1_02_duplicate_json_fields_are_refused():
    raw = (
        b'{"algorithm":"ECDSA_P256_SHA256","algorithm":"ECDSA_P256_SHA256",'
        b'"payload":{},"signature":"c3ludGhldGljLXNpZw=="}'
    )
    with pytest.raises(GrantContractError, match="duplicate"):
        parse_envelope(raw)


@pytest.mark.parametrize("raw", [
    b'{ "algorithm":"ECDSA_P256_SHA256"}',
    b"\xff\xfe",
    b'{"algorithm":"ECDSA_P256_SHA256","payload":{},"signature":"x","float":NaN}',
])
def test_auth1_03_noncanonical_or_invalid_utf8_envelopes_are_refused(raw):
    with pytest.raises(GrantContractError):
        parse_envelope(raw)


def test_envelope_round_trip_keeps_payload_and_signature_separate():
    envelope = GrantEnvelope(ALGORITHM, discover_payload(), b"synthetic-signature")
    parsed = parse_envelope(envelope.to_bytes())
    assert parsed.payload == envelope.payload
    assert parsed.signature == envelope.signature
    assert parsed.to_bytes() == envelope.to_bytes()
    assert b'"signature":' not in envelope.payload.to_signing_bytes()


def test_payload_and_scope_objects_are_immutable():
    payload = discover_payload()
    with pytest.raises((AttributeError, TypeError)):
        payload.grant_id = "replaced"  # type: ignore[misc]
    with pytest.raises((AttributeError, TypeError)):
        payload.scope.members[0].root = "/changed"  # type: ignore[misc]
