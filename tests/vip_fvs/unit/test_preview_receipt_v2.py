"""Dual-version v1/v2 preview receipt and TechnicalQC BLOCKED vs FAIL contract tests."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from jsonschema import Draft202012Validator
import pytest

from vip_fvs import cli
from vip_fvs.local_preview import PreviewArtifact
from vip_fvs.real_preview_qc import TechnicalQC
import vip_fvs.real_preview_receipt as receipts
from vip_fvs.real_preview_verifier import verify_preview

SCHEMAS_DIR = Path(__file__).resolve().parents[3] / "schemas/vip_fvs"


def _real_record(schema: str, *, status: str = "FAILED", qc_status: str = "FAIL") -> dict:
    d = "a" * 64
    return {
        "schema": schema, "receipt_id": "preview-receipt:a", "run_id": "run:a", "attempt_id": "attempt:a",
        "status": status, "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {"source_revision_id": "rev:a", "source_sha256": d, "source_byte_count": 10,
                   "selected_stream_index": 0, "timebase": {"num": 1, "den": 1000}},
        "lifecycle": {"review_bundle_ref": "bundle:a", "review_bundle_digest": d,
                      "review_bundle_dependency_digest": d, "decision_ref": "decision:a",
                      "decision_digest": d, "plan_ref": "plan:a", "plan_digest": d,
                      "placement_digest": d, "mapping_digest": d},
        "authorization": {"authorization_id": "auth:a", "authorization_digest": d,
                          "policy_identity": "policy:preview", "scope": "NON_PRODUCTION_PREVIEW"},
        "preview": {"output_ref": "preview.mp4", "output_sha256": d, "output_byte_count": 12,
                    "source_sha256_before": d, "source_sha256_after": d,
                    "source_byte_count_before": 10, "source_byte_count_after": 10,
                    "source_start_pts": 0, "source_end_pts": 1000, "preview_digest": d},
        "verifier": {"status": "PASS", "attempt_id": "attempt:a", "digest": d,
                     "artifact_ref": "verifier.json", "evidence_class": "MEASURED"},
        "technical_qc": {"status": qc_status, "attempt_id": "attempt:a", "digest": d,
                         "artifact_ref": "technical-qc.json", "evidence_class": "MEASURED"},
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False, "export_eligible": False,
        "NOT_OBSERVED": ["visual inspection", "audio inspection", "production export"],
    }


def _fixture_record(schema: str, *, status: str = "FAILED", qc_status: str = "FAIL") -> dict:
    d = "a" * 64
    return {
        "schema": schema, "receipt_id": "fixture-preview-receipt:a", "run_id": "run:a",
        "attempt_id": "attempt:a", "status": status, "scope": receipts.FIXTURE_SCOPE,
        "source": {"source_revision_id": "rev:a", "source_sha256": d, "source_byte_count": 10,
                   "selected_stream_index": 0, "timebase": {"num": 1, "den": 1000}},
        "lifecycle": {
            "decision_digest": d, "decision_id": "fixture-decision-1",
            "principal_kind": "SYNTHETIC_HUMAN", "fixture_scope": "SYNTHETIC_FIXTURE",
            "refinement_id": "ref_fixture1", "refinement_evidence_digest": d,
            "plan_ref": "plan.json", "plan_digest": d, "placement_digest": d,
            "mapping_digest": d, "plan_scope": "SYNTHETIC_FIXTURE",
        },
        "authorization": {"authorization_id": "auth:a", "authorization_digest": d,
                          "policy_identity": "local-fixture-preview", "scope": "NON_PRODUCTION_PREVIEW"},
        "preview": {"output_ref": "preview.mp4", "output_sha256": d, "output_byte_count": 12,
                    "source_sha256_before": d, "source_sha256_after": d,
                    "source_byte_count_before": 10, "source_byte_count_after": 10,
                    "source_start_pts": 0, "source_end_pts": 1000, "preview_digest": d},
        "verifier": {"status": "PASS", "attempt_id": "attempt:a", "digest": d,
                     "artifact_ref": "verifier.json", "evidence_class": "MEASURED"},
        "technical_qc": {"status": qc_status, "attempt_id": "attempt:a", "digest": d,
                         "artifact_ref": "technical-qc.json", "evidence_class": "MEASURED"},
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False, "export_eligible": False,
        "NOT_OBSERVED": list(receipts.FIXTURE_NOT_OBSERVED_REQUIRED),
    }


def _verification(tmp_path: Path):
    source, output = tmp_path / "source.mp4", tmp_path / "preview.mp4"
    source.write_bytes(b"source")
    output.write_bytes(b"preview")
    source_sha = hashlib.sha256(b"source").hexdigest()
    output_sha = hashlib.sha256(b"preview").hexdigest()
    artifact = PreviewArtifact(
        output, 7, output_sha, source_sha, source_sha, 6, 6, "rev-1", 0, 1, 1000, 10, 40,
        "p" * 64, "l" * 64, "m" * 64, "a" * 64, ("ffprobe",), ("ffmpeg",),
        {"sha256": "b" * 64}, {"sha256": "c" * 64}, False, False, "MEASURED", "producer-attempt",
    )
    verified = verify_preview(artifact, source_path=source, attempt_id="attempt:a")
    return replace(
        verified, measured_output_streams=1, measured_output_timebase="1/1000",
        measured_output_duration_ticks=30, expected_output_duration_ticks=30,
    )


def test_v1_receipts_remain_loadable_and_strictly_reject_blocked(tmp_path: Path) -> None:
    v1_real = receipts.RealPreviewReceipt.create(_real_record(receipts.SCHEMA_V1))
    real_path = receipts.save_real_preview_receipt(v1_real, tmp_path / "real-v1.json")
    assert receipts.load_real_preview_receipt(real_path).record["schema"] == receipts.SCHEMA_V1

    with pytest.raises(ValueError, match="invalid preview status"):
        receipts.RealPreviewReceipt.create(_real_record(receipts.SCHEMA_V1, status="BLOCKED"))
    with pytest.raises(ValueError, match="technical_qc.status"):
        receipts.RealPreviewReceipt.create(_real_record(receipts.SCHEMA_V1, qc_status="BLOCKED"))

    v1_fixture = receipts.FixturePreviewReceipt.create(_fixture_record(receipts.FIXTURE_SCHEMA_V1))
    fixture_path = receipts.save_fixture_preview_receipt(v1_fixture, tmp_path / "fixture-v1.json")
    assert receipts.load_fixture_preview_receipt(fixture_path).record["schema"] == receipts.FIXTURE_SCHEMA_V1

    with pytest.raises(ValueError, match="invalid fixture preview status"):
        receipts.FixturePreviewReceipt.create(_fixture_record(receipts.FIXTURE_SCHEMA_V1, status="BLOCKED"))
    with pytest.raises(ValueError, match="invalid fixture preview technical_qc status"):
        receipts.FixturePreviewReceipt.create(_fixture_record(receipts.FIXTURE_SCHEMA_V1, qc_status="BLOCKED"))


def test_v2_receipts_preserve_blocked_and_fail_and_validate_against_v2_schema(tmp_path: Path) -> None:
    from gate3.schema_subset import validate

    v2_schema = json.loads((SCHEMAS_DIR / "real_preview_receipt.v2.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(v2_schema)

    for status, qc_status in (("BLOCKED", "BLOCKED"), ("FAILED", "FAIL")):
        rec = _real_record(receipts.SCHEMA_V2, status=status, qc_status=qc_status)
        receipt = receipts.RealPreviewReceipt.create(rec)
        path = receipts.save_real_preview_receipt(receipt, tmp_path / f"real-v2-{status.lower()}.json")
        loaded = receipts.load_real_preview_receipt(path)
        assert loaded.record["schema"] == receipts.SCHEMA_V2
        assert loaded.record["status"] == status
        assert loaded.record["technical_qc"]["status"] == qc_status
        assert validate(loaded.to_record(), v2_schema) == []
        assert list(validator.iter_errors(loaded.to_record())) == []


def test_technical_qc_distinguishes_blocked_preconditions_from_fail_contradictions(tmp_path: Path) -> None:
    base = _verification(tmp_path)

    fail_report = TechnicalQC.evaluate(replace(base, measured_output_duration_ticks=99))
    assert fail_report.status == "FAIL"
    assert "OUTPUT_TIMING_CONTRADICTION" in fail_report.reason_codes
    assert any(c["check"] == "output_timing" and c["result"] == "FAIL" for c in fail_report.checks)

    for mutated, expected_reason in (
        (replace(base, measured_output_streams=0), "OUTPUT_STREAM_NOT_OBSERVED"),
        (replace(base, measured_output_timebase=None), "OUTPUT_TIMING_NOT_OBSERVED"),
        (replace(base, expected_output_duration_ticks=None), "EXPECTED_DURATION_NOT_BOUND"),
        (replace(base, independent_of_producer=False), "VERIFIER_NOT_INDEPENDENT"),
    ):
        report = TechnicalQC.evaluate(mutated)
        assert report.status == "BLOCKED"
        assert expected_reason in report.reason_codes

    mismatch_report = TechnicalQC.evaluate(base, attempt_id="other-attempt")
    assert mismatch_report.status == "BLOCKED"
    assert "ATTEMPT_MISMATCH" in mismatch_report.reason_codes


def test_builders_emit_v2_receipts_without_coercing_blocked_to_fail(tmp_path: Path) -> None:
    d = "a" * 64
    preview = SimpleNamespace(
        source_revision_id="rev:a", source_sha256_before=d, source_sha256_after=d,
        source_byte_count_before=10, source_byte_count_after=10, selected_stream_index=0,
        source_timebase_num=1, source_timebase_den=1000, output_path=tmp_path / "preview.mp4",
        output_sha256=d, output_bytes=12, source_start_pts=0, source_end_pts=1000,
        ffprobe_tool={"sha256": d}, ffmpeg_tool={"sha256": d}, ffprobe_argv=("probe",),
        ffmpeg_argv=("ffmpeg",),
    )
    real_auth = SimpleNamespace(
        authorization_id="auth:a", record_digest=d, policy_identity="policy:preview",
        scope="NON_PRODUCTION_PREVIEW", output_root=tmp_path,
        review_bundle_record_digest=d, review_bundle_dependency_digest=d,
        human_decision_digest=d, review_bundle_ref="bundle.json", decision_ref="decision.json",
    )
    real_artifacts = SimpleNamespace(plan_digest=d, placement_digest=d, mapping_digest=d)

    real_blocked = receipts.build_real_preview_receipt(
        plan_artifacts=real_artifacts, authorization=real_auth, preview=preview,
        verifier={"status": "PASS", "attempt_id": "attempt:a"},
        technical_qc={"status": "BLOCKED", "attempt_id": "attempt:a"},
        run_id="run:a", attempt_id="attempt:a", plan_ref="plan.json",
    )
    assert real_blocked.record["schema"] == receipts.SCHEMA_V2
    assert real_blocked.record["status"] == "BLOCKED"
    assert real_blocked.record["technical_qc"]["status"] == "BLOCKED"

    real_failed = receipts.build_real_preview_receipt(
        plan_artifacts=real_artifacts, authorization=real_auth, preview=preview,
        verifier={"status": "PASS", "attempt_id": "attempt:a"},
        technical_qc={"status": "FAIL", "attempt_id": "attempt:a"},
        run_id="run:a", attempt_id="attempt:a", plan_ref="plan.json",
    )
    assert real_failed.record["schema"] == receipts.SCHEMA_V2
    assert real_failed.record["status"] == "FAILED"
    assert real_failed.record["technical_qc"]["status"] == "FAIL"

    fixture_artifacts = SimpleNamespace(
        plan=SimpleNamespace(plan_scope="SYNTHETIC_FIXTURE",
                             pinned_refinements={"ref-1": {"evidence_digest": d}}),
        projected_decision=SimpleNamespace(
            decision_id="dec-1", principal_kind="SYNTHETIC_HUMAN",
            fixture_scope="SYNTHETIC_FIXTURE", to_record=lambda: {"decision_id": "dec-1"},
        ),
        mapping=SimpleNamespace(source_refinement_id="ref-1"),
        plan_digest=d, placement_digest=d, mapping_digest=d,
    )
    fixture_blocked = receipts.build_fixture_preview_receipt(
        plan_artifacts=fixture_artifacts, authorization=real_auth, preview=preview,
        verifier={"status": "PASS", "attempt_id": "attempt:a"},
        technical_qc={"status": "BLOCKED", "attempt_id": "attempt:a"},
        run_id="run:a", attempt_id="attempt:a", plan_ref="plan.json",
    )
    assert fixture_blocked.record["schema"] == receipts.FIXTURE_SCHEMA_V2
    assert fixture_blocked.record["status"] == "BLOCKED"
    assert fixture_blocked.record["technical_qc"]["status"] == "BLOCKED"


@pytest.mark.parametrize("qc_status,receipt_status,expected_cli", [
    ("PASS", "SUCCEEDED", "PASS"),
    ("BLOCKED", "BLOCKED", "BLOCKED"),
    ("FAIL", "FAILED", "FAIL"),
])
def test_preview_real_cli_preserves_pass_blocked_and_fail_distinctly(
    monkeypatch, tmp_path: Path, qc_status: str, receipt_status: str, expected_cli: str
) -> None:
    import vip_fvs.local_preview as local_preview
    import vip_fvs.real_plan as real_plan
    import vip_fvs.real_preview_qc as real_preview_qc
    import vip_fvs.real_preview_verifier as real_preview_verifier

    output_root = tmp_path / f"out-{qc_status.lower()}"
    output_root.mkdir()
    artifacts = SimpleNamespace(plan=SimpleNamespace(plan_scope="REAL", digest="p" * 64))
    authorization = SimpleNamespace(output_root=output_root)
    preview_artifact = SimpleNamespace(output_path=output_root / "preview.mp4")
    verification = SimpleNamespace(status="PASS", to_record=lambda: {"status": "PASS"})
    qc_report = SimpleNamespace(status=qc_status, to_record=lambda: {"status": qc_status})
    receipt = SimpleNamespace(
        record={"scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW", "status": receipt_status},
        record_digest="d" * 64,
    )

    monkeypatch.setattr(real_plan, "load_real_plan", lambda _p: artifacts)
    monkeypatch.setattr(cli, "_load_preview_authorization", lambda _p, *, output_root: authorization)
    monkeypatch.setattr(local_preview, "LocalPreviewAdapter",
                        lambda: SimpleNamespace(render_preview=lambda *_a, **_k: preview_artifact))
    monkeypatch.setattr(real_preview_verifier, "verify_preview", lambda *_a, **_k: verification)
    monkeypatch.setattr(real_preview_qc, "TechnicalQC",
                        SimpleNamespace(evaluate=staticmethod(lambda _v: qc_report)))
    monkeypatch.setattr(receipts, "build_real_preview_receipt", lambda **_k: receipt)
    monkeypatch.setattr(receipts, "save_real_preview_receipt", lambda _r, p, **_k: p)

    args = SimpleNamespace(
        plan=str(tmp_path / "plan.json"), source=str(tmp_path / "source.mp4"),
        output_root=str(output_root), authorization=str(tmp_path / "auth.json"),
        ffprobe_executable="ffprobe", ffmpeg_executable="ffmpeg",
        attempt_id="attempt-1", run_id="run-1", receipt_path=None,
    )
    summary = cli._preview_real(args)
    assert summary["status"] == expected_cli
    assert summary["technical_qc_status"] == qc_status
