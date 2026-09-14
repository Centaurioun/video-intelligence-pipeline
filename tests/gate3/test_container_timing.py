import unittest
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.rational import Rational,TimeBase

class T(unittest.TestCase):
    def test_measure_bytes(self):
        with scratch_dir('ct') as d:
            o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4')
            m=parse_iso_bmff_timing(o['path'])
            self.assertEqual(m['pts_ticks'],(0,13,25,38,50,63,75,88))
            self.assertEqual(m['source_bytes_sha256'],o['sha256'])
            self.assertEqual(m['duration_consistency'],'MATCH')

    def test_origin(self):
        with scratch_dir('cto') as d:
            o=generate_fixture('origin_nonzero',d,out_name='a.mp4')
            self.assertEqual(parse_iso_bmff_timing(o['path'])['media_time_offset'],125)

    def test_media_timescale_1000_means_one_millisecond_per_tick(self):
        # Regression for seconds-per-tick orientation: media_timescale=1000 => tb=1/1000,
        # never TimeBase(1000,1). 500 ticks are exactly one half second.
        with scratch_dir('ct1000') as d:
            o=generate_fixture('vfr_nonuniform',d,out_name='v.mp4')
            m=parse_iso_bmff_timing(o['path'])
            self.assertEqual(m['media_timescale'],1000)
            tb=TimeBase(1,m['media_timescale'])
            self.assertEqual(tb.ticks_to_seconds(500),Rational(1,2))

if __name__=='__main__':
    unittest.main()
