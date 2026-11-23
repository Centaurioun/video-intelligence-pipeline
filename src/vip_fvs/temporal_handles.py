"""Source-native PTS and context-handle refinement for W2 / M2.

Bridges provenance-verified retrieval candidates / ``OccurrenceStreamBinding``
instances with frozen Gate-3 byte-bound refinement to emit
``MeasuredClipWithHandles`` records with separate ``is_binding_eligible``
core and handle refinements.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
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


def _get(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _require_exact_int(value: Any, name: str, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TemporalHandleRefusal(
            NON_INTEGER_SOURCE_PTS,
            f"{name} must be an exact integer (never float/bool), got {type(value).__name__}",
        )
    if minimum is not None and value < minimum:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION if "handle" in name else INVALID_CORE_SPECIFICATION,
            f"{name} must be >= {minimum}, got {value}",
        )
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
    if (
        sys.platform == "darwin"
        and len(parts) >= 2
        and parts[0] == os.sep
        and _is_darwin_system_root_alias(parts[1])
    ):
        return Path(os.sep, "private", *parts[1:])
    return path


def _map_open_oserror(exc: OSError, display: str, *, missing_code: str) -> TemporalHandleRefusal:
    if exc.errno in _SYMLINK_ERRNOS:
        return TemporalHandleRefusal(SOURCE_SYMLINK_REFUSED, f"symlink refused: {display}")
    if exc.errno in (errno.ENOTDIR, errno.EISDIR):
        return TemporalHandleRefusal(SOURCE_NOT_REGULAR, f"not a regular file/dir: {display}")
    if exc.errno in (errno.ENOENT, errno.EACCES, errno.EPERM):
        return TemporalHandleRefusal(missing_code, f"cannot open {display}: {exc.strerror}")
    return TemporalHandleRefusal(missing_code, f"cannot open {display}: {exc.strerror}")


def _traverse_and_open_nofollow(
    base_dir: Path,
    rel_parts: tuple[str, ...],
    display: str,
    *,
    check_base_symlink: bool,
    missing_code: str,
) -> tuple[int, os.stat_result]:
    if not rel_parts or any(p in ("", ".", "..") for p in rel_parts):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"invalid relative path components: {display}",
        )
    if check_base_symlink:
        try:
            base_info = os.lstat(base_dir)
        except OSError as exc:
            raise _map_open_oserror(exc, str(base_dir), missing_code=missing_code) from exc
        if stat.S_ISLNK(base_info.st_mode):
            raise TemporalHandleRefusal(
                SOURCE_SYMLINK_REFUSED, f"base directory is a symlink: {base_dir}"
            )
    try:
        dir_fd = os.open(
            str(base_dir),
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
        )
    except OSError as exc:
        raise _map_open_oserror(exc, str(base_dir), missing_code=missing_code) from exc

    try:
        for comp in rel_parts[:-1]:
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
                next_fd = os.open(
                    comp,
                    os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
                    dir_fd=dir_fd,
                )
            except OSError as exc:
                raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
            os.close(dir_fd)
            dir_fd = next_fd

        leaf_name = rel_parts[-1]
        try:
            leaf_lstat = os.lstat(leaf_name, dir_fd=dir_fd)
        except OSError as exc:
            raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
        if stat.S_ISLNK(leaf_lstat.st_mode):
            raise TemporalHandleRefusal(
                SOURCE_SYMLINK_REFUSED, f"leaf path is a symlink: {display}"
            )
        if not stat.S_ISREG(leaf_lstat.st_mode):
            raise TemporalHandleRefusal(
                SOURCE_NOT_REGULAR, f"source is not a regular file: {display}"
            )
        try:
            leaf_fd = os.open(
                leaf_name,
                os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC | _O_NONBLOCK,
                dir_fd=dir_fd,
            )
        except OSError as exc:
            raise _map_open_oserror(exc, display, missing_code=missing_code) from exc
        return leaf_fd, leaf_lstat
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


def _read_regular_file_guarded(
    path: str | Path,
    *,
    expected_sha256: str | None = None,
    source_root: str | Path | None = None,
    max_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
    keep_bytes: bool = False,
    missing_code: str = STREAM_IDENTITY_MISMATCH,
) -> tuple[Path, str, bytes | None, tuple[int, int, int, int, int, int]]:
    if not isinstance(path, (str, Path)):
        raise TemporalHandleRefusal(missing_code, "source path must be str or Path")
    path_text = os.fspath(path)
    if not isinstance(path_text, str) or not path_text.strip() or "\x00" in path_text:
        raise TemporalHandleRefusal(missing_code, "source path must be a non-empty string without NUL")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")

    raw = Path(path_text)
    if any(part == ".." for part in raw.parts):
        raise TemporalHandleRefusal(
            SOURCE_PATH_CONTAINMENT_VIOLATION,
            f"path traversal '..' is not allowed: {path_text!r}",
        )

    if source_root is not None:
        root_text = os.fspath(source_root)
        if not isinstance(root_text, str) or not root_text.strip() or "\x00" in root_text:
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
        if raw.is_absolute():
            candidate_raw = raw
            if candidate_raw.is_relative_to(root_path):
                rel = candidate_raw.relative_to(root_path)
            else:
                canonical_candidate = _strip_darwin_system_alias(candidate_raw)
                if canonical_candidate.is_relative_to(canonical_root):
                    rel = canonical_candidate.relative_to(canonical_root)
                else:
                    raise TemporalHandleRefusal(
                        SOURCE_PATH_CONTAINMENT_VIOLATION,
                        f"source path {path_text!r} escapes source_root {root_text!r}",
                    )
        else:
            rel = raw
        if not rel.parts:
            raise TemporalHandleRefusal(
                SOURCE_PATH_CONTAINMENT_VIOLATION,
                f"source path {path_text!r} cannot name directory root itself",
            )
        # Check intermediate components of canonical_root for symlinks too
        if len(canonical_root.parts) > 1:
            _check_ancestor_components_no_symlink(canonical_root, missing_code=missing_code)
        leaf_fd, leaf_lstat = _traverse_and_open_nofollow(
            canonical_root,
            rel.parts,
            path_text,
            check_base_symlink=False,
            missing_code=missing_code,
        )
        effective_path = canonical_root / rel
    else:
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
        if (
            sys.platform == "darwin"
            and len(canonical_raw.parts) >= 3
            and canonical_raw.parts[1] == "private"
            and canonical_raw.parts[2] in _DARWIN_SYSTEM_SYMLINK_ROOTS
        ):
            base_dir = Path(os.sep, "private", canonical_raw.parts[2])
            rel_parts = canonical_raw.parts[3:]
            if not rel_parts:
                raise TemporalHandleRefusal(
                    SOURCE_NOT_REGULAR, f"source path has no leaf filename: {path_text!r}"
                )
        leaf_fd, leaf_lstat = _traverse_and_open_nofollow(
            base_dir,
            rel_parts,
            path_text,
            check_base_symlink=False,
            missing_code=missing_code,
        )
        effective_path = raw

    try:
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

        hasher = hashlib.sha256()
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(leaf_fd, _READ_CHUNK_BYTES)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise TemporalHandleRefusal(
                    SOURCE_QUOTA_EXCEEDED,
                    f"source grew past quota {max_bytes} during read: {path_text}",
                )
            hasher.update(chunk)
            if keep_bytes:
                chunks.append(chunk)

        after = os.fstat(leaf_fd)
        before_id = _stat_identity(before)
        if _stat_identity(after) != before_id:
            raise TemporalHandleRefusal(
                SOURCE_BYTES_MUTATED, f"source metadata mutated during read: {path_text}"
            )
    finally:
        os.close(leaf_fd)

    digest = hasher.hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            f"digest mismatch for {path_text}: expected {expected_sha256}, got {digest}",
        )
    payload = b"".join(chunks) if keep_bytes else None
    return effective_path, digest, payload, before_id


def _check_ancestor_components_no_symlink(dir_path: Path, *, missing_code: str) -> None:
    parts = dir_path.parts
    if len(parts) <= 1:
        return
    start_idx = 1
    cur = Path(os.sep)
    if (
        sys.platform == "darwin"
        and len(parts) >= 3
        and parts[1] == "private"
        and parts[2] in _DARWIN_SYSTEM_SYMLINK_ROOTS
    ):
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
    eff_path, digest, _payload, _ident = _read_regular_file_guarded(
        path,
        expected_sha256=expected_sha256,
        source_root=source_root,
        max_bytes=max_bytes,
        keep_bytes=False,
    )
    return eff_path, digest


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
        raw_stream_state = _get(candidate_or_binding, "stream_attribution_state")
        raw_stream = _get(candidate_or_binding, "selected_stream_index")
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
        if isinstance(raw_stream, bool) or not isinstance(raw_stream, int) or raw_stream < 0:
            raise TemporalHandleRefusal(
                CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
                f"selected_stream_index must be a non-negative exact integer, got {raw_stream!r}",
            )

        eff_row_id = row_id if row_id is not None else _get(candidate_or_binding, "row_id")
        if eff_row_id is not None and (
            isinstance(eff_row_id, bool) or not isinstance(eff_row_id, int) or eff_row_id < 0
        ):
            raise TemporalHandleRefusal(
                STREAM_IDENTITY_MISMATCH,
                f"row_id must be a non-negative exact integer, got {eff_row_id!r}",
            )

        eff_manifest_digest = (
            manifest_digest
            if manifest_digest is not None
            else _get(candidate_or_binding, "manifest_digest")
        )
        eff_inventory_digest = (
            inventory_digest
            if inventory_digest is not None
            else _get(candidate_or_binding, "inventory_digest")
        )
        if not isinstance(eff_manifest_digest, str) or not isinstance(eff_inventory_digest, str):
            raise TemporalHandleRefusal(
                OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
                "manifest_digest and inventory_digest are required to hydrate candidate binding",
            )
        try:
            binding = OccurrenceStreamBinding.from_candidate(
                candidate_or_binding,
                manifest_digest=eff_manifest_digest,
                inventory_digest=eff_inventory_digest,
                occurrence_id=occurrence_id,
                occurrence_identity_state=occurrence_identity_state,
                row_id=row_id,
            )
        except (ReelsContractError, TypeError) as exc:
            msg = str(exc)
            if CANDIDATE_STREAM_IDENTITY_UNESTABLISHED in msg:
                raise TemporalHandleRefusal(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED, msg) from exc
            if OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST in msg:
                raise TemporalHandleRefusal(
                    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST, msg
                ) from exc
            raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, msg) from exc

        raw_source_revision_id = _get(candidate_or_binding, "source_revision_id")
        if raw_source_revision_id is not None and raw_source_revision_id != binding.revision_id:
            raise TemporalHandleRefusal(
                STREAM_IDENTITY_MISMATCH,
                f"candidate source_revision_id {raw_source_revision_id!r} != revision_id {binding.revision_id!r}",
            )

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


def _normalize_timebase_arg(
    tb: tuple[int, int] | TimeBase, label: str
) -> tuple[int, int]:
    if isinstance(tb, TimeBase):
        return tb.num, tb.den
    if isinstance(tb, (tuple, list)) and len(tb) == 2:
        num, den = tb
        if (
            isinstance(num, bool)
            or not isinstance(num, int)
            or isinstance(den, bool)
            or not isinstance(den, int)
            or num <= 0
            or den <= 0
        ):
            raise TemporalHandleRefusal(
                TIMEBASE_MISMATCH,
                f"{label} must contain positive exact integers, got {tb!r}",
            )
        return num, den
    raise TemporalHandleRefusal(
        TIMEBASE_MISMATCH, f"{label} must be a (num, den) tuple or TimeBase"
    )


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

    if not isinstance(candidate_or_binding, OccurrenceStreamBinding):
        cand_num = _get(
            candidate_or_binding,
            "source_timebase_num",
            _get(candidate_or_binding, "timebase_num", _get(candidate_or_binding, "time_base_num")),
        )
        cand_den = _get(
            candidate_or_binding,
            "source_timebase_den",
            _get(candidate_or_binding, "timebase_den", _get(candidate_or_binding, "time_base_den")),
        )
        if cand_num is not None or cand_den is not None:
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


def _refine_with_inmemory_probe(
    request: RefinementRequest,
    candidate_provenance: Any,
    *,
    container_bytes: bytes,
    source_digest_before: str,
    probe_streams: Sequence[Mapping[str, Any]],
    probe_digest: str,
    probe_provenance: str,
    tool_identity: Mapping[str, Any] | None,
    declared_rate: Any,
    snapshot_evidence: Mapping[str, Any] | None,
) -> Mapping[str, Any]:
    """Fallback Gate-3 refinement when caller passes verified in-memory probe streams."""
    from vip_fvs.refinement_adapter import _candidate_record

    try:
        require_stream_identity(
            container_bytes=container_bytes,
            container_sha256=source_digest_before,
            probe_streams=probe_streams,
            probe_digest=probe_digest,
            probe_provenance=probe_provenance,
            selected_stream_index=request.selected_stream_index,
        )
    except StreamIdentityUnproven as exc:
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, exc.reason) from exc

    candidate = _candidate_record(candidate_provenance, request, source_digest_before)
    validation = validate_candidate(candidate, stage_idempotency_key=request.idempotency_key)
    if validation.get("disposition") == "REJECTED":
        raise TemporalHandleRefusal(
            STREAM_IDENTITY_MISMATCH,
            "Gate-3 ingress rejected candidate: " + ",".join(validation.get("reason_codes", ())),
        )
    measured = parse_iso_bmff_timing_bytes(
        container_bytes, selected_stream_index=request.selected_stream_index
    )
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(measured["pts_ticks"]))
    refinement = refine(
        table,
        (request.requested_start_pts, request.requested_end_pts),
        attempt_id=request.producer_attempt_id,
        tool_identity=dict(tool_identity or {"name": "gate3.refinement", "version": "pinned"}),
        time_domain="source_pts",
        precision="source-pts",
        retain_enumeration=True,
        source_revision_id=request.source_revision_id,
        source_content_digest=source_digest_before,
        stream_index=request.selected_stream_index,
        declared_rate=declared_rate,
        container_path=request.source_locator,
        selected_stream_index=request.selected_stream_index,
        request_identity=_request_identity(request),
        snapshot_evidence=snapshot_evidence,
    )
    if "blocked" in refinement:
        raise TemporalHandleRefusal(str(refinement["blocked"]), str(refinement))
    if not is_binding_eligible(refinement):
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, "Gate-3 refinement failed binding check")
    return refinement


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
    # 1. Validate policy flags & numeric inputs strictly (no floats/bools, no seconds * fps)
    if not isinstance(allow_derived_stream_tail, bool):
        raise TypeError("allow_derived_stream_tail must be bool")
    if out_of_bounds_policy not in OUT_OF_BOUNDS_POLICIES:
        raise ValueError(f"out_of_bounds_policy must be one of {OUT_OF_BOUNDS_POLICIES}")
    if not isinstance(require_verified_occurrence, bool):
        raise TypeError("require_verified_occurrence must be bool")

    _require_exact_int(core_pre_frames, "core_pre_frames", minimum=0)
    _require_exact_int(core_post_frames, "core_post_frames", minimum=1)
    _require_exact_int(head_handle_frames, "head_handle_frames", minimum=0)
    _require_exact_int(tail_handle_frames, "tail_handle_frames", minimum=0)

    if candidate_pts is not None:
        _require_exact_int(candidate_pts, "candidate_pts")
    if core_start_pts is not None:
        _require_exact_int(core_start_pts, "core_start_pts")
    if core_end_pts is not None:
        _require_exact_int(core_end_pts, "core_end_pts")
    if handle_start_pts is not None:
        _require_exact_int(handle_start_pts, "handle_start_pts")
    if handle_end_pts is not None:
        _require_exact_int(handle_end_pts, "handle_end_pts")

    if (core_start_pts is None) != (core_end_pts is None):
        raise TemporalHandleRefusal(
            INVALID_CORE_SPECIFICATION,
            "core_start_pts and core_end_pts must be provided together",
        )
    if (core_start_pts is not None or core_end_pts is not None) and (
        core_pre_frames != 0 or core_post_frames != 1
    ):
        raise TemporalHandleRefusal(
            INVALID_CORE_SPECIFICATION,
            "specify either core_start_pts/core_end_pts or non-default core_pre_frames/core_post_frames, not both",
        )
    if handle_start_pts is not None and head_handle_frames != 0:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            "specify either handle_start_pts or head_handle_frames, not both",
        )
    if handle_end_pts is not None and tail_handle_frames != 0:
        raise TemporalHandleRefusal(
            INVALID_HANDLE_SPECIFICATION,
            "specify either handle_end_pts or tail_handle_frames, not both",
        )

    # 2. Provenance & verified stream attribution gate (fail closed on UNESTABLISHED)
    binding = resolve_occurrence_stream_binding(
        candidate_or_binding,
        manifest_digest=manifest_digest,
        inventory_digest=inventory_digest,
        occurrence_id=occurrence_id,
        occurrence_identity_state=occurrence_identity_state,
        row_id=row_id,
        require_verified_occurrence=require_verified_occurrence,
    )
    verified_stream = binding.require_verified_stream()

    # 3. Link-safe, hardlink-safe, containment-checked container read & SHA-256 check
    eff_path, sha256_before, raw_bytes, file_ident_before = _read_regular_file_guarded(
        binding.source_path,
        expected_sha256=binding.source_sha256,
        source_root=source_root,
        max_bytes=max_source_bytes,
        keep_bytes=True,
    )
    assert raw_bytes is not None

    # 4. Container timing measurement & edit-list / stream checks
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
    if origin_ticks is not None and (
        isinstance(origin_ticks, bool) or not isinstance(origin_ticks, int) or origin_ticks != 0
    ):
        raise TemporalHandleRefusal(
            EDIT_LIST_ORIGIN_NOT_APPLIED,
            f"nonzero presentation_origin_ticks={origin_ticks!r} is not supported",
        )

    # 5. Multi-track stream identity proof (with link-guarded probe read)
    stream_count = measured.get("stream_count", 1)
    use_in_memory_probe = False
    if isinstance(stream_count, int) and not isinstance(stream_count, bool) and stream_count > 1:
        if probe_artifact_path is not None:
            if not isinstance(probe_digest, str) or not probe_digest:
                raise TemporalHandleRefusal(
                    STREAM_IDENTITY_MISMATCH,
                    "probe_digest is required when probe_artifact_path is provided",
                )
            _p_path, _p_sha, probe_bytes, _p_ident = _read_regular_file_guarded(
                probe_artifact_path,
                expected_sha256=probe_digest,
                source_root=None,
                max_bytes=max_source_bytes,
                keep_bytes=True,
                missing_code=STREAM_IDENTITY_MISMATCH,
            )
            assert probe_bytes is not None
            try:
                probe_payload = json.loads(probe_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise TemporalHandleRefusal(
                    STREAM_IDENTITY_MISMATCH, f"invalid probe JSON: {exc}"
                ) from exc
            parsed_streams = (
                probe_payload.get("streams") if isinstance(probe_payload, Mapping) else None
            )
            try:
                require_stream_identity(
                    container_bytes=raw_bytes,
                    container_sha256=sha256_before,
                    probe_streams=parsed_streams,
                    probe_digest=probe_digest,
                    probe_provenance=str(probe_artifact_path),
                    selected_stream_index=verified_stream,
                )
            except StreamIdentityUnproven as exc:
                raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, exc.reason) from exc
        elif probe_streams is not None and isinstance(probe_digest, str) and probe_digest:
            use_in_memory_probe = True
            try:
                require_stream_identity(
                    container_bytes=raw_bytes,
                    container_sha256=sha256_before,
                    probe_streams=probe_streams,
                    probe_digest=probe_digest,
                    probe_provenance=probe_provenance or "in-memory-probe",
                    selected_stream_index=verified_stream,
                )
            except StreamIdentityUnproven as exc:
                raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, exc.reason) from exc
        else:
            raise TemporalHandleRefusal(
                STREAM_IDENTITY_MISMATCH,
                "multi-track container requires proven stream identity probe evidence",
            )

    # 6. Timebase verification
    media_timescale = measured.get("media_timescale")
    if isinstance(media_timescale, bool) or not isinstance(media_timescale, int) or media_timescale <= 0:
        raise TemporalHandleRefusal(TIMEBASE_MISMATCH, f"invalid measured media_timescale: {media_timescale!r}")
    _validate_timebase_against_measured(candidate_or_binding, expected_timebase, media_timescale)

    # 7. Construct PtsTable and resolve 5-way core & handle PTS boundaries
    try:
        table = PtsTable(TimeBase(1, media_timescale), tuple(measured["pts_ticks"]))
    except ValueError as exc:
        raise TemporalHandleRefusal(STREAM_IDENTITY_MISMATCH, f"invalid PTS table: {exc}") from exc

    n_frames = len(table.ticks)
    last_observed_pts = table.ticks[-1]

    # Validate explicit candidate_pts if provided
    if candidate_pts is not None:
        if not table.is_boundary_member(candidate_pts):
            raise TemporalHandleRefusal(
                CANDIDATE_PTS_NOT_OBSERVED,
                f"candidate_pts={candidate_pts} is not an observed frame start PTS",
            )
        if table.is_ambiguous(candidate_pts):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"candidate_pts={candidate_pts} appears multiple times in stream",
            )

    # Resolve core interval [core_start_pts, core_end_pts)
    core_is_tail = False
    if core_start_pts is None:
        eff_cand_pts = candidate_pts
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
            if not table.is_boundary_member(eff_cand_pts):
                raise TemporalHandleRefusal(
                    CANDIDATE_PTS_NOT_OBSERVED,
                    f"source_sample_pts={eff_cand_pts} is not an observed frame start PTS",
                )
            if table.is_ambiguous(eff_cand_pts):
                raise TemporalHandleRefusal(
                    DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                    f"source_sample_pts={eff_cand_pts} appears multiple times in stream",
                )
        cand_idx = table.ordinal_of(eff_cand_pts)
        assert cand_idx is not None
        core_start_idx = cand_idx - core_pre_frames
        core_end_idx = cand_idx + core_post_frames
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
            if not allow_derived_stream_tail:
                raise TemporalHandleRefusal(
                    TERMINAL_FRAME_EXTENT_UNCERTAIN,
                    "core interval extends to stream tail while allow_derived_stream_tail=False",
                )
            tail = _resolve_admissible_tail(table, measured)
            if tail is None:
                raise TemporalHandleRefusal(
                    TERMINAL_FRAME_EXTENT_UNCERTAIN,
                    "terminal frame extent is uncertain (duration mismatch or non-extending duration)",
                )
            resolved_core_end = tail.end_ticks
            core_is_tail = True
        else:
            resolved_core_end = table.ticks[core_end_idx]
    else:
        assert core_end_pts is not None
        if core_end_pts <= core_start_pts:
            raise TemporalHandleRefusal(
                INVALID_CORE_SPECIFICATION,
                f"core_end_pts ({core_end_pts}) must be > core_start_pts ({core_start_pts})",
            )
        if not table.is_boundary_member(core_start_pts):
            raise TemporalHandleRefusal(
                CANDIDATE_PTS_NOT_OBSERVED,
                f"core_start_pts={core_start_pts} is not an observed frame start PTS",
            )
        if table.is_ambiguous(core_start_pts):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"core_start_pts={core_start_pts} appears multiple times in stream",
            )
        core_start_idx = table.ordinal_of(core_start_pts)
        assert core_start_idx is not None
        resolved_core_start = core_start_pts

        if table.is_boundary_member(core_end_pts):
            if table.is_ambiguous(core_end_pts):
                raise TemporalHandleRefusal(
                    DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                    f"core_end_pts={core_end_pts} appears multiple times in stream",
                )
            core_end_idx = table.ordinal_of(core_end_pts)
            assert core_end_idx is not None
            resolved_core_end = core_end_pts
            core_is_tail = False
        elif core_end_pts > last_observed_pts:
            if not allow_derived_stream_tail:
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
            resolved_core_end = tail.end_ticks
            core_end_idx = n_frames
            core_is_tail = True
        else:
            raise TemporalHandleRefusal(
                INVALID_CORE_SPECIFICATION,
                f"interior core_end_pts={core_end_pts} is not an observed next-frame PTS",
            )

    # Resolve leading handle start
    if handle_start_pts is not None:
        if handle_start_pts > resolved_core_start:
            raise TemporalHandleRefusal(
                INVALID_HANDLE_SPECIFICATION,
                f"handle_start_pts ({handle_start_pts}) must be <= core_start_pts ({resolved_core_start})",
            )
        if handle_start_pts < table.ticks[0]:
            if out_of_bounds_policy == "REFUSE":
                raise TemporalHandleRefusal(
                    HANDLE_OUT_OF_BOUNDS,
                    f"handle_start_pts={handle_start_pts} precedes first observed PTS {table.ticks[0]}",
                )
            resolved_handle_start = table.ticks[0]
        else:
            if not table.is_boundary_member(handle_start_pts):
                raise TemporalHandleRefusal(
                    INVALID_HANDLE_SPECIFICATION,
                    f"handle_start_pts={handle_start_pts} is not an observed frame start PTS",
                )
            resolved_handle_start = handle_start_pts
    else:
        target_start_idx = core_start_idx - head_handle_frames
        if target_start_idx < 0:
            if out_of_bounds_policy == "REFUSE":
                raise TemporalHandleRefusal(
                    HANDLE_OUT_OF_BOUNDS,
                    f"head_handle_frames={head_handle_frames} precedes frame 0",
                )
            target_start_idx = 0
        resolved_handle_start = table.ticks[target_start_idx]

    # Resolve trailing handle end (5-way terminal-frame semantics)
    tail_handle_clipped_reason: str | None = None
    handle_is_tail = False
    if core_is_tail:
        if handle_end_pts is not None:
            if handle_end_pts < resolved_core_end:
                raise TemporalHandleRefusal(
                    INVALID_HANDLE_SPECIFICATION,
                    f"handle_end_pts ({handle_end_pts}) must be >= core_end_pts ({resolved_core_end})",
                )
            if handle_end_pts > resolved_core_end and out_of_bounds_policy == "REFUSE":
                raise TemporalHandleRefusal(
                    TERMINAL_FRAME_EXTENT_UNCERTAIN,
                    f"handle_end_pts ({handle_end_pts}) exceeds derived stream tail ({resolved_core_end})",
                )
        elif tail_handle_frames > 0 and out_of_bounds_policy == "REFUSE":
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                "cannot extend tail handle past stream-tail core under out_of_bounds_policy='REFUSE'",
            )
        resolved_handle_end = resolved_core_end
        handle_is_tail = True
    else:
        if handle_end_pts is not None:
            if handle_end_pts < resolved_core_end:
                raise TemporalHandleRefusal(
                    INVALID_HANDLE_SPECIFICATION,
                    f"handle_end_pts ({handle_end_pts}) must be >= core_end_pts ({resolved_core_end})",
                )
            if handle_end_pts <= last_observed_pts:
                if not table.is_boundary_member(handle_end_pts):
                    raise TemporalHandleRefusal(
                        INVALID_HANDLE_SPECIFICATION,
                        f"interior handle_end_pts={handle_end_pts} is not an observed next-frame PTS",
                    )
                resolved_handle_end = handle_end_pts
                handle_is_tail = False
            else:
                tail = _resolve_admissible_tail(table, measured) if allow_derived_stream_tail else None
                if tail is not None and (
                    handle_end_pts == tail.end_ticks
                    or (handle_end_pts > tail.end_ticks and out_of_bounds_policy == "CLIP_TO_BOUNDARY")
                ):
                    resolved_handle_end = tail.end_ticks
                    handle_is_tail = True
                elif out_of_bounds_policy == "CLIP_TO_BOUNDARY" and not (
                    allow_derived_stream_tail and tail is not None
                ):
                    resolved_handle_end = last_observed_pts
                    handle_is_tail = False
                    tail_handle_clipped_reason = TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
                else:
                    raise TemporalHandleRefusal(
                        TERMINAL_FRAME_EXTENT_UNCERTAIN,
                        f"handle_end_pts={handle_end_pts} exceeds observed terminal boundary {last_observed_pts}",
                    )
        else:
            target_end_idx = core_end_idx + tail_handle_frames
            if target_end_idx < n_frames:
                resolved_handle_end = table.ticks[target_end_idx]
                handle_is_tail = False
            else:
                tail = _resolve_admissible_tail(table, measured) if allow_derived_stream_tail else None
                if target_end_idx == n_frames and tail is not None:
                    resolved_handle_end = tail.end_ticks
                    handle_is_tail = True
                elif target_end_idx > n_frames and tail is not None and out_of_bounds_policy == "CLIP_TO_BOUNDARY":
                    resolved_handle_end = tail.end_ticks
                    handle_is_tail = True
                elif out_of_bounds_policy == "CLIP_TO_BOUNDARY" and not (
                    allow_derived_stream_tail and tail is not None
                ):
                    resolved_handle_end = last_observed_pts
                    handle_is_tail = False
                    tail_handle_clipped_reason = TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
                else:
                    raise TemporalHandleRefusal(
                        TERMINAL_FRAME_EXTENT_UNCERTAIN,
                        "tail handle extends past terminal frame without admissible derived stream tail",
                    )

    # 8. Duplicate-PTS ambiguity guard across candidate, boundaries, and full handle span
    for tick in (resolved_handle_start, resolved_core_start, resolved_core_end, resolved_handle_end):
        if table.is_boundary_member(tick) and table.is_ambiguous(tick):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"boundary PTS {tick} is retained multiple times in stream",
            )
    for tick in table.ticks:
        if resolved_handle_start <= tick <= resolved_handle_end and table.is_ambiguous(tick):
            raise TemporalHandleRefusal(
                DUPLICATE_PTS_BOUNDARY_AMBIGUOUS,
                f"duplicate PTS {tick} inside handle span [{resolved_handle_start}, {resolved_handle_end}]",
            )

    # 9. Discontinuity guard across handle span (plus stream-wide check to catch 2-frame blind spot)
    if detect_discontinuity(table, resolved_handle_start, resolved_handle_end):
        raise TemporalHandleRefusal(
            DISCONTINUITY_SPANNED,
            f"handle span [{resolved_handle_start}, {resolved_handle_end}) spans a PTS discontinuity",
        )
    stream_gaps = detect_discontinuity(table, table.ticks[0], table.ticks[-1])
    for gap_a, gap_b in stream_gaps:
        if gap_a >= resolved_handle_start and gap_b <= resolved_handle_end:
            raise TemporalHandleRefusal(
                DISCONTINUITY_SPANNED,
                f"handle span [{resolved_handle_start}, {resolved_handle_end}) spans stream discontinuity ({gap_a}, {gap_b})",
            )

    # 10. Mint separate byte-bound Gate-3 core & handle refinements
    resolved_clip_id = (
        clip_id
        if isinstance(clip_id, str) and clip_id.strip()
        else (
            f"clip:{binding.revision_id}:s{verified_stream}:"
            f"{resolved_core_start}_{resolved_core_end}:"
            f"{resolved_handle_start}_{resolved_handle_end}"
        )
    )
    req_prefix = request_id_prefix or f"req:{resolved_clip_id}"
    idem_prefix = idempotency_key_prefix or f"idem:{resolved_clip_id}"
    cand_ref = f"cand:{binding.revision_id}:row{binding.row_id}"
    measured_tb = (1, media_timescale)

    eff_source_locator = str(eff_path)
    normalized_provenance = _with_normalized_source_path(candidate_or_binding, eff_path)

    core_req = RefinementRequest(
        request_id=f"{req_prefix}:core",
        candidate_assertion_ref=cand_ref,
        source_revision_id=binding.revision_id,
        source_locator=eff_source_locator,
        expected_source_sha256=sha256_before,
        selected_stream_index=verified_stream,
        requested_start_pts=resolved_core_start,
        requested_end_pts=resolved_core_end,
        producer_attempt_id=f"{attempt_id}:core",
        idempotency_key=f"{idem_prefix}:core",
        expected_timebase=measured_tb,
    )
    handle_req = RefinementRequest(
        request_id=f"{req_prefix}:handle",
        candidate_assertion_ref=cand_ref,
        source_revision_id=binding.revision_id,
        source_locator=eff_source_locator,
        expected_source_sha256=sha256_before,
        selected_stream_index=verified_stream,
        requested_start_pts=resolved_handle_start,
        requested_end_pts=resolved_handle_end,
        producer_attempt_id=f"{attempt_id}:handle",
        idempotency_key=f"{idem_prefix}:handle",
        expected_timebase=measured_tb,
    )

    if use_in_memory_probe:
        assert probe_streams is not None and probe_digest is not None
        core_ref = _refine_with_inmemory_probe(
            core_req,
            normalized_provenance,
            container_bytes=raw_bytes,
            source_digest_before=sha256_before,
            probe_streams=probe_streams,
            probe_digest=probe_digest,
            probe_provenance=probe_provenance or "in-memory-probe",
            tool_identity=tool_identity,
            declared_rate=declared_rate,
            snapshot_evidence=snapshot_evidence,
        )
        handle_ref = _refine_with_inmemory_probe(
            handle_req,
            normalized_provenance,
            container_bytes=raw_bytes,
            source_digest_before=sha256_before,
            probe_streams=probe_streams,
            probe_digest=probe_digest,
            probe_provenance=probe_provenance or "in-memory-probe",
            tool_identity=tool_identity,
            declared_rate=declared_rate,
            snapshot_evidence=snapshot_evidence,
        )
    else:
        core_res = refine_requested_candidate(
            core_req,
            normalized_provenance,
            tool_identity=tool_identity,
            declared_rate=declared_rate,
            snapshot_evidence=snapshot_evidence,
            probe_artifact_path=probe_artifact_path,
            probe_digest=probe_digest,
        )
        handle_res = refine_requested_candidate(
            handle_req,
            normalized_provenance,
            tool_identity=tool_identity,
            declared_rate=declared_rate,
            snapshot_evidence=snapshot_evidence,
            probe_artifact_path=probe_artifact_path,
            probe_digest=probe_digest,
        )
        core_ref = core_res.measured_refinement
        handle_ref = handle_res.measured_refinement

    # Verify both refinements independently with Gate-3 authority & binding checks
    core_dict = dict(core_ref)
    handle_dict = dict(handle_ref)
    for label, ref_dict in (("core_refinement", core_dict), ("handle_refinement", handle_dict)):
        digest_res = assert_evidence_digest(RECORD_KIND_REFINEMENT, ref_dict)
        if is_refusal(digest_res) or not isinstance(digest_res, str):
            raise TemporalHandleRefusal(
                STREAM_IDENTITY_MISMATCH, f"{label} failed Gate-3 authority digest"
            )
        if is_binding_eligible(ref_dict) is not True:
            raise TemporalHandleRefusal(
                STREAM_IDENTITY_MISMATCH, f"{label} is not Gate-3 binding-eligible"
            )

    # 11. Post-refinement link & source byte immutability verification
    _eff_after, sha256_after, _bytes_after, file_ident_after = _read_regular_file_guarded(
        binding.source_path,
        expected_sha256=sha256_before,
        source_root=source_root,
        max_bytes=max_source_bytes,
        keep_bytes=False,
    )
    if sha256_after != sha256_before or file_ident_after != file_ident_before:
        raise TemporalHandleRefusal(
            SOURCE_BYTES_MUTATED,
            f"source file mutated during temporal refinement: {binding.source_path}",
        )

    # 12. Populate 5-way terminal-frame semantics verbatim from Gate-3 handle refinement
    if handle_is_tail:
        handle_uncertainty = tuple(handle_dict.get("uncertainty") or ())
        interval_end_entries = [
            item
            for item in handle_uncertainty
            if isinstance(item, Mapping)
            and item.get("boundary") == "interval_end"
            and item.get("state") == "DERIVED_NOT_OBSERVED"
        ]
        if len(interval_end_entries) != 1:
            raise TemporalHandleRefusal(
                TERMINAL_FRAME_EXTENT_UNCERTAIN,
                "Gate-3 stream-tail refinement missing unique interval_end uncertainty record",
            )
        tail_derivation = str(interval_end_entries[0]["derivation"])
        return MeasuredClipWithHandles(
            clip_id=resolved_clip_id,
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
        clip_id=resolved_clip_id,
        occurrence_binding=binding,
        core_refinement=core_dict,
        handle_refinement=handle_dict,
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
        tail_derivation=None,
        tail_handle_clipped_reason=tail_handle_clipped_reason,
        uncertainty=(),
    )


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
