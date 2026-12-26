"""Model-free boundaries for the synthetic SigLIP2 adapter and native session.

This module provides two boundaries:

* :class:`Siglip2Adapter` / :func:`create_adapter` — the pre-existing injected
  embedding-method double used by synthetic slice tests.
* :class:`Siglip2Session` / :func:`open_siglip2_session` — the guarded SOURCE
  boundary (``encode_image_paths`` / ``encode_texts``) which rejects non-genuine
  doubles claiming ``authentic=True``.
* :class:`AuthenticSiglip2Session` / :func:`open_authentic_siglip2_session` — the
  authentic native SigLIP2 Base runtime loading verified local checkpoint assets
  with explicit lowercasing normalization, GemmaTokenizer tokenization, bidirectional
  attention masks, head pooling, and row-wise L2 float32 normalization.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, Sequence, runtime_checkable

import numpy as np

from .model_profile import ModelProfile, validate_model_profile

_PROFILE_DEVICE = {
    "cpu": "cpu",
    "pytorch-cpu": "cpu",
    "pytorch-mps": "mps",
}

_SESSION_METHODS = ("encode_image_paths", "encode_texts")

PINNED_SIGLIP2_BASE_ROOT = (
    Path.home()
    / "Library"
    / "Application Support"
    / "VideoIntelligencePipeline"
    / "models"
    / "siglip2-base-patch16-224"
    / "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
)
PINNED_SIGLIP2_BASE_REVISION = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
PINNED_SIGLIP2_BASE_WEIGHTS_SHA256 = (
    "612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b"
)
AUTHENTIC_TEXT_CONTRACT = "siglip2-base-224:text-authentic:v1"

# Requirements that only a separately authorized, native-accepted implementation
# can satisfy.  Recorded as data so later native work has a stable checklist.
AUTHENTIC_SESSION_REQUIREMENTS = (
    "processor_and_tokenizer_assets_digest_verified_before_open",
    "text_special_token_ids_resolved_49406_49407_discrepancy",
    "image_preprocessing_bound_to_profile_image_size_and_patch_size",
    "pooled_embedding_extraction_contract_pinned",
    "profile_precision_policy_applied",
    "device_backend_matches_profile_without_silent_cpu_fallback",
    "local_files_only_true_trust_remote_code_false_use_safetensors_true",
    "session_identity_bound_to_asset_digests_before_and_after_open",
)


def _mps_available() -> bool:
    try:
        import torch
    except ImportError:  # pragma: no cover
        return False
    return bool(torch.backends.mps.is_built() and torch.backends.mps.is_available())


def require_device(device: str) -> str:
    """Validate an explicitly requested device.  Never falls back silently."""
    if device not in ("cpu", "mps"):
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    if device == "mps" and not _mps_available():
        raise RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")
    return device


def _to_device(inputs: Any, device: str) -> dict[str, Any]:
    import torch

    target = torch.device(device)
    return {
        key: (value.to(target) if hasattr(value, "to") else value)
        for key, value in dict(inputs).items()
    }


def _synchronize(device: str) -> None:
    if device == "mps":
        import torch

        torch.mps.synchronize()


def _pooled_rows(output: Any) -> np.ndarray:
    pooled = getattr(output, "pooler_output", None)
    if pooled is None:
        if hasattr(output, "detach") and hasattr(output, "numpy"):
            pooled = output
        else:
            raise ValueError("MISSING_POOLER_OUTPUT")
    array = pooled.detach().to("cpu").float().numpy()
    if array.ndim == 1:
        array = array.reshape(1, -1)
    return np.ascontiguousarray(array, dtype=np.float32)


def l2_normalize(matrix: np.ndarray) -> np.ndarray:
    """Row-wise L2 normalization to float32, with explicit fail-closed guards."""
    array = np.asarray(matrix)
    if array.size == 0 or array.ndim != 2 or array.shape[0] == 0:
        raise ValueError(f"EMPTY_MATRIX:{getattr(array, 'shape', None)}")
    if not np.isfinite(array).all():
        raise ValueError("NON_FINITE_INPUT")
    norms = np.linalg.norm(array.astype(np.float64), axis=1, keepdims=True)
    if np.any(norms == 0.0):
        raise ValueError("ZERO_VECTOR_INPUT")
    return np.ascontiguousarray(array / norms, dtype=np.float32)


@dataclass(frozen=True)
class Siglip2Adapter:
    """Validated profile paired with an explicitly injected adapter double."""

    profile: ModelProfile
    implementation: Any

    def embed_images(self, images: Sequence[Any]) -> np.ndarray:
        return _validate_rows(
            self.implementation.embed_images(images), len(images), self.profile.embedding_dim
        )

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        return _validate_rows(
            self.implementation.embed_texts(texts), len(texts), self.profile.embedding_dim
        )


def _validate_rows(value: Any, expected_rows: int, dimension: int) -> np.ndarray:
    rows = np.asarray(value)
    if rows.ndim != 2 or rows.shape != (expected_rows, dimension):
        raise ValueError(
            f"ADAPTER_OUTPUT_SHAPE_INVALID:{rows.shape}!={(expected_rows, dimension)}"
        )
    if (
        not np.issubdtype(rows.dtype, np.number)
        or np.iscomplexobj(rows)
        or not np.isfinite(rows).all()
    ):
        raise ValueError("ADAPTER_OUTPUT_VALUES_INVALID")
    with np.errstate(over="ignore"):
        converted = np.ascontiguousarray(rows, dtype=np.float32)
    if not np.isfinite(converted).all():
        raise ValueError("ADAPTER_OUTPUT_VALUES_INVALID")
    return converted


def create_adapter(
    profile: ModelProfile, factory: Callable[[ModelProfile], Any]
) -> Siglip2Adapter:
    """Validate a V2 profile before constructing an injected implementation."""
    validate_model_profile(profile)
    if profile.family != "siglip2":
        raise ValueError("SIGLIP2_PROFILE_REQUIRED")
    if not callable(factory):
        raise ValueError("ADAPTER_FACTORY_REQUIRED")
    implementation = factory(profile)
    if not callable(getattr(implementation, "embed_images", None)):
        raise ValueError("ADAPTER_IMAGE_INTERFACE_REQUIRED")
    if not callable(getattr(implementation, "embed_texts", None)):
        raise ValueError("ADAPTER_TEXT_INTERFACE_REQUIRED")
    return Siglip2Adapter(profile=profile, implementation=implementation)


# --------------------------------------------------------------------------
# native session Protocol
# --------------------------------------------------------------------------


@runtime_checkable
class Siglip2Session(Protocol):
    """V2 encode surface named by the approved migration plan."""

    profile: ModelProfile
    runtime_identity: str
    authentic: bool

    def encode_image_paths(self, paths: Sequence[Path]) -> np.ndarray:
        """Return one L2-normalizable float row per input image path."""

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Return one L2-normalizable float row per input text."""


