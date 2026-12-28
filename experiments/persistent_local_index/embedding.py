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
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    TEXT_PREPROCESSING_CONTRACT,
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
TEXT_MAX_LENGTH = 64
TEXT_TRUNCATION = True


@dataclass
class LocalSiglipSession:
    adapter: object
    device: str
    dimension: int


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


_LOAD_SESSION_VERIFIED_CAPABILITY = object()


def _import_gate0_siglip_types() -> tuple[Any, Any]:
    import sys

    repository_root = Path(__file__).resolve().parents[2]
    source_root = str(repository_root / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter, SiglipAssetIdentity

    return LocalSiglipEmbeddingAdapter, SiglipAssetIdentity


def _validate_adapter_weights_path(model_root: Path) -> tuple[Path, Path]:
    root = Path(model_root)
    if not root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    if not root.is_dir():
        raise ValueError("MODEL_ROOT_NOT_FOUND")
    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    return root, weights


def _identity_from_verified_artifacts(
    root: Path, expected_weights_sha256: str, verified_artifacts: Any
) -> tuple[str, str, str, str]:
    from .local_model import is_boundary_verified_artifacts

    if not is_boundary_verified_artifacts(verified_artifacts, model_root=root):
        raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")
    if verified_artifacts.weights_sha256 != expected_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return (
        str(verified_artifacts.weights_sha256),
        str(verified_artifacts.frozen_revision),
        str(verified_artifacts.processor_digest),
        str(verified_artifacts.image_preprocessing_digest),
    )


def _resolve_adapter_identity(
    root: Path,
    expected_weights_sha256: str,
    verified_artifacts: Any,
    session_verified_token: object | None,
) -> tuple[str, str, str, str]:
    if verified_artifacts is not None:
        return _identity_from_verified_artifacts(root, expected_weights_sha256, verified_artifacts)
    if session_verified_token is _LOAD_SESSION_VERIFIED_CAPABILITY:
        return expected_weights_sha256, "", "NOT_OBSERVED", "NOT_OBSERVED"
    digest = _digest_file(root / "model.safetensors")
    if digest != expected_weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return digest, "", "NOT_OBSERVED", "NOT_OBSERVED"


def _load_siglip_transformers_cpu(root: Path) -> tuple[Any, Any]:
    import os

    # Offline flags are an explicit loading invariant, not a fallback.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        from transformers import SiglipModel, SiglipProcessor
    except ImportError as exc:  # pragma: no cover - exercised by environment
        raise RuntimeError("TRANSFORMERS_REQUIRED") from exc
    model = SiglipModel.from_pretrained(
        str(root), local_files_only=True, trust_remote_code=False, use_safetensors=True
    )
    processor = SiglipProcessor.from_pretrained(
        str(root), local_files_only=True, trust_remote_code=False
    )
    model = model.to("cpu")
    model.eval()
    return model, processor


def _load_adapter(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    verified_artifacts: Any = None,
    _session_verified_token: object | None = None,
):
    """Load the real local V1 adapter using 1 MiB streaming or boundary receipt.

    Kept as a seam so tests can intercept it.  Constructs Gate-0's
    ``LocalSiglipEmbeddingAdapter`` directly so the frozen ``src/gate0/`` tree
    remains untouched while avoiding unbuffered ``weights.read_bytes()`` and
    redundant weight hashing.
    """
    adapter_cls, identity_cls = _import_gate0_siglip_types()
    root, _weights = _validate_adapter_weights_path(model_root)
    digest, revision, processor_digest, preprocessing_digest = _resolve_adapter_identity(
        root, expected_weights_sha256, verified_artifacts, _session_verified_token
    )
    model, processor = _load_siglip_transformers_cpu(root)
    return adapter_cls(
        model,
        processor,
        device="cpu",
        asset_identity=identity_cls(
            str(root), revision, digest, processor_digest, preprocessing_digest, EMBEDDING_DIM
        ),
    )


_DEFAULT_LOAD_ADAPTER = _load_adapter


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


def _validate_session_verified_artifacts(
    model_root: Path, expected_weights_sha256: str, verified_artifacts: Any
) -> None:
    from .local_model import _get_active_verified_open

    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    if not (model_root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    _identity_from_verified_artifacts(model_root, expected_weights_sha256, verified_artifacts)


def _open_v1_session(
    model_root: Path,
    expected_weights_sha256: str,
    device: str,
    verified_artifacts: Any = None,
) -> LocalSiglipSession:
    if verified_artifacts is not None:
        adapter = _load_adapter(
            model_root, expected_weights_sha256, verified_artifacts=verified_artifacts
        )
    elif _load_adapter is _DEFAULT_LOAD_ADAPTER:
        adapter = _load_adapter(
            model_root,
            expected_weights_sha256,
            _session_verified_token=_LOAD_SESSION_VERIFIED_CAPABILITY,
        )
    else:
        adapter = _load_adapter(model_root, expected_weights_sha256)
    _move_adapter_to_mps(adapter, device)
    return LocalSiglipSession(adapter=adapter, device=device, dimension=EMBEDDING_DIM)


def _load_session_with_verified_artifacts(
    model_root: Path,
    expected_weights_sha256: str,
    device: str,
    verified_options: tuple[Any, Any],
) -> LocalSiglipSession | Any:
    profile, verified_artifacts = verified_options
    _validate_session_verified_artifacts(model_root, expected_weights_sha256, verified_artifacts)
    if _is_siglip2_session_target(model_root, expected_weights_sha256, profile):
        from .siglip2_native import open_authentic_siglip2_session

        return open_authentic_siglip2_session(
            profile=profile,
            model_root=model_root,
            device=device,
            verified_artifacts=verified_artifacts,
        )
    return _open_v1_session(model_root, expected_weights_sha256, device, verified_artifacts)


def load_session(
    model_root: Path,
    expected_weights_sha256: str,
    *,
    device: str,
    **options: Any,
) -> LocalSiglipSession | Any:
    """Load the frozen local model for an explicitly requested device.

    The weights digest is verified *before* any model load is attempted, so a
    wrong or substituted checkpoint fails closed and cheaply.  When a
    boundary-issued ``verified_artifacts`` receipt from ``open_local_model`` is
    supplied, redundant inner weight hashing is skipped while standalone
    callers continue hashing fail-closed.

    Supports loading via authentic SigLIP2 session when requested or when
    model_root / profile / weights indicate SigLIP2 Base, while preserving
    existing V1 LocalSiglipSession and Gate-0 adapter loading.
    """
    profile = options.pop("profile", None)
    verified_artifacts = options.pop("verified_artifacts", None)
    if options:
        raise TypeError(f"Unexpected keyword argument(s): {', '.join(sorted(options))}")
    device = require_device(device)
    model_root = Path(model_root)
    if not model_root.is_absolute():
        raise ValueError("MODEL_PATH_MUST_BE_ABSOLUTE")
    if verified_artifacts is not None:
        return _load_session_with_verified_artifacts(
            model_root, expected_weights_sha256, device, (profile, verified_artifacts)
        )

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
    return _open_v1_session(model_root, expected_weights_sha256, device)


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


def _validated_image_paths(image_paths, batch_size: int) -> list[Path]:
    paths = [Path(p) for p in image_paths]
    if not paths:
        raise ValueError("NO_IMAGES")
    if batch_size < 1:
        raise ValueError(f"INVALID_BATCH_SIZE:{batch_size}")
    for path in paths:
        if not path.is_file():
            raise ValueError(f"IMAGE_MISSING:{path}")
    return paths


def _embed_image_batch(session, chunk):
    from PIL import Image

    images = []
    for path in chunk:
        with Image.open(path) as handle:
            images.append(handle.convert("RGB"))
    inputs = session.adapter.processor(images=images, return_tensors="pt")
    output = session.adapter.model.get_image_features(
        **_to_device(inputs, session.device)
    )
    _synchronize(session.device)
    return _pooled_rows(output)


def embed_images(
    session: Any, image_paths: Sequence[Path | str], *, batch_size: int = 8
) -> np.ndarray:
    """Embed images in batches, preserving input row order, L2-normalized."""
    if hasattr(session, "encode_image_paths") and getattr(session, "authentic", False):
        return session.encode_image_paths(image_paths, batch_size=batch_size)

    paths = _validated_image_paths(image_paths, batch_size)
    import torch

    rows: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, len(paths), batch_size):
            chunk = paths[start:start + batch_size]
            rows.append(_embed_image_batch(session, chunk))
    stacked = np.concatenate(rows, axis=0) if rows else np.zeros((0, session.dimension), np.float32)
    if stacked.shape[0] != len(paths):
        raise ValueError(f"IMAGE_EMBED_ROW_MISMATCH:{stacked.shape[0]}!={len(paths)}")
    if stacked.shape[1] != session.dimension:
        raise ValueError(
            f"EMBEDDING_DIM_MISMATCH:{stacked.shape[1]}!={session.dimension}"
        )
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
            truncation=TEXT_TRUNCATION,
            return_tensors="pt",
        )
        output = session.adapter.model.get_text_features(
            **_to_device(inputs, session.device)
        )
        _synchronize(session.device)
        rows = _pooled_rows(output)

    if rows.shape[0] != len(values):
        raise ValueError(f"TEXT_EMBED_ROW_MISMATCH:{rows.shape[0]}!={len(values)}")
    if rows.shape[1] != session.dimension:
        raise ValueError(f"EMBEDDING_DIM_MISMATCH:{rows.shape[1]}!={session.dimension}")
    return l2_normalize(rows)


#: Re-exported so callers can assert the pinned contract without importing internals.
__all__ = [
    "LocalSiglipSession",
    "TEXT_PREPROCESSING_CONTRACT",
    "embed_images",
    "embed_texts",
    "build_fake_profile_runtime",
    "l2_normalize",
    "load_session",
    "require_device",
]
