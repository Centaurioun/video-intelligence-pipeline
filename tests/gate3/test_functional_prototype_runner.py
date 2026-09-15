"""TDD controls for the Gate-3 honest-chain functional-prototype runner (F1/F2/F3).

Authority for adding this runner: the owner's Gate-3 functional-prototype completion brief, which
names "test-only orchestration with no usable executable path" and "render failure" as in-scope
functional gaps and authorizes "the thinnest possible prototype runner that calls the real
production modules".  ``SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` section 11 ``RT-03`` names the
chain (fixture -> refinement -> synthetic decision -> plan -> placement -> render -> mapping ->
reverse resolution -> verifier -> technical QC -> receipt); the owner brief additionally requires
ACTUAL, locally decodable output media rather than a metadata-only envelope.

Every control below executes real production behaviour: the fixture generator, ``parse_iso_bmff_timing``,
``refine``, ``EditPlanRevision``, ``TimelinePlacement``, ``render_synthetic``, ``MappingArtifact``,
``resolve_output_frame``, ``run_verification``, ``QCReport`` and ``build_run_manifest``.  Nothing here
re-implements Gate-3 semantics.
"""
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from gate3 import functional_prototype as fp

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")


def _probe_video(path):
    """ffprobe the first video stream of ``path``; returns (exit_code, stream, format)."""
    p = subprocess.run(
        [FFPROBE, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=index,codec_type,time_base,nb_frames,duration",
         "-show_entries", "format=duration,size", "-of", "json", str(path)],
        text=True, capture_output=True)
    doc = json.loads(p.stdout or "{}")
    streams = doc.get("streams") or []
    return p.returncode, (streams[0] if streams else None), (doc.get("format") or {})


