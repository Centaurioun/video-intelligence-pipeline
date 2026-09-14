import unittest,pathlib,json
from gate3.lease import WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY
class T(unittest.TestCase):
 def test_runner_exists(self):self.assertTrue(pathlib.Path('scripts/run-gate3-suite.sh').is_file())
 def test_limits(self):self.assertEqual((WALL_CLOCK_CEILING_SECONDS,DISK_CEILING_MIB,MAX_CONCURRENCY),(300,256,1))
 def test_persisted_evidence_if_present(self):
  p=pathlib.Path('docs/gate3/evidence/lease-evidence.json')
  if not p.exists():self.skipTest('authoritative runner not executed in this workspace')
  e=json.loads(p.read_text());self.assertIsNone(e['resource_failure']);self.assertLessEqual(e['observed_peak_disk_mib'],256);self.assertLessEqual(e['observed_max_heavy_children'],1)
