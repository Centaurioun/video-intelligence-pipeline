"""Acceptance tests for FT0 config, authorization gate, MNRL batching, and dry-run receipts."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
)
from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    check_authorization_gate,
    run_ft0_dry_run,
    validate_mnrl_batches,
)


def _sample(sample_id: str, idx: int) -> SampleRecord:
    return SampleRecord(
        sample_id=sample_id,
        source_id=f"src-{idx}",
        source_revision_sha256=f"{idx:064x}",
        group_id=f"grp-{idx}",
        performer_group_id=f"perf-{idx}",
        session_id=f"sess-{idx}",
        derived_from_asset_id=None,
        modality="image",
        temporal=None,
        rights=RightsRecord(
            rights_cleared=True,
            training_cleared=True,
            cloud_transfer_cleared=False,
            minors_excluded=True,
            license_or_grant_ref="synthetic-fixture",
            pii_redacted=True,
        ),
        synthetic_only=True,
    )


def _make_dry_run_bundle() -> DatasetBundle:
    samples = (
        _sample("smp-tr-1", 1),
        _sample("smp-tr-2", 2),
        _sample("smp-tr-3", 3),
        _sample("smp-tr-4", 4),
        _sample("smp-va-1", 5),
        _sample("smp-te-1", 6),
    )
    splits = {
        "smp-tr-1": "train",
        "smp-tr-2": "train",
        "smp-tr-3": "train",
        "smp-tr-4": "train",
        "smp-va-1": "val",
        "smp-te-1": "test",
    }
    concepts = (
        ConceptSpec("C01", "arabesque", "static_pose", "Arabesque", ("arabesk",), "leg", ("attitude",)),
        ConceptSpec("C02", "attitude", "static_pose", "Attitude", ("atitüd",), "bent leg", ("arabesque",)),
    )
    queries = (QuerySpec("q-1", "arabesque", "FR", "C01", "image", True, True),)
    judgments = (JudgmentRecord("q-1", "smp-te-1", "rev-1", "STRICT", 3, None, "SYNTHETIC_FIXTURE", "v1", True),)
    triplets = (
        TripletRecord("t-1", "arabesque", "C01", "smp-tr-1", "smp-tr-2", "train", "hard_neg"),
        TripletRecord("t-2", "attitude", "C02", "smp-tr-3", "smp-tr-4", "train", "hard_neg"),
    )
    return DatasetBundle(
        bundle_id="ft0-dry-run-bundle",
        samples=samples,
        concepts=concepts,
        queries=queries,
        judgments=judgments,
        triplets=triplets,
        split_by_sample_id=splits,
        synthetic_only=True,
        human_gold_accepted=False,
    )


class TestFT0ConfigAndGates(unittest.TestCase):
    """Verify FT0 configuration guards, fail-closed authorization gate, and MNRL batching."""

    def test_ft0_config_rejects_fp16_hub_report_to_and_unplanned_audio_strip(self) -> None:
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", fp16=True)

        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", push_to_hub=True)

        for tracker in ("wandb", "tensorboard", "mlflow"):
            with self.assertRaises(ValueError):
                FT0Config(isolated_output_dir="/tmp/out", report_to=tracker)

        with self.assertRaises(ValueError):
            FT0Config(
                isolated_output_dir="/tmp/out",
                preserve_all_modalities=True,
                audio_config_stripped=True,
                base_encoder_restoration_plan=None,
            )

        ok_restored = FT0Config(
            isolated_output_dir="/tmp/out",
            preserve_all_modalities=True,
            audio_config_stripped=True,
            base_encoder_restoration_plan="Reload base audio tower weights from pinned snapshot before M4",
        )
        self.assertTrue(ok_restored.bf16)
        self.assertFalse(ok_restored.fp16)

    def test_authorization_gate_fails_closed_with_explicit_blockers(self) -> None:
        cfg = FT0Config(isolated_output_dir="/tmp/out")
        auth_default = FT0AuthorizationPacket()
        gate = check_authorization_gate(cfg, auth_default)
        self.assertEqual(gate.status, "BLOCKED")
        self.assertFalse(gate.authorized)
        joined = " ".join(gate.blockers)
        self.assertIn("model_download_authorized", joined)
        self.assertIn("cloud_transfer_authorized", joined)
        self.assertIn("r3_1_docs_reconciled", joined)
        self.assertIn("r3_1_decision_package_sha256", joined)
        self.assertIn("r3_1_ft0_checklist_sha256", joined)

        # Fully authorized packet passes ONLY when every flag, SHA, CU cap, and stop condition is satisfied
        auth_full = FT0AuthorizationPacket(
            model_download_authorized=True,
            model_revision_pinned="rev-pinned-001",
            processor_revision_pinned="proc-pinned-001",
            weights_license_verified=True,
            environment_verified=True,
            dependencies_locked=True,
            dataset_rights_cleared=True,
            cloud_transfer_authorized=True,
            training_inputs_digest="1" * 64,
            training_inputs_summary="4 cleared synthetic-like rows",
            split_frozen_digest="2" * 64,
            trainable_parameters_spec="image_encoder.*",
            frozen_control_parameters_spec="text_encoder.*,audio_encoder.*",
            compute_budget_authorized=True,
            accelerator_type="NVIDIA_L4_BF16",
            max_cu_cap=10.0,
            local_execution_root="outputs/eg2_research/ft0_exec",
            checkpoint_destination_isolated=True,
            retention_deletion_policy_ref="r3.1-retention-90d",
            disclosure_boundary_ref="r3.1-local-only-no-media",
            gradient_smoke_passed_on_dry_run=True,
            egress_disabled_verified=True,
            stop_conditions=("loss_nan_abort", "val_mrr_regression_stop"),
            r3_1_docs_reconciled=True,
            r3_1_decision_package_sha256="3" * 64,
            r3_1_ft0_checklist_sha256="4" * 64,
        )
        gate_ok = check_authorization_gate(cfg, auth_full)
        self.assertEqual(gate_ok.status, "AUTHORIZED")
        self.assertTrue(gate_ok.authorized)
        self.assertEqual(gate_ok.blockers, ())

        # LOCAL_MPS with max_cu_cap=0.0 is also authorized
        from dataclasses import replace as _dc_replace
        auth_local = _dc_replace(
            auth_full,
            accelerator_type="LOCAL_MPS",
            max_cu_cap=0.0,
            cloud_transfer_authorized=False,
        )
        gate_local = check_authorization_gate(cfg, auth_local)
        self.assertEqual(gate_local.status, "AUTHORIZED")
        self.assertTrue(gate_local.authorized)

    def test_r3_1_ft0_caps_and_new_gate_blockers(self) -> None:
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", max_examples=0)
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", max_wall_clock_seconds=0.0)
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", max_output_bytes=0)
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", max_checkpoint_count=0)
        with self.assertRaises(ValueError):
            FT0Config(isolated_output_dir="/tmp/out", roundtrip_atol=0.0)

        cfg_two_steps = FT0Config(isolated_output_dir="/tmp/out", max_optimizer_steps=2)
        gate_two = check_authorization_gate(cfg_two_steps, FT0AuthorizationPacket())
        self.assertEqual(gate_two.status, "BLOCKED")
        self.assertIn("FT0_MAX_OPTIMIZER_STEPS_EXCEEDS_ONE", gate_two.blockers)

        gate_default = check_authorization_gate(FT0Config(isolated_output_dir="/tmp/out"), FT0AuthorizationPacket())
        joined = " ".join(gate_default.blockers)
        for expected in (
            "weights_license_verified",
            "MISSING_PROCESSOR_REVISION_PINNED",
            "MISSING_FROZEN_CONTROL_PARAMETERS_SPEC",
            "MISSING_LOCAL_EXECUTION_ROOT",
            "MISSING_RETENTION_DELETION_POLICY_REF",
            "MISSING_DISCLOSURE_BOUNDARY_REF",
        ):
            self.assertIn(expected, joined)

    def test_ft0_dry_run_rejects_non_image_sample_and_verifies_frozen_controls(self) -> None:
        from eg2_research.provenance import TemporalCoordinate

        base_bundle = _make_dry_run_bundle()
        video_sample = SampleRecord(
            sample_id="smp-tr-vid",
            source_id="src-99",
            source_revision_sha256="9" * 64,
            group_id="grp-99",
            performer_group_id="perf-99",
            session_id="sess-99",
            derived_from_asset_id=None,
            modality="video",
            temporal=TemporalCoordinate(0, 1, 30, 0, 30, (0, 15)),
            rights=base_bundle.samples[0].rights,
            synthetic_only=True,
        )
        bad_bundle = DatasetBundle(
            bundle_id="ft0-bad-video",
            samples=base_bundle.samples + (video_sample,),
            concepts=base_bundle.concepts,
            queries=base_bundle.queries,
            judgments=base_bundle.judgments,
            triplets=base_bundle.triplets
            + (TripletRecord("t-vid", "arabesque", "C01", "smp-tr-vid", "smp-tr-2", "train", "hard_neg"),),
            split_by_sample_id={**base_bundle.split_by_sample_id, "smp-tr-vid": "train"},
            synthetic_only=True,
            human_gold_accepted=False,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            with self.assertRaises(ValueError):
                run_ft0_dry_run(bad_bundle, FT0Config(isolated_output_dir=str(out_dir / "ckpt")), FT0AuthorizationPacket(), out_dir)

            receipt = run_ft0_dry_run(
                base_bundle,
                FT0Config(isolated_output_dir=str(out_dir / "ckpt")),
                FT0AuthorizationPacket(),
                out_dir,
            )
            for key in (
                "frozen_controls_unchanged",
                "baseline_preserved",
                "post_step_output_finite",
                "post_step_output_changed",
                "roundtrip_within_atol",
            ):
                self.assertTrue(receipt.synthetic_smoke_checks[key], f"Missing/false smoke check: {key}")

    def test_mnrl_batches_reject_duplicate_concept_id_in_batch_gt_1(self) -> None:
        t1 = TripletRecord("t-1", "arabesque", "C01", "smp-tr-1", "smp-tr-2", "train", "hard_neg")
        t2 = TripletRecord("t-2", "arabesque 2", "C01", "smp-tr-3", "smp-tr-4", "train", "hard_neg")
        t3 = TripletRecord("t-3", "attitude", "C02", "smp-tr-1", "smp-tr-3", "train", "hard_neg")

        with self.assertRaises(ValueError):
            validate_mnrl_batches([t1, t2], batch_size=2)

        batches_ok = validate_mnrl_batches([t1, t3], batch_size=2)
        self.assertEqual(len(batches_ok), 1)
        self.assertEqual(len(batches_ok[0]), 2)

        batches_bs1 = validate_mnrl_batches([t1, t2], batch_size=1)
        self.assertEqual(len(batches_bs1), 2)

    def test_run_ft0_dry_run_emits_receipt_and_authorization_request_offline(self) -> None:
        bundle = _make_dry_run_bundle()
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            cfg = FT0Config(isolated_output_dir=str(out_dir / "checkpoints"))
            auth = FT0AuthorizationPacket()
            receipt = run_ft0_dry_run(bundle, cfg, auth, out_dir)

            self.assertEqual(receipt.execution_status, "SYNTHETIC_DRY_RUN")
            self.assertTrue(receipt.synthetic_only)
            self.assertIsNone(receipt.evidence_class)
            self.assertFalse(receipt.real_model_executed)
            for key in (
                "loss_finite",
                "grad_norm_finite",
                "params_updated",
                "checkpoint_roundtrip_exact",
            ):
                self.assertTrue(receipt.synthetic_smoke_checks[key], f"Smoke check failed: {key}")

            receipt_file = out_dir / "ft0_dry_run_receipt.json"
            request_file = out_dir / "ft0_authorization_request.md"
            self.assertTrue(receipt_file.is_file())
            self.assertTrue(request_file.is_file())

            payload = json.loads(receipt_file.read_text(encoding="utf-8"))
            self.assertTrue(payload["synthetic_only"])
            self.assertEqual(payload["execution_status"], "SYNTHETIC_DRY_RUN")
            self.assertIsNone(payload["evidence_class"])
            self.assertFalse(payload["real_model_executed"])
            self.assertEqual(payload["authorization_gate"]["status"], "BLOCKED")

            req_md = request_file.read_text(encoding="utf-8")
            self.assertIn("R3.1", req_md)
            self.assertIn("BLOCKED", req_md)


if __name__ == "__main__":
    unittest.main()
