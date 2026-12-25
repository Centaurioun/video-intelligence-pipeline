"""Unit and integration tests for Rank 1 bounded-queue streaming decode + embedding.

Covers:
1. Single `probe_stream` invocation per source and `StreamInfo` forwarding.
2. Lockstep raw RGB24 pipe + `showinfo` stderr parsing & fail-closed invariants.
3. Bit-level pixel equivalence and deterministic PTS/embedding parity across
   batch sizes (1, 8, 16, 32) on synthetic CFR and VFR fixtures.
4. Bounded frame-count and byte-budget queue enforcement and zero PNG staging.
5. Configurable `batch_size` and opt-in per-batch MPS synchronization vs
   source-completion boundary synchronization.
6. Failure-injection (producer crash, thumbnail worker crash, embed worker crash,
   FFmpeg early/non-zero exit) without deadlock, staging leaks, or corruption
   of previously COMPLETE sources.
"""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import threading
import time
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

import persistent_local_index.cli as cli_module
import persistent_local_index.embedding as embedding_module
import persistent_local_index.indexer as indexer_module
import persistent_local_index.media as media_module
import persistent_local_index.siglip2_native as siglip2_native
from persistent_local_index.indexer import (
    _ByteBoundedQueue,
    index_inputs,
    index_one_source,
)
from persistent_local_index.media import (
    RawRGBFrame,
    StreamInfo,
    probe_stream,
    sample_one_pass,
    sha256_file,
    stream_one_pass_rgb,
)
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_semantic_space,
    make_spec,
    requires_ffmpeg,
    synth_video,
)


def _make_pil_image_embedder(*, dim: int = 768):
    """Deterministic PIL-capable embedder that hashes raw RGB bytes."""
    batch_sizes_seen: list[int] = []
    sync_flags_seen: list[bool] = []
    source_sync_calls: list[int] = []
    pixel_digests: list[str] = []

    def embedder(images, *, batch_size: int = 8, synchronize: bool = False) -> np.ndarray:
        batch_sizes_seen.append(batch_size)
        sync_flags_seen.append(synchronize)
        rows = []
        for item in images:
            if isinstance(item, (str, Path)):
                with Image.open(item) as im:
                    rgb = im.convert("RGB")
            else:
                rgb = item.convert("RGB")
            digest = hashlib.sha256(rgb.tobytes()).hexdigest()
            pixel_digests.append(digest)
            vec = deterministic_vector(digest)
            if dim != 768:
                rng = np.random.default_rng(int(digest[:16], 16))
                vec = rng.standard_normal(dim).astype(np.float32)
                vec = (vec / np.linalg.norm(vec)).astype(np.float32)
            rows.append(vec)
        return np.stack(rows).astype(np.float32)

    embedder.accepts_pil_images = True  # type: ignore[attr-defined]
    embedder.synchronize = lambda: source_sync_calls.append(1)  # type: ignore[attr-defined]
    embedder.batch_sizes_seen = batch_sizes_seen  # type: ignore[attr-defined]
    embedder.sync_flags_seen = sync_flags_seen  # type: ignore[attr-defined]
    embedder.source_sync_calls = source_sync_calls  # type: ignore[attr-defined]
    embedder.pixel_digests = pixel_digests  # type: ignore[attr-defined]
    return embedder


class _FakePopen:
    """Minimal Popen double with byte stdout/stderr pipes and configurable returncode."""

    def __init__(self, stdout_bytes: bytes, stderr_text: str, returncode: int = 0):
        self.stdout = io.BytesIO(stdout_bytes)
        self.stderr = io.BytesIO(stderr_text.encode("utf-8"))
        self._returncode = returncode
        self._terminated = False

    def poll(self):
        return self._returncode if self._terminated else None

    def terminate(self):
        self._terminated = True

    def kill(self):
        self._terminated = True

    def wait(self, timeout=None):
        self._terminated = True
        return self._returncode


# ---------------------------------------------------------------------------
# 1. Single probe_stream invocation & StreamInfo forwarding
# ---------------------------------------------------------------------------


