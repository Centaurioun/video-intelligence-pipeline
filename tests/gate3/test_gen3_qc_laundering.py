"""FR-14 / R-P20: one unadmitted load-bearing support item blocks technical PASS; no laundering.

Authority: Spec §13 (QC / FR-14 consumption), §15.5/§15.6 (evidence identity is recomputed, never
trusted), Task 10's interface note ("each attestation observation carries ``observed_evidence_ref``
-- the evidence identity of the record the verifier re-derived.  Absent observations for a consumed
item produce ``AUTHORITY_EVIDENCE_NOT_OBSERVED`` at the consuming seam (Task 11)"), and the T11
root ruling **R-P20**:

    the shared QC fixture infrastructure must use a real, verifier-produced attestation over real
    named bytes so each control fails for its INTENDED reason.

R-P20 root finding (reproduced verbatim before this module was re-grounded): the previous shared QC
fixture named ``/tmp/a.mp4`` with a fabricated ``named_input_digest``.  ``gate3.evidence``
re-hashes every named input, so ``is_verifier_produced(...)`` was ``False`` for *every* attestation
built that way and ``QCReport.status`` returned ``BLOCKED`` at that guard for *every* input.  The
positive control could never reach ``PASS`` and every negative control passed vacuously.

This module therefore builds ONE real fixture -- real reorder bytes written to a concrete path, a
real verifier-produced AGREE attestation over them, and genuine MATCHED support whose evidence is
individually admitted -- and exports it for ``test_gen3_attack_qc.py`` (N27-N33) and
``test_gen3_attack_origins.py`` (N1) to import.  It is never duplicated.
"""
import copy
import hashlib
import pathlib
import tempfile
import unittest

from gate3.authority import (
    ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES, RECORD_KIND_MATCHED, evidence_digest,
)
from gate3.container import parse_iso_bmff_timing
from gate3.evidence import is_verifier_produced, may_consume_for_pass
from gate3.qc import QCReport
from gate3.verify import observation_identity_errors, run_verification
from tests.gate3.protocol_fixtures import measured_reorder_record, write_reorder

CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
MAPPING_DIGEST = "b" * 64
MATCH_REF = "match_t11_qc"


