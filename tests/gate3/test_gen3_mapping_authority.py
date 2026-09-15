"""FR-12 requires a resolvable mapping ARTIFACT plus recomputed T10 status."""
import copy
import unittest

from gate3.mapping import (
    HOP_SOURCE_PTS_TO_FRAME,
    MappingArtifact,
    mapping_evidence_digest,
    mapping_identity_address,
    mapping_is_attributable,
)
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
        # A 64-hex value that is NEITHER accepted form is a forgery, not an identity.
        self.assertNotEqual("0" * 64, mapping_evidence_digest(art))
        self.assertNotEqual("0" * 64, mapping_identity_address(art["mapping_id"]))
        self.assertIsNone(_mapping_proof(art, A, B))
        self.assertEqual(
            determine_relations([A, B], [art])["determination"], "NO_DETERMINATION"
        )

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


def _provenance_complete_record(mapping_id="map-rp18", *, hop=HOP_SOURCE_PTS_TO_FRAME,
                                method="identity", params=None, validated_sample=(0, 1, 2),
                                residual=0, declared=None):
    """A full-provenance mapping RECORD whose declared digest defaults to the identity address.

    ``declared`` overrides the digest; callers may mutate the returned record afterwards (e.g. to
    persist a contradicting ``exactness`` token) — that is exactly the tamper surface under test.
    """
    artifact = MappingArtifact(
        mapping_id,
        "mapping_artifact",
        mapping_identity_address(mapping_id) if declared is None else declared,
        ("parent-digest",),
        "RETAIN",
        "AVAILABLE",
        hop,
        method,
        {} if params is None else params,
        tuple(validated_sample),
        residual,
        "att",
    )
    record = artifact.to_record()
    record["from_domain"] = "source_pts"
    record["to_domain"] = "source_frame"
    return record


class TestR_P18DigestAdmissionIsReDerivableIdentityOnly(unittest.TestCase):
    """R-P18: exactly two accepted digest forms; the opaque-label substring branch is gone.

    Authority: root ruling R-P18 narrowing Spec §11.1 + §15.2.  A declared digest is admitted only
    when RE-DERIVED as (1) the recomputed evidence identity ``mapping_evidence_digest(record)`` or
    (2) the identity address ``sha256(mapping_id)``.  Nothing else — no string-shape label, no
    forged 64-hex value.
    """

    def test_non_hex_label_merely_containing_the_mapping_id_is_refused(self):
        """The rejected third branch: ``mapping_id in declared`` is a shape heuristic, not identity."""
        for label in ("digest-map-rp18", "prefix-map-rp18-suffix", "map-rp18"):
            record = _provenance_complete_record("map-rp18", declared=label)
            self.assertEqual("map-rp18", record["mapping_id"])
            self.assertIn("map-rp18", record["digest"])  # the old substring test would have passed
            self.assertIsNone(_mapping_proof(record, A, B), label)
            out = determine_relations([A, B], [record])
            self.assertEqual([], out["relations"], label)
            self.assertEqual("NO_DETERMINATION", out["determination"], label)

    def test_64_hex_digest_that_is_neither_accepted_form_is_refused(self):
        """The forged-digest case: well-shaped 64-hex, but neither the evidence identity nor the address."""
        record = _provenance_complete_record("map-rp18", declared="0" * 64)
        self.assertNotEqual("0" * 64, mapping_evidence_digest(record))
        self.assertNotEqual("0" * 64, mapping_identity_address(record["mapping_id"]))
        self.assertIsNone(_mapping_proof(record, A, B))
        out = determine_relations([A, B], [record])
        self.assertEqual([], out["relations"])
        self.assertEqual("NO_DETERMINATION", out["determination"])

    def test_declared_recomputed_evidence_identity_is_admitted(self):
        """Form (1): declared == mapping_evidence_digest(record) (Spec §15.2/§15.3)."""
        record = _provenance_complete_record("map-rp18-evidence")
        evidence = mapping_evidence_digest(record)
        self.assertNotEqual(evidence, record["digest"])  # distinct from the identity address
        record["digest"] = evidence
        proof = _mapping_proof(record, A, B)
        self.assertIsNotNone(proof)
        self.assertEqual(evidence, proof["evidence_digest"])
        out = determine_relations([A, B], [record])
        self.assertEqual("RELATIONS_RECORDED", out["determination"])
        self.assertEqual(["DUPLICATE"], [r["relation"] for r in out["relations"]])

    def test_declared_identity_address_is_admitted(self):
        """Form (2): declared == sha256(mapping_id) (Spec §11.1 "Artifact identity")."""
        mapping_id = "map-rp18-address"
        record = _provenance_complete_record(mapping_id)
        self.assertEqual(mapping_identity_address(mapping_id), record["digest"])
        proof = _mapping_proof(record, A, B)
        self.assertIsNotNone(proof)
        # The consumer never echoes the declared address as the evidence identity; it emits the
        # RECOMPUTED evidence digest (Spec §11.3).
        self.assertEqual(mapping_evidence_digest(record), proof["evidence_digest"])
        out = determine_relations([A, B], [record])
        self.assertEqual("RELATIONS_RECORDED", out["determination"])
        self.assertEqual(["DUPLICATE"], [r["relation"] for r in out["relations"]])

    def test_persisted_exactness_contradicting_recomputation_is_refused(self):
        """Tamper evidence (T9 check retained): a persisted status token never overrides recomputation."""
        for contradicting in ("unverified", "quantized"):
            record = _provenance_complete_record("map-rp18-tamper")
            self.assertEqual("exact", record["exactness"])  # recomputed from its own evidence
            record["exactness"] = contradicting
            self.assertFalse(mapping_is_attributable(record), contradicting)
            self.assertIsNone(_mapping_proof(record, A, B), contradicting)
            self.assertEqual(
                "NO_DETERMINATION",
                determine_relations([A, B], [record])["determination"],
                contradicting,
            )

    def test_valid_identity_with_recomputed_unverified_status_is_still_refused(self):
        """Spec §11.2: artifact provenance is ADDITIONAL; it never replaces T10 verification.

        This record has FULL provenance and a valid form-(2) identity, and its persisted token
        agrees with recomputation — so it is attributable — yet T10 recomputes ``unverified``
        (no bounded residual), so it cannot authorize comparability.
        """
        record = _provenance_complete_record("map-rp18-unverified", residual=None)
        self.assertEqual(mapping_identity_address("map-rp18-unverified"), record["digest"])
        self.assertEqual("unverified", record["exactness"])
        self.assertTrue(mapping_is_attributable(record))
        self.assertIsNone(_mapping_proof(record, A, B))
        out = determine_relations([A, B], [record])
        self.assertEqual([], out["relations"])
        self.assertEqual("NO_DETERMINATION", out["determination"])


if __name__ == "__main__":
    unittest.main()