@requires_ffmpeg
def test_index_one_source_probes_once_and_passes_stream_info_to_sample_one_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "single.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(tmp_path / "idx", spec)

    probe_calls: list[Path] = []
    real_probe = media_module.probe_stream

    def spy_probe(path, *args, **kwargs):
        probe_calls.append(Path(path))
        return real_probe(path, *args, **kwargs)

    received_stream_infos: list[StreamInfo | None] = []
    real_sample = media_module.sample_one_pass

    def spy_sample(video_path, every_seconds, staging_dir, *, stream_index=None, stream_info=None):
        received_stream_infos.append(stream_info)
        return real_sample(
            video_path, every_seconds, staging_dir,
            stream_index=stream_index, stream_info=stream_info,
        )

    monkeypatch.setattr(media_module, "probe_stream", spy_probe)
    monkeypatch.setattr(indexer_module, "probe_stream", spy_probe)
    monkeypatch.setattr(indexer_module, "sample_one_pass", spy_sample)

    # Legacy path-only embedder triggers sample_one_pass with stream_info.
    result = index_one_source(video, generation, spec, make_image_embedder())
    assert result.disposition == "INDEXED"
    assert len(probe_calls) == 1, f"expected 1 probe_stream call, got {len(probe_calls)}"
    assert len(received_stream_infos) == 1
    assert isinstance(received_stream_infos[0], StreamInfo)


@requires_ffmpeg
def test_index_one_source_streaming_probes_once_and_writes_no_pngs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "stream.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(tmp_path / "idx", spec)

    probe_calls: list[Path] = []
    real_probe = media_module.probe_stream

    def spy_probe(path, *args, **kwargs):
        probe_calls.append(Path(path))
        return real_probe(path, *args, **kwargs)

    seen_stream_infos: list[StreamInfo | None] = []
    real_stream = media_module.stream_one_pass_rgb

    def spy_stream(video_path, every_seconds, *, stream_index=None, stream_info=None):
        seen_stream_infos.append(stream_info)
        yield from real_stream(
            video_path, every_seconds, stream_index=stream_index, stream_info=stream_info
        )

    monkeypatch.setattr(media_module, "probe_stream", spy_probe)
    monkeypatch.setattr(indexer_module, "probe_stream", spy_probe)
    monkeypatch.setattr(indexer_module, "stream_one_pass_rgb", spy_stream)

    embedder = _make_pil_image_embedder()
    result = index_one_source(video, generation, spec, embedder)
    assert result.disposition == "INDEXED"
    assert len(probe_calls) == 1, f"expected 1 probe_stream call, got {len(probe_calls)}"
    assert len(seen_stream_infos) == 1
    assert isinstance(seen_stream_infos[0], StreamInfo)
    assert len(embedder.source_sync_calls) == 1
    # Staging directory must be completely cleaned up, and no PNGs remain anywhere.
    assert list(generation.root.rglob("*.png")) == []


