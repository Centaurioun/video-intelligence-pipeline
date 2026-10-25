"""Deterministic generated-media fixtures for measured Gate-0 media tests.

Every fixture is produced at test time from synthetic lavfi sources into a
temporary directory. No binary media is checked in: the repository contract
forbids committing media, and a generated fixture is only reproducible if the
exact generation command is recorded.

The declared facts on each spec are *declared*, not measured. Tests compare
declared intent against what ffprobe/ffmpeg actually report, and the declared
values are never substituted for a measurement.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil

from gate0.media.proc import ToolError, resolve_executable, run_bounded
from gate0.media.source_guard import (
    FIXTURE_MANIFEST_FILE,
    FIXTURE_MANIFEST_GENERATOR_MODULE,
    FIXTURE_MANIFEST_SCHEMA_VERSION,
    fixture_manifest_digest,
    snapshot_path,
)

GENERATION_TIMEOUT_SECONDS = 120.0


@dataclass(frozen=True)
class FixtureSpec:
    name: str
    kind: str
    width: int
    height: int
    declared_frame_count: int
    declared_nominal_rate: tuple[int, int] | None
    has_audio: bool = False
    video_stream_index: int = 0
    notes: str = ""


SPECS: dict[str, FixtureSpec] = {
    "cfr_25": FixtureSpec(
        name="cfr_25", kind="cfr", width=160, height=120,
        declared_frame_count=100, declared_nominal_rate=(25, 1),
        notes="constant frame rate 25fps, 4.0s",
    ),
    "cfr_30": FixtureSpec(
        name="cfr_30", kind="cfr", width=160, height=120,
        declared_frame_count=120, declared_nominal_rate=(30, 1),
        notes="constant frame rate 30fps, 4.0s",
    ),
    "vfr_concat": FixtureSpec(
        name="vfr_concat", kind="vfr", width=160, height=120,
        declared_frame_count=10, declared_nominal_rate=None,
        notes="concat demuxer with nonuniform per-frame durations",
    ),
    "bframes": FixtureSpec(
        name="bframes", kind="bframes", width=160, height=120,
        declared_frame_count=100, declared_nominal_rate=(25, 1),
        notes="25fps, -bf 3 -g 12 so packet DTS order differs from PTS order",
    ),
    "multi_stream": FixtureSpec(
        name="multi_stream", kind="multistream", width=160, height=120,
        declared_frame_count=25, declared_nominal_rate=(25, 1), has_audio=True,
        notes="absolute stream 0 video, absolute stream 1 second video, absolute stream 2 audio",
    ),
    "short": FixtureSpec(
        name="short", kind="short", width=160, height=120,
        declared_frame_count=5, declared_nominal_rate=(25, 1),
        notes="0.2s stream: a 4s window has no coverage",
    ),
    "single_frame": FixtureSpec(
        name="single_frame", kind="single", width=160, height=120,
        declared_frame_count=1, declared_nominal_rate=(25, 1),
        notes="exactly one frame",
    ),
}

CORRUPT_FIXTURES = ("corrupt_truncated", "corrupt_empty", "corrupt_truncated_faststart")

# Per-frame durations used by the VFR fixture, in seconds. Their sum is 0.8s
# and no gap is a multiple of any nominal frame rate, so a decoder that invents
# frame indices from a nominal FPS must disagree with the measured PTS.
VFR_FRAME_DURATIONS_SECONDS = (0.04, 0.08, 0.12, 0.04, 0.20, 0.08, 0.04, 0.12, 0.08, 0.04)


@dataclass(frozen=True)
class GeneratedFixture:
    spec: FixtureSpec
    path: Path


def tool_available(reference: str) -> bool:
    try:
        resolve_executable(reference)
    except ToolError:
        return False
    return True


def require_ffmpeg() -> str:
    if not tool_available("ffmpeg"):
        raise RuntimeError("ffmpeg is not available on this host")
    return resolve_executable("ffmpeg")


def _run(command: list[str], *, cwd: Path) -> None:
    result = run_bounded(command, timeout_seconds=GENERATION_TIMEOUT_SECONDS, cwd=cwd)
    if result.timed_out:
        raise AssertionError(f"fixture generation timed out: {command!r}\n{result.stderr_text}")
    if result.exit_code != 0:
        raise AssertionError(f"fixture generation failed ({result.exit_code}): {command!r}\n{result.stderr_text}")


def _encode_cfr(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    rate = f"{spec.declared_nominal_rate[0]}/{spec.declared_nominal_rate[1]}"
    duration = spec.declared_frame_count / (spec.declared_nominal_rate[0] / spec.declared_nominal_rate[1])
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate={rate}:duration={duration:.6f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-fps_mode", "cfr", str(destination),
    ], cwd=destination.parent)


def _encode_vfr(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    frames_dir = destination.parent / "vfr_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate=25:duration=0.4",
        "-frames:v", str(spec.declared_frame_count),
        str(frames_dir / "frame_%02d.png"),
    ], cwd=destination.parent)
    concat_list = destination.parent / "vfr_concat.txt"
    lines = []
    for index, duration in enumerate(VFR_FRAME_DURATIONS_SECONDS):
        lines.append(f"file '{(frames_dir / f'frame_{index + 1:02d}.png')}'")
        lines.append(f"duration {duration}")
    lines.append(f"file '{(frames_dir / f'frame_{len(VFR_FRAME_DURATIONS_SECONDS):02d}.png')}'")
    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-fps_mode", "vfr", str(destination),
    ], cwd=destination.parent)


def _encode_bframes(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    rate = f"{spec.declared_nominal_rate[0]}/{spec.declared_nominal_rate[1]}"
    duration = spec.declared_frame_count / (spec.declared_nominal_rate[0] / spec.declared_nominal_rate[1])
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate={rate}:duration={duration:.6f}",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-bf", "3", "-g", "12", "-fps_mode", "cfr", str(destination),
    ], cwd=destination.parent)


def _encode_multistream(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate=25:duration=1.0",
        "-f", "lavfi", "-i", "smptebars=size=176x144:rate=25:duration=1.0",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=44100",
        "-map", "0:v", "-map", "1:v", "-map", "2:a", "-t", "1.0",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-fps_mode", "cfr", str(destination),
    ], cwd=destination.parent)


def _encode_single(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate=25:duration=0.2",
        "-frames:v", "1", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        str(destination),
    ], cwd=destination.parent)


_ENCODERS = {
    "cfr": _encode_cfr,
    "vfr": _encode_vfr,
    "bframes": _encode_bframes,
    "multistream": _encode_multistream,
    "short": _encode_cfr,
    "single": _encode_single,
}


def generate(destination: Path, name: str) -> GeneratedFixture:
    """Generate one named fixture inside ``destination`` and return its path."""
    if name in CORRUPT_FIXTURES:
        raise ValueError(f"{name} is a derived corrupt fixture; use generate_all")
    spec = SPECS[name]
    ffmpeg = require_ffmpeg()
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{name}.mp4"
    _ENCODERS[spec.kind](ffmpeg, path, spec)
    return GeneratedFixture(spec=spec, path=path)


def _encode_cfr_faststart(ffmpeg: str, destination: Path, spec: FixtureSpec) -> None:
    _run([
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size={spec.width}x{spec.height}:rate=25:duration=4.000000",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-fps_mode", "cfr", "-movflags", "+faststart", str(destination),
    ], cwd=destination.parent)


def _make_corrupt(destination: Path, name: str) -> GeneratedFixture:
    source = generate(destination, "cfr_25")
    if name == "corrupt_empty":
        path = destination / "corrupt_empty.mp4"
        path.write_bytes(b"")
        spec = FixtureSpec(name=name, kind="corrupt", width=0, height=0, declared_frame_count=0,
                           declared_nominal_rate=None, notes="zero-byte file")
        return GeneratedFixture(spec=spec, path=path)
    if name == "corrupt_truncated_faststart":
        # faststart puts the moov index first, so a byte truncation still
        # probes "successfully" while only part of the media decodes: the
        # silent-partial-success path the decoder must fail closed on.
        faststart = destination / "cfr_25_faststart.mp4"
        _encode_cfr_faststart(require_ffmpeg(), faststart, SPECS["cfr_25"])
        path = destination / "corrupt_truncated_faststart.mp4"
        payload = faststart.read_bytes()
        path.write_bytes(payload[: int(len(payload) * 0.6)])
        spec = FixtureSpec(name=name, kind="corrupt", width=160, height=120, declared_frame_count=100,
                           declared_nominal_rate=(25, 1),
                           notes="faststart moov-first MP4 truncated at 60%: probe succeeds, decode is partial")
        return GeneratedFixture(spec=spec, path=path)
    path = destination / "corrupt_truncated.mp4"
    payload = source.path.read_bytes()
    if len(payload) < 32:  # pragma: no cover - defensive
        raise AssertionError("generated fixture unexpectedly tiny")
    path.write_bytes(payload[: int(len(payload) * 0.6)])
    spec = FixtureSpec(name=name, kind="corrupt", width=0, height=0, declared_frame_count=0,
                       declared_nominal_rate=None,
                       notes="valid mdat/header prefix truncated at 60% of bytes")
    return GeneratedFixture(spec=spec, path=path)


def _write_fixture_manifest(destination: Path, fixtures: dict[str, GeneratedFixture]) -> Path:
    """Record the digest-bound provenance of the fixture set just generated.

    The manifest is produced by the same in-process generation operation that
    wrote the bytes, so consumers can bind declared locators to the actual
    generated fixture set.  The ``generation`` block is declarative: it names
    the generator module but is recorded as ``UNVERIFIED_DECLARATIVE`` and never
    grants trust on its own.
    """
    rows = []
    for name in sorted(fixtures):
        snapshot = snapshot_path(fixtures[name].path)
        rows.append(
            {
                "name": name,
                "file": fixtures[name].path.name,
                "byte_count": snapshot.byte_count,
                "digest": snapshot.digest,
            }
        )
    document = {
        "schema_version": FIXTURE_MANIFEST_SCHEMA_VERSION,
        "generation": {
            "module": FIXTURE_MANIFEST_GENERATOR_MODULE,
            "identity_status": "UNVERIFIED_DECLARATIVE",
        },
        "fixtures": rows,
    }
    document["fixture_set_digest"] = fixture_manifest_digest(document)
    path = destination / FIXTURE_MANIFEST_FILE
    import json

    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def generate_all(destination: Path) -> dict[str, GeneratedFixture]:
    """Generate every fixture (valid and corrupt) into one directory.

    A digest-bound fixture manifest is written alongside the media so that the
    media corpus loader can prove its declared locators point at this generated
    fixture set instead of an arbitrary file.
    """
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    fixtures = {name: generate(destination, name) for name in SPECS}
    for name in CORRUPT_FIXTURES:
        fixtures[name] = _make_corrupt(destination, name)
    _write_fixture_manifest(destination, fixtures)
    return fixtures


def discard(destination: Path) -> None:  # pragma: no cover - test helper
    if destination.is_dir():
        shutil.rmtree(destination, ignore_errors=True)
