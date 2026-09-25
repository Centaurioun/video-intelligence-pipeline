"""Falsification locks for the Root-M editorial-plan revision and human-decision authority surfaces.

Lane F1 (adversarial).  Base head: ``7f2be3d61d5c6e94fbb104b2244a8427638688be`` (the integrated
Root-M editorial/render/QC closure head).  These tests attack the *integrated* contract, not the
pre-integration survey state:

* ``src/vip_fvs/editorial_plan.py`` -- W2: positive-int ``plan_revision``,
  ``decided_on_revision == plan_revision``, the predecessor chain, and the ``new_revision`` route.
* ``src/vip_fvs/human_decision.py`` + ``schemas/vip_fvs/human_decision.json`` -- W3: schema
  ``allOf``/``if``-``then`` coupling, runtime schema consumption, the awaiting-state guard, and the
  fixture-principal strip.

Every committed test is GREEN on this head and every negative lock carries a POSITIVE CONTROL (the
guard-satisfying input is exercised and admitted in the same test) so a trivially always-raising
implementation cannot pass.  Cases that remain FAIL-OPEN are NOT locked here; they are recorded as
findings in the lane handoff (F1.json) because locking a known hole would endorse it.
"""
from __future__ import annotations

import json

import pytest

import gate3.plan as gate3_plan
from gate3.plan import EditPlanRevision
from gate3.schema_subset import validate as schema_validate
from tests.vip_fvs.unit.test_review_bundle import payload as bundle_payload
from vip_fvs import human_decision as hd
from vip_fvs.editorial_plan import build_edit_plan, editorial_decision
from vip_fvs.human_decision import create_human_decision
from vip_fvs.review_bundle import ReviewBundle

# Captured BEFORE any fixture monkeypatches ``gate3.plan.is_binding_eligible``: used to prove the
# byte-measurement seam below is a deliberate isolation rather than a blind always-True stub.
REAL_IS_BINDING_ELIGIBLE = gate3_plan.is_binding_eligible


@pytest.fixture(autouse=True)
def _byte_measurement_seam(monkeypatch):
    """Isolate decision<->revision authority from the FR-01 byte-measurement fixture.

    ``gate3.refinement.is_binding_eligible`` re-measures container bytes (S2-14); the questions in
    this file are about revision/decision authority, so the shape-only refinement used here must be
    admitted.  ``test_shape_only_refinement_is_not_actually_binding_eligible`` proves that without
    this seam the same refinement is refused.
    """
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
    """The guard-satisfying revision-2 call: used as the positive control throughout."""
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


class _DuckPlan:
    """A non-``EditPlanRevision`` object that duck-types the predecessor attributes."""

    def __init__(self, **fields):
        self.__dict__.update(fields)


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


def _valid_payload() -> dict:
    """A payload that both the Python validator and the checked-in schema admit."""
    return create_human_decision(**_accept_kwargs(_bundled_review())).payload


# --------------------------------------------------------------------------------------------------
# A0 -- the isolation seam itself is load-bearing
# --------------------------------------------------------------------------------------------------

def test_shape_only_refinement_is_not_actually_binding_eligible():
    """The always-True patch used above is a measured-media seam, not a vacuous stub."""
    assert REAL_IS_BINDING_ELIGIBLE(dict(_refinement())) is False


# --------------------------------------------------------------------------------------------------
# A1 -- forged lineage / drifting factory result
# --------------------------------------------------------------------------------------------------

def test_A1_drifting_factory_revision_is_refused(monkeypatch):
    prior = _rev1_plan()
    assert _rev2_build(prior).plan_revision == 2  # positive control

    monkeypatch.setattr(
        "gate3.plan.new_revision",
        lambda prev, **kw: _DuckPlan(plan_id="plan-1", plan_revision=99,
                                     supersedes=prev.digest, derived_from_refs=[prev.digest]),
    )
    with pytest.raises(ValueError, match="derived revision must be the revision the decision pins"):
        _rev2_build(prior)


def test_A1_drifting_factory_plan_id_is_refused(monkeypatch):
    prior = _rev1_plan()
    assert _rev2_build(prior).plan_id == "plan-1"  # positive control

    monkeypatch.setattr(
        "gate3.plan.new_revision",
        lambda prev, **kw: _DuckPlan(plan_id="plan-other", plan_revision=2,
                                     supersedes=prev.digest, derived_from_refs=[prev.digest]),
    )
    with pytest.raises(ValueError, match="derived revision must be the revision the decision pins"):
        _rev2_build(prior)


