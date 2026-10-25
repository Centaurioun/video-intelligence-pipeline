"""Measured decoder / presentation-PTS adapter tests (Gate-0 Objective B).

Every fact about a real fixture in this module is MEASURED from media generated
at test time. No media is committed. Presentation identity comes exclusively
from ffprobe ``pts``: no frame index is ever derived from ``seconds * nominal
FPS``, and DTS is never substituted for presentation PTS.

The synthetic-script tests exercise the fail-closed mapping rules with a fake
``ffprobe`` written into ``tmp_path``; they do not need host media tools.
"""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import pytest

from gate0.adapters.decoder import DecodedFrame
from gate0.inventory import RevisionRef
from gate0.media.decode import DecodeFailure, FfprobeFrameDecoder, FrameSequence, decode_frames
from gate0.media.proc import run_bounded
from gate0.stages.extract import extract
from gate0.temporal import Window, build_windows, sample_targets, target_conservation
from tests.gate0.media.generated_media import generate_all, tool_available

_TOOLS_AVAILABLE = tool_available("ffmpeg") and tool_available("ffprobe")
requires_real_media = pytest.mark.skipif(not _TOOLS_AVAILABLE, reason="ffmpeg/ffprobe unavailable")

_SHA256 = re.compile(r"^[0-9a-f]{64}$", re.ASCII)
_FRAME_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,127}$", re.ASCII)

_VFR_EXPECTED_PTS = [0, 512, 1536, 3072, 3584, 6144, 7168, 7680, 9216, 10240, 10752]


@pytest.fixture(scope="session")
def fixtures(tmp_path_factory: pytest.TempPathFactory):
    if not _TOOLS_AVAILABLE:
        pytest.skip("ffmpeg/ffprobe unavailable")
    return generate_all(tmp_path_factory.mktemp("wave2_decoder_media"))


def _revision(fixtures, name: str, stream_index: int | None = None) -> RevisionRef:
    fixture = fixtures[name]
    selected = fixture.spec.video_stream_index if stream_index is None else stream_index
    return RevisionRef(f"rev_{name}", f"content_{name}", str(fixture.path), selected, "config")


def _digest_pixels(sequence: FrameSequence) -> str:
    digest = hashlib.sha256()
    for frame in sequence.frames:
        assert frame.pixels is not None
        digest.update(frame.pixels)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# cfr / vfr / b-frame measured fixtures
# ---------------------------------------------------------------------------


@requires_real_media
def test_cfr_25_measured_pts_time_base_and_frame_identity(fixtures):
    fixture = fixtures["cfr_25"]
    revision = _revision(fixtures, "cfr_25")
    sequence = decode_frames(revision)

    assert isinstance(sequence, FrameSequence)
    assert sequence.stream_index == 0
    assert sequence.frame_count == len(sequence.frames) == 100
    assert sequence.time_base == (1, 12800)
    assert sequence.duration_ms == 4000
    assert sequence.source_path == str(fixture.path)
    assert sequence.source_digest == hashlib.sha256(fixture.path.read_bytes()).hexdigest()
    assert _SHA256.match(sequence.raw_frames_digest)
    assert sequence.pix_fmt is None

    pts = [frame.raw_pts_ticks for frame in sequence.frames]
    assert pts == list(range(0, 51200, 512))
    assert pts[0] == 0
    assert pts[-1] == 50688
    assert all(frame.time_base_num == 1 and frame.time_base_den == 12800 for frame in sequence.frames)
    # Frame-level pkt_dts is not DTS evidence (see bframes test): it is never
    # promoted into DecodedFrame.dts_ticks.
    assert all(frame.dts_ticks is None for frame in sequence.frames)
    assert all(frame.decoder_ordinal == ordinal for ordinal, frame in enumerate(sequence.frames))
    assert all(frame.presentation_order == frame.decoder_ordinal for frame in sequence.frames)

    ids = [frame.selected_frame_id for frame in sequence.frames]
    assert len(set(ids)) == 100
    assert all(_FRAME_ID.match(frame_id) for frame_id in ids)
    assert ids[0] == "0_0_000000"
    assert all(frame.source_frame_identity == frame.selected_frame_id for frame in sequence.frames)
    assert all(frame.frame_index is None for frame in sequence.frames)
    assert all(frame.status == "DECODED" for frame in sequence.frames)
    assert all(pts[index] < pts[index + 1] for index in range(len(pts) - 1))


