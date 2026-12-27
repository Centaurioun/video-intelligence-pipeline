"""Read-only exhaustive retrieval over trusted admitted ordered-video windows."""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Mapping

import numpy as np

from persistent_local_index.video_persistence import (
    AdmissionTrustExpectation,
    AdmittedVideoRevisionSnapshot,
    VideoRevisionPaths,
    VideoWindowOccurrence,
    _VIDEO_SPACE_DOMAIN,
    _domain_sha,
    canonical_json_bytes,
    read_admitted_video_revision,
)
from .local_semantic import (
    CheckedRealEG2Runtime,
    CheckedSyntheticEG2Runtime,
    RealEG2Profile,
    SyntheticEG2Profile,
    is_controlled_real_runtime,
)

if TYPE_CHECKING:
    from .ordinary_v2_admission import VerifiedOrdinaryV2AdmissionCapability


@dataclass(frozen=True)
class VideoWindowSearchHit:
    rank: int
    score: float
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    vector_row_id: int
    expected_ordinal: int
    window_fingerprint: str
    source_sha256: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int
    occurrence_bindings: tuple[VideoWindowOccurrence, ...]
    frames: tuple[Mapping[str, object], ...]
    policy: Mapping[str, object]
    processor_receipt: Mapping[str, object]
    evidence_class: str = "MATCHED"
    binding_eligible: bool = False


@dataclass(frozen=True)
class VideoWindowSearchResult:
    query: str
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    hits: tuple[VideoWindowSearchHit, ...]


@dataclass(frozen=True)
class ProfileNeutralVideoSnapshot:
    """Structurally verified window rows passed to the shared local ranking seam."""

    generation_id: str
    revision_id: str
    video_space_id: str
    runtime_identity: str
    space: Mapping[str, object]
    policy: Mapping[str, object]
    records: tuple[object, ...]
    vectors: tuple[bytes, ...]


_VIDEO_SPACE_SCHEMA_ID = "vip07.video-space.v1"
_VIDEO_REPRESENTATION_KIND = "VIDEO_WINDOW"
_REQUIRED_D01_FINGERPRINT = "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176"
_REQUIRED_NORMALIZATION_TOLERANCE = 1e-6
_VIDEO_SPACE_KEYS = frozenset({
    "schema_id",
    "model_identity",
    "processor_identity",
    "representation_kind",
    "encoder_contract_id",
    "d01_fingerprint",
    "dimension",
    "dtype",
    "normalization_tolerance",
})


@dataclass(frozen=True)
class VideoSpaceBinding:
    """Complete profile-neutral space and runtime binding for retrieval checks."""

    runtime_identity: str
    video_space_id: str
    model_identity: str
    processor_identity: str
    encoder_contract_id: str
    dimension: int
    schema_id: str = _VIDEO_SPACE_SCHEMA_ID
    representation_kind: str = _VIDEO_REPRESENTATION_KIND
    d01_fingerprint: str = _REQUIRED_D01_FINGERPRINT
    dtype: str = "<f4"
    normalization_tolerance: float = _REQUIRED_NORMALIZATION_TOLERANCE

    def canonical_space(self) -> dict[str, object]:
        return {
            "schema_id": self.schema_id,
            "model_identity": self.model_identity,
            "processor_identity": self.processor_identity,
            "representation_kind": self.representation_kind,
            "encoder_contract_id": self.encoder_contract_id,
            "d01_fingerprint": self.d01_fingerprint,
            "dimension": self.dimension,
            "dtype": self.dtype,
            "normalization_tolerance": self.normalization_tolerance,
        }


def derive_video_space_id(space: Mapping[str, object]) -> str:
    """Derive the governing VIP07:VIDEO-SPACE:v1 digest for a space mapping."""
    return _domain_sha(_VIDEO_SPACE_DOMAIN, canonical_json_bytes(dict(space)))


def _try_derive_video_space_id(space: Mapping[str, object]) -> str | None:
    try:
        return derive_video_space_id(space)
    except ValueError:
        return None


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_valid_tolerance(value: object) -> bool:
    return type(value) is float and value == _REQUIRED_NORMALIZATION_TOLERANCE