class QCFixture:
    """The one real FR-14 QC fixture.

    Everything a control consumes is real and re-measurable: the named container bytes exist on
    disk, the attestation was produced by ``gate3.verify.run_verification`` over those bytes, and
    the MATCHED support resolves to real subject origins plus a real match-relation origin.
    """

    def __init__(self, name="t11-qc-laundering"):
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix=f"gate3-{name}-"))
        self.path_a = self.dir / "a.mp4"
        self.path_b = self.dir / "b.mp4"
        # Real reorder bytes (PTS != DTS, has_b_frames > 0): the named bytes decide the stream.
        self.digest = write_reorder(self.path_a)
        self.digest_b = write_reorder(self.path_b, ctts_offsets=(0, 0, 0, 20))
        self.subjects = [
            measured_reorder_record(self.path_a, domain="source_pts", interval=(0, 80),
                                    attempt_id="t11-qc-a", revision="rev-a"),
            measured_reorder_record(self.path_a, domain="source_pts", interval=(40, 80),
                                    attempt_id="t11-qc-b", revision="rev-b"),
        ]
        self.refs = [s["refinement_id"] for s in self.subjects]
        self.attestation = run_verification(
            evidence_dir=str(self.dir), subjects=list(self.subjects),
            container_path=str(self.path_a))["attestation"]
        self.resolver = {
            (ORIGIN_NAMED_BYTES, str(self.path_a)): self.digest,
            (ORIGIN_NAMED_BYTES, str(self.path_b)): self.digest_b,
            (ORIGIN_MATCH_RELATION, MATCH_REF): MAPPING_DIGEST,
        }
        self.admitted_mapping_digests = {MAPPING_DIGEST}

    # ------------------------------------------------------------------ record builders
    def matched(self, refinement_id, *, subjects=None, match_ref=MATCH_REF, **overrides):
        """A GENUINE MATCHED support item: real subject origins + an attributable match artifact."""
        record = {
            "refinement_id": refinement_id,
            "evidence_class": "MATCHED",
            "method_kind": "deterministic",
            "replay_availability": "replayable",
            "source_content_digest": self.digest,
            "stream_index": 0,
            "start": 0,
            "end": 80,
            "time_domain": "source_pts",
            "subject_origins": [
                {"kind": ORIGIN_NAMED_BYTES, "ref": str(self.path_a)},
                {"kind": ORIGIN_NAMED_BYTES, "ref": str(self.path_b)},
            ],
            "origin": {"kind": ORIGIN_MATCH_RELATION, "ref": match_ref},
            "match_relation_ref": match_ref,
            "mapping_artifact_ref": "map-1",
            "mapping_evidence_digest": MAPPING_DIGEST,
            "subjects": list(subjects if subjects is not None else (refinement_id, "ref_sibling")),
            "relation": "DUPLICATE",
            "coordinate_space_key": "source_pts",
        }
        record.update(overrides)
        record["_origin_resolver"] = self.resolver
        record["_admitted_mapping_digests"] = self.admitted_mapping_digests
        return record

    def fabricated(self, refinement_id):
        """The exact GEN2-BLK-1 nine-scalar caller-authored MATCHED record, bound to real bytes."""
        return {"refinement_id": refinement_id, "evidence_class": "MATCHED",
                "method_kind": "deterministic", "replay_availability": "replayable",
                "source_content_digest": self.digest, "stream_index": 0,
                "start": 0, "end": 80, "time_domain": "source_pts"}

    def observation(self, refinement_id):
        for o in self.attestation["observations"]:
            if o.get("refinement_id") == refinement_id:
                return o
        raise AssertionError(f"no observation for {refinement_id!r}")

    # ------------------------------------------------------------------------ report builder
    def report(self, refs, records, *, att=None, digest=None):
        return QCReport(report_id="q", artifact_id="a", qc_scope="technical", checks=CHECK_PASS,
                        supporting_evidence_refs=list(refs),
                        verifier_attestation=self.attestation if att is None else att,
                        support_records=records,
                        source_content_digest=self.digest if digest is None else digest)


_FIXTURE = None


def qc_fixture():
    """The single shared real QC fixture (built once per interpreter)."""
    global _FIXTURE
    if _FIXTURE is None:
        _FIXTURE = QCFixture()
    return _FIXTURE


#: Import surface for the N27-N33 (``test_gen3_attack_qc``) and N1 (``test_gen3_attack_origins``)
#: corpora.  These names replace the previous fabricated ``DIGEST`` / ``RESOLVER`` / ``attestation()``
#: constants so those controls exercise their intended attack instead of the missing-named-input
#: guard.
FIXTURE = qc_fixture()
DIGEST = FIXTURE.digest
MAPDIG = MAPPING_DIGEST
RESOLVER = FIXTURE.resolver


class TestFixtureIsGenuine(unittest.TestCase):
    """R-P20: the fixture itself must be real, or every control below is vacuous."""

    def test_attestation_is_verifier_produced_over_real_named_bytes(self):
        fx = FIXTURE
        self.assertTrue(is_verifier_produced(fx.attestation))
        self.assertEqual(fx.attestation["agreement"], "AGREE")
        self.assertIs(fx.attestation["independent_of_producer"], True)
        self.assertEqual(observation_identity_errors(fx.attestation), [])
        self.assertNotIn(fx.attestation["verifier_entry_point_id"],
                         fx.attestation["producing_entry_point_ids"])

    def test_named_inputs_exist_and_hash_to_the_attested_digest(self):
        fx = FIXTURE
        self.assertEqual(fx.attestation["named_inputs"], [str(fx.path_a)])
        self.assertTrue(fx.path_a.is_file())
        self.assertEqual(hashlib.sha256(fx.path_a.read_bytes()).hexdigest(), fx.digest)
        self.assertEqual(fx.attestation["named_input_digest"], fx.digest)
        self.assertEqual(parse_iso_bmff_timing(str(fx.path_a))["stream_index"], 0)

    def test_every_observation_names_the_evidence_it_verified(self):
        fx = FIXTURE
        self.assertEqual(len(fx.attestation["observations"]), len(fx.refs))
        self.assertEqual({o["refinement_id"] for o in fx.attestation["observations"]},
                         set(fx.refs))
        for obs in fx.attestation["observations"]:
            self.assertIsInstance(obs.get("observed_evidence_ref"), str)
            self.assertEqual(len(obs["observed_evidence_ref"]), 64)


