"""Gen-2 lane R2 (RED) — byte-source identity of technical-QC support evidence.

Authority (base SHA ``6a38c5522ccac6c385bbcd567aa08633c4d94f26``):

* ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4 FR-14: required result
  "every deterministic support item consumed for technical PASS is independently admissibly
  verified"; acceptance "one verified plus one unverified support cannot PASS; fully verified
  support can; synthetic editorial authority remains blocked."
* same contract §4 FR-06: acceptance "same-path producer/verifier, missing/contradictory
  identities, wrong subject/digest/stream, missing runtime identity, or contract mismatch fail
  closed."
* ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/
  root/ROOT_ADJUDICATION.md:178-193`` (BLOCKER-4, CONFIRMED): ``evidence.py:55-56``
  (``may_consume_for_pass``) never consults the record's own byte authority and never compares
  the record's ``source_content_digest`` with the attestation digest; ``qc.py:79-83`` iterates
  support refs through that predicate alone; and ``refinement_id`` (``refinement.py:317,334``)
  is not content-addressed, so records bound to different byte sources collide.

Observed at this base (re-measured, not taken on faith):

* the honest attestation for ``cfr_4s_shape`` (digest ``56ab06…``) plus a **fully
  binding-eligible** support record refined from ``revision_reencode`` (digest ``92f3cf…``)
  shares one ``refinement_id`` and yields ``QCReport.status == "PASS"`` — the record's own
  ``source_content_digest`` is never compared;
* a support record with ``binding_eligible=false``, ``is_structurally_eligible=false``,
  ``may_consume_for_binding=false`` still yields ``may_consume_for_pass(...) is True`` and a
  technical ``PASS``.

Every fixture is a real synthetic in-repo container plus a real verifier attestation built by
``gate3.verify.run_verification``.  No archive media, no network, no provider, no model.  This
module changes no production file: it is a permanent regression that must fail on the unfixed
base for the authority reason in each docstring, and the positive controls must stay green so
that a blanket refusal cannot satisfy it.

Re-shaped under owner ruling R-9 / design spec §10 (closing ``GEN2-BLK-1``): the positive matched
control ``test_honest_matched_support_still_passes`` originally relabelled a byte-bound ``MEASURED``
record as ``MATCHED`` with no match artifact, which is exactly the exploit the ruling retires.  Its
positive arm now carries resolvable per-subject origins plus an attributable ``match_relation``
artifact (as ``test_gen3_matched_authority.genuine_matched`` does), and the original relabel-only
construction is retained inside the same control as an explicit NEGATIVE regression.
"""
from __future__ import annotations

import copy
import unittest

from gate3.authority import (
    ORIGIN_MATCH_RELATION,
    ORIGIN_NAMED_BYTES,
    RECORD_KIND_MATCHED,
    evidence_digest,
)
from gate3.container import parse_iso_bmff_timing
from gate3.evidence import may_consume_for_binding, may_consume_for_pass
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine
from gate3.verify import mandatory_checks_passed, run_verification

TOOL = {"name": "gen2-r2-evidence-qc", "version": "0.1"}
CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
C2_CHECK = "C2_named_byte_binding"

#: The two recipes enumerate the SAME presentation PTS at the SAME timescale but carry different
#: bytes (``variant_tag`` differs), so they are two distinct byte sources with one coverage key.
RECIPE_A = "cfr_4s_shape"
RECIPE_B = "revision_reencode"
SHARED_ATTEMPT = "gen2-r2-shared-attempt"
SHARED_REVISION = "gen2-r2-shared-revision"
INTERVAL = (0, 50)
#: Digest of the attributable match/relation artifact that establishes the MATCHED relation
#: (spec §10.2/§11).  It plays the role of ``MAPDIG`` in ``test_gen3_matched_authority.py``.
MATCH_ARTIFACT_DIGEST = "b" * 64


def _fixture(directory, recipe, out_name):
    """Real synthetic container plus its parsed PTS table (fixturegen; no archive/media)."""
    o = generate_fixture(recipe, directory, out_name=out_name)
    m = parse_iso_bmff_timing(o["path"])
    return o, PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])