def _has_valid_binding_strings(binding: VideoSpaceBinding) -> bool:
    required_strings = (
        binding.runtime_identity,
        binding.video_space_id,
        binding.model_identity,
        binding.processor_identity,
        binding.encoder_contract_id,
    )
    fixed = (binding.schema_id, binding.representation_kind, binding.d01_fingerprint, binding.dtype)
    expected_fixed = (_VIDEO_SPACE_SCHEMA_ID, _VIDEO_REPRESENTATION_KIND, _REQUIRED_D01_FINGERPRINT, "<f4")
    return all(_is_nonempty_str(item) for item in required_strings) and fixed == expected_fixed


def _has_valid_binding_scalars(binding: VideoSpaceBinding) -> bool:
    return (
        type(binding.dimension) is int
        and binding.dimension > 0
        and _is_valid_tolerance(binding.normalization_tolerance)
    )


def _is_valid_space_binding(binding: object) -> bool:
    if not isinstance(binding, VideoSpaceBinding):
        return False
    if not _has_valid_binding_strings(binding) or not _has_valid_binding_scalars(binding):
        return False
    return binding.video_space_id == _try_derive_video_space_id(binding.canonical_space())


def _is_canonical_space_mapping(space: object) -> bool:
    return isinstance(space, Mapping) and set(space) == _VIDEO_SPACE_KEYS


def video_space_binding_from_space(
    runtime_identity: object,
    space: object,
    *,
    video_space_id: object | None = None,
) -> VideoSpaceBinding:
    """Build a complete digest-bound VideoSpaceBinding from an authoritative space mapping."""
    if not _is_canonical_space_mapping(space):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    bound_id = _try_derive_video_space_id(space) if video_space_id is None else video_space_id
    binding = VideoSpaceBinding(
        runtime_identity=runtime_identity,
        video_space_id=bound_id,
        model_identity=space["model_identity"],
        processor_identity=space["processor_identity"],
        encoder_contract_id=space["encoder_contract_id"],
        dimension=space["dimension"],
        schema_id=space["schema_id"],
        representation_kind=space["representation_kind"],
        d01_fingerprint=space["d01_fingerprint"],
        dtype=space["dtype"],
        normalization_tolerance=space["normalization_tolerance"],
    )
    if not _is_valid_space_binding(binding):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    return binding


def _space_matches_binding(space: Mapping[str, object], binding: VideoSpaceBinding) -> bool:
    expected = binding.canonical_space()
    if set(space) != _VIDEO_SPACE_KEYS:
        return False
    exact_fields = all(
        type(space[key]) is type(val) and space[key] == val for key, val in expected.items()
    )
    return exact_fields and _try_derive_video_space_id(space) == binding.video_space_id


def validate_video_space_compatibility(
    runtime_identity: object,
    video_space_id: object,
    space: object,
    binding: VideoSpaceBinding,
) -> None:
    """Validate persisted space, digest, and runtime identity against an authoritative binding."""
    if not _is_valid_space_binding(binding) or not isinstance(space, Mapping):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    if (runtime_identity, video_space_id) != (binding.runtime_identity, binding.video_space_id):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    if not _space_matches_binding(space, binding):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")


def _scoring_profile_spec(
    profile: SyntheticEG2Profile | RealEG2Profile | VideoSpaceBinding,
) -> tuple[int, float, tuple[np.dtype, ...]]:
    if isinstance(profile, (SyntheticEG2Profile, RealEG2Profile)):
        return profile.dimension, profile.normalization_tolerance, (np.dtype("float32"),)
    if _is_valid_space_binding(profile):
        return profile.dimension, profile.normalization_tolerance, (np.dtype("float32"), np.dtype("float64"))
    raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")


def _valid_unit_norm(vector64: np.ndarray, tolerance: float) -> bool:
    norm = float(np.linalg.norm(vector64))
    return math.isfinite(norm) and norm != 0.0 and abs(norm - 1.0) <= tolerance


