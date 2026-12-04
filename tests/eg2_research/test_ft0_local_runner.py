"""TDD tests for the smallest genuine local FT0 harness (100% offline synthetic)."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import numpy as np

from eg2_research.ft0_local_runner import (
    LOCAL_EG2_SNAPSHOT_FINGERPRINTS,
    StageReceiptLedger,
    build_reload_verification_script,
    generate_synthetic_ft0_triplet_fixture,
    resolve_checkpoint_tensor_keys,
    run_local_ft0_experiment,
    run_synthetic_harness_smoke,
    select_trainable_vision_and_frozen_controls,
    verify_mnrl_batch_nondegenerate,
    verify_parameter_update_precision,
    verify_reload_integrity,
    verify_saved_tensor_expectations,
)
from eg2_research.ft0_package import FT0AuthorizationPacket, FT0Config


class TestFT0LocalRunner(unittest.TestCase):
    """Verify deterministic fixture, parameter selection, MNRL nondegeneracy, and fail-closed gates."""

    def test_snapshot_fingerprints_present_and_sanitized(self) -> None:
        self.assertEqual(
            LOCAL_EG2_SNAPSHOT_FINGERPRINTS["revision"],
            "f9972ac22e696a105c482202646979e33e4b5a1e",
        )
        self.assertEqual(
            LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["size_bytes"],
            1488915288,
        )
        self.assertEqual(
            len(LOCAL_EG2_SNAPSHOT_FINGERPRINTS["model.safetensors"]["sha256"]),
            64,
        )

    def test_synthetic_triplet_fixture_is_deterministic_and_distinct(self) -> None:
        f1 = generate_synthetic_ft0_triplet_fixture(seed=20261204)
        f2 = generate_synthetic_ft0_triplet_fixture(seed=20261204)
        self.assertEqual(f1.fixture_digest, f2.fixture_digest)
        self.assertEqual(f1.positive_rgb.shape, (224, 224, 3))
        self.assertEqual(f1.negative_rgb.shape, (224, 224, 3))
        self.assertEqual(f1.positive_rgb.dtype, np.uint8)
        self.assertEqual(f1.negative_rgb.dtype, np.uint8)
        self.assertFalse(np.array_equal(f1.positive_rgb, f1.negative_rgb))
        self.assertTrue(f1.anchor_text.strip())

    def test_select_trainable_vision_and_frozen_controls(self) -> None:
        specs = [
            ("0.auto_model.text_model.layers.0.self_attn.q_proj.weight", (64, 64), "torch.bfloat16"),
            ("0.auto_model.audio_model.layers.0.conv.weight", (32, 32), "torch.bfloat16"),
            ("0.auto_model.vision_tower.vision_model.embeddings.patch_embedding.weight", (64, 3, 14, 14), "torch.bfloat16"),
            ("0.auto_model.vision_tower.vision_model.encoder.layers.0.mlp.fc1.weight", (128, 64), "torch.bfloat16"),
            ("0.auto_model.vision_tower.vision_model.encoder.layers.1.mlp.fc2.weight", (64, 128), "torch.bfloat16"),
            ("0.auto_model.vision_tower.vision_model.post_layernorm.weight", (64,), "torch.bfloat16"),
            ("0.auto_model.multi_modal_projector.linear.weight", (64, 64), "torch.bfloat16"),
        ]
        plan = select_trainable_vision_and_frozen_controls(specs, max_trainable_tensors=2)
        self.assertEqual(len(plan.trainable_names), 2)
        for name in plan.trainable_names:
            self.assertIn("vision", name.lower())
        self.assertTrue(len(plan.frozen_control_names) >= 1)
        self.assertTrue(set(plan.trainable_names).isdisjoint(set(plan.frozen_control_names)))

        with self.assertRaises(ValueError):
            select_trainable_vision_and_frozen_controls(
                [("0.auto_model.text_model.weight", (64, 64), "torch.bfloat16")],
                max_trainable_tensors=2,
            )

        with self.assertRaises(ValueError):
            select_trainable_vision_and_frozen_controls(
                [
                    ("0.auto_model.text_model.weight", (64, 64), "torch.bfloat16"),
                    ("0.auto_model.vision_tower.big.weight", (4096, 4096), "torch.bfloat16"),
                ],
                max_trainable_tensors=2,
                max_trainable_scalars=5_000_000,
            )

    def test_mnrl_batch_size_1_requires_explicit_negative_to_be_nondegenerate(self) -> None:
        a = np.array([[1.0, 0.0, 0.0, 0.0]], dtype=np.float64)
        p = np.array([[0.8, 0.6, 0.0, 0.0]], dtype=np.float64)
        n = np.array([[0.0, 1.0, 0.0, 0.0]], dtype=np.float64)

        res = verify_mnrl_batch_nondegenerate(a, p, n, scale=20.0)
        self.assertEqual(res["sim_shape"], [1, 2])
        self.assertTrue(res["nondegenerate"])
        self.assertGreater(res["loss"], 0.0)

        with self.assertRaises(ValueError):
            verify_mnrl_batch_nondegenerate(a, p, None, scale=20.0)

    def test_verify_parameter_update_precision_detects_underflow_and_valid_update(self) -> None:
        pre = np.ones((4, 4), dtype=np.float32)
        post_same = pre.copy()
        res_underflow = verify_parameter_update_precision(pre, post_same, grad_norm=0.05)
        self.assertFalse(res_underflow["updated"])
        self.assertEqual(res_underflow["status"], "ZERO_UPDATE_POSSIBLE_PRECISION_UNDERFLOW")

        post_changed = pre - 1e-4
        res_ok = verify_parameter_update_precision(pre, post_changed, grad_norm=0.05)
        self.assertTrue(res_ok["updated"])
        self.assertGreater(res_ok["l2_diff"], 0.0)
        self.assertEqual(res_ok["status"], "PARAMETER_UPDATED")

    def test_run_local_ft0_experiment_fails_closed_before_loading_model(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "out"
            cfg = FT0Config(isolated_output_dir=str(out_dir / "ckpt"))
            auth = FT0AuthorizationPacket()
            with self.assertRaises(PermissionError):
                run_local_ft0_experiment(
                    cfg,
                    auth,
                    model_dir=Path(tmpdir) / "nonexistent_model",
                    output_dir=out_dir,
                    explicit_execution_authorized=False,
                )

    def test_run_synthetic_harness_smoke_passes_all_ft0_predicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            receipt = run_synthetic_harness_smoke(Path(tmpdir) / "smoke")
            self.assertTrue(receipt["synthetic_only"])
            self.assertFalse(receipt["real_model_executed"])
            self.assertEqual(receipt["status"], "SYNTHETIC_HARNESS_PASS")
            for key in (
                "mnrl_nondegenerate",
                "loss_finite",
                "grad_norm_finite",
                "params_updated",
                "frozen_controls_unchanged",
                "fixed_input_embedding_changed",
                "baseline_preserved",
                "roundtrip_within_atol",
            ):
                self.assertTrue(receipt["predicates"][key], f"Predicate failed: {key}")

    def test_build_reload_verification_script_compiles_and_captures_stderr(self) -> None:
        import subprocess
        import sys

        script = build_reload_verification_script(
            ckpt_dir=Path("outputs/nonexistent_ckpt"),
            trainable_names=("0.model.vision_tower.weight",),
            seed=20261204,
            device="mps",
        )
        compile(script, "<reload_test>", "exec")
        self.assertIn("\n", script)
        self.assertNotIn("; with ", script)
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertTrue(proc.stderr.strip())

    def test_stage_receipt_ledger_preserves_completed_stages_on_later_failure(self) -> None:
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            rpath = Path(tmpdir) / "ft0_local_exec_receipt.json"
            ledger = StageReceiptLedger(rpath)
            ledger.record_stage("preflight", {"model_id": "google/embeddinggemma-2"})
            ledger.record_stage("training_step", {"loss": 0.42, "grad_norms": {"w": 0.1}})
            ledger.record_failure("fresh_process_reload", "RuntimeError: simulated failure", elapsed_seconds=1.5)

            data = json.loads(rpath.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "FT0_FAIL")
            self.assertEqual(data["failed_stage"], "fresh_process_reload")
            self.assertEqual(data["stages"]["preflight"]["model_id"], "google/embeddinggemma-2")
            self.assertAlmostEqual(data["stages"]["training_step"]["loss"], 0.42)

    def test_verify_reload_integrity_detects_silent_update_loss(self) -> None:
        pre = {"w": np.zeros((2, 2), dtype=np.float64)}
        post = {"w": np.array([[1e-4, 0.0], [0.0, 0.0]], dtype=np.float64)}

        ok = verify_reload_integrity(
            pre_trainable=pre,
            post_trainable=post,
            raw_ckpt_trainable=post,
            runtime_reloaded_trainable=post,
        )
        self.assertTrue(ok["passed"])
        self.assertTrue(ok["raw_fp32_exact"])
        self.assertTrue(ok["runtime_nonzero_vs_baseline"])

        silent_runtime_loss = verify_reload_integrity(
            pre_trainable=pre,
            post_trainable=post,
            raw_ckpt_trainable=post,
            runtime_reloaded_trainable=pre,
        )
        self.assertFalse(silent_runtime_loss["passed"])
        self.assertTrue(
            any(f.startswith("SILENT_UPDATE_LOSS_ON_RUNTIME_RELOAD") for f in silent_runtime_loss["failures"])
        )

        raw_mismatch = verify_reload_integrity(
            pre_trainable=pre,
            post_trainable=post,
            raw_ckpt_trainable=pre,
            runtime_reloaded_trainable=post,
        )
        self.assertFalse(raw_mismatch["passed"])
        self.assertTrue(
            any(f.startswith("RAW_CHECKPOINT_PARAM_MISMATCH") for f in raw_mismatch["failures"])
        )

    def test_resolve_checkpoint_tensor_keys_exact_and_wrapper_prefixes(self) -> None:
        ckpt_keys = {
            "embed_vision.embedding_projection.weight",
            "vision_tower.encoder.layers.15.mlp.down_proj.linear.weight",
        }
        mapping_prefixed = resolve_checkpoint_tensor_keys(
            [
                "0.model.embed_vision.embedding_projection.weight",
                "0.model.vision_tower.encoder.layers.15.mlp.down_proj.linear.weight",
            ],
            ckpt_keys,
        )
        self.assertEqual(
            mapping_prefixed,
            {
                "0.model.embed_vision.embedding_projection.weight": "embed_vision.embedding_projection.weight",
                "0.model.vision_tower.encoder.layers.15.mlp.down_proj.linear.weight": "vision_tower.encoder.layers.15.mlp.down_proj.linear.weight",
            },
        )
        mapping_native = resolve_checkpoint_tensor_keys(
            ["embed_vision.embedding_projection.weight"], ckpt_keys
        )
        self.assertEqual(
            mapping_native,
            {"embed_vision.embedding_projection.weight": "embed_vision.embedding_projection.weight"},
        )

    def test_resolve_checkpoint_tensor_keys_fails_closed_on_empty_missing_ambiguous_collision(self) -> None:
        with self.assertRaisesRegex(ValueError, "KEY_RESOLUTION_FAILED:EMPTY_RUNTIME_NAMES"):
            resolve_checkpoint_tensor_keys([], {"a.weight"})

        with self.assertRaisesRegex(ValueError, "KEY_RESOLUTION_FAILED:MISSING_KEY"):
            resolve_checkpoint_tensor_keys(["0.model.missing.weight"], {"other.weight"})

        # Arbitrary unknown prefix must NOT be stripped
        with self.assertRaisesRegex(ValueError, "KEY_RESOLUTION_FAILED:MISSING_KEY"):
            resolve_checkpoint_tensor_keys(["custom_prefix.a.weight"], {"a.weight"})

        # Ambiguous: both exact and stripped exist
        with self.assertRaisesRegex(ValueError, "KEY_RESOLUTION_FAILED:AMBIGUOUS_KEY"):
            resolve_checkpoint_tensor_keys(
                ["0.model.a.weight"], {"0.model.a.weight", "a.weight"}
            )

        # Collision: two runtime names map to same checkpoint key
        with self.assertRaisesRegex(ValueError, "KEY_RESOLUTION_FAILED:KEY_COLLISION"):
            resolve_checkpoint_tensor_keys(
                ["0.model.a.weight", "a.weight"], {"a.weight"}
            )

    def test_verify_saved_tensor_expectations_distinguishes_key_vs_integrity_errors(self) -> None:
        import hashlib

        arr = np.ones((2, 2), dtype=np.float32)
        sha = hashlib.sha256(arr.astype(np.float64).tobytes()).hexdigest()
        expectations = {
            "0.model.w": {"shape": [2, 2], "dtype": "torch.float32", "sha256": sha}
        }
        ok = verify_saved_tensor_expectations(
            resolved_mapping={"0.model.w": "w"},
            saved_tensors={"w": (arr, "torch.float32")},
            expectations=expectations,
        )
        self.assertTrue(ok["passed"])

        bad_dtype = verify_saved_tensor_expectations(
            resolved_mapping={"0.model.w": "w"},
            saved_tensors={"w": (arr, "torch.bfloat16")},
            expectations=expectations,
        )
        self.assertFalse(bad_dtype["passed"])
        self.assertTrue(any(f.startswith("TENSOR_INTEGRITY_MISMATCH:DTYPE") for f in bad_dtype["failures"]))

        bad_shape = verify_saved_tensor_expectations(
            resolved_mapping={"0.model.w": "w"},
            saved_tensors={"w": (np.ones((4,), dtype=np.float32), "torch.float32")},
            expectations=expectations,
        )
        self.assertFalse(bad_shape["passed"])
        self.assertTrue(any(f.startswith("TENSOR_INTEGRITY_MISMATCH:SHAPE") for f in bad_shape["failures"]))

        bad_sha = verify_saved_tensor_expectations(
            resolved_mapping={"0.model.w": "w"},
            saved_tensors={"w": (np.zeros((2, 2), dtype=np.float32), "torch.float32")},
            expectations=expectations,
        )
        self.assertFalse(bad_sha["passed"])
        self.assertTrue(any(f.startswith("TENSOR_INTEGRITY_MISMATCH:SHA256") for f in bad_sha["failures"]))


if __name__ == "__main__":
    unittest.main()
