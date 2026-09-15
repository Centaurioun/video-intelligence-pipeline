import atexit,shutil,tempfile,unittest,json
from gate3.plan import EditPlanRevision,new_revision
from gate3.editorial import EditorialDecision
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
# R-14 fixture correction, superseded by the FX-2 owner ruling (ledger sec.16): the pinned
# refinement must carry genuine FR-01 byte-bound evidence, so it is produced by `refine()` from
# real named synthetic bytes. No assertion in this module changed.
_D=tempfile.mkdtemp(prefix='gate3-test-plan-binding-');atexit.register(shutil.rmtree,_D,ignore_errors=True)
_O=generate_fixture('cfr_4s_shape',_D,out_name='binding.mp4');_M=parse_iso_bmff_timing(_O['path'])
_T=PtsTable(TimeBase(1,_M['media_timescale']),tuple(_M['pts_ticks']))
REF=refine(_T,(0,50),attempt_id='a',tool_identity={'name':'gate3-test-plan','version':'0.1'},time_domain='source_pts',precision='source-pts',source_revision_id='rev',source_content_digest=_O['sha256'],stream_index=0,container_path=_O['path'])
REF['refinement_id']='r'
# Task 13 (Spec §16): an authority pin is the pair (refinement_id, evidence_digest). `REF` is
# produced through the authoritative producer and already carries `evidence_digest`. No
# assertion in this module changed -- only this construction did.
_PINS={'r':REF['evidence_digest']}
class T(unittest.TestCase):
 def test_json(self):
  d=EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']);p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},['rev'],pinned_evidence_digests=_PINS);json.dumps(p.to_record())
 def test_fixture_no_real(self):
  d=EditorialDecision('d','SYNTHETIC_HUMAN','f','r',1,'ACCEPT','why',['keep'],fixture_scope='SYNTHETIC_FIXTURE');p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},plan_scope='SYNTHETIC_FIXTURE',pinned_evidence_digests=_PINS);self.assertFalse(p.real_authority_eligible)
