"""FR-13 RED — same-track no-overlap is a construction invariant, not an optional helper.

Authority: docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md FR-13
  Required result: "same-track no-overlap is enforced by construction/validation, not an
  optional helper call."
  Acceptance: "overlapping same-track placements cannot produce a valid plan."

Frozen invariant T1 (half-open intervals) is the anti-over-rejection control: [0,100) and
[100,200) are adjacent, not overlapping.

At the exact base SHA the only no-overlap enforcement is gate3.placement.check_no_overlap,
whose sole in-repo caller is tests/gate3/test_placement.py. Every test here exercises the
production construction paths (TimelinePlacement / EditPlanRevision / new_revision) WITHOUT
calling that helper, then asserts that each path enforces the invariant independently.
"""
import atexit
import shutil
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.placement import TimelinePlacement, check_no_overlap
from gate3.plan import EditPlanRevision, new_revision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.timeline import TimelineDomain

# Same time base, two distinct timeline domains. ("different timeline domain" is a declared
# identity, not a numeric time_base difference: a caller may declare any domain_id.)
DOMAIN_MILLI = TimelineDomain("tl_ms", TimeBase(1, 1000))
DOMAIN_MILLI_OTHER = TimelineDomain("tl_ms_other", TimeBase(1, 1000))
# A genuinely different time base: 1/90000 (e.g. an MPEG-style source clock) vs 1/1000.
DOMAIN_TICKS_90K = TimelineDomain("tl_90k", TimeBase(1, 90000))

# R-14 fixture correction, superseded by the FX-2 owner ruling (ledger sec.16).  R-14 gave this
# fixture a *self-consistent* C2 named-byte entry while `is_binding_eligible` was a record-shape
# predicate; the FX-2 ruling requires genuine FR-01 byte-bound evidence instead, so the pinned
# refinement is now produced by `refine()` from real named synthetic bytes.  No assertion in this
# module changed; only this construction did.  See root/R-14-fx2-binding-authority.md.
_FIXTURE_DIR = tempfile.mkdtemp(prefix="gate3-fr13-binding-")
atexit.register(shutil.rmtree, _FIXTURE_DIR, ignore_errors=True)
_NAMED_BYTES = generate_fixture("cfr_4s_shape", _FIXTURE_DIR, out_name="binding.mp4")
_MEASURED = parse_iso_bmff_timing(_NAMED_BYTES["path"])
_TABLE = PtsTable(TimeBase(1, _MEASURED["media_timescale"]), tuple(_MEASURED["pts_ticks"]))
REFINEMENT = refine(
    _TABLE, (0, 50), attempt_id="fr13-fixture",
    tool_identity={"name": "gate3-fr13-fixture", "version": "0.1"},
    time_domain="source_pts", precision="source-pts", source_revision_id="revA",
    source_content_digest=_NAMED_BYTES["sha256"], stream_index=0,
    container_path=_NAMED_BYTES["path"])
REFINEMENT["refinement_id"] = "r"


def human_decision():
    """A real-authority editorial decision (human principal, no fixture scope)."""
    return EditorialDecision("d", "human", "e", "r", 1, "ACCEPT", "why", ["keep"])


def mk_placement(pid, track, start, end, domain=DOMAIN_MILLI, order=1):
    return TimelinePlacement(pid, "P", 1, "src", "dec", track, order, start, end,
                             "map", domain)


def mk_plan(placements, plan_id="P", plan_revision=1, **kw):
    """Construct an EditPlanRevision; only production validation is exercised here.

    Task 13 Step 5 (spec §16): an authority pin is the PAIR ``(refinement_id, evidence_digest)``,
    so this fixture declares the evidence identity its authoritative producer (``refine``)
    recorded for ``REFINEMENT``.  Every assertion in this module is unchanged; only the
    construction did.
    """
    kw.setdefault("pinned_evidence_digests", {"r": REFINEMENT["evidence_digest"]})
    return EditPlanRevision(plan_id, plan_revision, placements, {"r": REFINEMENT},
                            {"r": human_decision()}, ["revA"], plan_scope="REAL", **kw)


