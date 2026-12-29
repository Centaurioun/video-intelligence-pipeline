"""Source-native PTS and context-handle refinement for W2 / M2.

Bridges provenance-verified retrieval candidates / ``OccurrenceStreamBinding``
instances with frozen Gate-3 byte-bound refinement to emit
``MeasuredClipWithHandles`` records with separate ``is_binding_eligible``
core and handle refinements.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any, Literal

from gate0.media.source_guard import DEFAULT_MAX_SOURCE_BYTES
from gate3.authority import RECORD_KIND_REFINEMENT, assert_evidence_digest, is_refusal
from gate3.container import parse_iso_bmff_timing_bytes
from gate3.ingress import validate_candidate
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
from gate3.refinement_request import RefinementRequest
from gate3.stream_identity import StreamIdentityUnproven, require_stream_identity
from gate3.temporal import detect_discontinuity, tail_end
from vip_fvs.reels_contracts import (
    CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
    DISCONTINUITY_SPANNED,
    DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
    OUT_OF_BOUNDS_POLICIES,
    STREAM_IDENTITY_MISMATCH,
    TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL,
    TERMINAL_FRAME_EXTENT_UNCERTAIN,
    TIMEBASE_MISMATCH,
    MeasuredClipWithHandles,
    OccurrenceStreamBinding,
    ReelsContractError,
)
from vip_fvs.refinement_adapter import _request_identity, refine_requested_candidate


SOURCE_SYMLINK_REFUSED = "SOURCE_SYMLINK_REFUSED"
SOURCE_HARDLINK_REFUSED = "SOURCE_HARDLINK_REFUSED"
SOURCE_NOT_REGULAR = "SOURCE_NOT_REGULAR"
SOURCE_PATH_CONTAINMENT_VIOLATION = "SOURCE_PATH_CONTAINMENT_VIOLATION"
SOURCE_BYTES_MUTATED = "SOURCE_BYTES_MUTATED"
SOURCE_QUOTA_EXCEEDED = "SOURCE_QUOTA_EXCEEDED"
EDIT_LIST_ORIGIN_NOT_APPLIED = "EDIT_LIST_ORIGIN_NOT_APPLIED"
CANDIDATE_PTS_NOT_OBSERVED = "CANDIDATE_PTS_NOT_OBSERVED"
NON_INTEGER_SOURCE_PTS = "NON_INTEGER_SOURCE_PTS"
INVALID_CORE_SPECIFICATION = "INVALID_CORE_SPECIFICATION"
INVALID_HANDLE_SPECIFICATION = "INVALID_HANDLE_SPECIFICATION"
HANDLE_OUT_OF_BOUNDS = "HANDLE_OUT_OF_BOUNDS"
CORE_INTERVAL_OUT_OF_BOUNDS = "CORE_INTERVAL_OUT_OF_BOUNDS"

_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_NONBLOCK = getattr(os, "O_NONBLOCK", 0)
_SYMLINK_ERRNOS = {errno.ELOOP}
if hasattr(errno, "EMLINK"):  # pragma: no cover - platform-specific spelling
    _SYMLINK_ERRNOS.add(errno.EMLINK)

_READ_CHUNK_BYTES = 1024 * 1024
_DARWIN_SYSTEM_SYMLINK_ROOTS = ("var", "tmp", "etc")


class TemporalHandleRefusal(ReelsContractError):
    """Fail-closed refusal during source-native PTS and context-handle refinement."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        self.reason = code
        message = code if not detail else f"{code}: {detail}"
        super().__init__(message)


@dataclass(frozen=True)
class _FileGuardOptions:
    expected_sha256: str | None = None
    source_root: str | Path | None = None
    max_bytes: int = DEFAULT_MAX_SOURCE_BYTES
    keep_bytes: bool = False
    missing_code: str = STREAM_IDENTITY_MISMATCH


@dataclass(frozen=True)
class _BindingOverrides:
    manifest_digest: str | None
    inventory_digest: str | None
    occurrence_id: str | None
    occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] | None
    row_id: int | None


@dataclass(frozen=True)
class _IntervalSpec:
    candidate_pts: int | None
    core_start_pts: int | None
    core_end_pts: int | None
    handle_start_pts: int | None
    handle_end_pts: int | None
    core_pre_frames: int
    core_post_frames: int
    head_handle_frames: int
    tail_handle_frames: int
    allow_derived_stream_tail: bool
    out_of_bounds_policy: Literal["REFUSE", "CLIP_TO_BOUNDARY"]


@dataclass(frozen=True)
class _ProbeEvidence:
    probe_artifact_path: str | Path | None
    probe_digest: str | None
    probe_streams: Sequence[Mapping[str, Any]] | None
    probe_provenance: str | None
    max_source_bytes: int


@dataclass(frozen=True)
class _SourceSnapshot:
    eff_path: Path
    sha256_before: str
    raw_bytes: bytes
    file_ident_before: tuple[int, int, int, int, int, int]
    verified_stream: int


@dataclass(frozen=True)
class _CoreInterval:
    start_pts: int
    end_pts: int
    start_idx: int
    end_idx: int
    is_tail: bool


@dataclass(frozen=True)
class _HandleBoundaries:
    core_start_pts: int
    core_end_pts: int
    handle_start_pts: int
    handle_end_pts: int
    handle_is_tail: bool
    tail_handle_clipped_reason: str | None


@dataclass(frozen=True)
class _RefinementMintConfig:
    clip_id: str | None
    attempt_id: str
    request_id_prefix: str | None
    idempotency_key_prefix: str | None
    tool_identity: Mapping[str, Any] | None
    declared_rate: Any
    snapshot_evidence: Mapping[str, Any] | None
    use_in_memory_probe: bool
    probe: _ProbeEvidence
    media_timescale: int


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _is_exact_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_nonneg_int(value: Any) -> bool:
    return _is_exact_int(value) and value >= 0