def test_sample_one_pass_with_stream_info_skips_ffprobe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    info = StreamInfo(
        stream_index=0, codec="h264", width=4, height=4,
        timebase_num=1, timebase_den=1000, duration_seconds=1.0,
    )
    commands: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        commands.append(list(cmd))
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        (stage / "s_000001.png").write_bytes(b"fake-png")
        return SimpleNamespace(
            stdout="",
            stderr=(
                "[Parsed_showinfo_1] config in time_base: 1/1000\n"
                "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0\n"
            ),
            returncode=0,
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    frames = sample_one_pass(tmp_path / "v.mp4", 1.0, tmp_path / "stage", stream_info=info)
    assert len(frames) == 1
    assert all(cmd[0] != "ffprobe" for cmd in commands)


# ---------------------------------------------------------------------------
# 2. Raw RGB24 pipe + showinfo fail-closed invariants
# ---------------------------------------------------------------------------


def _stream_info(width: int = 4, height: int = 4) -> StreamInfo:
    return StreamInfo(
        stream_index=0, codec="h264", width=width, height=height,
        timebase_num=1, timebase_den=1000, duration_seconds=1.0,
    )


def test_stream_rgb_rejects_truncated_frame(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    info = _stream_info(4, 4)  # 4 * 4 * 3 = 48 bytes per frame
    stderr = (
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:4x4\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x01" * 20, stderr, returncode=0)
    )
    with pytest.raises(ValueError, match="TRUNCATED_RAW_FRAME"):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


def test_stream_rgb_rejects_fewer_stdout_frames_than_showinfo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    info = _stream_info(2, 2)  # 12 bytes per frame
    stderr = (
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n"
        "[Parsed_showinfo_1] n: 1 pts: 100 pts_time:0.1 s:2x2\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x02" * 12, stderr, returncode=0)
    )
    with pytest.raises(ValueError, match="SAMPLE_PTS_MISMATCH"):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


def test_stream_rgb_rejects_extra_stdout_bytes_beyond_showinfo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    info = _stream_info(2, 2)  # 12 bytes per frame
    stderr = (
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x02" * 24, stderr, returncode=0)
    )
    with pytest.raises(ValueError, match="SAMPLE_PTS_MISMATCH"):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


@pytest.mark.parametrize(
    ("stderr", "expected_error"),
    [
        (
            "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n",
            "FILTER_TIMEBASE_MISSING",
        ),
        (
            "[Parsed_showinfo_1] config in time_base: 1/25\n"
            "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n",
            "FILTER_TIMEBASE_MISMATCH",
        ),
        (
            "[Parsed_showinfo_1] config in time_base: 1/1000\n"
            "[Parsed_showinfo_1] n: 0 pts_time:0 s:2x2\n",
            "SAMPLE_PTS_NOT_OBSERVED",
        ),
        (
            "[Parsed_showinfo_1] config in time_base: 1/1000\n"
            "[Parsed_showinfo_1] n: 0 pts: 2 pts_time:0.001 s:2x2\n",
            "SAMPLE_PTS_ROUNDTRIP_FAILED",
        ),
        (
            "[Parsed_showinfo_1] config in time_base: 1/1000\n"
            "[Parsed_showinfo_1] n: 0 pts: 10 pts_time:0.01 s:2x2\n"
            "[Parsed_showinfo_1] n: 1 pts: 10 pts_time:0.01 s:2x2\n",
            "DUPLICATE_PTS",
        ),
        (
            "[Parsed_showinfo_1] config in time_base: 1/1000\n"
            "[Parsed_showinfo_1] n: 0 pts: 20 pts_time:0.02 s:2x2\n"
            "[Parsed_showinfo_1] n: 1 pts: 10 pts_time:0.01 s:2x2\n",
            "NON_MONOTONIC_PTS",
        ),
    ],
)
def test_stream_rgb_rejects_timebase_and_pts_violations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stderr: str, expected_error: str
):
    info = _stream_info(2, 2)
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x05" * 24, stderr, returncode=0)
    )
    with pytest.raises(ValueError, match=expected_error):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


def test_stream_rgb_rejects_nonzero_ffmpeg_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    info = _stream_info(2, 2)
    stderr = (
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x01" * 12, stderr, returncode=1)
    )
    with pytest.raises(subprocess.CalledProcessError):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


def test_stream_rgb_uses_showinfo_dimensions_when_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Simulate a rotated video where coded StreamInfo is 4x2 but auto-rotated frame is 2x4.
    info = _stream_info(4, 2)
    stderr = (
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x4\n"
    )
    raw = bytes(range(2 * 4 * 3))
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(raw, stderr, returncode=0)
    )
    frames = list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))
    assert len(frames) == 1
    assert (frames[0].width, frames[0].height) == (2, 4)
    assert frames[0].to_pil_image().size == (2, 4)


@pytest.mark.parametrize("banner", ["ffmpeg version N-123456-gabcdef", "ffmpeg version 10.0"])
def test_stream_rgb_rejects_unsupported_ffmpeg_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, banner: str
):
    info = _stream_info(2, 2)
    stderr = (
        f"{banner}\n"
        "[Parsed_showinfo_1] config in time_base: 1/1000\n"
        "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:2x2\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x01" * 12, stderr, returncode=0)
    )
    with pytest.raises(ValueError, match="UNSUPPORTED_FFMPEG_VERSION"):
        list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))


