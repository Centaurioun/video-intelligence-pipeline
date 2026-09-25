"""Repair locks for the Root-M editorial predecessor-identity and principal-authority surfaces.

Lane W10 (bounded MEDIUM repair).  Base head:
``ac8c451e8b0ece61a500d6b77797568580ae67d6``.  These tests lock the findings the independent
falsification lane F1 recorded but deliberately did not fix (see ``lanes/F1.json``):

* **F1-A2** -- ``build_edit_plan(prior_revision=...)`` admitted ANY object exposing the right
  attributes, so an attacker-supplied ``digest`` was baked into the child's
  ``supersedes``/``derived_from_refs``.  The protected REAL surface already refuses a
  non-``EditPlanRevision`` predecessor (``real_plan.py:210``); the synthetic bridge had no
  equivalent typed refusal.
* **F1-A1** -- the bridge's post-``new_revision`` re-check covered only ``plan_id``/
  ``plan_revision``, so a drifting factory result whose ``supersedes``/``derived_from_refs`` did
  not name ``prior_revision.digest`` was returned even though the bridge documents fail-closed
  derivation.
* **F1-B4** -- ``human_decision._validate_payload`` denied only literal leading prefixes, so
  ``"fixture :human"``, ``"f ixture:human"``, ``"SYNTHETIC_FIXTURE:human"``, ``"synthetic_fixture:human"``
  and ``"model :x"`` were ADMITTED as real-human principals, and the ``SYNTHETIC_FIXTURE`` prefix
  declared by ``gate3/plan.py:_FIXTURE_REF_PREFIXES`` was missing from the denial set.

Every negative lock carries a guard-satisfying POSITIVE CONTROL in the same test, so an
always-raising or always-passing implementation cannot satisfy this file.  ``gate3.plan`` is never
replaced wholesale; only the ``gate3.plan.is_binding_eligible`` byte-measurement seam is
monkeypatched (and that seam is itself proven load-bearing below), so ``EditPlanRevision`` genuinely
executes its own ``__post_init__``.
"""
from __future__ import annotations

import pytest

import gate3.plan as gate3_plan
from gate3.plan import EditPlanRevision
from tests.vip_fvs.unit.test_review_bundle import payload as bundle_payload
from vip_fvs import human_decision as hd
from vip_fvs.editorial_plan import build_edit_plan, editorial_decision
from vip_fvs.human_decision import create_human_decision
from vip_fvs.review_bundle import ReviewBundle

# Captured BEFORE the autouse seam patches it: proves the always-True patch used below is a
# deliberate measured-media isolation, not a blind stub.  Same seam/justification as
# tests/vip_fvs/adversarial/test_editorial_revision_adversarial.py.
REAL_IS_BINDING_ELIGIBLE = gate3_plan.is_binding_eligible


@pytest.fixture(autouse=True)
def _byte_measurement_seam(monkeypatch):
    """Isolate decision<->revision authority from the FR-01 byte-measurement fixture."""
    monkeypatch.setattr("gate3.plan.is_binding_eligible", lambda record: True)


@pytest.fixture(autouse=True)
def _schema_cache_guard():
    """``_payload_schema`` is a process-global ``lru_cache``; never leak a monkeypatched schema."""
    hd._payload_schema.cache_clear()
    yield
    hd._payload_schema.cache_clear()


# --------------------------------------------------------------------------------------------------
# fixtures / helpers
# --------------------------------------------------------------------------------------------------

def _refinement(refinement_id: str = "ref-1") -> dict:
    return {
        "refinement_id": refinement_id,
        "evidence_digest": "evidence-1",
        "source_revision_id": "source-rev-1",
        "source_content_digest": "source-bytes-1",
    }


def _fixture_decision(*, refinement_id: str = "ref-1", plan_revision: int = 1,
                      decision_id: str = "decision-1"):
    return editorial_decision(
        decision_id=decision_id,
        principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:editor",
        refinement_id=refinement_id,
        plan_revision=plan_revision,
        rationale="retain the synthetic fixture interval",
        fixture_scope="SYNTHETIC_FIXTURE",
    )