def test_A1_factory_result_superseding_an_unrelated_digest_is_refused(monkeypatch):
    """A real ``EditPlanRevision`` whose ``supersedes`` is unrelated to the prior is refused."""
    prior = _rev1_plan()
    assert _rev2_build(prior).supersedes == prior.digest  # positive control

    def drifting_new_revision(prev, **kw):
        return EditPlanRevision(
            prev.plan_id, prev.plan_revision + 1, kw["placements"], kw["pinned_refinements"],
            kw["pinned_decisions"], prev.source_revision_ids, supersedes="f" * 64,
            derived_from_refs=["f" * 64], plan_scope=prev.plan_scope, prior_revision=prev,
            pinned_evidence_digests=kw["pinned_evidence_digests"],
        )

    monkeypatch.setattr("gate3.plan.new_revision", drifting_new_revision)
    with pytest.raises(ValueError, match="supersedes must equal the prior revision digest"):
        _rev2_build(prior)


# --------------------------------------------------------------------------------------------------
# A2 -- revision gap
# --------------------------------------------------------------------------------------------------

def test_A2_revision_gap_is_refused():
    prior = _rev1_plan()
    assert _rev2_build(prior).plan_revision == 2  # positive control: immediate predecessor

    with pytest.raises(ValueError, match="immediately precede"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=3, refinement=_refinement("ref-3"),
            decision=_fixture_decision(refinement_id="ref-3", plan_revision=3,
                                       decision_id="decision-3"),
            placements=[], source_revision_ids=["source-rev-1"], prior_revision=prior,
        )


# --------------------------------------------------------------------------------------------------
# A3 -- cross-plan predecessor
# --------------------------------------------------------------------------------------------------

def test_A3_cross_plan_predecessor_is_refused():
    prior = _rev1_plan("plan-1")
    assert _rev2_build(prior).plan_id == "plan-1"  # positive control: same plan_id

    other_plan = _rev1_plan("plan-OTHER")
    with pytest.raises(ValueError, match="same plan_id"):
        _rev2_build(other_plan)


# --------------------------------------------------------------------------------------------------
# A4 -- stale decision
# --------------------------------------------------------------------------------------------------

def test_A4_decision_pinned_to_an_earlier_revision_is_refused():
    prior = _rev1_plan()
    assert _rev2_build(prior).plan_revision == 2  # positive control: rev-2 decision on rev-2

    stale = _fixture_decision(refinement_id="ref-2", plan_revision=1, decision_id="decision-stale")
    with pytest.raises(ValueError, match="plan revision must match decision revision"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=2, refinement=_refinement("ref-2"), decision=stale,
            placements=[], source_revision_ids=["source-rev-1"], prior_revision=prior,
        )


# --------------------------------------------------------------------------------------------------
# A5 -- predecessor presence rules
# --------------------------------------------------------------------------------------------------

def test_A5_revision_1_forbids_a_predecessor():
    prior = _rev1_plan()
    assert _rev1_plan().plan_revision == 1  # positive control: rev-1 without a predecessor

    with pytest.raises(ValueError, match="revision 1 cannot have a prior revision"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=1, refinement=_refinement(), decision=_fixture_decision(),
            placements=[], source_revision_ids=["source-rev-1"], prior_revision=prior,
        )


def test_A5_revision_after_1_requires_a_predecessor():
    assert _rev2_build(_rev1_plan()).plan_revision == 2  # positive control: predecessor supplied

    with pytest.raises(ValueError, match="revision after 1 requires the immediate prior revision"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=2, refinement=_refinement("ref-2"),
            decision=_fixture_decision(refinement_id="ref-2", plan_revision=2),
            placements=[], source_revision_ids=["source-rev-1"], prior_revision=None,
        )


# --------------------------------------------------------------------------------------------------
# A6 -- scope downgrade interaction
# --------------------------------------------------------------------------------------------------

def test_A6_real_scoped_predecessor_is_refused_after_a_scope_downgrade():
    real_prior = EditPlanRevision(
        "plan-1", 1, [], {"ref-1": _refinement()},
        {"ref-1": editorial_decision(decision_id="decision-real", principal_kind="human",
                                    principal_ref="human:editor", refinement_id="ref-1",
                                    plan_revision=1, rationale="real authority shape")},
        ["source-rev-1"], plan_scope="REAL", pinned_evidence_digests={"ref-1": "evidence-1"},
    )
    assert real_prior.plan_scope == "REAL"

    # A fixture-addressed human decision is not real editorial authority, so a REAL-scoped call is
    # downgraded to SYNTHETIC_FIXTURE before the predecessor scope is compared.
    downgraded = editorial_decision(decision_id="decision-2", principal_kind="human",
                                    principal_ref="fixture:human-shaped", refinement_id="ref-2",
                                    plan_revision=2, rationale="looks real")
    assert downgraded.real_authority_eligible is False

    with pytest.raises(ValueError, match="compatible plan scope"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=2, refinement=_refinement("ref-2"), decision=downgraded,
            placements=[], source_revision_ids=["source-rev-1"], plan_scope="REAL",
            prior_revision=real_prior,
        )

    # POSITIVE CONTROL: a predecessor that genuinely carries the post-downgrade scope is admitted,
    # and the child is consequently synthetic-scoped with a synthetic principal projection.
    admitted = build_edit_plan(
        plan_id="plan-1", plan_revision=2, refinement=_refinement("ref-2"), decision=downgraded,
        placements=[], source_revision_ids=["source-rev-1"], plan_scope="REAL",
        prior_revision=_rev1_plan(),
    )
    assert admitted.plan_scope == "SYNTHETIC_FIXTURE"
    assert admitted.pinned_decisions["ref-2"].principal_kind == "SYNTHETIC_HUMAN"


