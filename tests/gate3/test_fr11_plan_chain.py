"""FR-11 RED module — immutable/versioned plan chain and exact cross-links.

Lane: R11-fr11-plan-chain (kind RED, tests only)
Run:  run-20260914-gate3-selected-implementation-v1
Base SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331

Authority
---------
``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md``
  §2 frozen invariants: "synthetic human structural testing does not create real
  editorial authority"; "no production eligibility from synthetic or merely
  REAL-scoped structural records".
  §4 FR-11 required result: "deep immutable/versioned records; binding-eligible
  refinement consumption; exact decision/refinement/source links; valid
  supersession identity; structural scope never implies production authorization."
  §4 FR-11 acceptance: "post-construction mutation cannot alter prior revision;
  mismatched links/supersession reject; no synthetic/REAL-scoped plan becomes
  production-export authorized."
``root/R-02-cross-fr-rulings.md`` R-02.h (binding on this lane): ``export_eligible``
  must not be a function of ``plan_scope`` alone; it must require an explicit
  production-authorization record that does not exist in the current schema/API.
``root/R-01-appendix-a13-baseline-probe.md`` R-01.b/R-01.c: the
  ``PreRevisionRecord`` producer signature defect is FR-11's to fix and is
  asserted by FR-10's Appendix A.13 acceptance test.

Test classes in this module
---------------------------
* intended RED (fails on the base SHA for the stated authority-derived reason);
* ``test_control_*`` / ``ALREADY_PASSES`` (must stay green — they are the positive
  controls that stop a GREEN from over-rejecting or from hard-coding False);
* ``test_control_plan_with_production_authorization_may_be_export_eligible`` was a
  required positive control whose interface did not exist pre-fix (INTERFACE_ASSUMED,
  memo §9).  It has been RESHAPED twice: first by the root under ``R-15.c`` (its original
  construction supplied a ``policy_decision_ref`` that resolved to no pinned decision and
  asserted export eligibility, i.e. it asserted the FX-5 exploit), and then by the owner's
  FINAL naming ruling / Spec §20.3 (Task 12, closing B55).  The pre-Task-12 form asserted
  that a plan pinning a bare ``EditorialDecision(principal_kind="human", ...)`` could be
  ``export_eligible``; that is exactly the B55 exploit, because a bare principal string is
  not evidence-backed authority.  It now asserts the two-property split.

No production file is touched by this lane.
"""

import atexit
import json
import shutil
import tempfile
import unittest
from collections.abc import Mapping

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.plan import EditPlanRevision, new_revision
from gate3.prerevision import PreRevisionRecord, ResolvedInterval, resolve_prerevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine

SOURCE_REVISION = "revA"
BINDING_TIME_DOMAIN = "source_pts"
NON_BINDING_TIME_DOMAIN = "semantic_seconds"

# ---------------------------------------------------------------------------------------
# R-14 fixture correction, superseded by the FX-2 owner ruling (ledger sec.16).
#
# R-14 gave this fixture a *self-consistent* C2 named-byte entry while `is_binding_eligible`
# was a record-shape predicate.  The FX-2 ruling establishes that a shape-only declaration
# must not create binding authority, so the fixture is now built from REAL named synthetic
# bytes: `refine(..., container_path=...)` emits the FR-01 byte-bound entry, and the
# authoritative predicate re-measures those bytes.  Every assertion in this module is
# unchanged; only this construction is.  See root/R-14-fx2-binding-authority.md.
# ---------------------------------------------------------------------------------------
_FIXTURE_DIR = tempfile.mkdtemp(prefix="gate3-fr11-binding-")
atexit.register(shutil.rmtree, _FIXTURE_DIR, ignore_errors=True)
_NAMED_BYTES = generate_fixture("cfr_4s_shape", _FIXTURE_DIR, out_name="binding.mp4")
_MEASURED = parse_iso_bmff_timing(_NAMED_BYTES["path"])
_FIXTURE_TOOL = {"name": "gate3-fr11-fixture", "version": "0.1"}