def _is_positive_int(value: Any) -> bool:
    return _is_exact_int(value) and value > 0


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _is_valid_path_text(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(value.strip()) and "\x00" not in value


def _is_darwin_private_root(parts: tuple[str, ...]) -> bool:
    if sys.platform != "darwin" or len(parts) < 3:
        return False
    return parts[1] == "private" and parts[2] in _DARWIN_SYSTEM_SYMLINK_ROOTS


def _require_exact_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    if not _is_exact_int(value):
        raise TemporalHandleRefusal(
            NON_INTEGER_SOURCE_PTS,
            f"{name} must be an exact integer (never float/bool), got {type(value).__name__}",
        )
    if minimum is not None and value < minimum:
        code = INVALID_HANDLE_SPECIFICATION if "handle" in name else INVALID_CORE_SPECIFICATION
        raise TemporalHandleRefusal(code, f"{name} must be >= {minimum}, got {value}")
    return value


def _is_darwin_system_root_alias(top_name: str) -> bool:
    if sys.platform != "darwin" or top_name not in _DARWIN_SYSTEM_SYMLINK_ROOTS:
        return False
    alias_path = Path(os.sep, top_name)
    try:
        info = alias_path.lstat()
    except OSError:
        return False
    if not stat.S_ISLNK(info.st_mode):
        return False
    try:
        target = os.readlink(alias_path)
    except OSError:
        return False
    return target in (f"private/{top_name}", f"/private/{top_name}")


def _strip_darwin_system_alias(path: Path) -> Path:
    parts = path.parts
    if sys.platform != "darwin" or len(parts) < 2:
        return path
    if parts[0] == os.sep and _is_darwin_system_root_alias(parts[1]):
        return Path(os.sep, "private", *parts[1:])
    return path


def _map_open_oserror(exc: OSError, display: str, *, missing_code: str) -> TemporalHandleRefusal:
    if exc.errno in _SYMLINK_ERRNOS:
        return TemporalHandleRefusal(SOURCE_SYMLINK_REFUSED, f"symlink refused: {display}")
    if exc.errno in (errno.ENOTDIR, errno.EISDIR):
        return TemporalHandleRefusal(SOURCE_NOT_REGULAR, f"not a regular file/dir: {display}")
    return TemporalHandleRefusal(missing_code, f"cannot open {display}: {exc.strerror}")


def _open_base_dir_fd(base_dir: Path, missing_code: str) -> int:
    try:
        return os.open(
            str(base_dir),
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
        )
    except OSError as exc:
        raise _map_open_oserror(exc, str(base_dir), missing_code=missing_code) from exc


def _step_directory_fd(dir_fd: int, comp: str, display: str, missing_code: str) -> int:
    try:
        comp_info = os.lstat(comp, dir_fd=dir_fd)
    except OSError as exc:
        raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
    if stat.S_ISLNK(comp_info.st_mode):
        raise TemporalHandleRefusal(
            SOURCE_SYMLINK_REFUSED,
            f"parent directory component {comp!r} is a symlink: {display}",
        )
    try:
        return os.open(
            comp,
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
            dir_fd=dir_fd,
        )
    except OSError as exc:
        raise _map_open_oserror(exc, display, missing_code=missing_code) from exc


def _open_leaf_nofollow(
    dir_fd: int,
    leaf_name: str,
    display: str,
    missing_code: str,
) -> tuple[int, os.stat_result]:
    try:
        leaf_lstat = os.lstat(leaf_name, dir_fd=dir_fd)
    except OSError as exc:
        raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
    if stat.S_ISLNK(leaf_lstat.st_mode):
        raise TemporalHandleRefusal(SOURCE_SYMLINK_REFUSED, f"leaf path is a symlink: {display}")
    if not stat.S_ISREG(leaf_lstat.st_mode):
        raise TemporalHandleRefusal(SOURCE_NOT_REGULAR, f"source is not a regular file: {display}")
    try:
        leaf_fd = os.open(
            leaf_name,
            os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC | _O_NONBLOCK,
            dir_fd=dir_fd,
        )
    except OSError as exc:
        raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
    return leaf_fd, leaf_lstat


def _traverse_and_open_nofollow(
    base_dir: Path,
    rel_parts: tuple[str, ...],
    display: str,
    missing_code: str,
) -> tuple[int, os.stat_result]:
    if not rel_parts or any(p in ("", ".", "..") for p in rel_parts):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"invalid relative path components: {display}",
        )
    dir_fd = _open_base_dir_fd(base_dir, missing_code)
    try:
        for comp in rel_parts[:-1]:
            next_fd = _step_directory_fd(dir_fd, comp, display, missing_code)
            os.close(dir_fd)
            dir_fd = next_fd
        return _open_leaf_nofollow(dir_fd, rel_parts[-1], display, missing_code)
    finally:
        os.close(dir_fd)


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        stat.S_IMODE(info.st_mode),
        info.st_mtime_ns,
        info.st_nlink,
    )


def _validate_guarded_read_inputs(
    path: str | Path, options: _FileGuardOptions
) -> tuple[str, Path]:
    if not isinstance(path, (str, Path)):
        raise TemporalHandleRefusal(options.missing_code, "source path must be str or Path")
    path_text = os.fspath(path)
    if not _is_valid_path_text(path_text):
        raise TemporalHandleRefusal(
            options.missing_code, "source path must be a non-empty string without NUL"
        )
    if not _is_positive_int(options.max_bytes):
        raise ValueError("max_bytes must be a positive integer")
    raw = Path(path_text)
    if any(part == ".." for part in raw.parts):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"path traversal '..' is not allowed: {path_text!r}",
        )
    return path_text, raw


def _relative_to_root(
    raw: Path, root_path: Path, canonical_root: Path, path_text: str
) -> Path:
    if not raw.is_absolute():
        return raw
    if raw.is_relative_to(root_path):
        return raw.relative_to(root_path)
    canonical_candidate = _strip_darwin_system_alias(raw)
    if canonical_candidate.is_relative_to(canonical_root):
        return canonical_candidate.relative_to(canonical_root)
    raise TemporalHandleRefusal(
        SOURCE_PATH_CONTAINMENT_VIOLATION,
        f"source path {path_text!r} escapes source_root {str(root_path)!r}",
    )


def _resolve_rooted_open_target(
    raw: Path, path_text: str, options: _FileGuardOptions
) -> tuple[Path, tuple[str, ...], Path]:
    assert options.source_root is not None
    root_text = os.fspath(options.source_root)
    if not _is_valid_path_text(root_text):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION, "source_root must be a valid directory path"
        )
    root_path = Path(root_text)
    if not root_path.is_absolute():
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"source_root must be absolute: {root_text!r}",
        )
    if any(part == ".." for part in root_path.parts):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"source_root cannot contain '..': {root_text!r}",
        )
    canonical_root = _strip_darwin_system_alias(root_path)
    rel = _relative_to_root(raw, root_path, canonical_root, path_text)
    if not rel.parts:
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"source path {path_text!r} cannot name directory root itself",
        )
    if len(canonical_root.parts) > 1:
        _check_ancestor_components_no_symlink(canonical_root, missing_code=options.missing_code)
    return canonical_root, rel.parts, canonical_root / rel


def _resolve_unrooted_open_target(
    raw: Path, path_text: str
) -> tuple[Path, tuple[str, ...], Path]:
    if not raw.is_absolute():
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"source path must be absolute when source_root is omitted: {path_text!r}",
        )
    canonical_raw = _strip_darwin_system_alias(raw)
    if len(canonical_raw.parts) < 2:
        raise TemporalHandleRefusal(
            SOURCE_NOT_REGULAR, f"source path has no leaf filename: {path_text!r}"
        )
    base_dir = Path(os.sep)
    rel_parts = canonical_raw.parts[1:]
    if _is_darwin_private_root(canonical_raw.parts):
        base_dir = Path(os.sep, "private", canonical_raw.parts[2])
        rel_parts = canonical_raw.parts[3:]
        if not rel_parts:
            raise TemporalHandleRefusal(
                SOURCE_NOT_REGULAR, f"source path has no leaf filename: {path_text!r}"
            )
    return base_dir, rel_parts, raw


def _validate_opened_regular_fd(
    leaf_fd: int,
    leaf_lstat: os.stat_result,
    path_text: str,
    max_bytes: int,
) -> os.stat_result:
    before = os.fstat(leaf_fd)
    if (before.st_dev, before.st_ino) != (leaf_lstat.st_dev, leaf_lstat.st_ino):
        raise TemporalHandleRefusal(
            SOURCE_BYTES_MUTATED, f"file identity changed while opening: {path_text}"
        )
    if not stat.S_ISREG(before.st_mode):
        raise TemporalHandleRefusal(
            SOURCE_NOT_REGULAR, f"source is not a regular file: {path_text}"
        )
    if before.st_nlink != 1:
        raise TemporalHandleRefusal(
            SOURCE_HARDLINK_REFUSED,
            f"hardlink refused (st_nlink={before.st_nlink}): {path_text}",
        )
    if before.st_size > max_bytes:
        raise TemporalHandleRefusal(
            SOURCE_QUOTA_EXCEEDED,
            f"source size {before.st_size} exceeds quota {max_bytes}: {path_text}",
        )
    return before


