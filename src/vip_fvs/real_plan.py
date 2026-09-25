"""Narrow, local REAL-plan bridge for the real-source FVS.

This module deliberately does not render, export, probe media, or alter the
Gate-3 mapping vocabulary.  It converts a sealed review bundle plus an exact
ACCEPT decision into one typed placement and one direct source-PTS mapping.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Mapping

from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision
from gate3.placement import TimelinePlacement
from gate3.rational import TimeBase
from gate3.timeline import TimelineDomain
import gate3.refinement as _gate3_refinement
import gate3.authority as _gate3_authority

from .human_decision import HumanDecisionArtifact
from .review_bundle import ReviewBundle

_SCHEMA_VERSION = "vip_fvs.real_plan.v1"
_RECORD_FIELDS = {"schema_version", "plan", "placement", "mapping", "projected_decision",
                  "plan_digest", "placement_digest", "mapping_digest", "record_digest"}


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _int(value: Any, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


@dataclass(frozen=True)
class SourceTimelineMapping:
    mapping_id: str
    source_refinement_id: str
    source_timebase_num: int
    source_timebase_den: int
    source_start_pts: int
    source_end_pts: int
    timeline_domain: TimelineDomain
    offset_ticks: int
    scale_num: int
    scale_den: int
    record_digest: str = field(default="")

    def __post_init__(self) -> None:
        for name in ("mapping_id", "source_refinement_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be non-empty")
        for name in ("source_timebase_num", "source_timebase_den", "source_start_pts", "source_end_pts",
                     "offset_ticks", "scale_num", "scale_den"):
            _int(getattr(self, name), name)
        if self.source_timebase_num <= 0 or self.source_timebase_den <= 0:
            raise ValueError("source timebase must be positive")
        if self.source_end_pts <= self.source_start_pts:
            raise ValueError("source interval must be non-empty half-open")
        if not isinstance(self.timeline_domain, TimelineDomain):
            raise TypeError("timeline_domain must be a TimelineDomain")
        if (self.timeline_domain.time_base.num, self.timeline_domain.time_base.den) != (
                self.source_timebase_num, self.source_timebase_den):
            raise ValueError("source and timeline timebases must match exactly")
        if self.offset_ticks != -self.source_start_pts or self.scale_num != 1 or self.scale_den != 1:
            raise ValueError("only direct 1/1 source-PTS mapping is admitted")
        expected = self.compute_digest()
        if self.record_digest and self.record_digest != expected:
            raise ValueError("mapping digest mismatch")
        object.__setattr__(self, "record_digest", expected)

    def _preimage(self) -> dict[str, Any]:
        return {"mapping_id": self.mapping_id, "source_refinement_id": self.source_refinement_id,
                "source_timebase_num": self.source_timebase_num, "source_timebase_den": self.source_timebase_den,
                "source_start_pts": self.source_start_pts, "source_end_pts": self.source_end_pts,
                "timeline_domain": {"domain_id": self.timeline_domain.domain_id,
                                    "domain_name": self.timeline_domain.domain_name,
                                    "time_base": {"num": self.timeline_domain.time_base.num,
                                                   "den": self.timeline_domain.time_base.den}},
                "offset_ticks": self.offset_ticks, "scale_num": self.scale_num, "scale_den": self.scale_den}

    def compute_digest(self) -> str:
        return _digest(self._preimage())

    def to_record(self) -> dict[str, Any]:
        return {**self._preimage(), "record_digest": self.record_digest}

    def timeline_tick(self, source_pts: int) -> int:
        _int(source_pts, "source_pts")
        if not self.source_start_pts <= source_pts < self.source_end_pts:
            raise ValueError("source_pts outside half-open mapping interval")
        return source_pts + self.offset_ticks


@dataclass(frozen=True)
class RealPlanArtifacts:
    plan: EditPlanRevision
    placement: TimelinePlacement
    mapping: SourceTimelineMapping
    projected_decision: EditorialDecision
    plan_digest: str
    placement_digest: str
    mapping_digest: str


def _validate_pins(bundle: ReviewBundle, decision: HumanDecisionArtifact) -> dict[str, Any]:
    if not isinstance(bundle, ReviewBundle) or not isinstance(decision, HumanDecisionArtifact):
        raise TypeError("bundle and decision types are required")
    bp = bundle.payload; dp = decision.payload
    if bp["review_status"] != "AWAITING_EDITORIAL_DECISION" or bp["decision"] is not None:
        raise ValueError("bundle is not an undecided sealed review bundle")
    if dp["decision_class"] != "ACCEPT" or dp["disposition"] != "ACCEPTED_FOR_PLAN" or dp["plan_action"] != "BUILD_REAL_PLAN":
        raise ValueError("only ACCEPT decisions can construct a REAL plan")
    checks = (("bundle_record_digest", bundle.record_digest), ("bundle_dependency_digest", bundle.dependency_digest),
              ("refinement_id", bp["refinement"]["refinement_id"]),
              ("refinement_evidence_digest", bp["refinement"]["evidence_digest"]),
              ("source_revision_id", bp["source"]["source_revision_id"]),
              ("source_sha256", bp["source"]["source_sha256"]))
    for field, expected in checks:
        if dp[field] != expected:
            raise ValueError(f"decision {field} pin mismatch")
    accepted = dp.get("accepted_sub_interval_ref")
    if accepted is not None and accepted != bp["refinement"]["refinement_id"]:
        raise ValueError("accepted_sub_interval_ref must equal the reviewed refinement_id")
    return bp


def to_gate3_editorial_decision(decision: HumanDecisionArtifact) -> EditorialDecision:
    if not isinstance(decision, HumanDecisionArtifact) or decision.payload["decision_class"] != "ACCEPT":
        raise ValueError("only ACCEPT may be projected")
    p = decision.payload
    return EditorialDecision(decision_id=p["decision_id"], principal_kind="human", principal_ref=p["principal_ref"],
                             decided_on_refinement=p["refinement_id"], decided_on_revision=p["target_plan_revision"],
                             decision_class="ACCEPT", rationale=p["rationale"],
                             accepted_sub_interval_ref=p["accepted_sub_interval_ref"])


def _construct_real_plan(*, plan_id: str, plan_revision: int, placement: TimelinePlacement,
                         refinement_id: str, refinement: Mapping[str, Any],
                         projected: EditorialDecision, source_revision_ids: list[str],
                         evidence_digest: str,
                         supersedes: str | None = None,
                         derived_from_refs: list[str] | None = None,
                         prior_revision: Any | None = None) -> EditPlanRevision:
    """Construct a REAL plan using Gate-3's imported production predicate."""
    return EditPlanRevision(
        plan_id, plan_revision, [placement], {refinement_id: refinement},
        {refinement_id: projected}, source_revision_ids, plan_scope="REAL",
        supersedes=supersedes, derived_from_refs=list(derived_from_refs or ()),
        prior_revision=prior_revision,
        pinned_evidence_digests={refinement_id: evidence_digest},
    )


