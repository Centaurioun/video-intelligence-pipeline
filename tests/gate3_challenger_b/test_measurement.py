from __future__ import annotations
import tempfile
import unittest
from pathlib import Path

from .helpers import box, fullbox, make_mp4, mdhd, stts, timing_track
from gate3_challenger_b.measurement import measure_iso_bmff_timing, classify_vfr


class TestMeasurement(unittest.TestCase):
    def test_measures_named_bytes_and_classifies_control_from_pts(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'control.mp4'
            expected = make_mp4(p, timescale=25, sample_deltas=[13, 12, 13, 12, 13, 12, 13, 12])
            m = measure_iso_bmff_timing(p)
        self.assertEqual(m['source_bytes_sha256'], expected['sha256'])
        self.assertEqual(m['media_timescale'], 25)
        self.assertEqual(m['pts_ticks'], expected['pts_ticks'])
        self.assertEqual(m['duration_ts'], 100)
        self.assertEqual(m['stream_index'], 0)
        self.assertEqual(m['stream_count'], 1)
        c = classify_vfr(m)
        self.assertEqual(c['vfr'], 'false')
        self.assertEqual(c['reference_period_ticks'], {'numerator': 88, 'denominator': 7})

    def test_vfr_is_derived_from_measured_consecutive_pts_not_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'vfr.mp4'
            make_mp4(p, timescale=1000, sample_deltas=[40, 40, 80, 120, 40, 40])
            m = measure_iso_bmff_timing(p)
        c = classify_vfr(m)
        self.assertEqual(c['vfr'], 'true')
        self.assertTrue(c['nonconforming_deltas'])

    def test_ctts_composition_offsets_fail_closed_until_presentation_pts_are_supported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'reordered.mp4'
            deltas = [40, 40, 40]
            ctts_payload = fullbox() + (1).to_bytes(4, 'big') + (3).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
            stbl = box(b'stbl', stts(deltas) + box(b'ctts', ctts_payload))
            minf = box(b'minf', stbl)
            mdia = box(b'mdia', mdhd(1000, sum(deltas)) + minf)
            trak = box(b'trak', mdia)
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', trak))
            with self.assertRaisesRegex(ValueError, 'ctts'):
                measure_iso_bmff_timing(p)

    def test_multiple_timing_tracks_fail_closed_without_an_explicit_stream_selector(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'multi.mp4'
            t0 = timing_track(1000, [40, 40, 40])
            t1 = timing_track(1000, [50, 50, 50])
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', t0 + t1))
            with self.assertRaisesRegex(ValueError, 'multiple timing-bearing tracks'):
                measure_iso_bmff_timing(p)

    def test_edit_list_fails_closed_until_origin_mapping_is_supported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'edit-list.mp4'
            deltas = [40, 40, 40]
            elst_payload = fullbox() + (0).to_bytes(4, 'big')
            edts = box(b'edts', box(b'elst', elst_payload))
            stbl = box(b'stbl', stts(deltas))
            minf = box(b'minf', stbl)
            mdia = box(b'mdia', mdhd(1000, sum(deltas)) + minf)
            trak = box(b'trak', edts + mdia)
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', trak))
            with self.assertRaisesRegex(ValueError, 'edit-list'):
                measure_iso_bmff_timing(p)

    def test_missing_or_malformed_path_fails_closed(self):
        with self.assertRaises((OSError, ValueError)):
            measure_iso_bmff_timing('/definitely/absent/file.mp4')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'bad.mp4'
            p.write_bytes(b'not-an-mp4')
            with self.assertRaises(ValueError):
                measure_iso_bmff_timing(p)


if __name__ == '__main__':
    unittest.main()