def score_video_window_vectors(
    query_vector: np.ndarray,
    window_vectors: np.ndarray,
    profile: SyntheticEG2Profile | RealEG2Profile | VideoSpaceBinding,
) -> tuple[tuple[float, int], ...]:
    """Shared deterministic cosine-by-normalized-inner-product kernel.

    Returns ``(score, input_ordinal)`` pairs in input order. Callers apply the
    stable tie key appropriate to their result domain; this helper accepts no
    snapshot or admission evidence.
    """
    dimension, tolerance, query_dtypes = _scoring_profile_spec(profile)
    if (not isinstance(query_vector, np.ndarray) or query_vector.shape != (dimension,)
            or query_vector.dtype not in query_dtypes or not np.isfinite(query_vector).all()):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    if (not isinstance(window_vectors, np.ndarray) or window_vectors.ndim != 2
            or window_vectors.shape[1] != dimension or window_vectors.dtype != np.dtype("float32")
            or not np.isfinite(window_vectors).all() or len(window_vectors) == 0):
        raise ValueError("VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID")
    query64 = query_vector.astype(np.float64, copy=False)
    if not _valid_unit_norm(query64, tolerance):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    scored: list[tuple[float, int]] = []
    for ordinal, vector in enumerate(window_vectors):
        vector64 = vector.astype(np.float64, copy=False)
        if not _valid_unit_norm(vector64, tolerance):
            raise ValueError("VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID")
        score = float(np.sum(query64 * vector64, dtype=np.float64))
        if not math.isfinite(score):
            raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
        scored.append((score, ordinal))
    return tuple(scored)


def _binding_from_runtime_profile(
    profile: SyntheticEG2Profile | RealEG2Profile,
) -> VideoSpaceBinding:
    expected_space = {
        "schema_id": _VIDEO_SPACE_SCHEMA_ID,
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "representation_kind": getattr(profile, "representation_kind", _VIDEO_REPRESENTATION_KIND),
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": getattr(profile, "d01_fingerprint", _REQUIRED_D01_FINGERPRINT),
        "dimension": profile.dimension,
        "dtype": getattr(profile, "dtype", "<f4"),
        "normalization_tolerance": float(profile.normalization_tolerance),
    }
    return video_space_binding_from_space(profile.profile_fingerprint, expected_space)


def _require_compatible_snapshot(
    snapshot: AdmittedVideoRevisionSnapshot,
    generation_id: str,
    revision_id: str,
    runtime: CheckedSyntheticEG2Runtime | CheckedRealEG2Runtime,
) -> None:
    profile = runtime.profile
    binding = _binding_from_runtime_profile(profile)
    validate_video_space_compatibility(
        snapshot.runtime_identity, snapshot.video_space_id, snapshot.space, binding,
    )
    if (snapshot.generation_id != generation_id or snapshot.revision_id != revision_id
            or snapshot.policy.get("window_construction_id") != profile.window_construction_id
            or snapshot.policy.get("sampling_policy_id") != profile.sampling_policy_id
            or snapshot.policy.get("sampling_policy_version") != profile.sampling_policy_version
            or snapshot.policy.get("preprocessing_id") != profile.preprocessing_id
            or snapshot.policy.get("stream_selection_policy_id") != profile.stream_selection_policy_id
            or snapshot.policy.get("source_time_policy_id") != profile.source_time_policy_id):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")


