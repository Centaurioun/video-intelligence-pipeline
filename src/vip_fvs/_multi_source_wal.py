"""Append-only checksummed delta WAL helpers for MultiSourceRunJournal."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Any, BinaryIO, Mapping

WAL_SCHEMA = "vip_fvs.multi_source_run_journal_wal.v1"
VALID_STATES = frozenset({"PENDING", "COMPLETE", "FAILED", "DEFERRED"})
_WAL_KEYS = frozenset({"schema", "seq", "operation_id", "state", "error", "record_sha256"})
_BODY_KEYS = ("schema", "seq", "operation_id", "state", "error")


def wal_path_for(journal_path: Path) -> Path:
    return journal_path.with_name(f"{journal_path.name}.wal")


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fsync_dir(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError:
        pass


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
    if wal_path.exists():
        raise refusal_cls("orphan journal wal without base snapshot")
    return WalReplayState()


def replay_wal(
    wal_path: Path,
    records: Mapping[str, Any],
    refusal_cls: type[Exception],
) -> WalReplayState:
    if not wal_path.exists():
        return WalReplayState()
    try:
        data = wal_path.read_bytes()
    except OSError as exc:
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


class JournalWalWriter:
    """Append-only WAL writer with configurable fsync batching and single creation dir-fsync."""

    def __init__(self, wal_path: Path, state: WalReplayState, *, auto_flush: bool = True) -> None:
        self.wal_path = wal_path
        self.state = state
        self._auto_flush = auto_flush
        self._stream: BinaryIO | None = None
        self._pending = bytearray()
        self.dirty = False

    def _open_stream(self, existed: bool) -> BinaryIO:
        if existed and self.state.has_incomplete_tail:
            stream = self.wal_path.open("r+b")
            stream.truncate(self.state.valid_bytes)
            stream.flush()
            os.fsync(stream.fileno())
            stream.seek(0, os.SEEK_END)
            return stream
        return self.wal_path.open("ab")

    def _ensure_open(self) -> BinaryIO:
        if self._stream is not None:
            return self._stream
        self.wal_path.parent.mkdir(parents=True, exist_ok=True)
        existed = self.wal_path.exists()
        self._stream = self._open_stream(existed)
        if not existed:
            fsync_dir(self.wal_path.parent)
        return self._stream

    def flush(self) -> None:
        if not self._pending:
            return
        stream = self._ensure_open()
        stream.write(self._pending)
        stream.flush()
        os.fsync(stream.fileno())
        self._pending.clear()

    def append(self, operation_id: str, state: str, error: str | None) -> int:
        next_seq = self.state.last_seq + 1
        line = encode_wal_record(next_seq, operation_id, state, error)
        self._pending.extend(line)
        self.state = WalReplayState(
            last_seq=next_seq,
            valid_bytes=self.state.valid_bytes + len(line),
            has_incomplete_tail=False,
            entry_count=self.state.entry_count + 1,
        )
        self.dirty = True
        if self._auto_flush:
            self.flush()
        return self.state.entry_count

    def close(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None

    def remove(self) -> None:
        self.close()
        self._pending.clear()
        try:
            self.wal_path.unlink()
        except FileNotFoundError:
            pass
        self.state = WalReplayState()
        self.dirty = False
