import unittest
from gate3.ordinal import FrameOrdinalBasis
from gate3.pts import PtsTable
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_retention(self):self.assertEqual(FrameOrdinalBasis(PtsTable(TimeBase(1,10),(0,0,5)),dedupe_policy='RETENTION').ordinal_to_tick(1),0)
