"""FX-5 — a `policy_decision_ref` must RESOLVE to authorize production export.

Certification round 1, certifier B memo §5 (probe 5, attack d):

    EditPlanRevision(..., plan_scope="REAL", policy_decision_ref="policy/does-not-exist")
        -> export_eligible is True        (same for "synthetic-fixture/plan/7",
                                                 "auth://fixture/plan/7")

Frozen `plan.py` reached

    return not ref.startswith(_FIXTURE_REF_PREFIXES)

**only when `ref` did not resolve** in `pinned_decisions`.  An unresolvable reference therefore
authorized production export for the single reason that it did not look like a fixture: the
predicate inspected the *shape* of the reference and granted an authority that only a *resolved*,
real-authority object may grant.

Root ruling `root/R-15-policy-principal-authority.md` (binding, §R-15.b and §R-15.f):
export is eligible **iff** `policy_decision_ref` is a key of `pinned_decisions` whose value is an
`EditorialDecision` that is `real_authority_eligible` with `fixture_scope is None`; fixture-prefixed
references are refused *even if they resolve*; key lookup on `pinned_decisions` is the only
resolution path (no `decision_id` scan, no `values()` scan); and `export_eligible` must stay
falsifiable — an authorized plan must still be export-eligible.
"""

import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine

SOURCE_REVISION = "revA"
TOOL = {"name": "gate3", "version": "0.1"}

# References that name no persisted policy decision on any surface.  The first is certifier B's
# own repro string; the rest are non-fixture-looking names that are equally unresolvable, plus the
# fixture-addressed forms, which must be refused even when they *do* resolve.
DANGLING_REFS = (
    "policy/does-not-exist",
    "policy/decisions/17",
    "auth://production/plan/P/1",
)
FIXTURE_REFS = (
    "fixture://plan/7",
    "fixture:plan:7",
    "SYNTHETIC_FIXTURE/plan/7",
    "synthetic-fixture/plan/7",
    "auth://fixture/plan/7",
)


