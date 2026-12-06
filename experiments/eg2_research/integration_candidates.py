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

from collections import defaultdict
from dataclasses import asdict, dataclass, field, replace
from enum import Enum
import importlib.util
import math
from pathlib import Path
import sys
from types import ModuleType
from typing import Any, Callable, Mapping, Protocol, Sequence, runtime_checkable

import numpy as np

from gate0.split import relation_components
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

    Lane B measured 6/6 top-1 convergence of ``"{text} <|image|>"`` (``prompt_name=None``)
    to ``image_only`` (``cos(interleaved, image) = 0.8284..0.8912 < 1.0``, discrete
    retrieval metric ``delta = 0.0``) and failure on ``o09_q1``.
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
    embedding_dim: int = 768,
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
        embedding_dim=embedding_dim,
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
    """Configuration for late fusion replacing rejected O09 single-vector interleaving.

    Default ``0.70 / 0.30`` weights and ``(-1.0, 0.0)`` thresholds are unvalidated
    heuristic defaults (``is_empirically_calibrated=False``,
    ``calibration_status="UNVALIDATED_HEURISTIC_DEFAULT"``), not empirically fitted
    on a held-out ``val`` split. Default ``fusion_semantics`` is
    ``"compensatory_weighted_ranking"``, which does not verify conjunctive constraint
    satisfaction unless ``"conjunctive_threshold_gated"`` is selected.
    """

    image_weight: float = 0.70
    text_weight: float = 0.30
    strategy: str = "calibrated_score"  # "calibrated_score" ("linear_weighted" alias) or "weighted_rrf"
    rrf_k: int = 60
    min_text_top_score: float = -1.0
    min_text_score_spread: float = 0.0
    top_k: int = 10
    missing_candidate_policy: str = "arm_min_penalty"  # "arm_min_penalty" | "require_intersection" | "zero_legacy"
    gate_constant_text: bool = True
    fusion_semantics: str = "compensatory_weighted_ranking"  # "compensatory_weighted_ranking" | "conjunctive_threshold_gated"
    conjunctive_min_image_score: float | None = None
    conjunctive_min_text_score: float | None = None
    conjunctive_filter_mode: str = "exclude"  # "exclude" | "demote"
    calibration_status: str = "UNVALIDATED_HEURISTIC_DEFAULT"
    is_empirically_calibrated: bool = False

    def __post_init__(self) -> None:
        for name in ("image_weight", "text_weight"):
            val = getattr(self, name)
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)) or float(val) < 0.0:
                raise ValueError(f"{name} must be a finite float >= 0.0")
        if self.image_weight == 0.0 and self.text_weight == 0.0:
            raise ValueError("At least one fusion arm weight must be > 0.0")
        if self.strategy not in ("calibrated_score", "linear_weighted", "weighted_rrf"):
            raise ValueError(f"UNSUPPORTED_FUSION_STRATEGY:{self.strategy!r}")
        if isinstance(self.rrf_k, bool) or not isinstance(self.rrf_k, int) or self.rrf_k < 0:
            raise ValueError("rrf_k must be a non-negative integer")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or self.top_k < 1:
            raise ValueError("top_k must be a positive integer")
        if isinstance(self.min_text_top_score, bool) or not math.isfinite(float(self.min_text_top_score)):
            raise ValueError("min_text_top_score must be finite")
        if isinstance(self.min_text_score_spread, bool) or not math.isfinite(float(self.min_text_score_spread)) or float(self.min_text_score_spread) < 0.0:
            raise ValueError("min_text_score_spread must be finite and >= 0.0")
        if self.missing_candidate_policy not in ("arm_min_penalty", "require_intersection", "zero_legacy"):
            raise ValueError(f"UNSUPPORTED_MISSING_CANDIDATE_POLICY:{self.missing_candidate_policy!r}")
        if not isinstance(self.gate_constant_text, bool):
            raise ValueError("gate_constant_text must be a bool")
        if self.fusion_semantics not in ("compensatory_weighted_ranking", "conjunctive_threshold_gated"):
            raise ValueError(f"UNSUPPORTED_FUSION_SEMANTICS:{self.fusion_semantics!r}")
        if self.conjunctive_filter_mode not in ("exclude", "demote"):
            raise ValueError(f"UNSUPPORTED_CONJUNCTIVE_FILTER_MODE:{self.conjunctive_filter_mode!r}")
        for name in ("conjunctive_min_image_score", "conjunctive_min_text_score"):
            cval = getattr(self, name)
            if cval is not None:
                if isinstance(cval, bool) or not isinstance(cval, (int, float)) or not math.isfinite(float(cval)):
                    raise ValueError(f"{name} must be finite or None")
        if (
            self.fusion_semantics == "compensatory_weighted_ranking"
            and (self.conjunctive_min_image_score is not None or self.conjunctive_min_text_score is not None)
        ):
            raise ValueError("CONJUNCTIVE_THRESHOLDS_REQUIRE_CONJUNCTIVE_SEMANTICS")
        if not isinstance(self.calibration_status, str) or not self.calibration_status.strip():
            raise ValueError("calibration_status must be a non-empty string")
        if not isinstance(self.is_empirically_calibrated, bool):
            raise ValueError("is_empirically_calibrated must be a bool")
        if self.is_empirically_calibrated and self.calibration_status == "UNVALIDATED_HEURISTIC_DEFAULT":
            raise ValueError(
                "INVALID_CALIBRATION_PROVENANCE: is_empirically_calibrated=True requires a non-default calibration_status"
            )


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
    calibration_status: str = "UNVALIDATED_HEURISTIC_DEFAULT"
    is_empirically_calibrated: bool = False
    fusion_semantics: str = "compensatory_weighted_ranking"
    text_gating_reason: str = "NONE"
    gating_active: bool = False
    conjunctive_satisfied: bool | None = None