def _stream_fd_sha256(
    leaf_fd: int, path_text: str, options: _FileGuardOptions
) -> tuple[str, bytes | None]:
    hasher = hashlib.sha256()
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = os.read(leaf_fd, _READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > options.max_bytes:
            raise TemporalHandleRefusal(
                SOURCE_QUOTA_EXCEEDED,
                f"source grew past quota {options.max_bytes} during read: {path_text}",
            )
        hasher.update(chunk)
        if options.keep_bytes:
            chunks.append(chunk)
    payload = b"".join(chunks) if options.keep_bytes else None
    return hasher.hexdigest(), payload


def _verify_fd_unchanged_after_read(
    leaf_fd: int, before: os.stat_result, path_text: str
) -> tuple[int, int, int, int, int, int]:
    before_id = _stat_identity(before)
    after = os.fstat(leaf_fd)
    if _stat_identity(after) != before_id:
        raise TemporalHandleRefusal(
            SOURCE_BYTES_MUTATED, f"source metadata mutated during read: {path_text}"
        )
    return before_id


def _read_regular_file_guarded(
    path: str | Path,
    options: _FileGuardOptions,
) -> tuple[Path, str, bytes | None, tuple[int, int, int, int, int, int]]:
    path_text, raw = _validate_guarded_read_inputs(path, options)
    if options.source_root is not None:
        base_dir, rel_parts, effective_path = _resolve_rooted_open_target(raw, path_text, options)
    else:
        base_dir, rel_parts, effective_path = _resolve_unrooted_open_target(raw, path_text)

    leaf_fd, leaf_lstat = _traverse_and_open_nofollow(
        base_dir, rel_parts, path_text, options.missing_code
    )
    try:
        before = _validate_opened_regular_fd(leaf_fd, leaf_lstat, path_text, options.max_bytes)
        digest, payload = _stream_fd_sha256(leaf_fd, path_text, options)
        before_id = _verify_fd_unchanged_after_read(leaf_fd, before, path_text)
    finally:
        os.close(leaf_fd)

    if options.expected_sha256 is not None and digest != options.expected_sha256:
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            f"digest mismatch for {path_text}: expected {options.expected_sha256}, got {digest}",
        )
    return effective_path, digest, payload, before_id


def _check_ancestor_components_no_symlink(dir_path: Path, *, missing_code: str) -> None:
    parts = dir_path.parts
    if len(parts) <= 1:
        return
    start_idx = 1
    cur = Path(os.sep)
    if _is_darwin_private_root(parts):
        cur = Path(os.sep, "private", parts[2])
        start_idx = 3
    for comp in parts[start_idx:]:
        cur = cur / comp
        try:
            info = os.lstat(cur)
        except OSError as exc:
            raise _map_open_oserror(exc, str(dir_path), missing_code=missing_code) from exc
        if stat.S_ISLNK(info.st_mode):
            raise TemporalHandleRefusal(
                SOURCE_SYMLINK_REFUSED, f"directory component is a symlink: {cur}"
            )


def verify_source_file_immutable_no_links(
    path: str | Path,
    *,
    expected_sha256: str,
    source_root: str | Path | None = None,
    max_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
) -> tuple[Path, str]:
    """Verify link safety (no symlinks/hardlinks), containment, and SHA-256 immutability."""
    options = _FileGuardOptions(
        expected_sha256=expected_sha256,
        source_root=source_root,
        max_bytes=max_bytes,
        keep_bytes=False,
    )
    eff_path, digest, _payload, _ident = _read_regular_file_guarded(path, options)
    return eff_path, digest


def _validate_candidate_stream_fields(candidate: Any, row_id: int | None) -> None:
    raw_stream_state = _get(candidate, "stream_attribution_state")
    raw_stream = _get(candidate, "selected_stream_index")
    if raw_stream_state == "UNESTABLISHED" or raw_stream is None:
        raise TemporalHandleRefusal(
            CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
            "candidate lacks a verified selected_stream_index",
        )
    if raw_stream_state is not None and raw_stream_state != "VERIFIED":
        raise TemporalHandleRefusal(
            CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
            f"invalid stream_attribution_state: {raw_stream_state!r}",
        )
    if not _is_nonneg_int(raw_stream):
        raise TemporalHandleRefusal(
            CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
            f"selected_stream_index must be a non-negative exact integer, got {raw_stream!r}",
        )
    eff_row_id = row_id if row_id is not None else _get(candidate, "row_id")
    if eff_row_id is not None and not _is_nonneg_int(eff_row_id):
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            f"row_id must be a non-negative exact integer, got {eff_row_id!r}",
        )


def _map_binding_hydration_error(exc: Exception) -> TemporalHandleRefusal:
    msg = str(exc)
    if CANDIDATE_STREAM_IDENTITY_UNESTABLISHED in msg:
        return TemporalHandleRefusal(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED, msg)
    if OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST in msg:
        return TemporalHandleRefusal(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST, msg)
    return TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, msg)


def _hydrate_occurrence_binding(
    candidate: Any, overrides: _BindingOverrides
) -> OccurrenceStreamBinding:
    _validate_candidate_stream_fields(candidate, overrides.row_id)
    eff_manifest_digest = (
        overrides.manifest_digest
        if overrides.manifest_digest is not None
        else _get(candidate, "manifest_digest")
    )
    eff_inventory_digest = (
        overrides.inventory_digest
        if overrides.inventory_digest is not None
        else _get(candidate, "inventory_digest")
    )
    if not isinstance(eff_manifest_digest, str) or not isinstance(eff_inventory_digest, str):
        raise TemporalHandleRefusal(
            OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
            "manifest_digest and inventory_digest are required to hydrate candidate binding",
        )
    try:
        binding = OccurrenceStreamBinding.from_candidate(
            candidate,
            manifest_digest=eff_manifest_digest,
            inventory_digest=eff_inventory_digest,
            occurrence_id=overrides.occurrence_id,
            occurrence_identity_state=overrides.occurrence_identity_state,
            row_id=overrides.row_id,
        )
    except (ReelsContractError, TypeError) as exc:
        raise _map_binding_hydration_error(exc) from exc

    raw_source_revision_id = _get(candidate, "source_revision_id")
    if raw_source_revision_id is not None and raw_source_revision_id != binding.revision_id:
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            f"candidate source_revision_id {raw_source_revision_id!r} != revision_id {binding.revision_id!r}",
        )
    return binding


def _verify_binding_requirements(
    binding: OccurrenceStreamBinding, require_verified_occurrence: bool
) -> OccurrenceStreamBinding:
    try:
        binding.require_verified_stream()
    except ReelsContractError as exc:
        raise TemporalHandleRefusal(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED, str(exc)) from exc

    if require_verified_occurrence:
        try:
            binding.require_verified_occurrence()
        except ReelsContractError as exc:
            raise TemporalHandleRefusal(
                OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST, str(exc)
            ) from exc
    return binding


def resolve_occurrence_stream_binding(
    candidate_or_binding: OccurrenceStreamBinding | Mapping[str, Any] | Any,
    *,
    manifest_digest: str | None = None,
    inventory_digest: str | None = None,
    occurrence_id: str | None = None,
    occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] | None = None,
    row_id: int | None = None,
    require_verified_occurrence: bool = False,
) -> OccurrenceStreamBinding:
    """Resolve and validate an ``OccurrenceStreamBinding``, failing closed on unestablished stream."""
    if not isinstance(require_verified_occurrence, bool):
        raise TypeError("require_verified_occurrence must be bool")

    if isinstance(candidate_or_binding, OccurrenceStreamBinding):
        binding = candidate_or_binding
    else:
        overrides = _BindingOverrides(
            manifest_digest=manifest_digest,
            inventory_digest=inventory_digest,
            occurrence_id=occurrence_id,
            occurrence_identity_state=occurrence_identity_state,
            row_id=row_id,
        )
        binding = _hydrate_occurrence_binding(candidate_or_binding, overrides)

    return _verify_binding_requirements(binding, require_verified_occurrence)