def test_stream_rgb_accepts_legacy_ffmpeg_banner_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    info = StreamInfo(
        stream_index=0,
        codec="h264",
        width=2,
        height=2,
        timebase_num=1,
        timebase_den=90000,
        duration_seconds=7201.0,
    )
    stderr = (
        "ffmpeg version 6.1.1 Copyright\n"
        "[Parsed_showinfo_1] config in time_base: 1/90000\n"
        "[Parsed_showinfo_1] n: 0 pts: 648000400 pts_time:7200 s:2x2\n"
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *a, **k: _FakePopen(b"\x02" * 12, stderr, returncode=0)
    )
    (frame,) = list(stream_one_pass_rgb(tmp_path / "v.mp4", 1.0, stream_info=info))
    assert frame.pts == 648000400
    assert frame.pts_time == 648000400 / 90000


@requires_ffmpeg
def test_stream_rgb_preserves_nonzero_source_origin(tmp_path: Path):
    source = tmp_path / "offset.nut"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "testsrc2=size=32x32:rate=25:duration=1", "-vf", "setpts=PTS+5/TB",
            "-c:v", "mpeg4", "-f", "nut", str(source),
        ],
        check=True,
    )
    info = probe_stream(source)
    png_frames = sample_one_pass(source, 0.2, tmp_path / "pngs", stream_info=info)
    raw_frames = list(stream_one_pass_rgb(source, 0.2, stream_info=info))
    assert len(raw_frames) == len(png_frames) > 0
    assert raw_frames[0].pts > 0
    for png_frame, raw_frame in zip(png_frames, raw_frames):
        assert raw_frame.pts == png_frame.pts
        assert raw_frame.pts_time == png_frame.pts_time
        with Image.open(png_frame.image_path) as im:
            assert raw_frame.rgb_bytes == im.convert("RGB").tobytes()


# ---------------------------------------------------------------------------
# 3. Bit-level pixel equivalence & deterministic parity across batch sizes
# ---------------------------------------------------------------------------


@requires_ffmpeg
@pytest.mark.parametrize("vfr", [False, True])
def test_raw_rgb_stream_matches_png_baseline_bit_for_bit(tmp_path: Path, vfr: bool):
    video = synth_video(
        tmp_path / ("vfr.mp4" if vfr else "cfr.mp4"),
        seconds=12.0, fps=10, size="64x48", colour="blue", vfr=vfr,
    )
    info = probe_stream(video)
    png_frames = sample_one_pass(video, 2.0, tmp_path / "pngs", stream_info=info)
    raw_frames = list(stream_one_pass_rgb(video, 2.0, stream_info=info))

    assert len(raw_frames) == len(png_frames) > 0
    for idx, (png_frame, raw_frame) in enumerate(zip(png_frames, raw_frames)):
        assert raw_frame.index == idx
        assert raw_frame.pts == png_frame.pts
        assert raw_frame.timebase_num == png_frame.timebase_num
        assert raw_frame.timebase_den == png_frame.timebase_den
        assert raw_frame.pts_time == pytest.approx(png_frame.pts_time, abs=1e-9)
        assert raw_frame.timestamp_human == png_frame.timestamp_human
        with Image.open(png_frame.image_path) as im:
            png_rgb = im.convert("RGB")
            assert (raw_frame.width, raw_frame.height) == png_rgb.size
            assert raw_frame.rgb_bytes == png_rgb.tobytes()


