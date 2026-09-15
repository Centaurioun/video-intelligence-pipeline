"""FX-2 RED -- Gate-3 binding authority is not a record shape.

Authority: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` sec.4 FR-01/FR-11, plus the
owner ruling recorded in `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md`
sec.16 (FX-2):

  "FR-01 requires binding-eligible C2 coordinates/digest/stream to derive from named source bytes or
  a verified persisted byte-bound measurement artifact; FR-11 requires the plan chain to consume
  binding-eligible exact refinements. Therefore a shape-only predicate must not by itself establish
  Gate-3 binding authority."

Every forged record below is the one lane B's preserved `certification-round-1/lane-b-probes/
probe2_binding.py` manufactures: a hand-built dict whose `validation_results` carries a
self-consistent `C2_named_byte_binding` entry.  `is_binding_eligible` / `may_consume_for_binding`
must not accept it, and `EditPlanRevision` must not pin it.  The final positive control is the
anti-over-rejection oracle: an honest `refine(container_path=<measured path>)` record must stay
authoritative.

Synthetic bytes come from the in-repo deterministic fixture generator only; no network, no protected
media, no real-media editing.
"""
import contextlib
import unittest

from gate3.editorial import EditorialDecision
from gate3.evidence import may_consume_for_binding
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine

TOOL = {"name": "gate3", "version": "0.1"}

# The named synthetic bytes (recipe cfr_4s_shape): media timescale 25, one timing-bearing trak,
# enumerated presentation PTS (0, 13, 25, 38, 50, 63, 75, 88).
REAL_PTS = (0, 13, 25, 38, 50, 63, 75, 88)
# The enumeration lane B's forgery declares; the named bytes never enumerate it.
FORGED_PTS = (0, 10, 20)
# A digest no file on this machine has (and which the named bytes do not hash to).
FABRICATED_DIGEST = "a" * 64


def forged_record(refinement_id, digest, pts_ticks, *, stream_index=0, start_ticks=0,
                  end_ticks=20, nb_frames=None, container_path=None,
                  measurement_artifact_path=None):
    """Reproduce lane B's probe2 hand-forged C2 record (optionally naming real bytes).

    When ``container_path`` is supplied the record *names* bytes whose measurement the record's own
    enumeration/digest contradict; without it the record names no bytes at all.
    """
    entry = {
        "check": "C2_named_byte_binding",
        "derivation": "named_bytes_remeasured",
        "source_bytes_sha256": digest,
        "measured_stream_index": stream_index,
        "media_timescale": 25,
        "nb_frames": nb_frames if nb_frames is not None else len(pts_ticks),
        "pts_ticks": list(pts_ticks),
        # Owner ruling R-6 (design spec §14, Task 6): the structural T8 self-consistency predicate
        # `_dts_evidence_ok` runs for BOTH binding domains and fails closed on absent/ill-typed
        # reorder facts (the pre-existing BLOCKER-2 discipline: absent facts cannot establish that
        # no DTS evidence is required).  A shape-complete forgery must therefore declare the
        # reorder facts of the intra-only stream it claims, so that `dts_evidence_required` is
        # honestly False and no `dts_ticks` are required.  Previously these facts were omitted,
        # which encoded the domain-limited reading of T8 in `is_structurally_eligible` that the
        # owner ratified as incorrect.
        "has_b_frames": 0,
        "pts_equals_dts": True,
        "dts_evidence_required": False,
    }
    if container_path is not None or measurement_artifact_path is not None:
        entry["byte_authority"] = {
            "container_path": container_path,
            "measurement_artifact_path": measurement_artifact_path,
            "selected_stream_index": None,
        }
    return {
        "refinement_id": refinement_id, "attempt_id": "forged-attempt",
        "source_revision_id": "rev-forged", "source_content_digest": digest,
        "stream_index": stream_index, "evidence_class": "MEASURED",
        "time_domain": "source_pts", "precision": "source-pts",
        "start_ticks": start_ticks, "end_ticks": end_ticks,
        "endpoint_semantics": "half_open", "end_is_stream_tail": False,
        "method": {"tool": {"name": "attacker"}, "derivation": "pts_start_tick->pts_end_tick",
                   "retained_enumeration": True},
        "method_kind": "deterministic", "replay_availability": "replayable",
        "validation_results": [entry],
        "uncertainty": [], "produced_by_gate3_refinement_attempt": True,
    }


def forged_decision(refinement_id):
    return EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", refinement_id, 1,
                             "ACCEPT", "forged", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")


