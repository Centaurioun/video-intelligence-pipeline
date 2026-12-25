"""Unit contract tests for the isolated bounded frame extractor and PTS attribution."""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path
import struct
import sys
import threading
import time
import zlib

from PIL import Image
import pytest

from vip_fvs._preview_bounded_proc import ProcBudget, run_bounded_subprocess
from vip_fvs._preview_elst_scanner import scan_mp4_edit_lists
from vip_fvs._preview_png_validator import parse_single_png
from vip_fvs._preview_showinfo_parser import MAX_SAFE_PTS, parse_showinfo_attribution
from vip_fvs.preview_frame_extractor import (
    ExtractionLimits,
    ExtractionOptions,
    ExtractionRequest,
    _verify_decode_output,
    extract_attributed_frame,
)


def _make_png(color: tuple[int, int, int] = (20, 140, 220), size: tuple[int, int] = (32, 24)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def _make_mp4_with_elst(entries: list[tuple[int, int, int, int]]) -> bytes:
    body = bytearray(struct.pack(">4sI", b"\x00\x00\x00\x00", len(entries)))
    for seg_dur, media_time, rate_int, rate_frac in entries:
        body.extend(struct.pack(">IihH", seg_dur, media_time, rate_int, rate_frac))
    ftyp = _box(b"ftyp", b"isom\x00\x00\x02\x00isom")
    moov = _box(b"moov", _box(b"trak", _box(b"edts", _box(b"elst", bytes(body)))))
    return ftyp + moov


def _pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _base_request(src: Path, sha: str, **overrides) -> ExtractionRequest:
    params = dict(
        source_path=src,
        expected_sha256=sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=1000,
        timebase_num=1,
        timebase_den=1000,
    )
    params.update(overrides)
    return ExtractionRequest(**params)


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    [
        ({"expected_sha256": "not-a-sha"}, "INVALID_EXPECTED_SHA256"),
        ({"stream_index": -1}, "INVALID_STREAM_INDEX"),
        ({"stream_index": True}, "INVALID_TIMING_TYPE"),
        ({"start_pts": 1.5}, "INVALID_TIMING_TYPE"),
        ({"timebase_num": 0}, "INVALID_TIMEBASE"),
        ({"timebase_den": -1}, "INVALID_TIMEBASE"),
        ({"start_pts": 100, "end_pts_exclusive": 100}, "EMPTY_OR_INVALID_WINDOW"),
        ({"start_pts": 200, "end_pts_exclusive": 100}, "EMPTY_OR_INVALID_WINDOW"),
        ({"start_pts": MAX_SAFE_PTS + 1, "end_pts_exclusive": MAX_SAFE_PTS + 2}, "PTS_RANGE_UNSUPPORTED"),
        ({"start_pts": -(1 << 63), "end_pts_exclusive": 0}, "PTS_RANGE_UNSUPPORTED"),
    ],
)
def test_request_validation_refuses_invalid_bounds_and_extreme_ranges(
    tmp_path: Path, overrides: dict, expected_code: str
) -> None:
    src = tmp_path / "clip.mp4"
    src.write_bytes(b"stub")
    sha = hashlib.sha256(b"stub").hexdigest()
    res = extract_attributed_frame(
        _base_request(src, sha, **overrides),
        stage_dir=tmp_path / "stage",
        options=ExtractionOptions(ffmpeg="/bin/false", ffprobe="/bin/false"),
    )
    assert not res.ok and res.refusal_code == expected_code


def test_limits_validation_refuses_non_positive_values(tmp_path: Path) -> None:
    src = tmp_path / "clip.mp4"
    src.write_bytes(b"stub")
    sha = hashlib.sha256(b"stub").hexdigest()
    res = extract_attributed_frame(
        _base_request(src, sha),
        stage_dir=tmp_path / "stage",
        options=ExtractionOptions(
            limits=ExtractionLimits(timeout_seconds=0.0),
            ffmpeg="/bin/false",
            ffprobe="/bin/false",
        ),
    )
    assert not res.ok and res.refusal_code == "INVALID_LIMITS"


