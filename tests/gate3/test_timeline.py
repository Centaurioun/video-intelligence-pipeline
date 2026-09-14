import unittest
from gate3.timeline import TimelineDomain,TimelineInterval
from gate3.rational import TimeBase
class T(unittest.TestCase):
 def test_domain(self):
  d=TimelineDomain('tl',TimeBase(1,1000));self.assertEqual(TimelineInterval('p',0,100,d).duration_ticks,100)