def _load_authoritative_refinement(summary: Mapping[str, Any], source: Mapping[str, Any]) -> dict[str, Any]:
    """Resolve the full byte-bound refinement pinned by a ReviewBundle summary."""
    ref_path = Path(str(summary.get("evidence_artifact_ref", "")))
    try:
        raw = ref_path.read_bytes()
        record = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("authoritative refinement artifact unavailable") from exc
    if not isinstance(record, dict):
        raise ValueError("authoritative refinement evidence digest mismatch")
    recomputed = _gate3_authority.assert_evidence_digest(_gate3_authority.RECORD_KIND_REFINEMENT, record)
    if not isinstance(recomputed, str) or recomputed != record.get("evidence_digest") or recomputed != summary.get("evidence_digest"):
        raise ValueError("authoritative refinement evidence digest mismatch")
    if (record.get("source_probe_artifact_ref") != source.get("probe_artifact_ref") or
            record.get("source_probe_digest") != source.get("probe_digest")):
        raise ValueError("authoritative refinement source probe authority mismatch")
    if _gate3_refinement.is_binding_eligible(record) is not True:
        raise ValueError("authoritative refinement is not binding eligible")
    interval = summary["source_pts_interval"]
    if any((record.get(k) != v) for k, v in {
        "refinement_id": summary["refinement_id"],
        "source_revision_id": summary["source_revision_id"],
        "stream_index": summary["selected_stream_index"],
        "start_ticks": interval["start"], "end_ticks": interval["end"],
        "source_content_digest": None,
    }.items() if k != "source_content_digest"):
        raise ValueError("authoritative refinement summary mismatch")
    if record.get("time_base") != summary.get("timebase"):
        raise ValueError("authoritative refinement timebase mismatch")
    return record


