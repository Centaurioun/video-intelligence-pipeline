import unittest
from gate3.refinement_request import RefinementRequest
class T(unittest.TestCase):
 def test_request(self):self.assertFalse(RefinementRequest('r','human','rev',1,2).is_candidate_assertion)
