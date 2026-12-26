"""Tests for VFR chunked streaming PTS parity, single ffprobe, and batch_size/MPS sync."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

import persistent_local_index.embedding as embedding_module
import persistent_local_index.siglip2_native as siglip2_module
from persistent_local_index.indexer import index_one_source
from persistent_local_index.media import (
    StreamOptions,
    partition_time_windows,
    probe_stream,
    sample_one_pass,
    stream_sampled_frames,
)
from persistent_local_index.storage import open_or_create_generation

from conftest import (  # noqa: E402
    deterministic_vector,
    make_spec,
    requires_ffmpeg,
    synth_video,
)


def _pil_embedder():
    def embedder(images, *, batch_size: int | None = None) -> np.ndarray:
        rows = [
            deterministic_vector(hashlib.sha256(img.convert("RGB").tobytes()).hexdigest())
            for img in images
        ]
        return np.stack(rows).astype(np.float32)

    embedder._accepts_pil_images = True  # type: ignore[attr-defined]
    return embedder


def _collect_chunked_frames(video: Path, interval: float, info, windows):
    frames = []
    prev_pts = None
    for window in windows:
        opts = StreamOptions(window=window, prev_selected_pts=prev_pts, max_queue_size=4)
        for frame in stream_sampled_frames(video, interval, stream_info=info, options=opts):
            frames.append(frame)
            prev_pts = frame.pts
    return frames


def _assert_pts_roundtrip(frames) -> None:
    for frame in frames:
        expected_time = frame.pts * frame.timebase_num / frame.timebase_den
        assert abs(expected_time - frame.pts_time) < 1e-6


@requires_ffmpeg
def test_vfr_chunked_streaming_matches_single_pass_pts_exactly(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "vfr.mp4", seconds=15.0, fps=10, vfr=True)
    info = probe_stream(video)
    single_pass = sample_one_pass(video, 2.5, tmp_path / "single", stream_info=info)
    windows = partition_time_windows(info.duration_seconds, 5.0)
    assert len(windows) >= 2

    chunked_frames = _collect_chunked_frames(video, 2.5, info, windows)
    chunked_pts = [f.pts for f in chunked_frames]
    assert chunked_pts == [f.pts for f in single_pass]
    assert (len(set(chunked_pts)), chunked_pts) == (len(chunked_pts), sorted(chunked_pts))
    _assert_pts_roundtrip(chunked_frames)


def _install_ffprobe_spy(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    ffprobe_calls: list[list[str]] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        if isinstance(cmd, (list, tuple)) and cmd[:1] == ["ffprobe"]:
            ffprobe_calls.append(list(cmd))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy_run)
    return ffprobe_calls


@requires_ffmpeg
def test_no_duplicate_ffprobe_calls_in_sample_one_pass_and_index_one_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=6.0, fps=10)
    ffprobe_calls = _install_ffprobe_spy(monkeypatch)

    info = probe_stream(video)
    sample_one_pass(video, 2.5, tmp_path / "stage", stream_info=info)
    assert len(ffprobe_calls) == 1

    ffprobe_calls.clear()
    spec = make_spec()
    gen = open_or_create_generation(tmp_path / "idx", spec)
    result = index_one_source(video, gen, spec, _pil_embedder())
    assert (result.disposition, len(ffprobe_calls)) == ("INDEXED", 1)


class _FakeTensor:
    def __init__(self, rows: int, dim: int = 768):
        self._rows = rows
        self._dim = dim

    def detach(self):
        return self

    def to(self, _device):
        return self

    def float(self):
        return self

    def numpy(self):
        return np.ones((self._rows, self._dim), dtype=np.float32)


def _fake_model_and_processor(batch_sizes_seen: list[int]):
    def _process(*, images, return_tensors="pt"):
        batch_sizes_seen.append(len(images))
        return {"pixel_values": SimpleNamespace(to=lambda _d: images)}

    model = SimpleNamespace(
        get_image_features=lambda **kw: SimpleNamespace(
            pooler_output=_FakeTensor(len(kw["pixel_values"]))
        )
    )
    return model, _process


def test_embedding_and_siglip2_batch_size_and_no_per_batch_mps_sync(
    monkeypatch: pytest.MonkeyPatch,
):
    batch_sizes_seen: list[int] = []
    sync_calls: list[str] = []
    model, processor = _fake_model_and_processor(batch_sizes_seen)
    monkeypatch.setattr(embedding_module, "_synchronize", lambda dev: sync_calls.append(f"emb:{dev}"))
    monkeypatch.setattr(siglip2_module, "_synchronize", lambda dev: sync_calls.append(f"s2:{dev}"))

    pil_images = [Image.new("RGB", (16, 16), (i * 20, 0, 0)) for i in range(7)]
    local_session = embedding_module.LocalSiglipSession(
        adapter=SimpleNamespace(model=model, processor=processor),
        device="mps",
        dimension=768,
        default_batch_size=3,
    )
    out1 = embedding_module.embed_images(local_session, pil_images)
    assert (out1.shape, batch_sizes_seen, sync_calls) == ((7, 768), [3, 3, 1], [])

    batch_sizes_seen.clear()
    authentic_session = siglip2_module.AuthenticSiglip2Session(
        profile=None,  # type: ignore[arg-type]
        runtime_identity="test-synthetic",
        model=model,
        processor=processor,
        device="mps",
        model_root=Path("/tmp"),
        dimension=768,
        default_batch_size=4,
    )
    out2 = authentic_session.embed_images(pil_images)
    assert (out2.shape, batch_sizes_seen, sync_calls) == ((7, 768), [4, 3], [])
