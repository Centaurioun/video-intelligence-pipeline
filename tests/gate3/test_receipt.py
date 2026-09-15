import unittest,pathlib,json
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification
from gate3.receipt import build_receipt,measurement_record
from gate3.discriminating import build_discriminating_report,REPORT_NAME
TOOL={'name':'g3','version':'0.1'}
class T(unittest.TestCase):
 def test_persisted_chain(self):
  with scratch_dir('receipt') as d:
   d=pathlib.Path(d);c=generate_fixture('cfr_4s_shape',d,out_name='c.mp4');m=parse_iso_bmff_timing(c['path']);t=PtsTable(TimeBase(1,m['media_timescale']),m['pts_ticks']);r=refine(t,(0,50),attempt_id='a',tool_identity=TOOL,time_domain='source_pts',precision='source-pts',source_revision_id='rev',source_content_digest=c['sha256'],stream_index=0,container_path=c['path']);run_verification(evidence_dir=str(d),subjects=[r],container_path=c['path'],attempt_id='a');(d/'measurement.json').write_text(json.dumps(measurement_record(m)));(d/'resource.json').write_text(json.dumps({'resource_failure':None,'observed_max_heavy_children':1}));v=generate_fixture('vfr_nonuniform',d,out_name='v.mp4');build_discriminating_report(control_path=c['path'],fixture_path=v['path'],verifier_attempt_id='a',out_dir=str(d));(d/'run-manifest.json').write_text(json.dumps({'idempotency_key':'x','attempt_id':'a','failures':[],'tool_runtime_observations':{'modules_executed':1,'tests_passed':1}}));rc=build_receipt(candidate_sha='x',run_manifest_path=str(d/'run-manifest.json'),suite_command='suite',passed=1,verifier_report_path=str(d/'verification-report.json'),container_measurement_path=str(d/'measurement.json'),resource_evidence_path=str(d/'resource.json'),subject_ref=r['refinement_id'],discriminating_report_path=str(d/REPORT_NAME),expected_verifier_attempt_id='a',control_container_path=c['path'],fixture_container_path=v['path']);self.assertTrue(rc['m3_would_be_claimable'],rc['evidence_errors'])
 def test_no_boolean_authority(self):
  with self.assertRaises(TypeError):build_receipt(candidate_sha='x',suite_command='s',passed=1,discriminating_vfr_passed=True)