def _normalize_timebase_arg(
    tb: tuple[int, int] | TimeBase, label: str
) -> tuple[int, int]:
    if isinstance(tb, TimeBase):
        return tb.num, tb.den
    if isinstance(tb, (tuple, list)) and len(tb) == 2:
        num, den = tb
        if not _is_positive_int(num) or not _is_positive_int(den):
            raise TemporalHandleRefusal(
                TIMEBASE_MISMATCH,
                f"{label} must contain positive exact integers, got {tb!r}",
            )
        return num, den
    raise TemporalHandleRefusal(
        TIMEBASE_MISMATCH, f"{label} must be a (num, den) tuple or TimeBase"
    )


def _extract_candidate_timebase(candidate: Any) -> tuple[Any, Any]:
    cand_num = _get(
        candidate,
        "source_timebase_num",
        _get(candidate, "timebase_num", _get(candidate, "time_base_num")),
    )
    cand_den = _get(
        candidate,
        "source_timebase_den",
        _get(candidate, "timebase_den", _get(candidate, "time_base_den")),
    )
    return cand_num, cand_den


def _validate_timebase_against_measured(
    candidate_or_binding: Any,
    expected_timebase: tuple[int, int] | TimeBase | None,
    media_timescale: int,
) -> None:
    if expected_timebase is not None:
        exp_num, exp_den = _normalize_timebase_arg(expected_timebase, "expected_timebase")
        if exp_num * media_timescale != exp_den:
            raise TemporalHandleRefusal(
                TIMEBASE_MISMATCH,
                f"expected_timebase ({exp_num}/{exp_den}) != measured (1/{media_timescale})",
            )

    if isinstance(candidate_or_binding, OccurrenceStreamBinding):
        return
    cand_num, cand_den = _extract_candidate_timebase(candidate_or_binding)
    if cand_num is None and cand_den is None:
        return
    if cand_num is None or cand_den is None:
        raise TemporalHandleRefusal(
            TIMEBASE_MISMATCH, "candidate timebase declaration is incomplete"
        )
    c_num, c_den = _normalize_timebase_arg((cand_num, cand_den), "candidate_timebase")
    if c_num * media_timescale != c_den:
        raise TemporalHandleRefusal(
            TIMEBASE_MISMATCH,
            f"candidate timebase ({c_num}/{c_den}) != measured (1/{media_timescale})",
        )


def _resolve_admissible_tail(table: PtsTable, measured: Mapping[str, Any]) -> Any | None:
    facts = {
        "nb_frames": measured.get("nb_frames"),
        "duration_ts": measured.get("duration_ts"),
        "duration_consistency": measured.get("duration_consistency"),
    }
    try:
        tail = tail_end(table, container_facts=facts)
    except ValueError:
        return None
    if not tail.binding_eligible or tail.end_ticks is None:
        return None
    return tail


class _NormalizedProvenanceProxy:
    """Read-only proxy overriding ``source_path`` without mutating the caller's object."""

    def __init__(self, target: Any, source_path: str) -> None:
        self._target = target
        self.source_path = source_path

    def __getattr__(self, name: str) -> Any:
        return getattr(self._target, name)


def _with_normalized_source_path(candidate_or_binding: Any, eff_path: Path) -> Any:
    eff_str = str(eff_path)
    if isinstance(candidate_or_binding, Mapping):
        normalized = dict(candidate_or_binding)
        normalized["source_path"] = eff_str
        return normalized
    return _NormalizedProvenanceProxy(candidate_or_binding, eff_str)


def _validate_spec_mutual_exclusion(spec: _IntervalSpec) -> None:
    if (spec.core_start_pts is None) != (spec.core_end_pts is None):
        raise TemporalHandleRefusal(
            INVALID_CORE_SPECIFICATION,
            "core_start_pts and core_end_pts must be provided together",
        )
    has_explicit_core = spec.core_start_pts is not None
    has_custom_core_frames = spec.core_pre_frames != 0 or spec.core_post_frames != 1
    if has_explicit_core and has_custom_core_frames:
        raise TemporalHandleRefusal(
            INVALID_CORE_SPECIFICATION,
            "specify either core_start_pts/core_end_pts or non-default core_pre_frames/core_post_frames, not both",
        )
    if spec.handle_start_pts is not None and spec.head_handle_frames != 0:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            "specify either handle_start_pts or head_handle_frames, not both",
        )
    if spec.handle_end_pts is not None and spec.tail_handle_frames != 0:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            "specify either handle_end_pts or tail_handle_frames, not both",
        )


def _validate_handle_spec(spec: _IntervalSpec, require_verified_occurrence: bool) -> None:
    if not isinstance(spec.allow_derived_stream_tail, bool):
        raise TypeError("allow_derived_stream_tail must be bool")
    if spec.out_of_bounds_policy not in OUT_OF_BOUNDS_POLICIES:
        raise ValueError(f"out_of_bounds_policy must be one of {OUT_OF_BOUNDS_POLICIES}")
    if not isinstance(require_verified_occurrence, bool):
        raise TypeError("require_verified_occurrence must be bool")

    frame_specs = (
        (spec.core_pre_frames, "core_pre_frames", 0),
        (spec.core_post_frames, "core_post_frames", 1),
        (spec.head_handle_frames, "head_handle_frames", 0),
        (spec.tail_handle_frames, "tail_handle_frames", 0),
    )
    for value, name, minimum in frame_specs:
        _require_exact_int(value, name, minimum=minimum)

    optional_pts = (
        (spec.candidate_pts, "candidate_pts"),
        (spec.core_start_pts, "core_start_pts"),
        (spec.core_end_pts, "core_end_pts"),
        (spec.handle_start_pts, "handle_start_pts"),
        (spec.handle_end_pts, "handle_end_pts"),
    )
    for value, name in optional_pts:
        if value is not None:
            _require_exact_int(value, name)

    _validate_spec_mutual_exclusion(spec)


def _measure_container_timing(
    raw_bytes: bytes, verified_stream: int
) -> Mapping[str, Any]:
    try:
        measured = parse_iso_bmff_timing_bytes(
            raw_bytes, selected_stream_index=verified_stream
        )
    except ValueError as exc:
        msg = str(exc)
        if "edit list" in msg or "elst" in msg:
            raise TemporalHandleRefusal(EDIT_LIST_ORIGIN_NOT_APPLIED, msg) from exc
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, msg) from exc

    if (
        measured.get("stream_index") != verified_stream
        or measured.get("stream_handler") != "vide"
    ):
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            f"measured stream {measured.get('stream_index')} ({measured.get('stream_handler')}) != {verified_stream}",
        )

    origin_ticks = measured.get("presentation_origin_ticks")
    if origin_ticks is None:
        return measured
    if not _is_exact_int(origin_ticks) or origin_ticks != 0:
        raise TemporalHandleRefusal(
            EDIT_LIST_ORIGIN_NOT_APPLIED,
            f"nonzero presentation_origin_ticks={origin_ticks!r} is not supported",
        )
    return measured


def _require_stream_identity_guarded(
    snapshot: _SourceSnapshot,
    probe_streams: Any,
    probe_digest: str,
    probe_provenance: str,
) -> None:
    try:
        require_stream_identity(
            container_bytes=snapshot.raw_bytes,
            container_sha256=snapshot.sha256_before,
            probe_streams=probe_streams,
            probe_digest=probe_digest,
            probe_provenance=probe_provenance,
            selected_stream_index=snapshot.verified_stream,
        )
    except StreamIdentityUnproven as exc:
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, exc.reason) from exc


