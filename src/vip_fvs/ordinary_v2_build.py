"""Ordinary V2 BUILD composition boundary.

The private fixture runner below proves only model-free composition. It accepts
TEST_ONLY authority and explicit doubles, is intentionally not exported, and
cannot publish admission. The production supervised entrypoint is implemented
separately from this qualification seam.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import time
from pathlib import Path
from typing import Sequence


class OrdinaryV2BuildDenied(ValueError):
    """An ordinary V2 BUILD failed its closed contract."""


@dataclass(frozen=True)
class OrdinaryV2BuildReceipt:
    generation_id: str
    revision_id: str
    attempt_id: str
    signed_reservation_id: str
    reservation_record_sha256: str
    workload_sha256: str
    window_fingerprints: tuple[str, ...]
    seal_receipt: dict[str, object]
    test_only: bool
    admission_state: str = "NOT_ADMITTED"
    semantic_quality: str = "NOT_OBSERVED"


def _build_prepared_video_revision_for_test(
    *, model_root: str | Path, direct_identity: object, profiles: Sequence[object],
    release: object, reservation: object, binding: object, expected_scope: object,
    video_spec: object, windows: Sequence[object], sentence_transformer_cls: object,
    torch_module: object, index_root: Path,
) -> OrdinaryV2BuildReceipt:
    """Compose the real shared loader and persistence path with local TEST_ONLY seams."""
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization,
        build_video_identity, open_video_revision, resume_video_finalization,
        video_revision_paths,
    )
    from .eg2_candidate_identity import _ordinary_v2_build_test_scope
    from .eg2_model_loader import load_controlled_local_eg2_runtime
    from .eg2_runtime import OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from .local_semantic import CheckedRealEG2Runtime
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL,
    )
    from .source_authority.contracts import OrdinaryV2BuildScope
    import numpy as np

    if (type(release) is not VerifiedOrdinaryV2BuildRelease or release._seal is not _RELEASE_SEAL
            or not release.test_only or type(reservation) is not OrdinaryV2BuildReservation
            or reservation._seal is not _RESERVATION_SEAL or not reservation.test_only
            or type(expected_scope) is not OrdinaryV2BuildScope
            or release.payload.scope != expected_scope):
        raise OrdinaryV2BuildDenied("TEST_ONLY_FIXTURE_AUTHORITY_REQUIRED")
    if type(video_spec) is not VideoBuildSpec or not isinstance(index_root, Path):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_OR_ROOT_INVALID")
    windows = tuple(windows)
    if (not windows or any(type(window) is not OrderedVideoWindow for window in windows)
            or len(windows) != len(expected_scope.window_fingerprints)):
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_SET_INVALID")
    workload = build_video_identity(video_spec)
    paths = video_revision_paths(index_root, workload.video_generation_id, workload.video_revision_id)
    if (str(index_root) != expected_scope.output_root
            or workload.video_generation_id != expected_scope.generation_id
            or workload.video_revision_id != expected_scope.revision_id
            or tuple(item["window_fingerprint"] for item in workload.expected_coverage)
            != expected_scope.window_fingerprints):
        raise OrdinaryV2BuildDenied("FIXTURE_WORKLOAD_EXPECTATION_MISMATCH")
    from .eg2_runtime import ordered_video_window_fingerprint
    actual_fingerprints = tuple(ordered_video_window_fingerprint(window) for window in windows)
    if actual_fingerprints != expected_scope.window_fingerprints:
        raise OrdinaryV2BuildDenied("FIXTURE_WINDOW_ORDER_OR_IDENTITY_MISMATCH")
    frame_ids = tuple(frame.frame_id for window in windows for frame in window.frames)
    if frame_ids != expected_scope.prepared_frame_ids:
        raise OrdinaryV2BuildDenied("FIXTURE_PREPARED_FRAME_SET_MISMATCH")
    if len(windows) > expected_scope.max_encoded_inputs or expected_scope.max_model_loads != 1:
        raise OrdinaryV2BuildDenied("FIXTURE_SIGNED_BUDGET_INVALID")

    processor_observations: list[dict[str, object]] = []
    model_entry_observations: list[dict[str, object]] = []
    with _ordinary_v2_build_test_scope(release, reservation):
        _point_runtime, video_runtime = load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=expected_scope.model_revision,
            weights_sha256=expected_scope.weights_sha256, processor_digest=expected_scope.processor_digest,
            processor_observations_out=processor_observations,
            artifact_inventory_sha256=expected_scope.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=direct_identity,
            expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_scope.to_dict(), model_entry_observations_out=model_entry_observations,
            _sentence_transformer_cls=sentence_transformer_cls, _torch_module=torch_module,
            _offline_override_for_test=True,
        )
    if type(video_runtime) is not CheckedRealEG2Runtime or video_runtime.profile.representation_kind != "VIDEO_WINDOW":
        raise OrdinaryV2BuildDenied("FIXTURE_VIDEO_RUNTIME_NOT_CONTROLLED")

    # A separate explicit test-only encoder preserves actual shared loader
    # construction while keeping model internals and image payloads synthetic.
    def fixture_encoder(values):
        submitted = tuple(values)
        vectors = np.zeros((len(submitted), video_runtime.profile.dimension), dtype=np.float32)
        vectors[:, 0] = 1.0
        return VideoEmbeddingBatch(
            vectors,
            tuple(ProcessorReceipt(
                ordered_video_window_fingerprint(window), tuple(frame.frame_id for frame in window.frames),
                tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames), None,
                "preflight", None, None,
            ) for window in submitted),
        )

    video_runtime = replace(video_runtime, video_encoder=fixture_encoder)
    started = time.monotonic()
    with open_video_revision(paths, workload, create=True) as store:
        for ordinal, window in enumerate(windows):
            if time.monotonic() - started >= expected_scope.max_wall_clock_seconds:
                raise OrdinaryV2BuildDenied("FIXTURE_BUILD_DEADLINE_EXCEEDED")
            batch = video_runtime.encode_video_windows((window,))
            if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
                raise OrdinaryV2BuildDenied("FIXTURE_ENCODER_RETURN_CONTRACT_INVALID")
            expected = workload.expected_coverage[ordinal]
            append_video_window(store, window, batch.receipts[0], expected["occurrence_bindings"], batch.vectors[0])
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, workload)
    return OrdinaryV2BuildReceipt(
        workload.video_generation_id, workload.video_revision_id, expected_scope.attempt_id,
        expected_scope.reservation_id, reservation.record_sha256, expected_scope.workload_sha256,
        actual_fingerprints, seal, True,
    )


__all__ = ["OrdinaryV2BuildDenied", "OrdinaryV2BuildReceipt"]
