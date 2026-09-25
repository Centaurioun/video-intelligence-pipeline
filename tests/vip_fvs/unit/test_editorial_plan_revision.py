"""Revision binding and predecessor lineage on the synthetic editorial bridge.

These tests exercise the REAL ``gate3.plan.EditPlanRevision.__post_init__`` (unlike
``tests/vip_fvs/unit/test_editorial_plan.py``, which substitutes a FakePlan and therefore never
covers the constructor).  The only stubbed seam is ``gate3.plan.is_binding_eligible`` -- the same
seam ``tests/vip_fvs/adversarial/test_editorial_authority.py`` uses -- because Gate-3 requires a
real byte-bound FR-01 container for authority and this lane owns no container fixture.

Surface under test: ``vip_fvs.editorial_plan.build_edit_plan`` must bind a plan revision to the
explicit decision pin AND carry predecessor lineage when it advances past revision 1.
"""
from __future__ import annotations

import dataclasses

import pytest

from vip_fvs.editorial_plan import build_edit_plan, editorial_decision

SOURCE_REVISION = "source-rev-1"
PLAN_ID = "plan-1"


@pytest.fixture(autouse=True)
def _synthetic_binding_seam(monkeypatch):
    """Admit a shape-only synthetic refinement; Gate-3 byte-bound authority is out of lane."""
    monkeypatch.setattr("gate3.plan.is_binding_eligible", lambda record: True)


def _refinement(refinement_id: str = "ref-1", evidence_digest: str | None = None) -> dict:
    return {
        "refinement_id": refinement_id,
        "evidence_digest": evidence_digest if evidence_digest is not None else f"evidence-{refinement_id}",
        "source_revision_id": SOURCE_REVISION,
        "source_content_digest": f"source-bytes-{refinement_id}",
    }


def _decision(revision: int, *, refinement_id: str = "ref-1", decision_id: str | None = None):
    return editorial_decision(
        decision_id=decision_id or f"decision-rev-{revision}",
        principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:editor",
        refinement_id=refinement_id,
        plan_revision=revision,
        rationale=f"retain the synthetic fixture interval at revision {revision}",
        fixture_scope="SYNTHETIC_FIXTURE",
    )


def _build_rev1(**overrides):
    kwargs = dict(
        plan_id=PLAN_ID,
        plan_revision=1,
        refinement=_refinement(),
        decision=_decision(1),
        placements=[],
        source_revision_ids=[SOURCE_REVISION],
    )
    kwargs.update(overrides)
    return build_edit_plan(**kwargs)


def _pin_decision_revision(decision, revision: int):
    """Return the same decision object re-pinned to ``revision`` (stale-pin adversary)."""
    return dataclasses.replace(decision, decided_on_revision=revision)


# --------------------------------------------------------------------------------------
# 1. plan_revision must be a positive non-boolean integer.
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("plan_revision", [True, 1.0, 0, -1, "1"])
def test_plan_revision_must_be_a_positive_integer(plan_revision):
    with pytest.raises(ValueError, match="positive integer"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=plan_revision,
            refinement=_refinement(),
            decision=_decision(1),
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
        )


# --------------------------------------------------------------------------------------
# 2. STALE DECISION PIN: revision N must be authorized by a decision pinned to N.
# --------------------------------------------------------------------------------------


def test_revision_two_is_refused_when_the_decision_is_pinned_to_revision_one():
    rev1 = _build_rev1()
    stale_decision = _pin_decision_revision(_decision(2, refinement_id="ref-2"), 1)
    with pytest.raises(ValueError, match="plan revision must match decision revision"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=2,
            refinement=_refinement("ref-2"),
            decision=stale_decision,
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
            prior_revision=rev1,
        )


def test_stale_decision_pin_cannot_be_smuggled_in_at_a_later_revision():
    """The same stale-pin defect with NO prior supplied: today it builds, silently."""
    stale_decision = _pin_decision_revision(_decision(5), 1)
    with pytest.raises(ValueError, match="plan revision must match decision revision"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=5,
            refinement=_refinement(),
            decision=stale_decision,
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
        )


# --------------------------------------------------------------------------------------
# 3-6. Revision-chain shape: rev 1 forbids a prior; rev > 1 requires the immediate prior.
# --------------------------------------------------------------------------------------


def test_revision_one_cannot_declare_a_prior_revision():
    prior = _build_rev1()
    with pytest.raises(ValueError, match="revision 1 cannot have a prior revision"):
        _build_rev1(prior_revision=prior)


def test_revision_after_one_requires_the_immediate_prior_revision():
    with pytest.raises(ValueError, match="requires the immediate prior revision"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=2,
            refinement=_refinement("ref-2"),
            decision=_decision(2, refinement_id="ref-2"),
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
            prior_revision=None,
        )


