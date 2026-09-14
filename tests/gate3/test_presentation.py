import unittest
from gate3.presentation import build_presentation_manifest
class T(unittest.TestCase):
 def test_scores_no_authority(self):self.assertEqual(build_presentation_manifest(shown=['a'],visible_scores={'a':.9},ordering_policy='editor',tie_break_policy='id')['scores_authority'],'NONE')
