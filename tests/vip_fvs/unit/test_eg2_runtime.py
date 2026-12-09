from __future__ import annotations

from dataclasses import FrozenInstanceError, replace

import numpy as np
import pytest

from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    encode_video_windows_checked,
    ordered_video_window_fingerprint,
)


def _frame(frame_id: str, pts: int) -> OrderedVideoFrame:
    return OrderedVideoFrame(frame_id, pts, ("a" if pts % 2 == 0 else "b") * 64, object())


def _window(start: int = 0, *, construction_id: str = "construct-1") -> OrderedVideoWindow:
    return OrderedVideoWindow(
        source_sha256="c" * 64,
        stream_index=0,
        start_pts=start,
        end_pts_exclusive=start + 20,
        timebase_num=1,
        timebase_den=30,
        construction_id=construction_id,
        sampling_policy_id="uniform",
        sampling_policy_version=1,
        frames=(_frame(f"f{start + 1}", start + 1), _frame(f"f{start + 2}", start + 2)),
    )


def _receipt(window: OrderedVideoWindow, **overrides) -> ProcessorReceipt:
    frame_ids = tuple(frame.frame_id for frame in window.frames)
    values = dict(
        window_fingerprint=ordered_video_window_fingerprint(window),
        frame_ids=frame_ids,
        decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in window.frames),
        retained_frame_count=len(frame_ids),
        output_frame_ids=frame_ids,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    values.update(overrides)
    return ProcessorReceipt(**values)


def _batch(windows, vectors=None, receipts=None):
    return VideoEmbeddingBatch(
        vectors=np.asarray(vectors if vectors is not None else [[1.0, 0.0]] * len(windows)),
        receipts=tuple(receipts if receipts is not None else (_receipt(w) for w in windows)),
    )


def _encode(windows, encoder=None, *, dimension=2, tolerance=1e-6):
    return encode_video_windows_checked(
        windows,
        encoder or (lambda submitted: _batch(submitted)),
        expected_dimension=dimension,
        normalization_tolerance=tolerance,
    )


def test_two_windows_return_two_distinct_rows_in_submission_order():
    windows = (_window(0), _window(30))
    expected = np.asarray([[1.0, 0.0], [0.0, 1.0]])
    calls = []

    def encoder(submitted):
        calls.append(tuple(submitted))
        return _batch(submitted, expected)

    batch = _encode(windows, encoder)

    assert calls == [windows]
    np.testing.assert_array_equal(batch.vectors, expected)
    assert tuple(r.window_fingerprint for r in batch.receipts) == tuple(
        ordered_video_window_fingerprint(w) for w in windows
    )


def test_window_fingerprint_is_deterministic_and_excludes_payload_objects():
    window = _window()
    changed_payloads = replace(
        window, frames=tuple(replace(frame, payload=object()) for frame in window.frames)
    )
    assert ordered_video_window_fingerprint(window) == ordered_video_window_fingerprint(window)
    assert ordered_video_window_fingerprint(window) == ordered_video_window_fingerprint(changed_payloads)


def test_contract_dataclasses_are_frozen():
    frame = _frame("fixed", 1)
    with pytest.raises(FrozenInstanceError):
        frame.pts = 2