@dataclass(frozen=True)
class _InjectedSiglip2Session:
    """Guarded wrapper around an explicitly injected, non-authentic session."""

    profile: ModelProfile
    runtime_identity: str
    implementation: Any

    @property
    def authentic(self) -> bool:
        return False

    def encode_image_paths(self, paths: Sequence[Path]) -> np.ndarray:
        materialized = list(paths)
        return _validate_rows(
            self.implementation.encode_image_paths(materialized),
            len(materialized),
            self.profile.embedding_dim,
        )

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        materialized = list(texts)
        return _validate_rows(
            self.implementation.encode_texts(materialized),
            len(materialized),
            self.profile.embedding_dim,
        )


def _expected_device(profile: ModelProfile) -> str:
    expected = _PROFILE_DEVICE.get(profile.device_backend)
    if expected is None:
        raise ValueError(
            f"SIGLIP2_DEVICE_BACKEND_UNSUPPORTED:{profile.device_backend}"
        )
    return expected


def open_siglip2_session(
    profile: ModelProfile,
    model_root: Path,
    *,
    device: str,
    loader: Callable[[Path, str], Any] | None = None,
) -> Siglip2Session:
    """Open the guarded SOURCE-only V2 session boundary.

    Validates the closed profile, the absolute existing model root, and the
    profile-pinned device backend, then delegates construction to the injected
    ``loader`` and validates the returned implementation and its outputs.  It
    never reads a model/processor/tokenizer asset and never imports a model
    runtime.

    ``loader`` is mandatory: this slice deliberately provides no default
    authentic loader.  Passing ``None`` fails closed with
    ``SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE`` until a separately authorized,
    native-accepted runtime exists.
    """
    validate_model_profile(profile)
    if profile.family != "siglip2":
        raise ValueError("SIGLIP2_PROFILE_REQUIRED")
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE")
    if not root.is_dir():
        raise ValueError("SIGLIP2_MODEL_ROOT_NOT_FOUND")
    expected_device = _expected_device(profile)
    if device != expected_device:
        raise ValueError(
            f"SIGLIP2_DEVICE_PROFILE_MISMATCH:{device}!={expected_device}"
        )
    if loader is None:
        raise ValueError(
            "SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required"
        )
    if not callable(loader):
        raise ValueError("SIGLIP2_LOADER_REQUIRED")
    implementation = loader(root, device)
    if implementation is None:
        raise ValueError("SIGLIP2_SESSION_IMPLEMENTATION_REQUIRED")
    missing = [
        name for name in _SESSION_METHODS
        if not callable(getattr(implementation, name, None))
    ]
    if missing:
        raise ValueError("SIGLIP2_SESSION_INTERFACE_INCOMPLETE:" + ",".join(missing))
    identity = getattr(implementation, "runtime_identity", None)
    if not isinstance(identity, str) or not identity:
        raise ValueError("SIGLIP2_SESSION_IDENTITY_REQUIRED")
    # The session must declare which closed profile it encodes for; silently
    # assuming the requested profile would let a mismatched runtime produce
    # rows that the caller then attributes to the wrong representation.
    if getattr(implementation, "profile", None) != profile:
        raise ValueError("SIGLIP2_SESSION_PROFILE_MISMATCH")
    if getattr(implementation, "authentic", False) is not False:
        # A double silently claiming authentic identity would let synthetic
        # evidence masquerade as native acceptance.
        raise ValueError("SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE")
    return _InjectedSiglip2Session(
        profile=profile, runtime_identity=identity, implementation=implementation
    )