def _verify_probe_artifact_file(snapshot: _SourceSnapshot, probe: _ProbeEvidence) -> None:
    assert probe.probe_artifact_path is not None
    if not _is_nonempty_str(probe.probe_digest):
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            "probe_digest is required when probe_artifact_path is provided",
        )
    assert probe.probe_digest is not None
    options = _FileGuardOptions(
        expected_sha256=probe.probe_digest,
        source_root=None,
        max_bytes=probe.max_source_bytes,
        keep_bytes=True,
        missing_code=STREAM_IDENTITY_MISMATCH,
    )
    _p_path, _p_sha, probe_bytes, _p_ident = _read_regular_file_guarded(
        probe.probe_artifact_path, options
    )
    assert probe_bytes is not None
    try:
        probe_payload = json.loads(probe_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH, f"invalid probe JSON: {exc}"
        ) from exc
    parsed_streams = probe_payload.get("streams") if isinstance(probe_payload, Mapping) else None
    _require_stream_identity_guarded(
        snapshot, parsed_streams, probe.probe_digest, str(probe.probe_artifact_path)
    )


def _verify_multitrack_probe(
    snapshot: _SourceSnapshot, measured: Mapping[str, Any], probe: _ProbeEvidence
) -> bool:
    stream_count = measured.get("stream_count", 1)
    if not _is_exact_int(stream_count) or stream_count <= 1:
        return False
    if probe.probe_artifact_path is not None:
        _verify_probe_artifact_file(snapshot, probe)
        return False
    if probe.probe_streams is not None and _is_nonempty_str(probe.probe_digest):
        assert probe.probe_digest is not None
        _require_stream_identity_guarded(
            snapshot,
            probe.probe_streams,
            probe.probe_digest,
            probe.probe_provenance or "in-memory-probe",
        )
        return True
    raise TemporalHandleRefusal(
        STREAM_IDENTITY_MISMATCH,
        "multi-track container requires proven stream identity probe evidence",
    )


def _build_verified_pts_table(
    candidate_or_binding: Any,
    measured: Mapping[str, Any],
    expected_timebase: tuple[int, int] | TimeBase | None,
) -> tuple[int, PtsTable]:
    media_timescale = measured.get("media_timescale")
    if not _is_positive_int(media_timescale):
        raise TemporalHandleRefusal(
            TIMEBASE_MISMATCH, f"invalid measured media_timescale: {media_timescale!r}"
        )
    _validate_timebase_against_measured(candidate_or_binding, expected_timebase, media_timescale)
    try:
        table = PtsTable(TimeBase(1, media_timescale), tuple(measured["pts_ticks"]))
    except ValueError as exc:
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, f"invalid PTS table: {exc}") from exc
    return media_timescale, table


def _require_unambiguous_observed_pts(table: PtsTable, pts: int, label: str) -> int:
    if not table.is_boundary_member(pts):
        raise TemporalHandleRefusal(
            CANDIDATE_PTS_NOT_OBSERVED,
            f"{label}={pts} is not an observed frame start PTS",
        )
    if table.is_ambiguous(pts):
        raise TemporalHandleRefusal(
            DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
            f"{label}={pts} appears multiple times in stream",
        )
    ordinal = table.ordinal_of(pts)
    assert ordinal is not None
    return ordinal


def _require_derived_core_tail(
    table: PtsTable,
    measured: Mapping[str, Any],
    allow_derived_stream_tail: bool,
    detail: str,
) -> int:
    if not allow_derived_stream_tail:
        raise TemporalHandleRefusal(TERMINAL_FRAME_EXTENT_UNCERTAIN, detail)
    tail = _resolve_admissible_tail(table, measured)
    if tail is None:
        raise TemporalHandleRefusal(
            TERMINAL_FRAME_EXTENT_UNCERTAIN,
            "terminal frame extent is uncertain (duration mismatch or non-extending duration)",
        )
    return tail.end_ticks


def _resolve_frame_relative_core(
    table: PtsTable,
    measured: Mapping[str, Any],
    candidate_or_binding: Any,
    spec: _IntervalSpec,
) -> _CoreInterval:
    eff_cand_pts = spec.candidate_pts
    if eff_cand_pts is None:
        raw_cand_pts = _get(
            candidate_or_binding,
            "source_sample_pts",
            _get(candidate_or_binding, "pts"),
        )
        if raw_cand_pts is None:
            raise TemporalHandleRefusal(
                CANDIDATE_PTS_NOT_OBSERVED,
                "candidate_pts or core_start_pts/core_end_pts is required",
            )
        eff_cand_pts = _require_exact_int(raw_cand_pts, "source_sample_pts")
        cand_idx = _require_unambiguous_observed_pts(table, eff_cand_pts, "source_sample_pts")
    else:
        cand_idx = table.ordinal_of(eff_cand_pts)
        assert cand_idx is not None

    n_frames = len(table.ticks)
    core_start_idx = cand_idx - spec.core_pre_frames
    core_end_idx = cand_idx + spec.core_post_frames
    if core_start_idx < 0:
        raise TemporalHandleRefusal(
            CORE_INTERVAL_OUT_OF_BOUNDS,
            f"core_start_idx={core_start_idx} precedes first observed frame",
        )
    if core_end_idx > n_frames:
        raise TemporalHandleRefusal(
            TERMINAL_FRAME_EXTENT_UNCERTAIN,
            f"core_end_idx={core_end_idx} exceeds retained frame count {n_frames}",
        )
    resolved_core_start = table.ticks[core_start_idx]
    if core_end_idx == n_frames:
        resolved_core_end = _require_derived_core_tail(
            table,
            measured,
            spec.allow_derived_stream_tail,
            "core interval extends to stream tail while allow_derived_stream_tail=False",
        )
        return _CoreInterval(resolved_core_start, resolved_core_end, core_start_idx, core_end_idx, True)
    return _CoreInterval(
        resolved_core_start, table.ticks[core_end_idx], core_start_idx, core_end_idx, False
    )


def _resolve_explicit_core(
    table: PtsTable, measured: Mapping[str, Any], spec: _IntervalSpec
) -> _CoreInterval:
    assert spec.core_start_pts is not None and spec.core_end_pts is not None
    core_start_pts = spec.core_start_pts
    core_end_pts = spec.core_end_pts
    if core_end_pts <= core_start_pts:
        raise TemporalHandleRefusal(
            INVALID_CORE_SPECIFICATION,
            f"core_end_pts ({core_end_pts}) must be > core_start_pts ({core_start_pts})",
        )
    core_start_idx = _require_unambiguous_observed_pts(table, core_start_pts, "core_start_pts")
    if table.is_boundary_member(core_end_pts):
        core_end_idx = _require_unambiguous_observed_pts(table, core_end_pts, "core_end_pts")
        return _CoreInterval(core_start_pts, core_end_pts, core_start_idx, core_end_idx, False)
    if core_end_pts > table.ticks[-1]:
        if not spec.allow_derived_stream_tail:
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                "core_end_pts extends past last observed PTS while allow_derived_stream_tail=False",
            )
        tail = _resolve_admissible_tail(table, measured)
        if tail is None or core_end_pts != tail.end_ticks:
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                f"core_end_pts={core_end_pts} cannot be derived as admissible stream tail",
            )
        return _CoreInterval(core_start_pts, tail.end_ticks, core_start_idx, len(table.ticks), True)
    raise TemporalHandleRefusal(
        INVALID_CORE_SPECIFICATION,
        f"interior core_end_pts={core_end_pts} is not an observed next-frame PTS",
    )


