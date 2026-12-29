"""Upstream lineage, v1/v2 builder, and monkeypatch seam tests for preview receipts."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from tests.vip_fvs.unit._real_preview_test_support import make_upstream_build_context
import vip_fvs.real_preview_receipt as receipts
from vip_fvs.real_preview_receipt import (
    build_fixture_preview_receipt,
    build_real_preview_receipt,
    load_real_preview_receipt,
    save_real_preview_receipt,
)


def _patch_upstream_loaders(monkeypatch: Any, ctx: dict[str, Any]) -> None:
    monkeypatch.setattr(receipts, "load_real_plan", lambda _p: ctx["sealed_plan"])
    monkeypatch.setattr(receipts, "load_review_bundle", lambda _p: ctx["bundle"])
    monkeypatch.setattr(
        receipts, "load_human_decision", lambda _p, *, bundle_path=None: ctx["decision"]
    )


def _invoke_real_builder(ctx: dict[str, Any]) -> receipts.RealPreviewReceipt:
    return build_real_preview_receipt(
        plan_artifacts=ctx["plan_artifacts"],
        authorization=ctx["auth"],
        preview=ctx["preview"],
        verifier=ctx["files"]["v_payload"],
        technical_qc=ctx["files"]["q_payload"],
        run_id="run-1",
        attempt_id="att-1",
        plan_ref=ctx["plan_path"],
        verifier_ref=str(ctx["files"]["verifier"]),
        technical_qc_ref=str(ctx["files"]["technical_qc"]),
    )


def test_build_real_preview_receipt_succeeds_for_v1_and_v2_profiles(
    monkeypatch: Any,
    tmp_path: Path,
) -> None:
    ctx_v1 = make_upstream_build_context(tmp_path / "v1")
    _patch_upstream_loaders(monkeypatch, ctx_v1)
    r_v1 = _invoke_real_builder(ctx_v1)
    assert r_v1.record["status"] == "SUCCEEDED"
    assert r_v1.record["source"]["source_sha256"] == ctx_v1["preview"].source_sha256_before
    assert r_v1.record["source"]["timebase"] == {"num": 1001, "den": 30000}
    saved = save_real_preview_receipt(
        r_v1, ctx_v1["out"] / "receipt.json", authorized_output_root=ctx_v1["out"]
    )
    assert load_real_preview_receipt(saved, authorized_output_root=ctx_v1["out"]).record_digest == r_v1.record_digest

    ctx_v2 = make_upstream_build_context(tmp_path / "v2")
    ctx_v2["preview"].schema_version = "v2"
    _patch_upstream_loaders(monkeypatch, ctx_v2)
    r_v2 = _invoke_real_builder(ctx_v2)
    assert r_v2.record["status"] == "SUCCEEDED"
    assert r_v2.record["source"]["source_sha256"] == ctx_v2["auth"].source_set_digest
    assert r_v2.record["lifecycle"]["placement_digest"] == ctx_v2["auth"].placement_set_digest
    assert r_v2.record["lifecycle"]["mapping_digest"] == ctx_v2["auth"].composition_digest
    assert r_v2.record["preview"]["preview_digest"] == ctx_v2["preview"].record_digest
    assert r_v2.record["tooling"]["configuration_digest"] == ctx_v2["preview"].tool_config_digest


@pytest.mark.parametrize(
    "mutator,expected_code",
    [
        (lambda c: setattr(c["auth"], "review_bundle_record_digest", ""), "PREVIEW_PROVENANCE_REQUIRED:review_bundle_record_digest"),
        (lambda c: setattr(c["auth"], "review_bundle_dependency_digest", ""), "PREVIEW_PROVENANCE_REQUIRED:review_bundle_dependency_digest"),
        (lambda c: setattr(c["auth"], "human_decision_digest", ""), "PREVIEW_PROVENANCE_REQUIRED:human_decision_digest"),
        (lambda c: Path(c["plan_path"]).unlink(), "UPSTREAM_LIFECYCLE_UNRESOLVED"),
        (lambda c: setattr(c["sealed_plan"], "plan_digest", "0" * 64), "PLAN_DIGEST_MISMATCH"),
        (lambda c: setattr(c["sealed_plan"], "placement_digest", "0" * 64), "PLAN_DIGEST_MISMATCH"),
        (lambda c: setattr(c["sealed_plan"], "mapping_digest", "0" * 64), "PLAN_DIGEST_MISMATCH"),
        (lambda c: setattr(c["bundle"], "record_digest", "0" * 64), "REVIEW_BUNDLE_DIGEST_MISMATCH"),
        (lambda c: setattr(c["bundle"], "dependency_digest", "0" * 64), "REVIEW_BUNDLE_DIGEST_MISMATCH"),
        (lambda c: setattr(c["decision"], "record_digest", "0" * 64), "HUMAN_DECISION_DIGEST_MISMATCH"),
        (lambda c: c["decision"].payload.update(decision_class="REJECT"), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["decision"].payload.update(disposition="NONE"), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["decision"].payload.update(refinement_id="other"), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["decision"].payload.update(source_revision_id="other"), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["decision"].payload.update(source_sha256="0" * 64), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: setattr(c["auth"], "source_sha256", "0" * 64), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["plan_artifacts"].plan.pinned_refinements.clear(), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["plan_artifacts"].plan.pinned_refinements["ref-1"].update(evidence_digest="0" * 64), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["plan_artifacts"].plan.pinned_refinements["ref-1"].update(selected_stream_index=3), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["plan_artifacts"].plan.pinned_refinements["ref-1"].update(timebase={"num": 1, "den": 25}), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: setattr(c["plan_artifacts"].projected_decision, "decision_id", "other"), "UPSTREAM_LIFECYCLE_LINEAGE_MISMATCH"),
        (lambda c: c["files"]["v_payload"].update(status="FAIL", attempt_id="wrong"), "VERIFIER_ATTEMPT_MISMATCH"),
        (lambda c: c["files"]["q_payload"].update(status="BLOCKED", attempt_id="wrong"), "TECHNICAL_QC_ATTEMPT_MISMATCH"),
    ],
)
def test_build_real_preview_receipt_enforces_every_upstream_pin(
    monkeypatch: Any,
    tmp_path: Path,
    mutator: Callable[[dict[str, Any]], Any],
    expected_code: str,
) -> None:
    ctx = make_upstream_build_context(tmp_path)
    mutator(ctx)
    _patch_upstream_loaders(monkeypatch, ctx)
    with pytest.raises(ValueError, match=expected_code):
        _invoke_real_builder(ctx)


def test_build_fixture_preview_receipt_enforces_scope_principal_refinement_and_attempt_pins(
    tmp_path: Path,
) -> None:
    ctx = make_upstream_build_context(tmp_path)
    plan = SimpleNamespace(
        plan_scope="SYNTHETIC_FIXTURE",
        pinned_refinements={"ref-1": {"evidence_digest": "2" * 64}},
    )
    decision = SimpleNamespace(
        decision_id="f-dec-1",
        principal_kind="SYNTHETIC_HUMAN",
        fixture_scope="SYNTHETIC_FIXTURE",
        to_record=lambda: {"decision_id": "f-dec-1"},
    )
    artifacts = SimpleNamespace(
        plan=plan,
        projected_decision=decision,
        mapping=SimpleNamespace(source_refinement_id="ref-1"),
        plan_digest="6" * 64,
        placement_digest="7" * 64,
        mapping_digest="8" * 64,
    )
    built = build_fixture_preview_receipt(
        plan_artifacts=artifacts,
        authorization=ctx["auth"],
        preview=ctx["preview"],
        verifier=ctx["files"]["v_payload"],
        technical_qc=ctx["files"]["q_payload"],
        run_id="f-run-1",
        attempt_id="att-1",
        plan_ref=ctx["plan_path"],
        verifier_ref=str(ctx["files"]["verifier"]),
        technical_qc_ref=str(ctx["files"]["technical_qc"]),
    )
    assert built.record["status"] == "SUCCEEDED"
    assert built.record["source"]["timebase"] == {"num": 1001, "den": 30000}

    with pytest.raises(ValueError, match="FIXTURE_TECHNICAL_QC_ATTEMPT_MISMATCH"):
        build_fixture_preview_receipt(
            plan_artifacts=artifacts,
            authorization=ctx["auth"],
            preview=ctx["preview"],
            verifier=ctx["files"]["v_payload"],
            technical_qc={"status": "BLOCKED", "attempt_id": "other"},
            run_id="f-run-1",
            attempt_id="att-1",
            plan_ref=ctx["plan_path"],
        )

    plan.pinned_refinements.clear()
    with pytest.raises(ValueError, match="FIXTURE_REFINEMENT_AUTHORITY_MISSING"):
        build_fixture_preview_receipt(
            plan_artifacts=artifacts,
            authorization=ctx["auth"],
            preview=ctx["preview"],
            verifier={"status": "BLOCKED", "attempt_id": "att-1"},
            technical_qc={"status": "BLOCKED", "attempt_id": "att-1"},
            run_id="f-run-1",
            attempt_id="att-1",
            plan_ref=ctx["plan_path"],
        )