def _byte_bound_record(*, time_domain, retained_enumeration):
    """A genuine FR-01 byte-bound refinement over the module's named synthetic bytes."""
    table = PtsTable(TimeBase(1, _MEASURED["media_timescale"]), tuple(_MEASURED["pts_ticks"]))
    requested = ((0, len(table.ticks)) if time_domain == "source_frame"
                 else (_MEASURED["pts_ticks"][0], _MEASURED["pts_ticks"][4]))
    record = refine(
        table, requested, attempt_id="fr11-fixture", tool_identity=_FIXTURE_TOOL,
        time_domain=time_domain,
        precision="source-frame" if time_domain == "source_frame" else "source-pts",
        retain_enumeration=retained_enumeration, source_revision_id=SOURCE_REVISION,
        source_content_digest=_NAMED_BYTES["sha256"], stream_index=0,
        container_path=_NAMED_BYTES["path"])
    if "blocked" in record:
        raise AssertionError(f"the FR-11 named-byte fixture was refused: {record!r}")
    return record

# The Task-12 owner ruling retires this interface search: the control no longer looks for a
# parameter that flips ``export_eligible``, because at this maturity NO bare principal — and no
# parameter name — can confer actual production/export authority.  The two-property split is the
# control surface now.


def binding_ref(refinement_id="r", source_revision_id=SOURCE_REVISION,
                time_domain=BINDING_TIME_DOMAIN, evidence_class="MEASURED",
                retained_enumeration=True):
    """A byte-bound refinement record that ``gate3.refinement.is_binding_eligible`` admits.

    Built from the module's real named synthetic bytes (see the fixture-correction note above);
    the record carries the FR-01 byte-bound entry, so the authoritative predicate can re-measure
    the named bytes.  Callers may still override the identity/link fields the negative cases need,
    exactly as before.
    """
    base_domain = time_domain if time_domain in ("source_pts", "source_frame") else BINDING_TIME_DOMAIN
    record = dict(_byte_bound_record(time_domain=base_domain,
                                     retained_enumeration=retained_enumeration))
    record["refinement_id"] = refinement_id
    record["source_revision_id"] = source_revision_id
    record["evidence_class"] = evidence_class
    record["time_domain"] = time_domain
    return record


def human_decision(decision_id="d", refinement_id="r", plan_revision=1,
                   options=("keep",)):
    return EditorialDecision(decision_id, "human", "editor://principal/1",
                             refinement_id, plan_revision, "ACCEPT",
                             "authority-derived rationale", list(options))


def fixture_decision(decision_id="d", refinement_id="r", plan_revision=1):
    return EditorialDecision(decision_id, "SYNTHETIC_HUMAN", "fixture://principal/1",
                             refinement_id, plan_revision, "ACCEPT",
                             "synthetic structural fixture", ["keep"],
                             fixture_scope="SYNTHETIC_FIXTURE")


def placement(placement_id="p1", track="V1"):
    return {"placement_id": placement_id, "track": track}


def record_snapshot(plan):
    """Materialise the plan's emitted record so later mutation is observable."""
    return json.dumps(plan.to_record(), sort_keys=True, default=str)


