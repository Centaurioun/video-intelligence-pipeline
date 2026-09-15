"""R6 RED (gen2) — plan-chain source-revision provenance for authoritative plans (FR-11 / MAJOR-3).

Lane: R6-planchain (kind RED, tests only)
Run:  run-20260914-gate3-selected-implementation-v1, remediation generation 2
Base SHA: 6a38c5522ccac6c385bbcd567aa08633c4d94f26

Defect under test (ROOT_ADJUDICATION.md:271, MAJOR-3)
-----------------------------------------------------
``src/gate3/plan.py:53-54`` reads

    source_revision_id=ref.get("source_revision_id")
    if source_revision_id and self.source_revision_ids and source_revision_id not in self.source_revision_ids:
        raise ValueError("refinement source revision must be listed in source_revision_ids")

The ``self.source_revision_ids and`` conjunct short-circuits on an **empty** set, so
``source_revision_ids=[]`` accepts a pinned binding-eligible refinement whose
``source_revision_id`` is therefore *unlisted*.  The identical mismatch against a non-empty
list raises ``ValueError``.  The same conjunct (with ``if source_revision_id``) also swallows an
**absent or empty-string** declared ``source_revision_id``.

Authority
---------
``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md``
  §4 FR-11 required result (:117): "deep immutable/versioned records; binding-eligible
  refinement consumption; exact decision/refinement/source links; valid supersession identity;
  structural scope never implies production authorization."
  §4 FR-11 acceptance (:118): "mismatched links/supersession reject; no synthetic/REAL-scoped
  plan becomes production-export authorized."
  §2 frozen invariants (:39-40): "synthetic human structural testing does not create real
  editorial authority"; "no production eligibility from synthetic or merely REAL-scoped
  structural records."
``docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md``
  :158-162: "An interval requires a ``source_revision_id`` (canonical §4), so an unresolved
  source is recorded as an occurrence ref plus ``revision_resolution = PENDING`` and **carries
  no interval**. ... refinement stays ``BLOCKED`` until then.  An occurrence id must never
  occupy a ``source_revision_id`` slot."  An unresolved source is therefore the *pre-revision*
  record shape (``gate3.prerevision.PreRevisionRecord``), never a pinnable refinement, and every
  binding-eligible pinned refinement necessarily declares a resolved source revision.
  :297: "``L3 edit_plan_revision`` ... immutable, versioned intent pinning source revisions,
  refined intervals and **live** decisions".
``schemas/gate3/edit_plan_revision.json`` requires ``source_revision_ids`` (array of string) but
declares **no** ``minItems``: the authority requirement is the *exact link*, not mere
non-emptiness.  ``schemas/gate3/refinement.json`` lists ``source_revision_id`` as required for a
refinement record.
``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/ROOT_ADJUDICATION.md``
  :271 MAJOR-3; :317 "FR-11 | MAJOR | MAJOR-3 (empty ``source_revision_ids`` admits an unlisted
  source) | **NOT_MET**".

Determined semantic (see lane memo §4 for the full precedence argument)
-----------------------------------------------------------------------
*Authoritative* plan scope (``plan_scope == "REAL"`` — the scope the frozen FR-11 negative
``test_fr11_plan_chain.py::test_rejects_refinement_source_revision_not_listed`` already binds, and
the only scope that can carry real editorial authority) must not accept an empty/absent set as
satisfying the exact source link.  *Non-authoritative structural* plans
(``plan_scope == "SYNTHETIC_FIXTURE"``) are a distinct category the frozen invariants recognise
but do not forbid, and three pre-FR-11 frozen tests construct them with an omitted
``source_revision_ids`` (``test_plan.py:21``, ``test_m3_end_to_end.py:14``,
``test_fr15_full_chain.py::test_c2_chain_evidence_remains_synthetic``): those structural states
are preserved, and the ``test_control_*`` cases below pin that preservation.

Test classes
------------
* ``R6RedAuthoritativeEmptySourceSet`` — the claimed defect; fails on the base SHA at the
  ``assertRaises(ValueError)`` for the authority-derived reason.
* ``R6RedFalsySourceRevisionId`` — adversarial variants of the same short-circuit (absent
  ``source_revision_ids``, ``None``, empty-string/absent declared source revision).
* ``R6PreservationControls`` — ``test_control_*``: pass before *and* after the fix; they stop a
  GREEN from over-rejecting honest, non-authoritative, superset/duplicate, blank-list, or
  pre-revision states.

No production file is touched by this lane.  Synthetic in-repo fixtures only.
"""

