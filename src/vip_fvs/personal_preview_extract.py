"""Pinned-FD and staged-fallback FFmpeg frame extraction for PersonalPreviewService."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat


def resolve_extract_source(root, entry) -> tuple[Path, str] | None:
    """Resolve a safe relative source path under root and an available ffmpeg binary."""
    rel = entry.relative_path
    if not isinstance(rel, str) or not rel:
        return None
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        return None
    ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    return root.path / rel_path, ffmpeg


def build_ffmpeg_frame_cmd(ffmpeg: str, window: dict, target: str) -> list[str]:
    """Build a bounded single-frame FFmpeg extraction command for a window's start PTS."""
    start_pts = int(window["start_pts"])
    tb_num = int(window["timebase_num"])
    tb_den = int(window["timebase_den"])
    seek_sec = max(0.0, (start_pts * tb_num) / float(tb_den))
    stream_idx = int(window["stream_index"])
    return [
        ffmpeg, "-v", "error",
        "-protocol_whitelist", "file",
        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
        "-ss", f"{seek_sec:.6f}",
        "-i", target,
        "-map", f"0:{stream_idx}",
        "-frames:v", "1",
        "-f", "image2pipe",
        "-vcodec", "png",
        "pipe:1",
    ]


def _extract_via_staged_fallback(
    fd: int,
    stage_dir: Path,
    expected_sha256: str,
    run_target,
) -> bytes | None:
    from .personal_production import (
        _record_staging_metric,
        _stage_verified_clone_or_copy,
    )

    copy_dir, copy_path, method = _stage_verified_clone_or_copy(fd, stage_dir, expected_sha256)
    try:
        staged_stat = os.lstat(copy_path)
        if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
            return None
        metric = "fclonefileat_fallbacks" if method == "fclonefileat" else "byte_copy_fallbacks"
        _record_staging_metric(metric)
        proc = run_target(str(copy_path))
        return proc.stdout if proc.returncode == 0 and proc.stdout else None
    finally:
        copy_dir.cleanup()


def extract_raw_png(stage_dir: Path, spec: tuple, run_proc) -> bytes | None:
    """Extract one PNG frame via pinned /dev/fd/{fd} first, falling back to clone/copy staging."""
    from .personal_production import (
        _assert_source_stable,
        _open_pinned_source,
        _record_staging_metric,
        _verify_fd_sha256,
    )

    path, ffmpeg, window, expected_sha256 = spec
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    run_target = lambda target, **kw: run_proc(
        build_ffmpeg_frame_cmd(ffmpeg, window, target),
        capture_output=True,
        timeout=15,
        **kw,
    )
    fd, before = _open_pinned_source(path)
    try:
        _verify_fd_sha256(fd, expected_sha256)
        os.lseek(fd, 0, os.SEEK_SET)
        proc = run_target(f"/dev/fd/{fd}", pass_fds=(fd,))
        if proc.returncode == 0 and proc.stdout:
            raw_png = proc.stdout
            _record_staging_metric("dev_fd_hits")
        else:
            raw_png = _extract_via_staged_fallback(fd, stage_dir, expected_sha256, run_target)
        _assert_source_stable(fd, before)
        return raw_png
    finally:
        os.close(fd)
