"""Private verified-artifact resolution helpers for authentic SigLIP2 sessions."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def resolve_verified_processor_parts(
    root: Path, verified_artifacts: Any
) -> tuple[Any, str, str]:
    from . import siglip2_native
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
    return siglip2_native._resolve_authentic_processor_digests(root)


def resolve_verified_artifacts_profile_parts(
    root: Path, verified_artifacts: Any
) -> tuple[str, Any, str, str, str]:
    from . import siglip2_native
    from .local_model import is_boundary_verified_artifacts

    if not (root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if not is_boundary_verified_artifacts(verified_artifacts, model_root=root):
        raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")
    weights_sha256 = verified_artifacts.weights_sha256
    if weights_sha256 != siglip2_native.PINNED_SIGLIP2_BASE_WEIGHTS_SHA256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    asset_digests, processor_digest, image_preprocessing_digest = resolve_verified_processor_parts(
        root, verified_artifacts
    )
    return (
        weights_sha256,
        asset_digests,
        processor_digest,
        image_preprocessing_digest,
        verified_artifacts.frozen_revision,
    )


def verify_artifacts_match_profile(
    root: Path, verified_artifacts: Any, profile: Any
) -> None:
    if not (root / "model.safetensors").is_file():
        raise ValueError("MODEL_WEIGHTS_NOT_FOUND")
    if verified_artifacts.weights_sha256 != profile.weights_sha256:
        raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
    if verified_artifacts.processor_digest != profile.processor_digest:
        raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")


def _validate_verified_artifacts_context(root: Path, verified_artifacts: Any) -> None:
    from .local_model import _get_active_verified_open, is_boundary_verified_artifacts

    if _get_active_verified_open() is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    if not is_boundary_verified_artifacts(verified_artifacts, model_root=root):
        raise ValueError("MODEL_VERIFIED_ARTIFACTS_INVALID")


def resolve_profile_from_verified_artifacts(
    profile: Any, root: Path, device: str, verified_artifacts: Any
) -> Any:
    from . import siglip2_native

    _validate_verified_artifacts_context(root, verified_artifacts)
    if profile is None:
        device_backend = "pytorch-mps" if device == "mps" else "pytorch-cpu"
        resolved = siglip2_native.build_authentic_siglip2_base_profile(
            root, device_backend=device_backend, verified_artifacts=verified_artifacts
        )
    else:
        resolved = siglip2_native._validate_authentic_open_profile(profile, root, device)
    verify_artifacts_match_profile(root, verified_artifacts, resolved)
    return resolved


def resolve_profile_without_verified_artifacts(
    profile: Any, root: Path, device: str, verified_open: Any
) -> Any:
    from . import siglip2_native

    verified_weights_sha256 = siglip2_native._consume_session_verified_open_weights(
        verified_open, root, device
    )
    profile_was_none = profile is None
    resolved = siglip2_native._validate_authentic_open_profile(
        profile, root, device, verified_weights_sha256=verified_weights_sha256
    )
    siglip2_native._verify_authentic_session_assets(
        resolved, root, verified_weights_sha256, profile_was_none
    )
    return resolved


def resolve_open_session_profile(
    profile: Any,
    root: Path,
    device: str,
    options: dict[str, Any],
) -> Any:
    verified_artifacts = options.pop("verified_artifacts", None)
    verified_open = options.pop("_verified_open", None)
    if options:
        raise TypeError(f"Unexpected keyword argument(s): {', '.join(sorted(options))}")
    if verified_artifacts is None:
        return resolve_profile_without_verified_artifacts(profile, root, device, verified_open)
    if verified_open is not None:
        raise ValueError("INVALID_VERIFIED_OPEN_CONTEXT")
    return resolve_profile_from_verified_artifacts(profile, root, device, verified_artifacts)
