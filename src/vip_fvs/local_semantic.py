"""Checked local-semantic runtime seam for the FVS.

This module is intentionally *not* a model loader.  A caller supplies an
already checked local runtime: ordered image/text embedding callables and the
immutable :class:`SemanticSpace` identity they implement.  The adapter only
connects that runtime to :mod:`vip_fvs.retrieval_adapter`; model acquisition,
device selection, digest checking, and offline enforcement belong to the
``persistent_local_index`` runtime layer.

Fake execution is available only when explicitly requested.  A real-mode
invocation with a missing callable or semantic-space identity fails closed and
never substitutes the fake runtime or a remote/provider fallback.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from .retrieval_adapter import (
    RetrievalResult,
    fake_image_embedder,
    fake_semantic_space,
    fake_text_embedder,
    retrieve,
)
from .semantic_index import SemanticSpace
from .eg2_runtime import (
    EncodeVideoWindows,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    encode_video_windows_checked,
)


EmbedImages = Callable[[Sequence[Path]], np.ndarray]
EmbedTexts = Callable[[Sequence[str]], np.ndarray]


@dataclass(frozen=True)
class SyntheticEG2Profile:
    """Complete, explicit identity for model-free EG2 adapter qualification."""

    profile_id: str
    model_identity: str
    processor_identity: str
    encoder_contract_id: str
    preprocessing_id: str
    dimension: int
    normalization_tolerance: float
    sampling_policy_id: str = "synthetic-sampling-v1"
    sampling_policy_version: int = 1
    window_construction_id: str = "synthetic-window-v1"
    stream_selection_policy_id: str = "synthetic-stream-v1"
    source_time_policy_id: str = "source-pts-v1"
    runtime_identity: str = "vip07-synthetic-eg2-runtime-v1"
    d01_fingerprint: str = "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176"

    def __post_init__(self) -> None:
        for name in (
            "profile_id", "model_identity", "processor_identity", "encoder_contract_id",
            "preprocessing_id", "sampling_policy_id", "window_construction_id",
            "stream_selection_policy_id", "source_time_policy_id", "runtime_identity",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise LocalSemanticRuntimeError("EG2_PROFILE_INCOMPATIBLE")
        if type(self.dimension) is not int or self.dimension <= 0:
            raise LocalSemanticRuntimeError("EG2_PROFILE_INCOMPATIBLE")
        if type(self.sampling_policy_version) is not int or self.sampling_policy_version <= 0:
            raise LocalSemanticRuntimeError("EG2_PROFILE_INCOMPATIBLE")
        try:
            tolerance = float(self.normalization_tolerance)
        except (OverflowError, TypeError, ValueError):
            tolerance = math.nan
        if (isinstance(self.normalization_tolerance, bool)
                or not isinstance(self.normalization_tolerance, (int, float))
                or not math.isfinite(tolerance)
                or self.normalization_tolerance != 1e-6):
            raise LocalSemanticRuntimeError("EG2_PROFILE_INCOMPATIBLE")
        if self.d01_fingerprint != "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176":
            raise LocalSemanticRuntimeError("EG2_PROFILE_INCOMPATIBLE")

    @property
    def profile_fingerprint(self) -> str:
        identity = {
            "profile_id": self.profile_id,
            "model_identity": self.model_identity,
            "processor_identity": self.processor_identity,
            "encoder_contract_id": self.encoder_contract_id,
            "preprocessing_id": self.preprocessing_id,
            "dimension": self.dimension,
            "dtype": "<f4",
            "normalization": "l2",
            "representation_kind": "VIDEO_WINDOW",
            "normalization_tolerance": float(self.normalization_tolerance),
            "sampling_policy_id": self.sampling_policy_id,
            "sampling_policy_version": self.sampling_policy_version,
            "window_construction_id": self.window_construction_id,
            "stream_selection_policy_id": self.stream_selection_policy_id,
            "source_time_policy_id": self.source_time_policy_id,
            "runtime_identity": self.runtime_identity,
            "d01_fingerprint": self.d01_fingerprint,
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
        return hashlib.sha256(encoded.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class ProfiledVideoEmbeddingBatch:
    profile_id: str
    profile_fingerprint: str
    vectors: np.ndarray
    receipts: tuple[ProcessorReceipt, ...]


@dataclass(frozen=True)
class CheckedSyntheticEG2Runtime:
    """Model-free adapter proving separate query and ordered-window routes."""

    profile: SyntheticEG2Profile
    text_encoder: EmbedTexts
    video_encoder: EncodeVideoWindows

    def embed_texts(self, queries: Sequence[str]) -> np.ndarray:
        values = tuple(queries)
        if not values or any(not isinstance(value, str) or not value.strip() for value in values):
            raise LocalSemanticRuntimeError("EG2_QUERY_TEXT_INVALID")
        vectors = self.text_encoder(values)
        _validate_profile_vectors(vectors, len(values), self.profile, "EG2_QUERY_EMBEDDINGS_INVALID")
        return vectors

    def encode_video_windows(self, windows: Sequence[OrderedVideoWindow]) -> ProfiledVideoEmbeddingBatch:
        submitted = tuple(windows)
        if any(
            not isinstance(window, OrderedVideoWindow)
            or window.construction_id != self.profile.window_construction_id
            or window.sampling_policy_id != self.profile.sampling_policy_id
            or window.sampling_policy_version != self.profile.sampling_policy_version
            for window in submitted
        ):
            raise LocalSemanticRuntimeError("EG2_PROFILE_WINDOW_POLICY_MISMATCH")
        checked = encode_video_windows_checked(
            submitted, self.video_encoder, expected_dimension=self.profile.dimension,
            normalization_tolerance=self.profile.normalization_tolerance,
        )
        _validate_profile_vectors(
            checked.vectors, len(submitted), self.profile, "EG2_VIDEO_EMBEDDINGS_INVALID"
        )
        return ProfiledVideoEmbeddingBatch(
            self.profile.profile_id, self.profile.profile_fingerprint,
            checked.vectors, checked.receipts,
        )

    def bind_video_build_spec(self, template: Any) -> Any:
        """Bind store identity to this profile while retaining expected windows."""
        from dataclasses import replace

        from persistent_local_index.video_persistence import VideoBuildSpec

        if not isinstance(template, VideoBuildSpec):
            raise LocalSemanticRuntimeError("EG2_VIDEO_BUILD_SPEC_REQUIRED")
        space = dict(template.space)
        space.update({
            "model_identity": self.profile.model_identity,
            "processor_identity": self.profile.processor_identity,
            "encoder_contract_id": self.profile.encoder_contract_id,
            "d01_fingerprint": self.profile.d01_fingerprint,
            "dimension": self.profile.dimension,
            "normalization_tolerance": float(self.profile.normalization_tolerance),
        })
        policy = dict(template.policy)
        policy.update({
            "window_construction_id": self.profile.window_construction_id,
            "sampling_policy_id": self.profile.sampling_policy_id,
            "sampling_policy_version": self.profile.sampling_policy_version,
            "preprocessing_id": self.profile.preprocessing_id,
            "stream_selection_policy_id": self.profile.stream_selection_policy_id,
            "source_time_policy_id": self.profile.source_time_policy_id,
        })
        if any(
            window["construction_id"] != self.profile.window_construction_id
            or window["sampling_policy_id"] != self.profile.sampling_policy_id
            or window["sampling_policy_version"] != self.profile.sampling_policy_version
            for window in template.expected_coverage
        ):
            raise LocalSemanticRuntimeError("EG2_PROFILE_WINDOW_POLICY_MISMATCH")
        return replace(template, space=space, policy=policy,
                       runtime_identity=self.profile.profile_fingerprint)


def _validate_profile_vectors(vectors: object, rows: int, profile: SyntheticEG2Profile, code: str) -> None:
    if (not isinstance(vectors, np.ndarray) or vectors.shape != (rows, profile.dimension)
            or vectors.dtype != np.dtype("float32") or not np.isfinite(vectors).all()):
        raise LocalSemanticRuntimeError(code)
    norms = np.linalg.norm(vectors.astype(np.float64, copy=False), axis=1)
    if np.any(norms == 0) or np.any(np.abs(norms - 1.0) > profile.normalization_tolerance):
        raise LocalSemanticRuntimeError(code)


def resolve_synthetic_eg2_runtime(
    *, profile: SyntheticEG2Profile | None,
    text_encoder: EmbedTexts | None,
    video_encoder: EncodeVideoWindows | None,
) -> CheckedSyntheticEG2Runtime:
    """Resolve one explicit profile and two distinct injected encoder routes."""
    if not isinstance(profile, SyntheticEG2Profile):
        raise LocalSemanticRuntimeError("EG2_PROFILE_REQUIRED")
    if not callable(text_encoder):
        raise LocalSemanticRuntimeError("EG2_TEXT_ENCODER_REQUIRED")
    if not callable(video_encoder):
        raise LocalSemanticRuntimeError("EG2_VIDEO_ENCODER_REQUIRED")
    if text_encoder is video_encoder:
        raise LocalSemanticRuntimeError("EG2_ENCODER_ROUTES_MUST_BE_DISTINCT")
    return CheckedSyntheticEG2Runtime(profile, text_encoder, video_encoder)


class LocalSemanticRuntimeError(ValueError):
    """Fail-closed configuration or invocation of the local semantic seam."""


@dataclass(frozen=True)
class CheckedLocalSemanticRuntime:
    """An embedding runtime checked before it crosses the FVS boundary.

    ``fake`` is a provenance flag, not an implicit fallback switch.  For a
    real runtime it must be false and all three real components must be
    supplied.  ``runtime_identity`` is caller-owned metadata (for example a
    runtime/version digest) and is retained without interpreting it as a model
    identity; the semantic-space object remains the identity authority.
    """

    image_embedder: EmbedImages
    text_embedder: EmbedTexts
    semantic_space: SemanticSpace
    fake: bool = False
    runtime_identity: str | None = None

    @property
    def fake_embedder(self) -> bool:
        """Compatibility spelling used by the existing retrieval seam."""
        return self.fake

    def __post_init__(self) -> None:
        if not callable(self.image_embedder):
            raise LocalSemanticRuntimeError("IMAGE_EMBEDDER_REQUIRED")
        if not callable(self.text_embedder):
            raise LocalSemanticRuntimeError("TEXT_EMBEDDER_REQUIRED")
        if not isinstance(self.semantic_space, SemanticSpace):
            raise LocalSemanticRuntimeError("SEMANTIC_SPACE_REQUIRED")
        if not isinstance(self.fake, bool):
            raise LocalSemanticRuntimeError("INVALID_FAKE_MODE")


def checked_runtime(
    *,
    image_embedder: EmbedImages | None,
    text_embedder: EmbedTexts | None,
    semantic_space: SemanticSpace | None,
    fake: bool = False,
    runtime_identity: str | None = None,
) -> CheckedLocalSemanticRuntime:
    """Validate and construct the explicit runtime seam.

    The function deliberately does not discover, import, instantiate, or
    download a model.  ``fake=True`` still requires an explicit caller choice;
    use :func:`fake_runtime` for the deterministic synthetic implementation.
    """
    if image_embedder is None:
        raise LocalSemanticRuntimeError("IMAGE_EMBEDDER_REQUIRED")
    if text_embedder is None:
        raise LocalSemanticRuntimeError("TEXT_EMBEDDER_REQUIRED")
    if semantic_space is None:
        raise LocalSemanticRuntimeError("SEMANTIC_SPACE_REQUIRED")
    return CheckedLocalSemanticRuntime(
        image_embedder=image_embedder,
        text_embedder=text_embedder,
        semantic_space=semantic_space,
        fake=fake,
        runtime_identity=runtime_identity,
    )


def build_local_semantic_runtime(config: Any) -> CheckedLocalSemanticRuntime:
    """Build a checked runtime from an explicit, already-local configuration.

    This is a compatibility seam for coordinators and tests.  It deliberately
    accepts callables supplied by the caller; it does not import Transformers,
    download weights, select a device, or manufacture a fake runtime.  A
    configuration may provide ``runtime_factory`` (returning a checked
    runtime), or the three explicit ``image_embedder``, ``text_embedder`` and
    ``semantic_space`` fields consumed by :func:`checked_runtime`.
    """
    if config is None:
        raise LocalSemanticRuntimeError("LOCAL_SEMANTIC_CONFIG_REQUIRED")
    factory = config.get("runtime_factory") if isinstance(config, dict) else getattr(config, "runtime_factory", None)
    if factory is not None:
        if not callable(factory):
            raise LocalSemanticRuntimeError("RUNTIME_FACTORY_REQUIRED")
        runtime = factory()
        if not isinstance(runtime, CheckedLocalSemanticRuntime):
            raise LocalSemanticRuntimeError("CHECKED_RUNTIME_REQUIRED")
        if runtime.fake:
            raise LocalSemanticRuntimeError("REAL_RUNTIME_MUST_NOT_BE_FAKE")
        return runtime
    def value(name: str) -> Any:
        return config.get(name) if isinstance(config, dict) else getattr(config, name, None)
    runtime = checked_runtime(
        image_embedder=value("image_embedder"), text_embedder=value("text_embedder"),
        semantic_space=value("semantic_space"), fake=False,
        runtime_identity=value("runtime_identity"),
    )
    return runtime


def fake_runtime() -> CheckedLocalSemanticRuntime:
    """Return the visibly synthetic runtime used by local FVS tests."""
    return CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
        runtime_identity="vip-fvs-fake-runtime/v1",
    )


@dataclass(frozen=True)
class LocalSemanticResult:
    """Retrieval output plus the checked runtime boundary provenance."""

    retrieval: RetrievalResult
    runtime_identity: str | None
    fake: bool

    def __post_init__(self) -> None:
        if not isinstance(self.fake, bool):
            raise LocalSemanticRuntimeError("INVALID_FAKE_MODE")
        if not isinstance(getattr(self.retrieval, "fake_embedder_used", None), bool):
            raise LocalSemanticRuntimeError("INVALID_FAKE_MODE")
        if self.retrieval.fake_embedder_used is not self.fake:
            raise LocalSemanticRuntimeError("FAKE_EMBEDDER_PROVENANCE_MISMATCH")

    @property
    def generation_id(self) -> str:
        return self.retrieval.generation_id

    @property
    def space_id(self) -> str:
        return self.retrieval.space_id

    @property
    def hits(self) -> tuple[Any, ...]:
        return self.retrieval.hits

    @property
    def invocation_ref(self) -> str:
        return self.retrieval.invocation_ref

    @property
    def fake_embedder_used(self) -> bool:
        return self.retrieval.fake_embedder_used


def retrieve_local_semantic(
    source_binding: Any,
    query: str | Sequence[str],
    index_root: Path,
    *,
    runtime: CheckedLocalSemanticRuntime,
    top_k: int = 5,
    invocation_ref: str = "fvs:local-semantic",
) -> LocalSemanticResult:
    """Run FVS retrieval through an already checked local runtime.

    There is no model fallback: a real runtime is passed to the existing
    persistent-index adapter exactly as supplied.  The source binding and
    invocation reference remain owned by the existing retrieval contract.
    """
    if not isinstance(runtime, CheckedLocalSemanticRuntime):
        raise LocalSemanticRuntimeError("CHECKED_RUNTIME_REQUIRED")
    result = retrieve(
        source_binding,
        query,
        Path(index_root),
        top_k=top_k,
        fake_embedder=runtime.fake,
        image_embedder=runtime.image_embedder,
        text_embedder=runtime.text_embedder,
        semantic_space=runtime.semantic_space,
        invocation_ref=invocation_ref,
    )
    return LocalSemanticResult(result, runtime.runtime_identity, runtime.fake)


@dataclass(frozen=True)
class LocalSemanticRuntimeAdapter:
    """Small stateful façade for coordinators that retain a checked runtime."""

    runtime: CheckedLocalSemanticRuntime

    def retrieve(
        self,
        source_binding: Any,
        query: str | Sequence[str],
        index_root: Path,
        *,
        top_k: int = 5,
        invocation_ref: str = "fvs:local-semantic",
    ) -> LocalSemanticResult:
        return retrieve_local_semantic(
            source_binding,
            query,
            index_root,
            runtime=self.runtime,
            top_k=top_k,
            invocation_ref=invocation_ref,
        )


_REAL_EG2_LOADER_TOKEN = object()


@dataclass(frozen=True)
class DirectModalityEG2Identity:
    """Versioned identity fields that distinguish the direct-modality EG2 encoder."""

    representation_id: str
    representation_version: int
    model_revision: str
    model_inventory_sha256: str
    weights_sha256: str
    processor_identity: str
    processor_digest: str
    tokenizer_inventory_sha256: str
    effective_modality_config_sha256: str
    runtime_lock_sha256: str
    runtime_identity: str
    package_set_sha256: str
    lexical_interpreter_sha256: str
    encoder_contract_id: str
    encoder_implementation_sha256: str
    prompt_name: str
    prompt_task: str
    prompt_text: str
    route_contract_id: str
    preprocessing_policy_id: str
    capability_kind: str

    def __post_init__(self) -> None:
        text_fields = (
            "representation_id", "model_revision", "processor_identity", "runtime_identity",
            "encoder_contract_id", "prompt_name", "prompt_task", "prompt_text",
            "route_contract_id", "preprocessing_policy_id",
        )
        digest_fields = (
            "model_inventory_sha256", "weights_sha256", "processor_digest",
            "tokenizer_inventory_sha256", "effective_modality_config_sha256",
            "runtime_lock_sha256", "package_set_sha256", "lexical_interpreter_sha256",
            "encoder_implementation_sha256",
        )
        if any(not isinstance(getattr(self, name), str) or not getattr(self, name).strip()
               for name in text_fields):
            raise LocalSemanticRuntimeError("DIRECT_MODALITY_IDENTITY_INCOMPATIBLE")
        if type(self.representation_version) is not int or self.representation_version != 2:
            raise LocalSemanticRuntimeError("DIRECT_MODALITY_IDENTITY_INCOMPATIBLE")
        if self.capability_kind not in {"POINT", "VIDEO_WINDOW"}:
            raise LocalSemanticRuntimeError("DIRECT_MODALITY_IDENTITY_INCOMPATIBLE")
        expected_capability = {
            "vip07-real-eg2-point-direct-modality-v2": "POINT",
            "vip07-real-eg2-video-direct-modality-v2": "VIDEO_WINDOW",
        }.get(self.representation_id)
        if expected_capability != self.capability_kind:
            raise LocalSemanticRuntimeError("DIRECT_MODALITY_IDENTITY_INCOMPATIBLE")
        if any(not _is_sha256(getattr(self, name)) for name in digest_fields):
            raise LocalSemanticRuntimeError("DIRECT_MODALITY_IDENTITY_INCOMPATIBLE")

    def canonical_record(self) -> dict[str, object]:
        """Return the complete stable identity record for fingerprinting."""
        return {
            "representation_id": self.representation_id,
            "representation_version": self.representation_version,
            "model_revision": self.model_revision,
            "model_inventory_sha256": self.model_inventory_sha256,
            "weights_sha256": self.weights_sha256,
            "processor_identity": self.processor_identity,
            "processor_digest": self.processor_digest,
            "tokenizer_inventory_sha256": self.tokenizer_inventory_sha256,
            "effective_modality_config_sha256": self.effective_modality_config_sha256,
            "runtime_lock_sha256": self.runtime_lock_sha256,
            "runtime_identity": self.runtime_identity,
            "package_set_sha256": self.package_set_sha256,
            "lexical_interpreter_sha256": self.lexical_interpreter_sha256,
            "encoder_contract_id": self.encoder_contract_id,
            "encoder_implementation_sha256": self.encoder_implementation_sha256,
            "prompt_name": self.prompt_name,
            "prompt_task": self.prompt_task,
            "prompt_text": self.prompt_text,
            "route_contract_id": self.route_contract_id,
            "preprocessing_policy_id": self.preprocessing_policy_id,
            "capability_kind": self.capability_kind,
        }


def _is_sha256(value: object) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(character in "0123456789abcdef" for character in value))


@dataclass(frozen=True)
class RealEG2Profile:
    """Explicit, fail-closed identity for real local EmbeddingGemma 2 qualification."""

    profile_id: str
    model_identity: str
    model_revision: str
    weights_sha256: str
    processor_digest: str
    processor_identity: str
    encoder_contract_id: str
    preprocessing_id: str
    prompt_name: str
    representation_kind: str
    document_prompt_name: str | None = None
    artifact_inventory_sha256: str | None = None
    dimension: int = 768
    dtype: str = "<f4"
    normalization: str = "l2"
    normalization_tolerance: float = 1e-6
    device_policy: str = "LOCAL_MPS"
    weight_dtype: str = "bfloat16"
    video_soft_tokens: int = 140
    do_sample_frames: bool = False
    add_timestamps: bool = False
    sampling_policy_id: str = "real-eg2-sampling-v1"
    sampling_policy_version: int = 1
    window_construction_id: str = "real-eg2-window-v1"
    stream_selection_policy_id: str = "real-eg2-stream-v1"
    source_time_policy_id: str = "source-pts-v1"
    runtime_identity: str = "vip07-real-eg2-runtime-v1"
    qualification_mode: str = "REAL_EG2"
    representation_identity: DirectModalityEG2Identity | None = None

    def __post_init__(self) -> None:
        for name in (
            "profile_id", "model_identity", "model_revision", "processor_identity",
            "encoder_contract_id", "preprocessing_id", "prompt_name",
            "sampling_policy_id", "window_construction_id", "stream_selection_policy_id",
            "source_time_policy_id", "runtime_identity",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        for digest_name in ("weights_sha256", "processor_digest"):
            digest = getattr(self, digest_name)
            if (not isinstance(digest, str) or len(digest) != 64
                    or any(ch not in "0123456789abcdef" for ch in digest)):
                raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.representation_kind not in {"POINT", "VIDEO_WINDOW"}:
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.document_prompt_name is not None and (
            not isinstance(self.document_prompt_name, str) or not self.document_prompt_name.strip()
        ):
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.artifact_inventory_sha256 is not None and (
            not isinstance(self.artifact_inventory_sha256, str)
            or len(self.artifact_inventory_sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in self.artifact_inventory_sha256)
        ):
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if type(self.dimension) is not int or self.dimension != 768:
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.dtype != "<f4" or self.normalization != "l2":
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if (isinstance(self.normalization_tolerance, bool)
                or not isinstance(self.normalization_tolerance, (int, float))
                or float(self.normalization_tolerance) != 1e-6):
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.device_policy != "LOCAL_MPS" or self.weight_dtype != "bfloat16":
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if type(self.video_soft_tokens) is not int or self.video_soft_tokens <= 0:
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.do_sample_frames is not False or self.add_timestamps is not False:
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if type(self.sampling_policy_version) is not int or self.sampling_policy_version <= 0:
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.qualification_mode != "REAL_EG2":
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")
        if self.representation_identity is not None and (
            type(self.representation_identity) is not DirectModalityEG2Identity
            or self.profile_id != self.representation_identity.representation_id
            or self.representation_kind != self.representation_identity.capability_kind
            or self.model_revision != self.representation_identity.model_revision
            or self.weights_sha256 != self.representation_identity.weights_sha256
            or self.processor_identity != self.representation_identity.processor_identity
            or self.processor_digest != self.representation_identity.processor_digest
            or self.encoder_contract_id != self.representation_identity.encoder_contract_id
            or self.preprocessing_id != self.representation_identity.preprocessing_policy_id
            or self.prompt_name != self.representation_identity.prompt_name
            or self.artifact_inventory_sha256 != self.representation_identity.model_inventory_sha256
        ):
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_INCOMPATIBLE")

    @property
    def profile_fingerprint(self) -> str:
        identity = {
            "profile_id": self.profile_id,
            "model_identity": self.model_identity,
            "model_revision": self.model_revision,
            "weights_sha256": self.weights_sha256,
            "processor_digest": self.processor_digest,
            "processor_identity": self.processor_identity,
            "encoder_contract_id": self.encoder_contract_id,
            "preprocessing_id": self.preprocessing_id,
            "prompt_name": self.prompt_name,
            "document_prompt_name": self.document_prompt_name,
            "artifact_inventory_sha256": self.artifact_inventory_sha256,
            "representation_kind": self.representation_kind,
            "dimension": self.dimension,
            "dtype": self.dtype,
            "normalization": self.normalization,
            "normalization_tolerance": float(self.normalization_tolerance),
            "device_policy": self.device_policy,
            "weight_dtype": self.weight_dtype,
            "video_soft_tokens": self.video_soft_tokens,
            "do_sample_frames": self.do_sample_frames,
            "add_timestamps": self.add_timestamps,
            "sampling_policy_id": self.sampling_policy_id,
            "sampling_policy_version": self.sampling_policy_version,
            "window_construction_id": self.window_construction_id,
            "stream_selection_policy_id": self.stream_selection_policy_id,
            "source_time_policy_id": self.source_time_policy_id,
            "runtime_identity": self.runtime_identity,
            "qualification_mode": self.qualification_mode,
        }
        if self.representation_identity is not None:
            identity["representation_identity"] = self.representation_identity.canonical_record()
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
        return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def validate_p13_real_eg2_profile(profile: object) -> RealEG2Profile:
    """Enforce the initial bounded P1.3 qualification policy on RealEG2Profile."""
    if type(profile) is not RealEG2Profile:
        raise LocalSemanticRuntimeError("REAL_EG2_P13_POLICY_INCOMPATIBLE")
    if (
        profile.device_policy != "LOCAL_MPS"
        or profile.weight_dtype != "bfloat16"
        or profile.dimension != 768
        or profile.dtype != "<f4"
        or profile.normalization != "l2"
        or float(profile.normalization_tolerance) != 1e-6
        or profile.prompt_name != "Retrieval-query"
        or profile.document_prompt_name is not None
        or profile.video_soft_tokens != 140
        or profile.do_sample_frames is not False
        or profile.add_timestamps is not False
        or profile.representation_kind not in {"POINT", "VIDEO_WINDOW"}
        or profile.qualification_mode != "REAL_EG2"
    ):
        raise LocalSemanticRuntimeError("REAL_EG2_P13_POLICY_INCOMPATIBLE")
    return profile


def validate_direct_modality_real_eg2_profile(profile: object) -> RealEG2Profile:
    """Validate the separately versioned direct-modality POINT or video profile."""
    identity = getattr(profile, "representation_identity", None)
    if (type(profile) is not RealEG2Profile or type(identity) is not DirectModalityEG2Identity
            or profile.profile_id != identity.representation_id
            or profile.representation_kind != identity.capability_kind
            or profile.document_prompt_name is not None
            or profile.normalization_tolerance != 1e-6
            or profile.prompt_name != identity.prompt_name
            or profile.model_revision != identity.model_revision
            or profile.weights_sha256 != identity.weights_sha256
            or profile.processor_digest != identity.processor_digest
            or profile.processor_identity != identity.processor_identity
            or profile.encoder_contract_id != identity.encoder_contract_id
            or profile.preprocessing_id != identity.preprocessing_policy_id
            or profile.artifact_inventory_sha256 != identity.model_inventory_sha256
            or profile.runtime_identity != identity.runtime_identity):
        raise LocalSemanticRuntimeError("REAL_EG2_DIRECT_MODALITY_PROFILE_INCOMPATIBLE")
    return profile


def validate_real_eg2_profile(profile: object) -> RealEG2Profile:
    """Explicitly dispatch legacy P1.3 and versioned direct-modality validation."""
    if type(profile) is not RealEG2Profile:
        raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_REQUIRED")
    if profile.representation_identity is None:
        return validate_p13_real_eg2_profile(profile)
    return validate_direct_modality_real_eg2_profile(profile)


@dataclass(frozen=True)
class CheckedRealEG2Runtime:
    """Checked real local EG2 runtime; never interchangeable with CheckedSyntheticEG2Runtime."""

    profile: RealEG2Profile
    text_encoder: EmbedTexts
    video_encoder: EncodeVideoWindows
    image_encoder: EmbedImages | None = None
    is_test_double: bool = True
    _qualification_authority_token: object | None = field(default=None, repr=False, compare=False)

    def embed_texts(self, queries: Sequence[str]) -> np.ndarray:
        values = tuple(queries)
        if not values or any(not isinstance(value, str) or not value.strip() for value in values):
            raise LocalSemanticRuntimeError("EG2_QUERY_TEXT_INVALID")
        vectors = self.text_encoder(values)
        _validate_real_eg2_vectors(vectors, len(values), self.profile, "REAL_EG2_QUERY_EMBEDDINGS_INVALID")
        return vectors

    def embed_images(self, image_inputs: Sequence[object]) -> np.ndarray:
        if self.profile.representation_kind != "POINT":
            raise LocalSemanticRuntimeError("REAL_EG2_REPRESENTATION_MISMATCH")
        if self.image_encoder is None:
            raise LocalSemanticRuntimeError("REAL_EG2_IMAGE_ENCODER_REQUIRED")
        values = tuple(image_inputs)
        if not values:
            raise LocalSemanticRuntimeError("REAL_EG2_IMAGE_INPUT_INVALID")
        vectors = self.image_encoder(values)
        _validate_real_eg2_vectors(vectors, len(values), self.profile, "REAL_EG2_IMAGE_EMBEDDINGS_INVALID")
        return vectors

    def encode_video_windows(self, windows: Sequence[OrderedVideoWindow]) -> ProfiledVideoEmbeddingBatch:
        if self.profile.representation_kind != "VIDEO_WINDOW":
            raise LocalSemanticRuntimeError("REAL_EG2_REPRESENTATION_MISMATCH")
        submitted = tuple(windows)
        if any(
            not isinstance(window, OrderedVideoWindow)
            or window.construction_id != self.profile.window_construction_id
            or window.sampling_policy_id != self.profile.sampling_policy_id
            or window.sampling_policy_version != self.profile.sampling_policy_version
            for window in submitted
        ):
            raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_WINDOW_POLICY_MISMATCH")
        checked = encode_video_windows_checked(
            submitted,
            self.video_encoder,
            expected_dimension=self.profile.dimension,
            normalization_tolerance=self.profile.normalization_tolerance,
        )
        _validate_real_eg2_vectors(
            checked.vectors, len(submitted), self.profile, "REAL_EG2_VIDEO_EMBEDDINGS_INVALID"
        )
        return ProfiledVideoEmbeddingBatch(
            self.profile.profile_id, self.profile.profile_fingerprint,
            checked.vectors, checked.receipts,
        )


def is_controlled_real_runtime(runtime: object) -> bool:
    """True only when runtime was constructed by the controlled real-EG2 loader."""
    return (
        type(runtime) is CheckedRealEG2Runtime
        and runtime.is_test_double is False
        and runtime._qualification_authority_token is _REAL_EG2_LOADER_TOKEN
    )


def _bind_controlled_real_eg2_runtime(
    *,
    profile: RealEG2Profile,
    text_encoder: EmbedTexts,
    video_encoder: EncodeVideoWindows,
    image_encoder: EmbedImages | None = None,
    is_test_double: bool = False,
) -> CheckedRealEG2Runtime:
    """Internal trusted factory for the controlled local EG2 loader only."""
    validated = validate_real_eg2_profile(profile)
    return CheckedRealEG2Runtime(
        profile=validated,
        text_encoder=text_encoder,
        video_encoder=video_encoder,
        image_encoder=image_encoder,
        is_test_double=bool(is_test_double),
        _qualification_authority_token=None if is_test_double else _REAL_EG2_LOADER_TOKEN,
    )


def _validate_real_eg2_vectors(vectors: object, rows: int, profile: RealEG2Profile, code: str) -> None:
    if (not isinstance(vectors, np.ndarray)
            or vectors.ndim != 2
            or vectors.shape != (rows, profile.dimension)
            or vectors.dtype != np.dtype(profile.dtype)
            or not np.all(np.isfinite(vectors))):
        raise LocalSemanticRuntimeError(code)
    norms = np.linalg.norm(vectors.astype(np.float64), axis=1)
    if not np.all(np.isfinite(norms)) or np.any(np.abs(norms - 1.0) > profile.normalization_tolerance):
        raise LocalSemanticRuntimeError(code)


def resolve_real_eg2_runtime(
    *,
    profile: object,
    text_encoder: EmbedTexts | None,
    video_encoder: EncodeVideoWindows | None,
    image_encoder: EmbedImages | None = None,
    is_test_double: bool = True,
) -> CheckedRealEG2Runtime:
    """Bind injected callables as an explicit non-qualifying test-double runtime."""
    if type(profile) is not RealEG2Profile:
        raise LocalSemanticRuntimeError("REAL_EG2_PROFILE_REQUIRED")
    if not callable(text_encoder):
        raise LocalSemanticRuntimeError("REAL_EG2_TEXT_ENCODER_REQUIRED")
    if not callable(video_encoder):
        raise LocalSemanticRuntimeError("REAL_EG2_VIDEO_ENCODER_REQUIRED")
    if image_encoder is not None and not callable(image_encoder):
        raise LocalSemanticRuntimeError("REAL_EG2_IMAGE_ENCODER_INVALID")
    if text_encoder is video_encoder:
        raise LocalSemanticRuntimeError("REAL_EG2_ENCODER_ROUTES_MUST_BE_DISTINCT")
    _ = is_test_double  # Injected callers are always non-qualifying test doubles.
    return CheckedRealEG2Runtime(
        profile=profile,
        text_encoder=text_encoder,
        video_encoder=video_encoder,
        image_encoder=image_encoder,
        is_test_double=True,
        _qualification_authority_token=None,
    )


def semantic_space_for_real_eg2_profile(profile: RealEG2Profile) -> SemanticSpace:
    """Build a fail-closed SemanticSpace bound to the full qualified REAL_EG2 POINT profile."""
    if type(profile) is not RealEG2Profile or profile.representation_kind != "POINT":
        raise LocalSemanticRuntimeError("REAL_EG2_POINT_PROFILE_REQUIRED")
    validate_real_eg2_profile(profile)
    return SemanticSpace(
        model_identity=profile.model_identity,
        frozen_revision=profile.model_revision,
        weights_sha256=profile.weights_sha256,
        processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.profile_fingerprint,
        text_preprocessing_contract=(
            f"{profile.encoder_contract_id}:{profile.prompt_name}:{profile.profile_fingerprint[:16]}"
        ),
        embedding_dim=profile.dimension,
        dtype="float32",
        normalization=profile.normalization,
    )


def real_eg2_point_local_runtime(runtime: CheckedRealEG2Runtime) -> CheckedLocalSemanticRuntime:
    """Adapt a CheckedRealEG2Runtime(POINT) to CheckedLocalSemanticRuntime without hiding test-double state."""
    if type(runtime) is not CheckedRealEG2Runtime or runtime.profile.representation_kind != "POINT":
        raise LocalSemanticRuntimeError("REAL_EG2_POINT_RUNTIME_REQUIRED")
    if runtime.image_encoder is None:
        raise LocalSemanticRuntimeError("REAL_EG2_IMAGE_ENCODER_REQUIRED")
    return CheckedLocalSemanticRuntime(
        image_embedder=runtime.embed_images,
        text_embedder=runtime.embed_texts,
        semantic_space=semantic_space_for_real_eg2_profile(runtime.profile),
        fake=bool(runtime.is_test_double),
        runtime_identity=f"{runtime.profile.runtime_identity}:{runtime.profile.profile_fingerprint}",
    )


# Coordinator-friendly short names.  These aliases do not create another
# implementation or another model-loading path.
LocalSemanticRuntime = CheckedLocalSemanticRuntime
run_local_semantic = retrieve_local_semantic


__all__ = [
    "SyntheticEG2Profile",
    "DirectModalityEG2Identity",
    "RealEG2Profile",
    "ProfiledVideoEmbeddingBatch",
    "CheckedSyntheticEG2Runtime",
    "CheckedRealEG2Runtime",
    "resolve_synthetic_eg2_runtime",
    "resolve_real_eg2_runtime",
    "semantic_space_for_real_eg2_profile",
    "validate_p13_real_eg2_profile",
    "validate_direct_modality_real_eg2_profile",
    "validate_real_eg2_profile",
    "real_eg2_point_local_runtime",
    "CheckedLocalSemanticRuntime",
    "LocalSemanticResult",
    "LocalSemanticRuntime",
    "LocalSemanticRuntimeError",
    "LocalSemanticRuntimeAdapter",
    "checked_runtime",
    "build_local_semantic_runtime",
    "fake_runtime",
    "retrieve_local_semantic",
    "run_local_semantic",
]