class PolicyDecisionAuthorityT(unittest.TestCase):
    """`export_eligible` must resolve, not pattern-match."""

    def _byte_bound_refinement(self, directory, refinement_id="r"):
        """A genuine FR-01 byte-bound refinement over named synthetic bytes.

        Built exactly like the FR-11/FX-2 fixtures: the authoritative predicate re-measures these
        bytes, so this record is binding-eligible for the reason FR-01 requires rather than by
        declaration.  Without it `EditPlanRevision` refuses the pin (FX-2), and every assertion
        below would fail for the wrong reason.
        """
        named = generate_fixture("cfr_4s_shape", directory, out_name="f05.mp4")
        measured = parse_iso_bmff_timing(named["path"])
        table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
        record = refine(
            table, (measured["pts_ticks"][0], measured["pts_ticks"][4]),
            attempt_id="fx05-fixture", tool_identity=TOOL, time_domain="source_pts",
            precision="source-pts", retain_enumeration=True,
            source_revision_id=SOURCE_REVISION, source_content_digest=named["sha256"],
            stream_index=0, container_path=named["path"])
        if "blocked" in record:
            raise AssertionError(f"the FX-5 named-byte fixture was refused: {record!r}")
        record = dict(record)
        record["refinement_id"] = refinement_id
        record["source_revision_id"] = SOURCE_REVISION
        return record

    @staticmethod
    def _real_decision(refinement_id="r", decision_id="d"):
        """A genuine, non-fixture human editorial decision (real authority)."""
        return EditorialDecision(decision_id, "human", "editor://principal/1", refinement_id, 1,
                                 "ACCEPT", "authority-derived rationale", ["keep"])

    def _plan(self, directory, *, policy_decision_ref, decision_id="d"):
        """Build a REAL-scoped plan whose pinned decision key is the refinement id ``"r"``."""
        return EditPlanRevision(
            "P", 1, [{"placement_id": "p1", "track": "V1"}],
            {"r": self._byte_bound_refinement(directory)},
            {"r": self._real_decision(decision_id=decision_id)},
            [SOURCE_REVISION], None, [], "REAL",
            policy_decision_ref=policy_decision_ref)

    # ------------------------------------------------------------------ #
    # 1. The defect: a dangling reference authorizes export.              #
    # ------------------------------------------------------------------ #

    def test_dangling_policy_decision_ref_is_not_export_eligible(self):
        """Certifier B repro: a ref that resolves to nothing must not authorize export."""
        for ref in DANGLING_REFS:
            with self.subTest(ref=ref), scratch_dir("fx05") as d:
                plan = self._plan(d, policy_decision_ref=ref)
                self.assertFalse(
                    plan.export_eligible,
                    f"frozen-rule violation (R-15.b.1): policy_decision_ref={ref!r} resolves to "
                    f"no pinned policy decision, so it cannot authorize production export; a "
                    f"prefix heuristic is shape, not authority")
                self.assertFalse(
                    plan.to_record()["export_eligible"],
                    f"the emitted record for policy_decision_ref={ref!r} must not claim "
                    f"production export eligibility")

    def test_fixture_named_policy_decision_ref_is_not_export_eligible(self):
        """Fixture-addressed refs are refused even if they were to resolve (R-15.b.3)."""
        for ref in FIXTURE_REFS:
            with self.subTest(ref=ref), scratch_dir("fx05") as d:
                plan = self._plan(d, policy_decision_ref=ref)
                self.assertFalse(plan.export_eligible, f"{ref!r} must never authorize export")

    def test_decision_id_is_not_a_resolution_key(self):
        """`pinned_decisions` is keyed by refinement id, not by `decision_id` (R-15.f).

        The plan pins its decision under key ``"r"`` while that decision's id is ``"d"``.  A ref
        naming ``"d"`` therefore resolves to nothing, and must not authorize export.  Accepting it
        would be a second resolution path invented by remediation.
        """
        with scratch_dir("fx05") as d:
            plan = self._plan(d, policy_decision_ref="d", decision_id="d")
            self.assertFalse(
                plan.export_eligible,
                "a policy_decision_ref naming an EditorialDecision.decision_id must not resolve: "
                "the frozen code's own branch is a key lookup on pinned_decisions")

    # ------------------------------------------------------------------ #
    # 2. Positive control: export must remain falsifiable.                #
    # ------------------------------------------------------------------ #

    def test_ref_resolving_to_pinned_real_authority_decision_is_export_eligible(self):
        """An explicitly authorized REAL plan must still be export-eligible (R-15.b.6).

        This is the honest path that the re-shaped FR-11 control exercises: the reference is the
        pinned key ``"r"``, whose decision is a genuine non-fixture human decision.  If this ever
        fails, the fix has degenerated into hard-coding ``export_eligible = False``.
        """
        with scratch_dir("fx05") as d:
            plan = self._plan(d, policy_decision_ref="r")
            self.assertTrue(
                plan.export_eligible,
                "a REAL plan carrying a policy_decision_ref that resolves to a pinned, "
                "real-authority, non-fixture decision may be export-eligible")
            self.assertTrue(plan.to_record()["export_eligible"])

    def test_real_scope_without_any_reference_is_not_export_eligible(self):
        """Guard: REAL scope alone is still not authorization (R-02.h)."""
        with scratch_dir("fx05") as d:
            plan = self._plan(d, policy_decision_ref=None)
            self.assertTrue(plan.real_authority_eligible)
            self.assertFalse(plan.export_eligible)

    def test_synthetic_fixture_scope_is_never_export_eligible(self):
        """Guard: fixture scope can never export, whatever the reference names."""
        with scratch_dir("fx05") as d:
            decision = EditorialDecision("d", "SYNTHETIC_HUMAN", "fixture://principal/1", "r", 1,
                                         "ACCEPT", "synthetic structural fixture", ["keep"],
                                         fixture_scope="SYNTHETIC_FIXTURE")
            plan = EditPlanRevision(
                "P", 1, [{"placement_id": "p1", "track": "V1"}],
                {"r": self._byte_bound_refinement(d)}, {"r": decision},
                [SOURCE_REVISION], None, [], "SYNTHETIC_FIXTURE",
                policy_decision_ref="r")
            self.assertFalse(plan.export_eligible)


if __name__ == "__main__":
    unittest.main()