def _score_video_window_snapshot(
    snapshot: AdmittedVideoRevisionSnapshot,
    query_vector: np.ndarray,
    profile: SyntheticEG2Profile | RealEG2Profile,
    top_k: int,
) -> tuple[VideoWindowSearchHit, ...]:
    """Score one already-authenticated snapshot without reopening persistence."""
    if not isinstance(profile, (SyntheticEG2Profile, RealEG2Profile)):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    dimension = profile.dimension
    if (not isinstance(query_vector, np.ndarray)
            or query_vector.shape != (dimension,)
            or query_vector.dtype != np.dtype("float32")
            or not np.isfinite(query_vector).all()):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    query_norm = float(np.linalg.norm(query_vector.astype(np.float64, copy=False)))
    if (not math.isfinite(query_norm) or query_norm == 0.0
            or abs(query_norm - 1.0) > profile.normalization_tolerance):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    if len(snapshot.records) != len(snapshot.vectors):
        raise ValueError("VIDEO_RETRIEVAL_SNAPSHOT_ROW_COUNT_INVALID")
    row_count = len(snapshot.records)
    if row_count == 0:
        return ()

    query64 = query_vector.astype(np.float64, copy=False)
    chunk_rows = 1024
    as_array = getattr(snapshot.vectors, "as_float32_array", None)
    scored_list: list[tuple[float, int]] = []
    if callable(as_array):
        matrix = as_array()
        if (not isinstance(matrix, np.ndarray) or matrix.ndim != 2
                or matrix.shape != (row_count, dimension)
                or matrix.dtype != np.dtype("<f4")):
            raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
        for start in range(0, row_count, chunk_rows):
            end = min(row_count, start + chunk_rows)
            chunk = matrix[start:end]
            if not np.isfinite(chunk).all():
                raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
            chunk64 = chunk.astype(np.float64, copy=False)
            norms = np.linalg.norm(chunk64, axis=1)
            if (not np.isfinite(norms).all() or np.any(norms == 0.0)
                    or np.any(np.abs(norms - 1.0) > profile.normalization_tolerance)):
                raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
            chunk_scores = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
            if not np.isfinite(chunk_scores).all():
                raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
            for offset, score in enumerate(chunk_scores.tolist()):
                scored_list.append((float(score), start + offset))
    else:
        for start in range(0, row_count, chunk_rows):
            end = min(row_count, start + chunk_rows)
            chunk_list: list[np.ndarray] = []
            for idx in range(start, end):
                vector = np.frombuffer(snapshot.vectors[idx], dtype="<f4")
                if vector.shape != (dimension,) or not np.isfinite(vector).all():
                    raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
                chunk_list.append(vector)
            chunk = np.stack(chunk_list)
            chunk64 = chunk.astype(np.float64, copy=False)
            norms = np.linalg.norm(chunk64, axis=1)
            if (not np.isfinite(norms).all() or np.any(norms == 0.0)
                    or np.any(np.abs(norms - 1.0) > profile.normalization_tolerance)):
                raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
            chunk_scores = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
            if not np.isfinite(chunk_scores).all():
                raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
            for offset, score in enumerate(chunk_scores.tolist()):
                scored_list.append((float(score), start + offset))
    scored_rows = tuple(sorted(
        scored_list,
        key=lambda item: (
            -item[0], snapshot.records[item[1]].expected_ordinal, snapshot.records[item[1]].vector_row_id,
        ),
    ))

    hits: list[VideoWindowSearchHit] = []
    for rank, (score, input_ordinal) in enumerate(scored_rows[:top_k], start=1):
        record = snapshot.records[input_ordinal]
        metadata = record.metadata
        frames = tuple(
            MappingProxyType(dict(frame)) for frame in metadata["frames"]
        )
        hits.append(VideoWindowSearchHit(
            rank=rank,
            score=score,
            generation_id=snapshot.generation_id,
            revision_id=snapshot.revision_id,
            video_space_id=snapshot.video_space_id,
            profile_fingerprint=profile.profile_fingerprint,
            vector_row_id=record.vector_row_id,
            expected_ordinal=record.expected_ordinal,
            window_fingerprint=metadata["window_fingerprint"],
            source_sha256=metadata["source_sha256"],
            stream_index=metadata["stream_index"],
            start_pts=metadata["start_pts"],
            end_pts_exclusive=metadata["end_pts_exclusive"],
            timebase_num=metadata["timebase_num"],
            timebase_den=metadata["timebase_den"],
            occurrence_bindings=record.occurrence_bindings,
            frames=frames,
            policy=snapshot.policy,
            processor_receipt=record.processor_receipt,
        ))
    return tuple(hits)


def search_admitted_ordinary_v2_video_snapshot(
    *,
    snapshot: AdmittedVideoRevisionSnapshot,
    capability: VerifiedOrdinaryV2AdmissionCapability,
    runtime: CheckedRealEG2Runtime,
    query: str,
    top_k: int = 10,
) -> VideoWindowSearchResult:
    """Search one authenticated ordinary-V2 snapshot after capability revalidation."""
    from .ordinary_v2_admission import (
        VerifiedOrdinaryV2AdmissionCapability,
        require_ordinary_v2_admission_capability,
    )

    if type(query) is not str or not query.strip():
        raise ValueError("VIDEO_RETRIEVAL_QUERY_INVALID")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    if type(runtime) is not CheckedRealEG2Runtime or not is_controlled_real_runtime(runtime):
        raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
    if (runtime.profile.representation_kind != "VIDEO_WINDOW"
            or runtime.profile.representation_identity is None
            or runtime.profile.representation_identity.representation_version != 2):
        raise ValueError("DIRECT_MODALITY_V2_VIDEO_PROFILE_REQUIRED")
    if type(capability) is not VerifiedOrdinaryV2AdmissionCapability:
        raise ValueError("ORDINARY_V2_ADMISSION_CAPABILITY_REQUIRED")
    require_ordinary_v2_admission_capability(snapshot, capability)
    return search_video_window_snapshot(
        snapshot=snapshot, runtime=runtime, query=query, top_k=top_k,
        revalidate=lambda: require_ordinary_v2_admission_capability(snapshot, capability),
    )