@requires_real_media
def test_cfr_30_measured_time_base_and_spacing(fixtures):
    sequence = decode_frames(_revision(fixtures, "cfr_30"))
    assert sequence.frame_count == 120
    assert sequence.time_base == (1, 15360)
    assert sequence.duration_ms == 4000
    pts = [frame.raw_pts_ticks for frame in sequence.frames]
    assert pts == list(range(0, 120 * 512, 512))
    assert all(frame.presentation_order == frame.decoder_ordinal for frame in sequence.frames)


@requires_real_media
def test_vfr_concat_preserves_measured_nonuniform_pts(fixtures):
    sequence = decode_frames(_revision(fixtures, "vfr_concat"))
    pts = [frame.raw_pts_ticks for frame in sequence.frames]
    assert sequence.frame_count == 11
    assert sequence.time_base == (1, 12800)
    assert sequence.duration_ms == 880
    assert pts == _VFR_EXPECTED_PTS

    steps = {pts[index + 1] - pts[index] for index in range(len(pts) - 1)}
    assert len(steps) > 1, "measured VFR timestamps must not be uniform"

    # A "seconds x nominal 25 FPS" frame-index model disagrees with the measured
    # presentation sequence, so it can never be used as an index.
    nominal_indices = [round(Fraction(tick, 12800) * 25) for tick in pts]
    decoder_ordinals = [frame.decoder_ordinal for frame in sequence.frames]
    assert nominal_indices != decoder_ordinals
    assert nominal_indices[2] == 3 and decoder_ordinals[2] == 2
    assert max(nominal_indices) == 21
    assert max(decoder_ordinals) == 10


@requires_real_media
def test_bframes_selects_pts_and_preserves_reordering_evidence(fixtures):
    fixture = fixtures["bframes"]
    sequence = decode_frames(_revision(fixtures, "bframes"))

    pts = [frame.raw_pts_ticks for frame in sequence.frames]
    assert sequence.frame_count == 100
    assert pts[0] == 0
    assert all(pts[index] < pts[index + 1] for index in range(len(pts) - 1))
    assert all(frame.presentation_order == frame.decoder_ordinal for frame in sequence.frames)
    # ffprobe 9.x frame-level pkt_dts is a copy of pts for most frames and
    # absent on EOF-flushed frames; it is NOT the packet DTS. Real DTS only
    # exists in `-show_packets packet=dts`, which this adapter deliberately
    # does not consume, so every frame must carry dts_ticks=None.
    assert all(frame.dts_ticks is None for frame in sequence.frames)

    # Independent packet probe: the container really stores reordered packets
    # (pts is not monotonic while dts is), while the decoded frame stream above
    # stays presentation ordered. Selection never uses these DTS values.
    packets = run_bounded((
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
        "-show_entries", "packet=pts,dts", "-print_format", "json", str(fixture.path),
    ))
    assert packets.exit_code == 0
    rows = json.loads(packets.stdout_text)["packets"]
    packet_pts = [row["pts"] for row in rows]
    packet_dts = [row["dts"] for row in rows]
    assert packet_pts != sorted(packet_pts)
    assert packet_dts == sorted(packet_dts)


# ---------------------------------------------------------------------------
# Explicit stream selection
# ---------------------------------------------------------------------------


@requires_real_media
def test_multi_stream_selects_declared_video_stream_only(fixtures):
    revision = _revision(fixtures, "multi_stream", stream_index=1)
    sequence = decode_frames(revision)
    assert sequence.stream_index == 1
    assert sequence.frame_count == 25
    assert sequence.time_base == (1, 12800)
    assert [frame.raw_pts_ticks for frame in sequence.frames] == list(range(0, 25 * 512, 512))
    assert all(frame.selected_frame_id.startswith("1_") for frame in sequence.frames)

    decoder = FfprobeFrameDecoder(sequence)
    delivered = list(decoder.iter_frames(revision, 1))
    assert len(delivered) == 25
    assert all(delivered[index] is sequence.frames[index] for index in range(25))