def _resolve_core_interval(
    table: PtsTable,
    measured: Mapping[str, Any],
    candidate_or_binding: Any,
    spec: _IntervalSpec,
) -> _CoreInterval:
    if spec.candidate_pts is not None:
        _require_unambiguous_observed_pts(table, spec.candidate_pts, "candidate_pts")
    if spec.core_start_pts is None:
        return _resolve_frame_relative_core(table, measured, candidate_or_binding, spec)
    return _resolve_explicit_core(table, measured, spec)


def _resolve_explicit_leading_handle(
    table: PtsTable, core_start_pts: int, spec: _IntervalSpec
) -> int:
    assert spec.handle_start_pts is not None
    handle_start_pts = spec.handle_start_pts
    if handle_start_pts > core_start_pts:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            f"handle_start_pts ({handle_start_pts}) must be <= core_start_pts ({core_start_pts})",
        )
    if handle_start_pts < table.ticks[0]:
        if spec.out_of_bounds_policy == "REFUSE":
            raise TemporalHandleRefusal(
                HANDLE_OUT_OF_BOUNDS,
                f"handle_start_pts={handle_start_pts} precedes first observed PTS {table.ticks[0]}",
            )
        return table.ticks[0]
    if not table.is_boundary_member(handle_start_pts):
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            f"handle_start_pts={handle_start_pts} is not an observed frame start PTS",
        )
    return handle_start_pts


def _resolve_leading_handle_start(
    table: PtsTable, core: _CoreInterval, spec: _IntervalSpec
) -> int:
    if spec.handle_start_pts is not None:
        return _resolve_explicit_leading_handle(table, core.start_pts, spec)
    target_start_idx = core.start_idx - spec.head_handle_frames
    if target_start_idx < 0:
        if spec.out_of_bounds_policy == "REFUSE":
            raise TemporalHandleRefusal(
                HANDLE_OUT_OF_BOUNDS,
                f"head_handle_frames={spec.head_handle_frames} precedes frame 0",
            )
        target_start_idx = 0
    return table.ticks[target_start_idx]


def _resolve_trailing_handle_when_core_is_tail(
    core_end_pts: int, spec: _IntervalSpec
) -> tuple[int, bool, str | None]:
    if spec.handle_end_pts is not None:
        if spec.handle_end_pts < core_end_pts:
            raise TemporalHandleRefusal(
                INVALID_HANDLE_SPECIFICATION,
                f"handle_end_pts ({spec.handle_end_pts}) must be >= core_end_pts ({core_end_pts})",
            )
        if spec.handle_end_pts > core_end_pts and spec.out_of_bounds_policy == "REFUSE":
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                f"handle_end_pts ({spec.handle_end_pts}) exceeds derived stream tail ({core_end_pts})",
            )
    elif spec.tail_handle_frames > 0 and spec.out_of_bounds_policy == "REFUSE":
        raise TemporalHandleRefusal(
            TERMINAL_FRAME_EXTENT_UNCERTAIN,
            "cannot extend tail handle past stream-tail core under out_of_bounds_policy='REFUSE'",
        )
    return core_end_pts, True, None


def _resolve_explicit_trailing_handle(
    table: PtsTable,
    measured: Mapping[str, Any],
    core_end_pts: int,
    spec: _IntervalSpec,
) -> tuple[int, bool, str | None]:
    assert spec.handle_end_pts is not None
    handle_end_pts = spec.handle_end_pts
    if handle_end_pts < core_end_pts:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            f"handle_end_pts ({handle_end_pts}) must be >= core_end_pts ({core_end_pts})",
        )
    last_observed_pts = table.ticks[-1]
    if handle_end_pts <= last_observed_pts:
        if not table.is_boundary_member(handle_end_pts):
            raise TemporalHandleRefusal(
                INVALID_HANDLE_SPECIFICATION,
                f"interior handle_end_pts={handle_end_pts} is not an observed next-frame PTS",
            )
        return handle_end_pts, False, None

    tail = _resolve_admissible_tail(table, measured) if spec.allow_derived_stream_tail else None
    if tail is not None:
        clip_past_tail = handle_end_pts > tail.end_ticks and spec.out_of_bounds_policy == "CLIP_TO_BOUNDARY"
        if handle_end_pts == tail.end_ticks or clip_past_tail:
            return tail.end_ticks, True, None
    elif spec.out_of_bounds_policy == "CLIP_TO_BOUNDARY":
        return last_observed_pts, False, TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL

    raise TemporalHandleRefusal(
        TERMINAL_FRAME_EXTENT_UNCERTAIN,
        f"handle_end_pts={handle_end_pts} exceeds observed terminal boundary {last_observed_pts}",
    )


def _resolve_frame_relative_trailing_handle(
    table: PtsTable,
    measured: Mapping[str, Any],
    core_end_idx: int,
    spec: _IntervalSpec,
) -> tuple[int, bool, str | None]:
    n_frames = len(table.ticks)
    target_end_idx = core_end_idx + spec.tail_handle_frames
    if target_end_idx < n_frames:
        return table.ticks[target_end_idx], False, None

    tail = _resolve_admissible_tail(table, measured) if spec.allow_derived_stream_tail else None
    if tail is not None:
        if target_end_idx == n_frames or spec.out_of_bounds_policy == "CLIP_TO_BOUNDARY":
            return tail.end_ticks, True, None
    elif spec.out_of_bounds_policy == "CLIP_TO_BOUNDARY":
        return table.ticks[-1], False, TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL

    raise TemporalHandleRefusal(
        TERMINAL_FRAME_EXTENT_UNCERTAIN,
        "tail handle extends past terminal frame without admissible derived stream tail",
    )


def _resolve_trailing_handle_end(
    table: PtsTable,
    measured: Mapping[str, Any],
    core: _CoreInterval,
    spec: _IntervalSpec,
) -> tuple[int, bool, str | None]:
    if core.is_tail:
        return _resolve_trailing_handle_when_core_is_tail(core.end_pts, spec)
    if spec.handle_end_pts is not None:
        return _resolve_explicit_trailing_handle(table, measured, core.end_pts, spec)
    return _resolve_frame_relative_trailing_handle(table, measured, core.end_idx, spec)


def _resolve_handle_boundaries(
    table: PtsTable,
    measured: Mapping[str, Any],
    candidate_or_binding: Any,
    spec: _IntervalSpec,
) -> _HandleBoundaries:
    core = _resolve_core_interval(table, measured, candidate_or_binding, spec)
    handle_start_pts = _resolve_leading_handle_start(table, core, spec)
    handle_end_pts, handle_is_tail, clipped_reason = _resolve_trailing_handle_end(
        table, measured, core, spec
    )
    return _HandleBoundaries(
        core_start_pts=core.start_pts,
        core_end_pts=core.end_pts,
        handle_start_pts=handle_start_pts,
        handle_end_pts=handle_end_pts,
        handle_is_tail=handle_is_tail,
        tail_handle_clipped_reason=clipped_reason,
    )


def _guard_duplicate_pts(table: PtsTable, boundaries: _HandleBoundaries) -> None:
    boundary_ticks = (
        boundaries.handle_start_pts,
        boundaries.core_start_pts,
        boundaries.core_end_pts,
        boundaries.handle_end_pts,
    )
    for tick in boundary_ticks:
        if table.is_boundary_member(tick) and table.is_ambiguous(tick):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"boundary PTS {tick} is retained multiple times in stream",
            )
    for tick in table.ticks:
        if boundaries.handle_start_pts <= tick <= boundaries.handle_end_pts and table.is_ambiguous(tick):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"duplicate PTS {tick} inside handle span [{boundaries.handle_start_pts}, {boundaries.handle_end_pts}]",
            )


