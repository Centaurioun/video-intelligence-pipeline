"""Provenance, temporal coordinates, semantic-space isolation, and experiment contracts.

Reuses canonical VIP modules:
- `persistent_local_index.model_space` (`SemanticSpace`, `semantic_space_id`, `assert_same_space`)
- `persistent_local_index.search` (`pts_instant`)
- `gate0.labels` (`CANONICAL_TIME_DOMAINS`)
- `gate1.canonical_json` (`canonical_bytes`, `sha256_digest`)
- `gate1.contracts.types` (`EVIDENCE_CLASSES`)

Adapts pure contracts from `vip-embeddinggemma2-mediapipe-spike`:
- `main@9bcc8c0f44bcdfa275de185527859e2af73856ce:src/vip_embed_spike/profiles.py`
- `main@9bcc8c0f44bcdfa275de185527859e2af73856ce:src/vip_embed_spike/media.py`
- `ballet-mr@78a34995af8521955924200ae314b7d474107b02:src/vip_embed_spike/ballet_mr.py`
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import product
import re
from typing import Any, Literal, Mapping, Sequence

import numpy as np

from gate0.labels import CANONICAL_TIME_DOMAINS
from gate1.canonical_json import canonical_bytes, sha256_digest
from gate1.contracts.types import EVIDENCE_CLASSES
from gate3.rational import TimeBase
from persistent_local_index.model_space import (
    SemanticSpace,
    assert_same_space,
    semantic_space_id,
)
from persistent_local_index.search import pts_instant

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_SPACE_ROLES = frozenset(
    {"baseline_frozen", "adapted_isolated", "reranker_frozen_base", "synthetic_fixture"}
)
_FACTOR_NAMES = ("A", "B", "C", "D")


class SpaceIsolationError(ValueError):
    """Raised when an adapted/fine-tuned space violates isolation from baseline."""


def _is_exact_int(value: Any) -> bool:
    return type(value) is int


def _require_sha256_hex(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not _SHA256_HEX_RE.fullmatch(value):
        raise ValueError(f"INVALID_SHA256:{field_name}")


def _parse_rational(value: Any, field_name: str) -> Fraction:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"INVALID_RATIONAL:{field_name}")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, (int, str)):
        try:
            return Fraction(value)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"INVALID_RATIONAL:{field_name}") from exc
    raise ValueError(f"INVALID_RATIONAL:{field_name}")


@dataclass(frozen=True)
class TemporalCoordinate:
    """Source-native integer PTS interval and selected presentation-order frame PTS."""

    stream_index: int
    timebase_num: int
    timebase_den: int
    start_pts: int
    end_pts_exclusive: int
    selected_frame_pts: tuple[int, ...]
    allow_duplicate_pts: bool = False
    time_domain: str = "SOURCE_PTS"

    def __post_init__(self) -> None:
        if not _is_exact_int(self.stream_index) or self.stream_index < 0:
            raise ValueError("stream_index must be a non-negative integer")
        if not _is_exact_int(self.timebase_num) or self.timebase_num <= 0:
            raise ValueError("timebase_num must be a positive integer")
        if not _is_exact_int(self.timebase_den) or self.timebase_den <= 0:
            raise ValueError("timebase_den must be a positive integer")
        if not _is_exact_int(self.start_pts):
            raise ValueError("start_pts must be an exact integer")
        if not _is_exact_int(self.end_pts_exclusive):
            raise ValueError("end_pts_exclusive must be an exact integer")
        if self.end_pts_exclusive <= self.start_pts:
            raise ValueError("end_pts_exclusive must be strictly greater than start_pts")
        if not isinstance(self.allow_duplicate_pts, bool):
            raise ValueError("allow_duplicate_pts must be a bool")
        if not isinstance(self.time_domain, str) or self.time_domain not in CANONICAL_TIME_DOMAINS:
            raise ValueError(f"INVALID_TIME_DOMAIN:{self.time_domain!r}")
        if not isinstance(self.selected_frame_pts, tuple):
            raise ValueError("selected_frame_pts must be a tuple of integers")
        for pts in self.selected_frame_pts:
            if not _is_exact_int(pts):
                raise ValueError("selected_frame_pts entries must be exact integers")
            if pts < self.start_pts or pts >= self.end_pts_exclusive:
                raise ValueError("selected_frame_pts entry outside [start_pts, end_pts_exclusive)")
        if not self.allow_duplicate_pts:
            if len(set(self.selected_frame_pts)) != len(self.selected_frame_pts):
                raise ValueError("DUPLICATE_PTS_AMBIGUOUS")
            if any(
                b <= a
                for a, b in zip(self.selected_frame_pts, self.selected_frame_pts[1:])
            ):
                raise ValueError("selected_frame_pts must be strictly increasing")
        else:
            if any(
                b < a
                for a, b in zip(self.selected_frame_pts, self.selected_frame_pts[1:])
            ):
                raise ValueError("selected_frame_pts must be non-decreasing")

    def pts_rational_start(self) -> Fraction:
        return pts_instant(self.start_pts, self.timebase_num, self.timebase_den)

    def pts_rational_end(self) -> Fraction:
        return pts_instant(self.end_pts_exclusive, self.timebase_num, self.timebase_den)


@dataclass(frozen=True)
class EG2Profile:
    """Multi-scale temporal sampling and processor vision-token budget profile."""

    profile_id: str
    segment_seconds: Fraction
    stride_seconds: Fraction
    requested_frames: int
    vision_tokens_per_frame: int

    def __post_init__(self) -> None:
        if not isinstance(self.profile_id, str) or not self.profile_id:
            raise ValueError("profile_id must be a non-empty string")
        if not isinstance(self.segment_seconds, Fraction) or self.segment_seconds <= 0:
            raise ValueError("segment_seconds must be a positive Fraction")
        if not isinstance(self.stride_seconds, Fraction) or self.stride_seconds <= 0:
            raise ValueError("stride_seconds must be a positive Fraction")
        if not _is_exact_int(self.requested_frames) or self.requested_frames <= 0:
            raise ValueError("requested_frames must be a positive integer")
        if not _is_exact_int(self.vision_tokens_per_frame) or self.vision_tokens_per_frame <= 0:
            raise ValueError("vision_tokens_per_frame must be a positive integer")


DEFAULT_EG2_PROFILES: dict[str, EG2Profile] = {
    "FINE": EG2Profile(
        profile_id="FINE",
        segment_seconds=Fraction(1),
        stride_seconds=Fraction(1),
        requested_frames=32,
        vision_tokens_per_frame=140,
    ),
    "ACTION": EG2Profile(
        profile_id="ACTION",
        segment_seconds=Fraction(5),
        stride_seconds=Fraction(5),
        requested_frames=40,
        vision_tokens_per_frame=140,
    ),
    "CONTEXT": EG2Profile(
        profile_id="CONTEXT",
        segment_seconds=Fraction(10),
        stride_seconds=Fraction(10),
        requested_frames=32,
        vision_tokens_per_frame=140,
    ),
}


@dataclass(frozen=True)
class SpaceBinding:
    """Immutable semantic-space identity bound to an experiment arm and role."""

    space: SemanticSpace
    space_id: str
    arm_id: str
    space_role: Literal[
        "baseline_frozen",
        "adapted_isolated",
        "reranker_frozen_base",
        "synthetic_fixture",
    ]
    base_space_id: str | None = None
    checkpoint_sha256: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.space, SemanticSpace):
            raise ValueError("space must be a SemanticSpace instance")
        expected_id = semantic_space_id(self.space)
        if self.space_id != expected_id:
            raise SpaceIsolationError("SPACE_ID_MISMATCH")
        if not isinstance(self.arm_id, str) or not self.arm_id:
            raise ValueError("arm_id must be a non-empty string")
        if self.space_role not in _SPACE_ROLES:
            raise ValueError(f"INVALID_SPACE_ROLE:{self.space_role!r}")
        if self.base_space_id is not None:
            _require_sha256_hex(self.base_space_id, "base_space_id")
        if self.checkpoint_sha256 is not None:
            _require_sha256_hex(self.checkpoint_sha256, "checkpoint_sha256")


def build_eg2_space(
    *,
    model_identity: str = "google/embeddinggemma-2",
    frozen_revision: str,
    weights_sha256: str,
    processor_digest: str,
    image_preprocessing_digest: str,
    text_preprocessing_contract: str,
    embedding_dim: int = 768,
    dtype: str = "float32",
    normalization: str = "l2",
    arm_id: str,
    space_role: str,
    base_space_id: str | None = None,
    checkpoint_sha256: str | None = None,
) -> SpaceBinding:
    """Build a deterministically identified SpaceBinding wrapping SemanticSpace."""
    for field_name, val in (
        ("model_identity", model_identity),
        ("frozen_revision", frozen_revision),
        ("weights_sha256", weights_sha256),
        ("processor_digest", processor_digest),
        ("image_preprocessing_digest", image_preprocessing_digest),
        ("text_preprocessing_contract", text_preprocessing_contract),
        ("dtype", dtype),
        ("normalization", normalization),
    ):
        if not isinstance(val, str) or not val:
            raise ValueError(f"{field_name} must be a non-empty string")
    if not _is_exact_int(embedding_dim) or embedding_dim <= 0:
        raise ValueError("embedding_dim must be a positive integer")
    space = SemanticSpace(
        model_identity=model_identity,
        frozen_revision=frozen_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        text_preprocessing_contract=text_preprocessing_contract,
        embedding_dim=embedding_dim,
        dtype=dtype,
        normalization=normalization,
    )
    space_id = semantic_space_id(space)
    return SpaceBinding(
        space=space,
        space_id=space_id,
        arm_id=arm_id,
        space_role=space_role,  # type: ignore[arg-type]
        base_space_id=base_space_id,
        checkpoint_sha256=checkpoint_sha256,
    )


def assert_space_isolated(baseline: SpaceBinding, adapted: SpaceBinding) -> None:
    """Fail closed if an adapted/fine-tuned arm shares the baseline semantic space."""
    if baseline.space_role != "baseline_frozen":
        raise SpaceIsolationError(
            f"BASELINE_ROLE_REQUIRED:got={baseline.space_role!r}"
        )
    if adapted.space_role == "baseline_frozen":
        raise SpaceIsolationError("ADAPTED_CANNOT_SHARE_BASELINE_ROLE")
    if adapted.space_id == baseline.space_id:
        raise SpaceIsolationError(
            f"SPACE_ISOLATION_VIOLATION:space_id={adapted.space_id!r}"
        )
    if adapted.base_space_id is not None and adapted.base_space_id == adapted.space_id:
        raise SpaceIsolationError(
            f"SPACE_ISOLATION_VIOLATION:base_space_id==space_id:{adapted.space_id!r}"
        )
    try:
        assert_same_space(baseline.space, adapted.space)
    except ValueError:
        return
    raise SpaceIsolationError("SPACE_ISOLATION_VIOLATION:identical_semantic_space")


def assert_query_candidate_compatible(
    query_space_id: str, candidate_space_id: str
) -> None:
    """Fail closed on cross-space query vs candidate similarity comparison."""
    if not isinstance(query_space_id, str) or not query_space_id:
        raise SpaceIsolationError("INVALID_QUERY_SPACE_ID")
    if not isinstance(candidate_space_id, str) or not candidate_space_id:
        raise SpaceIsolationError("INVALID_CANDIDATE_SPACE_ID")
    if query_space_id != candidate_space_id:
        raise SpaceIsolationError(
            f"SEMANTIC_SPACE_MISMATCH:query={query_space_id!r}:candidate={candidate_space_id!r}"
        )


@dataclass(frozen=True)
class ExperimentManifest:
    """Digest-bound provenance manifest for an experiment arm run."""

    manifest_id: str
    run_id: str
    arm_id: str
    space_id: str
    profile_id: str
    code_sha256: str
    dataset_digest: str
    split_digest: str
    r3_1_reconciliation_status: str = "PENDING_OWNER_R3_1_DOCS"
    synthetic_only: bool = True
    execution_status: str = "SYNTHETIC_ONLY"
    evidence_class: str | None = None
    temporal_coordinates_verified: bool = False
    negative_results_preserved: bool = True
    config_digest: str = ""

    def __post_init__(self) -> None:
        for field_name in (
            "manifest_id",
            "run_id",
            "arm_id",
            "space_id",
            "profile_id",
            "code_sha256",
            "dataset_digest",
            "split_digest",
            "r3_1_reconciliation_status",
            "execution_status",
        ):
            val = getattr(self, field_name)
            if not isinstance(val, str) or not val:
                raise ValueError(f"{field_name} must be a non-empty string")
        for flag_name in (
            "synthetic_only",
            "temporal_coordinates_verified",
            "negative_results_preserved",
        ):
            if not isinstance(getattr(self, flag_name), bool):
                raise ValueError(f"{flag_name} must be a bool")

        if self.synthetic_only or self.execution_status == "NOT_OBSERVED":
            if self.evidence_class is not None:
                raise ValueError(
                    "evidence_class must be None when synthetic_only=True or execution_status=='NOT_OBSERVED'"
                )
        else:
            if self.evidence_class not in EVIDENCE_CLASSES:
                raise ValueError(
                    f"INVALID_EVIDENCE_CLASS:{self.evidence_class!r}"
                )

        if not self.config_digest:
            payload = asdict(self)
            payload.pop("config_digest", None)
            object.__setattr__(self, "config_digest", sha256_digest(payload))
        else:
            _require_sha256_hex(self.config_digest, "config_digest")


def validate_pts_manifest(manifest: Mapping[str, Any]) -> None:
    """Fail-closed pure-Python validator for source PTS manifest payloads."""
    if not isinstance(manifest, Mapping):
        raise ValueError("manifest must be a mapping")
    schema_version = manifest.get("schema_version")
    if not _is_exact_int(schema_version) or schema_version != 1:
        raise ValueError("INVALID_MANIFEST_SCHEMA_VERSION")
    source_sha256 = manifest.get("source_sha256")
    if not isinstance(source_sha256, str) or not source_sha256:
        raise ValueError("INVALID_MANIFEST_SOURCE_SHA256")
    if manifest.get("video_stream_selector") != "v:0":
        raise ValueError("INVALID_VIDEO_STREAM_SELECTOR")

    stream_index = manifest.get("stream_index")
    if not _is_exact_int(stream_index) or stream_index < 0:
        raise ValueError("INVALID_STREAM_INDEX")
    first_pts = manifest.get("first_pts")
    if not _is_exact_int(first_pts):
        raise ValueError("INVALID_FIRST_PTS")

    width = manifest.get("width")
    height = manifest.get("height")
    if not _is_exact_int(width) or width <= 0 or not _is_exact_int(height) or height <= 0:
        raise ValueError("INVALID_DIMENSIONS")

    time_base = _parse_rational(manifest.get("time_base"), "time_base")
    if time_base <= 0:
        raise ValueError("time_base must be positive")
    duration = _parse_rational(manifest.get("duration"), "duration")
    if duration <= 0:
        raise ValueError("duration must be positive")
    coverage = _parse_rational(manifest.get("coverage_seconds"), "coverage_seconds")
    if coverage <= 0 or coverage > duration:
        raise ValueError("coverage_seconds must satisfy 0 < coverage_seconds <= duration")

    complete = manifest.get("complete")
    if not isinstance(complete, bool):
        raise ValueError("complete must be a bool")
    if complete and coverage < duration:
        raise ValueError("complete manifest cannot have coverage_seconds < duration")

    coverage_end_pts = manifest.get("coverage_end_pts")
    if not _is_exact_int(coverage_end_pts):
        raise ValueError("coverage_end_pts must be an exact integer")
    expected_end_pts = first_pts + round(coverage / time_base)
    if coverage_end_pts != expected_end_pts:
        raise ValueError(
            f"COVERAGE_END_PTS_MISMATCH:{coverage_end_pts}!={expected_end_pts}"
        )

    frame_records = manifest.get("frame_records")
    if (
        not isinstance(frame_records, Sequence)
        or isinstance(frame_records, (str, bytes))
        or not frame_records
    ):
        raise ValueError("frame_records must be a non-empty sequence")

    pairs: list[tuple[int, int]] = []
    for index, record in enumerate(frame_records):
        if not isinstance(record, Mapping):
            raise ValueError("each frame_record must be a mapping")
        for key in ("presentation_ordinal", "ffprobe_ordinal", "pts"):
            if not _is_exact_int(record.get(key)):
                raise ValueError(f"frame_record.{key} must be an exact integer")
        if record["presentation_ordinal"] != index:
            raise ValueError("presentation_ordinal must equal 0..N-1 index")
        pairs.append((record["pts"], record["ffprobe_ordinal"]))

    if pairs != sorted(pairs):
        raise ValueError("frame_records must be strictly sorted by (pts, ffprobe_ordinal)")
    pts_only = [pts for pts, _ in pairs]
    if len(set(pts_only)) != len(pts_only):
        raise ValueError("DUPLICATE_PTS_AMBIGUOUS")


def hash_ordered_frames(frames: Sequence[np.ndarray]) -> str:
    """Hash exact contiguous RGB array bytes, including shape, dtype, and order."""
    if not frames:
        raise ValueError("at least one frame is required")
    digest = sha256()
    digest.update(len(frames).to_bytes(8, "big"))
    for frame in frames:
        array = np.ascontiguousarray(frame)
        digest.update(array.dtype.str.encode("ascii"))
        digest.update(repr(array.shape).encode("ascii"))
        digest.update(array.tobytes(order="C"))
    return digest.hexdigest()


def repeatability_summary(vectors: Sequence[np.ndarray]) -> dict[str, Any]:
    """Summarize exact and numeric differences relative to the first vector."""
    if len(vectors) < 2:
        raise ValueError("at least two vectors are required")
    arrays = [np.asarray(vector) for vector in vectors]
    reference = arrays[0]
    if reference.ndim != 1 or reference.size == 0:
        raise ValueError("vectors must be nonempty one-dimensional arrays")
    if any(array.shape != reference.shape for array in arrays[1:]):
        raise ValueError("all vectors must have the same shape")
    if any(not np.isfinite(array).all() for array in arrays):
        raise ValueError("vectors must contain only finite values")

    reference_bytes = np.ascontiguousarray(reference).tobytes()
    bitwise_equal = all(
        array.dtype == reference.dtype
        and np.ascontiguousarray(array).tobytes() == reference_bytes
        for array in arrays[1:]
    )
    reference64 = reference.astype(np.float64)
    coordinate_deltas = [
        np.abs(array.astype(np.float64) - reference64) for array in arrays[1:]
    ]
    l2_distances = [
        float(np.linalg.norm(array.astype(np.float64) - reference64))
        for array in arrays[1:]
    ]
    reference_norm = float(np.linalg.norm(reference64))
    cosine_distances: list[float] = []
    for array in arrays[1:]:
        array64 = array.astype(np.float64)
        denominator = reference_norm * float(np.linalg.norm(array64))
        if denominator == 0:
            cosine_distances = []
            break
        cosine = float(np.dot(reference64, array64) / denominator)
        cosine_distances.append(1.0 - min(1.0, max(-1.0, cosine)))

    return {
        "bitwise_equal": bitwise_equal,
        "max_coordinate_delta": max(float(delta.max()) for delta in coordinate_deltas),
        "max_l2_distance": max(l2_distances),
        "max_cosine_distance": max(cosine_distances) if cosine_distances else None,
        "comparison_count": len(arrays) - 1,
    }


def select_pts_grid(pts: Sequence[int], count: int, phase: int = 0) -> list[int]:
    """Choose a deterministic, unique, evenly spaced PTS grid within real frames."""
    if not _is_exact_int(count) or count < 1:
        raise ValueError("count must be a positive integer")
    if phase not in (0, 1):
        raise ValueError("phase must be 0 or 1")
    for value in pts:
        if not _is_exact_int(value):
            raise ValueError("pts values must be exact integers")
    ordered = sorted(set(pts))
    if len(ordered) < count:
        raise ValueError("not enough unique real PTS for requested grid")
    span = len(ordered) - 1
    shift = 0.5 if phase else 0.0
    selected: list[int] = []
    used: set[int] = set()
    for i in range(count):
        position = (i + 0.5 + shift) * len(ordered) / count - 0.5
        position = min(span, max(0.0, position))
        index = min(range(len(ordered)), key=lambda j: (abs(j - position), j))
        if index in used:
            index = min(
                (j for j in range(len(ordered)) if j not in used),
                key=lambda j: (abs(j - position), j),
            )
        used.add(index)
        selected.append(ordered[index])
    return sorted(selected)


def select_parent_moments(
    duration_seconds: float | Fraction,
    *,
    count: int = 24,
    window_seconds: int | Fraction = 15,
) -> list[float | Fraction]:
    """Select deterministic moment starts across a timeline (supports Fraction or float)."""
    if isinstance(duration_seconds, bool) or isinstance(window_seconds, bool):
        raise ValueError("duration_seconds and window_seconds cannot be booleans")
    if not _is_exact_int(count) or count < 1:
        raise ValueError("count must be a positive integer")

    if isinstance(duration_seconds, Fraction) or isinstance(window_seconds, Fraction):
        dur = (
            duration_seconds
            if isinstance(duration_seconds, Fraction)
            else Fraction(str(duration_seconds))
        )
        win = (
            window_seconds
            if isinstance(window_seconds, Fraction)
            else Fraction(str(window_seconds))
        )
        if dur <= 0 or win <= 0:
            raise ValueError("duration_seconds and window_seconds must be positive")
        latest = dur - win
        if latest < 0:
            return []
        if count == 1:
            return [latest / 2]
        return sorted({Fraction(i, count - 1) * latest for i in range(count)})

    if duration_seconds <= 0 or window_seconds <= 0:
        raise ValueError("duration_seconds and window_seconds must be positive")
    latest_f = duration_seconds - window_seconds
    if latest_f < 0:
        return []
    if count == 1:
        return [latest_f / 2]
    return sorted({round(i * latest_f / (count - 1), 6) for i in range(count)})


def factorial_cells(
    blocked_factors: set[str] | frozenset[str] = frozenset(),
) -> list[dict[str, Any]]:
    """Return the 2^k factorial matrix, fixing blocked factors at control level 0."""
    blocked = set(blocked_factors)
    unknown = blocked - set(_FACTOR_NAMES)
    if unknown:
        raise ValueError(f"unknown blocked factors: {sorted(unknown)}")
    active = [factor for factor in _FACTOR_NAMES if factor not in blocked]
    cells: list[dict[str, Any]] = []
    for active_levels in product((0, 1), repeat=len(active)):
        assigned = dict(zip(active, active_levels, strict=True))
        levels = {factor: assigned.get(factor, 0) for factor in _FACTOR_NAMES}
        cell_id = "_".join(f"{factor}{levels[factor]}" for factor in _FACTOR_NAMES)
        cells.append(
            {
                "cell_id": cell_id,
                "levels": levels,
                "blocked_factors": tuple(sorted(blocked)),
            }
        )
    return cells


AUDIO_STREAM_STATUSES = frozenset(
    {"AUDIO_PRESENT", "AUDIO_SILENT", "NO_AUDIO_STREAM", "AUDIO_NOT_PRESENT"}
)


@dataclass(frozen=True)
class AudioStreamCoordinate:
    """Source-native integer PTS interval for an audio stream (`a:0`)."""

    stream_selector: str
    stream_index: int
    timebase_num: int
    timebase_den: int
    start_pts: int
    end_pts_exclusive: int
    sample_rate_hz: int
    channel_count: int
    sample_count: int
    audio_status: str = "AUDIO_PRESENT"
    time_domain: str = "SOURCE_PTS"

    def __post_init__(self) -> None:
        if self.stream_selector != "a:0":
            raise ValueError(f"INVALID_AUDIO_STREAM_SELECTOR:{self.stream_selector!r}")
        if not _is_exact_int(self.stream_index) or self.stream_index < 0:
            raise ValueError("stream_index must be a non-negative integer")
        if not _is_exact_int(self.timebase_num) or self.timebase_num <= 0:
            raise ValueError("timebase_num must be a positive integer")
        if not _is_exact_int(self.timebase_den) or self.timebase_den <= 0:
            raise ValueError("timebase_den must be a positive integer")
        if not _is_exact_int(self.start_pts):
            raise ValueError("start_pts must be an exact integer")
        if not _is_exact_int(self.end_pts_exclusive):
            raise ValueError("end_pts_exclusive must be an exact integer")
        if self.end_pts_exclusive <= self.start_pts:
            raise ValueError("end_pts_exclusive must be strictly greater than start_pts")
        if not _is_exact_int(self.sample_rate_hz) or self.sample_rate_hz <= 0:
            raise ValueError("sample_rate_hz must be a positive integer")
        if not _is_exact_int(self.channel_count) or self.channel_count <= 0:
            raise ValueError("channel_count must be a positive integer")
        if not _is_exact_int(self.sample_count) or self.sample_count < 0:
            raise ValueError("sample_count must be a non-negative integer")
        if self.audio_status not in AUDIO_STREAM_STATUSES:
            raise ValueError(f"INVALID_AUDIO_STATUS:{self.audio_status!r}")
        if not isinstance(self.time_domain, str) or self.time_domain not in CANONICAL_TIME_DOMAINS:
            raise ValueError(f"INVALID_TIME_DOMAIN:{self.time_domain!r}")

    def pts_rational_start(self) -> Fraction:
        tb = TimeBase(self.timebase_num, self.timebase_den)
        r = tb.ticks_to_seconds(self.start_pts)
        assert pts_instant(self.start_pts, self.timebase_num, self.timebase_den) == Fraction(
            r.numerator, r.denominator
        )
        return Fraction(r.numerator, r.denominator)

    def pts_rational_end(self) -> Fraction:
        tb = TimeBase(self.timebase_num, self.timebase_den)
        r = tb.ticks_to_seconds(self.end_pts_exclusive)
        return Fraction(r.numerator, r.denominator)


def validate_audio_pts_manifest(
    manifest: Mapping[str, Any],
    *,
    video_manifest: Mapping[str, Any] | None = None,
    max_alignment_drift_seconds: Fraction = Fraction(0),
) -> dict[str, Any]:
    """Fail-closed pure-Python validator for audio (`a:0`) PTS manifest payloads.

    Uses `TimeBase` and `pts_instant` for exact rational `Fraction` alignment
    between `a:0` and `v:0` without lossy float conversion.
    """
    if not isinstance(manifest, Mapping):
        raise ValueError("manifest must be a mapping")
    schema_version = manifest.get("schema_version")
    if not _is_exact_int(schema_version) or schema_version != 1:
        raise ValueError("INVALID_MANIFEST_SCHEMA_VERSION")
    source_sha256 = manifest.get("source_sha256")
    if not isinstance(source_sha256, str) or not source_sha256:
        raise ValueError("INVALID_MANIFEST_SOURCE_SHA256")
    if manifest.get("audio_stream_selector") != "a:0":
        raise ValueError("INVALID_AUDIO_STREAM_SELECTOR")

    audio_status = manifest.get("audio_status", "AUDIO_PRESENT")
    if audio_status not in AUDIO_STREAM_STATUSES:
        raise ValueError(f"INVALID_AUDIO_STATUS:{audio_status!r}")

    if audio_status in {"NO_AUDIO_STREAM", "AUDIO_NOT_PRESENT"}:
        return {
            "audio_stream_selector": "a:0",
            "audio_status": audio_status,
            "evidence_status": "NOT_OBSERVED",
        }

    stream_index = manifest.get("stream_index")
    if not _is_exact_int(stream_index) or stream_index < 0:
        raise ValueError("INVALID_STREAM_INDEX")
    first_pts = manifest.get("first_pts")
    if not _is_exact_int(first_pts):
        raise ValueError("INVALID_FIRST_PTS")
    sample_rate_hz = manifest.get("sample_rate_hz")
    if not _is_exact_int(sample_rate_hz) or sample_rate_hz <= 0:
        raise ValueError("INVALID_SAMPLE_RATE_HZ")
    channel_count = manifest.get("channel_count")
    if not _is_exact_int(channel_count) or channel_count <= 0:
        raise ValueError("INVALID_CHANNEL_COUNT")

    time_base = _parse_rational(manifest.get("time_base"), "time_base")
    if time_base <= 0:
        raise ValueError("time_base must be positive")
    tb = TimeBase(time_base.numerator, time_base.denominator)

    duration = _parse_rational(manifest.get("duration"), "duration")
    if duration <= 0:
        raise ValueError("duration must be positive")
    coverage = _parse_rational(manifest.get("coverage_seconds"), "coverage_seconds")
    if coverage <= 0 or coverage > duration:
        raise ValueError("coverage_seconds must satisfy 0 < coverage_seconds <= duration")

    coverage_end_pts = manifest.get("coverage_end_pts")
    if not _is_exact_int(coverage_end_pts):
        raise ValueError("coverage_end_pts must be an exact integer")
    expected_end_pts = first_pts + round(coverage / time_base)
    if coverage_end_pts != expected_end_pts:
        raise ValueError(
            f"COVERAGE_END_PTS_MISMATCH:{coverage_end_pts}!={expected_end_pts}"
        )

    a_start_r = tb.ticks_to_seconds(first_pts)
    a_end_r = tb.ticks_to_seconds(coverage_end_pts)
    a_start = Fraction(a_start_r.numerator, a_start_r.denominator)
    a_end = Fraction(a_end_r.numerator, a_end_r.denominator)
    # Cross-check with pts_instant
    if a_start != pts_instant(first_pts, tb.num, tb.den):
        raise ValueError("AUDIO_PTS_INSTANT_MISMATCH")

    alignment: dict[str, Any] = {
        "audio_stream_selector": "a:0",
        "audio_status": audio_status,
        "audio_start_seconds": a_start,
        "audio_end_seconds": a_end,
    }

    if video_manifest is not None:
        validate_pts_manifest(video_manifest)
        v_tb_frac = _parse_rational(video_manifest.get("time_base"), "video.time_base")
        v_first_pts = video_manifest["first_pts"]
        v_end_pts = video_manifest["coverage_end_pts"]
        v_start = pts_instant(v_first_pts, v_tb_frac.numerator, v_tb_frac.denominator)
        v_end = pts_instant(v_end_pts, v_tb_frac.numerator, v_tb_frac.denominator)
        start_drift = abs(a_start - v_start)
        end_drift = abs(a_end - v_end)
        if start_drift > max_alignment_drift_seconds or end_drift > max_alignment_drift_seconds:
            raise ValueError(
                f"AUDIO_VIDEO_ALIGNMENT_DRIFT:start={start_drift},end={end_drift}"
            )
        alignment["video_start_seconds"] = v_start
        alignment["video_end_seconds"] = v_end
        alignment["start_drift_seconds"] = start_drift
        alignment["end_drift_seconds"] = end_drift

    return alignment


__all__ = [
    "SpaceIsolationError",
    "TemporalCoordinate",
    "AudioStreamCoordinate",
    "AUDIO_STREAM_STATUSES",
    "EG2Profile",
    "DEFAULT_EG2_PROFILES",
    "SpaceBinding",
    "build_eg2_space",
    "assert_space_isolated",
    "assert_query_candidate_compatible",
    "ExperimentManifest",
    "validate_pts_manifest",
    "validate_audio_pts_manifest",
    "hash_ordered_frames",
    "repeatability_summary",
    "select_pts_grid",
    "select_parent_moments",
    "factorial_cells",
]
