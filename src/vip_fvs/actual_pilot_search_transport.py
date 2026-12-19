"""Direct read-only actual-pilot retrieval transport for Bridge and MCP servers.

Implements VIP-RUL-373 Decision 1 (Option 2B):
- Closed, digest-pinned startup flags (--actual-pilot-retrieval-config and
  --expected-actual-pilot-retrieval-config-sha256).
- Strict ambiguity guards rejecting combination with fake-embedder, legacy
  real-eg2, local-v2, or personal-local startup modes.
- Reuses the complete authorized retrieval path in ``pilot_retrieval.py``
  (``authenticate_actual_pilot_video_snapshot`` and
  ``retrieve_actual_pilot_video_windows``), ``pilot_execution.py``
  (``consume_operational_reservation``), and ``pilot_operational_status.py``
  without bypassing authority, query commitment, budget, or resource checks.
- Cross-process global MPS concurrency lock (``fcntl.flock``) failing closed
  with ``ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION``.
- Strict REAL_EG2 runtime provenance enforcement and fail-closed worker
  lifecycle teardown.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import errno
import fcntl
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import re
import resource
import stat
import sys
import tempfile
import threading
import time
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
PERSONAL_LOCAL_MAX_QUERY_SECONDS = 300.0
PERSONAL_LOCAL_MAX_RSS_BYTES = 12 * 1024 * 1024 * 1024
PERSONAL_LOCAL_MAX_MPS_BYTES = 12 * 1024 * 1024 * 1024
PERSONAL_LOCAL_MAX_TEMP_BYTES = 8 * 1024 * 1024 * 1024
_OPEN_QUERY_LEDGER_SCHEMA_ID = "vip07.actual-pilot-open-query-ledger.v1"
_OPEN_QUERY_MARKER_SCHEMA_ID = "vip07.actual-pilot-open-query-ledger-marker.v1"
TRUSTED_GLOBAL_MPS_LOCK_DIR = Path.home() / "Library/Application Support/Centaurioun/VIP"
GLOBAL_MPS_LOCK_FILENAME = "actual-pilot-mps.lock"
DEFAULT_GLOBAL_MPS_LOCK_PATH = TRUSTED_GLOBAL_MPS_LOCK_DIR / GLOBAL_MPS_LOCK_FILENAME


def resolve_trusted_global_mps_lock_path() -> Path:
    """Return the single common trusted global MPS lock path (ignores client config overrides)."""
    return Path(TRUSTED_GLOBAL_MPS_LOCK_DIR) / GLOBAL_MPS_LOCK_FILENAME


def _require_offline_containment(env: Mapping[str, str] | None = None) -> None:
    """Enforce mandatory offline containment flags before loading any text encoder."""
    source = os.environ if env is None else env
    if (
        source.get("HF_HUB_OFFLINE") != "1"
        or source.get("TRANSFORMERS_OFFLINE") != "1"
        or source.get("PYTHONNOUSERSITE") != "1"
    ):
        raise ValueError("ACTUAL_PILOT_OFFLINE_CONTAINMENT_REQUIRED")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_ATTEMPT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SAFE_CODE = re.compile(r"^[A-Z0-9_]{1,64}$")
_ISO_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
_APPROVED_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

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
        "--personal-local-retrieval-config", default=None,
        help="explicit local PERSONAL_LOCAL retrieval configuration",
    )


def validate_actual_pilot_retrieval_ambiguity(args: object) -> bool:
    """Validate actual-pilot startup flag completeness and mutual exclusion.

    Returns ``True`` when actual-pilot retrieval mode is explicitly selected,
    ``False`` when neither actual-pilot flag is supplied.
    """
    config_path = getattr(args, "actual_pilot_retrieval_config", None)
    expected_sha256 = getattr(args, "expected_actual_pilot_retrieval_config_sha256", None)
    personal_config_path = getattr(args, "personal_local_retrieval_config", None)
    if personal_config_path is not None:
        if config_path is not None or expected_sha256 is not None:
            raise ValueError("PERSONAL_LOCAL_AND_PILOT_CONFIG_AMBIGUOUS")
        if type(personal_config_path) is not str or not personal_config_path.strip():
            raise ValueError("PERSONAL_LOCAL_CONFIG_PATH_INVALID")
        if bool(getattr(args, "fake_embedder", False)) or any(
            getattr(args, name, None) is not None for name in _LEGACY_REAL_EG2_ARGS
        ) or bool(getattr(args, "local_v2_selected", False)) or any(
            getattr(args, name, None) is not None for name in _PERSONAL_LOCAL_ARGS
        ):
            raise ValueError("PERSONAL_LOCAL_STARTUP_MODE_AMBIGUOUS")
        return True
    if config_path is None and expected_sha256 is None:
        return False
    if (
        type(config_path) is not str
        or not config_path.strip()
        or type(expected_sha256) is not str
        or not expected_sha256.strip()
    ):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_STARTUP_ARGUMENTS_INCOMPLETE")

    if bool(getattr(args, "fake_embedder", False)):
        raise ValueError("ACTUAL_PILOT_AND_FAKE_EMBEDDER_AMBIGUOUS")
    if any(getattr(args, name, None) is not None for name in _LEGACY_REAL_EG2_ARGS):
        raise ValueError("ACTUAL_PILOT_AND_LEGACY_REAL_EG2_AMBIGUOUS")
    if bool(getattr(args, "local_v2_selected", False)):
        raise ValueError("ACTUAL_PILOT_AND_LOCAL_V2_AMBIGUOUS")
    if any(getattr(args, name, None) is not None for name in _PERSONAL_LOCAL_ARGS):
        raise ValueError("ACTUAL_PILOT_AND_PERSONAL_LOCAL_AMBIGUOUS")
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


def _validate_absolute_path_str(value: object, *, code: str) -> Path:
    if type(value) is not str or not value or "\x00" in value:
        raise ValueError(code)
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError(code)
    return path


def _read_pinned_regular_file(path: object, *, max_bytes: int, code: str) -> bytes:
    file_path = _validate_absolute_path_str(path, code=f"{code}_PATH_INVALID")
    fd = -1
    try:
        fd = os.open(file_path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > max_bytes:
            raise ValueError(f"{code}_FILE_INVALID")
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


def load_actual_pilot_retrieval_config(
    config_path: str | Path,
    expected_sha256: str,
) -> ActualPilotRetrievalConfig:
    """Load and verify a closed, digest-pinned actual-pilot retrieval config."""
    if type(expected_sha256) is not str or _HEX64.fullmatch(expected_sha256) is None:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_INVALID")
    raw = _read_pinned_regular_file(
        os.fspath(config_path),
        max_bytes=1_048_576,
        code="ACTUAL_PILOT_RETRIEVAL_CONFIG",
    )
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != expected_sha256:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SHA256_MISMATCH")
    try:
        doc = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID") from exc
    if type(doc) is not dict:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if doc.get("schema_id") == "vip07.personal-local-retrieval-config.v1":
        from .personal_local_retrieval import load_personal_local_retrieval_config
        return load_personal_local_retrieval_config(config_path, expected_sha256)  # type: ignore[return-value]
    unknown = set(doc) - _ALL_CONFIG_FIELDS
    if unknown:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_UNKNOWN_FIELDS")
    missing = _REQUIRED_CONFIG_FIELDS - set(doc)
    if missing:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if doc["schema_id"] != CONFIG_SCHEMA_ID:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_SCHEMA_INVALID")

    for field_name in ("generation_id", "revision_id", "video_space_id", "runtime_identity"):
        if type(doc[field_name]) is not str or not doc[field_name].strip():
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    for field_name in (
        "profile_fingerprint",
        "admission_receipt_sha256",
        "expected_retrieval_authority_sha256",
    ):
        if type(doc[field_name]) is not str or _HEX64.fullmatch(doc[field_name]) is None:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    for field_name in ("reservation_id", "attempt_id"):
        if type(doc[field_name]) is not str or _ATTEMPT_ID.fullmatch(doc[field_name]) is None:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    if type(doc["max_queries"]) is not int or doc["max_queries"] <= 0:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")

    from .local_policy_authority import resolve_authority_mode

    has_local = ("local_policy_path" in doc or "expected_local_policy_sha256" in doc)
    has_hw = ("operational_release_path" in doc or "expected_operational_release_sha256" in doc)
    if "authority_mode" in doc:
        authority_mode = resolve_authority_mode(
            doc["authority_mode"],
            has_local_policy_inputs=has_local,
            has_hardware_se_inputs=has_hw,
        )
    else:
        if has_local and has_hw:
            raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
        authority_mode = "LOCAL_POLICY" if has_local else "HARDWARE_SE"

    index_root = _validate_absolute_path_str(
        doc["index_root"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
    )
    retrieval_authority_path = _validate_absolute_path_str(
        doc["retrieval_authority_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
    )
    operational_release_path: Path | None = None
    expected_operational_release_sha256: str | None = None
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
    if authority_mode == "LOCAL_POLICY":
        if "local_policy_path" not in doc or "expected_local_policy_sha256" not in doc:
            raise ValueError("LOCAL_POLICY_CONFIG_INCOMPLETE")
        local_policy_path = _validate_absolute_path_str(
            doc["local_policy_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
        )
        expected_local_policy_sha256 = doc["expected_local_policy_sha256"]
        if (
            type(expected_local_policy_sha256) is not str
            or _HEX64.fullmatch(expected_local_policy_sha256) is None
        ):
            raise ValueError("LOCAL_POLICY_SHA256_INVALID")
        if "local_policy_attestation_path" in doc or "expected_local_policy_attestation_sha256" in doc:
            if "local_policy_attestation_path" not in doc or "expected_local_policy_attestation_sha256" not in doc:
                raise ValueError("LOCAL_POLICY_CONFIG_INCOMPLETE")
            local_policy_attestation_path = _validate_absolute_path_str(
                doc["local_policy_attestation_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
            )
            expected_local_policy_attestation_sha256 = doc["expected_local_policy_attestation_sha256"]
            if (
                type(expected_local_policy_attestation_sha256) is not str
                or _HEX64.fullmatch(expected_local_policy_attestation_sha256) is None
            ):
                raise ValueError("LOCAL_POLICY_SHA256_INVALID")
        if "model_root" in doc and doc["model_root"] is not None:
            model_root = _validate_absolute_path_str(
                doc["model_root"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
            )
        if "direct_modality_identity_path" in doc or "expected_direct_modality_identity_sha256" in doc:
            if "direct_modality_identity_path" not in doc or "expected_direct_modality_identity_sha256" not in doc:
                raise ValueError("LOCAL_POLICY_CONFIG_INCOMPLETE")
            direct_modality_identity_path = _validate_absolute_path_str(
                doc["direct_modality_identity_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
            )
            expected_direct_modality_identity_sha256 = doc["expected_direct_modality_identity_sha256"]
            if (
                type(expected_direct_modality_identity_sha256) is not str
                or _HEX64.fullmatch(expected_direct_modality_identity_sha256) is None
            ):
                raise ValueError("LOCAL_POLICY_SHA256_INVALID")
        if "precall_binding_path" in doc or "expected_precall_binding_sha256" in doc:
            if "precall_binding_path" not in doc or "expected_precall_binding_sha256" not in doc:
                raise ValueError("LOCAL_POLICY_CONFIG_INCOMPLETE")
            precall_binding_path = _validate_absolute_path_str(
                doc["precall_binding_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
            )
            expected_precall_binding_sha256 = doc["expected_precall_binding_sha256"]
            if (
                type(expected_precall_binding_sha256) is not str
                or _HEX64.fullmatch(expected_precall_binding_sha256) is None
            ):
                raise ValueError("LOCAL_POLICY_SHA256_INVALID")
    else:
        if any(
            k in doc
            for k in (
                "local_policy_attestation_path",
                "expected_local_policy_attestation_sha256",
                "precall_binding_path",
                "expected_precall_binding_sha256",
            )
        ):
            raise ValueError("AUTHORITY_MODE_MIXED_CONFLICT")
        if "operational_release_path" not in doc or "expected_operational_release_sha256" not in doc:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        operational_release_path = _validate_absolute_path_str(
            doc["operational_release_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
        )
        expected_operational_release_sha256 = doc["expected_operational_release_sha256"]
        if (
            type(expected_operational_release_sha256) is not str
            or _HEX64.fullmatch(expected_operational_release_sha256) is None
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
    reservation_dir = _validate_absolute_path_str(
        doc["reservation_dir"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
    )
    mps_lock_path = (
        _validate_absolute_path_str(
            doc["mps_lock_path"], code="ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID",
        )
        if "mps_lock_path" in doc and doc["mps_lock_path"] is not None
        else DEFAULT_GLOBAL_MPS_LOCK_PATH
    )

    query_scope_mode = "FIXED_QUERY"
    if "query_scope_mode" in doc:
        raw_mode = doc["query_scope_mode"]
        if type(raw_mode) is not str or raw_mode not in VALID_QUERY_SCOPE_MODES:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        query_scope_mode = raw_mode

    open_query_only_fields = ("max_query_chars", "session_ttl_seconds", "max_campaign_model_loads")
    if authority_mode != "LOCAL_POLICY":
        if query_scope_mode == "OPEN_QUERY" or any(k in doc for k in open_query_only_fields):
            raise ValueError("OPEN_QUERY_REQUIRES_LOCAL_POLICY")

    max_query_chars = DEFAULT_OPEN_QUERY_MAX_CHARS
    session_ttl_seconds = DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS
    max_campaign_model_loads = DEFAULT_MAX_CAMPAIGN_MODEL_LOADS
    if query_scope_mode == "OPEN_QUERY":
        if "allowed_query_sha256s" in doc:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        if "max_query_chars" in doc:
            raw_max_chars = doc["max_query_chars"]
            if type(raw_max_chars) is not int or not 1 <= raw_max_chars <= HARD_MAX_OPEN_QUERY_CHARS:
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
            max_query_chars = raw_max_chars
        if "session_ttl_seconds" in doc:
            raw_ttl = doc["session_ttl_seconds"]
            if (
                type(raw_ttl) is not int
                or not 1 <= raw_ttl <= HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS
            ):
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
            session_ttl_seconds = raw_ttl
        if "max_campaign_model_loads" in doc:
            raw_loads = doc["max_campaign_model_loads"]
            if (
                type(raw_loads) is not int
                or not 1 <= raw_loads <= HARD_MAX_CAMPAIGN_MODEL_LOADS
            ):
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
            max_campaign_model_loads = raw_loads
    else:
        if any(k in doc for k in open_query_only_fields):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")

    allowed_queries: tuple[str, ...] | None = None
    if "allowed_query_sha256s" in doc and doc["allowed_query_sha256s"] is not None:
        raw_queries = doc["allowed_query_sha256s"]
        if (
            type(raw_queries) is not list
            or not raw_queries
            or any(type(q) is not str or _HEX64.fullmatch(q) is None for q in raw_queries)
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_CONFIG_INVALID")
        allowed_queries = tuple(raw_queries)

    return ActualPilotRetrievalConfig(
        config_path=Path(os.fspath(config_path)),
        config_sha256=actual_sha256,
        index_root=index_root,
        generation_id=doc["generation_id"],
        revision_id=doc["revision_id"],
        video_space_id=doc["video_space_id"],
        profile_fingerprint=doc["profile_fingerprint"],
        runtime_identity=doc["runtime_identity"],
        admission_receipt_sha256=doc["admission_receipt_sha256"],
        retrieval_authority_path=retrieval_authority_path,
        expected_retrieval_authority_sha256=doc["expected_retrieval_authority_sha256"],
        operational_release_path=operational_release_path,
        expected_operational_release_sha256=expected_operational_release_sha256,
        reservation_dir=reservation_dir,
        reservation_id=doc["reservation_id"],
        attempt_id=doc["attempt_id"],
        max_queries=doc["max_queries"],
        mps_lock_path=mps_lock_path,
        allowed_query_sha256s=allowed_queries,
        authority_mode=authority_mode,
        local_policy_path=local_policy_path,
        expected_local_policy_sha256=expected_local_policy_sha256,
        local_policy_attestation_path=local_policy_attestation_path,
        expected_local_policy_attestation_sha256=expected_local_policy_attestation_sha256,
        model_root=model_root,
        direct_modality_identity_path=direct_modality_identity_path,
        expected_direct_modality_identity_sha256=expected_direct_modality_identity_sha256,
        precall_binding_path=precall_binding_path,
        expected_precall_binding_sha256=expected_precall_binding_sha256,
        query_scope_mode=query_scope_mode,
        max_query_chars=max_query_chars,
        session_ttl_seconds=session_ttl_seconds,
        max_campaign_model_loads=max_campaign_model_loads,
    )


class GlobalMPSConcurrencyLock:
    """Cross-process non-blocking exclusive lock enforcing global MPS limit = 1."""

    def __init__(self, lock_path: str | Path = DEFAULT_GLOBAL_MPS_LOCK_PATH) -> None:
        self.lock_path = Path(lock_path)

    def _open_lock_fd(self) -> int:
        parent = self.lock_path.parent
        if parent.is_symlink():
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parent_meta = parent.lstat()
        if not stat.S_ISDIR(parent_meta.st_mode):
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
        if self.lock_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
        except OSError as exc:
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
            return fd
        except Exception:
            os.close(fd)
            raise

    def acquire_nonblocking_fd(self) -> int:
        """Acquire non-blocking exclusive MPS lock and return the held file descriptor."""
        fd = self._open_lock_fd()
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError as exc:
            os.close(fd)
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
        except OSError as exc:
            os.close(fd)
            if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES):
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        except BaseException:
            os.close(fd)
            raise

    @staticmethod
    def release_fd(fd: int) -> None:
        """Release and close a file descriptor obtained from acquire_nonblocking_fd()."""
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    @contextmanager
    def acquire(self):
        fd = self.acquire_nonblocking_fd()
        try:
            yield self.lock_path
        finally:
            self.release_fd(fd)


class _DurableQueryBudgetLedger:
    """Durable, locked cumulative query counter surviving process restarts."""

    def __init__(self, reservation_dir: Path, authority_sha256: str) -> None:
        if _HEX64.fullmatch(authority_sha256) is None:
            raise ValueError("ACTUAL_PILOT_AUTHORITY_DIGEST_INVALID")
        self.reservation_dir = Path(reservation_dir)
        self.authority_sha256 = authority_sha256
        self.ledger_path = self.reservation_dir / f"actual-pilot-query-ledger-{authority_sha256}.json"
        self.lock_path = self.reservation_dir / f".actual-pilot-query-ledger-{authority_sha256}.lock"

    def _prepare_dir(self) -> None:
        if self.reservation_dir.is_symlink() or not self.reservation_dir.is_dir():
            raise ValueError("ACTUAL_PILOT_RESERVATION_DIRECTORY_INVALID")

    def reserve_query_unit(self, *, max_queries: int) -> int:
        if type(max_queries) is not int or max_queries <= 0:
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        self._prepare_dir()
        if self.lock_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        lock_fd = os.open(self.lock_path, flags, 0o600)
        try:
            lock_info = os.fstat(lock_fd)
            if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1:
                raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            used = self._read_used_unlocked()
            if used >= max_queries:
                raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
            next_used = used + 1
            self._write_used_unlocked(next_used, max_queries=max_queries)
            return next_used
        finally:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def _read_used_unlocked(self) -> int:
        if self.ledger_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
        if not self.ledger_path.exists():
            return 0
        raw = _read_pinned_regular_file(
            str(self.ledger_path), max_bytes=16_384, code="ACTUAL_PILOT_QUERY_LEDGER",
        )
        try:
            doc = json.loads(
                raw.decode("utf-8", "strict"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID") from exc
        if (
            type(doc) is not dict
            or set(doc) != {"schema_id", "authority_sha256", "queries_used", "max_queries"}
            or doc["schema_id"] != "vip07.actual-pilot-query-ledger.v1"
            or doc["authority_sha256"] != self.authority_sha256
            or type(doc["queries_used"]) is not int
            or doc["queries_used"] < 0
            or type(doc["max_queries"]) is not int
            or doc["max_queries"] <= 0
        ):
            raise ValueError("ACTUAL_PILOT_QUERY_LEDGER_INVALID")
        return doc["queries_used"]

    def _write_used_unlocked(self, queries_used: int, *, max_queries: int) -> None:
        payload = json.dumps(
            {
                "schema_id": "vip07.actual-pilot-query-ledger.v1",
                "authority_sha256": self.authority_sha256,
                "queries_used": queries_used,
                "max_queries": max_queries,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii") + b"\n"
        tmp_path = (
            self.reservation_dir
            / f".{self.ledger_path.name}.{os.getpid()}.{time.monotonic_ns()}.tmp"
        )
        tmp_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        tmp_fd = os.open(tmp_path, tmp_flags, 0o600)
        try:
            offset = 0
            while offset < len(payload):
                offset += os.write(tmp_fd, payload[offset:])
            os.fsync(tmp_fd)
        finally:
            os.close(tmp_fd)
        os.replace(tmp_path, self.ledger_path)
        dir_fd = os.open(self.reservation_dir, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)


def _atomic_write_nofollow_0600(directory: Path, target: Path, payload: bytes) -> None:
    tmp_path = directory / f".{target.name}.{os.getpid()}.{time.monotonic_ns()}.tmp"
    tmp_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    tmp_fd = os.open(tmp_path, tmp_flags, 0o600)
    try:
        offset = 0
        while offset < len(payload):
            offset += os.write(tmp_fd, payload[offset:])
        os.fsync(tmp_fd)
    finally:
        os.close(tmp_fd)
    os.replace(tmp_path, target)
    dir_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


class _DurableOpenQueryLedger:
    """Canonical cross-restart ledger bound to (policy_id, retrieval_authority_id, generation_id).

    Tracks cumulative queries_consumed, model_loads_consumed, and sessions_opened
    with fcntl.flock, O_NOFOLLOW, 0o600 atomic writes, and a companion integrity
    marker so deletion or external tampering fails closed.
    """

    _LEDGER_FIELDS = frozenset({
        "schema_id",
        "policy_id",
        "retrieval_authority_id",
        "generation_id",
        "binding_sha256",
        "queries_consumed",
        "model_loads_consumed",
        "sessions_opened",
        "max_queries",
        "max_campaign_model_loads",
    })
    _MARKER_FIELDS = frozenset({
        "schema_id",
        "binding_sha256",
        "ledger_sha256",
    })

    def __init__(
        self,
        state_root: Path,
        *,
        policy_id: str,
        retrieval_authority_id: str,
        generation_id: str,
    ) -> None:
        if (
            type(policy_id) is not str
            or not policy_id.strip()
            or type(retrieval_authority_id) is not str
            or not retrieval_authority_id.strip()
            or type(generation_id) is not str
            or not generation_id.strip()
        ):
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        self.state_root = Path(state_root)
        self.policy_id = policy_id
        self.retrieval_authority_id = retrieval_authority_id
        self.generation_id = generation_id
        binding_raw = f"{policy_id}|{retrieval_authority_id}|{generation_id}".encode("utf-8")
        self.binding_sha256 = hashlib.sha256(binding_raw).hexdigest()
        short = self.binding_sha256[:24]
        self.ledger_path = self.state_root / f"open-query-ledger-{short}.json"
        self.lock_path = self.state_root / f".open-query-ledger-{short}.lock"
        self.marker_path = self.state_root / f".open-query-ledger-{short}.established"

    def _prepare_dir(self) -> None:
        if self.state_root.is_symlink():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        if not self.state_root.exists():
            try:
                self.state_root.mkdir(mode=0o700, parents=True, exist_ok=True)
            except OSError as exc:
                raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc
        if self.state_root.is_symlink() or not self.state_root.is_dir():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")

    @contextmanager
    def _locked(self):
        self._prepare_dir()
        if self.lock_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            lock_fd = os.open(self.lock_path, flags, 0o600)
        except OSError as exc:
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc
        try:
            lock_info = os.fstat(lock_fd)
            if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1:
                raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def _read_state_unlocked(self) -> dict[str, int]:
        if self.ledger_path.is_symlink() or self.marker_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        ledger_exists = self.ledger_path.exists()
        marker_exists = self.marker_path.exists()
        if not ledger_exists and not marker_exists:
            return {
                "queries_consumed": 0,
                "model_loads_consumed": 0,
                "sessions_opened": 0,
            }
        if ledger_exists != marker_exists:
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        try:
            raw = _read_pinned_regular_file(
                str(self.ledger_path), max_bytes=16_384, code="ACTUAL_PILOT_OPEN_QUERY_LEDGER",
            )
            marker_raw = _read_pinned_regular_file(
                str(self.marker_path), max_bytes=4_096, code="ACTUAL_PILOT_OPEN_QUERY_LEDGER",
            )
        except ValueError as exc:
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc
        try:
            doc = json.loads(
                raw.decode("utf-8", "strict"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
            marker_doc = json.loads(
                marker_raw.decode("utf-8", "strict"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED") from exc
        if (
            type(marker_doc) is not dict
            or set(marker_doc) != self._MARKER_FIELDS
            or marker_doc["schema_id"] != _OPEN_QUERY_MARKER_SCHEMA_ID
            or marker_doc["binding_sha256"] != self.binding_sha256
            or marker_doc["ledger_sha256"] != hashlib.sha256(raw).hexdigest()
        ):
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        if (
            type(doc) is not dict
            or set(doc) != self._LEDGER_FIELDS
            or doc["schema_id"] != _OPEN_QUERY_LEDGER_SCHEMA_ID
            or doc["policy_id"] != self.policy_id
            or doc["retrieval_authority_id"] != self.retrieval_authority_id
            or doc["generation_id"] != self.generation_id
            or doc["binding_sha256"] != self.binding_sha256
            or type(doc["queries_consumed"]) is not int
            or doc["queries_consumed"] < 0
            or type(doc["model_loads_consumed"]) is not int
            or doc["model_loads_consumed"] < 0
            or type(doc["sessions_opened"]) is not int
            or doc["sessions_opened"] < 0
            or type(doc["max_queries"]) is not int
            or doc["max_queries"] <= 0
            or type(doc["max_campaign_model_loads"]) is not int
            or doc["max_campaign_model_loads"] <= 0
        ):
            raise ValueError("ACTUAL_PILOT_OPEN_QUERY_LEDGER_CORRUPTED")
        return {
            "queries_consumed": doc["queries_consumed"],
            "model_loads_consumed": doc["model_loads_consumed"],
            "sessions_opened": doc["sessions_opened"],
        }

    def _write_state_unlocked(
        self,
        *,
        queries_consumed: int,
        model_loads_consumed: int,
        sessions_opened: int,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> None:
        ledger_payload = json.dumps(
            {
                "schema_id": _OPEN_QUERY_LEDGER_SCHEMA_ID,
                "policy_id": self.policy_id,
                "retrieval_authority_id": self.retrieval_authority_id,
                "generation_id": self.generation_id,
                "binding_sha256": self.binding_sha256,
                "queries_consumed": queries_consumed,
                "model_loads_consumed": model_loads_consumed,
                "sessions_opened": sessions_opened,
                "max_queries": max_queries,
                "max_campaign_model_loads": max_campaign_model_loads,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii") + b"\n"
        marker_payload = json.dumps(
            {
                "schema_id": _OPEN_QUERY_MARKER_SCHEMA_ID,
                "binding_sha256": self.binding_sha256,
                "ledger_sha256": hashlib.sha256(ledger_payload).hexdigest(),
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii") + b"\n"
        _atomic_write_nofollow_0600(self.state_root, self.ledger_path, ledger_payload)
        _atomic_write_nofollow_0600(self.state_root, self.marker_path, marker_payload)

    def record_session_opened(
        self,
        *,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> dict[str, int]:
        if (
            type(max_queries) is not int
            or max_queries <= 0
            or type(max_campaign_model_loads) is not int
            or max_campaign_model_loads <= 0
        ):
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        with self._locked():
            state = self._read_state_unlocked()
            if (
                state["model_loads_consumed"] >= max_campaign_model_loads
                or state["sessions_opened"] >= max_campaign_model_loads
            ):
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_sessions = state["sessions_opened"] + 1
            self._write_state_unlocked(
                queries_consumed=state["queries_consumed"],
                model_loads_consumed=state["model_loads_consumed"],
                sessions_opened=next_sessions,
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return {
                "queries_consumed": state["queries_consumed"],
                "model_loads_consumed": state["model_loads_consumed"],
                "sessions_opened": next_sessions,
            }

    def reserve_model_load(
        self,
        *,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> int:
        if (
            type(max_queries) is not int
            or max_queries <= 0
            or type(max_campaign_model_loads) is not int
            or max_campaign_model_loads <= 0
        ):
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        with self._locked():
            state = self._read_state_unlocked()
            if state["model_loads_consumed"] >= max_campaign_model_loads:
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_loads = state["model_loads_consumed"] + 1
            self._write_state_unlocked(
                queries_consumed=state["queries_consumed"],
                model_loads_consumed=next_loads,
                sessions_opened=max(state["sessions_opened"], next_loads),
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return next_loads

    def reserve_query_and_optional_model_load(
        self,
        *,
        need_model_load: bool,
        max_queries: int,
        max_campaign_model_loads: int,
    ) -> int:
        """Atomically enforce & reserve query budget before/with any campaign model load."""
        if (
            type(need_model_load) is not bool
            or type(max_queries) is not int
            or max_queries <= 0
            or type(max_campaign_model_loads) is not int
            or max_campaign_model_loads <= 0
        ):
            raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_INVALID")
        with self._locked():
            state = self._read_state_unlocked()
            if state["queries_consumed"] >= max_queries:
                raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
            if need_model_load and state["model_loads_consumed"] >= max_campaign_model_loads:
                raise ValueError("ACTUAL_PILOT_MODEL_LOAD_BUDGET_EXHAUSTED")
            next_used = state["queries_consumed"] + 1
            next_loads = state["model_loads_consumed"] + (1 if need_model_load else 0)
            next_sessions = max(state["sessions_opened"], next_loads)
            self._write_state_unlocked(
                queries_consumed=next_used,
                model_loads_consumed=next_loads,
                sessions_opened=next_sessions,
                max_queries=max_queries,
                max_campaign_model_loads=max_campaign_model_loads,
            )
            return next_used


def _compute_open_query_budgets(
    config: ActualPilotRetrievalConfig,
    *,
    authority_max_queries: int,
    local_policy: object,
) -> tuple[int, int]:
    """Compute effective (max_queries, max_campaign_model_loads) bounded by config/authority/policy."""
    effective_max_queries = min(
        config.max_queries,
        authority_max_queries,
        local_policy.payload["attempt_budget"]["max_queries"],
    )
    if type(effective_max_queries) is not int or effective_max_queries <= 0:
        raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
    campaign_load_candidates = [
        config.max_campaign_model_loads,
        effective_max_queries,
        HARD_MAX_CAMPAIGN_MODEL_LOADS,
    ]
    policy_max_attempts = local_policy.payload["attempt_budget"].get("max_attempts")
    if type(policy_max_attempts) is int and policy_max_attempts > 0:
        campaign_load_candidates.append(policy_max_attempts)
    return effective_max_queries, min(campaign_load_candidates)


def _callable_accepts_kwarg(fn: Callable[..., Any], kwarg_name: str) -> bool:
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD:
            return True
        if param.name == kwarg_name and param.kind in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        ):
            return True
    return False


def _validate_open_query_input(query: object, *, max_query_chars: int) -> str:
    """Validate bounded multilingual natural-language query text and return UTF-8 SHA-256."""
    if type(query) is not str:
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    try:
        encoded = query.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID") from exc
    if not query.strip():
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    for ch in query:
        code_point = ord(ch)
        if code_point == 0 or code_point == 0x7F or (code_point < 0x20 and ch not in ("\t", "\n", "\r")):
            raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    if len(query) > max_query_chars or len(encoded) > max_query_chars * 4:
        raise ValueError("ACTUAL_PILOT_QUERY_TOO_LONG")
    return hashlib.sha256(encoded).hexdigest()


def _validate_retrieval_authority_query_scope(
    config: ActualPilotRetrievalConfig,
    payload: Mapping[str, Any],
    run_budget: object | None = None,
) -> tuple[str | None, int | None]:
    """Validate closed retrieval-authority queries block against config.query_scope_mode."""
    queries = payload.get("queries")
    if not isinstance(queries, Mapping):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    if config.query_scope_mode == "OPEN_QUERY":
        if config.authority_mode != "LOCAL_POLICY":
            raise ValueError("OPEN_QUERY_REQUIRES_LOCAL_POLICY")
        if (
            set(queries) != {"mode", "max_query_chars"}
            or queries.get("mode") != "OPEN_QUERY_LOCAL_POLICY"
            or type(queries.get("max_query_chars")) is not int
            or not 1 <= queries["max_query_chars"] <= HARD_MAX_OPEN_QUERY_CHARS
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        if run_budget is not None:
            if (
                getattr(run_budget, "allow_open_queries", False) is not True
                or getattr(run_budget, "query_sha256", None) is not None
            ):
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        return None, min(config.max_query_chars, queries["max_query_chars"])
    if queries.get("mode") == "OPEN_QUERY_LOCAL_POLICY":
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    expected_query = queries.get("query_sha256")
    if type(expected_query) is not str or _HEX64.fullmatch(expected_query) is None:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    if run_budget is not None and getattr(run_budget, "allow_open_queries", False) is not False:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    return expected_query, None


def _parse_utc_timestamp(value: object, *, code: str) -> datetime:
    if type(value) is not str or _ISO_UTC.fullmatch(value) is None:
        raise ValueError(code)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(code) from exc


def _validate_live_operational_status(
    status: object,
    *,
    expected_release_sha256: str,
    expected_attempt_id: str,
    now_utc: datetime | None = None,
) -> None:
    """Enforce pilot_operational_status validity, freshness, and active state."""
    from .pilot_operational_status import VerifiedOperationalStatus

    if type(status) is not VerifiedOperationalStatus:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if status.test_only is not False:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if status.status != "ACTIVE":
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_REVOKED")
    if status.release_sha256 != expected_release_sha256 or status.attempt_id != expected_attempt_id:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_MISMATCH")
    now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    issued = _parse_utc_timestamp(status.issued_at, code="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    expires = _parse_utc_timestamp(status.expires_at, code="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if expires <= issued or expires - issued > timedelta(minutes=15):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if issued > now + timedelta(seconds=60):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if now - issued > timedelta(minutes=5):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED")
    if expires <= now:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED")


def _measure_temp_dir_bytes(temp_dir: Path) -> int:
    """Measure regular-file bytes under temp_dir safely without following symlinks."""
    if not temp_dir.exists() or temp_dir.is_symlink():
        return 0
    total = 0
    for root, _dirs, files in os.walk(temp_dir, followlinks=False):
        for name in files:
            try:
                info = os.lstat(os.path.join(root, name))
                if stat.S_ISREG(info.st_mode):
                    total += int(info.st_size)
            except OSError:
                continue
    return total


def _measure_standalone_session_telemetry(
    started_monotonic: float,
    text_query_inputs: int,
    *,
    temp_root: Path | None = None,
) -> object:
    """Measure real local process/session telemetry without importing torch."""
    from .pilot_retrieval import StandaloneRetrievalSessionTelemetry

    elapsed_seconds = max(0.0, time.monotonic() - started_monotonic)
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = int(usage) if sys.platform == "darwin" else int(usage) * 1024
    temp_dir = Path(temp_root) if temp_root is not None else Path(tempfile.gettempdir())
    temp_bytes = _measure_temp_dir_bytes(temp_dir)
    mps_driver_bytes = 0
    torch_mod = sys.modules.get("torch")
    if torch_mod is not None:
        backends = getattr(torch_mod, "backends", None)
        mps_backend = getattr(backends, "mps", None)
        mps_mod = getattr(torch_mod, "mps", None)
        if (
            mps_backend is not None
            and callable(getattr(mps_backend, "is_available", None))
            and mps_backend.is_available()
            and mps_mod is not None
            and callable(getattr(mps_mod, "driver_allocated_memory", None))
        ):
            mps_driver_bytes = int(mps_mod.driver_allocated_memory())
    return StandaloneRetrievalSessionTelemetry(
        model_loads=1,
        video_inputs=0,
        image_inputs=0,
        text_query_inputs=text_query_inputs,
        is_test_double=False,
        terminal_stopped=False,
        elapsed_seconds=elapsed_seconds,
        peak_rss_bytes=peak_rss_bytes,
        mps_driver_bytes=mps_driver_bytes,
        temp_bytes=temp_bytes,
    )


def _verify_real_eg2_runtime_provenance(runtime: object) -> None:
    """Fail closed if runtime is missing, synthetic, fake, or a test double."""
    from .local_semantic import CheckedRealEG2Runtime
    from .pilot_runtime import PilotRuntime

    if type(runtime) is not PilotRuntime:
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")
    point_rt = getattr(runtime, "point_runtime", None)
    video_rt = getattr(runtime, "video_runtime", None)
    if (
        type(point_rt) is not CheckedRealEG2Runtime
        or type(video_rt) is not CheckedRealEG2Runtime
        or getattr(point_rt, "is_test_double", True) is not False
        or getattr(video_rt, "is_test_double", True) is not False
        or getattr(point_rt, "fake", False) is True
        or getattr(video_rt, "fake", False) is True
    ):
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")


def _verify_standalone_text_runtime_provenance(text_runtime: object) -> None:
    """Fail closed if standalone text runtime is missing, synthetic, fake, or a test double."""
    from .local_semantic import CheckedRealEG2Runtime

    if (
        type(text_runtime) is not CheckedRealEG2Runtime
        or getattr(text_runtime, "is_test_double", True) is not False
        or getattr(text_runtime, "fake", False) is True
    ):
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")


def _reservation_snapshot_from_authority(authority: object) -> dict[str, object]:
    release = getattr(authority, "operational_release", None)
    payload = getattr(release, "payload", None)
    if release is None or not isinstance(payload, Mapping):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_RELEASE_REQUIRED")
    return {
        "release_sha256": release.digest,
        "attempt_id": payload.get("attempt_id"),
        "workload_sha256": payload.get("workload_sha256"),
        "reservation_id": payload.get("reservation_id"),
        "evidence_namespace": payload.get("evidence_namespace"),
        "execution_identity_sha256": payload.get("execution_identity_sha256"),
        "runtime_representation_identity_sha256": payload.get(
            "runtime_representation_identity_sha256"
        ),
        "build_authority_sha256": payload.get("build_authority_sha256"),
    }


def _worker_is_alive(worker: object) -> bool:
    poll = getattr(worker, "poll", None)
    if callable(poll):
        return poll() is None
    is_alive = getattr(worker, "is_alive", None)
    if callable(is_alive):
        return bool(is_alive())
    return False


def _terminate_worker_fail_closed(worker: object, *, grace_seconds: float) -> bool:
    """Attempt clean shutdown then forceful kill; return True iff worker exited."""
    if not _worker_is_alive(worker):
        return True
    for action_name in ("close", "terminate"):
        action = getattr(worker, action_name, None)
        if callable(action):
            try:
                action()
            except Exception:
                pass
            break
    wait = getattr(worker, "wait", None)
    if callable(wait):
        try:
            wait(timeout=grace_seconds)
        except Exception:
            pass
    if not _worker_is_alive(worker):
        return True
    kill = getattr(worker, "kill", None)
    if callable(kill):
        try:
            kill()
        except Exception:
            pass
    if callable(wait):
        try:
            wait(timeout=grace_seconds)
        except Exception:
            pass
    return not _worker_is_alive(worker)


def serialize_actual_pilot_retrieval_result(
    result: object,
    *,
    admission_receipt_sha256: str,
    operational_release_sha256: str | None,
    runtime: object,
    authority_mode: str = "HARDWARE_SE",
    local_policy_sha256: str | None = None,
    query_scope_mode: str = "FIXED_QUERY",
) -> dict[str, Any]:
    """Serialize one verified actual-pilot retrieval result for Bridge & MCP parity."""
    from .local_semantic import CheckedRealEG2Runtime
    from .pilot_retrieval import PilotRetrievalResult

    if type(runtime) is CheckedRealEG2Runtime:
        _verify_standalone_text_runtime_provenance(runtime)
    else:
        _verify_real_eg2_runtime_provenance(runtime)
    if type(result) is not PilotRetrievalResult:
        raise ValueError("ACTUAL_PILOT_RESULT_INVALID")

    hits_payload: list[dict[str, Any]] = []
    for hit in result.hits:
        if (
            type(hit.rank) is not int
            or hit.rank < 1
            or type(hit.stream_index) is not int
            or hit.stream_index < 0
            or type(hit.start_pts) is not int
            or type(hit.end_pts_exclusive) is not int
            or hit.end_pts_exclusive <= hit.start_pts
            or type(hit.timebase_num) is not int
            or hit.timebase_num <= 0
            or type(hit.timebase_den) is not int
            or hit.timebase_den <= 0
            or not isinstance(hit.score, (int, float))
            or isinstance(hit.score, bool)
            or not math.isfinite(float(hit.score))
            or hit.evidence_class not in _APPROVED_EVIDENCE_CLASSES
        ):
            raise ValueError("ACTUAL_PILOT_HIT_PROVENANCE_INVALID")
        bindings = [
            {
                "occurrence_id": binding.occurrence_id,
                "source_revision_id": binding.source_revision_id,
                "authorization_ref": binding.authorization_ref,
                "temporal_binding_sha256": binding.temporal_binding_sha256,
            }
            for binding in hit.occurrence_bindings
        ]
        hits_payload.append({
            "rank": hit.rank,
            "score": float(hit.score),
            "window_fingerprint": hit.window_fingerprint,
            "source_sha256": hit.source_sha256,
            "occurrence_bindings": bindings,
            "stream_index": hit.stream_index,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
            "evidence_class": hit.evidence_class,
        })

    is_open_query = authority_mode == "LOCAL_POLICY" and query_scope_mode == "OPEN_QUERY"
    limitation_marker = OPEN_QUERY_LOCAL_POLICY_MARKER if is_open_query else DISCOVERY_LIMITATION_MARKER

    receipt: dict[str, Any] = {
        "authority_id": result.run_id,
        "authority_sha256": result.authority_sha256,
        "admission_receipt_sha256": admission_receipt_sha256,
        "query_sha256": result.query_sha256,
        "operational_release_sha256": operational_release_sha256,
        "limitation_marker": limitation_marker,
    }
    if authority_mode == "LOCAL_POLICY":
        receipt["authority_mode"] = "LOCAL_POLICY"
        receipt["local_policy_sha256"] = local_policy_sha256
        if is_open_query:
            receipt["query_scope_mode"] = "OPEN_QUERY"
    return {
        "status": "OK" if hits_payload else "NO_MATCH",
        "generation_id": result.generation_id,
        "revision_id": result.revision_id,
        "video_space_id": result.video_space_id,
        "profile_fingerprint": result.profile_fingerprint,
        "hits": hits_payload,
        "authority_receipt": receipt,
        "limitation_marker": limitation_marker,
        "runtime_mode": "REAL_EG2",
    }


class ActualPilotRetrievalSession:
    """Authorized, fail-closed read-only actual-pilot retrieval session."""

    def __init__(
        self,
        *,
        config: object,
        retrieval_authority: object | None,
        admission_trust: object | None,
        runtime: object | None = None,
        historical_build_evidence: object | None = None,
        text_runtime_loader: Callable[[], object] | None = None,
        telemetry_sampler: Callable[[int], object] | None = None,
        operational_status_checker: Callable[[], object] | None = None,
        reservation_snapshot: Mapping[str, object] | None = None,
        worker_handles: Sequence[object] = (),
        worker_termination_grace_seconds: float = 0.5,
        now_provider: Callable[[], datetime] | None = None,
        monotonic_provider: Callable[[], float] | None = None,
        env_provider: Callable[[], Mapping[str, str]] | None = None,
        snapshot_authenticator: Callable[..., Any] | None = None,
        window_retriever: Callable[..., Any] | None = None,
        reservation_consumer: Callable[..., bool] | None = None,
        local_policy: object | None = None,
        emergency_stop_monitor: object | None = None,
    ) -> None:
        from .personal_local_retrieval import (
            PersonalLocalAdmissionTrustExpectation, PersonalLocalRetrievalAuthority,
            PersonalLocalRetrievalConfig,
        )

        is_personal_local = type(config) is PersonalLocalRetrievalConfig
        if type(config) is not ActualPilotRetrievalConfig and not is_personal_local:
            raise TypeError("ACTUAL_PILOT_RETRIEVAL_CONFIG_REQUIRED")
        if runtime is not None and text_runtime_loader is not None:
            raise ValueError("ACTUAL_PILOT_RUNTIME_MODE_AMBIGUOUS")
        self._config = config
        self._personal_local_mode = is_personal_local
        if is_personal_local:
            if (type(retrieval_authority) is not PersonalLocalRetrievalAuthority
                    or type(admission_trust) is not PersonalLocalAdmissionTrustExpectation
                    or retrieval_authority.mode != "PERSONAL_LOCAL"):
                raise ValueError("PERSONAL_LOCAL_SESSION_CAPABILITIES_REQUIRED")
        self._retrieval_authority = retrieval_authority
        self._admission_trust = admission_trust
        self._runtime = runtime
        self._standalone_mode = text_runtime_loader is not None
        self._historical_build_evidence = historical_build_evidence
        self._text_runtime_loader = text_runtime_loader
        self._loaded_text_runtime: object | None = None
        self._standalone_text_query_inputs = 0
        self._telemetry_sampler = telemetry_sampler
        self._operational_status_checker = operational_status_checker
        self._reservation_snapshot = (
            dict(reservation_snapshot) if reservation_snapshot is not None else None
        )
        self._workers: list[object] = list(worker_handles)
        self._worker_grace = float(worker_termination_grace_seconds)
        self._now_provider = now_provider or (lambda: datetime.now(timezone.utc))
        self._monotonic_provider = monotonic_provider or time.monotonic
        self._env_provider = env_provider
        self._snapshot_authenticator = snapshot_authenticator
        self._window_retriever = window_retriever
        self._reservation_consumer = reservation_consumer
        # Always bind to the single common trusted global MPS lock namespace;
        # client-supplied config.mps_lock_path can NEVER bypass global serialization.
        self._mps_lock = GlobalMPSConcurrencyLock(resolve_trusted_global_mps_lock_path())
        self._resident_mps_lock_fd: int | None = None
        self._session_start_monotonic = self._monotonic_provider()
        self._session_lock = threading.Lock()
        self._query_execution_lock = threading.Lock()
        self._query_execution_owner: int | None = None
        self._reservation_consumed = False
        self._closed = False
        self._cancelled = False
        self._cancel_audited = False
        self._close_audited = False
        self._cached_local_policy = local_policy
        self._personal_stop_monitor = None
        self._personal_stop_event: threading.Event | None = None
        self._personal_stop_thread: threading.Thread | None = None
        if is_personal_local:
            from .local_policy_authority import EmergencyStopMonitor

            self._personal_stop_monitor = emergency_stop_monitor or EmergencyStopMonitor.for_personal_local()
            self._personal_stop_monitor.check()
            self._personal_stop_event = threading.Event()
            self._personal_stop_thread = threading.Thread(
                target=self._watch_personal_emergency_stop,
                name="vip-personal-emergency-stop-watcher",
                daemon=True,
            )
            self._personal_stop_thread.start()

    def _watch_personal_emergency_stop(self) -> None:
        event = self._personal_stop_event
        if event is None:
            return
        while not event.wait(0.05):
            try:
                self._personal_stop_monitor.check()
            except ValueError:
                with self._session_lock:
                    self._cancelled = True
                    active_runtime = self._loaded_text_runtime
                self._abort_active_runtime_best_effort(active_runtime)
                survivors = self._terminate_tracked_workers()
                if not survivors:
                    self._release_resident_after_active_execution()
                return

    def _stop_personal_emergency_stop_monitor(self) -> None:
        event = self._personal_stop_event
        thread = self._personal_stop_thread
        if event is not None:
            event.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.0)

    @property
    def config(self) -> object:
        return self._config

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def _is_open_query_mode(self) -> bool:
        return (
            not self._personal_local_mode
            and
            self._config.authority_mode == "LOCAL_POLICY"
            and self._config.query_scope_mode == "OPEN_QUERY"
        )

    def _search_personal_local(self, query: str, *, top_k: int) -> dict[str, Any]:
        from .personal_local_retrieval import (
            PersonalLocalRetrievalConfig, PersonalLocalRetrievalResult,
            PersonalLocalRetrievalAuthority,
        )
        from .pilot_retrieval import (
            authenticate_personal_local_video_snapshot,
            retrieve_personal_local_video_windows,
        )

        cfg = self._config
        authority = self._retrieval_authority
        if type(cfg) is not PersonalLocalRetrievalConfig or type(authority) is not PersonalLocalRetrievalAuthority:
            raise ValueError("PERSONAL_LOCAL_SESSION_CONFIGURATION_REQUIRED")
        self._check_not_closed_or_cancelled()
        if type(top_k) is not int or not 1 <= top_k <= MAX_OPEN_QUERY_TOP_K:
            raise ValueError("PERSONAL_LOCAL_TOP_K_INVALID")
        if type(query) is not str or not query.strip() or len(query) > cfg.max_query_chars:
            raise ValueError("PERSONAL_LOCAL_QUERY_INVALID")
        self._personal_stop_monitor.check()
        if self._standalone_mode:
            _require_offline_containment(self._env_provider() if self._env_provider is not None else None)

        def execute() -> tuple[PersonalLocalRetrievalResult, object]:
            self._check_not_closed_or_cancelled()
            authenticated = (self._snapshot_authenticator or authenticate_personal_local_video_snapshot)(
                cfg.index_root, authority, self._admission_trust,
            )
            if self._standalone_mode:
                if self._loaded_text_runtime is None:
                    runtime = self._text_runtime_loader()
                    try:
                        self._personal_stop_monitor.check()
                    except ValueError:
                        self._abort_active_runtime_best_effort(runtime)
                        raise
                    if self._cancelled:
                        self._abort_active_runtime_best_effort(runtime)
                        raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                    _verify_standalone_text_runtime_provenance(runtime)
                    self._loaded_text_runtime = runtime
                active_runtime = self._loaded_text_runtime
            else:
                active_runtime = self._runtime
            _verify_standalone_text_runtime_provenance(active_runtime)
            telemetry_before = (
                self._telemetry_sampler(self._standalone_text_query_inputs)
                if self._telemetry_sampler is not None
                else _measure_standalone_session_telemetry(
                    self._session_start_monotonic, self._standalone_text_query_inputs,
                )
            )
            result = (self._window_retriever or retrieve_personal_local_video_windows)(
                authenticated, active_runtime, query, authority, top_k=top_k,
            )
            self._personal_stop_monitor.check()
            if type(result) is not PersonalLocalRetrievalResult:
                raise ValueError("PERSONAL_LOCAL_RESULT_INVALID")
            worker_telemetry = None
            if self._standalone_mode:
                encoder = getattr(active_runtime, "text_encoder", None)
                worker = getattr(encoder, "__self__", None)
                from .personal_local_model_worker import PersonalLocalModelWorker
                if isinstance(worker, PersonalLocalModelWorker):
                    worker_telemetry = worker.last_telemetry
                    if type(worker_telemetry) is not dict:
                        raise ValueError("PERSONAL_LOCAL_WORKER_TELEMETRY_INVALID")
            telemetry_after = (
                self._telemetry_sampler(self._standalone_text_query_inputs + 1)
                if self._telemetry_sampler is not None
                else _measure_standalone_session_telemetry(
                    self._session_start_monotonic, self._standalone_text_query_inputs + 1,
                )
            )
            elapsed = getattr(telemetry_after, "elapsed_seconds", 0) - getattr(
                telemetry_before, "elapsed_seconds", 0
            )
            if (getattr(telemetry_after, "model_loads", None) != 1
                    or getattr(telemetry_after, "video_inputs", None) != 0
                    or getattr(telemetry_after, "image_inputs", None) != 0
                    or getattr(telemetry_after, "is_test_double", True) is not False
                    or getattr(telemetry_after, "terminal_stopped", True) is not False
                    or type(elapsed) not in (int, float) or not math.isfinite(elapsed)
                    or elapsed < 0 or elapsed > PERSONAL_LOCAL_MAX_QUERY_SECONDS
                    or getattr(telemetry_after, "peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1)
                    > PERSONAL_LOCAL_MAX_RSS_BYTES
                    or getattr(telemetry_after, "mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1)
                    > PERSONAL_LOCAL_MAX_MPS_BYTES
                    or (worker_telemetry is not None
                        and (worker_telemetry.get("peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1)
                             > PERSONAL_LOCAL_MAX_RSS_BYTES
                             or worker_telemetry.get("mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1)
                             > PERSONAL_LOCAL_MAX_MPS_BYTES))
                    or getattr(telemetry_after, "temp_bytes", PERSONAL_LOCAL_MAX_TEMP_BYTES + 1)
                    > PERSONAL_LOCAL_MAX_TEMP_BYTES):
                raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")
            if self._standalone_mode:
                self._standalone_text_query_inputs += 1
            return result, active_runtime

        try:
            with self._query_execution_lock:
                self._query_execution_owner = threading.get_ident()
                try:
                    if self._standalone_mode and self._resident_mps_lock_fd is None:
                        self._resident_mps_lock_fd = self._mps_lock.acquire_nonblocking_fd()
                    if self._standalone_mode:
                        result, active_runtime = execute()
                    else:
                        with self._mps_lock.acquire():
                            result, active_runtime = execute()
                    self._check_not_closed_or_cancelled()
                finally:
                    self._query_execution_owner = None
        except BaseException:
            if self._personal_local_mode:
                if self._standalone_mode and self._workers:
                    with self._session_lock:
                        self._cancelled = True
                self._abort_active_runtime_best_effort(self._loaded_text_runtime)
            survivors = self._terminate_tracked_workers()
            if not survivors:
                self._release_resident_lock_and_runtime()
            raise
        receipt = {
            "runtime_mode": "PERSONAL_LOCAL",
            "admission_receipt_sha256": cfg.admission_receipt_sha256,
            "query_sha256": result.query_sha256,
        }
        hits: list[dict[str, Any]] = []
        for hit in result.hits:
            hits.append({
                "rank": hit.rank, "score": float(hit.score),
                "window_fingerprint": hit.window_fingerprint,
                "source_sha256": hit.source_sha256,
                "occurrence_bindings": [{
                    "occurrence_id": b.occurrence_id,
                    "source_revision_id": b.source_revision_id,
                    "authorization_ref": b.authorization_ref,
                    "temporal_binding_sha256": b.temporal_binding_sha256,
                } for b in hit.occurrence_bindings],
                "stream_index": hit.stream_index, "start_pts": hit.start_pts,
                "end_pts_exclusive": hit.end_pts_exclusive,
                "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
                "evidence_class": hit.evidence_class,
            })
        return {
            "status": "OK" if hits else "NO_MATCH", "generation_id": result.generation_id,
            "revision_id": result.revision_id, "video_space_id": result.video_space_id,
            "profile_fingerprint": result.profile_fingerprint, "hits": hits,
            "runtime_mode": "PERSONAL_LOCAL", "authority_receipt": receipt,
        }

    def __enter__(self) -> ActualPilotRetrievalSession:
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()

    def __del__(self) -> None:
        fd = getattr(self, "_resident_mps_lock_fd", None)
        if fd is not None:
            self._resident_mps_lock_fd = None
            self._loaded_text_runtime = None
            try:
                GlobalMPSConcurrencyLock.release_fd(fd)
            except Exception:
                pass

    def _release_resident_lock_and_runtime(self) -> None:
        """Deterministically unload resident text runtime and release the global MPS lock."""
        with self._session_lock:
            self._loaded_text_runtime = None
            fd = self._resident_mps_lock_fd
            self._resident_mps_lock_fd = None
        if fd is not None:
            try:
                GlobalMPSConcurrencyLock.release_fd(fd)
            except Exception:
                pass

    def _terminate_tracked_workers(self) -> list[object]:
        with self._session_lock:
            workers = list(self._workers)
        survivors: list[object] = []
        for worker in workers:
            exited = _terminate_worker_fail_closed(worker, grace_seconds=self._worker_grace)
            if not exited:
                survivors.append(worker)
        return survivors

    def register_worker(self, worker: object) -> None:
        """Track a spawned model/helper worker for guaranteed teardown on close()."""
        with self._session_lock:
            if self._closed or self._cancelled:
                _terminate_worker_fail_closed(worker, grace_seconds=self._worker_grace)
                raise RuntimeError(
                    "ACTUAL_PILOT_SESSION_CANCELLED" if self._cancelled else "ACTUAL_PILOT_SESSION_CLOSED"
                )
            self._workers.append(worker)

    def surviving_workers(self) -> tuple[object, ...]:
        """Return any tracked worker handles that are still alive."""
        with self._session_lock:
            return tuple(worker for worker in self._workers if _worker_is_alive(worker))

    def _abort_active_runtime_best_effort(self, runtime: object | None) -> None:
        if runtime is None:
            return
        for hook_name in ("cancel", "abort", "close"):
            hook = getattr(runtime, hook_name, None)
            if callable(hook):
                try:
                    hook()
                except Exception:
                    pass
                break

    def _release_resident_after_active_execution(self) -> None:
        """Release resident runtime and MPS lock ONLY after active MPS execution has exited."""
        if self._query_execution_owner == threading.get_ident():
            # Re-entrant call from inside search() on the same thread; the enclosing
            # search() exit will release the resident lock once embed_texts() returns.
            return
        with self._query_execution_lock:
            self._release_resident_lock_and_runtime()

    def cancel(self, reason: str = "CANCELLED_BY_CALLER") -> None:
        """Cancel this session, wait for active MPS execution to exit, tear down, and audit once."""
        safe_reason = reason if (type(reason) is str and _SAFE_CODE.fullmatch(reason)) else "CANCELLED_BY_CALLER"
        with self._session_lock:
            self._cancelled = True
            active_runtime = self._loaded_text_runtime
            cached_policy = self._cached_local_policy
            should_audit = self._is_open_query_mode() and not self._cancel_audited and cached_policy is not None
            if should_audit:
                self._cancel_audited = True
        if self._personal_local_mode:
            self._stop_personal_emergency_stop_monitor()
        authority = self._retrieval_authority
        run_budget = getattr(authority, "run_budget", None)
        if run_budget is not None and callable(getattr(run_budget, "terminate", None)):
            try:
                run_budget.terminate("SESSION_CANCELLED")
            except Exception:
                pass
        self._abort_active_runtime_best_effort(active_runtime)
        # Never release the global MPS lock while another thread is still inside embed_texts().
        if should_audit:
            try:
                from .local_policy_authority import append_local_policy_audit_entry

                append_local_policy_audit_entry(
                    cached_policy,
                    event_type="RETRIEVAL_SESSION_CANCELLED",
                    operation="RETRIEVAL",
                    outcome="CANCELLED",
                    details={
                        "reason": safe_reason,
                        "generation_id": self._config.generation_id,
                        "revision_id": self._config.revision_id,
                    },
                    now_utc=self._now_provider(),
                )
            except Exception:
                pass
        survivors = self._terminate_tracked_workers()
        if survivors:
            raise RuntimeError("ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED")
        self._release_resident_after_active_execution()

    def close(self) -> None:
        """Shut down session, wait for active MPS execution, terminate workers, and release MPS lock."""
        with self._session_lock:
            self._closed = True
            active_runtime = self._loaded_text_runtime
            workers = list(self._workers)
            cached_policy = self._cached_local_policy
            should_audit = self._is_open_query_mode() and not self._close_audited and cached_policy is not None
            if should_audit:
                self._close_audited = True
        if self._personal_local_mode:
            self._stop_personal_emergency_stop_monitor()
        survivors: list[object] = []
        for worker in workers:
            exited = _terminate_worker_fail_closed(worker, grace_seconds=self._worker_grace)
            if not exited:
                survivors.append(worker)
        self._abort_active_runtime_best_effort(active_runtime)
        if survivors:
            raise RuntimeError("ACTUAL_PILOT_SURVIVING_MODEL_WORKERS_DETECTED")
        # Release the exclusive lane only after every process that may own model
        # resources has been confirmed dead and active parent execution unwound.
        self._release_resident_after_active_execution()
        if should_audit:
            try:
                from .local_policy_authority import append_local_policy_audit_entry

                append_local_policy_audit_entry(
                    cached_policy,
                    event_type="RETRIEVAL_SESSION_CLOSED",
                    operation="RETRIEVAL",
                    outcome="CLOSED",
                    details={
                        "generation_id": self._config.generation_id,
                        "revision_id": self._config.revision_id,
                    },
                    now_utc=self._now_provider(),
                )
            except Exception:
                pass

    def _effective_session_ttl_seconds(
        self,
        *,
        authority_payload: Mapping[str, Any],
        local_policy: object | None,
    ) -> int:
        candidates = [self._config.session_ttl_seconds]
        limits = authority_payload.get("limits")
        if isinstance(limits, Mapping):
            max_runtime = limits.get("max_runtime_seconds")
            if type(max_runtime) is int and max_runtime > 0:
                candidates.append(max_runtime)
        if local_policy is not None:
            ceilings = local_policy.payload.get("resource_ceilings", {})
            max_wall = ceilings.get("max_wall_clock_seconds")
            if type(max_wall) is int and max_wall > 0:
                candidates.append(max_wall)
        return min(candidates)

    def _check_session_ttl(
        self,
        *,
        authority: object,
        authority_payload: Mapping[str, Any],
        local_policy: object | None,
    ) -> None:
        if not self._is_open_query_mode():
            return
        effective_ttl = self._effective_session_ttl_seconds(
            authority_payload=authority_payload,
            local_policy=local_policy,
        )
        elapsed = self._monotonic_provider() - self._session_start_monotonic
        if elapsed >= effective_ttl:
            run_budget = getattr(authority, "run_budget", None)
            if run_budget is not None and callable(getattr(run_budget, "terminate", None)):
                run_budget.terminate("SESSION_TTL_EXPIRED")
            self._release_resident_lock_and_runtime()
            self._terminate_tracked_workers()
            raise ValueError("ACTUAL_PILOT_SESSION_EXPIRED")

    def _check_not_closed_or_cancelled(self) -> None:
        with self._session_lock:
            if self._closed:
                raise ValueError("ACTUAL_PILOT_SESSION_CLOSED")
            if self._cancelled:
                raise ValueError("ACTUAL_PILOT_SESSION_CANCELLED")

    def _invoke_retriever_with_emergency_containment(
        self,
        *,
        retriever: Callable[..., Any],
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        local_policy: object | None,
        authority: object,
        text_runtime: object | None,
    ) -> Any:
        if local_policy is None:
            return retriever(*args, **kwargs)

        from .local_policy_authority import assert_no_emergency_stop

        # Explicit pre-encode EMERGENCY_STOP check outside any generic wrapper.
        try:
            assert_no_emergency_stop(local_policy)
        except ValueError:
            authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            self._release_resident_lock_and_runtime()
            self._terminate_tracked_workers()
            raise

        stop_event = threading.Event()
        emergency_triggered = threading.Event()

        def _watch_emergency_stop() -> None:
            while not stop_event.wait(0.05):
                try:
                    assert_no_emergency_stop(local_policy)
                except ValueError:
                    emergency_triggered.set()
                    try:
                        authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                    except Exception:
                        pass
                    self._terminate_tracked_workers()
                    if text_runtime is not None:
                        for hook_name in ("cancel", "abort", "close"):
                            hook = getattr(text_runtime, hook_name, None)
                            if callable(hook):
                                try:
                                    hook()
                                except Exception:
                                    pass
                                break
                    return

        watcher = threading.Thread(
            target=_watch_emergency_stop,
            name="vip-emergency-stop-watcher",
            daemon=True,
        )
        watcher.start()
        try:
            result = retriever(*args, **kwargs)
        except BaseException as exc:
            stop_event.set()
            watcher.join(timeout=1.0)
            is_emergency = emergency_triggered.is_set() or (
                isinstance(exc, ValueError) and str(exc) == "LOCAL_POLICY_EMERGENCY_STOP_ACTIVE"
            )
            if is_emergency:
                self._release_resident_lock_and_runtime()
                self._terminate_tracked_workers()
                if emergency_triggered.is_set():
                    raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            raise
        finally:
            stop_event.set()
            watcher.join(timeout=1.0)

        if emergency_triggered.is_set():
            self._release_resident_lock_and_runtime()
            self._terminate_tracked_workers()
            raise ValueError("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")

        # Explicit post-encode EMERGENCY_STOP check outside any generic wrapper.
        try:
            assert_no_emergency_stop(local_policy)
        except ValueError:
            authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            self._release_resident_lock_and_runtime()
            self._terminate_tracked_workers()
            raise
        return result

    def search(self, query: str, *, top_k: int = 10) -> dict[str, Any]:
        """Execute one fail-closed actual-pilot retrieval query."""
        if self._personal_local_mode:
            return self._search_personal_local(query, top_k=top_k)
        from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
        from . import pilot_authority
        from .pilot_execution import consume_operational_reservation
        from .pilot_operational_status import load_current_operational_status
        from .pilot_retrieval import (
            authenticate_actual_pilot_video_snapshot,
            retrieve_actual_pilot_video_windows,
            retrieve_actual_pilot_video_windows_standalone,
            verify_historical_build_evidence,
        )

        self._check_not_closed_or_cancelled()

        # Pre-lock validation of top_k and query bounds (before MPS lock, model load, or budget).
        if type(top_k) is not int or not 1 <= top_k <= MAX_OPEN_QUERY_TOP_K:
            raise ValueError("ACTUAL_PILOT_TOP_K_INVALID")
        is_open_query = self._is_open_query_mode()
        if is_open_query:
            query_sha256 = _validate_open_query_input(
                query, max_query_chars=self._config.max_query_chars,
            )
        else:
            if type(query) is not str or not query.strip():
                raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
            try:
                query_sha256 = hashlib.sha256(query.encode("utf-8", "strict")).hexdigest()
            except UnicodeEncodeError as exc:
                raise ValueError("ACTUAL_PILOT_QUERY_INVALID") from exc

        if self._standalone_mode:
            _require_offline_containment(
                self._env_provider() if self._env_provider is not None else None
            )

        authority = self._retrieval_authority
        if (
            type(authority) is not pilot_authority.PilotRetrievalAuthority
            or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
            or authority.test_only
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED")

        admission_trust = self._admission_trust
        if type(admission_trust) is not ActualPilotAdmissionTrustExpectation:
            raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_REQUIRED")

        if not self._standalone_mode:
            runtime = self._runtime
            _verify_real_eg2_runtime_provenance(runtime)

        # Live authority/status revalidation BEFORE EVERY QUERY (and BEFORE any model load).
        # Any failure here when a resident runtime/lock is held must tear down deterministically.
        local_policy = None
        now_utc = self._now_provider()
        try:
            if self._config.authority_mode == "LOCAL_POLICY":
                from .local_policy_authority import (
                    append_local_policy_audit_entry,
                    assert_no_emergency_stop,
                    load_pinned_local_policy_authority,
                    require_local_policy_offline_env,
                    require_local_policy_operation,
                    require_local_policy_resource_and_budget,
                    require_local_policy_workspace,
                )
                local_policy = load_pinned_local_policy_authority(
                    self._config.local_policy_path,
                    self._config.expected_local_policy_sha256,
                    now_utc=now_utc,
                )
                with self._session_lock:
                    self._cached_local_policy = local_policy
                require_local_policy_operation(local_policy, "RETRIEVAL")
                try:
                    assert_no_emergency_stop(local_policy)
                except ValueError:
                    authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                    raise
                require_local_policy_workspace(local_policy, self._config.reservation_dir)
                require_local_policy_offline_env(
                    local_policy,
                    self._env_provider() if self._env_provider is not None else None,
                )
            else:
                status_checker = self._operational_status_checker
                if status_checker is None:
                    def _default_status_checker() -> object:
                        return load_current_operational_status(
                            expected_release_sha256=self._config.expected_operational_release_sha256,
                            expected_attempt_id=self._config.attempt_id,
                        )
                    status_checker = _default_status_checker

                try:
                    current_status = status_checker()
                    _validate_live_operational_status(
                        current_status,
                        expected_release_sha256=self._config.expected_operational_release_sha256,
                        expected_attempt_id=self._config.attempt_id,
                        now_utc=now_utc,
                    )
                except Exception as exc:
                    authority.run_budget.terminate("OPERATIONAL_STATUS_INVALID")
                    code = str(exc).partition(":")[0]
                    if _SAFE_CODE.fullmatch(code) is not None and code.startswith("ACTUAL_PILOT_"):
                        raise ValueError(code) from exc
                    raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID") from exc

            # Exact generation, revision, space, admission, and (same-session) runtime identity checks.
            payload = authority.payload
            try:
                sealed = payload["sealed_index"]
                authority_max_queries = payload["limits"]["max_queries"]
                admission_digest = payload["pilot_admission_receipt_sha256"]
            except (KeyError, TypeError) as exc:
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc

            expected_query_sha256, effective_max_query_chars = _validate_retrieval_authority_query_scope(
                self._config, payload, authority.run_budget,
            )
            if is_open_query and effective_max_query_chars is not None:
                query_sha256 = _validate_open_query_input(
                    query, max_query_chars=effective_max_query_chars,
                )

            # Pre-lock session TTL check for open-query sessions.
            self._check_session_ttl(
                authority=authority,
                authority_payload=payload,
                local_policy=local_policy,
            )

            if (
                sealed.get("generation_id") != self._config.generation_id
                or sealed.get("revision_id") != self._config.revision_id
                or sealed.get("space_id") != self._config.video_space_id
                or admission_digest != self._config.admission_receipt_sha256
            ):
                raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

            if not self._standalone_mode:
                video_profile = self._runtime.video_runtime.profile
                runtime_identity = getattr(video_profile, "runtime_identity", None) or getattr(
                    self._runtime.video_runtime, "runtime_identity", None
                )
                if (
                    getattr(video_profile, "profile_fingerprint", None) != self._config.profile_fingerprint
                    or runtime_identity != self._config.runtime_identity
                ):
                    raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

            # Strict query commitment check for FIXED_QUERY mode.
            if not is_open_query:
                if query_sha256 != expected_query_sha256:
                    raise ValueError("ACTUAL_PILOT_QUERY_NOT_AUTHORIZED")
                if (
                    self._config.allowed_query_sha256s is not None
                    and query_sha256 not in self._config.allowed_query_sha256s
                ):
                    raise ValueError("ACTUAL_PILOT_QUERY_NOT_AUTHORIZED")

            if is_open_query:
                assert local_policy is not None
                effective_max_queries, effective_max_campaign_model_loads = _compute_open_query_budgets(
                    self._config,
                    authority_max_queries=authority_max_queries,
                    local_policy=local_policy,
                )
            else:
                effective_max_queries = min(self._config.max_queries, authority_max_queries)
                if local_policy is not None:
                    effective_max_queries = min(
                        effective_max_queries,
                        local_policy.payload["attempt_budget"]["max_queries"],
                    )
                if type(effective_max_queries) is not int or effective_max_queries <= 0:
                    raise ValueError("ACTUAL_PILOT_QUERY_BUDGET_EXHAUSTED")
                effective_max_campaign_model_loads = min(
                    self._config.max_campaign_model_loads,
                    effective_max_queries,
                    HARD_MAX_CAMPAIGN_MODEL_LOADS,
                )
        except BaseException:
            if self._resident_mps_lock_fd is not None or self._loaded_text_runtime is not None:
                self._terminate_tracked_workers()
                self._release_resident_after_active_execution()
            raise

        authenticator = self._snapshot_authenticator or authenticate_actual_pilot_video_snapshot
        consumer = self._reservation_consumer or consume_operational_reservation

        def _execute_under_mps_lock() -> tuple[Any, object]:
            self._check_not_closed_or_cancelled()
            self._check_session_ttl(
                authority=authority,
                authority_payload=payload,
                local_policy=local_policy,
            )

            # Authenticate exact pilot-admitted snapshot BEFORE consuming reservation or loading model.
            authenticated = authenticator(
                self._config.index_root,
                authority,
                admission_trust,
            )
            snapshot = getattr(authenticated, "snapshot", None)
            if (
                snapshot is None
                or getattr(snapshot, "generation_id", None) != self._config.generation_id
                or getattr(snapshot, "revision_id", None) != self._config.revision_id
                or getattr(snapshot, "video_space_id", None) != self._config.video_space_id
                or getattr(snapshot, "runtime_identity", None) != self._config.profile_fingerprint
            ):
                raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

            if self._standalone_mode:
                # Verify historical BUILD evidence BEFORE loading any text encoder!
                verify_historical_build_evidence(
                    authenticated,
                    authority,
                    historical_build_evidence=self._historical_build_evidence,
                )

            if not is_open_query:
                with self._session_lock:
                    if self._closed:
                        raise ValueError("ACTUAL_PILOT_SESSION_CLOSED")
                    if self._cancelled:
                        raise ValueError("ACTUAL_PILOT_SESSION_CANCELLED")
                    if not self._reservation_consumed:
                        reservation_snapshot = (
                            self._reservation_snapshot
                            if self._reservation_snapshot is not None
                            else _reservation_snapshot_from_authority(authority)
                        )
                        consumed = consumer(
                            reservation_snapshot,
                            reservation_dir=self._config.reservation_dir,
                        )
                        if consumed is not True:
                            raise ValueError("ACTUAL_PILOT_RESERVATION_REPLAY_REFUSED")
                        self._reservation_consumed = True

            # Durable cumulative query (& campaign model-load) budget surviving restarts.
            # Rooted at local_policy.audit_ledger_path.parent (canonical digest-pinned policy
            # state directory, NEVER client-controlled reservation_dir!).
            if is_open_query:
                assert local_policy is not None
                open_query_ledger = _DurableOpenQueryLedger(
                    local_policy.audit_ledger_path.parent,
                    policy_id=local_policy.policy_id,
                    retrieval_authority_id=authority.authority_id,
                    generation_id=self._config.generation_id,
                )
                queries_used = open_query_ledger.reserve_query_and_optional_model_load(
                    need_model_load=bool(self._standalone_mode and self._loaded_text_runtime is None),
                    max_queries=effective_max_queries,
                    max_campaign_model_loads=effective_max_campaign_model_loads,
                )
            else:
                ledger = _DurableQueryBudgetLedger(self._config.reservation_dir, authority.digest)
                queries_used = ledger.reserve_query_unit(max_queries=effective_max_queries)

            if self._standalone_mode:
                self._check_not_closed_or_cancelled()
                # Load and verify standalone text encoder BEFORE storing on self._loaded_text_runtime.
                if self._loaded_text_runtime is None:
                    candidate_runtime = self._text_runtime_loader()
                    _verify_standalone_text_runtime_provenance(candidate_runtime)
                    cand_profile = candidate_runtime.profile
                    cand_rt_id = getattr(cand_profile, "runtime_identity", None) or getattr(
                        candidate_runtime, "runtime_identity", None
                    )
                    if (
                        getattr(cand_profile, "profile_fingerprint", None) != self._config.profile_fingerprint
                        or cand_rt_id != self._config.runtime_identity
                    ):
                        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
                    self._loaded_text_runtime = candidate_runtime
                text_runtime = self._loaded_text_runtime
                _verify_standalone_text_runtime_provenance(text_runtime)
                text_profile = text_runtime.profile
                current_rt_id = getattr(text_profile, "runtime_identity", None) or getattr(
                    text_runtime, "runtime_identity", None
                )
                if (
                    getattr(text_profile, "profile_fingerprint", None) != self._config.profile_fingerprint
                    or current_rt_id != self._config.runtime_identity
                ):
                    raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

                if self._telemetry_sampler is not None:
                    telemetry = self._telemetry_sampler(self._standalone_text_query_inputs)
                else:
                    telemetry = _measure_standalone_session_telemetry(
                        self._session_start_monotonic,
                        self._standalone_text_query_inputs,
                    )

                if local_policy is not None:
                    try:
                        assert_no_emergency_stop(local_policy)
                    except ValueError:
                        authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                        self._release_resident_lock_and_runtime()
                        self._terminate_tracked_workers()
                        raise
                    require_local_policy_resource_and_budget(
                        local_policy,
                        model_loads=telemetry.model_loads,
                        encoded_inputs=telemetry.text_query_inputs + 1,
                        elapsed_seconds=telemetry.elapsed_seconds,
                        peak_rss_bytes=telemetry.peak_rss_bytes,
                        mps_driver_bytes=telemetry.mps_driver_bytes,
                        temp_bytes=telemetry.temp_bytes,
                        queries_used=queries_used,
                    )

                self._check_not_closed_or_cancelled()
                retriever = self._window_retriever or retrieve_actual_pilot_video_windows_standalone
                retriever_kwargs: dict[str, Any] = {
                    "historical_build_evidence": self._historical_build_evidence,
                    "session_telemetry": telemetry,
                    "expected_runtime_identity": self._config.runtime_identity,
                    "top_k": top_k,
                }
                if (
                    retriever is retrieve_actual_pilot_video_windows_standalone
                    or _callable_accepts_kwarg(retriever, "now_utc")
                ):
                    retriever_kwargs["now_utc"] = now_utc
                res = self._invoke_retriever_with_emergency_containment(
                    retriever=retriever,
                    args=(authenticated, text_runtime, query, authority),
                    kwargs=retriever_kwargs,
                    local_policy=local_policy,
                    authority=authority,
                    text_runtime=text_runtime,
                )
                self._standalone_text_query_inputs += 1
                return res, text_runtime

            # Same-session retrieval path preserved 100% intact.
            retriever = self._window_retriever or retrieve_actual_pilot_video_windows
            res = retriever(
                authenticated,
                self._runtime,
                query,
                authority,
                top_k=top_k,
            )
            return res, self._runtime

        if self._standalone_mode:
            with self._query_execution_lock:
                self._query_execution_owner = threading.get_ident()
                try:
                    self._check_not_closed_or_cancelled()
                    if self._resident_mps_lock_fd is None:
                        self._resident_mps_lock_fd = self._mps_lock.acquire_nonblocking_fd()
                    result, active_runtime = _execute_under_mps_lock()
                    # If cancel() or close() was signalled while embed_texts() was active,
                    # tear down deterministically now that MPS execution has exited.
                    self._check_not_closed_or_cancelled()
                except BaseException:
                    self._terminate_tracked_workers()
                    self._release_resident_lock_and_runtime()
                    raise
                finally:
                    self._query_execution_owner = None
                # Keep self._resident_mps_lock_fd HELD across the complete lifetime of
                # self._loaded_text_runtime until close()/cancel()/TTL/EMERGENCY_STOP/failure.
        else:
            with self._mps_lock.acquire():
                result, active_runtime = _execute_under_mps_lock()

        try:
            if (
                result.generation_id != self._config.generation_id
                or result.revision_id != self._config.revision_id
                or result.profile_fingerprint != self._config.profile_fingerprint
                or result.query_sha256 != query_sha256
                or result.authority_sha256 != authority.digest
            ):
                raise ValueError("ACTUAL_PILOT_RESULT_BINDING_MISMATCH")

            serialized = serialize_actual_pilot_retrieval_result(
                result,
                admission_receipt_sha256=self._config.admission_receipt_sha256,
                operational_release_sha256=self._config.expected_operational_release_sha256,
                runtime=active_runtime,
                authority_mode=self._config.authority_mode,
                local_policy_sha256=local_policy.policy_sha256 if local_policy is not None else None,
                query_scope_mode=self._config.query_scope_mode,
            )
        except BaseException:
            if self._resident_mps_lock_fd is not None or self._loaded_text_runtime is not None:
                self._terminate_tracked_workers()
                self._release_resident_after_active_execution()
            raise
        if local_policy is not None:
            append_local_policy_audit_entry(
                local_policy,
                event_type="RETRIEVAL_QUERY",
                operation="RETRIEVAL",
                outcome=serialized["status"],
                details={
                    "generation_id": result.generation_id,
                    "revision_id": result.revision_id,
                    "query_sha256": query_sha256,
                    "hit_count": len(result.hits),
                },
                now_utc=self._now_provider(),
            )
        return serialized


def execute_actual_pilot_video_search(
    session: object,
    *,
    query: str,
    top_k: int = 10,
) -> dict[str, Any]:
    """Execute one authorized actual-pilot search through a verified session."""
    if type(session) is not ActualPilotRetrievalSession:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SESSION_REQUIRED")
    return session.search(query, top_k=top_k)


def build_actual_pilot_video_search_handler(
    session: object,
) -> Callable[..., dict[str, Any]]:
    """Build an MCP/Bridge-compatible handler wrapping an ActualPilotRetrievalSession."""
    if type(session) is not ActualPilotRetrievalSession:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SESSION_REQUIRED")

    def search_actual_pilot_video(query: str, top_k: int = 10) -> dict[str, Any]:
        try:
            return execute_actual_pilot_video_search(session, query=query, top_k=top_k)
        except ValueError as exc:
            code = str(exc).partition(":")[0]
            if _SAFE_CODE.fullmatch(code) is None:
                code = "ACTUAL_PILOT_RETRIEVAL_FAILED"
            return {"status": "ERROR", "error_code": code, "hits": []}
        except Exception:
            return {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}

    return search_actual_pilot_video


@dataclass(frozen=True)
class ActualPilotSupervisedContext:
    """Live BUILD-bound operational context supplied by a supervised runner."""

    retrieval_authority: object
    admission_trust: object
    runtime: object
    operational_status_checker: Callable[[], object] | None = None
    reservation_snapshot: Mapping[str, object] | None = None
    worker_handles: Sequence[object] = ()
    worker_termination_grace_seconds: float = 0.5
    now_provider: Callable[[], datetime] | None = None
    snapshot_authenticator: Callable[..., Any] | None = None
    window_retriever: Callable[..., Any] | None = None
    reservation_consumer: Callable[..., bool] | None = None


@dataclass(frozen=True)
class ActualPilotStandaloneContext:
    """Standalone post-BUILD RETRIEVAL context requiring no live BUILD runtime."""

    retrieval_authority: object | None
    admission_trust: object | None
    historical_build_evidence: object
    text_runtime_loader: Callable[[], object]
    telemetry_sampler: Callable[[int], object] | None = None
    operational_status_checker: Callable[[], object] | None = None
    reservation_snapshot: Mapping[str, object] | None = None
    worker_handles: Sequence[object] = ()
    worker_termination_grace_seconds: float = 0.5
    now_provider: Callable[[], datetime] | None = None
    monotonic_provider: Callable[[], float] | None = None
    env_provider: Callable[[], Mapping[str, str]] | None = None
    snapshot_authenticator: Callable[..., Any] | None = None
    reservation_consumer: Callable[..., bool] | None = None


def _open_standalone_local_policy_from_config(
    config: ActualPilotRetrievalConfig,
    local_policy: object,
    authority_raw: bytes,
    *,
    runtime_loader_override: Callable[[], object] | None = None,
) -> ActualPilotRetrievalSession:
    """Open a standalone LOCAL_POLICY retrieval session directly from pinned disk artifacts."""
    from persistent_local_index.video_persistence import (
        ActualPilotAdmissionTrustExpectation,
        video_revision_paths,
    )
    from . import pilot_authority
    from .local_policy_authority import (
        create_local_policy_output_attestation,
        require_local_policy_offline_env,
    )
    from .pilot_retrieval import HistoricalBuildEvidence
    from .source_authority.signature_check import TrustStore

    require_local_policy_offline_env(local_policy)
    if (
        config.model_root is None
        or config.local_policy_attestation_path is None
        or config.expected_local_policy_attestation_sha256 is None
    ):
        raise ValueError("LOCAL_POLICY_STANDALONE_CONFIG_INCOMPLETE")

    try:
        authority_doc = json.loads(
            authority_raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_INVALID") from exc
    if type(authority_doc) is not dict:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_INVALID")

    att_raw = _read_pinned_regular_file(
        str(config.local_policy_attestation_path),
        max_bytes=1_048_576,
        code="LOCAL_POLICY_ATTESTATION",
    )
    if hashlib.sha256(att_raw).hexdigest() != config.expected_local_policy_attestation_sha256:
        raise ValueError("LOCAL_POLICY_ATTESTATION_SHA256_MISMATCH")
    try:
        att_doc = json.loads(
            att_raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID") from exc
    if type(att_doc) is not dict:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")

    local_att = create_local_policy_output_attestation(
        local_policy,
        generation_id=att_doc.get("generation_id"),
        revision_id=att_doc.get("revision_id"),
        output_evidence_sha256=att_doc.get("output_evidence_sha256"),
        seal_sha256=att_doc.get("seal_sha256"),
        inspection_verdict=att_doc.get("inspection_verdict"),
        inspector_id=att_doc.get("inspector_id"),
        inspected_at=att_doc.get("inspected_at"),
    )
    if att_doc.get("attestation_sha256") != local_att.attestation_sha256:
        raise ValueError("LOCAL_POLICY_OUTPUT_ATTESTATION_INVALID")

    paths = video_revision_paths(config.index_root, config.generation_id, config.revision_id)
    admission_raw = _read_pinned_regular_file(
        str(paths.admission_receipt), max_bytes=1_048_576, code="ACTUAL_PILOT_ADMISSION_RECEIPT",
    )
    admission_doc = json.loads(
        admission_raw.decode("utf-8", "strict"),
        object_pairs_hook=_unique_json_object,
        parse_constant=_reject_json_constant,
    )
    op_auth = admission_doc.get("operational_authorization")
    if type(op_auth) is not dict:
        raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")

    verified_att = pilot_authority.issue_local_policy_verified_output_attestation(
        local_att,
        local_policy,
        execution_identity_sha256=op_auth["execution_identity_sha256"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        source_window_authorization_sha256=op_auth["source_window_authorization_sha256"],
        runtime_representation_identity_sha256=op_auth["runtime_representation_identity_sha256"],
        expected_generation_id=config.generation_id,
        expected_revision_id=config.revision_id,
        expected_output_evidence_sha256=op_auth["output_evidence_sha256"],
        expected_seal_sha256=admission_doc["seal_receipt_sha256"],
    )
    admission_trust = ActualPilotAdmissionTrustExpectation(
        video_generation_id=config.generation_id,
        video_revision_id=config.revision_id,
        admission_receipt_sha256=config.admission_receipt_sha256,
        operational_authorization=verified_att,
        operational_authority_verifier=pilot_authority.verify_actual_pilot_operational_authority,
    )

    expected_windows = tuple(authority_doc["planned_index"]["window_fingerprints"])
    artifact_inventory = dict(admission_doc["artifact_inventory"])
    admission_file_sha256 = hashlib.sha256(admission_raw).hexdigest()
    historical_build_evidence = HistoricalBuildEvidence(
        generation_id=config.generation_id,
        revision_id=config.revision_id,
        video_space_id=config.video_space_id,
        admission_receipt_sha256=config.admission_receipt_sha256,
        seal_receipt_sha256=admission_doc["seal_receipt_sha256"],
        immutable_manifest_sha256=admission_doc["immutable_manifest_sha256"],
        output_evidence_sha256=op_auth["output_evidence_sha256"],
        build_authority_sha256=op_auth["build_authority_sha256"],
        historical_video_inputs=len(expected_windows),
        artifact_commitments={**artifact_inventory, "admission": admission_file_sha256},
        decision=admission_doc["decision"],
    )

    ceilings = dict(local_policy.payload["resource_ceilings"])
    trust_snap = pilot_authority.PilotTrustSnapshot(TrustStore(anchors={}), {}, local_policy.policy_sha256)
    op_release = pilot_authority.VerifiedPilotOperationalRelease(
        release_id=f"local-policy:{local_policy.policy_id}",
        digest=local_policy.policy_sha256,
        envelope_bytes=b"{}",
        payload={
            "attempt_id": config.attempt_id,
            "reservation_id": config.reservation_id,
            "workload_sha256": authority_doc.get("workload_sha256", config.expected_retrieval_authority_sha256),
            "evidence_namespace": str(config.reservation_dir.resolve(strict=False)),
            "execution_identity_sha256": op_auth["execution_identity_sha256"],
            "runtime_representation_identity_sha256": op_auth["runtime_representation_identity_sha256"],
            "build_authority_sha256": op_auth["build_authority_sha256"],
            "resource_ceilings": ceilings,
        },
        trust_snapshot=trust_snap,
        status_revalidator=lambda: trust_snap,
        test_only=False,
        current_status=None,
        trust_config_sha256=local_policy.policy_sha256,
        _seal=pilot_authority._VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )

    corpus_assets = authority_doc["corpus"]["assets"]
    limits = dict(authority_doc["limits"])
    expected_query_sha, _effective_max_chars = _validate_retrieval_authority_query_scope(
        config, authority_doc,
    )
    is_open_query = config.query_scope_mode == "OPEN_QUERY"
    run_budget = pilot_authority.PilotRunBudget(
        authority_doc.get("authority_id", f"local-policy-ret:{config.attempt_id}"),
        op_auth["build_authority_sha256"],
        limits,
        None if is_open_query else expected_query_sha,
        tuple(asset["source_sha256"] for asset in corpus_assets),
        allow_open_queries=is_open_query,
        _seal=pilot_authority.PilotRunBudget._SEAL,
    )
    run_budget.bind_assets(
        tuple((asset["source_sha256"], asset["source_revision_id"]) for asset in corpus_assets)
    )
    build_authority = pilot_authority.PilotBuildAuthority(
        authority_id=f"local-policy-build:{config.attempt_id}",
        digest=op_auth["build_authority_sha256"],
        payload={"limits": limits},
        run_budget=run_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=local_policy.policy_sha256,
        operational_release=op_release,
    )
    retrieval_payload = {
        **authority_doc,
        "authority_mode": "LOCAL_POLICY",
        "local_policy_path": str(config.local_policy_path),
    }
    retrieval_authority = pilot_authority.PilotRetrievalAuthority(
        authority_id=authority_doc.get("authority_id", f"local-policy-ret:{config.attempt_id}"),
        digest=config.expected_retrieval_authority_sha256,
        build_authority_sha256=op_auth["build_authority_sha256"],
        payload=retrieval_payload,
        build_authority=build_authority,
        run_budget=run_budget,
        _seal=pilot_authority._VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=local_policy.policy_sha256,
        operational_release=op_release,
    )

    direct_identity = None
    if config.direct_modality_identity_path is not None:
        from .local_semantic import DirectModalityEG2Identity

        dm_raw = _read_pinned_regular_file(
            str(config.direct_modality_identity_path),
            max_bytes=1_048_576,
            code="DIRECT_MODALITY_IDENTITY",
        )
        if hashlib.sha256(dm_raw).hexdigest() != config.expected_direct_modality_identity_sha256:
            raise ValueError("DIRECT_MODALITY_IDENTITY_SHA256_MISMATCH")
        dm_doc = json.loads(
            dm_raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
        direct_identity = DirectModalityEG2Identity(**dm_doc)

    def _default_text_runtime_loader() -> object:
        from .eg2_candidate_identity import (
            EG2CandidatePrecallBinding,
            LocalV2ServingPrecallBinding,
        )
        from .eg2_model_loader import (
            _build_direct_modality_eg2_profiles,
            load_controlled_local_eg2_runtime,
        )

        ident = local_policy.payload["pinned_identities"]
        rep_version = ident["representation_version"]
        expected_fps: tuple[str, str] | None = None
        binding = None
        binding_digest: str | None = None
        if rep_version == "direct-modality-v2":
            if direct_identity is None:
                raise ValueError("ACTUAL_PILOT_DIRECT_MODALITY_IDENTITY_REQUIRED")
            profiles = _build_direct_modality_eg2_profiles(direct_identity)
            expected_fps = (profiles[0].profile_fingerprint, profiles[1].profile_fingerprint)
            if expected_fps[1] != config.profile_fingerprint:
                raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")
            if (
                config.precall_binding_path is None
                or config.expected_precall_binding_sha256 is None
            ):
                raise ValueError("EG2_PRECALL_BINDING_REQUIRED")
            binding_raw = _read_pinned_regular_file(
                str(config.precall_binding_path),
                max_bytes=1_048_576,
                code="ACTUAL_PILOT_PRECALL_BINDING",
            )
            try:
                binding = LocalV2ServingPrecallBinding.from_json(binding_raw)
            except ValueError:
                binding = EG2CandidatePrecallBinding.from_json(binding_raw)
            if binding.sha256 != config.expected_precall_binding_sha256:
                raise ValueError("ACTUAL_PILOT_PRECALL_BINDING_SHA256_MISMATCH")
            binding_digest = binding.sha256
        _point_rt, video_rt = load_controlled_local_eg2_runtime(
            model_root=config.model_root,
            model_revision=ident["model_revision"],
            weights_sha256=ident["weights_sha256"],
            processor_digest=ident["processor_digest"],
            processor_observations_out=[],
            model_entry_observations_out=[],
            artifact_inventory_sha256=ident["model_inventory_sha256"],
            representation_version=rep_version,
            direct_modality_identity=direct_identity,
            expected_profile_fingerprints=expected_fps,
            precall_binding=binding,
            expected_binding_digest=binding_digest,
        )
        return video_rt

    if is_open_query:
        from .local_policy_authority import append_local_policy_audit_entry

        authority_max_queries = limits.get("max_queries")
        if type(authority_max_queries) is not int or authority_max_queries <= 0:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        effective_max_queries, effective_max_campaign_model_loads = _compute_open_query_budgets(
            config,
            authority_max_queries=authority_max_queries,
            local_policy=local_policy,
        )
        open_ledger = _DurableOpenQueryLedger(
            local_policy.audit_ledger_path.parent,
            policy_id=local_policy.policy_id,
            retrieval_authority_id=retrieval_authority.authority_id,
            generation_id=config.generation_id,
        )
        open_ledger.record_session_opened(
            max_queries=effective_max_queries,
            max_campaign_model_loads=effective_max_campaign_model_loads,
        )
        append_local_policy_audit_entry(
            local_policy,
            event_type="RETRIEVAL_SESSION_OPENED",
            operation="RETRIEVAL",
            outcome="OPENED",
            details={
                "generation_id": config.generation_id,
                "revision_id": config.revision_id,
                "query_scope_mode": "OPEN_QUERY",
            },
        )

    return ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=retrieval_authority,
        admission_trust=admission_trust,
        runtime=None,
        historical_build_evidence=historical_build_evidence,
        text_runtime_loader=runtime_loader_override or _default_text_runtime_loader,
        local_policy=local_policy,
    )


def open_actual_pilot_retrieval_from_transport_args(
    args: object,
    *,
    supervised_context: ActualPilotSupervisedContext | None = None,
    standalone_context: ActualPilotStandaloneContext | None = None,
    _local_policy_runtime_loader_override: Callable[[], object] | None = None,
) -> ActualPilotRetrievalSession | None:
    """Validate flags, load pinned config, and open a supervised or standalone session.

    - ``standalone_context`` opens a post-BUILD RETRIEVAL-role session without
      a live BUILD runtime, enforcing all pre-load gates (offline containment,
      signed RETRIEVAL grant, live operational status, admitted snapshot &
      historical BUILD evidence) BEFORE calling ``text_runtime_loader``.
    - ``supervised_context`` opens a same-session BUILD+RETRIEVAL session.
    - When neither is provided, validates all pinned config, envelope, trust,
      and operational status preconditions and fails closed with
      ``ACTUAL_PILOT_LIVE_SUPERVISED_SESSION_REQUIRED``.
    """
    if not validate_actual_pilot_retrieval_ambiguity(args):
        return None
    if supervised_context is not None and standalone_context is not None:
        raise ValueError("ACTUAL_PILOT_CONTEXT_AMBIGUOUS")
    personal_config_path = getattr(args, "personal_local_retrieval_config", None)
    if personal_config_path is not None:
        from .personal_local_retrieval import load_personal_local_retrieval_config
        config = load_personal_local_retrieval_config(personal_config_path)
    else:
        config = load_actual_pilot_retrieval_config(
            getattr(args, "actual_pilot_retrieval_config"),
            getattr(args, "expected_actual_pilot_retrieval_config_sha256"),
        )
    from .personal_local_retrieval import (
        PersonalLocalRetrievalConfig,
        issue_personal_local_admission_trust_expectation,
        issue_personal_local_retrieval_authority,
    )
    if type(config) is PersonalLocalRetrievalConfig:
        if supervised_context is not None or standalone_context is not None:
            raise ValueError("PERSONAL_LOCAL_CONTEXT_AMBIGUOUS")
        _require_offline_containment()
        authority = issue_personal_local_retrieval_authority(
            generation_id=config.generation_id, revision_id=config.revision_id,
            video_space_id=config.video_space_id, profile_fingerprint=config.profile_fingerprint,
            runtime_identity=config.runtime_identity,
            admission_receipt_sha256=config.admission_receipt_sha256,
        )
        trust = issue_personal_local_admission_trust_expectation(
            generation_id=config.generation_id, revision_id=config.revision_id,
            admission_receipt_sha256=config.admission_receipt_sha256,
            manifest_sha256=config.artifact_commitments["manifest"],
            database_sha256=config.artifact_commitments["database"],
            vectors_sha256=config.artifact_commitments["vectors"],
            seal_sha256=config.artifact_commitments["seal"],
            model_identity=config.profile_fingerprint,
        )

        session_holder: dict[str, ActualPilotRetrievalSession] = {}
        def personal_runtime_loader() -> object:
            from .eg2_model_loader import _build_direct_modality_eg2_profiles
            from .local_semantic import CheckedRealEG2Runtime, DirectModalityEG2Identity
            from .personal_local_model_worker import PersonalLocalModelWorker

            raw = _read_pinned_regular_file(
                str(config.direct_modality_identity_path), max_bytes=1_048_576,
                code="PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY",
            )
            if hashlib.sha256(raw).hexdigest() != config.expected_direct_modality_identity_sha256:
                raise ValueError("PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY_SHA256_MISMATCH")
            identity = DirectModalityEG2Identity(**json.loads(raw.decode("utf-8", "strict")))
            profiles = _build_direct_modality_eg2_profiles(identity)
            profile = profiles[1]
            if profile.profile_fingerprint != config.profile_fingerprint:
                raise ValueError("PERSONAL_LOCAL_RUNTIME_IDENTITY_MISMATCH")
            worker = PersonalLocalModelWorker(session_holder["session"], config)
            telemetry = worker.last_telemetry or {}
            if (telemetry.get("peak_rss_bytes", PERSONAL_LOCAL_MAX_RSS_BYTES + 1) > PERSONAL_LOCAL_MAX_RSS_BYTES
                    or telemetry.get("mps_driver_bytes", PERSONAL_LOCAL_MAX_MPS_BYTES + 1)
                    > PERSONAL_LOCAL_MAX_MPS_BYTES):
                raise ValueError("PERSONAL_LOCAL_RESOURCE_CEILING_EXCEEDED")
            return CheckedRealEG2Runtime(
                profile=profile,
                text_encoder=worker.embed_texts,
                video_encoder=lambda _windows: (_ for _ in ()).throw(
                    ValueError("PERSONAL_LOCAL_VIDEO_ENCODER_NOT_AVAILABLE")
                ),
                image_encoder=None,
                is_test_double=False,
            )

        session = ActualPilotRetrievalSession(
            config=config, retrieval_authority=authority, admission_trust=trust,
            runtime=None, text_runtime_loader=personal_runtime_loader,
        )
        session_holder["session"] = session
        return session
    # Verify pinned operational release (HARDWARE_SE) or local policy (LOCAL_POLICY) and retrieval authority on disk.
    if config.authority_mode == "LOCAL_POLICY":
        from .local_policy_authority import (
            assert_no_emergency_stop,
            load_pinned_local_policy_authority,
            require_local_policy_operation,
            require_local_policy_workspace,
        )
        startup_now = (
            standalone_context.now_provider()
            if standalone_context is not None and standalone_context.now_provider is not None
            else (
                supervised_context.now_provider()
                if supervised_context is not None and supervised_context.now_provider is not None
                else None
            )
        )
        local_policy = load_pinned_local_policy_authority(
            config.local_policy_path,
            config.expected_local_policy_sha256,
            now_utc=startup_now,
        )
        require_local_policy_operation(local_policy, "RETRIEVAL")
        assert_no_emergency_stop(local_policy)
        require_local_policy_workspace(local_policy, config.reservation_dir)
    else:
        release_raw = _read_pinned_regular_file(
            str(config.operational_release_path),
            max_bytes=1_048_576,
            code="ACTUAL_PILOT_OPERATIONAL_RELEASE",
        )
        if hashlib.sha256(release_raw).hexdigest() != config.expected_operational_release_sha256:
            raise ValueError("ACTUAL_PILOT_OPERATIONAL_RELEASE_SHA256_MISMATCH")
    authority_raw = _read_pinned_regular_file(
        str(config.retrieval_authority_path),
        max_bytes=1_048_576,
        code="ACTUAL_PILOT_RETRIEVAL_AUTHORITY",
    )
    if hashlib.sha256(authority_raw).hexdigest() != config.expected_retrieval_authority_sha256:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_SHA256_MISMATCH")

    from .pilot_operational_status import load_current_operational_status

    if standalone_context is not None:
        if type(standalone_context) is not ActualPilotStandaloneContext:
            raise ValueError("ACTUAL_PILOT_STANDALONE_CONTEXT_INVALID")
        if not callable(standalone_context.text_runtime_loader):
            raise ValueError("ACTUAL_PILOT_TEXT_RUNTIME_LOADER_REQUIRED")

        # Enforce offline containment BEFORE any authority or model activity.
        _require_offline_containment(
            standalone_context.env_provider() if standalone_context.env_provider is not None else None
        )

        from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
        from . import pilot_authority
        from .pilot_retrieval import HistoricalBuildEvidence

        authority = standalone_context.retrieval_authority
        if (
            type(authority) is not pilot_authority.PilotRetrievalAuthority
            or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
            or authority.test_only
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED")
        if type(standalone_context.admission_trust) is not ActualPilotAdmissionTrustExpectation:
            raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_REQUIRED")
        if type(standalone_context.historical_build_evidence) is not HistoricalBuildEvidence:
            raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_REQUIRED")

        if config.authority_mode != "LOCAL_POLICY":
            now_provider = standalone_context.now_provider or (lambda: datetime.now(timezone.utc))
            status_checker = standalone_context.operational_status_checker
            if status_checker is None:
                current_status = load_current_operational_status(
                    expected_release_sha256=config.expected_operational_release_sha256,
                    expected_attempt_id=config.attempt_id,
                )
            else:
                current_status = status_checker()
            _validate_live_operational_status(
                current_status,
                expected_release_sha256=config.expected_operational_release_sha256,
                expected_attempt_id=config.attempt_id,
                now_utc=now_provider(),
            )

        payload = authority.payload
        try:
            sealed = payload["sealed_index"]
            admission_digest = payload["pilot_admission_receipt_sha256"]
        except (KeyError, TypeError) as exc:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
        if (
            sealed.get("generation_id") != config.generation_id
            or sealed.get("revision_id") != config.revision_id
            or sealed.get("space_id") != config.video_space_id
            or admission_digest != config.admission_receipt_sha256
        ):
            raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

        _validate_retrieval_authority_query_scope(config, payload, authority.run_budget)
        if config.authority_mode == "LOCAL_POLICY" and config.query_scope_mode == "OPEN_QUERY":
            from .local_policy_authority import append_local_policy_audit_entry

            try:
                disk_authority_doc = json.loads(
                    authority_raw.decode("utf-8", "strict"),
                    object_pairs_hook=_unique_json_object,
                    parse_constant=_reject_json_constant,
                )
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
            if type(disk_authority_doc) is not dict:
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
            _validate_retrieval_authority_query_scope(config, disk_authority_doc)

            authority_max_queries = payload.get("limits", {}).get("max_queries")
            if type(authority_max_queries) is not int or authority_max_queries <= 0:
                raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
            effective_max_queries, effective_max_campaign_model_loads = _compute_open_query_budgets(
                config,
                authority_max_queries=authority_max_queries,
                local_policy=local_policy,
            )
            open_ledger = _DurableOpenQueryLedger(
                local_policy.audit_ledger_path.parent,
                policy_id=local_policy.policy_id,
                retrieval_authority_id=authority.authority_id,
                generation_id=config.generation_id,
            )
            open_ledger.record_session_opened(
                max_queries=effective_max_queries,
                max_campaign_model_loads=effective_max_campaign_model_loads,
            )
            append_local_policy_audit_entry(
                local_policy,
                event_type="RETRIEVAL_SESSION_OPENED",
                operation="RETRIEVAL",
                outcome="OPENED",
                details={
                    "generation_id": config.generation_id,
                    "revision_id": config.revision_id,
                    "query_scope_mode": "OPEN_QUERY",
                },
                now_utc=(
                    standalone_context.now_provider()
                    if standalone_context.now_provider is not None
                    else None
                ),
            )

        return ActualPilotRetrievalSession(
            config=config,
            retrieval_authority=authority,
            admission_trust=standalone_context.admission_trust,
            runtime=None,
            historical_build_evidence=standalone_context.historical_build_evidence,
            text_runtime_loader=standalone_context.text_runtime_loader,
            telemetry_sampler=standalone_context.telemetry_sampler,
            operational_status_checker=standalone_context.operational_status_checker,
            reservation_snapshot=standalone_context.reservation_snapshot,
            worker_handles=standalone_context.worker_handles,
            worker_termination_grace_seconds=standalone_context.worker_termination_grace_seconds,
            now_provider=standalone_context.now_provider,
            monotonic_provider=standalone_context.monotonic_provider,
            env_provider=standalone_context.env_provider,
            snapshot_authenticator=standalone_context.snapshot_authenticator,
            reservation_consumer=standalone_context.reservation_consumer,
            local_policy=local_policy if config.authority_mode == "LOCAL_POLICY" else None,
        )

    if supervised_context is None:
        if config.authority_mode == "LOCAL_POLICY":
            return _open_standalone_local_policy_from_config(
                config,
                local_policy,
                authority_raw,
                runtime_loader_override=_local_policy_runtime_loader_override,
            )
        # Verify deployment-rooted trust configuration and live issuer status.
        from .pilot_trust_config import (
            load_pinned_operational_trust_config,
            require_pinned_operational_role,
        )

        trust_config = load_pinned_operational_trust_config()
        require_pinned_operational_role(trust_config, "RETRIEVAL")
        current_status = load_current_operational_status(
            expected_release_sha256=config.expected_operational_release_sha256,
            expected_attempt_id=config.attempt_id,
        )
        _validate_live_operational_status(
            current_status,
            expected_release_sha256=config.expected_operational_release_sha256,
            expected_attempt_id=config.attempt_id,
        )
        # Actual-pilot retrieval requires the live BUILD-bound PilotRuntime and
        # VerifiedPilotOutputAttestation from the supervised operational runner;
        # a standalone process cannot fabricate them without live operational proofs.
        raise ValueError("ACTUAL_PILOT_LIVE_SUPERVISED_SESSION_REQUIRED")

    if type(supervised_context) is not ActualPilotSupervisedContext:
        raise ValueError("ACTUAL_PILOT_SUPERVISED_CONTEXT_INVALID")
    if config.query_scope_mode == "OPEN_QUERY":
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")

    from persistent_local_index.video_persistence import ActualPilotAdmissionTrustExpectation
    from . import pilot_authority

    authority = supervised_context.retrieval_authority
    if (
        type(authority) is not pilot_authority.PilotRetrievalAuthority
        or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
        or authority.test_only
    ):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_GRANT_REQUIRED")
    if type(supervised_context.admission_trust) is not ActualPilotAdmissionTrustExpectation:
        raise ValueError("ACTUAL_PILOT_ADMISSION_TRUST_REQUIRED")
    _verify_real_eg2_runtime_provenance(supervised_context.runtime)

    now_provider = supervised_context.now_provider or (lambda: datetime.now(timezone.utc))
    status_checker = supervised_context.operational_status_checker
    if status_checker is None:
        current_status = load_current_operational_status(
            expected_release_sha256=config.expected_operational_release_sha256,
            expected_attempt_id=config.attempt_id,
        )
    else:
        current_status = status_checker()
    _validate_live_operational_status(
        current_status,
        expected_release_sha256=config.expected_operational_release_sha256,
        expected_attempt_id=config.attempt_id,
        now_utc=now_provider(),
    )

    payload = authority.payload
    try:
        sealed = payload["sealed_index"]
        admission_digest = payload["pilot_admission_receipt_sha256"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
    video_profile = supervised_context.runtime.video_runtime.profile
    runtime_identity = getattr(video_profile, "runtime_identity", None) or getattr(
        supervised_context.runtime.video_runtime, "runtime_identity", None
    )
    if (
        sealed.get("generation_id") != config.generation_id
        or sealed.get("revision_id") != config.revision_id
        or sealed.get("space_id") != config.video_space_id
        or admission_digest != config.admission_receipt_sha256
        or getattr(video_profile, "profile_fingerprint", None) != config.profile_fingerprint
        or runtime_identity != config.runtime_identity
    ):
        raise ValueError("ACTUAL_PILOT_IDENTITY_MISMATCH")

    return ActualPilotRetrievalSession(
        config=config,
        retrieval_authority=authority,
        admission_trust=supervised_context.admission_trust,
        runtime=supervised_context.runtime,
        operational_status_checker=supervised_context.operational_status_checker,
        reservation_snapshot=supervised_context.reservation_snapshot,
        worker_handles=supervised_context.worker_handles,
        worker_termination_grace_seconds=supervised_context.worker_termination_grace_seconds,
        now_provider=supervised_context.now_provider,
        snapshot_authenticator=supervised_context.snapshot_authenticator,
        window_retriever=supervised_context.window_retriever,
        reservation_consumer=supervised_context.reservation_consumer,
    )


__all__ = [
    "ActualPilotRetrievalConfig",
    "ActualPilotRetrievalSession",
    "ActualPilotStandaloneContext",
    "ActualPilotSupervisedContext",
    "CONFIG_SCHEMA_ID",
    "DEFAULT_GLOBAL_MPS_LOCK_PATH",
    "DEFAULT_MAX_CAMPAIGN_MODEL_LOADS",
    "DEFAULT_OPEN_QUERY_MAX_CHARS",
    "DEFAULT_OPEN_QUERY_SESSION_TTL_SECONDS",
    "DISCOVERY_LIMITATION_MARKER",
    "GLOBAL_MPS_LOCK_FILENAME",
    "GlobalMPSConcurrencyLock",
    "HARD_MAX_CAMPAIGN_MODEL_LOADS",
    "HARD_MAX_OPEN_QUERY_CHARS",
    "HARD_MAX_OPEN_QUERY_SESSION_TTL_SECONDS",
    "MAX_OPEN_QUERY_TOP_K",
    "OPEN_QUERY_LOCAL_POLICY_MARKER",
    "TRUSTED_GLOBAL_MPS_LOCK_DIR",
    "VALID_QUERY_SCOPE_MODES",
    "add_actual_pilot_retrieval_startup_arguments",
    "build_actual_pilot_video_search_handler",
    "execute_actual_pilot_video_search",
    "load_actual_pilot_retrieval_config",
    "open_actual_pilot_retrieval_from_transport_args",
    "resolve_trusted_global_mps_lock_path",
    "serialize_actual_pilot_retrieval_result",
    "validate_actual_pilot_retrieval_ambiguity",
]
