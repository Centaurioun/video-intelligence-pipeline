"""Regression tests for Task 9 Phase 3 optional correctness improvements.

Covers:
1. Fallback attestation digest collision when verifier_ref == technical_qc_ref.
2. Fail-closed rejection of non-regular or symlinked existing evidence refs.
3. SUCCEEDED RealPreviewReceipt source.source_byte_count consistency.
4. Rejection of inverted or zero-span SUCCEEDED native source PTS intervals.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs.real_preview_receipt import (
    FIXTURE_NOT_OBSERVED_REQUIRED,
    FIXTURE_SCHEMA,
    FIXTURE_SCOPE,
    FixturePreviewReceipt,
    RealPreviewReceipt,
    build_fixture_preview_receipt,
    build_real_preview_receipt,
)

_SHA_A = "a" * 64
_SHA_B = "b" * 64


def _canonical_sha256(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _preview_stub(tmp_path: Path) -> SimpleNamespace:
    return SimpleNamespace(
        source_revision_id="rev:opt",
        source_sha256_before=_SHA_A,
        source_sha256_after=_SHA_A,
        source_byte_count_before=512,
        source_byte_count_after=512,
        selected_stream_index=0,
        source_timebase_num=1001,
        source_timebase_den=30000,
        output_path=tmp_path / "preview.mp4",
        output_sha256=_SHA_B,
        output_bytes=64,
        source_start_pts=1001,
        source_end_pts=4004,
        ffprobe_tool={"sha256": _SHA_A},
        ffmpeg_tool={"sha256": _SHA_A},
        ffprobe_argv=("ffprobe",),
        ffmpeg_argv=("ffmpeg",),
    )


def _real_auth_stub(tmp_path: Path) -> SimpleNamespace:
    return SimpleNamespace(
        authorization_id="auth:opt",
        record_digest=_SHA_A,
        policy_identity="policy:preview",
        scope="NON_PRODUCTION_PREVIEW",
        review_bundle_record_digest=_SHA_A,
        review_bundle_dependency_digest=_SHA_A,
        human_decision_digest=_SHA_A,
        review_bundle_ref="bundle.json",
        decision_ref="decision.json",
        output_root=tmp_path,
    )


def _real_plan_stub() -> SimpleNamespace:
    return SimpleNamespace(plan_digest=_SHA_A, placement_digest=_SHA_A, mapping_digest=_SHA_A)


def _fixture_plan_stub() -> SimpleNamespace:
    plan = SimpleNamespace(
        plan_scope="SYNTHETIC_FIXTURE",
        pinned_refinements={"ref_1": {"evidence_digest": _SHA_A}},
    )
    decision = SimpleNamespace(
        decision_id="f-dec-1",
        principal_kind="SYNTHETIC_HUMAN",
        fixture_scope="SYNTHETIC_FIXTURE",
        to_record=lambda: {"decision_id": "f-dec-1"},
    )
    return SimpleNamespace(
        plan=plan,
        projected_decision=decision,
        mapping=SimpleNamespace(source_refinement_id="ref_1"),
        plan_digest=_SHA_A,
        placement_digest=_SHA_A,
        mapping_digest=_SHA_A,
    )


def _succeeded_real_record(tmp_path: Path) -> dict:
    output = tmp_path / "preview.mp4"
    verifier = tmp_path / "verifier.json"
    qc = tmp_path / "technical-qc.json"
    output.write_bytes(b"preview-data")
    verifier.write_bytes(b'{"status":"PASS","attempt_id":"att:opt"}\n')
    qc.write_bytes(b'{"status":"PASS","attempt_id":"att:opt"}\n')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    return {
        "schema": "vip_fvs.real_preview_receipt.v1",
        "receipt_id": "preview-receipt:att:opt",
        "run_id": "run:opt",
        "attempt_id": "att:opt",
        "status": "SUCCEEDED",
        "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {
            "source_revision_id": "rev:opt",
            "source_sha256": _SHA_A,
            "source_byte_count": 512,
            "selected_stream_index": 0,
            "timebase": {"num": 1, "den": 1000},
        },
        "lifecycle": {
            "review_bundle_ref": "bundle:opt",
            "review_bundle_digest": _SHA_A,
            "review_bundle_dependency_digest": _SHA_A,
            "decision_ref": "decision:opt",
            "decision_digest": _SHA_A,
            "plan_ref": "plan:opt",
            "plan_digest": _SHA_A,
            "placement_digest": _SHA_A,
            "mapping_digest": _SHA_A,
        },
        "authorization": {
            "authorization_id": "auth:opt",
            "authorization_digest": _SHA_A,
            "policy_identity": "policy:preview",
            "scope": "NON_PRODUCTION_PREVIEW",
        },
        "preview": {
            "output_ref": str(output),
            "output_sha256": sha(output),
            "output_byte_count": output.stat().st_size,
            "source_sha256_before": _SHA_A,
            "source_sha256_after": _SHA_A,
            "source_byte_count_before": 512,
            "source_byte_count_after": 512,
            "source_start_pts": 0,
            "source_end_pts": 1000,
            "preview_digest": _SHA_A,
        },
        "verifier": {
            "status": "PASS",
            "attempt_id": "att:opt",
            "digest": sha(verifier),
            "artifact_ref": str(verifier),
            "evidence_class": "MEASURED",
        },
        "technical_qc": {
            "status": "PASS",
            "attempt_id": "att:opt",
            "digest": sha(qc),
            "artifact_ref": str(qc),
            "evidence_class": "MEASURED",
        },
        "tooling": {
            "ffprobe_digest": _SHA_A,
            "ffmpeg_digest": _SHA_A,
            "configuration_digest": _SHA_A,
        },
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }


def _succeeded_fixture_record(tmp_path: Path) -> dict:
    base = _succeeded_real_record(tmp_path)
    return {
        **base,
        "schema": FIXTURE_SCHEMA,
        "receipt_id": "fixture-preview-receipt:att:opt",
        "scope": FIXTURE_SCOPE,
        "lifecycle": {
            "decision_digest": _SHA_A,
            "decision_id": "f-dec-opt",
            "principal_kind": "SYNTHETIC_HUMAN",
            "fixture_scope": "SYNTHETIC_FIXTURE",
            "refinement_id": "ref_opt",
            "refinement_evidence_digest": _SHA_A,
            "plan_ref": str(tmp_path / "plan.json"),
            "plan_digest": _SHA_A,
            "placement_digest": _SHA_A,
            "mapping_digest": _SHA_A,
            "plan_scope": "SYNTHETIC_FIXTURE",
        },
        "NOT_OBSERVED": list(FIXTURE_NOT_OBSERVED_REQUIRED),
    }


def test_real_builder_fallback_digests_do_not_collide_on_identical_placeholder_refs(
    tmp_path: Path,
) -> None:
    verifier = {"status": "FAIL", "attempt_id": "att:opt", "kind": "verifier"}
    technical_qc = {"status": "NOT_OBSERVED", "attempt_id": "att:opt", "kind": "technical_qc"}
    receipt = build_real_preview_receipt(
        plan_artifacts=_real_plan_stub(),
        authorization=_real_auth_stub(tmp_path),
        preview=_preview_stub(tmp_path),
        verifier=verifier,
        technical_qc=technical_qc,
        run_id="run:opt",
        attempt_id="att:opt",
        plan_ref="plan.json",
        verifier_ref="ephemeral:unsealed",
        technical_qc_ref="ephemeral:unsealed",
    )
    assert receipt.record["verifier"]["digest"] == _canonical_sha256(verifier)
    assert receipt.record["technical_qc"]["digest"] == _canonical_sha256(technical_qc)
    assert receipt.record["verifier"]["digest"] != receipt.record["technical_qc"]["digest"]


def test_builders_reject_dangling_symlink_directory_fifo_and_symlink_parent_refs(
    tmp_path: Path,
) -> None:
    verifier = {"status": "FAIL", "attempt_id": "att:opt"}
    technical_qc = {"status": "BLOCKED", "attempt_id": "att:opt"}

    dangling = tmp_path / "dangling-verifier.json"
    dangling.symlink_to(tmp_path / "missing-target.json")
    dir_ref = tmp_path / "dir-qc.json"
    dir_ref.mkdir()
    fifo_ref = tmp_path / "fifo-qc.json"
    os.mkfifo(fifo_ref)
    real_sub = tmp_path / "real-sub"
    real_sub.mkdir()
    sym_sub = tmp_path / "sym-sub"
    sym_sub.symlink_to(real_sub)

    for bad_ref, match in (
        (dangling, "symlink"),
        (dir_ref, "regular file"),
        (fifo_ref, "regular file"),
        (sym_sub / "uncreated.json", "symlink"),
    ):
        with pytest.raises(ValueError, match=match):
            build_real_preview_receipt(
                plan_artifacts=_real_plan_stub(),
                authorization=_real_auth_stub(tmp_path),
                preview=_preview_stub(tmp_path),
                verifier=verifier,
                technical_qc=technical_qc,
                run_id="run:opt",
                attempt_id="att:opt",
                plan_ref="plan.json",
                verifier_ref=str(bad_ref),
            )
        with pytest.raises(ValueError, match=match):
            build_fixture_preview_receipt(
                plan_artifacts=_fixture_plan_stub(),
                authorization=_real_auth_stub(tmp_path),
                preview=_preview_stub(tmp_path),
                verifier=verifier,
                technical_qc=technical_qc,
                run_id="run:opt",
                attempt_id="att:opt",
                plan_ref="plan.json",
                technical_qc_ref=str(bad_ref),
            )


def test_succeeded_real_receipt_rejects_source_byte_count_mismatch(tmp_path: Path) -> None:
    record = _succeeded_real_record(tmp_path)
    record["source"] = {**record["source"], "source_byte_count": 9999}
    with pytest.raises(ValueError, match="source byte-count mismatch"):
        RealPreviewReceipt.create(record, authorized_output_root=tmp_path)


def test_receipts_reject_inverted_and_zero_span_succeeded_native_pts_intervals(
    tmp_path: Path,
) -> None:
    failed_real = _succeeded_real_record(tmp_path)
    failed_real["status"] = "FAILED"
    failed_real["preview"] = {
        **failed_real["preview"],
        "source_start_pts": 800,
        "source_end_pts": 200,
    }
    with pytest.raises(ValueError, match="source_end_pts"):
        RealPreviewReceipt.create(failed_real)

    zero_span_failed = {
        **failed_real,
        "preview": {**failed_real["preview"], "source_start_pts": 0, "source_end_pts": 0},
    }
    assert RealPreviewReceipt.create(zero_span_failed).record["status"] == "FAILED"

    zero_span_succeeded_real = _succeeded_real_record(tmp_path)
    zero_span_succeeded_real["preview"] = {
        **zero_span_succeeded_real["preview"],
        "source_start_pts": 400,
        "source_end_pts": 400,
    }
    with pytest.raises(ValueError, match="source_end_pts > source_start_pts"):
        RealPreviewReceipt.create(zero_span_succeeded_real, authorized_output_root=tmp_path)

    inverted_fixture = _succeeded_fixture_record(tmp_path)
    inverted_fixture["preview"] = {
        **inverted_fixture["preview"],
        "source_start_pts": 900,
        "source_end_pts": 100,
    }
    with pytest.raises(ValueError, match="source_end_pts"):
        FixturePreviewReceipt.create(inverted_fixture, authorized_output_root=tmp_path)

    zero_span_succeeded_fixture = _succeeded_fixture_record(tmp_path)
    zero_span_succeeded_fixture["preview"] = {
        **zero_span_succeeded_fixture["preview"],
        "source_start_pts": 40,
        "source_end_pts": 40,
    }
    with pytest.raises(ValueError, match="source_end_pts > source_start_pts"):
        FixturePreviewReceipt.create(zero_span_succeeded_fixture, authorized_output_root=tmp_path)