def test_versioned_video_receipt_requires_one_ordered_complete_entry_match():
    from vip_fvs.eg2_runtime import _require_video_entry_correspondence

    def rows(fingerprints):
        processor = [
            {"modality": "video", "window_fingerprint": fingerprint,
             "input_frames": 4, "measured_num_frames_per_video": 4}
            for fingerprint in fingerprints
        ]
        entries = [
            {"scope": "model_entry_arguments", "video_correspondence": {
                "window_fingerprint": fingerprint, "expected_frame_count": 4,
                "observed_frame_counts": [4], "matched": True, "tensors": {
                    name: {"shape": [1, 2] if name == "num_frames_per_video" else [4, 2],
                           "expected_row_sha256": ["a"] if name == "num_frames_per_video" else ["a"] * 4,
                           "observed_row_sha256": ["a"] if name == "num_frames_per_video" else ["a"] * 4,
                           "dtype_conversion": None}
                    for name in ("num_frames_per_video", "pixel_values_videos", "video_position_ids")
                },
            }}
            for fingerprint in fingerprints
        ]
        return processor, entries

    processor, entries = rows(["window-a", "window-b"])
    entries[0]["video_correspondence"]["tensors"]["pixel_values_videos"]["dtype_conversion"] = {
        "from": "torch.float32", "to": "torch.bfloat16",
    }
    _require_video_entry_correspondence(processor, entries)
    with pytest.raises(ValueError, match="WINDOW_ORDER_OR_IDENTITY"):
        _require_video_entry_correspondence(processor, list(reversed(entries)))
    with pytest.raises(ValueError, match="MISSING_OR_AMBIGUOUS"):
        _require_video_entry_correspondence(processor, entries[:1])
    duplicate_processor, duplicate_entries = rows(["window-a", "window-a"])
    with pytest.raises(ValueError, match="WINDOW_ORDER_OR_IDENTITY"):
        _require_video_entry_correspondence(duplicate_processor, duplicate_entries)
    entries[0]["video_correspondence"]["tensors"]["video_position_ids"]["observed_row_sha256"] = ["x"] * 4
    with pytest.raises(ValueError, match="TENSOR_CORRESPONDENCE_INVALID"):
        _require_video_entry_correspondence(processor, entries)
    processor, entries = rows(["window-a"])
    entries[0]["video_correspondence"]["tensors"]["pixel_values_videos"]["dtype_conversion"] = {
        "from": "torch.int64", "to": "torch.bfloat16",
    }
    with pytest.raises(ValueError, match="DTYPE_CONVERSION_INVALID"):
        _require_video_entry_correspondence(processor, entries)


@pytest.mark.parametrize(
    "changes",
    [
        {"source_sha256": "bad"},
        {"stream_index": -1},
        {"start_pts": -1},
        {"timebase_num": 0},
        {"timebase_den": 0},
        {"end_pts_exclusive": 0},
        {"construction_id": " "},
        {"sampling_policy_id": ""},
        {"sampling_policy_version": 0},
        {"frames": ()},
        {"frames": (_frame("same", 1), _frame("same", 2))},
        {"frames": (_frame("bad-digest", 1), replace(_frame("ok", 2), decoded_input_sha256="x" * 64))},
        {"frames": (_frame("out", 20),)},
        {"frames": (_frame("later", 2), _frame("earlier", 1))},
        {"frames": (_frame("first", 1), _frame("duplicate", 1))},
    ],
)
def test_malformed_or_ambiguous_window_is_rejected(changes):
    with pytest.raises(ValueError):
        _encode((replace(_window(), **changes),))


def test_frame_at_exclusive_end_boundary_is_rejected():
    window = _window()
    window = replace(window, frames=(_frame("boundary", window.end_pts_exclusive),))
    with pytest.raises(ValueError):
        _encode((window,))


def test_start_boundary_is_inclusive_and_empty_submission_is_rejected():
    window = replace(_window(), frames=(_frame("at-start", 0),))
    assert _encode((window,)).vectors.shape == (1, 2)
    with pytest.raises(ValueError):
        _encode(())


def test_duplicate_pts_fail_and_timebase_is_window_scoped():
    window = _window()
    duplicate = replace(window, frames=(_frame("a", 4), _frame("b", 4)))
    other_timebase = replace(_window(30), timebase_den=1000)
    with pytest.raises(ValueError):
        _encode((duplicate,))
    batch = _encode((window, other_timebase))
    assert len(batch.receipts) == 2
    assert ordered_video_window_fingerprint(window) != ordered_video_window_fingerprint(other_timebase)


@pytest.mark.parametrize(
    "receipt_changes",
    [
        {"retained_frame_count": 1},
        {"frame_ids": ("wrong", "order")},
        {"decoded_input_sha256s": ("d" * 64, "e" * 64)},
        {"window_fingerprint": "f" * 64},
        {"output_frame_ids": ("wrong", "order")},
    ],
)
def test_receipt_count_identity_order_and_fingerprint_are_bound(receipt_changes):
    window = _window()
    receipt = _receipt(window, **receipt_changes)
    with pytest.raises(ValueError):
        _encode((window,), lambda submitted: _batch(submitted, receipts=(receipt,)))


def test_receipt_multiplicity_must_match_window_multiplicity():
    windows = (_window(0), _window(30))
    with pytest.raises(ValueError):
        _encode(windows, lambda submitted: _batch(submitted, receipts=(_receipt(windows[0]),)))