def _rev1_plan(plan_id: str = "plan-1"):
    return build_edit_plan(
        plan_id=plan_id,
        plan_revision=1,
        refinement=_refinement(),
        decision=_fixture_decision(),
        placements=[],
        source_revision_ids=["source-rev-1"],
    )


def _rev2_build(prior, *, plan_id: str = "plan-1", refinement_id: str = "ref-2",
                decision_id: str = "decision-2"):
    """The guard-satisfying revision-2 call: the positive control used throughout."""
    return build_edit_plan(
        plan_id=plan_id,
        plan_revision=2,
        refinement=_refinement(refinement_id),
        decision=_fixture_decision(refinement_id=refinement_id, plan_revision=2,
                                   decision_id=decision_id),
        placements=[],
        source_revision_ids=["source-rev-1"],
        prior_revision=prior,
    )


class _DuckPrior:
    """A plain object that duck-types every attribute the bridge reads off a predecessor."""

    def __init__(self, **fields):
        self.__dict__.update(fields)


def _forged_predecessor(**overrides) -> _DuckPrior:
    fields = {
        "plan_id": "plan-1",
        "plan_revision": 1,
        "plan_scope": "SYNTHETIC_FIXTURE",
        "digest": "a" * 64,
        "source_revision_ids": ["source-rev-1"],
        "policy_decision_ref": None,
        "pinned_evidence_digests": {"ref-1": "evidence-1"},
    }
    fields.update(overrides)
    return _DuckPrior(**fields)


class _FactoryResult:
    """A factory-returned object whose lineage fields are fully caller-controlled."""

    def __init__(self, **fields):
        self.__dict__.update(fields)


def _factory_result(prior, **overrides) -> _FactoryResult:
    fields = {
        "plan_id": "plan-1",
        "plan_revision": 2,
        "supersedes": prior.digest,
        "derived_from_refs": [prior.digest],
    }
    fields.update(overrides)
    return _FactoryResult(**fields)


def _bundled_review() -> ReviewBundle:
    return ReviewBundle.create(bundle_payload(), run_id="run-1", bundle_id="bundle-1",
                               created_at="2026-09-21T12:00:00Z")


def _accept_kwargs(bundle: ReviewBundle, **overrides) -> dict:
    kwargs = {
        "bundle": bundle,
        "decision_id": "decision-1",
        "principal_kind": "human",
        "principal_ref": "human:editor-1",
        "decision_class": "ACCEPT",
        "rationale": "Reviewed measured source interval.",
        "target_plan_revision": 1,
    }
    kwargs.update(overrides)
    return kwargs


# --------------------------------------------------------------------------------------------------
# A0 -- the isolation seam itself is load-bearing
# --------------------------------------------------------------------------------------------------

def test_shape_only_refinement_is_not_actually_binding_eligible():
    """The always-True patch used above is a measured-media seam, not a vacuous stub."""
    assert REAL_IS_BINDING_ELIGIBLE(dict(_refinement())) is False


# --------------------------------------------------------------------------------------------------
# F1-A2 -- the predecessor must be a REAL EditPlanRevision
# --------------------------------------------------------------------------------------------------

def test_F1_A2_duck_typed_predecessor_is_refused():
    """A duck-typed object exposing every field must not be admitted as a plan revision."""
    prior = _rev1_plan()
    # POSITIVE CONTROL: a genuine EditPlanRevision predecessor still builds revision 2.
    admitted = _rev2_build(prior)
    assert admitted.plan_revision == 2
    assert admitted.supersedes == prior.digest

    forged = _forged_predecessor()
    assert forged.digest == "a" * 64  # the attacker-controlled digest the bridge would have baked in

    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION"):
        _rev2_build(forged)