class Fr11PlanChain(unittest.TestCase):
    def build_plan(self, *, plan_id="P", plan_revision=1, placements=None,
                   refinement=None, decision=None, source_revision_ids=(SOURCE_REVISION,),
                   supersedes=None, plan_scope="REAL", **extra):
        refinements = {"r": binding_ref() if refinement is None else refinement}
        if decision is None:
            decision = (fixture_decision(plan_revision=plan_revision)
                        if plan_scope == "SYNTHETIC_FIXTURE"
                        else human_decision(plan_revision=plan_revision))
        decisions = {"r": decision}
        if placements is None:
            placements = [placement()]
        # Task 13 (Spec §16): the authority pin is the pair (refinement_id, evidence_digest).
        # ``binding_ref`` is produced through ``gate3.refinement.refine`` and already carries
        # ``evidence_digest``; a refinement that does not (or that fails the authoritative
        # binding predicate) still fails closed inside ``EditPlanRevision.__post_init__``.
        # No assertion in this module changed — only this construction did.
        pinned_evidence_digests = {rid: (ref.get("evidence_digest")
                                         if isinstance(ref, Mapping) else None)
                                   for rid, ref in refinements.items()}
        return EditPlanRevision(plan_id, plan_revision, placements, refinements,
                                decisions, list(source_revision_ids), supersedes, [],
                                plan_scope, pinned_evidence_digests=pinned_evidence_digests,
                                **extra)

    # ------------------------------------------------------------------ #
    # 1. Deep immutability: post-construction mutation cannot alter a     #
    #    prior revision (FR-11 acceptance clause 1).                      #
    # ------------------------------------------------------------------ #

    def test_deep_immutability_placement_element_mutation_cannot_alter_prior_revision(self):
        """plan.py:10 copies only the top level; placement elements stay caller-aliased."""
        placements = [placement("p1"), placement("p2", track="V2")]
        plan = self.build_plan(placements=placements)
        before_digest = plan.digest
        before_record = record_snapshot(plan)
        placements[1]["placement_id"] = "TAMPERED"
        self.assertEqual(
            before_digest, plan.digest,
            "post-construction mutation of a caller-held placement element changed the "
            "prior revision digest: plan.py:10 binds the caller's list of mutable dicts")
        self.assertEqual(
            before_record, record_snapshot(plan),
            "post-construction mutation of a caller-held placement element changed the "
            "prior revision's emitted record")

    def test_deep_immutability_refinement_dict_mutation_cannot_alter_prior_revision(self):
        """plan.py:10 dict(...) keeps the caller's refinement dict objects."""
        refinement = binding_ref()
        plan = self.build_plan(refinement=refinement)
        before_digest = plan.digest
        before_record = record_snapshot(plan)
        refinement["evidence_class"] = "VISUALLY_OBSERVED"
        refinement["time_domain"] = NON_BINDING_TIME_DOMAIN
        refinement["refinement_id"] = "r2"
        self.assertEqual(
            before_digest, plan.digest,
            "post-construction mutation of a caller-held refinement dict changed the prior "
            "revision digest: plan.py:10 aliases the refinement record")
        self.assertEqual(
            before_record, record_snapshot(plan),
            "post-construction mutation of a caller-held refinement dict changed the prior "
            "revision's emitted record")

    def test_deep_immutability_decision_options_mutation_cannot_alter_prior_revision(self):
        """editorial.py:5 keeps the caller's options_considered list; plan.py:10 aliases it."""
        decision = human_decision(options=["keep"])
        plan = self.build_plan(decision=decision)
        before_record = record_snapshot(plan)
        decision.options_considered.append("INJECTED_AFTER_CONSTRUCTION")
        self.assertEqual(
            before_record, record_snapshot(plan),
            "post-construction mutation of a caller-held EditorialDecision.options_considered "
            "list changed the prior revision's emitted record")

    def test_to_record_does_not_alias_internal_state(self):
        """plan.py:28 emits list(...)/dict(...) aliases of mutable internals."""
        plan = self.build_plan(placements=[{"placement_id": "p1", "track": "V1",
                                            "timeline_start_ticks": 0, "timeline_end_ticks": 100,
                                            "timeline_domain": {"domain_id": "T", "time_base": {"num": 1, "den": 25}}}])
        record = plan.to_record()
        with self.subTest(alias="pinned_refinements value"):
            record["pinned_refinements"]["r"]["evidence_class"] = "VISUALLY_OBSERVED"
            self.assertEqual(
                "MEASURED", plan.pinned_refinements["r"]["evidence_class"],
                "to_record() leaks the plan's internal refinement record to its caller")
        with self.subTest(alias="pinned_refinements mapping"):
            record["pinned_refinements"]["injected"] = {"refinement_id": "injected"}
            self.assertNotIn(
                "injected", plan.pinned_refinements,
                "to_record() leaks the plan's internal pinned_refinements mapping to its caller")
        with self.subTest(alias="placements element"):
            # A.6 emits placement-id strings (Appendix A.6, implementation plan line 7957);
            # the emitted list must therefore not alias the internal placement records.
            record["placements"].append("INJECTED")
            self.assertEqual(
                1, len(plan.placements),
                "to_record() leaks the plan's internal placement list to its caller")
            self.assertEqual(
                "p1", plan.placements[0]["placement_id"],
                "to_record() leaks the plan's internal placement element to its caller")

    # ------------------------------------------------------------------ #
    # 2. Binding-eligible refinement consumption (FR-11 required result). #
    # ------------------------------------------------------------------ #

    def test_rejects_refinement_with_produced_flag_only(self):
        """plan.py:14 checks only the produced_by_gate3_refinement_attempt flag."""
        refinement = {"produced_by_gate3_refinement_attempt": True}
        self.assertFalse(is_binding_eligible(refinement),
                         "gate3.refinement.is_binding_eligible must reject a flag-only record")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=refinement)

    def test_rejects_refinement_with_non_binding_evidence_class(self):
        """An EDITORIAL_INFERENCE/semantic_seconds refinement is not binding-eligible."""
        refinement = binding_ref(evidence_class="EDITORIAL_INFERENCE",
                                 time_domain=NON_BINDING_TIME_DOMAIN)
        self.assertFalse(is_binding_eligible(refinement),
                         "gate3.refinement.is_binding_eligible must reject a non-MEASURED, "
                         "non-source-native refinement")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=refinement)

    def test_rejects_source_frame_refinement_without_retained_enumeration(self):
        """source_frame is binding only under retained presentation enumeration."""
        refinement = binding_ref(time_domain="source_frame", retained_enumeration=False)
        self.assertFalse(is_binding_eligible(refinement),
                         "gate3.refinement.is_binding_eligible must reject a source_frame "
                         "record with retained_enumeration False")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=refinement)

    # ------------------------------------------------------------------ #
    # 3. Exact decision/refinement/source cross-links (plan.py:13-18).    #
    # ------------------------------------------------------------------ #

    def test_rejects_decision_pinned_to_another_refinement(self):
        """The pinned decision must be decided on the refinement it is pinned under."""
        decision = human_decision(refinement_id="OTHER")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=binding_ref(refinement_id="r"), decision=decision)

    def test_rejects_refinement_key_and_refinement_id_mismatch(self):
        """The pinned_refinements key must equal the refinement's own refinement_id."""
        refinement = binding_ref(refinement_id="r2")
        decision = human_decision(refinement_id="r")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=refinement, decision=decision)

    def test_rejects_decision_decided_on_another_revision(self):
        """A decision must not be pinned into a revision it was not decided on."""
        decision = human_decision(plan_revision=9)
        with self.assertRaises(ValueError):
            self.build_plan(plan_revision=1, decision=decision)

    def test_rejects_refinement_source_revision_not_listed(self):
        """source_revision_ids must list every refinement's source revision."""
        refinement = binding_ref(source_revision_id="revA")
        with self.assertRaises(ValueError):
            self.build_plan(refinement=refinement,
                            source_revision_ids=("SOME_OTHER_REVISION",))

    # ------------------------------------------------------------------ #
    # 4. Valid supersession identity (plan.py:8,24-26,31; prerevision).   #
    # ------------------------------------------------------------------ #

    def test_rejects_supersedes_that_names_no_prior_revision(self):
        """plan.py:8,31 accept an arbitrary supersedes string with no prior record."""
        with self.assertRaises(ValueError):
            self.build_plan(plan_revision=2,
                            supersedes="ARBITRARY-NOT-A-PRIOR-DIGEST")

    def test_digest_covers_supersession_identity(self):
        """plan.py:24-26 omits supersedes, so contradictory chains share one digest."""
        first = self.build_plan(plan_revision=2, supersedes="aaaa")
        second = self.build_plan(plan_revision=2, supersedes="bbbb")
        self.assertNotEqual(
            first.digest, second.digest,
            "revision digest must cover supersession identity: two revisions with "
            "contradictory supersedes claims must not share a digest")

    def test_resolve_prerevision_rejects_foreign_supersedes(self):
        """prerevision.py:21-24 never requires supersedes == record.record_id."""
        record = PreRevisionRecord("REC-1", "drive://occ/1", "PENDING")
        with self.assertRaises(ValueError):
            resolve_prerevision(record, source_revision_id="revB",
                                supersedes="NOT-REC-1", interval_ref="i1")

    def test_resolved_interval_requires_source_revision_id(self):
        """prerevision.py:16-17 accepts an empty source_revision_id on direct construction."""
        with self.assertRaises(ValueError):
            ResolvedInterval("rev_x", "", "whatever", "occ", "i1")

    # ------------------------------------------------------------------ #
    # 5. Frozen-rule headline: structural scope is not authorization.     #
    # ------------------------------------------------------------------ #

    def test_real_scoped_structural_plan_is_not_export_authorized(self):
        plan = self.build_plan()  # REAL scope, real human decision, structural only
        self.assertFalse(
            plan.export_eligible,
            "frozen-rule violation (contract §2): 'no production eligibility from "
            "synthetic or merely REAL-scoped structural records' — a REAL-scoped structural "
            "plan with no explicit production-authorization reference must NOT be "
            "export-eligible (plan.py:20-22 makes export_eligible == (plan_scope=='REAL'))")
        self.assertFalse(
            plan.to_record()["export_eligible"],
            "frozen-rule violation (contract §2): the emitted record of a merely REAL-scoped "
            "structural plan must not claim production export eligibility")

    # ------------------------------------------------------------------ #
    # 6. PreRevisionRecord producer signature (R-01.b/R-01.c, A.13).      #
    # ------------------------------------------------------------------ #

    def test_prerevision_record_defaults_to_pending_resolution(self):
        """A.13 constructs PreRevisionRecord('pr1', occurrence_ref='drive://x')."""
        record = PreRevisionRecord("pr1", occurrence_ref="drive://x")
        self.assertEqual(
            "PENDING", record.revision_resolution,
            "PreRevisionRecord must default revision_resolution to the only representable "
            "constant PENDING instead of forcing the caller to restate it")
        self.assertEqual("PENDING", record.to_record()["revision_resolution"])

    def test_prerevision_record_rejects_explicit_resolved_resolution(self):
        """ALREADY_PASSES: the default must not loosen the PENDING-only validation."""
        with self.assertRaises(ValueError):
            PreRevisionRecord("pr1", occurrence_ref="drive://x",
                              revision_resolution="RESOLVED")

    # ------------------------------------------------------------------ #
    # 7. Positive controls.                                               #
    # ------------------------------------------------------------------ #

    def test_control_synthetic_fixture_plan_is_never_export_eligible(self):
        """ALREADY_PASSES: structural/synthetic scope is never production export."""
        plan = self.build_plan(plan_scope="SYNTHETIC_FIXTURE",
                               decision=fixture_decision())
        self.assertFalse(plan.real_authority_eligible)
        self.assertFalse(plan.export_eligible)
        self.assertFalse(plan.to_record()["export_eligible"])

    def test_control_real_authority_eligible_survives_export_tightening(self):
        """ALREADY_PASSES (R-02.h.2): real_authority_eligible stays distinct and True."""
        plan = self.build_plan()
        self.assertTrue(
            plan.real_authority_eligible,
            "a REAL plan pinned to a real human decision remains real-authority-eligible; "
            "export eligibility is a separate, stricter admission")

    def test_control_consistent_chain_constructs_and_digest_is_stable(self):
        """ALREADY_PASSES: a genuinely consistent chain stays constructible/stable."""
        first = self.build_plan()
        second = new_revision(
            first, placements=[placement("p1")], pinned_refinements={"r": binding_ref()},
            pinned_decisions={"r": human_decision(plan_revision=2)})
        self.assertEqual(second.supersedes, first.digest)
        self.assertIn(first.digest, second.derived_from_refs)
        self.assertEqual(second.digest, second.digest)
        self.assertEqual(second.digest, second.to_record()["digest"])

    def test_control_prerevision_resolution_naming_its_own_record_succeeds(self):
        """ALREADY_PASSES: supersedes == record_id remains constructible."""
        record = PreRevisionRecord("REC-1", "drive://occ/1", "PENDING")
        resolved = resolve_prerevision(record, source_revision_id="revB",
                                       supersedes="REC-1", interval_ref="i1")
        self.assertEqual("revB", resolved.source_revision_id)
        self.assertTrue(resolved.refinement_eligible)

    def test_control_plan_with_production_authorization_may_be_export_eligible(self):
        """RE-SHAPED under the owner's final naming ruling (Spec §20.3).

        The pre-remediation form asserted that a plan pinning a bare struct-literal
        ``EditorialDecision(principal_kind="human", ...)`` could be ``export_eligible``.  That is
        exactly the B55 exploit: a bare principal string is not evidence-backed authority.  The
        control now asserts BOTH properties together: the plan is structurally valid, and it is
        NOT actually export-authorized.  The original intent (an authorized plan MAY be
        export-eligible) remains demonstrable the day an evidence-backed principal capability
        exists; the honest path is not assumed away.
        """
        plan = self.build_plan()
        self.assertTrue(
            plan.export_plan_structurally_valid,
            "a structurally valid export plan must remain constructible and observable",
        )
        self.assertFalse(
            plan.export_eligible,
            "B55: a bare principal string cannot confer actual production/export authority",
        )
        self.assertFalse(plan.to_record()["export_eligible"])
        self.assertTrue(plan.to_record()["export_plan_structurally_valid"])


if __name__ == "__main__":
    unittest.main()
