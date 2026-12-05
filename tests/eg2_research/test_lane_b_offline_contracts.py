"""Offline TDD contract tests for Lane B fixtures, resource guard, inference wrapper, and runner.

Runs 100% offline without real EG2 model weights, network egress, or GPU/MPS weights.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

from eg2_research.provenance import (
    TemporalCoordinate,
    hash_ordered_frames,
    validate_pts_manifest,
)


REPO_ROOT = Path(__file__).resolve().parents[2]


class TestLaneBImportAndPathHygiene(unittest.TestCase):
    """Verify stdlib+NumPy-only top-level imports and zero user-home path literals."""

    def test_modules_import_without_heavy_packages_on_system_python(self) -> None:
        code = (
            "import sys; "
            "import eg2_research.lane_b_fixtures; "
            "import eg2_research.eg2_local_inference; "
            "import eg2_research.lane_b_runner; "
            "heavy = [m for m in ('torch','transformers','sentence_transformers','PIL','cv2','vip_embed_spike') if m in sys.modules]; "
            "assert not heavy, f'Unexpected heavy top-level imports: {heavy}'"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'experiments'}"
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Import hygiene check failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}",
        )

    def test_zero_hardcoded_users_path_literals_in_lane_b_files(self) -> None:
        targets = (
            REPO_ROOT / "experiments" / "eg2_research" / "lane_b_fixtures.py",
            REPO_ROOT / "experiments" / "eg2_research" / "eg2_local_inference.py",
            REPO_ROOT / "experiments" / "eg2_research" / "lane_b_runner.py",
            REPO_ROOT / "tests" / "eg2_research" / "test_lane_b_offline_contracts.py",
        )
        forbidden = "/" + "Users/"
        for path in targets:
            self.assertTrue(path.is_file(), f"Missing target file: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn(
                forbidden,
                content,
                f"Forbidden hardcoded user path literal found in {path}",
            )


class TestLaneBResourceGuard(unittest.TestCase):
    """Verify fail-closed ceilings, restart accumulation, and pre-encode flush."""

    def test_guard_fails_closed_on_asset_input_time_and_disk_ceilings(self) -> None:
        from eg2_research.eg2_local_inference import (
            CeilingExceededError,
            LaneBResourceGuard,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            guard = LaneBResourceGuard(out_dir)

            # Asset ceiling: <= 24 distinct assets
            guard.register_assets([f"asset_{i:02d}" for i in range(24)])
            self.assertEqual(guard.assets_created, 24)
            # Re-registering existing assets is idempotent
            guard.register_assets(["asset_00", "asset_01"])
            self.assertEqual(guard.assets_created, 24)
            with self.assertRaises(CeilingExceededError):
                guard.register_assets(["asset_24"])

            # Input ceiling: counts individual items, NOT batch calls!
            guard.reserve_inputs(120, experiment_id="exp_a")
            guard.reserve_inputs(80, experiment_id="exp_b")
            self.assertEqual(guard.encoded_inputs_used, 200)
            with self.assertRaises(CeilingExceededError):
                guard.reserve_inputs(1, experiment_id="exp_c")

            # MPS time ceiling: <= 1800.0s
            guard.record_mps_elapsed(1799.5, experiment_id="exp_a")
            with self.assertRaises(CeilingExceededError):
                guard.record_mps_elapsed(1.0, experiment_id="exp_b")

            # Artifact disk ceiling: <= 2 GiB (testable with custom cap or simulated size)
            small_dir = out_dir / "disk_cap_test"
            small_dir.mkdir()
            (small_dir / "blob.bin").write_bytes(b"x" * 1024)
            disk_guard = LaneBResourceGuard(small_dir, max_artifact_bytes=512)
            with self.assertRaises(CeilingExceededError):
                disk_guard.check_artifact_footprint()

    def test_guard_loads_and_accumulates_ledger_across_restarts(self) -> None:
        from eg2_research.eg2_local_inference import (
            CeilingExceededError,
            LaneBResourceGuard,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            g1 = LaneBResourceGuard(out_dir)
            g1.register_assets(["a1", "a2"])
            g1.reserve_inputs(150, experiment_id="run1_o05")
            g1.record_mps_elapsed(45.5, experiment_id="run1_o05")

            # Restart in same output_dir must accumulate rather than reset
            g2 = LaneBResourceGuard(out_dir)
            self.assertEqual(g2.assets_created, 2)
            self.assertEqual(g2.encoded_inputs_used, 150)
            self.assertAlmostEqual(g2.cumulative_mps_seconds, 45.5, places=4)
            g2.reserve_inputs(50, experiment_id="run2_o06")
            self.assertEqual(g2.encoded_inputs_used, 200)
            with self.assertRaises(CeilingExceededError):
                g2.reserve_inputs(1, experiment_id="run2_o09")

            ledger_data = json.loads((out_dir / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(ledger_data["encoded_inputs_used"], 200)
            self.assertEqual(ledger_data["per_experiment_input_counts"]["run1_o05"], 150)
            self.assertEqual(ledger_data["per_experiment_input_counts"]["run2_o06"], 50)
            self.assertEqual(ledger_data["optimizer_steps"], 0)
            self.assertEqual(ledger_data["checkpoints_created"], 0)
            self.assertEqual(ledger_data["colab_cu"], 0.0)
            self.assertFalse(ledger_data["network_egress"])

    def test_guard_flushes_to_disk_before_model_encode_call(self) -> None:
        from eg2_research.eg2_local_inference import (
            EG2LocalInferenceClient,
            LaneBResourceGuard,
        )

        class _ExplodingModel:
            prompts = {"Retrieval-query": "task: search result | query: "}

            def encode_query(self, *args, **kwargs):
                raise RuntimeError("SIMULATED_ENCODE_CRASH")

        class _FakeSpike:
            @staticmethod
            def normalize_embedding(emb):
                arr = np.asarray(emb, dtype=np.float32)
                return arr / np.linalg.norm(arr), float(np.linalg.norm(arr))

            @staticmethod
            def embed_query(model, text):
                raw = model.encode_query(text)
                return _FakeSpike.normalize_embedding(raw)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            guard = LaneBResourceGuard(out_dir)
            client = EG2LocalInferenceClient(
                model_dir=out_dir / "unused",
                guard=guard,
                model_override=_ExplodingModel(),
                spike_module_override=_FakeSpike(),
            )
            with self.assertRaisesRegex(RuntimeError, "SIMULATED_ENCODE_CRASH"):
                client.encode_text_queries(
                    ["arabesque", "plié", "retiré"],
                    asset_ids=["q1", "q2", "q3"],
                    experiment_id="crash_probe",
                    space_id="0" * 64,
                )

            # Even though encode crashed, pre-encode flush MUST already be on disk with 3 inputs!
            ledger_data = json.loads((out_dir / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(ledger_data["encoded_inputs_used"], 3)
            self.assertEqual(ledger_data["per_experiment_input_counts"]["crash_probe"], 3)


class TestLaneBFixturesAndPTS(unittest.TestCase):
    """Verify <=24 deterministic fixtures, real FFmpeg/FFprobe CFR & VFR containers, and ordered hashing."""

    def test_synthetic_fixtures_deterministic_cfr_vfr_pts_and_ordered_frame_hashes(self) -> None:
        from eg2_research.lane_b_fixtures import (
            build_ordered_sequence_variants,
            decode_video_frames_by_pts,
            generate_lane_b_fixtures,
        )

        self.assertIsNotNone(shutil.which("ffmpeg"), "ffmpeg required for Lane B container tests")
        self.assertIsNotNone(shutil.which("ffprobe"), "ffprobe required for Lane B container tests")

        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            man_a = generate_lane_b_fixtures(Path(tmp_a), seed=20261204)
            man_b = generate_lane_b_fixtures(Path(tmp_b), seed=20261204)

            self.assertLessEqual(man_a.total_assets, 24)
            self.assertEqual(man_a.total_assets, len(man_a.images) + len(man_a.videos))
            self.assertGreaterEqual(len(man_a.images), 8)
            self.assertGreaterEqual(len(man_a.videos), 12)
            self.assertEqual(man_a.manifest_digest, man_b.manifest_digest)

            # Verify directional motion pairs and static control exist
            video_ids = {v.asset_id for v in man_a.videos}
            for expected_id in (
                "vid_motion_left_to_right",
                "vid_motion_right_to_left",
                "vid_motion_rise",
                "vid_motion_fall",
                "vid_motion_extend",
                "vid_motion_retract",
                "vid_static_control",
            ):
                self.assertIn(expected_id, video_ids)

            # Verify real CFR (1/30) and VFR (1001/30000 or variable MKV) PTS manifests
            time_bases = {v.pts_manifest["time_base"] for v in man_a.videos}
            self.assertIn("1/30", time_bases)
            self.assertTrue(
                "1/1000" in time_bases or "1/30000" in time_bases,
                f"Expected VFR/NTSC timebase in {time_bases}",
            )
            nonzero_starts = [v for v in man_a.videos if v.pts_manifest["first_pts"] > 0]
            self.assertTrue(nonzero_starts, "Expected at least one VFR/NTSC clip with non-zero start_pts")

            for vid in man_a.videos:
                validate_pts_manifest(vid.pts_manifest)
                self.assertIsInstance(vid.temporal_coordinate, TemporalCoordinate)
                self.assertEqual(vid.temporal_coordinate.time_domain, "SOURCE_PTS")

            # Verify decoding by exact PTS (including non-zero start_pts VFR & NTSC containers)
            for non_zero_id in ("vid_arabesque_stage_vfr", "vid_attitude_stage_vfr"):
                nz_vid = next(v for v in man_a.videos if v.asset_id == non_zero_id)
                nz_pts = nz_vid.temporal_coordinate.selected_frame_pts[:6]
                nz_frames = decode_video_frames_by_pts(nz_vid.file_path, nz_vid.pts_manifest, nz_pts)
                self.assertEqual(len(nz_frames), 6)

            dyn_vid = next(v for v in man_a.videos if v.asset_id == "vid_motion_left_to_right")
            selected_pts = dyn_vid.temporal_coordinate.selected_frame_pts[:8]
            decoded_frames = decode_video_frames_by_pts(dyn_vid.file_path, dyn_vid.pts_manifest, selected_pts)
            self.assertEqual(len(decoded_frames), 8)
            variants = build_ordered_sequence_variants(decoded_frames, selected_pts, seed=20261204)

            fwd_hash = variants["forward"]["ordered_frames_sha256"]
            rev_hash = variants["reversed"]["ordered_frames_sha256"]
            shuf_hash = variants["shuffled"]["ordered_frames_sha256"]
            self.assertEqual(len({fwd_hash, rev_hash, shuf_hash}), 3)

            # Exact same multiset of per-frame hashes across forward, reversed, and shuffled
            self.assertEqual(
                variants["forward"]["frame_hash_multiset"],
                variants["reversed"]["frame_hash_multiset"],
            )
            self.assertEqual(
                variants["forward"]["frame_hash_multiset"],
                variants["shuffled"]["frame_hash_multiset"],
            )
            # Also matches direct hash_ordered_frames call
            self.assertEqual(
                fwd_hash,
                hash_ordered_frames(variants["forward"]["frames"]),
            )


class TestPreflightAndMockedRunner(unittest.TestCase):
    """Verify preflight SHA-256 checks, offline env, mock full pipeline, and error preservation."""

    def _build_fake_model_dir(self, root: Path) -> tuple[Path, dict]:
        from eg2_research.ft0_local_runner import LOCAL_EG2_SNAPSHOT_FINGERPRINTS

        mdir = root / "fake_eg2"
        mdir.mkdir(parents=True, exist_ok=True)
        patched = dict(LOCAL_EG2_SNAPSHOT_FINGERPRINTS)
        for key, val in LOCAL_EG2_SNAPSHOT_FINGERPRINTS.items():
            if key in ("model_id", "license", "revision", "revision_status"):
                continue
            fpath = mdir / key
            content = f"synthetic-snapshot-{key}".encode("utf-8")
            fpath.write_bytes(content)
            digest = hashlib.sha256(content).hexdigest()
            if isinstance(val, dict):
                patched[key] = {"size_bytes": len(content), "sha256": digest}
            else:
                patched[key] = digest
        (mdir / "README.md").write_text("---\nlicense: apache-2.0\n---\n", encoding="utf-8")
        return mdir, patched

    def test_preflight_enforces_offline_env_and_snapshot_fingerprints(self) -> None:
        from eg2_research.eg2_local_inference import (
            PreflightError,
            verify_model_snapshot_fingerprints,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            mdir, patched_fps = self._build_fake_model_dir(Path(tmpdir))
            with mock.patch("eg2_research.eg2_local_inference.LOCAL_EG2_SNAPSHOT_FINGERPRINTS", patched_fps):
                res = verify_model_snapshot_fingerprints(mdir)
                self.assertEqual(len(res["verified_files"]), 8)

                # Tamper one file -> fail closed
                (mdir / "config.json").write_bytes(b"corrupted")
                with self.assertRaisesRegex(PreflightError, "PREFLIGHT_SHA256_MISMATCH"):
                    verify_model_snapshot_fingerprints(mdir)

            # Real fingerprints against fake file -> fail closed
            with self.assertRaisesRegex(PreflightError, "PREFLIGHT_SHA256_MISMATCH"):
                verify_model_snapshot_fingerprints(mdir)

    def test_mock_model_runs_all_lane_b_experiments_and_preserves_errors(self) -> None:
        from eg2_research.lane_b_runner import run_lane_b_pipeline

        class _FakeTensor:
            def __init__(self, shape):
                self.shape = tuple(shape)

            def sum(self):
                return self

            def item(self):
                return self.shape[0]

        class _FakeProcessor:
            def __init__(self):
                self.fail_on_timestamps = False

            def __call__(self, videos=None, text=None, return_tensors="pt", **kwargs):
                if kwargs.get("add_timestamps") and self.fail_on_timestamps:
                    raise RuntimeError("SIMULATED_ADD_TIMESTAMPS_UNSUPPORTED")
                n_frames = len(videos[0]) if videos else 0
                tok = int(kwargs.get("max_soft_tokens", 140)) * max(1, n_frames)
                return {
                    "input_ids": _FakeTensor((1, tok)),
                    "num_frames_per_video": _FakeTensor((n_frames,)),
                }

        class _FakeModule0:
            def __init__(self, proc):
                self.processor = proc

        class _FakeSTModel:
            def __init__(self, dtype="bfloat16"):
                self.dtype = dtype
                self.prompts = {"Retrieval-query": "task: search result | query: "}
                self.proc = _FakeProcessor()
                self._modules = {0: _FakeModule0(self.proc)}

            def __getitem__(self, idx):
                return self._modules[idx]

            def _vec_for_tag(self, tag: str) -> np.ndarray:
                raw = hashlib.sha256(f"{self.dtype}:{tag}".encode("utf-8")).digest()
                rng = np.random.default_rng(int.from_bytes(raw[:8], "big"))
                v = rng.normal(0.0, 1.0, size=768).astype(np.float32)
                return v / np.linalg.norm(v)

            def encode_query(self, text, prompt_name=None, **kwargs):
                return self._vec_for_tag(f"q:{prompt_name}:{text}")

            def encode(self, items, processing_kwargs=None, **kwargs):
                out = []
                for it in items:
                    if isinstance(it, dict) and "video" in it:
                        frames = it["video"]
                        vid_opts = (processing_kwargs or {}).get("video", {})
                        tok = vid_opts.get("max_soft_tokens", 140)
                        ts = vid_opts.get("add_timestamps", False)
                        mean_rgb = float(np.mean(frames[0])) if frames else 0.0
                        fhash = hash_ordered_frames(frames)[:12]
                        tag = f"vid:tok={tok}:ts={ts}:n={len(frames)}:m={mean_rgb:.2f}:{fhash}"
                    elif isinstance(it, dict) and "text" in it and "image" in it:
                        arr = np.asarray(it["image"])
                        tag = f"interleaved:{it['text']}:{float(np.mean(arr)):.2f}"
                    elif isinstance(it, dict) and "image" in it:
                        arr = np.asarray(it["image"])
                        tag = f"img:{float(np.mean(arr)):.2f}:{arr.shape}"
                    else:
                        tag = f"txt:{it}"
                    out.append(self._vec_for_tag(tag))
                return np.stack(out, axis=0)

        release_calls = []

        class _FakeSpikeModelModule:
            @staticmethod
            def load_model(model_path, device="mps", dtype="bfloat16"):
                return _FakeSTModel(dtype=dtype)

            @staticmethod
            def normalize_embedding(embedding):
                vec = np.asarray(embedding, dtype=np.float32).reshape(-1)
                if not np.isfinite(vec).all():
                    raise ValueError("non-finite")
                norm = float(np.linalg.norm(vec))
                if norm == 0.0:
                    raise ValueError("zero norm")
                return vec / norm, norm

            @staticmethod
            def embed_query(model, text):
                raw = model.encode_query(text, prompt_name="Retrieval-query")
                return _FakeSpikeModelModule.normalize_embedding(raw)

            @staticmethod
            def processor_receipt(model, frames, token_budget):
                opts = {
                    "do_sample_frames": False,
                    "max_frames": len(frames),
                    "max_soft_tokens": token_budget,
                    "add_timestamps": False,
                }
                batch = model[0].processor(videos=[frames], text=None, return_tensors="pt", **opts)
                retained = int(batch["num_frames_per_video"].sum().item())
                if retained != len(frames):
                    raise RuntimeError(f"Processor retained {retained} frames; input had {len(frames)}")
                return {
                    "processor_retained_frame_count": retained,
                    "actual_input_token_count": int(batch["input_ids"].shape[-1]),
                    "input_tensor_shapes": {k: list(v.shape) for k, v in batch.items()},
                }

            @staticmethod
            def embed_video(model, frames, token_budget):
                receipt = _FakeSpikeModelModule.processor_receipt(model, frames, token_budget)
                opts = {
                    "do_sample_frames": False,
                    "max_frames": len(frames),
                    "max_soft_tokens": token_budget,
                    "add_timestamps": False,
                }
                raw = model.encode([{"video": frames}], processing_kwargs={"video": opts})[0]
                vec, norm = _FakeSpikeModelModule.normalize_embedding(raw)
                return vec, norm, receipt

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mdir, patched_fps = self._build_fake_model_dir(root)
            out_dir = root / "lane_b_out"

            with (
                mock.patch("eg2_research.eg2_local_inference.LOCAL_EG2_SNAPSHOT_FINGERPRINTS", patched_fps),
                mock.patch("eg2_research.eg2_local_inference._release_mps_memory", side_effect=lambda: release_calls.append("released")),
            ):
                results = run_lane_b_pipeline(
                    model_dir=mdir,
                    spike_src=None,
                    output_dir=out_dir,
                    seed=20261204,
                    require_mps=False,
                    require_packages=False,
                    spike_module_override=_FakeSpikeModelModule(),
                )

            self.assertEqual(os.environ.get("HF_HUB_OFFLINE"), "1")
            self.assertEqual(os.environ.get("TRANSFORMERS_OFFLINE"), "1")
            self.assertTrue(results["feasibility_only"])
            self.assertFalse(results["ballet_efficacy_claimed"])
            self.assertGreaterEqual(len(release_calls), 1, "Expected MPS cleanup before FP32 reload")

            # Verify all experiments ran and artifacts exist
            for key in (
                "compatibility_probe",
                "repeatability_control",
                "O05_image_to_video",
                "O06_video_to_video",
                "O09_interleaved_query",
                "O10_O12_temporal_and_budget",
                "O02_O04_terminology_hybrid",
            ):
                self.assertIn(key, results["experiments"])
                self.assertEqual(
                    results["experiments"][key]["status"],
                    "OK",
                    f"{key} unexpected status: {results['experiments'][key]}",
                )

            # Verify O09 has all 4 arms
            o09_arms = set(results["experiments"]["O09_interleaved_query"]["arms"].keys())
            self.assertEqual(
                o09_arms,
                {"text_only", "image_only", "rrf_text_image", "interleaved_eg2"},
            )

            # Verify O10/O12 distinct SpaceBindings for 140 vs 280 tokens
            o10_o12 = results["experiments"]["O10_O12_temporal_and_budget"]
            self.assertNotEqual(
                o10_o12["space_id_140"],
                o10_o12["space_id_280"],
            )
            self.assertTrue(len(o10_o12["order_sensitivity"]) >= 3)

            # Verify ledger limits and files on disk
            ledger = json.loads((out_dir / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertLessEqual(ledger["assets_created"], 24)
            self.assertLessEqual(ledger["encoded_inputs_used"], 200)
            self.assertEqual(ledger["encoded_inputs_used"], sum(ledger["per_experiment_input_counts"].values()))
            self.assertEqual(ledger["optimizer_steps"], 0)
            self.assertEqual(ledger["checkpoints_created"], 0)
            self.assertTrue((out_dir / "preflight_receipt.json").is_file())
            self.assertTrue((out_dir / "lane_b_results.json").is_file())
            self.assertTrue((out_dir / "inference_receipts.jsonl").is_file())

    def test_per_experiment_error_catching_preserves_partial_receipts(self) -> None:
        from eg2_research.lane_b_runner import run_lane_b_pipeline

        class _FrameDropSpike:
            @staticmethod
            def load_model(model_path, device="mps", dtype="bfloat16"):
                class _M:
                    prompts = {"Retrieval-query": "task: search result | query: "}

                    def __getitem__(self, idx):
                        class _Mod:
                            @staticmethod
                            def processor(videos=None, text=None, return_tensors="pt", **kwargs):
                                return {"input_ids": np.zeros((1, 10)), "num_frames_per_video": np.array([len(videos[0])])}
                        return _Mod()

                    def encode_query(self, text, **kwargs):
                        v = np.ones(768, dtype=np.float32)
                        return v / np.linalg.norm(v)

                    def encode(self, items, **kwargs):
                        v = np.ones(768, dtype=np.float32)
                        v = v / np.linalg.norm(v)
                        return np.stack([v for _ in items], axis=0)
                return _M()

            @staticmethod
            def normalize_embedding(emb):
                v = np.asarray(emb, dtype=np.float32).reshape(-1)
                return v / np.linalg.norm(v), float(np.linalg.norm(v))

            @staticmethod
            def embed_query(model, text):
                return _FrameDropSpike.normalize_embedding(model.encode_query(text))

            @staticmethod
            def processor_receipt(model, frames, token_budget):
                if len(frames) >= 16:
                    raise RuntimeError(f"Processor retained 4 frames; input had {len(frames)}")
                return {
                    "processor_retained_frame_count": len(frames),
                    "actual_input_token_count": 140 * len(frames),
                    "input_tensor_shapes": {"input_ids": [1, 140 * len(frames)]},
                }

            @staticmethod
            def embed_video(model, frames, token_budget):
                receipt = _FrameDropSpike.processor_receipt(model, frames, token_budget)
                v = np.ones(768, dtype=np.float32)
                vec, norm = _FrameDropSpike.normalize_embedding(v)
                return vec, norm, receipt

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mdir, patched_fps = self._build_fake_model_dir(root)
            out_dir = root / "err_out"

            with mock.patch("eg2_research.eg2_local_inference.LOCAL_EG2_SNAPSHOT_FINGERPRINTS", patched_fps):
                results = run_lane_b_pipeline(
                    model_dir=mdir,
                    spike_src=None,
                    output_dir=out_dir,
                    seed=20261204,
                    require_mps=False,
                    require_packages=False,
                    spike_module_override=_FrameDropSpike(),
                )

            # Runner must NOT crash; O10/O12 error is preserved while partial results & ledger flush
            self.assertIn("O10_O12_temporal_and_budget", results["experiments"])
            self.assertEqual(
                results["experiments"]["O10_O12_temporal_and_budget"]["status"],
                "ERROR_PRESERVED",
            )
            self.assertIn(
                "Processor retained 4 frames",
                results["experiments"]["O10_O12_temporal_and_budget"]["error"],
            )
            self.assertTrue((out_dir / "resource_ledger.json").is_file())
            self.assertTrue((out_dir / "lane_b_results.json").is_file())


if __name__ == "__main__":
    unittest.main()
