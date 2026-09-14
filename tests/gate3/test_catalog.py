import unittest,json,pathlib
from gate3.fixturegen import RECIPES
class T(unittest.TestCase):
 def test_catalog(self):
  d=json.loads(pathlib.Path('tests/gate3/fixtures/catalog.json').read_text());self.assertTrue(d['fixtures']);self.assertTrue(all(f['recipe'] in RECIPES for f in d['fixtures']))
