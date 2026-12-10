"""Model-free R240 contract checks; these never admit actual-pilot artifacts."""
from __future__ import annotations

import hashlib
import pytest

import persistent_local_index.video_persistence as persistence
from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation, observed_pilot_artifact_identities,
    _verify_admitted_video_revision_snapshot,
)


def test_observed_artifact_identities_are_separate_and_output_bound():
    seal = {
        "generation_id": "a" * 64, "revision_id": "00000000-0000-4000-8000-000000000001",
        "immutable_manifest_sha256": "b" * 64, "logical_records_sha256": "c" * 64,
    }
    observed = observed_pilot_artifact_identities(
        runtime_identity="runtime-r240", space={"dimension": 2}, policy={"normalization": "l2"},
        declared_inventory=({"source_sha256": "d" * 64},),
        expected_coverage=({"window_fingerprint": "e" * 64},), seal=seal,
        artifact_inventory={"manifest": "f" * 64, "database": "1" * 64,
                     "vectors": "2" * 64, "seal": "3" * 64},
    )
    assert set(observed) == {
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    }
    assert len(set(observed.values())) == 3

    changed = observed_pilot_artifact_identities(
        runtime_identity="runtime-r240", space={"dimension": 2}, policy={"normalization": "l2"},
        declared_inventory=({"source_sha256": "d" * 64},),
        expected_coverage=({"window_fingerprint": "e" * 64},), seal=seal,
        artifact_inventory={"manifest": "f" * 64, "database": "1" * 64,
                     "vectors": "2" * 64, "seal": "4" * 64},
    )
    assert changed["observed_index_representation_sha256"] == observed["observed_index_representation_sha256"]
    assert changed["observed_inventory_coverage_sha256"] == observed["observed_inventory_coverage_sha256"]
    assert changed["execution_output_evidence_sha256"] != observed["execution_output_evidence_sha256"]
    # The observed index digest uses a plain persisted identity projection, not R239's domain.
    assert observed["observed_index_representation_sha256"] == hashlib.sha256(
        b'{"policy":{"normalization":"l2"},"runtime_identity":"runtime-r240","space":{"dimension":2}}'
    ).hexdigest()


def test_actual_pilot_commitment_reconciliation_keeps_authorization_and_output_distinct():
    authority = {
        "authorization_digest": "0" * 64,
        "authorization_ref": "test-only://r240/authority",
        "execution_identity_sha256": "1" * 64,
        "build_authority_sha256": "2" * 64,
        "runtime_representation_identity_sha256": "3" * 64,
        "source_window_authorization_sha256": "4" * 64,
        "output_evidence_sha256": "7" * 64,
    }
    observed = {
        "observed_index_representation_sha256": "5" * 64,
        "observed_inventory_coverage_sha256": "6" * 64,
        "execution_output_evidence_sha256": "7" * 64,
    }
    reconciled = persistence._reconcile_actual_pilot_output_commitments(authority, observed)
    assert set(reconciled) == {
        "runtime_representation_identity_sha256", "source_window_authorization_sha256",
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "output_evidence_sha256", "execution_output_evidence_sha256",
    }
    assert len(set(reconciled.values())) == 5
    assert reconciled["output_evidence_sha256"] == reconciled["execution_output_evidence_sha256"]
    with pytest.raises(ValueError, match="ACTUAL_PILOT_OUTPUT_EVIDENCE_MISMATCH"):
        persistence._reconcile_actual_pilot_output_commitments(
            authority, {**observed, "execution_output_evidence_sha256": "8" * 64},
        )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AUTHORITY_VERIFICATION_INVALID"):
        persistence._reconcile_actual_pilot_output_commitments(
            {**authority, "unexpected": "claim"}, observed,
        )


def test_actual_pilot_reader_accepts_writer_schema_then_rejects_signed_test_only_authority(tmp_path):
    """The shared receipt shape parses, but genuine test-only authority cannot admit it."""
    from test_eg2_candidate_identity import _signed_operational_fixture
    from vip_fvs import pilot_authority

    _record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture()
    generation_id = "a" * 64
    revision_id = "00000000-0000-4000-8000-000000000001"
    verified = pilot_authority.verify_operational_release_snapshot(proof)
    manifest = {
        "schema_id": "vip07.video-manifest.v1", "video_generation_id": generation_id,
        "video_revision_id": revision_id, "video_space_id": "e" * 64,
        "video_policy_id": "f" * 64, "space": {}, "policy": {},
        "generation": {name: "x" for name in persistence._GENERATION_FIELDS},
    }
    manifest["generation"].update({"schema_id": "vip07.video-generation.v1",
                                   "qualification_mode": "REAL_EG2"})
    seal = {
        "schema_id": "vip07.video-seal-receipt.v1", "generation_id": generation_id,
        "revision_id": revision_id, "space_id": "e" * 64, "policy_id": "f" * 64,
        "d01_fingerprint": "1" * 64, "declared_inventory_sha256": "2" * 64,
        "expected_coverage_sha256": "3" * 64, "immutable_manifest_sha256": "0" * 64,
        "logical_records_sha256": "4" * 64, "sqlite_file_sha256": "5" * 64,
        "vector_file_sha256": "6" * 64, "vector_dimension": 2, "vector_dtype": "<f4",
        "normalization_tolerance": 1e-6, "committed_window_count": 0,
        "committed_vector_bytes": 0, "coverage_state": "COMPLETE", "qualification_mode": "REAL_EG2",
    }
    seal["immutable_manifest_sha256"] = persistence._domain_sha(
        b"VIP07:VIDEO-MANIFEST:v1\x00", canonical_bytes(manifest)
    )
    # This synthetic receipt is only a schema probe. It is paired with a genuine
    # verifier-issued test-only proof, which must be rejected at the actual gate.
    receipt = {
        "schema_id": "vip07.actual-pilot-video-admission-receipt.v1",
        "generation_id": generation_id, "revision_id": revision_id,
        "operational_authorization": pilot_authority._plain_authority_value(verified),
        "runtime_representation_identity_sha256": "b" * 64,
        "source_window_authorization_sha256": "c" * 64,
        "output_evidence_sha256": "d" * 64,
        "observed_index_representation_sha256": "7" * 64,
        "observed_inventory_coverage_sha256": "8" * 64,
        "execution_output_evidence_sha256": "d" * 64,
        "artifact_inventory": {"manifest": "9" * 64, "database": "a" * 64,
                               "vectors": "b" * 64, "seal": "c" * 64},
        "seal_receipt_sha256": persistence._domain_sha(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_bytes(seal)
        ),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
    }
    assert set(receipt) == persistence._ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS
    receipt_bytes = canonical_bytes(receipt)
    trust = ActualPilotAdmissionTrustExpectation(
        generation_id, revision_id, persistence._actual_pilot_admission_receipt_sha256(receipt),
        proof, pilot_authority.verify_actual_pilot_operational_authority,
    )
    paths = persistence.video_revision_paths(tmp_path, generation_id, revision_id)
    with pytest.raises(ValueError, match="ACTUAL_PILOT_AUTHORITY_NO_LONGER_VALID"):
        _verify_admitted_video_revision_snapshot(
            paths, trust,
            {"manifest": canonical_bytes(manifest), "database": b"{}", "vectors": b"",
             "seal": canonical_bytes(seal), "admission": receipt_bytes},
            allow_actual_pilot=True,
        )
