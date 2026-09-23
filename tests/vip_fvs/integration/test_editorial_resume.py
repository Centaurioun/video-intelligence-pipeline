"""RED pause/resume contract at the editorial decision boundary."""
from __future__ import annotations

from pathlib import Path

from tests.vip_fvs.unit.test_human_decision import bundle, decision_args
from vip_fvs.human_decision import create_human_decision, load_human_decision, save_human_decision


def test_resume_accept_creates_only_decision_and_preserves_awaiting_bundle(tmp_path: Path):
    sealed = bundle(tmp_path)
    decision = create_human_decision(bundle=sealed, **decision_args(sealed))
    decision_path = save_human_decision(decision, tmp_path / "decision.json")
    loaded = load_human_decision(decision_path, bundle_path=tmp_path / "bundle.json")
    assert loaded.to_record()["payload"]["plan_action"] == "BUILD_REAL_PLAN"
    assert sealed.to_record()["payload"]["review_status"] == "AWAITING_EDITORIAL_DECISION"


def test_resume_reject_and_modify_are_planless(tmp_path: Path):
    sealed = bundle(tmp_path)
    reject = create_human_decision(bundle=sealed, **decision_args(sealed, decision_class="REJECT"))
    modify = create_human_decision(bundle=sealed, **decision_args(sealed, decision_class="MODIFY", requested_modification="Use a different reviewed interval."))
    assert reject.to_record()["payload"]["plan_action"] == "NONE"
    assert modify.to_record()["payload"]["plan_action"] == "NONE"
    assert sealed.to_record()["payload"]["decision"] is None
