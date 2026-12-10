from __future__ import annotations

import base64
import hashlib

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs.pilot_authority import (
    IssuerStatus,
    PilotAuthorityError,
    PilotAuthorityUnavailable,
    PilotTrustSnapshot,
    SCHEMA_VERSION,
    SIGNATURE_DOMAIN_PREFIX,
    verify_pilot_authority,
)
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

NOW = "2026-12-10T12:00:00Z"
KEY = b"synthetic-test-key"
DIGEST = "a" * 64


class AcceptTestSignature:
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        assert public_key == KEY
        assert message.startswith(SIGNATURE_DOMAIN_PREFIX)
        assert signature == b"synthetic-signature"
        return True


def fixture(status="ACTIVE", verifier=True):
    fingerprint = fingerprint_public_key(KEY)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "authority_id": "pilot-2026-01",
        "issuer_ref": "test-issuer",
        "issuer_fingerprint": fingerprint,
        "issued_at": "2026-12-10T11:00:00Z",
        "expires_at": "2026-12-10T13:00:00Z",
        "status_ref": "issuer-status-7",
        "operation": "EXPLORATORY_REAL_PILOT",
        "denied_operations": ["ORDINARY_ADMISSION", "PRODUCTION_USE", "EXPORT", "TRAINING"],
        "corpus": {"manifest_digest": "1" * 64, "asset_scope_digest": "2" * 64,
                   "rights_evidence_digest": "3" * 64, "group_split_digest": "4" * 64,
                   "source_sha256s": ["5" * 64]},
        "queries": {"manifest_digest": "5" * 64, "crosswalk_digest": "6" * 64,
                    "ordered_judgments_digest": "7" * 64, "ordered_pool_digest": "8" * 64,
                    "query_sha256": "9" * 64},
        "runtime": {"representation_pair_digest": "9" * 64, "model_inventory_digest": "a" * 64,
                    "processor_digest": "b" * 64, "tokenizer_inventory_digest": "c" * 64,
                    "lock_digest": "d" * 64, "package_set_digest": "e" * 64,
                    "code_identity_digest": "f" * 64},
        "index": {"point_generation_digest": "0" * 64,
                  "video_window_generation_digest": "1" * 64,
                  "schema_compatibility_digest": "2" * 64,
                  "video_window_generation_id": "a" * 64,
                  "video_window_revision_id": "revision-1",
                  "video_space_id": "b" * 64,
                  "video_profile_fingerprint": "c" * 64,
                  "admission_receipt_sha256": "e" * 64,
                  "window_fingerprints": ["d" * 64]},
        "limits": {"max_queries": 3, "max_assets": 5, "max_runtime_seconds": 60},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["pilot-reviewer"]},
    }
    signature = base64.b64encode(b"synthetic-signature").decode("ascii")
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload, "signature": signature})
    anchor = TrustAnchor("test-issuer", fingerprint, KEY)
    store = TrustStore({"test-issuer": anchor}, AcceptTestSignature() if verifier else None)
    status_snapshot = {"test-issuer": IssuerStatus("test-issuer", fingerprint, "issuer-status-7", status, NOW)}
    expected = {key: payload[key] for key in ("corpus", "queries", "runtime", "index")}
    return payload, envelope, PilotTrustSnapshot(store, status_snapshot), expected


def verify(envelope, trust, expected, *, digest=None):
    return verify_pilot_authority(envelope, expected_digest=digest or hashlib.sha256(
        canonical_bytes(fixture()[0])).hexdigest(), trust_snapshot=trust, now=NOW, expected_scope=expected)


def test_valid_authority_is_immutable_and_digest_pinned():
    payload, envelope, trust, expected = fixture()
    result = verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                                    trust_snapshot=trust, now=NOW, expected_scope=expected)
    assert result.authority_id == "pilot-2026-01"
    assert result.operation == "EXPLORATORY_REAL_PILOT"
    assert result.digest == hashlib.sha256(canonical_bytes(payload)).hexdigest()
    with pytest.raises(TypeError):
        result.corpus["manifest_digest"] = "f" * 64
    with pytest.raises(TypeError):
        result.corpus["source_sha256s"][0] = "f" * 64
    with pytest.raises(TypeError, match="only be issued"):
        type(result)(**{field: getattr(result, field) for field in (
            "authority_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at",
            "status_ref", "operation", "denied_operations", "corpus", "queries", "runtime",
            "index", "limits", "handling", "digest",
        )})


def test_request_or_self_generated_digest_cannot_replace_independent_expected_digest():
    _, envelope, trust, expected = fixture()
    with pytest.raises(PilotAuthorityError, match="expected digest"):
        verify(envelope, trust, expected, digest="f" * 64)


def test_exact_scope_mismatch_is_rejected():
    _, envelope, trust, expected = fixture()
    expected["corpus"] = dict(expected["corpus"], manifest_digest="f" * 64)
    with pytest.raises(PilotAuthorityError, match="scope mismatch"):
        verify(envelope, trust, expected)


def test_inactive_or_missing_issuer_status_fails_closed():
    payload, envelope, trust, expected = fixture(status="REVOKED")
    with pytest.raises(PilotAuthorityError, match="currently active"):
        verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                               trust_snapshot=trust, now=NOW, expected_scope=expected)
    payload, envelope, trust, expected = fixture()
    trust = PilotTrustSnapshot(trust.trust_store, {})
    with pytest.raises(PilotAuthorityUnavailable, match="status is unavailable"):
        verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                               trust_snapshot=trust, now=NOW, expected_scope=expected)


def test_missing_production_verifier_is_unavailable():
    payload, envelope, trust, expected = fixture(verifier=False)
    with pytest.raises(PilotAuthorityUnavailable, match="verifier is unavailable"):
        verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                               trust_snapshot=trust, now=NOW, expected_scope=expected)


def test_expired_authority_is_rejected():
    payload, _, trust, expected = fixture()
    payload["expires_at"] = "2026-12-10T12:00:00Z"
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    with pytest.raises(PilotAuthorityError, match="expired"):
        verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                               trust_snapshot=trust, now=NOW, expected_scope=expected)


def test_unknown_fields_and_duplicate_keys_are_rejected():
    payload, envelope, trust, expected = fixture()
    payload["self_approved"] = True
    changed = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                               "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    with pytest.raises(PilotAuthorityError, match="payload fields"):
        verify(changed, trust, expected, digest=hashlib.sha256(canonical_bytes(payload)).hexdigest())
    duplicate = b'{"algorithm":"ECDSA_P256_SHA256","algorithm":"ECDSA_P256_SHA256"}'
    with pytest.raises(PilotAuthorityError, match="duplicate"):
        verify_pilot_authority(duplicate, expected_digest=DIGEST, trust_snapshot=trust,
                               now=NOW, expected_scope=expected)