@pytest.mark.parametrize(
    ("stderr", "start_pts", "end_pts", "expected"),
    [
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: -300 pts_time:-0.3 s:64x48\n",
            -400, 0, (-300, (64, 48)),
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 1500 pts_time:1.5 s:32x24\n",
            1500, 2000, (1500, (32, 24)),
        ),
        (b"", 0, 1000, "TIMEBASE_MISSING"),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/90000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5\n",
            0, 1000, "TIMEBASE_MISMATCH",
        ),
        (b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n", 0, 1000, "NO_FRAME_IN_WINDOW"),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: NOPTS pts_time:NOPTS\n",
            0, 1000, "MISSING_FRAME_PTS",
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 1000 pts_time:1.0\n",
            0, 1000, "PTS_OUT_OF_WINDOW",
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:9.999\n",
            0, 1000, "PTS_TIME_MISMATCH",
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 1 pts: 500 pts_time:0.5\n",
            0, 1000, "DUPLICATE_FRAME_PTS",
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 600 pts_time:0.6\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 1 pts: 500 pts_time:0.5\n",
            0, 1000, "NON_MONOTONIC_FRAME_PTS",
        ),
        (
            b"[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 500 pts_time:0.5\n"
            b"[Parsed_showinfo_2 @ 0x1] n: 1 pts: 700 pts_time:0.7\n",
            0, 1000, "AMBIGUOUS_MULTIPLE_FRAMES",
        ),
    ],
)
def test_showinfo_parser_contract(stderr: bytes, start_pts: int, end_pts: int, expected) -> None:
    got = parse_showinfo_attribution(stderr, (start_pts, end_pts), (1, 1000))
    assert got == expected


def test_single_png_validator_accepts_one_and_refuses_corrupt_or_multi() -> None:
    png = _make_png(size=(32, 24))
    assert parse_single_png(png, 64, 64, 4096) == (32, 24)
    assert parse_single_png(b"", 64, 64, 4096) == "EMPTY_PNG_OUTPUT"
    assert parse_single_png(png[:-4], 64, 64, 4096) == "INCOMPLETE_OR_MULTI_PNG"
    assert parse_single_png(png + png, 64, 64, 4096) == "INCOMPLETE_OR_MULTI_PNG"
    assert parse_single_png(png, 16, 64, 4096) == "OUTPUT_DIMENSIONS_EXCEEDED"
    corrupt = bytearray(png)
    corrupt[-1] ^= 0xFF
    assert parse_single_png(bytes(corrupt), 64, 64, 4096) == "INVALID_PNG_CRC"


def test_mp4_edit_list_scanner_allows_single_priming_and_refuses_complex(tmp_path: Path) -> None:
    priming = tmp_path / "priming.mp4"
    priming.write_bytes(_make_mp4_with_elst([(60000, 2002, 1, 0)]))
    assert scan_mp4_edit_lists(priming) is None

    empty_dwell = tmp_path / "dwell.mp4"
    empty_dwell.write_bytes(_make_mp4_with_elst([(1000, -1, 1, 0)]))
    assert scan_mp4_edit_lists(empty_dwell) == "UNSUPPORTED_EDIT_LIST"

    nonzero_origin = tmp_path / "nonzero.mp4"
    nonzero_origin.write_bytes(_make_mp4_with_elst([(1500, -1, 1, 0), (3000, 0, 1, 0)]))
    assert scan_mp4_edit_lists(nonzero_origin) is None

    multi = tmp_path / "multi.mp4"
    multi.write_bytes(_make_mp4_with_elst([(1000, 0, 1, 0), (1000, 500, 1, 0)]))
    assert scan_mp4_edit_lists(multi) == "UNSUPPORTED_EDIT_LIST"

    warped = tmp_path / "warped.mp4"
    warped.write_bytes(_make_mp4_with_elst([(1000, 0, 2, 0)]))
    assert scan_mp4_edit_lists(warped) == "UNSUPPORTED_EDIT_LIST"


def test_non_unit_rational_timebase_and_dimension_mismatch_checks(tmp_path: Path) -> None:
    stderr = (
        b"[Parsed_showinfo_2 @ 0x1] config in time_base: 2002/60000\n"
        b"[Parsed_showinfo_2 @ 0x1] n: 0 pts: 30 pts_time:1.001 s:64x48\n"
    )
    assert parse_showinfo_attribution(stderr, (0, 100), (1001, 30000)) == (30, (64, 48))

    req = _base_request(tmp_path / "x.mp4", "a" * 64, start_pts=0, end_pts_exclusive=100, timebase_num=1001, timebase_den=30000)
    res = _verify_decode_output(_make_png(size=(32, 24)), stderr, req, ExtractionLimits())
    assert not res.ok
    assert res.refusal_code == "FRAME_DIMENSION_MISMATCH"


