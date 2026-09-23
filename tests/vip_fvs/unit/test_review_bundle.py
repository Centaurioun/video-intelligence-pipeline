"""RED contract tests for the immutable real-source ReviewBundle."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from vip_fvs.review_bundle import ReviewBundle


ZERO = "0" * 64


def payload(**overrides):
    value = {
        "bundle_id": "bundle-1", "run_id": "run-1", "created_at": "2026-09-21T12:00:00Z",
        "review_status": "AWAITING_EDITORIAL_DECISION",
        "source": {"source_revision_id": "rev-1", "source_sha256": ZERO, "source_byte_count": 10,
                    "selected_stream_index": 0, "timebase": {"num": 1, "den": 1000},
                    "probe_artifact_ref": "probe-1", "probe_digest": ZERO},
        "authorization": {"discovery_policy_ref": "discover-1", "refinement_policy_ref": "refine-1",
                           "policy_digest": ZERO, "scope_digest": ZERO},
        "query": {"query_id": "query-1", "text": "target", "digest": ZERO},
        "generation": {"attempt_id": "attempt-1", "generation_id": "generation-1", "semantic_space_id": "space-1",
                        "model_identity": "model-1", "model_revision": "rev-a", "weights_digest": ZERO,
                        "processor_digest": ZERO, "index_ref": "index-1", "index_digest": ZERO, "input_digest": ZERO},
        "candidate": {"candidate_id": "candidate-1", "rank": 1, "score": 0.9, "evidence_class": "MATCHED",
                       "binding_eligible": False, "assertion_digest": ZERO,
                       "semantic_interval": {"start": 1.0, "end": 2.0, "time_domain": "semantic_seconds", "endpoint_semantics": "half_open"}},
        "refinement": {"refinement_id": "refinement-1", "status": "MEASURED", "source_revision_id": "rev-1",
                        "selected_stream_index": 0, "source_pts_interval": {"start": 40, "end": 80, "time_domain": "source_pts", "endpoint_semantics": "half_open"},
                        "timebase": {"num": 1, "den": 1000}, "attempt_id": "attempt-1", "evidence_artifact_ref": "evidence-1",
                        "evidence_digest": ZERO, "evidence_class": "MEASURED"},
        "presentation": {"display_only": True, "start_seconds": 0.04, "end_seconds": 0.08},
        "dependency_digest": ZERO, "decision": None,
    }
    value.update(overrides)
    return value


def test_create_emits_closed_five_field_record_and_awaits_editorial_decision():
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    record = bundle.to_record()
    assert set(record) == {"record_id", "record_type", "record_schema_version", "record_digest", "payload"}
    assert record["payload"]["review_status"] == "AWAITING_EDITORIAL_DECISION"
    assert record["payload"]["decision"] is None
    assert bundle.record_digest == record["record_digest"]


def test_record_digest_changes_for_any_retained_payload_field():
    original = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    changed = payload(); changed["presentation"]["start_seconds"] = 9.0
    replacement = ReviewBundle.create(changed, run_id="run-1", bundle_id="bundle-2", created_at="2026-09-21T12:00:00Z")
    assert replacement.record_digest != original.record_digest


@pytest.mark.parametrize("path", [
    ("source", "source_sha256"), ("source", "probe_digest"), ("authorization", "policy_digest"),
    ("query", "digest"), ("generation", "model_identity"), ("generation", "processor_digest"),
    ("generation", "index_digest"), ("candidate", "assertion_digest"), ("refinement", "evidence_digest"),
])
def test_dependency_digest_changes_for_each_load_bearing_dependency(path):
    original = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    changed = payload(); changed[path[0]][path[1]] = "1" * 64 if "digest" in path[1] or path[1].endswith("sha256") else "changed"
    replacement = ReviewBundle.create(changed, run_id="run-1", bundle_id="bundle-2", created_at="2026-09-21T12:00:00Z")
    assert replacement.dependency_digest != original.dependency_digest


def test_dependency_digest_excludes_locator_display_creation_and_host_metadata():
    original = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    changed = payload(); changed["presentation"]["start_seconds"] = 8.0; changed["created_at"] = "different"; changed["source"]["probe_artifact_ref"] = "other"
    replacement = ReviewBundle.create(changed, run_id="run-2", bundle_id="bundle-2", created_at="different")
    assert replacement.dependency_digest == original.dependency_digest


def test_dependency_change_never_reuses_sealed_bundle(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = tmp_path / "review-bundle.json"
    from vip_fvs.review_bundle import find_sealed_bundle, save_review_bundle
    save_review_bundle(bundle, path)
    assert find_sealed_bundle(tmp_path, bundle.dependency_digest).record_digest == bundle.record_digest
    assert find_sealed_bundle(tmp_path, "1" * 64) is None