import atexit
import shutil
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.plan import EditPlanRevision, new_revision
from gate3.prerevision import PreRevisionRecord, ResolvedInterval, resolve_prerevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine

SOURCE_REVISION = "revA"
OTHER_REVISION = "revB"

# Real named synthetic bytes, so every pinned refinement is binding-eligible for the FR-01 reason
# (byte-bound) rather than by declaration.  Same construction as the FR-11/FX-2 fixtures.
_FIXTURE_DIR = tempfile.mkdtemp(prefix="gate3-r6-planchain-")
atexit.register(shutil.rmtree, _FIXTURE_DIR, ignore_errors=True)
_NAMED_BYTES = generate_fixture("cfr_4s_shape", _FIXTURE_DIR, out_name="r6.mp4")
_MEASURED = parse_iso_bmff_timing(_NAMED_BYTES["path"])
_TABLE = PtsTable(TimeBase(1, _MEASURED["media_timescale"]), tuple(_MEASURED["pts_ticks"]))
_FIXTURE_TOOL = {"name": "gate3-r6-planchain-fixture", "version": "0.1"}
_UNSET = object()


def binding_ref(*, refinement_id="r", source_revision_id=SOURCE_REVISION):
    """A genuine FR-01 byte-bound refinement; ``source_revision_id`` may be overridden/removed."""
    record = refine(
        _TABLE, (0, 50), attempt_id="r6-fixture", tool_identity=_FIXTURE_TOOL,
        time_domain="source_pts", precision="source-pts", retain_enumeration=True,
        source_revision_id=source_revision_id, source_content_digest=_NAMED_BYTES["sha256"],
        stream_index=0, container_path=_NAMED_BYTES["path"])
    if "blocked" in record:
        raise AssertionError(f"the R6 named-byte fixture was refused: {record!r}")
    record = dict(record)
    record["refinement_id"] = refinement_id
    record["source_revision_id"] = source_revision_id
    return record


def human_decision(refinement_id="r", decision_id="d"):
    """Real-authority principal: a non-fixture human editorial decision."""
    return EditorialDecision(decision_id, "human", "editor://principal/1", refinement_id, 1,
                             "ACCEPT", "authority-derived rationale", ["keep"])


def fixture_decision(refinement_id="r", decision_id="d"):
    """Non-authoritative structural principal: the SYNTHETIC_FIXTURE decision shape."""
    return EditorialDecision(decision_id, "SYNTHETIC_HUMAN", "fixture://principal/1",
                             refinement_id, 1, "ACCEPT", "synthetic structural fixture", ["keep"],
                             fixture_scope="SYNTHETIC_FIXTURE")


def placement(placement_id="p1"):
    return {"placement_id": placement_id, "track": "V1"}


def build(refinement=None, decision=None, *, source_revision_ids=_UNSET, plan_scope="REAL",
          policy_decision_ref=None, placements=None):
    """Construct a plan; ``source_revision_ids`` omitted means "argument not supplied".

    Task 13 (Spec §16): an authority-bearing pin is the pair ``(refinement_id,
    evidence_digest)``, so every plan built here declares the pinned evidence identity of the
    refinement it pins.  ``binding_ref`` is produced by ``gate3.refinement.refine`` and already
    carries ``evidence_digest``; no assertion in this module changed — only this construction did.
    """
    refinement = binding_ref() if refinement is None else refinement
    refinement_id = refinement["refinement_id"]
    if decision is None:
        decision = (fixture_decision(refinement_id) if plan_scope == "SYNTHETIC_FIXTURE"
                    else human_decision(refinement_id))
    kwargs = {}
    if source_revision_ids is not _UNSET:
        kwargs["source_revision_ids"] = source_revision_ids
    if policy_decision_ref is not None:
        kwargs["policy_decision_ref"] = policy_decision_ref
    return EditPlanRevision("P", 1, [placement()] if placements is None else placements,
                            {refinement_id: refinement}, {refinement_id: decision},
                            plan_scope=plan_scope,
                            pinned_evidence_digests={refinement_id: refinement.get("evidence_digest")},
                            **kwargs)