# --------------------------------------------------------------------------
# Authentic SigLIP2 Base Native Runtime
# --------------------------------------------------------------------------


def _consume_session_verified_open_weights(
    verified_open: Any, root: Path, device: str
) -> str | None:
    from .local_model import (
        _consume_verified_open_context,
        _get_active_verified_open,
        _VerifiedOpenTarget,
        _weights_stat_identity,
    )

    token = verified_open if verified_open is not None else _get_active_verified_open()
    if token is None:
        return None
    weights = root / "model.safetensors"
    current_stat = _weights_stat_identity(weights) if weights.is_file() else None
    consumed = _consume_verified_open_context(
        token,
        _VerifiedOpenTarget(
            model_root=root,
            device=device,
            operation="siglip2-authentic-session",
            weights_stat=current_stat,
        ),
    )
    if current_stat is None:
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    return consumed.weights_sha256


def _resolve_authentic_weights_sha256(
    root: Path, verified_weights_sha256: str | None
) -> str:
    from .model_space import digest_file

    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    weights_sha256 = (
        verified_weights_sha256
        if verified_weights_sha256 is not None
        else digest_file(weights)
    )
    if weights_sha256 != PINNED_SIGLIP2_BASE_WEIGHTS_SHA256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return weights_sha256


def _resolve_authentic_processor_digests(
    root: Path,
) -> tuple[dict[str, str], str, str]:
    from .model_space import (
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        build_processor_asset_digests,
        digest_image_preprocessing_assets,
        digest_processor_assets,
    )

    asset_digests = build_processor_asset_digests(root, SIGLIP2_BASE_PROCESSOR_ASSETS)
    processor_digest = digest_processor_assets(root, SIGLIP2_BASE_PROCESSOR_ASSETS)
    return asset_digests, processor_digest, digest_image_preprocessing_assets(root)


