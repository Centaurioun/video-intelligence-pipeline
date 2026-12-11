from __future__ import annotations

from datetime import datetime, timezone
import hashlib

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.source_authority.contracts import (
    ALGORITHM, ExpectedGrantScope, GrantEnvelope, GrantPayload, OrdinaryV2OutputAttestationScope,
    OrdinaryV2SourceRightsScope, fingerprint_public_key,
)


NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
PUBLIC_KEY = b"\x04" + b"k" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)


class _TestVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"test-signature"


def _trust(purpose, monkeypatch):
    from vip_fvs.local_v2_authority import load_local_v2_trust_snapshot

    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1", "config_id": f"test-{purpose}",
        "issuer_ref": "local-owner-1", "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": "", "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "test-fixture", "classification": "TEST_ONLY",
        "permitted_purposes": [purpose], "helper_path": "/test/SourceAuthorityHelper",
        "helper_bundle_identifier": "org.example.SourceAuthorityHelper", "helper_team_identifier": "ABCDE12345",
        "effective_at": "2026-12-11T00:00:00Z", "expires_at": "2026-12-11T13:00:00Z",
    }
    import base64
    config["public_key_x963"] = base64.b64encode(PUBLIC_KEY).decode("ascii")
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1", "issuer_ref": "local-owner-1",
        "fingerprint_sha256": FINGERPRINT, "status": "ACTIVE", "checked_at": "2026-12-11T11:00:00Z",
        "valid_until": "2026-12-11T12:30:00Z", "sequence": 1, "revoked_grant_ids": [],
    }
    config_bytes, status_bytes = canonical_bytes(config), canonical_bytes(status)
    import vip_fvs.local_v2_authority as authority
    monkeypatch.setattr(authority, "_build_signature_verifier", lambda _runtime: _TestVerifier())
    snapshot = load_local_v2_trust_snapshot(
        config_bytes, status_bytes, expected_config_sha256=hashlib.sha256(config_bytes).hexdigest(),
        expected_status_sha256=hashlib.sha256(status_bytes).hexdigest(), expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT, expected_purpose=purpose, now_utc=NOW,
    )
    return snapshot


def _signed_grant(purpose, scope, artifact_type):
    payload = GrantPayload(
        schema_version="vip_fvs.source_authority.grant.v1", signature_domain="vip-source-authority/grant/v1",
        grant_id=f"test-{purpose.lower()}", issuer_ref="local-owner-1", issuer_fingerprint=FINGERPRINT,
        issued_at="2026-12-11T11:00:00Z", expires_at="2026-12-11T12:20:00Z", purpose=purpose,
        operations=(purpose,), artifact_types=(artifact_type,), boundary="LOCAL_ONLY",
        retention_scope="LOCAL_INDEX_ONLY", scope=scope,
    )
    return GrantEnvelope(ALGORITHM, payload, b"test-signature").to_bytes()


def _source_scope():
    return OrdinaryV2SourceRightsScope(
        owner_manifest_sha256="1" * 64, source_id="source-1", source_revision="revision-1",
        source_sha256="2" * 64, authorization_ref="rights-ref-1", permitted_operations=("LOCAL_VIDEO_SEARCH",),
    )


def _output_scope(source_rights_digest):
    return OrdinaryV2OutputAttestationScope(
        owner_manifest_sha256="1" * 64, source_id="source-1", source_revision="revision-1",
        source_rights_grant_sha256=source_rights_digest, build_attempt_id="attempt-1",
        generation_id="generation-1", revision_id="revision-1", output_inventory_sha256="3" * 64,
        seal_sha256="4" * 64, representation_version="direct-modality-v2",
        effective_modality_config_sha256="5" * 64, profile_fingerprint="6" * 64,
        model_inventory_sha256="7" * 64, weights_sha256="8" * 64, processor_digest="9" * 64,
        runtime_lock_sha256="a" * 64,
    )


def _expected(purpose, scope, artifact_type):
    return ExpectedGrantScope(purpose, (purpose,), (artifact_type,), "LOCAL_INDEX_ONLY", scope)


