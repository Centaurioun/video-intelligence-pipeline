"""RED contracts for immutable human editorial decisions."""
from __future__ import annotations

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from tests.vip_fvs.unit.test_review_bundle import payload
from tests.vip_fvs.unit.test_review_bundle import _legacy_v1_record
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest
from vip_fvs.review_bundle import (
    ReviewBundle, dependency_digest, record_digest, save_review_bundle,
)
from vip_fvs.human_decision import (
    create_human_decision,
    load_human_decision,
    save_human_decision,
)

ZERO = "0" * 64


def bundle(tmp_path: Path) -> ReviewBundle:
    value = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    save_review_bundle(value, tmp_path / "bundle.json")
    return value


def _e01_bound_v1_bundle(tmp_path: Path, *, mutate=None) -> tuple[ReviewBundle, Path]:
    """Build an actual current-E01 byte-bound refinement and a historical v1 bundle."""
    source = tmp_path / "source.mp4"
    source.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    record = refine(
        PtsTable(TimeBase(1, 25), (0, 13, 25, 38)), (0, 13),
        attempt_id="attempt-1", tool_identity={"name": "human-decision-test"},
        time_domain="source_pts", precision="source-pts", source_revision_id="rev-1",
        source_content_digest=source_digest, stream_index=0,
        container_path=str(source), selected_stream_index=0,
    )
    assert is_binding_eligible(record)
    evidence_path = tmp_path / "refinement.json"
    evidence_path.write_text(json.dumps(record, sort_keys=True, separators=(",", ":")))

    value = payload()
    value["source"]["source_sha256"] = source_digest
    value["source"]["source_byte_count"] = source.stat().st_size
    value["source"]["selected_stream_index"] = record["stream_index"]
    value["source"]["timebase"] = record["time_base"]
    value["refinement"].update({
        "source_revision_id": record["source_revision_id"],
        "selected_stream_index": record["stream_index"],
        "source_pts_interval": {"start": record["start_ticks"], "end": record["end_ticks"],
                                "time_domain": "source_pts", "endpoint_semantics": "half_open"},
        "timebase": record["time_base"], "attempt_id": record["attempt_id"],
        "refinement_id": record["refinement_id"],
        "evidence_artifact_ref": str(evidence_path),
        "evidence_digest": record["evidence_digest"],
    })
    value["refinement"]["evidence_class"] = "MEASURED"
    if mutate is not None:
        mutate(value, record, evidence_path)
    value["dependency_digest"] = dependency_digest(value)
    legacy = _legacy_v1_record()
    legacy["payload"] = value
    legacy["record_id"] = value["bundle_id"]
    legacy["record_digest"] = record_digest(legacy)
    return ReviewBundle.from_record(legacy), evidence_path


def test_historical_noncanonical_v1_is_readable_but_rejected_for_new_decision(tmp_path: Path):
    def noncanonical(value, _record, _evidence_path):
        value["source"]["timebase"] = {"num": 2, "den": 50}
        value["refinement"]["timebase"] = {"num": 2, "den": 50}

    historical, _ = _e01_bound_v1_bundle(tmp_path, mutate=noncanonical)
    assert historical.to_record()["record_schema_version"] == "vip_fvs.review_bundle.v1"
    assert historical.payload["source"]["timebase"] == {"num": 2, "den": 50}
    with pytest.raises(ValueError, match="E01|current|timebase|binding"):
        create_human_decision(bundle=historical, **decision_args(historical))


def test_historical_v1_source_refinement_mismatch_with_current_e01_is_rejected(tmp_path: Path):
    def mismatch(value, _record, _evidence_path):
        value["source"]["source_revision_id"] = "different-revision"
        value["refinement"]["source_revision_id"] = "different-revision"

    historical, _ = _e01_bound_v1_bundle(tmp_path, mutate=mismatch)
    with pytest.raises(ValueError, match="E01|current|source|refinement|binding"):
        create_human_decision(bundle=historical, **decision_args(historical))


