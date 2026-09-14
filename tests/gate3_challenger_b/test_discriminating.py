from __future__ import annotations
import tempfile
import unittest
from pathlib import Path

from .helpers import make_mp4
from gate3_challenger_b.discriminating import REQUIRED_CHECKS, build_discriminating_report, verify_discriminating_report


class TestDiscriminatingVfr(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.control = d / 'control.mp4'
        self.fixture = d / 'fixture.mp4'
        make_mp4(self.control, timescale=25, sample_deltas=[13, 12, 13, 12, 13, 12, 13, 12])
        make_mp4(self.fixture, timescale=1000, sample_deltas=[40, 40, 80, 120, 40, 40])

    def tearDown(self):
        self.tmp.cleanup()

    def test_honest_chain_passes_and_fixture_discriminator_is_mandatory(self):
        report = build_discriminating_report(self.control, self.fixture)
        self.assertIn('fixture_is_discriminating', REQUIRED_CHECKS)
        self.assertEqual(report['checks']['fixture_is_discriminating']['result'], 'PASS')
        ok, errors, remeasured = verify_discriminating_report(report, self.control, self.fixture)
        self.assertTrue(ok, errors)
        self.assertEqual(remeasured['control']['vfr'], 'false')
        self.assertEqual(remeasured['fixture']['vfr'], 'true')

    def test_exact_attack_tamper_only_vfr_strings_with_real_digests_fails(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['control']['vfr'] = 'true'
        report['fixture']['vfr'] = 'false'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT', errors)
        self.assertIn('REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT', errors)

    def test_expected_values_over_wrong_bytes_fail(self):
        report = build_discriminating_report(self.control, self.fixture)
        ok, errors, _ = verify_discriminating_report(report, self.control, self.control)
        self.assertFalse(ok)
        self.assertIn('MEASURED_FIXTURE_IS_NOT_VFR', errors)
        self.assertIn('FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)

    def test_invented_digests_fail(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['control']['source_bytes_sha256'] = '0' * 64
        report['fixture']['source_bytes_sha256'] = 'f' * 64
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('CONTROL_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)
        self.assertIn('FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)

    def test_absent_paths_fail_closed(self):
        report = build_discriminating_report(self.control, self.fixture)
        ok, errors, _ = verify_discriminating_report(report, None, self.fixture)
        self.assertFalse(ok)
        self.assertEqual(errors, ['DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED'])

    def test_every_required_report_check_must_itself_be_pass(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['checks']['control_is_cfr']['result'] = 'FAIL'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_REQUIRED_CHECK_NOT_PASS: control_is_cfr', errors)

    def test_tampered_mandatory_discriminator_check_fails_even_when_bytes_are_good(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['checks']['fixture_is_discriminating']['result'] = 'FAIL'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_FIXTURE_DISCRIMINATOR_NOT_PASS', errors)


if __name__ == '__main__':
    unittest.main()
