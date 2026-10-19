"""Model-free fake-injected boundary for synthetic SigLIP2 adapter tests.

This module deliberately has no default factory or runtime loader. Callers must
inject an implementation, which keeps this synthetic slice independent of
model, processor, device, and asset access.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

import numpy as np

from .model_profile import ModelProfile, validate_model_profile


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
