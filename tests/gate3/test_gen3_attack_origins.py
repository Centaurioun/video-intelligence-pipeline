"""Permanent negative regressions N1, N3, N4, N9, N10, N11, N12, N49, N50 (Spec §28)."""
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES, ORIGIN_MEASUREMENT_ARTIFACT,
    R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED, R_ORIGIN_KIND_NOT_ADMITTED,
    R_ORIGIN_NOT_PRESENT, R_ORIGIN_RESOLUTION_FAILED, Refusal,
    resolve_origin, traverse_origins,
)
from gate3.evidence import may_consume_for_pass, matched_support_authority
from gate3.relations import determine_relations
from tests.gate3.test_gen3_matched_authority import (
    DIGEST, MAPDIG, attestation, fabricated_matched, genuine_matched,
)


class TestN1FabricatedMatchedSupport(unittest.TestCase):
    def test_refused_with_specific_reason(self):
        out = matched_support_authority(fabricated_matched(), origin_resolver={},
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)
        self.assertIsInstance(out.refusal, Refusal)
        self.assertIn(out.refusal.reason, (R_ORIGIN_NOT_PRESENT, R_ORIGIN_KIND_NOT_ADMITTED))

    def test_qc_status_is_blocked(self):
        """R-P20: blocked because the record is not attributable MATCHED support -- NOT because the
        attestation named bytes that cannot be re-hashed (the previous fixture's reason)."""
        from gate3.evidence import is_verifier_produced, may_consume_for_pass
        from tests.gate3.test_gen3_qc_laundering import DIGEST as REAL_DIGEST, FIXTURE
        rec = FIXTURE.fabricated(FIXTURE.refs[0])
        rep = FIXTURE.report([FIXTURE.refs[0]], {FIXTURE.refs[0]: rec})
        self.assertEqual(rep.status, "BLOCKED")
        # Distinguishing assertions: the attestation IS genuine over real, re-hashable bytes...
        self.assertTrue(is_verifier_produced(FIXTURE.attestation))
        self.assertEqual(FIXTURE.attestation["named_input_digest"], REAL_DIGEST)
        self.assertTrue(FIXTURE.path_a.is_file())
        # ...and a genuine MATCHED item over the same fixture DOES reach PASS, so the refusal above
        # is attributable to this record's missing match evidence.
        good = FIXTURE.matched(FIXTURE.refs[0])
        self.assertEqual(FIXTURE.report([FIXTURE.refs[0]], {FIXTURE.refs[0]: good}).status, "PASS")
        self.assertFalse(may_consume_for_pass(rec, FIXTURE.attestation,
                                              source_content_digest=REAL_DIGEST))


class TestN3N4UnresolvableMatchEvidence(unittest.TestCase):
    def test_match_artifact_unresolvable(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST, ("named_bytes", "/tmp/b.mp4"): DIGEST}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertEqual(out.refusal.reason, R_ORIGIN_RESOLUTION_FAILED)

    def test_subject_origin_unresolvable(self):
        resolver = {("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertEqual(out.refusal.reason, R_ORIGIN_RESOLUTION_FAILED)


class TestN9N10TraversalBounds(unittest.TestCase):
    def test_depth_overflow(self):
        kinds = {"a": ORIGIN_MEASUREMENT_ARTIFACT, "b": ORIGIN_MEASUREMENT_ARTIFACT,
                 "c": ORIGIN_MEASUREMENT_ARTIFACT}
        parents = {"a": "b", "b": "c", "c": None}
        out = traverse_origins("a", kind_of=kinds.get, resolver=lambda k, r: DIGEST,
                               parent_of=parents.get)
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_ORIGIN_DEPTH_EXCEEDED)

    def test_cycle(self):
        kinds = {"x": ORIGIN_MEASUREMENT_ARTIFACT, "y": ORIGIN_MEASUREMENT_ARTIFACT}
        parents = {"x": "y", "y": "x"}
        out = traverse_origins("x", kind_of=kinds.get, resolver=lambda k, r: DIGEST,
                               parent_of=parents.get)
        self.assertIsInstance(out, Refusal)
        self.assertIn(out.reason, (R_ORIGIN_CYCLE, R_ORIGIN_DEPTH_EXCEEDED))


class TestN11N12OriginShapeAndMismatch(unittest.TestCase):
    def test_absent_origin(self):
        out = resolve_origin({}, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={})
        self.assertEqual(out.reason, R_ORIGIN_NOT_PRESENT)

    def test_wrong_kind_for_consumer(self):
        rec = {"origin": {"kind": ORIGIN_MATCH_RELATION, "ref": "m"}}
        out = resolve_origin(rec, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                             resolver={(ORIGIN_MATCH_RELATION, "m"): DIGEST})
        self.assertEqual(out.reason, R_ORIGIN_KIND_NOT_ADMITTED)

    def test_bare_mapping_dict_is_refused(self):
        a = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
        b = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}
        bare = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity",
                "params": {}, "validated_sample": [0, 1, 2], "residual": 0,
                "reconstruction": False}
        self.assertEqual(determine_relations([a, b], [bare])["determination"], "NO_DETERMINATION")


class TestN49N50NoStructuralFallbackAndTotality(unittest.TestCase):
    def test_authority_module_does_not_reference_structural_predicates(self):
        import ast
        import inspect
        src = inspect.getsource(authority)
        tree = ast.parse(src)
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        for forbidden in ("is_structurally_eligible", "may_support_binding", "exactness"):
            self.assertNotIn(forbidden, names | attrs,
                             f"authority.py must not reach {forbidden}")

    def test_obligations_return_reasons_never_raise(self):
        bad_inputs = [None, 0, [], "", {"origin": None}, {"origin": {"kind": 1, "ref": 2}}]
        for bad in bad_inputs:
            out = resolve_origin(bad, consumer="binding", admitted_kinds=(ORIGIN_NAMED_BYTES,),
                                 resolver={})
            self.assertIsInstance(out, Refusal, repr(bad))


if __name__ == "__main__":
    unittest.main()
