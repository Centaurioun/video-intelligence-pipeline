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
    PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN,
    SIGNATURE_DOMAIN_PREFIX,
    _RUN_BUDGETS,
    verify_pilot_authority,
    verify_pilot_build_authority,
    verify_pilot_retrieval_authority,
)
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

NOW = "2026-12-10T12:00:00Z"
KEY = b"synthetic-test-key"
DIGEST = "a" * 64


@pytest.fixture(autouse=True)
def isolate_process_budget_registry():
    _RUN_BUDGETS.clear()
    yield
    _RUN_BUDGETS.clear()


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
            "index", "limits", "handling", "digest", "run_budget",
        )})


class AcceptPhaseTestSignature:
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        assert public_key == KEY
        assert message.startswith(PILOT_PHASE_SIGNATURE_DOMAIN)
        assert signature == b"synthetic-signature"
        return True


def phase_fixture(phase, build_digest=None):
    fingerprint = fingerprint_public_key(KEY)
    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION, "phase": phase,
        "authority_id": f"phase-{phase.lower()}", "issuer_ref": "test-issuer",
        "issuer_fingerprint": fingerprint, "issued_at": "2026-12-10T11:00:00Z",
        "expires_at": "2026-12-10T13:00:00Z", "status_ref": "issuer-status-7",
        "operation": f"PILOT_{phase}", "corpus": {"assets": [{"source_sha256": "1" * 64,
            "source_revision_id": "r1", "authorization_ref": "synthetic-auth"}],
            "declared_inventory_sha256": "9" * 64, "rights_evidence_digest": "a" * 64},
        "sampling": {"window_construction_id": "synthetic-window-v1",
                     "sampling_policy_id": "synthetic-v1", "sampling_policy_version": 1},
        "representation": {"profile_fingerprint": "2" * 64,
                            "technical_identity_sha256": "e" * 64},
        "planned_index": {"identity": {"generation_id": "3" * 64, "revision_id": "r1",
            "space_id": "b" * 64, "policy_id": "c" * 64,
            "declared_inventory_sha256": "9" * 64, "expected_coverage_sha256": "d" * 64},
            "window_fingerprints": ["4" * 64]},
        "queries": {"query_sha256": "5" * 64},
        "limits": {"max_assets": 1, "max_windows": 1, "max_queries": 1,
                   "max_runtime_seconds": 30},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-reviewer"]},
    }
    if phase == "RETRIEVAL":
        payload.update({"build_authority_sha256": build_digest or "6" * 64,
                        "pilot_admission_receipt_sha256": "7" * 64,
                        "artifact_inventory": {"manifest": "8" * 64, "database": "8" * 64,
                                               "vectors": "8" * 64, "seal": "8" * 64},
                        "sealed_index": {**payload["planned_index"]["identity"],
                                         "immutable_manifest_sha256": "e" * 64}})
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    store = TrustStore({"test-issuer": TrustAnchor("test-issuer", fingerprint, KEY)}, AcceptPhaseTestSignature())
    trust = PilotTrustSnapshot(store, {"test-issuer": IssuerStatus("test-issuer", fingerprint,
                                "issuer-status-7", "ACTIVE", NOW)})
    return payload, envelope, trust


def test_phase_build_authority_excludes_future_artifact_commitments():
    payload, envelope, trust = phase_fixture("BUILD")
    digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    authority = verify_pilot_build_authority(envelope, expected_digest=digest, trust_snapshot=trust,
                                             now=NOW, expected_payload=payload)
    assert authority.digest == digest
    altered = dict(payload, planned_index={**payload["planned_index"], "seal_sha256": "9" * 64})
    altered_envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": altered,
                                        "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    with pytest.raises(PilotAuthorityError, match="future artifacts|fields are not closed"):
        verify_pilot_build_authority(altered_envelope,
            expected_digest=hashlib.sha256(canonical_bytes(altered)).hexdigest(),
            trust_snapshot=trust, now=NOW, expected_payload=altered)


def test_phase_retrieval_authority_binds_build_and_cannot_widen_scope():
    build_payload, build_envelope, trust = phase_fixture("BUILD")
    build_digest = hashlib.sha256(canonical_bytes(build_payload)).hexdigest()
    build = verify_pilot_build_authority(build_envelope, expected_digest=build_digest,
                                         trust_snapshot=trust, now=NOW, expected_payload=build_payload)
    payload, envelope, trust = phase_fixture("RETRIEVAL", build.digest)
    digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    retrieval = verify_pilot_retrieval_authority(envelope, expected_digest=digest, trust_snapshot=trust,
        now=NOW, expected_payload=payload, build_authority=build)
    assert retrieval.build_authority_sha256 == build.digest
    widened = dict(payload, limits={**payload["limits"], "max_assets": 2})
    widened_envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": widened,
        "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    with pytest.raises(PilotAuthorityError, match="widens or changes build scope"):
        verify_pilot_retrieval_authority(widened_envelope,
            expected_digest=hashlib.sha256(canonical_bytes(widened)).hexdigest(), trust_snapshot=trust,
            now=NOW, expected_payload=widened, build_authority=build)