class TestLaunderingIsBlocked(unittest.TestCase):
    """The plan's Task 11 Step 1 controls, re-grounded on the real fixture (R-P20)."""

    def test_fabricated_matched_alone_blocks(self):
        fx = FIXTURE
        bad = fx.fabricated(fx.refs[0])
        rep = fx.report([fx.refs[0]], {fx.refs[0]: bad})
        self.assertEqual(rep.status, "BLOCKED")
        # Intended reason: the nine-scalar record is not admissible MATCHED evidence.  It is NOT
        # the generic is_verifier_produced guard -- the attestation is genuine.
        self.assertTrue(is_verifier_produced(fx.attestation))
        self.assertFalse(may_consume_for_pass(bad, fx.attestation,
                                             source_content_digest=fx.digest))

    def test_one_admissible_plus_one_laundered_blocks(self):
        fx = FIXTURE
        good = fx.matched(fx.refs[0])
        bad = fx.fabricated(fx.refs[0])  # shares the subject key, carries none of the evidence
        rep = fx.report(["ref_good", "ref_shared"], {"ref_good": good, "ref_shared": bad})
        self.assertEqual(rep.status, "BLOCKED")
        self.assertTrue(may_consume_for_pass(good, fx.attestation,
                                            source_content_digest=fx.digest),
                        "the admissible item must stay admissible: the block is the second item")
        self.assertFalse(may_consume_for_pass(bad, fx.attestation,
                                              source_content_digest=fx.digest))

    def test_ref_with_no_record_blocks(self):
        fx = FIXTURE
        good = fx.matched(fx.refs[0])
        rep = fx.report(["ref_good", "missing_ref"], {"ref_good": good})
        self.assertEqual(rep.status, "BLOCKED")
        self.assertTrue(may_consume_for_pass(good, fx.attestation,
                                             source_content_digest=fx.digest),
                        "the block must be the ABSENT record, not a broken fixture")

    def test_empty_support_set_blocks(self):
        rep = FIXTURE.report([], {})
        self.assertEqual(rep.status, "BLOCKED")

    def test_status_is_derived_not_persisted(self):
        fx = FIXTURE
        good = fx.matched(fx.refs[0])
        rep = fx.report([fx.refs[0]], {fx.refs[0]: good})
        self.assertEqual(rep.status, "PASS")
        record = rep.to_record()
        self.assertEqual(record["edit_qc_status"], "PASS")
        self.assertNotIn("support_records", record)
        self.assertNotIn("source_content_digest", record)
        self.assertNotIn("_origin_resolver", record)
        self.assertNotIn("_admitted_mapping_digests", record)