def _guard_discontinuities(
    table: PtsTable, handle_start_pts: int, handle_end_pts: int
) -> None:
    if detect_discontinuity(table, handle_start_pts, handle_end_pts):
        raise TemporalHandleRefusal(
            DISCONTINUITY_SPANNED,
            f"handle span [{handle_start_pts}, {handle_end_pts}) spans a PTS discontinuity",
        )
    stream_gaps = detect_discontinuity(table, table.ticks[0], table.ticks[-1])
    for gap_a, gap_b in stream_gaps:
        if gap_a >= handle_start_pts and gap_b <= handle_end_pts:
            raise TemporalHandleRefusal(
                DISCONTINUITY_SPANNED,
                f"handle span [{handle_start_pts}, {handle_end_pts}) spans stream discontinuity ({gap_a}, {gap_b})",
            )


def _refine_with_inmemory_probe(
    request: RefinementRequest,
    candidate_provenance: Any,
    snapshot: _SourceSnapshot,
    config: _RefinementMintConfig,
) -> Mapping[str, Any]:
    """Fallback Gate-3 refinement when caller passes verified in-memory probe streams."""
    from vip_fvs.refinement_adapter import _candidate_record

    assert config.probe.probe_streams is not None and config.probe.probe_digest is not None
    _require_stream_identity_guarded(
        snapshot,
        config.probe.probe_streams,
        config.probe.probe_digest,
        config.probe.probe_provenance or "in-memory-probe",
    )

    candidate = _candidate_record(candidate_provenance, request, snapshot.sha256_before)
    validation = validate_candidate(candidate, stage_idempotency_key=request.idempotency_key)
    if validation.get("disposition") == "REJECTED":
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            "Gate-3 ingress rejected candidate: " + ",".join(validation.get("reason_codes", ())),
        )
    measured = parse_iso_bmff_timing_bytes(
        snapshot.raw_bytes, selected_stream_index=request.selected_stream_index
    )
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
    refinement = refine(
        table,
        (request.requested_start_pts, request.requested_end_pts),
        attempt_id=request.producer_attempt_id,
        tool_identity=dict(config.tool_identity or {"name": "gate3.refinement", "version": "pinned"}),
        time_domain="source_pts",
        precision="source-pts",
        retain_enumeration=True,
        source_revision_id=request.source_revision_id,
        source_content_digest=snapshot.sha256_before,
        stream_index=request.selected_stream_index,
        declared_rate=config.declared_rate,
        container_path=request.source_locator,
        selected_stream_index=request.selected_stream_index,
        request_identity=_request_identity(request),
        snapshot_evidence=config.snapshot_evidence,
    )
    if "blocked" in refinement:
        raise TemporalHandleRefusal(str(refinement["blocked"]), str(refinement))
    if not is_binding_eligible(refinement):
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, "Gate-3 refinement failed binding check")
    return refinement


def _build_core_and_handle_requests(
    binding: OccurrenceStreamBinding,
    snapshot: _SourceSnapshot,
    boundaries: _HandleBoundaries,
    config: _RefinementMintConfig,
) -> tuple[str, RefinementRequest, RefinementRequest]:
    has_clip_id = isinstance(config.clip_id, str) and bool(config.clip_id.strip())
    resolved_clip_id = (
        config.clip_id
        if has_clip_id
        else (
            f"clip:{binding.revision_id}:s{snapshot.verified_stream}:"
            f"{boundaries.core_start_pts}_{boundaries.core_end_pts}:"
            f"{boundaries.handle_start_pts}_{boundaries.handle_end_pts}"
        )
    )
    assert resolved_clip_id is not None
    req_prefix = config.request_id_prefix or f"req:{resolved_clip_id}"
    idem_prefix = config.idempotency_key_prefix or f"idem:{resolved_clip_id}"
    cand_ref = f"cand:{binding.revision_id}:row{binding.row_id}"
    measured_tb = (1, config.media_timescale)
    eff_source_locator = str(snapshot.eff_path)

    core_req = RefinementRequest(
        request_id=f"{req_prefix}:core",
        candidate_assertion_ref=cand_ref,
        source_revision_id=binding.revision_id,
        source_locator=eff_source_locator,
        expected_source_sha256=snapshot.sha256_before,
        selected_stream_index=snapshot.verified_stream,
        requested_start_pts=boundaries.core_start_pts,
        requested_end_pts=boundaries.core_end_pts,
        producer_attempt_id=f"{config.attempt_id}:core",
        idempotency_key=f"{idem_prefix}:core",
        expected_timebase=measured_tb,
    )
    handle_req = RefinementRequest(
        request_id=f"{req_prefix}:handle",
        candidate_assertion_ref=cand_ref,
        source_revision_id=binding.revision_id,
        source_locator=eff_source_locator,
        expected_source_sha256=snapshot.sha256_before,
        selected_stream_index=snapshot.verified_stream,
        requested_start_pts=boundaries.handle_start_pts,
        requested_end_pts=boundaries.handle_end_pts,
        producer_attempt_id=f"{config.attempt_id}:handle",
        idempotency_key=f"{idem_prefix}:handle",
        expected_timebase=measured_tb,
    )
    return resolved_clip_id, core_req, handle_req


def _verify_gate3_refinement_authority(label: str, ref_dict: Mapping[str, Any]) -> None:
    digest_res = assert_evidence_digest(RECORD_KIND_REFINEMENT, ref_dict)
    if is_refusal(digest_res) or not isinstance(digest_res, str):
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH, f"{label} failed Gate-3 authority digest"
        )
    if is_binding_eligible(ref_dict) is not True:
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH, f"{label} is not Gate-3 binding-eligible"
        )


def _execute_refinement_pair(
    requests: tuple[RefinementRequest, RefinementRequest],
    normalized_provenance: Any,
    snapshot: _SourceSnapshot,
    config: _RefinementMintConfig,
) -> tuple[dict[str, Any], dict[str, Any]]:
    core_req, handle_req = requests
    if config.use_in_memory_probe:
        core_ref = _refine_with_inmemory_probe(core_req, normalized_provenance, snapshot, config)
        handle_ref = _refine_with_inmemory_probe(handle_req, normalized_provenance, snapshot, config)
    else:
        core_res = refine_requested_candidate(
            core_req,
            normalized_provenance,
            tool_identity=config.tool_identity,
            declared_rate=config.declared_rate,
            snapshot_evidence=config.snapshot_evidence,
            probe_artifact_path=config.probe.probe_artifact_path,
            probe_digest=config.probe.probe_digest,
        )
        handle_res = refine_requested_candidate(
            handle_req,
            normalized_provenance,
            tool_identity=config.tool_identity,
            declared_rate=config.declared_rate,
            snapshot_evidence=config.snapshot_evidence,
            probe_artifact_path=config.probe.probe_artifact_path,
            probe_digest=config.probe.probe_digest,
        )
        core_ref = core_res.measured_refinement
        handle_ref = handle_res.measured_refinement

    core_dict = dict(core_ref)
    handle_dict = dict(handle_ref)
    _verify_gate3_refinement_authority("core_refinement", core_dict)
    _verify_gate3_refinement_authority("handle_refinement", handle_dict)
    return core_dict, handle_dict


def _verify_post_refinement_immutability(
    binding: OccurrenceStreamBinding,
    snapshot: _SourceSnapshot,
    source_root: str | Path | None,
    max_source_bytes: int,
) -> None:
    options = _FileGuardOptions(
        expected_sha256=snapshot.sha256_before,
        source_root=source_root,
        max_bytes=max_source_bytes,
        keep_bytes=False,
    )
    _eff_after, sha256_after, _bytes_after, file_ident_after = _read_regular_file_guarded(
        binding.source_path, options
    )
    if sha256_after != snapshot.sha256_before or file_ident_after != snapshot.file_ident_before:
        raise TemporalHandleRefusal(
            SOURCE_BYTES_MUTATED,
            f"source file mutated during temporal refinement: {binding.source_path}",
        )