# --------------------------------------------------------------------------------------------------
# A7 -- digest coverage
# --------------------------------------------------------------------------------------------------

def test_A7_decision_identity_is_covered_by_the_plan_digest():
    prior = _rev1_plan()
    first = _rev2_build(prior, decision_id="decision-a")
    repeat = _rev2_build(prior, decision_id="decision-a")
    second = _rev2_build(prior, decision_id="decision-b")

    assert first.digest == repeat.digest       # positive control: deterministic for equal inputs
    assert first.digest != second.digest       # different decision identity must not collide


# --------------------------------------------------------------------------------------------------
# A8 -- type attacks
# --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("bad_revision", [True, 1.0, "1", 0, -1, None])
def test_A8_non_positive_non_boolean_integer_revision_is_refused(bad_revision):
    assert _rev1_plan().plan_revision == 1  # positive control: the guard-satisfying value

    with pytest.raises(ValueError, match="plan_revision must be a positive integer"):
        build_edit_plan(
            plan_id="plan-1", plan_revision=bad_revision, refinement=_refinement(),
            decision=_fixture_decision(), placements=[], source_revision_ids=["source-rev-1"],
        )


def test_A8_dict_shaped_predecessor_is_refused():
    prior = _rev1_plan()
    assert _rev2_build(prior).plan_revision == 2  # positive control

    with pytest.raises(ValueError, match="same plan_id"):
        _rev2_build({"plan_id": "plan-1", "plan_revision": 1, "plan_scope": "SYNTHETIC_FIXTURE"})


# --------------------------------------------------------------------------------------------------
# B1 -- schema-vs-Python divergence
# --------------------------------------------------------------------------------------------------

_COUPLING_INCONSISTENCIES = [
    ("ACCEPT", "REJECTED", "NONE", None),
    ("ACCEPT", "ACCEPTED_FOR_PLAN", "NONE", None),
    ("ACCEPT", "ACCEPTED_FOR_PLAN", "BUILD_REAL_PLAN", "fix the cut"),
    ("REJECT", "ACCEPTED_FOR_PLAN", "NONE", None),
    ("REJECT", "REJECTED", "BUILD_REAL_PLAN", None),
    ("REJECT", "REJECTED", "NONE", "fix the cut"),
    ("MODIFY", "MODIFICATION_REQUESTED", "NONE", None),
    ("MODIFY", "MODIFICATION_REQUESTED", "BUILD_REAL_PLAN", "fix the cut"),
    ("MODIFY", "ACCEPTED_FOR_PLAN", "NONE", "fix the cut"),
]


@pytest.mark.parametrize("decision_class,disposition,plan_action,requested_modification",
                         _COUPLING_INCONSISTENCIES)
def test_B1_coupling_inconsistencies_are_refused_by_python_and_by_the_checked_in_schema(
        decision_class, disposition, plan_action, requested_modification):
    forged = dict(_valid_payload(), decision_class=decision_class, disposition=disposition,
                  plan_action=plan_action, requested_modification=requested_modification)

    with pytest.raises(ValueError):
        hd._validate_payload(forged)
    assert schema_validate(forged, hd._payload_schema())


def test_B1_coupling_consistent_payload_is_admitted_by_both():
    consistent = dict(_valid_payload(), decision_class="ACCEPT",
                      disposition="ACCEPTED_FOR_PLAN", plan_action="BUILD_REAL_PLAN",
                      requested_modification=None)

    hd._validate_payload(consistent)                                   # positive control (Python)
    assert schema_validate(consistent, hd._payload_schema()) == []     # positive control (schema)


def test_B1_schema_alone_admits_whitespace_only_rationale_that_python_refuses():
    payload = _valid_payload()
    hd._validate_payload(payload)                                      # positive control
    assert schema_validate(payload, hd._payload_schema()) == []

    payload["rationale"] = "   "
    # ``minLength`` counts characters; whitespace is a character.  Python is the stricter layer.
    assert schema_validate(payload, hd._payload_schema()) == []
    with pytest.raises(ValueError, match="explicit editorial rationale is required"):
        hd._validate_payload(payload)


# --------------------------------------------------------------------------------------------------
# B2 -- $ref is a no-op in the shared validator
# --------------------------------------------------------------------------------------------------

