import unittest,json,pathlib
from gate3.schema_subset import validate
ROOT=pathlib.Path('schemas/gate3')
NAMES=('ingress_candidate','prerevision','refinement','editorial_decision','presentation_manifest','edit_plan_revision','timeline_placement','mapping_artifact','qc_report','verifier_attestation','fixture_attestation','run_manifest')
class T(unittest.TestCase):
 def test_all_present(self):
  for n in NAMES:self.assertFalse(json.loads((ROOT/f'{n}.json').read_text()).get('additionalProperties'))
 def test_a1_runtime(self):
  from gate3.ingress import validate_candidate
  raw={'assertion_id':'a','source_revision_id':'r','interval_id':'i','stream_index':0,'time_domain':'semantic_seconds','origin_description':'x','start':1,'end':2,'endpoint_semantics':'half_open','evidence_assertion_refs':[],'producer_attempt_id':'p','evidence_class':'VISUALLY_OBSERVED','producer_kind':'model','invocation_ref':'v','precision':'semantic-window','uncertainty':'unknown','assertion_status':'ACTIVE','refinement_eligibility':'NOT_ELIGIBLE'}
  rec=validate_candidate(raw)['record'];self.assertEqual(validate(rec,json.loads((ROOT/'ingress_candidate.json').read_text())),[])
 def test_runtime_projections(self):
  from gate3.prerevision import PreRevisionRecord
  from gate3.editorial import EditorialDecision
  from gate3.plan import EditPlanRevision
  pre=PreRevisionRecord('p','drive://x','PENDING').to_record();d=EditorialDecision('d','SYNTHETIC_HUMAN','f','r',1,'ACCEPT','why',['keep'],fixture_scope='SYNTHETIC_FIXTURE');ref={'refinement_id':'r','produced_by_gate3_refinement_attempt':True,'evidence_class':'MEASURED','time_domain':'source_pts'};pl=EditPlanRevision('P',1,['x'],{'r':ref},{'r':d},plan_scope='SYNTHETIC_FIXTURE').to_record()
  for n,r in [('prerevision',pre),('editorial_decision',d.to_record()),('edit_plan_revision',pl)]:self.assertEqual(validate(r,json.loads((ROOT/f'{n}.json').read_text())),[],n)