def _refine(table, o, *, attempt=SHARED_ATTEMPT, interval=INTERVAL, **overrides):
    kwargs = dict(
        attempt_id=attempt,
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id=SHARED_REVISION,
        source_content_digest=o["sha256"],
        stream_index=0,
        container_path=o["path"],
    )
    kwargs.update(overrides)
    return refine(table, interval, **kwargs)


def _attestation(directory, o, subjects):
    """Genuine verifier attestation over the named bytes (the production verify.py entry point)."""
    return run_verification(evidence_dir=str(directory), subjects=list(subjects), container_path=o["path"])[
        "attestation"
    ]


def _report(att, ref, record, *, digest, refs=None, records=None):
    """Build the production QC entry point (qc.py) around one consumed support item."""
    kwargs = dict(
        report_id="gen2-r2-qc",
        artifact_id="gen2-r2-artifact",
        qc_scope="technical",
        checks=CHECK_PASS,
        supporting_evidence_refs=list(refs if refs is not None else [ref]),
        verifier_attestation=att,
        support_records=dict(records if records is not None else {ref: record}),
    )
    if digest is not None:
        kwargs["source_content_digest"] = digest
    return QCReport(**kwargs)


def _without_c2_entry(record):
    stripped = copy.deepcopy(record)
    stripped["validation_results"] = [
        entry for entry in stripped["validation_results"] if entry.get("check") != C2_CHECK
    ]
    return stripped


def _strip_byte_authority(record):
    """Remove the FR-01 byte-source reference (and the producer attestation) from a support record."""
    stripped = copy.deepcopy(record)
    stripped["binding_eligible"] = False
    stripped["produced_by_gate3_refinement_attempt"] = False
    for entry in stripped["validation_results"]:
        if entry.get("check") == C2_CHECK:
            entry.pop("byte_authority", None)
    return stripped


class _Pair:
    """Two byte sources that collide on one coverage key, plus the honest attestation over A."""

    def __init__(self, directory):
        self.o_a, table_a = _fixture(directory, RECIPE_A, "a.mp4")
        self.o_b, table_b = _fixture(directory, RECIPE_B, "b.mp4")
        self.r_a = _refine(table_a, self.o_a)
        self.r_b = _refine(table_b, self.o_b)
        self.att = _attestation(directory, self.o_a, [self.r_a])

    @property
    def digest_a(self):
        return self.o_a["sha256"]

    @property
    def digest_b(self):
        return self.o_b["sha256"]

    @property
    def ref(self):
        return self.r_a["refinement_id"]


