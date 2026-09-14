import unittest,inspect
from gate3.attestation import build_fixture_attestation
class T(unittest.TestCase):
 def test_fixture_nonreal(self):self.assertFalse(build_fixture_attestation('f','SYNTHETIC_HUMAN','r','d',[])['real_authority_eligible'])
 def test_no_agreement_arg(self):self.assertNotIn('agreement',inspect.signature(build_fixture_attestation).parameters)
