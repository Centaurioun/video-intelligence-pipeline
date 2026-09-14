import unittest
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
class T(unittest.TestCase):
 def test_reencode_same_timing_different_bytes(self):
  with scratch_dir('r') as d:
   a=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');b=generate_fixture('revision_reencode',d,out_name='b.mp4');self.assertNotEqual(a['sha256'],b['sha256']);self.assertEqual(parse_iso_bmff_timing(a['path'])['pts_ticks'],parse_iso_bmff_timing(b['path'])['pts_ticks'])
