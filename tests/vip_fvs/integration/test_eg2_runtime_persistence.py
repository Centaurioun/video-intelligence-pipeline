"""Synthetic EG2 window adapter to the admitted video persistence API."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    recover_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)
from vip_fvs import local_semantic


def _profile():
    profile_type = getattr(local_semantic, "SyntheticEG2Profile", None)
    assert profile_type is not None, "explicit synthetic EG2 profile type must be available"
    return profile_type(
        profile_id="vip07-eg2-synthetic-persistence-v1",
        model_identity="synthetic-eg2-model-v1",
        processor_identity="synthetic-eg2-processor-v1",
        encoder_contract_id="synthetic-eg2-joint-window-v1",
        preprocessing_id="synthetic-eg2-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )


def test_profile_bound_ordered_windows_append_recover_and_finalize(tmp_path):
    resolver = getattr(local_semantic, "resolve_synthetic_eg2_runtime", None)
    assert callable(resolver), "synthetic EG2 startup resolver must be available"
    profile = _profile()
    template = VideoBuildSpec.synthetic_fixture()
    occurrence = template.declared_inventory[0]
    windows = tuple(OrderedVideoWindow(
        source_sha256=occurrence["source_sha256"], stream_index=0,
        start_pts=ordinal * 10, end_pts_exclusive=ordinal * 10 + 2,
        timebase_num=1, timebase_den=30,
        construction_id=profile.window_construction_id,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=(OrderedVideoFrame(f"frame-{ordinal}", ordinal * 10,
                                  ("b" if ordinal == 0 else "c") * 64, None),),
    ) for ordinal in range(2))
    expected_coverage = []
    for ordinal, window in enumerate(windows):
        fingerprint = ordered_video_window_fingerprint(window)
        binding = {
            "occurrence_id": occurrence["occurrence_id"],
            "source_revision_id": occurrence["source_revision_id"],
            "authorization_ref": occurrence["authorization_ref"],
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fingerprint,
                occurrence_id=occurrence["occurrence_id"],
                source_revision_id=occurrence["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=occurrence["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=window.start_pts,
                end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        expected_coverage.append({
            "expected_ordinal": ordinal,
            "window_fingerprint": fingerprint,
            "source_sha256": window.source_sha256,
            "stream_index": window.stream_index,
            "start_pts": window.start_pts,
            "end_pts_exclusive": window.end_pts_exclusive,
            "timebase_num": window.timebase_num,
            "timebase_den": window.timebase_den,
            "construction_id": window.construction_id,
            "sampling_policy_id": window.sampling_policy_id,
            "sampling_policy_version": window.sampling_policy_version,
            "occurrence_bindings": (binding,),
        })
    template = replace(template, expected_coverage=tuple(expected_coverage))

    def video_encoder(submitted):
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames),
            len(window.frames), tuple(frame.frame_id for frame in window.frames),
            "preflight", None, None,
        ) for window in submitted)
        return VideoEmbeddingBatch(
            np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32), receipts)

    runtime = resolver(
        profile=profile,
        text_encoder=lambda queries: np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1)),
        video_encoder=video_encoder,
    )
    batch = runtime.encode_video_windows(windows)
    spec = runtime.bind_video_build_spec(template)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)

    with open_video_revision(paths, identity, create=True) as store:
        for ordinal, window in enumerate(windows):
            append_video_window(store, window, batch.receipts[ordinal],
                                spec.expected_coverage[ordinal]["occurrence_bindings"],
                                batch.vectors[ordinal])
        assert recover_video_revision(store) == (2, 16)
        intent = begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)

    assert seal["generation_id"] == identity.video_generation_id
    assert identity.space["model_identity"] == profile.model_identity
    assert identity.space["processor_identity"] == profile.processor_identity
    assert identity.space["encoder_contract_id"] == profile.encoder_contract_id
    assert windows[0].timebase_den == 30
    assert tuple(window.frames[0].pts for window in windows) == (0, 10)
