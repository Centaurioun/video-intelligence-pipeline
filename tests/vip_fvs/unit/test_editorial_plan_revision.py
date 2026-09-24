import sys
import types

import pytest

from vip_fvs.editorial_plan import build_edit_plan, editorial_decision


class FakeDecision:
    def __init__(self, *args, **kwargs):
        self.decision_id, self.principal_kind, self.principal_ref = args[:3]
        self.decided_on_refinement = args[3]
        self.decided_on_revision = args[4]
        self.decision_class = args[5]
        self.rationale = args[6]
        self.fixture_scope = kwargs.get("fixture_scope")


def install_editorial(monkeypatch):
    pkg = types.ModuleType("gate3")
    editorial = types.ModuleType("gate3.editorial")
    editorial.EditorialDecision = FakeDecision
    monkeypatch.setitem(sys.modules, "gate3", pkg)
    monkeypatch.setitem(sys.modules, "gate3.editorial", editorial)


def decision(revision):
    return editorial_decision(
        decision_id=f"decision-{revision}", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:editor", refinement_id="r", plan_revision=revision,
        rationale="retain the selected interval", fixture_scope="SYNTHETIC_FIXTURE",
    )


def refinement():
    return {"refinement_id": "r", "evidence_digest": "evidence", "source_content_digest": "source"}


def test_first_revision_is_one_and_has_no_prior(monkeypatch):
    install_editorial(monkeypatch)
    captured = {}
    plan_mod = types.ModuleType("gate3.plan")

    class Plan:
        def __init__(self, *args, **kwargs):
            captured["args"] = args
            captured["kwargs"] = kwargs
            self.digest = "a" * 64

    plan_mod.EditPlanRevision = Plan
    plan_mod.new_revision = lambda *args, **kwargs: pytest.fail("initial plan must not derive from prior")
    monkeypatch.setitem(sys.modules, "gate3.plan", plan_mod)
    build_edit_plan(plan_id="p", plan_revision=1, refinement=refinement(), decision=decision(1),
                    placements=["p1"], source_revision_ids=["source-rev"])
    assert captured["args"][1] == 1
    assert captured["kwargs"].get("prior_revision") is None


@pytest.mark.parametrize("revision", [True, 0])
def test_plan_revision_must_be_positive_non_boolean_integer(monkeypatch, revision):
    install_editorial(monkeypatch)
    with pytest.raises(ValueError, match="positive integer"):
        build_edit_plan(plan_id="p", plan_revision=revision, refinement=refinement(), decision=decision(1),
                        placements=[], source_revision_ids=["source-rev"])


def test_sequential_revision_uses_gate3_new_revision_and_links_prior(monkeypatch):
    install_editorial(monkeypatch)
    previous = types.SimpleNamespace(plan_id="p", plan_revision=1, plan_scope="SYNTHETIC_FIXTURE",
                                    digest="b" * 64, source_revision_ids=["source-rev"],
                                    pinned_evidence_digests={"r": "evidence"})
    captured = {}
    plan_mod = types.ModuleType("gate3.plan")
    plan_mod.EditPlanRevision = lambda *args, **kwargs: pytest.fail("later plan must use new_revision")

    def new_revision(prior, **kwargs):
        captured["prior"] = prior
        captured["kwargs"] = kwargs
        return types.SimpleNamespace(plan_id="p", plan_revision=2, supersedes=prior.digest,
                                     derived_from_refs=[prior.digest])

    plan_mod.new_revision = new_revision
    monkeypatch.setitem(sys.modules, "gate3.plan", plan_mod)
    result = build_edit_plan(plan_id="p", plan_revision=2, refinement=refinement(), decision=decision(2),
                             placements=["p2"], source_revision_ids=["source-rev"], prior_revision=previous)
    assert result.supersedes == previous.digest
    assert result.derived_from_refs == [previous.digest]
    assert captured["prior"] is previous
    assert captured["kwargs"]["pinned_evidence_digests"] == {"r": "evidence"}


@pytest.mark.parametrize("revision,prior", [(2, None), (3, types.SimpleNamespace(plan_id="p", plan_revision=1,
    plan_scope="SYNTHETIC_FIXTURE", digest="c" * 64))])
def test_revision_chain_requires_immediate_prior(monkeypatch, revision, prior):
    install_editorial(monkeypatch)
    with pytest.raises(ValueError, match="prior revision"):
        build_edit_plan(plan_id="p", plan_revision=revision, refinement=refinement(), decision=decision(revision),
                        placements=[], source_revision_ids=["source-rev"], prior_revision=prior)


def test_revision_chain_rejects_different_plan_or_scope(monkeypatch):
    install_editorial(monkeypatch)
    prior = types.SimpleNamespace(plan_id="other", plan_revision=1, plan_scope="REAL", digest="d" * 64)
    with pytest.raises(ValueError, match="same plan_id"):
        build_edit_plan(plan_id="p", plan_revision=2, refinement=refinement(), decision=decision(2),
                        placements=[], source_revision_ids=["source-rev"], prior_revision=prior)


def test_revision_chain_rejects_incompatible_scope(monkeypatch):
    install_editorial(monkeypatch)
    plan_mod = types.ModuleType("gate3.plan")
    plan_mod.EditPlanRevision = object
    monkeypatch.setitem(sys.modules, "gate3.plan", plan_mod)
    prior = types.SimpleNamespace(plan_id="p", plan_revision=1, plan_scope="REAL", digest="e" * 64)
    with pytest.raises(ValueError, match="compatible plan scope"):
        build_edit_plan(plan_id="p", plan_revision=2, refinement=refinement(), decision=decision(2),
                        placements=[], source_revision_ids=["source-rev"], prior_revision=prior)
