"""Shared MCP visual response byte-budget validation and envelope accounting."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
import json

DEFAULT_VISUAL_RESPONSE_BUDGET_BYTES = 256 * 1024


def is_valid_visual_response_budget(value: object) -> bool:
    """Return True iff *value* is a strictly positive int (excluding bool)."""
    return type(value) is int and value > 0


def resolve_visual_response_budget(policy: object = None) -> int:
    """Resolve and validate the active byte budget from a disclosure policy."""
    if policy is None:
        return DEFAULT_VISUAL_RESPONSE_BUDGET_BYTES
    budget = getattr(policy, "max_serialized_response_bytes", None)
    if not is_valid_visual_response_budget(budget):
        raise ValueError("RESPONSE_BUDGET_EXCEEDED")
    return budget


def serialized_visual_envelope_bytes(
    bundle: Mapping[str, object],
    images: Sequence[Mapping[str, str]],
) -> int:
    """Measure exact UTF-8 byte length of serialized MCP TextContent + ImageContent."""
    import mcp.types as types

    bundle_text = json.dumps(
        bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False,
    )
    items: list[types.TextContent | types.ImageContent] = [
        types.TextContent(type="text", text=bundle_text),
    ]
    for img in images:
        items.append(
            types.ImageContent(
                type="image",
                data=img["data_base64"],
                mimeType=img["mime_type"],
            ),
        )
    encoded = json.dumps(
        [item.model_dump(mode="json") for item in items],
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    return len(encoded.encode("utf-8"))


def fits_visual_response_budget(
    bundle: Mapping[str, object],
    images: Sequence[Mapping[str, str]],
    max_bytes: int,
) -> bool:
    """Return True iff *max_bytes* is valid and the serialized MCP envelope fits."""
    if not is_valid_visual_response_budget(max_bytes):
        return False
    return serialized_visual_envelope_bytes(bundle, images) <= max_bytes


def enforce_visual_response_budget(
    bundle: Mapping[str, object],
    images: Sequence[Mapping[str, str]],
    max_bytes: int,
) -> None:
    """Fail closed with RESPONSE_BUDGET_EXCEEDED when envelope exceeds *max_bytes*."""
    if not fits_visual_response_budget(bundle, images, max_bytes):
        raise ValueError("RESPONSE_BUDGET_EXCEEDED")
