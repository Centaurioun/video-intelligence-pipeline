"""Private validation, factory, and JSON loading helpers for PreviewAuthorization.

Separates authorization schema/field validation, sealed instance creation, and
JSON deserialization from low-level symlink-safe file I/O in ``_preview_auth_io``.
"""
from __future__ import annotations

import dataclasses
import json
import math
import os
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from ._preview_auth_io import read_regular_nofollow_bytes

_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")
_IDENTITY_FIELDS = ("authorization_id", "policy_identity")
_FORBIDDEN_AUTHORITY_FLAGS = ("production_eligible", "export_eligible")
_LEGACY_DIGEST_FIELDS = ("plan_digest", "source_sha256", "placement_digest", "mapping_digest")
_PRIMARY_DIGESTS_BY_VERSION = {
    "v1": _LEGACY_DIGEST_FIELDS,
    "v2": ("plan_digest",),
}
_TOOL_DIGEST_FIELDS = ("ffprobe_tool_digest", "ffmpeg_tool_digest", "tool_config_digest")
_OPTIONAL_PROVENANCE_FIELDS = (
    "review_bundle_record_digest",
    "review_bundle_dependency_digest",
    "human_decision_digest",
)
_V2_DIGEST_FIELDS = ("placement_set_digest", "source_set_digest", "composition_digest")
_V2_PIN_LIST_FIELDS = (
    "review_bundle_record_digests",
    "review_bundle_dependency_digests",
    "human_decision_digests",
)


