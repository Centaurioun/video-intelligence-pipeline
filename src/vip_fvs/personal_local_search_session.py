"""Trusted local session for cumulative, query-only Personal Local search."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import fcntl
from functools import partial
import hashlib
import json
import math
import operator
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
from types import MappingProxyType
from typing import Iterator

from gate0.canonical_json import canonical_bytes


_SESSION_FIELDS = frozenset({
    "schema_id", "authorization_mode", "authorization_reference", "session_id",
    "generation_id", "revision_id", "attempt_id", "startup_sha256", "reservation_sha256",
    "build_evidence_sha256", "artifact_inventory_sha256", "source_sha256", "source_revision_id",
    "query_implementation_sha256", "session_implementation_sha256", "runtime_identity", "model_identity",
    "direct_modality_identity_path", "direct_modality_identity_sha256", "state_root_path",
    "state_root_device", "state_root_inode", "operation_scope", "issued_at", "expires_at", "max_top_k",
    "query_budget", "constructor_budget", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_NONEMPTY_STR_FIELDS = (
    "session_id", "generation_id", "revision_id", "attempt_id", "source_revision_id",
    "runtime_identity", "model_identity",
)
_DIGEST_FIELDS = (
    "generation_id", "startup_sha256", "reservation_sha256", "build_evidence_sha256",
    "artifact_inventory_sha256", "source_sha256", "query_implementation_sha256",
    "session_implementation_sha256", "direct_modality_identity_sha256",
)
_POSITIVE_INT_FIELDS = (
    "state_root_device", "state_root_inode", "max_top_k", "query_budget",
    "constructor_budget", "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_BOUND_LIMITS = (("query_budget", 10000), ("constructor_budget", 10000), ("max_top_k", 1000))
_RESOURCE_CEILING_FIELDS = ("max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes")
_DEBIT_SCHEMA = "vip.personal-local.search-session-debit.v1"
_DEBIT_FIELDS = frozenset({
    "schema_id", "parent_sha256", "session_id", "sequence", "debit_id",
    "query_sha256", "top_k", "reserved_query_budget",
    "reserved_constructor_budget", "reserved_at",
})
_OUTCOME_SCHEMA = "vip.personal-local.search-session-outcome.v1"
_OUTCOME_FIELDS = frozenset({
    "schema_id", "parent_sha256", "session_id", "debit_id", "disposition",
    "constructor_entries", "query_encoding_attempts", "query_encoding_successes",
    "recorded_at",
})
_OUTCOME_COUNTER_FIELDS = (
    "constructor_entries", "query_encoding_attempts", "query_encoding_successes",
)
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_SESSION_AUTH_SEAL = object()
_SESSION_SEAL = object()
_PARENT_FILE = "parent-authorization.json"
_LOCK_FILE = ".state.lock"


class PersonalLocalSearchSessionDenied(ValueError):
    """A bounded Personal Local session failed its closed contract."""


def current_personal_local_search_session_implementation_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_FIELD")
        result[key] = value
    return result


def _parse_time(value: object) -> datetime:
    if type(value) is not str:
        raise ValueError("TIME_INVALID")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("TIME_INVALID")
    return parsed.astimezone(timezone.utc)


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _is_unit_int(value: object) -> bool:
    return type(value) is int and value == 1


def _is_digest(value: object) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _is_safe_absolute_path(value: object) -> bool:
    if type(value) is not str:
        return False
    path = Path(value)
    return path.is_absolute() and ".." not in path.parts


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_identifier(value: object) -> bool:
    return type(value) is str and _ID.fullmatch(value) is not None


_AUTHORIZATION_FIELD_RULES = (
    (_NONEMPTY_STR_FIELDS, _is_nonempty_str),
    (("session_id", "attempt_id"), _is_identifier),
    (_DIGEST_FIELDS, _is_digest),
    (("direct_modality_identity_path", "state_root_path"), _is_safe_absolute_path),
    (_POSITIVE_INT_FIELDS, _is_positive_int),
)


def _require_fields(value: dict[str, object], names: tuple[str, ...], predicate) -> None:
    for name in names:
        if not predicate(value[name]):
            raise PersonalLocalSearchSessionDenied(f"SESSION_{name.upper()}_INVALID")


def _require_all(checks: tuple[tuple[bool, str], ...]) -> None:
    for ok, code in checks:
        if not ok:
            raise PersonalLocalSearchSessionDenied(code)


def _is_valid_authorization_reference(value: object) -> bool:
    if not _is_nonempty_str(value) or not value.strip():
        return False
    return len(value) <= 240 and all(ord(character) >= 0x20 for character in value)


def _is_optional_unit_counter(value: object) -> bool:
    if value is None:
        return True
    return type(value) is int and 0 <= value <= 1


def _verify_authorization_digest(raw: bytes, expected_sha256: str) -> None:
    if type(raw) is not bytes or len(raw) > 65536:
        raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_BYTES_INVALID")
    _require_all((
        (_is_digest(expected_sha256), "SESSION_AUTHORIZATION_DIGEST_INVALID"),
        (hashlib.sha256(raw).hexdigest() == expected_sha256, "SESSION_AUTHORIZATION_DIGEST_MISMATCH"),
    ))


def _parse_authorization_envelope(raw: bytes, expected_sha256: str) -> dict[str, object]:
    _verify_authorization_digest(raw, expected_sha256)
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_JSON_INVALID") from exc
    if type(value) is not dict or set(value) != _SESSION_FIELDS:
        raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_FIELDS_INVALID")
    _require_all(((canonical_bytes(value) == raw, "SESSION_AUTHORIZATION_NONCANONICAL"),))
    return value


def _validate_authorization_header(value: dict[str, object]) -> None:
    _require_all((
        (value["schema_id"] == "vip.personal-local.search-session-authorization.v1", "SESSION_AUTHORIZATION_SCHEMA_INVALID"),
        (value["authorization_mode"] == "DELEGATED_OWNER_AUTHORIZED", "SESSION_AUTHORIZATION_MODE_INVALID"),
        (_is_valid_authorization_reference(value["authorization_reference"]), "SESSION_AUTHORIZATION_REFERENCE_INVALID"),
        (value["operation_scope"] == "SEARCH_ONLY", "SESSION_AUTHORIZATION_SCOPE_INVALID"),
    ))


def _validate_authorization_limits(value: dict[str, object]) -> None:
    wall = value["max_wall_clock_seconds"]
    finite_number = type(wall) in (int, float) and math.isfinite(wall)
    _require_all((
        (not any(value[name] > limit for name, limit in _BOUND_LIMITS), "SESSION_BUDGET_OR_TOP_K_UNBOUNDED"),
        (finite_number and wall > 0, "SESSION_WALL_CLOCK_INVALID"),
    ))


def _validate_authorization_expiry(value: dict[str, object]) -> None:
    try:
        issued = _parse_time(value["issued_at"])
        expires = _parse_time(value["expires_at"])
    except (TypeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_EXPIRY_INVALID") from exc
    if expires <= issued:
        raise PersonalLocalSearchSessionDenied("SESSION_EXPIRY_INVALID")


@dataclass(frozen=True)
class PersonalLocalSearchSessionAuthorization:
    _raw: bytes
    _value: object
    _seal: object

    def __post_init__(self) -> None:
        if self._seal is not _SESSION_AUTH_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_SESSION_AUTHORIZATION_NOT_VERIFIED")

    @classmethod
    def from_canonical_bytes(cls, raw: bytes, *, expected_sha256: str) -> "PersonalLocalSearchSessionAuthorization":
        value = _parse_authorization_envelope(raw, expected_sha256)
        _validate_authorization_header(value)
        for names, predicate in _AUTHORIZATION_FIELD_RULES:
            _require_fields(value, names, predicate)
        _validate_authorization_limits(value)
        _validate_authorization_expiry(value)
        return cls(raw, MappingProxyType(value), _SESSION_AUTH_SEAL)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._raw).hexdigest()

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._value[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


def _write_once_at(directory_fd: int, name: str, raw: bytes, *, duplicate_code: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(name, flags, 0o600, dir_fd=directory_fd)
    except FileExistsError as exc:
        raise PersonalLocalSearchSessionDenied(duplicate_code) from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(directory_fd)
    except OSError as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_DURABILITY_FAILED") from exc


def _record_bytes(value: dict[str, object]) -> bytes:
    raw = canonical_bytes(value)
    return canonical_bytes({**value, "record_sha256": hashlib.sha256(raw).hexdigest()})


def _parse_record(raw: bytes, expected_schema: str) -> dict[str, object]:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        if type(value) is not dict or canonical_bytes(value) != raw:
            raise ValueError("NONCANONICAL")
        digest = value.pop("record_sha256")
        if type(digest) is not str or hashlib.sha256(canonical_bytes(value)).hexdigest() != digest:
            raise ValueError("DIGEST")
        if value.get("schema_id") != expected_schema:
            raise ValueError("SCHEMA")
        return value
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_RECORD_INVALID") from exc


@contextmanager
def _locked_session_directory(directory_fd: int) -> Iterator[int]:
    lock_fd = -1
    try:
        lock_fd = os.open(_LOCK_FILE, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), dir_fd=directory_fd)
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PersonalLocalSearchSessionDenied("SESSION_STATE_LOCK_INVALID")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield directory_fd
    except OSError as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_LOCK_FAILED") from exc
    finally:
        if lock_fd >= 0:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)


def _open_directory(path: Path, *, create: bool) -> int:
    from .personal_local_video import _open_personal_local_directory
    try:
        return _open_personal_local_directory(path, create=create)
    except (OSError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_DIRECTORY_UNAVAILABLE") from exc


def _read_file_at(directory_fd: int, name: str, max_bytes: int = 65536) -> bytes:
    from .personal_local_video import _read_regular_file_at
    try:
        return _read_regular_file_at(directory_fd, name, max_bytes=max_bytes)
    except (OSError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_FILE_UNAVAILABLE") from exc


@dataclass(frozen=True)
class _SessionBindingContext:
    authorization: PersonalLocalSearchSessionAuthorization
    startup: object
    startup_raw: bytes
    completion_raw: bytes
    state_root: Path
    direct_modality_identity_path: Path


@dataclass(frozen=True)
class _OutcomeCounts:
    constructor_entries: int | None
    query_encoding_attempts: int | None
    query_encoding_successes: int | None


@dataclass
class _LedgerState:
    debits: dict[object, dict[str, object]]
    outcomes: dict[object, dict[str, object]]


def _verify_startup_binding(context: _SessionBindingContext) -> object:
    from .personal_local_video import PersonalLocalStartupConfig

    authorization = context.authorization
    if type(authorization) is not PersonalLocalSearchSessionAuthorization:
        raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_REQUIRED")
    _require_all((
        (hashlib.sha256(context.startup_raw).hexdigest() == authorization.startup_sha256, "SESSION_STARTUP_DIGEST_MISMATCH"),
        (hashlib.sha256(context.completion_raw).hexdigest() == authorization.build_evidence_sha256, "SESSION_COMPLETION_DIGEST_MISMATCH"),
    ))
    try:
        verified_startup = PersonalLocalStartupConfig.from_canonical_bytes(
            context.startup_raw, expected_sha256=authorization.startup_sha256,
        )
    except (TypeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STARTUP_INVALID") from exc
    _require_all(((
        type(context.startup) is PersonalLocalStartupConfig and context.startup.sha256 == verified_startup.sha256,
        "SESSION_STARTUP_TYPE_OR_IDENTITY_MISMATCH",
    ),))
    return verified_startup


def _verify_state_root_binding(
    authorization: PersonalLocalSearchSessionAuthorization, verified_startup: object, state_root: Path,
) -> None:
    from .personal_local_video import _attempt_directory

    _require_all((
        (isinstance(state_root, Path) and state_root.is_absolute(), "SESSION_STATE_ROOT_INVALID"),
        (str(state_root) == authorization.state_root_path, "SESSION_STATE_ROOT_IDENTITY_MISMATCH"),
    ))
    root_fd = _open_directory(state_root, create=False)
    try:
        root_stat = os.fstat(root_fd)
    finally:
        os.close(root_fd)
    _require_all((
        (stat.S_ISDIR(root_stat.st_mode) and (root_stat.st_dev, root_stat.st_ino) == (
            authorization.state_root_device, authorization.state_root_inode,
        ), "SESSION_STATE_ROOT_IDENTITY_MISMATCH"),
        (_attempt_directory(verified_startup, authorization.attempt_id) == state_root, "SESSION_STATE_ROOT_SCOPE_MISMATCH"),
    ))


def _verify_implementation_and_window(
    authorization: PersonalLocalSearchSessionAuthorization, direct_modality_identity_path: Path,
) -> None:
    from .personal_local_search import current_personal_local_search_implementation_sha256

    identity_path = Path(authorization.direct_modality_identity_path)
    if direct_modality_identity_path != identity_path:
        raise PersonalLocalSearchSessionDenied("SESSION_MODEL_IDENTITY_PATH_MISMATCH")
    parent_fd = _open_directory(identity_path.parent, create=False)
    try:
        identity_raw = _read_file_at(parent_fd, identity_path.name, 65536)
    finally:
        os.close(parent_fd)
    now = datetime.now(timezone.utc)
    _require_all((
        (hashlib.sha256(identity_raw).hexdigest() == authorization.direct_modality_identity_sha256, "SESSION_MODEL_IDENTITY_DIGEST_MISMATCH"),
        (current_personal_local_search_implementation_sha256() == authorization.query_implementation_sha256, "SESSION_QUERY_IMPLEMENTATION_MISMATCH"),
        (current_personal_local_search_session_implementation_sha256() == authorization.session_implementation_sha256, "SESSION_IMPLEMENTATION_MISMATCH"),
        (_parse_time(authorization.issued_at) <= now < _parse_time(authorization.expires_at), "SESSION_AUTHORIZATION_EXPIRED"),
    ))


def _verify_generation_snapshot(context: _SessionBindingContext) -> tuple[object, object]:
    from persistent_local_index.video_persistence import video_revision_paths
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot

    authorization = context.authorization
    paths = video_revision_paths(context.state_root, authorization.generation_id, authorization.revision_id)
    try:
        snapshot, observed = read_persistent_personal_local_video_snapshot(
            paths, generation_id=authorization.generation_id, revision_id=authorization.revision_id,
            completion_raw=context.completion_raw, expected_completion_sha256=authorization.build_evidence_sha256,
            expected_artifact_inventory_sha256=authorization.artifact_inventory_sha256,
            startup_raw=context.startup_raw, expected_startup_sha256=authorization.startup_sha256,
            attempt_id=authorization.attempt_id, expected_reservation_sha256=authorization.reservation_sha256,
        )
    except (TypeError, ValueError, OSError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_GENERATION_EVIDENCE_INVALID") from exc
    if (
        snapshot.runtime_identity, observed.source_sha256,
        observed.source_revision_id, observed.artifact_inventory_sha256,
    ) != (
        authorization.runtime_identity, authorization.source_sha256,
        authorization.source_revision_id, authorization.artifact_inventory_sha256,
    ):
        raise PersonalLocalSearchSessionDenied("SESSION_GENERATION_SCOPE_MISMATCH")
    return paths, observed


def _verify_retention_and_ceilings(
    authorization: PersonalLocalSearchSessionAuthorization, verified_startup: object, state_root: Path,
) -> None:
    # P1 verified the terminal and retention policy above. Re-read that same
    # terminal through the no-follow helper to cap the parent session itself.
    attempt_fd = _open_directory(state_root, create=False)
    try:
        terminal_raw = _read_file_at(attempt_fd, "terminal.json")
    finally:
        os.close(attempt_fd)
    try:
        terminal = json.loads(terminal_raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        if canonical_bytes(terminal) != terminal_raw:
            raise ValueError("NONCANONICAL_TERMINAL")
        retention_expires = _parse_time(terminal["finished_at"]) + timedelta(
            days=verified_startup.retention_policy["expires_after_days"],
        )
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_RETENTION_EVIDENCE_INVALID") from exc
    _require_all((
        (_parse_time(authorization.expires_at) <= retention_expires, "SESSION_EXPIRY_EXCEEDS_GENERATION_RETENTION"),
        (authorization.max_wall_clock_seconds <= verified_startup.max_wall_clock_seconds, "SESSION_LIMIT_EXCEEDS_STARTUP"),
        (all(getattr(authorization, name) <= verified_startup.resource_ceilings[name] for name in _RESOURCE_CEILING_FIELDS), "SESSION_LIMIT_EXCEEDS_STARTUP"),
    ))


def _verified_bindings(context: _SessionBindingContext) -> tuple[object, object, object]:
    verified_startup = _verify_startup_binding(context)
    _verify_state_root_binding(context.authorization, verified_startup, context.state_root)
    _verify_implementation_and_window(context.authorization, context.direct_modality_identity_path)
    paths, observed = _verify_generation_snapshot(context)
    _verify_retention_and_ceilings(context.authorization, verified_startup, context.state_root)
    return verified_startup, paths, observed


def _open_sessions_namespace(attempts: Path, sessions_name: str, *, initialize: bool) -> int:
    attempts_fd = _open_directory(attempts, create=initialize)
    try:
        if initialize:
            _mkdir_if_absent(attempts_fd, sessions_name)
        return _open_child_directory(attempts_fd, sessions_name, error_code="SESSION_STATE_NAMESPACE_UNAVAILABLE")
    finally:
        os.close(attempts_fd)


def _mkdir_if_absent(parent_fd: int, name: str) -> None:
    try:
        os.mkdir(name, 0o700, dir_fd=parent_fd)
        os.fsync(parent_fd)
    except FileExistsError:
        pass


def _open_child_directory(parent_fd: int, name: str, *, error_code: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(name, flags, dir_fd=parent_fd)
    except OSError as exc:
        raise PersonalLocalSearchSessionDenied(error_code) from exc


def _open_session_subdir(sessions_fd: int, session_name: str, *, initialize: bool) -> int:
    if initialize:
        try:
            os.mkdir(session_name, 0o700, dir_fd=sessions_fd)
            os.fsync(sessions_fd)
        except FileExistsError as exc:
            raise PersonalLocalSearchSessionDenied("SESSION_ALREADY_INITIALIZED") from exc
    return _open_child_directory(sessions_fd, session_name, error_code="SESSION_STATE_DIRECTORY_UNAVAILABLE")


def _verify_or_initialize_session_files(
    directory_fd: int, authorization: PersonalLocalSearchSessionAuthorization, *, initialize: bool,
) -> None:
    if initialize:
        _write_once_at(directory_fd, _PARENT_FILE, authorization._raw,
                       duplicate_code="SESSION_ALREADY_INITIALIZED")
        _write_once_at(directory_fd, _LOCK_FILE, b"", duplicate_code="SESSION_ALREADY_INITIALIZED")
        return
    if _read_file_at(directory_fd, _PARENT_FILE) != authorization._raw:
        raise PersonalLocalSearchSessionDenied("SESSION_PARENT_AUTHORIZATION_MISMATCH")
    lock_fd = os.open(_LOCK_FILE, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=directory_fd)
    try:
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PersonalLocalSearchSessionDenied("SESSION_STATE_LOCK_INVALID")
    finally:
        os.close(lock_fd)


def _session_state_open(path: Path, *, initialize: bool, authorization: PersonalLocalSearchSessionAuthorization) -> int:
    sessions_fd = _open_sessions_namespace(path.parent.parent, path.parent.name, initialize=initialize)
    try:
        directory_fd = _open_session_subdir(sessions_fd, path.name, initialize=initialize)
    finally:
        os.close(sessions_fd)
    try:
        _verify_or_initialize_session_files(directory_fd, authorization, initialize=initialize)
        return directory_fd
    except BaseException:
        os.close(directory_fd)
        raise


def _load_debit_record(
    directory_fd: int, name: str, authorization: PersonalLocalSearchSessionAuthorization,
) -> tuple[object, dict[str, object]]:
    record = _parse_record(_read_file_at(directory_fd, name), _DEBIT_SCHEMA)
    debit_id, top_k = record.get("debit_id"), record.get("top_k")
    checks = (
        set(record) == _DEBIT_FIELDS,
        name == f"debit-{debit_id}.json",
        (record.get("parent_sha256"), record.get("session_id")) == (authorization.sha256, authorization.session_id),
        _is_positive_int(record.get("sequence")),
        _is_unit_int(record.get("reserved_query_budget")),
        _is_unit_int(record.get("reserved_constructor_budget")),
        _is_positive_int(top_k) and top_k <= authorization.max_top_k,
        _is_digest(record.get("query_sha256")),
    )
    if not all(checks):
        raise PersonalLocalSearchSessionDenied("SESSION_DEBIT_LEDGER_INVALID")
    return debit_id, record


def _encoding_counts_valid(attempts: object, successes: object) -> bool:
    if successes is None:
        return True
    return attempts is not None and successes <= attempts


def _validate_outcome_counters(record: dict[str, object]) -> None:
    if not all(_is_optional_unit_counter(record.get(key)) for key in _OUTCOME_COUNTER_FIELDS):
        raise PersonalLocalSearchSessionDenied("SESSION_OUTCOME_LEDGER_INVALID")
    if not _encoding_counts_valid(record.get("query_encoding_attempts"), record.get("query_encoding_successes")):
        raise PersonalLocalSearchSessionDenied("SESSION_OUTCOME_LEDGER_INVALID")


def _load_outcome_record(
    directory_fd: int, name: str, authorization: PersonalLocalSearchSessionAuthorization,
) -> tuple[object, dict[str, object]]:
    record = _parse_record(_read_file_at(directory_fd, name), _OUTCOME_SCHEMA)
    debit_id = record.get("debit_id")
    observed = [record.get(key) for key in _OUTCOME_COUNTER_FIELDS]
    invalid_by_disposition = {
        "FAILED_UNOBSERVED": observed != [None, None, None],
        "FAILED_OBSERVED": observed == [None, None, None],
        "SUCCEEDED": None in observed,
    }
    _require_all((
        (set(record) == _OUTCOME_FIELDS and name == f"outcome-{debit_id}.json", "SESSION_OUTCOME_LEDGER_INVALID"),
        ((record.get("parent_sha256"), record.get("session_id")) == (authorization.sha256, authorization.session_id), "SESSION_OUTCOME_LEDGER_INVALID"),
        (not invalid_by_disposition.get(record.get("disposition"), True), "SESSION_OUTCOME_LEDGER_INVALID"),
    ))
    _validate_outcome_counters(record)
    return debit_id, record


def _store_unique_entry(
    target: dict[object, dict[str, object]], entry_id: object, record: dict[str, object], error_code: str,
) -> None:
    if entry_id in target:
        raise PersonalLocalSearchSessionDenied(error_code)
    target[entry_id] = record


def _ledger_entry_kind(name: str) -> str | None:
    if not name.endswith(".json"):
        return None
    for prefix in ("debit", "outcome"):
        if name.startswith(f"{prefix}-"):
            return prefix
    return None


def _ingest_ledger_entry(
    directory_fd: int, name: str, authorization: PersonalLocalSearchSessionAuthorization, ledger: _LedgerState,
) -> None:
    if name in {_PARENT_FILE, _LOCK_FILE}:
        return
    kind = _ledger_entry_kind(name)
    if kind == "debit":
        debit_id, record = _load_debit_record(directory_fd, name, authorization)
        _store_unique_entry(ledger.debits, debit_id, record, "SESSION_DEBIT_LEDGER_INVALID")
    elif kind == "outcome":
        debit_id, record = _load_outcome_record(directory_fd, name, authorization)
        _store_unique_entry(ledger.outcomes, debit_id, record, "SESSION_OUTCOME_LEDGER_INVALID")
    else:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_UNEXPECTED_ENTRY")


def _load_ledger(directory_fd: int, authorization: PersonalLocalSearchSessionAuthorization):
    ledger = _LedgerState(debits={}, outcomes={})
    for name in os.listdir(directory_fd):
        _ingest_ledger_entry(directory_fd, name, authorization, ledger)
    sequences = sorted(map(operator.itemgetter("sequence"), ledger.debits.values()))
    _require_all((
        (sequences == list(range(1, len(sequences) + 1)), "SESSION_DEBIT_SEQUENCE_INVALID"),
        (len(ledger.debits) <= min(authorization.query_budget, authorization.constructor_budget), "SESSION_BUDGET_LEDGER_EXCEEDED"),
        (set(ledger.outcomes).issubset(ledger.debits), "SESSION_OUTCOME_WITHOUT_DEBIT"),
    ))
    return ledger.debits, ledger.outcomes


@dataclass
class PersonalLocalSearchSession:
    authorization: PersonalLocalSearchSessionAuthorization
    startup: object
    startup_raw: bytes
    completion_raw: bytes
    state_root: Path
    direct_modality_identity_path: Path
    _directory: Path
    _closed: bool = False
    _seal: object = None

    def __post_init__(self) -> None:
        if self._seal is not _SESSION_SEAL:
            raise TypeError("PERSONAL_LOCAL_SEARCH_SESSION_NOT_VERIFIED")

    @property
    def session_id(self) -> str:
        return self.authorization.session_id

    def _reserve(self, query: str, top_k: int) -> str:
        directory_fd = _open_directory(self._directory, create=False)
        try:
            with _locked_session_directory(directory_fd):
                if datetime.now(timezone.utc) >= _parse_time(self.authorization.expires_at):
                    raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_EXPIRED")
                debits, _ = _load_ledger(directory_fd, self.authorization)
                if len(debits) >= self.authorization.query_budget:
                    raise PersonalLocalSearchSessionDenied("SESSION_QUERY_BUDGET_EXHAUSTED")
                if len(debits) >= self.authorization.constructor_budget:
                    raise PersonalLocalSearchSessionDenied("SESSION_CONSTRUCTOR_BUDGET_EXHAUSTED")
                sequence = len(debits) + 1
                debit_id = f"{sequence:08d}-{secrets.token_hex(12)}"
                record = {
                    "schema_id": _DEBIT_SCHEMA,
                    "parent_sha256": self.authorization.sha256, "session_id": self.session_id,
                    "sequence": sequence, "debit_id": debit_id,
                    "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
                    "top_k": top_k, "reserved_query_budget": 1,
                    "reserved_constructor_budget": 1,
                    "reserved_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                }
                _write_once_at(directory_fd, f"debit-{debit_id}.json", _record_bytes(record),
                               duplicate_code="SESSION_DEBIT_REPLAY")
                return debit_id
        finally:
            os.close(directory_fd)

    def _record_outcome(self, debit_id: str, disposition: str, counts: _OutcomeCounts) -> None:
        directory_fd = _open_directory(self._directory, create=False)
        try:
            with _locked_session_directory(directory_fd):
                debits, outcomes = _load_ledger(directory_fd, self.authorization)
                if debit_id not in debits or debit_id in outcomes:
                    raise PersonalLocalSearchSessionDenied("SESSION_OUTCOME_STATE_INVALID")
                record = {
                    "schema_id": _OUTCOME_SCHEMA,
                    "parent_sha256": self.authorization.sha256, "session_id": self.session_id,
                    "debit_id": debit_id, "disposition": disposition,
                    "constructor_entries": counts.constructor_entries,
                    "query_encoding_attempts": counts.query_encoding_attempts,
                    "query_encoding_successes": counts.query_encoding_successes,
                    "recorded_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                }
                _write_once_at(directory_fd, f"outcome-{debit_id}.json", _record_bytes(record),
                               duplicate_code="SESSION_OUTCOME_REPLAY")
        finally:
            os.close(directory_fd)

    def _binding_context(self) -> _SessionBindingContext:
        return _SessionBindingContext(
            self.authorization, self.startup, self.startup_raw,
            self.completion_raw, self.state_root, self.direct_modality_identity_path,
        )

    def _build_child_authorization(self, debit_id: str, query: str, top_k: int):
        from .personal_local_search import prepare_personal_local_search_authorization

        auth = self.authorization
        child_attempt_id = f"s-{self.session_id[:12]}-{debit_id}"
        return prepare_personal_local_search_authorization(
            authorization_mode="DELEGATED_OWNER_AUTHORIZED",
            authorization_reference=f"{auth.authorization_reference}/session/{self.session_id}/attempt/{child_attempt_id}",
            authorization_id=f"s-{self.session_id[:16]}-{debit_id}", query_attempt_id=child_attempt_id,
            generation_id=auth.generation_id, revision_id=auth.revision_id, attempt_id=auth.attempt_id,
            startup_sha256=auth.startup_sha256, reservation_sha256=auth.reservation_sha256,
            build_evidence_sha256=auth.build_evidence_sha256, artifact_inventory_sha256=auth.artifact_inventory_sha256,
            runtime_identity=auth.runtime_identity, model_identity=auth.model_identity, query=query, top_k=top_k,
            max_wall_clock_seconds=auth.max_wall_clock_seconds, max_rss_bytes=auth.max_rss_bytes,
            max_mps_driver_bytes=auth.max_mps_driver_bytes, max_temp_bytes=auth.max_temp_bytes,
            expires_at=auth.expires_at,
        )

    def _record_failed_outcome(self, debit_id: str, preparation: object | None) -> None:
        try:
            if preparation is None:
                self._record_outcome(debit_id, "FAILED_UNOBSERVED", _OutcomeCounts(None, None, None))
            else:
                counts = _OutcomeCounts(
                    int(preparation.construction_gate._claimed),
                    preparation.query_encoding_attempts, preparation.query_encoding_successes,
                )
                self._record_outcome(debit_id, "FAILED_OBSERVED", counts)
        except PersonalLocalSearchSessionDenied:
            pass

    def search(self, query: str, *, top_k: int):
        if self._closed:
            raise PersonalLocalSearchSessionDenied("SESSION_CLOSED")
        if type(query) is not str or not query.strip():
            raise PersonalLocalSearchSessionDenied("SESSION_QUERY_INVALID")
        if not _is_positive_int(top_k) or top_k > self.authorization.max_top_k:
            raise PersonalLocalSearchSessionDenied("SESSION_TOP_K_INVALID")
        # Revalidate pinned implementation, source evidence, retention and expiry on every call.
        _, paths, _ = _verified_bindings(self._binding_context())
        debit_id = self._reserve(query, top_k)
        from .personal_local_search import (
            execute_prepared_personal_local_search, prepare_persistent_personal_local_search,
        )
        from .cli import _load_personal_local_search_runtime, _sample_personal_local_search_resources

        preparation = None
        try:
            child = self._build_child_authorization(debit_id, query, top_k)
            preparation = prepare_persistent_personal_local_search(
                paths=paths, authorization=child, completion_raw=self.completion_raw,
                expected_completion_sha256=self.authorization.build_evidence_sha256,
                startup_raw=self.startup_raw, expected_startup_sha256=self.authorization.startup_sha256,
                query=query,
            )
            with tempfile.TemporaryDirectory(prefix="vip-personal-local-session-query-") as temp_root:
                sample_resources = partial(_sample_personal_local_search_resources, preparation, Path(temp_root))
                preparation.construction_gate.configure_execution_budget(
                    started_monotonic=preparation.started_monotonic, resource_sampler=sample_resources,
                )
                runtime = _load_personal_local_search_runtime(
                    startup=self.startup, authorization=child,
                    construction_gate=preparation.construction_gate,
                    direct_modality_identity_path=str(self.direct_modality_identity_path),
                )
                result, evidence = execute_prepared_personal_local_search(
                    preparation, runtime, resource_sampler=sample_resources,
                )
            if datetime.now(timezone.utc) >= _parse_time(self.authorization.expires_at):
                raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_EXPIRED")
            execution = evidence.execution
            self._record_outcome(
                debit_id, "SUCCEEDED",
                _OutcomeCounts(execution.constructor_entries, execution.query_encoding_attempts, execution.query_encoding_successes),
            )
            return result, evidence
        except Exception:
            self._record_failed_outcome(debit_id, preparation)
            raise

    def close(self) -> None:
        self._closed = True


def _open_session(context: _SessionBindingContext, *, initialize: bool) -> PersonalLocalSearchSession:
    verified_startup, _, _ = _verified_bindings(context)
    directory = context.state_root / "personal-local-search-attempts" / "sessions" / context.authorization.session_id
    fd = _session_state_open(directory, initialize=initialize, authorization=context.authorization)
    try:
        with _locked_session_directory(fd):
            _load_ledger(fd, context.authorization)
    finally:
        os.close(fd)
    return PersonalLocalSearchSession(
        authorization=context.authorization, startup=verified_startup, startup_raw=context.startup_raw,
        completion_raw=context.completion_raw, state_root=context.state_root,
        direct_modality_identity_path=context.direct_modality_identity_path,
        _directory=directory, _seal=_SESSION_SEAL,
    )


def initialize_new_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization, startup: object, startup_raw: bytes,
    completion_raw: bytes, state_root: Path, direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession:
    """Initialize once from trusted local startup composition; never replace an existing session."""
    context = _SessionBindingContext(
        authorization, startup, startup_raw, completion_raw, state_root, direct_modality_identity_path,
    )
    return _open_session(context, initialize=True)


def open_existing_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization, startup: object, startup_raw: bytes,
    completion_raw: bytes, state_root: Path, direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession:
    """Reopen exact session state without creating or replenishing any authority."""
    context = _SessionBindingContext(
        authorization, startup, startup_raw, completion_raw, state_root, direct_modality_identity_path,
    )
    return _open_session(context, initialize=False)
