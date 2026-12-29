"""Unit and memory-regression tests for incremental FFprobe stream parsing.

Covers legacy ``frames``/``packets`` and FFprobe 9 ``packets_and_frames``,
duplicate PTS tick multiplicity, malformed/truncated JSON, layout conflicts,
real-child pipe streaming with temp cleanup, ``v2_compact_pts`` reader parity,
and a 200,000-frame ``tracemalloc`` memory regression check via the ``runner``
seam.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tracemalloc
from pathlib import Path
from subprocess import CompletedProcess

import pytest

from vip_fvs._ffprobe_stream_parser import FfprobeStreamParseError, FfprobeStreamParser
from vip_fvs.ffprobe_frame_rows import (
    COMPACT_PTS_SCHEMA_VERSION,
    FfprobePayloadShapeError,
    extracted_frame_pts_ticks,
    extracted_packet_pts_ticks,
    normalized_frame_rows,
    normalized_packet_rows,
)
from vip_fvs.real_preview_verifier import _evidence_facts
from vip_fvs.real_source_probe import (
    MeasuredProbeRefusal,
    RealSourceProbeBinding,
    probe_real_source,
)
from vip_fvs.real_source_service import _frame_presentation_pts, _observed_pts


def _feed_in_chunks(raw: bytes, chunk_size: int) -> dict[str, object]:
    parser = FfprobeStreamParser()
    for offset in range(0, len(raw), chunk_size):
        parser.feed(raw[offset:offset + chunk_size])
    return parser.finish()


@pytest.mark.parametrize("chunk_size", [1, 7, 64, 4096])
def test_incremental_parser_handles_legacy_and_merged_layouts(chunk_size: int) -> None:
    legacy_payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "format": {"format_name": "mp4", "tags": {"title": "cafe\u00e9-\"quoted\"-{}"}},
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": "0", "pts": "999"},
            {"stream_index": 0, "pts": 40, "pkt_pts": 999},
            {"stream_index": 0, "pkt_pts": "40"},
            {"stream_index": 1, "best_effort_timestamp": 777},
        ],
        "packets": [
            {"stream_index": 0, "pts": 0},
            {"stream_index": 0, "pts": "80"},
        ],
    }
    compact_legacy = _feed_in_chunks(json.dumps(legacy_payload).encode("utf-8"), chunk_size)
    assert compact_legacy["schema_version"] == COMPACT_PTS_SCHEMA_VERSION
    assert compact_legacy["frame_pts_ticks"] == {"0": [0, 40, 40], "1": [777]}
    assert compact_legacy["packet_pts_ticks"] == {"0": [0, 80]}
    assert compact_legacy["format"] == legacy_payload["format"]

    merged_payload = {
        "streams": legacy_payload["streams"],
        "packets_and_frames": [
            {"type": "packet", "stream_index": 0, "pts": 0},
            {"type": "frame", "stream_index": 0, "best_effort_timestamp": "0"},
            {"type": "frame", "stream_index": 0, "pts": 40},
            {"type": "frame", "stream_index": 0, "pkt_pts": "40"},
            {"type": "frame", "stream_index": 1, "best_effort_timestamp": 777},
            {"type": "packet", "stream_index": 0, "pts": "80"},
        ],
    }
    compact_merged = _feed_in_chunks(json.dumps(merged_payload).encode("utf-8"), chunk_size)
    assert compact_merged["frame_pts_ticks"] == {"0": [0, 40, 40], "1": [777]}
    assert compact_merged["packet_pts_ticks"] == {"0": [0, 80]}


@pytest.mark.parametrize(
    "raw_bytes",
    [
        b"",
        b"[]",
        b'{"streams": [}',
        b'{"streams": [],}',
        b'{"frames": [{"stream_index": 0, "pts": 1},]}',
        b'{"streams": []} trailing',
        b'{"streams": [{"index": 0}',
        b"\xff\xfe",
    ],
)
def test_incremental_parser_rejects_malformed_or_truncated_json(raw_bytes: bytes) -> None:
    with pytest.raises(FfprobeStreamParseError):
        _feed_in_chunks(raw_bytes, 5)


@pytest.mark.parametrize(
    "payload",
    [
        {"frames": {}},
        {"frames": [123]},
        {"packets_and_frames": [{"type": "side_data", "stream_index": 0, "pts": 1}]},
        {
            "frames": [{"stream_index": 0, "pts": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "pts": 41}],
        },
        {
            "packets": [{"stream_index": 0, "pts": 80}],
            "packets_and_frames": [{"type": "packet", "stream_index": 0, "pts": 81}],
        },
    ],
)
def test_incremental_parser_refuses_shape_and_layout_conflicts(payload: dict[str, object]) -> None:
    with pytest.raises(FfprobePayloadShapeError):
        _feed_in_chunks(json.dumps(payload).encode("utf-8"), 13)


def test_compact_pts_readers_match_legacy_and_refuse_conflicts(tmp_path: Path) -> None:
    compact = {
        "schema_version": COMPACT_PTS_SCHEMA_VERSION,
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frame_pts_ticks": {"0": [100, 40, 40, 80], "1": [500]},
        "packet_pts_ticks": {"0": [40, 120]},
    }
    assert extracted_frame_pts_ticks(compact, 0) == (100, 40, 40, 80)
    assert extracted_packet_pts_ticks(compact, 0) == (40, 120)
    assert len(normalized_frame_rows(compact)) == 5
    assert len(normalized_packet_rows(compact)) == 2

    binding = RealSourceProbeBinding(
        source_path=tmp_path / "src.mp4",
        source_revision_id="rev-compact",
        source_sha256="a" * 64,
        source_byte_count=10,
        selected_stream_index=0,
        timebase_num=1,
        timebase_den=1000,
        ffprobe_json=compact,
        probe_digest="b" * 64,
        probe_artifact_ref=str(tmp_path / "probe-canonical.json"),
        raw_probe_artifact_ref=str(tmp_path / "probe-raw.json"),
        canonical_probe_artifact_ref=str(tmp_path / "probe-canonical.json"),
        policy_identity="policy-compact",
    )
    assert _frame_presentation_pts(binding) == (40, 40, 80, 100)
    assert _observed_pts(binding) == (40, 80, 100, 120)

    raw_canonical = (json.dumps(compact, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    canonical_path = tmp_path / "probe-canonical.json"
    canonical_path.write_bytes(raw_canonical)
    _, verified_pts = _evidence_facts(
        canonical_path, hashlib.sha256(raw_canonical).hexdigest(), selected_stream=0,
    )
    assert verified_pts == (40, 40, 40, 80, 100, 120)

    conflicting = {
        **compact,
        "frames": [{"stream_index": 0, "best_effort_timestamp": 999}],
    }
    with pytest.raises(FfprobePayloadShapeError, match="COMPACT_CONFLICT"):
        extracted_frame_pts_ticks(conflicting, 0)

    bad_version = {**compact, "schema_version": "v99_unknown"}
    with pytest.raises(FfprobePayloadShapeError, match="UNSUPPORTED_SCHEMA_VERSION"):
        extracted_frame_pts_ticks(bad_version, 0)


class _SyntheticFfprobeStream(io.RawIOBase):
    """Streaming generator emitting a large FFprobe JSON payload in small chunks."""

    def __init__(self, frame_count: int) -> None:
        self._iter = self._chunks(frame_count)
        self._buf = bytearray()

    @staticmethod
    def _chunks(frame_count: int):
        yield b'{"streams":[{"index":0,"codec_type":"video","time_base":"1/60000"}],"format":{"format_name":"mp4"},"frames":['
        batch: list[str] = []
        for idx in range(frame_count):
            pts = (idx // 2) * 1001 if idx < 4 else idx * 1001
            prefix = "" if idx == 0 else ","
            batch.append(
                f'{prefix}{{"media_type":"video","stream_index":0,'
                f'"best_effort_timestamp":{pts},"pkt_size":"14200","pict_type":"P"}}'
            )
            if len(batch) >= 256:
                yield "".join(batch).encode("utf-8")
                batch.clear()
        if batch:
            yield "".join(batch).encode("utf-8")
        yield b'],"packets":[]}'

    def readable(self) -> bool:
        return True

    def read(self, size: int = -1) -> bytes:
        target = 65536 if size < 0 else size
        while len(self._buf) < target:
            try:
                self._buf.extend(next(self._iter))
            except StopIteration:
                break
        out = bytes(self._buf[:target])
        del self._buf[:target]
        return out


def test_probe_200k_frames_stays_bounded_in_python_heap(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "long-4k60.mp4"
    source.write_bytes(b"synthetic-4k60-header")
    run_dir = tmp_path / "run"

    def streaming_runner(argv, **kwargs):
        return CompletedProcess(argv, 0, stdout=_SyntheticFfprobeStream(200_000), stderr=b"")

    tracemalloc.start()
    try:
        binding = probe_real_source(
            source,
            executable=tmp_path / "ffprobe",
            source_revision_id="rev-200k",
            policy_identity="policy-200k",
            run_dir=run_dir,
            runner=streaming_runner,
        )
        _, probe_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    raw_size = Path(binding.raw_probe_artifact_ref).stat().st_size
    canonical_size = Path(binding.canonical_probe_artifact_ref).stat().st_size
    assert probe_peak < 64 * 1024 * 1024, f"tracemalloc peak too high: {probe_peak}"
    assert canonical_size * 10 < raw_size
    assert binding.ffprobe_json["schema_version"] == COMPACT_PTS_SCHEMA_VERSION
    assert len(binding.ffprobe_json["frame_pts_ticks"]["0"]) == 200_000

    tracemalloc.start()
    try:
        ticks = _frame_presentation_pts(binding)
        _, temporal_peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert len(ticks) == 200_000
    assert ticks[:4] == (0, 0, 1001, 1001)
    assert temporal_peak < 10 * 1024 * 1024, f"temporal peak too high: {temporal_peak}"


@pytest.mark.skipif(os.name != "posix", reason="real child pipe test requires POSIX")
def test_real_child_pipe_streams_raw_and_cleans_up_on_error(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "pipe-source.mp4"
    source.write_bytes(b"pipe-source-bytes")

    good_ffprobe = tmp_path / "fake-ffprobe"
    good_ffprobe.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "payload = {\n"
        "    'streams': [{'index': 0, 'codec_type': 'video', 'time_base': '1/1000'}],\n"
        "    'packets_and_frames': [\n"
        "        {'type': 'frame', 'stream_index': 0, 'best_effort_timestamp': 40},\n"
        "        {'type': 'frame', 'stream_index': 0, 'best_effort_timestamp': 40},\n"
        "        {'type': 'packet', 'stream_index': 0, 'pts': 80},\n"
        "    ],\n"
        "}\n"
        "sys.stdout.write(json.dumps(payload))\n",
        encoding="utf-8",
    )
    good_ffprobe.chmod(0o700)

    binding = probe_real_source(
        source,
        executable=good_ffprobe,
        timeout_seconds=10.0,
        source_revision_id="rev-pipe",
        policy_identity="policy-pipe",
        run_dir=tmp_path / "run",
    )
    assert binding.ffprobe_json["frame_pts_ticks"] == {"0": [40, 40]}
    assert binding.ffprobe_json["packet_pts_ticks"] == {"0": [80]}
    raw_disk = json.loads(Path(binding.raw_probe_artifact_ref).read_text(encoding="utf-8"))
    assert len(raw_disk["packets_and_frames"]) == 3

    bad_ffprobe = tmp_path / "bad-ffprobe"
    bad_ffprobe.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "sys.stdout.write('{\"streams\":[')\n",
        encoding="utf-8",
    )
    bad_ffprobe.chmod(0o700)

    with pytest.raises(MeasuredProbeRefusal, match="PROBE_INVALID_JSON"):
        probe_real_source(
            source,
            executable=bad_ffprobe,
            timeout_seconds=10.0,
            source_revision_id="rev-pipe-bad",
            policy_identity="policy-pipe-bad",
            run_dir=tmp_path / "run-bad",
        )
    assert not (tmp_path / "run-bad").exists()
