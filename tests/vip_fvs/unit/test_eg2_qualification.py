"""Model-free integration tests for the complete P1.3 qualification campaign (C-R01..C-R12)."""
from __future__ import annotations

import hashlib
import json
import numpy as np
import pytest

from vip_fvs.eg2_model_loader import (
    EG2_REQUIRED_ARTIFACTS,
    load_controlled_local_eg2_runtime,
)
from vip_fvs.eg2_qualification import run_bounded_eg2_qualification
from vip_fvs.eg2_runtime import (
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    OrderedVideoWindow,
)
from vip_fvs.representation_admission import (
    AdmissionDisposition,
    RealEG2RepresentationEvidence,
    decide_real_eg2_representation_admission,
)


def _fake_st_factory():
    recorded_calls = []

    class _FakeProcessor:
        def __call__(self, *, images=None, videos=None, text=None, do_sample_frames=None, add_timestamps=None, return_tensors=None):
            if videos is not None:
                return {
                    "input_ids": np.zeros((1, 144), dtype=np.int64),
                    "num_frames_per_video": [len(videos[0])],
                }
            return {"input_ids": np.zeros((len(images or []), 260), dtype=np.int64)}

    class _FakeTransformerModule:
        def __init__(self):
            self.processor = _FakeProcessor()

    class _FakeSentenceTransformer:
        def __init__(self, model_root, *, device, local_files_only, model_kwargs):
            recorded_calls.append(("init", str(model_root), device, local_files_only, dict(model_kwargs)))
            self._mod = _FakeTransformerModule()

        def __getitem__(self, idx):
            assert idx == 0
            return self._mod

        def encode_query(self, queries, **kwargs):
            recorded_calls.append(("encode_query", list(queries), dict(kwargs)))
            vec = np.zeros((len(queries), 768), dtype=np.float32)
            vec[:, 0] = 1.0
            return vec

        def encode(self, inputs, **kwargs):
            recorded_calls.append(("encode", inputs, dict(kwargs)))
            vec = np.zeros((len(inputs), 768), dtype=np.float32)
            vec[:, 0] = 1.0
            return vec

    return _FakeSentenceTransformer, recorded_calls


