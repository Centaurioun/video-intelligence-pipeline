"""Unit tests for 1 MiB streaming SHA-256 and versioned compact PTS index."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs._streaming_hash import STREAM_SHA256_CHUNK_SIZE, stream_file_sha256
from vip_fvs.ffprobe_frame_rows import (
    FfprobePayloadShapeError,
    normalized_frame_rows,
    normalized_packet_rows,
)
from vip_fvs.probe_pts_index import (
    PROBE_PTS_INDEX_SCHEMA,
    ProbeEvidenceDigestMismatch,
    ProbeEvidenceInvalid,
    canonical_pts_index_bytes,
    load_verified_probe_evidence,
    stream_parse_raw_probe,
    verify_probe_pts_index_binding,
)


def _as_tick(val: object) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if not isinstance(val, str):
        return None
    stripped = val.strip()
    return int(stripped) if stripped.lstrip("-").isdigit() else None


def _first_row_tick(row: dict, aliases: tuple[str, ...]) -> int | None:
    for field in aliases:
        tick = _as_tick(row.get(field))
        if tick is not None:
            return tick
    return None


def _collect_stream_ticks(
    rows: tuple[dict, ...],
    stream_index: int,
    aliases: tuple[str, ...],
) -> tuple[int, ...]:
    ticks: list[int] = []
    for row in rows:
        if _as_tick(row.get("stream_index")) != stream_index:
            continue
        tick = _first_row_tick(row, aliases)
        if tick is not None:
            ticks.append(tick)
    return tuple(sorted(ticks))


def _legacy_expected_multisets(payload: dict, stream_index: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    frame_ticks = _collect_stream_ticks(
        normalized_frame_rows(payload), stream_index, ("best_effort_timestamp", "pts", "pkt_pts"),
    )
    packet_ticks = _collect_stream_ticks(
        normalized_packet_rows(payload), stream_index, ("pts",),
    )
    return frame_ticks, packet_ticks


def _valid_compact_index() -> dict:
    return {
        "schema": PROBE_PTS_INDEX_SCHEMA,
        "raw_probe_sha256": "a" * 64,
        "raw_probe_byte_count": 128,
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frame_pts_by_stream": {"0": [0, 40, 40, 80]},
        "packet_pts_by_stream": {"0": [0, 40, 80]},
    }


def test_zero_read_bytes_calls_in_target_modules() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    targets = (
        repo_root / "src/vip_fvs/real_source_probe.py",
        repo_root / "src/vip_fvs/real_source_service.py",
        repo_root / "src/vip_fvs/local_preview.py",
        repo_root / "src/vip_fvs/real_preview_verifier.py",
    )
    for target in targets:
        text = target.read_text(encoding="utf-8")
        assert ".read_bytes(" not in text, f"Unexpected .read_bytes() in {target}"


def test_stream_file_sha256_multi_chunk_and_empty(tmp_path: Path) -> None:
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert stream_file_sha256(empty) == (0, hashlib.sha256(b"").hexdigest())

    payload = os.urandom(STREAM_SHA256_CHUNK_SIZE * 2 + 512 * 1024)
    large = tmp_path / "large.bin"
    large.write_bytes(payload)
    byte_count, digest = stream_file_sha256(large)
    assert byte_count == len(payload)
    assert digest == hashlib.sha256(payload).hexdigest()


def test_compact_pts_index_parity_legacy(tmp_path: Path) -> None:
    legacy_payload = {
        "streams": [
            {"index": 0, "codec_type": "video", "time_base": "1/1000"},
            {"index": 1, "codec_type": "audio", "time_base": "1/48000"},
        ],
        "format": {"format_name": "mp4"},
        "frames": [
            {"stream_index": 0, "best_effort_timestamp": "0"},
            {"stream_index": 0, "best_effort_timestamp": 3000},
            {"stream_index": 0, "best_effort_timestamp": "40.5", "pts": "1000"},
            {"stream_index": 0, "best_effort_timestamp": None, "pts": None, "pkt_pts": 1000},
            {"stream_index": 0, "pts": 2000},
            {"stream_index": 1, "best_effort_timestamp": 9999},
            {"best_effort_timestamp": 5555},
        ],
        "packets": [
            {"stream_index": 0, "pts": 0},
            {"stream_index": 0, "pts": "1000"},
            {"stream_index": 0, "pts": 1000},
            {"stream_index": 1, "pts": 8888},
        ],
    }
    legacy_path = tmp_path / "legacy-raw.json"
    legacy_path.write_text(json.dumps(legacy_payload), encoding="utf-8")

    parsed = stream_parse_raw_probe(legacy_path)
    exp_f0, exp_p0 = _legacy_expected_multisets(legacy_payload, 0)
    exp_f1, exp_p1 = _legacy_expected_multisets(legacy_payload, 1)
    assert parsed.frame_pts_by_stream[0] == exp_f0 == (0, 1000, 1000, 2000, 3000)
    assert parsed.packet_pts_by_stream[0] == exp_p0 == (0, 1000, 1000)
    assert parsed.frame_pts_by_stream[1] == exp_f1 == (9999,)
    assert parsed.packet_pts_by_stream[1] == exp_p1 == (8888,)


def test_compact_pts_index_parity_ffprobe9_merged_multi_chunk(tmp_path: Path) -> None:
    merged_rows = []
    for idx in range(2500):
        tick = (idx // 2) * 1000 if idx % 5 == 0 else idx * 1000
        merged_rows.append({"type": "packet", "stream_index": 0, "pts": tick, "padding": "x" * 80})
        merged_rows.append({"type": "frame", "stream_index": 0, "best_effort_timestamp": str(tick), "padding": "y" * 80})
    merged_payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "format": {"format_name": "mp4"},
        "packets_and_frames": merged_rows,
    }
    merged_path = tmp_path / "merged-raw.json"
    merged_text = json.dumps(merged_payload)
    assert len(merged_text) > 300 * 1024
    merged_path.write_text(merged_text, encoding="utf-8")

    parsed = stream_parse_raw_probe(merged_path)
    exp_frames, exp_packets = _legacy_expected_multisets(merged_payload, 0)
    assert parsed.frame_pts_by_stream[0] == exp_frames
    assert parsed.packet_pts_by_stream[0] == exp_packets
    assert len(parsed.frame_pts_by_stream[0]) == 2500
    assert len(parsed.packet_pts_by_stream[0]) == 2500


def test_agreeing_legacy_and_merged_layouts_are_not_double_counted(tmp_path: Path) -> None:
    frames = [{"stream_index": 0, "best_effort_timestamp": 40}, {"stream_index": 0, "best_effort_timestamp": 80}]
    packets = [{"stream_index": 0, "pts": 40}, {"stream_index": 0, "pts": 80}]
    payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": frames,
        "packets": packets,
        "packets_and_frames": [
            {**frames[0], "type": "frame"},
            {**packets[0], "type": "packet"},
            {**frames[1], "type": "frame"},
            {**packets[1], "type": "packet"},
        ],
    }
    path = tmp_path / "both-agree.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    parsed = stream_parse_raw_probe(path)
    assert parsed.frame_pts_by_stream[0] == (40, 80)
    assert parsed.packet_pts_by_stream[0] == (40, 80)


def test_agreeing_merged_first_and_legacy_layouts_are_not_double_counted(tmp_path: Path) -> None:
    frames = [
        {"stream_index": 0, "best_effort_timestamp": 80},
        {"stream_index": 0, "best_effort_timestamp": 40},
        {"stream_index": 0, "best_effort_timestamp": 40},
        {"stream_index": 1, "best_effort_timestamp": 960},
    ]
    packets = [
        {"stream_index": 0, "pts": 80},
        {"stream_index": 0, "pts": 40},
        {"stream_index": 0, "pts": 40},
        {"stream_index": 1, "pts": 960},
    ]
    payload = {
        "streams": [
            {"index": 0, "codec_type": "video", "time_base": "1/1000"},
            {"index": 1, "codec_type": "audio", "time_base": "1/48000"},
        ],
        "packets_and_frames": [
            {**frames[0], "type": "frame"}, {**packets[0], "type": "packet"},
            {**frames[1], "type": "frame"}, {**packets[1], "type": "packet"},
            {**frames[2], "type": "frame"}, {**packets[2], "type": "packet"},
            {**frames[3], "type": "frame"}, {**packets[3], "type": "packet"},
        ],
        "frames": frames,
        "packets": packets,
    }
    raw_text = json.dumps(payload)
    assert raw_text.index('"packets_and_frames"') < raw_text.index('"frames"')
    assert raw_text.index('"packets_and_frames"') < raw_text.index('"packets"')
    path = tmp_path / "merged-first-agree.json"
    path.write_text(raw_text, encoding="utf-8")
    parsed = stream_parse_raw_probe(path)
    exp_f0, exp_p0 = _legacy_expected_multisets(payload, 0)
    exp_f1, exp_p1 = _legacy_expected_multisets(payload, 1)
    assert parsed.frame_pts_by_stream[0] == exp_f0 == (40, 40, 80)
    assert parsed.packet_pts_by_stream[0] == exp_p0 == (40, 40, 80)
    assert parsed.frame_pts_by_stream[1] == exp_f1 == (960,)
    assert parsed.packet_pts_by_stream[1] == exp_p1 == (960,)


@pytest.mark.parametrize(
    "raw_text",
    [
        "",
        "{",
        '{"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]} trailing',
        '{"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],}',
        '{"streams": [{"index": 0}], "frames": [{"stream_index": 0, "pts": NaN}]}',
        "[]",
        '{"frames": "not-an-array"}',
        '{"frames": ["not-an-object"]}',
        '{"packets": {"stream_index": 0}}',
        '{"packets": [123]}',
        '{"packets_and_frames": "not-an-array"}',
        '{"packets_and_frames": ["not-an-object"]}',
        '{"packets_and_frames": [{"stream_index": 0, "best_effort_timestamp": 40}]}',
        '{"packets_and_frames": [{"type": "subtitle", "stream_index": 0, "pts": 40}]}',
        json.dumps({
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 41}],
        }),
        json.dumps({
            "packets": [{"stream_index": 0, "pts": 40}],
            "packets_and_frames": [{"type": "packet", "stream_index": 0, "pts": 41}],
        }),
        json.dumps({
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 41}],
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
        }),
        json.dumps({
            "packets_and_frames": [{"type": "packet", "stream_index": 0, "pts": 41}],
            "packets": [{"stream_index": 0, "pts": 40}],
        }),
    ],
)
def test_malformed_and_conflicting_raw_probe_streams_refuse(tmp_path: Path, raw_text: str) -> None:
    path = tmp_path / "malformed.json"
    path.write_text(raw_text, encoding="utf-8")
    with pytest.raises((json.JSONDecodeError, ValueError, FfprobePayloadShapeError)):
        stream_parse_raw_probe(path)


def test_load_verified_probe_evidence_accepts_valid_and_rejects_digest_mismatch(tmp_path: Path) -> None:
    valid_path = tmp_path / "probe-pts-index.json"
    valid_bytes = canonical_pts_index_bytes(_valid_compact_index())
    valid_path.write_bytes(valid_bytes)
    valid_digest = hashlib.sha256(valid_bytes).hexdigest()

    loaded = load_verified_probe_evidence(valid_path, expected_digest=valid_digest)
    assert loaded.schema == PROBE_PTS_INDEX_SCHEMA
    assert loaded.frame_pts_for_stream(0) == (0, 40, 40, 80)
    assert loaded.packet_pts_for_stream(0) == (0, 40, 80)

    with pytest.raises(ProbeEvidenceDigestMismatch):
        load_verified_probe_evidence(valid_path, expected_digest="0" * 64)


@pytest.mark.parametrize(
    "override",
    [
        {"schema": "vip_fvs.probe_pts_index.v99"},
        {"raw_probe_sha256": "not-a-sha"},
        {"raw_probe_byte_count": True},
        {"frame_pts_by_stream": {"0": [True, 40]}},
        {"frame_pts_by_stream": {"0": [80, 40]}},
        {"frame_pts_by_stream": {"abc": [40]}},
        {"frames": []},
    ],
)
def test_compact_pts_index_invalid_schema_variants_fail_closed(tmp_path: Path, override: dict) -> None:
    variant = {**_valid_compact_index(), **override}
    bad_path = tmp_path / "bad.json"
    raw = (json.dumps(variant) + "\n").encode("utf-8")
    bad_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()

    with pytest.raises(ProbeEvidenceInvalid):
        load_verified_probe_evidence(bad_path, expected_digest=digest)


def test_verify_probe_pts_index_binding_checks_refs_and_disk_digest(tmp_path: Path) -> None:
    index_path = tmp_path / "probe-pts-index.json"
    index_bytes = canonical_pts_index_bytes(_valid_compact_index())
    index_path.write_bytes(index_bytes)
    digest = hashlib.sha256(index_bytes).hexdigest()

    valid_probe = SimpleNamespace(
        pts_index_artifact_ref=str(index_path),
        canonical_probe_artifact_ref=str(index_path),
        probe_artifact_ref=str(index_path),
        pts_index_digest=digest,
        probe_digest=digest,
    )
    assert verify_probe_pts_index_binding(valid_probe) is True

    legacy_probe = SimpleNamespace(pts_index_artifact_ref=None, pts_index_digest=None)
    assert verify_probe_pts_index_binding(legacy_probe) is True

    mismatched_ref = SimpleNamespace(**{**valid_probe.__dict__, "probe_artifact_ref": str(tmp_path / "other.json")})
    assert verify_probe_pts_index_binding(mismatched_ref) is False

    index_path.write_bytes(b"tampered")
    assert verify_probe_pts_index_binding(valid_probe) is False
