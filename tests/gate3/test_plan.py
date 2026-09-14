import unittest,json
from gate3.plan import EditPlanRevision,new_revision
from gate3.editorial import EditorialDecision
# R-14 fixture correction: FR-01 requires named-byte binding evidence, so REF carries a
# self-consistent C2 binding entry. No assertion in this module changed.
_D='d'*64;_P=(0,13,25,38,50)
REF={'refinement_id':'r','produced_by_gate3_refinement_attempt':True,'evidence_class':'MEASURED','time_domain':'source_pts','source_content_digest':_D,'stream_index':0,'start_ticks':_P[0],'end_ticks':_P[-1],'end_is_stream_tail':False,'method':{'retained_enumeration':True},'validation_results':[{'check':'C2_named_byte_binding','derivation':'named_bytes_remeasured','source_bytes_sha256':_D,'measured_stream_index':0,'pts_ticks':list(_P),'nb_frames':len(_P)}]}
class T(unittest.TestCase):
 def test_json(self):
  d=EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']);p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},['rev']);json.dumps(p.to_record())
 def test_fixture_no_real(self):
  d=EditorialDecision('d','SYNTHETIC_HUMAN','f','r',1,'ACCEPT','why',['keep'],fixture_scope='SYNTHETIC_FIXTURE');p=EditPlanRevision('P',1,['x'],{'r':REF},{'r':d},plan_scope='SYNTHETIC_FIXTURE');self.assertFalse(p.real_authority_eligible)
