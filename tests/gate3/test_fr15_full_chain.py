"""FR-15 RED — rendered-output mapping, reverse round trip and the full Task-36 chain.

Authority (all quoted at base SHA 1ef3d1c81d42cb9a1600b5b77bac6c758be12331):

* ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4 FR-15 (BLOCKER)
  ("synthetic/non-production render emits attributable mapping and reverse resolution; full chain
  executes source refinement -> decision -> plan -> placement -> render -> mapping -> reverse
  mapping -> verifier -> technical QC -> receipt." / "honest synthetic chain satisfies T10 and
  remains synthetic; wrong mapping/source/stream, incomplete verification/QC, or production leakage
  fail closed."), §2 T4/T10/T11 + "measurement-first/render-second" + "no production eligibility
  from synthetic or merely REAL-scoped structural records", §6 ("FR-01/02/04/06/07/11/13/14 precede
  FR-15"), §11 RT-03.
* ``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md``
  R-02.g.1 (rendered artifact attributed by digest of its OWN output bytes; production
  ``eligible=False`` must be a CHECKED admission condition, not a self-declared literal),
  R-02.g.2 (no thirteenth schema; attribution rides ``mapping_artifact`` hop
  ``timeline_to_rendered`` + render return record + receipt digest fields),
  R-02.g.3 (verifier subject model does not widen; the rendered artifact must be traceable back to
  the attested refinement/placement through the mapping artifact's ``parents``),
  R-02.b (FR-14 per-item technical-QC admissibility).
* ``docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`` Task 35 and Task 36.

This is a RED (tests-only) module. It never edits production code and never weakens an existing
test. Bases observable on the base SHA use only symbols that already exist there, so failures are
semantic (``AssertionError``), not import errors. Interfaces that the base cannot express are
recorded as BLOCKED_ON in the lane memo with their exact intended assertion and are not counted as
proven RED.
"""
import dataclasses
import hashlib
import pathlib
import unittest

from gate3 import authority
from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.evidence import attestation_covers, is_verifier_produced, may_consume_for_pass
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact, validate_hop
from gate3.placement import TimelinePlacement
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import build_receipt
from gate3.refinement import is_binding_eligible, refine
from gate3.render_adapter import render_synthetic
from gate3.timeline import TimelineDomain
from gate3.verify import run_verification

import gate3.render_adapter as render_adapter

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}
ADAPTER_ID = "gate3.synthetic-render.v0"
RENDER_KIND = "SYNTHETIC_TEST_HARNESS"
CANDIDATE_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
SUITE_COMMAND = "PYTHONPATH=src python3 -m unittest tests.gate3.test_fr15_full_chain -v"

# The render adapter is FR-15-owned (whole file). The integrity re-measurement that R-02.g.1
# requires has no base symbol, so the test accepts either a module-level function or an adapter
# method under these names. The canonical intended entry point is
# gate3.render_adapter.verify_rendered_output(artifact); a tampered output must fail closed with
# ValueError, matching the module's existing validation convention.
_INTEGRITY_NAMES = (
    "verify_rendered_output",
    "validate_rendered_output",
    "revalidate_rendered_output",
    "re_measure_rendered_output",
    "verify_output",
    "validate_output",
)


def _adapter_class():
    """Task 35's SyntheticRenderAdapter; absent at the base SHA (that absence IS the FR-15 gap)."""
    return getattr(render_adapter, "SyntheticRenderAdapter", None)


def _integrity_verifier():
    """Return a callable that re-measures a rendered artifact against its bytes on disk."""
    for name in _INTEGRITY_NAMES:
        fn = getattr(render_adapter, name, None)
        if callable(fn):
            return fn
    cls = _adapter_class()
    if cls is not None:
        for name in _INTEGRITY_NAMES:
            fn = getattr(cls, name, None)
            if callable(fn):
                return fn
    return None