def test_F1_A2_duck_typed_predecessor_digest_is_never_baked_into_lineage():
    """The forged digest must never reach the child's supersedes/derived_from_refs."""
    prior = _rev1_plan()
    assert list(_rev2_build(prior).derived_from_refs) == [prior.digest]  # positive control

    forged = _forged_predecessor(digest="b" * 64)
    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION"):
        _rev2_build(forged)
    # The genuine child built through the same call shape names the REAL predecessor digest, so the
    # forged digest never reached lineage.
    assert list(_rev2_build(prior).derived_from_refs) == [prior.digest]
    assert "b" * 64 != prior.digest


def test_F1_A2_dataclass_shaped_predecessor_is_refused():
    """A dataclass that merely mirrors the field names is still not an EditPlanRevision."""
    from dataclasses import dataclass

    @dataclass
    class _DataclassPrior:
        plan_id: str = "plan-1"
        plan_revision: int = 1
        plan_scope: str = "SYNTHETIC_FIXTURE"
        digest: str = "c" * 64
        source_revision_ids: tuple = ("source-rev-1",)
        policy_decision_ref: str | None = None
        pinned_evidence_digests: dict = None

    assert _rev2_build(_rev1_plan()).plan_revision == 2  # positive control
    with pytest.raises(ValueError, match="PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION"):
        _rev2_build(_DataclassPrior())


def test_F1_A2_real_predecessors_of_both_scopes_remain_admitted():
    """Positive control: the typed refusal must not over-tighten genuine revisions."""
    synthetic = _rev1_plan()
    assert _rev2_build(synthetic).supersedes == synthetic.digest

    real_prior = EditPlanRevision(
        "plan-real", 1, [], {"ref-1": _refinement()},
        {"ref-1": editorial_decision(decision_id="decision-real", principal_kind="human",
                                     principal_ref="human:editor", refinement_id="ref-1",
                                     plan_revision=1, rationale="real authority shape")},
        ["source-rev-1"], plan_scope="REAL", pinned_evidence_digests={"ref-1": "evidence-1"},
    )
    child = build_edit_plan(
        plan_id="plan-real", plan_revision=2, refinement=_refinement("ref-2"),
        decision=editorial_decision(decision_id="decision-real-2", principal_kind="human",
                                    principal_ref="human:editor", refinement_id="ref-2",
                                    plan_revision=2, rationale="real authority shape"),
        placements=[], source_revision_ids=["source-rev-1"], plan_scope="REAL",
        prior_revision=real_prior,
    )
    assert child.plan_revision == 2
    assert child.supersedes == real_prior.digest


# --------------------------------------------------------------------------------------------------
# F1-A1 -- the derived factory result must name the predecessor digest
# --------------------------------------------------------------------------------------------------

def test_F1_A1_factory_result_with_unrelated_supersedes_is_refused(monkeypatch):
    """A drifting factory whose ``supersedes`` is unrelated to ``prior.digest`` fails closed."""
    prior = _rev1_plan()
    assert _rev2_build(prior).supersedes == prior.digest  # positive control

    monkeypatch.setattr(
        "gate3.plan.new_revision",
        lambda prev, **kw: _factory_result(prev, supersedes="f" * 64, derived_from_refs=["f" * 64]),
    )
    with pytest.raises(ValueError, match="supersedes must equal the prior revision digest"):
        _rev2_build(prior)


def test_F1_A1_factory_result_with_wrong_derived_from_refs_is_refused(monkeypatch):
    """``derived_from_refs`` must be exactly ``[prior.digest]``."""
    prior = _rev1_plan()
    assert list(_rev2_build(prior).derived_from_refs) == [prior.digest]  # positive control

    monkeypatch.setattr(
        "gate3.plan.new_revision",
        lambda prev, **kw: _factory_result(prev, derived_from_refs=["f" * 64]),
    )
    with pytest.raises(ValueError, match="derived_from_refs must equal the prior revision digest"):
        _rev2_build(prior)


