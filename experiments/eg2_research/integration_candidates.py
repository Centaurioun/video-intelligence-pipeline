"""Evidence-gated reusable integration candidate interfaces for VIP EG2 research (Deliverable 9).

This module defines additive, experimental candidate wrappers and adapters over
the existing ``vip_fvs.query_modality`` and ``eg2_research`` boundaries based on
measured Lane B feasibility findings (``12_M2_LANE_B_FEASIBILITY_REPORT.md`` and
``outputs/eg2_research/lane_b/lane_b_results.json``).

Strict Invariants:
- Module-level imports are strictly Python stdlib + NumPy + ``eg2_research`` /
  ``vip_fvs.query_modality`` (zero ``torch``, ``transformers``,
  ``sentence_transformers``, ``PIL``, ``cv2``, or ``vip_embed_spike`` at module level).
- Never modifies or duplicates ``src/vip_fvs/*`` or ``PersistentLocalSemanticIndexEngine``.
- Never constructs invalid ``EXECUTABLE`` ``QueryEnvelope`` instances for
  ``IMAGE_REFERENCE`` or ``VIDEO_REFERENCE``; preserves ``QueryEnvelope`` fail-closed
  semantics while offering explicit ``experimental_candidate=True`` candidate wrappers.
- Rejects ``O09`` single-vector interleaved text+image fail-closed and routes
  compound text+image queries through ``calibrated_late_fuse``.
- Fails closed on ``add_timestamps=True`` and directional-motion / temporal-arrow
  claims (``O10``/``O12``).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from enum import Enum
import importlib.util
import math
from pathlib import Path
import sys
from types import ModuleType
from typing import Any, Callable, Mapping, Protocol, Sequence, runtime_checkable

import numpy as np

from eg2_research.baselines import (
    FusedCandidate,
    LexicalHit,
    LexicalSidecarIndex,
    QueryExpansion,
    expand_query_variants,
    normalize_embedding,
    rrf_fuse,
)
from eg2_research.eg2_local_inference import build_lane_b_space_binding
from eg2_research.provenance import (
    SpaceBinding,
    SpaceIsolationError,
    TemporalCoordinate,
    assert_query_candidate_compatible,
)


def _load_query_modality_module() -> ModuleType:
    """Load ``src/vip_fvs/query_modality.py`` without triggering ``vip_fvs/__init__.py`` (which imports PIL)."""
    existing = sys.modules.get("vip_fvs.query_modality")
    if existing is not None:
        return existing
    qm_path = Path(__file__).resolve().parents[2] / "src" / "vip_fvs" / "query_modality.py"
    spec = importlib.util.spec_from_file_location("_vip_fvs_query_modality_standalone", qm_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to locate vip_fvs/query_modality.py at {qm_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


_qm = _load_query_modality_module()
CapabilityLevel = _qm.CapabilityLevel
CoarseReferenceInterval = _qm.CoarseReferenceInterval
ModalityAvailability = _qm.ModalityAvailability
QueryEnvelope = _qm.QueryEnvelope
QueryModality = _qm.QueryModality
ReferenceQuery = _qm.ReferenceQuery


def _is_query_envelope_like(obj: Any) -> bool:
    return isinstance(obj, QueryEnvelope) or (
        type(obj).__name__ == "QueryEnvelope"
        and callable(getattr(obj, "to_dict", None))
        and hasattr(obj, "modality")
        and hasattr(obj, "capability")
        and hasattr(obj, "availability")
    )


def _coerce_query_envelope(obj: Any) -> Any:
    if isinstance(obj, QueryEnvelope):
        return obj
    if _is_query_envelope_like(obj):
        return QueryEnvelope.from_dict(obj.to_dict())
    raise TypeError("envelope must be a vip_fvs.query_modality.QueryEnvelope")


def _coerce_reference_query(obj: Any) -> Any:
    if isinstance(obj, ReferenceQuery):
        return obj
    if (
        type(obj).__name__ == "ReferenceQuery"
        and hasattr(obj, "reference_id")
        and hasattr(obj, "provenance_ref")
        and hasattr(obj, "source_revision_ref")
    ):
        interval_obj = getattr(obj, "interval", None)
        interval = None
        if interval_obj is not None:
            interval = CoarseReferenceInterval(
                start_seconds=interval_obj.start_seconds,
                end_seconds=interval_obj.end_seconds,
                timebase=interval_obj.timebase,
            )
        return ReferenceQuery(
            reference_id=obj.reference_id,
            provenance_ref=obj.provenance_ref,
            source_revision_ref=obj.source_revision_ref,
            interval=interval,
        )
    raise ValueError("REFERENCE_QUERY_REQUIRED")


BACKGROUND_OVER_POSE_BIAS_WARNING: str = (
    "EXPERIMENTAL_CANDIDATE_CAVEAT: zero-shot EG2 exhibited negative pose-over-background "
    "margin (silhouette_over_bg_margin=-0.011721 in Lane B O05); visual setting/lighting "
    "can outweigh pose geometry."
)
DIRECTIONAL_MOTION_UNSUPPORTED_WARNING: str = (
    "TEMPORAL_DIRECTION_HELD: zero-shot EG2 scored 3/6 (50% chance) on directional motion "
    "and ranked static_control above rise (+0.0337); add_timestamps=False enforced and "
    "temporal-arrow claims are disallowed."
)
FTS5_METADATA_COVERAGE_CAVEAT: str = (
    "LEXICAL_METADATA_DEPENDENCY: B1 FTS5+RRF lift (+0.6643 MRR in Lane B) depends on "
    "indexed metadata/transcript coverage; dense-only fallback activates when absent."
)


class IntegrationCandidateError(ValueError):
    """Base fail-closed error for gated or invalid integration candidate requests."""


class SingleVectorInterleavingRejectedError(IntegrationCandidateError):
    """Raised fail-closed when O09 single-vector text+image interleaving is requested.

    Lane B measured 6/6 collapse of ``"{text} <|image|>"`` (``prompt_name=None``)
    to ``image_only`` (``delta = 0.0`` across all metrics) and failure on ``o09_q1``.
    Compound text+image queries must route via ``calibrated_late_fuse``.
    """


class TemporalDirectionUnsupportedError(IntegrationCandidateError):
    """Raised fail-closed on ``add_timestamps=True`` or temporal-direction claims (O10/O12).

    Lane B measured 3/6 (chance) directional discrimination (static control beat rise
    by ``+0.0337``) and a processor ``ValueError: no fps`` crash for ``add_timestamps=True``.
    """


class CandidateModalityNotExecutableError(IntegrationCandidateError):
    """Raised when a candidate query lacks required experimental opt-in or payload."""


class CandidateQueryModality(str, Enum):
    """Additive candidate query modalities extending canonical ``QueryModality``."""

    TEXT = "TEXT"
    IMAGE_REFERENCE = "IMAGE_REFERENCE"
    VIDEO_REFERENCE = "VIDEO_REFERENCE"
    COMPOUND_TEXT_IMAGE = "COMPOUND_TEXT_IMAGE"
    INTERLEAVED_SINGLE_VECTOR = "INTERLEAVED_SINGLE_VECTOR"


@dataclass(frozen=True)
class EG2InferenceProfile:
    """Evidence-gated local MPS EG2 inference profile (O01 / O12).

    Default is ``dtype="bfloat16"`` and ``vision_tokens_per_frame=140`` with
    ``do_sample_frames=False`` and ``add_timestamps=False``. ``280`` tokens
    (7.06 GiB driver, ~2.39x latency) and ``float32`` (5.43 GiB RSS, 5.98x latency)
    require explicit ``experimental_opt_in=True`` and produce isolated ``SpaceBinding``s.
    """

    profile_id: str = "eg2_bf16_140_default"
    dtype: str = "bfloat16"
    vision_tokens_per_frame: int = 140
    do_sample_frames: bool = False
    add_timestamps: bool = False
    experimental_opt_in: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.profile_id, str) or not self.profile_id.strip():
            raise ValueError("profile_id must be a non-empty string")
        if self.dtype == "float16":
            raise ValueError("FP16_FORBIDDEN: EmbeddingGemma 2 forbids float16")
        if self.dtype not in ("bfloat16", "float32"):
            raise ValueError(f"UNSUPPORTED_DTYPE:{self.dtype!r}")
        if (
            isinstance(self.vision_tokens_per_frame, bool)
            or not isinstance(self.vision_tokens_per_frame, int)
            or self.vision_tokens_per_frame not in (140, 280)
        ):
            raise ValueError(
                f"UNSUPPORTED_VISION_TOKEN_BUDGET:{self.vision_tokens_per_frame!r}: expected 140 or 280"
            )
        if not isinstance(self.do_sample_frames, bool) or self.do_sample_frames is not False:
            raise ValueError(
                "DO_SAMPLE_FRAMES_MUST_BE_FALSE: 100% frame retention requires do_sample_frames=False"
            )
        if not isinstance(self.add_timestamps, bool):
            raise ValueError("add_timestamps must be a bool")
        if self.add_timestamps:
            raise TemporalDirectionUnsupportedError(
                "ADD_TIMESTAMPS_REJECTED: Lane B O10/O12 measured ValueError (no fps in decoded frames) "
                "and VFR incompatibility; add_timestamps must remain False."
            )
        if not isinstance(self.experimental_opt_in, bool):
            raise ValueError("experimental_opt_in must be a bool")

        is_experimental = (self.dtype != "bfloat16") or (self.vision_tokens_per_frame != 140)
        if is_experimental and not self.experimental_opt_in:
            raise IntegrationCandidateError(
                f"EXPERIMENTAL_OPT_IN_REQUIRED: dtype={self.dtype!r}, "
                f"vision_tokens_per_frame={self.vision_tokens_per_frame} requires experimental_opt_in=True"
            )

    @classmethod
    def default_bf16_140(cls) -> "EG2InferenceProfile":
        return cls()

    @classmethod
    def experimental_bf16_280(cls) -> "EG2InferenceProfile":
        return cls(
            profile_id="eg2_bf16_280_experimental",
            dtype="bfloat16",
            vision_tokens_per_frame=280,
            experimental_opt_in=True,
        )

    @classmethod
    def experimental_fp32_140(cls) -> "EG2InferenceProfile":
        return cls(
            profile_id="eg2_fp32_140_experimental",
            dtype="float32",
            vision_tokens_per_frame=140,
            experimental_opt_in=True,
        )


def build_candidate_space_binding(
    profile: EG2InferenceProfile,
    *,
    arm_id: str | None = None,
) -> SpaceBinding:
    """Build an isolated ``SpaceBinding`` for the given ``EG2InferenceProfile``."""
    if not isinstance(profile, EG2InferenceProfile):
        raise TypeError("profile must be an EG2InferenceProfile")
    resolved_arm = arm_id
    if resolved_arm is None:
        if profile.dtype == "bfloat16" and profile.vision_tokens_per_frame == 140:
            resolved_arm = "B0"
        elif profile.dtype == "bfloat16" and profile.vision_tokens_per_frame == 280:
            resolved_arm = "B0_280"
        else:
            resolved_arm = f"B0_{profile.dtype}_{profile.vision_tokens_per_frame}"
    return build_lane_b_space_binding(
        arm_id=resolved_arm,
        dtype=profile.dtype,
        vision_tokens_per_frame=profile.vision_tokens_per_frame,
        add_timestamps=False,
        embedding_dim=768,
    )


def validate_video_processor_options(
    frame_count: int,
    *,
    profile: EG2InferenceProfile | None = None,
    do_sample_frames: bool = False,
    add_timestamps: bool = False,
) -> dict[str, Any]:
    """Return validated processor options guaranteeing 100% retention and ``add_timestamps=False``."""
    if type(frame_count) is not int or frame_count < 1:
        raise ValueError(f"frame_count must be a positive integer, got {frame_count!r}")
    if do_sample_frames is not False:
        raise ValueError("DO_SAMPLE_FRAMES_MUST_BE_FALSE")
    if add_timestamps:
        raise TemporalDirectionUnsupportedError(
            "ADD_TIMESTAMPS_REJECTED: Lane B O10/O12 failed closed with ValueError (no fps)"
        )
    active_profile = profile or EG2InferenceProfile.default_bf16_140()
    return {
        "do_sample_frames": False,
        "max_frames": frame_count,
        "max_soft_tokens": active_profile.vision_tokens_per_frame,
        "add_timestamps": False,
    }


@dataclass(frozen=True)
class CandidateMultimodalQuery:
    """Additive experimental query wrapper bridging safely to ``QueryEnvelope``.

    Preserves ``vip_fvs.query_modality.QueryEnvelope`` fail-closed invariants:
    never constructs an ``EXECUTABLE`` ``QueryEnvelope`` for ``IMAGE_REFERENCE`` or
    ``VIDEO_REFERENCE``. Canonical ``TEXT`` queries hold an ``EXECUTABLE``
    ``QueryEnvelope``; reference and compound queries are explicitly tagged
    ``experimental_candidate=True`` and retain a ``DECLARED``/``NOT_AVAILABLE``
    ``QueryEnvelope`` for the reference component.
    """

    modality: CandidateQueryModality
    text: str | None = None
    reference: ReferenceQuery | None = None
    temporal_coordinate: TemporalCoordinate | None = None
    text_envelope: QueryEnvelope | None = None
    declared_reference_envelope: QueryEnvelope | None = None
    experimental_candidate: bool = True
    add_timestamps: bool = False
    directional_motion_claim: bool = False
    compound_fusion_mode: str = "calibrated_late_fusion"
    allow_rejected_single_vector_override: bool = False
    metadata_warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        modality = (
            self.modality
            if isinstance(self.modality, CandidateQueryModality)
            else CandidateQueryModality(self.modality)
        )
        object.__setattr__(self, "modality", modality)

        if not isinstance(self.experimental_candidate, bool):
            raise ValueError("experimental_candidate must be a bool")
        if not isinstance(self.add_timestamps, bool):
            raise ValueError("add_timestamps must be a bool")
        if not isinstance(self.directional_motion_claim, bool):
            raise ValueError("directional_motion_claim must be a bool")
        if not isinstance(self.allow_rejected_single_vector_override, bool):
            raise ValueError("allow_rejected_single_vector_override must be a bool")

        if self.add_timestamps:
            raise TemporalDirectionUnsupportedError(
                "ADD_TIMESTAMPS_REJECTED: add_timestamps=True failed closed in Lane B O10/O12"
            )
        if self.directional_motion_claim:
            raise TemporalDirectionUnsupportedError(
                "DIRECTIONAL_MOTION_CLAIM_REJECTED: Lane B O10/O12 measured 3/6 (chance) "
                "directional motion discrimination (static_control beat rise by +0.0337)."
            )

        warnings: list[str] = list(self.metadata_warnings)

        if modality is CandidateQueryModality.INTERLEAVED_SINGLE_VECTOR:
            if not self.allow_rejected_single_vector_override:
                raise SingleVectorInterleavingRejectedError(
                    "O09_SINGLE_VECTOR_INTERLEAVING_REJECTED: Lane B measured 6/6 collapse to "
                    "image_only (delta=0.0) and o09_q1 failure. Use COMPOUND_TEXT_IMAGE with "
                    "calibrated_late_fusion instead."
                )

        if modality is CandidateQueryModality.TEXT:
            if self.reference is not None or self.temporal_coordinate is not None:
                raise ValueError("TEXT candidate query cannot carry reference or temporal_coordinate")
            if self.text_envelope is not None:
                env = _coerce_query_envelope(self.text_envelope)
                if env.modality is not QueryModality.TEXT:
                    raise ValueError("text_envelope must be a TEXT QueryEnvelope")
                object.__setattr__(self, "text_envelope", env)
                normalized_text = env.text
            else:
                if not isinstance(self.text, str) or not self.text.strip():
                    raise ValueError("TEXT_QUERY_REQUIRED")
                env = QueryEnvelope.from_text(self.text)
                object.__setattr__(self, "text_envelope", env)
                normalized_text = env.text
            object.__setattr__(self, "text", normalized_text)

        elif modality is CandidateQueryModality.IMAGE_REFERENCE:
            if not self.experimental_candidate:
                raise CandidateModalityNotExecutableError(
                    "IMAGE_REFERENCE execution requires experimental_candidate=True"
                )
            if self.text is not None or self.temporal_coordinate is not None:
                raise ValueError("IMAGE_REFERENCE cannot carry text or temporal_coordinate")
            ref = _coerce_reference_query(self.reference)
            object.__setattr__(self, "reference", ref)
            decl_env = (
                _coerce_query_envelope(self.declared_reference_envelope)
                if self.declared_reference_envelope is not None
                else QueryEnvelope.from_reference(QueryModality.IMAGE_REFERENCE, ref)
            )
            if (
                decl_env.modality is not QueryModality.IMAGE_REFERENCE
                or decl_env.capability is not CapabilityLevel.DECLARED
                or decl_env.availability is not ModalityAvailability.NOT_AVAILABLE
            ):
                raise ValueError("declared_reference_envelope must remain DECLARED/NOT_AVAILABLE")
            object.__setattr__(self, "declared_reference_envelope", decl_env)
            if BACKGROUND_OVER_POSE_BIAS_WARNING not in warnings:
                warnings.append(BACKGROUND_OVER_POSE_BIAS_WARNING)

        elif modality is CandidateQueryModality.VIDEO_REFERENCE:
            if not self.experimental_candidate:
                raise CandidateModalityNotExecutableError(
                    "VIDEO_REFERENCE execution requires experimental_candidate=True"
                )
            if self.text is not None:
                raise ValueError("VIDEO_REFERENCE cannot carry text")
            ref = _coerce_reference_query(self.reference)
            object.__setattr__(self, "reference", ref)
            if not isinstance(self.temporal_coordinate, TemporalCoordinate):
                raise ValueError(
                    "VIDEO_REFERENCE_SOURCE_PTS_REQUIRED: temporal_coordinate (SOURCE_PTS) is required"
                )
            if self.temporal_coordinate.time_domain != "SOURCE_PTS":
                raise ValueError(
                    f"INVALID_VIDEO_TIME_DOMAIN:{self.temporal_coordinate.time_domain!r}"
                )
            decl_env = (
                _coerce_query_envelope(self.declared_reference_envelope)
                if self.declared_reference_envelope is not None
                else QueryEnvelope.from_reference(QueryModality.VIDEO_REFERENCE, ref)
            )
            if (
                decl_env.modality is not QueryModality.VIDEO_REFERENCE
                or decl_env.capability is not CapabilityLevel.DECLARED
                or decl_env.availability is not ModalityAvailability.NOT_AVAILABLE
            ):
                raise ValueError("declared_reference_envelope must remain DECLARED/NOT_AVAILABLE")
            object.__setattr__(self, "declared_reference_envelope", decl_env)
            if DIRECTIONAL_MOTION_UNSUPPORTED_WARNING not in warnings:
                warnings.append(DIRECTIONAL_MOTION_UNSUPPORTED_WARNING)

        elif modality in (
            CandidateQueryModality.COMPOUND_TEXT_IMAGE,
            CandidateQueryModality.INTERLEAVED_SINGLE_VECTOR,
        ):
            if not self.experimental_candidate:
                raise CandidateModalityNotExecutableError(
                    f"{modality.value} requires experimental_candidate=True"
                )
            if self.compound_fusion_mode == "single_vector_interleaved" and not self.allow_rejected_single_vector_override:
                raise SingleVectorInterleavingRejectedError(
                    "O09_SINGLE_VECTOR_INTERLEAVING_REJECTED: compound_fusion_mode='single_vector_interleaved' "
                    "is rejected by Lane B evidence; use 'calibrated_late_fusion'."
                )
            if self.compound_fusion_mode not in ("calibrated_late_fusion", "single_vector_interleaved"):
                raise ValueError(f"UNSUPPORTED_COMPOUND_FUSION_MODE:{self.compound_fusion_mode!r}")
            ref = _coerce_reference_query(self.reference)
            object.__setattr__(self, "reference", ref)
            if self.text_envelope is not None:
                env = _coerce_query_envelope(self.text_envelope)
                if env.modality is not QueryModality.TEXT:
                    raise ValueError("text_envelope must be a TEXT QueryEnvelope")
                object.__setattr__(self, "text_envelope", env)
                normalized_text = env.text
            else:
                if not isinstance(self.text, str) or not self.text.strip():
                    raise ValueError("TEXT_QUERY_REQUIRED for compound text+image query")
                env = QueryEnvelope.from_text(self.text)
                object.__setattr__(self, "text_envelope", env)
                normalized_text = env.text
            object.__setattr__(self, "text", normalized_text)

            decl_env = (
                _coerce_query_envelope(self.declared_reference_envelope)
                if self.declared_reference_envelope is not None
                else QueryEnvelope.from_reference(QueryModality.IMAGE_REFERENCE, ref)
            )
            if (
                decl_env.modality is not QueryModality.IMAGE_REFERENCE
                or decl_env.capability is not CapabilityLevel.DECLARED
                or decl_env.availability is not ModalityAvailability.NOT_AVAILABLE
            ):
                raise ValueError("declared_reference_envelope must remain DECLARED/NOT_AVAILABLE")
            object.__setattr__(self, "declared_reference_envelope", decl_env)
            if BACKGROUND_OVER_POSE_BIAS_WARNING not in warnings:
                warnings.append(BACKGROUND_OVER_POSE_BIAS_WARNING)

        object.__setattr__(self, "metadata_warnings", tuple(dict.fromkeys(warnings)))

    @classmethod
    def from_text(cls, text: str) -> "CandidateMultimodalQuery":
        env = QueryEnvelope.from_text(text)
        return cls(
            modality=CandidateQueryModality.TEXT,
            text=env.text,
            text_envelope=env,
            experimental_candidate=False,
        )

    @classmethod
    def from_query_envelope(
        cls,
        envelope: QueryEnvelope,
        *,
        temporal_coordinate: TemporalCoordinate | None = None,
        experimental_candidate: bool = True,
    ) -> "CandidateMultimodalQuery":
        coerced = _coerce_query_envelope(envelope)
        if coerced.modality is QueryModality.TEXT:
            return cls(
                modality=CandidateQueryModality.TEXT,
                text=coerced.text,
                text_envelope=coerced,
                experimental_candidate=False,
            )
        if coerced.modality is QueryModality.IMAGE_REFERENCE:
            assert coerced.reference is not None
            return cls(
                modality=CandidateQueryModality.IMAGE_REFERENCE,
                reference=coerced.reference,
                declared_reference_envelope=coerced,
                experimental_candidate=experimental_candidate,
            )
        assert coerced.reference is not None
        if temporal_coordinate is None:
            raise ValueError(
                "VIDEO_REFERENCE_SOURCE_PTS_REQUIRED: lifting a DECLARED VIDEO_REFERENCE QueryEnvelope "
                "into an experimental candidate requires explicit SOURCE_PTS TemporalCoordinate"
            )
        return cls(
            modality=CandidateQueryModality.VIDEO_REFERENCE,
            reference=coerced.reference,
            temporal_coordinate=temporal_coordinate,
            declared_reference_envelope=coerced,
            experimental_candidate=experimental_candidate,
        )

    @classmethod
    def from_image_reference(
        cls,
        reference: ReferenceQuery,
        *,
        experimental_candidate: bool = True,
    ) -> "CandidateMultimodalQuery":
        return cls(
            modality=CandidateQueryModality.IMAGE_REFERENCE,
            reference=reference,
            experimental_candidate=experimental_candidate,
        )

    @classmethod
    def from_video_reference(
        cls,
        reference: ReferenceQuery,
        *,
        temporal_coordinate: TemporalCoordinate,
        add_timestamps: bool = False,
        directional_motion_claim: bool = False,
        experimental_candidate: bool = True,
    ) -> "CandidateMultimodalQuery":
        return cls(
            modality=CandidateQueryModality.VIDEO_REFERENCE,
            reference=reference,
            temporal_coordinate=temporal_coordinate,
            add_timestamps=add_timestamps,
            directional_motion_claim=directional_motion_claim,
            experimental_candidate=experimental_candidate,
        )

    @classmethod
    def from_compound_text_image(
        cls,
        text: str,
        reference: ReferenceQuery,
        *,
        fusion_mode: str = "calibrated_late_fusion",
        allow_rejected_single_vector_override: bool = False,
        experimental_candidate: bool = True,
    ) -> "CandidateMultimodalQuery":
        return cls(
            modality=CandidateQueryModality.COMPOUND_TEXT_IMAGE,
            text=text,
            reference=reference,
            compound_fusion_mode=fusion_mode,
            allow_rejected_single_vector_override=allow_rejected_single_vector_override,
            experimental_candidate=experimental_candidate,
        )


@dataclass(frozen=True)
class CalibratedFusionConfig:
    """Configuration for calibrated late fusion replacing rejected O09 single-vector interleaving."""

    image_weight: float = 0.70
    text_weight: float = 0.30
    strategy: str = "calibrated_score"  # "calibrated_score" or "weighted_rrf"
    rrf_k: int = 60
    min_text_top_score: float = -1.0
    min_text_score_spread: float = 0.0
    top_k: int = 10

    def __post_init__(self) -> None:
        for name in ("image_weight", "text_weight"):
            val = getattr(self, name)
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)) or float(val) < 0.0:
                raise ValueError(f"{name} must be a finite float >= 0.0")
        if self.image_weight == 0.0 and self.text_weight == 0.0:
            raise ValueError("At least one fusion arm weight must be > 0.0")
        if self.strategy not in ("calibrated_score", "weighted_rrf"):
            raise ValueError(f"UNSUPPORTED_FUSION_STRATEGY:{self.strategy!r}")
        if isinstance(self.rrf_k, bool) or not isinstance(self.rrf_k, int) or self.rrf_k < 0:
            raise ValueError("rrf_k must be a non-negative integer")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or self.top_k < 1:
            raise ValueError("top_k must be a positive integer")
        if isinstance(self.min_text_top_score, bool) or not math.isfinite(float(self.min_text_top_score)):
            raise ValueError("min_text_top_score must be finite")
        if isinstance(self.min_text_score_spread, bool) or not math.isfinite(float(self.min_text_score_spread)) or float(self.min_text_score_spread) < 0.0:
            raise ValueError("min_text_score_spread must be finite and >= 0.0")


@dataclass(frozen=True)
class CalibratedFusionHit:
    """Single ranked output from ``calibrated_late_fuse`` with full arm provenance."""

    candidate_id: str
    rank: int
    fused_score: float
    image_score: float | None
    text_score: float | None
    image_rank: int | None
    text_rank: int | None
    effective_image_weight: float
    effective_text_weight: float
    text_arm_gated_out: bool


def calibrated_late_fuse(
    image_scores: Mapping[str, float],
    text_scores: Mapping[str, float],
    *,
    config: CalibratedFusionConfig | None = None,
) -> list[CalibratedFusionHit]:
    """Fuse separate ``image`` and ``text`` arms via calibrated weights and weak-arm gating.

    Addresses both Lane B O09 failures:
    - Unlike zero-shot single-vector ``"{text} <|image|>"``, text constraints actively
      participate when informative (e.g. ``o09_q1`` studio vs stage override).
    - Unlike unweighted 1:1 ``rrf_text_image``, weighting image higher and gating weak /
      low-spread ``text_only`` distributions prevents noisy text rankings from degrading
      strong ``image_only`` top-1 hits.
    """
    cfg = config or CalibratedFusionConfig()
    if not image_scores and not text_scores:
        return []

    def _ordered(scores: Mapping[str, float]) -> list[tuple[str, float]]:
        clean: list[tuple[str, float]] = []
        for cid, raw in scores.items():
            if isinstance(raw, (bool, np.bool_)) or not isinstance(raw, (int, float, np.integer, np.floating)):
                raise TypeError(f"INVALID_SCORE_TYPE:{cid!r}:{type(raw).__name__}")
            val = float(raw)
            if not math.isfinite(val):
                raise ValueError(f"NON_FINITE_SCORE:{cid!r}:{raw!r}")
            clean.append((str(cid), val))
        clean.sort(key=lambda item: (-item[1], item[0]))
        return clean

    img_ordered = _ordered(image_scores)
    txt_ordered = _ordered(text_scores)

    img_ranks = {cid: idx for idx, (cid, _) in enumerate(img_ordered, start=1)}
    txt_ranks = {cid: idx for idx, (cid, _) in enumerate(txt_ordered, start=1)}

    # Confidence gating on the text arm so uninformative/flat text arms do not hurt image_only.
    text_gated_out = False
    eff_text_w = float(cfg.text_weight)
    eff_img_w = float(cfg.image_weight)
    if not txt_ordered:
        text_gated_out = True
        eff_text_w = 0.0
    else:
        txt_vals = [val for _, val in txt_ordered]
        top_txt = txt_vals[0]
        spread_txt = txt_vals[0] - txt_vals[-1] if len(txt_vals) > 1 else 0.0
        if top_txt < cfg.min_text_top_score or spread_txt < cfg.min_text_score_spread:
            text_gated_out = True
            eff_text_w = 0.0

    all_cids = sorted(set(img_ranks) | set(txt_ranks))

    if cfg.strategy == "weighted_rrf":
        fused_by_cid: dict[str, float] = {}
        for cid in all_cids:
            score = 0.0
            if cid in img_ranks and eff_img_w > 0.0:
                score += eff_img_w / float(cfg.rrf_k + img_ranks[cid])
            if cid in txt_ranks and eff_text_w > 0.0:
                score += eff_text_w / float(cfg.rrf_k + txt_ranks[cid])
            fused_by_cid[cid] = score
    else:
        # Margin-preserving weighted score combination over unit-norm cosine scores.
        denom = eff_img_w + eff_text_w
        if denom <= 0.0:
            return []
        w_img = eff_img_w / denom
        w_txt = eff_text_w / denom
        fused_by_cid = {
            cid: w_img * float(image_scores.get(cid, 0.0)) + w_txt * float(text_scores.get(cid, 0.0))
            for cid in all_cids
        }

    ordered_fused = sorted(fused_by_cid.items(), key=lambda item: (-item[1], item[0]))[: cfg.top_k]
    return [
        CalibratedFusionHit(
            candidate_id=cid,
            rank=idx,
            fused_score=float(score),
            image_score=float(image_scores[cid]) if cid in image_scores else None,
            text_score=float(text_scores[cid]) if cid in text_scores else None,
            image_rank=img_ranks.get(cid),
            text_rank=txt_ranks.get(cid),
            effective_image_weight=eff_img_w,
            effective_text_weight=eff_text_w,
            text_arm_gated_out=text_gated_out,
        )
        for idx, (cid, score) in enumerate(ordered_fused, start=1)
    ]


@dataclass(frozen=True)
class CandidateRecord:
    """Indexed candidate entry in a verified ``SpaceBinding`` with optional ``SOURCE_PTS``."""

    candidate_id: str
    vector: np.ndarray
    space_id: str
    source_sha256: str | None = None
    temporal_coordinate: TemporalCoordinate | None = None
    metadata_text: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_id, str) or not self.candidate_id.strip():
            raise ValueError("candidate_id must be a non-empty string")
        if not isinstance(self.space_id, str) or not self.space_id.strip():
            raise ValueError("space_id must be a non-empty string")
        vec, _ = normalize_embedding(self.vector)
        object.__setattr__(self, "vector", vec)
        if self.temporal_coordinate is not None:
            if not isinstance(self.temporal_coordinate, TemporalCoordinate):
                raise TypeError("temporal_coordinate must be TemporalCoordinate")
            if self.temporal_coordinate.time_domain != "SOURCE_PTS":
                raise ValueError("candidate temporal_coordinate must use SOURCE_PTS")


@dataclass(frozen=True)
class CandidateSearchHit:
    """Single candidate search result preserving rank, score, space, and PTS provenance."""

    candidate_id: str
    rank: int
    score: float
    space_id: str
    source_sha256: str | None = None
    temporal_coordinate: TemporalCoordinate | None = None
    arm_ranks: dict[str, int] | None = None
    arm_scores: dict[str, float] | None = None
    provenance: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CandidateRetrievalResult:
    """Structured retrieval result with modality, space, warnings, and fallback provenance."""

    query_modality: str
    arm_id: str
    space_id: str
    hits: tuple[CandidateSearchHit, ...]
    experimental_candidate: bool
    lexical_fallback_mode: str
    expansion: QueryExpansion | None = None
    ambiguity_warnings: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    provenance: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class SemanticIndexEngineProtocol(Protocol):
    """Structural protocol matching ``vip_fvs.semantic_index.SemanticIndexEngine``."""

    def build_generation_spec(self, space: Any) -> Any: ...

    def query(
        self,
        index_root: Path,
        spec: Any,
        texts: Sequence[str],
        text_embedder: Callable[[Sequence[str]], np.ndarray],
        *,
        top_k: int,
    ) -> dict[str, tuple[Any, ...]]: ...


class CandidateRetrievalAdapter:
    """Evidence-gated retrieval adapter over frozen EG2 vectors and optional FTS5 sidecar.

    - Supports canonical ``TEXT`` ``QueryEnvelope`` + ``B1`` (bounded ``<=4`` alias expansion
      with zero vector averaging + ``LexicalSidecarIndex`` FTS5 + ``rrf_fuse(k=60)``),
      gracefully falling back to dense-only when lexical metadata is absent.
    - Supports delegating ``TEXT`` dense retrieval to an injected
      ``vip_fvs.semantic_index.SemanticIndexEngine`` without duplicating
      ``PersistentLocalSemanticIndexEngine``.
    - Supports experimental ``IMAGE_REFERENCE`` (``O05``) and ``VIDEO_REFERENCE`` (``O06``)
      queries with ``SpaceBinding`` isolation and ``SOURCE_PTS`` preservation.
    - Rejects ``O09`` single-vector interleaving fail-closed and executes
      ``COMPOUND_TEXT_IMAGE`` via ``calibrated_late_fuse``.
    - Rejects ``add_timestamps=True`` and directional-motion claims (``O10``/``O12``).
    """

    def __init__(
        self,
        *,
        space_binding: SpaceBinding,
        profile: EG2InferenceProfile | None = None,
        text_embedder: Callable[[Sequence[str]], np.ndarray] | None = None,
        image_embedder: Callable[[Sequence[ReferenceQuery]], np.ndarray] | None = None,
        video_embedder: Callable[[Sequence[tuple[ReferenceQuery, TemporalCoordinate]]], np.ndarray] | None = None,
        lexical_index: LexicalSidecarIndex | None = None,
        lexical_generation_id: str | None = None,
    ) -> None:
        if not isinstance(space_binding, SpaceBinding):
            raise TypeError("space_binding must be a SpaceBinding")
        self.profile = profile or EG2InferenceProfile.default_bf16_140()
        expected_binding = build_candidate_space_binding(self.profile, arm_id=space_binding.arm_id)
        if space_binding.space_id != expected_binding.space_id:
            raise SpaceIsolationError(
                f"PROFILE_SPACE_MISMATCH:profile={self.profile.profile_id!r}:"
                f"expected={expected_binding.space_id!r}:got={space_binding.space_id!r}"
            )
        self.space_binding = space_binding
        self.text_embedder = text_embedder
        self.image_embedder = image_embedder
        self.video_embedder = video_embedder
        self.lexical_index = lexical_index
        self.lexical_generation_id = lexical_generation_id

    def _validate_candidates(self, candidates: Sequence[CandidateRecord]) -> list[CandidateRecord]:
        if not candidates:
            return []
        expected_dim = self.space_binding.space.embedding_dim
        seen: set[str] = set()
        validated: list[CandidateRecord] = []
        for cand in candidates:
            assert_query_candidate_compatible(self.space_binding.space_id, cand.space_id)
            if cand.vector.shape != (expected_dim,):
                raise SpaceIsolationError(
                    f"EMBEDDING_DIM_MISMATCH:candidate={cand.candidate_id!r}:"
                    f"expected={expected_dim}:got={cand.vector.shape}"
                )
            if cand.candidate_id in seen:
                raise ValueError(f"DUPLICATE_CANDIDATE_ID:{cand.candidate_id!r}")
            seen.add(cand.candidate_id)
            validated.append(cand)
        return validated

    def _embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        if self.text_embedder is None:
            raise CandidateModalityNotExecutableError("TEXT_EMBEDDER_REQUIRED")
        expected_dim = self.space_binding.space.embedding_dim
        raw = np.asarray(self.text_embedder(list(texts)), dtype=np.float32)
        if raw.ndim == 1:
            raw = raw.reshape(1, -1)
        if raw.ndim != 2:
            raise ValueError(f"text_embedder returned {raw.ndim}D array, expected 1D or 2D")
        if raw.shape[0] != len(texts):
            raise ValueError(f"text_embedder returned {raw.shape[0]} rows for {len(texts)} texts")
        if raw.shape[1] != expected_dim:
            raise SpaceIsolationError(
                f"EMBEDDING_DIM_MISMATCH:text_embedder:expected={expected_dim}:got={raw.shape[1]}"
            )
        normalized_rows = [normalize_embedding(row)[0] for row in raw]
        return np.stack(normalized_rows, axis=0)

    def _embed_image_ref(self, ref: ReferenceQuery) -> np.ndarray:
        if self.image_embedder is None:
            raise CandidateModalityNotExecutableError("IMAGE_EMBEDDER_REQUIRED")
        expected_dim = self.space_binding.space.embedding_dim
        raw = np.asarray(self.image_embedder([ref]), dtype=np.float32)
        if raw.ndim == 1:
            raw = raw.reshape(1, -1)
        if raw.ndim != 2:
            raise ValueError(f"image_embedder returned {raw.ndim}D array, expected 1D or 2D")
        if raw.shape[0] != 1:
            raise ValueError(f"image_embedder returned {raw.shape[0]} rows for 1 reference")
        if raw.shape[1] != expected_dim:
            raise SpaceIsolationError(
                f"EMBEDDING_DIM_MISMATCH:image_embedder:expected={expected_dim}:got={raw.shape[1]}"
            )
        return normalize_embedding(raw[0])[0]

    def _embed_video_ref(self, ref: ReferenceQuery, coord: TemporalCoordinate) -> np.ndarray:
        if self.video_embedder is None:
            raise CandidateModalityNotExecutableError("VIDEO_EMBEDDER_REQUIRED")
        expected_dim = self.space_binding.space.embedding_dim
        raw = np.asarray(self.video_embedder([(ref, coord)]), dtype=np.float32)
        if raw.ndim == 1:
            raw = raw.reshape(1, -1)
        if raw.ndim != 2:
            raise ValueError(f"video_embedder returned {raw.ndim}D array, expected 1D or 2D")
        if raw.shape[0] != 1:
            raise ValueError(f"video_embedder returned {raw.shape[0]} rows for 1 reference")
        if raw.shape[1] != expected_dim:
            raise SpaceIsolationError(
                f"EMBEDDING_DIM_MISMATCH:video_embedder:expected={expected_dim}:got={raw.shape[1]}"
            )
        return normalize_embedding(raw[0])[0]

    @staticmethod
    def _rank_dense(
        query_vec: np.ndarray,
        candidates: Sequence[CandidateRecord],
    ) -> list[tuple[CandidateRecord, float]]:
        scored: list[tuple[CandidateRecord, float]] = []
        for cand in candidates:
            score = float(np.dot(query_vec.astype(np.float64), cand.vector.astype(np.float64)))
            scored.append((cand, score))
        scored.sort(key=lambda item: (-item[1], item[0].candidate_id))
        return scored

    def _search_lexical(
        self,
        variants: Sequence[str],
        candidate_ids: set[str],
        *,
        top_k: int,
    ) -> tuple[dict[str, list[str]], str]:
        if self.lexical_index is None:
            return {}, "dense_only_no_lexical_metadata"

        # Verify whether the sidecar actually holds any active rows for this generation.
        gen_id = self.lexical_generation_id
        doc_count = self._count_active_lexical_docs(gen_id)
        if doc_count == 0:
            return {}, "dense_only_no_lexical_metadata"

        lexical_lists: dict[str, list[str]] = {}
        for idx, variant in enumerate(variants):
            hits: list[LexicalHit] = self.lexical_index.search(
                variant,
                generation_id=gen_id,
                top_k=max(top_k, len(candidate_ids)),
            )
            filtered = [h.candidate_id for h in hits if h.candidate_id in candidate_ids]
            if filtered:
                lexical_lists[f"lexical_v{idx}"] = filtered
        if not lexical_lists:
            return {}, "dense_only_no_lexical_hits"
        return lexical_lists, "hybrid_fts5_rrf"

    def _count_active_lexical_docs(self, generation_id: str | None) -> int:
        assert self.lexical_index is not None
        conn = getattr(self.lexical_index, "_conn", None)
        if conn is None:
            return 1
        if generation_id is None:
            row = conn.execute("SELECT COUNT(*) FROM lexical_docs WHERE active = 1").fetchone()
        else:
            row = conn.execute(
                "SELECT COUNT(*) FROM lexical_docs WHERE active = 1 AND generation_id = ?",
                (generation_id,),
            ).fetchone()
        return int(row[0]) if row is not None else 0

    def query(
        self,
        query: QueryEnvelope | CandidateMultimodalQuery,
        candidates: Sequence[CandidateRecord],
        *,
        top_k: int = 10,
        max_expansion_variants: int = 4,
        fusion_config: CalibratedFusionConfig | None = None,
    ) -> CandidateRetrievalResult:
        """Execute a validated query over ``candidates`` inside one isolated ``SpaceBinding``."""
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        if (
            isinstance(max_expansion_variants, bool)
            or not isinstance(max_expansion_variants, int)
            or max_expansion_variants < 1
            or max_expansion_variants > 4
        ):
            raise ValueError("max_expansion_variants must lie in 1..4 (B1 bounded variants)")

        cand_query = (
            CandidateMultimodalQuery.from_query_envelope(query)
            if _is_query_envelope_like(query)
            else query
        )
        if not isinstance(cand_query, CandidateMultimodalQuery):
            raise TypeError("query must be a QueryEnvelope or CandidateMultimodalQuery")

        validated = self._validate_candidates(candidates)
        by_id = {c.candidate_id: c for c in validated}

        if cand_query.modality is CandidateQueryModality.TEXT:
            return self._execute_text_b1(
                cand_query,
                validated,
                by_id,
                top_k=top_k,
                max_variants=max_expansion_variants,
            )

        if cand_query.modality is CandidateQueryModality.IMAGE_REFERENCE:
            return self._execute_image_reference(cand_query, validated, top_k=top_k)

        if cand_query.modality is CandidateQueryModality.VIDEO_REFERENCE:
            return self._execute_video_reference(cand_query, validated, top_k=top_k)

        if cand_query.modality is CandidateQueryModality.COMPOUND_TEXT_IMAGE:
            if cand_query.compound_fusion_mode != "calibrated_late_fusion":
                raise SingleVectorInterleavingRejectedError(
                    "O09_SINGLE_VECTOR_INTERLEAVING_REJECTED: CandidateRetrievalAdapter requires "
                    "compound_fusion_mode='calibrated_late_fusion'."
                )
            return self._execute_compound_late_fusion(
                cand_query,
                validated,
                by_id,
                top_k=top_k,
                max_variants=max_expansion_variants,
                fusion_config=fusion_config,
            )

        raise SingleVectorInterleavingRejectedError(
            "O09_SINGLE_VECTOR_INTERLEAVING_REJECTED: execution of single-vector interleaved "
            "queries is disabled; use COMPOUND_TEXT_IMAGE with calibrated_late_fusion."
        )

    def _execute_text_b1(
        self,
        cand_query: CandidateMultimodalQuery,
        validated: Sequence[CandidateRecord],
        by_id: Mapping[str, CandidateRecord],
        *,
        top_k: int,
        max_variants: int,
    ) -> CandidateRetrievalResult:
        assert cand_query.text is not None
        expansion = expand_query_variants(cand_query.text, max_variants=max_variants)
        assert not expansion.vector_averaging_enabled

        if not validated:
            return CandidateRetrievalResult(
                query_modality=CandidateQueryModality.TEXT.value,
                arm_id="B1",
                space_id=self.space_binding.space_id,
                hits=(),
                experimental_candidate=False,
                lexical_fallback_mode="dense_only_no_candidates",
                expansion=expansion,
                ambiguity_warnings=expansion.ambiguity_warnings,
                warnings=(FTS5_METADATA_COVERAGE_CAVEAT,),
                provenance={
                    "profile_id": self.profile.profile_id,
                    "vector_averaging_enabled": False,
                    "canonical_envelope_modality": "TEXT",
                },
            )

        variants = expansion.variants or (cand_query.text,)
        variant_vecs = self._embed_texts(variants)

        ranked_lists: dict[str, list[str]] = {}
        dense_scores_by_cid: dict[str, float] = {}
        for idx, vec in enumerate(variant_vecs):
            arm_ranked = self._rank_dense(vec, validated)
            ranked_lists[f"dense_v{idx}"] = [c.candidate_id for c, _ in arm_ranked]
            if idx == 0:
                dense_scores_by_cid = {c.candidate_id: score for c, score in arm_ranked}

        lexical_lists, fallback_mode = self._search_lexical(
            variants,
            set(by_id.keys()),
            top_k=top_k,
        )
        ranked_lists.update(lexical_lists)

        if fallback_mode.startswith("dense_only") and len(variants) == 1:
            # Pure single-variant dense B0 ordering when neither aliases nor lexical metadata apply.
            primary = self._rank_dense(variant_vecs[0], validated)[:top_k]
            hits = tuple(
                CandidateSearchHit(
                    candidate_id=cand.candidate_id,
                    rank=rank,
                    score=score,
                    space_id=cand.space_id,
                    source_sha256=cand.source_sha256,
                    temporal_coordinate=cand.temporal_coordinate,
                    arm_ranks={"dense_v0": rank},
                    arm_scores={"dense_v0": score},
                    provenance={"arm_id": "B0_dense_fallback"},
                )
                for rank, (cand, score) in enumerate(primary, start=1)
            )
        else:
            fused: list[FusedCandidate] = rrf_fuse(ranked_lists, k=60, top_k=top_k)
            hits = tuple(
                CandidateSearchHit(
                    candidate_id=fc.candidate_id,
                    rank=fc.rank,
                    score=fc.rrf_score,
                    space_id=by_id[fc.candidate_id].space_id,
                    source_sha256=by_id[fc.candidate_id].source_sha256,
                    temporal_coordinate=by_id[fc.candidate_id].temporal_coordinate,
                    arm_ranks=fc.arm_ranks,
                    arm_scores={"dense_v0": dense_scores_by_cid[fc.candidate_id]},
                    provenance={"rrf_k": 60, "arm_id": "B1"},
                )
                for fc in fused
            )

        warnings: list[str] = [FTS5_METADATA_COVERAGE_CAVEAT]
        if fallback_mode.startswith("dense_only"):
            warnings.append(f"LEXICAL_FALLBACK:{fallback_mode}")

        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.TEXT.value,
            arm_id="B1",
            space_id=self.space_binding.space_id,
            hits=hits,
            experimental_candidate=False,
            lexical_fallback_mode=fallback_mode,
            expansion=expansion,
            ambiguity_warnings=expansion.ambiguity_warnings,
            warnings=tuple(warnings),
            provenance={
                "profile_id": self.profile.profile_id,
                "variant_count": len(variants),
                "vector_averaging_enabled": False,
                "lexical_arms_active": sorted(lexical_lists.keys()),
                "canonical_envelope_modality": "TEXT",
            },
        )

    def _execute_image_reference(
        self,
        cand_query: CandidateMultimodalQuery,
        validated: Sequence[CandidateRecord],
        *,
        top_k: int,
    ) -> CandidateRetrievalResult:
        assert cand_query.reference is not None
        if not validated:
            return CandidateRetrievalResult(
                query_modality=CandidateQueryModality.IMAGE_REFERENCE.value,
                arm_id="O05_experimental",
                space_id=self.space_binding.space_id,
                hits=(),
                experimental_candidate=True,
                lexical_fallback_mode="not_applicable",
                warnings=cand_query.metadata_warnings,
                provenance={
                    "profile_id": self.profile.profile_id,
                    "reference_id": cand_query.reference.reference_id,
                    "declared_envelope_capability": CapabilityLevel.DECLARED.value,
                },
            )
        q_vec = self._embed_image_ref(cand_query.reference)
        ranked = self._rank_dense(q_vec, validated)[:top_k]
        hits = tuple(
            CandidateSearchHit(
                candidate_id=cand.candidate_id,
                rank=rank,
                score=score,
                space_id=cand.space_id,
                source_sha256=cand.source_sha256,
                temporal_coordinate=cand.temporal_coordinate,
                arm_ranks={"image_dense": rank},
                arm_scores={"image_dense": score},
                provenance={"reference_id": cand_query.reference.reference_id},
            )
            for rank, (cand, score) in enumerate(ranked, start=1)
        )
        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.IMAGE_REFERENCE.value,
            arm_id="O05_experimental",
            space_id=self.space_binding.space_id,
            hits=hits,
            experimental_candidate=True,
            lexical_fallback_mode="not_applicable",
            warnings=cand_query.metadata_warnings,
            provenance={
                "profile_id": self.profile.profile_id,
                "reference_id": cand_query.reference.reference_id,
                "declared_envelope_capability": CapabilityLevel.DECLARED.value,
            },
        )

    def _execute_video_reference(
        self,
        cand_query: CandidateMultimodalQuery,
        validated: Sequence[CandidateRecord],
        *,
        top_k: int,
    ) -> CandidateRetrievalResult:
        assert cand_query.reference is not None
        assert cand_query.temporal_coordinate is not None
        proc_opts = validate_video_processor_options(
            len(cand_query.temporal_coordinate.selected_frame_pts),
            profile=self.profile,
            do_sample_frames=False,
            add_timestamps=False,
        )
        if not validated:
            return CandidateRetrievalResult(
                query_modality=CandidateQueryModality.VIDEO_REFERENCE.value,
                arm_id="O06_experimental",
                space_id=self.space_binding.space_id,
                hits=(),
                experimental_candidate=True,
                lexical_fallback_mode="not_applicable",
                warnings=cand_query.metadata_warnings,
                provenance={
                    "profile_id": self.profile.profile_id,
                    "reference_id": cand_query.reference.reference_id,
                    "temporal_coordinate": asdict(cand_query.temporal_coordinate),
                    "processor_options": proc_opts,
                    "declared_envelope_capability": CapabilityLevel.DECLARED.value,
                },
            )
        q_vec = self._embed_video_ref(cand_query.reference, cand_query.temporal_coordinate)
        ranked = self._rank_dense(q_vec, validated)[:top_k]
        hits = tuple(
            CandidateSearchHit(
                candidate_id=cand.candidate_id,
                rank=rank,
                score=score,
                space_id=cand.space_id,
                source_sha256=cand.source_sha256,
                temporal_coordinate=cand.temporal_coordinate,
                arm_ranks={"video_dense": rank},
                arm_scores={"video_dense": score},
                provenance={"reference_id": cand_query.reference.reference_id},
            )
            for rank, (cand, score) in enumerate(ranked, start=1)
        )
        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.VIDEO_REFERENCE.value,
            arm_id="O06_experimental",
            space_id=self.space_binding.space_id,
            hits=hits,
            experimental_candidate=True,
            lexical_fallback_mode="not_applicable",
            warnings=cand_query.metadata_warnings,
            provenance={
                "profile_id": self.profile.profile_id,
                "reference_id": cand_query.reference.reference_id,
                "temporal_coordinate": asdict(cand_query.temporal_coordinate),
                "processor_options": proc_opts,
                "declared_envelope_capability": CapabilityLevel.DECLARED.value,
            },
        )

    def _execute_compound_late_fusion(
        self,
        cand_query: CandidateMultimodalQuery,
        validated: Sequence[CandidateRecord],
        by_id: Mapping[str, CandidateRecord],
        *,
        top_k: int,
        max_variants: int,
        fusion_config: CalibratedFusionConfig | None,
    ) -> CandidateRetrievalResult:
        assert cand_query.text is not None
        assert cand_query.reference is not None
        cfg = (
            replace(fusion_config, top_k=top_k)
            if fusion_config is not None
            else CalibratedFusionConfig(top_k=top_k)
        )
        expansion = expand_query_variants(cand_query.text, max_variants=max_variants)

        if not validated:
            return CandidateRetrievalResult(
                query_modality=CandidateQueryModality.COMPOUND_TEXT_IMAGE.value,
                arm_id="O09_calibrated_late_fusion",
                space_id=self.space_binding.space_id,
                hits=(),
                experimental_candidate=True,
                lexical_fallback_mode="dense_only_no_candidates",
                expansion=expansion,
                ambiguity_warnings=expansion.ambiguity_warnings,
                warnings=cand_query.metadata_warnings,
                provenance={
                    "profile_id": self.profile.profile_id,
                    "single_vector_interleaving_rejected": True,
                    "fusion_strategy": cfg.strategy,
                },
            )

        img_vec = self._embed_image_ref(cand_query.reference)
        img_scored = self._rank_dense(img_vec, validated)
        image_scores = {c.candidate_id: score for c, score in img_scored}

        txt_vec = self._embed_texts([cand_query.text])[0]
        txt_scored = self._rank_dense(txt_vec, validated)
        text_scores = {c.candidate_id: score for c, score in txt_scored}

        fused_hits = calibrated_late_fuse(image_scores, text_scores, config=cfg)[:top_k]
        hits = tuple(
            CandidateSearchHit(
                candidate_id=fh.candidate_id,
                rank=fh.rank,
                score=fh.fused_score,
                space_id=by_id[fh.candidate_id].space_id,
                source_sha256=by_id[fh.candidate_id].source_sha256,
                temporal_coordinate=by_id[fh.candidate_id].temporal_coordinate,
                arm_ranks={
                    k: v
                    for k, v in (("image", fh.image_rank), ("text", fh.text_rank))
                    if v is not None
                },
                arm_scores={
                    k: v
                    for k, v in (("image", fh.image_score), ("text", fh.text_score))
                    if v is not None
                },
                provenance={
                    "effective_image_weight": fh.effective_image_weight,
                    "effective_text_weight": fh.effective_text_weight,
                    "text_arm_gated_out": fh.text_arm_gated_out,
                },
            )
            for fh in fused_hits
        )
        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.COMPOUND_TEXT_IMAGE.value,
            arm_id="O09_calibrated_late_fusion",
            space_id=self.space_binding.space_id,
            hits=hits,
            experimental_candidate=True,
            lexical_fallback_mode="dense_only_no_lexical_metadata",
            expansion=expansion,
            ambiguity_warnings=expansion.ambiguity_warnings,
            warnings=cand_query.metadata_warnings,
            provenance={
                "profile_id": self.profile.profile_id,
                "single_vector_interleaving_rejected": True,
                "fusion_strategy": cfg.strategy,
                "text_arm_gated_out": bool(fused_hits[0].text_arm_gated_out) if fused_hits else False,
            },
        )

    def query_engine_text_b1(
        self,
        *,
        engine: SemanticIndexEngineProtocol,
        index_root: Path,
        envelope: QueryEnvelope,
        top_k: int = 10,
        max_expansion_variants: int = 4,
    ) -> CandidateRetrievalResult:
        """Delegate TEXT dense retrieval to an existing ``SemanticIndexEngine`` + B1 RRF.

        Demonstrates non-duplication of ``PersistentLocalSemanticIndexEngine`` while adding
        bounded ``expand_query_variants`` and optional ``LexicalSidecarIndex`` RRF fusion.
        """
        coerced = _coerce_query_envelope(envelope)
        if coerced.modality is not QueryModality.TEXT:
            raise CandidateModalityNotExecutableError("ENGINE_BRIDGE_REQUIRES_TEXT_ENVELOPE")
        if self.text_embedder is None:
            raise CandidateModalityNotExecutableError("TEXT_EMBEDDER_REQUIRED")
        assert coerced.text is not None

        spec = engine.build_generation_spec(self.space_binding.space)
        expansion = expand_query_variants(coerced.text, max_variants=max_expansion_variants)
        variants = expansion.variants or (coerced.text,)
        raw_hits_by_variant = engine.query(
            Path(index_root),
            spec,
            list(variants),
            self._embed_texts,
            top_k=top_k,
        )

        ranked_lists: dict[str, list[str]] = {}
        hit_lookup: dict[str, Any] = {}
        for idx, variant in enumerate(variants):
            variant_hits = raw_hits_by_variant.get(variant, ())
            ids: list[str] = []
            for h in variant_hits:
                cid = f"{h.source_sha256}:{h.pts}"
                ids.append(cid)
                hit_lookup.setdefault(cid, h)
            if ids:
                ranked_lists[f"dense_v{idx}"] = ids

        lexical_lists, fallback_mode = self._search_lexical(
            variants,
            set(hit_lookup.keys()),
            top_k=top_k,
        )
        ranked_lists.update(lexical_lists)
        fused = rrf_fuse(ranked_lists, k=60, top_k=top_k)

        hits = tuple(
            CandidateSearchHit(
                candidate_id=fc.candidate_id,
                rank=fc.rank,
                score=fc.rrf_score,
                space_id=str(getattr(spec, "space_id", self.space_binding.space_id)),
                source_sha256=getattr(hit_lookup[fc.candidate_id], "source_sha256", None),
                arm_ranks=fc.arm_ranks,
                arm_scores={"dense_raw": float(getattr(hit_lookup[fc.candidate_id], "score", 0.0))},
                provenance={
                    "generation_id": getattr(spec, "generation_id", None),
                    "pts": getattr(hit_lookup[fc.candidate_id], "pts", None),
                    "timebase_num": getattr(hit_lookup[fc.candidate_id], "timebase_num", None),
                    "timebase_den": getattr(hit_lookup[fc.candidate_id], "timebase_den", None),
                },
            )
            for fc in fused
            if fc.candidate_id in hit_lookup
        )
        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.TEXT.value,
            arm_id="B1_engine_bridge",
            space_id=str(getattr(spec, "space_id", self.space_binding.space_id)),
            hits=hits,
            experimental_candidate=False,
            lexical_fallback_mode=fallback_mode,
            expansion=expansion,
            ambiguity_warnings=expansion.ambiguity_warnings,
            warnings=(FTS5_METADATA_COVERAGE_CAVEAT,),
            provenance={
                "generation_id": getattr(spec, "generation_id", None),
                "delegated_engine": type(engine).__name__,
                "vector_averaging_enabled": False,
            },
        )


PROPOSED_VIP_FVS_EXTENSIONS: dict[str, Any] = {
    "status": "PROPOSED_NON_BINDING_AWAITING_OWNER_AUTHORIZATION",
    "evidence_basis": "docs/research/eg2-multimodal-research-2026-12-04/12_M2_LANE_B_FEASIBILITY_REPORT.md",
    "accepted_candidates": (
        "EG2InferenceProfile (BF16 + 140 soft tokens default; 280/FP32 opt-in isolated SpaceBindings)",
        "B1 terminology expansion (<=4 variants, zero vector averaging) + LexicalSidecarIndex (FTS5 unicode61) + rrf_fuse(k=60)",
        "Experimental IMAGE_REFERENCE & VIDEO_REFERENCE (SOURCE_PTS) seams via CandidateMultimodalQuery",
    ),
    "rejected_or_held": {
        "O09_single_vector_interleaved": "REJECTED (6/6 collapse to image_only, delta=0.0; replace with calibrated_late_fuse)",
        "O10_O12_directional_motion_and_add_timestamps": "HELD (3/6 chance directional accuracy, add_timestamps=True ValueError: no fps)",
    },
    "proposed_canonical_interfaces": {
        "vip_fvs.query_modality.QueryEnvelope": (
            "Keep IMAGE_REFERENCE/VIDEO_REFERENCE DECLARED until M3 real-archive validation; "
            "add optional SourcePTSTemporalInterval alongside CoarseReferenceInterval before enabling VIDEO_REFERENCE."
        ),
        "vip_fvs.semantic_index.SemanticIndexEngine": (
            "Add optional query_by_vector(index_root, spec, query_vectors, top_k) protocol method so "
            "pre-encoded IMAGE_REFERENCE/VIDEO_REFERENCE vectors reuse exact_top_k_indexed without duplicating storage."
        ),
    },
}


__all__ = [
    "BACKGROUND_OVER_POSE_BIAS_WARNING",
    "CalibratedFusionConfig",
    "CalibratedFusionHit",
    "CandidateModalityNotExecutableError",
    "CandidateMultimodalQuery",
    "CandidateQueryModality",
    "CandidateRecord",
    "CandidateRetrievalAdapter",
    "CandidateRetrievalResult",
    "CandidateSearchHit",
    "CapabilityLevel",
    "CoarseReferenceInterval",
    "DIRECTIONAL_MOTION_UNSUPPORTED_WARNING",
    "EG2InferenceProfile",
    "FTS5_METADATA_COVERAGE_CAVEAT",
    "IntegrationCandidateError",
    "ModalityAvailability",
    "PROPOSED_VIP_FVS_EXTENSIONS",
    "QueryEnvelope",
    "QueryModality",
    "ReferenceQuery",
    "SemanticIndexEngineProtocol",
    "SingleVectorInterleavingRejectedError",
    "TemporalDirectionUnsupportedError",
    "build_candidate_space_binding",
    "calibrated_late_fuse",
    "validate_video_processor_options",
]
