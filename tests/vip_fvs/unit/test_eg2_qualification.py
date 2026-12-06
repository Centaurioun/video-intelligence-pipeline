"""Model-free tests for the bounded P1.3 qualification harness (Q-R03..Q-R13)."""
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
from vip_fvs.local_semantic import RealEG2Profile, _bind_controlled_real_eg2_runtime, resolve_real_eg2_runtime


def test_model_free_qualification_harness_runs_control_flow_without_qualifying_test_double(tmp_path):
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
    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="POINT",
    )
    unit = np.zeros((1, 768), dtype=np.float32)
    unit[0, 0] = 1.0
    video_rt = resolve_real_eg2_runtime(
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
    point_rt = resolve_real_eg2_runtime(
        profile=point_profile,
        text_encoder=lambda q: np.repeat(unit, len(q), axis=0),
        video_encoder=lambda ws: None,
        image_encoder=lambda imgs: np.repeat(unit, len(imgs), axis=0),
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
    order = []

    def verifier():
        order.append("preflight")
        return [{"path": "model.safetensors", "observed_sha256": "1" * 64, "expected_sha256": "1" * 64, "matched_prior_commitment": True, "upstream_authenticity_established": False}]

    def loader():
        order.append("load")
        return point_rt, video_rt

    with pytest.raises(ValueError, match="(REAL_EG2_TEST_DOUBLE_CANNOT_QUALIFY|VIDEO_RETRIEVAL_CONTROLLED_REAL_RUNTIME_REQUIRED)"):
        run_bounded_eg2_qualification(
            campaign_id="camp-harness-1",
            work_root=tmp_path,
            artifact_verifier=verifier,
            loader=loader,
            queries=("arabesque",),
            images=(object(),),
            windows=(window,),
            processor_observer=lambda: [{"modality": "video", "soft_tokens": 140, "evidence_scope": "preflight"}],
            resource_sampler=lambda: EG2ResourceSnapshot(
                elapsed_seconds=1.0,
                peak_rss_bytes=1024,
                mps_allocated_bytes=1024,
                mps_driver_bytes=2048,
                temp_bytes=512,
            ),
            limits=EG2ResourceLimits(),
        )
    assert order == ["preflight", "load"]

    # Q-R05, Q-R06, Q-R09, Q-R12, Q-R13: controlled factory exercises full end-to-end campaign
    ctrl_point = _bind_controlled_real_eg2_runtime(
        profile=point_profile,
        text_encoder=lambda q: np.repeat(unit, len(q), axis=0),
        video_encoder=lambda ws: None,
        image_encoder=lambda imgs: np.repeat(unit, len(imgs), axis=0),
    )
    ctrl_video = _bind_controlled_real_eg2_runtime(
        profile=profile,
        text_encoder=lambda q: np.repeat(unit, len(q), axis=0),
        video_encoder=video_rt.video_encoder,
        image_encoder=None,
    )
    receipt = run_bounded_eg2_qualification(
        campaign_id="camp-harness-ctrl",
        work_root=tmp_path / "ctrl",
        artifact_verifier=verifier,
        loader=lambda: (ctrl_point, ctrl_video),
        queries=("arabesque",),
        images=(object(),),
        windows=(window,),
        processor_observer=lambda: [{"modality": "video", "soft_tokens": 140, "evidence_scope": "preflight"}],
        resource_sampler=lambda: EG2ResourceSnapshot(
            elapsed_seconds=1.0,
            peak_rss_bytes=1024,
            mps_allocated_bytes=1024,
            mps_driver_bytes=2048,
            temp_bytes=512,
        ),
        limits=EG2ResourceLimits(),
    )
    assert receipt["is_qualified_real_eg2"] is True
    assert receipt["model_loads"] == 1
    assert receipt["profiles"]["point_profile_fingerprint"] != receipt["profiles"]["video_profile_fingerprint"]
    assert receipt["retrieval_evidence"]["point_hit_count"] == 1
    assert receipt["retrieval_evidence"]["video_hit_count"] == 1
    assert receipt["retrieval_evidence"]["incompatible_synthetic_read_refused"] is True
    assert all(obs["evidence_scope"] == "preflight" for obs in receipt["processor_observations"])

    # Q-R04: actual offline model loader module exists and is importable without loading weights
    import vip_fvs.eg2_model_loader as loader_mod
    assert hasattr(loader_mod, "load_controlled_local_eg2_runtime")
    assert hasattr(loader_mod, "verify_eg2_artifact_inventory")