class TestGen2R2ByteSourceIdentity(unittest.TestCase):
    """A technical PASS must bind the consumed support to the attestation's own byte source."""

    # ------------------------------------------------------- R2-A(a): cross-source collision
    def test_cross_source_support_with_colliding_refinement_id_cannot_pass(self):
        """BLOCKER-4(a): a record bound to a DIFFERENT byte source cannot ride a coverage key.

        Originally the two sources COLLIDED on one ``refinement_id`` because the pre-fix preimage
        (``refinement.py:317,334``) omitted the source digest.  Gen-2 closed that collision at the
        producer (lane G-A content-addressed the preimage), so this test now asserts the closure
        itself and then exercises the equivalence requirement on the strongest remaining form: the
        foreign record is structurally IDENTICAL to the attested subject and is honestly bound to
        its OWN bytes, differing only in byte source.

        The authority being tested is unchanged (contract §4 FR-06/FR-14): a support item consumed
        for a technical PASS must be bound to the SAME bytes the attestation was resolved against.
        """
        with scratch_dir("gen2-r2-colls") as d:
            p = _Pair(d)
            self.assertNotEqual(p.digest_a, p.digest_b, "setup: the two sources must differ in bytes")
            # Gen-2 BLOCKER-4 closure: identity is now content-addressed, so two byte sources can no
            # longer share one coverage key.
            self.assertNotEqual(
                p.r_a["refinement_id"],
                p.r_b["refinement_id"],
                "the coverage key must be content-addressed: records over different byte sources "
                "must not collide on one refinement_id (BLOCKER-4)",
            )
            # Equivalence axis: the foreign record is the same subject shape refined over its own
            # bytes, and is honestly binding-eligible against those bytes.
            self.assertEqual(p.r_a["start_ticks"], p.r_b["start_ticks"], "setup: identical start")
            self.assertEqual(p.r_a["end_ticks"], p.r_b["end_ticks"], "setup: identical end")
            self.assertTrue(
                is_binding_eligible(p.r_b),
                "setup: the foreign record is itself honestly bound to its OWN bytes",
            )
            self.assertFalse(
                may_consume_for_pass(p.r_b, p.att, source_content_digest=p.digest_a),
                "a support record bound to a different byte source than the attestation must not be "
                "admissibly consumable for a technical PASS (FR-06 wrong-digest fail-closed)",
            )
            report = _report(p.att, p.ref, p.r_b, digest=p.digest_a)
            self.assertEqual(report.status, "BLOCKED")
            self.assertNotEqual(report.to_record()["edit_qc_status"], "PASS")

    def test_cross_source_support_cannot_pass_when_explicit_digest_keyword_is_omitted(self):
        """BLOCKER-4(a): the same collision with ``source_content_digest`` left to the attestation.

        With the explicit keyword omitted, ``QCReport._consumed_digest`` falls back to
        ``named_input_digest`` and the foreign record still reaches PASS on the base.  A
        content-addressed consumer must refuse it on either path.
        """
        with scratch_dir("gen2-r2-colls-nokw") as d:
            p = _Pair(d)
            report = _report(p.att, p.ref, p.r_b, digest=None)
            self.assertEqual(report.status, "BLOCKED")
            self.assertFalse(
                may_consume_for_pass(p.r_b, p.att, source_content_digest=p.att["named_input_digest"]),
                "omitting the explicit digest must not relax byte-source identity",
            )

    def test_cross_source_matched_support_cannot_pass(self):
        """BLOCKER-4(a) with ``evidence_class == "MATCHED"``: the class is admitted, the bytes are not.

        FR-14 admits MATCHED deterministic replayable support; admitting the class must not blind
        the consumer to the record's ``source_content_digest``.
        """
        with scratch_dir("gen2-r2-colls-matched") as d:
            p = _Pair(d)
            matched_b = dict(p.r_b, evidence_class="MATCHED")
            # Gen-2 BLOCKER-4 closure: the MATCHED foreign record is content-addressed to its OWN
            # bytes, so it cannot share the attested subject's coverage key either.
            self.assertNotEqual(
                matched_b["refinement_id"],
                p.ref,
                "content-addressed identity: a MATCHED record over different bytes must not share "
                "the attested subject's refinement_id",
            )
            self.assertFalse(
                may_consume_for_pass(matched_b, p.att, source_content_digest=p.digest_a),
                "a MATCHED support bound to a different byte source must not be consumable",
            )
            self.assertEqual(_report(p.att, p.ref, matched_b, digest=p.digest_a).status, "BLOCKED")

    # ----------------------------------------------- R2-A(b): byte authority never consulted
    def test_support_stripped_of_byte_authority_cannot_pass(self):
        """BLOCKER-4(b): byte authority stripped, yet consumable for PASS.

        Pre-fix (OBSERVED): ``binding_eligible=false``,
        ``is_structurally_eligible=false`` and ``may_consume_for_binding=false`` are all true of
        the stripped record, but ``may_consume_for_pass`` is ``True`` and the report is ``PASS``
        because the predicate never calls the authoritative binding predicate.  FR-14 requires
        every consumed deterministic support item to be independently admissibly verified.
        """
        with scratch_dir("gen2-r2-stripped") as d:
            p = _Pair(d)
            stripped = _strip_byte_authority(p.r_a)
            self.assertEqual(stripped["refinement_id"], p.ref, "setup: the coverage key is unchanged")
            self.assertFalse(is_binding_eligible(stripped), "setup: no byte authority remains")
            self.assertFalse(is_structurally_eligible(stripped), "setup: the record is not even C2-shaped")
            self.assertFalse(may_consume_for_binding(stripped), "setup: no binding authority remains")
            self.assertFalse(
                may_consume_for_pass(stripped, p.att, source_content_digest=p.digest_a),
                "a support record with no byte authority must not be consumable for a technical PASS",
            )
            report = _report(p.att, p.ref, stripped, digest=p.digest_a)
            self.assertEqual(report.status, "BLOCKED")
            self.assertNotEqual(report.to_record()["edit_qc_status"], "PASS")

    # ------------------------------------------------------------ adversarial variants (R2)
    def test_support_whose_byte_authority_names_absent_bytes_cannot_pass(self):
        """Adversarial: the record's digest MATCHES the report, but its named bytes do not exist.

        The digest-equality half of a fix is not sufficient: the record must remain bound to a
        re-measurable byte source (FR-01).  Pre-fix (OBSERVED): ``is_binding_eligible`` is
        ``False`` while ``may_consume_for_pass`` is ``True`` and the report is ``PASS``.
        """
        with scratch_dir("gen2-r2-absent-bytes") as d:
            p = _Pair(d)
            unbound = copy.deepcopy(p.r_a)
            for entry in unbound["validation_results"]:
                if entry.get("check") == C2_CHECK:
                    entry["byte_authority"] = {
                        "container_path": "/nonexistent/gen2-r2-absent.mp4",
                        "measurement_artifact_path": None,
                        "selected_stream_index": 0,
                    }
            self.assertFalse(is_binding_eligible(unbound), "setup: the named bytes are unreachable")
            self.assertEqual(unbound["source_content_digest"], p.digest_a, "setup: the declared digest matches")
            self.assertFalse(
                may_consume_for_pass(unbound, p.att, source_content_digest=p.digest_a),
                "a declared digest without re-measurable byte authority is not verified support",
            )
            self.assertEqual(_report(p.att, p.ref, unbound, digest=p.digest_a).status, "BLOCKED")

    def test_support_with_absent_or_empty_source_content_digest_cannot_pass(self):
        """Adversarial: absent / ``None`` / empty ``source_content_digest`` on the support record.

        A record that declares no byte identity cannot be matched to the attestation's bytes, so it
        must fail closed rather than inherit the shared ``refinement_id``.
        """
        with scratch_dir("gen2-r2-nodigest") as d:
            p = _Pair(d)
            variants = {
                "key-absent": {k: v for k, v in p.r_a.items() if k != "source_content_digest"},
                "key-none": dict(p.r_a, source_content_digest=None),
                "key-empty": dict(p.r_a, source_content_digest=""),
            }
            for name, record in variants.items():
                with self.subTest(variant=name):
                    self.assertFalse(
                        may_consume_for_pass(record, p.att, source_content_digest=p.digest_a),
                        f"a support record with a {name} source_content_digest must not be consumable",
                    )
                    self.assertEqual(_report(p.att, p.ref, record, digest=p.digest_a).status, "BLOCKED")

    def test_support_without_c2_binding_entry_cannot_pass(self):
        """Adversarial: the support record carries no C2 named-byte binding entry at all."""
        with scratch_dir("gen2-r2-noc2") as d:
            p = _Pair(d)
            no_entry = _without_c2_entry(p.r_a)
            self.assertEqual(no_entry["refinement_id"], p.ref)
            self.assertFalse(is_binding_eligible(no_entry))
            self.assertFalse(
                may_consume_for_pass(no_entry, p.att, source_content_digest=p.digest_a),
                "a support record with no C2 byte-bound entry is structural only and cannot PASS",
            )
            self.assertEqual(_report(p.att, p.ref, no_entry, digest=p.digest_a).status, "BLOCKED")

    # --------------------------------------------------- already-closed layers (locks only)
    def test_observation_naming_a_different_source_digest_is_blocked(self):
        """Control: ``qc.py`` already refuses an observation whose measured digest is not the report digest."""
        with scratch_dir("gen2-r2-obs-digest") as d:
            p = _Pair(d)
            both_b = copy.deepcopy(p.att)
            both_b["observations"][0]["measured_source_digest"] = p.digest_b
            both_b["observations"][0]["declared_source_digest"] = p.digest_b
            self.assertEqual(_report(both_b, p.ref, p.r_a, digest=p.digest_a).status, "BLOCKED")
            declared_a = copy.deepcopy(p.att)
            declared_a["observations"][0]["measured_source_digest"] = p.digest_b
            self.assertEqual(_report(declared_a, p.ref, p.r_a, digest=p.digest_a).status, "BLOCKED")

    def test_attestation_digest_that_contradicts_its_named_bytes_is_blocked(self):
        """Control (FR-06): ``named_input_digest`` is re-hashed against the named bytes, not trusted."""
        with scratch_dir("gen2-r2-forged-named") as d:
            p = _Pair(d)
            forged = copy.deepcopy(p.att)
            forged["named_input_digest"] = p.digest_b
            self.assertEqual(_report(forged, p.ref, p.r_b, digest=p.digest_b).status, "BLOCKED")

    def test_support_declaring_a_different_stream_under_a_shared_key_is_blocked(self):
        """Control: the coverage key is stream-sensitive, so a re-declared stream is already refused."""
        with scratch_dir("gen2-r2-stream") as d:
            p = _Pair(d)
            wrong_stream = dict(p.r_a, stream_index=1)
            self.assertEqual(_report(p.att, p.ref, wrong_stream, digest=p.digest_a).status, "BLOCKED")

    # --------------------------------------------------------------- positive controls
    def test_honest_fully_verified_support_still_passes(self):
        """FR-14 acceptance: fully verified support CAN PASS — with and without the explicit digest."""
        with scratch_dir("gen2-r2-green") as d:
            p = _Pair(d)
            self.assertEqual(p.att["agreement"], "AGREE")
            self.assertIs(p.att["independent_of_producer"], True)
            self.assertTrue(is_binding_eligible(p.r_a))
            self.assertTrue(may_consume_for_pass(p.r_a, p.att, source_content_digest=p.digest_a))
            for label, digest in (("explicit-digest", p.digest_a), ("attested-digest-default", None)):
                with self.subTest(digest=label):
                    report = _report(p.att, p.ref, p.r_a, digest=digest)
                    self.assertEqual(report.status, "PASS")
                    self.assertEqual(report.to_record()["edit_qc_status"], "PASS")

    def test_honest_multi_subject_support_still_passes(self):
        """FR-14 positive: two honest subjects of one byte source both remain consumable."""
        with scratch_dir("gen2-r2-green-multi") as d:
            o, table = _fixture(d, RECIPE_A, "m.mp4")
            first = _refine(table, o, interval=(0, 50), attempt="gen2-r2-m1")
            second = _refine(table, o, interval=(25, 50), attempt="gen2-r2-m2")
            att = _attestation(d, o, [first, second])
            refs = [first["refinement_id"], second["refinement_id"]]
            self.assertEqual(set(att["subject_assertion_refs"]), set(refs))
            records = {first["refinement_id"]: first, second["refinement_id"]: second}
            report = _report(
                att, refs[0], records[refs[0]], digest=o["sha256"], refs=refs, records=records
            )
            self.assertEqual(report.status, "PASS")

    def test_honest_matched_support_still_passes(self):
        """FR-14 positive: a MATCHED deterministic replayable support of the SAME bytes still PASSes.

        Re-shaped under owner ruling R-9 / design spec §10 (closing ``GEN2-BLK-1`` /
        ``src/gate3/evidence.py:matched_support_authority``): a ``MATCHED`` support item is
        admissible only when the match itself is attributable — resolvable per-subject origins
        (§9) AND a ``match_relation``/mapping artifact (§11).  The original arm here was a pure
        relabel-only construction: a copy of the byte-bound ``MEASURED`` record with only
        ``evidence_class="MATCHED"`` changed, no ``subject_origins``, no ``origin``, no
        ``match_relation_ref``, no mapping artifact.  That is exactly the exploit the ruling
        retires ("a byte-bound MEASURED record does not become authoritative MATCHED evidence by
        relabelling"), so the positive arm is now a genuine match of the two real fixture byte
        sources and the relabel-only construction is kept as a NEGATIVE control below.
        """
        with scratch_dir("gen2-r2-green-matched") as d:
            p = _Pair(d)
            resolver = {
                (ORIGIN_NAMED_BYTES, p.o_a["path"]): p.digest_a,
                (ORIGIN_NAMED_BYTES, p.o_b["path"]): p.digest_b,
                (ORIGIN_MATCH_RELATION, "gen2-r2-match-a"): MATCH_ARTIFACT_DIGEST,
            }
            genuine_matched = dict(
                p.r_a,
                evidence_class="MATCHED",
                subject_origins=[
                    {"kind": ORIGIN_NAMED_BYTES, "ref": p.o_a["path"]},
                    {"kind": ORIGIN_NAMED_BYTES, "ref": p.o_b["path"]},
                ],
                origin={"kind": ORIGIN_MATCH_RELATION, "ref": "gen2-r2-match-a"},
                match_relation_ref="gen2-r2-match-a",
                mapping_artifact_ref="gen2-r2-mapping-artifact",
                mapping_evidence_digest=MATCH_ARTIFACT_DIGEST,
                subjects=[p.r_a["refinement_id"], p.r_b["refinement_id"]],
                relation="DUPLICATE",
                _origin_resolver=resolver,
                _admitted_mapping_digests={MATCH_ARTIFACT_DIGEST},
            )
            # Task 11 / spec §15.5-§15.6: the MATCHED item's evidence identity is RECOMPUTED by
            # the consuming seam from its OWN MATCHED projection (``matched_support_authority``),
            # so the ``evidence_digest`` inherited from ``p.r_a``'s refinement projection is not
            # this record's identity.  Declare the CORRECT identity explicitly -- computed through
            # the production helper after every field is set -- so the declared-equals-recomputed
            # check is exercised rather than bypassed by deleting the inherited key.
            genuine_matched["evidence_digest"] = evidence_digest(RECORD_KIND_MATCHED, genuine_matched)
            self.assertTrue(
                may_consume_for_pass(genuine_matched, p.att, source_content_digest=p.digest_a),
                "a genuinely attributable MATCHED support item over the SAME bytes must remain "
                "admissible for a technical PASS (FR-14 positive, R-9 re-shape)",
            )
            self.assertEqual(_report(p.att, p.ref, genuine_matched, digest=p.digest_a).status, "PASS")

            # NEGATIVE control — R-9 / spec §10, the ``GEN2-BLK-1`` exploit: relabelling the
            # byte-bound MEASURED record as MATCHED, with no resolvable subject origins and no
            # attributable match/relation artifact, must be REFUSED.  This is the exact
            # construction the original control asserted as admissible.
            relabel_only = dict(p.r_a, evidence_class="MATCHED")
            self.assertFalse(
                may_consume_for_pass(relabel_only, p.att, source_content_digest=p.digest_a),
                "R-9 / spec §10 (GEN2-BLK-1): a byte-bound MEASURED record does not become "
                "authoritative MATCHED evidence by relabelling its evidence_class",
            )
            self.assertEqual(_report(p.att, p.ref, relabel_only, digest=p.digest_a).status, "BLOCKED")

    def test_honest_chain_verifier_and_self_check_still_pass(self):
        """Anchor: the honest chain's verifier attestation and mandatory self-check are untouched."""
        with scratch_dir("gen2-r2-green-chain") as d:
            o, table = _fixture(d, RECIPE_A, "c.mp4")
            record = _refine(table, o)
            report = run_verification(evidence_dir=str(d), subjects=[record], container_path=o["path"])
            self.assertEqual(report["attestation"]["agreement"], "AGREE")
            self.assertTrue(mandatory_checks_passed(report)[0])
            self.assertEqual(report["verification_verdict"], "PASS")
            self.assertTrue(may_consume_for_binding(record))
            self.assertTrue(is_structurally_eligible(record))


if __name__ == "__main__":
    unittest.main()
