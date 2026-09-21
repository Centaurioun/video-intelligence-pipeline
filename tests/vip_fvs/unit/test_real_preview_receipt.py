import json
from pathlib import Path

import pytest
from types import SimpleNamespace

from vip_fvs.real_preview_receipt import (RealPreviewReceipt, build_real_preview_receipt,
                                          load_real_preview_receipt, save_real_preview_receipt)


def valid_record():
    d = "a" * 64
    return {
        "schema": "vip_fvs.real_preview_receipt.v1", "receipt_id": "preview-receipt:a", "run_id": "run:a", "attempt_id": "attempt:a",
        "status": "SUCCEEDED", "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {"source_revision_id": "revision:a", "source_sha256": d, "source_byte_count": 10, "selected_stream_index": 0, "timebase": {"num": 1, "den": 1000}},
        "lifecycle": {"review_bundle_ref": "bundle:a", "review_bundle_digest": d, "review_bundle_dependency_digest": d, "decision_ref": "decision:a", "decision_digest": d, "plan_ref": "plan:a", "plan_digest": d, "placement_digest": d, "mapping_digest": d},
        "authorization": {"authorization_id": "auth:a", "authorization_digest": d, "policy_identity": "policy:preview", "scope": "NON_PRODUCTION_PREVIEW"},
        "preview": {"output_ref": "preview.mp4", "output_sha256": d, "output_byte_count": 12, "source_sha256_before": d, "source_sha256_after": d, "source_byte_count_before": 10, "source_byte_count_after": 10, "source_start_pts": 0, "source_end_pts": 1000, "preview_digest": d},
        "verifier": {"status": "PASS", "attempt_id": "attempt:a", "digest": d, "artifact_ref": "verifier.json", "evidence_class": "MEASURED"}, "technical_qc": {"status": "PASS", "attempt_id": "attempt:a", "digest": d, "artifact_ref": "technical-qc.json", "evidence_class": "MEASURED"},
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False, "export_eligible": False, "NOT_OBSERVED": ["visual inspection", "audio inspection", "production export"],
    }


def test_preview_receipt_is_distinct_digest_sealed_and_idempotent(tmp_path: Path):
    receipt = RealPreviewReceipt.create(valid_record())
    path = save_real_preview_receipt(receipt, tmp_path / "preview-receipt.json")
    assert load_real_preview_receipt(path).record_digest == receipt.record_digest
    assert save_real_preview_receipt(receipt, path) == path
    assert json.loads(path.read_text())["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"


def test_preview_receipt_rejects_mutation_and_non_preview_claims(tmp_path: Path):
    receipt = RealPreviewReceipt.create(valid_record())
    path = save_real_preview_receipt(receipt, tmp_path / "preview.json")
    path.write_text(path.read_text().replace("SUCCEEDED", "FAILED"))
    with pytest.raises(ValueError):
        load_real_preview_receipt(path)
    for field in ("gate3_receipt", "M3", "synthetic", "synthetic_suite", "visual_claim", "audio_claim"):
        bad = valid_record(); bad["preview"][field] = "PASS"
        with pytest.raises(ValueError):
            RealPreviewReceipt.create(bad)


def test_preview_receipt_is_closed_and_non_production():
    bad = valid_record(); bad["authorization"]["production_eligible"] = True
    with pytest.raises(ValueError):
        RealPreviewReceipt.create(bad)
    bad = valid_record(); bad["visual_observation"] = "PASS"
    with pytest.raises(ValueError):
        RealPreviewReceipt.create(bad)


def test_preview_schema_validates_sealed_record():
    from gate3.schema_subset import validate
    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    assert validate(RealPreviewReceipt.create(valid_record()).to_record(), schema) == []


def test_builder_records_measured_preview_and_keeps_nonproduction_scope(tmp_path: Path):
    d = "a" * 64
    preview = SimpleNamespace(
        source_revision_id="revision:a", source_sha256_before=d, source_sha256_after=d,
        source_byte_count_before=10, source_byte_count_after=10, selected_stream_index=0,
        source_timebase_num=1, source_timebase_den=1000, output_path=tmp_path / "preview.mp4",
        output_sha256=d, output_bytes=12, source_start_pts=0, source_end_pts=1000,
        ffprobe_tool={"sha256": d}, ffmpeg_tool={"sha256": d}, ffprobe_argv=("probe",),
        ffmpeg_argv=("ffmpeg",),
    )
    authorization = SimpleNamespace(
        authorization_id="auth:a", record_digest=d, policy_identity="policy:preview",
        scope="NON_PRODUCTION_PREVIEW", review_bundle_record_digest=d,
        review_bundle_dependency_digest=d, human_decision_digest=d,
        review_bundle_ref="bundle.json", decision_ref="decision.json",
    )
    artifacts = SimpleNamespace(plan_digest=d, placement_digest=d, mapping_digest=d)
    receipt = build_real_preview_receipt(plan_artifacts=artifacts, authorization=authorization,
        preview=preview, verifier={"status": "PASS"}, technical_qc={"status": "PASS"},
        run_id="run:a", attempt_id="attempt:a", plan_ref="plan.json")
    assert receipt.record["status"] == "SUCCEEDED"
    assert receipt.record["production_eligible"] is False
    assert receipt.record["export_eligible"] is False
    assert receipt.record["preview"]["output_sha256"] == d
