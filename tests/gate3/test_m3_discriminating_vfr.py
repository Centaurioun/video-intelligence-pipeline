import unittest
from gate3.fixturegen import generate_fixture,scratch_dir
from gate3.discriminating import (
    build_discriminating_report,verify_discriminating_report,classify_container,REQUIRED_CHECKS
)

class T(unittest.TestCase):
    def _honest(self,d):
        c=generate_fixture('cfr_4s_shape',d,out_name='c.mp4')
        v=generate_fixture('vfr_nonuniform',d,out_name='v.mp4')
        r=build_discriminating_report(control_path=c['path'],fixture_path=v['path'],verifier_attempt_id='a')
        return c,v,r

    def test_honest_chain_is_accepted_and_fixture_is_mandatorily_discriminating(self):
        with scratch_dir('d') as d:
            c,v,r=self._honest(d)
            ok,errors=verify_discriminating_report(
                r,expected_run_attempt='a',control_path=c['path'],fixture_path=v['path'])
            self.assertTrue(ok,errors)
            self.assertTrue(r['discriminating_vfr_verified'])
            self.assertIn('fixture_is_discriminating',REQUIRED_CHECKS)
            checks={x['check']:x['result'] for x in r['checks']}
            self.assertEqual(checks['fixture_is_discriminating'],'PASS')

    def test_only_reported_vfr_strings_tampered_is_rejected(self):
        with scratch_dir('vfr-string-tamper') as d:
            c,v,r=self._honest(d)
            tam=dict(r,
                     control_measurement=dict(r['control_measurement'],vfr='true'),
                     fixture_measurement=dict(r['fixture_measurement'],vfr='false'))
            ok,errors=verify_discriminating_report(
                tam,expected_run_attempt='a',control_path=c['path'],fixture_path=v['path'])
            self.assertFalse(ok)
            self.assertIn('REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT',errors)
            self.assertIn('REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT',errors)

    def test_expected_classification_asserted_over_wrong_bytes_is_rejected_even_with_real_digests(self):
        # Exact B2 attack class: the caller supplies REAL byte digests for two CFR containers,
        # but asserts the EXPECTED fixture classification (vfr=true) over CFR fixture bytes.
        # Verification must remeasure bytes and reject the asserted classification.
        with scratch_dir('attack') as d:
            wrong_control=generate_fixture('cfr_30000_1001',d,out_name='wrong-control.mp4')
            wrong_fixture=generate_fixture('cfr_4s_shape',d,out_name='wrong-fixture.mp4')
            mc=classify_container(wrong_control['path'])
            mf=classify_container(wrong_fixture['path'])
            forged={
                'report_id':'forged','producing_entry_point_id':'gate3.discriminating.build_discriminating_report',
                'verifier_attempt_id':'a','configuration_digest':'gate3-default',
                'control_source_sha256':mc['source_bytes_sha256'],
                'fixture_source_sha256':mf['source_bytes_sha256'],
                'control_measurement':dict(mc,vfr='false'),
                'fixture_measurement':dict(mf,vfr='true'),
                'checks':[{'check':name,'result':'PASS'} for name in REQUIRED_CHECKS],
                'mandatory_checks_passed':True,'discriminating_vfr_verified':True,
                'NOT_OBSERVED':['real-media execution']
            }
            ok,errors=verify_discriminating_report(
                forged,expected_run_attempt='a',
                control_path=wrong_control['path'],fixture_path=wrong_fixture['path'])
            self.assertFalse(ok)
            self.assertIn('REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT',errors)
            self.assertIn('MEASURED_FIXTURE_IS_NOT_VFR',errors)

    def test_invented_digests_are_rejected_against_real_bytes(self):
        with scratch_dir('digest-forgery') as d:
            c,v,r=self._honest(d)
            forged=dict(r,
                control_source_sha256='f'*64,
                fixture_source_sha256='e'*64,
                control_measurement=dict(r['control_measurement'],source_bytes_sha256='f'*64),
                fixture_measurement=dict(r['fixture_measurement'],source_bytes_sha256='e'*64))
            ok,errors=verify_discriminating_report(
                forged,expected_run_attempt='a',control_path=c['path'],fixture_path=v['path'])
            self.assertFalse(ok)
            self.assertIn('CONTROL_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES',errors)
            self.assertIn('FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES',errors)

    def test_paths_are_required_fail_closed(self):
        with scratch_dir('d2') as d:
            _c,_v,r=self._honest(d)
            ok,errors=verify_discriminating_report(r)
            self.assertFalse(ok)
            self.assertIn('DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED',errors)

if __name__=='__main__':
    unittest.main()
