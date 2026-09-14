"""FR-06 RED — complete verifier attestation / provenance / self-check.

RUN ID:  run-20260914-gate3-selected-implementation-v1
LANE ID: R06-fr06-verifier-attestation (RED; tests only)
BASE SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331

Authority (VERBATIM, docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md §4 FR-06):
  Required result: "complete frozen verifier representation, attestation-bound independence,
  runtime/tool identity, named inputs, agreement/residual/tolerance, and canonical-contract blob
  self-check."
  Acceptance: "same-path producer/verifier, missing/contradictory identities, wrong
  subject/digest/stream, missing runtime identity, or contract mismatch fail closed."

Frozen attestation authority: docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md
Appendix A.10 (the normative `schemas/gate3/verifier_attestation.json` body). A.10 declares
`observations`, `residual`, `tool_and_runtime_identity` and `expected_total_tests` as properties, so
these tests assert the authority-derived observables rather than the pre-restoration schema file.

RED discipline: every non-positive-control test below MUST fail on the base SHA for the FR-06
authority reason recorded in its docstring, and must be satisfiable by an implementation that is
free to choose its own private helper names. No production or schema file is edited by this lane.
"""
import copy
import pathlib
import unittest
from unittest import mock

from gate3.container import parse_iso_bmff_timing
from gate3.evidence import is_verifier_produced, may_consume_for_pass
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import (MANDATORY_VERIFIER_CHECKS, VERIFIER_ID,
                          build_verifier_attestation_from_re_derivation,
                          mandatory_checks_passed, run_verification)

TOOL = {'name': 'g3', 'version': '0.1'}
#: Pinned git-blob identity of the canonical shared contract (reconciliation / R-03.3.4).
CANONICAL_CONTRACT_BLOB = 'c0b665d70b311dd98b7ff9f4f564b2d5750ed17b'
CONTRACT_BLOB_PATH = pathlib.Path('docs/architecture/CANONICAL_CONTRACTS.md')
CONTRACT_CHECK_NAME = 'canonical_contract_blob_unchanged'


