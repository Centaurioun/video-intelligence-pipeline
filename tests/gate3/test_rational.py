import unittest
from gate3.rational import Rational,TimeBase
class T(unittest.TestCase):
 def test_reduce(self):self.assertEqual(Rational(2,4),Rational(1,2))
 def test_ticks(self):self.assertEqual(TimeBase(1,25).ticks_to_seconds(25),Rational(1,1))
