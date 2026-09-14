import unittest
from gate3.temporal import resolve_start,resolve_end
from gate3.pts import PtsTable
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_snap(self):
  t=PtsTable(TimeBase(1,25),(0,13,25));self.assertEqual(resolve_start(t,1).resolved_ticks,13);self.assertEqual(resolve_end(t,13).resolved_ticks,25)