def _evaluate_text_arm_gating(
    txt_ordered: list[tuple[str, float]],
    cfg: CalibratedFusionConfig,
) -> tuple[bool, float, bool, str]:
    """Return ``(text_gated_out, eff_text_w, gating_active, text_gating_reason)``."""
    eff_text_w = float(cfg.text_weight)
    if eff_text_w <= 0.0:
        return False, 0.0, False, "TEXT_WEIGHT_ZERO"
    if not txt_ordered:
        return True, 0.0, True, "EMPTY_TEXT_ARM"

    txt_vals = [val for _, val in txt_ordered]
    top_txt = txt_vals[0]
    spread_txt = txt_vals[0] - txt_vals[-1] if len(txt_vals) > 1 else 0.0
    if top_txt < cfg.min_text_top_score:
        return True, 0.0, True, "BELOW_MIN_TEXT_TOP_SCORE"
    if spread_txt < cfg.min_text_score_spread:
        return True, 0.0, True, "BELOW_MIN_TEXT_SCORE_SPREAD"
    if cfg.gate_constant_text and len(txt_vals) > 1 and spread_txt <= 0.0:
        return True, 0.0, True, "CONSTANT_TEXT_SPREAD"
    if cfg.min_text_top_score <= -1.0 and cfg.min_text_score_spread <= 0.0:
        return False, eff_text_w, False, "DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE"
    return False, eff_text_w, False, "NONE"


def _scale_safe_missing_penalty(observed_scores: Mapping[str, float]) -> float:
    """Return a finite strictly negative penalty strictly below ``min(observed_scores.values())``."""
    min_val = min(float(v) for v in observed_scores.values())
    base = min(0.0, min_val)
    next_down = math.nextafter(base, -math.inf)
    step_down = base - max(1e-6, abs(base) * 1e-6)
    finite_candidates = [x for x in (next_down, step_down) if math.isfinite(x) and x < base]
    if not finite_candidates:
        raise ValueError(f"FINITE_MISSING_PENALTY_UNAVAILABLE:min_score={min_val!r}")
    return min(finite_candidates)


