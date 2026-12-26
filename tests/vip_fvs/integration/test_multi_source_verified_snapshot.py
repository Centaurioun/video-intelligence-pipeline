"""Integration tests for pre-staged verified immutable snapshots in multi-source indexing."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

import persistent_local_index.indexer as persistent_indexer
from persistent_local_index.embedding import DeferredEncoder
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import connect_db, open_or_create_generation
from tests.vip_fvs.fixtures.multi_source_indexing import entry as _entry, manifest as _manifest
from tests.vip_fvs.integration.test_multi_source_indexing import (
    _Engine,
    _api,
    _invoke,
    _persistent_harness,
)
from vip_fvs.semantic_index import VerifiedSourceSnapshot


def _apply_tamper(source: Path, tmp_path: Path, mode: str, original: bytes) -> None:
    if mode == "mutate":
        source.write_bytes(b"tampered-bytes-before-staging")
        return
    if mode == "symlink":
        target = tmp_path / "symlink-target.mp4"
        target.write_bytes(original)
        source.unlink()
        source.symlink_to(target)
        return
    os.link(source, tmp_path / "hardlink-alias.mp4")


def _apply_post_stage_mutation(source: Path, tmp_path: Path, mode: str, tampered: bytes) -> None:
    if mode == "mutate":
        source.write_bytes(tampered)
        os.utime(source, ns=(1_800_000_000_000_000_000, 1_800_000_000_000_000_000))
        return
    other = tmp_path / "other.mp4"
    other.write_bytes(tampered)
    source.unlink()
    source.symlink_to(other)


def _read_indexed_rows(index_root: Path, space, source: Path) -> tuple[tuple, tuple]:
    generation = open_or_create_generation(index_root, build_generation_spec(space))
    conn = connect_db(generation)
    try:
        loc_row = conn.execute(
            "SELECT path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at "
            "FROM source_locations WHERE path=?",
            (str(source),),
        ).fetchone()
        obj_row = conn.execute(
            "SELECT source_sha256, state, active FROM source_objects"
        ).fetchone()
    finally:
        conn.close()
    return tuple(loc_row), tuple(obj_row)


def _make_snapshot(snap: Path, source_path: Path, payload: bytes) -> VerifiedSourceSnapshot:
    return VerifiedSourceSnapshot(
        snapshot_path=snap,
        source_path=source_path,
        source_sha256=hashlib.sha256(payload).hexdigest(),
        last_observed_size=len(payload),
        last_observed_mtime_ns=1,
        last_observed_at="2026-01-01T00:00:00+00:00",
    )


@pytest.mark.parametrize("tamper_mode", ["mutate", "symlink", "hardlink"])
def test_persistent_pre_staging_tamper_fails_closed_with_zero_persisted_rows(
    tmp_path: Path, monkeypatch, tamper_mode: str,
):
    source = tmp_path / "source.mp4"
    original = b"authorized-original-bytes"
    source.write_bytes(original)
    entry = _entry(source, "rev-tamper", original)
    _apply_tamper(source, tmp_path, tamper_mode, original)

    index_root = tmp_path / "index"
    engine, space, embed, observed = _persistent_harness(monkeypatch, index_root=index_root)
    index_source_calls = []
    original_index_source = engine.index_source

    def spy_index_source(*args, **kwargs):
        index_source_calls.append((args, kwargs))
        return original_index_source(*args, **kwargs)

    monkeypatch.setattr(engine, "index_source", spy_index_source)
    result = _api()(
        _manifest((entry,)),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=embed,
        authorize_source=lambda _entry: True,
    )

    assert index_source_calls == []
    assert observed == []
    assert result.results[0].disposition in {"REFUSED", "FAILED"}
    assert not (index_root / "generations").exists()


def _assert_observed_only_snapshot(observed: list, source: Path, original: bytes) -> None:
    assert observed
    for _kind, path, payload in observed:
        assert path != source
        assert payload == original


@pytest.mark.parametrize("post_stage_mode", ["mutate", "symlink"])
def test_persistent_post_staging_external_mutation_indexes_only_verified_snapshot(
    tmp_path: Path, monkeypatch, post_stage_mode: str,
):
    source = tmp_path / "source.mp4"
    original = b"verified-snapshot-payload"
    tampered = b"tampered-after-staging-different-size"
    source.write_bytes(original)
    os.utime(source, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
    observed_size, observed_mtime_ns = source.stat().st_size, source.stat().st_mtime_ns
    entry = _entry(source, "rev-post-stage", original)

    index_root = tmp_path / "index"
    engine, space, embed, observed = _persistent_harness(monkeypatch, index_root=index_root)
    original_index_one = persistent_indexer.index_one_source
    captured_snapshots = []

    def mutate_before_index_one(*args, **kwargs):
        captured_snapshots.append(kwargs.get("verified_snapshot"))
        _apply_post_stage_mutation(source, tmp_path, post_stage_mode, tampered)
        return original_index_one(*args, **kwargs)

    monkeypatch.setattr(persistent_indexer, "index_one_source", mutate_before_index_one)
    monkeypatch.setattr(
        persistent_indexer,
        "_copy_source_snapshot",
        lambda *_a, **_kw: pytest.fail("_copy_source_snapshot must not run with verified_snapshot"),
    )
    monkeypatch.setattr(
        persistent_indexer,
        "_check_locator_for_change_detection",
        lambda *_a, **_kw: pytest.fail("_check_locator_for_change_detection must not run"),
    )
    monkeypatch.setattr(persistent_indexer, "_utc_now", lambda: "T_OBS_STAGED")

    result = _api()(
        _manifest((entry,)),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=embed,
        authorize_source=lambda _entry: True,
    )

    assert result.results[0].disposition == "INDEXED"
    assert len(captured_snapshots) == 1
    assert captured_snapshots[0] is not None
    assert not captured_snapshots[0].snapshot_path.exists()
    _assert_observed_only_snapshot(observed, source, original)

    loc_row, obj_row = _read_indexed_rows(index_root, space, source)
    expected_sha = hashlib.sha256(original).hexdigest()
    assert loc_row == (str(source), expected_sha, observed_size, observed_mtime_ns, "T_OBS_STAGED")
    assert obj_row == (expected_sha, "COMPLETE", 1)


@pytest.mark.parametrize("should_fail", [False, True])
def test_staged_snapshot_is_deleted_on_success_and_engine_failure(
    tmp_path: Path, should_fail: bool,
):
    source = tmp_path / "source.mp4"
    payload = b"cleanup-check-payload"
    source.write_bytes(payload)
    entry = _entry(source, "rev-cleanup", payload)
    seen_snapshots = []

    class RecordingEngine(_Engine):
        def index_source(self, *args, **kwargs):
            verified_snapshot = kwargs.get("verified_snapshot")
            assert verified_snapshot is not None
            assert verified_snapshot.snapshot_path.is_file()
            assert (verified_snapshot.snapshot_path.stat().st_mode & 0o222) == 0
            seen_snapshots.append(verified_snapshot.snapshot_path)
            if should_fail:
                raise RuntimeError("injected-engine-failure")
            return super().index_source(*args, **kwargs)

    result = _invoke(_manifest((entry,)), RecordingEngine(), tmp_path / "index", lambda _e: True)
    assert result.results[0].disposition == ("FAILED" if should_fail else "INDEXED")
    assert len(seen_snapshots) == 1
    assert not seen_snapshots[0].exists()
    assert not seen_snapshots[0].parent.exists()


def test_index_multi_source_manifest_fails_closed_when_engine_lacks_verified_snapshot_kwarg(
    tmp_path: Path,
):
    source = tmp_path / "source.mp4"
    payload = b"unsupported-engine-payload"
    source.write_bytes(payload)
    entry = _entry(source, "rev-unsupported", payload)
    calls = []

    class LegacyEngine:
        def build_generation_spec(self, space):
            calls.append("build")
            return SimpleNamespace(generation_id="g", space_id="s")

        def index_source(self, input_path, index_root, spec, image_embedder):
            calls.append("index")
            return SimpleNamespace(
                path=str(input_path), source_sha256=entry.source_sha256,
                disposition="INDEXED", row_start=0, row_end=1, error=None,
            )

    with pytest.raises(ValueError, match="ENGINE_VERIFIED_SNAPSHOT_UNSUPPORTED"):
        _invoke(_manifest((entry,)), LegacyEngine(), tmp_path / "index", lambda _e: True)
    assert calls == []


def test_index_inputs_rejects_invalid_verified_snapshots_and_directories(
    tmp_path: Path, monkeypatch,
):
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    snap = tmp_path / "stage.snapshot"
    payload = b"snapshot-bytes"
    snap.write_bytes(payload)

    index_root = tmp_path / "index"
    _engine, space, embed, _observed = _persistent_harness(monkeypatch, index_root=index_root)
    spec = build_generation_spec(space)

    with pytest.raises(ValueError, match="VERIFIED_SNAPSHOT_DIRECTORY_INPUT_REFUSED"):
        persistent_indexer.index_inputs(
            media_dir, index_root, spec, embed,
            verified_snapshot=_make_snapshot(snap, media_dir, payload),
        )

    source_file = media_dir / "clip.mp4"
    with pytest.raises(ValueError, match="VERIFIED_SNAPSHOT_SOURCE_PATH_MISMATCH"):
        persistent_indexer.index_inputs(
            media_dir / "other.mp4", index_root, spec, embed,
            verified_snapshot=_make_snapshot(snap, source_file, payload),
        )

    snap_link = tmp_path / "stage_link.snapshot"
    snap_link.symlink_to(snap)
    with pytest.raises(ValueError, match="VERIFIED_SNAPSHOT_SYMLINK_REFUSED"):
        persistent_indexer.index_inputs(
            source_file, index_root, spec, embed,
            verified_snapshot=_make_snapshot(snap_link, source_file, payload),
        )


def test_index_inputs_bypasses_unchanged_inputs_when_verified_snapshot_supplied(
    tmp_path: Path, monkeypatch,
):
    snap = tmp_path / "stage.snapshot"
    payload = b"snapshot-bytes"
    snap.write_bytes(payload)
    source_file = tmp_path / "clip.mp4"

    index_root = tmp_path / "index"
    _engine, space, embed, _observed = _persistent_harness(monkeypatch, index_root=index_root)
    spec = build_generation_spec(space)

    monkeypatch.setattr(
        persistent_indexer,
        "_unchanged_inputs",
        lambda *_a, **_kw: pytest.fail("_unchanged_inputs must be bypassed with verified_snapshot"),
    )
    summary = persistent_indexer.index_inputs(
        source_file,
        index_root,
        spec,
        DeferredEncoder(lambda: embed),
        verified_snapshot=_make_snapshot(snap, source_file, payload),
    )
    assert summary.indexed == 1
    assert summary.results[0].path == str(source_file)
