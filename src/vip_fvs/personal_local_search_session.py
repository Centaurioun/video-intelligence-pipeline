"""Trusted local session for cumulative, query-only Personal Local search."""
from __future__ import annotations

from collections import namedtuple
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
    "schema_id", "authorization_mode", "authorization_reference", "session_id", "generation_id",
    "revision_id", "attempt_id", "startup_sha256", "reservation_sha256", "build_evidence_sha256",
    "artifact_inventory_sha256", "source_sha256", "source_revision_id", "query_implementation_sha256",
    "session_implementation_sha256", "runtime_identity", "model_identity", "direct_modality_identity_path",
    "direct_modality_identity_sha256", "state_root_path", "state_root_device", "state_root_inode",
    "operation_scope", "issued_at", "expires_at", "max_top_k", "query_budget", "constructor_budget",
    "max_wall_clock_seconds", "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
})
_NONEMPTY_STR_FIELDS = ("session_id", "generation_id", "revision_id", "attempt_id", "source_revision_id", "runtime_identity", "model_identity")
_DIGEST_FIELDS = (
    "generation_id", "startup_sha256", "reservation_sha256", "build_evidence_sha256", "artifact_inventory_sha256",
    "source_sha256", "query_implementation_sha256", "session_implementation_sha256", "direct_modality_identity_sha256",
)
_POSITIVE_INT_FIELDS = (
    "state_root_device", "state_root_inode", "max_top_k", "query_budget", "constructor_budget",
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_BOUND_LIMITS = (("query_budget", 10000), ("constructor_budget", 10000), ("max_top_k", 1000))
_RESOURCE_CEILING_FIELDS = ("max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes")
_DEBIT_SCHEMA = "vip.personal-local.search-session-debit.v1"
_DEBIT_FIELDS = frozenset({
    "schema_id", "parent_sha256", "session_id", "sequence", "debit_id", "query_sha256",
    "top_k", "reserved_query_budget", "reserved_constructor_budget", "reserved_at",
})
_OUTCOME_SCHEMA = "vip.personal-local.search-session-outcome.v1"
_OUTCOME_FIELDS = frozenset({
    "schema_id", "parent_sha256", "session_id", "debit_id", "disposition",
    "constructor_entries", "query_encoding_attempts", "query_encoding_successes", "recorded_at",
})
_OUTCOME_COUNTER_FIELDS = ("constructor_entries", "query_encoding_attempts", "query_encoding_successes")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_SESSION_AUTH_SEAL = object()
_SESSION_SEAL = object()
_PARENT_FILE = "parent-authorization.json"
_LOCK_FILE = ".state.lock"
_SessionBindingContext = namedtuple(
    "_SessionBindingContext",
    ("authorization", "startup", "startup_raw", "completion_raw", "state_root", "direct_modality_identity_path"),
)
_OutcomeCounts = namedtuple("_OutcomeCounts", ("constructor_entries", "query_encoding_attempts", "query_encoding_successes"))
_LedgerState = namedtuple("_LedgerState", ("debits", "outcomes"))


class PersonalLocalSearchSessionDenied(ValueError):
    """A bounded Personal Local session failed its closed contract."""


def current_personal_local_search_session_implementation_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _require(ok: bool, code: str) -> None:
    if not ok:
        raise PersonalLocalSearchSessionDenied(code)


def _require_all(checks: tuple[tuple[bool, str], ...]) -> None:
    for ok, code in checks:
        _require(ok, code)


def _require_fields(value: dict[str, object], names: tuple[str, ...], predicate) -> None:
    for name in names:
        _require(predicate(value[name]), f"SESSION_{name.upper()}_INVALID")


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


def _matches(pattern: re.Pattern[str], value: object) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


_is_digest = partial(_matches, _DIGEST)
_is_identifier = partial(_matches, _ID)


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_safe_absolute_path(value: object) -> bool:
    if type(value) is not str:
        return False
    path = Path(value)
    return path.is_absolute() and ".." not in path.parts


def _is_valid_authorization_reference(value: object) -> bool:
    if not _is_nonempty_str(value) or not value.strip():
        return False
    return len(value) <= 240 and all(ord(character) >= 0x20 for character in value)


def _is_optional_unit_counter(value: object) -> bool:
    return value is None or (type(value) is int and 0 <= value <= 1)


_AUTHORIZATION_FIELD_RULES = (
    (_NONEMPTY_STR_FIELDS, _is_nonempty_str),
    (("session_id", "attempt_id"), _is_identifier),
    (_DIGEST_FIELDS, _is_digest),
    (("direct_modality_identity_path", "state_root_path"), _is_safe_absolute_path),
    (_POSITIVE_INT_FIELDS, _is_positive_int),
)


def _parse_authorization_envelope(raw: bytes, expected_sha256: str) -> dict[str, object]:
    _require(type(raw) is bytes and len(raw) <= 65536, "SESSION_AUTHORIZATION_BYTES_INVALID")
    _require_all((
        (_is_digest(expected_sha256), "SESSION_AUTHORIZATION_DIGEST_INVALID"),
        (hashlib.sha256(raw).hexdigest() == expected_sha256, "SESSION_AUTHORIZATION_DIGEST_MISMATCH"),
    ))
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_AUTHORIZATION_JSON_INVALID") from exc
    _require(type(value) is dict and set(value) == _SESSION_FIELDS, "SESSION_AUTHORIZATION_FIELDS_INVALID")
    _require(canonical_bytes(value) == raw, "SESSION_AUTHORIZATION_NONCANONICAL")
    return value


def _validate_authorization_limits_and_expiry(value: dict[str, object]) -> None:
    wall = value["max_wall_clock_seconds"]
    finite_number = type(wall) in (int, float) and math.isfinite(wall)
    _require_all((
        (not any(value[name] > limit for name, limit in _BOUND_LIMITS), "SESSION_BUDGET_OR_TOP_K_UNBOUNDED"),
        (finite_number and wall > 0, "SESSION_WALL_CLOCK_INVALID"),
    ))
    try:
        issued, expires = _parse_time(value["issued_at"]), _parse_time(value["expires_at"])
    except (TypeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_EXPIRY_INVALID") from exc
    _require(expires > issued, "SESSION_EXPIRY_INVALID")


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
        _require_all((
            (value["schema_id"] == "vip.personal-local.search-session-authorization.v1", "SESSION_AUTHORIZATION_SCHEMA_INVALID"),
            (value["authorization_mode"] == "DELEGATED_OWNER_AUTHORIZED", "SESSION_AUTHORIZATION_MODE_INVALID"),
            (_is_valid_authorization_reference(value["authorization_reference"]), "SESSION_AUTHORIZATION_REFERENCE_INVALID"),
            (value["operation_scope"] == "SEARCH_ONLY", "SESSION_AUTHORIZATION_SCOPE_INVALID"),
        ))
        for names, predicate in _AUTHORIZATION_FIELD_RULES:
            _require_fields(value, names, predicate)
        _validate_authorization_limits_and_expiry(value)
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
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "SESSION_STATE_LOCK_INVALID")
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


def _verify_startup_binding(context: _SessionBindingContext) -> object:
    from .personal_local_video import PersonalLocalStartupConfig
    auth = context.authorization
    _require(type(auth) is PersonalLocalSearchSessionAuthorization, "SESSION_AUTHORIZATION_REQUIRED")
    _require_all((
        (hashlib.sha256(context.startup_raw).hexdigest() == auth.startup_sha256, "SESSION_STARTUP_DIGEST_MISMATCH"),
        (hashlib.sha256(context.completion_raw).hexdigest() == auth.build_evidence_sha256, "SESSION_COMPLETION_DIGEST_MISMATCH"),
    ))
    try:
        verified_startup = PersonalLocalStartupConfig.from_canonical_bytes(context.startup_raw, expected_sha256=auth.startup_sha256)
    except (TypeError, ValueError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_STARTUP_INVALID") from exc
    _require(type(context.startup) is PersonalLocalStartupConfig and context.startup.sha256 == verified_startup.sha256, "SESSION_STARTUP_TYPE_OR_IDENTITY_MISMATCH")
    return verified_startup


def _verify_state_root_binding(auth: PersonalLocalSearchSessionAuthorization, verified_startup: object, state_root: Path) -> None:
    from .personal_local_video import _attempt_directory
    _require_all((
        (isinstance(state_root, Path) and state_root.is_absolute(), "SESSION_STATE_ROOT_INVALID"),
        (str(state_root) == auth.state_root_path, "SESSION_STATE_ROOT_IDENTITY_MISMATCH"),
    ))
    root_fd = _open_directory(state_root, create=False)
    try:
        root_stat = os.fstat(root_fd)
    finally:
        os.close(root_fd)
    _require_all((
        (stat.S_ISDIR(root_stat.st_mode) and (root_stat.st_dev, root_stat.st_ino) == (auth.state_root_device, auth.state_root_inode), "SESSION_STATE_ROOT_IDENTITY_MISMATCH"),
        (_attempt_directory(verified_startup, auth.attempt_id) == state_root, "SESSION_STATE_ROOT_SCOPE_MISMATCH"),
    ))


def _verify_implementation_and_window(auth: PersonalLocalSearchSessionAuthorization, direct_modality_identity_path: Path) -> None:
    from .personal_local_search import current_personal_local_search_implementation_sha256
    identity_path = Path(auth.direct_modality_identity_path)
    _require(direct_modality_identity_path == identity_path, "SESSION_MODEL_IDENTITY_PATH_MISMATCH")
    parent_fd = _open_directory(identity_path.parent, create=False)
    try:
        identity_raw = _read_file_at(parent_fd, identity_path.name, 65536)
    finally:
        os.close(parent_fd)
    now = datetime.now(timezone.utc)
    _require_all((
        (hashlib.sha256(identity_raw).hexdigest() == auth.direct_modality_identity_sha256, "SESSION_MODEL_IDENTITY_DIGEST_MISMATCH"),
        (current_personal_local_search_implementation_sha256() == auth.query_implementation_sha256, "SESSION_QUERY_IMPLEMENTATION_MISMATCH"),
        (current_personal_local_search_session_implementation_sha256() == auth.session_implementation_sha256, "SESSION_IMPLEMENTATION_MISMATCH"),
        (_parse_time(auth.issued_at) <= now < _parse_time(auth.expires_at), "SESSION_AUTHORIZATION_EXPIRED"),
    ))


def _verify_generation_snapshot(context: _SessionBindingContext) -> tuple[object, object]:
    from persistent_local_index.video_persistence import video_revision_paths
    from .ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot
    auth = context.authorization
    paths = video_revision_paths(context.state_root, auth.generation_id, auth.revision_id)
    try:
        snapshot, observed = read_persistent_personal_local_video_snapshot(
            paths, generation_id=auth.generation_id, revision_id=auth.revision_id, completion_raw=context.completion_raw,
            expected_completion_sha256=auth.build_evidence_sha256, expected_artifact_inventory_sha256=auth.artifact_inventory_sha256,
            startup_raw=context.startup_raw, expected_startup_sha256=auth.startup_sha256,
            attempt_id=auth.attempt_id, expected_reservation_sha256=auth.reservation_sha256,
        )
    except (TypeError, ValueError, OSError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_GENERATION_EVIDENCE_INVALID") from exc
    _require((snapshot.runtime_identity, observed.source_sha256, observed.source_revision_id, observed.artifact_inventory_sha256)
             == (auth.runtime_identity, auth.source_sha256, auth.source_revision_id, auth.artifact_inventory_sha256), "SESSION_GENERATION_SCOPE_MISMATCH")
    return paths, observed


def _verify_retention_and_ceilings(auth: PersonalLocalSearchSessionAuthorization, verified_startup: object, state_root: Path) -> None:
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
        retention_expires = _parse_time(terminal["finished_at"]) + timedelta(days=verified_startup.retention_policy["expires_after_days"])
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise PersonalLocalSearchSessionDenied("SESSION_RETENTION_EVIDENCE_INVALID") from exc
    _require_all((
        (_parse_time(auth.expires_at) <= retention_expires, "SESSION_EXPIRY_EXCEEDS_GENERATION_RETENTION"),
        (auth.max_wall_clock_seconds <= verified_startup.max_wall_clock_seconds, "SESSION_LIMIT_EXCEEDS_STARTUP"),
        (all(getattr(auth, name) <= verified_startup.resource_ceilings[name] for name in _RESOURCE_CEILING_FIELDS), "SESSION_LIMIT_EXCEEDS_STARTUP"),
    ))


def _verified_bindings(context: _SessionBindingContext) -> tuple[object, object, object]:
    verified_startup = _verify_startup_binding(context)
    _verify_state_root_binding(context.authorization, verified_startup, context.state_root)
    _verify_implementation_and_window(context.authorization, context.direct_modality_identity_path)
    paths, observed = _verify_generation_snapshot(context)
    _verify_retention_and_ceilings(context.authorization, verified_startup, context.state_root)
    return verified_startup, paths, observed


def _mkdir_at(parent_fd: int, name: str, *, exists_error: str | None) -> None:
    try:
        os.mkdir(name, 0o700, dir_fd=parent_fd)
        os.fsync(parent_fd)
    except FileExistsError as exc:
        if exists_error is not None:
            raise PersonalLocalSearchSessionDenied(exists_error) from exc


def _open_child_directory(parent_fd: int, name: str, *, error_code: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(name, flags, dir_fd=parent_fd)
    except OSError as exc:
        raise PersonalLocalSearchSessionDenied(error_code) from exc


def _open_sessions_namespace(attempts: Path, sessions_name: str, *, initialize: bool) -> int:
    attempts_fd = _open_directory(attempts, create=initialize)
    try:
        if initialize:
            _mkdir_at(attempts_fd, sessions_name, exists_error=None)
        return _open_child_directory(attempts_fd, sessions_name, error_code="SESSION_STATE_NAMESPACE_UNAVAILABLE")
    finally:
        os.close(attempts_fd)


def _verify_or_initialize_session_files(directory_fd: int, auth: PersonalLocalSearchSessionAuthorization, *, initialize: bool) -> None:
    if initialize:
        _write_once_at(directory_fd, _PARENT_FILE, auth._raw, duplicate_code="SESSION_ALREADY_INITIALIZED")
        _write_once_at(directory_fd, _LOCK_FILE, b"", duplicate_code="SESSION_ALREADY_INITIALIZED")
        return
    _require(_read_file_at(directory_fd, _PARENT_FILE) == auth._raw, "SESSION_PARENT_AUTHORIZATION_MISMATCH")
    lock_fd = os.open(_LOCK_FILE, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=directory_fd)
    try:
        info = os.fstat(lock_fd)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "SESSION_STATE_LOCK_INVALID")
    finally:
        os.close(lock_fd)


def _session_state_open(path: Path, *, initialize: bool, authorization: PersonalLocalSearchSessionAuthorization) -> int:
    sessions_fd = _open_sessions_namespace(path.parent.parent, path.parent.name, initialize=initialize)
    try:
        if initialize:
            _mkdir_at(sessions_fd, path.name, exists_error="SESSION_ALREADY_INITIALIZED")
        directory_fd = _open_child_directory(sessions_fd, path.name, error_code="SESSION_STATE_DIRECTORY_UNAVAILABLE")
    finally:
        os.close(sessions_fd)
    try:
        _verify_or_initialize_session_files(directory_fd, authorization, initialize=initialize)
        return directory_fd
    except BaseException:
        os.close(directory_fd)
        raise


def _load_debit_record(directory_fd: int, name: str, auth: PersonalLocalSearchSessionAuthorization) -> tuple[object, dict[str, object]]:
    record = _parse_record(_read_file_at(directory_fd, name), _DEBIT_SCHEMA)
    debit_id, top_k = record.get("debit_id"), record.get("top_k")
    q_budget, c_budget = record.get("reserved_query_budget"), record.get("reserved_constructor_budget")
    _require(all((
        set(record) == _DEBIT_FIELDS, name == f"debit-{debit_id}.json",
        (record.get("parent_sha256"), record.get("session_id")) == (auth.sha256, auth.session_id),
        _is_positive_int(record.get("sequence")), _is_digest(record.get("query_sha256")),
        type(q_budget) is int and q_budget == 1, type(c_budget) is int and c_budget == 1,
        _is_positive_int(top_k) and top_k <= auth.max_top_k,
    )), "SESSION_DEBIT_LEDGER_INVALID")
    return debit_id, record


def _load_outcome_record(directory_fd: int, name: str, auth: PersonalLocalSearchSessionAuthorization) -> tuple[object, dict[str, object]]:
    record = _parse_record(_read_file_at(directory_fd, name), _OUTCOME_SCHEMA)
    debit_id = record.get("debit_id")
    observed = [record.get(key) for key in _OUTCOME_COUNTER_FIELDS]
    _, attempts, successes = observed
    invalid_by_disposition = {
        "FAILED_UNOBSERVED": observed != [None, None, None], "FAILED_OBSERVED": observed == [None, None, None], "SUCCEEDED": None in observed,
    }
    _require(all((
        set(record) == _OUTCOME_FIELDS, name == f"outcome-{debit_id}.json",
        (record.get("parent_sha256"), record.get("session_id")) == (auth.sha256, auth.session_id),
        not invalid_by_disposition.get(record.get("disposition"), True),
        all(_is_optional_unit_counter(value) for value in observed),
        successes is None or (attempts is not None and successes <= attempts),
    )), "SESSION_OUTCOME_LEDGER_INVALID")
    return debit_id, record


def _store_unique_entry(target: dict[object, dict[str, object]], entry_id: object, record: dict[str, object], code: str) -> None:
    _require(entry_id not in target, code)
    target[entry_id] = record


def _ingest_ledger_entry(directory_fd: int, name: str, auth: PersonalLocalSearchSessionAuthorization, ledger: _LedgerState) -> None:
    if name in {_PARENT_FILE, _LOCK_FILE}:
        return
    _require(name.endswith(".json"), "SESSION_STATE_UNEXPECTED_ENTRY")
    if name.startswith("debit-"):
        debit_id, record = _load_debit_record(directory_fd, name, auth)
        _store_unique_entry(ledger.debits, debit_id, record, "SESSION_DEBIT_LEDGER_INVALID")
    elif name.startswith("outcome-"):
        debit_id, record = _load_outcome_record(directory_fd, name, auth)
        _store_unique_entry(ledger.outcomes, debit_id, record, "SESSION_OUTCOME_LEDGER_INVALID")
    else:
        raise PersonalLocalSearchSessionDenied("SESSION_STATE_UNEXPECTED_ENTRY")


def _load_ledger(directory_fd: int, auth: PersonalLocalSearchSessionAuthorization):
    ledger = _LedgerState(debits={}, outcomes={})
    for name in os.listdir(directory_fd):
        _ingest_ledger_entry(directory_fd, name, auth, ledger)
    sequences = sorted(map(operator.itemgetter("sequence"), ledger.debits.values()))
    _require_all((
        (sequences == list(range(1, len(sequences) + 1)), "SESSION_DEBIT_SEQUENCE_INVALID"),
        (len(ledger.debits) <= min(auth.query_budget, auth.constructor_budget), "SESSION_BUDGET_LEDGER_EXCEEDED"),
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
                _require(datetime.now(timezone.utc) < _parse_time(self.authorization.expires_at), "SESSION_AUTHORIZATION_EXPIRED")
                debits, _ = _load_ledger(directory_fd, self.authorization)
                _require_all((
                    (len(debits) < self.authorization.query_budget, "SESSION_QUERY_BUDGET_EXHAUSTED"),
                    (len(debits) < self.authorization.constructor_budget, "SESSION_CONSTRUCTOR_BUDGET_EXHAUSTED"),
                ))
                sequence = len(debits) + 1
                debit_id = f"{sequence:08d}-{secrets.token_hex(12)}"
                record = {
                    "schema_id": _DEBIT_SCHEMA, "parent_sha256": self.authorization.sha256, "session_id": self.session_id,
                    "sequence": sequence, "debit_id": debit_id, "top_k": top_k,
                    "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
                    "reserved_query_budget": 1, "reserved_constructor_budget": 1,
                    "reserved_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                }
                _write_once_at(directory_fd, f"debit-{debit_id}.json", _record_bytes(record), duplicate_code="SESSION_DEBIT_REPLAY")
                return debit_id
        finally:
            os.close(directory_fd)

    def _record_outcome(self, debit_id: str, disposition: str, counts: _OutcomeCounts) -> None:
        directory_fd = _open_directory(self._directory, create=False)
        try:
            with _locked_session_directory(directory_fd):
                debits, outcomes = _load_ledger(directory_fd, self.authorization)
                _require(debit_id in debits and debit_id not in outcomes, "SESSION_OUTCOME_STATE_INVALID")
                record = {
                    "schema_id": _OUTCOME_SCHEMA, "parent_sha256": self.authorization.sha256, "session_id": self.session_id,
                    "debit_id": debit_id, "disposition": disposition, "constructor_entries": counts.constructor_entries,
                    "query_encoding_attempts": counts.query_encoding_attempts,
                    "query_encoding_successes": counts.query_encoding_successes,
                    "recorded_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                }
                _write_once_at(directory_fd, f"outcome-{debit_id}.json", _record_bytes(record), duplicate_code="SESSION_OUTCOME_REPLAY")
        finally:
            os.close(directory_fd)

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
            max_mps_driver_bytes=auth.max_mps_driver_bytes, max_temp_bytes=auth.max_temp_bytes, expires_at=auth.expires_at,
        )

    def _record_failed_outcome(self, debit_id: str, preparation: object | None) -> None:
        try:
            disposition = "FAILED_UNOBSERVED" if preparation is None else "FAILED_OBSERVED"
            counts = _OutcomeCounts(None, None, None) if preparation is None else _OutcomeCounts(
                int(preparation.construction_gate._claimed), preparation.query_encoding_attempts, preparation.query_encoding_successes,
            )
            self._record_outcome(debit_id, disposition, counts)
        except PersonalLocalSearchSessionDenied:
            pass

    def search(self, query: str, *, top_k: int):
        _require_all((
            (not self._closed, "SESSION_CLOSED"),
            (type(query) is str and bool(query.strip()), "SESSION_QUERY_INVALID"),
            (_is_positive_int(top_k) and top_k <= self.authorization.max_top_k, "SESSION_TOP_K_INVALID"),
        ))
        # Revalidate pinned implementation, source evidence, retention and expiry on every call.
        context = _SessionBindingContext(self.authorization, self.startup, self.startup_raw, self.completion_raw, self.state_root, self.direct_modality_identity_path)
        _, paths, _ = _verified_bindings(context)
        debit_id = self._reserve(query, top_k)
        from .personal_local_search import execute_prepared_personal_local_search, prepare_persistent_personal_local_search
        from .cli import _load_personal_local_search_runtime, _sample_personal_local_search_resources
        preparation = None
        try:
            child = self._build_child_authorization(debit_id, query, top_k)
            preparation = prepare_persistent_personal_local_search(
                paths=paths, authorization=child, completion_raw=self.completion_raw, expected_completion_sha256=self.authorization.build_evidence_sha256,
                startup_raw=self.startup_raw, expected_startup_sha256=self.authorization.startup_sha256, query=query,
            )
            with tempfile.TemporaryDirectory(prefix="vip-personal-local-session-query-") as temp_root:
                sample_resources = partial(_sample_personal_local_search_resources, preparation, Path(temp_root))
                preparation.construction_gate.configure_execution_budget(started_monotonic=preparation.started_monotonic, resource_sampler=sample_resources)
                runtime = _load_personal_local_search_runtime(
                    startup=self.startup, authorization=child, construction_gate=preparation.construction_gate,
                    direct_modality_identity_path=str(self.direct_modality_identity_path),
                )
                result, evidence = execute_prepared_personal_local_search(preparation, runtime, resource_sampler=sample_resources)
            _require(datetime.now(timezone.utc) < _parse_time(self.authorization.expires_at), "SESSION_AUTHORIZATION_EXPIRED")
            ex = evidence.execution
            self._record_outcome(debit_id, "SUCCEEDED", _OutcomeCounts(ex.constructor_entries, ex.query_encoding_attempts, ex.query_encoding_successes))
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
        authorization=context.authorization, startup=verified_startup, startup_raw=context.startup_raw, completion_raw=context.completion_raw,
        state_root=context.state_root, direct_modality_identity_path=context.direct_modality_identity_path, _directory=directory, _seal=_SESSION_SEAL,
    )


def initialize_new_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization, startup: object, startup_raw: bytes,
    completion_raw: bytes, state_root: Path, direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession:
    """Initialize once from trusted local startup composition; never replace an existing session."""
    return _open_session(_SessionBindingContext(authorization, startup, startup_raw, completion_raw, state_root, direct_modality_identity_path), initialize=True)


def open_existing_authorized_session(
    *, authorization: PersonalLocalSearchSessionAuthorization, startup: object, startup_raw: bytes,
    completion_raw: bytes, state_root: Path, direct_modality_identity_path: Path,
) -> PersonalLocalSearchSession:
    """Reopen exact session state without creating or replenishing any authority."""
    return _open_session(_SessionBindingContext(authorization, startup, startup_raw, completion_raw, state_root, direct_modality_identity_path), initialize=False)
