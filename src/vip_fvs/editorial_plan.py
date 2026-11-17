"""Editorial decision and edit-plan bridge for the local FVS.

This module deliberately contains no renderer logic.  It turns a refined candidate into
the Gate-3 plan model only after an explicit human (or synthetic-human fixture) decision,
and preserves the evidence/source/policy identities required by that model.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
from pathlib import Path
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


def build_fixture_plan_from_review_bundle(
    bundle_path: str | Path,
    *,
    fixture_provenance_path: str | Path,
    decision: Any,
    plan_id: str,
    plan_revision: int,
    prior_revision: Any = None,
) -> Any:
    """Build a fixture-only plan from a sealed bundle and explicit fixture decision.

    The bundle and its persisted E01 refinement are reloaded at this boundary. A
    synthetic decision is required as input; this function never creates one.
    """
    from gate3.editorial import EditorialDecision

    from .real_plan import build_fixture_plan_artifacts
    from .review_bundle import load_review_bundle

    try:
        raw_bundle = Path(bundle_path).read_bytes()
        record = json.loads(raw_bundle.decode("utf-8"))
        raw_provenance = Path(fixture_provenance_path).read_bytes()
        provenance = json.loads(raw_provenance.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("FIXTURE_PROVENANCE_REQUIRED") from exc
    if (not isinstance(record, Mapping) or not isinstance(record.get("payload"), Mapping)
            or not isinstance(record["payload"].get("source"), Mapping)):
        raise ValueError("FIXTURE_BUNDLE_INVALID")
    source_record = record["payload"]["source"]
    try:
        source_locator = record["payload"]["refinement"]["request_identity"]["request"]["source_locator"]
        source_path = Path(source_locator)
    except (KeyError, TypeError) as exc:
        raise ValueError("FIXTURE_SOURCE_IDENTITY_REQUIRED") from exc
    canonical_provenance = json.dumps(
        provenance, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8") if isinstance(provenance, Mapping) else b""
    if (not isinstance(provenance, Mapping)
            or set(provenance) != {"source_kind", "sha256", "generator"}
            or provenance["source_kind"] != "synthetic"
            or provenance["sha256"] != source_record.get("source_sha256")
            or not isinstance(provenance["generator"], str)
            or not provenance["generator"].strip()
            or raw_provenance not in (canonical_provenance, canonical_provenance + b"\n")):
        raise ValueError("FIXTURE_PROVENANCE_MISMATCH")
    if not source_path.is_absolute() or source_path.is_symlink() or not source_path.is_file():
        raise ValueError("FIXTURE_SOURCE_REQUIRED")

    bundle = load_review_bundle(bundle_path)
    if bundle.current_e01_validated is not True:
        raise ValueError("FIXTURE_BUNDLE_NOT_CURRENT_E01_VALIDATED")
    payload = bundle.payload
    if payload["review_status"] != "AWAITING_EDITORIAL_DECISION" or payload["decision"] is not None:
        raise ValueError("FIXTURE_BUNDLE_NOT_AWAITING_DECISION")
    if (payload["candidate"]["evidence_class"] != "MATCHED"
            or payload["candidate"]["binding_eligible"] is not False):
        raise ValueError("FIXTURE_CANDIDATE_MUST_REMAIN_MATCHED")

    refinement_summary = payload["refinement"]
    if (not isinstance(decision, EditorialDecision)
            or decision.principal_kind != "SYNTHETIC_HUMAN"
            or decision.fixture_scope != "SYNTHETIC_FIXTURE"):
        raise ValueError("FIXTURE_DECISION_REQUIRED")
    if decision.decision_class != "ACCEPT":
        raise ValueError("FIXTURE_DECISION_CLASS_INVALID")
    if decision.decided_on_refinement != refinement_summary["refinement_id"]:
        raise ValueError("FIXTURE_DECISION_REFINEMENT_MISMATCH")
    if decision.decided_on_revision != plan_revision:
        raise ValueError("FIXTURE_DECISION_REVISION_MISMATCH")
    if (decision.accepted_sub_interval_ref is not None
            and decision.accepted_sub_interval_ref != refinement_summary["refinement_id"]):
        raise ValueError("FIXTURE_DECISION_INTERVAL_MISMATCH")

    try:
        evidence_path = Path(refinement_summary["evidence_artifact_ref"])
        refinement = json.loads(evidence_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("FIXTURE_REFINEMENT_ARTIFACT_UNAVAILABLE") from exc
    source = payload["source"]
    interval = refinement_summary["source_pts_interval"]
    timebase = refinement_summary["timebase"]
    if (not isinstance(refinement, Mapping)
            or refinement.get("evidence_class") != "MEASURED"
            or refinement.get("refinement_id") != refinement_summary["refinement_id"]
            or refinement.get("source_revision_id") != source["source_revision_id"]
            or refinement.get("source_content_digest") != source["source_sha256"]
            or refinement.get("stream_index") != source["selected_stream_index"]
            or refinement.get("start_ticks") != interval["start"]
            or refinement.get("end_ticks") != interval["end"]
            or refinement.get("time_base") != timebase
            or refinement.get("evidence_digest") != refinement_summary["evidence_digest"]):
        raise ValueError("FIXTURE_REFINEMENT_BUNDLE_IDENTITY_MISMATCH")

    # These are already pinned in the sealed bundle; expose them in the plan
    # builder's expected shape without changing the E01 evidence projection.
    refinement = {
        **refinement,
        "source_pts_interval": dict(interval),
        "timebase": dict(timebase),
        "selected_stream_index": source["selected_stream_index"],
    }
    return build_fixture_plan_artifacts(
        plan_id=plan_id, plan_revision=plan_revision, decision=decision,
        refinement=refinement, prior_revision=prior_revision,
    )


# Descriptive aliases used by the coordinator and downstream tests.
create_editorial_decision = editorial_decision
create_edit_plan = build_edit_plan


__all__ = [
    "build_edit_plan",
    "build_fixture_plan_from_review_bundle",
    "create_edit_plan",
    "create_editorial_decision",
    "editorial_decision",
]