def _is_derived_interval_end_entry(item: Any) -> bool:
    if not isinstance(item, Mapping):
        return False
    return item.get("boundary") == "interval_end" and item.get("state") == "DERIVED_NOT_OBSERVED"


def _assemble_measured_clip(
    clip_id: str,
    binding: OccurrenceStreamBinding,
    refinements: tuple[dict[str, Any], dict[str, Any]],
    boundaries: _HandleBoundaries,
) -> MeasuredClipWithHandles:
    core_dict, handle_dict = refinements
    if boundaries.handle_is_tail:
        handle_uncertainty = tuple(handle_dict.get("uncertainty") or ())
        interval_end_entries = [
            item for item in handle_uncertainty if _is_derived_interval_end_entry(item)
        ]
        if len(interval_end_entries) != 1:
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                "Gate-3 stream-tail refinement missing unique interval_end uncertainty record",
            )
        tail_derivation = str(interval_end_entries[0]["derivation"])
        return MeasuredClipWithHandles(
            clip_id=clip_id,
            occurrence_binding=binding,
            core_refinement=core_dict,
            handle_refinement=handle_dict,
            end_is_stream_tail=True,
            end_boundary_evidence="DERIVED_STREAM_TAIL",
            interval_end_state="DERIVED_NOT_OBSERVED",
            last_frame_extent_state="UNCERTAIN",
            tail_derivation=tail_derivation,
            tail_handle_clipped_reason=None,
            uncertainty=handle_uncertainty,
        )

    return MeasuredClipWithHandles(
        clip_id=clip_id,
        occurrence_binding=binding,
        core_refinement=core_dict,
        handle_refinement=handle_dict,
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
        tail_derivation=None,
        tail_handle_clipped_reason=boundaries.tail_handle_clipped_reason,
        uncertainty=(),
    )


def _load_source_snapshot(
    binding: OccurrenceStreamBinding,
    source_root: str | Path | None,
    max_source_bytes: int,
) -> _SourceSnapshot:
    verified_stream = binding.require_verified_stream()
    read_options = _FileGuardOptions(
        expected_sha256=binding.source_sha256,
        source_root=source_root,
        max_bytes=max_source_bytes,
        keep_bytes=True,
    )
    eff_path, sha256_before, raw_bytes, file_ident_before = _read_regular_file_guarded(
        binding.source_path, read_options
    )
    assert raw_bytes is not None
    return _SourceSnapshot(
        eff_path=eff_path,
        sha256_before=sha256_before,
        raw_bytes=raw_bytes,
        file_ident_before=file_ident_before,
        verified_stream=verified_stream,
    )


def refine_clip_with_handles(
    candidate_or_binding: OccurrenceStreamBinding | Mapping[str, Any] | Any,
    *,
    manifest_digest: str | None = None,
    inventory_digest: str | None = None,
    occurrence_id: str | None = None,
    occurrence_identity_state: Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"] | None = None,
    row_id: int | None = None,
    candidate_pts: int | None = None,
    core_start_pts: int | None = None,
    core_end_pts: int | None = None,
    handle_start_pts: int | None = None,
    handle_end_pts: int | None = None,
    core_pre_frames: int = 0,
    core_post_frames: int = 1,
    head_handle_frames: int = 0,
    tail_handle_frames: int = 0,
    expected_timebase: tuple[int, int] | TimeBase | None = None,
    allow_derived_stream_tail: bool = False,
    out_of_bounds_policy: Literal["REFUSE", "CLIP_TO_BOUNDARY"] = "REFUSE",
    require_verified_occurrence: bool = False,
    probe_artifact_path: str | Path | None = None,
    probe_digest: str | None = None,
    probe_streams: Sequence[Mapping[str, Any]] | None = None,
    probe_provenance: str | None = None,
    source_root: str | Path | None = None,
    clip_id: str | None = None,
    attempt_id: str = "fvs-temporal-handles",
    request_id_prefix: str | None = None,
    idempotency_key_prefix: str | None = None,
    tool_identity: Mapping[str, Any] | None = None,
    declared_rate: Any = None,
    snapshot_evidence: Mapping[str, Any] | None = None,
    max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
) -> MeasuredClipWithHandles:
    """Measure source-native integer PTS core and handle intervals and mint Gate-3 refinements."""
    spec = _IntervalSpec(
        candidate_pts, core_start_pts, core_end_pts, handle_start_pts, handle_end_pts,
        core_pre_frames, core_post_frames, head_handle_frames, tail_handle_frames,
        allow_derived_stream_tail, out_of_bounds_policy,
    )
    _validate_handle_spec(spec, require_verified_occurrence)
    binding = resolve_occurrence_stream_binding(
        candidate_or_binding,
        manifest_digest=manifest_digest, inventory_digest=inventory_digest,
        occurrence_id=occurrence_id, occurrence_identity_state=occurrence_identity_state,
        row_id=row_id, require_verified_occurrence=require_verified_occurrence,
    )
    snapshot = _load_source_snapshot(binding, source_root, max_source_bytes)
    measured = _measure_container_timing(snapshot.raw_bytes, snapshot.verified_stream)
    probe = _ProbeEvidence(
        probe_artifact_path, probe_digest, probe_streams, probe_provenance, max_source_bytes
    )
    use_in_memory_probe = _verify_multitrack_probe(snapshot, measured, probe)
    media_timescale, table = _build_verified_pts_table(
        candidate_or_binding, measured, expected_timebase
    )
    boundaries = _resolve_handle_boundaries(table, measured, candidate_or_binding, spec)
    _guard_duplicate_pts(table, boundaries)
    _guard_discontinuities(table, boundaries.handle_start_pts, boundaries.handle_end_pts)
    mint_config = _RefinementMintConfig(
        clip_id, attempt_id, request_id_prefix, idempotency_key_prefix,
        tool_identity, declared_rate, snapshot_evidence,
        use_in_memory_probe, probe, media_timescale,
    )
    resolved_clip_id, core_req, handle_req = _build_core_and_handle_requests(
        binding, snapshot, boundaries, mint_config
    )
    normalized_provenance = _with_normalized_source_path(candidate_or_binding, snapshot.eff_path)
    refinements = _execute_refinement_pair(
        (core_req, handle_req), normalized_provenance, snapshot, mint_config
    )
    _verify_post_refinement_immutability(binding, snapshot, source_root, max_source_bytes)
    return _assemble_measured_clip(resolved_clip_id, binding, refinements, boundaries)


__all__ = [
    "CANDIDATE_PTS_NOT_OBSERVED",
    "CORE_INTERVAL_OUT_OF_BOUNDS",
    "EDIT_LIST_ORIGIN_NOT_APPLIED",
    "HANDLE_OUT_OF_BOUNDS",
    "INVALID_CORE_SPECIFICATION",
    "INVALID_HANDLE_SPECIFICATION",
    "NON_INTEGER_SOURCE_PTS",
    "SOURCE_BYTES_MUTATED",
    "SOURCE_HARDLINK_REFUSED",
    "SOURCE_NOT_REGULAR",
    "SOURCE_PATH_CONTAINMENT_VIOLATION",
    "SOURCE_QUOTA_EXCEEDED",
    "SOURCE_SYMLINK_REFUSED",
    "TemporalHandleRefusal",
    "refine_clip_with_handles",
    "resolve_occurrence_stream_binding",
    "verify_source_file_immutable_no_links",
]
