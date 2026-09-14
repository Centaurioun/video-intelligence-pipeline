import unittest,pathlib
from gate3.gate_guard import scan_gate_sources,find_forbidden_gate_imports
class T(unittest.TestCase):
 def test_no_other_gate_imports(self):
  files,problem=scan_gate_sources();self.assertIsNone(problem);self.assertEqual(find_forbidden_gate_imports(files),[])
 def test_gitignore_prereq(self):
  p=pathlib.Path('.gitignore');self.assertTrue(p.is_file())