@unittest.skipUnless(FFMPEG and FFPROBE, "local ffmpeg/ffprobe required for the synthetic media path")
class FunctionalPrototypeRunnerTests(unittest.TestCase):
    def _run(self, **kwargs):
        d = tempfile.mkdtemp(prefix="g3-fp-")
        self.addCleanup(shutil.rmtree, d, True)
        return d, fp.run_chain(out_dir=d, **kwargs)

    # ---- F1: the chain is executable outside a unit-test body -------------------------------
    def test_runner_is_executable_as_a_process_and_emits_a_summary(self):
        d = tempfile.mkdtemp(prefix="g3-fp-cli-")
        self.addCleanup(shutil.rmtree, d, True)
        p = subprocess.run([fp.interpreter(), str(fp.__file__), "--scenario", "F1",
                            "--out-dir", d, "--attempt-id", "att-cli", "--run-id", "run-cli"],
                           text=True, capture_output=True, cwd=str(fp.REPO))
        self.assertEqual(p.returncode, 0, f"runner must exit 0 on the honest path: {p.stderr[-2000:]}")
        summary = json.loads((pathlib.Path(d) / "chain-summary.json").read_text())
        self.assertEqual(summary["scenario"], "F1")
        self.assertTrue(summary["all_checks_passed"], summary["checks"])
        self.assertEqual(summary["attempt_id"], "att-cli")
        self.assertEqual(summary["run_id"], "run-cli")

    # ---- F1: actual locally generated synthetic source media -------------------------------
    def test_source_media_is_generated_locally_and_is_decodable(self):
        d = tempfile.mkdtemp(prefix="g3-fp-src-")
        self.addCleanup(shutil.rmtree, d, True)
        src = fp.generate_real_synthetic_source(d, name="source.mp4", rate=30, duration=2.0)
        p = pathlib.Path(src["path"])
        self.assertTrue(p.is_file() and p.stat().st_size > 0)
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), src["sha256"])
        rc, stream, _ = _probe_video(p)
        self.assertEqual(rc, 0, "the generated synthetic source must be ffprobe-readable")
        self.assertEqual(stream["codec_type"], "video")

    # ---- F1/F2: the whole honest chain on both supported source kinds -----------------------
    def test_honest_chain_runs_end_to_end_on_real_synthetic_media(self):
        _, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-f1",
                               run_id="run-f1")
        self.assertTrue(summary["all_checks_passed"], summary["checks"])
        self.assertEqual(summary["refinement"]["evidence_class"], "MEASURED")
        self.assertEqual(summary["refinement"]["time_domain"], "source_pts")
        self.assertTrue(summary["plan"]["export_plan_structurally_valid"])
        self.assertFalse(summary["plan"]["export_eligible"])
        self.assertEqual(summary["mapping"]["exactness"], "exact")
        self.assertEqual(summary["verifier"]["agreement"], "AGREE")
        self.assertEqual(summary["technical_qc"]["status"], "PASS")

    def test_honest_chain_runs_end_to_end_on_a_committed_fixture_recipe(self):
        _, summary = self._run(scenario="F1", source_kind="recipe", recipe="cfr_4s_shape",
                               attempt_id="att-f1r", run_id="run-f1r")
        self.assertTrue(summary["all_checks_passed"], summary["checks"])
        self.assertEqual(summary["mapping"]["exactness"], "exact")
        self.assertEqual(summary["verifier"]["agreement"], "AGREE")

    # ---- F1 output inspection: exit 0 is not enough -----------------------------------------
    def test_rendered_output_is_actual_decodable_media_of_the_refined_interval(self):
        d, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-media",
                               run_id="run-media")
        rendered = pathlib.Path(summary["rendered_media"]["path"])
        self.assertTrue(rendered.is_file() and rendered.stat().st_size > 0)
        rc, stream, fmt = _probe_video(rendered)
        self.assertEqual(rc, 0, "the rendered output must be ffprobe-readable")
        self.assertEqual(stream["codec_type"], "video")
        # Plausibility is judged against source-native PTS evidence, never seconds x nominal FPS.
        want = summary["refined_interval"]["duration_seconds"]
        self.assertAlmostEqual(float(fmt["duration"]), want, delta=max(0.12, want * 0.2))
        self.assertEqual(summary["rendered_media"]["sha256"],
                         hashlib.sha256(rendered.read_bytes()).hexdigest())
        self.assertTrue(summary["checks"]["rendered_output_is_decodable_media"])

    def test_reverse_mapping_resolves_the_expected_source_interval(self):
        _, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-rev",
                               run_id="run-rev")
        rev = summary["reverse_mapping"]
        self.assertEqual(len(rev), 1)
        self.assertEqual(rev[0]["coordinate_domain"], "rendered_output")
        self.assertEqual(tuple(rev[0]["source_interval"]),
                         tuple(summary["refined_interval"]["ticks"]))
        self.assertEqual(rev[0]["placement_id"], summary["placement"]["placement_id"])

    def test_chain_creates_no_production_or_real_human_authority(self):
        _, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-synth",
                               run_id="run-synth")
        self.assertFalse(summary["plan"]["export_eligible"])
        self.assertFalse(summary["plan"]["real_authority_eligible"])
        self.assertFalse(summary["decision"]["real_authority_eligible"])
        self.assertIs(summary["render"]["production_eligible"], False)
        self.assertIs(summary["render"]["production_renderer_selected"], False)
        # The synthetic boundary is asserted against the VERIFIER's own production output, not
        # against a harness constant: the independent verifier attests that no protected-media,
        # provider or model work was observed for this chain.
        for absent in ("protected-media processing", "provider inference", "model execution"):
            self.assertIn(absent, summary["verifier_not_observed"])

    # ---- F1: run evidence/manifest and fresh-process readback ------------------------------
    def test_run_evidence_and_manifest_survive_a_fresh_process_readback(self):
        d, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-man",
                               run_id="run-man")
        self.assertTrue(summary["checks"]["run_manifest_persisted"])
        self.assertTrue(summary["checks"]["fresh_process_readback_ok"])
        code = ("import hashlib,json,pathlib,sys\n"
                "raw=pathlib.Path(sys.argv[1]).read_bytes()\n"
                "m=json.loads(raw.decode())\n"
                "print(json.dumps({'digest':hashlib.sha256(raw).hexdigest(),"
                "'attempt':m['attempt_id'],"
                "'resource':pathlib.Path(m['resource_evidence_ref']).is_file()}))\n")
        p = subprocess.run([fp.interpreter(), "-c", code, summary["run_manifest"]["path"]],
                           text=True, capture_output=True, cwd=str(fp.REPO))
        self.assertEqual(p.returncode, 0, p.stderr[-1000:])
        got = json.loads(p.stdout)
        self.assertEqual(got["attempt"], "att-man")
        self.assertEqual(got["digest"], summary["run_manifest"]["sha256"])
        self.assertTrue(got["resource"])

    # ---- F1: the receipt/final artifact completes on the chain's own evidence --------------
    def test_receipt_completes_and_binds_the_chain_identities(self):
        _, summary = self._run(scenario="F1", source_kind="real", attempt_id="att-rcpt",
                               run_id="run-rcpt")
        receipt = summary["receipt"]
        self.assertEqual(receipt["candidate_sha"], summary["base_code_sha"])
        self.assertEqual(receipt["verifier_agreement"], "AGREE")
        self.assertEqual(receipt["claimed_subject_ref"], summary["refinement"]["refinement_id"])
        self.assertIsNotNone(receipt["container_measurement_digest"])
        self.assertIsNotNone(receipt["module_execution_digest"])
        self.assertIn("m3_would_be_claimable", receipt)
        self.assertEqual(receipt["provenance_scope"],
                         "structural-content-addressed (NOT cryptographic non-forgeability)")
        # Every gate the CHAIN owns must be satisfied by attributable evidence.  The chain's own
        # verifier/QC/container/resource/discriminating evidence must therefore raise no error at
        # all; the one remaining axis is suite completeness, whose authoritative producer is
        # `scripts/run-gate3-suite.sh` (the chain runner is not the suite runner and must not
        # fabricate per-module records for modules it never executed).
        self.assertEqual([e for e in receipt["evidence_errors"] if "RESOURCE" in e], [])
        self.assertEqual([e for e in receipt["evidence_errors"] if "DISCRIMINATING" in e], [])
        self.assertEqual([e for e in receipt["evidence_errors"] if "VERIFIER" in e], [])
        self.assertEqual([e for e in receipt["evidence_errors"] if "MANIFEST" in e], [])
        self.assertEqual(receipt["m3_blocked_by"], "SUITE_COMPLETENESS_NOT_DERIVED")
        self.assertFalse(receipt["m3_would_be_claimable"])
        # The refusal must be decided by the PRODUCTION inventory cross-check refusing the
        # harness-local chain-step records -- not merely by the harness's own pass count.  Each
        # harness step is named `harness-local:` precisely so it can never be read as a suite module.
        self.assertTrue(
            any(e.startswith("MODULE_EXECUTION_RECORD_MISSING:")
                for e in receipt["evidence_errors"]),
            f"the production inventory cross-check must be what refuses: {receipt['evidence_errors']}",
        )
        # The chain's own run evidence is nonetheless internally consistent and fully attributable.
        self.assertEqual(receipt["verifier_agreement"], "AGREE")
        self.assertTrue(receipt["verifier_independent"])
        self.assertTrue(receipt["discriminating_vfr_verified"])
        self.assertIsNotNone(receipt["resource_evidence_digest"])
        self.assertEqual(receipt["container_source_sha256"], summary["source"]["sha256"])

    # ---- F2: a temporal-discriminating case -------------------------------------------------
    def test_f2_vfr_recipe_is_measured_vfr_and_nominal_fps_would_be_wrong(self):
        _, summary = self._run(scenario="F2", source_kind="recipe", recipe="vfr_nonuniform",
                               attempt_id="att-f2", run_id="run-f2")
        self.assertTrue(summary["all_checks_passed"], summary["checks"])
        self.assertTrue(summary["temporal"]["vfr"])
        self.assertTrue(summary["temporal"]["discriminating"])
        self.assertTrue(summary["checks"]["nominal_fps_reasoning_is_inadequate"])
        self.assertEqual(summary["mapping"]["exactness"], "exact")

    def test_f2_multiple_disjoint_placements_stay_ordered_and_non_overlapping(self):
        _, summary = self._run(scenario="F2", source_kind="real", attempt_id="att-f2m",
                               run_id="run-f2m")
        placements = summary["placements"]
        self.assertEqual(len(placements), 2)
        self.assertTrue(summary["checks"]["placements_are_ordered"])
        self.assertTrue(summary["checks"]["same_track_overlap_absent"])
        self.assertTrue(summary["checks"]["rendered_output_is_decodable_media"])
        # Each segment's own timeline origin reverse-resolves to that segment's source interval.
        rev = summary["reverse_mapping"]
        self.assertEqual(len(rev), 2)
        self.assertEqual(tuple(rev[0]["source_interval"]),
                         tuple(summary["refined_intervals"][0]))
        self.assertEqual(tuple(rev[1]["source_interval"]),
                         tuple(summary["refined_intervals"][1]))
        self.assertNotEqual(rev[0]["placement_id"], rev[1]["placement_id"])


if __name__ == "__main__":
    unittest.main()
