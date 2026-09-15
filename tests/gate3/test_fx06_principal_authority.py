"""FX-6 RED module — a fixture-addressed principal must not be real authority.

Lane: R8-fx6-principal-authority (kind GREEN; RED designed in-lane)
Run:  run-20260914-gate3-selected-implementation-v1
Base SHA: ec59280d9699c33c11e449a9d272fa2732f391a3
Branch: rem/R8-fx6-principal-authority

Authority
---------
``root/R-15-policy-principal-authority.md`` §R-15.b.4: "Real principal authority
  requires a non-fixture principal identity. ``real_authority_eligible`` must be false
  when ``principal_ref`` is filler- or fixture-addressed, in addition to the existing
  ``principal_kind == "human"`` and ``fixture_scope is None`` requirements.
  ``principal_kind`` alone is a caller declaration and cannot confer authority."
§R-15.b.5: "``plan.py:55`` keeps consuming ``d.real_authority_eligible``; fixing the
  property fixes both the REAL-scope admission and ``export_eligible``'s resolved
  branch at once. Do not duplicate the principal predicate inside ``plan.py``."
§R-15.d (FX-6): the regression "must be demonstrated at **both** levels — the property
  and the plan construction — because the property is what ``plan.py:55`` consumes."

``src/gate3/editorial.py`` on the base SHA reads::

    @property
    def real_authority_eligible(self):return self.principal_kind=="human" and self.fixture_scope is None

``principal_ref`` is never consulted, so ``principal_kind`` is self-declared.

Test classes in this module
---------------------------
* intended RED (observed failing on the base SHA for the authority-derived reason):
  ``test_fixture_addressed_principal_has_no_real_authority`` (property level),
  ``test_real_scope_plan_cannot_pin_fixture_addressed_principal`` (construction
  level), ``test_every_fixture_prefix_is_ineligible_at_both_levels``;
* positive controls (ALREADY_PASSES pre-fix; must remain green post-fix — they forbid
  a hard-coded ``False``): ``test_control_genuine_nonfixture_human_*`` and
  ``test_control_synthetic_human_fixture_scope_*``.

No production file other than ``src/gate3/editorial.py`` is touched by this lane.
"""

import unittest

from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision

SOURCE_REVISION = "revA"

# R-15.b.4 asks for a deliberate fixture-prefix set. This mirrors, by local
# definition, the set ``plan.py`` already uses for the same purpose
# (``plan.py:13 _FIXTURE_REF_PREFIXES``). It is NOT imported from ``plan.py``:
# ``plan.py`` imports ``gate3.editorial``, so importing back would create a cycle.
FIXTURE_REF_PREFIXES = ("fixture:", "fixture://", "SYNTHETIC_FIXTURE")

# A genuine, non-fixture principal reference (the honest path that must stay eligible).
REAL_PRINCIPAL_REF = "editor://principal/1"


def binding_ref(refinement_id="r", source_revision_id=SOURCE_REVISION):
    """A refinement record shape that ``gate3.refinement.is_binding_eligible`` admits."""
    digest = "d" * 64
    pts = (0, 13, 25, 38, 50)
    return {
        "refinement_id": refinement_id,
        "produced_by_gate3_refinement_attempt": True,
        "evidence_class": "MEASURED",
        "time_domain": "source_pts",
        "source_revision_id": source_revision_id,
        "end_is_stream_tail": False,
        "method": {"retained_enumeration": True},
        "source_content_digest": digest,
        "stream_index": 0,
        "start_ticks": pts[0],
        "end_ticks": pts[-1],
        "validation_results": [
            {"check": "C2_named_byte_binding", "derivation": "named_bytes_remeasured",
             "source_bytes_sha256": digest, "measured_stream_index": 0,
             "pts_ticks": list(pts), "nb_frames": len(pts)},
        ],
    }


def placement(placement_id="p1", track="V1"):
    return {"placement_id": placement_id, "track": track}


def decision(principal_ref, *, principal_kind="human", fixture_scope=None,
             decision_id="d", refinement_id="r", plan_revision=1):
    """An ``EditorialDecision`` pinning ``principal_ref`` with a chosen declaration."""
    return EditorialDecision(decision_id, principal_kind, principal_ref, refinement_id,
                             plan_revision, "ACCEPT", "authority-derived rationale",
                             ["keep"], fixture_scope=fixture_scope)