def _plan_segment(placement_id="p1", start=0, end=50, source_interval=(0, 50)):
    return {
        "placement_id": placement_id,
        "timeline_start_ticks": start,
        "timeline_end_ticks": end,
        "source_interval": source_interval,
    }


class _ChainFixture:
    """Deterministic synthetic material shared by the FR-15 cases. No real media, no network."""

    @staticmethod
    def build(directory, *, stream_index=0):
        generated = generate_fixture("cfr_4s_shape", directory, out_name="fr15.mp4")
        measured = parse_iso_bmff_timing(generated["path"])
        table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
        refinement = refine(
            table,
            (0, 50),
            attempt_id="fr15_att",
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id="fr15_rev",
            source_content_digest=generated["sha256"],
            stream_index=stream_index,
            container_path=generated["path"],
        )
        return generated, measured, refinement

    @staticmethod
    def decision(refinement):
        return EditorialDecision(
            "fr15_dec",
            "SYNTHETIC_HUMAN",
            "fixture:editor",
            refinement["refinement_id"],
            1,
            "ACCEPT",
            "structural synthetic fixture chain test",
            ["keep"],
            fixture_scope="SYNTHETIC_FIXTURE",
        )


class RenderedOutputAttributionTests(unittest.TestCase):
    """R9 — the rendered artifact must be attributed by the bytes it actually wrote (R-02.g.1)."""

    def test_r9_render_attribution_records_the_measured_output_bytes(self):
        with scratch_dir("fr15_r9a") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            out_path = str(pathlib.Path(d) / "rendered.bin")
            artifact = render_synthetic(
                source_path=generated["path"],
                out_path=out_path,
                placement=_plan_segment(),
                mapping_artifact_ref="map1",
                producer_attempt_id="att1",
            )
            written = pathlib.Path(artifact["path"]).read_bytes()
            # The attribution must be a digest over the bytes actually written, not a hash of
            # inputs+metadata. The base satisfies this only incidentally (the "render" writes the
            # metadata envelope itself); the measured identity of the output is not recorded.
            self.assertEqual(
                artifact["digest"],
                hashlib.sha256(written).hexdigest(),
                "R-02.g.1: render digest must be a digest of the rendered output bytes",
            )
            self.assertEqual(
                artifact.get("byte_count"),
                len(written),
                "R-02.g.1: the rendered attribution must record the measured byte count of the "
                "bytes actually written (Task 35 artifact shape); a mutated output file currently "
                "leaves the record untouched",
            )
            self.assertEqual(artifact.get("digest_algorithm"), "sha256")
            self.assertNotEqual(
                artifact["digest"],
                hashlib.sha256(pathlib.Path(generated["path"]).read_bytes()).hexdigest(),
                "R-02.g.1: the attribution must not be the source-bytes hash",
            )

    def test_r9_mutated_output_file_is_not_accepted(self):
        with scratch_dir("fr15_r9b") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            artifact = render_synthetic(
                source_path=generated["path"],
                out_path=str(pathlib.Path(d) / "rendered.bin"),
                placement=_plan_segment(),
                mapping_artifact_ref="map1",
                producer_attempt_id="att1",
            )
            verifier = _integrity_verifier()
            self.assertIsNotNone(
                verifier,
                "R-02.g.1: no rendered-output integrity re-measurement exists, so a mutated output "
                "file is still accepted; the render attribution must be re-measurable from the "
                "bytes on disk and fail closed on mismatch",
            )
            output = pathlib.Path(artifact["path"])
            original = output.read_bytes()
            self.assertIsNot(verifier(artifact), False, "honest rendered output must stay accepted")
            output.write_bytes(b"TAMPERED-RENDER" + original[15:])
            # Detection is arithmetically possible (the digest no longer matches the file) but
            # nothing in gate3 recomputes it today (L10 probeH2.py).
            self.assertNotEqual(
                artifact["digest"], hashlib.sha256(output.read_bytes()).hexdigest()
            )
            with self.assertRaises(ValueError):
                verifier(artifact)