def _resolve_verified_processor_parts(
    root: Path, verified_artifacts: Any
) -> tuple[Any, str, str]:
    from .model_space import SIGLIP2_BASE_PROCESSOR_ASSETS

    matches_siglip2 = (
        verified_artifacts.processor_assets == SIGLIP2_BASE_PROCESSOR_ASSETS
        and verified_artifacts.processor_asset_digests is not None
    )
    if matches_siglip2:
        return (
            verified_artifacts.processor_asset_digests,
            verified_artifacts.processor_digest,
            verified_artifacts.image_preprocessing_digest,
        )
    return _resolve_authentic_processor_digests(root)


def _resolve_verified_artifacts_profile_parts(
    root: Path, verified_artifacts: Any
) -> tuple[str, Any, str, str, str]:
    from .local_model import is_boundary_verified_artifacts

    if not (root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if not is_boundary_verified_artifacts(verified_artifacts, model_root=root):
        raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")
    weights_sha256 = verified_artifacts.weights_sha256
    if weights_sha256 != PINNED_SIGLIP2_BASE_WEIGHTS_SHA256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    asset_digests, processor_digest, image_preprocessing_digest = _resolve_verified_processor_parts(
        root, verified_artifacts
    )
    return (
        weights_sha256,
        asset_digests,
        processor_digest,
        image_preprocessing_digest,
        verified_artifacts.frozen_revision,
    )


def _build_authentic_siglip2_base_profile_inner(
    root: Path,
    *,
    device_backend: str = "pytorch-cpu",
    precision_policy: tuple[str, int] = ("siglip2-fp32-compute-fp32-output", 1),
    verified_source: Any = None,
) -> ModelProfile:
    precision_policy_id, precision_policy_version = precision_policy
    if precision_policy_id != "siglip2-fp32-compute-fp32-output":
        raise ValueError("SIGLIP2_PRECISION_POLICY_UNSUPPORTED")
    if verified_source is not None and not isinstance(verified_source, str):
        (
            weights_sha256,
            asset_digests,
            processor_digest,
            image_preprocessing_digest,
            frozen_revision,
        ) = _resolve_verified_artifacts_profile_parts(root, verified_source)
    else:
        weights_sha256 = _resolve_authentic_weights_sha256(root, verified_source)
        asset_digests, processor_digest, image_preprocessing_digest = (
            _resolve_authentic_processor_digests(root)
        )
        frozen_revision = root.name if len(root.name) == 40 else PINNED_SIGLIP2_BASE_REVISION

    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision=frozen_revision,
        weights_sha256=weights_sha256,
        processor_asset_digests=asset_digests,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        text_preprocessing_contract=AUTHENTIC_TEXT_CONTRACT,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend=device_backend,
        precision_policy_id=precision_policy_id,
        precision_policy_version=precision_policy_version,
    )
    validate_model_profile(profile)
    return profile


def build_authentic_siglip2_base_profile(
    model_root: Path | str = PINNED_SIGLIP2_BASE_ROOT,
    *,
    device_backend: str = "pytorch-cpu",
    **options: Any,
) -> ModelProfile:
    """Build a validated ModelProfile bound to the authentic SigLIP2 Base local files."""
    from .local_model import _get_active_verified_open

    precision_policy_id = options.pop("precision_policy_id", "siglip2-fp32-compute-fp32-output")
    precision_policy_version = options.pop("precision_policy_version", 1)
    verified_artifacts = options.pop("verified_artifacts", None)
    if options:
        raise TypeError(f"Unexpected keyword argument(s): {', '.join(sorted(options))}")
    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    return _build_authentic_siglip2_base_profile_inner(
        Path(model_root),
        device_backend=device_backend,
        precision_policy=(precision_policy_id, precision_policy_version),
        verified_source=verified_artifacts,
    )



