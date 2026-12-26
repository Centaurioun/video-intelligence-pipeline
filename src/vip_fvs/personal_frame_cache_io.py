"""Private file I/O, stat validation, and bundle serialization for FrameStagingCache."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import errno
import json
import os
from pathlib import Path
import stat
import tempfile

from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from .personal_production import StagedFrame

DEFAULT_FRAME_CACHE_BYTES = 2 << 30  # 2 GiB default quota
_HEX64_CHARS = frozenset("0123456789abcdef")
_BUNDLE_SCHEMA = "vip.personal-frame-cache-bundle.v1"
_MAX_BUNDLE_META_BYTES = 4 << 20


def _never_cancelled() -> bool:
    return False


@dataclass(frozen=True)
class FrameBundleSpec:
    """Content-addressed cache identity for a decoded source bundle."""

    source_sha256: str
    sampling_policy_id: str
    frame_profile: str


@dataclass(frozen=True)
class BundleStoreOptions:
    """Optional pin/commit/cancellation controls for storing a bundle."""

    pin: bool = False
    committed: bool = False
    cancelled: Callable[[], bool] = _never_cancelled


def _is_hex64(value: object) -> bool:
    return type(value) is str and len(value) == 64 and all(ch in _HEX64_CHARS for ch in value)


def _is_owned_regular_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return False
    return info.st_uid == os.getuid()


def _is_strict_regular_stat(info: os.stat_result) -> bool:
    return _is_owned_regular_stat(info) and info.st_nlink == 1


def _validate_existing_private_dir(path: Path) -> None:
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("INVALID_STAGING_FILE")
    if info.st_uid != os.getuid() or (info.st_mode & 0o077):
        raise ValueError("PRIVATE_STAGE_REQUIRED")


def _ensure_private_dir(path: Path) -> None:
    if os.path.lexists(path):
        _validate_existing_private_dir(path)
    else:
        path.mkdir(mode=0o700, parents=False, exist_ok=False)
        os.chmod(path, 0o700)
    if path.resolve() != path:
        raise ValueError("PRIVATE_STAGE_REQUIRED")


def _open_nofollow_readonly(path: Path) -> int:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        return os.open(path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("INVALID_STAGING_FILE") from exc
        raise


def _read_private_regular_file(path: Path, *, max_bytes: int) -> bytes:
    fd = _open_nofollow_readonly(path)
    with os.fdopen(fd, "rb") as stream:
        if not _is_strict_regular_stat(os.fstat(fd)):
            raise ValueError("INVALID_STAGING_FILE")
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("STAGING_DIGEST_MISMATCH")
    return data


def _assert_writable_target(target: Path) -> None:
    if not os.path.lexists(target):
        return
    if not _is_owned_regular_stat(os.lstat(target)):
        raise ValueError("INVALID_STAGING_FILE")


def _write_all_fd(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        view = view[written:]


def _write_private_file_atomic(directory: Path, target: Path, data: bytes) -> None:
    _assert_writable_target(target)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=directory)
    tmp_path = Path(tmp_name)
    try:
        os.fchmod(fd, 0o600)
        _write_all_fd(fd, data)
        os.close(fd)
        fd = -1
        os.replace(tmp_path, target)
    except Exception:
        if fd >= 0:
            os.close(fd)
        tmp_path.unlink(missing_ok=True)
        raise


def _safe_unlink_owned_regular(path: Path) -> int:
    """Unlink a regular file owned by current user without following symlinks."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return 0
    if not _is_owned_regular_stat(info):
        raise ValueError("INVALID_STAGING_FILE")
    size = info.st_size
    path.unlink(missing_ok=True)
    return size


def _paths_overlap(first: Path, second: Path) -> bool:
    return first.is_relative_to(second) or second.is_relative_to(first)


def _assert_not_forbidden(root: Path, forbidden_roots: Sequence[Path]) -> None:
    for forbidden in forbidden_roots:
        if _paths_overlap(root, Path(forbidden).resolve()):
            raise ValueError("INVALID_STAGING_LOCATION")


def _assert_existing_dir(path: Path) -> None:
    if not os.path.lexists(path):
        return
    info = os.lstat(path)
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("INVALID_STAGING_FILE")


def _validate_cache_root(root: Path, forbidden_roots: Sequence[Path]) -> Path:
    root = Path(root)
    if not root.is_absolute():
        raise ValueError("PRIVATE_STAGE_REQUIRED")
    _assert_existing_dir(root)
    if root.parent.resolve() != root.parent:
        raise ValueError("PRIVATE_STAGE_REQUIRED")
    _assert_not_forbidden(root, forbidden_roots)
    return root


def _serialize_window(win: OrderedVideoWindow) -> tuple[dict, list[str]]:
    digests: list[str] = []
    win_frames = []
    for frame in win.frames:
        digests.append(frame.decoded_input_sha256)
        win_frames.append({
            "frame_id": frame.frame_id,
            "pts": frame.pts,
            "decoded_input_sha256": frame.decoded_input_sha256,
        })
    win_doc = {
        "source_sha256": win.source_sha256,
        "stream_index": win.stream_index,
        "start_pts": win.start_pts,
        "end_pts_exclusive": win.end_pts_exclusive,
        "timebase_num": win.timebase_num,
        "timebase_den": win.timebase_den,
        "construction_id": win.construction_id,
        "sampling_policy_id": win.sampling_policy_id,
        "sampling_policy_version": win.sampling_policy_version,
        "frames": win_frames,
    }
    return win_doc, digests


