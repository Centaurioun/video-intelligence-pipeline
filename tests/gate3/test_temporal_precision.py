import unittest
from gate3.temporal import PRECISION_TO_DOMAIN,validate_precision
class T(unittest.TestCase):
 def test_map(self):self.assertEqual(PRECISION_TO_DOMAIN['source-pts'],'source_pts')
 def test_bad(self):
  with self.assertRaises(ValueError):validate_precision('source_pts')