def test_complete_model_free_campaign_with_fake_sentence_transformer(tmp_path):
    # C-R09: loader enumerates pooling and normalize module configs too (12 artifacts)
    rel_paths = {p for p, _ in EG2_REQUIRED_ARTIFACTS}
    assert "1_Pooling/config.json" in rel_paths
    assert "2_Normalize/config.json" in rel_paths

    fake_st_cls, calls = _fake_st_factory()
    proc_obs = []

    class _FakeTorch:
        bfloat16 = "bfloat16"

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    img_bytes = b"\x89PNG\r\n\x1a\nfake-png-content"
    img_sha = hashlib.sha256(img_bytes).hexdigest()
    frame = OrderedVideoFrame("f0", 10, img_sha, object())
    window = OrderedVideoWindow(
        source_sha256=img_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=20,
        timebase_num=1,
        timebase_den=30,
        construction_id="real-eg2-window-v1",
        sampling_policy_id="real-eg2-sampling-v1",
        sampling_policy_version=1,
        frames=(frame,),
    )

    inventory = [
        {
            "path": p,
            "expected_sha256": exp,
            "observed_sha256": exp or ("1" * 64),
            "matched_prior_commitment": exp is not None,
            "upstream_authenticity_established": False,
        }
        for p, exp in EG2_REQUIRED_ARTIFACTS
    ]

    work_root = tmp_path / "fresh_qual_run"
    receipt = run_bounded_eg2_qualification(
        campaign_id="camp-c-r01",
        work_root=work_root,
        artifact_verifier=lambda: inventory,
        loader=lambda: load_controlled_local_eg2_runtime(
            model_root=tmp_path,
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="1" * 64,
            processor_digest="2" * 64,
            processor_observations_out=proc_obs,
            artifact_inventory_sha256="3" * 64,
            _sentence_transformer_cls=fake_st_cls,
            _torch_module=_FakeTorch,
            _offline_override_for_test=True,
        ),
        queries=("arabesque", "pirouette"),
        images=(img_bytes,),
        windows=(window,),
        processor_observer=lambda: proc_obs,
        resource_sampler=lambda: EG2ResourceSnapshot(
            elapsed_seconds=0.5,
            peak_rss_bytes=1024,
            mps_allocated_bytes=1024,
            mps_driver_bytes=2048,
            temp_bytes=512,
        ),
        limits=EG2ResourceLimits(),
        allow_nonqualifying_test_double=True,
    )

    # C-R01: all 6 encoder invocations (2 text + 1 image + 1 video + 1 point retrieval + 1 video retrieval) counted
    assert receipt["encoded_inputs"] == 6
    # C-R02: model.encode for video received approved processing_kwargs
    video_encode_calls = [c for c in calls if c[0] == "encode" and isinstance(c[1][0], dict) and "video" in c[1][0]]
    assert len(video_encode_calls) == 1
    assert video_encode_calls[0][2]["processing_kwargs"] == {
        "video": {
            "do_sample_frames": False,
            "max_frames": 1,
            "max_soft_tokens": 140,
            "add_timestamps": False,
        }
    }
    assert video_encode_calls[0][2]["normalize_embeddings"] is False
    assert video_encode_calls[0][2]["show_progress_bar"] is False

    # C-R03 & C-R04: measured num_frames_per_video recorded as preflight
    assert any(obs.get("measured_num_frames_per_video") == 1 and obs.get("evidence_scope") == "preflight" for obs in receipt["processor_observations"])

    # C-R05: model-free campaign succeeds mechanically but is labeled nonqualifying & refused by admission
    assert receipt["disposition"] == "MODEL_FREE_CAMPAIGN_VALIDATED"
    assert receipt["is_qualified_real_eg2"] is False
    assert receipt["is_test_double"] is True

    # C-R06 & C-R07 & C-R08: non-zero actual candidate counts and specific refusals verified
    assert receipt["retrieval_evidence"]["point_hit_count"] == 1
    assert receipt["retrieval_evidence"]["video_hit_count"] == 1
    assert receipt["retrieval_evidence"]["incompatible_synthetic_read_refused"] is True
    assert receipt["retrieval_evidence"]["incompatible_profile_read_refused"] is True

    # C-R11: resource enforcement limitations accurately represented
    assert receipt["resource_enforcement"]["mps_memory"] == "sampled_pre_post_operation_not_continuous_os_interrupt"

    # Admission must refuse MODEL_FREE_CAMPAIGN_VALIDATED
    adm = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=None,
            expected_profile_fingerprint=receipt["profile_fingerprint"],
            expected_campaign_id="camp-c-r01",
            expected_receipt_sha256="0" * 64,
            qualification_receipt=receipt,
            is_test_double=True,
        )
    )
    assert adm.disposition == AdmissionDisposition.INCOMPATIBLE


def test_terminal_failure_writes_attributable_failure_receipt(tmp_path):
    # C-R10: terminal failure produces attributable failure receipt
    work_root = tmp_path / "fail_run"
    with pytest.raises(ValueError, match="EG2_MPS_MEMORY_LIMIT_EXCEEDED"):
        run_bounded_eg2_qualification(
            campaign_id="camp-fail",
            work_root=work_root,
            artifact_verifier=lambda: [],
            loader=lambda: None,
            queries=("arabesque",),
            images=(b"png",),
            windows=(),
            processor_observer=lambda: [],
            resource_sampler=lambda: EG2ResourceSnapshot(
                elapsed_seconds=0.1,
                peak_rss_bytes=1024,
                mps_allocated_bytes=1024,
                mps_driver_bytes=9 * 1024**3,
                temp_bytes=0,
            ),
            limits=EG2ResourceLimits(),
            allow_nonqualifying_test_double=True,
        )
    fail_receipt = json.loads((work_root / "eg2_failure_receipt.json").read_text(encoding="utf-8"))
    assert fail_receipt["campaign_id"] == "camp-fail"
    assert fail_receipt["terminal_stopped"] is True
    assert "EG2_MPS_MEMORY_LIMIT_EXCEEDED" in fail_receipt["stop_reason"]