@requires_real_media
def test_multi_stream_audio_stream_is_not_eligible(fixtures):
    revision = _revision(fixtures, "multi_stream", stream_index=2)
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision)
    assert excinfo.value.reason == "SELECTED_STREAM_NOT_ELIGIBLE"


@requires_real_media
def test_decoder_rejects_mismatched_stream_index(fixtures):
    revision = _revision(fixtures, "multi_stream", stream_index=1)
    sequence = decode_frames(revision)
    decoder = FfprobeFrameDecoder(sequence)
    other_revision = _revision(fixtures, "multi_stream", stream_index=0)
    with pytest.raises(ValueError, match="SELECTED_STREAM_MISMATCH"):
        list(decoder.iter_frames(revision, 0))
    with pytest.raises(ValueError, match="SELECTED_STREAM_MISMATCH"):
        list(decoder.iter_frames(other_revision, 1))


# ---------------------------------------------------------------------------
# Plug-in compatibility with the frozen temporal / extract infrastructure
# ---------------------------------------------------------------------------


@requires_real_media
def test_short_fixture_plugs_into_existing_temporal_sampler(fixtures):
    revision = _revision(fixtures, "short")
    sequence = decode_frames(revision)
    assert sequence.frame_count == 5

    decoder = FfprobeFrameDecoder(sequence)
    rows = sample_targets(revision, decoder.iter_frames(revision, revision.selected_stream_index), window_count=1)
    assert len(rows) == 8
    assert target_conservation(rows)
    # The 4-second window only has measured coverage at t=0; every other target
    # in [0.5s, 3.5s] misses the 0.2s source.
    assert [row.tick for row in rows if row.coverage_status == "SUCCEEDED"] == [0]
    failed = [row for row in rows if row.coverage_status == "FAILED"]
    assert len(failed) == 7
    assert all(row.pts_status == "NO_COVERAGE" for row in failed)


@requires_real_media
def test_single_frame_fixture_yields_one_frame(fixtures):
    sequence = decode_frames(_revision(fixtures, "single_frame"))
    assert sequence.frame_count == 1
    assert sequence.frames[0].raw_pts_ticks == 0
    assert sequence.frames[0].decoder_ordinal == 0
    assert sequence.frames[0].presentation_order == 0
    assert sequence.frames[0].selected_frame_id == "0_0_000000"


@requires_real_media
def test_extract_stage_consumes_measured_sequence_without_changes(fixtures):
    revision = _revision(fixtures, "cfr_25")
    sequence = decode_frames(revision)
    rows = extract(revision, FfprobeFrameDecoder(sequence), window_count=1)

    assert len(rows) == 8
    assert build_windows(1) == (Window(0, 0, 4),)
    assert all(row.coverage_status == "SUCCEEDED" for row in rows)
    assert all(row.mapping_ref for row in rows)
    assert all(row.normalized_pts is not None for row in rows)
    assert all(row.window_id == f"{revision.revision_id}_window_0" for row in rows)
    assert all(row.normalized_pts.numerator < 4 * row.normalized_pts.denominator for row in rows)
    assert target_conservation(rows)

    selected = [row.selected_frame_id for row in rows]
    assert len(set(selected)) == 8
    assert selected[0] == "0_0_000000"


# ---------------------------------------------------------------------------
# Immutability / digest binding
# ---------------------------------------------------------------------------


