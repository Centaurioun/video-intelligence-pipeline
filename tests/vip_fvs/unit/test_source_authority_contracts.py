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
MEDIA_DIGEST = "e" * 64


def media_presentation_scope(**changes):
    from vip_fvs.source_authority.contracts import MediaPresentationScope

    values = {
        "schema_id": "vip_fvs.media-presentation.v1",
        "occurrence_id": "occurrence-1", "startup_identity_sha256": "1" * 64,
        "completion_sha256": "2" * 64, "terminal_commitment_sha256": "3" * 64,
        "workload_sha256": "4" * 64, "pts_timebase_evidence_sha256": "5" * 64,
        "source_id": "source-1", "source_revision": "revision-1", "source_sha256": MEDIA_DIGEST,
        "stream_index": 0, "window_fingerprints": ("6" * 64,),
        "prepared_frame_ids": ("frame-1",),
        "prepared_root": "/synthetic/prepared", "prepared_root_device": 10, "prepared_root_inode": 101,
        "derivative_cache_root": "/synthetic/cache", "derivative_cache_root_device": 10,
        "derivative_cache_root_inode": 102,
        "status_snapshot_sha256": "7" * 64,
        "profiles": ("CARD", "SELECTED"), "max_encoded_bytes": 40960,
        "max_decoded_pixels": 1_000_000, "max_parent_bytes": 20 * 1024 * 1024,
        "max_decode_tasks": 2, "evidence_domain": "SYNTHETIC_FIXTURE",
    }
    values.update(changes)
    return MediaPresentationScope(**values)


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


@pytest.mark.parametrize("operations", [
    ("MEDIA_PRESENTATION_READ",), ("MEDIA_DERIVATIVE_PUBLISH",),
    ("MEDIA_DERIVATIVE_PUBLISH", "MEDIA_PRESENTATION_READ"),
])
def test_media_presentation_has_closed_versioned_scope_and_separate_read_write_permissions(operations):
    from vip_fvs.source_authority.contracts import MediaPresentationScope

    scope = media_presentation_scope()
    payload = discover_payload(
        purpose="MEDIA_PRESENTATION", operations=operations,
        artifact_types=("media_presentation",), retention_scope="MEDIA_PRESENTATION_LOCAL", scope=scope,
    )
    parsed = parse_envelope(GrantEnvelope(ALGORITHM, payload, b"test-only-signature").to_bytes())
    assert type(parsed.payload.scope) is MediaPresentationScope
    assert parsed.payload.scope == scope
    assert tuple(parsed.payload.operations) == operations
    assert parsed.payload.to_signing_bytes() == payload.to_signing_bytes()


def test_media_presentation_rejects_wrong_purpose_operation_and_evidence_domain():
    from vip_fvs.source_authority.contracts import GrantContractError

    scope = media_presentation_scope()
    base = {"purpose": "MEDIA_PRESENTATION", "scope": scope,
            "operations": ("MEDIA_PRESENTATION_READ",), "artifact_types": ("media_presentation",),
            "retention_scope": "MEDIA_PRESENTATION_LOCAL"}
    for change in (
        {"purpose": "CACHE_READ"}, {"operations": ("CACHE_READ",)},
        {"operations": ("MEDIA_PRESENTATION_READ", "MEDIA_DERIVATIVE_PUBLISH",)},
        {"artifact_types": ("media_presentation", "arbitrary_output")},
    ):
        with pytest.raises(GrantContractError):
            discover_payload(**(base | change))
    with pytest.raises(GrantContractError):
        media_presentation_scope(evidence_domain="UNCLASSIFIED")


