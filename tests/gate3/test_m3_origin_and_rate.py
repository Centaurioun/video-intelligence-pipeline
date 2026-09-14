import unittest
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.rational import TimeBase,Rational
class T(unittest.TestCase):
 def test_nonzero_origin(self):
  with scratch_dir('o') as d:o=generate_fixture('origin_nonzero',d,out_name='o.mp4');self.assertEqual(parse_iso_bmff_timing(o['path'])['media_time_offset'],125)
 def test_rational_rate_ticks(self):
  with scratch_dir('rr') as d:o=generate_fixture('cfr_30000_1001',d,out_name='r.mp4');m=parse_iso_bmff_timing(o['path']);self.assertEqual(TimeBase(1,m['media_timescale']).ticks_to_seconds(1001),Rational(1001,30000))
