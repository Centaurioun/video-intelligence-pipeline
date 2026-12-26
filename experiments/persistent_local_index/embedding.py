"""Frozen local SigLIP embedding seam for indexing and query.

Authority: approved design sections 2.2, 11 and plan Task 4.

This is a thin experimental wrapper around the existing Gate-0 adapter
(``src/gate0/adapters/siglip_local.py``) and the authentic SigLIP2 native session.
It deliberately reuses the existing weights-digest verification and the proven
``padding="max_length"`` text contract instead of introducing a second, divergent model path.

Device discipline: ``mps`` must be explicitly available, otherwise the call
fails loudly with ``MPS_REQUESTED_BUT_UNAVAILABLE``.  There is no silent CPU
fallback, because a silent fallback would make measured runs unreproducible.
"""
from __future__ import annotations

import hashlib
import inspect
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    SemanticSpace,
    TEXT_PREPROCESSING_CONTRACT,
    TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
    VECTOR_NORMALIZATION,
    digest_image_preprocessing_assets,
    digest_processor_assets,
)

_SUPPORTED_DEVICES = ("cpu", "mps")


@dataclass(frozen=True)
class DeferredEncoder:
    """Explicitly mark a factory that opens an encoder or session on demand."""

    factory: Any

    def __call__(self):
        return self.factory()


def is_deferred_encoder(value: object) -> bool:
    if isinstance(value, DeferredEncoder):
        return True
    if not callable(value):
        return False
    try:
        # Retain compatibility with legacy factories declared with no parameters.
        # Optional and variadic parameters belong to ordinary encoders.
        return not inspect.signature(value).parameters
    except (TypeError, ValueError):
        return False

#: `padding="max_length"` is SigLIP's trained text contract, not a preference.
#: The preserved spike showed that omitting it produced 7/7 MISS on a real source.
TEXT_PADDING = "max_length"

#: SigLIP's trained text token window; explicit truncation prevents >64-token
#: queries from silently overflowing or raising positional-embedding errors.
TEXT_MAX_LENGTH = 64


@dataclass(frozen=True)
class LocalSiglipProvenance:
    """Verified local asset provenance captured outside frozen ``src/gate0``.

    ``config_dimension`` records the dimension declared by model configuration
    when present (or ``None`` on synthetic doubles without config metadata).
    It is kept distinct from ``LocalSiglipSession.observed_output_dimension``,
    which is populated only after runtime output rows are validated.
    """

    model_root: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    dimension: int
    config_dimension: int | None = None
    model_identity: str | None = None
    frozen_revision: str | None = None
    profile_id: str | None = None
    text_preprocessing_contract: str = TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    text_padding: str = TEXT_PADDING
    text_max_length: int = TEXT_MAX_LENGTH
    text_truncation: bool = True


@dataclass
class LocalSiglipSession:
    adapter: object
    device: str
    dimension: int
    provenance: LocalSiglipProvenance | None = None
    observed_output_dimension: int | None = None


def _mps_available() -> bool:
    try:
        import torch
    except ImportError:  # pragma: no cover - torch is a hard runtime dependency
        return False
    return bool(torch.backends.mps.is_built() and torch.backends.mps.is_available())


def require_device(device: str) -> str:
    """Validate an explicitly requested device.  Never falls back silently."""
    if device not in _SUPPORTED_DEVICES:
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    if device == "mps" and not _mps_available():
        raise RuntimeError("MPS_REQUESTED_BUT_UNAVAILABLE")
    return device