@requires_ffmpeg
@pytest.mark.parametrize("batch_size", [1, 8, 16, 32])
def test_streaming_index_parity_across_batch_sizes(tmp_path: Path, batch_size: int):
    # Generate a clip with > 16 samples (interval 0.5s over 10s -> ~20 samples)
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=10.0, fps=10, colour="red")
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=0.5)

    # Baseline via PNG staging path (explicitly non-PIL embedder hashing decoded RGB pixels)
    def png_pixel_embedder(paths):
        rows = []
        for p in paths:
            with Image.open(p) as im:
                digest = hashlib.sha256(im.convert("RGB").tobytes()).hexdigest()
                rows.append(deterministic_vector(digest))
        return np.stack(rows).astype(np.float32)

    base_gen = open_or_create_generation(tmp_path / "base", spec)
    base_res = index_one_source(video, base_gen, spec, png_pixel_embedder)
    assert base_res.disposition == "INDEXED"

    # Streaming path with configured batch_size
    stream_gen = open_or_create_generation(tmp_path / f"stream-b{batch_size}", spec)
    stream_embedder = _make_pil_image_embedder()
    stream_res = index_one_source(
        video, stream_gen, spec, stream_embedder, batch_size=batch_size
    )
    assert stream_res.disposition == "INDEXED"
    assert (stream_res.row_start, stream_res.row_end) == (base_res.row_start, base_res.row_end)
    assert all(b == batch_size for b in stream_embedder.batch_sizes_seen)

    conn_base = connect_db(base_gen)
    conn_stream = connect_db(stream_gen)
    try:
        base_samples = conn_base.execute(
            "SELECT row_id, pts, timebase_num, timebase_den, pts_time FROM samples ORDER BY row_id"
        ).fetchall()
        stream_samples = conn_stream.execute(
            "SELECT row_id, pts, timebase_num, timebase_den, pts_time FROM samples ORDER BY row_id"
        ).fetchall()
    finally:
        conn_base.close()
        conn_stream.close()

    assert [tuple(r) for r in stream_samples] == [tuple(r) for r in base_samples]

    base_vecs = np.frombuffer(base_gen.vectors.read_bytes(), dtype="<f4").reshape(-1, 768)
    stream_vecs = np.frombuffer(stream_gen.vectors.read_bytes(), dtype="<f4").reshape(-1, 768)
    assert stream_vecs.shape == base_vecs.shape
    np.testing.assert_allclose(stream_vecs, base_vecs, rtol=0, atol=1e-6)
    cosines = np.sum(stream_vecs * base_vecs, axis=1)
    assert np.all(cosines > 0.999999)


# ---------------------------------------------------------------------------
# 4. Bounded queue enforcement (frame count & byte budget)
# ---------------------------------------------------------------------------


def test_byte_bounded_queue_enforces_frame_and_byte_caps_and_aborts_cleanly():
    q = _ByteBoundedQueue(max_frames=3, max_bytes=100)
    assert q.put("f0", 60) is True
    assert q.current_bytes == 60

    # Second item of 60 bytes would exceed 100 bytes, so put() must block until get().
    put_done = threading.Event()

    def producer():
        assert q.put("f1", 60) is True
        put_done.set()

    t = threading.Thread(target=producer)
    t.start()
    time.sleep(0.05)
    assert not put_done.is_set(), "byte budget did not block producer"
    assert q.get() == "f0"
    assert put_done.wait(timeout=2.0)
    t.join(timeout=2.0)
    assert q.get() == "f1"
    assert q.current_bytes == 0

    # Verify abort unblocks a waiting consumer immediately.
    got = []

    def consumer():
        got.append(q.get())

    c = threading.Thread(target=consumer)
    c.start()
    time.sleep(0.05)
    q.abort()
    c.join(timeout=2.0)
    assert not c.is_alive()
    assert len(got) == 1


@requires_ffmpeg
def test_streaming_pipeline_succeeds_with_tight_queue_caps(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "tight.mp4", seconds=10.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=1.0)
    generation = open_or_create_generation(tmp_path / "idx", spec)
    embedder = _make_pil_image_embedder()

    # queue_max_bytes=1 forces strict single-frame byte budget without deadlock.
    result = index_one_source(
        video, generation, spec, embedder,
        batch_size=4, queue_max_frames=2, queue_max_bytes=1,
    )
    assert result.disposition == "INDEXED"
    assert result.row_end is not None and result.row_end >= 5


# ---------------------------------------------------------------------------
# 5. Configurable batch_size & opt-in per-batch MPS sync
# ---------------------------------------------------------------------------


