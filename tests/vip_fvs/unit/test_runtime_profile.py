"""Synthetic EG2 startup profile and encoder-route contract tests."""
from __future__ import annotations

import numpy as np
import pytest
from dataclasses import replace

from vip_fvs import local_semantic
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)


def _profile(**changes):
    values = dict(
        profile_id="vip07-eg2-synthetic-v1",
        model_identity="synthetic-eg2-model-v1",
        processor_identity="synthetic-eg2-processor-v1",
        encoder_contract_id="synthetic-eg2-joint-window-v1",
        preprocessing_id="synthetic-eg2-preprocess-v1",
        dimension=3,
        normalization_tolerance=1e-6,
    )
    values.update(changes)
    profile_type = getattr(local_semantic, "SyntheticEG2Profile", None)
    assert profile_type is not None, "explicit synthetic EG2 profile type must be available"
    return profile_type(**values)


def _resolve(**kwargs):
    resolver = getattr(local_semantic, "resolve_synthetic_eg2_runtime", None)
    assert callable(resolver), "synthetic EG2 startup resolver must be available"
    return resolver(**kwargs)


def _window(offset: int = 0) -> OrderedVideoWindow:
    return OrderedVideoWindow(
        source_sha256="a" * 64,
        stream_index=2,
        start_pts=offset,
        end_pts_exclusive=offset + 20,
        timebase_num=1,
        timebase_den=90000,
        construction_id="synthetic-window-v1",
        sampling_policy_id="synthetic-sampling-v1",
        sampling_policy_version=1,
        frames=(
            OrderedVideoFrame(f"f{offset + 1}", offset + 1, "b" * 64, object()),
            OrderedVideoFrame(f"f{offset + 2}", offset + 2, "c" * 64, object()),
        ),
    )


def test_startup_requires_one_explicit_compatible_profile_and_both_routes():
    with pytest.raises(ValueError, match="EG2_PROFILE_REQUIRED"):
        _resolve(profile=None, text_encoder=lambda values: None,
                                      video_encoder=lambda windows: None)
    with pytest.raises(ValueError, match="EG2_TEXT_ENCODER_REQUIRED"):
        _resolve(profile=_profile(), text_encoder=None,
                                      video_encoder=lambda windows: None)
    with pytest.raises(ValueError, match="EG2_VIDEO_ENCODER_REQUIRED"):
        _resolve(profile=_profile(), text_encoder=lambda values: None,
                                      video_encoder=None)
    with pytest.raises(ValueError, match="EG2_PROFILE_INCOMPATIBLE"):
        _profile(dimension=0)
    shared_encoder = lambda values: values
    with pytest.raises(ValueError, match="EG2_ENCODER_ROUTES_MUST_BE_DISTINCT"):
        _resolve(profile=_profile(), text_encoder=shared_encoder, video_encoder=shared_encoder)


def test_invalid_startup_profile_refuses_before_any_store_mutation(tmp_path):
    with pytest.raises(ValueError, match="EG2_PROFILE_REQUIRED"):
        _resolve(profile=None, text_encoder=lambda values: None,
                 video_encoder=lambda windows: None)
    assert list(tmp_path.iterdir()) == []


def test_text_queries_and_video_windows_use_distinct_profile_bound_encoders():
    calls = {"text": [], "video": []}

    def text_encoder(queries):
        calls["text"].append(tuple(queries))
        return np.tile(np.asarray([[1.0, 0.0, 0.0]], dtype=np.float32), (len(queries), 1))

    def video_encoder(windows):
        calls["video"].append(tuple(windows))
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames),
            len(window.frames), tuple(frame.frame_id for frame in window.frames),
            "preflight", None, None,
        ) for window in windows)
        return VideoEmbeddingBatch(
            np.tile(np.asarray([[0.0, 1.0, 0.0]], dtype=np.float32), (len(windows), 1)),
            receipts,
        )

    runtime = _resolve(profile=_profile(), text_encoder=text_encoder,
                                            video_encoder=video_encoder)
    queries = runtime.embed_texts(("a dancer turns",))
    windows = (_window(0), _window(30))
    batch = runtime.encode_video_windows(windows)

    assert calls["text"] == [("a dancer turns",)]
    assert calls["video"] == [windows]
    np.testing.assert_array_equal(queries, [[1.0, 0.0, 0.0]])
    np.testing.assert_array_equal(batch.vectors, [[0, 1, 0], [0, 1, 0]])
    assert tuple(receipt.frame_ids for receipt in batch.receipts) == (("f1", "f2"), ("f31", "f32"))
    assert batch.profile_id == runtime.profile.profile_id