def test_prior_revision_must_immediately_precede_the_requested_revision():
    rev1 = _build_rev1()
    rev2 = build_edit_plan(
        plan_id=PLAN_ID,
        plan_revision=2,
        refinement=_refinement("ref-2"),
        decision=_decision(2, refinement_id="ref-2"),
        placements=[],
        source_revision_ids=[SOURCE_REVISION],
        prior_revision=rev1,
    )
    with pytest.raises(ValueError, match="immediately precede"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=3,
            refinement=_refinement("ref-3"),
            decision=_decision(3, refinement_id="ref-3"),
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
            prior_revision=rev1,
        )
    assert rev2.plan_revision == 2


def test_prior_revision_must_belong_to_the_same_plan():
    foreign = _build_rev1(plan_id="plan-other")
    with pytest.raises(ValueError, match="same plan_id"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=2,
            refinement=_refinement("ref-2"),
            decision=_decision(2, refinement_id="ref-2"),
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
            prior_revision=foreign,
        )


# --------------------------------------------------------------------------------------
# 7. plan_scope compatibility, evaluated AFTER the REAL -> SYNTHETIC_FIXTURE downgrade.
# --------------------------------------------------------------------------------------


def _build_real_rev1():
    """Build a genuinely REAL-scoped predecessor through the public bridge.

    A non-fixture ``human`` principal is ``real_authority_eligible``, so the bridge's
    REAL -> SYNTHETIC_FIXTURE downgrade does not fire and the plan stays REAL-scoped (its
    ``export_eligible`` is still False because no principal-authority capability exists).
    """
    decision = editorial_decision(
        decision_id="decision-real-1",
        principal_kind="human",
        principal_ref="editor:alice",
        refinement_id="ref-1",
        plan_revision=1,
        rationale="real human accepts the synthetic fixture interval",
    )
    plan = _build_rev1(decision=decision, plan_scope="REAL")
    assert plan.plan_scope == "REAL"
    return plan


def test_prior_revision_scope_must_be_compatible_with_the_effective_scope():
    real_prior = _build_real_rev1()
    with pytest.raises(ValueError, match="compatible plan scope"):
        build_edit_plan(
            plan_id=PLAN_ID,
            plan_revision=2,
            refinement=_refinement("ref-2"),
            decision=_decision(2, refinement_id="ref-2"),
            placements=[],
            source_revision_ids=[SOURCE_REVISION],
            plan_scope="SYNTHETIC_FIXTURE",
            prior_revision=real_prior,
        )


def test_scope_check_compares_against_the_post_downgrade_effective_scope():
    """S2-12: the REAL -> SYNTHETIC_FIXTURE downgrade must run BEFORE the prior-scope check.

    The child asks for ``plan_scope="REAL"`` but pins a fixture-addressed human-shaped
    decision, so the bridge downgrades it to SYNTHETIC_FIXTURE.  Comparing the prior against
    the caller's raw ``plan_scope`` would wrongly refuse a legitimately compatible chain.
    """
    fixture_prior = _build_rev1()
    human_fixture = editorial_decision(
        decision_id="decision-hf-2",
        principal_kind="human",
        principal_ref="fixture:human-shaped",
        refinement_id="ref-2",
        plan_revision=2,
        rationale="fixture-addressed human-shaped decision at revision 2",
    )
    assert human_fixture.real_authority_eligible is False

    rev2 = build_edit_plan(
        plan_id=PLAN_ID,
        plan_revision=2,
        refinement=_refinement("ref-2"),
        decision=human_fixture,
        placements=[],
        source_revision_ids=[SOURCE_REVISION],
        plan_scope="REAL",
        prior_revision=fixture_prior,
    )
    assert rev2.plan_scope == "SYNTHETIC_FIXTURE"
    assert rev2.supersedes == fixture_prior.digest
    assert rev2.export_eligible is False


# --------------------------------------------------------------------------------------
# 8-9. Positive controls: rev 1 regression, and rev 2 lineage through new_revision.
# --------------------------------------------------------------------------------------


def test_revision_one_with_a_revision_one_decision_still_builds():
    rev1 = _build_rev1()
    assert rev1.plan_id == PLAN_ID
    assert rev1.plan_revision == 1
    assert rev1.plan_scope == "SYNTHETIC_FIXTURE"
    assert rev1.supersedes is None
    assert list(rev1.derived_from_refs) == []
    assert rev1.prior_revision is None
    assert rev1.export_plan_structurally_valid is True
    assert rev1.export_eligible is False


def test_second_revision_binds_its_own_decision_and_carries_predecessor_lineage():
    rev1 = _build_rev1()
    rev2 = build_edit_plan(
        plan_id=PLAN_ID,
        plan_revision=2,
        refinement=_refinement("ref-2"),
        decision=_decision(2, refinement_id="ref-2"),
        placements=[],
        source_revision_ids=[SOURCE_REVISION],
        prior_revision=rev1,
    )

    assert rev2.plan_revision == 2
    assert rev2.plan_id == rev1.plan_id
    assert rev2.supersedes == rev1.digest
    assert list(rev2.derived_from_refs) == [rev1.digest]
    assert rev2.prior_revision is rev1
    assert rev2.plan_scope == rev1.plan_scope
    assert list(rev2.pinned_refinements) == ["ref-2"]
    assert rev2.export_eligible is False
