"""Private staged-frame types and per-source staging budget helpers."""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import os
from pathlib import Path
import stat
import tempfile

FRAME_LIMIT = 1 << 20
WINDOW_LIMIT = 4 * FRAME_LIMIT
STAGING_BUDGET_BYTES = 1 << 30


@dataclass(frozen=True)
class ReusedFrame:
    """Marker for a frame whose window vector is reused from a verified prior generation."""
    digest: str


def _check_staged_stat(info: os.stat_result) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("INVALID_STAGING_FILE")
    if info.st_uid != os.getuid():
        raise ValueError("INVALID_STAGING_FILE")


@dataclass(frozen=True)
class StagedFrame:
    path: Path
    digest: str
    deferred: bool = False

    def read(self) -> bytes:
        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            _check_staged_stat(os.fstat(fd))
            data = stream.read(FRAME_LIMIT + 1)
        if len(data) > FRAME_LIMIT or hashlib.sha256(data).hexdigest() != self.digest:
            raise ValueError("STAGING_DIGEST_MISMATCH")
        return data


def _staged_dir_bytes(directory: Path) -> int:
    return sum(item.stat().st_size for item in directory.iterdir() if item.is_file())


def _rebind_frame(frame, stage: Path, move_to_stage: bool, seen_targets: set[Path]):
    payload = frame.payload
    if type(payload) is not StagedFrame:
        return frame, 0
    target = stage / payload.digest
    if not move_to_stage:
        return replace(frame, payload=StagedFrame(target, payload.digest, deferred=True)), 0
    moved = _move_staged_file(payload.path, target, seen_targets)
    return replace(frame, payload=StagedFrame(target, payload.digest, deferred=False)), moved


def _move_staged_file(src: Path, target: Path, seen_targets: set[Path]) -> int:
    if target.exists() or not src.exists():
        return 0
    os.replace(src, target)
    if target in seen_targets:
        return 0
    seen_targets.add(target)
    return target.stat().st_size


def _rebind_staged_windows(windows, stage: Path, *, move_to_stage: bool):
    rebound = []
    moved_bytes = 0
    seen_targets: set[Path] = set()
    for window in windows:
        new_frames = []
        for frame in window.frames:
            rebound_frame, moved = _rebind_frame(frame, stage, move_to_stage, seen_targets)
            moved_bytes += moved
            new_frames.append(rebound_frame)
        rebound.append(replace(window, frames=tuple(new_frames)))
    return tuple(rebound), moved_bytes


def _evict_frame(frame, protected: set[Path]):
    payload = frame.payload
    if type(payload) is not StagedFrame or payload.deferred:
        return frame, 0
    freed = 0
    if payload.path not in protected and payload.path.exists():
        freed = payload.path.stat().st_size
        payload.path.unlink(missing_ok=True)
    return replace(frame, payload=StagedFrame(payload.path, payload.digest, deferred=True)), freed


def _evict_unit_group(units, indices, protected: set[Path]) -> int:
    freed = 0
    for idx in indices:
        unit = units[idx]
        new_frames = []
        for frame in unit.window.frames:
            evicted_frame, delta = _evict_frame(frame, protected)
            freed += delta
            new_frames.append(evicted_frame)
        units[idx] = replace(unit, window=replace(unit.window, frames=tuple(new_frames)))
    return freed


def _emit_preview(preview_sink, first, window) -> None:
    if preview_sink is None or not window.frames:
        return
    frame = window.frames[0]
    if type(frame.payload) is ReusedFrame:
        return
    raw = frame.payload.read() if hasattr(frame.payload, "read") else frame.payload
    preview_sink(entry=first, window=window, frame=frame, raw_bytes=raw)


def _decode_source_group(root, first, staging_state: dict):
    stage = staging_state["stage"]
    decode_fn = staging_state["decode_fn"]
    with tempfile.TemporaryDirectory(dir=stage) as src_tmp_name:
        src_tmp = Path(src_tmp_name)
        os.chmod(src_tmp, 0o700)
        windows = decode_fn(root, first, src_tmp, staging_state["cancelled"])
        for window in windows:
            _emit_preview(staging_state["preview_sink"], first, window)
        src_bytes = _staged_dir_bytes(src_tmp)
        keep_on_disk = staging_state["retained_bytes"] + src_bytes <= staging_state["budget_bytes"]
        return _rebind_staged_windows(windows, stage, move_to_stage=keep_on_disk), keep_on_disk


def _unit_staged_paths(unit) -> list[Path]:
    return [frame.payload.path for frame in unit.window.frames if type(frame.payload) is StagedFrame]


def _protected_staged_paths(units, retained_groups: list[list[int]]) -> set[Path]:
    paths: set[Path] = set()
    for grp in retained_groups:
        for idx in grp:
            paths.update(_unit_staged_paths(units[idx]))
    return paths


def _evict_for_budget(units, staging_state: dict) -> None:
    retained_groups = staging_state["retained_groups"]
    threshold = staging_state["budget_bytes"] // 2
    while retained_groups and staging_state["retained_bytes"] > threshold:
        evict_indices = retained_groups.pop(0)
        protected = _protected_staged_paths(units, retained_groups)
        freed = _evict_unit_group(units, evict_indices, protected)
        staging_state["retained_bytes"] = max(0, staging_state["retained_bytes"] - freed)


def _load_reused_group(root, members, windows, metrics):
    from .personal_library_inventory import verify_source_revision

    for member in members:
        verify_source_revision(root, member)
    if metrics is not None:
        metrics["reused_windows"] = metrics.get("reused_windows", 0) + len(windows)
    return windows


def _load_or_decode_group(root, source_sha256, members, staging_state: dict):
    from .personal_library_inventory import verify_source_revision

    prior_map = staging_state["prior_map"]
    metrics = staging_state["metrics"]
    if source_sha256 in prior_map:
        return _load_reused_group(root, members, prior_map[source_sha256], metrics)
    for member in members[1:]:
        verify_source_revision(root, member)
    _evict_for_budget(staging_state["units"], staging_state)
    (windows, moved_bytes), kept = _decode_source_group(root, members[0], staging_state)
    staging_state["retained_bytes"] += moved_bytes
    if metrics is not None:
        metrics["fresh_windows"] = metrics.get("fresh_windows", 0) + len(windows)
    if kept:
        start = len(staging_state["units"])
        staging_state["retained_groups"].append(list(range(start, start + len(windows))))
    return windows
