import unittest
from gate3.placement import TimelinePlacement,check_no_overlap
from gate3.timeline import TimelineDomain
from gate3.rational import TimeBase
D=TimelineDomain('tl',TimeBase(1,1000))
class T(unittest.TestCase):
 def mk(self,s,e,i):return TimelinePlacement(str(i),'P',1,'r','d','V1',i,s,e,'m',D)
 def test_record(self):self.assertEqual(self.mk(0,10,1).to_record()['timeline_domain']['domain_id'],'tl')
 def test_overlap(self):
  with self.assertRaises(ValueError):check_no_overlap([self.mk(0,10,1),self.mk(5,15,2)])