def test_B2_ref_typed_constraints_are_unenforced_by_the_shared_validator():
    schema = hd._payload_schema()
    payload = _valid_payload()

    assert schema_validate(payload, schema) == []                                  # positive control
    assert schema_validate(dict(payload, principal_kind="model"), schema)          # keyword IS enforced

    for field, bad_value in (("bundle_record_digest", "not-a-64-hex-digest"),
                             ("bundle_record_digest", 12345),
                             ("decision_id", "x" * 300),
                             ("principal_ref", 12345)):
        assert schema_validate(dict(payload, **{field: bad_value}), schema) == [], field


# --------------------------------------------------------------------------------------------------
# B3 -- whitespace-only MODIFY.requested_modification
# --------------------------------------------------------------------------------------------------

def test_B3_whitespace_only_modification_is_refused_by_python_but_admitted_by_the_schema():
    bundle = _bundled_review()
    admitted = create_human_decision(**_accept_kwargs(bundle, decision_class="MODIFY",
                                                      requested_modification="fix the cut"))
    assert admitted.payload["requested_modification"] == "fix the cut"   # positive control

    with pytest.raises(ValueError, match="MODIFY requires a requested modification"):
        create_human_decision(**_accept_kwargs(bundle, decision_class="MODIFY",
                                               requested_modification="  "))

    forged = dict(_valid_payload(), decision_class="MODIFY",
                  disposition="MODIFICATION_REQUESTED", plan_action="NONE",
                  requested_modification="  ")
    assert schema_validate(forged, hd._payload_schema()) == []
    # The schema DOES enforce minLength:1, it just cannot express "non-whitespace".
    assert schema_validate(dict(forged, requested_modification=""), hd._payload_schema())


# --------------------------------------------------------------------------------------------------
# B4 -- principal identity
# --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("principal_ref", ["  fixture:human", "\tfixture:editor", "FIXTURE:x",
                                           "synthetic:model", "TOOL:renderer", "model:gpt"])
def test_B4_fixture_shaped_principals_are_refused(principal_ref):
    bundle = _bundled_review()
    assert create_human_decision(**_accept_kwargs(bundle)).payload["principal_ref"] == "human:editor-1"

    with pytest.raises(ValueError, match="non-fixture human"):
        create_human_decision(**_accept_kwargs(bundle, principal_ref=principal_ref))


def test_B4_genuine_human_principal_is_admitted():
    artifact = create_human_decision(**_accept_kwargs(_bundled_review(), principal_ref="human:editor"))
    assert artifact.payload["principal_ref"] == "human:editor"
    assert artifact.payload["principal_kind"] == "human"


# --------------------------------------------------------------------------------------------------
# B5 -- awaiting guard on the unvalidated ReviewBundle constructor
# --------------------------------------------------------------------------------------------------

def test_B5_non_awaiting_and_already_decided_bundles_are_refused():
    assert create_human_decision(**_accept_kwargs(_bundled_review())).payload["decision_class"] == "ACCEPT"

    not_awaiting = bundle_payload()
    not_awaiting["review_status"] = "DECIDED"
    with pytest.raises(ValueError, match="await an editorial decision"):
        create_human_decision(**_accept_kwargs(ReviewBundle(not_awaiting, "0" * 64)))

    already_decided = bundle_payload()
    already_decided["decision"] = {"decision_id": "decision-0"}
    with pytest.raises(ValueError, match="await an editorial decision"):
        create_human_decision(**_accept_kwargs(ReviewBundle(already_decided, "0" * 64)))


# --------------------------------------------------------------------------------------------------
# B6 -- the checked-in schema is consumed at runtime and fails closed when absent
# --------------------------------------------------------------------------------------------------

def test_B6_runtime_schema_consumption_is_load_bearing_and_fails_closed(tmp_path, monkeypatch):
    kwargs = _accept_kwargs(_bundled_review())
    create_human_decision(**kwargs)                                    # positive control

    stricter = json.loads(hd._SCHEMA_PATH.read_text(encoding="utf-8"))
    stricter["$defs"]["payload"]["properties"]["rationale"] = {"const": "IMPOSSIBLE"}
    stricter_path = tmp_path / "stricter_human_decision.json"
    stricter_path.write_text(json.dumps(stricter), encoding="utf-8")
    monkeypatch.setattr(hd, "_SCHEMA_PATH", stricter_path)
    hd._payload_schema.cache_clear()
    with pytest.raises(ValueError, match="violates the human decision schema"):
        create_human_decision(**kwargs)

    monkeypatch.setattr(hd, "_SCHEMA_PATH", tmp_path / "absent.json")
    hd._payload_schema.cache_clear()
    with pytest.raises(ValueError, match="schema is unavailable"):
        create_human_decision(**kwargs)
