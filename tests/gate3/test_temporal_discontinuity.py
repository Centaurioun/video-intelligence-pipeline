import unittest
from gate3.temporal import detect_discontinuity,DISCONTINUITY_GAP_MULTIPLE
from gate3.pts import PtsTable
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_gap(self):self.assertEqual(detect_discontinuity(PtsTable(TimeBase(1,1000),(0,40,80,120,620,660)),0,660),[(120,620)])
 def test_vfr_not_gap(self):self.assertEqual(detect_discontinuity(PtsTable(TimeBase(1,1000),(0,40,80,160,280)),0,280),[])
 def test_constant(self):self.assertEqual(DISCONTINUITY_GAP_MULTIPLE,3)