@pytest.mark.parametrize(
    "vectors,dimension,tolerance",
    [
        ([[1.0]], 2, 1e-6),
        ([[1, 0]], 2, 1e-6),
        ([[float("nan"), 0.0]], 2, 1e-6),
        ([[float("inf"), 0.0]], 2, 1e-6),
        ([[0.0, 0.0]], 2, 1e-6),
        ([[1.01, 0.0]], 2, 1e-3),
    ],
)
def test_invalid_embedding_rows_are_rejected(vectors, dimension, tolerance):
    with pytest.raises(ValueError):
        _encode((_window(),), lambda submitted: _batch(submitted, vectors),
                dimension=dimension, tolerance=tolerance)


@pytest.mark.parametrize(
    "changes",
    [
        {"processor_tensor_sha256": "a" * 64},
        {"model_consumed_tensor_sha256": "b" * 64},
    ],
)
def test_preflight_receipt_cannot_claim_consumed_tensor_evidence(changes):
    window = _window()
    receipt = _receipt(window, **changes)
    with pytest.raises(ValueError):
        _encode((window,), lambda submitted: _batch(submitted, receipts=(receipt,)))


def test_forward_bound_receipt_requires_explicit_tensor_digests():
    window = _window()
    receipt = _receipt(window, evidence_scope="forward_bound")
    with pytest.raises(ValueError):
        _encode((window,), lambda submitted: _batch(submitted, receipts=(receipt,)))

    good = _receipt(
        window,
        evidence_scope="forward_bound",
        processor_tensor_sha256="a" * 64,
        model_consumed_tensor_sha256="b" * 64,
    )
    assert _encode((window,), lambda submitted: _batch(submitted, receipts=(good,))).receipts == (good,)


def test_forward_bound_tensor_digests_must_be_sha256():
    window = _window()
    receipt = _receipt(
        window,
        evidence_scope="forward_bound",
        processor_tensor_sha256="invalid",
        model_consumed_tensor_sha256="b" * 64,
    )
    with pytest.raises(ValueError):
        _encode((window,), lambda submitted: _batch(submitted, receipts=(receipt,)))


def test_unrepresentable_normalization_tolerance_is_rejected_as_value_error():
    with pytest.raises(ValueError, match="normalization_tolerance"):
        _encode((_window(),), tolerance=10**1000)


def test_only_injected_synthetic_encoder_is_invoked():
    window = _window()
    calls = []

    def synthetic_encoder(submitted):
        calls.append(tuple(submitted))
        return _batch(submitted)

    _encode((window,), synthetic_encoder)
    assert calls == [(window,)]


def test_eg2_qualification_session_enforces_budgets_and_rejects_test_doubles():
    from vip_fvs.eg2_runtime import (
        EG2QualificationSession,
        EG2ResourceLimits,
        EG2ResourceSnapshot,
    )
    from vip_fvs.local_semantic import RealEG2Profile, resolve_real_eg2_runtime

    session = EG2QualificationSession(EG2ResourceLimits(max_encoded_inputs=4, max_model_loads=1))
    session.record_model_load()
    with pytest.raises(ValueError, match="EG2_MODEL_LOAD_LIMIT_EXCEEDED"):
        session.record_model_load()
    with pytest.raises(ValueError, match="EG2_CAMPAIGN_TERMINALLY_STOPPED"):
        session.reserve_inputs("text", 1)

    session = EG2QualificationSession(EG2ResourceLimits(max_encoded_inputs=4, max_model_loads=1))
    session.record_model_load()
    session.reserve_inputs("text", 2)
    session.reserve_inputs("video", 1, retained_frame_count=16)
    with pytest.raises(ValueError, match="EG2_INPUT_BUDGET_EXCEEDED"):
        session.reserve_inputs("image", 2)

    mps_session = EG2QualificationSession(EG2ResourceLimits(max_encoded_inputs=4, max_model_loads=1))
    with pytest.raises(ValueError, match="EG2_MPS_MEMORY_LIMIT_EXCEEDED"):
        mps_session.check_resources(
            EG2ResourceSnapshot(
                elapsed_seconds=5.0,
                peak_rss_bytes=1024,
                mps_allocated_bytes=1024,
                mps_driver_bytes=9 * 1024**3,
                temp_bytes=1024,
            )
        )

    profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
        dimension=768,
    )
    unit_vec = np.zeros((1, 768), dtype=np.float32)
    unit_vec[0, 0] = 1.0
    double_rt = resolve_real_eg2_runtime(
        profile=profile,
        text_encoder=lambda q: np.repeat(unit_vec, len(q), axis=0),
        video_encoder=lambda w: _batch(w, np.repeat(unit_vec, len(w), axis=0)),
        is_test_double=True,
    )
    with pytest.raises(ValueError, match="REAL_EG2_TEST_DOUBLE_CANNOT_QUALIFY"):
        session.build_qualification_receipt(
            runtime=double_rt,
            artifact_inventory=[],
            processor_observations=[],
        )


