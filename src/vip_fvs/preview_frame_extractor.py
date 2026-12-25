"""Isolated, bounded single-frame extraction and source-native PTS attribution.

Selection contract:
  Selects the first eligible presented frame in ``request.stream_index`` whose
  exact integer source-native PTS satisfies ``start_pts <= pts < end_pts_exclusive``
  under the exact rational timebase ``timebase_num / timebase_den``.

Pixel-to-PTS correspondence & PNG validation scope:
  Uses ``-copyts`` with exact integer ``trim=start_pts=<S>:end_pts=<E>`` followed
  by ``trim=start_frame=0:end_frame=1,showinfo`` and ``-fps_mode passthrough`` so
  the filtergraph emits at most one frame to both ``showinfo`` and the PNG
  encoder before signaling EOF. Output is verified structurally as a single
  complete, CRC-valid PNG (unique leading ``IHDR``, consecutive non-empty
  ``IDAT`` chunk(s), length-0 ``IEND`` at exact EOF; does not decompress pixel
  streams) whose ``IHDR`` dimensions exactly match mandatory ``showinfo``
  ``s:WxH`` dimension evidence.

Resource-control contract:
  A single shared wall-clock deadline (``limits.timeout_seconds``) and
  cooperative ``cancelled`` callback span staging copy, ``ffprobe`` metadata
  probe, bounded ISO-BMFF edit-list scanning (when ``ffprobe`` identifies an
  ISO-BMFF/MOV demuxer), ``ffmpeg`` decode, and final source-stability/abort
  suppression. Staging checks ``max_source_bytes`` and ``max_temp_bytes`` before
  and during chunked copying (``staging_chunk_bytes`` granularity) and cleans up
  partial copies on abort. Individual synchronous POSIX syscalls (``os.open``,
  ``os.read``, ``os.write``, ``os.fstat``, directory cleanup) are unavoidable
  blocking filesystem operations that cannot be interrupted mid-syscall.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import stat
import time
from typing import Callable

from ._preview_bounded_proc import ProcBudget, run_bounded_subprocess
from ._preview_elst_scanner import ScanBudget, scan_mp4_edit_lists
from ._preview_png_validator import parse_single_png
from ._preview_probe_validation import (
    extract_probed_demuxer,
    resolve_binaries,
    validate_limits,
    validate_probed_payload,
    validate_request,
)
from ._preview_showinfo_parser import parse_showinfo_attribution
from ._preview_staging import StagingBudget, stage_verified_copy_bounded

FORMAT_WHITELIST = "mov,matroska,webm,avi,mpeg,mpegts"


@dataclass(frozen=True)
class ExtractionRequest:
    source_path: Path
    expected_sha256: str
    stream_index: int
    start_pts: int
    end_pts_exclusive: int
    timebase_num: int
    timebase_den: int


@dataclass(frozen=True)
class ExtractionLimits:
    timeout_seconds: float = 15.0
    max_stdout_bytes: int = 8 << 20
    max_stderr_bytes: int = 256 << 10
    max_decoded_pixels: int = 16_000_000
    max_output_width: int = 4096
    max_output_height: int = 4096
    max_source_bytes: int = 512 << 20
    max_temp_bytes: int = 512 << 20
    staging_chunk_bytes: int = 64 << 10
    max_scan_depth: int = 8
    max_scan_boxes: int = 4096
    max_scan_bytes: int = 1 << 20


@dataclass(frozen=True)
class ExtractionOptions:
    limits: ExtractionLimits = ExtractionLimits()
    cancelled: Callable[[], bool] | None = None
    ffmpeg: str | None = None
    ffprobe: str | None = None


@dataclass(frozen=True)
class ExtractionResult:
    ok: bool
    refusal_code: str | None = None
    png_bytes: bytes | None = None
    pts: int | None = None
    timebase_num: int | None = None
    timebase_den: int | None = None
    stream_index: int | None = None
    width: int | None = None
    height: int | None = None
    source_sha256: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class _ExecContext:
    ffmpeg: str
    ffprobe: str
    stage_dir: Path
    limits: ExtractionLimits
    deadline: float
    cancelled: Callable[[], bool]


def _refuse(code: str, detail: str | None = None) -> ExtractionResult:
    return ExtractionResult(ok=False, refusal_code=code, detail=detail)


def _remaining_timeout(deadline: float) -> float | None:
    rem = deadline - time.monotonic()
    return rem if rem > 0 else None


def _post_run_abort(ctx: _ExecContext) -> str | None:
    if ctx.cancelled():
        return "CANCELLED"
    return "TIMEOUT_EXCEEDED" if _remaining_timeout(ctx.deadline) is None else None


def _probe_stream_raw(copy_path: Path, req: ExtractionRequest, ctx: _ExecContext) -> tuple[dict, bool] | str:
    rem = _remaining_timeout(ctx.deadline)
    if rem is None:
        return "TIMEOUT_EXCEEDED"
    cmd = [
        ctx.ffprobe, "-v", "error", "-protocol_whitelist", "file",
        "-format_whitelist", FORMAT_WHITELIST, "-select_streams", str(req.stream_index),
        "-show_entries", "format=format_name:stream=index,codec_type,time_base,width,height",
        "-of", "json", str(copy_path),
    ]
    budget = ProcBudget(rem, min(ctx.limits.max_stdout_bytes, 64 << 10), ctx.limits.max_stderr_bytes)
    res = run_bounded_subprocess(cmd, budget, cancelled=ctx.cancelled)
    if not res.ok:
        return res.refusal_code or "PROBE_FAILED"
    return extract_probed_demuxer(res.stdout)


def build_attributed_ffmpeg_cmd(
    ffmpeg: str,
    copy_path: Path,
    req: ExtractionRequest,
    limits: ExtractionLimits,
) -> list[str]:
    """Construct the exact single-frame -copyts + trim + showinfo FFmpeg command."""
    vf = (
        f"trim=start_pts={req.start_pts}:end_pts={req.end_pts_exclusive},"
        "trim=start_frame=0:end_frame=1,showinfo"
    )
    return [
        ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-copyts",
        "-max_pixels", str(limits.max_decoded_pixels),
        "-protocol_whitelist", "file", "-format_whitelist", FORMAT_WHITELIST,
        "-i", str(copy_path), "-map", f"0:{req.stream_index}",
        "-vf", vf, "-fps_mode", "passthrough", "-threads", "1",
        "-f", "image2pipe", "-vcodec", "png", "pipe:1",
    ]


def _verify_decode_output(
    stdout: bytes,
    stderr: bytes,
    req: ExtractionRequest,
    limits: ExtractionLimits,
) -> ExtractionResult:
    parsed = parse_showinfo_attribution(
        stderr,
        (req.start_pts, req.end_pts_exclusive),
        (req.timebase_num, req.timebase_den),
    )
    if isinstance(parsed, str):
        return _refuse(parsed)
    pts, showinfo_size = parsed
    png_info = parse_single_png(
        stdout, limits.max_output_width, limits.max_output_height, limits.max_decoded_pixels,
    )
    if isinstance(png_info, str):
        return _refuse(png_info)
    width, height = png_info
    if showinfo_size != (width, height):
        return _refuse("FRAME_DIMENSION_MISMATCH")
    return ExtractionResult(
        ok=True, png_bytes=stdout, pts=pts, timebase_num=req.timebase_num,
        timebase_den=req.timebase_den, stream_index=req.stream_index,
        width=width, height=height, source_sha256=req.expected_sha256,
    )


def _decode_and_attribute(copy_path: Path, req: ExtractionRequest, ctx: _ExecContext) -> ExtractionResult:
    rem = _remaining_timeout(ctx.deadline)
    if rem is None:
        return _refuse("TIMEOUT_EXCEEDED")
    cmd = build_attributed_ffmpeg_cmd(ctx.ffmpeg, copy_path, req, ctx.limits)
    budget = ProcBudget(rem, ctx.limits.max_stdout_bytes, ctx.limits.max_stderr_bytes)
    proc = run_bounded_subprocess(cmd, budget, cancelled=ctx.cancelled)
    if not proc.ok:
        return _refuse(proc.refusal_code or "DECODE_FAILED")
    return _verify_decode_output(proc.stdout, proc.stderr, req, ctx.limits)


def _scan_if_isobmff(copy_path: Path, is_isobmff: bool, ctx: _ExecContext) -> str | None:
    if not is_isobmff:
        return None
    budget = ScanBudget(
        max_depth=ctx.limits.max_scan_depth,
        max_boxes=ctx.limits.max_scan_boxes,
        max_inspected_bytes=ctx.limits.max_scan_bytes,
        deadline=ctx.deadline,
        cancelled=ctx.cancelled,
    )
    return scan_mp4_edit_lists(copy_path, budget=budget)


def _run_staged_extraction(copy_path: Path, req: ExtractionRequest, ctx: _ExecContext) -> ExtractionResult:
    staged_stat = os.lstat(copy_path)
    if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
        return _refuse("INVALID_STAGED_COPY")
    probed = _probe_stream_raw(copy_path, req, ctx)
    if isinstance(probed, str):
        return _refuse(probed)
    payload, is_isobmff = probed
    pre_err = _scan_if_isobmff(copy_path, is_isobmff, ctx) or validate_probed_payload(payload, req, ctx.limits)
    return _refuse(pre_err) if pre_err is not None else _decode_and_attribute(copy_path, req, ctx)


def _finalize_pinned_run(
    pinned: tuple[int, object], copy_path: Path, req: ExtractionRequest, ctx: _ExecContext
) -> ExtractionResult:
    from .personal_production import _assert_source_stable

    fd, before = pinned
    try:
        result = _run_staged_extraction(copy_path, req, ctx)
        _assert_source_stable(fd, before)
        abort = _post_run_abort(ctx)
        return _refuse(abort) if abort is not None else result
    except (OSError, ValueError) as exc:
        code = "SOURCE_REVISION_CHANGED" if "SOURCE_REVISION_CHANGED" in str(exc) else "SOURCE_STAGE_FAILED"
        return _refuse(code, str(exc))


def _execute_with_pinned_fd(
    pinned: tuple[int, object], req: ExtractionRequest, ctx: _ExecContext
) -> ExtractionResult:
    budget = StagingBudget(
        max_source_bytes=ctx.limits.max_source_bytes,
        max_temp_bytes=ctx.limits.max_temp_bytes,
        chunk_bytes=ctx.limits.staging_chunk_bytes,
        deadline=ctx.deadline,
        cancelled=ctx.cancelled,
    )
    staged = stage_verified_copy_bounded(pinned[0], ctx.stage_dir, req.expected_sha256, budget)
    if not staged.ok or staged.copy_path is None:
        return _refuse(staged.refusal_code or "SOURCE_STAGE_FAILED", staged.detail)
    assert staged.copy_dir is not None
    try:
        return _finalize_pinned_run(pinned, staged.copy_path, req, ctx)
    finally:
        staged.copy_dir.cleanup()


def _preflight_context(
    request: ExtractionRequest,
    stage_dir: Path,
    options: ExtractionOptions,
) -> _ExecContext | ExtractionResult:
    req_err = validate_request(request) or validate_limits(options.limits)
    if req_err is not None:
        return _refuse(req_err)
    binaries = resolve_binaries(options.ffmpeg, options.ffprobe)
    if binaries is None:
        return _refuse("MEDIA_TOOLS_UNAVAILABLE")
    cancelled = options.cancelled or (lambda: False)
    if cancelled():
        return _refuse("CANCELLED")
    deadline = time.monotonic() + options.limits.timeout_seconds
    return _ExecContext(binaries[0], binaries[1], Path(stage_dir), options.limits, deadline, cancelled)


def extract_attributed_frame(
    request: ExtractionRequest,
    *,
    stage_dir: Path,
    options: ExtractionOptions | None = None,
) -> ExtractionResult:
    """Extract one PNG frame and its verified source-native integer PTS, or fail closed."""
    from .personal_production import _open_pinned_source

    ctx = _preflight_context(request, stage_dir, options or ExtractionOptions())
    if isinstance(ctx, ExtractionResult):
        return ctx
    ctx.stage_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        pinned = _open_pinned_source(request.source_path)
    except (OSError, ValueError) as exc:
        return _refuse("SOURCE_PIN_FAILED", str(exc))
    try:
        return _execute_with_pinned_fd(pinned, request, ctx)
    finally:
        os.close(pinned[0])
