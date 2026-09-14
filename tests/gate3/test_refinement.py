import unittest
from gate3.refinement import refine,is_binding_eligible
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
TOOL={'name':'gate3','version':'0.1'}
class T(unittest.TestCase):
 def setUp(self):self.t=PtsTable(TimeBase(1,25),(0,13,25,38,50))
 def test_binding(self):
  # R-11.b: FR-01 requires binding authority to derive from named bytes (or a verified persisted
  # measurement artifact), so this test supplies a real measured fixture. Assertion unchanged.
  with scratch_dir('rb') as d:
   o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');m=parse_iso_bmff_timing(o['path'])
   t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks'])
   r=refine(t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='r',source_content_digest=o['sha256'],stream_index=0,container_path=o['path']);self.assertTrue(is_binding_eligible(r))
 def test_non_source(self):self.assertEqual(refine(self.t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='timeline_time',precision='timeline-rational',source_revision_id='r',source_content_digest='d',stream_index=0)['blocked'],'UNSUPPORTED_BINDING_DOMAIN')
 def test_old_tail_channels_absent(self):
  with self.assertRaises(TypeError):refine(self.t,(0,63),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='r',source_content_digest='d',stream_index=0,tail={})
