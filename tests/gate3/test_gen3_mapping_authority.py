"""FR-12 requires a resolvable mapping ARTIFACT plus recomputed T10 status."""
import copy
import unittest

from gate3.mapping import MappingArtifact
from gate3.relations import determine_relations, _mapping_proof
from tests.gate3.protocol_fixtures import honest_mapping_artifact

A = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
B = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}

BARE = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity", "params": {},
        "validated_sample": [0, 1, 2], "residual": 0, "reconstruction": False}


class TestBareMappingIsRefused(unittest.TestCase):
    def test_bare_scalar_dict_does_not_license_duplicate(self):
        out = determine_relations([A, B], [BARE])
        self.assertEqual(out["relations"], [])
        self.assertEqual(out["determination"], "NO_DETERMINATION")

    def test_bare_scalar_dict_has_no_mapping_proof(self):
        self.assertIsNone(_mapping_proof(BARE, A, B))

    def test_adding_provenance_scalars_to_a_bare_dict_is_not_enough(self):
        """The GEN2-BLK-3 probe: these keys were previously never read."""
        for field, value in (("artifact_type", "mapping_artifact"), ("digest", "d" * 64),
                             ("parents", ["p"]), ("retention", "run"),
                             ("availability", "available"), ("producer_attempt_id", "att"),
                             ("mapping_artifact_ref", "x")):
            probe = dict(BARE)
            probe[field] = value
            self.assertIsNone(_mapping_proof(probe, A, B), field)


class TestArtifactMappingIsAdmitted(unittest.TestCase):
    def test_honest_artifact_licenses_cross_space_duplicate(self):
        art = honest_mapping_artifact()
        out = determine_relations([A, B], [art])
        self.assertEqual(out["determination"], "RELATIONS_RECORDED")
        self.assertEqual(out["relations"][0]["relation"], "DUPLICATE")

    def test_artifact_emits_an_unambiguous_reference(self):
        art = honest_mapping_artifact()
        proof = _mapping_proof(art, A, B)
        self.assertIsNotNone(proof)
        self.assertIn("mapping_artifact_ref", proof)
        self.assertIn("evidence_digest", proof)


class TestProvenanceIsAdditionalNotReplacement(unittest.TestCase):
    def test_artifact_with_forged_digest_is_refused(self):
        art = honest_mapping_artifact()
        art["digest"] = "0" * 64
        self.assertIsNone(_mapping_proof(art, A, B))

    def test_unverified_status_cannot_authorize_relations(self):
        art = honest_mapping_artifact()
        art["residual"] = 999  # recomputed status becomes unverified
        self.assertIsNone(_mapping_proof(art, A, B))
        self.assertEqual(determine_relations([A, B], [art])["determination"], "NO_DETERMINATION")

    def test_wrong_domain_pair_is_refused(self):
        art = honest_mapping_artifact(hop="frame_to_proxy", from_domain="source_frame",
                                      to_domain="proxy_time")
        self.assertIsNone(_mapping_proof(art, A, B))

    def test_same_space_records_need_no_mapping(self):
        same = dict(A, assertion_id="c")
        out = determine_relations([A, same], [])
        self.assertEqual(out["determination"], "RELATIONS_RECORDED")


if __name__ == "__main__":
    unittest.main()
