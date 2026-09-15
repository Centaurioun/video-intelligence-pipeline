"""Gen-2 MEASURED/FR-01 gains must survive the authority-protocol refactor."""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.evidence import may_consume_for_binding
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import _binding_entry, is_binding_eligible, refine, recompute_tail
from tests.gate3.protocol_fixtures import TOOL, measured_reorder_record, write_reorder


class TestPersistedMeasurementArtifactRoute(unittest.TestCase):
    def test_artifact_naming_unresolvable_bytes_is_refused(self):
        m = parse_iso_bmff_timing(str(self._make()))
        art = {"source_bytes_sha256": "b" * 64, "media_timescale": m["media_timescale"],
               "nb_frames": m["nb_frames"], "duration_ts": m["duration_ts"],
               "duration_consistency": m["duration_consistency"],
               "pts_ticks": list(m["pts_ticks"]), "stream_index": m["stream_index"],
               "stream_count": m["stream_count"], "source_path": "/nonexistent/x.mp4"}
        facts, reason = verified_measurement_artifact(art, require_resolved_bytes=True)
        self.assertIsNone(facts)
        self.assertIsNotNone(reason)

    def _make(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "a.mp4"
        p.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))
        return p


class TestExactIntegerIdentity(unittest.TestCase):
    def _rec(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        m = parse_iso_bmff_timing(str(p))
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        return refine(table, (0, 80), attempt_id="att", tool_identity=TOOL,
                      time_domain="source_pts", precision="source-pts",
                      source_revision_id="rev", source_content_digest=m["source_bytes_sha256"],
                      stream_index=0, container_path=str(p))

    def test_bool_and_float_stream_index_are_refused(self):
        rec = self._rec()
        for bad in (True, False, 0.0, "0"):
            v = copy.deepcopy(rec)
            v["stream_index"] = bad
            v.pop("evidence_digest", None)
            self.assertFalse(is_binding_eligible(v), repr(bad))

    def test_source_frame_ordinal_bounds_are_enforced(self):
        """GEN-2 preserved gain: ``source_frame`` endpoints are bounded retained ordinals.

        CORRECTION (Task-7 case b).  The authored block mutated a ``source_pts`` record into
        ``source_frame``; that mutation also clears ``frame_ordinal_basis`` (``refine()`` only
        emits it in the ordinal domain), so the record is refused as SHAPE-malformed before the
        ordinal-bounds branch can decide anything.  Proven with a throwaway mutant that deletes
        ``if not (0<=start<end<=retained):return False`` from ``_binding_covers``: the authored
        variant still passed, i.e. it did not lock the bounds gain at all.  This control therefore
        builds an HONEST ``source_frame`` record over the same reorder bytes and mutates ONLY the
        endpoint pair, so ``0 <= start < end <= retained`` is the deciding predicate.  The
        assertions are the authored ones, unchanged.
        """
        from gate3.refinement import is_structurally_eligible
        p = pathlib.Path(tempfile.mkdtemp()) / "sf.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p, domain="source_frame", interval=(0, 3))
        # Positive control: the fixture is honestly shaped AND binding-eligible, and non-tail, so
        # the only variable the loop below changes is the endpoint pair.
        self.assertFalse(rec.get("end_is_stream_tail"))
        self.assertTrue(rec.get("frame_ordinal_basis"))
        self.assertTrue(is_structurally_eligible(rec))
        self.assertTrue(is_binding_eligible(rec))
        for bad in ((0, 10 ** 9), (-5, 2), (2, 2)):
            v = copy.deepcopy(rec)
            v["start_ticks"], v["end_ticks"] = bad
            v.pop("evidence_digest", None)
            self.assertFalse(is_binding_eligible(v), repr(bad))

    def test_relabelled_source_frame_without_ordinal_basis_never_binds(self):
        """The authored variant, retained as a correctly-named shape/semantics control.

        A ``source_pts`` record relabelled ``source_frame`` carries no ordinal basis, so it must
        never bind.  That is a real refusal asserted against real production behaviour, but it is
        refused on SHAPE regardless of its endpoints, so it cannot serve as the ordinal-bounds
        lock; ``test_source_frame_ordinal_bounds_are_enforced`` above carries that duty.
        """
        rec = self._rec()
        for bad in ((0, 10 ** 9), (-5, 2), (2, 2)):
            v = copy.deepcopy(rec)
            v["time_domain"] = "source_frame"
            v["precision"] = "source-frame"
            v["start_ticks"], v["end_ticks"] = bad
            v.pop("evidence_digest", None)
            self.assertFalse(is_binding_eligible(v), repr(bad))


class TestStructuralNeverGrantsBinding(unittest.TestCase):
    def test_stripping_byte_authority_removes_binding_but_not_shape_reason(self):
        from gate3.refinement import is_structurally_eligible
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        m = parse_iso_bmff_timing(str(p))
        table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
        rec = refine(table, (0, 80), attempt_id="att", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=m["source_bytes_sha256"],
                     stream_index=0, container_path=str(p))
        self.assertTrue(is_binding_eligible(rec))
        self.assertTrue(is_structurally_eligible(rec))
        stripped = copy.deepcopy(rec)
        for e in stripped["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e.pop("byte_authority", None)
        stripped.pop("evidence_digest", None)
        self.assertFalse(is_binding_eligible(stripped))
        self.assertTrue(is_structurally_eligible(stripped),
                        "shape-only must remain shape-only, not become the binding predicate")


if __name__ == "__main__":
    unittest.main()