@requires_real_media
def test_source_is_immutable_and_optional_expected_digest_is_enforced(fixtures):
    fixture = fixtures["cfr_25"]
    before_bytes = fixture.path.read_bytes()
    before_stat = fixture.path.stat()

    sequence = decode_frames(_revision(fixtures, "cfr_25"), decode_pixels=True)

    after_stat = fixture.path.stat()
    assert fixture.path.read_bytes() == before_bytes
    assert after_stat.st_mtime_ns == before_stat.st_mtime_ns
    assert after_stat.st_size == before_stat.st_size == len(before_bytes)

    digest = hashlib.sha256(before_bytes).hexdigest()
    assert sequence.source_digest == digest
    assert decode_frames(_revision(fixtures, "cfr_25"), expected_source_digest=digest).source_digest == digest
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(_revision(fixtures, "cfr_25"), expected_source_digest="0" * 64)
    assert excinfo.value.reason == "SOURCE_MUTATED"


@requires_real_media
def test_sequence_identity_is_digest_bound_and_stable(fixtures):
    revision = _revision(fixtures, "cfr_25")
    first = decode_frames(revision)
    second = decode_frames(revision)

    assert isinstance(first.frames, tuple)
    assert first.tool.role == "ffprobe"
    assert os.path.isabs(first.tool.executable)
    assert first.tool.version.startswith("ffprobe version")
    assert first.tool.to_dict()["role"] == "ffprobe"
    assert _SHA256.match(first.tool.identity_digest)
    assert first.tool.identity_digest == second.tool.identity_digest
    assert first.raw_frames_digest == second.raw_frames_digest
    assert first.source_digest == second.source_digest
    with pytest.raises(FrozenInstanceError):
        first.frame_count = 1  # type: ignore[misc]


@requires_real_media
def test_decode_pixels_produces_rgb24_and_is_deterministic(fixtures):
    revision = _revision(fixtures, "cfr_25")
    first = decode_frames(revision, decode_pixels=True)
    second = decode_frames(revision, decode_pixels=True)

    assert first.pix_fmt == "rgb24"
    assert first.frame_count == 100
    frame_bytes = 160 * 120 * 3
    assert all(frame.pixels is not None and len(frame.pixels) == frame_bytes for frame in first.frames)
    assert sum(len(frame.pixels) for frame in first.frames) == 100 * frame_bytes
    assert any(any(frame.pixels) for frame in first.frames)
    assert len({hashlib.sha256(frame.pixels).hexdigest() for frame in first.frames[:3]}) == 3
    assert _digest_pixels(first) == _digest_pixels(second)

    plain = decode_frames(revision)
    assert plain.pix_fmt is None
    assert all(frame.pixels is None for frame in plain.frames)
    assert [frame.raw_pts_ticks for frame in first.frames] == [frame.raw_pts_ticks for frame in plain.frames]


@requires_real_media
def test_corrupt_fixtures_fail_closed(fixtures):
    with pytest.raises(DecodeFailure) as empty:
        decode_frames(_revision(fixtures, "corrupt_empty"))
    assert empty.value.reason == "SOURCE_UNREADABLE"

    with pytest.raises(DecodeFailure) as truncated:
        decode_frames(_revision(fixtures, "corrupt_truncated"))
    assert truncated.value.reason == "PROBE_TOOL_FAILED"
    assert "moov" in truncated.value.detail


@requires_real_media
def test_truncated_faststart_silent_partial_decode_fails_closed(fixtures):
    # moov-first MP4 truncated at 60%: ffprobe exits 0, JSON is valid, and the
    # container still claims nb_frames=100 while only ~63 frames decode. The
    # adapter must fail closed instead of reporting a plausible partial
    # sequence. Corruption markers ("Invalid NAL unit size", "partial file")
    # are checked before the nb_frames/count comparison, so the stable reason
    # for this fixture is PARTIAL_STREAM_EVIDENCE; the declared-count branch
    # (INCOMPLETE_STREAM_EVIDENCE) is covered by a fake-tool test below.
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(_revision(fixtures, "corrupt_truncated_faststart"))
    assert excinfo.value.reason == "PARTIAL_STREAM_EVIDENCE"
    assert excinfo.value.reason in {"PARTIAL_STREAM_EVIDENCE", "INCOMPLETE_STREAM_EVIDENCE"}
    assert "partial file" in excinfo.value.detail or "invalid nal" in excinfo.value.detail