def test_media_presentation_closed_scope_rejects_missing_extra_and_invalid_roots_or_caps():
    from vip_fvs.source_authority.contracts import GrantContractError

    good = media_presentation_scope()
    document = good.to_dict()
    document.pop("source_sha256")
    raw_payload = discover_payload(purpose="MEDIA_PRESENTATION", operations=("MEDIA_PRESENTATION_READ",),
                                   artifact_types=("media_presentation",), retention_scope="MEDIA_PRESENTATION_LOCAL",
                                   scope=good).to_dict()
    raw_payload["scope"] = document
    raw = json.dumps({"algorithm": ALGORITHM, "payload": raw_payload, "signature": "dGVzdC1zaWduYXR1cmU="},
                     sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(GrantContractError, match="scope fields"):
        parse_envelope(raw)
    for field, value in (("prepared_root", "relative/path"), ("derivative_cache_root", "/tmp/../escape"),
                         ("derivative_cache_root", "/synthetic/prepared"),
                         ("prepared_root_device", True), ("max_decode_tasks", 3),
                         ("max_encoded_bytes", 40961), ("profiles", ("UNBOUNDED",))):
        with pytest.raises((GrantContractError, TypeError)):
            media_presentation_scope(**{field: value})


def test_media_presentation_test_verification_is_exact_expiring_and_never_production_authority():
    from dataclasses import replace
    import hashlib
    import hmac

    from vip_fvs.source_authority.contracts import (
        ExpectedGrantScope, TrustAnchor, fingerprint_public_key,
    )
    from vip_fvs.source_authority.signature_check import TrustStore
    from vip_fvs.source_authority.verification_policy import VerificationDenied
    from vip_fvs.source_authority.verify import verify_grant

    class TestOnlyVerifier:
        @staticmethod
        def make_signature(key, message):
            return b"TEST_ONLY:" + hashlib.sha256(b"not-p256\x00" + key + message).digest()

        def verify(self, key, message, signature):
            return hmac.compare_digest(signature, self.make_signature(key, message))

    key = b"synthetic-media-presentation-test-key"
    verifier = TestOnlyVerifier()
    scope = media_presentation_scope()
    payload = discover_payload(
        purpose="MEDIA_PRESENTATION", operations=("MEDIA_PRESENTATION_READ",),
        artifact_types=("media_presentation",), retention_scope="MEDIA_PRESENTATION_LOCAL", scope=scope,
        issuer_ref="test-media", issuer_fingerprint=fingerprint_public_key(key),
        expires_at="2026-12-15T14:00:00Z",
    )
    expected_scope = ExpectedGrantScope(
        purpose=payload.purpose, operations=payload.operations, artifact_types=payload.artifact_types,
        retention_scope=payload.retention_scope, scope=scope,
    )
    envelope = GrantEnvelope(ALGORITHM, payload, verifier.make_signature(key, payload.to_signing_bytes()))
    fingerprint = fingerprint_public_key(key)
    trust = TrustStore({"test-media": TrustAnchor("test-media", fingerprint, key)}, verifier)
    verified = verify_grant(envelope.to_bytes(), trust, "2026-12-15T13:00:00Z", expected_scope)
    assert verified.signature_verified is True
    assert verified.authority_status == "UNAUTHENTICATED_TEST_OR_INJECTED_VERIFIER"
    assert verified.payload.scope.evidence_domain == "SYNTHETIC_FIXTURE"

    real_expected = replace(expected_scope, scope=replace(scope, evidence_domain="REAL"))
    with pytest.raises(VerificationDenied, match="scope"):
        verify_grant(envelope.to_bytes(), trust, "2026-12-15T13:00:00Z", real_expected)

    wrong_issuer_store = TrustStore({"test-media": TrustAnchor("test-media", "f" * 64, key)}, verifier)
    with pytest.raises(VerificationDenied, match="fingerprint"):
        verify_grant(envelope.to_bytes(), wrong_issuer_store, "2026-12-15T13:00:00Z", expected_scope)
    with pytest.raises(VerificationDenied, match="expired"):
        verify_grant(envelope.to_bytes(), trust, "2026-12-15T14:00:00Z", expected_scope)
    wrong_scope = replace(scope, occurrence_id="different-occurrence")
    wrong_expected = replace(expected_scope, scope=wrong_scope)
    with pytest.raises(VerificationDenied, match="scope"):
        verify_grant(envelope.to_bytes(), trust, "2026-12-15T13:00:00Z", wrong_expected)


def _local_v2_scope_values():
    digest = "e" * 64
    return {
        "operator_id": "operator-1", "session_id": "session-1", "session_namespace": "vip-local/session-1",
        "application_commit": "1" * 40, "application_tree": "2" * 40,
        "implementation_digests": {"src/vip_fvs/eg2_model_loader.py": digest},
        "model_revision": "eg2-revision", "model_inventory_sha256": digest, "weights_sha256": "3" * 64,
        "processor_digest": "4" * 64, "runtime_lock_sha256": "5" * 64, "package_set_sha256": "6" * 64,
        "representation_version": "direct-modality-v2", "effective_modality_config_sha256": "7" * 64,
        "point_profile_fingerprint": "8" * 64, "video_profile_fingerprint": "9" * 64,
        "source_id": "source-1", "source_revision": "revision-1", "source_rights_grant_sha256": "a" * 64,
        "index_root_id": "/tmp/vip-index", "generation_id": "generation-1", "revision_id": "revision-1",
        "admission_receipt_sha256": "b" * 64, "max_model_loads": 1, "max_queries": 3,
        "max_encoded_inputs": 16, "max_wall_clock_seconds": 60, "max_rss_bytes": 6 * 1024**3,
        "max_mps_driver_bytes": 8 * 1024**3, "max_temp_bytes": 64 * 1024**2,
    }


@pytest.mark.parametrize("purpose,scope,operations", [
    ("LOCAL_V2_SERVING", _local_v2_scope_values(), ("LOCAL_V2_SERVING",)),
    ("ORDINARY_V2_SOURCE_RIGHTS", {
        "owner_manifest_sha256": "a" * 64, "source_id": "source-1", "source_revision": "rev-1",
        "source_sha256": "b" * 64, "authorization_ref": "rights-1",
        "permitted_operations": ["LOCAL_VIDEO_SEARCH", "READ_FOR_INDEX"],
    }, ("ORDINARY_V2_SOURCE_RIGHTS",)),
    ("ORDINARY_V2_OUTPUT_ATTESTATION", {
        "owner_manifest_sha256": "a" * 64, "source_id": "source-1", "source_revision": "rev-1",
        "source_rights_grant_sha256": "b" * 64, "build_attempt_id": "attempt-1",
        "generation_id": "generation-1", "revision_id": "revision-1", "output_inventory_sha256": "c" * 64,
        "seal_sha256": "d" * 64, "representation_version": "direct-modality-v2",
        "effective_modality_config_sha256": "e" * 64, "profile_fingerprint": "f" * 64,
        "model_inventory_sha256": "1" * 64, "weights_sha256": "2" * 64,
        "processor_digest": "3" * 64, "runtime_lock_sha256": "4" * 64,
    }, ("ORDINARY_V2_OUTPUT_ATTESTATION",)),
])
def test_local_and_ordinary_v2_purposes_round_trip_as_closed_scopes(purpose, scope, operations):
    from vip_fvs.source_authority.contracts import (
        LocalV2ServingScope,
        OrdinaryV2OutputAttestationScope,
        OrdinaryV2SourceRightsScope,
    )

    scope_types = {
        "LOCAL_V2_SERVING": LocalV2ServingScope,
        "ORDINARY_V2_SOURCE_RIGHTS": OrdinaryV2SourceRightsScope,
        "ORDINARY_V2_OUTPUT_ATTESTATION": OrdinaryV2OutputAttestationScope,
    }
    if purpose == "ORDINARY_V2_SOURCE_RIGHTS":
        scope["permitted_operations"] = tuple(scope["permitted_operations"])
    payload = discover_payload(purpose=purpose, scope=scope_types[purpose](**scope), operations=operations)
    document = payload.to_dict()
    assert document["boundary"] == "LOCAL_ONLY"
    assert document["purpose"] == purpose
    assert tuple(document["operations"]) == operations
    parsed = parse_envelope(GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes())
    assert parsed.payload.to_dict() == document


def test_output_attestation_v2_binds_build_completion_without_changing_v1_bytes():
    from vip_fvs.source_authority.contracts import (
        OrdinaryV2OutputAttestationScope, OrdinaryV2OutputAttestationScopeV2,
    )

    values = {
        "owner_manifest_sha256": "a" * 64, "source_id": "source-1", "source_revision": "rev-1",
        "source_rights_grant_sha256": "b" * 64, "build_attempt_id": "attempt-1",
        "generation_id": "generation-1", "revision_id": "revision-1", "output_inventory_sha256": "c" * 64,
        "seal_sha256": "d" * 64, "representation_version": "direct-modality-v2",
        "effective_modality_config_sha256": "e" * 64, "profile_fingerprint": "f" * 64,
        "model_inventory_sha256": "1" * 64, "weights_sha256": "2" * 64,
        "processor_digest": "3" * 64, "runtime_lock_sha256": "4" * 64,
    }
    legacy = OrdinaryV2OutputAttestationScope(**values)
    legacy_document = discover_payload(purpose="ORDINARY_V2_OUTPUT_ATTESTATION", scope=legacy,
                                       operations=("ORDINARY_V2_OUTPUT_ATTESTATION",)).to_dict()
    extended = OrdinaryV2OutputAttestationScopeV2(
        **values, scope_schema_id="vip07.ordinary-v2-output-attestation.v2",
        build_evidence_sha256="5" * 64,
    )
    payload = discover_payload(purpose="ORDINARY_V2_OUTPUT_ATTESTATION", scope=extended,
                               operations=("ORDINARY_V2_OUTPUT_ATTESTATION",))
    parsed = parse_envelope(GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes())
    assert parsed.payload.scope == extended
    assert set(parsed.payload.scope.to_dict()) == set(values) | {"scope_schema_id", "build_evidence_sha256"}
    assert "scope_schema_id" not in legacy_document["scope"]


def test_local_serving_scope_rejects_bool_or_nonpositive_resource_ceiling():
    from vip_fvs.source_authority.contracts import GrantContractError, LocalV2ServingScope

    for invalid in (True, 0, -1):
        values = _local_v2_scope_values()
        values["max_queries"] = invalid
        with pytest.raises(GrantContractError):
            LocalV2ServingScope(**values)


def test_local_serving_scope_requires_v2_representation_and_single_construction():
    from vip_fvs.source_authority.contracts import GrantContractError, LocalV2ServingScope

    for field, invalid in (("representation_version", "p13-v1"), ("max_model_loads", 2)):
        values = _local_v2_scope_values()
        values[field] = invalid
        with pytest.raises(GrantContractError):
            LocalV2ServingScope(**values)


def test_ordinary_v2_build_scope_is_closed_and_requires_exactly_one_constructor():
    from vip_fvs.source_authority.contracts import OrdinaryV2BuildScope, GrantContractError

    digest = "a" * 64
    fields = {
        "schema_id": "vip07.ordinary-v2-build.v1", "source_id": "source-1", "source_revision": "rev-1",
        "source_sha256": "b" * 64, "source_rights_grant_sha256": "c" * 64,
        "workload_sha256": "d" * 64, "window_fingerprints": ("e" * 64,),
        "prepared_frame_ids": ("frame-1",), "pts_timebase_evidence_sha256": "f" * 64,
        "application_commit": "1" * 40, "application_tree": "2" * 40,
        "implementation_digests": {"src/vip_fvs/eg2_model_loader.py": digest},
        "model_revision": "eg2-revision-1", "model_inventory_sha256": "3" * 64,
        "weights_sha256": "4" * 64, "processor_digest": "5" * 64,
        "runtime_lock_sha256": "6" * 64, "package_set_sha256": "7" * 64,
        "representation_version": "direct-modality-v2", "effective_modality_config_sha256": "8" * 64,
        "point_profile_fingerprint": "9" * 64, "video_profile_fingerprint": "a" * 64,
        "attempt_id": "attempt-1", "reservation_id": "reservation-1", "output_root": "/tmp/vip-build",
        "generation_id": "generation-1", "revision_id": "revision-1",
        "valid_from": "2026-12-11T11:00:00Z", "expires_at": "2026-12-11T12:00:00Z",
        "status_snapshot_sha256": "b" * 64, "max_model_loads": 1, "max_encoded_inputs": 1,
        "max_wall_clock_seconds": 60, "max_rss_bytes": 6 * 1024**3,
        "max_mps_driver_bytes": 8 * 1024**3, "max_temp_bytes": 64 * 1024**2,
    }
    scope = OrdinaryV2BuildScope(**fields)
    assert scope.to_dict() == fields
    payload = discover_payload(
        purpose="ORDINARY_V2_BUILD", operations=("ORDINARY_V2_BUILD",), scope=scope,
    )
    parsed = parse_envelope(GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes())
    assert type(parsed.payload.scope) is OrdinaryV2BuildScope
    assert parsed.payload.scope.to_dict() == fields
    with pytest.raises(GrantContractError):
        OrdinaryV2BuildScope(**{**fields, "max_model_loads": True})
    with pytest.raises((GrantContractError, TypeError)):
        OrdinaryV2BuildScope(**{**fields, "surprise": "open-field"})


def test_local_v2_exact_query_scope_is_versioned_without_changing_legacy_bytes():
    from vip_fvs.source_authority.contracts import (
        ExactQueryCommitment, LocalV2ServingExactQueryScope, LocalV2ServingScope,
    )

    legacy = LocalV2ServingScope(**_local_v2_scope_values())
    legacy_payload = discover_payload(
        purpose="LOCAL_V2_SERVING", operations=("LOCAL_V2_SERVING",), scope=legacy,
    )
    legacy_bytes = legacy_payload.to_signing_bytes()
    assert parse_envelope(GrantEnvelope(ALGORITHM, legacy_payload, b"test-signature").to_bytes()).payload.to_signing_bytes() == legacy_bytes

    exact = LocalV2ServingExactQueryScope(
        **_local_v2_scope_values(),
        exact_query_commitment=ExactQueryCommitment(
            schema_id="vip07.local-v2-exact-query.v1", algorithm="SHA-256", digest="c" * 64,
        ),
    )
    exact_payload = discover_payload(
        purpose="LOCAL_V2_SERVING", operations=("LOCAL_V2_SERVING",), scope=exact,
    )
    parsed = parse_envelope(GrantEnvelope(ALGORITHM, exact_payload, b"test-signature").to_bytes())
    assert type(parsed.payload.scope) is LocalV2ServingExactQueryScope
    assert parsed.payload.scope.to_dict() == exact.to_dict()


@pytest.mark.parametrize("commitment", [
    {"schema_id": "vip07.local-v2-exact-query.v2", "algorithm": "SHA-256", "digest": "c" * 64},
    {"schema_id": "vip07.local-v2-exact-query.v1", "algorithm": "SHA-512", "digest": "c" * 64},
    {"schema_id": "vip07.local-v2-exact-query.v1", "algorithm": "SHA-256", "digest": "C" * 64},
    {"schema_id": "vip07.local-v2-exact-query.v1", "algorithm": "SHA-256", "digest": "c" * 64, "extra": "x"},
])
def test_exact_query_commitment_rejects_wrong_or_open_schema(commitment):
    from vip_fvs.source_authority.contracts import ExactQueryCommitment, GrantContractError

    with pytest.raises((GrantContractError, TypeError)):
        ExactQueryCommitment(**commitment)


def test_exact_query_scope_parser_rejects_open_nested_commitment_fields():
    from vip_fvs.source_authority.contracts import ExactQueryCommitment, LocalV2ServingExactQueryScope

    scope = LocalV2ServingExactQueryScope(
        **_local_v2_scope_values(),
        exact_query_commitment=ExactQueryCommitment(
            schema_id="vip07.local-v2-exact-query.v1", algorithm="SHA-256", digest="c" * 64,
        ),
    )
    document = discover_payload(
        purpose="LOCAL_V2_SERVING", operations=("LOCAL_V2_SERVING",), scope=scope,
    ).to_dict()
    document["scope"]["exact_query_commitment"]["unexpected"] = "open"
    raw = json.dumps({"algorithm": ALGORITHM, "payload": document, "signature": "dGVzdC1zaWduYXR1cmU="},
                     sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(GrantContractError, match="exact-query|fields"):
        parse_envelope(raw)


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