def build_plan(pinned_decision, *, plan_scope="REAL", refinement_id="r"):
    """Construct a plan pinning ``pinned_decision`` (plan.py:55 gates REAL scope)."""
    refinements = {refinement_id: binding_ref(refinement_id=refinement_id)}
    decisions = {refinement_id: pinned_decision}
    return EditPlanRevision("P", 1, [placement()], refinements, decisions,
                            [SOURCE_REVISION], None, [], plan_scope)


class Fx06PrincipalAuthority(unittest.TestCase):
    """FX-6: fixture-addressed principal must not confer real authority."""

    # ------------------------------------------------------------------ #
    # Intended RED — property level (editorial.py:13 on the base SHA).    #
    # ------------------------------------------------------------------ #
    def test_fixture_addressed_principal_has_no_real_authority(self):
        """``fixture://principal/1`` declared ``human`` with no fixture_scope is not real."""
        d = decision("fixture://principal/1", principal_kind="human", fixture_scope=None)
        self.assertIs(
            d.real_authority_eligible, False,
            "a fixture-addressed principal declared as principal_kind='human' with no "
            "fixture_scope reports real_authority_eligible=True: editorial.py:13 never "
            "consults principal_ref, so the property merely restates the caller's own "
            "principal_kind declaration (R-15.b.4)")

    # ------------------------------------------------------------------ #
    # Intended RED — construction level (plan.py:55 consumes the property).#
    # ------------------------------------------------------------------ #
    def test_real_scope_plan_cannot_pin_fixture_addressed_principal(self):
        """A REAL-scoped plan pinning that same decision must not construct."""
        d = decision("fixture://principal/1", principal_kind="human", fixture_scope=None)
        with self.assertRaises(ValueError) as ctx:
            build_plan(d, plan_scope="REAL")
        self.assertIn(
            "real plan requires real human", str(ctx.exception),
            "the REAL-scope rejection must come from plan.py:55's existing consumption of "
            "real_authority_eligible, not from a new predicate in plan.py (R-15.b.5)")

    def test_every_fixture_prefix_is_ineligible_at_both_levels(self):
        """Each fixture prefix is ineligible as a property and blocked in a REAL plan."""
        for prefix in FIXTURE_REF_PREFIXES:
            ref = f"{prefix}principal/1"
            with self.subTest(prefix=prefix):
                d = decision(ref, principal_kind="human", fixture_scope=None)
                self.assertIs(
                    d.real_authority_eligible, False,
                    f"fixture-prefixed principal_ref {ref!r} declared human with no "
                    "fixture_scope still reports real_authority_eligible=True")
                with self.assertRaises(ValueError):
                    build_plan(d, plan_scope="REAL")

    # ------------------------------------------------------------------ #
    # Positive controls — the honest path must survive the fix.           #
    # ------------------------------------------------------------------ #
    def test_control_genuine_nonfixture_human_remains_real_authority(self):
        """A genuine non-fixture human decision stays eligible and REAL-constructible.

        This is what forbids a hard-coded ``return False`` (R-15.b.6).
        """
        d = decision(REAL_PRINCIPAL_REF, principal_kind="human", fixture_scope=None)
        self.assertIs(
            d.real_authority_eligible, True,
            "a genuine non-fixture human principal with no fixture_scope must remain "
            "real-authority eligible")
        plan = build_plan(d, plan_scope="REAL")
        self.assertEqual("REAL", plan.plan_scope)

    def test_control_fixture_scope_alone_still_denies_real_authority(self):
        """The pre-existing ``fixture_scope is None`` guard is retained, not replaced."""
        d = decision(REAL_PRINCIPAL_REF, principal_kind="human",
                     fixture_scope="SYNTHETIC_FIXTURE")
        self.assertIs(d.real_authority_eligible, False)

    def test_control_synthetic_human_fixture_scope_remains_valid_for_synthetic_plan(self):
        """An ``SYNTHETIC_HUMAN``/``SYNTHETIC_FIXTURE`` decision stays valid for a fixture plan."""
        d = decision("fixture://principal/1", principal_kind="SYNTHETIC_HUMAN",
                     fixture_scope="SYNTHETIC_FIXTURE")
        self.assertIs(
            d.real_authority_eligible, False,
            "synthetic authority is structurally valid but never real authority")
        plan = build_plan(d, plan_scope="SYNTHETIC_FIXTURE")
        self.assertEqual("SYNTHETIC_FIXTURE", plan.plan_scope)


if __name__ == "__main__":
    unittest.main()