def test_external_source_rights_and_output_attestation_are_separately_verified_and_test_only(monkeypatch):
    from vip_fvs.ordinary_v2_admission import (
        require_ordinary_v2_proof_chain, verify_ordinary_v2_output_attestation, verify_ordinary_v2_source_rights,
    )

    source_scope = _source_scope()
    source_bytes = _signed_grant("ORDINARY_V2_SOURCE_RIGHTS", source_scope, "ordinary_v2_source_rights")
    source_trust = _trust("ORDINARY_V2_SOURCE_RIGHTS", monkeypatch)
    source = verify_ordinary_v2_source_rights(
        source_bytes, expected_sha256=hashlib.sha256(source_bytes).hexdigest(),
        expected_trust_config_sha256=source_trust.config_sha256, expected_status_sha256=source_trust.status_sha256,
        expected_scope=_expected("ORDINARY_V2_SOURCE_RIGHTS", source_scope, "ordinary_v2_source_rights"),
        trust=source_trust, now_utc=NOW,
    )
    assert source.test_only is True
    assert source.payload.scope == source_scope

    output_scope = _output_scope(source.envelope_sha256)
    output_bytes = _signed_grant("ORDINARY_V2_OUTPUT_ATTESTATION", output_scope, "ordinary_v2_output_attestation")
    output_trust = _trust("ORDINARY_V2_OUTPUT_ATTESTATION", monkeypatch)
    output = verify_ordinary_v2_output_attestation(
        output_bytes, expected_sha256=hashlib.sha256(output_bytes).hexdigest(),
        expected_trust_config_sha256=output_trust.config_sha256, expected_status_sha256=output_trust.status_sha256,
        expected_scope=_expected("ORDINARY_V2_OUTPUT_ATTESTATION", output_scope, "ordinary_v2_output_attestation"),
        trust=output_trust, now_utc=NOW,
    )
    assert output.test_only is True
    assert output.payload.scope.source_rights_grant_sha256 == source.envelope_sha256
    require_ordinary_v2_proof_chain(
        source, output, expected_owner_manifest_sha256="1" * 64, expected_source_id="source-1",
        expected_source_revision="revision-1", expected_source_sha256="2" * 64,
    )
    with pytest.raises(ValueError, match="commitments"):
        require_ordinary_v2_proof_chain(
            source, output, expected_owner_manifest_sha256="f" * 64, expected_source_id="source-1",
            expected_source_revision="revision-1", expected_source_sha256="2" * 64,
        )
    with pytest.raises(TypeError):
        type(output)(output.payload, output.envelope_sha256, output.trust_config_sha256,
                     output.status_sha256, False)


def test_versioned_output_attestation_verifies_build_evidence_digest(monkeypatch):
    from vip_fvs.ordinary_v2_admission import verify_ordinary_v2_output_attestation
    from vip_fvs.source_authority.contracts import OrdinaryV2OutputAttestationScopeV2

    legacy = _output_scope("b" * 64)
    scope = OrdinaryV2OutputAttestationScopeV2(
        **legacy.to_dict(), scope_schema_id="vip07.ordinary-v2-output-attestation.v2",
        build_evidence_sha256="c" * 64,
    )
    raw = _signed_grant(
        "ORDINARY_V2_OUTPUT_ATTESTATION", scope, "ordinary_v2_output_attestation",
    )
    trust = _trust("ORDINARY_V2_OUTPUT_ATTESTATION", monkeypatch)
    verified = verify_ordinary_v2_output_attestation(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        expected_trust_config_sha256=trust.config_sha256,
        expected_status_sha256=trust.status_sha256,
        expected_scope=_expected("ORDINARY_V2_OUTPUT_ATTESTATION", scope, "ordinary_v2_output_attestation"),
        trust=trust, now_utc=NOW,
    )
    assert verified.payload.scope is not None
    assert verified.payload.scope.build_evidence_sha256 == "c" * 64
    assert verified.test_only is True


def test_legacy_output_attestation_cannot_substitute_for_build_provenance(tmp_path):
    from types import SimpleNamespace
    from persistent_local_index.video_persistence import _verify_persisted_ordinary_build_evidence

    legacy = _output_scope("b" * 64)
    with pytest.raises(ValueError, match="REQUIRES_VERSIONED_ATTESTATION"):
        _verify_persisted_ordinary_build_evidence(
            SimpleNamespace(root=tmp_path), legacy, {}, b"", None,
        )


@pytest.mark.parametrize("reservation_id", ["../escape", "", "g" * 64, None])
def test_ordinary_build_reservation_locator_rejects_invalid_id_before_path_derivation(
    tmp_path, reservation_id,
):
    from persistent_local_index.video_persistence import _ordinary_build_reservation_locators

    with pytest.raises(ValueError, match="ORDINARY_BUILD_RESERVATION_ID_INVALID"):
        _ordinary_build_reservation_locators(tmp_path, reservation_id)


def test_ordinary_build_reservation_locator_accepts_digest_shaped_id(tmp_path):
    from persistent_local_index.video_persistence import _ordinary_build_reservation_locators

    reservation_path, claim_path = _ordinary_build_reservation_locators(tmp_path, "a" * 64)
    assert reservation_path == tmp_path / ("a" * 64 + ".json")
    assert claim_path == tmp_path / ("a" * 64 + ".constructor-claim.json")