def test_historical_v1_wrong_named_byte_source_digest_is_rejected(tmp_path: Path):
    def wrong_digest(value, record, evidence_path):
        wrong = "f" * 64
        record["source_content_digest"] = wrong
        for entry in record["validation_results"]:
            if entry.get("check") == "C2_named_byte_binding":
                entry["source_bytes_sha256"] = wrong
        record["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, record)
        evidence_path.write_text(json.dumps(record, sort_keys=True, separators=(",", ":")))
        value["source"]["source_sha256"] = wrong
        value["refinement"]["evidence_digest"] = record["evidence_digest"]

    historical, _ = _e01_bound_v1_bundle(tmp_path, mutate=wrong_digest)
    with pytest.raises(ValueError, match="E01|current|source|digest|binding"):
        create_human_decision(bundle=historical, **decision_args(historical))


def test_historical_v1_probe_only_artifact_is_rejected(tmp_path: Path):
    def probe_only(_value, _record, evidence_path):
        evidence_path.write_text(json.dumps({"source_sha256": "0" * 64, "probe_digest": "0" * 64}))

    historical, _ = _e01_bound_v1_bundle(tmp_path, mutate=probe_only)
    with pytest.raises(ValueError, match="E01|current|binding|refinement"):
        create_human_decision(bundle=historical, **decision_args(historical))


def test_canonical_historical_v1_requires_and_accepts_exact_current_e01_validation(tmp_path: Path):
    historical, _ = _e01_bound_v1_bundle(tmp_path)
    decision = create_human_decision(bundle=historical, **decision_args(historical))
    assert decision.payload["decision_class"] == "ACCEPT"
    assert decision.payload["evidence_class"] == "EDITORIAL_INFERENCE"
    assert historical.to_record()["record_schema_version"] == "vip_fvs.review_bundle.v1"


def test_historical_v1_is_not_resaved_or_mutated_by_decision_flow(tmp_path: Path):
    historical, _ = _e01_bound_v1_bundle(tmp_path)
    path = tmp_path / "historical-v1.json"
    raw = json.dumps(historical.to_record(), sort_keys=True, separators=(",", ":")).encode() + b"\n"
    path.write_bytes(raw)
    before = path.read_bytes()
    decision = create_human_decision(bundle=historical, **decision_args(historical))
    save_human_decision(decision, tmp_path / "decision.json")
    with pytest.raises(ValueError, match="v1|republished"):
        save_review_bundle(historical, path)
    assert path.read_bytes() == before


def test_v2_decision_path_remains_unchanged(tmp_path: Path):
    current = bundle(tmp_path)
    decision = create_human_decision(bundle=current, **decision_args(current))
    assert decision.payload["decision_class"] == "ACCEPT"
    assert decision.payload["plan_action"] == "BUILD_REAL_PLAN"
    assert decision.payload["evidence_class"] == "EDITORIAL_INFERENCE"


def decision_args(value: ReviewBundle, **overrides):
    result = {
        "decision_id": "decision-1", "principal_kind": "human", "principal_ref": "human:editor-1",
        "decision_class": "ACCEPT", "rationale": "The reviewed refinement is suitable for planning.",
        "target_plan_revision": 1, "requested_modification": None, "accepted_sub_interval_ref": None,
    }
    result.update(overrides)
    return result


def test_exact_classes_principal_rationale_and_pins(tmp_path: Path):
    b = bundle(tmp_path)
    d = create_human_decision(bundle=b, **decision_args(b))
    record = d.to_record()
    assert set(record) == {"record_id", "record_type", "record_schema_version", "record_digest", "payload"}
    p = record["payload"]
    assert p["decision_class"] == "ACCEPT"
    assert p["principal_kind"] == "human" and p["principal_ref"] == "human:editor-1"
    assert p["rationale"]
    assert p["bundle_record_digest"] == b.record_digest
    assert p["bundle_dependency_digest"] == b.dependency_digest
    assert p["refinement_id"] == b.payload["refinement"]["refinement_id"]
    assert p["refinement_evidence_digest"] == b.payload["refinement"]["evidence_digest"]
    assert p["source_revision_id"] == b.payload["source"]["source_revision_id"]
    assert p["source_sha256"] == b.payload["source"]["source_sha256"]
    assert p["evidence_class"] == "EDITORIAL_INFERENCE"


@pytest.mark.parametrize("decision_class", ["DEFER", "", "MODEL_ACCEPT"])
def test_only_accept_reject_modify_are_admitted(tmp_path: Path, decision_class: str):
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=bundle(tmp_path), **decision_args(bundle(tmp_path), decision_class=decision_class))