class R6RedAuthoritativeEmptySourceSet(unittest.TestCase):
    """MAJOR-3: an empty source-revision set must not satisfy the exact FR-11 source link."""

    def test_red_real_plan_with_empty_source_revision_ids_cannot_pin_an_unlisted_source(self):
        """plan.py:53-54 short-circuits on ``self.source_revision_ids`` being empty.

        The refinement's declared source revision (``revA``) is not listed, yet construction
        succeeds whenever the list is empty.  Contract §4 FR-11 (:117-118) requires "exact
        decision/refinement/source links" and that "mismatched links ... reject"; §2 (:39-40)
        is what makes the REAL scope authoritative.
        """
        with self.assertRaises(ValueError):
            build(source_revision_ids=[], plan_scope="REAL")

    def test_red_real_authority_eligible_plan_admitting_the_empty_set(self):
        """Same construction, stated as the observable exploit rather than the raise.

        On the base SHA the empty set is admitted and the resulting plan is
        ``real_authority_eligible`` while its pinned refinement names a source revision the
        plan does not list.  Fails here on the base SHA; passes once construction rejects.
        """
        try:
            plan = build(source_revision_ids=[], plan_scope="REAL")
        except ValueError:
            return  # GREEN: the authoritative plan refused the unlisted source.
        self.fail(
            "authoritative plan chains must reject an unlisted refinement source revision "
            "(contract §4 FR-11 :117-118); plan.py:53-54 admitted source_revision_ids=[] while "
            "pinning a refinement whose source_revision_id='%s' is unlisted "
            "(plan.real_authority_eligible=%r, emitted source_revision_ids=%r)"
            % (SOURCE_REVISION, plan.real_authority_eligible, list(plan.source_revision_ids)))

    def test_red_real_export_eligible_plan_with_empty_source_revision_ids_cannot_pin_unlisted_source(self):
        """The strongest form: the empty-set bypass reaches a production-export-eligible plan.

        On the base SHA this constructs a REAL plan whose ``policy_decision_ref`` resolves to the
        pinned real-authority decision (so ``export_eligible`` is True) while the refinement's
        source revision is unlisted.  FR-11 acceptance (:118) forbids a plan with mismatched
        links from becoming production-export authorized.
        """
        with self.assertRaises(ValueError):
            build(source_revision_ids=[], plan_scope="REAL",
                  policy_decision_ref=binding_ref()["refinement_id"])

    def test_red_absent_source_revision_ids_defaults_to_the_empty_set(self):
        """Omitting the argument is the same bypass by another spelling (default_factory=list)."""
        with self.assertRaises(ValueError):
            build(plan_scope="REAL")


class R6RedFalsySourceRevisionId(unittest.TestCase):
    """The same short-circuit, reached through the *declared* id or a non-array set."""

    def test_red_real_plan_with_none_source_revision_ids_rejects(self):
        """``source_revision_ids=None`` is not an array; schema requires one, so it must reject.

        On the base SHA ``None`` is falsy, so the link check is skipped and the object is built
        with an internal ``source_revision_ids`` of ``None`` (its own ``to_record()``/``digest``
        then raise ``TypeError`` on ``list(None)``).
        """
        with self.assertRaises(ValueError):
            build(source_revision_ids=None, plan_scope="REAL")

    def test_red_real_plan_cannot_pin_a_refinement_with_an_empty_string_source_revision_id(self):
        """``if source_revision_id`` is falsy for ``""``: an empty id occupies the slot.

        Architecture proposal :162: "An occurrence id must never occupy a
        ``source_revision_id`` slot"; an empty string names no resolved source, so an
        authoritative plan must not consume it.
        """
        refinement = binding_ref(source_revision_id="")
        with self.assertRaises(ValueError):
            build(refinement=refinement, source_revision_ids=[""], plan_scope="REAL")

    def test_red_real_plan_cannot_pin_a_refinement_without_a_declared_source_revision_id(self):
        """A pinned refinement must carry the resolved source revision the link is about.

        ``schemas/gate3/refinement.json`` requires ``source_revision_id``; the architecture
        proposal (:158-162) makes it mandatory for any interval-bearing record.  Here the field
        is absent entirely, which the base SHA admits on any scope.
        """
        refinement = binding_ref()
        refinement.pop("source_revision_id")
        self.assertTrue(is_binding_eligible(refinement),
                        "precondition: the byte-bound predicate does not itself check the "
                        "source-revision link, which is why the plan chain must")
        with self.assertRaises(ValueError):
            build(refinement=refinement, source_revision_ids=[], plan_scope="REAL")