class Fr13NoOverlapInvariant(unittest.TestCase):
    # --- 1. helper bypass: the plan-construction path itself must reject ---------------
    def test_overlapping_same_track_placements_cannot_form_plan(self):
        """FR-13 acceptance: overlapping same-track placements cannot produce a valid plan.

        Two overlapping [0,100) / [50,150) placements on track V1 are fed straight into
        EditPlanRevision. check_no_overlap is deliberately never called, so any rejection
        must come from the plan construction/validation path itself.
        """
        p1 = mk_placement("p1", "V1", 0, 100)
        p2 = mk_placement("p2", "V1", 50, 150, order=2)
        with self.assertRaises(ValueError):
            mk_plan([p1, p2])

    def test_invariant_applies_without_helper_call(self):
        """The invariant must not be a helper a caller can skip.

        Same overlapping pair as above. Assert both entry paths independently so that a
        GREEN change cannot satisfy one path and leave the other open:
          (a) the production plan path rejects it;
          (b) the helper rejects it too (so the fix must not delete/neuter the helper).
        """
        p1 = mk_placement("p1", "V1", 0, 100)
        p2 = mk_placement("p2", "V1", 50, 150, order=2)
        with self.assertRaises(ValueError):
            mk_plan([p1, p2])
        with self.assertRaises(ValueError):
            check_no_overlap([p1, p2])

    # --- 2. domain awareness: same-track, different timeline domains --------------------
    def test_same_track_different_domains_without_numeric_overlap_reject(self):
        """Different timeline domains on one track are not directly comparable.

        [0,1000) in tl_ms (1/1000) and [2000,3000) in tl_90k (1/90000) do not overlap raw
        ticks. If domains were comparable this is legal, so accepting it asserts an
        unvalidated cross-domain comparison. It must fail closed (require a validated
        conversion) instead.
        """
        a = mk_placement("a", "V1", 0, 1000, domain=DOMAIN_MILLI)
        b = mk_placement("b", "V1", 2000, 3000, domain=DOMAIN_TICKS_90K, order=2)
        with self.assertRaises(ValueError):
            mk_plan([a, b])

    def test_same_track_different_domains_with_numeric_overlap_reject(self):
        """Cross-domain raw tick overlap must not be reported as a real interval overlap.

        [0,1000) in tl_ms and [500,1500) in tl_90k overlap only as raw integers; the
        seconds extents are [0,1)s vs [500/90000, 1500/90000)s. The construction must fail
        closed (a validated conversion is required before any comparison), not emit a
        false overlap verdict.
        """
        a = mk_placement("a", "V1", 0, 1000, domain=DOMAIN_MILLI)
        b = mk_placement("b", "V1", 500, 1500, domain=DOMAIN_TICKS_90K, order=2)
        with self.assertRaises(ValueError):
            mk_plan([a, b])

    def test_same_track_different_domain_ids_are_not_interchangeable(self):
        """Distinct declared domains on one track are not silently interchangeable.

        Both domains carry time_base 1/1000, so a fix that only compares time_base numbers
        would accept this. Domain identity (domain_id) is the declared name of the
        coordinate space; two different names must not be treated as one space without a
        validated mapping/conversion.
        """
        a = mk_placement("a", "V1", 0, 1000, domain=DOMAIN_MILLI)
        b = mk_placement("b", "V1", 500, 1500, domain=DOMAIN_MILLI_OTHER, order=2)
        with self.assertRaises(ValueError):
            mk_plan([a, b])

    # --- 3. anti-over-rejection controls (must stay valid) -----------------------------
    def test_half_open_adjacent_placements_are_accepted(self):
        """T1 positive control: [0,100) and [100,200) touch but do not overlap."""
        p1 = mk_placement("p1", "V1", 0, 100)
        p2 = mk_placement("p2", "V1", 100, 200, order=2)
        plan = mk_plan([p1, p2])
        self.assertEqual(["p1", "p2"], [p.placement_id for p in plan.placements])

    def test_different_tracks_may_overlap(self):
        """Positive control: identical intervals on V1 and V2 are independent tracks."""
        p1 = mk_placement("p1", "V1", 0, 100)
        p2 = mk_placement("p2", "V2", 50, 150, order=2)
        plan = mk_plan([p1, p2])
        self.assertEqual(["V1", "V2"], sorted(p.track for p in plan.placements))

    def test_helper_still_detects_genuine_overlap(self):
        """The helper must keep its observable contract (it may not be neutered to pass)."""
        p1 = mk_placement("p1", "V1", 0, 100)
        p2 = mk_placement("p2", "V1", 50, 150, order=2)
        with self.assertRaises(ValueError):
            check_no_overlap([p1, p2])

    # --- 4. new_revision must not launder an overlapping placement set ------------------
    def test_new_revision_rejects_overlapping_placements(self):
        """new_revision must enforce the same invariant as direct construction."""
        base = mk_plan([mk_placement("p1", "V1", 0, 100)])
        p2 = mk_placement("p2", "V1", 50, 150, order=2)
        with self.assertRaises(ValueError):
            new_revision(base, placements=[base.placements[0], p2],
                         pinned_refinements={"r": REFINEMENT},
                         pinned_decisions={"r": human_decision()},
                         pinned_evidence_digests={"r": REFINEMENT["evidence_digest"]})

    def test_new_revision_accepts_a_legal_revision(self):
        """Positive control: a non-overlapping revision is still constructible."""
        base = mk_plan([mk_placement("p1", "V1", 0, 100)])
        p2 = mk_placement("p2", "V2", 500, 600, order=2)
        rev = new_revision(base, placements=[base.placements[0], p2],
                           pinned_refinements={"r": REFINEMENT},
                           pinned_decisions={"r": human_decision()},
                           pinned_evidence_digests={"r": REFINEMENT["evidence_digest"]})
        self.assertEqual(2, rev.plan_revision)
        self.assertEqual(base.digest, rev.supersedes)


if __name__ == "__main__":
    unittest.main()