class SyntheticAdmissionTests(unittest.TestCase):
    """R7 — production leakage fails closed as a CHECKED admission condition (R-02.g.1)."""

    def test_r7_non_fixture_bytes_are_not_admitted(self):
        with scratch_dir("fr15_r7a") as d:
            bogus = pathlib.Path(d) / "not_a_fixture.bin"
            bogus.write_bytes(b"NOT-ISO-BMFF" * 50)
            with self.assertRaises(ValueError):
                render_synthetic(
                    source_path=str(bogus),
                    out_path=str(pathlib.Path(d) / "out.bin"),
                    placement=_plan_segment(),
                    mapping_artifact_ref="map1",
                    producer_attempt_id="att1",
                )

    def test_r7_inverted_interval_is_rejected(self):
        with scratch_dir("fr15_r7b") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            with self.assertRaises(ValueError):
                render_synthetic(
                    source_path=generated["path"],
                    out_path=str(pathlib.Path(d) / "out.bin"),
                    placement=_plan_segment(start=50, end=0),
                    mapping_artifact_ref="map1",
                    producer_attempt_id="att1",
                )

    def test_r7_empty_provenance_refs_are_rejected(self):
        with scratch_dir("fr15_r7c") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            with self.assertRaises(ValueError):
                render_synthetic(
                    source_path=generated["path"],
                    out_path=str(pathlib.Path(d) / "out.bin"),
                    placement=_plan_segment(),
                    mapping_artifact_ref="",
                    producer_attempt_id="",
                )

    def test_r7_unrecognized_placement_shape_is_rejected(self):
        with scratch_dir("fr15_r7d") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            with self.assertRaises(ValueError):
                render_synthetic(
                    source_path=generated["path"],
                    out_path=str(pathlib.Path(d) / "out.bin"),
                    placement="NOT_A_PLACEMENT",
                    mapping_artifact_ref="map1",
                    producer_attempt_id="att1",
                )

    def test_r7_render_artifact_carries_checked_synthetic_scope(self):
        with scratch_dir("fr15_r7e") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            artifact = render_synthetic(
                source_path=generated["path"],
                out_path=str(pathlib.Path(d) / "rendered.bin"),
                placement=_plan_segment(),
                mapping_artifact_ref="map1",
                producer_attempt_id="att1",
            )
            self.assertEqual(
                artifact.get("scope"),
                "SYNTHETIC_FIXTURE",
                "R-02.g.1/R-02.g.2: the render record must declare the checked synthetic admission "
                "scope it was admitted under; no scope field exists today",
            )
            self.assertEqual(artifact.get("render_kind"), RENDER_KIND)
            self.assertEqual(artifact.get("adapter_id"), ADAPTER_ID)
            self.assertIs(artifact.get("production_eligible"), False)
            self.assertEqual(artifact.get("artifact_type"), "rendered_output")

    def test_r7_production_scoped_plan_is_refused(self):
        adapter_cls = _adapter_class()
        self.assertIsNotNone(
            adapter_cls,
            "R-02.g.1: no synthetic render adapter exists to enforce production admission as a "
            "CHECKED condition rather than a self-declared production_eligible literal",
        )
        adapter = adapter_cls()
        plan = {
            "placements": [_plan_segment()],
            "plan_scope": "REAL",
            "production_eligible": True,
        }
        with self.assertRaises(ValueError):
            adapter.render(plan)

    def test_r7_honest_catalog_fixture_still_renders(self):
        """Anti-over-rejection control: an honest synthetic fixture must not be refused."""
        with scratch_dir("fr15_r7f") as d:
            generated = generate_fixture("cfr_4s_shape", d, out_name="src.mp4")
            artifact = render_synthetic(
                source_path=generated["path"],
                out_path=str(pathlib.Path(d) / "rendered.bin"),
                placement=_plan_segment(),
                mapping_artifact_ref="map1",
                producer_attempt_id="att1",
            )
            self.assertTrue(pathlib.Path(artifact["path"]).is_file())
            self.assertIs(artifact["production_eligible"], False)


