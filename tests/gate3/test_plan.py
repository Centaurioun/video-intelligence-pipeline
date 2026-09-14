import unittest,json
from gate3.plan import EditPlanRevision,new_revision
from gate3.editorial import EditorialDecision
REF={'refinement_id':'r','produced_by_gate3_refinement_attempt':True,'evidence_class':'MEASURED','time_domain':'source_pts'}
class T(unittest.TestCase):
 def test_json(self):
  d=EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']);p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},['rev']);json.dumps(p.to_record())
 def test_fixture_no_real(self):
  d=EditorialDecision('d','SYNTHETIC_HUMAN','f','r',1,'ACCEPT','why',['keep'],fixture_scope='SYNTHETIC_FIXTURE');p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},plan_scope='SYNTHETIC_FIXTURE');self.assertFalse(p.real_authority_eligible)