_AUTHENTIC_SESSION_CAPABILITY = object()


def is_loader_issued_authentic_session(session: object) -> bool:
    return (
        type(session) is AuthenticSiglip2Session
        and session._loader_capability is _AUTHENTIC_SESSION_CAPABILITY
    )


def authentic_session_matches_space(session: object, space: object) -> bool:
    if not is_loader_issued_authentic_session(session):
        return False
    profile = session.profile
    bindings = (
        ("model_identity", profile.model_id),
        ("frozen_revision", profile.frozen_revision),
        ("weights_sha256", profile.weights_sha256),
        ("processor_digest", profile.processor_digest),
        ("image_preprocessing_digest", profile.image_preprocessing_digest),
        ("text_preprocessing_contract", profile.text_preprocessing_contract),
        ("embedding_dim", profile.embedding_dim),
        ("dtype", profile.output_dtype),
        ("normalization", profile.normalization),
    )
    return all(getattr(space, name, None) == value for name, value in bindings)


@dataclass(frozen=True)
class AuthenticSiglip2Session:
    """Authentic SigLIP2 Base native session loading local model assets."""

    profile: ModelProfile
    runtime_identity: str
    model: Any
    processor: Any
    device: str
    model_root: Path
    dimension: int = 768
    _loader_capability: object | None = field(default=None, repr=False, compare=False)

    @property
    def is_loader_issued(self) -> bool:
        return self._loader_capability is _AUTHENTIC_SESSION_CAPABILITY

    @property
    def authentic(self) -> bool:
        return True

    @property
    def adapter(self) -> Any:
        return self

    def _encode_image_batch(self, items: Sequence[Path | str | Any]) -> np.ndarray:
        from PIL import Image
        import torch

        images = []
        for item in items:
            if isinstance(item, (str, Path)):
                with Image.open(item) as handle:
                    images.append(handle.convert("RGB"))
            elif hasattr(item, "convert"):
                images.append(item.convert("RGB"))
            else:
                images.append(item)
        inputs = self.processor(images=images, return_tensors="pt")
        output = self.model.get_image_features(**_to_device(inputs, self.device))
        _synchronize(self.device)
        return _pooled_rows(output)

    def _validate_image_rows(self, rows: np.ndarray, expected_rows: int) -> np.ndarray:
        if rows.shape[0] != expected_rows:
            raise ValueError(f"IMAGE_EMBED_ROW_MISMATCH:{rows.shape[0]}!={expected_rows}")
        if rows.shape[1] != self.dimension:
            raise ValueError(f"EMBEDDING_DIM_MISMATCH:{rows.shape[1]}!={self.dimension}")
        return l2_normalize(rows)

    def encode_image_paths(
        self, paths: Sequence[Path | str | Any], *, batch_size: int = 8
    ) -> np.ndarray:
        materialized = list(paths)
        if not materialized:
            raise ValueError("NO_IMAGES")
        if batch_size < 1:
            raise ValueError(f"INVALID_BATCH_SIZE:{batch_size}")

        for item in materialized:
            if isinstance(item, (str, Path)):
                p = Path(item)
                if not p.is_file():
                    raise ValueError(f"IMAGE_MISSING:{p}")

        rows: list[np.ndarray] = []
        import torch
        with torch.inference_mode():
            for start in range(0, len(materialized), batch_size):
                chunk = materialized[start : start + batch_size]
                rows.append(self._encode_image_batch(chunk))

        stacked = np.concatenate(rows, axis=0) if rows else np.zeros((0, self.dimension), np.float32)
        return self._validate_image_rows(stacked, len(materialized))

    def embed_images(self, paths: Sequence[Path | str | Any]) -> np.ndarray:
        return self.encode_image_paths(paths)

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        # Authentic lowercasing & trimming normalization
        normalized_texts = [str(t).strip().lower() for t in texts]
        if not normalized_texts:
            raise ValueError("NO_TEXTS")

        import torch

        with torch.inference_mode():
            inputs = self.processor(
                text=normalized_texts,
                padding="max_length",
                max_length=64,
                truncation=True,
                return_tensors="pt",
                return_attention_mask=True,
            )
            inputs = _to_device(inputs, self.device)
            output = self.model.get_text_features(**inputs)
            _synchronize(self.device)
            rows = _pooled_rows(output)

        if rows.shape[0] != len(normalized_texts):
            raise ValueError(f"TEXT_EMBED_ROW_MISMATCH:{rows.shape[0]}!={len(normalized_texts)}")
        if rows.shape[1] != self.dimension:
            raise ValueError(f"EMBEDDING_DIM_MISMATCH:{rows.shape[1]}!={self.dimension}")
        return l2_normalize(rows)

    def embed_images(
        self, images: Sequence[Any], *, batch_size: int = 8
    ) -> np.ndarray:
        return self.encode_image_paths(images, batch_size=batch_size)

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        return self.encode_texts(texts)