def _is_sha256_hex(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return _DIGEST_RE.fullmatch(value) is not None


def require_sha256_digest(
    value: Any,
    name: str,
    *,
    suffix: str = "must be a lowercase SHA-256 digest",
) -> None:
    """Validate that ``value`` is a 64-character lowercase hexadecimal SHA-256 digest."""
    if not _is_sha256_hex(value):
        raise ValueError(f"{name} {suffix}")


def _validate_required_digests(
    auth: Any,
    names: tuple[str, ...],
    *,
    suffix: str = "must be a lowercase SHA-256 digest",
) -> None:
    for name in names:
        require_sha256_digest(getattr(auth, name), name, suffix=suffix)


def _validate_optional_digest(auth: Any, name: str) -> None:
    value = getattr(auth, name)
    if value:
        require_sha256_digest(value, name, suffix="must be a SHA-256 digest when provided")


def _validate_optional_digests(auth: Any, names: tuple[str, ...]) -> None:
    for name in names:
        _validate_optional_digest(auth, name)


def _check_forbidden_flag(auth: Any, flag: str) -> None:
    if getattr(auth, flag):
        raise ValueError("preview authorization cannot grant production/export authority")


def _validate_non_production_flags(auth: Any) -> None:
    for flag in _FORBIDDEN_AUTHORITY_FLAGS:
        _check_forbidden_flag(auth, flag)


def _is_absolute_path(value: Any) -> bool:
    if not isinstance(value, Path):
        return False
    return value.is_absolute()


def _require_absolute_path(value: Any, name: str) -> None:
    if not _is_absolute_path(value):
        raise ValueError(f"{name} must be an absolute Path")


def _is_strict_int(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, int)


def _require_positive(value: Any) -> None:
    if value <= 0:
        raise ValueError("preview limits must be positive")


def _validate_max_output_bytes(value: Any) -> None:
    if not _is_strict_int(value):
        raise ValueError("preview limits must be positive")
    _require_positive(value)


def _validate_timeout_seconds(value: Any) -> None:
    _require_positive(value)
    if not math.isfinite(value):
        raise ValueError("preview timeout must be finite")


def _validate_limits_and_root(auth: Any) -> None:
    _validate_non_production_flags(auth)
    _require_absolute_path(auth.output_root, "output_root")
    _validate_max_output_bytes(auth.max_output_bytes)
    _validate_timeout_seconds(auth.timeout_seconds)


def _require_non_empty(value: Any, message: str) -> None:
    if not value:
        raise ValueError(message)


def _validate_pin_sequence(pins: Any, name: str) -> int:
    _require_non_empty(pins, f"{name} must not be empty")
    for value in pins:
        require_sha256_digest(value, name)
    return len(pins)


def _validate_v2_pin_sequences(auth: Any) -> None:
    lengths = {_validate_pin_sequence(getattr(auth, name), name) for name in _V2_PIN_LIST_FIELDS}
    if len(lengths) != 1:
        raise ValueError("ordered per-placement authorization pin cardinality mismatch")


def _validate_v2_digests_and_policy(auth: Any) -> None:
    _validate_required_digests(auth, _V2_DIGEST_FIELDS)
    if auth.audio_policy != "VIDEO_ONLY_DROP_AUDIO_V1":
        raise ValueError("unsupported audio_policy")


def _validate_v2_source_pins(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    _require_non_empty(auth.ordered_source_pins, "v2 authorization requires ordered_source_pins")
    if source_set_digest_fn(auth.ordered_source_pins) != auth.source_set_digest:
        raise ValueError("source_set_digest does not match ordered_source_pins")


def _validate_v2_fields(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    _validate_v2_digests_and_policy(auth)
    _validate_v2_source_pins(auth, source_set_digest_fn=source_set_digest_fn)
    _validate_v2_pin_sequences(auth)
    if str(auth.output_root) != os.path.realpath(auth.output_root):
        raise ValueError("v2 output_root must be canonical absolute path")


def _require_non_blank_attr(auth: Any, field_name: str) -> None:
    if not getattr(auth, field_name).strip():
        raise ValueError("authorization identity is required")


def _validate_authorization_identity(auth: Any) -> None:
    for field_name in _IDENTITY_FIELDS:
        _require_non_blank_attr(auth, field_name)


def _validate_schema_version(schema_version: str) -> None:
    if schema_version not in {"v1", "v2"}:
        raise ValueError("unsupported authorization schema_version")


def _validate_authorization_header(auth: Any) -> None:
    _validate_authorization_identity(auth)
    if auth.scope != "NON_PRODUCTION_PREVIEW":
        raise ValueError("authorization scope must be NON_PRODUCTION_PREVIEW")
    _validate_schema_version(auth.schema_version)


def validate_preview_authorization_fields(
    auth: Any,
    *,
    source_set_digest_fn: Callable[[Any], str],
) -> None:
    """Validate all non-digest fields of a ``PreviewAuthorization`` instance."""
    _validate_authorization_header(auth)
    primary_digests = _PRIMARY_DIGESTS_BY_VERSION[auth.schema_version]
    _validate_required_digests(
        auth,
        primary_digests + _TOOL_DIGEST_FIELDS,
        suffix="must be a SHA-256 digest",
    )
    _validate_optional_digests(auth, _OPTIONAL_PROVENANCE_FIELDS)
    _validate_limits_and_root(auth)
    if auth.schema_version == "v2":
        _validate_v2_fields(auth, source_set_digest_fn=source_set_digest_fn)


def _resolve_field_default(f: dataclasses.Field[Any]) -> Any:
    if f.default is not dataclasses.MISSING:
        return f.default
    if f.default_factory is not dataclasses.MISSING:
        return f.default_factory()
    raise TypeError(f"PreviewAuthorization.create() missing required keyword argument {f.name!r}")


def _resolve_field_value(f: dataclasses.Field[Any], kwargs: Mapping[str, Any]) -> Any:
    if f.name == "record_digest":
        return ""
    if f.name in kwargs:
        return kwargs[f.name]
    return _resolve_field_default(f)


def _field_names_without_digest(fields: tuple[dataclasses.Field[Any], ...]) -> set[str]:
    return {f.name for f in fields} - {"record_digest"}


def _validate_create_kwargs(
    fields: tuple[dataclasses.Field[Any], ...],
    kwargs: Mapping[str, Any],
) -> None:
    if "record_digest" in kwargs:
        raise TypeError("PreviewAuthorization.create() got an unexpected keyword argument 'record_digest'")
    unknown = sorted(set(kwargs) - _field_names_without_digest(fields))
    if unknown:
        raise TypeError(f"PreviewAuthorization.create() got an unexpected keyword argument {unknown[0]!r}")


def create_preview_authorization(cls: type[Any], kwargs: Mapping[str, Any]) -> Any:
    """Validate fields once, compute ``record_digest``, and return a sealed instance."""
    fields = dataclasses.fields(cls)
    _validate_create_kwargs(fields, kwargs)
    candidate = object.__new__(cls)
    for f in fields:
        object.__setattr__(candidate, f.name, _resolve_field_value(f, kwargs))
    candidate._validate_fields()
    return cls(**kwargs, record_digest=candidate.compute_digest())


def _loads_utf8_json(raw_bytes: bytes) -> Any:
    try:
        return json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("preview authorization JSON is invalid") from exc


def _decode_json_object(raw_bytes: bytes) -> dict[str, Any]:
    raw = _loads_utf8_json(raw_bytes)
    if not isinstance(raw, dict):
        raise ValueError("preview authorization must be an object")  # noqa: TRY004
    return raw


def _parse_authorization_json(raw_bytes: bytes) -> dict[str, Any]:
    raw = _decode_json_object(raw_bytes)
    record = raw.get("authorization", raw)
    if not isinstance(record, dict):
        raise ValueError("preview authorization record is missing")  # noqa: TRY004
    return dict(record)


def _coerce_source_pin(item: Any, pin_cls: type[Any]) -> Any:
    if isinstance(item, pin_cls):
        return item
    if isinstance(item, Mapping):
        return pin_cls(**item)
    raise ValueError("ordered_source_pins entries must be objects")


def _normalize_source_pins(raw_pins: Any, pin_cls: type[Any]) -> tuple[Any, ...]:
    return tuple(_coerce_source_pin(item, pin_cls) for item in raw_pins)


def _coerce_list_field_to_tuple(record: dict[str, Any], field_name: str) -> None:
    value = record.get(field_name)
    if isinstance(value, list):
        record[field_name] = tuple(value)


def _normalize_pin_list_fields(record: dict[str, Any]) -> None:
    for seq_field in _V2_PIN_LIST_FIELDS:
        _coerce_list_field_to_tuple(record, seq_field)


def _normalize_v2_record_sequences(record: dict[str, Any], *, pin_cls: type[Any]) -> None:
    raw_pins = record.get("ordered_source_pins")
    if isinstance(raw_pins, (list, tuple)):
        record["ordered_source_pins"] = _normalize_source_pins(raw_pins, pin_cls)
    _normalize_pin_list_fields(record)


def _require_str(value: Any, message: str) -> str:
    if not isinstance(value, str):
        raise ValueError(message)  # noqa: TRY004
    return value


def _require_record_digest_field(record: Mapping[str, Any]) -> None:
    value = _require_str(
        record.get("record_digest"),
        "preview authorization record_digest is required",
    )
    _require_non_empty(value, "preview authorization record_digest is required")


def _require_output_root_field(record: Mapping[str, Any]) -> str:
    value = _require_str(
        record.get("output_root"),
        "preview authorization output_root is required",
    )
    _require_non_empty(value.strip(), "preview authorization output_root is required")
    return value


def _normalize_authorization_record(record: dict[str, Any], *, pin_cls: type[Any]) -> dict[str, Any]:
    _require_record_digest_field(record)
    record["output_root"] = Path(_require_output_root_field(record))
    _normalize_v2_record_sequences(record, pin_cls=pin_cls)
    return record


def _construct_authorization(cls: type[Any], record: Mapping[str, Any]) -> Any:
    try:
        return cls(**record)
    except TypeError as exc:
        raise ValueError(f"invalid preview authorization fields: {exc}") from exc


def load_preview_authorization_file(
    cls: type[Any],
    path: str | os.PathLike[str],
    *,
    expected_output_root: Path,
    pin_cls: type[Any],
) -> Any:
    """Load and digest-verify a sealed preview authorization file without following symlinks."""
    _require_absolute_path(expected_output_root, "expected_output_root")
    raw_bytes = read_regular_nofollow_bytes(Path(path), label="preview authorization")
    record = _normalize_authorization_record(_parse_authorization_json(raw_bytes), pin_cls=pin_cls)
    auth = _construct_authorization(cls, record)
    if auth.output_root != expected_output_root:
        raise ValueError("preview authorization output root mismatch")
    return auth
