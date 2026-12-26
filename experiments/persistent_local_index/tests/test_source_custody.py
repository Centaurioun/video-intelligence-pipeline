"""Synthetic security regressions for source discovery and snapshot custody."""
from __future__ import annotations

import os
import subprocess
import stat
import math
import shutil
from types import SimpleNamespace
from pathlib import Path

import pytest

from persistent_local_index.indexer import (
    _copy_source_snapshot,
    _discover_inputs_with_identity,
    discover_inputs,
)
from persistent_local_index.storage import open_or_create_generation
from persistent_local_index.model_space import build_generation_spec

from conftest import make_spec


@pytest.fixture(autouse=True)
def deny_external_processes(monkeypatch):
    """Fail closed if this test file or its fixtures try to launch a child."""
    def denied(*_args, **_kwargs):
        raise AssertionError("EXTERNAL_PROCESS_EXECUTION_PROHIBITED_IN_SOURCE_CUSTODY_TESTS")

    monkeypatch.setattr(subprocess, "Popen", denied)
    monkeypatch.setattr(os, "system", denied)
    for name in (
        "posix_spawn", "posix_spawnp", "spawnl", "spawnle", "spawnlp", "spawnlpe",
        "spawnv", "spawnve", "spawnvp", "spawnvpe", "fork", "forkpty",
    ):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, denied)


def _synthetic_source_and_generation(tmp_path: Path):
    source_root = tmp_path / "sources"
    source_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic snapshot source bytes")
    spec = make_spec()
    generation = open_or_create_generation(tmp_path / "index", spec)
    return source, spec, generation


def test_discovery_keeps_selected_root_under_writable_ancestor(tmp_path: Path):
    """A source tree can be externally writable while its opened identity is bound."""
    ancestor = tmp_path / "writable-ancestor"
    root = ancestor / "private-root"
    root.mkdir(parents=True)
    (root / "clip.mp4").write_bytes(b"synthetic")
    ancestor.chmod(0o777)

    assert discover_inputs(root) == (root.resolve() / "clip.mp4",)


def test_discovery_canonicalizes_selected_root_alias(tmp_path: Path):
    real = tmp_path / "real-root"
    real.mkdir()
    (real / "clip.mp4").write_bytes(b"synthetic")
    alias = tmp_path / "selected-root"
    alias.symlink_to(real, target_is_directory=True)

    assert discover_inputs(alias) == (real.resolve() / "clip.mp4",)


@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="requires no-follow open support")
def test_discovery_does_not_follow_symlinked_media_leaf(tmp_path: Path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"synthetic")
    (root / "clip.mp4").symlink_to(outside)
    assert discover_inputs(root) == ()