def test_F1_A1_factory_result_with_extra_derived_from_refs_is_refused(monkeypatch):
    """An ACCUMULATING ``derived_from_refs`` is drift too: the contract is exact equality."""
    prior = _rev1_plan()
    assert len(_rev2_build(prior).derived_from_refs) == 1  # positive control

    monkeypatch.setattr(
        "gate3.plan.new_revision",
        lambda prev, **kw: _factory_result(prev, derived_from_refs=[prev.digest, "f" * 64]),
    )
    with pytest.raises(ValueError, match="derived_from_refs must equal the prior revision digest"):
        _rev2_build(prior)


def test_F1_A1_honest_factory_result_still_succeeds(monkeypatch):
    """Positive control: an honest factory result satisfying every lineage pin is admitted."""
    prior = _rev1_plan()

    def honest_new_revision(prev, **kw):
        return EditPlanRevision(
            prev.plan_id, prev.plan_revision + 1, kw["placements"], kw["pinned_refinements"],
            kw["pinned_decisions"], list(kw["source_revision_ids"]), supersedes=prev.digest,
            derived_from_refs=[prev.digest], plan_scope=prev.plan_scope, prior_revision=prev,
            pinned_evidence_digests=kw["pinned_evidence_digests"],
        )

    monkeypatch.setattr("gate3.plan.new_revision", honest_new_revision)
    admitted = _rev2_build(prior)
    assert admitted.plan_revision == 2
    assert admitted.supersedes == prior.digest
    assert list(admitted.derived_from_refs) == [prior.digest]


# --------------------------------------------------------------------------------------------------
# F1-B4 -- principal identity: whitespace/lookalike/fixture-scope normalization
# --------------------------------------------------------------------------------------------------

_FIXTURE_SHAPED_PRINCIPALS = [
    "fixture :human",
    "f ixture:human",
    "SYNTHETIC_FIXTURE:human",
    "synthetic_fixture:human",
    "model :x",
    "tool :x",
    # Already-locked literal shapes stay refused after normalization.
    "  fixture:human",
    "FIXTURE:x",
    "fixture://human",
    "\tfixture:editor",
    "synthetic:model",
    "TOOL:renderer",
]


@pytest.mark.parametrize("principal_ref", _FIXTURE_SHAPED_PRINCIPALS)
def test_F1_B4_fixture_shaped_and_lookalike_principals_are_refused(principal_ref):
    bundle = _bundled_review()
    # POSITIVE CONTROL: the guard-satisfying principal is admitted in the same test.
    assert create_human_decision(**_accept_kwargs(bundle)).payload["principal_ref"] == "human:editor-1"

    with pytest.raises(ValueError, match="non-fixture human"):
        create_human_decision(**_accept_kwargs(bundle, principal_ref=principal_ref))


@pytest.mark.parametrize("principal_ref", ["human:editor", "reviewer:alice"])
def test_F1_B4_genuine_human_principals_are_admitted(principal_ref):
    artifact = create_human_decision(**_accept_kwargs(_bundled_review(), principal_ref=principal_ref))
    assert artifact.payload["principal_ref"] == principal_ref
    assert artifact.payload["principal_kind"] == "human"


def test_F1_B4_normalization_does_not_relax_the_non_human_principal_kind_guard():
    """Whitespace normalization must not become a principal_kind bypass."""
    bundle = _bundled_review()
    assert create_human_decision(**_accept_kwargs(bundle)).payload["principal_kind"] == "human"

    for kind in ("model", "tool", "SYNTHETIC_HUMAN", " human "):
        with pytest.raises(ValueError, match="only a real human principal is admitted"):
            create_human_decision(**_accept_kwargs(bundle, principal_kind=kind))


def test_F1_B4_denied_prefix_set_stays_refused_at_the_payload_validator_layer():
    """Lock the guard at the ``_validate_payload`` seam too, not only via ``create_human_decision``."""
    payload = create_human_decision(**_accept_kwargs(_bundled_review())).payload
    hd._validate_payload(payload)  # positive control

    for principal_ref in _FIXTURE_SHAPED_PRINCIPALS:
        with pytest.raises(ValueError, match="non-fixture human"):
            hd._validate_payload(dict(payload, principal_ref=principal_ref))
