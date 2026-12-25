"""Reproducible visual fixture builders and independent ffprobe/full-decode oracles.

Oracles in this module NEVER use ``preview_frame_extractor``'s selection logic:
  * Timestamps and timebases are enumerated independently via ``ffprobe -show_frames``.
  * Ground-truth pixels are decoded independently via a full sequential RGB24 decode.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess

from PIL import Image

DISTINCT_COLORS: tuple[tuple[int, int, int], ...] = (
    (235, 30, 30),   # Red
    (30, 220, 30),   # Green
    (30, 50, 235),   # Blue
    (235, 220, 30),  # Yellow
    (220, 30, 220),  # Magenta
    (30, 220, 220),  # Cyan
)


@dataclass(frozen=True)
class OracleFrame:
    pts: int
    mean_rgb: tuple[float, float, float]


@dataclass(frozen=True)
class StreamOracle:
    path: Path
    sha256: str
    stream_index: int
    timebase_num: int
    timebase_den: int
    width: int
    height: int
    frames: tuple[OracleFrame, ...]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mean_rgb_bytes(raw_rgb: bytes) -> tuple[float, float, float]:
    n = len(raw_rgb) // 3
    return (
        sum(raw_rgb[0::3]) / n,
        sum(raw_rgb[1::3]) / n,
        sum(raw_rgb[2::3]) / n,
    )


def png_mean_rgb(png_bytes: bytes) -> tuple[float, float, float]:
    with Image.open(io.BytesIO(png_bytes)) as img:
        return _mean_rgb_bytes(img.convert("RGB").tobytes())


def assert_rgb_close(
    actual: tuple[float, float, float],
    expected: tuple[float, float, float],
    tolerance: float = 20.0,
) -> None:
    for ch_a, ch_e in zip(actual, expected):
        assert abs(ch_a - ch_e) <= tolerance, f"RGB mismatch: actual={actual} expected={expected}"


def build_independent_oracle(
    ffmpeg: str,
    ffprobe: str,
    video_path: Path,
    stream_index: int = 0,
) -> StreamOracle:
    """Independently enumerate stream metadata, per-frame PTS, and full-decode RGB."""
    probe = json.loads(
        subprocess.check_output(
            [
                ffprobe, "-v", "error",
                "-select_streams", str(stream_index),
                "-show_entries", "stream=index,time_base,width,height:frame=pts",
                "-of", "json", str(video_path),
            ],
            text=True,
            timeout=30,
        )
    )
    stream = probe["streams"][0]
    tb_num, tb_den = (int(x) for x in stream["time_base"].split("/", 1))
    width, height = int(stream["width"]), int(stream["height"])
    pts_list = [int(f["pts"]) for f in probe["frames"]]

    raw = subprocess.check_output(
        [
            ffmpeg, "-v", "error",
            "-i", str(video_path),
            "-map", f"0:{stream_index}",
            "-fps_mode", "passthrough",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "pipe:1",
        ],
        timeout=30,
    )
    frame_size = width * height * 3
    assert len(raw) == frame_size * len(pts_list), (
        f"oracle frame count mismatch: bytes={len(raw)} expected={frame_size * len(pts_list)}"
    )
    frames: list[OracleFrame] = []
    for idx, pts in enumerate(pts_list):
        chunk = raw[idx * frame_size : (idx + 1) * frame_size]
        frames.append(OracleFrame(pts=pts, mean_rgb=_mean_rgb_bytes(chunk)))
    return StreamOracle(
        path=video_path,
        sha256=sha256_file(video_path),
        stream_index=int(stream["index"]),
        timebase_num=tb_num,
        timebase_den=tb_den,
        width=width,
        height=height,
        frames=tuple(frames),
    )


def expected_first_frame(
    oracle: StreamOracle,
    start_pts: int,
    end_pts_exclusive: int,
) -> OracleFrame | None:
    """Reference specification: first presented frame with start_pts <= pts < end_pts_exclusive."""
    for frame in oracle.frames:
        if start_pts <= frame.pts < end_pts_exclusive:
            return frame
    return None


def make_distinct_color_segments(
    ffmpeg: str,
    out_dir: Path,
    colors: tuple[tuple[int, int, int], ...],
    *,
    width: int = 64,
    height: int = 48,
) -> list[Path]:
    """Create individual 1-frame lossless PNG images with distinct solid RGB colors."""
    paths: list[Path] = []
    for idx, color in enumerate(colors):
        p = out_dir / f"frame_{idx:02d}.png"
        Image.new("RGB", (width, height), color=color).save(p, format="PNG")
        paths.append(p)
    return paths


def make_vfr_lossless_mkv(
    ffmpeg: str,
    work_dir: Path,
    out_path: Path,
    pts_ms: tuple[int, ...],
) -> Path:
    """Build a lossless FFV1 MKV with exact distinct colors at specified ms PTS."""
    work_dir.mkdir(parents=True, exist_ok=True)
    make_distinct_color_segments(ffmpeg, work_dir, DISTINCT_COLORS[: len(pts_ms)])
    origin_ms = pts_ms[0]
    expr = "PTS"
    for idx in range(len(pts_ms) - 1, -1, -1):
        rel_sec = (pts_ms[idx] - origin_ms) / 1000.0
        expr = f"if(eq(N,{idx}),({rel_sec})/TB,{expr})"
    cmd = [
        ffmpeg, "-v", "error", "-y",
        "-framerate", "1000", "-i", str(work_dir / "frame_%02d.png"),
        "-vf", f"setpts='{expr}'",
        "-fps_mode", "passthrough",
        "-output_ts_offset", f"{origin_ms / 1000.0:.6f}",
        "-avoid_negative_ts", "disabled",
        "-c:v", "ffv1", "-pix_fmt", "rgb24",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, timeout=30)
    return out_path


def make_negative_origin_mkv(
    ffmpeg: str,
    work_dir: Path,
    out_path: Path,
) -> Path:
    """Build a lossless FFV1 MKV with 5 distinct colors at PTS [-500, -300, -100, 100, 300]."""
    work_dir.mkdir(parents=True, exist_ok=True)
    make_distinct_color_segments(ffmpeg, work_dir, DISTINCT_COLORS[:5])
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-framerate", "5", "-i", str(work_dir / "frame_%02d.png"),
            "-output_ts_offset", "-0.5",
            "-avoid_negative_ts", "disabled",
            "-c:v", "ffv1", "-pix_fmt", "rgb24",
            str(out_path),
        ],
        check=True,
        timeout=30,
    )
    return out_path


def inject_empty_dwell_elst(mp4_path: Path, out_path: Path) -> Path:
    """Create a minimal valid-header MP4 with an unsupported empty-dwell elst box."""
    def _box(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I4s", 8 + len(payload), kind) + payload

    elst_payload = struct.pack(">4sIIihH", b"\x00\x00\x00\x00", 1, 1000, -1, 1, 0)
    ftyp = _box(b"ftyp", b"isom\x00\x00\x02\x00isom")
    moov = _box(b"moov", _box(b"trak", _box(b"edts", _box(b"elst", elst_payload))))
    out_path.write_bytes(ftyp + moov + mp4_path.read_bytes()[:64])
    return out_path