def _install_fake_torch(monkeypatch: pytest.MonkeyPatch):
    mps_sync_calls: list[int] = []

    class _FakeMPS:
        @staticmethod
        def synchronize():
            mps_sync_calls.append(1)

    fake_torch = SimpleNamespace(
        device=lambda d: d,
        inference_mode=lambda: nullcontext(),
        mps=_FakeMPS(),
        backends=SimpleNamespace(mps=SimpleNamespace(is_built=lambda: True, is_available=lambda: True)),
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    return mps_sync_calls


class _StubTensor:
    def __init__(self, rows: int, dim: int):
        self._arr = np.ones((rows, dim), dtype=np.float32)

    def detach(self):
        return self

    def to(self, _device):
        return self

    def float(self):
        return self

    def numpy(self):
        return self._arr


def test_embedding_embed_images_skips_per_batch_mps_sync_by_default(
    monkeypatch: pytest.MonkeyPatch,
):
    mps_sync_calls = _install_fake_torch(monkeypatch)
    batch_lengths: list[int] = []

    class _Proc:
        def __call__(self, *, images, return_tensors):
            batch_lengths.append(len(images))
            return {"pixel_values": images}

    class _Model:
        def get_image_features(self, **kwargs):
            return SimpleNamespace(pooler_output=_StubTensor(len(kwargs["pixel_values"]), 768))

    session = embedding_module.LocalSiglipSession(
        adapter=SimpleNamespace(processor=_Proc(), model=_Model()),
        device="mps",
        dimension=768,
    )
    pil_images = [Image.new("RGB", (8, 8), (i, 0, 0)) for i in range(10)]

    # Default synchronize=False -> 0 per-batch MPS syncs across 3 batches (4+4+2)
    vecs = embedding_module.embed_images(session, pil_images, batch_size=4)
    assert vecs.shape == (10, 768)
    assert batch_lengths == [4, 4, 2]
    assert len(mps_sync_calls) == 0

    # Explicit synchronize=True -> 1 MPS sync per batch (3 calls)
    embedding_module.embed_images(session, pil_images, batch_size=4, synchronize=True)
    assert len(mps_sync_calls) == 3

    # Source-boundary synchronize() -> +1 call
    session.synchronize()
    assert len(mps_sync_calls) == 4


def test_authentic_siglip2_session_batch_size_and_sync_control(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    mps_sync_calls = _install_fake_torch(monkeypatch)
    batch_lengths: list[int] = []

    class _Proc:
        def __call__(self, *, images, return_tensors):
            batch_lengths.append(len(images))
            return {"pixel_values": images}

    class _Model:
        def get_image_features(self, **kwargs):
            return SimpleNamespace(pooler_output=_StubTensor(len(kwargs["pixel_values"]), 768))

    session = siglip2_native.AuthenticSiglip2Session(
        profile=None,  # type: ignore[arg-type]
        runtime_identity="test-siglip2",
        model=_Model(),
        processor=_Proc(),
        device="mps",
        model_root=tmp_path,
        dimension=768,
    )
    pil_images = [Image.new("RGB", (8, 8), (0, i, 0)) for i in range(9)]

    vecs = session.embed_images(pil_images, batch_size=3)
    assert vecs.shape == (9, 768)
    assert batch_lengths == [3, 3, 3]
    assert len(mps_sync_calls) == 0

    session.embed_images(pil_images, batch_size=3, synchronize=True)
    assert len(mps_sync_calls) == 3

    session.synchronize()
    assert len(mps_sync_calls) == 4


def test_invalid_batch_size_and_queue_params_fail_closed(tmp_path: Path):
    spec = make_spec()
    gen = open_or_create_generation(tmp_path / "idx", spec)
    for bad in (0, -4, True, False):
        with pytest.raises(ValueError, match="INVALID_BATCH_SIZE"):
            index_one_source(tmp_path / "v.mp4", gen, spec, _make_pil_image_embedder(), batch_size=bad)
        with pytest.raises(ValueError, match="INVALID_BATCH_SIZE"):
            index_inputs(tmp_path, tmp_path / "idx2", spec, _make_pil_image_embedder(), batch_size=bad)


def test_cli_parser_exposes_batch_size_and_profile_sync():
    parser = cli_module.build_parser()
    args = parser.parse_args([
        "index",
        "--input", "/tmp/in.mp4",
        "--index-root", "/tmp/idx",
        "--model-root", "/tmp/model",
        "--weights-sha256", "a" * 64,
        "--batch-size", "16",
        "--profile-sync",
    ])
    assert args.batch_size == 16
    assert args.profile_sync is True


# ---------------------------------------------------------------------------
# 6. Failure-injection tests (no deadlock, clean staging, COMPLETE preserved)
# ---------------------------------------------------------------------------


@requires_ffmpeg
@pytest.mark.parametrize("failure_mode", ["producer", "thumbnail", "embedder", "ffmpeg_exit"])
def test_failure_injection_drains_without_deadlock_and_preserves_complete_sources(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure_mode: str
):
    good_video = synth_video(tmp_path / "media" / "a-good.mp4", seconds=10.0, colour="red")
    bad_video = synth_video(tmp_path / "media" / "b-fail.mp4", seconds=10.0, colour="blue")
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=1.0)
    generation = open_or_create_generation(tmp_path / "idx", spec)

    # First index a-good.mp4 cleanly.
    good_result = index_one_source(good_video, generation, spec, _make_pil_image_embedder())
    assert good_result.disposition == "INDEXED"
    good_sha = sha256_file(good_video)
    vectors_before = generation.vectors.read_bytes()
    conn = connect_db(generation)
    counts_before = read_committed_counts(conn)
    conn.close()

    # Inject failure for b-fail.mp4.
    embedder = _make_pil_image_embedder()
    if failure_mode == "producer":
        real_stream = media_module.stream_one_pass_rgb

        def crashing_stream(*args, **kwargs):
            for idx, frame in enumerate(real_stream(*args, **kwargs)):
                yield frame
                if idx == 1:
                    raise RuntimeError("INJECTED_PRODUCER_CRASH")

        monkeypatch.setattr(indexer_module, "stream_one_pass_rgb", crashing_stream)
    elif failure_mode == "thumbnail":
        def crashing_thumb(*args, **kwargs):
            raise OSError("INJECTED_THUMBNAIL_CRASH")

        monkeypatch.setattr(indexer_module, "make_thumbnail_from_image", crashing_thumb)
    elif failure_mode == "embedder":
        def crashing_embedder(images, *, batch_size=8, synchronize=False):
            raise RuntimeError("INJECTED_EMBEDDER_CRASH")

        crashing_embedder.accepts_pil_images = True  # type: ignore[attr-defined]
        embedder = crashing_embedder
    elif failure_mode == "ffmpeg_exit":
        def failing_popen(*args, **kwargs):
            stderr = (
                "[Parsed_showinfo_1] config in time_base: 1/1000\n"
                "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0 s:64x48\n"
            )
            return _FakePopen(b"\x00" * (64 * 48 * 3), stderr, returncode=1)

        monkeypatch.setattr(subprocess, "Popen", failing_popen)

    bad_result = index_one_source(
        bad_video, generation, spec, embedder, batch_size=2, queue_max_frames=2
    )
    assert bad_result.disposition == "FAILED"
    assert bad_result.row_start is None and bad_result.row_end is None
    assert bad_result.error

    # Staging must be completely cleaned up.
    assert list(generation.staging.iterdir()) == []

    # Previously COMPLETE source and vectors.f32 must be completely uncorrupted.
    assert generation.vectors.read_bytes() == vectors_before
    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn) == counts_before
        good_row = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?", (good_sha,)
        ).fetchone()
        assert (good_row["state"], good_row["active"]) == ("COMPLETE", 1)
        bad_row = conn.execute(
            "SELECT state, active FROM source_objects WHERE source_sha256=?",
            (sha256_file(bad_video),),
        ).fetchone()
        assert bad_row is not None
        assert (bad_row["state"], bad_row["active"]) == ("FAILED", 0)
    finally:
        conn.close()
