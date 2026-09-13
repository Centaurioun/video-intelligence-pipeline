"""Small, provenance-aware native ffprobe adapter for Stage-A synthetic media.

This module intentionally owns only tool identity and source-native timestamp
evidence. It does not infer frame positions from nominal FPS and does not
decode protected media.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any, Iterator, Mapping, Sequence

from gate0.adapters.decoder import DecodedFrame, DecoderAdapter
from gate0.inventory import RevisionRef


class FFmpegNativeError(RuntimeError):
    """Named, fail-closed errors at the native tool/probe boundary."""


@dataclass(frozen=True)
class FFmpegToolIdentity:
    ffmpeg_path: str
    ffmpeg_version_line: str
    ffmpeg_digest: str
    ffprobe_path: str
    ffprobe_version_line: str
    ffprobe_digest: str
    ffmpeg_architecture: str = "NOT_OBSERVED"
    ffprobe_architecture: str = "NOT_OBSERVED"


def _validate_tool(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_absolute() or not resolved.is_file():
        raise FFmpegNativeError("TOOL_MISSING")
    if not resolved.stat().st_mode & 0o111:
        raise FFmpegNativeError("TOOL_NOT_EXECUTABLE")
    return resolved


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _version(path: Path) -> str:
    try:
        result = subprocess.run([str(path), "-version"], check=False, capture_output=True, text=True, shell=False)
    except OSError as exc:
        raise FFmpegNativeError("TOOL_EXECUTION_FAILED") from exc
    line = (result.stdout or result.stderr).splitlines()
    if result.returncode != 0 or not line:
        raise FFmpegNativeError("TOOL_VERSION_FAILED")
    return line[0].strip()


def _architecture(path: Path) -> str:
    """Measure an executable's architecture, never infer it from the host."""
    # ``file`` is part of the native macOS base system.  Keep the argv
    # explicit so this observation cannot silently become a shell/platform
    # guess; the fallback keeps unit tests runnable on non-macOS hosts.
    file_tool = Path("/usr/bin/file") if Path("/usr/bin/file").is_file() else Path("file")
    try:
        result = subprocess.run(
            [str(file_tool), str(path)], check=False, capture_output=True,
            text=True, shell=False,
        )
    except OSError as exc:
        raise FFmpegNativeError("ARCHITECTURE_MEASUREMENT_FAILED") from exc
    if result.returncode != 0:
        raise FFmpegNativeError("ARCHITECTURE_MEASUREMENT_FAILED")
    description = f"{result.stdout}\n{result.stderr}".lower()
    # Keep the token list deliberately narrow: an unrecognised format is an
    # explicit absence of architecture evidence, not a host-architecture
    # substitution.
    for token in ("arm64e", "arm64", "aarch64", "x86_64", "amd64", "i386"):
        if token in description:
            return token
    return "NOT_OBSERVED"


def observe_ffmpeg_tools(ffmpeg_path: Path, ffprobe_path: Path) -> FFmpegToolIdentity:
    ffmpeg = _validate_tool(Path(ffmpeg_path))
    ffprobe = _validate_tool(Path(ffprobe_path))
    return FFmpegToolIdentity(
        str(ffmpeg), _version(ffmpeg), _digest(ffmpeg),
        str(ffprobe), _version(ffprobe), _digest(ffprobe),
        _architecture(ffmpeg), _architecture(ffprobe),
    )


def parse_time_base(value: object) -> tuple[int, int]:
    if not isinstance(value, str) or value.count("/") != 1:
        raise FFmpegNativeError("INVALID_TIME_BASE")
    numerator, denominator = value.split("/", 1)
    try:
        numerator_i, denominator_i = int(numerator), int(denominator)
    except ValueError as exc:
        raise FFmpegNativeError("INVALID_TIME_BASE") from exc
    if numerator_i <= 0 or denominator_i <= 0:
        raise FFmpegNativeError("INVALID_TIME_BASE")
    return numerator_i, denominator_i