class FullChainTests(unittest.TestCase):
    """FR-15 acceptance: fixture -> ... -> receipt, synthetic only, T10 exact (RT-03)."""

    def test_c1_full_task36_chain_fixture_to_receipt(self):
        with scratch_dir("fr15_chain") as d:
            generated, measured, refinement = _ChainFixture.build(d)
            self.assertEqual(measured["stream_index"], 0)
            report = run_verification(
                evidence_dir=d, subjects=[refinement], container_path=generated["path"]
            )
            attestation = report["attestation"]
            self.assertEqual(attestation["agreement"], "AGREE")
            self.assertTrue(is_verifier_produced(attestation))

            decision = _ChainFixture.decision(refinement)
            plan = EditPlanRevision(
                "FR15_PLAN",
                1,
                placements=["p1"],
                pinned_refinements={refinement["refinement_id"]: refinement},
                pinned_decisions={refinement["refinement_id"]: decision},
                source_revision_ids=["fr15_rev"],
                plan_scope="SYNTHETIC_FIXTURE",
                # Task 25 / Spec §16: an authority pin is the PAIR (refinement_id, evidence_digest),
                # so the honest chain must declare the refinement's own recomputed evidence identity.
                pinned_evidence_digests={
                    refinement["refinement_id"]: refinement["evidence_digest"]
                },
            )
            self.assertFalse(plan.real_authority_eligible)
            self.assertFalse(plan.export_eligible)
            placement = TimelinePlacement(
                "p1",
                "FR15_PLAN",
                1,
                refinement["refinement_id"],
                decision.decision_id,
                "V1",
                1,
                0,
                50,
                "map1",
                TimelineDomain("tlA", TimeBase(1, 1000)),
            )
            self.assertEqual(
                (placement.timeline_start_ticks, placement.timeline_end_ticks), (0, 50)
            )

            # ---- link: plan/placement -> render -> mapping (FR-15) ----
            adapter_cls = _adapter_class()
            self.assertIsNotNone(
                adapter_cls,
                "FR-15 chain incomplete: no SyntheticRenderAdapter exists, so the Task-36 chain "
                "stops at placement and never executes render -> mapping -> reverse mapping -> "
                "technical QC -> receipt",
            )
            adapter = adapter_cls()
            self.assertEqual(adapter.adapter_id, ADAPTER_ID)
            self.assertEqual(adapter.render_kind, RENDER_KIND)
            self.assertIs(adapter.production_renderer_selected, False)

            out = adapter.render({"placements": [_plan_segment()], "plan_scope": "SYNTHETIC_FIXTURE"})
            mapping = out["mapping"]
            artifact = out["artifact"]
            # T10: exactness from exact-rational eligibility AND measured zero residual.
            self.assertEqual(mapping.hop, HOP_TIMELINE_TO_RENDERED)
            self.assertEqual(validate_hop(mapping), "exact")
            self.assertTrue(mapping.may_support_binding())
            # R-02.g.1: attribution over the bytes actually written.
            rendered_bytes = pathlib.Path(artifact["path"]).read_bytes()
            self.assertEqual(artifact["digest"], hashlib.sha256(rendered_bytes).hexdigest())
            self.assertEqual(artifact["byte_count"], len(rendered_bytes))
            self.assertEqual(artifact["artifact_type"], "rendered_output")
            # Synthetic boundary (T36-7/FR-15 acceptance: the chain remains synthetic).
            self.assertEqual(artifact["scope"], "SYNTHETIC_FIXTURE")
            self.assertIs(artifact["production_eligible"], False)

            # R-02.g.3: the rendered hop is traceable to the attested refinement/placement.
            self.assertTrue(
                any(
                    refinement["refinement_id"] in str(parent)
                    or placement.placement_id in str(parent)
                    for parent in mapping.parents
                ),
                "R-02.g.3: timeline_to_rendered mapping parents must reach the attested "
                "refinement/placement so technical QC on the rendered artifact cannot be "
                "satisfied by an unrelated refinement",
            )

            # Reverse resolution of a rendered coordinate back to source (T35-3).
            back = adapter.resolve_output_frame(out, 10)
            self.assertEqual(back["coordinate_domain"], "rendered_output")
            self.assertEqual(back["timeline_tick"], 10)
            self.assertEqual(tuple(back["source_interval"]), (0, 50))

            # Verifier -> technical QC over the rendered artifact.
            # R-02.b (binding) gives QCReport an optional per-item `support_records` mapping and an
            # optional `source_content_digest`; FR-14 precedes FR-15 (contract §6), so build the
            # report in whichever shape the integrated FR-14 provides rather than pinning a
            # speculative signature.
            qc_kwargs = {
                "report_id": "fr15_qc",
                "artifact_id": artifact["artifact_id"],
                "qc_scope": "technical",
                "checks": [
                    {
                        "check": "rendered_output_attribution",
                        "result": "PASS",
                        "evidence_class": "MEASURED",
                    }
                ],
                "supporting_evidence_refs": [refinement["refinement_id"]],
                "verifier_attestation": attestation,
            }
            qc_fields = {f.name for f in dataclasses.fields(QCReport)}
            if "support_records" in qc_fields:
                qc_kwargs["support_records"] = {refinement["refinement_id"]: refinement}
            if "source_content_digest" in qc_fields:
                qc_kwargs["source_content_digest"] = generated["sha256"]
            qc = QCReport(**qc_kwargs)
            self.assertEqual(qc.status, "PASS")

            # Receipt: a chain without persisted verifier/QC/render binding cannot claim M3.
            # The positive binding is BLOCKED_ON(FR-07) — see lane memo §5/§9.
            receipt = build_receipt(
                candidate_sha=CANDIDATE_SHA,
                suite_command=SUITE_COMMAND,
                passed=1,
                subject_ref=refinement["refinement_id"],
            )
            self.assertFalse(receipt["m3_would_be_claimable"])
            self.assertIsNotNone(receipt["m3_blocked_by"])

    def test_c2_chain_evidence_remains_synthetic(self):
        """Control: nothing in the honest pre-render chain may carry production authority."""
        with scratch_dir("fr15_synth") as d:
            _, _, refinement = _ChainFixture.build(d)
            decision = _ChainFixture.decision(refinement)
            plan = EditPlanRevision(
                "FR15_PLAN",
                1,
                placements=["p1"],
                pinned_refinements={refinement["refinement_id"]: refinement},
                pinned_decisions={refinement["refinement_id"]: decision},
                plan_scope="SYNTHETIC_FIXTURE",
                pinned_evidence_digests={
                    refinement["refinement_id"]: refinement["evidence_digest"]
                },
            )
            self.assertFalse(decision.real_authority_eligible)
            self.assertFalse(plan.real_authority_eligible)
            self.assertFalse(plan.export_eligible)
            self.assertEqual(plan.plan_scope, "SYNTHETIC_FIXTURE")

    def test_c3_real_plan_cannot_pin_a_synthetic_principal(self):
        """Control: the synthetic admission boundary is not loosened by this lane.

        RE-SHAPED at Task 25 (root-reserved integration).  The pre-remediation form pinned a
        five-field hand-built "refinement" that is not binding-eligible at all, so it raised on the
        FR-01 byte-bound gate (``plan.py`` "not an authoritatively binding-eligible gate3
        refinement") rather than on the synthetic-principal boundary this control is named for --
        it passed for a reason unrelated to its title.  The control now builds a GENUINE
        producer-derived binding-eligible refinement (so the FR-01 gate is satisfied), declares the
        required Spec §16 ``(refinement_id, evidence_digest)`` pin, lists the refinement's source
        revision, and asserts the SPECIFIC refusal reason: a REAL-scope plan may not pin a
        SYNTHETIC_HUMAN principal decision.
        """
        with scratch_dir("fr15_c3_real_synthetic_principal") as d:
            _, _, refinement = _ChainFixture.build(d)
            rid = refinement["refinement_id"]
            decision = EditorialDecision(
                "d1",
                "SYNTHETIC_HUMAN",
                "fixture:editor",
                rid,
                1,
                "ACCEPT",
                "structural",
                [],
                fixture_scope="SYNTHETIC_FIXTURE",
            )
            # Pre-condition: the construction would SUCCEED were the principal admissible.  This
            # proves the refusal below is caused by the synthetic principal, not by the pin or the
            # byte-bound gate.
            self.assertTrue(is_binding_eligible(refinement))
            self.assertEqual(refinement["evidence_digest"],
                             authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, refinement))
            with self.assertRaisesRegex(ValueError, "real plan requires real human"):
                EditPlanRevision(
                    "PLAN_R",
                    1,
                    placements=["p1"],
                    pinned_refinements={rid: refinement},
                    pinned_decisions={rid: decision},
                    source_revision_ids=["fr15_rev"],
                    plan_scope="REAL",
                    pinned_evidence_digests={rid: refinement["evidence_digest"]},
                )