class AuthoritativeBindingT(unittest.TestCase):
    @contextlib.contextmanager
    def named_bytes(self, name):
        """Yield (fixture, measured facts) for real named synthetic container bytes."""
        with scratch_dir(name) as d:
            o = generate_fixture("cfr_4s_shape", d, out_name="real.mp4")
            from gate3.container import parse_iso_bmff_timing
            m = parse_iso_bmff_timing(o["path"])
            self.assertEqual(tuple(m["pts_ticks"]), REAL_PTS)
            self.assertEqual(m["source_bytes_sha256"], o["sha256"])
            yield o, m

    def honest_record(self, o, m):
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        record = refine(
            table, (0, 50), attempt_id="a", tool_identity=TOOL, time_domain="source_pts",
            precision="source-pts", source_revision_id="rev-honest",
            source_content_digest=o["sha256"], stream_index=0, container_path=o["path"],
        )
        self.assertNotIn("blocked", record, f"honest refine was refused: {record!r}")
        return record

    def assert_cannot_authorize(self, record, what):
        self.assertFalse(
            is_binding_eligible(record),
            f"{what} manufactured authoritative binding eligibility: {record!r}",
        )
        self.assertFalse(
            may_consume_for_binding(record),
            f"{what} became consumable for binding: {record!r}",
        )

    # ------------------------------------------------------------------ #
    # 1. The probe2 forgery: a fabricated digest naming no bytes at all.  #
    # ------------------------------------------------------------------ #
    def test_fabricated_digest_with_no_named_bytes_cannot_authorize(self):
        """FX-2 RED 1: digest 'a'*64 exists nowhere; shape alone must not create authority."""
        record = forged_record("ref_nobytes", FABRICATED_DIGEST, FORGED_PTS)
        self.assert_cannot_authorize(
            record, "a fabricated digest (no such bytes on disk, no canonical byte-bound entry)")

    # ------------------------------------------------------------------ #
    # 2. The harder probe2 case: REAL digest, contradicting enumeration.  #
    # ------------------------------------------------------------------ #
    def test_real_digest_with_contradicting_enumeration_cannot_authorize(self):
        """FX-2 RED 2: the name is honest but the enumerated coordinates contradict it.

        Lane B's exact case: the declared digest is the real digest of the named fixture bytes,
        while the declared enumeration/stream/nb_frames contradict what those bytes enumerate.
        """
        with self.named_bytes("fx02_contradicted") as (o, m):
            record = forged_record("ref_contra", o["sha256"], FORGED_PTS, nb_frames=len(FORGED_PTS))
            self.assertNotEqual(tuple(FORGED_PTS), tuple(m["pts_ticks"]))
            self.assert_cannot_authorize(
                record,
                "real named-byte digest ({}...) paired with a contradicting enumeration {}".format(
                    o["sha256"][:12], list(FORGED_PTS)))

    def test_forgery_naming_real_bytes_it_contradicts_cannot_authorize(self):
        """FX-2 RED 3: naming the real path does not rescue a contradicting enumeration."""
        with self.named_bytes("fx02_named_contradicted") as (o, m):
            record = forged_record("ref_named_contra", o["sha256"], FORGED_PTS,
                                   nb_frames=len(FORGED_PTS), container_path=o["path"])
            self.assert_cannot_authorize(
                record,
                "a record naming {} but declaring the enumeration {}".format(
                    o["path"], list(FORGED_PTS)))

    def test_forgery_naming_a_digest_the_bytes_do_not_hash_to_cannot_authorize(self):
        """FX-2 RED 4: naming real bytes whose digest is not the declared one cannot authorize."""
        with self.named_bytes("fx02_named_wrong_digest") as (o, m):
            # Fully self-consistent shape pre-fix (endpoints are enumeration members), so the only
            # thing wrong with this record is that the bytes it names hash to a different digest.
            record = forged_record("ref_wrong_digest", FABRICATED_DIGEST, tuple(m["pts_ticks"]),
                                   start_ticks=m["pts_ticks"][0], end_ticks=m["pts_ticks"][-1],
                                   container_path=o["path"])
            self.assertNotEqual(FABRICATED_DIGEST, o["sha256"])
            self.assert_cannot_authorize(
                record, "a record naming {} while declaring the fabricated digest {!r}".format(
                    o["path"], FABRICATED_DIGEST))

    def test_byte_authority_naming_absent_bytes_cannot_authorize(self):
        """FX-2 RED 5: a named byte source that does not exist cannot create authority."""
        import tempfile
        absent = tempfile.mkdtemp(prefix="fx02-absent-") + "/never-written.mp4"
        record = forged_record("ref_absent", FABRICATED_DIGEST, FORGED_PTS, container_path=absent)
        self.assert_cannot_authorize(record, f"a named byte source that does not exist ({absent})")

    # ------------------------------------------------------------------ #
    # 3. Plan consumption must use the authoritative predicate.           #
    # ------------------------------------------------------------------ #
    def test_plan_cannot_pin_a_non_authoritative_refinement(self):
        """FX-2 RED 6: the probe's plan pin of a fabricated refinement must be refused."""
        record = forged_record("ref_nobytes", FABRICATED_DIGEST, FORGED_PTS)
        with self.assertRaises(ValueError):
            EditPlanRevision(
                "PLAN_ATTACK", 1, placements=["p1"],
                pinned_refinements={"ref_nobytes": record},
                pinned_decisions={"ref_nobytes": forged_decision("ref_nobytes")},
                source_revision_ids=["rev-forged"], plan_scope="SYNTHETIC_FIXTURE")

    def test_plan_cannot_pin_a_refinement_naming_bytes_it_contradicts(self):
        """FX-2 RED 7: a plan cannot pin a record whose named bytes contradict its enumeration."""
        with self.named_bytes("fx02_plan_contradicted") as (o, m):
            record = forged_record("ref_contra", o["sha256"], FORGED_PTS, nb_frames=len(FORGED_PTS),
                                  container_path=o["path"])
            with self.assertRaises(ValueError):
                EditPlanRevision(
                    "PLAN_ATTACK", 1, placements=["p1"],
                    pinned_refinements={"ref_contra": record},
                    pinned_decisions={"ref_contra": forged_decision("ref_contra")},
                    source_revision_ids=["rev-forged"], plan_scope="SYNTHETIC_FIXTURE")

    # ------------------------------------------------------------------ #
    # 5. The semantic split itself (post-GREEN control, not RED evidence: #
    #    `is_structurally_eligible` did not exist at the base SHA).       #
    # ------------------------------------------------------------------ #
    def test_structural_surface_remains_available_but_never_authorizes(self):
        """A shape-only declaration must be *reachable* as structural and never as authority.

        Re-shaped under owner ruling R-6 (design spec §14): the previous fixture omitted the
        reorder facts, encoding the domain-limited reading of T8 in `is_structurally_eligible`
        (`source_pts`-only), which the owner ratified as incorrect.  The forgery is now genuinely
        shape-complete under the BOTH-domain rule and the structural surface is therefore
        reachable — while it still confers no binding authority.
        """
        # re-shaped under owner ruling R-6: the previous fixture omitted the reorder facts,
        # encoding the domain-limited reading of T8 in `is_structurally_eligible`, which the owner
        # ratified as incorrect.
        record = forged_record("ref_nobytes", FABRICATED_DIGEST, FORGED_PTS)
        self.assertTrue(
            is_structurally_eligible(record),
            "the split requires an explicitly structural surface for shape-only consumers; the "
            f"probe2 forgery is shape-complete under the R-6 both-domain rule: {record!r}")
        self.assertFalse(
            is_binding_eligible(record),
            "the structural surface must never by itself establish binding authority: this forgery "
            "names no real bytes and its digest is fabricated")

    # ------------------------------------------------------------------ #
    # 4. Anti-over-rejection control (ALREADY_PASSES oracle).             #
    # ------------------------------------------------------------------ #
    def test_control_honest_byte_bound_record_stays_authoritative_and_pinnable(self):
        """The authoritative predicate must still admit genuine named-byte derivation."""
        with self.named_bytes("fx02_control") as (o, m):
            record = self.honest_record(o, m)
            self.assertTrue(
                is_binding_eligible(record),
                f"honest byte-derived refinement lost binding authority: {record!r}")
            self.assertTrue(
                may_consume_for_binding(record),
                f"honest byte-derived refinement became unconsumable: {record!r}")
            plan = EditPlanRevision(
                "PLAN_HONEST", 1, placements=["p1"],
                pinned_refinements={record["refinement_id"]: record},
                pinned_decisions={record["refinement_id"]:
                                  forged_decision(record["refinement_id"])},
                source_revision_ids=["rev-honest"], plan_scope="SYNTHETIC_FIXTURE",
                # Task 13 Step 5 (spec §16): the authority pin is the pair
                # (refinement_id, evidence_digest); the honest producer recorded this identity.
                # No assertion changes -- only this construction did.
                pinned_evidence_digests={record["refinement_id"]: record["evidence_digest"]})
            self.assertFalse(plan.export_eligible)
            self.assertFalse(plan.real_authority_eligible)


if __name__ == "__main__":
    unittest.main()