def _serialize_bundle_doc(
    key_parts: tuple[str, str, str],
    windows: Sequence[OrderedVideoWindow],
) -> tuple[bytes, tuple[str, ...]]:
    source_sha256, sampling_policy_id, frame_profile = key_parts
    serialized_windows = []
    frame_digests: list[str] = []
    for win in windows:
        win_doc, digests = _serialize_window(win)
        serialized_windows.append(win_doc)
        frame_digests.extend(digests)
    doc = {
        "schema": _BUNDLE_SCHEMA,
        "source_sha256": source_sha256,
        "sampling_policy_id": sampling_policy_id,
        "frame_profile": frame_profile,
        "windows": serialized_windows,
    }
    raw = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return raw, tuple(frame_digests)


def _decode_bundle_json(raw: bytes) -> dict:
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("STAGING_DIGEST_MISMATCH") from exc
    if type(doc) is not dict or doc.get("schema") != _BUNDLE_SCHEMA:
        raise ValueError("STAGING_DIGEST_MISMATCH")
    return doc


def _parse_bundle_doc(raw: bytes, expected: tuple[str, str, str]) -> list[dict]:
    doc = _decode_bundle_json(raw)
    actual = (doc.get("source_sha256"), doc.get("sampling_policy_id"), doc.get("frame_profile"))
    if actual != expected:
        raise ValueError("STAGING_DIGEST_MISMATCH")
    windows = doc.get("windows")
    if type(windows) is not list or not windows:
        raise ValueError("STAGING_DIGEST_MISMATCH")
    return windows


def _extract_bundle_digests(path: Path) -> tuple[str, ...] | None:
    try:
        raw = _read_private_regular_file(path, max_bytes=_MAX_BUNDLE_META_BYTES)
        payload = json.loads(raw.decode("utf-8"))
        return tuple(
            frame["decoded_input_sha256"]
            for win in payload.get("windows", ())
            for frame in win.get("frames", ())
            if _is_hex64(frame.get("decoded_input_sha256"))
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _lstat_owned_hex64(item: Path) -> os.stat_result | None:
    if item.name.startswith(".tmp-") or not _is_hex64(item.name):
        return None
    try:
        info = os.lstat(item)
    except FileNotFoundError:
        return None
    return info if _is_owned_regular_stat(info) else None


def _load_frame_doc(
    frames_dir: Path,
    f_doc: dict,
    *,
    verify_frames: bool,
) -> OrderedVideoFrame | None:
    digest = f_doc["decoded_input_sha256"]
    if not _is_hex64(digest):
        raise ValueError("STAGING_DIGEST_MISMATCH")
    f_path = frames_dir / digest
    if not os.path.lexists(f_path):
        return None
    staged = StagedFrame(f_path, digest)
    if verify_frames:
        staged.read()
    return OrderedVideoFrame(
        frame_id=f_doc["frame_id"],
        pts=int(f_doc["pts"]),
        decoded_input_sha256=digest,
        payload=staged,
    )


def _load_window_doc(
    frames_dir: Path,
    win_doc: dict,
    *,
    verify_frames: bool,
) -> tuple[OrderedVideoWindow | None, list[str]]:
    frames: list[OrderedVideoFrame] = []
    digests: list[str] = []
    for f_doc in win_doc["frames"]:
        frame = _load_frame_doc(frames_dir, f_doc, verify_frames=verify_frames)
        if frame is None:
            return None, digests
        frames.append(frame)
        digests.append(frame.decoded_input_sha256)
    window = OrderedVideoWindow(
        source_sha256=win_doc["source_sha256"],
        stream_index=int(win_doc["stream_index"]),
        start_pts=int(win_doc["start_pts"]),
        end_pts_exclusive=int(win_doc["end_pts_exclusive"]),
        timebase_num=int(win_doc["timebase_num"]),
        timebase_den=int(win_doc["timebase_den"]),
        construction_id=win_doc["construction_id"],
        sampling_policy_id=win_doc["sampling_policy_id"],
        sampling_policy_version=int(win_doc["sampling_policy_version"]),
        frames=tuple(frames),
    )
    return window, digests


def _load_all_windows(
    frames_dir: Path,
    win_docs: list[dict],
    *,
    verify_frames: bool,
) -> tuple[tuple[OrderedVideoWindow, ...] | None, tuple[str, ...]]:
    windows: list[OrderedVideoWindow] = []
    digests: list[str] = []
    for win_doc in win_docs:
        window, win_digests = _load_window_doc(frames_dir, win_doc, verify_frames=verify_frames)
        if window is None:
            return None, ()
        windows.append(window)
        digests.extend(win_digests)
    return tuple(windows), tuple(digests)
