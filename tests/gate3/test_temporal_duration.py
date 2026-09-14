import unittest
from gate3.temporal import Interval,duration_ticks
class T(unittest.TestCase):
 def test_duration(self):self.assertEqual(duration_ticks(Interval('i','source_pts',0,50,'half_open',False,'source-pts')),50)
