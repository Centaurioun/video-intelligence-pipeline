"""Focused hardening unit tests for scanner bounds, local staging, PNG structure, and showinfo dims."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import struct
import threading
import time
import zlib

import pytest

from vip_fvs._preview_elst_scanner import ScanBudget, scan_mp4_edit_lists
from vip_fvs._preview_png_validator import parse_single_png
from vip_fvs._preview_probe_validation import validate_probed_stream
from vip_fvs._preview_showinfo_parser import parse_showinfo_attribution
from vip_fvs.preview_frame_extractor import (
    ExtractionLimits,
    ExtractionOptions,
    ExtractionRequest,
    _verify_decode_output,
    extract_attributed_frame,
)


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I4s", len(payload), kind) + payload + struct.pack(">I", crc)


def _ihdr_payload(width: int = 32, height: int = 24, color_type: int = 2) -> bytes:
    return struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)


def _req(src: Path, sha: str) -> ExtractionRequest:
    return ExtractionRequest(
        source_path=src, expected_sha256=sha, stream_index=0,
        start_pts=0, end_pts_exclusive=1000, timebase_num=1, timebase_den=1000,
    )


def _make_elst_mp4(first_kind: bytes, elst_body: bytes) -> bytes:
    lead = _box(first_kind, b"isom\x00\x00\x02\x00isom")
    moov = _box(b"moov", _box(b"trak", _box(b"edts", _box(b"elst", elst_body))))
    return lead + moov


def test_elst_scanner_refuses_non_ftyp_rate2_and_malformed_boxes(tmp_path: Path) -> None:
    rate2_body = struct.pack(">4sIIihH", b"\x00\x00\x00\x00", 1, 1000, 0, 2, 0)
    free_mp4 = tmp_path / "free_rate2.bin"
    free_mp4.write_bytes(_make_elst_mp4(b"free", rate2_body))
    assert scan_mp4_edit_lists(free_mp4) == "UNSUPPORTED_EDIT_LIST"

    cases = [
        ("short.mp4", b"\x00\x00\x00", "MALFORMED_CONTAINER_BOX"),
        ("bad_size.mp4", struct.pack(">I4s", 4, b"free") + b"\x00" * 8, "MALFORMED_CONTAINER_BOX"),
        ("no_moov.mp4", _box(b"ftyp", b"isom") + _box(b"free", b"abcd"), "MALFORMED_CONTAINER_BOX"),
        ("trailing.mp4", _box(b"ftyp", b"isom") + _box(b"moov", b"") + b"\x01\x02", "MALFORMED_CONTAINER_BOX"),
        ("nested_trunc.mp4", _box(b"moov", b"\x00\x00\x00\x20trak\x00\x00"), "MALFORMED_CONTAINER_BOX"),
        ("nested_trail.mp4", _box(b"moov", _box(b"trak", _box(b"edts", b"\x01\x02\x03"))), "MALFORMED_CONTAINER_BOX"),
        ("cmov.mp4", _box(b"moov", _box(b"cmov", b"abcd")), "UNSUPPORTED_CONTAINER_STRUCTURE"),
    ]
    for name, payload, expected in cases:
        p = tmp_path / name
        p.write_bytes(payload)
        assert scan_mp4_edit_lists(p) == expected


def test_elst_scanner_validates_payload_length_and_enforces_bounds(tmp_path: Path) -> None:
    # Truncated v0 entry (16 bytes instead of 20)
    trunc = tmp_path / "elst_trunc.mp4"
    trunc.write_bytes(_make_elst_mp4(b"ftyp", struct.pack(">4sI", b"\x00\x00\x00\x00", 1) + b"\x00" * 8))
    assert scan_mp4_edit_lists(trunc) == "MALFORMED_EDIT_LIST"

    # Extra trailing bytes on count=0 elst
    extra = tmp_path / "elst_extra.mp4"
    extra.write_bytes(_make_elst_mp4(b"ftyp", struct.pack(">4sI", b"\x00\x00\x00\x00", 0) + b"\x00\x00\x00\x00"))
    assert scan_mp4_edit_lists(extra) == "MALFORMED_EDIT_LIST"

    # Valid v1 64-bit single unit-rate entry (8 + 20 = 28 bytes)
    v1_body = struct.pack(">4sIQqhH", b"\x01\x00\x00\x00", 1, 1000, 0, 1, 0)
    v1_ok = tmp_path / "elst_v1.mp4"
    v1_ok.write_bytes(_make_elst_mp4(b"ftyp", v1_body))
    assert scan_mp4_edit_lists(v1_ok) is None

    # Depth limit exceeded
    nested = _box(b"moov", _box(b"moov", _box(b"moov", _box(b"trak", b""))))
    deep = tmp_path / "deep.mp4"
    deep.write_bytes(nested)
    assert scan_mp4_edit_lists(deep, ScanBudget(max_depth=2)) == "CONTAINER_SCAN_LIMIT_EXCEEDED"

    # Box count and inspected bytes limits exceeded
    many = tmp_path / "many.mp4"
    many.write_bytes(_box(b"free", b"") * 12 + _box(b"moov", b""))
    assert scan_mp4_edit_lists(many, ScanBudget(max_boxes=5)) == "CONTAINER_SCAN_LIMIT_EXCEEDED"
    assert scan_mp4_edit_lists(many, ScanBudget(max_inspected_bytes=24)) == "CONTAINER_SCAN_LIMIT_EXCEEDED"
    assert scan_mp4_edit_lists(v1_ok, ScanBudget(cancelled=lambda: True)) == "CANCELLED"
    assert scan_mp4_edit_lists(v1_ok, ScanBudget(deadline=time.monotonic() - 1.0)) == "TIMEOUT_EXCEEDED"


def test_staging_enforces_size_limits_and_cleans_up_partial_copy(tmp_path: Path) -> None:
    src = tmp_path / "clip.mp4"
    data = b"a" * 4096
    src.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    stage = tmp_path / "stage"

    src_lim = ExtractionOptions(
        limits=ExtractionLimits(max_source_bytes=1024),
        ffmpeg="/bin/false", ffprobe="/bin/false",
    )
    res_src = extract_attributed_frame(_req(src, sha), stage_dir=stage, options=src_lim)
    assert not res_src.ok and res_src.refusal_code == "SOURCE_SIZE_LIMIT_EXCEEDED"
    assert list(stage.iterdir()) == []

    tmp_lim = ExtractionOptions(
        limits=ExtractionLimits(max_temp_bytes=1024),
        ffmpeg="/bin/false", ffprobe="/bin/false",
    )
    res_tmp = extract_attributed_frame(_req(src, sha), stage_dir=stage, options=tmp_lim)
    assert not res_tmp.ok and res_tmp.refusal_code == "TEMP_STORAGE_LIMIT_EXCEEDED"
    assert list(stage.iterdir()) == []


def test_staging_mid_copy_limit_exhaustion_cleans_up_partial_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import types
    import vip_fvs._preview_staging as staging

    src = tmp_path / "growing.mp4"
    data = b"g" * 4096
    src.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    stage = tmp_path / "stage"
    real_fstat = os.fstat

    def _underreport_fstat(fd: int):
        st = real_fstat(fd)
        return types.SimpleNamespace(
            st_mode=st.st_mode, st_size=512, st_dev=st.st_dev, st_ino=st.st_ino, st_mtime_ns=st.st_mtime_ns,
        )

    monkeypatch.setattr(staging.os, "fstat", _underreport_fstat)
    res = extract_attributed_frame(
        _req(src, sha),
        stage_dir=stage,
        options=ExtractionOptions(
            limits=ExtractionLimits(max_source_bytes=1536, max_temp_bytes=1536, staging_chunk_bytes=512),
            ffmpeg="/bin/false", ffprobe="/bin/false",
        ),
    )
    assert not res.ok and res.refusal_code == "SOURCE_SIZE_LIMIT_EXCEEDED"
    assert list(stage.iterdir()) == []


def test_staging_cooperative_timeout_and_cancellation_abort_early_and_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs._preview_staging as staging

    src = tmp_path / "slow.mp4"
    data = b"b" * (16 * 1024)
    src.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    stage = tmp_path / "stage"
    real_read = os.read

    def _slow_read(fd: int, size: int) -> bytes:
        time.sleep(0.03)
        return real_read(fd, size)

    monkeypatch.setattr(staging.os, "read", _slow_read)
    start = time.monotonic()
    res_t = extract_attributed_frame(
        _req(src, sha),
        stage_dir=stage,
        options=ExtractionOptions(
            limits=ExtractionLimits(timeout_seconds=0.1, staging_chunk_bytes=1024),
            ffmpeg="/bin/false", ffprobe="/bin/false",
        ),
    )
    elapsed = time.monotonic() - start
    assert not res_t.ok and res_t.refusal_code == "TIMEOUT_EXCEEDED"
    assert elapsed < 0.30, f"expected cooperative abort before full 0.48s copy, got {elapsed:.3f}s"
    assert list(stage.iterdir()) == []

    cancel_flag = threading.Event()
    threading.Timer(0.05, cancel_flag.set).start()
    res_c = extract_attributed_frame(
        _req(src, sha),
        stage_dir=stage,
        options=ExtractionOptions(
            limits=ExtractionLimits(timeout_seconds=5.0, staging_chunk_bytes=1024),
            cancelled=cancel_flag.is_set, ffmpeg="/bin/false", ffprobe="/bin/false",
        ),
    )
    assert not res_c.ok and res_c.refusal_code == "CANCELLED"
    assert list(stage.iterdir()) == []


def test_post_extraction_timeout_suppresses_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.preview_frame_extractor as extractor

    src = tmp_path / "clip.mp4"
    src.write_bytes(b"stub-bytes")
    sha = hashlib.sha256(b"stub-bytes").hexdigest()

    def _slow_run(*_args, **_kwargs):
        time.sleep(0.12)
        return extractor.ExtractionResult(ok=True, pts=0)

    monkeypatch.setattr(extractor, "_run_staged_extraction", _slow_run)
    res = extract_attributed_frame(
        _req(src, sha),
        stage_dir=tmp_path / "stage",
        options=ExtractionOptions(
            limits=ExtractionLimits(timeout_seconds=0.08),
            ffmpeg="/bin/false", ffprobe="/bin/false",
        ),
    )
    assert not res.ok and res.refusal_code == "TIMEOUT_EXCEEDED"


def test_png_structural_validator_refuses_missing_idat_duplicate_ihdr_and_bad_order() -> None:
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = _png_chunk(b"IHDR", _ihdr_payload(32, 24))
    idat = _png_chunk(b"IDAT", b"\x78\x9c\x03\x00\x00\x00\x00\x01")
    empty_idat = _png_chunk(b"IDAT", b"")
    text = _png_chunk(b"tEXt", b"k\x00v")
    plte = _png_chunk(b"PLTE", b"\x00\x00\x00")
    iend = _png_chunk(b"IEND", b"")

    assert parse_single_png(sig + ihdr + iend, 64, 64, 4096) == "MISSING_PNG_IDAT"
    assert parse_single_png(sig + ihdr + empty_idat + iend, 64, 64, 4096) == "MISSING_PNG_IDAT"
    assert parse_single_png(sig + ihdr + ihdr + idat + iend, 64, 64, 4096) == "INVALID_PNG_CHUNK_ORDER"
    assert parse_single_png(sig + ihdr + idat + text + idat + iend, 64, 64, 4096) == "INVALID_PNG_CHUNK_ORDER"
    assert parse_single_png(sig + ihdr + idat + plte + iend, 64, 64, 4096) == "INVALID_PNG_CHUNK_ORDER"
    assert parse_single_png(sig + ihdr + idat + iend, 64, 64, 4096) == (32, 24)


def test_showinfo_requires_valid_matching_dimensions_and_probe_requires_format(tmp_path: Path) -> None:
    no_size = (
        b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
        b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5\n"
    )
    zero_size = (
        b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
        b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5 s:0x24\n"
    )
    assert parse_showinfo_attribution(no_size, (0, 1000), (1, 1000)) == "SHOWINFO_DIMENSIONS_MISSING"
    assert parse_showinfo_attribution(zero_size, (0, 1000), (1, 1000)) == "SHOWINFO_DIMENSIONS_INVALID"

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_only = sig + _png_chunk(b"IHDR", _ihdr_payload(32, 24)) + _png_chunk(b"IEND", b"")
    req = _req(tmp_path / "x.mp4", "a" * 64)
    res_no_dim = _verify_decode_output(ihdr_only, no_size, req, ExtractionLimits())
    assert not res_no_dim.ok and res_no_dim.refusal_code == "SHOWINFO_DIMENSIONS_MISSING"

    valid_stderr = (
        b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
        b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5 s:32x24\n"
    )
    res_no_idat = _verify_decode_output(ihdr_only, valid_stderr, req, ExtractionLimits())
    assert not res_no_idat.ok and res_no_idat.refusal_code == "MISSING_PNG_IDAT"

    probe_no_fmt = b'{"streams":[{"index":0,"codec_type":"video","time_base":"1/1000","width":32,"height":24}]}'
    err, is_iso = validate_probed_stream(probe_no_fmt, req, ExtractionLimits())
    assert err == "PROBE_METADATA_INVALID" and not is_iso
