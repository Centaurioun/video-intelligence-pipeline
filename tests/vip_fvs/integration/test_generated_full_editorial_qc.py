"""Generated-only ReviewBundle v4 to fixture editorial/preview/QC/receipt path."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import pytest

from tests.vip_fvs.integration.test_local_preview_real_tools_generated import (
    FFMPEG, FFPROBE, _authorization, _generated_selection,
)
from vip_fvs.editorial_plan import editorial_decision, build_fixture_plan_from_review_bundle
from vip_fvs.local_preview import LocalPreviewAdapter
from vip_fvs.real_plan import load_real_plan, save_real_plan
from vip_fvs.real_preview_qc import TechnicalQC
from vip_fvs.real_preview_receipt import build_fixture_preview_receipt, save_fixture_preview_receipt
from vip_fvs.real_preview_verifier import verify_preview
from vip_fvs.review_bundle import ReviewBundle, load_review_bundle, save_review_bundle


def test_generated_v4_bundle_reaches_fixture_plan_preview_qc_and_receipt(tmp_path: Path):
    selection, source = _generated_selection(tmp_path, "v4-generated", "rev-v4-generated", target_revision=1)
    payload = selection.bundle.payload
    payload["candidate"]["semantic_interval"] = None
    payload["candidate_provenance"] = {
        "schema_id": "vip_fvs.candidate_provenance.point.v1", "location_kind": "POINT",
        "location": {"domain": "source_pts", "pts": 0,
                     "timebase": {"numerator": 1, "denominator": 1000}},
        "candidate_assertion_ref": payload["candidate"]["candidate_id"],
        "candidate_digest": payload["candidate"]["assertion_digest"],
        "source_revision_id": payload["source"]["source_revision_id"],
        "source_sha256": payload["source"]["source_sha256"],
        "stream_index": payload["source"]["selected_stream_index"],
        "query_digest": payload["query"]["digest"],
        "generation_id": payload["generation"]["generation_id"],
        "model_id": payload["generation"]["model_identity"],
        "index_generation_id": payload["generation"]["index_ref"],
        "evidence_class": "MATCHED", "binding_eligible": False,
    }
    payload["dependency_digest"] = "0" * 64
    bundle = ReviewBundle.create(payload, run_id="v4-generated-run", bundle_id="v4-generated-bundle",
                                 created_at="2026-11-18T00:00:00Z")
    bundle_path = save_review_bundle(bundle, tmp_path / "bundle.json")
    reopened = load_review_bundle(bundle_path)
    assert reopened.payload["candidate"]["semantic_interval"] is None
    assert reopened.payload["candidate_provenance"]["location"]["pts"] == 0

    provenance_path = tmp_path / "fixture-provenance.json"
    provenance_path.write_text(json.dumps({"source_kind": "synthetic", "sha256": bundle.payload["source"]["source_sha256"],
        "generator": "gate3.generated-testsrc"}, sort_keys=True, separators=(",", ":")) + "\n")
    refinement = bundle.payload["refinement"]
    decision = editorial_decision(decision_id="v4-fixture-decision", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:synthetic-reviewer", refinement_id=refinement["refinement_id"], plan_revision=1,
        decision_class="ACCEPT", rationale="Explicit synthetic fixture input.", fixture_scope="SYNTHETIC_FIXTURE")
    artifacts = build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=provenance_path,
        decision=decision, plan_id="v4-fixture-plan", plan_revision=1)
    interval = refinement["source_pts_interval"]
    assert interval == {"start": 40, "end": 80, "time_domain": "source_pts", "endpoint_semantics": "half_open"}
    assert artifacts.plan.pinned_refinements[refinement["refinement_id"]]["source_pts_interval"] == interval
    assert artifacts.plan.export_eligible is False
    rejected = editorial_decision(decision_id="v4-fixture-rejected", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:synthetic-reviewer", refinement_id=refinement["refinement_id"], plan_revision=1,
        decision_class="REJECT", rationale="Negative fixture case.", fixture_scope="SYNTHETIC_FIXTURE")
    with pytest.raises(ValueError, match="FIXTURE_DECISION_CLASS_INVALID"):
        build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=provenance_path,
            decision=rejected, plan_id="v4-rejected-plan", plan_revision=1)

    plan_path = save_real_plan(artifacts, tmp_path / "plan.json")
    assert load_real_plan(plan_path).plan_digest == artifacts.plan_digest
    output_root = tmp_path / "preview-output"
    auth = _authorization(artifacts, source, output_root)
    preview = LocalPreviewAdapter().render_preview(artifacts, authorization=auth, source_path=source,
        output_root=output_root, ffprobe_executable=FFPROBE, ffmpeg_executable=FFMPEG,
        producer_attempt_id="v4-preview-producer")
    verification = verify_preview(preview, source_path=source, attempt_id="v4-preview-attempt",
        plan_artifacts=artifacts, authorization=auth, strict_artifact_digests=True,
        probe_runner=subprocess.run, source_probe_runner=subprocess.run)
    qc = TechnicalQC.evaluate(verification, attempt_id="v4-preview-attempt")
    verifier_path, qc_path = output_root / "verifier.json", output_root / "technical-qc.json"
    verifier_path.write_text(json.dumps(verification.to_record(), sort_keys=True, separators=(",", ":")) + "\n")
    qc_path.write_text(json.dumps(qc.to_record(), sort_keys=True, separators=(",", ":")) + "\n")
    receipt = build_fixture_preview_receipt(plan_artifacts=artifacts, authorization=auth, preview=preview,
        verifier=verification.to_record(), technical_qc=qc.to_record(), run_id="v4-generated-run",
        attempt_id="v4-preview-attempt", plan_ref=str(plan_path), verifier_ref=str(verifier_path),
        technical_qc_ref=str(qc_path))
    receipt_path = save_fixture_preview_receipt(receipt, output_root / "receipt.json", authorized_output_root=output_root)
    assert receipt_path.is_file() and verification.status == qc.status == "PASS"
    assert receipt.record["production_eligible"] is False and receipt.record["export_eligible"] is False
    assert reopened.payload["candidate"]["evidence_class"] == "MATCHED"
    assert reopened.payload["candidate"]["binding_eligible"] is False
    preview.output_path.write_bytes(preview.output_path.read_bytes() + b"tampered")
    with pytest.raises(ValueError):
        verify_preview(preview, source_path=source, attempt_id="v4-preview-attempt", plan_artifacts=artifacts,
            authorization=auth, strict_artifact_digests=True, probe_runner=subprocess.run,
            source_probe_runner=subprocess.run)
