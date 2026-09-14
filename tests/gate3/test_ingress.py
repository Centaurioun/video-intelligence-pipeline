import unittest
from gate3.ingress import validate_candidate

BASE={
    'assertion_id':'a','source_revision_id':'r','interval_id':'i','stream_index':0,
    'time_domain':'semantic_seconds','origin_description':'x','start':1,'end':2,
    'endpoint_semantics':'half_open','evidence_assertion_refs':[],
    'producer_attempt_id':'p','evidence_class':'VISUALLY_OBSERVED','producer_kind':'model',
    'invocation_ref':'v','precision':'semantic-window','uncertainty':'unknown',
    'assertion_status':'ACTIVE','refinement_eligibility':'NOT_ELIGIBLE'
}

class T(unittest.TestCase):
    def test_honest_baseline_remains_admitted(self):
        self.assertEqual(validate_candidate(BASE)['disposition'],'ADMITTED')

    def test_m8_closed_vocabularies_are_enforced(self):
        for k,v in [('assertion_status','bogus'),('refinement_eligibility','bogus'),('provider_status','bogus')]:
            with self.subTest(field=k):
                self.assertEqual(validate_candidate(dict(BASE,**{k:v}))['disposition'],'REJECTED')

    def test_config_digest_wrong_type_rejects_without_typeerror(self):
        self.assertEqual(validate_candidate(dict(BASE,config_digest=123))['disposition'],'REJECTED')

    def test_interval_endpoints_must_be_integers(self):
        for mutation in ({'start':'1'},{'end':'2'}):
            with self.subTest(mutation=mutation):
                out=validate_candidate(dict(BASE,**mutation))
                self.assertEqual(out['disposition'],'REJECTED')
                self.assertIn('INTERVAL_ENDPOINTS_NOT_INTEGERS',out['reason_codes'])

    def test_evidence_assertion_refs_must_be_string_list(self):
        out=validate_candidate(dict(BASE,evidence_assertion_refs=[1,2]))
        self.assertEqual(out['disposition'],'REJECTED')
        self.assertIn('EVIDENCE_ASSERTION_REFS_NOT_STRING_LIST',out['reason_codes'])

    def test_provider_status_present_but_none_is_rejected(self):
        out=validate_candidate(dict(BASE,provider_status=None))
        self.assertEqual(out['disposition'],'REJECTED')
        self.assertIn('PROVIDER_STATUS_OUTSIDE_CANONICAL_SET',out['reason_codes'])

    def test_incomplete_or_invalid_method_provenance_is_rejected(self):
        mutations=(
            {},
            {'method_kind':'bogus','tool':'t','derivation':'d','config_digest':'c'},
            {'method_kind':'deterministic','tool':'t','derivation':'d'},
            {'method_kind':'deterministic','tool':None,'derivation':'d','config_digest':'c'},
        )
        for method in mutations:
            with self.subTest(method=method):
                out=validate_candidate(dict(BASE,method=method))
                self.assertEqual(out['disposition'],'REJECTED')
                self.assertIn('INVOCATION_PROVENANCE_INVALID',out['reason_codes'])

if __name__=='__main__':
    unittest.main()