def build_ffprobe_argv(ffprobe_path: Path, source: RevisionRef, stream_index: int | None = None) -> list[str]:
    path = Path(ffprobe_path).expanduser().resolve()
    if not path.is_absolute():
        raise FFmpegNativeError("TOOL_PATH_NOT_ABSOLUTE")
    selected = source.selected_stream_index if stream_index is None else stream_index
    if not isinstance(selected, int) or selected < 0:
        raise FFmpegNativeError("INVALID_STREAM_INDEX")
    return [
        str(path), "-v", "error", "-select_streams", str(selected),
        "-show_streams", "-show_frames", "-show_entries",
        "stream=index,codec_type,time_base:frame=stream_index,best_effort_timestamp,pts,pkt_dts,pict_type",
        "-of", "json", source.locator,
    ]


def _stream(payload: Mapping[str, Any], stream_index: int) -> Mapping[str, Any]:
    streams = payload.get("streams")
    if not isinstance(streams, list):
        raise FFmpegNativeError("STREAM_METADATA_MISSING")
    matches = [item for item in streams if isinstance(item, Mapping) and item.get("index") == stream_index]
    if len(matches) != 1:
        raise FFmpegNativeError("SELECTED_STREAM_MISSING_OR_AMBIGUOUS")
    stream = matches[0]
    if stream.get("codec_type") != "video":
        raise FFmpegNativeError("SELECTED_STREAM_NOT_VIDEO")
    return stream


def frames_from_ffprobe_json(payload: Mapping[str, object], stream_index: int) -> tuple[DecodedFrame, ...]:
    stream = _stream(payload, stream_index)
    time_base_num, time_base_den = parse_time_base(stream.get("time_base"))
    raw_frames = payload.get("frames")
    if not isinstance(raw_frames, list):
        raise FFmpegNativeError("FRAME_METADATA_MISSING")
    frames: list[DecodedFrame] = []
    for ordinal, item in enumerate(raw_frames):
        if not isinstance(item, Mapping) or item.get("stream_index") != stream_index:
            continue
        best = item.get("best_effort_timestamp")
        pts = item.get("pts")
        if best is not None and pts is not None and best != pts:
            raise FFmpegNativeError("AMBIGUOUS_PTS_EVIDENCE")
        value = best if best is not None else pts
        if value is None:
            raise FFmpegNativeError("MISSING_PTS_EVIDENCE")
        try:
            ticks = int(value)
        except (TypeError, ValueError) as exc:
            raise FFmpegNativeError("INVALID_PTS_EVIDENCE") from exc
        frame_id = f"stream{stream_index}_pts{ticks}"
        frames.append(DecodedFrame(ticks, time_base_num, time_base_den, ordinal, ordinal, frame_id, dts_ticks=_int_or_none(item.get("pkt_dts")), frame_index=len(frames)))
    if not frames:
        raise FFmpegNativeError("MISSING_PTS_EVIDENCE")
    return tuple(frames)


class FFmpegDecoderAdapter(DecoderAdapter):
    def __init__(self, ffmpeg_path: Path, ffprobe_path: Path):
        self.ffmpeg_path = _validate_tool(Path(ffmpeg_path))
        self.ffprobe_path = _validate_tool(Path(ffprobe_path))

    def iter_frames(self, source: RevisionRef, stream_index: int) -> Iterator[DecodedFrame]:
        if stream_index != source.selected_stream_index:
            raise FFmpegNativeError("SELECTED_STREAM_MISMATCH")
        argv = build_ffprobe_argv(self.ffprobe_path, source, stream_index)
        try:
            result = subprocess.run(argv, check=False, capture_output=True, text=True, shell=False)
        except OSError as exc:
            raise FFmpegNativeError("FFPROBE_EXECUTION_FAILED") from exc
        if result.returncode != 0:
            raise FFmpegNativeError("FFPROBE_FAILED")
        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise FFmpegNativeError("FFPROBE_INVALID_JSON") from exc
        yield from frames_from_ffprobe_json(payload, stream_index)


def _int_or_none(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