def test_profile_identity_is_complete_and_changes_with_processor_or_sampling():
    profile = _profile()
    assert len(profile.profile_fingerprint) == 64
    assert profile.profile_fingerprint != _profile(processor_identity="other-processor").profile_fingerprint
    assert profile.profile_fingerprint != _profile(encoder_contract_id="other-encoder").profile_fingerprint
    assert profile.profile_fingerprint != _profile(sampling_policy_id="other-sampling").profile_fingerprint


def test_profile_policy_mismatch_is_rejected_before_video_encoder_call():
    calls = []
    runtime = _resolve(
        profile=_profile(),
        text_encoder=lambda values: np.tile(np.asarray([[1.0, 0.0, 0.0]], dtype=np.float32), (len(values), 1)),
        video_encoder=lambda windows: calls.append(windows),
    )
    with pytest.raises(ValueError, match="EG2_PROFILE_WINDOW_POLICY_MISMATCH"):
        runtime.encode_video_windows((replace(_window(), sampling_policy_id="other-sampling"),))
    assert calls == []


def test_query_and_video_outputs_fail_closed_on_wrong_shape_dtype_or_receipt_order():
    runtime = _resolve(
        profile=_profile(),
        text_encoder=lambda values: np.ones((len(values), 3), dtype=np.float64),
        video_encoder=lambda windows: VideoEmbeddingBatch(
            np.tile(np.asarray([[0.0, 1.0, 0.0]], dtype=np.float32), (len(windows), 1)),
            tuple(ProcessorReceipt(
                ordered_video_window_fingerprint(window), ("wrong",), ("d" * 64,), 1,
                ("wrong",), "preflight", None, None,
            ) for window in windows),
        ),
    )
    with pytest.raises(ValueError, match="EG2_QUERY_EMBEDDINGS_INVALID"):
        runtime.embed_texts(("a query",))
    with pytest.raises(ValueError, match="receipt frame identities"):
        runtime.encode_video_windows((_window(),))


@pytest.mark.parametrize(
    "dtype",
    (np.float16, np.float64, np.dtype(">f4")),
    ids=("float16", "float64", "big-endian-float32"),
)
def test_profiled_video_output_rejects_dtype_that_disagrees_with_profile(dtype):
    def video_encoder(windows):
        vectors = np.tile(np.asarray([[0.0, 1.0, 0.0]], dtype=dtype), (len(windows), 1))
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames),
            len(window.frames),
            tuple(frame.frame_id for frame in window.frames),
            "preflight", None, None,
        ) for window in windows)
        return VideoEmbeddingBatch(vectors, receipts)

    runtime = _resolve(
        profile=_profile(),
        text_encoder=lambda values: np.tile(
            np.asarray([[1.0, 0.0, 0.0]], dtype=np.float32), (len(values), 1)
        ),
        video_encoder=video_encoder,
    )

    with pytest.raises(ValueError, match="EG2_VIDEO_EMBEDDINGS_INVALID"):
        runtime.encode_video_windows((_window(),))


def test_binding_profile_produces_distinct_complete_persistence_generation():
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity,
    )

    runtime = _resolve(profile=_profile(), text_encoder=lambda values: None,
                       video_encoder=lambda windows: None)
    identity = build_video_identity(runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture()))
    assert identity.generation["runtime_identity"] == runtime.profile.profile_fingerprint
    assert identity.space["model_identity"] == runtime.profile.model_identity
    assert identity.space["processor_identity"] == runtime.profile.processor_identity
    assert identity.space["encoder_contract_id"] == runtime.profile.encoder_contract_id
    assert identity.policy["preprocessing_id"] == runtime.profile.preprocessing_id
    assert identity.policy["sampling_policy_id"] == runtime.profile.sampling_policy_id
