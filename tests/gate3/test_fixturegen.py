import unittest,pathlib
from gate3.fixturegen import generate_fixture,scratch_dir
class T(unittest.TestCase):
 def test_mp4(self):
  with scratch_dir('fg') as d:
   o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');raw=pathlib.Path(o['path']).read_bytes();self.assertEqual(raw[4:8],b'ftyp');self.assertIn(b'stts',raw)
 def test_return_has_no_timing_oracle(self):
  with scratch_dir('fg2') as d:o=generate_fixture('origin_nonzero',d,out_name='a.mp4')
  self.assertNotIn('pts_ticks',o)