def test_eg2_qualification_session_terminal_stop_failed_attempt_and_resource_validation():
    from vip_fvs.eg2_runtime import (
        EG2QualificationSession,
        EG2ResourceLimits,
        EG2ResourceSnapshot,
    )

    # P13-R05 & P13-R06: failed attempt consumes attempted budget and permanently stops campaign
    session = EG2QualificationSession(EG2ResourceLimits(max_encoded_inputs=4), campaign_id="camp-1")
    session.record_model_load()
    with pytest.raises(RuntimeError, match="boom"):
        session.execute_operation("text", 2, lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    assert session.encoded_inputs == 2
    assert session.terminal_stopped is True
    with pytest.raises(ValueError, match="EG2_CAMPAIGN_TERMINALLY_STOPPED"):
        session.reserve_inputs("text", 1)

    # P13-R07: missing or non-finite MPS observations refuse
    res_session = EG2QualificationSession(EG2ResourceLimits(), campaign_id="camp-2")
    with pytest.raises(ValueError, match="EG2_RESOURCE_OBSERVATION_INVALID"):
        res_session.check_resources(
            EG2ResourceSnapshot(
                elapsed_seconds=1.0,
                peak_rss_bytes=1024,
                mps_allocated_bytes=None,
                mps_driver_bytes=None,
                temp_bytes=1024,
            )
        )
    assert res_session.terminal_stopped is True


def test_reservation_is_not_execution_and_failed_load_cannot_qualify():
    from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits

    # Q-R01: reserve_inputs records RESERVED, never EXECUTED
    session = EG2QualificationSession(EG2ResourceLimits(), campaign_id="camp-res")
    session.reserve_inputs("text", 1)
    assert [e.status for e in session.ledger] == ["RESERVED"]

    # Q-R02: failed model load prevents qualification and stops session
    load_session = EG2QualificationSession(EG2ResourceLimits(), campaign_id="camp-load")
    with pytest.raises(RuntimeError, match="load_failed"):
        load_session.execute_model_load(lambda: (_ for _ in ()).throw(RuntimeError("load_failed")))
    assert load_session.model_loads == 1
    assert load_session.model_loaded is False
    assert load_session.terminal_stopped is True


def test_v2_negative_probe_predicates_fail_closed_for_every_required_probe():
    from copy import deepcopy
    from vip_fvs.eg2_qualification import _REQUIRED_V2_NEGATIVE_PROBES, _v2_negative_probe_predicates

    complete = {
        probe_id: {
            "boundary": contract["boundary"], "actual_outcome": "REFUSED",
            "actual_refusal_code": contract["expected_refusal_codes"][0],
        }
        for probe_id, contract in _REQUIRED_V2_NEGATIVE_PROBES.items()
    }
    assert all(_v2_negative_probe_predicates(complete).values())
    absent = deepcopy(complete)
    absent.pop(next(iter(_REQUIRED_V2_NEGATIVE_PROBES)))
    assert _v2_negative_probe_predicates(absent)["required_v2_negative_probe_set_complete"] is False
    for probe_id, contract in _REQUIRED_V2_NEGATIVE_PROBES.items():
        for field, wrong in (("boundary", "wrong_boundary"), ("actual_outcome", "UNEXPECTED_ERROR"),
                             ("actual_refusal_code", "WRONG_REFUSAL")):
            malformed = deepcopy(complete)
            malformed[probe_id][field] = wrong
            predicates = _v2_negative_probe_predicates(malformed)
            assert predicates[f"negative_probe:{probe_id}"] is False