def build_real_edit_plan(bundle: ReviewBundle, decision: HumanDecisionArtifact, *, plan_id: str,
                         plan_revision: int, pinned_evidence_digests: Mapping[str, str] | None = None,
                         policy_decision_ref: str | None = None,
                         prior_revision: EditPlanRevision | None = None) -> RealPlanArtifacts:
    bp = _validate_pins(bundle, decision)
    if not isinstance(plan_id, str) or not plan_id.strip() or isinstance(plan_revision, bool) or not isinstance(plan_revision, int) or plan_revision < 1:
        raise ValueError("plan identity is invalid")
    if policy_decision_ref is not None:
        raise ValueError("Task 5 cannot fabricate policy authority")
    if prior_revision is not None and not isinstance(prior_revision, EditPlanRevision):
        raise ValueError("PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION")
    if plan_revision == 1:
        if prior_revision is not None:
            raise ValueError("PLAN_REVISION_1_CANNOT_HAVE_PRIOR_REVISION")
    elif prior_revision is None:
        raise ValueError("PLAN_REVISION_AFTER_1_REQUIRES_IMMEDIATE_PRIOR_REVISION")
    else:
        if prior_revision.plan_revision != plan_revision - 1:
            raise ValueError("PRIOR_REVISION_MUST_IMMEDIATELY_PRECEDE_THIS_REVISION")
        if prior_revision.plan_id != plan_id:
            raise ValueError("PRIOR_REVISION_MUST_SHARE_PLAN_ID")
        if prior_revision.plan_scope != "REAL":
            raise ValueError("PRIOR_REVISION_MUST_HAVE_COMPATIBLE_PLAN_SCOPE")
    summary = bp["refinement"]
    full_ref = _load_authoritative_refinement(summary, bp["source"])
    if full_ref.get("source_content_digest") != bp["source"]["source_sha256"]:
        raise ValueError("authoritative refinement source digest mismatch")
    rid = summary["refinement_id"]
    if pinned_evidence_digests is not None and dict(pinned_evidence_digests) != {rid: summary["evidence_digest"]}:
        raise ValueError("evidence pin mismatch")
    # Re-measure through Gate-3's binding predicate.  The tests use a synthetic
    # measured seam; no source bytes or provider are accessed here.
    ref = {
        **full_ref,
        "source_pts_interval": dict(summary["source_pts_interval"]),
        "timebase": dict(summary["timebase"]),
        "selected_stream_index": summary["selected_stream_index"],
        "evidence_artifact_ref": summary["evidence_artifact_ref"],
        "evidence_digest": summary["evidence_digest"],
    }
    interval = ref["source_pts_interval"]
    if interval["time_domain"] != "source_pts" or interval["endpoint_semantics"] != "half_open":
        raise ValueError("source authority must be integer source PTS")
    start, end = interval["start"], interval["end"]
    _int(start, "source start"); _int(end, "source end")
    if end <= start or ref["timebase"] != bp["source"]["timebase"]:
        raise ValueError("invalid measured source interval")
    mapping = SourceTimelineMapping("mapping-" + plan_id, rid, ref["timebase"]["num"], ref["timebase"]["den"], start, end,
                                    TimelineDomain(plan_id + "-timeline", TimeBase(ref["timebase"]["num"], ref["timebase"]["den"])),
                                    -start, 1, 1)
    projected = to_gate3_editorial_decision(decision)
    # D-REALPLAN-1: the newly supplied decision must target this exact revision.
    # Gate-3's own bound is `1 <= decided_on_revision <= plan_revision` and stays
    # untouched because it is correct for decisions INHERITED through prior-plan
    # lineage; it cannot substitute for this exact predicate, and an older-target
    # decision must never be newly supplied as the authority for a higher revision.
    if projected.decided_on_revision != plan_revision:
        raise ValueError("PLAN_REVISION_MUST_MATCH_DECISION_REVISION")
    placement = TimelinePlacement("placement-" + plan_id, plan_id, plan_revision, rid, projected.decision_id,
                                  "V1", 0, 0, end - start, mapping.mapping_id, mapping.timeline_domain)
    placement_digest = _digest(placement.to_record())
    if prior_revision is None:
        plan = _construct_real_plan(
            plan_id=plan_id, plan_revision=plan_revision, placement=placement,
            refinement_id=rid, refinement=ref, projected=projected,
            source_revision_ids=[ref["source_revision_id"]],
            evidence_digest=ref["evidence_digest"],
        )
    else:
        # An explicit prior revision advances through Gate-3's own constructor so
        # that supersedes/derived_from_refs/prior_revision and the plan_id and
        # revision continuity are enforced by Gate-3 rather than re-implemented.
        from gate3.plan import new_revision

        plan = new_revision(
            prior_revision,
            placements=[placement],
            pinned_refinements={rid: ref},
            pinned_decisions={rid: projected},
            source_revision_ids=[ref["source_revision_id"]],
            pinned_evidence_digests={rid: ref["evidence_digest"]},
        )
    return RealPlanArtifacts(plan, placement, mapping, projected, plan.digest, placement_digest, mapping.record_digest)


