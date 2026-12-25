"""Unit and failure-injection tests for stream-hash-before-copy in indexer.py.

These tests exercise ``_observe_source_locator``, ``_copy_source_snapshot``,
and ``index_one_source`` using stubbed media decode/thumbnail hooks so they run
deterministically in environments without ``ffmpeg``.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.indexer as indexer_module
from persistent_local_index.indexer import (
    _copy_source_snapshot,
    _observe_source_locator,
    index_one_source,
)
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import open_or_create_generation


def _make_spec():
    space = SemanticSpace(
        model_identity="google/siglip2-base-patch16-384",
        frozen_revision="synthetic-test-rev",
        weights_sha256="a" * 64,
        processor_digest="proc-test",
        image_preprocessing_digest="img-prep-test",
        text_preprocessing_contract="text-prep-test",
        embedding_dim=16,
        dtype="float32",
        normalization="l2",
    )
    return build_generation_spec(space, sampling_interval_seconds=1.0)


def _stub_media_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_probe(video: Path, *, stream_index: int | None = None) -> StreamInfo:
        return StreamInfo(
            stream_index=0,
            codec="h264",
            width=64,
            height=64,
            timebase_num=1,
            timebase_den=1000,
            duration_seconds=2.0,
        )

    def fake_sample(video: Path, every_seconds: float, staging_dir: Path, *, stream_index: int | None = None):
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame_path = staging_dir / "000000.jpg"
        frame_path.write_bytes(b"synthetic-frame-bytes")
        return [
            SampledFrame(
                pts=0,
                pts_time=0.0,
                timebase_num=1,
                timebase_den=1000,
                timestamp_human="00:00:00.000",
                image_path=frame_path,
            )
        ]

    def fake_thumb(src: Path, dst: Path) -> None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(b"thumb")

    monkeypatch.setattr(indexer_module, "probe_stream", fake_probe)
    monkeypatch.setattr(indexer_module, "sample_one_pass", fake_sample)
    monkeypatch.setattr(indexer_module, "make_thumbnail", fake_thumb)


def _fake_embedder(paths):
    row = np.full(16, 1.0 / np.sqrt(16), dtype=np.float32)
    return np.stack([row for _ in paths])


def test_complete_unchanged_and_duplicate_skip_copy_fsync_and_second_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Already-COMPLETE unchanged/duplicate sources do 1 streaming read, 0 staging writes, 0 staging fsyncs."""
    _stub_media_pipeline(monkeypatch)
    index_root = tmp_path / "index"
    spec = _make_spec()
    generation = open_or_create_generation(index_root, spec)

    source = tmp_path / "media" / "clip.mp4"
    source.parent.mkdir(parents=True)
    payload = b"ABCD" * (384 * 1024)  # 1.5 MiB (> 1 MiB chunk size)
    source.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()

    first = index_one_source(source, generation, spec, _fake_embedder)
    assert first.disposition == "INDEXED"
    assert first.source_sha256 == expected_sha

    duplicate = tmp_path / "media" / "clip-copy.mp4"
    shutil.copy2(source, duplicate)

    # Instrument copy, fsync, sha256_file, and _observe_source_locator for unchanged & duplicate passes.
    copy_calls: list[Path] = []
    observe_calls: list[Path] = []
    sha256_file_calls: list[Path] = []
    fsync_calls: list[int] = []

    real_copy = indexer_module._copy_source_snapshot
    real_observe = indexer_module._observe_source_locator
    real_sha256_file = indexer_module.sha256_file
    real_fsync = os.fsync

    def tracking_copy(locator: Path, snapshot: Path, **kwargs):
        copy_calls.append(Path(locator))
        return real_copy(locator, snapshot, **kwargs)

    def tracking_observe(locator: Path):
        observe_calls.append(Path(locator))
        return real_observe(locator)

    def tracking_sha256_file(path: Path) -> str:
        sha256_file_calls.append(Path(path))
        return real_sha256_file(path)

    def tracking_fsync(fd: int) -> None:
        fsync_calls.append(fd)
        return real_fsync(fd)

    monkeypatch.setattr(indexer_module, "_copy_source_snapshot", tracking_copy)
    monkeypatch.setattr(indexer_module, "_observe_source_locator", tracking_observe)
    monkeypatch.setattr(indexer_module, "sha256_file", tracking_sha256_file)
    monkeypatch.setattr(os, "fsync", tracking_fsync)

    unchanged = index_one_source(source, generation, spec, _fake_embedder)
    assert unchanged.disposition == "SKIPPED_UNCHANGED"
    assert unchanged.source_sha256 == expected_sha
    assert observe_calls == [source]
    assert copy_calls == []
    assert sha256_file_calls == []
    assert fsync_calls == []

    reused = index_one_source(duplicate, generation, spec, _fake_embedder)
    assert reused.disposition == "REUSED_DUPLICATE"
    assert reused.source_sha256 == expected_sha
    assert observe_calls == [source, duplicate]
    assert copy_calls == []
    assert sha256_file_calls == []
    assert fsync_calls == []