# ---------------------------------------------------------------------------
# Fake-tool fail-closed mapping rules (no host media tools required)
# ---------------------------------------------------------------------------


def _video_stream(**overrides):
    row = {
        "index": 0, "codec_type": "video", "time_base": "1/12800",
        "width": 160, "height": 120, "duration": "0.080000",
    }
    row.update(overrides)
    return row


def _frame(**overrides):
    row = {"media_type": "video", "stream_index": 0, "pts": 0, "pkt_dts": 0}
    row.update(overrides)
    return row


def _streams(*rows):
    return {"streams": list(rows)}


def _frames(*rows):
    return {"frames": list(rows)}


def _write_fake_ffprobe(path: Path, *, streams, frames, frames_mode: str = "json") -> str:
    """Write a fake ffprobe that also models ``-select_streams`` semantics.

    ``v:<n>`` returns only the n-th *video* stream row (the correct selector
    this adapter must use), while a bare absolute index returns that absolute
    row (the hazard: on an audio-first container it returns the audio row).
    """

    streams_text = json.dumps(streams)
    rows = streams["streams"]
    selector_payloads: dict[str, str] = {"": streams_text}
    video_rows = [row for row in rows if row.get("codec_type") == "video"]
    for position, row in enumerate(video_rows):
        selector_payloads[f"v:{position}"] = json.dumps({"streams": [row]})
    for index, row in enumerate(rows):
        selector_payloads[str(index)] = json.dumps({"streams": [row]})

    case_lines = ['case "$selector" in']
    for selector, payload in selector_payloads.items():
        if selector == "":
            continue
        case_lines.append(f"  '{selector}') printf '%s' '{payload}' ;;")
    case_lines.append(
        "  *) printf 'unexpected -select_streams %s\\n' \"$selector\" >&2; exit 2 ;;"
    )
    case_lines.append("esac")
    streams_action = "\n".join(case_lines)

    frames_text = json.dumps(frames)
    if frames_mode == "json":
        frames_action = f"printf '%s' '{frames_text}'"
    elif frames_mode == "exit_1":
        frames_action = "printf 'moov atom not found\\n' >&2; exit 1"
    elif frames_mode == "garbage":
        frames_action = "printf 'this is not json'"
    elif frames_mode == "no_frames_key":
        frames_action = "printf '%s' '{\"streams\": []}'"
    elif frames_mode == "partial":
        frames_action = f"printf '%s' '{frames_text}'; printf 'stream 0: partial file\\n' >&2"
    else:  # pragma: no cover - test authoring guard
        raise AssertionError(f"unknown frames_mode {frames_mode!r}")

    script = (
        "#!/bin/sh\n"
        "selector=''\n"
        "previous=''\n"
        "show_streams=0\n"
        "show_frames=0\n"
        'for arg in "$@"; do\n'
        "  if [ \"$previous\" = '-select_streams' ]; then selector=\"$arg\"; fi\n"
        '  case "$arg" in\n'
        "    -version)\n"
        "      printf '%s\\n' 'ffprobe version 9.0.2-fake' 'configuration: --enable-fake'\n"
        "      exit 0\n"
        "      ;;\n"
        "    -show_streams) show_streams=1 ;;\n"
        "    -show_frames) show_frames=1 ;;\n"
        "  esac\n"
        '  previous="$arg"\n'
        "done\n"
        'if [ "$show_frames" = 1 ]; then\n'
        f"  {frames_action}\n"
        "  exit 0\n"
        "fi\n"
        'if [ "$show_streams" = 1 ]; then\n'
        "  if [ \"$selector\" = '' ]; then\n"
        f"    printf '%s' '{streams_text}'\n"
        "  else\n"
        f"{streams_action}\n"
        "  fi\n"
        "  exit 0\n"
        "fi\n"
        'printf \'unexpected fake ffprobe invocation: %s\\n\' "$*" >&2\n'
        "exit 2\n"
    )
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)
    return str(path)


