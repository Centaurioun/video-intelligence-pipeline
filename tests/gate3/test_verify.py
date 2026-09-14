import unittest,tempfile
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification,mandatory_checks_passed
TOOL={'name':'g3','version':'0.1'}
class T(unittest.TestCase):
 def chain(self,d):
  o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');m=parse_iso_bmff_timing(o['path']);t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks']);r=refine(t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='rev',source_content_digest=o['sha256'],stream_index=0,container_path=o['path']);return o,m,r
 def test_agree(self):
  with scratch_dir('v') as d:
   o,m,r=self.chain(d);rep=run_verification(evidence_dir=d,subjects=[r],container_path=o['path']);self.assertEqual(rep['attestation']['agreement'],'AGREE');self.assertTrue(mandatory_checks_passed(rep)[0])
 def test_same_pts_wrong_bytes_disagree(self):
  with scratch_dir('v2') as d:
   a,m,r=self.chain(d);b=generate_fixture('revision_reencode',d,out_name='b.mp4');rep=run_verification(evidence_dir=d,subjects=[r],container_path=b['path']);self.assertEqual(rep['attestation']['agreement'],'DISAGREE')
 def test_fake_tail_disagree(self):
  with scratch_dir('vt') as d:
   o,m,r=self.chain(d);fake=dict(r,refinement_id='fake',end_ticks=1000,end_is_stream_tail=True);rep=run_verification(evidence_dir=d,subjects=[fake],container_path=o['path']);self.assertEqual(rep['attestation']['agreement'],'DISAGREE')