def calibrated_late_fuse(
    image_scores: Mapping[str, float],
    text_scores: Mapping[str, float],
    *,
    config: CalibratedFusionConfig | None = None,
) -> list[CalibratedFusionHit]:
    """Fuse separate ``image`` and ``text`` arms via weighted ranking or conjunctive gating.

    Note: default ``0.70 / 0.30`` weights and ``(-1.0, 0.0)`` thresholds are unvalidated
    heuristic defaults (``is_empirically_calibrated=False``), not empirically calibrated
    on held-out ``val`` data. Default ``fusion_semantics="compensatory_weighted_ranking"``
    produces a compensatory score blend; set
    ``fusion_semantics="conjunctive_threshold_gated"`` when both visual and textual
    minimum thresholds must be satisfied simultaneously.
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
    img_clean = dict(img_ordered)
    txt_clean = dict(txt_ordered)

    text_gated_out, eff_text_w, gating_active, text_gating_reason = _evaluate_text_arm_gating(
        txt_ordered, cfg
    )
    eff_img_w = float(cfg.image_weight)

    active_img = eff_img_w > 0.0 and bool(img_ranks)
    active_txt = eff_text_w > 0.0 and bool(txt_ranks) and not text_gated_out
    if not active_img and not active_txt:
        return []

    if cfg.missing_candidate_policy == "require_intersection":
        if active_img and active_txt:
            all_cids = sorted(set(img_ranks) & set(txt_ranks))
            if not all_cids:
                return []
        elif active_img:
            all_cids = sorted(img_ranks)
        else:
            all_cids = sorted(txt_ranks)
    else:
        all_cids = sorted((set(img_ranks) if active_img else set()) | (set(txt_ranks) if active_txt else set()))

    if cfg.strategy == "weighted_rrf":
        fused_by_cid: dict[str, float] = {}
        for cid in all_cids:
            score = 0.0
            if active_img and cid in img_ranks:
                score += eff_img_w / float(cfg.rrf_k + img_ranks[cid])
            if active_txt and cid in txt_ranks:
                score += eff_text_w / float(cfg.rrf_k + txt_ranks[cid])
            fused_by_cid[cid] = score
    else:
        if active_img and active_txt:
            denom = eff_img_w + eff_text_w
            w_img = eff_img_w / denom
            w_txt = eff_text_w / denom
            if cfg.missing_candidate_policy == "arm_min_penalty":
                img_missing_val = _scale_safe_missing_penalty(img_clean)
                txt_missing_val = _scale_safe_missing_penalty(txt_clean)
            else:
                img_missing_val = 0.0
                txt_missing_val = 0.0
            fused_by_cid = {}
            for cid in all_cids:
                s_img = img_clean[cid] if cid in img_ranks else img_missing_val
                s_txt = txt_clean[cid] if cid in txt_ranks else txt_missing_val
                fused = w_img * s_img + w_txt * s_txt
                if not math.isfinite(fused):
                    raise ValueError(f"FINITE_MISSING_PENALTY_UNAVAILABLE:non_finite_fused_score:{cid!r}")
                fused_by_cid[cid] = fused
        elif active_img:
            fused_by_cid = {cid: img_clean[cid] for cid in all_cids}
        else:
            fused_by_cid = {cid: txt_clean[cid] for cid in all_cids}

    conjunctive_map: dict[str, bool | None]
    if cfg.fusion_semantics == "conjunctive_threshold_gated":
        conjunctive_map = {}
        for cid in all_cids:
            has_both = active_img and active_txt and (cid in img_ranks) and (cid in txt_ranks)
            img_ok = has_both and (
                cfg.conjunctive_min_image_score is None
                or img_clean[cid] >= float(cfg.conjunctive_min_image_score)
            )
            txt_ok = has_both and (
                cfg.conjunctive_min_text_score is None
                or txt_clean[cid] >= float(cfg.conjunctive_min_text_score)
            )
            conjunctive_map[cid] = bool(has_both and img_ok and txt_ok)

        if cfg.conjunctive_filter_mode == "exclude":
            eligible = [(cid, fused_by_cid[cid]) for cid in all_cids if conjunctive_map[cid]]
            ordered_fused = sorted(eligible, key=lambda item: (-item[1], item[0]))[: cfg.top_k]
        else:
            ordered_fused = sorted(
                fused_by_cid.items(),
                key=lambda item: (not bool(conjunctive_map[item[0]]), -item[1], item[0]),
            )[: cfg.top_k]
    else:
        conjunctive_map = {cid: None for cid in all_cids}
        ordered_fused = sorted(fused_by_cid.items(), key=lambda item: (-item[1], item[0]))[: cfg.top_k]

    return [
        CalibratedFusionHit(
            candidate_id=cid,
            rank=idx,
            fused_score=float(score),
            image_score=img_clean[cid] if cid in img_clean else None,
            text_score=txt_clean[cid] if cid in txt_clean else None,
            image_rank=img_ranks.get(cid),
            text_rank=txt_ranks.get(cid),
            effective_image_weight=eff_img_w if active_img else 0.0,
            effective_text_weight=eff_text_w if active_txt else 0.0,
            text_arm_gated_out=text_gated_out,
            calibration_status=cfg.calibration_status,
            is_empirically_calibrated=cfg.is_empirically_calibrated,
            fusion_semantics=cfg.fusion_semantics,
            text_gating_reason=text_gating_reason,
            gating_active=gating_active,
            conjunctive_satisfied=conjunctive_map[cid],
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
    source_id: str | None = None
    group_id: str | None = None
    performer_group_id: str | None = None
    session_id: str | None = None
    derived_from_asset_id: str | None = None
    source_revision_ref: str | None = None
    provenance_ref: str | None = None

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
        for attr in (
            "source_id",
            "group_id",
            "performer_group_id",
            "session_id",
            "derived_from_asset_id",
            "source_revision_ref",
            "provenance_ref",
        ):
            val = getattr(self, attr)
            if val is not None and (not isinstance(val, str) or not val.strip()):
                raise ValueError(f"{attr} must be a non-empty string or None")


def _extract_attr_or_key(obj: Any, name: str) -> str | None:
    if obj is None:
        return None
    val = obj.get(name) if isinstance(obj, Mapping) else getattr(obj, name, None)
    if isinstance(val, str) and val.strip():
        return val
    return None


def _find_same_source_candidate_ids(
    reference_query: ReferenceQuery,
    candidates: Sequence[CandidateRecord],
    *,
    bundle: Any | None = None,
    reference_sample_id: str | None = None,
    reference_metadata: Any | None = None,
) -> set[str]:
    """Identify candidate_ids sharing source/revision/group/performer/session/derivation lineage."""
    ref = _coerce_reference_query(reference_query)

    ref_asset_ids: set[str] = {ref.reference_id}
    if reference_sample_id is not None:
        if not isinstance(reference_sample_id, str) or not reference_sample_id.strip():
            raise ValueError("reference_sample_id must be a non-empty string or None")
        ref_asset_ids.add(reference_sample_id)

    ref_revisions: set[str] = {ref.source_revision_ref}
    ref_provenances: set[str] = {ref.provenance_ref}
    ref_source_ids: set[str] = {ref.provenance_ref}
    ref_group_ids: set[str] = set()
    ref_performer_ids: set[str] = set()
    ref_session_ids: set[str] = set()
    ref_derived_ids: set[str] = {ref.reference_id}
    if reference_sample_id is not None:
        ref_derived_ids.add(reference_sample_id)

    if reference_metadata is not None:
        for attr, bucket in (
            ("sample_id", ref_asset_ids),
            ("candidate_id", ref_asset_ids),
            ("source_revision_sha256", ref_revisions),
            ("source_sha256", ref_revisions),
            ("source_revision_ref", ref_revisions),
            ("provenance_ref", ref_provenances),
            ("source_id", ref_source_ids),
            ("group_id", ref_group_ids),
            ("performer_group_id", ref_performer_ids),
            ("session_id", ref_session_ids),
            ("derived_from_asset_id", ref_derived_ids),
        ):
            val = _extract_attr_or_key(reference_metadata, attr)
            if val is not None:
                bucket.add(val)

    if bundle is not None:
        samples = getattr(bundle, "samples", ())
        sample_ids: list[str] = []
        samples_by_id: dict[str, Any] = {}
        by_source_id: dict[str, list[str]] = defaultdict(list)
        by_rev: dict[str, list[str]] = defaultdict(list)
        by_group: dict[str, list[str]] = defaultdict(list)
        by_perf: dict[str, list[str]] = defaultdict(list)
        by_sess: dict[str, list[str]] = defaultdict(list)
        by_deriv: dict[str, list[str]] = defaultdict(list)

        for sample in samples:
            sid = sample.sample_id
            sample_ids.append(sid)
            samples_by_id[sid] = sample
            by_source_id[sample.source_id].append(sid)
            by_rev[sample.source_revision_sha256].append(sid)
            by_group[sample.group_id].append(sid)
            by_perf[sample.performer_group_id].append(sid)
            by_sess[sample.session_id].append(sid)
            if sample.derived_from_asset_id is not None:
                by_deriv[sample.derived_from_asset_id].append(sid)

        edges: list[tuple[str, str]] = []
        for bucket in (by_source_id, by_rev, by_group, by_perf, by_sess, by_deriv):
            for members in bucket.values():
                if len(members) > 1:
                    head = members[0]
                    for other in members[1:]:
                        edges.append((head, other))
        for sample in samples:
            parent_ref = sample.derived_from_asset_id
            if parent_ref is None:
                continue
            if parent_ref in samples_by_id:
                edges.append((sample.sample_id, parent_ref))
            for src_match in by_source_id.get(parent_ref, ()):
                edges.append((sample.sample_id, src_match))

        components = relation_components(sample_ids, edges)
        seed_sids: set[str] = set()
        for sid, sample in samples_by_id.items():
            if (
                sid in ref_asset_ids
                or sample.source_revision_sha256 in ref_revisions
                or sample.source_id in ref_source_ids
                or sample.group_id in ref_group_ids
                or sample.performer_group_id in ref_performer_ids
                or sample.session_id in ref_session_ids
                or (sample.derived_from_asset_id is not None and sample.derived_from_asset_id in ref_derived_ids)
            ):
                seed_sids.add(sid)

        for comp in components:
            comp_set = set(comp)
            if comp_set & seed_sids:
                for sid in comp_set:
                    sample = samples_by_id[sid]
                    ref_asset_ids.add(sid)
                    ref_source_ids.add(sample.source_id)
                    ref_revisions.add(sample.source_revision_sha256)
                    ref_group_ids.add(sample.group_id)
                    ref_performer_ids.add(sample.performer_group_id)
                    ref_session_ids.add(sample.session_id)
                    ref_derived_ids.add(sid)
                    if sample.derived_from_asset_id is not None:
                        ref_derived_ids.add(sample.derived_from_asset_id)

    matched: set[str] = set()
    for cand in candidates:
        if (
            cand.candidate_id in ref_asset_ids
            or cand.candidate_id in ref_derived_ids
            or (cand.source_sha256 is not None and cand.source_sha256 in ref_revisions)
            or (cand.source_revision_ref is not None and cand.source_revision_ref in ref_revisions)
            or (cand.provenance_ref is not None and (cand.provenance_ref in ref_provenances or cand.provenance_ref in ref_source_ids))
            or (cand.source_id is not None and cand.source_id in ref_source_ids)
            or (cand.group_id is not None and cand.group_id in ref_group_ids)
            or (cand.performer_group_id is not None and cand.performer_group_id in ref_performer_ids)
            or (cand.session_id is not None and cand.session_id in ref_session_ids)
            or (cand.derived_from_asset_id is not None and (cand.derived_from_asset_id in ref_asset_ids or cand.derived_from_asset_id in ref_derived_ids or cand.derived_from_asset_id in ref_source_ids))
        ):
            matched.add(cand.candidate_id)
    return matched


def exclude_same_source_candidates(
    reference_query: ReferenceQuery,
    candidates: Sequence[CandidateRecord],
    *,
    bundle: Any | None = None,
    reference_sample_id: str | None = None,
    reference_metadata: Any | None = None,
) -> list[CandidateRecord]:
    """Filter out candidates sharing source, revision, or 6-axis connected-component lineage."""
    excluded_ids = _find_same_source_candidate_ids(
        reference_query,
        candidates,
        bundle=bundle,
        reference_sample_id=reference_sample_id,
        reference_metadata=reference_metadata,
    )
    return [c for c in candidates if c.candidate_id not in excluded_ids]


def assert_reference_query_source_disjoint(
    reference_query: ReferenceQuery,
    candidates: Sequence[CandidateRecord],
    *,
    bundle: Any | None = None,
    reference_sample_id: str | None = None,
    reference_metadata: Any | None = None,
) -> list[CandidateRecord]:
    """Fail closed if any candidate shares source, revision, or 6-axis lineage with ``reference_query``."""
    excluded_ids = _find_same_source_candidate_ids(
        reference_query,
        candidates,
        bundle=bundle,
        reference_sample_id=reference_sample_id,
        reference_metadata=reference_metadata,
    )
    if excluded_ids:
        raise ValueError(f"SAME_SOURCE_VARIANT_DETECTED:{','.join(sorted(excluded_ids))}")
    return list(candidates)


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
                    "calibration_status": cfg.calibration_status,
                    "is_empirically_calibrated": cfg.is_empirically_calibrated,
                    "fusion_semantics": cfg.fusion_semantics,
                    "missing_candidate_policy": cfg.missing_candidate_policy,
                    "default_thresholds_provide_no_magnitude_gate": bool(
                        cfg.min_text_top_score <= -1.0 and cfg.min_text_score_spread <= 0.0
                    ),
                },
            )

        img_vec = self._embed_image_ref(cand_query.reference)
        img_scored = self._rank_dense(img_vec, validated)
        image_scores = {c.candidate_id: score for c, score in img_scored}

        txt_vec = self._embed_texts([cand_query.text])[0]
        txt_scored = self._rank_dense(txt_vec, validated)
        text_scores = {c.candidate_id: score for c, score in txt_scored}

        txt_ordered_for_prov = sorted(text_scores.items(), key=lambda item: (-item[1], item[0]))
        text_gated_out_prov, _, gating_active_prov, text_gating_reason_prov = _evaluate_text_arm_gating(
            txt_ordered_for_prov, cfg
        )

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
                    "gating_active": fh.gating_active,
                    "text_gating_reason": fh.text_gating_reason,
                    "calibration_status": fh.calibration_status,
                    "is_empirically_calibrated": fh.is_empirically_calibrated,
                    "fusion_semantics": fh.fusion_semantics,
                    "conjunctive_satisfied": fh.conjunctive_satisfied,
                },
            )
            for fh in fused_hits
        )
        _, lexical_fallback_mode = self._search_lexical(
            expansion.variants if expansion is not None else (),
            list(by_id.keys()),
            top_k=top_k,
        )
        return CandidateRetrievalResult(
            query_modality=CandidateQueryModality.COMPOUND_TEXT_IMAGE.value,
            arm_id="O09_calibrated_late_fusion",
            space_id=self.space_binding.space_id,
            hits=hits,
            experimental_candidate=True,
            lexical_fallback_mode=lexical_fallback_mode,
            expansion=expansion,
            ambiguity_warnings=expansion.ambiguity_warnings,
            warnings=cand_query.metadata_warnings,
            provenance={
                "profile_id": self.profile.profile_id,
                "single_vector_interleaving_rejected": True,
                "fusion_strategy": cfg.strategy,
                "calibration_status": cfg.calibration_status,
                "is_empirically_calibrated": cfg.is_empirically_calibrated,
                "fusion_semantics": cfg.fusion_semantics,
                "missing_candidate_policy": cfg.missing_candidate_policy,
                "text_arm_gated_out": text_gated_out_prov,
                "gating_active": gating_active_prov,
                "text_gating_reason": text_gating_reason_prov,
                "default_thresholds_provide_no_magnitude_gate": bool(
                    cfg.min_text_top_score <= -1.0 and cfg.min_text_score_spread <= 0.0
                ),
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


@dataclass(frozen=True)
class ProbeBudgetSpec:
    """Strictly offline, proposal-only budget contract for bounded real-model diagnostic probes."""

    probe_id: str
    opportunity_id: str
    max_encoded_inputs: int
    max_mps_seconds: float
    device: str = "LOCAL_MPS"
    dtype: str = "bfloat16"
    vision_tokens_per_frame: int = 140
    add_timestamps: bool = False
    do_sample_frames: bool = False
    network_egress_allowed: bool = False
    training_allowed: bool = False
    execution_authorized: bool = False
    proposal_only: bool = True
    owner_grant_required: bool = True
    required_owner_grant_ref: str = "PENDING_CONSOLIDATED_OWNER_PROBE_GRANT"

    def __post_init__(self) -> None:
        if not isinstance(self.probe_id, str) or not self.probe_id.strip():
            raise ValueError("probe_id must be a non-empty string")
        if not isinstance(self.opportunity_id, str) or not self.opportunity_id.strip():
            raise ValueError("opportunity_id must be a non-empty string")
        if isinstance(self.max_encoded_inputs, bool) or not isinstance(self.max_encoded_inputs, int) or self.max_encoded_inputs < 1:
            raise ValueError("max_encoded_inputs must be a positive integer")
        if (
            isinstance(self.max_mps_seconds, bool)
            or not isinstance(self.max_mps_seconds, (int, float))
            or not math.isfinite(float(self.max_mps_seconds))
            or float(self.max_mps_seconds) <= 0.0
        ):
            raise ValueError("max_mps_seconds must be a finite float > 0.0")
        if self.device != "LOCAL_MPS":
            raise ValueError(f"UNSUPPORTED_PROBE_DEVICE:{self.device!r}: expected 'LOCAL_MPS'")
        if self.dtype == "float16":
            raise ValueError("FP16_FORBIDDEN: EmbeddingGemma 2 forbids float16")
        if self.dtype not in ("bfloat16", "float32"):
            raise ValueError(f"UNSUPPORTED_DTYPE:{self.dtype!r}")
        if (
            isinstance(self.vision_tokens_per_frame, bool)
            or not isinstance(self.vision_tokens_per_frame, int)
            or self.vision_tokens_per_frame not in (140, 280)
        ):
            raise ValueError("vision_tokens_per_frame must be 140 or 280")
        if not isinstance(self.add_timestamps, bool):
            raise ValueError("add_timestamps must be a bool")
        if self.add_timestamps:
            raise TemporalDirectionUnsupportedError("ADD_TIMESTAMPS_REJECTED: add_timestamps must remain False")
        if self.do_sample_frames is not False:
            raise ValueError("DO_SAMPLE_FRAMES_MUST_BE_FALSE")
        if self.network_egress_allowed is not False:
            raise ValueError("NETWORK_EGRESS_FORBIDDEN")
        if self.training_allowed is not False:
            raise ValueError("TRAINING_FORBIDDEN_IN_DIAGNOSTIC_PROBE")
        if self.execution_authorized is not False:
            raise ValueError("EXECUTION_NOT_AUTHORIZED: probe specs are proposal-only until Owner grant")
        if self.proposal_only is not True:
            raise ValueError("PROPOSAL_ONLY_REQUIRED: probe specs must keep proposal_only=True")
        if self.owner_grant_required is not True:
            raise ValueError("OWNER_GRANT_REQUIRED: owner_grant_required must remain True")
        if not isinstance(self.required_owner_grant_ref, str) or not self.required_owner_grant_ref.strip():
            raise ValueError("required_owner_grant_ref must be a non-empty string")


@dataclass(frozen=True)
class BoundedProbeSpec:
    """Offline design-only specification for a bounded real-model diagnostic probe."""

    probe_id: str
    title: str
    opportunity_id: str
    budget: ProbeBudgetSpec
    space_binding: SpaceBinding
    experimental_conditions: tuple[dict[str, Any], ...]
    required_metrics: tuple[str, ...]
    stop_conditions: tuple[str, ...]
    owner_grant_prerequisites: tuple[str, ...]
    prereq_status: str = "PROPOSAL_ONLY_AWAITING_OWNER_GRANT"
    execution_authorized: bool = False
    proposal_only: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.probe_id, str) or not self.probe_id.strip():
            raise ValueError("probe_id must be a non-empty string")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("title must be a non-empty string")
        if not isinstance(self.opportunity_id, str) or not self.opportunity_id.strip():
            raise ValueError("opportunity_id must be a non-empty string")
        if not isinstance(self.budget, ProbeBudgetSpec):
            raise TypeError("budget must be a ProbeBudgetSpec")
        if not isinstance(self.space_binding, SpaceBinding):
            raise TypeError("space_binding must be a SpaceBinding")
        if self.budget.probe_id != self.probe_id or self.budget.opportunity_id != self.opportunity_id:
            raise ValueError("PROBE_BUDGET_IDENTITY_MISMATCH")
        if self.execution_authorized is not False or self.budget.execution_authorized is not False:
            raise ValueError("EXECUTION_NOT_AUTHORIZED: BoundedProbeSpec cannot authorize execution")
        if self.proposal_only is not True or self.budget.proposal_only is not True:
            raise ValueError("PROPOSAL_ONLY_REQUIRED: BoundedProbeSpec must remain proposal_only=True")
        if not self.experimental_conditions:
            raise ValueError("experimental_conditions must be non-empty")
        if not self.required_metrics:
            raise ValueError("required_metrics must be non-empty")
        if not self.stop_conditions:
            raise ValueError("stop_conditions must be non-empty")
        if not self.owner_grant_prerequisites:
            raise ValueError("owner_grant_prerequisites must be non-empty")

    def to_dict(self) -> dict[str, Any]:
        return {
            "probe_id": self.probe_id,
            "title": self.title,
            "opportunity_id": self.opportunity_id,
            "prereq_status": self.prereq_status,
            "execution_authorized": self.execution_authorized,
            "proposal_only": self.proposal_only,
            "budget": asdict(self.budget),
            "space_id": self.space_binding.space_id,
            "experimental_conditions": [dict(c) for c in self.experimental_conditions],
            "required_metrics": list(self.required_metrics),
            "stop_conditions": list(self.stop_conditions),
            "owner_grant_prerequisites": list(self.owner_grant_prerequisites),
        }


def validate_probe_spec(spec: BoundedProbeSpec) -> BoundedProbeSpec:
    """Validate an offline design-only ``BoundedProbeSpec`` without executing any inference."""
    if not isinstance(spec, BoundedProbeSpec):
        raise TypeError("spec must be a BoundedProbeSpec")
    spec.__post_init__()
    spec.budget.__post_init__()
    return spec


def _validate_probe_mps_seconds(max_mps_seconds: float, *, cap: float, probe_label: str) -> None:
    if (
        isinstance(max_mps_seconds, bool)
        or not isinstance(max_mps_seconds, (int, float))
        or not math.isfinite(float(max_mps_seconds))
        or float(max_mps_seconds) <= 0.0
    ):
        raise ValueError(f"{probe_label}: max_mps_seconds must be a finite float > 0.0")
    if float(max_mps_seconds) > cap:
        raise ValueError(
            f"PROBE_BUDGET_EXCEEDS_CAP:{probe_label}:max_mps_seconds={float(max_mps_seconds)}:cap={cap}"
        )


def build_o09_diagnostic_probe_spec(
    *,
    max_encoded_inputs: int = 36,
    max_mps_seconds: float = 120.0,
    profile: EG2InferenceProfile | None = None,
) -> BoundedProbeSpec:
    """Build design-only Probe P1 (O09 prompt routing, processor tokenization, and text ablation)."""
    if isinstance(max_encoded_inputs, bool) or not isinstance(max_encoded_inputs, int) or max_encoded_inputs < 1 or max_encoded_inputs > 36:
        raise ValueError("PROBE_P1_CEILING_EXCEEDED: max_encoded_inputs must be in 1..36")
    _validate_probe_mps_seconds(max_mps_seconds, cap=120.0, probe_label="PROBE_P1")
    active_profile = profile or EG2InferenceProfile.default_bf16_140()
    sb = build_candidate_space_binding(active_profile)
    budget = ProbeBudgetSpec(
        probe_id="probe_p1_o09_prompt_and_tokenization",
        opportunity_id="O09",
        max_encoded_inputs=max_encoded_inputs,
        max_mps_seconds=max_mps_seconds,
        dtype=active_profile.dtype,
        vision_tokens_per_frame=active_profile.vision_tokens_per_frame,
    )
    return BoundedProbeSpec(
        probe_id=budget.probe_id,
        title="Probe P1: O09 Prompt Routing, Processor Tokenization & Text-Ablated Modality Conditioning",
        opportunity_id="O09",
        budget=budget,
        space_binding=sb,
        experimental_conditions=(
            {"arm": "text_only_retrieval_query", "prompt_name": "Retrieval-query", "payload": "text"},
            {"arm": "text_only_no_prompt", "prompt_name": None, "payload": "text"},
            {"arm": "image_only_no_prompt", "prompt_name": None, "payload": "image"},
            {"arm": "interleaved_suffix_no_prompt", "prompt_name": None, "template": "{text} <|image|>"},
            {"arm": "interleaved_suffix_retrieval_query", "prompt_name": "Retrieval-query", "template": "{text} <|image|>"},
            {"arm": "interleaved_prefix_no_prompt", "prompt_name": None, "template": "<|image|> {text}"},
            {"arm": "interleaved_empty_text_ablation", "prompt_name": None, "template": "<|image|>"},
        ),
        required_metrics=(
            "processor_input_ids_shape",
            "actual_input_token_count",
            "image_soft_token_count",
            "text_token_count",
            "cos_interleaved_vs_image_only",
            "cos_interleaved_vs_text_only",
            "cos_interleaved_vs_empty_text_ablation",
            "delta_cos_descriptive_vs_contradictory_text",
        ),
        stop_conditions=(
            "HALT_IF_ENCODED_INPUTS_EXCEED_36",
            "HALT_IF_MPS_SECONDS_EXCEED_120",
            "HALT_IF_NETWORK_EGRESS_OR_WEIGHT_MUTATION_DETECTED",
            "REJECT_SINGLE_VECTOR_IF_TEXT_ABLATION_COSINE_REMAINS_NEAR_1_OR_CONTRADICTORY_TEXT_DELTA_NEGLIGIBLE",
        ),
        owner_grant_prerequisites=(
            "Consolidated bounded real-model probe execution grant from Owner",
            "Offline HF_HUB_OFFLINE=1 + TRANSFORMERS_OFFLINE=1 + pre/post model.safetensors SHA-256 receipt",
        ),
    )


def build_o05_matched_query_roi_probe_spec(
    *,
    max_encoded_inputs: int = 32,
    max_mps_seconds: float = 120.0,
    profile: EG2InferenceProfile | None = None,
) -> BoundedProbeSpec:
    """Build design-only Probe P2 (O05 matched-query pose-vs-background 2x2 + blinded CropTransform ROI)."""
    if isinstance(max_encoded_inputs, bool) or not isinstance(max_encoded_inputs, int) or max_encoded_inputs < 1 or max_encoded_inputs > 32:
        raise ValueError("PROBE_P2_CEILING_EXCEEDED: max_encoded_inputs must be in 1..32")
    _validate_probe_mps_seconds(max_mps_seconds, cap=120.0, probe_label="PROBE_P2")
    active_profile = profile or EG2InferenceProfile.default_bf16_140()
    sb = build_candidate_space_binding(active_profile)
    budget = ProbeBudgetSpec(
        probe_id="probe_p2_o05_matched_query_and_roi",
        opportunity_id="O05",
        max_encoded_inputs=max_encoded_inputs,
        max_mps_seconds=max_mps_seconds,
        dtype=active_profile.dtype,
        vision_tokens_per_frame=active_profile.vision_tokens_per_frame,
    )
    return BoundedProbeSpec(
        probe_id=budget.probe_id,
        title="Probe P2: O05 Matched-Query 2x2 Pose-vs-Background & Pre-Frozen Blinded CropTransform ROI",
        opportunity_id="O05",
        budget=budget,
        space_binding=sb,
        experimental_conditions=(
            {"cell": "fixed_query_studio_poseA", "background": "studio_light", "color_confounder": "neutralized_grayscale", "container": "cfr_30_mp4"},
            {"cell": "fixed_query_stage_poseA", "background": "stage_dark", "color_confounder": "neutralized_grayscale", "container": "cfr_30_mp4"},
            {"cell": "roi_full_frame", "roi_mode": "full_frame", "blinded_pre_freeze": True, "time_domain": "SOURCE_PTS"},
            {"cell": "roi_padded_crop_transform", "roi_mode": "CropTransform_padded_0.15", "blinded_pre_freeze": True, "time_domain": "SOURCE_PTS"},
        ),
        required_metrics=(
            "matched_query_same_pose_diff_bg_minus_diff_pose_same_bg",
            "matched_query_color_neutralized_margin",
            "matched_query_container_cfr_vs_vfr_delta",
            "blinded_roi_vs_full_frame_paired_cosine_shift",
            "blinded_roi_vs_full_frame_rank_overlap",
        ),
        stop_conditions=(
            "HALT_IF_ENCODED_INPUTS_EXCEED_32",
            "HALT_IF_MPS_SECONDS_EXCEED_120",
            "HALT_IF_CROP_TRANSFORM_NOT_PREFROZEN_BEFORE_SCORING",
            "HALT_IF_POSE_LANDMARKER_NO_DETECTION_INTERPRETED_AS_ABSENCE",
        ),
        owner_grant_prerequisites=(
            "Consolidated bounded real-model probe execution grant from Owner",
            "Pre-frozen blinded CropTransform coordinates on identical SOURCE_PTS before any retrieval scoring",
            "Explicit rights-cleared adult stills/clips if extending beyond synthetic controls",
        ),
    )


def build_o06_source_disjoint_probe_spec(
    *,
    max_encoded_inputs: int = 32,
    max_mps_seconds: float = 180.0,
    profile: EG2InferenceProfile | None = None,
    human_labeled_pilot_available: bool = False,
) -> BoundedProbeSpec:
    """Build design-only Probe P3 (O06 strict source-disjoint video retrieval & multi-scale temporal geometry)."""
    if isinstance(max_encoded_inputs, bool) or not isinstance(max_encoded_inputs, int) or max_encoded_inputs < 1 or max_encoded_inputs > 32:
        raise ValueError("PROBE_P3_CEILING_EXCEEDED: max_encoded_inputs must be in 1..32")
    _validate_probe_mps_seconds(max_mps_seconds, cap=180.0, probe_label="PROBE_P3")
    active_profile = profile or EG2InferenceProfile.default_bf16_140()
    sb = build_candidate_space_binding(active_profile)
    budget = ProbeBudgetSpec(
        probe_id="probe_p3_o06_source_disjoint_multiscale",
        opportunity_id="O06",
        max_encoded_inputs=max_encoded_inputs,
        max_mps_seconds=max_mps_seconds,
        dtype=active_profile.dtype,
        vision_tokens_per_frame=active_profile.vision_tokens_per_frame,
    )
    prereq_status = (
        "PROPOSAL_ONLY_AWAITING_OWNER_GRANT"
        if human_labeled_pilot_available
        else "BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT"
    )
    return BoundedProbeSpec(
        probe_id=budget.probe_id,
        title="Probe P3: O06 Source-Disjoint Video-to-Video & Multi-Scale Temporal Geometry (CONTEXT/ACTION/FINE)",
        opportunity_id="O06",
        budget=budget,
        space_binding=sb,
        prereq_status=prereq_status,
        experimental_conditions=(
            {"arm": "source_disjoint_context_10s_32f_140t", "same_source_exclusion": "assert_reference_query_source_disjoint", "pooling": "per_profile_dedup"},
            {"arm": "source_disjoint_action_5s_40f_140t", "same_source_exclusion": "assert_reference_query_source_disjoint", "pooling": "per_profile_dedup"},
            {"arm": "source_disjoint_fine_1s_32f_140t", "same_source_exclusion": "assert_reference_query_source_disjoint", "pooling": "mean_vs_rrf_no_raw_max"},
        ),
        required_metrics=(
            "source_disjoint_strict_p_at_1",
            "source_disjoint_strict_p_at_5",
            "source_disjoint_strict_mrr",
            "source_disjoint_ndcg_at_10",
            "per_profile_parent_dedup_overlap",
            "cluster_bootstrap_ci_with_observed_n_groups",
        ),
        stop_conditions=(
            "HALT_IF_HUMAN_LABELED_CLEARED_PILOT_CLIPS_ABSENT",
            "HALT_IF_ANY_SAME_SOURCE_VARIANT_DETECTED",
            "HALT_IF_ENCODED_INPUTS_EXCEED_32_OR_MPS_SECONDS_EXCEED_180",
            "DO_NOT_USE_RAW_MAX_POOLING_ACROSS_MULTI_SCALE_FINE_CHILDREN",
        ),
        owner_grant_prerequisites=(
            "Cleared adult pilot video clips with O22 human judgments (strictly separated from synthetic O06 phase variants)",
            "Consolidated bounded real-model probe execution grant from Owner",
            "Strict 6-axis source-disjoint check via assert_reference_query_source_disjoint",
        ),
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
        "O09_single_vector_interleaved": (
            "REJECTED (6/6 top-1 convergence to image_only with discrete retrieval delta=0.0, "
            "cos(interleaved, image)=0.8284..0.8912; prompt settings differed and token counts were NOT_OBSERVED; "
            "replace with late fusion via calibrated_late_fuse with explicit heuristic/conjunctive provenance)"
        ),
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
    "BoundedProbeSpec",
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
    "ProbeBudgetSpec",
    "QueryEnvelope",
    "QueryModality",
    "ReferenceQuery",
    "SemanticIndexEngineProtocol",
    "SingleVectorInterleavingRejectedError",
    "TemporalDirectionUnsupportedError",
    "assert_reference_query_source_disjoint",
    "build_candidate_space_binding",
    "build_o05_matched_query_roi_probe_spec",
    "build_o06_source_disjoint_probe_spec",
    "build_o09_diagnostic_probe_spec",
    "calibrated_late_fuse",
    "exclude_same_source_candidates",
    "validate_probe_spec",
    "validate_video_processor_options",
]