@pytest.mark.parametrize("alteration", ["digest", "scope", "purpose_trust", "expired"])
def test_source_rights_proof_rejects_pin_scope_purpose_and_expiry_substitution(alteration, monkeypatch):
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied, verify_ordinary_v2_source_rights

    scope = _source_scope()
    envelope = _signed_grant("ORDINARY_V2_SOURCE_RIGHTS", scope, "ordinary_v2_source_rights")
    trust = _trust("ORDINARY_V2_SOURCE_RIGHTS", monkeypatch)
    expected_scope = _expected("ORDINARY_V2_SOURCE_RIGHTS", scope, "ordinary_v2_source_rights")
    kwargs = {}
    now = NOW
    if alteration == "digest":
        kwargs["expected_sha256"] = "0" * 64
    if alteration == "scope":
        kwargs["expected_scope"] = _expected(
            "ORDINARY_V2_SOURCE_RIGHTS", _source_scope().__class__(
                owner_manifest_sha256="f" * 64, source_id="source-1", source_revision="revision-1",
                source_sha256="2" * 64, authorization_ref="rights-ref-1", permitted_operations=("LOCAL_VIDEO_SEARCH",),
            ), "ordinary_v2_source_rights",
        )
    if alteration == "purpose_trust":
        kwargs["trust"] = _trust("ORDINARY_V2_OUTPUT_ATTESTATION", monkeypatch)
    if alteration == "expired":
        now = datetime(2026, 12, 11, 12, 31, tzinfo=timezone.utc)
    with pytest.raises(OrdinaryV2AdmissionDenied):
        verify_ordinary_v2_source_rights(
            envelope, expected_sha256=kwargs.get("expected_sha256", hashlib.sha256(envelope).hexdigest()),
            expected_trust_config_sha256=trust.config_sha256, expected_status_sha256=trust.status_sha256,
            expected_scope=kwargs.get("expected_scope", expected_scope), trust=kwargs.get("trust", trust), now_utc=now,
        )


def test_admission_expectation_is_closed_and_does_not_commit_back_to_serving_grant():
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionCommitmentV1, OrdinaryV2AdmissionDenied

    fields = {
        "owner_manifest_sha256": "1" * 64, "source_id": "source-1", "source_revision": "revision-1",
        "source_rights_grant_sha256": "2" * 64, "source_rights_issuer_ref": "rights-issuer",
        "source_rights_issuer_fingerprint": "3" * 64, "source_rights_trust_config_sha256": "4" * 64,
        "source_rights_trust_status_sha256": "5" * 64, "output_attestation_sha256": "6" * 64,
        "output_issuer_ref": "output-issuer", "output_issuer_fingerprint": "7" * 64,
        "output_trust_config_sha256": "8" * 64, "output_trust_status_sha256": "9" * 64,
        "representation_version": "direct-modality-v2", "effective_modality_config_sha256": "a" * 64,
        "profile_fingerprint": "b" * 64, "model_revision": "eg2-revision-1",
        "model_inventory_sha256": "c" * 64, "weights_sha256": "d" * 64,
        "processor_digest": "e" * 64, "runtime_lock_sha256": "f" * 64,
        "package_set_sha256": "0" * 64, "index_root_id": "/tmp/vip-index", "generation_id": "generation-1",
        "revision_id": "revision-1", "vector_inventory_sha256": "a" * 64,
        "admission_receipt_sha256": "b" * 64,
    }
    expectation = OrdinaryV2AdmissionCommitmentV1.from_mapping(fields)
    assert expectation.to_dict() == fields
    with pytest.raises(OrdinaryV2AdmissionDenied, match="fields"):
        OrdinaryV2AdmissionCommitmentV1.from_mapping({**fields, "serving_grant_sha256": "c" * 64})
    with pytest.raises(OrdinaryV2AdmissionDenied, match="absolute index root"):
        OrdinaryV2AdmissionCommitmentV1.from_mapping({**fields, "index_root_id": "root-1"})


def test_video_identity_can_opt_into_v2_admission_receipt_without_changing_v1_default():
    from dataclasses import replace
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    v1 = build_video_identity(VideoBuildSpec.synthetic_fixture())
    v2 = build_video_identity(replace(
        VideoBuildSpec.synthetic_fixture(), admission_receipt_schema_id="vip07.video-admission-receipt.v2",
    ))
    assert v1.generation["admission_receipt_schema_id"] == "vip07.video-admission-receipt.v1"
    assert v2.generation["admission_receipt_schema_id"] == "vip07.video-admission-receipt.v2"
    assert v1.video_generation_id != v2.video_generation_id


