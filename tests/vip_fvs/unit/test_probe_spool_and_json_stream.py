"""Unit and adversarial tests for FFprobe stdout spooling and streaming JSON helpers.

All tests are strictly synthetic: no real media, model downloads, or Gate-3
execution occur here.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

from vip_fvs._probe_custody_io import (
    ProbeCustodyError,
    seal_probe_artifact_from_file,
    stream_hash_regular_with_identity,
)
from vip_fvs._probe_json_stream import (
    extract_selected_stream_pts_streaming,
    write_canonical_json_and_digest,
)
from vip_fvs.ffprobe_frame_rows import FfprobePayloadShapeError
from vip_fvs.real_source_probe import MeasuredProbeRefusal, probe_real_source

_FAILURE_MODES = {
    "timeout": ("import time; time.sleep(5)\n", "PROBE_NONZERO_EXIT", 0.1),
    "malformed_json": ("import sys; sys.stdout.write('{not-valid-json')\n", "PROBE_INVALID_JSON", 5.0),
    "nonzero_exit": ("import sys; sys.stderr.write('ffprobe failed'); sys.exit(2)\n", "PROBE_NONZERO_EXIT", 5.0),
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_fake_ffprobe_spool_script(script_path: Path, meta_file: Path) -> None:
    script_path.write_text(
        f"#!{sys.executable}\n"
        "import json, os, stat, sys\n"
        "st = os.fstat(1)\n"
        "meta = {'is_reg': stat.S_ISREG(st.st_mode), 'mode': stat.S_IMODE(st.st_mode)}\n"
        f"open({str(meta_file)!r}, 'w', encoding='utf-8').write(json.dumps(meta))\n"
        "payload = {\n"
        "    'streams': [{'index': 0, 'codec_type': 'video', 'time_base': '1/1000'}],\n"
        "    'frames': [{'stream_index': 0, 'best_effort_timestamp': 40}],\n"
        "}\n"
        "sys.stdout.write(json.dumps(payload))\n",
        encoding="utf-8",
    )
    script_path.chmod(0o700)


def test_stream_hash_regular_with_identity_returns_size_digest_and_dev_ino(tmp_path: Path):
    target = tmp_path / "clip.mp4"
    data = b"0123456789abcdef" * 1024
    target.write_bytes(data)
    st = target.stat()

    size, digest, identity = stream_hash_regular_with_identity(target, reason="LOCAL_SOURCE_REQUIRED")
    assert size == len(data)
    assert digest == _sha256_bytes(data)
    assert identity == (st.st_dev, st.st_ino)


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode and fd-stat verification required")
def test_probe_real_source_spools_stdout_to_0600_file_and_cleans_temp_files(tmp_path: Path):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "clip.mp4"
    source.write_bytes(b"synthetic-probe-media")
    run_dir = tmp_path / "run"
    meta_file = tmp_path / "stdout-meta.json"
    fake_ffprobe = tmp_path / "fake-ffprobe"
    _write_fake_ffprobe_spool_script(fake_ffprobe, meta_file)

    binding = probe_real_source(
        source,
        executable=fake_ffprobe,
        timeout_seconds=10.0,
        source_revision_id="rev-spool-0600",
        policy_identity="policy-spool-0600",
        run_dir=run_dir,
    )

    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    assert meta["is_reg"] is True
    assert meta["mode"] == 0o600
    assert Path(binding.raw_probe_artifact_ref).is_file()
    expected_canonical = (
        json.dumps(binding.ffprobe_json, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    assert Path(binding.canonical_probe_artifact_ref).read_bytes() == expected_canonical
    assert binding.probe_digest == _sha256_bytes(expected_canonical)
    assert not list(run_dir.rglob("*.tmp"))


@pytest.mark.skipif(os.name != "posix", reason="POSIX temp cleanup verification required")
@pytest.mark.parametrize("mode", ["timeout", "malformed_json", "nonzero_exit"])
def test_probe_real_source_cleans_spool_root_on_failure(tmp_path: Path, monkeypatch, mode: str):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "clip.mp4"
    source.write_bytes(b"synthetic-probe-media")
    isolated_tmp = tmp_path / "isolated-tmp"
    isolated_tmp.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(isolated_tmp))

    body, expected_reason, timeout = _FAILURE_MODES[mode]
    fake_ffprobe = tmp_path / f"fake-ffprobe-{mode}"
    fake_ffprobe.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    fake_ffprobe.chmod(0o700)

    with pytest.raises(MeasuredProbeRefusal, match=expected_reason):
        probe_real_source(
            source,
            executable=fake_ffprobe,
            timeout_seconds=timeout,
            source_revision_id=f"rev-{mode}",
            policy_identity=f"policy-{mode}",
        )
    assert list(isolated_tmp.iterdir()) == []


def test_seal_probe_artifact_from_file_conflict_and_exdev_fallback(tmp_path: Path, monkeypatch):
    staged = tmp_path / "staged.json"
    staged.write_bytes(b'{"streams":[]}\n')
    target = tmp_path / "probe-canonical.json"

    seal_probe_artifact_from_file(target, staged)
    seal_probe_artifact_from_file(target, staged)
    assert target.read_bytes() == b'{"streams":[]}\n'

    other_staged = tmp_path / "staged-other.json"
    other_staged.write_bytes(b'{"streams":[{"index":0}]}\n')
    with pytest.raises(ProbeCustodyError, match="PROBE_ARTIFACT_CONFLICT"):
        seal_probe_artifact_from_file(target, other_staged)
    assert target.read_bytes() == b'{"streams":[]}\n'

    exdev_target = tmp_path / "probe-exdev.json"
    real_link = os.link
    calls = {"count": 0}

    def flaky_link(src, dst):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return real_link(src, dst)

    monkeypatch.setattr(os, "link", flaky_link)
    seal_probe_artifact_from_file(exdev_target, staged)
    assert exdev_target.read_bytes() == b'{"streams":[]}\n'
    assert not list(tmp_path.glob("*.tmp"))


def test_write_canonical_json_and_digest_matches_json_dumps(tmp_path: Path):
    payload = {
        "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
        "frames": [{"stream_index": 0, "best_effort_timestamp": i * 40} for i in range(50)],
    }
    expected = (
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    out = tmp_path / "canonical.json"
    fd = os.open(os.fspath(out), os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        digest = write_canonical_json_and_digest(payload, fd)
    finally:
        os.close(fd)
    assert out.read_bytes() == expected
    assert digest == _sha256_bytes(expected)


def test_streaming_pts_extraction_supports_legacy_merged_multiplicity_and_large_chunks(tmp_path: Path):
    rows = [
        {
            "type": "frame",
            "stream_index": 0,
            "best_effort_timestamp": str(40 if i < 2 else i * 40),
            "padding": "x" * 120,
        }
        for i in range(600)
    ]
    rows.append({"type": "packet", "stream_index": 0, "pts": 999999})
    rows.append({"type": "frame", "stream_index": 1, "best_effort_timestamp": 12345})
    merged_file = tmp_path / "merged.json"
    merged_file.write_text(json.dumps({"packets_and_frames": rows}), encoding="utf-8")
    assert merged_file.stat().st_size > 64 * 1024

    ticks = extract_selected_stream_pts_streaming(merged_file, 0, first_frame_alias_only=True)
    assert ticks.count(40) == 2
    assert 999999 in ticks
    assert 12345 not in ticks

    conflict_file = tmp_path / "conflict.json"
    conflict_file.write_text(
        json.dumps({
            "frames": [{"stream_index": 0, "best_effort_timestamp": 40}],
            "packets_and_frames": [{"type": "frame", "stream_index": 0, "best_effort_timestamp": 80}],
        }),
        encoding="utf-8",
    )
    with pytest.raises(FfprobePayloadShapeError, match="FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT"):
        extract_selected_stream_pts_streaming(conflict_file, 0, first_frame_alias_only=True)
