import unittest
from gate3.temporal import tail_end
from gate3.pts import PtsTable
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_tail(self):
  t=PtsTable(TimeBase(1,25),(0,13,25,38));self.assertEqual(tail_end(t,container_facts={'nb_frames':4,'duration_ts':51,'duration_consistency':'MATCH'}).end_ticks,51)
 def test_mismatch(self):
  t=PtsTable(TimeBase(1,25),(0,13,25,38));self.assertFalse(tail_end(t,container_facts={'nb_frames':4,'duration_ts':51,'duration_consistency':'MISMATCH'}).binding_eligible)
