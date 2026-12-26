"""Canonical SigLIP2 Base profile and semantic-space builders for CLI/runtime callers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .model_profile import ModelProfile, profile_semantic_space, validate_model_profile
from .model_space import SemanticSpace, digest_file
from .siglip2_native import (
    AUTHENTIC_TEXT_CONTRACT,
    PINNED_SIGLIP2_BASE_REVISION,
    PINNED_SIGLIP2_BASE_WEIGHTS_SHA256,
    _resolve_authentic_processor_digests,
    build_authentic_siglip2_base_profile,
)

_DEVICE_BACKEND = {
    "cpu": "pytorch-cpu",
    "mps": "pytorch-mps",
}


@dataclass(frozen=True)
class Siglip2SpaceOptions:
    """Optional caller overrides for validated local SigLIP2 Base assets."""

    expected_weights_sha256: str | None = None
    frozen_revision: str | None = None
    text_preprocessing_contract: str = AUTHENTIC_TEXT_CONTRACT


def siglip2_device_backend(device: str) -> str:
    """Map an explicit runtime device ('cpu' or 'mps') to a SigLIP2 device backend."""
    backend = _DEVICE_BACKEND.get(device)
    if backend is None:
        raise ValueError(f"UNSUPPORTED_DEVICE:{device!r}")
    return backend


def _checked_weights_sha256(root: Path, expected_weights_sha256: str | None) -> str:
    weights = root / "model.safetensors"
    if not weights.is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    expected = expected_weights_sha256 or PINNED_SIGLIP2_BASE_WEIGHTS_SHA256
    actual = digest_file(weights)
    if actual != expected:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    return actual


def build_siglip2_base_profile(
    model_root: Path | str,
    *,
    device: str = "cpu",
    options: Siglip2SpaceOptions | None = None,
) -> ModelProfile:
    """Build a validated SigLIP2 Base ModelProfile bound to the explicit runtime device."""
    device_backend = siglip2_device_backend(device)
    if options is None:
        return build_authentic_siglip2_base_profile(model_root, device_backend=device_backend)
    from .local_model import _get_active_verified_open

    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    root = Path(model_root)
    weights_sha256 = _checked_weights_sha256(root, options.expected_weights_sha256)
    asset_digests, processor_digest, image_preprocessing_digest = (
        _resolve_authentic_processor_digests(root)
    )
    resolved_revision = options.frozen_revision or (
        root.name if len(root.name) == 40 else PINNED_SIGLIP2_BASE_REVISION
    )
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision=resolved_revision,
        weights_sha256=weights_sha256,
        processor_asset_digests=asset_digests,
        processor_digest=processor_digest,
        image_preprocessing_digest=image_preprocessing_digest,
        text_preprocessing_contract=options.text_preprocessing_contract,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend=device_backend,
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    validate_model_profile(profile)
    return profile


def siglip2_profile_semantic_space(
    model_root: Path | str,
    *,
    device: str = "cpu",
    options: Siglip2SpaceOptions | None = None,
) -> SemanticSpace:
    """Derive the canonical SigLIP2 Base SemanticSpace for an explicit runtime device."""
    return profile_semantic_space(
        build_siglip2_base_profile(model_root, device=device, options=options)
    )