class TestPerEvidenceCoverage(unittest.TestCase):
    """Spec §13.2 item 3: coverage is per-subject AND per-evidence.

    A shared subject key is not shared coverage, and neither is a repeated EVIDENCE identity: one
    verified item may never satisfy the requirement for another item.
    """

    def test_repeated_evidence_identity_blocks_even_with_distinct_subjects(self):
        fx = FIXTURE
        shared_subjects = ("ref_match_left", "ref_match_right")
        first = fx.matched(fx.refs[0], subjects=shared_subjects)
        second = fx.matched(fx.refs[1], subjects=shared_subjects)
        # Different subject keys, ONE evidence identity: this is the per-evidence laundering vector.
        self.assertNotEqual(first["refinement_id"], second["refinement_id"])
        self.assertEqual(evidence_digest(RECORD_KIND_MATCHED, first),
                         evidence_digest(RECORD_KIND_MATCHED, second))
        # Each item is individually admissible, so only per-evidence coverage can refuse it.
        self.assertTrue(may_consume_for_pass(first, fx.attestation, source_content_digest=fx.digest))
        self.assertTrue(may_consume_for_pass(second, fx.attestation, source_content_digest=fx.digest))
        rep = fx.report(["ref_one", "ref_two"], {"ref_one": first, "ref_two": second})
        self.assertEqual(rep.status, "BLOCKED")
        # ...and the refusal is the repetition, not the item: either item alone still PASSes.
        self.assertEqual(fx.report(["ref_one"], {"ref_one": first}).status, "PASS")
        self.assertEqual(fx.report(["ref_two"], {"ref_two": second}).status, "PASS")

    def test_duplicate_reference_consuming_one_item_twice_blocks(self):
        fx = FIXTURE
        good = fx.matched(fx.refs[0])
        self.assertEqual(fx.report([fx.refs[0]], {fx.refs[0]: good}).status, "PASS")
        self.assertEqual(fx.report([fx.refs[0], fx.refs[0]], {fx.refs[0]: good}).status,
                         "BLOCKED")

    def test_declared_evidence_digest_cannot_forge_a_distinct_identity(self):
        """Spec §15.5/§15.6: the consumer RECOMPUTES; a declared digest is a check, not an assertion."""
        fx = FIXTURE
        shared_subjects = ("ref_match_left", "ref_match_right")
        first = fx.matched(fx.refs[0], subjects=shared_subjects)
        second = fx.matched(fx.refs[1], subjects=shared_subjects)
        second["evidence_digest"] = "c" * 64
        self.assertNotEqual(second["evidence_digest"],
                            evidence_digest(RECORD_KIND_MATCHED, second))
        rep = fx.report(["ref_one", "ref_two"], {"ref_one": first, "ref_two": second})
        self.assertEqual(rep.status, "BLOCKED")


class TestConsumedEvidenceMustBeObserved(unittest.TestCase):
    """Task 10's consuming seam: the verifier must record WHAT evidence it re-derived."""

    def test_observation_without_an_evidence_reference_blocks(self):
        fx = FIXTURE
        good = fx.matched(fx.refs[0])
        self.assertEqual(fx.report([fx.refs[0]], {fx.refs[0]: good}).status, "PASS")
        att = copy.deepcopy(fx.attestation)
        for obs in att["observations"]:
            obs.pop("observed_evidence_ref", None)
        # Setup: the ONLY change is the missing evidence reference.  The block is therefore not
        # the generic verifier guard and not an observation identity failure.
        self.assertTrue(is_verifier_produced(att))
        self.assertEqual(observation_identity_errors(att), [])
        self.assertEqual({o.get("observed_evidence_ref") for o in att["observations"]}, {None})
        self.assertEqual(fx.report([fx.refs[0]], {fx.refs[0]: good}, att=att).status, "BLOCKED")

    def test_support_for_an_unobserved_subject_blocks(self):
        """A subject the attestation never observed cannot be consumed, even as genuine MATCHED."""
        fx = FIXTURE
        unobserved = "ref_never_observed_0001"
        good = fx.matched(unobserved)
        self.assertNotIn(unobserved, {o["refinement_id"] for o in fx.attestation["observations"]})
        self.assertFalse(may_consume_for_pass(good, fx.attestation,
                                              source_content_digest=fx.digest))
        self.assertEqual(fx.report([unobserved], {unobserved: good}).status, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