def search_video_window_snapshot(
    *, snapshot: object, runtime: CheckedSyntheticEG2Runtime | CheckedRealEG2Runtime,
    query: str, top_k: int, revalidate: object | None = None,
    on_query_attempt: object | None = None, on_query_success: object | None = None,
) -> VideoWindowSearchResult:
    """Shared compatibility, query-encoding, ranking and hit projection for local profiles."""
    if type(query) is not str or not query.strip():
        raise ValueError("VIDEO_RETRIEVAL_QUERY_INVALID")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    if type(runtime) not in (CheckedSyntheticEG2Runtime, CheckedRealEG2Runtime):
        raise ValueError("VIDEO_RETRIEVAL_CHECKED_RUNTIME_REQUIRED")
    if type(runtime) is CheckedRealEG2Runtime and not is_controlled_real_runtime(runtime):
        raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
    if revalidate is not None and not callable(revalidate):
        raise ValueError("VIDEO_RETRIEVAL_REVALIDATION_INVALID")
    if ((on_query_attempt is not None and not callable(on_query_attempt))
            or (on_query_success is not None and not callable(on_query_success))):
        raise ValueError("VIDEO_RETRIEVAL_ACCOUNTING_HOOK_INVALID")
    if not hasattr(snapshot, "generation_id") or not hasattr(snapshot, "revision_id"):
        raise ValueError("VIDEO_RETRIEVAL_SNAPSHOT_INVALID")
    _require_compatible_snapshot(snapshot, snapshot.generation_id, snapshot.revision_id, runtime)
    if revalidate is not None:
        revalidate()
    if on_query_attempt is not None:
        on_query_attempt(1)
    query_batch = runtime.embed_texts((query,))
    dimension = runtime.profile.dimension
    if (not isinstance(query_batch, np.ndarray) or query_batch.shape != (1, dimension)
            or query_batch.dtype != np.dtype("float32") or not np.isfinite(query_batch).all()):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    if revalidate is not None:
        revalidate()
    hits = _score_video_window_snapshot(snapshot, query_batch[0], runtime.profile, top_k)
    if on_query_success is not None:
        on_query_success(1)
    return VideoWindowSearchResult(
        query=query, generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id, profile_fingerprint=runtime.profile.profile_fingerprint,
        hits=hits,
    )


def rank_admitted_video_windows(
    paths: VideoRevisionPaths,
    generation_id: str,
    revision_id: str,
    expected_trust: AdmissionTrustExpectation,
    runtime: CheckedSyntheticEG2Runtime | CheckedRealEG2Runtime,
    query: str,
    *,
    top_k: int = 10,
    _allow_test_double_control_flow: bool = False,
    _snapshot_loader: object | None = None,
) -> VideoWindowSearchResult:
    """Rank every admitted window using exact float64-accumulated inner product."""
    if type(query) is not str or not query.strip():
        raise ValueError("VIDEO_RETRIEVAL_QUERY_INVALID")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if type(runtime) is CheckedSyntheticEG2Runtime:
        if getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC") != "SYNTHETIC":
            raise ValueError("VIDEO_SYNTHETIC_ADMISSION_MODE_REQUIRED")
    elif type(runtime) is CheckedRealEG2Runtime:
        if getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC") == "SYNTHETIC":
            raise ValueError("VIDEO_RETRIEVAL_CHECKED_SYNTHETIC_RUNTIME_REQUIRED")
        if getattr(expected_trust, "expected_qualification_mode", None) != "REAL_EG2":
            raise ValueError("VIDEO_REAL_EG2_ADMISSION_MODE_REQUIRED")
        if not _allow_test_double_control_flow and not is_controlled_real_runtime(runtime):
            raise ValueError("REAL_EG2_CONTROLLED_RUNTIME_REQUIRED")
        if runtime.profile.representation_kind != "VIDEO_WINDOW":
            raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
    else:
        raise ValueError("VIDEO_RETRIEVAL_CHECKED_RUNTIME_REQUIRED")
    if (type(generation_id) is not str or type(revision_id) is not str
            or not generation_id or not revision_id):
        raise ValueError("VIDEO_RETRIEVAL_REVISION_IDENTITY_INVALID")

    if _snapshot_loader is not None and callable(_snapshot_loader):
        snapshot = _snapshot_loader(paths, expected_trust)
    else:
        snapshot = read_admitted_video_revision(paths, expected_trust)
    _require_compatible_snapshot(snapshot, generation_id, revision_id, runtime)

    query_batch = runtime.embed_texts((query,))
    dimension = runtime.profile.dimension
    if (not isinstance(query_batch, np.ndarray)
            or query_batch.shape != (1, dimension)
            or query_batch.dtype != np.dtype("float32")
            or not np.isfinite(query_batch).all()):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    hits = _score_video_window_snapshot(snapshot, query_batch[0], runtime.profile, top_k)
    return VideoWindowSearchResult(
        query=query,
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=runtime.profile.profile_fingerprint,
        hits=hits,
    )