class FR06VerifierAttestation(unittest.TestCase):
    """FR-06 fail-closed matrix plus the honest positive control."""

    def chain(self, d):
        """Deterministic honest chain, identical in shape to tests/gate3/test_verify.py."""
        o = generate_fixture('cfr_4s_shape', d, out_name='a.mp4')
        m = parse_iso_bmff_timing(o['path'])
        t = PtsTable(TimeBase(1, m['media_timescale']), m['pts_ticks'])
        r = refine(t, (0, 50), attempt_id='a', tool_identity=TOOL, time_domain='source_pts',
                   precision='source-pts', source_revision_id='rev',
                   source_content_digest=o['sha256'], stream_index=0, container_path=o['path'])
        self.assertEqual(r.get('evidence_class'), 'MEASURED')
        self.assertNotIn('blocked', r)
        return o, m, r

    def checks_by_name(self, rep):
        return {c.get('check'): c.get('result') for c in rep.get('checks', [])
                if isinstance(c, dict)}

    # ------------------------------------------------------------------ row 1

    def test_fr06_same_path_producer_verifier_fails_closed(self):
        """FR-06 acceptance: same-path producer/verifier must fail closed.

        Setup: honest subject augmented with an explicit producer entry-point identity equal to the
        verifier's own identity (`producer_entry_point_id=VERIFIER_ID`, and the same value in
        `method.tool.name`, since the subject record's only existing tool-identity channel is
        `method.tool`). Assertion: the attestation must NOT claim independence, must not AGREE, the
        subject must not be consumable for PASS, and the report self-check must fail.

        Pre-fix (OBSERVED, L05 probe A2): `independent_of_producer=True`, `agreement=AGREE`,
        `may_consume_for_pass=True` because independence is the module constant
        `VERIFIER_ID not in PRODUCING_IDS` (src/gate3/verify.py:30) and the subject carries no
        producer identity.
        """
        with scratch_dir('fr06-same-path') as d:
            o, m, r = self.chain(d)
            same_path = dict(r, producer_entry_point_id=VERIFIER_ID,
                             method=dict(r['method'], tool={'name': VERIFIER_ID, 'version': '0.1'}))
            rep = run_verification(evidence_dir=d, subjects=[same_path], container_path=o['path'])
            att = rep['attestation']
            self.assertIs(att['independent_of_producer'], False,
                          'a subject produced by the verifier entry point cannot be independent of it')
            self.assertEqual(att['agreement'], 'DISAGREE',
                             'same-path producer/verifier cannot yield AGREE')
            self.assertFalse(may_consume_for_pass(same_path, att, source_content_digest=o['sha256']),
                             'same-path subject must not be consumable for PASS')
            self.assertFalse(mandatory_checks_passed(rep)[0],
                             'a same-path producer/verifier report must fail the self-check')

    # ------------------------------------------------------------------ row 2

    def test_fr06_missing_verifier_identity_fails_closed(self):
        """FR-06 acceptance: missing identities must fail closed in the self-check.

        Setup: honest report, then each load-bearing identity field is removed from the nested
        attestation in turn. Assertion: `mandatory_checks_passed` must return False.

        Pre-fix (OBSERVED, L05 probe A4): `mandatory_checks_passed` (src/gate3/verify.py:31-37)
        inspects only `report['checks']`, never the attestation, so every variant returns `(True, [])`.
        """
        with scratch_dir('fr06-missing-identity') as d:
            o, m, r = self.chain(d)
            rep = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            self.assertTrue(mandatory_checks_passed(rep)[0], 'honest report must pass first')
            for field in ('verifier_entry_point_id', 'verifier_attempt_id',
                          'producing_entry_point_ids'):
                broken = copy.deepcopy(rep)
                del broken['attestation'][field]
                ok, fail = mandatory_checks_passed(broken)
                self.assertFalse(ok, f'missing attestation.{field} must fail the self-check')
                self.assertTrue(fail, f'missing attestation.{field} must name a failure')

    def test_fr06_bare_forged_report_without_attestation_fails_closed(self):
        """FR-06 acceptance: missing identities must fail closed; a bare PASS-check report is not
        evidence.

        Setup: a forged report whose declared `checks` all say PASS (built from the module's own
        mandatory-check tuple) with no attestation at all, plus a variant whose attestation is None.
        Assertion: `mandatory_checks_passed` must return False.

        Pre-fix (OBSERVED, L05 probe A4): `mandatory_checks_passed(bare forged report) = (True, [])`.
        """
        forged = {'checks': [{'check': n, 'result': 'PASS'} for n in MANDATORY_VERIFIER_CHECKS],
                  'agreement': 'AGREE', 'independent_of_producer': True}
        ok, fail = mandatory_checks_passed(forged)
        self.assertFalse(ok, 'a report with no attestation cannot pass the mandatory self-check')
        self.assertTrue(fail)
        forged['attestation'] = None
        self.assertFalse(mandatory_checks_passed(forged)[0])

    # ------------------------------------------------------------------ row 3

    def test_fr06_contradictory_top_level_and_nested_identity_fails_closed(self):
        """FR-06 acceptance: contradictory identities must fail closed.

        Setup: honest report; then (a) the report-level `verifier_entry_point_id` is set to the
        producer entry point while the nested attestation still names the verifier, and (b) the
        nested attestation identity is set to the producer entry point while the report level still
        names the verifier. Assertion: both must fail `mandatory_checks_passed`.

        Pre-fix (OBSERVED, L05 probe A3): `mandatory_checks_passed(contradictory top-level) = True []`.
        """
        with scratch_dir('fr06-contradiction') as d:
            o, m, r = self.chain(d)
            rep = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            self.assertIn('verifier_entry_point_id', rep,
                          'the report must keep a top-level identity channel that cross-binds to the '
                          'attestation (INTERFACE_ASSUMED; see lane memo §9)')
            self.assertEqual(rep['verifier_entry_point_id'],
                             rep['attestation']['verifier_entry_point_id'])
            top_level = copy.deepcopy(rep)
            top_level['verifier_entry_point_id'] = 'gate3.refinement.refine'
            self.assertFalse(mandatory_checks_passed(top_level)[0],
                             'top-level identity contradicting the attestation must fail closed')
            nested = copy.deepcopy(rep)
            nested['attestation']['verifier_entry_point_id'] = 'gate3.refinement.refine'
            self.assertFalse(mandatory_checks_passed(nested)[0],
                             'nested identity contradicting the report must fail closed')

    # ------------------------------------------------------------------ row 4

    def test_fr06_wrong_stream_fails_closed_at_evidence_boundary(self):
        """FR-06 acceptance: wrong stream must fail closed.

        Setup: honest attestation built by the verifier; then a subject identical except
        `stream_index=7` (the attestation measured stream 0). A second variant additionally carries
        the observation evidence that the claimed stream did not match the measured stream.
        Assertion: `may_consume_for_pass` must be False for both.

        Pre-fix (OBSERVED, L05 probe A5): `attestation_covers(wrong stream) = True`,
        `may_consume_for_pass(wrong stream) = True` (src/gate3/evidence.py:16-20 never reads
        `stream_index` or `observations[*].measured_stream_index`).
        """
        with scratch_dir('fr06-wrong-stream') as d:
            o, m, r = self.chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o['path'], config_digest='gate3-default')
            wrong = dict(r, stream_index=7)
            self.assertFalse(may_consume_for_pass(wrong, att, source_content_digest=o['sha256']),
                             'a stream-7 subject must not be consumable against a stream-0 attestation')
            mutated = copy.deepcopy(att)
            mutated['observations'][0] = dict(mutated['observations'][0],
                                              claimed_stream_index=7, measured_stream_index=0,
                                              stream_identity_matches=False)
            self.assertFalse(may_consume_for_pass(wrong, mutated, source_content_digest=o['sha256']),
                             'an attestation recording a stream mismatch must not be consumable')

    # ------------------------------------------------------------------ row 5

    def test_fr06_forged_named_input_digest_fails_closed(self):
        """FR-06 acceptance: wrong digest must fail closed — against the named bytes, not the label.

        Setup: honest attestation whose `named_inputs` is replaced with a non-existent path while
        `named_input_digest` keeps the honest container digest. Assertion: `is_verifier_produced`
        and `may_consume_for_pass` must both be False without re-hashing nothing.

        Pre-fix (OBSERVED, L05 probe A6): `is_verifier_produced(nonexistent named_inputs) = True`,
        `may_consume_for_pass(nonexistent named_inputs) = True` — the digest field is trusted and the
        named bytes are never re-hashed on consumption.
        """
        with scratch_dir('fr06-forged-digest') as d:
            o, m, r = self.chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o['path'], config_digest='gate3-default')
            att['named_inputs'] = ['/nonexistent/fr06-does-not-exist.mp4']
            att['named_input_digest'] = o['sha256']
            self.assertFalse(is_verifier_produced(att),
                             'a named-input digest that does not match its named bytes is not provenance')
            self.assertFalse(may_consume_for_pass(r, att, source_content_digest=o['sha256']),
                             'a forged named-input digest must not be consumable for PASS')

    # ------------------------------------------------------------------ row 6

    def test_fr06_runtime_and_tool_identity_required(self):
        """FR-06 required result/acceptance: runtime/tool identity must be present and attested.

        Setup: the verifier-built attestation; then the same attestation with
        `tool_and_runtime_identity` (the frozen A.10 property name) removed. Assertion: the honest
        attestation carries a non-empty identity object, and removing it makes the record invalid
        provenance and fails the report self-check.

        Pre-fix (OBSERVED, L05 probe A1): `runtime_identity present? False | tool_identity present?
        False`; A.10's `tool_and_runtime_identity` is not emitted at all.
        """
        with scratch_dir('fr06-runtime-identity') as d:
            o, m, r = self.chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o['path'], config_digest='gate3-default')
            ident = att.get('tool_and_runtime_identity')
            self.assertIsInstance(ident, dict,
                                  'A.10 requires a tool_and_runtime_identity object')
            self.assertTrue(ident, 'tool_and_runtime_identity must not be empty')
            self.assertTrue(is_verifier_produced(att))
            stripped = copy.deepcopy(att)
            stripped.pop('tool_and_runtime_identity')
            self.assertFalse(is_verifier_produced(stripped),
                             'missing runtime/tool identity must not be valid provenance')
            rep = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            tampered = copy.deepcopy(rep)
            tampered['attestation'].pop('tool_and_runtime_identity', None)
            self.assertFalse(mandatory_checks_passed(tampered)[0],
                             'missing runtime/tool identity must fail the report self-check')

    # ------------------------------------------------------------------ row 7

    def test_fr06_canonical_contract_blob_self_check(self):
        """FR-06 required result/acceptance: canonical-contract blob self-check; mismatch fails closed.

        Setup: honest verification run; then the same run with `pathlib.Path.read_bytes` redirected
        for the canonical contract blob only (all other reads pass through — INTERFACE_ASSUMED: the
        self-check reads the blob through `pathlib.Path.read_bytes`, as the frozen plan's
        `_check_contract_blob` does). Assertion: `canonical_contract_blob_unchanged` is a mandatory
        check, reports PASS on the pinned blob, and reports FAIL (with mandatory checks failing) when
        the blob bytes differ. Pinned identity: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

        Pre-fix (OBSERVED, L05 probe B1/B5): `MANDATORY_VERIFIER_CHECKS` has only the 3 original
        names, no `canonical_contract_blob_unchanged` check is emitted, and the honest blob already
        matches the pinned digest but nothing compares it.
        """
        self.assertIn(CONTRACT_CHECK_NAME, MANDATORY_VERIFIER_CHECKS,
                      'the contract-blob self-check must be mandatory, not advisory')
        with scratch_dir('fr06-contract-blob') as d:
            o, m, r = self.chain(d)
            rep = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            results = self.checks_by_name(rep)
            self.assertIn(CONTRACT_CHECK_NAME, results)
            self.assertEqual(results[CONTRACT_CHECK_NAME], 'PASS')
            self.assertTrue(mandatory_checks_passed(rep)[0])
            honest_read_bytes = pathlib.Path.read_bytes

            def tampered_read_bytes(self):
                if self.name == CONTRACT_BLOB_PATH.name:
                    return b'fr06-tampered-canonical-contracts'
                return honest_read_bytes(self)

            with mock.patch.object(pathlib.Path, 'read_bytes', tampered_read_bytes):
                bad = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            bad_results = self.checks_by_name(bad)
            self.assertEqual(bad_results.get(CONTRACT_CHECK_NAME), 'FAIL',
                             f'blob mismatch must FAIL; pinned={CANONICAL_CONTRACT_BLOB}')
            self.assertFalse(mandatory_checks_passed(bad)[0],
                             'a contract-blob mismatch must fail the self-check')

    # ------------------------------------------------------------------ row 8

    def test_fr06_verifier_attempt_ids_unique_per_attempt(self):
        """FR-06 required result: unique verifier attempt identity.

        Setup: two verification attempts over the same container bytes with different attempt inputs
        (`config_digest` a vs b). Assertion: the two `verifier_attempt_id` values must differ.

        Pre-fix (OBSERVED, L05 probe A7): both attempts emit the identical
        `vatt_a23f26e5d154ff50` because the id is `sha256(container_digest + VERIFIER_ID)` with no
        attempt nonce (src/gate3/verify.py:30).
        """
        with scratch_dir('fr06-attempt-identity') as d:
            o, m, r = self.chain(d)
            first = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'],
                                     config_digest='fr06-config-a')
            second = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'],
                                      config_digest='fr06-config-b')
            a = first['attestation']['verifier_attempt_id']
            b = second['attestation']['verifier_attempt_id']
            self.assertTrue(a)
            self.assertTrue(b)
            self.assertNotEqual(a, b,
                                'two distinct verifier attempts must not share an attempt identity')

    # ------------------------------------------------------------------ row 9

    def test_fr06_attestation_records_agreement_residual_and_tolerance(self):
        """FR-06 required result: agreement / residual / tolerance in the frozen representation.

        Setup: verifier-built attestation for the honest chain (AGREE). Assertion: `agreement` is
        present and AGREE; `residual` (A.10 property) is present and is an int or None, and is zero
        when present on an AGREE; and a tolerance/disposition record exists in the attestation (top
        level or inside an observation), since A.10's `additionalProperties:false` leaves the
        free-form `observations` items as the only schema-legal home for it.

        Pre-fix (OBSERVED, L05 probe A1): `residual present? False`; no tolerance record anywhere.
        """
        with scratch_dir('fr06-residual-tolerance') as d:
            o, m, r = self.chain(d)
            att = build_verifier_attestation_from_re_derivation(
                subjects=[r], container_path=o['path'], config_digest='gate3-default')
            self.assertEqual(att['agreement'], 'AGREE')
            self.assertIn('residual', att, 'A.10 declares `residual`; the frozen record must carry it')
            self.assertTrue(att['residual'] is None or isinstance(att['residual'], int),
                            'residual must be an integer or None (A.10)')
            if att['residual'] is not None:
                self.assertEqual(att['residual'], 0, 'AGREE cannot carry a non-zero residual')
            keys = set(att)
            for obs in att.get('observations') or []:
                if isinstance(obs, dict):
                    keys |= set(obs)
            self.assertTrue(any('tolerance' in str(k).lower() for k in keys),
                            'the frozen representation must record the agreement tolerance used')

    # ------------------------------------------------------------- positive control

    def test_fr06_positive_control_honest_rederivation_stays_green(self):
        """Positive control (must stay green): an honest independent re-derivation from named bytes.

        Setup: the plain honest chain (no producer-identity declarations), verified from the
        container bytes. Assertion: AGREE, `independent_of_producer` True, mandatory checks PASS,
        valid provenance, and the subject is consumable for PASS. This is the behavior the repaired
        verifier must preserve, and it is the anchor that a plain refinement attempt is not confused
        with the verifier's own path.
        """
        with scratch_dir('fr06-honest-control') as d:
            o, m, r = self.chain(d)
            rep = run_verification(evidence_dir=d, subjects=[r], container_path=o['path'])
            att = rep['attestation']
            self.assertEqual(att['agreement'], 'AGREE')
            self.assertIs(att['independent_of_producer'], True)
            self.assertTrue(mandatory_checks_passed(rep)[0])
            self.assertTrue(is_verifier_produced(att))
            self.assertTrue(may_consume_for_pass(r, att, source_content_digest=o['sha256']))


if __name__ == '__main__':
    unittest.main()
