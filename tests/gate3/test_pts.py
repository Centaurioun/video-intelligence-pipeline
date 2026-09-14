import unittest
from gate3.pts import PtsTable
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_lookup(self):
  t=PtsTable(TimeBase(1,25),(0,13,25));self.assertEqual(t.covering_tick(20),13);self.assertEqual(t.ordinal_of(25),2)
 def test_backward_reject(self):
  with self.assertRaises(ValueError):PtsTable(TimeBase(1,25),(0,5,2))
