"""Append-only hash-chained sealed catalog journal for media derivatives."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from gate0.canonical_json import canonical_bytes

CATALOG_SCHEMA_ID = "vip-ui04-derivative-catalog.v1"
CATALOG_SNAPSHOT_NAME = "catalog.json"
CATALOG_WAL_NAME = "catalog.wal.ndjson"
CATALOG_SNAPSHOT_MAX_BYTES = 16 * 1024 * 1024
CATALOG_WAL_MAX_LINE_BYTES = 64 * 1024
CATALOG_WAL_FIELDS = frozenset(
    {"derivative_id", "entry", "prev_seal_sha256", "seal_sha256"}
)
_SNAPSHOT_FIELDS = frozenset({"schema_id", "entries", "seal_sha256"})
_GENESIS_CATALOG_BODY = {"schema_id": CATALOG_SCHEMA_ID, "entries": {}}
GENESIS_CATALOG_SEAL = hashlib.sha256(
    canonical_bytes(_GENESIS_CATALOG_BODY)
).hexdigest()


@dataclass(frozen=True)
class CatalogState:
    path: Path
    body: dict[str, object]
    head_seal: str
    has_store: bool
    wal_superseded: bool = False


def stat_identity(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _snapshot_fields_valid(value: object) -> bool:
    if type(value) is not dict:
        return False
    if set(value) != _SNAPSHOT_FIELDS:
        return False
    return value["schema_id"] == CATALOG_SCHEMA_ID


def _snapshot_types_valid(value: dict[str, object]) -> bool:
    return type(value["entries"]) is dict and type(value["seal_sha256"]) is str


def read_snapshot_catalog(
    authority: object,
    read_cache_file: Callable[..., bytes],
) -> tuple[dict[str, object], str]:
    raw = read_cache_file(
        authority, CATALOG_SNAPSHOT_NAME, max_bytes=CATALOG_SNAPSHOT_MAX_BYTES
    )
    value = json.loads(raw)
    _require(_snapshot_fields_valid(value), "invalid snapshot schema")
    _require(_snapshot_types_valid(value), "invalid snapshot types")
    body = {"schema_id": value["schema_id"], "entries": dict(value["entries"])}
    expected = hashlib.sha256(canonical_bytes(body)).hexdigest()
    _require(value["seal_sha256"] == expected, "invalid snapshot seal")
    _require(canonical_bytes(value) == raw, "non-canonical snapshot")
    return body, expected


def _pop_next_wal_line(buf: bytearray) -> bytes | None:
    nl = buf.find(b"\n")
    if nl < 0:
        return None
    _require(0 < nl <= CATALOG_WAL_MAX_LINE_BYTES, "invalid wal line length")
    line = bytes(buf[:nl])
    del buf[: nl + 1]
    return line


def _drain_wal_buffer(buf: bytearray, lines: list[bytes]) -> None:
    line = _pop_next_wal_line(buf)
    while line is not None:
        lines.append(line)
        line = _pop_next_wal_line(buf)
    _require(len(buf) <= CATALOG_WAL_MAX_LINE_BYTES, "unterminated wal line")


def _check_regular_file(info: os.stat_result) -> None:
    is_reg = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    _require(is_reg and info.st_size >= 0, "invalid wal file")


def _stream_wal_fd(file_fd: int) -> tuple[list[bytes], bytearray, int]:
    lines: list[bytes] = []
    buf = bytearray()
    total = 0
    chunk = os.read(file_fd, 65_536)
    while chunk:
        total += len(chunk)
        buf.extend(chunk)
        _drain_wal_buffer(buf, lines)
        chunk = os.read(file_fd, 65_536)
    return lines, buf, total


def _close_fd(fd: int) -> None:
    if fd >= 0:
        os.close(fd)


def read_wal_lines(authority: object) -> list[bytes]:
    from .media_presentation import _open_admitted_root

    root_fd = file_fd = -1
    try:
        root_fd = _open_admitted_root(authority, "cache")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(CATALOG_WAL_NAME, flags, dir_fd=root_fd)
        before = os.fstat(file_fd)
        _check_regular_file(before)
        lines, buf, total = _stream_wal_fd(file_fd)
        after = os.fstat(file_fd)
        _require(not buf and total == before.st_size, "truncated wal")
        _require(stat_identity(before) == stat_identity(after), "unstable wal")
        return lines
    finally:
        _close_fd(file_fd)
        _close_fd(root_fd)


def _wal_record_types_valid(record: dict[str, object]) -> bool:
    pair_a = type(record["derivative_id"]) is str and type(record["entry"]) is dict
    pair_b = type(record["prev_seal_sha256"]) is str and type(record["seal_sha256"]) is str
    return pair_a and pair_b


def parse_wal_record(line: bytes) -> tuple[str, dict[str, object], str, str]:
    record = json.loads(line)
    shape_ok = type(record) is dict and set(record) == CATALOG_WAL_FIELDS
    _require(shape_ok, "invalid wal record shape")
    _require(_wal_record_types_valid(record), "invalid wal record values")
    derivative_id = record["derivative_id"]
    entry = record["entry"]
    prev_seal = record["prev_seal_sha256"]
    seal = record["seal_sha256"]
    body = {"derivative_id": derivative_id, "entry": entry, "prev_seal_sha256": prev_seal}
    expected = hashlib.sha256(canonical_bytes(body)).hexdigest()
    _require(seal == expected and canonical_bytes(record) == line, "invalid wal seal")
    return derivative_id, entry, prev_seal, seal


def replay_wal_lines(
    lines: list[bytes],
    expected_prev: str,
) -> tuple[dict[str, object], str]:
    entries: dict[str, object] = {}
    head = expected_prev
    for line in lines:
        derivative_id, entry, prev_seal, seal = parse_wal_record(line)
        _require(prev_seal == head, "broken wal hash chain")
        entries[derivative_id] = entry
        head = seal
    return entries, head


def _make_state(
    snapshot_path: Path,
    entries: dict[str, object],
    head_seal: str,
    wal_superseded: bool = False,
) -> CatalogState:
    body = {"schema_id": CATALOG_SCHEMA_ID, "entries": entries}
    return CatalogState(snapshot_path, body, head_seal, True, wal_superseded)


def _merge_wal_into_state(
    snapshot_path: Path,
    base_entries: dict[str, object],
    base_head: str,
    lines: list[bytes],
) -> CatalogState:
    if not lines:
        return _make_state(snapshot_path, base_entries, base_head)
    _, _, first_prev, _ = parse_wal_record(lines[0])
    superseded = first_prev == GENESIS_CATALOG_SEAL and base_head != GENESIS_CATALOG_SEAL
    if superseded:
        replay_wal_lines(lines, GENESIS_CATALOG_SEAL)
        return _make_state(snapshot_path, base_entries, base_head, wal_superseded=True)
    wal_entries, wal_head = replay_wal_lines(lines, base_head)
    merged = {**base_entries, **wal_entries}
    return _make_state(snapshot_path, merged, wal_head)


def _load_snapshot_entries(
    authority: object,
    read_cache_file: Callable[..., bytes],
    has_snapshot: bool,
) -> tuple[dict[str, object], str]:
    if not has_snapshot:
        return {}, GENESIS_CATALOG_SEAL
    snap_body, head_seal = read_snapshot_catalog(authority, read_cache_file)
    return dict(snap_body["entries"]), head_seal


def load_catalog_state(
    authority: object,
    read_cache_file: Callable[..., bytes],
) -> CatalogState:
    cache_dir = Path(authority.cache_root)
    snapshot_path = cache_dir / CATALOG_SNAPSHOT_NAME
    has_snapshot = os.path.lexists(snapshot_path)
    has_wal = os.path.lexists(cache_dir / CATALOG_WAL_NAME)
    if not has_snapshot and not has_wal:
        body = {"schema_id": CATALOG_SCHEMA_ID, "entries": {}}
        return CatalogState(snapshot_path, body, GENESIS_CATALOG_SEAL, False)
    entries, head_seal = _load_snapshot_entries(authority, read_cache_file, has_snapshot)
    if not has_wal:
        return _make_state(snapshot_path, entries, head_seal)
    lines = read_wal_lines(authority)
    return _merge_wal_into_state(snapshot_path, entries, head_seal, lines)


def build_wal_batch(
    records: list[tuple[str, bytes, dict[str, object]]],
    head_seal: str,
) -> bytes:
    lines: list[bytes] = []
    prev_seal = head_seal
    for derivative_id, _raw, entry in records:
        body = {
            "derivative_id": derivative_id,
            "entry": entry,
            "prev_seal_sha256": prev_seal,
        }
        seal = hashlib.sha256(canonical_bytes(body)).hexdigest()
        lines.append(canonical_bytes({**body, "seal_sha256": seal}) + b"\n")
        prev_seal = seal
    return b"".join(lines)


def _write_all(fd: int, payload: bytes) -> None:
    view = memoryview(payload)
    written = 0
    while written < len(view):
        step = os.write(fd, view[written:])
        if step <= 0:
            raise OSError("short write to catalog journal")
        written += step


def _truncate_wal_fd(wal_fd: int, original_size: int) -> None:
    if wal_fd < 0:
        return
    with suppress(OSError):
        os.ftruncate(wal_fd, original_size)
        os.fsync(wal_fd)


def _unlink_created_wal(root_fd: int, created: bool) -> None:
    if not created:
        return
    with suppress(OSError):
        os.unlink(CATALOG_WAL_NAME, dir_fd=root_fd)


def _open_wal_for_append(root_fd: int, *, replace_wal: bool) -> tuple[int, bool]:
    if replace_wal:
        with suppress(FileNotFoundError):
            os.unlink(CATALOG_WAL_NAME, dir_fd=root_fd)
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(CATALOG_WAL_NAME, flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=root_fd)
        return fd, True
    except FileExistsError:
        return os.open(CATALOG_WAL_NAME, flags, dir_fd=root_fd), False


def _validate_append_fd(wal_fd: int) -> int:
    info = os.fstat(wal_fd)
    is_reg = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    _require(is_reg, "invalid wal file")
    return info.st_size


def append_catalog_journal(
    authority: object,
    payload: bytes,
    *,
    replace_wal: bool = False,
) -> None:
    from .media_presentation import _open_admitted_root

    root_fd = _open_admitted_root(authority, "cache")
    wal_fd, original_size, created = -1, 0, False
    try:
        wal_fd, created = _open_wal_for_append(root_fd, replace_wal=replace_wal)
        original_size = _validate_append_fd(wal_fd)
        os.lseek(wal_fd, 0, os.SEEK_END)
        _write_all(wal_fd, payload)
        os.fsync(wal_fd)
    except Exception:
        _truncate_wal_fd(wal_fd, original_size)
        _unlink_created_wal(root_fd, created)
        raise
    finally:
        _close_fd(wal_fd)
        os.close(root_fd)