class R6PreservationControls(unittest.TestCase):
    """``test_control_*``: authority-allowed states that must survive the fix unchanged."""

    def test_control_prerevision_record_is_the_legitimate_empty_source_state(self):
        """The unresolved-source shape legitimately carries no source revision or interval.

        Authority: architecture proposal :158-162 (an unresolved source is a pre-revision record
        with ``revision_resolution=PENDING`` that "carries no interval") and
        ``schemas/gate3/prerevision.json`` (``source_revision_id``/``interval`` are ``null``).
        It is not an ``EditPlanRevision`` and cannot reach a plan pin.
        """
        record = PreRevisionRecord("pr1", occurrence_ref="drive://occurrence/1")
        self.assertEqual("PENDING", record.revision_resolution)
        self.assertIsNone(record.source_revision_id)
        self.assertIsNone(record.interval)
        self.assertFalse(record.refinement_eligible)
        self.assertIsNone(record.to_record()["source_revision_id"])

    def test_control_unresolved_source_still_cannot_be_promoted_to_a_resolved_interval(self):
        """An empty set is admissible *only* while unresolved; resolution must name a revision."""
        record = PreRevisionRecord("pr1", occurrence_ref="drive://occurrence/1")
        with self.assertRaises(ValueError):
            resolve_prerevision(record, source_revision_id="", supersedes="pr1", interval_ref="i1")
        with self.assertRaises(ValueError):
            ResolvedInterval("rev_x", "", "whatever", "occ", "i1")

    def test_control_real_plan_listing_its_source_revision_stays_export_authorizable(self):
        """Re-shaped under the owner's FINAL naming ruling (Spec §20.3) — this closes B55.

        The pre-remediation form asserted ``plan.export_eligible is True`` for a REAL-scoped plan
        whose only authority surface was a bare ``EditorialDecision(principal_kind="human", ...)``.
        That is exactly the B55 exploit: a bare principal string / prefix is not evidence-backed
        authority, and the owner ruling (Spec §20.2 R-14) records that at this maturity real human
        editorial authority is ``NOT_OBSERVED``, so ``export_eligible`` — which means ACTUAL
        production/export authority — must be ``False``.

        The control's real intent is preserved: the honest authoritative path must keep working.
        A REAL plan that lists its pinned refinement's source revision and resolves its
        ``policy_decision_ref`` to the pinned decision still constructs, is still
        ``real_authority_eligible``, and is still ``export_plan_structurally_valid``.  The
        tightening is NOT a hard-coded ``False``: the sole withheld capability is the named
        ``principal_authority_evidence`` boundary, which this control asserts is absent.
        """
        refinement = binding_ref()
        plan = build(refinement=refinement, source_revision_ids=[SOURCE_REVISION],
                     plan_scope="REAL",
                     policy_decision_ref=refinement["refinement_id"])
        self.assertTrue(plan.real_authority_eligible)
        self.assertEqual((SOURCE_REVISION,), tuple(plan.source_revision_ids))
        self.assertTrue(plan.export_plan_structurally_valid,
                        "a REAL plan listing its source revision stays structurally valid")
        self.assertFalse(plan.export_eligible,
                         "B55: structural/REAL scope is not actual production/export authority")
        self.assertFalse(plan.to_record()["export_eligible"])
        # Proof the False is not hard-coded: the honest path is gated on the named capability
        # boundary, which is NOT_OBSERVED at this maturity and is therefore None.
        pinned = plan.pinned_decisions[plan.policy_decision_ref]
        self.assertIsNone(pinned.principal_authority_evidence,
                          "export_eligible must be gated on principal_authority_evidence, not "
                          "hard-coded False (R-15.b.6)")

    def test_control_real_structural_plan_listing_its_source_revision_stays_non_export(self):
        """Contract §2 :40: a merely REAL-scoped structural record is not production authority."""
        plan = build(source_revision_ids=[SOURCE_REVISION], plan_scope="REAL")
        self.assertTrue(plan.real_authority_eligible)
        self.assertFalse(plan.export_eligible)

    def test_control_synthetic_fixture_plan_listing_its_source_revision_is_non_authoritative(self):
        plan = build(source_revision_ids=[SOURCE_REVISION], plan_scope="SYNTHETIC_FIXTURE")
        self.assertFalse(plan.real_authority_eligible)
        self.assertFalse(plan.export_eligible)

    def test_control_synthetic_fixture_structural_plan_may_omit_source_revision_ids(self):
        """Preservation: non-authoritative synthetic structural plans stay constructible.

        Contract §2 :39-40 keeps synthetic structural testing a *distinct* non-authoritative
        category ("does not create real editorial authority"; "no production eligibility from
        synthetic ... structural records") rather than forbidding the record, and three frozen
        pre-FR-11 tests construct exactly this state with an omitted ``source_revision_ids``:
        ``test_plan.py:21``, ``test_m3_end_to_end.py:14`` and
        ``test_fr15_full_chain.py::test_c2_chain_evidence_remains_synthetic``.  The GREEN fix
        must therefore be scope-conditioned; an unconditional reject would over-reject these
        structural states.
        """
        plan = build(source_revision_ids=_UNSET, plan_scope="SYNTHETIC_FIXTURE")
        self.assertEqual((), tuple(plan.source_revision_ids))
        self.assertFalse(plan.real_authority_eligible)
        self.assertFalse(plan.export_eligible)
        self.assertFalse(plan.to_record()["export_eligible"])

    def test_control_nonempty_mismatched_source_revision_ids_still_reject(self):
        """Frozen FR-11 negative (test_fr11_plan_chain.py:290) must not be loosened."""
        for scope in ("REAL", "SYNTHETIC_FIXTURE"):
            with self.subTest(scope=scope):
                with self.assertRaises(ValueError):
                    build(source_revision_ids=[OTHER_REVISION], plan_scope=scope)

    def test_control_blank_and_whitespace_only_lists_still_reject(self):
        for blank in ("", "   "):
            with self.subTest(entry=blank):
                with self.assertRaises(ValueError):
                    build(source_revision_ids=[blank], plan_scope="REAL")

    def test_control_superset_and_duplicate_listings_stay_constructible(self):
        """Containment, not equality or uniqueness: the schema declares neither."""
        for listed in ([SOURCE_REVISION, "revZ"], [SOURCE_REVISION, SOURCE_REVISION]):
            with self.subTest(listed=listed):
                plan = build(source_revision_ids=list(listed), plan_scope="REAL")
                self.assertIn(SOURCE_REVISION, plan.source_revision_ids)

    def test_control_fixture_plan_never_exports_even_with_a_resolving_policy_ref(self):
        refinement = binding_ref()
        plan = build(refinement=refinement, source_revision_ids=[SOURCE_REVISION],
                     plan_scope="SYNTHETIC_FIXTURE",
                     policy_decision_ref=refinement["refinement_id"])
        self.assertFalse(plan.export_eligible)

    def test_control_consistent_revision_chain_with_inherited_sources_stays_constructible(self):
        """``new_revision`` inherits the prior source set; an honest successor keeps working."""
        first = build(source_revision_ids=[SOURCE_REVISION], plan_scope="REAL")
        successor = new_revision(
            first, placements=[placement()], pinned_refinements={"r": binding_ref()},
            pinned_decisions={"r": human_decision(decision_id="d2")})
        self.assertEqual(("revA",), tuple(successor.source_revision_ids))
        self.assertEqual(first.digest, successor.supersedes)


