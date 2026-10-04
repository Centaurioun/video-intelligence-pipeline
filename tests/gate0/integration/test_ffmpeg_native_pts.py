import json
import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest

from gate0.adapters.ffmpeg_native import FFmpegDecoderAdapter, observe_ffmpeg_tools
from gate0.inventory import RevisionRef


def test_native_synthetic_pts_fixture_if_tools_available(tmp_path):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("native ffmpeg/ffprobe unavailable")
    media = tmp_path / "synthetic-vfr.mkv"
    generation = [ffmpeg, "-y", "-f", "lavfi", "-i", "testsrc=size=32x32:rate=5", "-t", "0.8", "-c:v", "ffv1", str(media)]
    subprocess.run(generation, check=True, capture_output=True)
    source = RevisionRef("synthetic", "synthetic", str(media), 0, "config")
    adapter = FFmpegDecoderAdapter(Path(ffmpeg), Path(ffprobe))
    frames = tuple(adapter.iter_frames(source, source.selected_stream_index))
    identity = observe_ffmpeg_tools(Path(ffmpeg), Path(ffprobe))
    assert frames
    assert all(frame.raw_pts_ticks is not None for frame in frames)
    assert all(frame.time_base_num > 0 and frame.time_base_den > 0 for frame in frames)
    assert [frame.frame_index for frame in frames] == list(range(len(frames)))

    # This is an independent oracle for this exact argv, rather than a
    # copied diagnostic value.  Persisting it makes the command, fixture
    # identity, stream selection, and source-native timing auditable.
    expected_time_base = {"numerator": 1, "denominator": 1000}
    expected_pts = [0, 200, 400, 600]
    observed_time_base = {
        "numerator": frames[0].time_base_num,
        "denominator": frames[0].time_base_den,
    }
    observed_pts = [frame.raw_pts_ticks for frame in frames]
    assert observed_time_base == expected_time_base
    assert observed_pts == expected_pts
    fixture_digest = hashlib.sha256(media.read_bytes()).hexdigest()
    oracle = {
        "generation_argv": generation,
        "fixture_sha256": fixture_digest,
        "selected_stream_index": source.selected_stream_index,
        "expected_time_base": expected_time_base,
        "expected_pts": expected_pts,
        "observed_time_base": observed_time_base,
        "observed_pts": observed_pts,
        "ffmpeg_identity": identity.ffmpeg_path,
        "ffprobe_identity": identity.ffprobe_path,
    }
    oracle_path = tmp_path / "synthetic-vfr.oracle.json"
    oracle_path.write_text(json.dumps(oracle, sort_keys=True, indent=2) + "\n")
    persisted = json.loads(oracle_path.read_text())
    assert persisted["generation_argv"] == generation
    assert persisted["fixture_sha256"] == fixture_digest
    assert persisted["selected_stream_index"] == 0
    assert persisted["expected_time_base"] == persisted["observed_time_base"]
    assert persisted["expected_pts"] == persisted["observed_pts"]
