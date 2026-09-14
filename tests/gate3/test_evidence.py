import unittest
from gate3.evidence import *
class T(unittest.TestCase):
 def test_flags_not_attestation(self):self.assertFalse(is_verifier_produced({'agreement':'AGREE','independent_of_producer':True}))
 def test_binding_requires_provenance(self):self.assertFalse(may_consume_for_binding({'evidence_class':'MEASURED','time_domain':'source_pts'}))