@pytest.mark.parametrize("principal_kind", ["model", "tool", "SYNTHETIC_HUMAN"])
def test_model_or_synthetic_principal_is_rejected(tmp_path: Path, principal_kind: str):
    b = bundle(tmp_path)
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **decision_args(b, principal_kind=principal_kind))
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **decision_args(b, principal_ref="fixture:editor"))


@pytest.mark.parametrize("rationale", ["", "   ", "\t\n"])
def test_empty_rationale_is_rejected(tmp_path: Path, rationale: str):
    b = bundle(tmp_path)
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **decision_args(b, rationale=rationale))


def test_modify_requires_request_and_reject_is_planless(tmp_path: Path):
    b = bundle(tmp_path)
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **decision_args(b, decision_class="MODIFY"))
    modify = create_human_decision(bundle=b, **decision_args(b, decision_class="MODIFY", requested_modification="Review the endpoint.") )
    reject = create_human_decision(bundle=b, **decision_args(b, decision_class="REJECT"))
    assert modify.to_record()["payload"]["plan_action"] == "NONE"
    assert modify.to_record()["payload"]["disposition"] == "MODIFICATION_REQUESTED"
    assert reject.to_record()["payload"]["plan_action"] == "NONE"
    assert reject.to_record()["payload"]["disposition"] == "REJECTED"


def test_accept_is_plan_action_only_and_bundle_stays_awaiting(tmp_path: Path):
    b = bundle(tmp_path)
    d = create_human_decision(bundle=b, **decision_args(b))
    assert d.to_record()["payload"]["plan_action"] == "BUILD_REAL_PLAN"
    assert b.to_record()["payload"]["review_status"] == "AWAITING_EDITORIAL_DECISION"
    assert b.to_record()["payload"]["decision"] is None


@pytest.mark.parametrize("field", ["refinement_id", "refinement_evidence_digest", "source_revision_id", "source_sha256"])
def test_dependency_pin_substitution_is_rejected(tmp_path: Path, field: str):
    b = bundle(tmp_path)
    value = decision_args(b)
    value[field] = "different" if field in {"refinement_id", "source_revision_id"} else "1" * 64
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **value)


@pytest.mark.parametrize("revision", [0, -1, True, False, "1"])
def test_target_plan_revision_must_be_positive_integer(tmp_path: Path, revision):
    b = bundle(tmp_path)
    with pytest.raises((ValueError, TypeError)):
        create_human_decision(bundle=b, **decision_args(b, target_plan_revision=revision))


def test_persistence_is_immutable_and_readback_validates_pins(tmp_path: Path):
    b = bundle(tmp_path)
    d = create_human_decision(bundle=b, **decision_args(b))
    path = save_human_decision(d, tmp_path / "decision.json")
    loaded = load_human_decision(path, bundle_path=tmp_path / "bundle.json")
    assert loaded.record_digest == d.record_digest
    assert loaded.to_record() == d.to_record()
    with pytest.raises(ValueError):
        save_human_decision(create_human_decision(bundle=b, **decision_args(b, rationale="changed")), path)