def _verify_verified_open_profile_match(
    profile: ModelProfile, root: Path, verified_weights_sha256: str
) -> None:
    from .model_space import SIGLIP2_BASE_PROCESSOR_ASSETS, digest_processor_assets

    if not (root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if profile.weights_sha256 != verified_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    if digest_processor_assets(root, SIGLIP2_BASE_PROCESSOR_ASSETS) != profile.processor_digest:
        raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")


def _verify_authentic_session_assets(
    profile: ModelProfile,
    root: Path,
    verified_weights_sha256: str | None,
    profile_was_none: bool,
) -> None:
    if profile_was_none:
        return
    if verified_weights_sha256 is not None:
        _verify_verified_open_profile_match(profile, root, verified_weights_sha256)
        return
    _validate_authentic_local_assets(profile, root)


def _load_authentic_transformers(root: Path, device: str) -> tuple[Any, Any]:
    import torch
    from transformers import AutoModel, AutoProcessor

    processor = AutoProcessor.from_pretrained(
        root, local_files_only=True, trust_remote_code=False
    )
    model = AutoModel.from_pretrained(
        root, local_files_only=True, trust_remote_code=False,
        use_safetensors=True, dtype=torch.float32,
    )
    model.to(torch.device(device)).eval()
    if any(parameter.dtype != torch.float32 for parameter in model.parameters()):
        raise ValueError("SIGLIP2_COMPUTE_DTYPE_UNSUPPORTED")
    return processor, model


def _verify_artifacts_match_profile(
    root: Path, verified_artifacts: Any, profile: ModelProfile
) -> None:
    if not (root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if verified_artifacts.weights_sha256 != profile.weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    if verified_artifacts.processor_digest != profile.processor_digest:
        raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")


def _resolve_profile_from_verified_artifacts(
    profile: ModelProfile | None, root: Path, device: str, verified_artifacts: Any
) -> ModelProfile:
    from .local_model import _get_active_verified_open, is_boundary_verified_artifacts

    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    if not is_boundary_verified_artifacts(verified_artifacts, model_root=root):
        raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")
    if profile is None:
        device_backend = "pytorch-mps" if device == "mps" else "pytorch-cpu"
        resolved = build_authentic_siglip2_base_profile(
            root, device_backend=device_backend, verified_artifacts=verified_artifacts
        )
    else:
        resolved = _validate_authentic_open_profile(profile, root, device)
    _verify_artifacts_match_profile(root, verified_artifacts, resolved)
    return resolved


def _resolve_profile_without_verified_artifacts(
    profile: ModelProfile | None, root: Path, device: str, verified_open: Any
) -> ModelProfile:
    verified_weights_sha256 = _consume_session_verified_open_weights(verified_open, root, device)
    profile_was_none = profile is None
    resolved = _validate_authentic_open_profile(
        profile, root, device, verified_weights_sha256=verified_weights_sha256
    )
    _verify_authentic_session_assets(resolved, root, verified_weights_sha256, profile_was_none)
    return resolved


def _resolve_open_session_profile(
    profile: ModelProfile | None,
    root: Path,
    device: str,
    options: dict[str, Any],
) -> ModelProfile:
    verified_artifacts = options.pop("verified_artifacts", None)
    verified_open = options.pop("_verified_open", None)
    if options:
        raise TypeError(f"Unexpected keyword argument(s): {', '.join(sorted(options))}")
    if verified_artifacts is None:
        return _resolve_profile_without_verified_artifacts(profile, root, device, verified_open)
    if verified_open is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    return _resolve_profile_from_verified_artifacts(profile, root, device, verified_artifacts)


def open_authentic_siglip2_session(
    profile: ModelProfile | None = None,
    model_root: Path | str = PINNED_SIGLIP2_BASE_ROOT,
    *,
    device: str = "cpu",
    **options: Any,
) -> AuthenticSiglip2Session:
    """Open an authentic SigLIP2 Base native session loading local model assets.

    Verifies profile consistency, absolute model root, weights digest, processor
    asset digests, and explicit device availability (cpu or mps) without silent fallback.
    Loads AutoProcessor and AutoModel with local_files_only=True and trust_remote_code=False.
    """
    device = require_device(device)
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE")
    if not root.is_dir():
        raise ValueError("SIGLIP2_MODEL_ROOT_NOT_FOUND")
    resolved_profile = _resolve_open_session_profile(profile, root, device, options)
    processor, model = _load_authentic_transformers(root, device)

    runtime_identity = f"siglip2-base-native-authentic:{resolved_profile.frozen_revision}:{device}"
    return AuthenticSiglip2Session(
        profile=resolved_profile,
        runtime_identity=runtime_identity,
        model=model,
        processor=processor,
        device=device,
        model_root=root,
        dimension=resolved_profile.embedding_dim,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )


def _validate_authentic_open_profile(
    profile: ModelProfile | None,
    root: Path,
    device: str,
    *,
    verified_weights_sha256: str | None = None,
) -> ModelProfile:
    if profile is None:
        device_backend = "pytorch-mps" if device == "mps" else "pytorch-cpu"
        return _build_authentic_siglip2_base_profile_inner(
            root,
            device_backend=device_backend,
            verified_source=verified_weights_sha256,
        )
    validate_model_profile(profile)
    _validate_siglip2_base_profile(profile)
    _validate_profile_device(profile, device)
    if profile.precision_policy_id != "siglip2-fp32-compute-fp32-output":
        raise ValueError("SIGLIP2_PRECISION_POLICY_UNSUPPORTED")
    return profile


def _validate_siglip2_base_profile(profile: ModelProfile) -> None:
    if profile.family != "siglip2":
        raise ValueError("SIGLIP2_PROFILE_REQUIRED")
    if profile.profile_id != "vip-v2-siglip2-base-224":
        raise ValueError(f"UNSUPPORTED_SIGLIP2_PROFILE:{profile.profile_id}")


def _validate_profile_device(profile: ModelProfile, device: str) -> None:
    expected = _expected_device(profile)
    if device != expected:
        raise ValueError(f"SIGLIP2_DEVICE_PROFILE_MISMATCH:{device}!={expected}")


def _validate_authentic_local_assets(profile: ModelProfile, root: Path) -> None:
    from .model_space import (
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        digest_file,
        digest_processor_assets,
    )

    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if digest_file(weights) != profile.weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    if digest_processor_assets(root, SIGLIP2_BASE_PROCESSOR_ASSETS) != profile.processor_digest:
        raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")


def load_authentic_siglip2(model_root: Path, device: str) -> AuthenticSiglip2Session:
    """Loader function suitable for injection or direct opening of authentic SigLIP2."""
    return open_authentic_siglip2_session(None, model_root=model_root, device=device)