class AdversarialTests(unittest.TestCase):
    """Wrong mapping / wrong stream / incomplete verification / incomplete QC / receipt.

    Cases the base can express are authored here. Cases whose honest GREEN belongs to a
    prerequisite FR that precedes FR-15 (FR-01/04/06/07/11/13/14 per contract §6) are recorded in
    the lane memo §5/§9 as BLOCKED_ON with their exact intended assertion; they are not counted as
    proven FR-15 RED.
    """

    def test_a1_reverse_resolution_rejects_mapping_contradicting_rendered_output(self):
        adapter_cls = _adapter_class()
        self.assertIsNotNone(
            adapter_cls,
            "FR-15 chain incomplete: no reverse-resolution surface exists, so a mapping that "
            "contradicts the rendered segments cannot be refused (BLOCKED_ON(FR-04) for the "
            "residual recomputation itself)",
        )
        adapter = adapter_cls()
        out = adapter.render({"placements": [_plan_segment()], "plan_scope": "SYNTHETIC_FIXTURE"})
        lying = MappingArtifact(
            mapping_id="map_lie",
            artifact_type="mapping_artifact",
            digest="d" * 16,
            parents=("plan_r1",),
            retention="RETAIN",
            availability="AVAILABLE",
            hop=HOP_TIMELINE_TO_RENDERED,
            method="piecewise",
            params={"segments": [{"rendered": [0, 50], "timeline": [999, 1049]}]},
            validated_sample=(10,),
            residual=0,
            producer_attempt_id="att1",
        )
        out["mapping"] = lying
        with self.assertRaises(ValueError):
            adapter.resolve_output_frame(out, 10)

    def test_a2_technical_qc_of_rendered_artifact_needs_matching_verifier_subject(self):
        """L10 probeE D2: the same QC is one keyword argument away from PASS today."""
        with scratch_dir("fr15_a2") as d:
            generated, _, refinement = _ChainFixture.build(d)
            report = run_verification(
                evidence_dir=d, subjects=[refinement], container_path=generated["path"]
            )
            attestation = report["attestation"]
            self.assertEqual(attestation["agreement"], "AGREE")
            self.assertNotIn("art_rendered_1", attestation["subject_assertion_refs"])
            qc = QCReport(
                "fr15_qc_render",
                "art_rendered_1",
                "technical",
                checks=[
                    {
                        "check": "rendered_output_attribution",
                        "result": "PASS",
                        "evidence_class": "MEASURED",
                    }
                ],
                supporting_evidence_refs=[refinement["refinement_id"]],
                verifier_attestation=attestation,
            )
            self.assertNotEqual(
                qc.status,
                "PASS",
                "R-02.g.3: a technical PASS keyed on a rendered artifact whose verifier "
                "attestation covers only an unrelated refinement must be refused",
            )

    def test_a3_wrong_stream_attestation_cannot_support_a_technical_pass(self):
        """Control/verifier half: the wrong-stream refinement already reaches DISAGREE."""
        with scratch_dir("fr15_a3") as d:
            generated, _, wrong = _ChainFixture.build(d, stream_index=7)
            report = run_verification(
                evidence_dir=d, subjects=[wrong], container_path=generated["path"]
            )
            attestation = report["attestation"]
            self.assertEqual(attestation["agreement"], "DISAGREE")
            self.assertFalse(attestation["observations"][0]["stream_identity_matches"])
            record = dict(wrong, method_kind="deterministic", replay_availability="replayable")
            self.assertFalse(
                may_consume_for_pass(
                    record,
                    attestation,
                    source_content_digest=generated["sha256"],
                )
            )
            # The attestation does cover this subject/digest; it is agreement that fails, which is
            # why may_consume_for_pass (the frozen consumer predicate) returns False.
            self.assertTrue(attestation_covers(attestation, record, generated["sha256"]))

    def test_a4_fabricated_attestation_cannot_support_a_pass(self):
        """Control: caller-declared agreement is not certification evidence."""
        refinement = {
            "refinement_id": "r9",
            "produced_by_gate3_refinement_attempt": True,
            "evidence_class": "MEASURED",
            "time_domain": "source_pts",
            "method": {"retained_enumeration": True},
            "method_kind": "deterministic",
            "replay_availability": "replayable",
        }
        fabricated = {"agreement": "AGREE", "independent_of_producer": True}
        self.assertFalse(is_verifier_produced(fabricated))
        self.assertFalse(may_consume_for_pass(refinement, fabricated))
        qc = QCReport(
            "q_fab",
            "art_rendered_1",
            "technical",
            checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
            supporting_evidence_refs=["r9"],
            verifier_attestation=fabricated,
        )
        self.assertEqual(qc.status, "BLOCKED")

    def test_a5_t10_exactness_requires_sample_and_zero_residual(self):
        """Control for T10: exact requires measured sample AND zero residual, not either alone."""
        exact = MappingArtifact(
            mapping_id="m_exact",
            artifact_type="mapping_artifact",
            digest="d" * 16,
            parents=("p",),
            retention="RETAIN",
            availability="AVAILABLE",
            hop=HOP_TIMELINE_TO_RENDERED,
            method="identity",
            params={},
            validated_sample=(0, 10),
            residual=0,
            producer_attempt_id="att",
        )
        self.assertEqual(validate_hop(exact), "exact")
        self.assertTrue(exact.may_support_binding())
        sampleless = MappingArtifact(
            mapping_id="m_nosample",
            artifact_type="mapping_artifact",
            digest="d" * 16,
            parents=("p",),
            retention="RETAIN",
            availability="AVAILABLE",
            hop=HOP_TIMELINE_TO_RENDERED,
            method="identity",
            params={},
            validated_sample=(),
            residual=0,
            producer_attempt_id="att",
        )
        self.assertEqual(validate_hop(sampleless), "unverified")
        residualful = MappingArtifact(
            mapping_id="m_quant",
            artifact_type="mapping_artifact",
            digest="d" * 16,
            parents=("p",),
            retention="RETAIN",
            availability="AVAILABLE",
            hop=HOP_TIMELINE_TO_RENDERED,
            method="affine",
            params={},
            validated_sample=(0, 10),
            residual=3,
            producer_attempt_id="att",
        )
        self.assertEqual(validate_hop(residualful), "quantized")


if __name__ == "__main__":
    unittest.main()
