"""Editorial decision and edit-plan bridge for the local FVS.

This module deliberately contains no renderer logic.  It turns a refined candidate into
the Gate-3 plan model only after an explicit human (or synthetic-human fixture) decision,
and preserves the evidence/source/policy identities required by that model.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def editorial_decision(
    *,
    decision_id: str,
    principal_kind: str,
    principal_ref: str,
    refinement_id: str,
    plan_revision: int,
    decision_class: str = "ACCEPT",
    rationale: str,
    options_considered: Sequence[str] = (),
    fixture_scope: str | None = None,
    presentation_manifest_ref: str | None = None,
) -> Any:
    """Create the only decision type admitted by Gate-3's plan constructor.

    A model/tool principal is intentionally rejected by ``gate3.editorial``.  Synthetic
    decisions must identify their fixture scope; this keeps a structurally valid fixture
    plan visibly non-production.
    """
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("an explicit editorial rationale is required")
    if principal_kind == "SYNTHETIC_HUMAN" and fixture_scope != "SYNTHETIC_FIXTURE":
        raise ValueError("synthetic-human decisions require fixture scope SYNTHETIC_FIXTURE")
    from gate3.editorial import EditorialDecision

    return EditorialDecision(
        decision_id,
        principal_kind,
        principal_ref,
        refinement_id,
        plan_revision,
        decision_class,
        rationale.strip(),
        list(options_considered),
        presentation_manifest_ref=presentation_manifest_ref,
        fixture_scope=fixture_scope,
    )


def build_edit_plan(
    *,
    plan_id: str,
    plan_revision: int,
    refinement: Mapping[str, Any],
    decision: Any,
    placements: Sequence[Any],
    source_revision_ids: Sequence[str],
    policy_decision_ref: str | None = None,
    plan_scope: str = "SYNTHETIC_FIXTURE",
    pinned_source_digest: str | None = None,
    prior_revision: Any | None = None,
) -> Any:
    """Build a versioned Gate-3 plan with all authority pins explicit.

    ``EditPlanRevision`` performs the authoritative refinement, decision, and overlap
    checks.  This bridge supplies its maps and refuses ambiguous/missing identity pins
    before construction.  Synthetic plans remain structurally useful but cannot become
    export eligible under the Gate-3 model.

    Revision and lineage semantics
    ------------------------------
    ``plan_revision`` must be a positive non-boolean integer and MUST equal the explicit
    decision's ``decided_on_revision`` pin: a decision made for revision N can never
    authorize revision M != N.  Revision 1 is the root and must not carry a predecessor;
    revision N > 1 MUST supply the immediate predecessor (``prior_revision``) with the same
    ``plan_id``, ``plan_revision == N - 1`` and a compatible ``plan_scope`` (compared against
    the post-downgrade effective scope).  Advancing a revision routes through
    ``gate3.plan.new_revision``, which is the only production lineage constructor and derives
    ``supersedes``/``derived_from_refs``/``prior_revision`` from the predecessor.

    A new revision carries the caller's COMPLETE pin set for that revision -- the Gate-3
    lineage model is REPLACEMENT, not accumulation.  Pins of earlier revisions are
    deliberately NOT merged into the child: the predecessor and its authority trail stay
    reachable through ``supersedes``/``derived_from_refs`` (and ``prior_revision``), not by
    silently folding ancestor pins into the new revision's own pin maps.
    """
    if not isinstance(refinement, Mapping):
        raise TypeError("refinement must be a mapping")
    refinement_id = refinement.get("refinement_id")
    evidence_digest = refinement.get("evidence_digest")
    if not isinstance(refinement_id, str) or not refinement_id:
        raise ValueError("refinement_id is required")
    if not isinstance(evidence_digest, str) or not evidence_digest:
        raise ValueError("evidence_digest is required")
    if not isinstance(plan_revision, int) or isinstance(plan_revision, bool) or plan_revision < 1:
        raise ValueError("plan_revision must be a positive integer")
    if decision is None:
        raise ValueError("an explicit editorial decision is required")
    if getattr(decision, "decided_on_refinement", None) != refinement_id:
        raise ValueError("decision must bind the selected refinement")
    # M-DELTA-01: a decision pinned to revision N must not authorize revision M != N.  The
    # absolute `decided_on_revision == plan_revision` predicate is deliberately NOT in
    # `gate3.plan.EditPlanRevision.__post_init__` (it only range-checks
    # `1 <= decided_on_revision <= plan_revision` there, which is correct for decisions
    # INHERITED through prior-plan lineage).  The missing equality predicate on that shared
    # constructor is a recorded PRODUCED_CONTRACT_DELTA owned by lanes N/O; this bridge
    # enforces it for the freshly supplied decision without editing that module.
    if getattr(decision, "decided_on_revision", None) != plan_revision:
        raise ValueError("plan revision must match decision revision")

    from gate3.plan import EditPlanRevision

    if plan_revision == 1:
        if prior_revision is not None:
            raise ValueError("revision 1 cannot have a prior revision")
    elif prior_revision is None:
        raise ValueError("revision after 1 requires the immediate prior revision")
    elif (getattr(prior_revision, "plan_id", None) != plan_id
          or getattr(prior_revision, "plan_revision", None) != plan_revision - 1):
        raise ValueError("prior revision must have the same plan_id and immediately precede this revision")
    # F1-A2: the predecessor is LINEAGE EVIDENCE, not a shape.  A duck-typed object exposing the
    # right attribute names would let a caller supply the ``digest`` that ``gate3.plan.new_revision``
    # bakes into the child's ``supersedes``/``derived_from_refs``, so revision provenance could be
    # forged from outside the Gate-3 model.  The protected REAL surface already refuses anything but
    # an ``EditPlanRevision`` (``real_plan.py`` ->
    # ``PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION``); the synthetic bridge enforces the identical
    # predicate rather than trusting ``getattr`` to find shapes.
    if prior_revision is not None and not isinstance(prior_revision, EditPlanRevision):
        raise ValueError("PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION")
    if not source_revision_ids:
        raise ValueError("source revision identity is required")
    if plan_scope == "SYNTHETIC_FIXTURE":
        if getattr(decision, "principal_kind", None) != "SYNTHETIC_HUMAN":
            raise ValueError("synthetic plans require a synthetic-human decision")
        if getattr(decision, "fixture_scope", None) != "SYNTHETIC_FIXTURE":
            raise ValueError("synthetic plans require fixture-scoped decisions")
    if pinned_source_digest is not None:
        declared = refinement.get("source_content_digest")
        if declared != pinned_source_digest:
            raise ValueError("source digest pin does not match refinement")

    # A fixture-addressed human-shaped decision is useful for structural tests,
    # but it is not real editorial authority. Downgrade it to the explicit
    # synthetic scope so Gate-3 cannot accidentally make it export eligible.
    effective_scope = plan_scope
    effective_decision = decision
    if (plan_scope == "REAL" and getattr(decision, "principal_kind", None) != "SYNTHETIC_HUMAN"
            and not bool(getattr(decision, "real_authority_eligible", False))):
        effective_scope = "SYNTHETIC_FIXTURE"
        # Gate-3's structural synthetic scope requires an explicitly synthetic
        # principal. Preserve the caller's non-authoritative decision object,
        # but pin a synthetic projection so it cannot confer real authority.
        try:
            from dataclasses import replace
            effective_decision = replace(decision, principal_kind="SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE")
        except (TypeError, ValueError):
            effective_decision = decision

    # S2-12: the predecessor's scope is compared against the EFFECTIVE (post-downgrade)
    # scope, never the caller's raw plan_scope -- otherwise a legitimately downgraded
    # revision chain would be refused for a scope it never actually claims.
    if prior_revision is not None and getattr(prior_revision, "plan_scope", None) != effective_scope:
        raise ValueError("prior revision must have a compatible plan scope")

    pinned_refinements = {refinement_id: dict(refinement)}
    pinned_decisions = {refinement_id: effective_decision}
    pinned_evidence_digests = {refinement_id: evidence_digest}

    if prior_revision is not None:
        from gate3.plan import new_revision

        # Lineage is derived by the sole production lineage constructor, never re-implemented
        # here: new_revision sets supersedes=prior.digest, derived_from_refs=[prior.digest],
        # prior_revision=prior, and carries forward the prior source_revision_ids /
        # policy_decision_ref when the caller leaves them unset.
        revised = new_revision(
            prior_revision,
            placements=list(placements),
            pinned_refinements=pinned_refinements,
            pinned_decisions=pinned_decisions,
            source_revision_ids=list(source_revision_ids),
            policy_decision_ref=policy_decision_ref,
            pinned_evidence_digests=pinned_evidence_digests,
        )
        # LOAD-BEARING: new_revision IGNORES a caller-supplied plan_revision and derives
        # `prev.plan_revision + 1`.  The chain checks above prove that derived value equals
        # `plan_revision`, so the plan returned here is provably the revision the explicit
        # decision pins.  A silent derivation drift must fail closed rather than return a
        # plan that no decision authorizes.
        if (getattr(revised, "plan_id", None) != plan_id
                or getattr(revised, "plan_revision", None) != plan_revision):
            raise ValueError("derived revision must be the revision the decision pins")
        # F1-A1: the docstring above claims the bridge fails closed on "a silent derivation drift",
        # but plan_id/plan_revision alone do not cover the LINEAGE the factory is contracted to
        # derive.  A factory result whose `supersedes`/`derived_from_refs` name anything other than
        # the predecessor digest would be returned as a plan that claims lineage it does not have,
        # so both are re-checked here rather than trusted from `new_revision`.
        if getattr(revised, "supersedes", None) != prior_revision.digest:
            raise ValueError("supersedes must equal the prior revision digest")
        if list(getattr(revised, "derived_from_refs", None) or []) != [prior_revision.digest]:
            raise ValueError("derived_from_refs must equal the prior revision digest")
        return revised

    return EditPlanRevision(
        plan_id,
        plan_revision,
        list(placements),
        pinned_refinements,
        pinned_decisions,
        list(source_revision_ids),
        plan_scope=effective_scope,
        policy_decision_ref=policy_decision_ref,
        pinned_evidence_digests=pinned_evidence_digests,
    )


# Descriptive convenience names.  Contrary to an earlier comment here, NO in-repo caller uses
# these aliases: the coordinator and the tests import ``editorial_decision``/``build_edit_plan``
# directly.  They are retained only as descriptive spellings of the same objects.
create_editorial_decision = editorial_decision
create_edit_plan = build_edit_plan


__all__ = [
    "build_edit_plan",
    "create_edit_plan",
    "create_editorial_decision",
    "editorial_decision",
]
