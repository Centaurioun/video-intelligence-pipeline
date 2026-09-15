import unittest
from gate3.editorial import EditorialDecision,ModelToolPrincipalError
class T(unittest.TestCase):
 def test_human(self):self.assertTrue(EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']).real_authority_eligible)
 def test_bare_human_principal_has_no_authority_evidence(self):
  self.assertIsNone(EditorialDecision('d','human','e','r',1,'ACCEPT','why',['keep']).principal_authority_evidence)
 def test_model_reject(self):
  with self.assertRaises(ModelToolPrincipalError):EditorialDecision('d','model','e','r',1,'ACCEPT','why')