class R6GreenPlacementProjection(unittest.TestCase):
    """GREEN regression additions for the MAJOR-D ``plan.py::to_record()`` producer half.

    These are GREEN controls, not RED: they pin the A.6 projection
    (``schemas/gate3/edit_plan_revision.json``: ``placements`` = array of string, Appendix A.6
    line 7957) and, per the root ruling, that the plan ``digest`` stays computed over the FULL
    internal L4 records so it does not silently become placement-id-only.
    """

    def _plan(self, placements):
        # REAL scope needs a non-empty declared source_revision_id (the MAJOR-C fix), so the
        # fixture declares one; the placement projection is the axis under test here.
        return build(source_revision_ids=[SOURCE_REVISION], plan_scope="REAL",
                     placements=placements)

    def test_control_a6_projection_emits_id_strings_and_keeps_full_internal_records(self):
        plan = self._plan([
            {"placement_id": "p1", "track": "V1", "timeline_start_ticks": 0,
             "timeline_end_ticks": 50,
             "timeline_domain": {"domain_id": "T", "time_base": {"num": 1, "den": 25}}},
        ])
        record = plan.to_record()
        self.assertEqual(["p1"], record["placements"])
        # FR-13 stays non-vacuous: the INTERNAL record still carries the interval.
        from gate3.placement import placement_interval
        self.assertIsNotNone(placement_interval(plan.placements[0]))
        self.assertEqual(50, plan.placements[0]["timeline_end_ticks"])

    def test_control_bare_string_placement_passes_through_unchanged(self):
        self.assertEqual(["p1"], self._plan(["p1"]).to_record()["placements"])

    def test_control_timeline_placement_record_projects_to_its_placement_id(self):
        from gate3.placement import TimelinePlacement
        from gate3.timeline import TimelineDomain
        placement_record = TimelinePlacement(
            "p1", "P", 1, "src", "dec", "V1", 1, 0, 50, "map1",
            TimelineDomain("tlA", TimeBase(1, 1000)))
        plan = self._plan([placement_record])
        self.assertEqual(["p1"], plan.to_record()["placements"])
        self.assertIsInstance(plan.placements[0], TimelinePlacement)

    def test_control_placement_projection_does_not_make_the_digest_id_only(self):
        """Two plans whose placements share an id but differ in interval must NOT share a digest.

        The emitted A.6 record is id-only, so a digest taken over the emitted form would make two
        materially different plans indistinguishable -- the plan revision's supersession identity
        would stop meaning what FR-11 requires.
        """
        def placement_record(end):
            return {"placement_id": "p1", "track": "V1", "timeline_start_ticks": 0,
                    "timeline_end_ticks": end,
                    "timeline_domain": {"domain_id": "T", "time_base": {"num": 1, "den": 25}}}
        short = self._plan([placement_record(50)])
        long = self._plan([placement_record(60)])
        self.assertEqual(["p1"], short.to_record()["placements"])
        self.assertEqual(["p1"], long.to_record()["placements"])
        self.assertNotEqual(
            short.digest, long.digest,
            "the plan digest became placement-id-only: two plans differing only in "
            "timeline_end_ticks (50 vs 60) hashed equal")
        self.assertNotEqual(short.to_record()["digest"], long.to_record()["digest"])

    def test_control_a6_ids_resolve_against_the_plans_own_l4_records(self):
        """The producer/consumer seam: A.6 carries ids, the L4 records stay reachable on the plan.

        The synthetic render consumer resolves the A.6 id strings against the full placement
        records (handed over under the ``resolved_placements`` keyword; lane G-D owns
        ``render_adapter.py``). This control pins the producer side of that handshake.
        """
        plan = self._plan([
            {"placement_id": "p1", "track": "V1", "timeline_start_ticks": 0,
             "timeline_end_ticks": 50,
             "timeline_domain": {"domain_id": "T", "time_base": {"num": 1, "den": 25}}},
        ])
        resolved_placements = {p["placement_id"]: p for p in plan.placements}
        self.assertEqual(["p1"], plan.to_record()["placements"])
        self.assertEqual(50, resolved_placements["p1"]["timeline_end_ticks"])


if __name__ == "__main__":
    unittest.main()
