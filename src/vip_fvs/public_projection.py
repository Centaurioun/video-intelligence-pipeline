"""Transport-independent safe projection of synthetic video evidence."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any


_IDENTIFIERS = frozenset({
    "occurrence_id", "source_revision_id", "frame_id", "frame_ids",
    "output_frame_ids", "window_construction_id", "construction_id",
    "sampling_policy_id", "preprocessing_id", "stream_selection_policy_id",
    "source_time_policy_id",
})
_DIGESTS = frozenset({
    "source_sha256", "temporal_binding_sha256", "decoded_input_sha256",
    "decoded_input_sha256s", "window_fingerprint", "processor_tensor_sha256",
    "model_consumed_tensor_sha256",
})
_NUMERICS = frozenset({"ordinal", "pts", "sampling_policy_version", "retained_frame_count"})
_ALLOWED_FIELDS = _IDENTIFIERS | _DIGESTS | _NUMERICS | {
    "authorization_ref", "schema_id", "evidence_scope",
}
_SCHEMAS = frozenset({"vip07.video-policy.v1", "vip07.video-processor-receipt.v1"})
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_AUTH_REF = re.compile(r"synthetic-authorization-[A-Za-z0-9][A-Za-z0-9._-]{0,100}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def json_safe_value(value: Any, *, field_name: str | None = None) -> Any:
    """Validate and project the established synthetic-video public fields."""
    if isinstance(value, Mapping):
        if any(type(key) is not str or key not in _ALLOWED_FIELDS for key in value):
            raise ValueError("VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")
        return {key: json_safe_value(item, field_name=key) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe_value(item, field_name=field_name) for item in value]
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict
        return json_safe_value(asdict(value), field_name=field_name)
    if type(value) is str:
        valid = (
            field_name in _IDENTIFIERS and _TOKEN.fullmatch(value) is not None
        ) or (
            field_name == "authorization_ref" and _AUTH_REF.fullmatch(value) is not None
        ) or (
            field_name in _DIGESTS and _SHA256.fullmatch(value) is not None
        ) or (
            field_name == "schema_id" and value in _SCHEMAS
        ) or (
            field_name == "evidence_scope" and value in {"preflight", "forward_bound"}
        )
        if not valid:
            raise ValueError("VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")
        return value
    if value is None:
        if field_name in _DIGESTS or field_name == "output_frame_ids":
            return None
        raise ValueError("VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")
    if type(value) is int and field_name in _NUMERICS:
        return value
    raise ValueError("VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER")


__all__ = ["json_safe_value"]