def test_accepted_sub_interval_must_be_the_reviewed_refinement(tmp_path: Path):
    b = bundle(tmp_path)
    reviewed = b.payload["refinement"]["refinement_id"]
    accepted = create_human_decision(
        bundle=b, **decision_args(b, accepted_sub_interval_ref=reviewed)
    )
    assert accepted.payload["accepted_sub_interval_ref"] == reviewed
    for unreviewed in ("source_pts:40-80", "semantic_seconds:1.0-2.0", "refinement:other"):
        with pytest.raises(ValueError, match="reviewed refinement"):
            create_human_decision(
                bundle=b, **decision_args(b, accepted_sub_interval_ref=unreviewed)
            )


def test_changed_decision_is_new_artifact_with_explicit_supersession(tmp_path: Path):
    b = bundle(tmp_path)
    original = create_human_decision(bundle=b, **decision_args(b))
    original_path = save_human_decision(original, tmp_path / "decision-v1.json")
    changed = create_human_decision(
        bundle=b,
        **decision_args(
            b,
            decision_id="decision-2",
            rationale="A revised human disposition is required.",
            supersedes=original.record_digest,
        ),
    )
    changed_path = save_human_decision(changed, tmp_path / "decision-v2.json")
    assert changed.record_digest != original.record_digest
    assert changed.payload["supersedes"] == original.record_digest
    assert load_human_decision(original_path).to_record() == original.to_record()
    assert load_human_decision(changed_path).to_record() == changed.to_record()


def test_new_path_supersession_must_resolve_same_lineage_prior(tmp_path: Path):
    b = bundle(tmp_path)
    original = create_human_decision(bundle=b, **decision_args(b))
    save_human_decision(original, tmp_path / "decision-v1.json")

    missing = create_human_decision(
        bundle=b,
        **decision_args(b, decision_id="decision-missing", supersedes="0" * 64),
    )
    with pytest.raises(ValueError, match="superseded decision"):
        save_human_decision(missing, tmp_path / "decision-v2.json")

    other_bundle = ReviewBundle.create(
        b.payload, run_id="run-2", bundle_id="bundle-2", created_at="2026-09-21T12:01:00Z"
    )
    other = create_human_decision(
        bundle=other_bundle,
        **decision_args(other_bundle, decision_id="decision-other", supersedes=original.record_digest),
    )
    with pytest.raises(ValueError, match="superseded decision"):
        save_human_decision(other, tmp_path / "decision-v3.json")


def test_concurrent_publishers_cannot_clobber_sealed_decision(tmp_path: Path, monkeypatch):
    b = bundle(tmp_path)
    path = tmp_path / "decision.json"
    decisions = [
        create_human_decision(bundle=b, **decision_args(b, decision_id=f"decision-{i}", rationale=f"Rationale {i}."))
        for i in range(2)
    ]

    import vip_fvs.human_decision as module
    original_link = module.os.link
    entered = []
    import threading
    rendezvous = threading.Barrier(2)

    def synchronized_link(*args, **kwargs):
        entered.append(True)
        rendezvous.wait(timeout=5)
        return original_link(*args, **kwargs)

    monkeypatch.setattr(module.os, "link", synchronized_link)
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda value: _save_capturing(value, path), decisions))

    assert len(entered) == 2
    assert sorted(outcomes) == ["error", "ok"]
    assert load_human_decision(path).record_digest in {d.record_digest for d in decisions}


def _save_capturing(decision, path):
    try:
        save_human_decision(decision, path)
    except ValueError:
        return "error"
    return "ok"


def test_replacing_existing_path_requires_supersession_link(tmp_path: Path):
    b = bundle(tmp_path)
    path = tmp_path / "decision.json"
    original = create_human_decision(bundle=b, **decision_args(b))
    save_human_decision(original, path)
    changed = create_human_decision(bundle=b, **decision_args(b, rationale="changed"))
    with pytest.raises(ValueError, match="explicitly supersede"):
        save_human_decision(changed, path)
