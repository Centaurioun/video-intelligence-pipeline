"""Model-free R240 contract checks; these never admit actual-pilot artifacts."""
from __future__ import annotations

import hashlib

from persistent_local_index.video_persistence import observed_pilot_artifact_identities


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
