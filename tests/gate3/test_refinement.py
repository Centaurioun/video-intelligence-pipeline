import unittest
from gate3.refinement import refine,is_binding_eligible
from gate3.pts import PtsTable
from gate3.rational import TimeBase
TOOL={'name':'gate3','version':'0.1'}
class T(unittest.TestCase):
 def setUp(self):self.t=PtsTable(TimeBase(1,25),(0,13,25,38,50))
 def test_binding(self):
  r=refine(self.t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='r',source_content_digest='d',stream_index=0);self.assertTrue(is_binding_eligible(r))
 def test_non_source(self):self.assertEqual(refine(self.t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='timeline_time',precision='timeline-rational',source_revision_id='r',source_content_digest='d',stream_index=0)['blocked'],'UNSUPPORTED_BINDING_DOMAIN')
 def test_old_tail_channels_absent(self):
  with self.assertRaises(TypeError):refine(self.t,(0,63),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='r',source_content_digest='d',stream_index=0,tail={})
