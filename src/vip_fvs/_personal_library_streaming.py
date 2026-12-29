"""Streaming SHA-256 verification, memmap loading, and bounded metadata helpers."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Any, Iterable, Iterator

from gate0.canonical_json import canonical_bytes


# Finite default bounds for JSON metadata reads and publication history scans.
# Callers working with larger personal libraries must pass explicit finite
# overrides rather than relying on unbounded reads or full-directory scans.
DEFAULT_MAX_RECORD_BYTES = 8_000_000
DEFAULT_MAX_MANIFEST_BYTES = 4_000_000
DEFAULT_MAX_HISTORY_RECORDS = 256

_STREAM_CHUNK_BYTES = 1024 * 1024
_FLOAT32_BYTES = 4


def validate_positive_bound(value: object, error_code: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(error_code)
    return value


def fstat_tuple_from_stat(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def open_regular_fd(path: Path) -> int:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    return os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)


def regular_fstat(fd: int) -> tuple[int, int, int, int, int]:
    meta = os.fstat(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return fstat_tuple_from_stat(meta)


def read_regular_file(path: Path, limit: int = DEFAULT_MAX_RECORD_BYTES) -> bytes:
    bound = validate_positive_bound(limit, "PUBLICATION_METADATA")
    fd = open_regular_fd(path)
    with os.fdopen(fd, "rb") as handle:
        size = regular_fstat(fd)[2]
        if size > bound:
            raise ValueError("PUBLICATION_METADATA")
        raw = handle.read(bound + 1)
        if len(raw) != size:
            raise ValueError("PUBLICATION_CHANGED")
        return raw


def _next_chunk_size(total: int, max_bytes: int | None) -> int:
    if max_bytes is None:
        return _STREAM_CHUNK_BYTES
    return min(_STREAM_CHUNK_BYTES, max_bytes + 1 - total)


def _check_stream_limit(total: int, max_bytes: int | None) -> None:
    if max_bytes is not None and total > max_bytes:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")


def stream_fd_digest(fd: int, max_bytes: int | None = None) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, _next_chunk_size(total, max_bytes))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        _check_stream_limit(total, max_bytes)
        digest.update(block)


def _assert_unchanged_fstat(
    fd: int,
    before: tuple[int, int, int, int, int],
    total: int,
    error_code: str,
) -> None:
    after = fstat_tuple_from_stat(os.fstat(fd))
    if after != before or total != before[2]:
        raise ValueError(error_code)


def stream_file_digest(path: Path) -> tuple[str, int]:
    fd = open_regular_fd(path)
    try:
        before = regular_fstat(fd)
        digest, total = stream_fd_digest(fd)
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
        return digest, total
    finally:
        os.close(fd)


def _matrix_cols(total: int, rows: int) -> int:
    row_bytes = rows * _FLOAT32_BYTES
    if rows <= 0 or total % row_bytes != 0:
        raise ValueError("VECTOR_SHAPE_INVALID")
    return total // row_bytes


def _map_verified_matrix(handle: Any, total: int, rows: int, np_mod: Any) -> Any:
    cols = _matrix_cols(total, rows)
    if total == 0:
        matrix = np_mod.empty((rows, 0), dtype="<f4")
        matrix.setflags(write=False)
        return matrix
    handle.seek(0)
    return np_mod.memmap(handle, dtype="<f4", mode="r", shape=(rows, cols))


def load_verified_matrix(path: Path, expected_sha256: str, rows: int) -> Any:
    import numpy as np

    fd = open_regular_fd(path)
    with os.fdopen(fd, "rb") as handle:
        before = regular_fstat(fd)
        digest, total = stream_fd_digest(fd)
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
        if digest != expected_sha256:
            raise ValueError("VECTOR_CHANGED")
        return _map_verified_matrix(handle, total, rows, np)


def validate_manifest_size(
    raw: object,
    max_bytes: int = DEFAULT_MAX_MANIFEST_BYTES,
) -> None:
    if type(raw) is not bytes or not raw:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    bound = validate_positive_bound(max_bytes, "LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    if len(raw) > bound:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")


def validate_artifact_bound(max_artifact_bytes: int | None) -> None:
    if max_artifact_bytes is None:
        return
    if type(max_artifact_bytes) is not int or max_artifact_bytes <= 0:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID")


def _assert_artifact_meta(before: os.stat_result, expected_size: int) -> None:
    is_regular = stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    if not is_regular or before.st_size != expected_size:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_METADATA_MISMATCH")


def verify_artifact_fd(
    fd: int,
    expected_size: int,
    expected_sha256: str,
    max_bytes: int | None,
) -> None:
    before = os.fstat(fd)
    _assert_artifact_meta(before, expected_size)
    digest, total = stream_fd_digest(fd, max_bytes)
    _assert_unchanged_fstat(
        fd,
        fstat_tuple_from_stat(before),
        total,
        "LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ",
    )
    if total != expected_size or digest != expected_sha256:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_DIGEST_MISMATCH")


def _peek_current_token(directory: Path, digest_re: re.Pattern[str]) -> str | None:
    current_path = directory / "current"
    if not os.path.lexists(current_path) or current_path.is_symlink():
        return None
    try:
        raw = read_regular_file(current_path, 4096)
        text = raw.decode("ascii")
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return text if digest_re.fullmatch(text) is not None else None


def _prioritize_current(
    candidates: list[str],
    current_token: str | None,
) -> list[str]:
    if current_token is None or current_token not in candidates:
        return candidates
    return [current_token, *(item for item in candidates if item != current_token)]


def _is_record_candidate(name: str, digest_re: re.Pattern[str]) -> bool:
    if name in {"current", ".publisher.lock"}:
        return False
    return digest_re.fullmatch(name) is not None


def _append_bounded_candidate(
    candidates: list[str],
    name: str,
    max_records: int,
) -> None:
    if len(candidates) >= max_records:
        raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
    candidates.append(name)


def _collect_bounded_record_names(
    entries: Any,
    max_records: int,
    digest_re: re.Pattern[str],
) -> list[str]:
    candidates: list[str] = []
    for entry in entries:
        if _is_record_candidate(entry.name, digest_re):
            _append_bounded_candidate(candidates, entry.name, max_records)
    candidates.sort()
    return candidates


def _scan_record_names(
    directory: Path,
    max_records: int,
    digest_re: re.Pattern[str],
) -> list[str]:
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.scandir(dir_fd) as entries:
            return _collect_bounded_record_names(entries, max_records, digest_re)
    finally:
        os.close(dir_fd)


def ordered_manifest_candidates(
    directory: Path,
    max_records: int,
    digest_re: re.Pattern[str],
) -> list[str]:
    bound = validate_positive_bound(max_records, "GENERATION_DIRECTORY_BOUND_INVALID")
    candidates = _scan_record_names(directory, bound, digest_re)
    return _prioritize_current(candidates, _peek_current_token(directory, digest_re))


_SIDECAR_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")


@dataclass(frozen=True, slots=True)
class PublicationBounds:
    """Explicit finite bounds for publication record, manifest, and history reads."""

    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES
    max_manifest_bytes: int | None = None
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS


@dataclass(frozen=True, slots=True)
class SidecarRef:
    """Digest-bound reference to a canonical JSONL sidecar file."""

    relative_path: str
    sha256: str
    byte_count: int
    line_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "sha256": self.sha256,
            "byte_count": self.byte_count,
            "line_count": self.line_count,
        }


def _extract_publication_bounds(source: object) -> tuple[object, object, object]:
    bounds = getattr(source, "publication_bounds", None)
    if isinstance(bounds, PublicationBounds):
        return bounds.max_record_bytes, bounds.max_manifest_bytes, bounds.max_history_records
    return (
        getattr(source, "max_record_bytes", DEFAULT_MAX_RECORD_BYTES),
        getattr(source, "max_manifest_bytes", None),
        getattr(source, "max_history_records", DEFAULT_MAX_HISTORY_RECORDS),
    )


def publication_limit_kwargs(source: object) -> dict[str, Any]:
    """Extract non-default publication limit kwargs from a service or view object."""
    max_rec, max_man, max_hist = _extract_publication_bounds(source)
    result: dict[str, Any] = {}
    if max_rec != DEFAULT_MAX_RECORD_BYTES:
        result["max_record_bytes"] = max_rec
    if max_man is not None:
        result["max_manifest_bytes"] = max_man
    if max_hist != DEFAULT_MAX_HISTORY_RECORDS:
        result["max_history_records"] = max_hist
    return result


_ALLOWED_LIMIT_KEYS = frozenset({"max_record_bytes", "max_manifest_bytes", "max_history_records"})


def _resolve_record_bound(value: object, *, allow_none: bool) -> int:
    if value is None and allow_none:
        return DEFAULT_MAX_RECORD_BYTES
    return validate_positive_bound(value, "GENERATION_RECORD_BOUND_INVALID")


def _resolve_manifest_bound(record_limit: int, value: object) -> int:
    if value is not None:
        return validate_positive_bound(value, "GENERATION_RECORD_BOUND_INVALID")
    if record_limit > DEFAULT_MAX_RECORD_BYTES:
        return record_limit
    return DEFAULT_MAX_MANIFEST_BYTES


def parse_publication_bounds(
    bounds: PublicationBounds | None,
    kwargs: dict[str, Any],
    *,
    caller: str,
    allow_none_record: bool = True,
) -> tuple[int, int, int]:
    """Validate and resolve finite (record, manifest, history) limits from bounds or kwargs."""
    unknown = set(kwargs) - _ALLOWED_LIMIT_KEYS
    if unknown:
        bad_key = sorted(unknown)[0]
        raise TypeError(f"{caller}() got an unexpected keyword argument {bad_key!r}")
    base = PublicationBounds() if bounds is None else bounds
    if type(base) is not PublicationBounds:
        raise ValueError("GENERATION_RECORD_BOUND_INVALID")
    rec_limit = _resolve_record_bound(
        kwargs.get("max_record_bytes", base.max_record_bytes), allow_none=allow_none_record
    )
    man_limit = _resolve_manifest_bound(
        rec_limit, kwargs.get("max_manifest_bytes", base.max_manifest_bytes)
    )
    hist_limit = validate_positive_bound(
        kwargs.get("max_history_records", base.max_history_records),
        "GENERATION_DIRECTORY_BOUND_INVALID",
    )
    return rec_limit, man_limit, hist_limit


def _fsync_dir(directory: Path) -> None:
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _assert_real_directory(path: Path) -> None:
    if path.is_symlink() or path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")


def _ensure_safe_sidecar_subdir(directory: Path, subdir_name: str, *, create: bool) -> Path:
    _assert_real_directory(directory)
    subdir = directory / subdir_name
    if subdir.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if create:
        subdir.mkdir(mode=0o700, exist_ok=True)
        _fsync_dir(directory)
    _assert_real_directory(subdir)
    return subdir


def _stream_items_to_temp(
    subdir: Path,
    items: Iterable[dict[str, Any]],
) -> tuple[Path, str, int, int]:
    hasher = hashlib.sha256()
    byte_count = 0
    line_count = 0
    with tempfile.NamedTemporaryFile(dir=subdir, delete=False) as handle:
        temp = Path(handle.name)
        try:
            for item in items:
                line = canonical_bytes(item) + b"\n"
                handle.write(line)
                hasher.update(line)
                byte_count += len(line)
                line_count += 1
            handle.flush()
            os.fsync(handle.fileno())
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    return temp, hasher.hexdigest(), byte_count, line_count


def _commit_immutable_sidecar(
    temp: Path,
    target: Path,
    expected_digest: str,
    expected_bytes: int,
) -> None:
    try:
        if target.is_symlink():
            raise ValueError("PUBLICATION_LINK")
        if os.path.lexists(target):
            actual_digest, actual_bytes = stream_file_digest(target)
            if actual_digest != expected_digest or actual_bytes != expected_bytes:
                raise ValueError("GENERATION_COLLISION")
        else:
            os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    _fsync_dir(target.parent)


def write_canonical_jsonl_sidecar(
    directory: Path,
    subdir_name: str,
    items: Iterable[dict[str, Any]],
) -> SidecarRef:
    """Stream canonical JSONL lines to <directory>/<subdir_name>/<sha256>.jsonl."""
    subdir = _ensure_safe_sidecar_subdir(directory, subdir_name, create=True)
    temp, digest, byte_count, line_count = _stream_items_to_temp(subdir, items)
    target = subdir / f"{digest}.jsonl"
    _commit_immutable_sidecar(temp, target, digest, byte_count)
    return SidecarRef(
        relative_path=f"{subdir_name}/{digest}.jsonl",
        sha256=digest,
        byte_count=byte_count,
        line_count=line_count,
    )


def _unique_jsonl_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("GENERATION_DIGEST_MISMATCH")
        result[key] = value
    return result


def _reject_jsonl_constant(_value: str) -> Any:
    raise ValueError("GENERATION_DIGEST_MISMATCH")


def _parse_canonical_jsonl_line(line_bytes: bytes) -> dict[str, Any]:
    try:
        parsed = json.loads(
            line_bytes.decode("utf-8"),
            object_pairs_hook=_unique_jsonl_object,
            parse_constant=_reject_jsonl_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("GENERATION_DIGEST_MISMATCH") from exc
    if type(parsed) is not dict or canonical_bytes(parsed) != line_bytes:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    return parsed


def _iter_jsonl_fd_lines(fd: int, hasher: Any) -> Iterator[tuple[dict[str, Any], int]]:
    pending = b""
    total = 0
    while True:
        chunk = os.read(fd, _STREAM_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        hasher.update(chunk)
        pending += chunk
        parts = pending.split(b"\n")
        pending = parts.pop()
        for line in parts:
            yield _parse_canonical_jsonl_line(line), total
    if pending:
        raise ValueError("GENERATION_DIGEST_MISMATCH")


def _open_verified_sidecar_fd(
    directory: Path,
    expected_subdir: str,
    ref: SidecarRef,
) -> tuple[int, tuple[int, int, int, int, int]]:
    expected_rel = f"{expected_subdir}/{ref.sha256}.jsonl"
    if _SIDECAR_DIGEST_RE.fullmatch(ref.sha256) is None or ref.relative_path != expected_rel:
        raise ValueError("GENERATION_RECORD_INVALID")
    subdir = _ensure_safe_sidecar_subdir(directory, expected_subdir, create=False)
    fd = open_regular_fd(subdir / f"{ref.sha256}.jsonl")
    try:
        before = regular_fstat(fd)
    except Exception:
        os.close(fd)
        raise
    if before[2] != ref.byte_count:
        os.close(fd)
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    return fd, before


def read_verified_jsonl_sidecar(
    directory: Path,
    expected_subdir: str,
    ref: SidecarRef,
) -> tuple[list[dict[str, Any]], tuple[int, int, int, int, int]]:
    """Stream-read and cryptographically verify a canonical JSONL sidecar in 1 MiB chunks."""
    fd, before = _open_verified_sidecar_fd(directory, expected_subdir, ref)
    hasher = hashlib.sha256()
    items: list[dict[str, Any]] = []
    total = 0
    try:
        for parsed, running_total in _iter_jsonl_fd_lines(fd, hasher):
            items.append(parsed)
            total = running_total
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
    finally:
        os.close(fd)
    if hasher.hexdigest() != ref.sha256 or len(items) != ref.line_count:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    return items, before