def _digest_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _load_adapter(model_root: Path, expected_weights_sha256: str):
    """Load the real local adapter.  Kept as a seam so tests can intercept it."""
    import sys

    repository_root = Path(__file__).resolve().parents[2]
    source_root = str(repository_root / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter

    return LocalSiglipEmbeddingAdapter.load_cpu(
        Path(model_root), expected_weights_sha256=expected_weights_sha256
    )


def _verify_session_weights(
    model_root: Path, expected_weights_sha256: str
) -> tuple[int, int, int, int, int]:
    from .local_model import _get_active_verified_open, _weights_stat_identity

    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    weights = model_root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    stat_before = _weights_stat_identity(weights)
    if _digest_file(weights) != expected_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    stat_after = _weights_stat_identity(weights)
    if stat_after != stat_before:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return stat_after


def _is_siglip2_session_target(
    model_root: Path, expected_weights_sha256: str, profile: Any
) -> bool:
    from .siglip2_native import PINNED_SIGLIP2_BASE_WEIGHTS_SHA256

    if profile is not None and getattr(profile, "family", None) == "siglip2":
        return True
    if expected_weights_sha256 == PINNED_SIGLIP2_BASE_WEIGHTS_SHA256:
        return True
    return (model_root / "tokenizer.model").is_file()


def _open_siglip2_session(target: Any, profile: Any) -> Any:
    from .local_model import _accepts_verified_open, _mint_verified_open_lease
    from .siglip2_native import open_authentic_siglip2_session

    canonical_root = target.model_root.resolve(strict=False)
    if target.model_root == canonical_root and _accepts_verified_open(
        open_authentic_siglip2_session
    ):
        with _mint_verified_open_lease(target) as verified_open:
            return open_authentic_siglip2_session(
                profile=profile,
                model_root=target.model_root,
                device=target.device,
                _verified_open=verified_open,
            )
    return open_authentic_siglip2_session(
        profile=profile,
        model_root=target.model_root,
        device=target.device,
    )


def _move_adapter_to_mps(adapter: Any, device: str) -> None:
    if device != "mps":
        return
    # The Gate-0 adapter is CPU-only by contract.  This experimental wrapper
    # performs the move on the caller's behalf; the adapter itself is not
    # modified, so no Gate-0 contract changes.
    import torch

    adapter.model.to(torch.device("mps")).eval()
    adapter.device = "mps"


_SUBCONFIG_DIM_ATTRS = ("projection_size", "projection_dim", "hidden_size")
_TOPLEVEL_DIM_ATTRS = ("projection_dim", "projection_size", "hidden_size")


def _validate_positive_int(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    if not isinstance(value, int):
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    if value <= 0:
        raise ValueError(f"INVALID_MODEL_CONFIG_DIMENSION:{value!r}")
    return value


def _extract_config_dim(config: Any, attrs: tuple[str, ...]) -> int | None:
    if config is None:
        return None
    for attr in attrs:
        value = getattr(config, attr, None)
        if value is not None:
            return _validate_positive_int(value)
    return None


def _merge_modality_dims(vision_dim: int | None, text_dim: int | None) -> int | None:
    if vision_dim is None:
        return text_dim
    if text_dim is None:
        return vision_dim
    if vision_dim != text_dim:
        raise ValueError(
            f"MODEL_CONFIG_DIMENSION_MISMATCH:vision={vision_dim}:text={text_dim}"
        )
    return vision_dim


def _extract_mapping_dim(
    config: Mapping[str, Any] | None, attrs: tuple[str, ...]
) -> int | None:
    if not isinstance(config, Mapping):
        return None
    for attr in attrs:
        value = config.get(attr)
        if value is not None:
            return _validate_positive_int(value)
    return None


def resolve_config_file_dimension(model_root: Path) -> int | None:
    """Derive declared embedding dimension from ``model_root/config.json`` if valid JSON.

    Returns ``None`` when ``config.json`` is absent, non-JSON synthetic stub
    bytes, or does not declare dimension keys. Fails closed on invalid or
    mismatched vision/text config dimensions.
    """
    config_path = Path(model_root) / "config.json"
    if not config_path.is_file():
        return None
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(payload, Mapping):
        return None
    vision_dim = _extract_mapping_dim(payload.get("vision_config"), _SUBCONFIG_DIM_ATTRS)
    text_dim = _extract_mapping_dim(payload.get("text_config"), _SUBCONFIG_DIM_ATTRS)
    modality_dim = _merge_modality_dims(vision_dim, text_dim)
    if modality_dim is not None:
        return modality_dim
    return _extract_mapping_dim(payload, _TOPLEVEL_DIM_ATTRS)


def _resolve_adapter_config_dimension(adapter: Any) -> int | None:
    """Derive declared embedding dimension from ``adapter.model.config`` when present."""
    model = getattr(adapter, "model", None)
    config = getattr(model, "config", None)
    if config is None:
        return None

    vision_dim = _extract_config_dim(
        getattr(config, "vision_config", None), _SUBCONFIG_DIM_ATTRS
    )
    text_dim = _extract_config_dim(
        getattr(config, "text_config", None), _SUBCONFIG_DIM_ATTRS
    )
    modality_dim = _merge_modality_dims(vision_dim, text_dim)
    if modality_dim is not None:
        return modality_dim
    return _extract_config_dim(config, _TOPLEVEL_DIM_ATTRS)


def _merge_config_dimensions(file_dim: int | None, adapter_dim: int | None) -> int | None:
    if file_dim is None:
        return adapter_dim
    if adapter_dim is None:
        return file_dim
    if file_dim != adapter_dim:
        raise ValueError(
            f"MODEL_CONFIG_DIMENSION_MISMATCH:config_file={file_dim}:adapter={adapter_dim}"
        )
    return file_dim


def _resolve_embedding_dimension(adapter: Any) -> int:
    """Derive embedding dimension from ``adapter.model.config`` when present.

    Falls back to ``EMBEDDING_DIM`` only for synthetic doubles without config
    dimension metadata. Fails closed on invalid or mismatched vision/text
    dimensions.
    """
    config_dim = _resolve_adapter_config_dimension(adapter)
    return EMBEDDING_DIM if config_dim is None else config_dim


def _validate_optional_nonempty(value: str | None, error_code: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error_code)
    return value


def _validate_v1_profile_checks(
    profile: Any,
    *,
    expected_weights_sha256: str,
    processor_digest: str,
    image_preprocessing_digest: str,
) -> None:
    from .model_profile import validate_model_profile

    validate_model_profile(profile)
    checks = (
        (profile.family == "siglip", "MODEL_PROFILE_UNSUPPORTED:family"),
        (profile.weights_sha256 == expected_weights_sha256, "MODEL_PROFILE_WEIGHTS_MISMATCH"),
        (profile.processor_digest == processor_digest, "MODEL_PROFILE_PROCESSOR_DIGEST_MISMATCH"),
        (
            profile.image_preprocessing_digest == image_preprocessing_digest,
            "MODEL_PROFILE_IMAGE_PREPROCESSING_DIGEST_MISMATCH",
        ),
        (
            profile.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
            "MODEL_PROFILE_TEXT_CONTRACT_MISMATCH",
        ),
    )
    for ok, error_code in checks:
        if not ok:
            raise ValueError(error_code)


def _bind_v1_identity_and_profile(
    profile: Any,
    *,
    expected_weights_sha256: str,
    processor_digest: str,
    image_preprocessing_digest: str,
    model_identity: str | None,
    frozen_revision: str | None,
    config_dimension: int | None,
) -> tuple[str | None, str | None, str | None, int | None]:
    checked_identity = _validate_optional_nonempty(model_identity, "MODEL_IDENTITY_INVALID")
    checked_revision = _validate_optional_nonempty(frozen_revision, "MODEL_REVISION_INVALID")
    if profile is None:
        return checked_identity, checked_revision, None, None
    _validate_v1_profile_checks(
        profile,
        expected_weights_sha256=expected_weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
    )
    if checked_identity is not None and checked_identity != profile.model_id:
        raise ValueError("MODEL_IDENTITY_MISMATCH")
    if checked_revision is not None and checked_revision != profile.frozen_revision:
        raise ValueError("MODEL_REVISION_MISMATCH")
    if config_dimension is not None and config_dimension != profile.embedding_dim:
        raise ValueError(
            f"MODEL_PROFILE_DIMENSION_MISMATCH:profile={profile.embedding_dim}:config={config_dimension}"
        )
    return profile.model_id, profile.frozen_revision, profile.profile_id, profile.embedding_dim


def build_verified_siglip_space(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    model_identity: str | None = None,
    frozen_revision: str | None = None,
    profile: Any = None,
    embedding_dim: int | None = None,
) -> SemanticSpace:
    """Build an authoritative V1 ``SemanticSpace`` from independently supplied identity/profile.

    Identity is sourced strictly from caller-supplied ``model_identity``/``frozen_revision``
    (and/or validated ``ModelProfile``) plus verified on-disk assets—never reconstructed from
    a candidate runtime session. Uses ``TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64`` so
    truncated preprocessing is never assigned the historical ``padding=max_length`` identity.
    """
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    _verify_session_weights(root, expected_weights_sha256)
    processor_digest = digest_processor_assets(root)
    image_preprocessing_digest = digest_image_preprocessing_assets(root)
    config_dimension = resolve_config_file_dimension(root)
    bound_identity, bound_revision, _, profile_dim = _bind_v1_identity_and_profile(
        profile,
        expected_weights_sha256=expected_weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        model_identity=model_identity,
        frozen_revision=frozen_revision,
        config_dimension=config_dimension,
    )
    if bound_identity is None:
        raise ValueError("MODEL_IDENTITY_REQUIRED")
    if bound_revision is None:
        raise ValueError("MODEL_REVISION_REQUIRED")
    target_dim = _resolve_declared_space_dimension(profile_dim, embedding_dim, config_dimension)
    return SemanticSpace(
        model_identity=bound_identity,
        frozen_revision=bound_revision,
        weights_sha256=expected_weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
        embedding_dim=target_dim,
        dtype=EMBEDDING_DTYPE,
        normalization=VECTOR_NORMALIZATION,
    )


def _resolve_declared_space_dimension(
    profile_dim: int | None,
    embedding_dim: int | None,
    config_dimension: int | None,
) -> int:
    validated_dim = None if embedding_dim is None else _validate_positive_int(embedding_dim)
    if profile_dim is not None and validated_dim is not None:
        if validated_dim != profile_dim:
            raise ValueError(
                f"MODEL_PROFILE_DIMENSION_MISMATCH:profile={profile_dim}:requested={validated_dim}"
            )
    target_dim = _coalesce_dimension(profile_dim, validated_dim)
    if config_dimension is not None and config_dimension != target_dim:
        raise ValueError(
            f"MODEL_CONFIG_DIMENSION_MISMATCH:expected={target_dim}:config={config_dimension}"
        )
    return target_dim


def _coalesce_dimension(primary: int | None, secondary: int | None) -> int:
    if primary is not None:
        return primary
    if secondary is not None:
        return secondary
    return EMBEDDING_DIM


def _assert_optional_dim_matches(field: str, actual: int | None, expected: int) -> None:
    if actual is None:
        return
    if actual != expected:
        raise ValueError(
            f"SESSION_SPACE_MISMATCH:{field}:expected={expected!r}:actual={actual!r}"
        )


def assert_session_matches_space(session: Any, expected_space: SemanticSpace) -> None:
    """Fail closed unless a ``LocalSiglipSession`` matches an independently sourced space."""
    if not isinstance(session, LocalSiglipSession):
        raise ValueError("SESSION_PROVENANCE_MISSING")
    prov = session.provenance
    if not isinstance(prov, LocalSiglipProvenance):
        raise ValueError("SESSION_PROVENANCE_MISSING")
    checks: tuple[tuple[str, object, object], ...] = (
        ("model_identity", expected_space.model_identity, prov.model_identity),
        ("frozen_revision", expected_space.frozen_revision, prov.frozen_revision),
        ("weights_sha256", expected_space.weights_sha256, prov.weights_sha256),
        ("processor_digest", expected_space.processor_digest, prov.processor_digest),
        (
            "image_preprocessing_digest",
            expected_space.image_preprocessing_digest,
            prov.image_preprocessing_digest,
        ),
        (
            "text_preprocessing_contract",
            expected_space.text_preprocessing_contract,
            prov.text_preprocessing_contract,
        ),
        ("embedding_dim", expected_space.embedding_dim, session.dimension),
        ("provenance_dimension", expected_space.embedding_dim, prov.dimension),
        ("dtype", EMBEDDING_DTYPE, expected_space.dtype),
        ("normalization", VECTOR_NORMALIZATION, expected_space.normalization),
    )
    for field, expected, actual in checks:
        if actual != expected:
            raise ValueError(
                f"SESSION_SPACE_MISMATCH:{field}:expected={expected!r}:actual={actual!r}"
            )
    _assert_optional_dim_matches(
        "config_dimension", prov.config_dimension, expected_space.embedding_dim
    )
    _assert_optional_dim_matches(
        "observed_output_dimension",
        session.observed_output_dimension,
        expected_space.embedding_dim,
    )


def _resolve_session_dimension(
    file_config_dim: int | None,
    adapter_config_dim: int | None,
    profile_dim: int | None,
) -> tuple[int | None, int]:
    config_dimension = _merge_config_dimensions(file_config_dim, adapter_config_dim)
    if profile_dim is not None and config_dimension is not None:
        if config_dimension != profile_dim:
            raise ValueError(
                f"MODEL_PROFILE_DIMENSION_MISMATCH:profile={profile_dim}:config={config_dimension}"
            )
    return config_dimension, _coalesce_dimension(config_dimension, profile_dim)


def load_session(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    device: str,
    profile: Any = None,
    model_identity: str | None = None,
    frozen_revision: str | None = None,
) -> LocalSiglipSession | Any:
    """Load the frozen local model for an explicitly requested device.

    The weights digest, required local processor/preprocessing assets, and any
    independently supplied identity/revision/profile bindings are verified
    *before* any model load is attempted, so a wrong, incomplete, or
    substituted checkpoint fails closed and cheaply.

    Supports loading via authentic SigLIP2 session when requested or when
    model_root / profile / weights indicate SigLIP2 Base, while preserving
    existing V1 LocalSiglipSession and Gate-0 adapter loading.
    """
    device = require_device(device)
    model_root = Path(model_root)
    if not model_root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    weights_stat = _verify_session_weights(model_root, expected_weights_sha256)
    if _is_siglip2_session_target(model_root, expected_weights_sha256, profile):
        from .local_model import _VerifiedOpenTarget

        target = _VerifiedOpenTarget(
            model_root=model_root,
            weights_sha256=expected_weights_sha256,
            device=device,
            weights_stat=weights_stat,
        )
        return _open_siglip2_session(target, profile)
    processor_digest = digest_processor_assets(model_root)
    image_preprocessing_digest = digest_image_preprocessing_assets(model_root)
    file_config_dim = resolve_config_file_dimension(model_root)
    bound_identity, bound_revision, profile_id, profile_dim = _bind_v1_identity_and_profile(
        profile,
        expected_weights_sha256=expected_weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        model_identity=model_identity,
        frozen_revision=frozen_revision,
        config_dimension=file_config_dim,
    )
    adapter = _load_adapter(model_root, expected_weights_sha256)
    adapter_config_dim = _resolve_adapter_config_dimension(adapter)
    config_dimension, dimension = _resolve_session_dimension(
        file_config_dim, adapter_config_dim, profile_dim
    )
    _move_adapter_to_mps(adapter, device)
    provenance = LocalSiglipProvenance(
        model_root=str(model_root),
        weights_sha256=expected_weights_sha256,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        dimension=dimension,
        config_dimension=config_dimension,
        model_identity=bound_identity,
        frozen_revision=bound_revision,
        profile_id=profile_id,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
    )
    return LocalSiglipSession(
        adapter=adapter,
        device=device,
        dimension=dimension,
        provenance=provenance,
    )


def _pooled_rows(output) -> np.ndarray:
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


def _to_device(inputs, device: str):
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


def build_fake_profile_runtime(profile):
    """Build a visibly fake runtime bound to a validated closed model profile.

    This test/development seam uses only path/text labels to generate vectors;
    it never opens image paths, model bundles, processors, caches, or devices.
    The Task 4 adapter validates profile binding and output shape/value.
    """
    from types import SimpleNamespace

    from .model_profile import profile_semantic_space
    from .siglip2_native import create_adapter
    from vip_fvs.local_semantic import checked_runtime

    def vectors(values, *, salt: str) -> np.ndarray:
        rows = []
        for value in values:
            raw = bytearray()
            counter = 0
            while len(raw) < profile.embedding_dim * 4:
                raw.extend(hashlib.sha256(
                    f"vip-profile-fake/v1:{profile.profile_id}:{salt}:{value}:{counter}".encode("utf-8")
                ).digest())
                counter += 1
            words = np.frombuffer(bytes(raw[:profile.embedding_dim * 4]), dtype="<u4")
            row = (words.astype(np.float64) / float(2**32 - 1)) * 2.0 - 1.0
            norm = np.linalg.norm(row)
            if norm == 0.0:
                raise ValueError("ZERO_SYNTHETIC_PROFILE_VECTOR")
            rows.append(np.ascontiguousarray(row / norm, dtype=np.float32))
        if not rows:
            raise ValueError("EMPTY_SYNTHETIC_PROFILE_INPUT")
        return np.stack(rows).astype(np.float32, copy=False)

    implementation = SimpleNamespace(
        embed_images=lambda paths: vectors((str(Path(path)) for path in paths), salt="image"),
        embed_texts=lambda texts: vectors((str(text) for text in texts), salt="text"),
    )
    adapter = create_adapter(profile, lambda _profile: implementation)
    return checked_runtime(
        image_embedder=adapter.embed_images,
        text_embedder=adapter.embed_texts,
        semantic_space=profile_semantic_space(profile),
        fake=True,
        runtime_identity=f"vip-profile-fake/v1:{profile.profile_id}",
    )


def _validate_and_record_output_dim(session: Any, actual_dim: int) -> None:
    if actual_dim != session.dimension:
        raise ValueError(f"EMBEDDING_DIM_MISMATCH:{actual_dim}!={session.dimension}")
    provenance = getattr(session, "provenance", None)
    config_dim = getattr(provenance, "config_dimension", None)
    if config_dim is not None and actual_dim != config_dim:
        raise ValueError(f"EMBEDDING_DIM_MISMATCH:{actual_dim}!={config_dim}")
    if isinstance(session, LocalSiglipSession):
        session.observed_output_dimension = int(actual_dim)


def embed_images(
    session: Any, image_paths: Sequence[Path | str], *, batch_size: int = 8
) -> np.ndarray:
    """Embed images in batches, preserving input row order, L2-normalized."""
    if hasattr(session, "encode_image_paths") and getattr(session, "authentic", False):
        return session.encode_image_paths(image_paths, batch_size=batch_size)

    paths = [Path(p) for p in image_paths]
    if not paths:
        raise ValueError("NO_IMAGES")
    if batch_size < 1:
        raise ValueError(f"INVALID_BATCH_SIZE:{batch_size}")
    for path in paths:
        if not path.is_file():
            raise ValueError(f"IMAGE_MISSING:{path}")

    import torch
    from PIL import Image

    rows: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, len(paths), batch_size):
            chunk = paths[start:start + batch_size]
            images = []
            for path in chunk:
                with Image.open(path) as handle:
                    images.append(handle.convert("RGB"))
            inputs = session.adapter.processor(images=images, return_tensors="pt")
            output = session.adapter.model.get_image_features(
                **_to_device(inputs, session.device)
            )
            _synchronize(session.device)
            rows.append(_pooled_rows(output))
    stacked = np.concatenate(rows, axis=0) if rows else np.zeros((0, session.dimension), np.float32)
    if stacked.shape[0] != len(paths):
        raise ValueError(f"IMAGE_EMBED_ROW_MISMATCH:{stacked.shape[0]}!={len(paths)}")
    _validate_and_record_output_dim(session, int(stacked.shape[1]))
    return l2_normalize(stacked)


def embed_texts(session: Any, texts: Sequence[str]) -> np.ndarray:
    """Embed text queries once, with the proven max-length padding contract."""
    if hasattr(session, "encode_texts") and getattr(session, "authentic", False):
        return session.encode_texts(texts)

    values = [str(text) for text in texts]
    if not values:
        raise ValueError("NO_TEXTS")

    import torch

    with torch.inference_mode():
        inputs = session.adapter.processor(
            text=values,
            padding=TEXT_PADDING,
            max_length=TEXT_MAX_LENGTH,
            truncation=True,
            return_tensors="pt",
        )
        output = session.adapter.model.get_text_features(
            **_to_device(inputs, session.device)
        )
        _synchronize(session.device)
        rows = _pooled_rows(output)

    if rows.shape[0] != len(values):
        raise ValueError(f"TEXT_EMBED_ROW_MISMATCH:{rows.shape[0]}!={len(values)}")
    _validate_and_record_output_dim(session, int(rows.shape[1]))
    return l2_normalize(rows)


#: Re-exported so callers can assert the pinned contract without importing internals.
__all__ = [
    "LocalSiglipProvenance",
    "LocalSiglipSession",
    "TEXT_MAX_LENGTH",
    "TEXT_PREPROCESSING_CONTRACT",
    "TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64",
    "assert_session_matches_space",
    "build_fake_profile_runtime",
    "build_verified_siglip_space",
    "embed_images",
    "embed_texts",
    "l2_normalize",
    "load_session",
    "require_device",
    "resolve_config_file_dimension",
]
