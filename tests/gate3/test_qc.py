import unittest
from gate3.qc import QCReport
class T(unittest.TestCase):
 def test_no_attestation_blocks_pass(self):self.assertEqual(QCReport('q','a','technical',[{'check':'T1','result':'PASS','evidence_class':'MEASURED'}],['r']).status,'BLOCKED')
 def test_editorial_blocked(self):self.assertEqual(QCReport('q','a','editorial').status,'BLOCKED')