def _fake_media(tmp_path: Path, *, streams, frames, frames_mode: str = "json", selected_index: int = 0):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"fake-media-payload" * 8)
    script = _write_fake_ffprobe(tmp_path / "fake_ffprobe.sh", streams=streams, frames=frames, frames_mode=frames_mode)
    revision = RevisionRef("rev_fake", "content_fake", str(source), selected_index, "config")
    return revision, script


@pytest.mark.parametrize("pts_state", ["missing", "null"])
def test_missing_or_null_presentation_timestamp_is_rejected(tmp_path: Path, pts_state: str):
    first = _frame()
    if pts_state == "missing":
        first.pop("pts")
    else:
        first["pts"] = None
    revision, probe = _fake_media(tmp_path, streams=_streams(_video_stream()), frames=_frames(first, _frame(pts=512)))
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "MISSING_PRESENTATION_TIMESTAMP"


def test_duplicate_presentation_timestamps_require_explicit_tie_opt_in(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path, streams=_streams(_video_stream()), frames=_frames(_frame(pts=0), _frame(pts=0)),
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "DUPLICATE_PRESENTATION_EVIDENCE"

    sequence = decode_frames(revision, ffprobe_path=probe, allow_equal_pts_ties=True)
    assert sequence.frame_count == 2
    ids = [frame.selected_frame_id for frame in sequence.frames]
    assert ids == ["0_0_000000", "0_0_000001"]
    assert len(set(ids)) == 2
    assert [frame.raw_pts_ticks for frame in sequence.frames] == [0, 0]
    assert [frame.presentation_order for frame in sequence.frames] == [0, 1]
    assert [frame.decoder_ordinal for frame in sequence.frames] == [0, 1]


def test_best_effort_timestamp_is_never_substituted_for_pts(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream()),
        frames=_frames(_frame(pts=100, best_effort_timestamp=9999, pkt_dts=77)),
    )
    sequence = decode_frames(revision, ffprobe_path=probe)
    frame = sequence.frames[0]
    assert frame.raw_pts_ticks == 100
    # Neither best_effort_timestamp nor frame-level pkt_dts becomes identity or
    # DTS evidence: pkt_dts is a pts copy in ffprobe 9.x, so dts_ticks is None.
    assert frame.dts_ticks is None
    assert frame.selected_frame_id == "0_100_000000"


def test_empty_frame_list_fails_closed(tmp_path: Path):
    revision, probe = _fake_media(tmp_path, streams=_streams(_video_stream()), frames=_frames())
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "NO_FRAMES"


def test_non_video_selected_stream_is_rejected(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream(codec_type="audio", time_base="1/44100")),
        frames=_frames(_frame()),
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "SELECTED_STREAM_NOT_ELIGIBLE"


