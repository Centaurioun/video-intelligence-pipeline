"""Model-free tests for the bounded P1.3 qualification harness (P13-R14)."""
from __future__ import annotations

import numpy as np
import pytest

from vip_fvs.eg2_qualification import run_bounded_eg2_qualification
from vip_fvs.eg2_runtime import (
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_semantic import RealEG2Profile, resolve_real_eg2_runtime


def test_model_free_qualification_harness_runs_control_flow_without_qualifying_test_double():
    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
    )
    unit = np.zeros((1, 768), dtype=np.float32)
    unit[0, 0] = 1.0
    runtime = resolve_real_eg2_runtime(
        profile=profile,
        text_encoder=lambda q: np.repeat(unit, len(q), axis=0),
        video_encoder=lambda ws: VideoEmbeddingBatch(
            vectors=np.repeat(unit, len(ws), axis=0),
            receipts=tuple(
                ProcessorReceipt(
                    window_fingerprint=ordered_video_window_fingerprint(w),
                    frame_ids=tuple(f.frame_id for f in w.frames),
                    decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w.frames),
                    retained_frame_count=len(w.frames),
                    output_frame_ids=tuple(f.frame_id for f in w.frames),
                    evidence_scope="preflight",
                    processor_tensor_sha256=None,
                    model_consumed_tensor_sha256=None,
                )
                for w in ws
            ),
        ),
    )
    window = OrderedVideoWindow(
        source_sha256="d" * 64,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=20,
        timebase_num=1,
        timebase_den=30,
        construction_id=profile.window_construction_id,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=(OrderedVideoFrame("f0", 1, "e" * 64, None),),
    )
    with pytest.raises(ValueError, match="REAL_EG2_TEST_DOUBLE_CANNOT_QUALIFY"):
        run_bounded_eg2_qualification(
            campaign_id="camp-harness-1",
            loader=lambda: runtime,
            queries=("arabesque",),
            windows=(window,),
            artifact_inventory=[{"path": "model.safetensors", "observed_sha256": "1" * 64}],
            processor_observations=[{"modality": "video", "soft_tokens": 140}],
            resource_sampler=lambda: EG2ResourceSnapshot(
                elapsed_seconds=1.0,
                peak_rss_bytes=1024,
                mps_allocated_bytes=1024,
                mps_driver_bytes=2048,
                temp_bytes=512,
            ),
            limits=EG2ResourceLimits(),
        )