def save_real_plan(artifacts: RealPlanArtifacts, path: str | os.PathLike[str]) -> Path:
    if not isinstance(artifacts, RealPlanArtifacts): raise TypeError("artifacts required")
    record = {"schema_version": _SCHEMA_VERSION, "plan": artifacts.plan.to_record(),
              "placement": artifacts.placement.to_record(), "mapping": artifacts.mapping.to_record(),
              "projected_decision": artifacts.projected_decision.to_record(), "plan_digest": artifacts.plan_digest,
              "placement_digest": artifacts.placement_digest, "mapping_digest": artifacts.mapping_digest}
    record["record_digest"] = _digest(record)
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        existing = load_real_plan(target)
        if existing.plan_digest == artifacts.plan_digest and existing.placement_digest == artifacts.placement_digest and existing.mapping_digest == artifacts.mapping_digest:
            return target
        raise ValueError("sealed real plan differs")
    fd, tmp = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"); fh.flush(); os.fsync(fh.fileno())
    try:
        os.link(tmp, target)
    except FileExistsError:
        existing = load_real_plan(target)
        if existing.plan_digest == artifacts.plan_digest and existing.placement_digest == artifacts.placement_digest and existing.mapping_digest == artifacts.mapping_digest:
            return target
        raise ValueError("sealed real plan differs")
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
    directory_fd = os.open(target.parent, os.O_RDONLY)
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)
    return target