def test_snapshot_captures_the_discovered_single_link_object(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic source bytes")
    before = source.read_bytes()
    with _discover_inputs_with_identity(source_root) as discovered:
        assert len(discovered.sources) == 1
        item = discovered.sources[0]
        observation, _fingerprint = _copy_source_snapshot(
            item.path, destination_root / "source.snapshot", item.identity,
            discovery=discovered, discovered_source=item,
        )
    assert (destination_root / "source.snapshot").read_bytes() == before
    assert source.read_bytes() == before
    assert observation.last_observed_size == len(before)


def test_snapshot_refuses_replacement_after_discovery(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"authorized synthetic bytes")
    with _discover_inputs_with_identity(source_root) as discovered:
        replacement = source_root / "replacement.tmp"
        replacement.write_bytes(b"replacement synthetic bytes")
        replacement.replace(source)

        with pytest.raises(ValueError, match="SOURCE_REPLACED_AFTER_DISCOVERY"):
            item = discovered.sources[0]
            _copy_source_snapshot(
                item.path, destination_root / "source.snapshot", item.identity,
                discovery=discovered, discovered_source=item,
            )
    assert not (destination_root / "source.snapshot").exists()


def test_root_path_replacement_cannot_redirect_discovered_capture(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"authorized synthetic bytes")
    moved = tmp_path / "opened-root"

    with _discover_inputs_with_identity(source_root) as discovered:
        item = discovered.sources[0]
        source_root.rename(moved)
        source_root.mkdir()
        (source_root / "clip.mp4").write_bytes(b"replacement root bytes")
        with pytest.raises(ValueError, match="SOURCE_ROOT_CHANGED_DURING_SNAPSHOT"):
            _copy_source_snapshot(
                item.path, destination_root / "source.snapshot", item.identity,
                discovery=discovered, discovered_source=item,
            )
    assert not (destination_root / "source.snapshot").exists()
    assert (source_root / "clip.mp4").read_bytes() == b"replacement root bytes"


def test_nested_parent_replacement_is_refused_before_capture(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    nested = source_root / "nested"
    nested.mkdir(parents=True)
    destination_root.mkdir()
    source = nested / "clip.mp4"
    source.write_bytes(b"original nested bytes")

    with _discover_inputs_with_identity(source_root) as discovered:
        item = discovered.sources[0]
        moved = source_root / "moved-nested"
        nested.rename(moved)
        nested.mkdir()
        (nested / "clip.mp4").write_bytes(b"replacement nested bytes")
        with pytest.raises(ValueError, match="SOURCE_PARENT_MOVED_OUTSIDE_ROOT"):
            _copy_source_snapshot(
                item.path, destination_root / "source.snapshot", item.identity,
                discovery=discovered, discovered_source=item,
            )
    assert not (destination_root / "source.snapshot").exists()


def test_same_inode_source_mutation_during_copy_is_refused(tmp_path: Path, monkeypatch):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"original synthetic bytes")
    real_read = os.read
    mutated = False

    def mutate_after_read(fd: int, size: int) -> bytes:
        nonlocal mutated
        payload = real_read(fd, size)
        if payload and not mutated:
            mutated = True
            writer = os.open(source, os.O_WRONLY)
            try:
                os.pwrite(writer, b"modified synthetic bytes", 0)
                os.fsync(writer)
            finally:
                os.close(writer)
        return payload

    monkeypatch.setattr(os, "read", mutate_after_read)
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        _copy_source_snapshot(source, destination_root / "source.snapshot")
    assert source.read_bytes() == b"modified synthetic bytes"
    assert not (destination_root / "source.snapshot").exists()


def test_snapshot_refuses_hardlink_without_publishing_artifact(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic hardlink source")
    (source_root / "second-name.mp4").hardlink_to(source)
    with _discover_inputs_with_identity(source_root) as discovered:
        chosen = next(item for item in discovered.sources if item.path.name == "clip.mp4")
        with pytest.raises(ValueError, match="SOURCE_HARDLINK_OR_TYPE_REFUSED"):
            _copy_source_snapshot(
                chosen.path, destination_root / "source.snapshot", chosen.identity,
                discovery=discovered, discovered_source=chosen,
            )
    assert not (destination_root / "source.snapshot").exists()


def test_snapshot_destination_symlink_does_not_modify_target(tmp_path: Path):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic source")
    sentinel = tmp_path / "sentinel.bin"
    sentinel.write_bytes(b"preserve destination target")
    (destination_root / "source.snapshot").symlink_to(sentinel)

    with pytest.raises(ValueError, match="SNAPSHOT_DESTINATION_NOT_CUSTODIED"):
        _copy_source_snapshot(source, destination_root / "source.snapshot")
    assert sentinel.read_bytes() == b"preserve destination target"


def test_snapshot_refuses_destination_parent_replacement_and_cleans_own_file(
    tmp_path: Path, monkeypatch
):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic source")
    moved = tmp_path / "staging-opened"
    real_open = os.open
    replaced = False

    def replace_before_destination_open(name, flags, *args, **kwargs):
        nonlocal replaced
        if name == "source.snapshot" and not replaced:
            replaced = True
            destination_root.rename(moved)
            destination_root.mkdir()
        return real_open(name, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", replace_before_destination_open)
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        _copy_source_snapshot(source, destination_root / "source.snapshot")
    assert list(moved.iterdir()) == []
    assert list(destination_root.iterdir()) == []


def test_snapshot_exception_closes_all_acquired_descriptors(tmp_path: Path, monkeypatch):
    source_root = tmp_path / "sources"
    destination_root = tmp_path / "staging"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic source")
    real_open = os.open
    real_close = os.close
    acquired: set[int] = set()

    def tracked_open(*args, **kwargs):
        descriptor = real_open(*args, **kwargs)
        acquired.add(descriptor)
        return descriptor

    def tracked_close(descriptor: int):
        acquired.discard(descriptor)
        return real_close(descriptor)

    def failed_read(_descriptor: int, _size: int):
        raise OSError("synthetic read failure")

    monkeypatch.setattr(os, "open", tracked_open)
    monkeypatch.setattr(os, "close", tracked_close)
    monkeypatch.setattr(os, "read", failed_read)
    with pytest.raises(OSError, match="synthetic read failure"):
        _copy_source_snapshot(source, destination_root / "source.snapshot")
    assert acquired == set()
    assert not (destination_root / "source.snapshot").exists()


def test_direct_index_one_source_refuses_acl_bearing_generation_staging(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module
    from persistent_local_index import _filesystem_custody as custody_module
    from persistent_local_index import storage as storage_module

    source, spec, generation = _synthetic_source_and_generation(tmp_path)
    original_reject = custody_module._reject_acl_fd
    observed: list[str] = []

    def reject_inherited_acl(fd: int, label: str, *, directory: bool) -> None:
        if label == "staging" and directory:
            observed.append(label)
            raise ValueError("INDEX_ACL_PRESENT:inherited-staging-acl")
        original_reject(fd, label, directory=directory)

    monkeypatch.setattr(custody_module, "_reject_acl_fd", reject_inherited_acl)

    result = indexer_module.index_one_source(
        source, generation, spec, lambda _paths: (_ for _ in ()).throw(
            AssertionError("destination ACL refusal must precede embedding")
        ),
    )

    assert result.disposition == "FAILED"
    assert "INDEX_ACL_PRESENT:inherited-staging-acl" in result.error
    assert observed
    assert not list(generation.staging.glob("source-*/source.snapshot"))
    assert not list(generation.staging.glob("source-*"))


def test_new_snapshot_acl_is_checked_before_source_bytes_are_written(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module
    from persistent_local_index.storage import _reject_acl_fd as real_reject_acl_fd

    source, _spec, generation = _synthetic_source_and_generation(tmp_path)
    original = source.read_bytes()

    def reject_new_snapshot(fd: int, label: str, *, directory: bool) -> None:
        if label == "source.snapshot" and not directory:
            raise ValueError("INDEX_ACL_PRESENT:synthetic-inherited-file-acl")
        real_reject_acl_fd(fd, label, directory=directory)

    monkeypatch.setattr(indexer_module, "_reject_acl_fd", reject_new_snapshot)
    with pytest.raises(ValueError, match="synthetic-inherited-file-acl"):
        indexer_module._copy_source_snapshot(
            source, generation.staging / "source-explicit" / "source.snapshot",
            generation=generation,
        )

    assert source.read_bytes() == original
    assert not list(generation.staging.glob("source-explicit/source.snapshot"))


def test_acl_refusal_closes_destination_descriptors_and_allows_next_capture(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module
    from persistent_local_index import storage as storage_module

    source, _spec, generation = _synthetic_source_and_generation(tmp_path)
    original = source.read_bytes()
    sentinel = tmp_path / "external-sentinel.bin"
    sentinel.write_bytes(b"preserve unrelated synthetic sentinel")
    real_open = os.open
    real_close = os.close
    outstanding: set[int] = set()
    reject_once = True

    def tracked_open(*args, **kwargs):
        descriptor = real_open(*args, **kwargs)
        outstanding.add(descriptor)
        return descriptor

    def tracked_close(descriptor: int):
        outstanding.discard(descriptor)
        return real_close(descriptor)

    def reject_snapshot_once(fd: int, label: str, *, directory: bool) -> None:
        nonlocal reject_once
        if label == "source.snapshot" and not directory and reject_once:
            reject_once = False
            raise ValueError("INDEX_ACL_PRESENT:synthetic-destination-acl")
        storage_module._reject_acl_fd(fd, label, directory=directory)

    monkeypatch.setattr(os, "open", tracked_open)
    monkeypatch.setattr(os, "close", tracked_close)
    monkeypatch.setattr(indexer_module, "_reject_acl_fd", reject_snapshot_once)
    snapshot = generation.staging / "source-acl-refusal" / "source.snapshot"

    with pytest.raises(ValueError, match="synthetic-destination-acl"):
        indexer_module._copy_source_snapshot(source, snapshot, generation=generation)

    assert outstanding == set()
    assert source.read_bytes() == original
    assert sentinel.read_bytes() == b"preserve unrelated synthetic sentinel"
    assert not snapshot.exists()
    assert list(snapshot.parent.iterdir()) == []

    indexer_module._copy_source_snapshot(source, snapshot, generation=generation)
    assert outstanding == set()
    assert snapshot.read_bytes() == original
    assert sentinel.read_bytes() == b"preserve unrelated synthetic sentinel"


def test_generation_bound_snapshot_parent_replacement_cannot_redirect_write(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module

    source, _spec, generation = _synthetic_source_and_generation(tmp_path)
    child = generation.staging / "source-race"
    child.mkdir()
    moved = generation.staging / "source-race-moved"
    real_open = os.open
    replaced = False

    def replace_before_snapshot_open(name, flags, *args, **kwargs):
        nonlocal replaced
        if name == "source.snapshot" and not replaced:
            replaced = True
            child.rename(moved)
            child.mkdir()
        return real_open(name, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", replace_before_snapshot_open)
    with pytest.raises(ValueError, match="SOURCE_CHANGED_DURING_SNAPSHOT"):
        indexer_module._copy_source_snapshot(
            source, child / "source.snapshot", generation=generation
        )

    assert not list(moved.iterdir())
    assert not list(child.iterdir())


def test_direct_entrypoint_uses_bound_generation_staging_descriptor(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module

    source, spec, generation = _synthetic_source_and_generation(tmp_path)
    observed: list[tuple[int, int]] = []
    real_open_child = indexer_module._open_generation_staging_child

    def observe(paths, child_name, *, create):
        fd = real_open_child(paths, child_name, create=create)
        info = os.fstat(fd)
        observed.append((info.st_dev, info.st_ino))
        return fd

    monkeypatch.setattr(indexer_module, "_open_generation_staging_child", observe)
    monkeypatch.setattr(indexer_module, "probe_stream", lambda _path: (_ for _ in ()).throw(
        ValueError("synthetic stop after snapshot")
    ))
    result = indexer_module.index_one_source(source, generation, spec, lambda _paths: None)

    assert result.disposition == "FAILED"
    assert observed
    assert not list(generation.staging.glob("source-*/source.snapshot"))


def test_hardlink_failure_does_not_stop_next_source(tmp_path: Path, monkeypatch):
    from persistent_local_index import indexer as indexer_module

    source_root = tmp_path / "sources"
    source_root.mkdir()
    hardlink = source_root / "a-hardlink.mp4"
    hardlink.write_bytes(b"synthetic hardlink source")
    (source_root / "a-second-name.mp4").hardlink_to(hardlink)
    valid = source_root / "z-valid.mp4"
    valid.write_bytes(b"synthetic valid source")

    def sample(snapshot: Path, _interval: float, frame_dir: Path):
        frame_dir.mkdir(parents=True)
        image = frame_dir / "frame.jpg"
        image.write_bytes(b"synthetic frame bytes")
        return [SimpleNamespace(
            image_path=image, pts=0, timebase_num=1, timebase_den=1,
            pts_time=0.0, timestamp_human="00:00:00.000",
        )]

    def thumbnail(source: Path, destination: Path):
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)

    monkeypatch.setattr(indexer_module, "probe_stream", lambda _path: SimpleNamespace(
        stream_index=0, codec="synthetic", width=1, height=1,
        timebase_num=1, timebase_den=1, duration_seconds=1.0,
    ))
    monkeypatch.setattr(indexer_module, "sample_one_pass", sample)
    monkeypatch.setattr(indexer_module, "make_thumbnail", thumbnail)
    embedder = lambda paths: __import__("numpy").ones(
        (len(paths), 768), dtype=__import__("numpy").float32
    ) / math.sqrt(768)
    spec = make_spec()
    summary = indexer_module.index_inputs(
        source_root, tmp_path / "index", spec, embedder
    )

    assert summary.failed == 2
    assert summary.indexed == 1
    assert summary.results[-1].path == str(valid)
    assert summary.results[-1].disposition == "INDEXED"
    assert all("SOURCE_HARDLINK_OR_TYPE_REFUSED" in result.error
               for result in summary.results[:-1])


def test_v2_authorization_denial_precedes_source_access(tmp_path: Path, monkeypatch):
    from persistent_local_index import indexer as indexer_module

    class SyntheticSession:
        def embed_images(self, _paths):
            raise AssertionError("encoder must not be called")

    session = SyntheticSession()
    base = make_spec()
    v2 = build_generation_spec(
        base.space, schema_version=2, provenance_contract_version=1
    )
    source_root = tmp_path / "not-to-be-inspected"
    source_root.mkdir()
    access_calls: list[str] = []

    monkeypatch.setattr(indexer_module, "is_loader_issued_authentic_session", lambda _s: True)
    monkeypatch.setattr(indexer_module, "authentic_session_matches_space", lambda _s, _space: True)

    def deny_discovery(_path):
        access_calls.append("discovery")
        raise AssertionError("source discovery happened before authorization refusal")

    monkeypatch.setattr(indexer_module, "_discover_inputs_with_identity", deny_discovery)
    monkeypatch.setattr(indexer_module, "_source_stat_fingerprint", lambda _p: access_calls.append("fingerprint"))
    monkeypatch.setattr(indexer_module, "_copy_source_snapshot", lambda *_a, **_k: access_calls.append("capture"))

    with pytest.raises(ValueError, match="EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED"):
        indexer_module.index_inputs(source_root, tmp_path / "index", v2, session)
    assert access_calls == []
    assert not (tmp_path / "index").exists()


def test_generation_none_destination_parent_acl_refusal_closes_descriptors(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module

    source_root = tmp_path / "source-root"
    destination_root = tmp_path / "destination-root"
    source_root.mkdir()
    destination_root.mkdir()
    source = source_root / "clip.mp4"
    source.write_bytes(b"synthetic source")
    snapshot = destination_root / "source.snapshot"

    opened_source: list[int] = []
    opened_destination: list[int] = []
    original_source_open = indexer_module._open_selected_source_root
    original_destination_open = indexer_module._open_operator_custodied_directory

    def capture_source_open(path):
        result = original_source_open(path)
        opened_source.append(result[1])
        return result

    def capture_destination_open(path):
        result = original_destination_open(path)
        opened_destination.append(result[1])
        return result

    def reject_destination_acl(fd, label, *, directory):
        if label == "source-snapshot-parent":
            raise ValueError("INDEX_ACL_PRESENT:synthetic-parent")

    monkeypatch.setattr(indexer_module, "_open_selected_source_root", capture_source_open)
    monkeypatch.setattr(indexer_module, "_open_operator_custodied_directory", capture_destination_open)
    monkeypatch.setattr(indexer_module, "_reject_acl_fd", reject_destination_acl)

    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT:synthetic-parent"):
        _copy_source_snapshot(source, snapshot)

    assert not snapshot.exists()
    assert len(opened_source) == len(opened_destination) == 1
    for fd in opened_source + opened_destination:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_single_file_discovery_dup_failure_closes_root_descriptor(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module

    source = tmp_path / "single.mp4"
    source.write_bytes(b"synthetic source")
    opened_roots: list[int] = []
    original_root_open = indexer_module._open_selected_source_root

    def capture_root_open(path):
        result = original_root_open(path)
        opened_roots.append(result[1])
        return result

    monkeypatch.setattr(indexer_module, "_open_selected_source_root", capture_root_open)
    monkeypatch.setattr(indexer_module.os, "dup", lambda _fd: (_ for _ in ()).throw(OSError("EMFILE")))

    with pytest.raises(OSError, match="EMFILE"):
        _discover_inputs_with_identity(source)

    assert len(opened_roots) == 1
    with pytest.raises(OSError):
        os.fstat(opened_roots[0])


def test_directory_discovery_dup_failure_closes_previous_and_root_descriptors(
    tmp_path: Path, monkeypatch,
):
    from persistent_local_index import indexer as indexer_module

    root = tmp_path / "many"
    root.mkdir()
    (root / "a.mp4").write_bytes(b"first")
    (root / "b.mp4").write_bytes(b"second")
    opened_roots: list[int] = []
    opened_sources: list[int] = []
    original_root_open = indexer_module._open_selected_source_root
    original_dup = indexer_module.os.dup

    def capture_root_open(path):
        result = original_root_open(path)
        opened_roots.append(result[1])
        return result

    def fail_second_dup(fd):
        if opened_sources:
            raise OSError("EMFILE")
        duplicate = original_dup(fd)
        opened_sources.append(duplicate)
        return duplicate

    monkeypatch.setattr(indexer_module, "_open_selected_source_root", capture_root_open)
    monkeypatch.setattr(indexer_module.os, "dup", fail_second_dup)

    with pytest.raises(OSError, match="EMFILE"):
        _discover_inputs_with_identity(root)

    assert len(opened_roots) == len(opened_sources) == 1
    for fd in opened_roots + opened_sources:
        with pytest.raises(OSError):
            os.fstat(fd)
