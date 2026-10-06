"""Editorial decision and edit-plan bridge for the local FVS.

This module deliberately contains no renderer logic.  It turns a refined candidate into
the Gate-3 plan model only after an explicit human (or synthetic-human fixture) decision,
and preserves the evidence/source/policy identities required by that model.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class EditorialSelection:
    """One sealed review and its current human decision for plan assembly."""
    bundle: Any
    decision: Any
    track: str = "V1"


@dataclass(frozen=True)
class EditorialPlanArtifacts:
    plan: Any
    placements: tuple[Any, ...]
    mappings: tuple[Any, ...]
    projected_decisions: tuple[Any, ...]
    plan_digest: str
    placement_digests: tuple[str, ...]
    mapping_digests: tuple[str, ...]


def _canonical_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_editorial_plan(*, plan_id: str, plan_revision: int,
                         selections: Sequence[EditorialSelection],
                         prior_revision: Any | None = None,
                         policy_decision_ref: str | None = None) -> EditorialPlanArtifacts:
    """Assemble one or more exact accepted selections into a deterministic plan.

    Placement is sequential in input order in one source-timebase timeline. The function
    reuses the real-source bridge's sealed-bundle, byte-bound refinement and decision
    validators, while keeping its legacy one-selection API unchanged.
    """
    if not isinstance(plan_id, str) or not plan_id.strip() or isinstance(plan_revision, bool) or not isinstance(plan_revision, int) or plan_revision < 1:
        raise ValueError("plan identity is invalid")
    if not isinstance(selections, Sequence) or isinstance(selections, (str, bytes)) or not selections:
        raise ValueError("at least one editorial selection is required")
    if policy_decision_ref is not None:
        raise ValueError("Task 5 cannot fabricate policy authority")

    from gate3.placement import TimelinePlacement
    from gate3.rational import TimeBase
    from gate3.timeline import TimelineDomain
    from gate3.plan import EditPlanRevision, new_revision
    from .real_plan import (SourceTimelineMapping, _construct_real_plan,
                            _load_authoritative_refinement, _validate_pins,
                            to_gate3_editorial_decision)

    normalized = []
    timebase = None
    for selection in selections:
        if not isinstance(selection, EditorialSelection):
            raise TypeError("selections must contain EditorialSelection records")
        if not isinstance(selection.track, str) or not selection.track.strip():
            raise ValueError("selection track must be non-empty")
        bp = _validate_pins(selection.bundle, selection.decision)
        projected = to_gate3_editorial_decision(selection.decision)
        if projected.decision_class != "ACCEPT" or projected.decided_on_revision != plan_revision:
            raise ValueError("each decision must be ACCEPT for the exact plan revision")
        full_ref = _load_authoritative_refinement(bp["refinement"], bp["source"])
        if full_ref.get("source_content_digest") != bp["source"]["source_sha256"]:
            raise ValueError("authoritative refinement source digest mismatch")
        summary = bp["refinement"]
        if summary["evidence_class"] != "MEASURED" or summary["status"] != "MEASURED":
            raise ValueError("binding-eligible MEASURED refinement is required")
        current_tb = (summary["timebase"]["num"], summary["timebase"]["den"])
        if timebase is None:
            timebase = current_tb
        elif current_tb != timebase:
            raise ValueError("selections require one compatible timeline timebase")
        ref = {**full_ref, "source_pts_interval": dict(summary["source_pts_interval"]),
               "timebase": dict(summary["timebase"]),
               "selected_stream_index": summary["selected_stream_index"],
               "evidence_artifact_ref": summary["evidence_artifact_ref"],
               "evidence_digest": summary["evidence_digest"]}
        interval = ref["source_pts_interval"]
        if interval.get("time_domain") != "source_pts" or interval.get("endpoint_semantics") != "half_open":
            raise ValueError("source authority must be integer source PTS with half-open endpoints")
        start, end = interval["start"], interval["end"]
        if isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool) or not isinstance(end, int) or end <= start:
            raise ValueError("invalid measured source interval")
        normalized.append((selection, bp, ref, projected, start, end))

    domain = TimelineDomain(plan_id + "-timeline", TimeBase(*timebase))
    cursor = 0
    placements, mappings, decisions = [], [], []
    refinements, projected_decisions, evidence_pins = {}, {}, {}
    source_ids = []
    for index, (selection, bp, ref, projected, start, end) in enumerate(normalized):
        rid = ref["refinement_id"]
        identity = _canonical_digest({"plan_id": plan_id, "revision": plan_revision,
                                      "selection_index": index,
                                      "bundle": selection.bundle.record_digest, "refinement": rid,
                                      "decision": selection.decision.record_digest})
        mapping = SourceTimelineMapping("mapping-" + identity[:24], rid, timebase[0], timebase[1],
                                        start, end, domain, -start, 1, 1)
        placement = TimelinePlacement("placement-" + identity[:24], plan_id, plan_revision, rid,
                                      projected.decision_id, selection.track, index, cursor,
                                      cursor + (end - start), mapping.mapping_id, domain)
        cursor += end - start
        placements.append(placement); mappings.append(mapping); decisions.append(projected)
        refinements[rid] = ref; projected_decisions[rid] = projected
        evidence_pins[rid] = ref["evidence_digest"]
        if ref["source_revision_id"] not in source_ids:
            source_ids.append(ref["source_revision_id"])

    if plan_revision == 1:
        if prior_revision is not None:
            raise ValueError("PLAN_REVISION_1_CANNOT_HAVE_PRIOR_REVISION")
        plan = _construct_real_plan(plan_id=plan_id, plan_revision=plan_revision,
                                    placement=placements[0], refinement_id=next(iter(refinements)),
                                    refinement=next(iter(refinements.values())), projected=decisions[0],
                                    source_revision_ids=source_ids,
                                    evidence_digest=next(iter(evidence_pins.values())))
        if len(placements) > 1:
            plan = EditPlanRevision(plan_id, plan_revision, placements, refinements,
                                    projected_decisions, source_ids, plan_scope="REAL",
                                    pinned_evidence_digests=evidence_pins)
    else:
        if not isinstance(prior_revision, EditPlanRevision) or prior_revision.plan_revision != plan_revision - 1 or prior_revision.plan_id != plan_id or prior_revision.plan_scope != "REAL":
            raise ValueError("an immediate prior REAL revision with the same plan_id is required")
        plan = new_revision(prior_revision, placements=placements, pinned_refinements=refinements,
                            pinned_decisions=projected_decisions, source_revision_ids=source_ids,
                            pinned_evidence_digests=evidence_pins)
    p_digests = tuple(_canonical_digest(p.to_record()) for p in placements)
    m_digests = tuple(m.record_digest for m in mappings)
    return EditorialPlanArtifacts(plan, tuple(placements), tuple(mappings), tuple(decisions),
                                  plan.digest, p_digests, m_digests)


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
) -> Any:
    """Build a versioned Gate-3 plan with all authority pins explicit.

    ``EditPlanRevision`` performs the authoritative refinement, decision, and overlap
    checks.  This bridge supplies its maps and refuses ambiguous/missing identity pins
    before construction.  Synthetic plans remain structurally useful but cannot become
    export eligible under the Gate-3 model.
    """
    if not isinstance(refinement, Mapping):
        raise TypeError("refinement must be a mapping")
    refinement_id = refinement.get("refinement_id")
    evidence_digest = refinement.get("evidence_digest")
    if not isinstance(refinement_id, str) or not refinement_id:
        raise ValueError("refinement_id is required")
    if not isinstance(evidence_digest, str) or not evidence_digest:
        raise ValueError("evidence_digest is required")
    if decision is None:
        raise ValueError("an explicit editorial decision is required")
    if getattr(decision, "decided_on_refinement", None) != refinement_id:
        raise ValueError("decision must bind the selected refinement")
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

    from gate3.plan import EditPlanRevision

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

    return EditPlanRevision(
        plan_id,
        plan_revision,
        list(placements),
        {refinement_id: dict(refinement)},
        {refinement_id: effective_decision},
        list(source_revision_ids),
        plan_scope=effective_scope,
        policy_decision_ref=policy_decision_ref,
        pinned_evidence_digests={refinement_id: evidence_digest},
    )


# Descriptive aliases used by the coordinator and downstream tests.
create_editorial_decision = editorial_decision
create_edit_plan = build_edit_plan


__all__ = [
    "EditorialPlanArtifacts",
    "EditorialSelection",
    "build_editorial_plan",
    "build_edit_plan",
    "create_edit_plan",
    "create_editorial_decision",
    "editorial_decision",
]