def rank_provisional_real_eg2_video_windows(
    paths: VideoRevisionPaths,
    generation_id: str,
    revision_id: str,
    expected_trust: AdmissionTrustExpectation,
    runtime: object,
    query: str,
    *,
    top_k: int = 10,
    query_vector: np.ndarray | None = None,
    allow_test_double_for_model_free_harness: bool = False,
) -> VideoWindowSearchResult:
    """Isolated qualification-only retrieval over provisional REAL_EG2 snapshots."""
    from persistent_local_index.video_persistence import read_provisional_real_eg2_video_revision
    from .local_semantic import CheckedRealEG2Runtime, is_controlled_real_runtime

    if type(query) is not str or not query.strip():
        raise ValueError("VIDEO_RETRIEVAL_QUERY_INVALID")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    if not is_controlled_real_runtime(runtime):
        if not allow_test_double_for_model_free_harness or type(runtime) is not CheckedRealEG2Runtime:
            raise ValueError("VIDEO_RETRIEVAL_CONTROLLED_REAL_RUNTIME_REQUIRED")
    snapshot = read_provisional_real_eg2_video_revision(paths, expected_trust)
    profile = runtime.profile
    if (
        snapshot.generation_id != generation_id
        or snapshot.revision_id != revision_id
        or snapshot.runtime_identity != profile.profile_fingerprint
        or snapshot.space.get("model_identity") != profile.model_identity
        or snapshot.space.get("dimension") != profile.dimension
    ):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")
    query_batch = query_vector if query_vector is not None else runtime.embed_texts((query,))
    query_vec = query_batch[0].astype(np.float64, copy=False)
    scored: list[tuple[float, int, object]] = []
    for record, raw_vec in zip(snapshot.records, snapshot.vectors):
        vec = np.frombuffer(raw_vec, dtype="<f4").astype(np.float64, copy=False)
        scored.append((float(np.dot(query_vec, vec)), record.expected_ordinal, record))
    scored.sort(key=lambda item: (-item[0], item[1]))
    hits = tuple(
        VideoWindowSearchHit(
            rank=rank,
            score=score,
            generation_id=snapshot.generation_id,
            revision_id=snapshot.revision_id,
            video_space_id=snapshot.video_space_id,
            profile_fingerprint=profile.profile_fingerprint,
            vector_row_id=record.vector_row_id,
            expected_ordinal=record.expected_ordinal,
            window_fingerprint=str(record.metadata["window_fingerprint"]),
            source_sha256=str(record.metadata["source_sha256"]),
            stream_index=int(record.metadata["stream_index"]),
            start_pts=int(record.metadata["start_pts"]),
            end_pts_exclusive=int(record.metadata["end_pts_exclusive"]),
            timebase_num=int(record.metadata["timebase_num"]),
            timebase_den=int(record.metadata["timebase_den"]),
            occurrence_bindings=record.occurrence_bindings,
            frames=(),
            policy=snapshot.policy,
            processor_receipt=record.processor_receipt,
        )
        for rank, (score, _, record) in enumerate(scored[:top_k], start=1)
    )
    return VideoWindowSearchResult(
        query=query,
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=profile.profile_fingerprint,
        hits=hits,
    )