def test_new_source_copy_computes_sha256_in_single_streaming_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_copy_source_snapshot computes SHA-256 during the copy loop without re-reading the snapshot."""
    source = tmp_path / "new.mp4"
    payload = b"01234567" * (200 * 1024)  # ~1.6 MiB
    source.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()

    def forbidden_sha256_file(path: Path) -> str:
        raise AssertionError(f"sha256_file must not be called to re-hash snapshot: {path}")

    monkeypatch.setattr(indexer_module, "sha256_file", forbidden_sha256_file)

    snapshot = tmp_path / "staging" / "source.snapshot"
    observation, fingerprint = _copy_source_snapshot(
        source, snapshot, expected_sha256=expected_sha,
    )
    assert observation.source_sha256 == expected_sha
    assert snapshot.read_bytes() == payload
    assert fingerprint[2] == len(payload)


def test_observe_source_locator_fails_closed_on_mid_read_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Concurrent source modification during pre-check raises SOURCE_CHANGED_DURING_SNAPSHOT."""
    source = tmp_path / "mutating.mp4"
    source.write_bytes(b"initial-bytes")
    real_fingerprint = indexer_module._source_stat_fingerprint
    calls = 0

    def mutated_after_read(video: Path):
        nonlocal calls
        calls += 1
        fp = real_fingerprint(video)
        if calls >= 2:
            return (fp[0], fp[1], fp[2] + 1, fp[3], fp[4])
        return fp

    monkeypatch.setattr(indexer_module, "_source_stat_fingerprint", mutated_after_read)
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        _observe_source_locator(source)


def test_copy_source_snapshot_rejects_digest_mismatch_and_mid_copy_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Mid-copy modification or digest drift fails closed with SOURCE_CHANGED_DURING_SNAPSHOT."""
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"original-payload")
    snapshot = tmp_path / "staging" / "source.snapshot"

    # Digest mismatch against pre-check digest fails closed.
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        _copy_source_snapshot(source, snapshot, expected_sha256="0" * 64)

    # Stat fingerprint drift between pre-check and copy fails closed.
    real_fp = indexer_module._source_stat_fingerprint(source)
    wrong_fp = (real_fp[0], real_fp[1], real_fp[2] + 10, real_fp[3], real_fp[4])
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        _copy_source_snapshot(source, snapshot, expected_fingerprint=wrong_fp)


def test_complete_fast_path_rejects_locator_change_before_upsert(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If locator stat fingerprint changes after streaming read on COMPLETE path, fail closed."""
    _stub_media_pipeline(monkeypatch)
    index_root = tmp_path / "index"
    spec = _make_spec()
    generation = open_or_create_generation(index_root, spec)

    source = tmp_path / "media" / "clip.mp4"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"video-content-12345")

    first = index_one_source(source, generation, spec, _fake_embedder)
    assert first.disposition == "INDEXED"

    real_fp = indexer_module._source_stat_fingerprint
    call_count = 0

    def drift_on_third_stat(video: Path):
        nonlocal call_count
        call_count += 1
        fp = real_fp(video)
        # Calls 1 and 2 happen inside _observe_source_locator; call 3 is the COMPLETE recheck.
        if call_count >= 3:
            return (fp[0], fp[1], fp[2], fp[3] + 1, fp[4])
        return fp

    monkeypatch.setattr(indexer_module, "_source_stat_fingerprint", drift_on_third_stat)
    result = index_one_source(source, generation, spec, _fake_embedder)
    assert result.disposition == "FAILED"
    assert "SOURCE_CHANGED_DURING_INDEXING" in (result.error or "")