def test_request_or_self_generated_digest_cannot_replace_independent_expected_digest():
    _, envelope, trust, expected = fixture()
    with pytest.raises(PilotAuthorityError, match="expected digest"):
        verify(envelope, trust, expected, digest="f" * 64)


def test_exact_scope_mismatch_is_rejected():
    _, envelope, trust, expected = fixture()
    expected["corpus"] = dict(expected["corpus"], manifest_digest="f" * 64)
    with pytest.raises(PilotAuthorityError, match="scope mismatch"):
        verify(envelope, trust, expected)


def test_corpus_allowlist_larger_than_signed_asset_ceiling_is_rejected():
    payload, envelope, trust, expected = fixture()
    payload["limits"]["max_assets"] = 1
    payload["corpus"]["source_sha256s"].append("f" * 64)
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    expected = {key: payload[key] for key in ("corpus", "queries", "runtime", "index")}
    with pytest.raises(PilotAuthorityError, match="max_assets"):
        verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                               trust_snapshot=trust, now=NOW, expected_scope=expected)


def test_asset_ceiling_counts_canonical_source_revision_pairs():
    payload, _envelope, trust, _expected = fixture()
    payload["limits"]["max_assets"] = 1
    envelope = canonical_bytes({"algorithm": "ECDSA_P256_SHA256", "payload": payload,
                                "signature": base64.b64encode(b"synthetic-signature").decode("ascii")})
    expected = {key: payload[key] for key in ("corpus", "queries", "runtime", "index")}
    authority = verify_pilot_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
        trust_snapshot=trust, now=NOW, expected_scope=expected,
    )
    with pytest.raises(ValueError, match="ASSET_SCOPE_EXCEEDED"):
        authority.run_budget.bind_assets((
            ("5" * 64, "source-revision-1"),
            ("5" * 64, "source-revision-2"),
        ))
    assert authority.run_budget.snapshot().asset_count == 0
    assert authority.run_budget.snapshot().refusal_count == 1


def test_verified_authority_owns_one_nonresettable_run_budget(monkeypatch):
    import vip_fvs.pilot_authority as pilot_authority

    monkeypatch.setattr(pilot_authority.time, "monotonic_ns", lambda: 100)
    payload, envelope, trust, expected = fixture()
    authority = verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                                       trust_snapshot=trust, now=NOW, expected_scope=expected)
    budget = authority.run_budget
    assert budget.authority_id == authority.authority_id
    assert budget.authority_sha256 == authority.digest
    assert budget.limits == authority.limits
    assert budget.started_monotonic_ns == 100
    budget.bind_assets((("5" * 64, "synthetic-source-revision-0"),))
    assert budget.snapshot().asset_count == 1
    budget.reserve_query(authority.queries["query_sha256"])
    budget.finish_query()
    assert budget.snapshot().query_invocations == 1
    reverified = verify_pilot_authority(
        envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
        trust_snapshot=trust, now=NOW, expected_scope=expected,
    )
    assert reverified.run_budget is budget
    assert reverified.run_budget.snapshot().query_invocations == 1
    with pytest.raises(ValueError, match="ASSETS_ALREADY_BOUND"):
        budget.bind_assets((("5" * 64, "different-revision"),))
    with pytest.raises(ValueError, match="QUERY_SCOPE_EXCEEDED"):
        budget.reserve_query("f" * 64)
    assert budget.snapshot().query_invocations == 1


def test_budget_atomically_reserves_only_one_final_query_unit(monkeypatch):
    import threading
    import vip_fvs.pilot_authority as pilot_authority

    monkeypatch.setattr(pilot_authority.time, "monotonic_ns", lambda: 100)
    payload, envelope, trust, expected = fixture()
    authority = verify_pilot_authority(envelope, expected_digest=hashlib.sha256(canonical_bytes(payload)).hexdigest(),
                                       trust_snapshot=trust, now=NOW, expected_scope=expected)
    budget = authority.run_budget
    budget.bind_assets((("5" * 64, "synthetic-source-revision-0"),))
    for _ in range(2):
        budget.reserve_query(authority.queries["query_sha256"])
        budget.finish_query()
    barrier = threading.Barrier(3)
    outcomes = []

    def reserve():
        barrier.wait()
        try:
            budget.reserve_query(authority.queries["query_sha256"])
            outcomes.append("reserved")
            budget.finish_query()
        except ValueError:
            outcomes.append("refused")

    workers = [threading.Thread(target=reserve) for _ in range(2)]
    for worker in workers:
        worker.start()
    barrier.wait()
    for worker in workers:
        worker.join()
    assert outcomes.count("reserved") == 1
    assert outcomes.count("refused") == 1
    assert budget.snapshot().query_invocations == 3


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
