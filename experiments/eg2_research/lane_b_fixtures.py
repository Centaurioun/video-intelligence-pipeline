"""Deterministic <=24 synthetic image & CFR/VFR video fixtures for Lane B.

Module-level imports are strictly Python stdlib + NumPy + local eg2_research/gate1
modules so offline tests run on system python3 without PIL/cv2/torch/transformers.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import threading
from typing import Any, Mapping, Sequence
import zlib

import numpy as np

from eg2_research.provenance import (
    TemporalCoordinate,
    hash_ordered_frames,
    select_pts_grid,
    validate_pts_manifest,
)
from gate1.canonical_json import sha256_digest

DEFAULT_LANE_B_SEED: int = 20261204
MAX_SYNTHETIC_ASSETS: int = 24
FRAME_WIDTH: int = 224
FRAME_HEIGHT: int = 224

_SHOWINFO_PTS = re.compile(r"\bn:\s*\d+\s+pts:\s*(-?\d+|NOPTS)\b")
_PROBE_ENTRIES = (
    "stream=index,width,height,time_base,start_pts,duration_ts,duration:"
    "format=duration:frame=pts,best_effort_timestamp"
)


@dataclass(frozen=True)
class SyntheticImageAsset:
    """Deterministic 224x224 synthetic RGB PNG image fixture."""

    asset_id: str
    concept_id: str
    template_id: str
    background_id: str
    description: str
    file_path: Path
    source_sha256: str
    pixels_sha256: str
    width: int
    height: int


@dataclass(frozen=True)
class SyntheticVideoAsset:
    """Deterministic encoded CFR/VFR video container with ffprobe PTS provenance."""

    asset_id: str
    concept_id: str
    template_id: str
    background_id: str
    motion_kind: str
    container_mode: str
    description: str
    file_path: Path
    source_sha256: str
    source_frames_sha256: str
    frame_count: int
    pts_manifest: dict[str, Any]
    temporal_coordinate: TemporalCoordinate


@dataclass(frozen=True)
class LaneBFixtureManifest:
    """Complete deterministic Lane B fixture set (strictly <= 24 assets)."""

    seed: int
    fixtures_dir: Path
    images: tuple[SyntheticImageAsset, ...]
    videos: tuple[SyntheticVideoAsset, ...]
    manifest_digest: str

    @property
    def total_assets(self) -> int:
        return len(self.images) + len(self.videos)

    def all_asset_ids(self) -> tuple[str, ...]:
        return tuple(img.asset_id for img in self.images) + tuple(
            vid.asset_id for vid in self.videos
        )


def _resolve_media_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    homebrew_candidate = Path("/opt/homebrew/bin") / name
    if homebrew_candidate.is_file() and os.access(homebrew_candidate, os.X_OK):
        return str(homebrew_candidate)
    raise RuntimeError(f"REQUIRED_MEDIA_TOOL_MISSING:{name}")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_rgb_png(path: Path, rgb: np.ndarray) -> None:
    """Write an uncompressed/zlib-compressed 8-bit RGB PNG using pure stdlib."""
    arr = np.ascontiguousarray(rgb, dtype=np.uint8)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError(f"Expected HxWx3 uint8 RGB array, got {arr.shape}")
    height, width, _ = arr.shape

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw_rows = b"".join(b"\x00" + arr[y].tobytes() for y in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(raw_rows, level=6)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes)


def _read_rgb_png(path: Path) -> np.ndarray:
    """Decode an RGB PNG produced by _write_rgb_png (or PIL fallback) without top-level PIL."""
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")
    pos = 8
    width = height = 0
    color_type = 2
    idat_parts: list[bytes] = []
    while pos + 8 <= len(raw):
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        tag = raw[pos + 4 : pos + 8]
        data = raw[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", data)
            if bit_depth != 8 or color_type != 2:
                from PIL import Image

                return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
        elif tag == b"IDAT":
            idat_parts.append(data)
        elif tag == b"IEND":
            break
    decompressed = zlib.decompress(b"".join(idat_parts))
    stride = width * 3 + 1
    if len(decompressed) != height * stride:
        from PIL import Image

        return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
    out = np.empty((height, width, 3), dtype=np.uint8)
    for y in range(height):
        row = decompressed[y * stride : (y + 1) * stride]
        if row[0] != 0:
            from PIL import Image

            return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
        out[y] = np.frombuffer(row[1:], dtype=np.uint8).reshape(width, 3)
    return out


def load_rgb_image_array(path: Path) -> np.ndarray:
    """Public deterministic RGB PNG reader."""
    return _read_rgb_png(Path(path))


def _paint_background(background_id: str, width: int = FRAME_WIDTH, height: int = FRAME_HEIGHT) -> np.ndarray:
    canvas = np.empty((height, width, 3), dtype=np.uint8)
    if background_id == "studio_light":
        canvas[:, :] = (232, 228, 218)
        canvas[184:, :] = (186, 152, 114)
        canvas[120:124, 16:208] = (138, 106, 74)
    elif background_id == "stage_dark":
        canvas[:, :] = (18, 22, 34)
        canvas[184:, :] = (42, 48, 72)
        yy, xx = np.ogrid[:height, :width]
        spot = ((xx - 112) / 76.0) ** 2 + ((yy - 116) / 86.0) ** 2 <= 1.0
        canvas[spot] = np.clip(canvas[spot].astype(np.int16) + np.array([18, 20, 32]), 0, 255).astype(np.uint8)
    else:
        raise ValueError(f"Unknown background_id: {background_id!r}")
    return canvas


def _draw_circle(canvas: np.ndarray, cx: float, cy: float, radius: float, color: tuple[int, int, int]) -> None:
    h, w, _ = canvas.shape
    yy, xx = np.ogrid[:h, :w]
    mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= radius ** 2
    canvas[mask] = color


def _draw_segment(
    canvas: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    thickness: float,
    color: tuple[int, int, int],
) -> None:
    h, w, _ = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dx = x1 - x0
    dy = y1 - y0
    denom = dx * dx + dy * dy
    if denom <= 1e-9:
        dist2 = (xx - x0) ** 2 + (yy - y0) ** 2
    else:
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / denom, 0.0, 1.0)
        proj_x = x0 + t * dx
        proj_y = y0 + t * dy
        dist2 = (xx - proj_x) ** 2 + (yy - proj_y) ** 2
    canvas[dist2 <= (thickness * 0.5) ** 2] = color


def _render_template_frame(
    template_id: str,
    background_id: str,
    *,
    progress: float = 0.0,
    seed: int = DEFAULT_LANE_B_SEED,
) -> np.ndarray:
    canvas = _paint_background(background_id)
    if template_id == "right_extended_silhouette_pose":
        color = (232, 178, 42)
        _draw_circle(canvas, 96, 56, 12, color)
        _draw_segment(canvas, 96, 68, 96, 124, 16, color)
        _draw_segment(canvas, 96, 124, 96, 184, 12, color)
        _draw_segment(canvas, 96, 114, 192, 114, 12, color)
        _draw_segment(canvas, 96, 82, 52, 74, 8, color)
    elif template_id == "bent_rear_silhouette_pose":
        color = (236, 108, 66)
        _draw_circle(canvas, 96, 56, 12, color)
        _draw_segment(canvas, 96, 68, 96, 124, 16, color)
        _draw_segment(canvas, 96, 124, 96, 184, 12, color)
        _draw_segment(canvas, 96, 114, 148, 122, 12, color)
        _draw_segment(canvas, 148, 122, 162, 72, 11, color)
        _draw_segment(canvas, 96, 82, 58, 68, 8, color)
    elif template_id == "retire_silhouette":
        color = (56, 134, 232)
        _draw_circle(canvas, 112, 54, 12, color)
        _draw_segment(canvas, 112, 66, 112, 124, 16, color)
        _draw_segment(canvas, 112, 124, 112, 184, 12, color)
        _draw_segment(canvas, 112, 124, 144, 140, 11, color)
        _draw_segment(canvas, 144, 140, 116, 152, 10, color)
        _draw_segment(canvas, 112, 82, 86, 60, 8, color)
    elif template_id == "plie_wide_silhouette":
        color = (38, 188, 178)
        _draw_circle(canvas, 112, 84, 12, color)
        _draw_segment(canvas, 112, 96, 112, 142, 16, color)
        _draw_segment(canvas, 112, 142, 82, 164, 12, color)
        _draw_segment(canvas, 82, 164, 88, 184, 11, color)
        _draw_segment(canvas, 112, 142, 142, 164, 12, color)
        _draw_segment(canvas, 142, 164, 136, 184, 11, color)
    elif template_id == "two_figure_ensemble_silhouette":
        color = (182, 104, 236)
        for cx in (66, 158):
            _draw_circle(canvas, cx, 62, 11, color)
            _draw_segment(canvas, cx, 74, cx, 130, 14, color)
            _draw_segment(canvas, cx, 130, cx - 10, 184, 10, color)
            _draw_segment(canvas, cx, 130, cx + 10, 184, 10, color)
    elif template_id == "diagonal_slash_green":
        color = (56, 206, 86)
        _draw_segment(canvas, 34, 184, 190, 38, 24, color)
    elif template_id == "circular_ring_red":
        h, w, _ = canvas.shape
        yy, xx = np.ogrid[:h, :w]
        r2 = (xx - 112) ** 2 + (yy - 112) ** 2
        mask = (r2 >= 36 ** 2) & (r2 <= 58 ** 2)
        canvas[mask] = (224, 48, 64)
    elif template_id == "arched_jump_silhouette":
        color = (82, 214, 242)
        _draw_circle(canvas, 112, 42, 11, color)
        _draw_segment(canvas, 112, 54, 112, 104, 15, color)
        _draw_segment(canvas, 112, 104, 72, 138, 11, color)
        _draw_segment(canvas, 112, 104, 154, 138, 11, color)
    elif template_id == "motion_left_to_right":
        cx = 40.0 + progress * 144.0
        color = (232, 178, 42)
        _draw_circle(canvas, cx, 66, 13, color)
        _draw_segment(canvas, cx, 80, cx, 140, 16, color)
        _draw_segment(canvas, cx, 140, cx - 16, 184, 11, color)
        _draw_segment(canvas, cx, 140, cx + 18, 184, 11, color)
    elif template_id == "motion_right_to_left":
        cx = 184.0 - progress * 144.0
        color = (232, 178, 42)
        _draw_circle(canvas, cx, 66, 13, color)
        _draw_segment(canvas, cx, 80, cx, 140, 16, color)
        _draw_segment(canvas, cx, 140, cx - 16, 184, 11, color)
        _draw_segment(canvas, cx, 140, cx + 18, 184, 11, color)
    elif template_id == "motion_rise_crouch_to_apex":
        cy = 152.0 - progress * 92.0
        color = (82, 214, 242)
        _draw_circle(canvas, 112, cy - 26, 12, color)
        _draw_segment(canvas, 112, cy - 14, 112, cy + 24, 16, color)
        _draw_segment(canvas, 112, cy + 24, 92, cy + 44, 11, color)
        _draw_segment(canvas, 112, cy + 24, 132, cy + 44, 11, color)
    elif template_id == "motion_fall_apex_to_crouch":
        cy = 60.0 + progress * 92.0
        color = (82, 214, 242)
        _draw_circle(canvas, 112, cy - 26, 12, color)
        _draw_segment(canvas, 112, cy - 14, 112, cy + 24, 16, color)
        _draw_segment(canvas, 112, cy + 24, 92, cy + 44, 11, color)
        _draw_segment(canvas, 112, cy + 24, 132, cy + 44, 11, color)
    elif template_id == "motion_extend_bent_to_straight":
        color = (236, 108, 66)
        _draw_circle(canvas, 84, 56, 12, color)
        _draw_segment(canvas, 84, 68, 84, 124, 16, color)
        _draw_segment(canvas, 84, 124, 84, 184, 12, color)
        knee_x = 84.0 + 36.0 + progress * 14.0
        knee_y = 114.0 + (1.0 - progress) * 28.0
        foot_x = 84.0 + 28.0 + progress * 76.0
        foot_y = 114.0 + (1.0 - progress) * 56.0
        _draw_segment(canvas, 84, 114, knee_x, knee_y, 12, color)
        _draw_segment(canvas, knee_x, knee_y, foot_x, foot_y, 11, color)
    elif template_id == "motion_retract_straight_to_bent":
        rev_p = 1.0 - progress
        color = (236, 108, 66)
        _draw_circle(canvas, 84, 56, 12, color)
        _draw_segment(canvas, 84, 68, 84, 124, 16, color)
        _draw_segment(canvas, 84, 124, 84, 184, 12, color)
        knee_x = 84.0 + 36.0 + rev_p * 14.0
        knee_y = 114.0 + (1.0 - rev_p) * 28.0
        foot_x = 84.0 + 28.0 + rev_p * 76.0
        foot_y = 114.0 + (1.0 - rev_p) * 56.0
        _draw_segment(canvas, 84, 114, knee_x, knee_y, 12, color)
        _draw_segment(canvas, knee_x, knee_y, foot_x, foot_y, 11, color)
    elif template_id == "static_control_pose":
        color = (204, 204, 210)
        _draw_circle(canvas, 112, 58, 12, color)
        _draw_segment(canvas, 112, 70, 112, 130, 16, color)
        _draw_segment(canvas, 112, 130, 100, 184, 11, color)
        _draw_segment(canvas, 112, 130, 124, 184, 11, color)
    else:
        raise ValueError(f"Unknown template_id: {template_id!r}")

    # Deterministic tiny per-template texture tag in corner so seed binds pixels cleanly
    tag = hashlib.sha256(f"{seed}:{template_id}:{background_id}".encode("utf-8")).digest()
    canvas[4:8, 4:8, 0] = (int(canvas[4, 4, 0]) ^ tag[0]) & 0xFF
    return canvas


def _encode_video_container(
    frames: Sequence[np.ndarray],
    output_path: Path,
    *,
    container_mode: str,
) -> None:
    ffmpeg = _resolve_media_tool("ffmpeg")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = b"".join(np.ascontiguousarray(f, dtype=np.uint8).tobytes() for f in frames)

    base = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{FRAME_WIDTH}x{FRAME_HEIGHT}",
    ]
    if container_mode == "cfr_30_mp4":
        cmd = base + [
            "-r",
            "30",
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-video_track_timescale",
            "30",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-map_metadata",
            "-1",
            str(output_path),
        ]
    elif container_mode == "ntsc_30000_mp4":
        cmd = base + [
            "-r",
            "30000/1001",
            "-i",
            "pipe:0",
            "-vf",
            "setpts=10+N",
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-video_track_timescale",
            "30000",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-map_metadata",
            "-1",
            str(output_path),
        ]
    elif container_mode == "vfr_mkv":
        cmd = base + [
            "-r",
            "1000",
            "-i",
            "pipe:0",
            "-vf",
            "setpts=300+N*33+floor(N/3)*15",
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-fflags",
            "+bitexact",
            "-flags:v",
            "+bitexact",
            "-map_metadata",
            "-1",
            str(output_path),
        ]
    else:
        raise ValueError(f"Unknown container_mode: {container_mode!r}")

    proc = subprocess.run(cmd, input=raw_bytes, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ffmpeg encoding failed ({container_mode}, rc={proc.returncode}): "
            f"{proc.stderr.decode('utf-8', errors='replace')}"
        )


def probe_video_pts_manifest(video_path: Path, *, source_sha256: str | None = None) -> dict[str, Any]:
    """Probe real container stream & frame PTS via ffprobe and validate via provenance.validate_pts_manifest."""
    ffprobe = _resolve_media_tool("ffprobe")
    vpath = Path(video_path)
    src_sha = source_sha256 or _sha256_file(vpath)
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        _PROBE_ENTRIES,
        "-show_frames",
        "-of",
        "json",
        str(vpath),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed (rc={proc.returncode}): {proc.stderr}")
    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    if not streams:
        raise ValueError(f"No video stream found in {vpath}")
    stream = streams[0]
    time_base = Fraction(stream["time_base"])

    raw_records: list[tuple[int, int]] = []
    for ffprobe_ordinal, frame in enumerate(data.get("frames", [])):
        val = frame.get("pts")
        if val in (None, "N/A"):
            val = frame.get("best_effort_timestamp")
        if val not in (None, "N/A"):
            raw_records.append((int(val), ffprobe_ordinal))
    raw_records.sort()
    if not raw_records:
        raise ValueError(f"No usable frame PTS found in {vpath}")

    frame_pts = [p for p, _ in raw_records]
    first_pts = int(stream.get("start_pts", frame_pts[0]))
    if "duration_ts" in stream and stream["duration_ts"] not in (None, "N/A"):
        duration = Fraction(int(stream["duration_ts"]), 1) * time_base
        duration_basis = "stream_duration_ts"
    elif stream.get("duration") not in (None, "N/A"):
        duration = Fraction(stream["duration"])
        duration_basis = "stream_duration"
    elif data.get("format", {}).get("duration") not in (None, "N/A"):
        duration = Fraction(data["format"]["duration"])
        duration_basis = "format_duration"
    else:
        duration = Fraction(frame_pts[-1] - first_pts + 1, 1) * time_base
        duration_basis = "scanned_frame_fallback"

    min_span = Fraction(frame_pts[-1] - first_pts + 1, 1) * time_base
    if duration < min_span:
        duration = min_span
    coverage = duration
    coverage_end_pts = first_pts + round(coverage / time_base)
    if coverage_end_pts <= frame_pts[-1]:
        coverage_end_pts = frame_pts[-1] + 1
        duration = Fraction(coverage_end_pts - first_pts, 1) * time_base
        coverage = duration

    manifest = {
        "schema_version": 1,
        "source_sha256": src_sha,
        "video_stream_selector": "v:0",
        "stream_index": int(stream["index"]),
        "time_base": f"{time_base.numerator}/{time_base.denominator}",
        "first_pts": first_pts,
        "duration": f"{duration.numerator}/{duration.denominator}",
        "duration_basis": duration_basis,
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "frame_records": [
            {
                "presentation_ordinal": idx,
                "ffprobe_ordinal": ff_ord,
                "pts": pts,
            }
            for idx, (pts, ff_ord) in enumerate(raw_records)
        ],
        "coverage_seconds": f"{coverage.numerator}/{coverage.denominator}",
        "coverage_end_pts": coverage_end_pts,
        "complete": True,
    }
    validate_pts_manifest(manifest)
    return manifest


def _pts_select_expression(pts_values: Sequence[int]) -> str:
    def combine(items: Sequence[int]) -> str:
        if len(items) == 1:
            return f"eq(pts,{items[0]})"
        mid = len(items) // 2
        return f"({combine(items[:mid])})+({combine(items[mid:])})"

    return combine(pts_values)


def _read_exact_bytes(stream: Any, byte_count: int) -> bytes:
    buf = bytearray(byte_count)
    view = memoryview(buf)
    offset = 0
    while offset < byte_count:
        n = stream.readinto(view[offset:])
        if not n:
            raise EOFError(f"FFmpeg ended after {offset} of {byte_count} bytes")
        offset += n
    return bytes(buf)


def decode_video_frames_by_pts(
    video_path: Path,
    pts_manifest: Mapping[str, Any],
    selected_pts: Sequence[int],
) -> list[np.ndarray]:
    """Decode exact frames by source-native integer PTS (never seconds * nominal_fps)."""
    validate_pts_manifest(pts_manifest)
    if not selected_pts:
        return []
    manifest_pts = [int(r["pts"]) for r in pts_manifest["frame_records"]]
    counts = Counter(manifest_pts)
    ambiguous = [p for p in selected_pts if counts[p] > 1]
    if ambiguous:
        raise ValueError(f"AMBIGUOUS_PTS_IN_MANIFEST:{ambiguous[:4]}")
    missing = [p for p in selected_pts if p not in counts]
    if missing:
        raise ValueError(f"UNKNOWN_PTS_REQUESTED:{missing[:4]}")

    ordered_unique = sorted(set(int(p) for p in selected_pts))
    ffmpeg = _resolve_media_tool("ffmpeg")
    expr = _pts_select_expression(ordered_unique)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-nostdin",
        "-loglevel",
        "info",
        "-copyts",
        "-i",
        str(video_path),
        "-map",
        "0:v:0",
        "-vf",
        f"select='{expr}',showinfo",
        "-fps_mode",
        "passthrough",
        "-frames:v",
        str(len(ordered_unique)),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
    if proc.stdout is None or proc.stderr is None:
        proc.kill()
        raise RuntimeError("Failed to open FFmpeg pipes")

    decoded_pts: list[int] = []
    diagnostics: deque[str] = deque(maxlen=60)

    def _drain_stderr() -> None:
        assert proc.stderr is not None
        for raw_line in iter(proc.stderr.readline, b""):
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            diagnostics.append(line)
            decoded_pts.extend(
                int(val) for val in _SHOWINFO_PTS.findall(line) if val != "NOPTS"
            )

    t = threading.Thread(target=_drain_stderr, name="lane-b-ffmpeg-stderr", daemon=True)
    t.start()

    width = int(pts_manifest["width"])
    height = int(pts_manifest["height"])
    frame_bytes = width * height * 3
    by_pts: dict[int, np.ndarray] = {}
    read_err: Exception | None = None
    try:
        for pts in ordered_unique:
            raw = _read_exact_bytes(proc.stdout, frame_bytes)
            by_pts[pts] = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3).copy()
        extra = proc.stdout.read(1)
        rc = proc.wait()
    except (EOFError, OSError) as exc:
        read_err = exc
        proc.kill()
        rc = proc.wait()
        extra = b""
    finally:
        if proc.stdout is not None:
            proc.stdout.close()
        t.join()
        if proc.stderr is not None:
            proc.stderr.close()

    if read_err is not None or rc != 0:
        raise RuntimeError(
            f"FFmpeg decode failed (rc={rc}): {read_err or ''}\n" + "\n".join(diagnostics)
        )
    if extra:
        raise RuntimeError("FFmpeg emitted unexpected extra raw frame bytes")
    if decoded_pts != ordered_unique or len(by_pts) != len(ordered_unique):
        raise RuntimeError(
            f"Source PTS mismatch: requested {ordered_unique}, decoded {decoded_pts}"
        )

    return [by_pts[int(p)] for p in selected_pts]


def build_ordered_sequence_variants(
    frames: Sequence[np.ndarray],
    frame_pts: Sequence[int],
    *,
    seed: int = DEFAULT_LANE_B_SEED,
) -> dict[str, dict[str, Any]]:
    """Build forward, reversed, and deterministically shuffled variants over the IDENTICAL frame set."""
    if len(frames) != len(frame_pts):
        raise ValueError("frames and frame_pts must have identical length")
    n = len(frames)
    if n < 4:
        raise ValueError("at least 4 frames are required for distinct order permutation")

    rng = np.random.default_rng(seed)
    fwd_idx = list(range(n))
    rev_idx = list(reversed(fwd_idx))
    shuf_idx = list(fwd_idx)
    for _ in range(32):
        perm = rng.permutation(n).tolist()
        if perm != fwd_idx and perm != rev_idx:
            shuf_idx = perm
            break
    if shuf_idx == fwd_idx or shuf_idx == rev_idx:
        # Deterministic guaranteed derangement fallback
        shuf_idx = fwd_idx[1:] + fwd_idx[:1]
        if shuf_idx == rev_idx:
            shuf_idx[0], shuf_idx[1] = shuf_idx[1], shuf_idx[0]

    variants: dict[str, dict[str, Any]] = {}
    for mode, idxs in (("forward", fwd_idx), ("reversed", rev_idx), ("shuffled", shuf_idx)):
        ordered_frames = [np.ascontiguousarray(frames[i], dtype=np.uint8) for i in idxs]
        ordered_pts = tuple(int(frame_pts[i]) for i in idxs)
        per_frame_hashes = sorted(hash_ordered_frames([f]) for f in ordered_frames)
        variants[mode] = {
            "mode": mode,
            "indices": idxs,
            "frames": ordered_frames,
            "frame_pts": ordered_pts,
            "ordered_frames_sha256": hash_ordered_frames(ordered_frames),
            "frame_hash_multiset": per_frame_hashes,
        }
    return variants


def generate_lane_b_fixtures(
    fixtures_dir: Path,
    *,
    seed: int = DEFAULT_LANE_B_SEED,
) -> LaneBFixtureManifest:
    """Generate <= 24 deterministic synthetic images and CFR/VFR videos under fixtures_dir."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an exact integer")
    root = Path(fixtures_dir)
    img_dir = root / "images"
    vid_dir = root / "videos"
    img_dir.mkdir(parents=True, exist_ok=True)
    vid_dir.mkdir(parents=True, exist_ok=True)

    # 8 deterministic images
    image_specs = (
        ("img_arabesque_studio", "arabesque", "right_extended_silhouette_pose", "studio_light",
         "synthetic arabesque silhouette with extended rear leg on bright studio background"),
        ("img_arabesque_stage", "arabesque", "right_extended_silhouette_pose", "stage_dark",
         "synthetic arabesque silhouette with extended rear leg on dark stage background"),
        ("img_attitude_studio", "attitude_derriere", "bent_rear_silhouette_pose", "studio_light",
         "synthetic attitude derriere bent rear leg silhouette on bright studio background"),
        ("img_retire_stage", "retire", "retire_silhouette", "stage_dark",
         "synthetic retire vertical column silhouette on dark stage background"),
        ("img_plie_studio", "plie", "plie_wide_silhouette", "studio_light",
         "synthetic plie bent knees silhouette on bright studio background"),
        ("img_ensemble_stage", "barre_practice", "two_figure_ensemble_silhouette", "stage_dark",
         "synthetic two figure ensemble silhouettes on dark stage background"),
        ("img_diagonal_green", "non_ballet_geom_a", "diagonal_slash_green", "studio_light",
         "synthetic emerald green diagonal slash control on bright studio background"),
        ("img_ring_red", "non_ballet_geom_b", "circular_ring_red", "stage_dark",
         "synthetic crimson circular ring control on dark stage background"),
    )

    # 14 deterministic videos (8 + 14 = 22 <= 24 total assets)
    video_specs = (
        # 7 pose/setting videos across CFR 1/30, NTSC 1001/30000, and VFR MKV
        ("vid_arabesque_studio_cfr", "arabesque", "right_extended_silhouette_pose", "studio_light", "static_pose", "cfr_30_mp4",
         "synthetic arabesque extended silhouette in bright studio CFR 30fps"),
        ("vid_arabesque_stage_vfr", "arabesque", "right_extended_silhouette_pose", "stage_dark", "static_pose", "vfr_mkv",
         "synthetic arabesque extended silhouette on dark stage VFR MKV"),
        ("vid_attitude_studio_cfr", "attitude_derriere", "bent_rear_silhouette_pose", "studio_light", "static_pose", "cfr_30_mp4",
         "synthetic attitude derriere bent rear leg on bright studio CFR 30fps"),
        ("vid_attitude_stage_vfr", "attitude_derriere", "bent_rear_silhouette_pose", "stage_dark", "static_pose", "ntsc_30000_mp4",
         "synthetic attitude derriere bent rear leg on dark stage NTSC 1001/30000"),
        ("vid_retire_stage_cfr", "retire", "retire_silhouette", "stage_dark", "static_pose", "cfr_30_mp4",
         "synthetic retire silhouette on dark stage CFR 30fps"),
        ("vid_plie_studio_cfr", "plie", "plie_wide_silhouette", "studio_light", "static_pose", "cfr_30_mp4",
         "synthetic plie wide knee bend silhouette in bright studio CFR 30fps"),
        ("vid_ensemble_stage_cfr", "barre_practice", "two_figure_ensemble_silhouette", "stage_dark", "static_pose", "cfr_30_mp4",
         "synthetic two figures ensemble silhouette on dark stage CFR 30fps"),
        # 7 directional motion pairs + static control for O10/O12
        ("vid_motion_left_to_right", "motion_ltr", "motion_left_to_right", "studio_light", "dynamic_directional", "cfr_30_mp4",
         "synthetic object moving left to right across studio"),
        ("vid_motion_right_to_left", "motion_rtl", "motion_right_to_left", "studio_light", "dynamic_directional", "cfr_30_mp4",
         "synthetic object moving right to left across studio"),
        ("vid_motion_rise", "saute_rise", "motion_rise_crouch_to_apex", "stage_dark", "dynamic_directional", "cfr_30_mp4",
         "synthetic figure rising upward from crouch to apex on dark stage"),
        ("vid_motion_fall", "saute_fall", "motion_fall_apex_to_crouch", "stage_dark", "dynamic_directional", "cfr_30_mp4",
         "synthetic figure falling downward from apex to crouch on dark stage"),
        ("vid_motion_extend", "developpe_extend", "motion_extend_bent_to_straight", "studio_light", "dynamic_directional", "vfr_mkv",
         "synthetic limb extending from bent knee to straight horizontal line VFR"),
        ("vid_motion_retract", "developpe_retract", "motion_retract_straight_to_bent", "studio_light", "dynamic_directional", "ntsc_30000_mp4",
         "synthetic limb retracting from straight horizontal line to bent knee NTSC"),
        ("vid_static_control", "static_control", "static_control_pose", "studio_light", "static_control", "cfr_30_mp4",
         "synthetic stationary control silhouette with zero motion"),
    )

    total = len(image_specs) + len(video_specs)
    if total > MAX_SYNTHETIC_ASSETS:
        raise ValueError(f"Asset count {total} exceeds MAX_SYNTHETIC_ASSETS={MAX_SYNTHETIC_ASSETS}")

    images: list[SyntheticImageAsset] = []
    for asset_id, concept_id, template_id, bg_id, desc in image_specs:
        rgb = _render_template_frame(template_id, bg_id, progress=0.0, seed=seed)
        out_path = img_dir / f"{asset_id}.png"
        _write_rgb_png(out_path, rgb)
        images.append(
            SyntheticImageAsset(
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                description=desc,
                file_path=out_path,
                source_sha256=_sha256_file(out_path),
                pixels_sha256=hash_ordered_frames([rgb]),
                width=FRAME_WIDTH,
                height=FRAME_HEIGHT,
            )
        )

    videos: list[SyntheticVideoAsset] = []
    n_frames = 48
    for asset_id, concept_id, template_id, bg_id, motion_kind, container_mode, desc in video_specs:
        frames = [
            _render_template_frame(
                template_id,
                bg_id,
                progress=idx / max(1, n_frames - 1),
                seed=seed,
            )
            for idx in range(n_frames)
        ]
        frames_sha = hash_ordered_frames(frames)
        ext = "mkv" if container_mode == "vfr_mkv" else "mp4"
        out_path = vid_dir / f"{asset_id}.{ext}"
        _encode_video_container(frames, out_path, container_mode=container_mode)
        src_sha = _sha256_file(out_path)
        pts_manifest = probe_video_pts_manifest(out_path, source_sha256=src_sha)
        all_pts = [int(r["pts"]) for r in pts_manifest["frame_records"]]
        tb = Fraction(pts_manifest["time_base"])
        selected_pts = tuple(select_pts_grid(all_pts, min(32, len(all_pts))))
        t_coord = TemporalCoordinate(
            stream_index=int(pts_manifest["stream_index"]),
            timebase_num=tb.numerator,
            timebase_den=tb.denominator,
            start_pts=int(pts_manifest["first_pts"]),
            end_pts_exclusive=int(pts_manifest["coverage_end_pts"]),
            selected_frame_pts=selected_pts,
            allow_duplicate_pts=False,
            time_domain="SOURCE_PTS",
        )
        videos.append(
            SyntheticVideoAsset(
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                motion_kind=motion_kind,
                container_mode=container_mode,
                description=desc,
                file_path=out_path,
                source_sha256=src_sha,
                source_frames_sha256=frames_sha,
                frame_count=len(all_pts),
                pts_manifest=pts_manifest,
                temporal_coordinate=t_coord,
            )
        )

    digest_payload = {
        "seed": seed,
        "images": [
            {
                "asset_id": im.asset_id,
                "pixels_sha256": im.pixels_sha256,
                "source_sha256": im.source_sha256,
            }
            for im in images
        ],
        "videos": [
            {
                "asset_id": vd.asset_id,
                "source_frames_sha256": vd.source_frames_sha256,
                "time_base": vd.pts_manifest["time_base"],
                "first_pts": vd.pts_manifest["first_pts"],
                "pts_sequence": [r["pts"] for r in vd.pts_manifest["frame_records"]],
            }
            for vd in videos
        ],
    }
    manifest_digest = sha256_digest(digest_payload)

    return LaneBFixtureManifest(
        seed=seed,
        fixtures_dir=root,
        images=tuple(images),
        videos=tuple(videos),
        manifest_digest=manifest_digest,
    )


__all__ = [
    "DEFAULT_LANE_B_SEED",
    "FRAME_HEIGHT",
    "FRAME_WIDTH",
    "LaneBFixtureManifest",
    "MAX_SYNTHETIC_ASSETS",
    "SyntheticImageAsset",
    "SyntheticVideoAsset",
    "build_ordered_sequence_variants",
    "decode_video_frames_by_pts",
    "generate_lane_b_fixtures",
    "load_rgb_image_array",
    "probe_video_pts_manifest",
]
