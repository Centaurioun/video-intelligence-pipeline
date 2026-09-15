import unittest,pathlib,json
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision
TOOL={'name':'g3','version':'0.1'}
class T(unittest.TestCase):
 def test_chain(self):
  with scratch_dir('e2e') as d:
   o=generate_fixture('cfr_4s_shape',d,out_name='a.mp4');m=parse_iso_bmff_timing(o['path']);t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks']);r=refine(t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='rev',source_content_digest=o['sha256'],stream_index=0,container_path=o['path']);rep=run_verification(evidence_dir=d,subjects=[r],container_path=o['path']);self.assertEqual(rep['attestation']['agreement'],'AGREE');dec=EditorialDecision('d','SYNTHETIC_HUMAN','fixture','%s'%r['refinement_id'],1,'ACCEPT','structural',['keep'],fixture_scope='SYNTHETIC_FIXTURE');p=EditPlanRevision('P',1,['p1'],{r['refinement_id']:r},{r['refinement_id']:dec},plan_scope='SYNTHETIC_FIXTURE',pinned_evidence_digests={r['refinement_id']:r['evidence_digest']});self.assertFalse(p.real_authority_eligible)
