import unittest
from gate3.prerevision import *
class T(unittest.TestCase):
 def test_pending(self):self.assertEqual(PreRevisionRecord('r','drive://x','PENDING').to_record()['revision_resolution'],'PENDING')
 def test_successor(self):self.assertNotIn('supersedes',resolve_prerevision(PreRevisionRecord('r','x','PENDING'),source_revision_id='rev',supersedes='r',interval_ref='i').to_candidate_fields())