def test_bounded_subprocess_enforces_stdout_and_stderr_caps_during_execution() -> None:
    budget = ProcBudget(timeout_seconds=5.0, max_stdout_bytes=1024, max_stderr_bytes=1024)
    out_res = run_bounded_subprocess(
        [sys.executable, "-c", "import sys, time; sys.stdout.buffer.write(b'x' * 65536); sys.stdout.buffer.flush(); time.sleep(5)"],
        budget,
    )
    assert not out_res.ok and out_res.refusal_code == "STDOUT_LIMIT_EXCEEDED"
    assert out_res.stdout == b"" and not _pid_is_alive(out_res.pid)

    err_res = run_bounded_subprocess(
        [sys.executable, "-c", "import sys, time; sys.stderr.buffer.write(b'e' * 65536); sys.stderr.buffer.flush(); time.sleep(5)"],
        budget,
    )
    assert not err_res.ok and err_res.refusal_code == "STDERR_LIMIT_EXCEEDED"
    assert err_res.stderr == b"" and not _pid_is_alive(err_res.pid)


def test_bounded_subprocess_timeout_cancellation_and_cleanup() -> None:
    budget = ProcBudget(timeout_seconds=0.2, max_stdout_bytes=4096, max_stderr_bytes=4096)
    t_res = run_bounded_subprocess([sys.executable, "-c", "import time; time.sleep(10)"], budget)
    assert not t_res.ok and t_res.refusal_code == "TIMEOUT_EXCEEDED"
    assert t_res.stdout == b"" and not _pid_is_alive(t_res.pid)

    flag = threading.Event()
    threading.Timer(0.1, flag.set).start()
    c_res = run_bounded_subprocess(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        ProcBudget(timeout_seconds=5.0, max_stdout_bytes=4096, max_stderr_bytes=4096),
        cancelled=flag.is_set,
    )
    assert not c_res.ok and c_res.refusal_code == "CANCELLED"
    assert c_res.stdout == b"" and not _pid_is_alive(c_res.pid)


def test_bounded_subprocess_suppresses_partial_output_on_nonzero_exit() -> None:
    res = run_bounded_subprocess(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'partial'); sys.exit(2)"],
        ProcBudget(timeout_seconds=5.0, max_stdout_bytes=4096, max_stderr_bytes=4096),
    )
    assert not res.ok
    assert res.refusal_code == "SUBPROCESS_FAILED"
    assert res.stdout == b""


def test_pinned_source_refuses_symlink_digest_mismatch_and_live_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.preview_frame_extractor as extractor

    real = tmp_path / "real.mp4"
    real.write_bytes(b"real-video-bytes")
    link = tmp_path / "link.mp4"
    link.symlink_to(real)
    real_sha = hashlib.sha256(b"real-video-bytes").hexdigest()

    opts = ExtractionOptions(ffmpeg="/bin/false", ffprobe="/bin/false")
    sym_res = extract_attributed_frame(
        _base_request(link, real_sha), stage_dir=tmp_path / "stage", options=opts,
    )
    assert not sym_res.ok and sym_res.refusal_code == "SOURCE_PIN_FAILED"

    bad_res = extract_attributed_frame(
        _base_request(real, "0" * 64), stage_dir=tmp_path / "stage", options=opts,
    )
    assert not bad_res.ok and bad_res.refusal_code == "SOURCE_REVISION_CHANGED"

    def _mutate_during_run(*_args, **_kwargs):
        real.write_bytes(b"mutated-bytes-during-extract")
        return extractor.ExtractionResult(ok=True, pts=0)

    monkeypatch.setattr(extractor, "_run_staged_extraction", _mutate_during_run)
    mut_res = extract_attributed_frame(
        _base_request(real, real_sha), stage_dir=tmp_path / "stage", options=opts,
    )
    assert not mut_res.ok and mut_res.refusal_code == "SOURCE_REVISION_CHANGED"
