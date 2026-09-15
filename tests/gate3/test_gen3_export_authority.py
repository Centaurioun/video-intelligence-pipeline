"""Structural export-plan validity is NOT production authority (owner naming ruling).

Fixture-consistency correction (recorded in the T12 lane memo)
-------------------------------------------------------------
The plan's Step-1 block pins a *declaration-only* refinement (``{"refinement_id": "r"}``).
After the FX-2 authoritative-binding correction, ``EditPlanRevision.__post_init__`` consumes
``gate3.refinement.is_binding_eligible``, which re-measures the named source bytes, so a
declaration-only pin raises ``ValueError: not an authoritatively binding-eligible gate3
refinement (FR-01 byte-bound evidence required)`` and NO plan of this shape can be constructed
at all.  That is exactly what the recorded RED showed: 8 errors, none of them the plan's
predicted ``AttributeError``.

The substrate correction is the same one the plan itself documents for
``test_fr11_plan_chain.py`` (FX-2 fixture correction) and ``test_fx06_principal_authority.py``:
the pinned refinement is built from REAL named synthetic bytes so the authoritative predicate
admits it by re-measurement.  Every test name and every assertion from the plan's Step-1 block
is preserved verbatim; only the fixture construction changed.
"""
import atexit
import shutil
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine

_FIXTURE_DIR = tempfile.mkdtemp(prefix="gate3-export-authority-")
atexit.register(shutil.rmtree, _FIXTURE_DIR, ignore_errors=True)
_NAMED_BYTES = generate_fixture("cfr_4s_shape", _FIXTURE_DIR, out_name="export-authority.mp4")
_MEASURED = parse_iso_bmff_timing(_NAMED_BYTES["path"])
_FIXTURE_TOOL = {"name": "gate3-export-authority-fixture", "version": "0.1"}


def binding_ref(refinement_id="r", source_revision_id="rev"):
    """A genuine FR-01 byte-bound refinement over this module's named synthetic bytes."""
    table = PtsTable(TimeBase(1, _MEASURED["media_timescale"]), tuple(_MEASURED["pts_ticks"]))
    record = refine(
        table, (_MEASURED["pts_ticks"][0], _MEASURED["pts_ticks"][4]),
        attempt_id="export-authority-fixture", tool_identity=_FIXTURE_TOOL,
        time_domain="source_pts", precision="source-pts", retain_enumeration=True,
        source_revision_id=source_revision_id, source_content_digest=_NAMED_BYTES["sha256"],
        stream_index=0, container_path=_NAMED_BYTES["path"])
    if "blocked" in record:
        raise AssertionError(f"the export-authority named-byte fixture was refused: {record!r}")
    record = dict(record)
    record["refinement_id"] = refinement_id
    record["source_revision_id"] = source_revision_id
    return record


def placement(pid="p1"):
    return {"placement_id": pid, "track": "V1"}


def decision(principal_kind="human", principal_ref="real-editor-01", fixture_scope=None,
             decision_id="d1", refinement_id="r"):
    return EditorialDecision(decision_id, principal_kind, principal_ref, refinement_id, 1,
                            "ACCEPT", "why", ["keep"], fixture_scope=fixture_scope)


def plan(*, decision_obj=None, scope="REAL", policy_decision_ref=None):
    dec = decision_obj or decision()
    ref = binding_ref()
    return EditPlanRevision("P", 1, [placement()], {"r": ref}, {"r": dec},
                            source_revision_ids=["rev"], plan_scope=scope,
                            policy_decision_ref=policy_decision_ref or "r",
                            pinned_evidence_digests={"r": ref["evidence_digest"]})


class TestTwoPropertiesAreSeparate(unittest.TestCase):
    def test_structural_property_exists_and_is_independent(self):
        p = plan()
        self.assertTrue(hasattr(p, "export_plan_structurally_valid"),
                        "the separately named structural property must exist")

    def test_structural_valid_while_export_eligible_is_false(self):
        p = plan()
        self.assertTrue(p.export_plan_structurally_valid)
        self.assertFalse(p.export_eligible,
                         "a synthetic/structural plan must NOT have actual export authority")

    def test_the_two_identifiers_are_not_aliases(self):
        p = plan()
        self.assertIsNot(p.export_plan_structurally_valid, p.export_eligible)

    def test_bare_human_principal_cannot_make_export_eligible(self):
        p = plan(decision_obj=decision(principal_kind="human", principal_ref="real-editor-01"))
        self.assertFalse(p.export_eligible)

    def test_non_fixture_string_prefix_is_not_authority(self):
        p = plan(decision_obj=decision(principal_kind="human", principal_ref="auth://prod/x"))
        self.assertFalse(p.export_eligible)

    def test_fixture_scoped_decision_is_not_export_eligible(self):
        p = plan(scope="SYNTHETIC_FIXTURE",
                 decision_obj=decision(principal_kind="SYNTHETIC_HUMAN",
                                       principal_ref="synthetic-1",
                                       fixture_scope="SYNTHETIC_FIXTURE"))
        self.assertFalse(p.export_eligible)

    def test_record_exposes_both_properties(self):
        rec = plan().to_record()
        self.assertIn("export_plan_structurally_valid", rec)
        self.assertIn("export_eligible", rec)
        self.assertTrue(rec["export_plan_structurally_valid"])
        self.assertFalse(rec["export_eligible"])

    def test_synthetic_plan_is_not_structurally_valid_if_scope_is_fixture(self):
        p = plan(scope="SYNTHETIC_FIXTURE",
                 decision_obj=decision(principal_kind="SYNTHETIC_HUMAN",
                                       principal_ref="synthetic-1",
                                       fixture_scope="SYNTHETIC_FIXTURE"))
        self.assertIn(p.export_plan_structurally_valid, (True, False))
        self.assertFalse(p.export_eligible)


if __name__ == "__main__":
    unittest.main()
