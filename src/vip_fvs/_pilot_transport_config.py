"""Startup argument compatibility and pinned retrieval configuration."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any


CONFIG_SCHEMA_ID = "vip07.actual-pilot-retrieval-transport-config.v1"
DISCOVERY_LIMITATION_MARKER = "DISCOVERY_V1_OPEN_QUERY_AUTHORITY_PENDING"
OPEN_QUERY_LOCAL_POLICY_MARKER = "LOCAL_POLICY_OPEN_QUERY_SESSION"
VALID_QUERY_SCOPE_MODES = frozenset({"FIXED_QUERY", "OPEN_QUERY"})
DEFAULT_OPEN_QUERY_MAX_CHARS = 512
HARD_MAX_OPEN_QUERY_CHARS = 1024
DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS = 1800
HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS = 3600
DEFAULT_MAX_CAMPAIGN_MODEL_LOADS = 16
HARD_MAX_CAMPAIGN_MODEL_LOADS = 64
MAX_OPEN_QUERY_TOP_K = 100


TRUSTED_GLOBAL_MPS_LOCK_DIR = Path.home() / "Library/Application Support/Centaurioun/VIP"
GLOBAL_MPS_LOCK_FILENAME = "actual-pilot-mps.lock"
DEFAULT_GLOBAL_MPS_LOCK_PATH = TRUSTED_GLOBAL_MPS_LOCK_DIR / GLOBAL_MPS_LOCK_FILENAME

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_ATTEMPT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


_STARTUP_ARGUMENTS = (
    "actual_pilot_retrieval_config",
    "expected_actual_pilot_retrieval_config_sha256",
)
_REQUIRED_CONFIG_FIELDS = frozenset({
    "schema_id",
    "index_root",
    "generation_id",
    "revision_id",
    "video_space_id",
    "profile_fingerprint",
    "runtime_identity",
    "admission_receipt_sha256",
    "retrieval_authority_path",
    "expected_retrieval_authority_sha256",
    "reservation_dir",
    "reservation_id",
    "attempt_id",
    "max_queries",
})
_OPTIONAL_CONFIG_FIELDS = frozenset({
    "authority_mode",
    "operational_release_path",
    "expected_operational_release_sha256",
    "local_policy_path",
    "expected_local_policy_sha256",
    "local_policy_attestation_path",
    "expected_local_policy_attestation_sha256",
    "model_root",
    "direct_modality_identity_path",
    "expected_direct_modality_identity_sha256",
    "precall_binding_path",
    "expected_precall_binding_sha256",
    "mps_lock_path",
    "allowed_query_sha256s",
    "query_scope_mode",
    "max_query_chars",
    "session_ttl_seconds",
    "max_campaign_model_loads",
})
_ALL_CONFIG_FIELDS = _REQUIRED_CONFIG_FIELDS | _OPTIONAL_CONFIG_FIELDS
_LEGACY_REAL_EG2_ARGS = (
    "real_eg2_model_root",
    "real_eg2_receipt_json",
    "expected_real_eg2_receipt_sha256",
)
_PERSONAL_LOCAL_ARGS = (
    "personal_local_search_session_authorization",
    "expected_personal_local_search_session_authorization_sha256",
    "personal_local_search_startup",
    "personal_local_search_completion",
    "personal_local_library_search_authorization_record",
    "expected_personal_local_library_search_authorization_sha256",
    "personal_local_library_model_root",
    "personal_local_library_model_revision",
    "personal_local_library_weights_sha256",
    "personal_local_library_processor_digest",
)
_HARDWARE_SE_DISALLOWED_LOCAL_FIELDS = (
    "local_policy_attestation_path",
    "expected_local_policy_attestation_sha256",
    "precall_binding_path",
    "expected_precall_binding_sha256",
)
_OPEN_QUERY_ONLY_FIELDS = ("max_query_chars", "session_ttl_seconds", "max_campaign_model_loads")


_PILOT_CONFLICT_FLAGS = (
    ("fake_embedder", "ACTUAL_PILOT_AND_FAKE_EMBEDDER_AMBIGUOUS"),
    ("local_v2_selected", "ACTUAL_PILOT_AND_LOCAL_V2_AMBIGUOUS"),
)


@dataclass(frozen=True)
class ActualPilotRetrievalConfig:
    """Validated, digest-pinned actual-pilot retrieval transport configuration."""

    config_path: Path
    config_sha256: str
    index_root: Path
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    runtime_identity: str
    admission_receipt_sha256: str
    retrieval_authority_path: Path
    expected_retrieval_authority_sha256: str
    operational_release_path: Path | None
    expected_operational_release_sha256: str | None
    reservation_dir: Path
    reservation_id: str
    attempt_id: str
    max_queries: int
    mps_lock_path: Path
    allowed_query_sha256s: tuple[str, ...] | None = None
    authority_mode: str = "HARDWARE_SE"
    local_policy_path: Path | None = None
    expected_local_policy_sha256: str | None = None
    local_policy_attestation_path: Path | None = None
    expected_local_policy_attestation_sha256: str | None = None
    model_root: Path | None = None
    direct_modality_identity_path: Path | None = None
    expected_direct_modality_identity_sha256: str | None = None
    precall_binding_path: Path | None = None
    expected_precall_binding_sha256: str | None = None
    query_scope_mode: str = "FIXED_QUERY"
    max_query_chars: int = DEFAULT_OPEN_QUERY_MAX_CHARS
    session_ttl_seconds: int = DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS
    max_campaign_model_loads: int = DEFAULT_MAX_CAMPAIGN_MODEL_LOADS


def add_actual_pilot_retrieval_startup_arguments(parser: object) -> None:
    """Add closed, digest-pinned actual-pilot retrieval flags to CLI parsers."""
    parser.add_argument(
        "--actual-pilot-retrieval-config",
        default=None,
        help="digest-pinned actual-pilot retrieval transport configuration JSON path",
    )
    parser.add_argument(
        "--expected-actual-pilot-retrieval-config-sha256",
        default=None,
        help="expected lowercase SHA-256 hex digest of --actual-pilot-retrieval-config",
    )
    parser.add_argument(
        "--personal-local-retrieval-config",
        default=None,
        help="explicit local PERSONAL_LOCAL retrieval configuration",
    )


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _are_nonempty_strs(values: Sequence[object]) -> bool:
    return all(_is_nonempty_str(item) for item in values)


def _has_any_attr(args: object, names: tuple[str, ...]) -> bool:
    return any(getattr(args, name, None) is not None for name in names)


def _has_personal_mode_conflicts(args: object) -> bool:
    if bool(getattr(args, "fake_embedder", False)) or bool(getattr(args, "local_v2_selected", False)):
        return True
    return _has_any_attr(args, _LEGACY_REAL_EG2_ARGS) or _has_any_attr(args, _PERSONAL_LOCAL_ARGS)


def _validate_personal_local_startup_args(
    args: object,
    personal_config_path: object,
    config_path: object,
    expected_sha256: object,
) -> bool:
    if config_path is not None or expected_sha256 is not None:
        raise ValueError("PERSONAL_LOCAL_AND_PILOT_CONFIG_AMBIGUOUS")
    if not _is_nonempty_str(personal_config_path):
        raise ValueError("PERSONAL_LOCAL_CONFIG_PATH_INVALID")
    if _has_personal_mode_conflicts(args):
        raise ValueError("PERSONAL_LOCAL_STARTUP_MODE_AMBIGUOUS")
    return True


def _reject_pilot_mode_conflicts(args: object) -> None:
    for attr_name, error_code in _PILOT_CONFLICT_FLAGS:
        if bool(getattr(args, attr_name, False)):
            raise ValueError(error_code)
    if _has_any_attr(args, _LEGACY_REAL_EG2_ARGS):
        raise ValueError("ACTUAL_PILOT_AND_LEGACY_REAL_EG2_AMBIGUOUS")
    if _has_any_attr(args, _PERSONAL_LOCAL_ARGS):
        raise ValueError("ACTUAL_PILOT_AND_PERSONAL_LOCAL_AMBIGUOUS")


def validate_actual_pilot_retrieval_ambiguity(args: object) -> bool:
    """Validate actual-pilot startup flag completeness and mutual exclusion.

    Returns ``True`` when actual-pilot retrieval mode is explicitly selected,
    ``False`` when neither actual-pilot flag is supplied.
    """
    config_path = getattr(args, "actual_pilot_retrieval_config", None)
    expected_sha256 = getattr(args, "expected_actual_pilot_retrieval_config_sha256", None)
    personal_config_path = getattr(args, "personal_local_retrieval_config", None)
    if personal_config_path is not None:
        return _validate_personal_local_startup_args(
            args, personal_config_path, config_path, expected_sha256,
        )
    if config_path is None and expected_sha256 is None:
        return False
    if not _is_nonempty_str(config_path) or not _is_nonempty_str(expected_sha256):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_STARTUP_ARGUMENTS_INCOMPLETE")
    _reject_pilot_mode_conflicts(args)
    return True


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for key, value in pairs:
        if key in parsed:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_DUPLICATE_FIELD")
        parsed[key] = value
    return parsed


def _reject_json_constant(_value: str) -> Any:
    raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")


def _parse_strict_json_dict(raw: bytes, *, invalid_code: str) -> dict[str, Any]:
    try:
        doc = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(invalid_code) from exc
    if type(doc) is not dict:
        raise ValueError(invalid_code)
    return doc


def _canonical_ascii_json_line(payload: Mapping[str, Any]) -> bytes:
    return (
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
        + b"\n"
    )


def _validate_absolute_path_str(value: object, *, code: str) -> Path:
    if type(value) is not str or "\x00" in value:
        raise ValueError(code)
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError(code)
    return path


def _check_regular_single_link(fd: int, max_bytes: int, code: str) -> None:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"{code}_FILE_INVALID")
    if info.st_size > max_bytes:
        raise ValueError(f"{code}_FILE_INVALID")


def _read_pinned_regular_file(path: object, *, max_bytes: int, code: str) -> bytes:
    file_path = _validate_absolute_path_str(path, code=f"{code}_PATH_INVALID")
    fd = -1
    try:
        fd = os.open(file_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        _check_regular_single_link(fd, max_bytes, code)
        with os.fdopen(fd, "rb", closefd=True) as stream:
            fd = -1
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError(f"{code}_FILE_TOO_LARGE")
        return raw
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"{code}_FILE_UNAVAILABLE") from exc
    finally:
        if fd >= 0:
            os.close(fd)


def _read_verified_pinned_file(path: object, expected_sha256: str | None, *, code: str) -> bytes:
    raw = _read_pinned_regular_file(path, max_bytes=1_048_576, code=code)
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError(f"{code}_SHA256_MISMATCH")
    return raw


def _is_hex64(value: object) -> bool:
    return type(value) is str and _HEX64.fullmatch(value) is not None


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _is_nonnegative_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _is_attempt_identifier(value: object) -> bool:
    return type(value) is str and _ATTEMPT_ID.fullmatch(value) is not None


def _require_nonempty_fields(doc: Mapping[str, Any], names: tuple[str, ...]) -> None:
    if not all(_is_nonempty_str(doc[name]) for name in names):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")


def _require_hex64_fields(doc: Mapping[str, Any], names: tuple[str, ...]) -> None:
    if not all(_is_hex64(doc[name]) for name in names):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")


def _validate_config_schema(doc: Mapping[str, Any]) -> None:
    if set(doc) - _ALL_CONFIG_FIELDS:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_UNKNOWN_FIELDS")
    if _REQUIRED_CONFIG_FIELDS - set(doc):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if doc["schema_id"] != CONFIG_SCHEMA_ID:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SCHEMA_INVALID")


def _validate_core_config_fields(doc: Mapping[str, Any]) -> None:
    _validate_config_schema(doc)
    _require_nonempty_fields(doc, ("generation_id", "revision_id", "video_space_id", "runtime_identity"))
    _require_hex64_fields(
        doc,
        ("profile_fingerprint", "admission_receipt_sha256", "expected_retrieval_authority_sha256"),
    )
    if not _is_attempt_identifier(doc["reservation_id"]) or not _is_attempt_identifier(doc["attempt_id"]):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if not _is_positive_int(doc["max_queries"]):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")


def _resolve_config_authority_mode(doc: Mapping[str, Any]) -> str:
    from .local_policy_authority import resolve_authority_mode

    has_local = "local_policy_path" in doc or "expected_local_policy_sha256" in doc
    has_hw = "operational_release_path" in doc or "expected_operational_release_sha256" in doc
    if "authority_mode" in doc:
        return resolve_authority_mode(
            doc["authority_mode"],
            has_local_policy_inputs=has_local,
            has_hardware_se_inputs=has_hw,
        )
    if has_local and has_hw:
        raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
    return "LOCAL_POLICY" if has_local else "HARDWARE_SE"


def _parse_pinned_path_pair(
    doc: Mapping[str, Any],
    keys: tuple[str, str],
    codes: tuple[str, str],
) -> tuple[Path | None, str | None]:
    path_key, sha_key = keys
    incomplete_code, sha_code = codes
    has_path, has_sha = path_key in doc, sha_key in doc
    if not has_path and not has_sha:
        return None, None
    if not has_path or not has_sha:
        raise ValueError(incomplete_code)
    path = _validate_absolute_path_str(doc[path_key], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    sha = doc[sha_key]
    if not _is_hex64(sha):
        raise ValueError(sha_code)
    return path, sha


def _parse_local_policy_config_fields(doc: Mapping[str, Any]) -> dict[str, Any]:
    local_codes = ("LOCAL_POLICY_CONFIG_INCOMPLETE", "LOCAL_POLICY_SHA256_INVALID")
    local_policy_path, expected_local_policy_sha256 = _parse_pinned_path_pair(
        doc, ("local_policy_path", "expected_local_policy_sha256"), local_codes,
    )
    if local_policy_path is None or expected_local_policy_sha256 is None:
        raise ValueError("LOCAL_POLICY_CONFIG_INCOMPLETE")
    att_path, att_sha = _parse_pinned_path_pair(
        doc, ("local_policy_attestation_path", "expected_local_policy_attestation_sha256"), local_codes,
    )
    dm_path, dm_sha = _parse_pinned_path_pair(
        doc, ("direct_modality_identity_path", "expected_direct_modality_identity_sha256"), local_codes,
    )
    precall_path, precall_sha = _parse_pinned_path_pair(
        doc, ("precall_binding_path", "expected_precall_binding_sha256"), local_codes,
    )
    model_root = (
        _validate_absolute_path_str(doc["model_root"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        if doc.get("model_root") is not None
        else None
    )
    return {
        "operational_release_path": None,
        "expected_operational_release_sha256": None,
        "local_policy_path": local_policy_path,
        "expected_local_policy_sha256": expected_local_policy_sha256,
        "local_policy_attestation_path": att_path,
        "expected_local_policy_attestation_sha256": att_sha,
        "model_root": model_root,
        "direct_modality_identity_path": dm_path,
        "expected_direct_modality_identity_sha256": dm_sha,
        "precall_binding_path": precall_path,
        "expected_precall_binding_sha256": precall_sha,
    }


def _parse_hardware_se_config_fields(doc: Mapping[str, Any]) -> dict[str, Any]:
    if any(k in doc for k in _HARDWARE_SE_DISALLOWED_LOCAL_FIELDS):
        raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
    op_path, op_sha = _parse_pinned_path_pair(
        doc,
        ("operational_release_path", "expected_operational_release_sha256"),
        ("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID", "ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID"),
    )
    if op_path is None or op_sha is None:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return {
        "operational_release_path": op_path,
        "expected_operational_release_sha256": op_sha,
    }


def _parse_bounded_int(doc: Mapping[str, Any], key: str, default: int, upper: int) -> int:
    if key not in doc:
        return default
    raw = doc[key]
    if type(raw) is not int or not 1 <= raw <= upper:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return raw


def _parse_open_query_bounds(doc: Mapping[str, Any]) -> tuple[str, int, int, int]:
    if "allowed_query_sha256s" in doc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return (
        "OPEN_QUERY",
        _parse_bounded_int(doc, "max_query_chars", DEFAULT_OPEN_QUERY_MAX_CHARS, HARD_MAX_OPEN_QUERY_CHARS),
        _parse_bounded_int(
            doc, "session_ttl_seconds", DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS, HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS,
        ),
        _parse_bounded_int(
            doc, "max_campaign_model_loads", DEFAULT_MAX_CAMPAIGN_MODEL_LOADS, HARD_MAX_CAMPAIGN_MODEL_LOADS,
        ),
    )


def _require_valid_query_scope_mode(doc: Mapping[str, Any]) -> str:
    mode = doc.get("query_scope_mode", "FIXED_QUERY")
    if type(mode) is not str or mode not in VALID_QUERY_SCOPE_MODES:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return mode


def _parse_query_scope_config_fields(
    doc: Mapping[str, Any],
    authority_mode: str,
) -> tuple[str, int, int, int]:
    query_scope_mode = _require_valid_query_scope_mode(doc)
    is_open = query_scope_mode == "OPEN_QUERY"
    has_open_fields = not set(doc).isdisjoint(_OPEN_QUERY_ONLY_FIELDS)
    needs_local_policy = is_open or has_open_fields
    if needs_local_policy and authority_mode != "LOCAL_POLICY":
        raise ValueError("OPEN_QUERY_REQUIRES_LOCAL_POLICY")
    if is_open:
        return _parse_open_query_bounds(doc)
    if has_open_fields:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return (
        query_scope_mode,
        DEFAULT_OPEN_QUERY_MAX_CHARS,
        DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS,
        DEFAULT_MAX_CAMPAIGN_MODEL_LOADS,
    )


def _parse_allowed_query_sha256s(doc: Mapping[str, Any]) -> tuple[str, ...] | None:
    raw_queries = doc.get("allowed_query_sha256s")
    if raw_queries is None:
        return None
    if type(raw_queries) is not list or not raw_queries:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if not all(_is_hex64(q) for q in raw_queries):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    return tuple(raw_queries)


def _build_pilot_config_from_doc(
    config_path: str | Path,
    actual_sha256: str,
    doc: Mapping[str, Any],
) -> ActualPilotRetrievalConfig:
    _validate_core_config_fields(doc)
    authority_mode = _resolve_config_authority_mode(doc)
    mode_fields = (
        _parse_local_policy_config_fields(doc)
        if authority_mode == "LOCAL_POLICY"
        else _parse_hardware_se_config_fields(doc)
    )
    query_scope_mode, max_query_chars, session_ttl_seconds, max_campaign_model_loads = (
        _parse_query_scope_config_fields(doc, authority_mode)
    )
    mps_lock_path = (
        _validate_absolute_path_str(doc["mps_lock_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        if doc.get("mps_lock_path") is not None
        else DEFAULT_GLOBAL_MPS_LOCK_PATH
    )
    inv_code = "ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID"
    return ActualPilotRetrievalConfig(
        config_path=Path(os.fspath(config_path)),
        config_sha256=actual_sha256,
        index_root=_validate_absolute_path_str(doc["index_root"], code=inv_code),
        generation_id=doc["generation_id"],
        revision_id=doc["revision_id"],
        video_space_id=doc["video_space_id"],
        profile_fingerprint=doc["profile_fingerprint"],
        runtime_identity=doc["runtime_identity"],
        admission_receipt_sha256=doc["admission_receipt_sha256"],
        retrieval_authority_path=_validate_absolute_path_str(doc["retrieval_authority_path"], code=inv_code),
        expected_retrieval_authority_sha256=doc["expected_retrieval_authority_sha256"],
        reservation_dir=_validate_absolute_path_str(doc["reservation_dir"], code=inv_code),
        reservation_id=doc["reservation_id"],
        attempt_id=doc["attempt_id"],
        max_queries=doc["max_queries"],
        mps_lock_path=mps_lock_path,
        allowed_query_sha256s=_parse_allowed_query_sha256s(doc),
        authority_mode=authority_mode,
        query_scope_mode=query_scope_mode,
        max_query_chars=max_query_chars,
        session_ttl_seconds=session_ttl_seconds,
        max_campaign_model_loads=max_campaign_model_loads,
        **mode_fields,
    )


def load_actual_pilot_retrieval_config(
    config_path: str | Path,
    expected_sha256: str,
) -> ActualPilotRetrievalConfig:
    """Load and verify a closed, digest-pinned actual-pilot retrieval config."""
    if not _is_hex64(expected_sha256):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_INVALID")
    raw = _read_pinned_regular_file(
        os.fspath(config_path),
        max_bytes=1_048_576,
        code="ACTUAL_PILOT_RETRIEVAL_CONFIG",
    )
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_MISMATCH")
    doc = _parse_strict_json_dict(raw, invalid_code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if doc.get("schema_id") == "vip07.personal-local-retrieval-config.v1":
        from .personal_local_retrieval import load_personal_local_retrieval_config

        return load_personal_local_retrieval_config(config_path, expected_sha256)  # type: ignore[return-value]
    return _build_pilot_config_from_doc(config_path, actual_sha256, doc)