@pytest.mark.parametrize("time_base", ["0/12800", "1/0", "not-a-rational", "1/12800x", ""])
def test_invalid_time_base_is_rejected(tmp_path: Path, time_base: str):
    revision, probe = _fake_media(
        tmp_path, streams=_streams(_video_stream(time_base=time_base)), frames=_frames(_frame()),
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "TIME_BASE_INVALID"


def test_frame_rows_from_another_stream_are_rejected(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path, streams=_streams(_video_stream()), frames=_frames(_frame(stream_index=1)),
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "WRONG_STREAM"


@pytest.mark.parametrize("frames_mode", ["garbage", "no_frames_key"])
def test_malformed_frames_output_is_rejected(tmp_path: Path, frames_mode: str):
    revision, probe = _fake_media(
        tmp_path, streams=_streams(_video_stream()), frames=_frames(_frame()), frames_mode=frames_mode,
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "PROBE_OUTPUT_MALFORMED"


def test_probe_tool_failure_is_rejected(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path, streams=_streams(_video_stream()), frames=_frames(_frame()), frames_mode="exit_1",
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "PROBE_TOOL_FAILED"


def test_declared_frame_count_disagreement_fails_closed(tmp_path: Path):
    # A faststart/truncated stream can probe successfully while only part of
    # the declared frames decode. nb_frames is never a measurement substitute,
    # but a mismatch is decisive evidence of an incomplete stream.
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream(nb_frames="100")),
        frames=_frames(_frame(pts=0), _frame(pts=512)),
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "INCOMPLETE_STREAM_EVIDENCE"
    assert "100" in excinfo.value.detail


def test_matching_declared_frame_count_is_accepted(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream(nb_frames="2")),
        frames=_frames(_frame(pts=0), _frame(pts=512)),
    )
    sequence = decode_frames(revision, ffprobe_path=probe)
    assert sequence.frame_count == 2


def test_non_numeric_declared_frame_count_is_unknown_not_a_failure(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream(nb_frames="N/A")),
        frames=_frames(_frame(pts=0), _frame(pts=512)),
    )
    sequence = decode_frames(revision, ffprobe_path=probe)
    assert sequence.frame_count == 2


def test_partial_stream_stderr_markers_fail_closed(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream()),
        frames=_frames(_frame(pts=0)),
        frames_mode="partial",
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "PARTIAL_STREAM_EVIDENCE"
    assert "partial file" in excinfo.value.detail


def test_audio_first_container_uses_video_ordinal_not_bare_index(tmp_path: Path):
    # The verified hazard: a bare `-select_streams 0` on a container whose
    # first stream is audio silently returns audio. This adapter must discover
    # the video ordinal (0 here, for absolute stream 1) and select `v:0`.
    rows = [
        _video_stream(index=0, codec_type="audio", time_base="1/44100"),
        _video_stream(index=1),
    ]
    frames = _frames(_frame(stream_index=1, pts=0), _frame(stream_index=1, pts=512))
    revision, probe = _fake_media(
        tmp_path, streams=_streams(*rows), frames=frames, selected_index=1,
    )

    sequence = decode_frames(revision, ffprobe_path=probe)
    assert sequence.stream_index == 1
    assert [frame.raw_pts_ticks for frame in sequence.frames] == [0, 512]
    assert all(frame.selected_frame_id.startswith("1_") for frame in sequence.frames)

    # Prove the hazard in the fake: bare absolute index 0 yields the audio row.
    hazard = run_bounded((
        probe, "-v", "error", "-print_format", "json", "-show_streams",
        "-select_streams", "0", revision.locator,
    ))
    hazard_rows = json.loads(hazard.stdout_text)["streams"]
    assert [row["codec_type"] for row in hazard_rows] == ["audio"]


def test_selected_stream_missing_from_discovery_is_not_eligible(tmp_path: Path):
    revision, probe = _fake_media(
        tmp_path,
        streams=_streams(_video_stream(index=0)),
        frames=_frames(_frame()),
        selected_index=3,
    )
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe)
    assert excinfo.value.reason == "SELECTED_STREAM_NOT_ELIGIBLE"


def test_unreadable_sources_fail_closed(tmp_path: Path):
    missing = RevisionRef("rev_missing", "content", str(tmp_path / "does_not_exist.mp4"), 0, "config")
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(missing)
    assert excinfo.value.reason == "SOURCE_UNREADABLE"

    directory = RevisionRef("rev_dir", "content", str(tmp_path), 0, "config")
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(directory)
    assert excinfo.value.reason == "SOURCE_UNREADABLE"


def test_pixel_decode_without_measured_geometry_fails_closed(tmp_path: Path):
    stream = _video_stream()
    stream.pop("width")
    stream.pop("height")
    revision, probe = _fake_media(tmp_path, streams=_streams(stream), frames=_frames(_frame()))
    with pytest.raises(DecodeFailure) as excinfo:
        decode_frames(revision, ffprobe_path=probe, ffmpeg_path=sys.executable, decode_pixels=True)
    assert excinfo.value.reason == "GEOMETRY_UNMEASURED"


def test_decode_failure_is_a_value_error_with_stable_reason():
    failure = DecodeFailure("SOME_STABLE_REASON", "human-readable detail")
    assert isinstance(failure, ValueError)
    assert failure.reason == "SOME_STABLE_REASON"
    assert failure.detail == "human-readable detail"
    assert "SOME_STABLE_REASON" in str(failure)
