"""Append-only checksummed delta WAL helpers for MultiSourceRunJournal."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, BinaryIO, Mapping

from .multi_source_state_lock import (
    DEFAULT_MAX_STATE_BYTES,
    ensure_dir_nofollow,
    read_regular_file_bytes,
)

WAL_SCHEMA = "vip_fvs.multi_source_run_journal_wal.v1"
VALID_STATES = frozenset({"PENDING", "COMPLETE", "FAILED", "DEFERRED"})
_WAL_KEYS = frozenset({"schema", "seq", "operation_id", "state", "error", "record_sha256"})
_BODY_KEYS = ("schema", "seq", "operation_id", "state", "error")
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_LINK_ERRNOS = frozenset({errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)})


def wal_path_for(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.name}.wal")


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fsync_dir(directory: Path) -> None:
    dir_fd = os.open(directory, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _record_digest(body: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical_json_bytes(body)).hexdigest()


def encode_wal_record(seq: int, operation_id: str, state: str, error: str | None) -> bytes:
    body = {
        "schema": WAL_SCHEMA,
        "seq": seq,
        "operation_id": operation_id,
        "state": state,
        "error": error,
    }
    record = dict(body, record_sha256=_record_digest(body))
    return canonical_json_bytes(record) + b"\n"


@dataclass(frozen=True)
class WalReplayState:
    last_seq: int = 0
    valid_bytes: int = 0
    has_incomplete_tail: bool = False
    entry_count: int = 0


def _decode_wal_line(raw_line: bytes, refusal_cls: type[Exception]) -> dict[str, Any]:
    try:
        parsed = json.loads(raw_line.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise refusal_cls(f"invalid journal wal record: {exc}") from exc
    if not isinstance(parsed, dict) or set(parsed) != _WAL_KEYS:
        raise refusal_cls("invalid journal wal record: closed schema mismatch")
    return parsed


def _check_wal_state(state: Any) -> str | None:
    if not isinstance(state, str) or state not in VALID_STATES:
        return "invalid wal operation state"
    return None


def _check_wal_metadata(raw: Mapping[str, Any], last_seq: int) -> str | None:
    if raw["schema"] != WAL_SCHEMA:
        return "wal schema mismatch"
    seq = raw["seq"]
    if type(seq) is not int or seq <= last_seq:
        return "non-monotonic wal seq"
    return _check_wal_state(raw["state"])


def _check_wal_target(raw: Mapping[str, Any], records: Mapping[str, Any]) -> str | None:
    op_id = raw["operation_id"]
    if not isinstance(op_id, str) or op_id not in records:
        return "unknown wal operation_id"
    error = raw["error"]
    if error is not None and not isinstance(error, str):
        return "invalid wal error field"
    return None


def _check_wal_digest(raw: Mapping[str, Any]) -> str | None:
    digest = raw["record_sha256"]
    body = {key: raw[key] for key in _BODY_KEYS}
    if not isinstance(digest, str) or digest != _record_digest(body):
        return "wal record_sha256 mismatch"
    return None


def _validate_wal_record(
    raw: Mapping[str, Any],
    last_seq: int,
    records: Mapping[str, Any],
    refusal_cls: type[Exception],
) -> None:
    reason = (
        _check_wal_metadata(raw, last_seq)
        or _check_wal_target(raw, records)
        or _check_wal_digest(raw)
    )
    if reason is not None:
        raise refusal_cls(f"invalid journal wal record: {reason}")


def reject_orphan_wal(wal_path: Path, refusal_cls: type[Exception]) -> WalReplayState:
    try:
        os.lstat(wal_path)
    except FileNotFoundError:
        return WalReplayState()
    except OSError as exc:
        raise refusal_cls(f"unable to inspect journal wal: {exc}") from exc
    raise refusal_cls("orphan journal wal without base snapshot")


def replay_wal(
    wal_path: Path,
    records: Mapping[str, Any],
    refusal_cls: type[Exception],
    *,
    max_bytes: int = DEFAULT_MAX_STATE_BYTES,
) -> WalReplayState:
    try:
        data = read_regular_file_bytes(wal_path, max_bytes=max_bytes, code_prefix="JOURNAL_WAL")
    except FileNotFoundError:
        return WalReplayState()
    except (OSError, ValueError) as exc:
        raise refusal_cls(f"unable to read journal wal: {exc}") from exc
    chunks = data.split(b"\n")
    committed = chunks[:-1]
    has_tail = bool(chunks[-1])
    last_seq = 0
    valid_bytes = 0
    for raw_line in committed:
        parsed = _decode_wal_line(raw_line, refusal_cls)
        _validate_wal_record(parsed, last_seq, records, refusal_cls)
        record = records[parsed["operation_id"]]
        record.state = parsed["state"]
        record.error = parsed["error"]
        last_seq = parsed["seq"]
        valid_bytes += len(raw_line) + 1
    return WalReplayState(
        last_seq=last_seq,
        valid_bytes=valid_bytes,
        has_incomplete_tail=has_tail,
        entry_count=len(committed),
    )


def _open_regular_wal_fd(wal_path: Path, flags: int) -> int:
    try:
        fd = os.open(os.fspath(wal_path), flags | _O_NOFOLLOW | _O_CLOEXEC, 0o600)
    except OSError as exc:
        if exc.errno in _LINK_ERRNOS:
            raise ValueError("JOURNAL_WAL_SYMLINK_REFUSED") from exc
        raise
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("JOURNAL_WAL_NOT_REGULAR_FILE")
        if info.st_nlink != 1:
            raise ValueError("JOURNAL_WAL_HARDLINK_REFUSED")
    except Exception:
        os.close(fd)
        raise
    return fd


class JournalWalWriter:
    """Append-only WAL writer with per-record fsync and single creation dir-fsync."""

    def __init__(
        self,
        wal_path: Path,
        state: WalReplayState,
        refusal_cls: type[Exception] | None = None,
    ) -> None:
        self.wal_path = wal_path
        self.state = state
        self._refusal_cls = refusal_cls
        self._stream: BinaryIO | None = None
        self.dirty = False

    def _open_stream(self, existed: bool) -> BinaryIO:
        if existed and self.state.has_incomplete_tail:
            fd = _open_regular_wal_fd(self.wal_path, os.O_RDWR)
            stream = os.fdopen(fd, "r+b")
            stream.truncate(self.state.valid_bytes)
            stream.flush()
            os.fsync(stream.fileno())
            stream.seek(0, os.SEEK_END)
            return stream
        fd = _open_regular_wal_fd(self.wal_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        return os.fdopen(fd, "ab")

    def _ensure_open(self) -> BinaryIO:
        if self._stream is not None:
            return self._stream
        ensure_dir_nofollow(self.wal_path.parent, code_prefix="JOURNAL_WAL")
        try:
            os.lstat(self.wal_path)
            existed = True
        except FileNotFoundError:
            existed = False
        self._stream = self._open_stream(existed)
        if not existed:
            fsync_dir(self.wal_path.parent)
        return self._stream

    def append(self, operation_id: str, state: str, error: str | None) -> int:
        try:
            stream = self._ensure_open()
            next_seq = self.state.last_seq + 1
            line = encode_wal_record(next_seq, operation_id, state, error)
            stream.write(line)
            stream.flush()
            os.fsync(stream.fileno())
        except (OSError, ValueError) as exc:
            if self._refusal_cls is not None:
                raise self._refusal_cls(f"failed to persist journal wal: {exc}") from exc
            raise
        self.state = WalReplayState(
            last_seq=next_seq,
            valid_bytes=self.state.valid_bytes + len(line),
            has_incomplete_tail=False,
            entry_count=self.state.entry_count + 1,
        )
        self.dirty = True
        return self.state.entry_count

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None

    def remove(self) -> None:
        self.close()
        try:
            self.wal_path.unlink()
        except FileNotFoundError:
            pass
        self.state = WalReplayState()
        self.dirty = False
