import unittest,tempfile,pathlib
from gate3.lease import *
class T(unittest.TestCase):
 def test_constants(self):self.assertEqual((WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY),(300,256,1))
 def test_disk(self):
  with tempfile.TemporaryDirectory() as d:
   pathlib.Path(d,'x').write_bytes(b'x'*1024);l=Lease(evidence_dir=d,watched_dir=d)
   with l:l.sample_disk()
   self.assertIsNone(l.evidence()['resource_failure'])