def test_test_only_proofs_cannot_publish_or_read_production_ordinary_v2_admission(monkeypatch):
    from persistent_local_index.video_persistence import (
        publish_ordinary_v2_video_admission, read_admitted_ordinary_v2_video_revision,
    )
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1, OrdinaryV2AdmissionDenied,
        verify_ordinary_v2_output_attestation, verify_ordinary_v2_source_rights,
    )

    rights_scope = _source_scope()
    rights_bytes = _signed_grant("ORDINARY_V2_SOURCE_RIGHTS", rights_scope, "ordinary_v2_source_rights")
    rights_trust = _trust("ORDINARY_V2_SOURCE_RIGHTS", monkeypatch)
    rights = verify_ordinary_v2_source_rights(
        rights_bytes, expected_sha256=hashlib.sha256(rights_bytes).hexdigest(),
        expected_trust_config_sha256=rights_trust.config_sha256, expected_status_sha256=rights_trust.status_sha256,
        expected_scope=_expected("ORDINARY_V2_SOURCE_RIGHTS", rights_scope, "ordinary_v2_source_rights"),
        trust=rights_trust, now_utc=NOW,
    )
    output_scope = _output_scope(rights.envelope_sha256)
    output_bytes = _signed_grant("ORDINARY_V2_OUTPUT_ATTESTATION", output_scope, "ordinary_v2_output_attestation")
    output_trust = _trust("ORDINARY_V2_OUTPUT_ATTESTATION", monkeypatch)
    output = verify_ordinary_v2_output_attestation(
        output_bytes, expected_sha256=hashlib.sha256(output_bytes).hexdigest(),
        expected_trust_config_sha256=output_trust.config_sha256, expected_status_sha256=output_trust.status_sha256,
        expected_scope=_expected("ORDINARY_V2_OUTPUT_ATTESTATION", output_scope, "ordinary_v2_output_attestation"),
        trust=output_trust, now_utc=NOW,
    )
    fields = {
        "owner_manifest_sha256": rights_scope.owner_manifest_sha256, "source_id": rights_scope.source_id,
        "source_revision": rights_scope.source_revision, "source_rights_grant_sha256": rights.envelope_sha256,
        "source_rights_issuer_ref": rights.payload.issuer_ref,
        "source_rights_issuer_fingerprint": rights.payload.issuer_fingerprint,
        "source_rights_trust_config_sha256": rights.trust_config_sha256,
        "source_rights_trust_status_sha256": rights.status_sha256,
        "output_attestation_sha256": output.envelope_sha256, "output_issuer_ref": output.payload.issuer_ref,
        "output_issuer_fingerprint": output.payload.issuer_fingerprint,
        "output_trust_config_sha256": output.trust_config_sha256,
        "output_trust_status_sha256": output.status_sha256,
        "representation_version": output_scope.representation_version,
        "effective_modality_config_sha256": output_scope.effective_modality_config_sha256,
        "profile_fingerprint": output_scope.profile_fingerprint, "model_revision": "eg2-revision-1",
        "model_inventory_sha256": output_scope.model_inventory_sha256, "weights_sha256": output_scope.weights_sha256,
        "processor_digest": output_scope.processor_digest, "runtime_lock_sha256": output_scope.runtime_lock_sha256,
        "package_set_sha256": "a" * 64, "index_root_id": "/tmp/vip-index", "generation_id": output_scope.generation_id,
        "revision_id": output_scope.revision_id, "vector_inventory_sha256": "b" * 64,
        "admission_receipt_sha256": "c" * 64,
    }
    commitment = OrdinaryV2AdmissionCommitmentV1.from_mapping(fields)
    kwargs = dict(
        commitment=commitment, source_rights=rights, output_evidence=output,
        source_rights_trust=rights_trust, output_trust=output_trust,
        source_rights_expected_scope=_expected("ORDINARY_V2_SOURCE_RIGHTS", rights_scope, "ordinary_v2_source_rights"),
        output_expected_scope=_expected("ORDINARY_V2_OUTPUT_ATTESTATION", output_scope, "ordinary_v2_output_attestation"),
        now_utc=NOW,
    )
    with pytest.raises(OrdinaryV2AdmissionDenied, match="test-only"):
        publish_ordinary_v2_video_admission(None, **kwargs)
    with pytest.raises(OrdinaryV2AdmissionDenied, match="test-only"):
        read_admitted_ordinary_v2_video_revision(None, **kwargs)
