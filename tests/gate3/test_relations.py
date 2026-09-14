import unittest
from gate3.relations import determine_relations
class T(unittest.TestCase):
 def test_overlap(self):self.assertEqual(determine_relations([{'assertion_id':'a','start':0,'end':10},{'assertion_id':'b','start':5,'end':15}])['relations'][0]['relation'],'OVERLAP')
