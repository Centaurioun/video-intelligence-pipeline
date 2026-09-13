import json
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
    assert frames
    assert all(frame.raw_pts_ticks is not None for frame in frames)
    assert all(frame.time_base_num > 0 and frame.time_base_den > 0 for frame in frames)
    assert [frame.frame_index for frame in frames] == list(range(len(frames)))
