"""Generated-fixture acceptance for the explicit editorial handoff API."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.vip_fvs.unit.test_review_bundle import payload_with_e01_artifact
from vip_fvs import editorial_plan
from vip_fvs.real_plan import load_real_plan, save_real_plan
from vip_fvs.review_bundle import ReviewBundle, load_review_bundle, save_review_bundle


def test_fixture_plan_can_be_built_from_persisted_bundle_and_explicit_decision(tmp_path: Path):
    build = getattr(editorial_plan, "build_fixture_plan_from_review_bundle", None)
    assert callable(build), "fixture editorial handoff API is missing"

    payload = payload_with_e01_artifact(tmp_path)
    bundle = ReviewBundle.create(
        payload, run_id="fixture-run", bundle_id="fixture-bundle",
        created_at="2026-11-17T00:00:00Z",
    )
    bundle_path = save_review_bundle(bundle, tmp_path / "bundle.json")
    provenance_path = tmp_path / "fixture-provenance.json"
    provenance_path.write_text(json.dumps({
        "source_kind": "synthetic", "sha256": payload["source"]["source_sha256"],
        "generator": "gate3.fixturegen",
    }, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    refinement = bundle.payload["refinement"]
    decision_fixture = editorial_plan.editorial_decision(
        decision_id="fixture-decision-1", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:reviewer-1", refinement_id=refinement["refinement_id"],
        plan_revision=1, decision_class="ACCEPT",
        rationale="Explicit generated-fixture review input.", fixture_scope="SYNTHETIC_FIXTURE",
    )

    invalid_provenance_path = tmp_path / "invalid-provenance.json"
    invalid_provenance_path.write_text(json.dumps({
        "source_kind": "archive", "sha256": payload["source"]["source_sha256"],
        "generator": "not-a-fixture",
    }, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="FIXTURE_PROVENANCE_MISMATCH"):
        build(bundle_path, fixture_provenance_path=invalid_provenance_path,
              decision=decision_fixture, plan_id="fixture-plan-1", plan_revision=1)

    artifacts = build(
        bundle_path, fixture_provenance_path=provenance_path,
        decision=decision_fixture, plan_id="fixture-plan-1", plan_revision=1,
    )
    assert artifacts.plan.plan_scope == "SYNTHETIC_FIXTURE"
    assert artifacts.plan.export_eligible is False
    assert artifacts.plan.pinned_refinements[refinement["refinement_id"]]["evidence_class"] == "MEASURED"
    assert artifacts.plan.pinned_decisions[refinement["refinement_id"]].decision_id == "fixture-decision-1"
    assert bundle.payload["candidate"]["evidence_class"] == "MATCHED"
    assert bundle.payload["candidate"]["binding_eligible"] is False

    plan_path = save_real_plan(artifacts, tmp_path / "plan.json")
    reopened = load_real_plan(plan_path)
    assert reopened.plan_digest == artifacts.plan_digest
    assert reopened.plan.to_record() == artifacts.plan.to_record()
    assert load_review_bundle(bundle_path).record_digest == bundle.record_digest

    with pytest.raises(ValueError, match="FIXTURE_DECISION_REQUIRED"):
        build(bundle_path, fixture_provenance_path=provenance_path,
              decision=None, plan_id="fixture-plan-2", plan_revision=1)
    stale_decision = editorial_plan.editorial_decision(
        decision_id="fixture-decision-stale", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:reviewer-1", refinement_id="different-refinement",
        plan_revision=1, decision_class="ACCEPT", rationale="Stale fixture input.",
        fixture_scope="SYNTHETIC_FIXTURE",
    )
    with pytest.raises(ValueError, match="FIXTURE_DECISION_REFINEMENT_MISMATCH"):
        build(bundle_path, fixture_provenance_path=provenance_path,
              decision=stale_decision, plan_id="fixture-plan-2", plan_revision=1)

    stale_revision = editorial_plan.editorial_decision(
        decision_id="fixture-decision-stale-revision", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:reviewer-1", refinement_id=refinement["refinement_id"],
        plan_revision=2, decision_class="ACCEPT", rationale="Wrong revision fixture input.",
        fixture_scope="SYNTHETIC_FIXTURE",
    )
    with pytest.raises(ValueError, match="FIXTURE_DECISION_REVISION_MISMATCH"):
        build(bundle_path, fixture_provenance_path=provenance_path,
              decision=stale_revision, plan_id="fixture-plan-2", plan_revision=1)

    tampered_bundle_path = tmp_path / "tampered-bundle.json"
    tampered_record = json.loads(bundle_path.read_text(encoding="utf-8"))
    tampered_record["payload"]["query"]["text"] = "changed"
    tampered_bundle_path.write_text(
        json.dumps(tampered_record, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="record digest mismatch"):
        build(tampered_bundle_path, fixture_provenance_path=provenance_path,
              decision=decision_fixture, plan_id="fixture-plan-2", plan_revision=1)

    source_path = Path(refinement["request_identity"]["request"]["source_locator"])
    source_path.write_bytes(source_path.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="FIXTURE_BUNDLE_NOT_CURRENT_E01_VALIDATED"):
        build(bundle_path, fixture_provenance_path=provenance_path,
              decision=decision_fixture, plan_id="fixture-plan-2", plan_revision=1)

