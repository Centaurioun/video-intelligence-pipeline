import unittest,pathlib
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.render_adapter import render_synthetic
class T(unittest.TestCase):
 def test_render_artifact(self):
  with scratch_dir('render') as d:
   o=generate_fixture('cfr_4s_shape',d,out_name='s.mp4');r=render_synthetic(source_path=o['path'],out_path=str(pathlib.Path(d)/'render.bin'),placement={'start':0,'end':50},mapping_artifact_ref='m1',producer_attempt_id='a');self.assertTrue(pathlib.Path(r['path']).is_file());self.assertFalse(r['production_eligible'])
