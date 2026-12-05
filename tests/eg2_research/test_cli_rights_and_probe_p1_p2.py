"""Offline TDD tests for cli._parse_rights, eg2_local_inference P1/P2 instrumentation,
and Probe P1/P2 fixtures + mocked runner.

Runs 100% offline on system python3 without real EG2 weights, torch, transformers,
PIL, cv2, or network egress.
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

from eg2_research.cli import _parse_rights, load_dataset_bundle_json, main as cli_main
from eg2_research.contracts import validate_dataset_bundle
from eg2_research.eg2_local_inference import (
    CeilingExceededError,
    EG2LocalInferenceClient,
    LaneBResourceGuard,
    PreflightError,
)
from eg2_research.provenance import hash_ordered_frames


REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_real_bundle_dict(
    *,
    derived_artifact_cleared: object = True,
    retention_deletion_ref: object = "RETENTION-POLICY-V1",
    include_derived_key: bool = True,
    include_retention_key: bool = True,
    uncertainty: object = "low",
    adjudication_ref: object = "ADJ-2026-001",
    include_judgment_opt_keys: bool = True,
) -> dict:
    rights: dict[str, object] = {
        "rights_cleared": True,
        "training_cleared": True,
        "cloud_transfer_cleared": False,
        "minors_excluded": True,
        "license_or_grant_ref": "grant-stage1a-2026",
        "pii_redacted": True,
    }
    if include_derived_key:
        rights["derived_artifact_cleared"] = derived_artifact_cleared
    if include_retention_key:
        rights["retention_deletion_ref"] = retention_deletion_ref

    samples = []
    split_by_sample_id = {}
    for split, idx in (("train", 1), ("val", 2), ("test", 3)):
        sid = f"smp-{split}-{idx}"
        samples.append(
            {
                "sample_id": sid,
                "source_id": f"src-{idx}",
                "source_revision_sha256": str(idx) * 64,
                "group_id": f"grp-{idx}",
                "performer_group_id": f"perf-{idx}",
                "session_id": f"sess-{idx}",
                "derived_from_asset_id": None,
                "modality": "image",
                "temporal": None,
                "rights": dict(rights),
                "synthetic_only": False,
            }
        )
        split_by_sample_id[sid] = split

    judgment: dict[str, object] = {
        "query_id": "q-1",
        "sample_id": "smp-test-3",
        "reviewer_id": "rev-a",
        "relevance_state": "STRICT",
        "grade": 3,
        "evidence_class": "VISUALLY_OBSERVED",
        "evidence_status": "OBSERVED",
        "rubric_version": "v1",
        "synthetic_only": False,
    }
    if include_judgment_opt_keys:
        judgment["uncertainty"] = uncertainty
        judgment["adjudication_ref"] = adjudication_ref

    return {
        "bundle_id": "real-stage1a-test-bundle",
        "samples": samples,
        "concepts": [
            {
                "concept_id": "arabesque",
                "canonical_fr": "arabesque",
                "family": "static_pose",
                "en_description": "arabesque pose",
                "tr_aliases": ["arabesk"],
                "required_visible_evidence": "extended rear leg",
                "hard_negatives": ["attitude_derriere"],
            }
        ],
        "queries": [
            {
                "query_id": "q-1",
                "text": "arabesque",
                "language": "FR",
                "concept_id": "arabesque",
                "modality": "image",
                "judged_pool_complete": True,
                "has_positive": True,
            }
        ],
        "judgments": [judgment],
        "triplets": [],
        "split_by_sample_id": split_by_sample_id,
        "synthetic_only": False,
        "human_gold_accepted": True,
    }


class TestImportAndPathHygiene(unittest.TestCase):
    """Verify stdlib+NumPy-only top-level imports and zero user-home path literals."""

    def test_probe_modules_import_without_heavy_packages_on_system_python(self) -> None:
        code = (
            "import sys; "
            "import eg2_research.cli; "
            "import eg2_research.eg2_local_inference; "
            "import eg2_research.probe_p1_p2_fixtures; "
            "import eg2_research.probe_p1_p2_runner; "
            "heavy = [m for m in ('torch','transformers','sentence_transformers','PIL','cv2','mediapipe','vip_embed_spike') if m in sys.modules]; "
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

    def test_zero_hardcoded_users_path_literals_in_m1_files(self) -> None:
        targets = (
            REPO_ROOT / "experiments" / "eg2_research" / "cli.py",
            REPO_ROOT / "experiments" / "eg2_research" / "eg2_local_inference.py",
            REPO_ROOT / "experiments" / "eg2_research" / "probe_p1_p2_fixtures.py",
            REPO_ROOT / "experiments" / "eg2_research" / "probe_p1_p2_runner.py",
            REPO_ROOT / "tests" / "eg2_research" / "test_cli_rights_and_probe_p1_p2.py",
        )
        forbidden = "/" + "Users/"
        for path in targets:
            self.assertTrue(path.is_file(), f"Missing M1 owned file: {path}")
            self.assertNotIn(
                forbidden,
                path.read_text(encoding="utf-8"),
                f"Forbidden hardcoded user path literal found in {path}",
            )


class TestCLIRightsAndJudgmentIngestion(unittest.TestCase):
    """TDD tests for cli._parse_rights and JudgmentRecord optional fields."""

    def test_parse_rights_preserves_legacy_omitted_optional_fields(self) -> None:
        raw = {
            "rights_cleared": True,
            "training_cleared": False,
            "cloud_transfer_cleared": False,
            "minors_excluded": True,
            "license_or_grant_ref": "synthetic-grant",
            "pii_redacted": True,
        }
        rec = _parse_rights(raw)
        self.assertIsNone(rec.derived_artifact_cleared)
        self.assertIsNone(rec.retention_deletion_ref)

    def test_parse_rights_accepts_none_optional_fields(self) -> None:
        raw = {
            "rights_cleared": True,
            "training_cleared": False,
            "cloud_transfer_cleared": False,
            "minors_excluded": True,
            "license_or_grant_ref": "synthetic-grant",
            "pii_redacted": True,
            "derived_artifact_cleared": None,
            "retention_deletion_ref": None,
        }
        rec = _parse_rights(raw)
        self.assertIsNone(rec.derived_artifact_cleared)
        self.assertIsNone(rec.retention_deletion_ref)

    def test_parse_rights_rejects_invalid_types_and_blank_retention_ref(self) -> None:
        base = {
            "rights_cleared": True,
            "training_cleared": True,
            "cloud_transfer_cleared": False,
            "minors_excluded": True,
            "license_or_grant_ref": "grant-1",
            "pii_redacted": True,
        }
        for bad_bool in ("true", 1, 0, "yes"):
            with self.assertRaises(ValueError):
                _parse_rights({**base, "derived_artifact_cleared": bad_bool})
        for bad_str in ("", "   ", "\t\n", 123, True):
            with self.assertRaises(ValueError):
                _parse_rights({**base, "retention_deletion_ref": bad_str})

    def test_real_bundle_roundtrip_and_cli_validate_dataset(self) -> None:
        payload = _make_real_bundle_dict()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            bpath = tmp / "real_bundle.json"
            opath = tmp / "report.json"
            bpath.write_text(json.dumps(payload), encoding="utf-8")

            bundle = load_dataset_bundle_json(bpath)
            self.assertTrue(bundle.samples[0].rights.derived_artifact_cleared)
            self.assertEqual(bundle.samples[0].rights.retention_deletion_ref, "RETENTION-POLICY-V1")
            self.assertEqual(bundle.judgments[0].uncertainty, "low")
            self.assertEqual(bundle.judgments[0].adjudication_ref, "ADJ-2026-001")

            rep = validate_dataset_bundle(bundle, require_training_rights=True)
            self.assertTrue(rep.valid, msg=f"Unexpected errors: {rep.errors}")

            rc = cli_main(
                [
                    "validate-dataset",
                    "--bundle",
                    str(bpath),
                    "--require-training-rights",
                    "--output",
                    str(opath),
                ]
            )
            self.assertEqual(rc, 0)
            rep_json = json.loads(opath.read_text(encoding="utf-8"))
            self.assertTrue(rep_json["valid"])

    def test_real_bundle_fails_closed_when_derived_false_or_retention_omitted(self) -> None:
        for kwargs in (
            {"derived_artifact_cleared": False},
            {"include_derived_key": False},
            {"include_retention_key": False},
            {"retention_deletion_ref": None},
        ):
            payload = _make_real_bundle_dict(**kwargs)
            with tempfile.TemporaryDirectory() as tmpdir:
                bpath = Path(tmpdir) / "bad_real.json"
                bpath.write_text(json.dumps(payload), encoding="utf-8")
                bundle = load_dataset_bundle_json(bpath)
                rep = validate_dataset_bundle(bundle, require_training_rights=True)
                self.assertFalse(rep.valid)

    def test_judgment_optional_fields_default_to_none_when_omitted(self) -> None:
        payload = _make_real_bundle_dict(include_judgment_opt_keys=False)
        with tempfile.TemporaryDirectory() as tmpdir:
            bpath = Path(tmpdir) / "bundle.json"
            bpath.write_text(json.dumps(payload), encoding="utf-8")
            bundle = load_dataset_bundle_json(bpath)
            self.assertIsNone(bundle.judgments[0].uncertainty)
            self.assertIsNone(bundle.judgments[0].adjudication_ref)


class _FakePreprocessTensor:
    def __init__(self, data: np.ndarray) -> None:
        self._data = np.asarray(data)
        self.shape = self._data.shape

    def detach(self):
        return self

    def cpu(self):
        return self

    def tolist(self):
        return self._data.tolist()

    def sum(self):
        return self

    def item(self):
        return int(self._data.shape[0])


class _FakeConfigWithTextConfig:
    def __init__(self) -> None:
        self.image_token_id = 258880
        self.boi_token_id = 255999
        self.eoi_token_id = 258882
        self.video_token_id = 258884
        self.audio_token_id = 258881
        self.text_config = type(
            "_TextCfg",
            (),
            {"bos_token_id": 2, "eos_token_id": 1, "pad_token_id": 0},
        )()


class _FakeTokenizer:
    all_special_ids = [0, 1, 2, 255999, 258880, 258881, 258882, 258884]
    bos_token_id = 2
    eos_token_id = 1
    pad_token_id = 0


class _FakeProcessor:
    def __call__(self, videos=None, text=None, return_tensors="pt", **kwargs):
        n_frames = len(videos[0]) if videos else 0
        tok = int(kwargs.get("max_soft_tokens", 140)) * max(1, n_frames)
        return {
            "input_ids": _FakePreprocessTensor(np.full((1, tok), 258884, dtype=np.int64)),
            "num_frames_per_video": _FakePreprocessTensor(np.ones((n_frames,), dtype=np.int64)),
        }


class _InstrumentedModel:
    def __init__(self, *, fail_on_preprocess: bool = False, events: list[str] | None = None) -> None:
        self.prompts = {
            "Retrieval-query": "task: search result | query: ",
            "query": "task: search result | query: ",
        }
        self.fail_on_preprocess = fail_on_preprocess
        self.calls: list[tuple[str, dict]] = []
        self.events = events if events is not None else []
        self._mod0 = type(
            "_Mod0",
            (),
            {
                "auto_model": type("_AutoModel", (), {"config": _FakeConfigWithTextConfig()})(),
                "tokenizer": _FakeTokenizer(),
                "processor": _FakeProcessor(),
            },
        )()

    def __getitem__(self, idx: int):
        if idx != 0:
            raise IndexError(idx)
        return self._mod0

    def preprocess(self, inputs, prompt=None, **kwargs):
        self.calls.append(("preprocess", {"inputs": inputs, "prompt": prompt, "kwargs": dict(kwargs)}))
        if self.fail_on_preprocess:
            raise RuntimeError("SIMULATED_PREPROCESS_CRASH")
        item = inputs[0]
        ids = [2]  # bos
        if prompt:
            ids.extend([101, 102, 103])
        if isinstance(item, dict) and "video" in item:
            n_f = len(item["video"])
            ids.extend([258884] * (140 * n_f))
        elif isinstance(item, dict) and "image" in item:
            ids.append(255999)  # boi
            ids.extend([258880] * 280)
            ids.append(258882)  # eoi
        text_val = item.get("text", "") if isinstance(item, dict) else (item if isinstance(item, str) else "")
        if text_val and "<|image|>" not in text_val:
            ids.extend([201 + i for i in range(max(1, len(text_val.split())))])
        elif text_val:
            cleaned = text_val.replace("<|image|>", "").strip()
            if cleaned:
                ids.extend([301 + i for i in range(len(cleaned.split()))])
        ids.append(1)  # eos
        return {
            "input_ids": _FakePreprocessTensor(np.asarray([ids], dtype=np.int64)),
            "attention_mask": _FakePreprocessTensor(np.ones((1, len(ids)), dtype=np.int64)),
        }

    def _vec_for_tag(self, tag: str) -> np.ndarray:
        h = hashlib.sha256(tag.encode("utf-8")).digest()
        rng = np.random.default_rng(int.from_bytes(h[:8], "big"))
        v = rng.normal(0.0, 1.0, size=768).astype(np.float32)
        return v / np.linalg.norm(v)

    def encode_query(self, text, prompt_name=None, **kwargs):
        self.calls.append(("encode_query", {"text": text, "prompt_name": prompt_name, "kwargs": dict(kwargs)}))
        return self._vec_for_tag(f"eq:{prompt_name}:{text}")

    def encode(self, items, prompt_name=None, processing_kwargs=None, **kwargs):
        self.calls.append(("encode", {"items": items, "prompt_name": prompt_name, "kwargs": dict(kwargs)}))
        out = []
        for it in items:
            if isinstance(it, dict) and "video" in it:
                frames = it["video"]
                mean_val = float(np.mean(frames[0]))
                fhash = hash_ordered_frames(frames)[:12]
                tag = f"vid:n={len(frames)}:m={mean_val:.2f}:{fhash}"
            elif isinstance(it, dict) and "text" in it and "image" in it:
                arr = np.asarray(it["image"])
                tag = f"int:{prompt_name}:{it['text']}:{float(np.mean(arr)):.2f}:{arr.shape}"
            elif isinstance(it, dict) and "image" in it:
                arr = np.asarray(it["image"])
                tag = f"img:{prompt_name}:{float(np.mean(arr)):.2f}:{arr.shape}"
            else:
                tag = f"txt:{prompt_name}:{it}"
            out.append(self._vec_for_tag(tag))
        return np.stack(out, axis=0)


class _InstrumentedSpike:
    def __init__(self, events: list[str] | None = None, roi_manifest_path: Path | None = None) -> None:
        self.events = events if events is not None else []
        self.roi_manifest_path = roi_manifest_path
        self.models: list[_InstrumentedModel] = []

    def load_model(self, model_path, device="mps", dtype="bfloat16"):
        if self.roi_manifest_path is not None and self.roi_manifest_path.is_file():
            self.events.append("load_after_roi_manifest")
        else:
            self.events.append("load_before_roi_manifest")
        m = _InstrumentedModel(events=self.events)
        self.models.append(m)
        return m

    @staticmethod
    def normalize_embedding(emb):
        arr = np.asarray(emb, dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(arr))
        return arr / norm, norm

    @staticmethod
    def embed_query(model, text):
        raw = model.encode_query(text, prompt_name="Retrieval-query")
        return _InstrumentedSpike.normalize_embedding(raw)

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
        return {
            "processor_retained_frame_count": retained,
            "actual_input_token_count": int(batch["input_ids"].shape[-1]),
            "input_tensor_shapes": {k: list(v.shape) for k, v in batch.items() if hasattr(v, "shape")},
        }

    @staticmethod
    def embed_video(model, frames, token_budget):
        receipt = _InstrumentedSpike.processor_receipt(model, frames, token_budget)
        opts = {
            "do_sample_frames": False,
            "max_frames": len(frames),
            "max_soft_tokens": token_budget,
            "add_timestamps": False,
        }
        raw = model.encode([{"video": frames}], processing_kwargs={"video": opts})[0]
        vec, norm = _InstrumentedSpike.normalize_embedding(raw)
        return vec, norm, receipt


class TestEG2LocalInferenceP1P2Extensions(unittest.TestCase):
    """TDD tests for per-phase resource guard, prompt_name=None routing, and preprocess receipts."""

    def test_per_phase_and_combined_caps_persist_across_restarts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            # 1. Valid P1 -> restart -> P2 accumulation up to combined 68
            out_ok = root / "ok"
            g1 = LaneBResourceGuard(
                out_ok,
                max_assets=24,
                max_encoded_inputs=68,
                max_mps_seconds=240.0,
                phase_input_caps={"P1": 36, "P2": 32},
                phase_mps_caps={"P1": 120.0, "P2": 120.0},
            )
            g1.reserve_inputs(36, experiment_id="p1_run", phase_id="P1")
            g1.record_mps_elapsed(50.0, experiment_id="p1_run", phase_id="P1")
            with self.assertRaises(CeilingExceededError):
                g1.reserve_inputs(1, experiment_id="p1_over", phase_id="P1")

            g2 = LaneBResourceGuard(
                out_ok,
                max_assets=24,
                max_encoded_inputs=68,
                max_mps_seconds=240.0,
                phase_input_caps={"P1": 36, "P2": 32},
                phase_mps_caps={"P1": 120.0, "P2": 120.0},
            )
            self.assertEqual(g2.per_phase_input_counts["P1"], 36)
            self.assertAlmostEqual(g2.per_phase_mps_seconds["P1"], 50.0, places=4)
            g2.reserve_inputs(32, experiment_id="p2_run", phase_id="P2")
            self.assertEqual(g2.encoded_inputs_used, 68)
            with self.assertRaises(CeilingExceededError):
                g2.reserve_inputs(1, experiment_id="p2_over", phase_id="P2")

            ledger = json.loads((out_ok / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(ledger["per_phase_input_counts"], {"P1": 36, "P2": 32})
            self.assertEqual(ledger["phase_input_caps"], {"P1": 36, "P2": 32})

            # 2. MPS phase overrun persists to disk and keeps failing closed on restart
            out_over = root / "over"
            g_over = LaneBResourceGuard(
                out_over,
                max_assets=24,
                max_encoded_inputs=68,
                max_mps_seconds=240.0,
                phase_input_caps={"P1": 36},
                phase_mps_caps={"P1": 120.0},
            )
            with self.assertRaises(CeilingExceededError):
                g_over.record_mps_elapsed(120.5, experiment_id="p1_over_time", phase_id="P1")
            with self.assertRaises(CeilingExceededError):
                LaneBResourceGuard(
                    out_over,
                    max_assets=24,
                    max_encoded_inputs=68,
                    max_mps_seconds=240.0,
                    phase_input_caps={"P1": 36},
                    phase_mps_caps={"P1": 120.0},
                )

    def test_prompt_name_none_uses_model_encode_never_encode_query(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            guard = LaneBResourceGuard(out_dir, max_encoded_inputs=68, max_mps_seconds=240.0)
            model = _InstrumentedModel()
            client = EG2LocalInferenceClient(
                model_dir=out_dir / "unused",
                guard=guard,
                model_override=model,
                spike_module_override=_InstrumentedSpike(),
                receipts_path=out_dir / "receipts.jsonl",
            )
            res_none = client.encode_text_queries(
                ["bright studio background"],
                asset_ids=["q_none"],
                experiment_id="p1_text_none",
                space_id="0" * 64,
                prompt_name=None,
                capture_processor_receipt=True,
                phase_id="P1",
            )
            self.assertEqual(len(res_none), 1)
            self.assertIsNone(res_none[0].resolved_prompt_text)
            self.assertEqual(res_none[0].image_soft_token_count, 0)
            self.assertGreater(res_none[0].non_special_text_token_count, 0)
            self.assertTrue(res_none[0].input_ids_sha256)
            self.assertEqual([c for c in model.calls if c[0] == "encode_query"], [])
            encode_calls = [c for c in model.calls if c[0] == "encode"]
            self.assertEqual(len(encode_calls), 1)
            self.assertIsNone(encode_calls[0][1]["prompt_name"])

            model.calls.clear()
            res_rq = client.encode_text_queries(
                ["bright studio background"],
                asset_ids=["q_rq"],
                experiment_id="p1_text_rq",
                space_id="0" * 64,
                prompt_name="Retrieval-query",
                capture_processor_receipt=True,
                phase_id="P1",
            )
            self.assertEqual(res_rq[0].resolved_prompt_text, "task: search result | query: ")
            self.assertNotEqual(res_none[0].input_ids_sha256, res_rq[0].input_ids_sha256)
            self.assertEqual(len([c for c in model.calls if c[0] == "encode_query"]), 1)
            prep_calls = [c for c in model.calls if c[0] == "preprocess"]
            self.assertEqual(prep_calls[0][1]["kwargs"].get("task"), "query")

    def test_reserve_inputs_persists_even_if_preprocess_crashes_and_load_attributes_phase(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            guard = LaneBResourceGuard(
                out_dir,
                max_encoded_inputs=68,
                max_mps_seconds=240.0,
                phase_input_caps={"P1": 36},
                phase_mps_caps={"P1": 120.0},
            )
            crashing_model = _InstrumentedModel(fail_on_preprocess=True)
            client = EG2LocalInferenceClient(
                model_dir=out_dir / "unused",
                guard=guard,
                model_override=crashing_model,
                spike_module_override=_InstrumentedSpike(),
            )
            with self.assertRaisesRegex(RuntimeError, "SIMULATED_PREPROCESS_CRASH"):
                client.encode_interleaved(
                    [{"text": "bright studio <|image|>", "image": np.zeros((32, 32, 3), dtype=np.uint8)}],
                    asset_ids=["int_1"],
                    source_sha256s=["a" * 64],
                    experiment_id="p1_crash",
                    space_id="0" * 64,
                    prompt_name=None,
                    capture_processor_receipt=True,
                    phase_id="P1",
                )
            ledger = json.loads((out_dir / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(ledger["encoded_inputs_used"], 1)
            self.assertEqual(ledger["per_phase_input_counts"]["P1"], 1)

            guard2 = LaneBResourceGuard(
                out_dir / "load_phase",
                max_encoded_inputs=68,
                max_mps_seconds=240.0,
                phase_input_caps={"P2": 32},
                phase_mps_caps={"P2": 120.0},
            )
            client2 = EG2LocalInferenceClient(
                model_dir=out_dir / "unused",
                guard=guard2,
                spike_module_override=_InstrumentedSpike(),
            )
            client2.load(dtype="bfloat16", phase_id="P2")
            ledger2 = json.loads((out_dir / "load_phase" / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertIn("P2", ledger2["per_phase_mps_seconds"])
            self.assertGreaterEqual(ledger2["per_phase_mps_seconds"]["P2"], 0.0)


class TestProbeP1P2FixturesAndMockedRunner(unittest.TestCase):
    """Verify deterministic P1/P2 fixtures, pre-frozen ROI manifest, and mocked end-to-end runner."""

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

    def test_p1_p2_fixtures_and_prefrozen_roi_manifest(self) -> None:
        from eg2_research.probe_p1_p2_fixtures import (
            NEUTRAL_SILHOUETTE_GRAY,
            build_and_freeze_p2_roi_manifest,
            crop_array_with_transform,
            generate_p1_fixtures,
            generate_p2_fixtures,
            load_rgb_image_array,
            verify_roi_manifest_unchanged,
        )

        self.assertIsNotNone(shutil.which("ffmpeg"))
        self.assertIsNotNone(shutil.which("ffprobe"))

        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            p1_a = generate_p1_fixtures(Path(tmp_a) / "fixtures")
            p1_b = generate_p1_fixtures(Path(tmp_b) / "fixtures")
            self.assertEqual(p1_a.total_assets, 6)
            self.assertEqual(len(p1_a.images), 2)
            self.assertEqual(len(p1_a.videos), 4)
            self.assertEqual(p1_a.manifest_digest, p1_b.manifest_digest)
            for v in p1_a.videos:
                self.assertEqual(v.frame_count, 16)
                self.assertEqual(v.container_mode, "cfr_30_mp4")

            p2_a = generate_p2_fixtures(Path(tmp_a) / "fixtures")
            p2_b = generate_p2_fixtures(Path(tmp_b) / "fixtures")
            self.assertEqual(p2_a.total_assets, 10)
            self.assertEqual(p1_a.total_assets + p2_a.total_assets, 16)
            self.assertEqual(p2_a.manifest_digest, p2_b.manifest_digest)
            self.assertEqual(p2_a.silhouette_rgb, NEUTRAL_SILHOUETTE_GRAY)

            # Verify CFR vs VFR stage pairs have identical source frame pixels
            vids = {v.asset_id: v for v in p2_a.videos}
            self.assertEqual(
                vids["p2_vid_arabesque_stage_cfr"].source_frames_sha256,
                vids["p2_vid_arabesque_stage_vfr"].source_frames_sha256,
            )
            self.assertEqual(
                vids["p2_vid_attitude_stage_cfr"].source_frames_sha256,
                vids["p2_vid_attitude_stage_vfr"].source_frames_sha256,
            )

            # Verify neutral gray silhouette pixels appear in both studio and stage images
            studio_arr = load_rgb_image_array(p2_a.images[0].file_path)
            stage_arr = load_rgb_image_array(p2_a.images[1].file_path)
            self.assertTrue(np.any(np.all(studio_arr == np.array(NEUTRAL_SILHOUETTE_GRAY), axis=-1)))
            self.assertTrue(np.any(np.all(stage_arr == np.array(NEUTRAL_SILHOUETTE_GRAY), axis=-1)))

            roi_path = Path(tmp_a) / "roi_manifest.json"
            manifest, sha = build_and_freeze_p2_roi_manifest(p2_a, roi_path)
            self.assertEqual(verify_roi_manifest_unchanged(roi_path, sha), sha)
            self.assertFalse(manifest["mediapipe_detector_accuracy_tested"])
            self.assertFalse(manifest["absence_claim_permitted"])
            self.assertFalse(manifest["performer_identity_established"])

            # 16 CropTransform entries per 16f video, 1 per query image
            for im in p2_a.images:
                self.assertEqual(len(manifest["entries_by_asset"][im.asset_id]), 1)
                cropped = crop_array_with_transform(studio_arr, manifest["entries_by_asset"][im.asset_id][0])
                self.assertLess(cropped.shape[0], studio_arr.shape[0])
                self.assertLess(cropped.shape[1], studio_arr.shape[1])
            for vd in p2_a.videos:
                self.assertEqual(len(manifest["entries_by_asset"][vd.asset_id]), 16)

            # Mutation fails closed
            roi_path.write_text('{"tampered": true}\n', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "ROI_MANIFEST_MUTATED_POST_FREEZE"):
                verify_roi_manifest_unchanged(roi_path, sha)

    def test_runner_fails_closed_without_authorization_or_offline_env(self) -> None:
        from eg2_research.probe_p1_p2_runner import main as runner_main, run_probes_p1_p2

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mdir, _ = self._build_fake_model_dir(root)
            out_dir = root / "out"

            with mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}):
                with self.assertRaisesRegex(PreflightError, "EXECUTION_NOT_AUTHORIZED"):
                    run_probes_p1_p2(
                        phase="p1",
                        model_dir=mdir,
                        spike_src=None,
                        output_dir=out_dir,
                        authorize_option_c=False,
                        require_mps=False,
                        require_packages=False,
                    )
                with self.assertRaisesRegex(PreflightError, "EXECUTION_NOT_AUTHORIZED"):
                    runner_main(
                        [
                            "--phase",
                            "p1",
                            "--model-dir",
                            str(mdir),
                            "--output-dir",
                            str(out_dir),
                        ]
                    )

            with mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "1"}):
                with self.assertRaisesRegex(PreflightError, "PREFLIGHT_OFFLINE_ENV_REQUIRED"):
                    run_probes_p1_p2(
                        phase="p1",
                        model_dir=mdir,
                        spike_src=None,
                        output_dir=out_dir,
                        authorize_option_c=True,
                        require_mps=False,
                        require_packages=False,
                    )

    def test_mocked_end_to_end_p1_and_p2_phases_respect_all_contracts(self) -> None:
        from eg2_research.probe_p1_p2_runner import run_probes_p1_p2

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mdir, patched_fps = self._build_fake_model_dir(root)
            out_dir = root / "probes_p1_p2"

            events: list[str] = []
            spike = _InstrumentedSpike(events=events, roi_manifest_path=out_dir / "roi_manifest.json")

            def _record_release() -> None:
                events.append("release_mps")

            with (
                mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}),
                mock.patch("eg2_research.eg2_local_inference.LOCAL_EG2_SNAPSHOT_FINGERPRINTS", patched_fps),
                mock.patch("eg2_research.eg2_local_inference._release_mps_memory", side_effect=_record_release),
            ):
                summary = run_probes_p1_p2(
                    phase="all",
                    model_dir=mdir,
                    spike_src=None,
                    output_dir=out_dir,
                    authorize_option_c=True,
                    require_mps=False,
                    require_packages=False,
                    spike_module_override=spike,
                )

            self.assertEqual(summary["status"], "PROBES_P1_P2_PASS")
            self.assertTrue(summary["snapshot_post_run"]["baseline_unchanged"])

            # Verify release_mps ran between P1 and P2, and P2 loaded AFTER roi_manifest.json existed
            self.assertIn("release_mps", events)
            self.assertEqual(events[0], "load_before_roi_manifest")
            self.assertIn("load_after_roi_manifest", events)

            # Verify prompt_name=None never called encode_query in either model instance
            for m in spike.models:
                for kind, info in m.calls:
                    if kind == "encode_query":
                        self.assertEqual(info["prompt_name"], "Retrieval-query")

            # Verify ledger limits
            ledger = json.loads((out_dir / "resource_ledger.json").read_text(encoding="utf-8"))
            self.assertEqual(ledger["assets_created"], 16)
            self.assertLessEqual(ledger["assets_created"], 24)
            self.assertEqual(ledger["per_phase_input_counts"]["P1"], 31)
            self.assertLessEqual(ledger["per_phase_input_counts"]["P1"], 36)
            self.assertEqual(ledger["per_phase_input_counts"]["P2"], 20)
            self.assertLessEqual(ledger["per_phase_input_counts"]["P2"], 32)
            self.assertEqual(ledger["encoded_inputs_used"], 51)
            self.assertLessEqual(ledger["encoded_inputs_used"], 68)
            self.assertIn("P1", ledger["per_phase_mps_seconds"])
            self.assertIn("P2", ledger["per_phase_mps_seconds"])
            self.assertEqual(ledger["optimizer_steps"], 0)
            self.assertEqual(ledger["checkpoints_created"], 0)
            self.assertEqual(ledger["colab_cu"], 0.0)
            self.assertFalse(ledger["network_egress"])

            # Verify P1 results
            p1_res = json.loads((out_dir / "p1_o09_results.json").read_text(encoding="utf-8"))
            self.assertTrue(p1_res["token_presence"]["all_image_and_interleaved_have_280_soft_tokens"])
            self.assertTrue(p1_res["token_presence"]["all_prompt_or_text_have_positive_text_tokens"])
            self.assertTrue(p1_res["token_presence"]["text_only_prompt_routing_differs"])
            self.assertEqual(
                set(p1_res["retrieval_constraint_satisfaction"]["arms"].keys()),
                {
                    "interleaved_suffix_no_prompt",
                    "interleaved_suffix_retrieval_query",
                    "interleaved_prefix_no_prompt",
                    "interleaved_prefix_retrieval_query",
                },
            )
            self.assertTrue(
                p1_res["retrieval_constraint_satisfaction"]["arms"]["interleaved_prefix_retrieval_query"]["is_auxiliary_control"]
            )
            self.assertIn("p1_img_arabesque_studio", p1_res["retrieval_constraint_satisfaction"]["calibrated_late_fuse"])

            # Verify P2 results
            p2_res = json.loads((out_dir / "p2_o05_o11_results.json").read_text(encoding="utf-8"))
            self.assertFalse(p2_res["mediapipe_detector_accuracy_tested"])
            self.assertFalse(p2_res["absence_claim_permitted"])
            self.assertFalse(p2_res["performer_identity_established"])
            self.assertTrue(p2_res["roi_manifest_verified_unchanged_post_run"])
            self.assertIn("p2_img_arabesque_studio", p2_res["matched_query_2x2_full_frame"])
            self.assertIn("p2_img_arabesque_studio", p2_res["matched_query_2x2_padded_roi"])
            self.assertIn("arabesque_stage", p2_res["matched_query_container_cfr_vs_vfr_delta"]["candidate_pair_similarity"])

            # Verify receipts JSONL line count == 31 + 20 = 51
            receipt_lines = (out_dir / "inference_receipts.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(receipt_lines), 51)
            preflight_rec = json.loads((out_dir / "preflight_receipt.json").read_text(encoding="utf-8"))
            self.assertEqual(preflight_rec["status"], "PREFLIGHT_PASS")
            self.assertTrue(preflight_rec["snapshot_post_run"]["baseline_unchanged"])

            # Verify post-run integrity fails closed if model.safetensors is tampered
            (mdir / "model.safetensors").write_bytes(b"corrupted-after-run")
            with (
                mock.patch.dict(os.environ, {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}),
                mock.patch("eg2_research.eg2_local_inference.LOCAL_EG2_SNAPSHOT_FINGERPRINTS", patched_fps),
            ):
                with self.assertRaisesRegex(PreflightError, "PREFLIGHT_SHA256_MISMATCH"):
                    run_probes_p1_p2(
                        phase="p1",
                        model_dir=mdir,
                        spike_src=None,
                        output_dir=root / "tampered_out",
                        authorize_option_c=True,
                        require_mps=False,
                        require_packages=False,
                        spike_module_override=spike,
                    )


if __name__ == "__main__":
    unittest.main()
