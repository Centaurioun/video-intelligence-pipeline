"""TDD tests for the smallest genuine local FT0 harness (100% offline synthetic)."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import numpy as np

from eg2_research.ft0_local_runner import (
    LOCAL_EG2_SNAPSHOT_FINGERPRINTS,
    generate_synthetic_ft0_triplet_fixture,
    run_local_ft0_experiment,
    run_synthetic_harness_smoke,
    select_trainable_vision_and_frozen_controls,
    verify_mnrl_batch_nondegenerate,
    verify_parameter_update_precision,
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


if __name__ == "__main__":
    unittest.main()