def load_real_plan(path: str | os.PathLike[str]) -> RealPlanArtifacts:
    raw = Path(path).read_bytes()
    if not raw.endswith(b"\n"): raise ValueError("real plan is not sealed canonical JSON")
    try:
        record = json.loads(raw[:-1].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid real plan JSON") from exc
    if not isinstance(record, dict) or set(record) != _RECORD_FIELDS:
        raise ValueError("real plan envelope keys mismatch")
    if record.get("schema_version") != _SCHEMA_VERSION:
        raise ValueError("unexpected real plan schema version")
    if not raw.endswith(b"\n") or _canonical(record) + b"\n" != raw:
        raise ValueError("real plan is not canonical sealed JSON")
    supplied = record.pop("record_digest", None)
    if supplied != _digest(record): raise ValueError("real plan record digest mismatch")
    # D-REALPLAN-1 (raw lineage first): classify the sealed plan's raw lineage
    # BEFORE any Gate-3 object is constructed and before the plan-digest
    # comparison.  EditPlanRevision.__post_init__ rejects a malformed `supersedes`
    # with its own generic message, and SourceTimelineMapping/TimelinePlacement/
    # EditorialDecision can raise their own ValueError for unrelated malformed
    # fields, so classifying first is what guarantees the frozen Root-G refusal
    # code is not masked by a constructor-side error.  `plan.digest` is also
    # computed over `supersedes`, so this must precede that comparison.
    pr = record["plan"]
    raw_revision = pr.get("plan_revision")
    raw_supersedes = pr.get("supersedes")
    raw_derived_value = pr.get("derived_from_refs", [])
    if not isinstance(raw_derived_value, list):
        raise ValueError("REAL_PLAN_LINEAGE_READBACK_MISMATCH")
    raw_derived = list(raw_derived_value)
    if isinstance(raw_revision, bool) or not isinstance(raw_revision, int):
        raise ValueError("REAL_PLAN_LINEAGE_READBACK_MISMATCH")
    if raw_revision == 1:
        if raw_supersedes is not None or raw_derived:
            raise ValueError("REAL_PLAN_LINEAGE_READBACK_MISMATCH")
    elif raw_revision > 1:
        if (not isinstance(raw_supersedes, str)
                or re.fullmatch(r"[0-9a-f]+", raw_supersedes) is None
                or raw_derived != [raw_supersedes]):
            raise ValueError("REAL_PLAN_LINEAGE_READBACK_MISMATCH")
    else:
        raise ValueError("REAL_PLAN_LINEAGE_READBACK_MISMATCH")
    m = record["mapping"]; domain = m["timeline_domain"]; tb = domain["time_base"]
    mapping = SourceTimelineMapping(m["mapping_id"], m["source_refinement_id"], m["source_timebase_num"], m["source_timebase_den"], m["source_start_pts"], m["source_end_pts"], TimelineDomain(domain["domain_id"], TimeBase(tb["num"], tb["den"]), domain["domain_name"]), m["offset_ticks"], m["scale_num"], m["scale_den"], m["record_digest"])
    p = record["placement"]; ptb = p["timeline_domain"]["time_base"]
    placement = TimelinePlacement(p["placement_id"], p["plan_id"], p["plan_revision"], p["source_interval_ref"], p["editorial_decision_ref"], p["track"], p["order_index"], p["timeline_start_ticks"], p["timeline_end_ticks"], p["mapping_artifact_ref"], TimelineDomain(p["timeline_domain"]["domain_id"], TimeBase(ptb["num"], ptb["den"]), p["timeline_domain"].get("domain_name", "timeline_time")))
    d = record["projected_decision"]; projected = EditorialDecision(d["decision_id"], d["principal_kind"], d["principal_ref"], d["decided_on_refinement"], d["decided_on_revision"], d["decision_class"], d["rationale"], d.get("options_considered", []), accepted_sub_interval_ref=d.get("accepted_sub_interval_ref"))
    pr = record["plan"]; rid = next(iter(pr["pinned_refinements"]))
    plan = _construct_real_plan(
        plan_id=pr["plan_id"], plan_revision=pr["plan_revision"],
        placement=placement, refinement_id=rid,
        refinement=pr["pinned_refinements"][rid], projected=projected,
        source_revision_ids=pr["source_revision_ids"],
        evidence_digest=pr["pinned_evidence_digests"][rid],
        supersedes=raw_supersedes, derived_from_refs=raw_derived,
    )
    if plan.to_record() != record["plan"]: raise ValueError("plan readback mismatch")
    if record["plan_digest"] != plan.digest: raise ValueError("plan digest mismatch")
    expected_placement_digest = _digest(placement.to_record())
    if record["placement_digest"] != expected_placement_digest: raise ValueError("placement digest mismatch")
    if record["mapping_digest"] != mapping.record_digest: raise ValueError("mapping digest mismatch")
    if placement.mapping_artifact_ref != mapping.mapping_id:
        raise ValueError("placement mapping link mismatch")
    if placement.plan_id != plan.plan_id or placement.plan_revision != plan.plan_revision:
        raise ValueError("placement plan link mismatch")
    if placement.source_interval_ref != mapping.source_refinement_id:
        raise ValueError("placement refinement link mismatch")
    if placement.editorial_decision_ref != projected.decision_id:
        raise ValueError("placement decision link mismatch")
    if placement.timeline_domain != mapping.timeline_domain:
        raise ValueError("placement timeline domain mismatch")
    if not any(getattr(item, "placement_id", None) == placement.placement_id for item in plan.placements):
        raise ValueError("placement is not pinned by plan")
    rid = mapping.source_refinement_id
    if rid not in plan.pinned_refinements or rid not in plan.pinned_decisions:
        raise ValueError("plan authority links mismatch")
    return RealPlanArtifacts(plan, placement, mapping, projected, record["plan_digest"], record["placement_digest"], record["mapping_digest"])


__all__ = ["SourceTimelineMapping", "RealPlanArtifacts", "to_gate3_editorial_decision", "build_real_edit_plan", "save_real_plan", "load_real_plan"]
