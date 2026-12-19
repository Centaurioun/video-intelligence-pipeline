"""Pure ordered-video input and output contracts for injected video encoders.

Payload references are opaque and remain shallowly immutable inside the frozen
dataclasses; this module never inspects or transforms them.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Literal

import numpy as np


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True)
class OrderedVideoFrame:
    frame_id: str
    pts: int
    decoded_input_sha256: str
    payload: object


@dataclass(frozen=True)
class OrderedVideoWindow:
    source_sha256: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    construction_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    frames: tuple[OrderedVideoFrame, ...]


@dataclass(frozen=True)
class ProcessorReceipt:
    window_fingerprint: str
    frame_ids: tuple[str, ...]
    decoded_input_sha256s: tuple[str, ...]
    retained_frame_count: int
    output_frame_ids: tuple[str, ...] | None
    evidence_scope: Literal["preflight", "forward_bound"]
    processor_tensor_sha256: str | None
    model_consumed_tensor_sha256: str | None


@dataclass(frozen=True)
class VideoEmbeddingBatch:
    vectors: np.ndarray
    receipts: tuple[ProcessorReceipt, ...]


def _require_video_entry_correspondence(
    processor_observations: Sequence[dict[str, object]],
    model_entry_observations: Sequence[dict[str, object]],
) -> None:
    """Require one ordered, complete model-entry match for every video window."""
    processor_rows = [row for row in processor_observations if row.get("modality") == "video"]
    entry_rows = [row for row in model_entry_observations if "video_correspondence" in row]
    required = {"num_frames_per_video", "pixel_values_videos", "video_position_ids"}
    if (not processor_rows or len(processor_rows) != len(entry_rows)
            or any(row.get("scope") != "model_entry_arguments" for row in model_entry_observations)):
        raise ValueError("REAL_EG2_VIDEO_ENTRY_OBSERVATION_MISSING_OR_AMBIGUOUS")
    processor_ids = [row.get("window_fingerprint") for row in processor_rows]
    entry_ids = [row.get("video_correspondence", {}).get("window_fingerprint") for row in entry_rows]
    if (any(not isinstance(value, str) or not value for value in processor_ids + entry_ids)
            or len(set(processor_ids)) != len(processor_ids)
            or len(set(entry_ids)) != len(entry_ids)
            or processor_ids != entry_ids):
        raise ValueError("REAL_EG2_VIDEO_ENTRY_WINDOW_ORDER_OR_IDENTITY_MISMATCH")
    for processor, entry in zip(processor_rows, entry_rows, strict=True):
        correspondence = entry.get("video_correspondence")
        if not isinstance(correspondence, dict):
            raise ValueError("REAL_EG2_VIDEO_ENTRY_CORRESPONDENCE_INVALID")
        frame_count = processor.get("input_frames")
        if (type(frame_count) is not int or frame_count <= 0
                or processor.get("measured_num_frames_per_video") != frame_count
                or correspondence.get("expected_frame_count") != frame_count
                or correspondence.get("observed_frame_counts") != [frame_count]
                or correspondence.get("matched") is not True):
            raise ValueError("REAL_EG2_VIDEO_ENTRY_FRAME_COUNT_OR_MATCH_MISMATCH")
        tensors = correspondence.get("tensors")
        if not isinstance(tensors, dict) or set(tensors) != required:
            raise ValueError("REAL_EG2_VIDEO_ENTRY_TENSOR_SET_INVALID")
        for name in required:
            evidence = tensors[name]
            expected_rows = 1 if name == "num_frames_per_video" else frame_count
            if (not isinstance(evidence, dict)
                    or not isinstance(evidence.get("shape"), list)
                    or not evidence["shape"]
                    or evidence["shape"][0] != expected_rows
                    or not isinstance(evidence.get("expected_row_sha256"), list)
                    or len(evidence["expected_row_sha256"]) != expected_rows
                    or evidence.get("expected_row_sha256") != evidence.get("observed_row_sha256")):
                raise ValueError("REAL_EG2_VIDEO_ENTRY_TENSOR_CORRESPONDENCE_INVALID:" + name)
            conversion = evidence.get("dtype_conversion")
            if conversion is not None and (
                name != "pixel_values_videos" or not isinstance(conversion, dict)
                or conversion.get("from") not in {"torch.float32", "torch.float64"}
                or conversion.get("to") not in {"torch.float16", "torch.bfloat16", "torch.float32"}
            ):
                raise ValueError("REAL_EG2_VIDEO_ENTRY_DTYPE_CONVERSION_INVALID:" + name)


EncodeVideoWindows = Callable[[Sequence[OrderedVideoWindow]], VideoEmbeddingBatch]


def ordered_video_window_fingerprint(window: OrderedVideoWindow) -> str:
    """Hash window identity, provenance and ordered decoded-frame identities."""
    identity = {
        "source_sha256": window.source_sha256,
        "stream_index": window.stream_index,
        "start_pts": window.start_pts,
        "end_pts_exclusive": window.end_pts_exclusive,
        "timebase_num": window.timebase_num,
        "timebase_den": window.timebase_den,
        "construction_id": window.construction_id,
        "sampling_policy_id": window.sampling_policy_id,
        "sampling_policy_version": window.sampling_policy_version,
        "frames": [
            {
                "frame_id": frame.frame_id,
                "pts": frame.pts,
                "decoded_input_sha256": frame.decoded_input_sha256,
            }
            for frame in window.frames
        ],
    }
    encoded = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def encode_video_windows_checked(
    windows: Sequence[OrderedVideoWindow],
    encoder: EncodeVideoWindows,
    *,
    expected_dimension: int,
    normalization_tolerance: float,
) -> VideoEmbeddingBatch:
    """Validate ordered windows and the injected whole-window encoder result."""
    if not isinstance(windows, Sequence) or isinstance(windows, (str, bytes)) or not windows:
        raise ValueError("windows must be a nonempty sequence")
    if type(expected_dimension) is not int or expected_dimension <= 0:
        raise ValueError("expected_dimension must be a positive integer")
    if (isinstance(normalization_tolerance, bool)
            or not isinstance(normalization_tolerance, (int, float))):
        raise ValueError("normalization_tolerance must be finite and nonnegative")
    try:
        tolerance = float(normalization_tolerance)
    except OverflowError as exc:
        raise ValueError("normalization_tolerance must be finite and representable") from exc
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("normalization_tolerance must be finite and nonnegative")
    if not callable(encoder):
        raise ValueError("encoder must be callable")

    submitted = tuple(windows)
    fingerprints = tuple(_validate_window(window) for window in submitted)
    batch = encoder(submitted)
    _validate_batch(batch, submitted, fingerprints, expected_dimension, tolerance)
    return batch


def _validate_window(window: OrderedVideoWindow) -> str:
    if not isinstance(window, OrderedVideoWindow):
        raise ValueError("every item must be an OrderedVideoWindow")
    if not _is_sha256(window.source_sha256):
        raise ValueError("source_sha256 must be a lowercase SHA-256 digest")
    if type(window.stream_index) is not int or not 0 <= window.stream_index <= (1 << 63) - 1:
        raise ValueError("stream_index must be a nonnegative signed 64-bit integer")
    if (type(window.start_pts) is not int or not -(1 << 63) <= window.start_pts <= (1 << 63) - 1):
        raise ValueError("start_pts must be a signed 64-bit integer")
    if (type(window.end_pts_exclusive) is not int
            or not -(1 << 63) <= window.end_pts_exclusive <= (1 << 63) - 1
            or window.end_pts_exclusive <= window.start_pts):
        raise ValueError("window must have a valid nonempty half-open PTS interval")
    if (type(window.timebase_num) is not int or window.timebase_num <= 0
            or type(window.timebase_den) is not int or window.timebase_den <= 0
            or window.timebase_num > (1 << 63) - 1 or window.timebase_den > (1 << 63) - 1):
        raise ValueError("timebase must be a positive rational")
    if not _nonempty_text(window.construction_id) or not _nonempty_text(window.sampling_policy_id):
        raise ValueError("construction and sampling policy provenance must be nonempty")
    if type(window.sampling_policy_version) is not int or window.sampling_policy_version <= 0:
        raise ValueError("sampling_policy_version must be positive")
    if not isinstance(window.frames, tuple) or not window.frames:
        raise ValueError("frames must be a nonempty tuple")

    ids: set[str] = set()
    previous_pts: int | None = None
    for frame in window.frames:
        if not isinstance(frame, OrderedVideoFrame):
            raise ValueError("every frame must be an OrderedVideoFrame")
        if not _nonempty_text(frame.frame_id) or frame.frame_id in ids:
            raise ValueError("frame IDs must be nonempty and unique")
        ids.add(frame.frame_id)
        if type(frame.pts) is not int or not -(1 << 63) <= frame.pts <= (1 << 63) - 1:
            raise ValueError("frame PTS must be a signed 64-bit integer")
        if not _is_sha256(frame.decoded_input_sha256):
            raise ValueError("decoded input identity must be a SHA-256 digest")
        if not window.start_pts <= frame.pts < window.end_pts_exclusive:
            raise ValueError("frame PTS must be inside the window half-open interval")
        if previous_pts is not None and frame.pts <= previous_pts:
            raise ValueError("frame PTS values must be strictly increasing")
        previous_pts = frame.pts
    return ordered_video_window_fingerprint(window)


def _validate_batch(
    batch: VideoEmbeddingBatch,
    windows: tuple[OrderedVideoWindow, ...],
    fingerprints: tuple[str, ...],
    dimension: int,
    tolerance: float,
) -> None:
    if not isinstance(batch, VideoEmbeddingBatch):
        raise ValueError("encoder must return a VideoEmbeddingBatch")
    vectors = batch.vectors
    if not isinstance(vectors, np.ndarray) or vectors.shape != (len(windows), dimension):
        raise ValueError("embedding matrix must have one expected-width row per window")
    if not np.issubdtype(vectors.dtype, np.floating):
        raise ValueError("embedding matrix must have a floating dtype")
    if not np.isfinite(vectors).all():
        raise ValueError("embedding matrix values must be finite")
    norms = np.linalg.norm(vectors.astype(np.float64, copy=False), axis=1)
    if np.any(norms == 0) or np.any(np.abs(norms - 1.0) > tolerance):
        raise ValueError("each embedding row must be unit-normalized within tolerance")

    if not isinstance(batch.receipts, tuple) or len(batch.receipts) != len(windows):
        raise ValueError("there must be exactly one receipt per window")
    for window, fingerprint, receipt in zip(windows, fingerprints, batch.receipts):
        if not isinstance(receipt, ProcessorReceipt):
            raise ValueError("every receipt must be a ProcessorReceipt")
        frame_ids = tuple(frame.frame_id for frame in window.frames)
        frame_digests = tuple(frame.decoded_input_sha256 for frame in window.frames)
        if receipt.window_fingerprint != fingerprint:
            raise ValueError("receipt fingerprint does not bind the submitted window")
        if receipt.frame_ids != frame_ids or receipt.decoded_input_sha256s != frame_digests:
            raise ValueError("receipt frame identities and order must match the submitted window")
        if type(receipt.retained_frame_count) is not int or receipt.retained_frame_count != len(frame_ids):
            raise ValueError("receipt retained frame count must match selected frames")
        if receipt.output_frame_ids is not None and receipt.output_frame_ids != frame_ids:
            raise ValueError("output frame IDs must preserve the selected order")
        if receipt.evidence_scope == "preflight":
            if receipt.processor_tensor_sha256 is not None or receipt.model_consumed_tensor_sha256 is not None:
                raise ValueError("preflight cannot claim consumed tensor evidence")
        elif receipt.evidence_scope == "forward_bound":
            if (not _is_sha256(receipt.processor_tensor_sha256)
                    or not _is_sha256(receipt.model_consumed_tensor_sha256)):
                raise ValueError("forward_bound requires explicit tensor digests")
        else:
            raise ValueError("unknown evidence scope")


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class EG2ResourceLimits:
    max_encoded_inputs: int = 16
    max_model_loads: int = 1
    max_wall_clock_seconds: float = 60.0
    max_rss_bytes: int = 6 * 1024**3
    max_mps_driver_bytes: int = 8 * 1024**3
    max_temp_bytes: int = 64 * 1024**2


@dataclass(frozen=True)
class EG2InputLedgerEntry:
    operation: Literal["text", "image", "video"]
    unit_count: int
    retained_frame_count: int | None
    status: Literal["RESERVED", "EXECUTED", "REFUSED_PRE_INVOKE", "FAILED", "STOPPED_BUDGET"]
    evidence_scope: Literal["preflight", "forward_bound"] | None = None
    reason: str | None = None


@dataclass(frozen=True)
class EG2ResourceSnapshot:
    elapsed_seconds: float
    peak_rss_bytes: int
    mps_allocated_bytes: int | None
    mps_driver_bytes: int | None
    temp_bytes: int


class EG2QualificationSession:
    """Bounded P1.3 qualification ledger and terminal-stop resource controller."""

    def __init__(
        self,
        limits: EG2ResourceLimits | None = None,
        *,
        campaign_id: str = "vip07-p13-eg2-campaign",
    ) -> None:
        if not isinstance(campaign_id, str) or not campaign_id.strip():
            raise ValueError("EG2_CAMPAIGN_ID_REQUIRED")
        self.limits = limits or EG2ResourceLimits()
        self.campaign_id = campaign_id
        self.model_loads = 0
        self.model_loaded = False
        self.encoded_inputs = 0
        self.ledger: list[EG2InputLedgerEntry] = []
        self.resource_snapshots: list[EG2ResourceSnapshot] = []
        self.budget_violated = False
        self.terminal_stopped = False
        self.stop_reason: str | None = None
        self.last_qualification_predicates: dict[str, object] = {}

    def _ensure_active(self) -> None:
        if self.terminal_stopped:
            raise ValueError("EG2_CAMPAIGN_TERMINALLY_STOPPED")

    def _trip_stop(self, reason: str) -> None:
        self.budget_violated = True
        self.terminal_stopped = True
        if self.stop_reason is None:
            self.stop_reason = reason

    def record_model_load(self) -> None:
        self._ensure_active()
        if self.model_loads + 1 > self.limits.max_model_loads:
            self._trip_stop("EG2_MODEL_LOAD_LIMIT_EXCEEDED")
            raise ValueError("EG2_MODEL_LOAD_LIMIT_EXCEEDED")
        self.model_loads += 1

    def execute_model_load(self, loader_fn: Callable[[], object]) -> object:
        """Count model load before invocation; mark model_loaded only on success."""
        self.record_model_load()
        try:
            result = loader_fn()
        except Exception as exc:
            self._trip_stop(f"EG2_MODEL_LOAD_FAILED:{type(exc).__name__}")
            raise
        self.model_loaded = True
        return result

    def reserve_inputs(
        self,
        operation: Literal["text", "image", "video"],
        unit_count: int,
        *,
        retained_frame_count: int | None = None,
        evidence_scope: Literal["preflight", "forward_bound"] | None = None,
    ) -> None:
        self._ensure_active()
        if type(unit_count) is not int or unit_count <= 0:
            raise ValueError("EG2_INPUT_COUNT_INVALID")
        if self.encoded_inputs + unit_count > self.limits.max_encoded_inputs:
            self._trip_stop("EG2_INPUT_BUDGET_EXCEEDED")
            self.ledger.append(
                EG2InputLedgerEntry(
                    operation=operation,
                    unit_count=unit_count,
                    retained_frame_count=retained_frame_count,
                    status="STOPPED_BUDGET",
                    evidence_scope=evidence_scope,
                    reason="EG2_INPUT_BUDGET_EXCEEDED",
                )
            )
            raise ValueError("EG2_INPUT_BUDGET_EXCEEDED")
        self.encoded_inputs += unit_count
        self.ledger.append(
            EG2InputLedgerEntry(
                operation=operation,
                unit_count=unit_count,
                retained_frame_count=retained_frame_count,
                status="RESERVED",
                evidence_scope=evidence_scope,
            )
        )

    def execute_operation(
        self,
        operation: Literal["text", "image", "video"],
        unit_count: int,
        fn: Callable[[], object],
        *,
        retained_frame_count: int | None = None,
        evidence_scope: Literal["preflight", "forward_bound"] | None = None,
    ) -> object:
        """Reserve budget before invocation; failed attempts consume budget and stop campaign."""
        self._ensure_active()
        if type(unit_count) is not int or unit_count <= 0:
            raise ValueError("EG2_INPUT_COUNT_INVALID")
        if self.encoded_inputs + unit_count > self.limits.max_encoded_inputs:
            self._trip_stop("EG2_INPUT_BUDGET_EXCEEDED")
            self.ledger.append(
                EG2InputLedgerEntry(
                    operation=operation,
                    unit_count=unit_count,
                    retained_frame_count=retained_frame_count,
                    status="STOPPED_BUDGET",
                    evidence_scope=evidence_scope,
                    reason="EG2_INPUT_BUDGET_EXCEEDED",
                )
            )
            raise ValueError("EG2_INPUT_BUDGET_EXCEEDED")
        self.encoded_inputs += unit_count
        try:
            result = fn()
        except Exception as exc:
            self._trip_stop(f"EG2_OPERATION_FAILED:{type(exc).__name__}")
            self.ledger.append(
                EG2InputLedgerEntry(
                    operation=operation,
                    unit_count=unit_count,
                    retained_frame_count=retained_frame_count,
                    status="FAILED",
                    evidence_scope=evidence_scope,
                    reason=str(exc) or type(exc).__name__,
                )
            )
            raise
        self.ledger.append(
            EG2InputLedgerEntry(
                operation=operation,
                unit_count=unit_count,
                retained_frame_count=retained_frame_count,
                status="EXECUTED",
                evidence_scope=evidence_scope,
            )
        )
        return result

    def record_pre_invoke_refusal(
        self,
        operation: Literal["text", "image", "video"],
        *,
        reason: str,
    ) -> None:
        self.ledger.append(
            EG2InputLedgerEntry(
                operation=operation,
                unit_count=0,
                retained_frame_count=None,
                status="REFUSED_PRE_INVOKE",
                evidence_scope=None,
                reason=reason,
            )
        )

    def check_resources(self, snapshot: EG2ResourceSnapshot) -> None:
        self._ensure_active()
        if (
            not isinstance(snapshot, EG2ResourceSnapshot)
            or isinstance(snapshot.elapsed_seconds, bool)
            or not isinstance(snapshot.elapsed_seconds, (int, float))
            or not math.isfinite(float(snapshot.elapsed_seconds))
            or float(snapshot.elapsed_seconds) < 0.0
            or type(snapshot.peak_rss_bytes) is not int
            or snapshot.peak_rss_bytes < 0
            or type(snapshot.mps_allocated_bytes) is not int
            or snapshot.mps_allocated_bytes < 0
            or type(snapshot.mps_driver_bytes) is not int
            or snapshot.mps_driver_bytes < 0
            or type(snapshot.temp_bytes) is not int
            or snapshot.temp_bytes < 0
        ):
            self._trip_stop("EG2_RESOURCE_OBSERVATION_INVALID")
            raise ValueError("EG2_RESOURCE_OBSERVATION_INVALID")
        self.resource_snapshots.append(snapshot)
        if snapshot.elapsed_seconds > self.limits.max_wall_clock_seconds:
            self._trip_stop("EG2_WALL_CLOCK_LIMIT_EXCEEDED")
            raise ValueError("EG2_WALL_CLOCK_LIMIT_EXCEEDED")
        if snapshot.peak_rss_bytes > self.limits.max_rss_bytes:
            self._trip_stop("EG2_RSS_MEMORY_LIMIT_EXCEEDED")
            raise ValueError("EG2_RSS_MEMORY_LIMIT_EXCEEDED")
        if snapshot.mps_driver_bytes > self.limits.max_mps_driver_bytes:
            self._trip_stop("EG2_MPS_MEMORY_LIMIT_EXCEEDED")
            raise ValueError("EG2_MPS_MEMORY_LIMIT_EXCEEDED")
        if snapshot.temp_bytes > self.limits.max_temp_bytes:
            self._trip_stop("EG2_TEMP_STORAGE_LIMIT_EXCEEDED")
            raise ValueError("EG2_TEMP_STORAGE_LIMIT_EXCEEDED")

    def build_failure_receipt(
        self, *, error_message: str,
        processor_observations: Sequence[dict[str, object]] = (),
        model_entry_observations: Sequence[dict[str, object]] = (),
        persistence_evidence: dict[str, object] | None = None,
        retrieval_evidence: dict[str, object] | None = None,
        operation_embedding_evidence: dict[str, object] | None = None,
        query_vector_artifacts: Sequence[dict[str, object]] = (),
        completed_stages: dict[str, object] | None = None,
        qualification_predicates: dict[str, object] | None = None,
    ) -> dict[str, object]:
        return {
            "schema_id": "vip07.real-eg2-failure-receipt.v1",
            "campaign_id": self.campaign_id,
            "terminal_stopped": True,
            "stop_reason": self.stop_reason or error_message,
            "model_loads": self.model_loads,
            "model_loaded": self.model_loaded,
            "encoded_inputs": self.encoded_inputs,
            "processor_observations": list(processor_observations),
            "model_entry_observations": list(model_entry_observations),
            "persistence_evidence": dict(persistence_evidence) if persistence_evidence else None,
            "retrieval_evidence": dict(retrieval_evidence) if retrieval_evidence else None,
            "operation_embedding_evidence": dict(operation_embedding_evidence or {}),
            "query_vector_artifacts": list(query_vector_artifacts),
            "completed_stages": dict(completed_stages or {}),
            "qualification_predicates": dict(qualification_predicates or {}),
            "internal_model_consumption": "NOT_OBSERVED",
            "resource_snapshots": [
                {
                    "elapsed_seconds": snap.elapsed_seconds,
                    "peak_rss_bytes": snap.peak_rss_bytes,
                    "mps_allocated_bytes": snap.mps_allocated_bytes,
                    "mps_driver_bytes": snap.mps_driver_bytes,
                    "temp_bytes": snap.temp_bytes,
                }
                for snap in self.resource_snapshots
            ],
            "input_ledger": [
                {
                    "operation": entry.operation,
                    "unit_count": entry.unit_count,
                    "retained_frame_count": entry.retained_frame_count,
                    "status": entry.status,
                    "evidence_scope": entry.evidence_scope,
                    "reason": entry.reason,
                }
                for entry in self.ledger
            ],
        }

    def build_qualification_receipt(
        self,
        *,
        runtime: object,
        video_runtime: object | None = None,
        artifact_inventory: Sequence[dict[str, object]],
        processor_observations: Sequence[dict[str, object]],
        persistence_evidence: dict[str, object] | None = None,
        retrieval_evidence: dict[str, object] | None = None,
        allow_nonqualifying_test_double: bool = False,
        candidate_binding_sha256: str | None = None,
        expected_point_generation_id: str | None = None,
        expected_video_generation_id: str | None = None,
        expected_video_revision_id: str | None = None,
        model_entry_observations: Sequence[dict[str, object]] = (),
        operation_embedding_evidence: dict[str, object] | None = None,
        query_vector_artifacts: Sequence[dict[str, object]] = (),
        completed_stages: dict[str, object] | None = None,
    ) -> dict[str, object]:
        from .local_semantic import CheckedRealEG2Runtime, is_controlled_real_runtime

        controlled = is_controlled_real_runtime(runtime) and (
            video_runtime is None or is_controlled_real_runtime(video_runtime)
        )
        if not controlled:
            if not allow_nonqualifying_test_double or type(runtime) is not CheckedRealEG2Runtime:
                raise ValueError("REAL_EG2_TEST_DOUBLE_CANNOT_QUALIFY")
        executed_ops = {entry.operation for entry in self.ledger if entry.status == "EXECUTED"}
        video_profile = video_runtime.profile if video_runtime is not None else runtime.profile
        inv_sha = hashlib.sha256(
            json.dumps(list(artifact_inventory), sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest() if artifact_inventory else None
        distinct_profiles = (
            video_runtime is not None
            and runtime.profile.profile_fingerprint != video_profile.profile_fingerprint
        )
        versioned = getattr(runtime.profile, "representation_identity", None) is not None
        inv_committed = (
            inv_sha is not None
            and runtime.profile.artifact_inventory_sha256 == inv_sha
            and video_profile.artifact_inventory_sha256 == inv_sha
        )
        predicates = {
            "campaign_not_terminal": not self.terminal_stopped,
            "resource_budget_not_violated": not self.budget_violated,
            "model_loaded": self.model_loaded,
            "exactly_one_model_load": self.model_loads == 1,
            "positive_encoded_input_count": self.encoded_inputs > 0,
            "text_image_video_operations_executed": {"text", "image", "video"}.issubset(executed_ops),
            "artifact_inventory_present": bool(artifact_inventory),
            "processor_observations_present": bool(processor_observations),
            "resource_observations_present": bool(self.resource_snapshots),
            "persistence_evidence_present": isinstance(persistence_evidence, dict),
            "retrieval_evidence_present": isinstance(retrieval_evidence, dict),
            "point_retrieval_has_hits": isinstance(retrieval_evidence, dict) and retrieval_evidence.get("point_hit_count", 0) > 0,
            "video_retrieval_has_hits": isinstance(retrieval_evidence, dict) and retrieval_evidence.get("video_hit_count", 0) > 0,
            "provisional_admission_refused": isinstance(retrieval_evidence, dict) and retrieval_evidence.get("incompatible_synthetic_read_refused") is True,
            "incompatible_profile_refused_at_retrieval": isinstance(retrieval_evidence, dict) and retrieval_evidence.get("incompatible_profile_read_refused") is True,
            "point_video_profiles_are_distinct": bool(distinct_profiles),
            "controlled_runtime_inventory_committed": not controlled or inv_committed,
        }
        if versioned:
            from .eg2_qualification import _v2_negative_probe_predicates
            probe_results = retrieval_evidence.get("negative_probe_results") if isinstance(retrieval_evidence, dict) else None
            predicates.update(_v2_negative_probe_predicates(probe_results))
        failed = [name for name, passed in predicates.items() if not passed]
        self.last_qualification_predicates = {
            "predicates": predicates,
            "failed_predicate_ids": failed,
            "qualification_failure_class": "REAL_EG2_QUALIFICATION_INCOMPLETE" if failed else None,
        }
        if failed:
            raise ValueError("REAL_EG2_QUALIFICATION_INCOMPLETE")
        is_qualified = bool(controlled)
        if versioned:
            try:
                _require_video_entry_correspondence(processor_observations, model_entry_observations)
                self.last_qualification_predicates["predicates"]["video_entry_correspondence_valid"] = True
            except ValueError as exc:
                self.last_qualification_predicates["predicates"]["video_entry_correspondence_valid"] = False
                self.last_qualification_predicates["failed_predicate_ids"].append("video_entry_correspondence_valid")
                self.last_qualification_predicates["qualification_failure_class"] = "REAL_EG2_QUALIFICATION_INCOMPLETE"
                raise
        if versioned and (
            not isinstance(candidate_binding_sha256, str)
            or len(candidate_binding_sha256) != 64
            or not isinstance(expected_point_generation_id, str)
            or not isinstance(expected_video_generation_id, str)
            or not isinstance(expected_video_revision_id, str)
            or persistence_evidence.get("point_generation_id") != expected_point_generation_id
            or persistence_evidence.get("video_generation_id") != expected_video_generation_id
            or persistence_evidence.get("video_revision_id") != expected_video_revision_id
        ):
            self.last_qualification_predicates["predicates"]["candidate_binding_and_index_identities_match"] = False
            self.last_qualification_predicates["failed_predicate_ids"].append("candidate_binding_and_index_identities_match")
            self.last_qualification_predicates["qualification_failure_class"] = "REAL_EG2_V2_QUALIFICATION_BINDING_MISMATCH"
            raise ValueError("REAL_EG2_V2_QUALIFICATION_BINDING_MISMATCH")
        if versioned:
            self.last_qualification_predicates["predicates"]["candidate_binding_and_index_identities_match"] = True
            self.last_qualification_predicates["qualification_mode"] = runtime.profile.qualification_mode
        return {
            "schema_id": (
                "vip07.real-eg2-direct-modality-qualification-receipt.v2"
                if versioned else "vip07.real-eg2-qualification-receipt.v1"
            ),
            "campaign_id": self.campaign_id,
            "disposition": "QUALIFIED_REAL_EG2" if is_qualified else "MODEL_FREE_CAMPAIGN_VALIDATED",
            "qualification_mode": runtime.profile.qualification_mode,
            "operational_scope": "SYNTHETIC_ONLY" if versioned else "REAL_EG2",
            "candidate_binding_sha256": candidate_binding_sha256 if versioned else None,
            "expected_index_identities": ({
                "point_generation_id": expected_point_generation_id,
                "video_generation_id": expected_video_generation_id,
                "video_revision_id": expected_video_revision_id,
            } if versioned else None),
            "is_qualified_real_eg2": is_qualified,
            "is_test_double": not is_qualified,
            "qualification_predicates": dict(self.last_qualification_predicates),
            "authority": {
                "campaign_id": self.campaign_id,
                "limits": {
                    "max_encoded_inputs": self.limits.max_encoded_inputs,
                    "max_model_loads": self.limits.max_model_loads,
                    "max_wall_clock_seconds": self.limits.max_wall_clock_seconds,
                    "max_rss_bytes": self.limits.max_rss_bytes,
                    "max_mps_driver_bytes": self.limits.max_mps_driver_bytes,
                    "max_temp_bytes": self.limits.max_temp_bytes,
                },
            },
            "resource_enforcement": {
                "wall_clock": "timer_watchdog_plus_monotonic_checks",
                "mps_memory": "sampled_pre_post_operation_not_continuous_os_interrupt",
                "rss_memory": "sampled_pre_post_operation",
                "temp_storage": "measured_pre_post_operation",
            },
            "profile_id": runtime.profile.profile_id,
            "profile_fingerprint": runtime.profile.profile_fingerprint,
            "profiles": {
                "point_profile_fingerprint": runtime.profile.profile_fingerprint,
                "video_profile_fingerprint": video_profile.profile_fingerprint,
            },
            "model_loads": self.model_loads,
            "model_loaded": self.model_loaded,
            "encoded_inputs": self.encoded_inputs,
            "artifact_inventory": list(artifact_inventory),
            "processor_observations": list(processor_observations),
            "model_entry_observations": list(model_entry_observations) if versioned else None,
            "internal_model_consumption": "NOT_OBSERVED" if versioned else None,
            "persistence_evidence": dict(persistence_evidence),
            "retrieval_evidence": dict(retrieval_evidence),
            "operation_embedding_evidence": dict(operation_embedding_evidence or {}),
            "query_vector_artifacts": list(query_vector_artifacts),
            "completed_stages": dict(completed_stages or {}),
            "resource_snapshots": [
                {
                    "elapsed_seconds": snap.elapsed_seconds,
                    "peak_rss_bytes": snap.peak_rss_bytes,
                    "mps_allocated_bytes": snap.mps_allocated_bytes,
                    "mps_driver_bytes": snap.mps_driver_bytes,
                    "temp_bytes": snap.temp_bytes,
                }
                for snap in self.resource_snapshots
            ],
            "input_ledger": [
                {
                    "operation": entry.operation,
                    "unit_count": entry.unit_count,
                    "retained_frame_count": entry.retained_frame_count,
                    "status": entry.status,
                    "evidence_scope": entry.evidence_scope,
                    "reason": entry.reason,
                }
                for entry in self.ledger
            ],
        }
