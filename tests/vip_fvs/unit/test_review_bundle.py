"""RED contract tests for the immutable real-source ReviewBundle."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from vip_fvs.review_bundle import (ReviewBundle, _dependency_projection,
                                   _sha, _timebase, dependency_digest,
                                   record_digest)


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


@pytest.mark.parametrize("field", ["source", "refinement"])
def test_v2_create_rejects_noncanonical_timebase_numerator(field):
    value = payload()
    value["source"]["timebase"] = {"num": 2, "den": 50}
    value["refinement"]["timebase"] = {"num": 2, "den": 50}
    assert value[field]["timebase"] == {"num": 2, "den": 50}
    with pytest.raises(ValueError, match="timebase.*num|canonical"):
        ReviewBundle.create(value, run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")


def test_v2_create_rejects_mismatched_source_and_refinement_timebases():
    value = payload()
    value["source"]["timebase"] = {"num": 1, "den": 25}
    value["refinement"]["timebase"] = {"num": 1, "den": 50}
    with pytest.raises(ValueError, match="timebase|identity"):
        ReviewBundle.create(value, run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")


@pytest.mark.parametrize("denominator", [0, True, 1.5])
def test_v2_create_rejects_invalid_timebase_denominator(denominator):
    value = payload()
    value["source"]["timebase"] = {"num": 1, "den": denominator}
    value["refinement"]["timebase"] = {"num": 1, "den": denominator}
    with pytest.raises(ValueError, match="timebase.den"):
        ReviewBundle.create(value, run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")


def test_generic_timebase_shape_helper_keeps_accepting_exact_positive_rationals():
    assert _timebase({"num": 2, "den": 50}, "timebase") is None


@pytest.mark.parametrize("field", ["source", "refinement"])
def test_dependency_digest_changes_when_timebase_denominator_changes(field):
    original = payload()
    changed = payload()
    original[field]["timebase"] = {"num": 1, "den": 25}
    changed[field]["timebase"] = {"num": 1, "den": 50}
    other = "refinement" if field == "source" else "source"
    original[other]["timebase"] = original[field]["timebase"].copy()
    changed[other]["timebase"] = changed[field]["timebase"].copy()
    assert _sha(_dependency_projection(original)) != _sha(_dependency_projection(changed))


@pytest.mark.parametrize("field", ["source", "refinement"])
def test_dependency_projection_commits_each_timebase_independently(field):
    original = payload()
    original["source"]["timebase"] = {"num": 1, "den": 25}
    original["refinement"]["timebase"] = {"num": 1, "den": 25}
    changed = copy.deepcopy(original)
    changed[field]["timebase"] = {"num": 1, "den": 50}
    assert _sha(_dependency_projection(original)) != _sha(_dependency_projection(changed))


def test_dependency_digest_does_not_normalize_equivalent_looking_rationals():
    canonical = payload()
    unreduced = payload()
    canonical["source"]["timebase"] = {"num": 1, "den": 25}
    canonical["refinement"]["timebase"] = {"num": 1, "den": 25}
    unreduced["source"]["timebase"] = {"num": 2, "den": 50}
    unreduced["refinement"]["timebase"] = {"num": 2, "den": 50}
    assert _sha(_dependency_projection(canonical)) != _sha(_dependency_projection(unreduced))


def test_review_bundle_schema_dispatch_keeps_v1_readable_and_v2_contextual():
    schema_path = Path(__file__).resolve().parents[3] / "schemas/vip_fvs/review_bundle.json"
    schema = json.loads(schema_path.read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    v1 = _legacy_v1_record()
    v1["payload"]["source"]["timebase"] = {"num": 2, "den": 50}
    v1["payload"]["refinement"]["timebase"] = {"num": 2, "den": 50}
    v1["payload"]["dependency_digest"] = dependency_digest(v1["payload"])
    v1["record_digest"] = record_digest(v1)
    assert validator.is_valid(v1)
    assert ReviewBundle.from_record(v1).to_record() == v1

    v2 = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z").to_record()
    assert v2["record_schema_version"] == "vip_fvs.review_bundle.v2"
    assert validator.is_valid(v2)
    noncanonical = copy.deepcopy(v2)
    noncanonical["payload"]["source"]["timebase"] = {"num": 2, "den": 50}
    assert not validator.is_valid(noncanonical)


def _legacy_v1_record():
    value = payload()
    value["dependency_digest"] = dependency_digest(value)
    record = {
        "record_id": "bundle-1",
        "record_type": "vip_fvs.review_bundle",
        "record_schema_version": "vip_fvs.review_bundle.v1",
        "record_digest": "",
        "payload": value,
    }
    record["record_digest"] = record_digest(record)
    return record


def test_dependency_change_never_reuses_sealed_bundle(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = tmp_path / "review-bundle.json"
    from vip_fvs.review_bundle import find_sealed_bundle, save_review_bundle
    save_review_bundle(bundle, path)
    assert find_sealed_bundle(tmp_path, bundle.dependency_digest).record_digest == bundle.record_digest
    assert find_sealed_bundle(tmp_path, "1" * 64) is None
