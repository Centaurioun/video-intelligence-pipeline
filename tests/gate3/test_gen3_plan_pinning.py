"""Authority pins bind structural identity AND evidence identity (Spec §16).

Fixture-consistency correction (same correction Task 12 recorded in
``test_gen3_export_authority.py``)
---------------------------------------------------------------------------------------------
The plan's Step-1 block hand-builds a *declaration-only* refinement whose C2 entry names a
non-existent ``/tmp/a.mp4`` with a fabricated ``"a"*64`` digest.  After the FX-2
authoritative-binding correction ``EditPlanRevision.__post_init__`` consumes
``gate3.refinement.is_binding_eligible``, which **re-measures the named source bytes**, so a
plan pinning that declaration raises
``ValueError: not an authoritatively binding-eligible gate3 refinement`` and NO plan of that
shape can be constructed at all.

The corrected fixture builds the pinned refinement through the **authoritative producer**
(``gate3.refinement.refine``) over REAL named synthetic bytes, exactly as the plan itself
documents for the FR-11 / FX-2 fixtures.  Every test class name, every test method name, and
every assertion from the plan's Step-1 block is preserved verbatim; only the fixture
construction and the module imports changed.  Two further fixture corrections are recorded:
(1) the plan's Step-1 block pins ``{"refinement_id": "ref_constant", ...}`` under the key
``"r"``, which ``EditPlanRevision.__post_init__`` refuses (``refinement key must equal
refinement_id``) and which the pinned ``decision()`` (``decided_on_refinement == "r"``) would
also refuse; the corrected fixture therefore holds the structural id constant at ``"r"``.
(2) the C2 entry is the measured entry, not a hand-written declaration.  The same-ID /
different-evidence variants (N13-N19) still share exactly ONE structural id while carrying
distinct evidence identities, which is the property those controls assert.
"""
import atexit
import copy
import shutil
import tempfile
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_REFINEMENT
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from tests.gate3.test_gen3_export_authority import decision, placement

_FIXTURE_DIR = tempfile.mkdtemp(prefix="gate3-plan-pinning-")
atexit.register(shutil.rmtree, _FIXTURE_DIR, ignore_errors=True)
_NAMED_BYTES = generate_fixture("cfr_4s_shape", _FIXTURE_DIR, out_name="plan-pinning.mp4")
_MEASURED = parse_iso_bmff_timing(_NAMED_BYTES["path"])
_TABLE = PtsTable(TimeBase(1, _MEASURED["media_timescale"]), tuple(_MEASURED["pts_ticks"]))
_FIXTURE_TOOL = {"name": "gate3-plan-pinning-fixture", "version": "0.1"}


def binding_ref(dts=None):
    """A genuine FR-01 byte-bound refinement over this module's named synthetic bytes.

    ``dts=None`` means "the dts_ticks the named bytes actually measured"; an explicit value
    overrides only the C2 entry's ``dts_ticks`` (the fixture stream has ``has_b_frames == 0``
    and ``pts_equals_dts is True``, so T8 does not require — and the binding predicate does
    not compare — decode timestamps, which is what lets a same-ID/different-evidence variant
    stay binding-eligible while changing its evidence identity).
    """
    record = refine(
        _TABLE, (int(_MEASURED["pts_ticks"][0]), int(_MEASURED["pts_ticks"][4])),
        attempt_id="plan-pinning-fixture", tool_identity=_FIXTURE_TOOL,
        time_domain="source_pts", precision="source-pts", retain_enumeration=True,
        source_revision_id="rev", source_content_digest=_NAMED_BYTES["sha256"],
        stream_index=0, container_path=_NAMED_BYTES["path"])
    if "blocked" in record:
        raise AssertionError(f"the plan-pinning named-byte fixture was refused: {record!r}")
    record = dict(record)
    record["refinement_id"] = "r"
    if dts is not None:
        for e in record["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = list(dts)
    record["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, record)
    return record


def plan_with(ref, evidence_digests=None):
    return EditPlanRevision("P", 1, [placement()], {"r": ref}, {"r": decision()},
                            source_revision_ids=["rev"], plan_scope="REAL",
                            policy_decision_ref="r", pinned_evidence_digests=evidence_digests)


class TestPinning(unittest.TestCase):
    def test_pin_records_the_evidence_identity(self):
        ref = binding_ref()
        p = plan_with(ref, {"r": ref["evidence_digest"]})
        self.assertEqual(p.pinned_evidence_digests["r"], ref["evidence_digest"])

    def test_same_id_different_evidence_is_refused(self):
        ref = binding_ref()
        other = copy.deepcopy(ref)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        other["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, other)
        self.assertEqual(ref["refinement_id"], other["refinement_id"])
        with self.assertRaises(ValueError):
            plan_with(other, {"r": ref["evidence_digest"]})

    def test_mismatched_pinned_digest_is_refused(self):
        ref = binding_ref()
        with self.assertRaises(ValueError):
            plan_with(ref, {"r": "0" * 64})

    def test_absent_pinned_digest_is_refused(self):
        ref = binding_ref()
        with self.assertRaises(ValueError):
            plan_with(ref, None)

    def test_revision_digest_covers_pinned_evidence(self):
        ref = binding_ref()
        a = plan_with(ref, {"r": ref["evidence_digest"]})
        other = copy.deepcopy(ref)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["composition_offsets"] = [0, 0, 0, 41]
        other["evidence_digest"] = authority.evidence_digest(RECORD_KIND_REFINEMENT, other)
        b = plan_with(other, {"r": other["evidence_digest"]})
        self.assertNotEqual(a.digest, b.digest, "B53: the revision digest must cover pinned evidence")


if __name__ == "__main__":
    unittest.main()
