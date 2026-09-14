import unittest
from gate3.temporal import classify_vfr
from gate3.pts import PtsTable
from gate3.rational import TimeBase,Rational
class T(unittest.TestCase):
 def test_cfr(self):
  v,p,b,d=classify_vfr(PtsTable(TimeBase(1,25),(0,13,25,38,50,63,75,88)),None);self.assertEqual(v,'false');self.assertEqual(p,Rational(88,7));self.assertEqual(b,'measured_span')
 def test_true_vfr(self):self.assertEqual(classify_vfr(PtsTable(TimeBase(1,1000),(0,40,80,160,280)),None)[0],'true')
 def test_declared_rate_conversion(self):self.assertEqual(classify_vfr(PtsTable(TimeBase(1,25),(0,1,2,3)),Rational(25,1))[2],'declared_rate_confirmed')
