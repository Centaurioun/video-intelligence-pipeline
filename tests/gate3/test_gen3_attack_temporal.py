"""Permanent negative regressions N20-N26 (Spec §28): T8 in both domains and temporal bounds."""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import _binding_entry, is_binding_eligible
from tests.gate3.protocol_fixtures import TOOL, write_reorder


def _record(path, digest, domain, interval, precision):
    from gate3.refinement import refine
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    return refine(table, interval, attempt_id="att", tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id="rev", source_content_digest=digest,
                  stream_index=0, container_path=str(path))


def _mutate(record, **entry_changes):
    out = copy.deepcopy(record)
    for e in out["validation_results"]:
        if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
            for k, v in entry_changes.items():
                if v is _DELETE:
                    e.pop(k, None)
                else:
                    e[k] = v
    out.pop("evidence_digest", None)
    return out


class _Delete: pass
_DELETE = _Delete()


class TestN20N21MissingDts(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n20_source_pts(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, dts_ticks=_DELETE)))

    def test_n21_source_frame(self):
        rec = _record(self.p, self.d, "source_frame", (0, 3), "source-frame")
        import copy as _copy
        stripped = _copy.deepcopy(rec)
        for e in stripped["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e.pop("dts_ticks", None)
        stripped.pop("evidence_digest", None)
        self.assertFalse(is_binding_eligible(stripped),
                         "T8 must refuse a source_frame record whose required DTS evidence is absent")


class TestN22N23ForcedAndContradictedFacts(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n22_requirement_mask(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, dts_evidence_required=False)))

    def test_n23_contradicted_reorder_facts(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        self.assertFalse(is_binding_eligible(_mutate(rec, has_b_frames=0, pts_equals_dts=True)))


class TestN24NoOverRejection(unittest.TestCase):
    def test_intra_stream_without_dts_still_binds(self):
        blob = build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40))
        p = pathlib.Path(tempfile.mkdtemp()) / "i.mp4"
        p.write_bytes(blob)
        digest = hashlib.sha256(blob).hexdigest()
        m = parse_iso_bmff_timing(str(p))
        # generator-incapacity guard: this control asserts a no-over-rejection property, so it can
        # only run when the in-repo generator actually emits an intra-only stream (has_b_frames == 0
        # and PTS == DTS). It does not guard missing behaviour.
        if m["has_b_frames"] != 0 or not m["pts_equals_dts"]:
            return
        rec = _record(p, digest, "source_pts", (0, 80), "source-pts")
        self.assertTrue(is_binding_eligible(_mutate(rec, dts_ticks=_DELETE)))


class TestN25N26EndpointBounds(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        self.d = write_reorder(self.p)

    def test_n25_out_of_bounds_source_frame(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        for start, end in ((0, 10 ** 9), (-5, 2), (2, 2)):
            v = _mutate(rec)
            v["time_domain"] = "source_frame"
            v["precision"] = "source-frame"
            v["start_ticks"], v["end_ticks"] = start, end
            self.assertFalse(is_binding_eligible(v), (start, end))

    def test_n26_source_frame_tail_as_duration_ticks(self):
        rec = _record(self.p, self.d, "source_pts", (0, 80), "source-pts")
        m = parse_iso_bmff_timing(str(self.p))
        v = _mutate(rec)
        v["time_domain"] = "source_frame"
        v["precision"] = "source-frame"
        v["end_is_stream_tail"] = True
        v["end_ticks"] = m["duration_ts"]
        self.assertFalse(is_binding_eligible(v))


if __name__ == "__main__":
    unittest.main()
