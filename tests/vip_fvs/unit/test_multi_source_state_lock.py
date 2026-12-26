"""Unit tests for MultiSourceStateLock, safe atomic I/O, epoch CAS, and recovery hardening."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

from vip_fvs import multi_source_index, multi_source_lifecycle, multi_source_recovery
from vip_fvs.multi_source_state_lock import (
    INDEX_STATE_LOCK_NAME,
    MultiSourceStateLock,
    atomic_write_regular_file,
    read_regular_file_bytes,
)
from vip_fvs.real_source_service import resume_multi_source_reconciliation
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


class _SimpleEntry:
    def __init__(self, locator: str, digest: str, revision: str):
        self.source_path = Path(locator)
        self.source_sha256 = digest
        self.revision_id = revision


class _SimpleManifest:
    def __init__(self, label: str, *entries: _SimpleEntry):
        self.entries = tuple(entries)
        self.manifest_digest = hashlib.sha256(label.encode("utf-8")).hexdigest()


def _make_manifest(tmp_path: Path, name: str, payload: bytes, revision: str) -> MultiSourceManifest:
    source = tmp_path / name
    source.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    entry = SourceManifestEntry(
        revision_id=revision,
        content_id=f"content:{revision}",
        source_path=source,
        source_sha256=digest,
        selected_stream_index=0,
        selection_source="generated-fixture",
        inventory_digest="1" * 64,
        policy_decision_ref="fixture-policy",
        custody_state="PRESERVED",
    )
    manifest_digest = hashlib.sha256(f"{name}:{revision}:{digest}".encode("utf-8")).hexdigest()
    return MultiSourceManifest((entry,), manifest_digest)


class _StubEngine:
    def __init__(self, *, on_index=None, generation_id: str = "gen-1", space_id: str = "space-1"):
        self._on_index = on_index
        self.spec = SimpleNamespace(generation_id=generation_id, space_id=space_id)

    def build_generation_spec(self, _space):
        return self.spec

    def index_source(self, path: Path, _index_root: Path, _spec, _embedder):
        if self._on_index is not None:
            self._on_index(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return SimpleNamespace(
            path=str(path),
            source_sha256=digest,
            disposition="INDEXED",
            row_start=0,
            row_end=1,
            error=None,
        )


def test_state_lock_enforces_deterministic_order_and_reentrancy(tmp_path: Path) -> None:
    index_root = tmp_path / "index"
    journal_path = tmp_path / "journals" / "run.json"

    lock = MultiSourceStateLock(journal_path=journal_path, index_root=index_root)
    assert lock.lock_paths == (
        index_root / INDEX_STATE_LOCK_NAME,
        journal_path.parent / f".{journal_path.name}.lock",
    )

    with MultiSourceStateLock(index_root=index_root, journal_path=journal_path):
        # Nested acquisition on the same thread is re-entrant and does not deadlock.
        with MultiSourceStateLock(index_root=index_root):
            with MultiSourceStateLock(journal_path=journal_path):
                assert (index_root / INDEX_STATE_LOCK_NAME).is_file()
                assert (journal_path.parent / f".{journal_path.name}.lock").is_file()

    # Violating canonical order (journal lock held before acquiring index_root lock) fails closed.
    with MultiSourceStateLock(journal_path=journal_path):
        with pytest.raises(RuntimeError, match="MULTI_SOURCE_LOCK_ORDER_VIOLATION"):
            with MultiSourceStateLock(index_root=index_root):
                pass


def test_state_lock_serializes_threads(tmp_path: Path) -> None:
    index_root = tmp_path / "index"
    entered = threading.Event()
    release = threading.Event()
    events: list[str] = []

    def worker_one() -> None:
        with MultiSourceStateLock(index_root=index_root):
            events.append("t1_enter")
            entered.set()
            assert release.wait(timeout=5.0)
            events.append("t1_exit")

    def worker_two() -> None:
        assert entered.wait(timeout=5.0)
        with MultiSourceStateLock(index_root=index_root):
            events.append("t2_enter")
            events.append("t2_exit")

    t1 = threading.Thread(target=worker_one)
    t2 = threading.Thread(target=worker_two)
    t1.start()
    t2.start()
    assert entered.wait(timeout=5.0)
    release.set()
    t1.join(timeout=5.0)
    t2.join(timeout=5.0)
    assert events == ["t1_enter", "t1_exit", "t2_enter", "t2_exit"]


def test_state_lock_refuses_symlink_and_hardlink_lockfiles(tmp_path: Path) -> None:
    index_root = tmp_path / "index"
    index_root.mkdir()
    real_target = tmp_path / "outside.lock"
    real_target.write_bytes(b"")

    sym_lock = index_root / INDEX_STATE_LOCK_NAME
    sym_lock.symlink_to(real_target)
    with pytest.raises(ValueError, match="MULTI_SOURCE_LOCK_SYMLINK_REFUSED"):
        with MultiSourceStateLock(index_root=index_root):
            pass
    sym_lock.unlink()

    os.link(real_target, sym_lock)
    with pytest.raises(ValueError, match="MULTI_SOURCE_LOCK_HARDLINK_REFUSED"):
        with MultiSourceStateLock(index_root=index_root):
            pass


def test_bounded_read_and_atomic_write_refuse_links_oversize_and_fsync_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    regular = tmp_path / "state.json"
    atomic_write_regular_file(regular, b'{"ok":true}', code_prefix="STATE")
    assert read_regular_file_bytes(regular, max_bytes=64, code_prefix="STATE") == b'{"ok":true}'

    # Oversized read fails closed.
    with pytest.raises(ValueError, match="STATE_QUOTA_EXCEEDED"):
        read_regular_file_bytes(regular, max_bytes=4, code_prefix="STATE")

    # Symlink read and write fail closed.
    sym = tmp_path / "sym.json"
    sym.symlink_to(regular)
    with pytest.raises(ValueError, match="STATE_SYMLINK_REFUSED"):
        read_regular_file_bytes(sym, code_prefix="STATE")
    with pytest.raises(ValueError, match="STATE_SYMLINK_REFUSED"):
        atomic_write_regular_file(sym, b"{}", code_prefix="STATE")

    # Hardlink read and write fail closed.
    hard = tmp_path / "hard.json"
    os.link(regular, hard)
    with pytest.raises(ValueError, match="STATE_HARDLINK_REFUSED"):
        read_regular_file_bytes(hard, code_prefix="STATE")
    with pytest.raises(ValueError, match="STATE_HARDLINK_REFUSED"):
        atomic_write_regular_file(hard, b"{}", code_prefix="STATE")
    hard.unlink()

    # Parent directory fsync failure propagates fail-closed.
    real_fsync = os.fsync
    fsync_calls = {"count": 0}

    def fail_parent_fsync(fd: int) -> None:
        fsync_calls["count"] += 1
        if fsync_calls["count"] == 2:
            raise OSError("simulated parent dir fsync failure")
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", fail_parent_fsync)
    with pytest.raises(OSError, match="simulated parent dir fsync failure"):
        atomic_write_regular_file(tmp_path / "dir_fsync_fail.json", b"{}", code_prefix="STATE")
    assert fsync_calls["count"] == 2


def test_legacy_v1_binding_loads_as_epoch_zero_and_upgrades_to_v2_epoch_one(tmp_path: Path) -> None:
    index_root = tmp_path / "index"
    index_root.mkdir()
    manifest_v1 = _make_manifest(tmp_path, "a.mp4", b"clip-a", "rev-a")
    manifest_v2 = _make_manifest(tmp_path, "b.mp4", b"clip-b", "rev-b")

    binding_path = index_root / multi_source_index._MANIFEST_BINDING
    binding_path.write_text(
        json.dumps(
            {
                "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V1,
                "manifest_digest": manifest_v1.manifest_digest,
                "generation_id": "gen-1",
                "space_id": "space-1",
            }
        ),
        encoding="utf-8",
    )

    loaded = multi_source_index._read_manifest_binding(index_root)
    assert loaded is not None
    assert loaded["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA_V1
    assert loaded["binding_epoch"] == 0
    assert loaded["manifest_digest"] == manifest_v1.manifest_digest

    # Retrieval identity check continues to accept legacy v1 bindings.
    multi_source_index._check_manifest_binding(index_root, manifest_v1, "gen-1", "space-1")

    # Next valid commit upgrades cleanly to v2 epoch 1.
    written = multi_source_index._bind_completed_manifest(
        manifest_v2,
        index_root,
        "gen-1",
        "space-1",
        expected_binding_epoch=0,
        expected_manifest_digest=manifest_v1.manifest_digest,
    )
    assert written["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA_V2
    assert written["binding_epoch"] == 1
    on_disk = json.loads(binding_path.read_text(encoding="utf-8"))
    assert on_disk["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA_V2
    assert on_disk["binding_epoch"] == 1
    assert on_disk["manifest_digest"] == manifest_v2.manifest_digest

    # Retrieval identity check accepts upgraded v2 bindings.
    multi_source_index._check_manifest_binding(index_root, manifest_v2, "gen-1", "space-1")


@pytest.mark.parametrize(
    "bad_payload",
    [
        {
            "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V1,
            "manifest_digest": "a" * 64,
            "generation_id": "gen-1",
            "space_id": "space-1",
            "extra_key": "nope",
        },
        {
            "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V2,
            "manifest_digest": "a" * 64,
            "generation_id": "gen-1",
            "space_id": "space-1",
            "binding_epoch": -1,
        },
        {
            "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V2,
            "manifest_digest": "a" * 64,
            "generation_id": "gen-1",
            "space_id": "space-1",
            "binding_epoch": True,
        },
        {
            "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V2,
            "manifest_digest": "a" * 64,
            "generation_id": "gen-1",
            "space_id": "space-1",
            "binding_epoch": 1,
            "unknown": 123,
        },
    ],
)
def test_read_manifest_binding_rejects_unknown_keys_and_invalid_epochs(
    tmp_path: Path, bad_payload: dict
) -> None:
    index_root = tmp_path / "index"
    index_root.mkdir()
    (index_root / multi_source_index._MANIFEST_BINDING).write_text(
        json.dumps(bad_payload), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index._read_manifest_binding(index_root)


def test_bind_completed_manifest_cas_increments_epoch_and_refuses_stale_writer(tmp_path: Path) -> None:
    index_root = tmp_path / "index"
    m1 = _make_manifest(tmp_path, "one.mp4", b"one", "r1")
    m2 = _make_manifest(tmp_path, "two.mp4", b"two", "r2")
    m3 = _make_manifest(tmp_path, "three.mp4", b"three", "r3")

    b1 = multi_source_index._bind_completed_manifest(m1, index_root, "g1", "s1")
    assert b1["binding_epoch"] == 1

    b2 = multi_source_index._bind_completed_manifest(
        m2, index_root, "g1", "s1",
        expected_binding_epoch=1,
        expected_manifest_digest=m1.manifest_digest,
    )
    assert b2["binding_epoch"] == 2

    # Stale epoch conflict leaves binding unchanged on disk.
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_index._bind_completed_manifest(
            m3, index_root, "g1", "s1",
            expected_binding_epoch=1,
            expected_manifest_digest=m1.manifest_digest,
        )
    # Stale manifest digest conflict also fails closed.
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_index._bind_completed_manifest(
            m3, index_root, "g1", "s1",
            expected_binding_epoch=2,
            expected_manifest_digest=m1.manifest_digest,
        )
    # Direct _persist_manifest_binding with stale epoch fails closed.
    stale_binding = multi_source_index._manifest_binding(m3, "g1", "s1", binding_epoch=2)
    assert stale_binding is not None
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_index._persist_manifest_binding(index_root, stale_binding)

    current = multi_source_index._read_manifest_binding(index_root)
    assert current is not None
    assert current["binding_epoch"] == 2
    assert current["manifest_digest"] == m2.manifest_digest


def test_entrypoints_enforce_epoch_cas_and_detect_out_of_band_overwrite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index_root = tmp_path / "index"
    m1 = _make_manifest(tmp_path, "c1.mp4", b"c1", "r1")
    m2 = _make_manifest(tmp_path, "c2.mp4", b"c2", "r2")
    engine = _StubEngine()

    multi_source_index.index_multi_source_manifest(
        m1,
        index_root=index_root,
        engine=engine,
        semantic_space=object(),
        image_embedder=lambda _paths: None,
        authorize_source=lambda _entry: True,
    )
    assert multi_source_index._read_manifest_binding(index_root)["binding_epoch"] == 1

    # Stale expected_binding_epoch rejected by index_multi_source_manifest.
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_index.index_multi_source_manifest(
            m2,
            index_root=index_root,
            engine=engine,
            semantic_space=object(),
            image_embedder=lambda _paths: None,
            authorize_source=lambda _entry: True,
            expected_binding_epoch=0,
        )

    # Stale expected_binding_epoch rejected by reconcile_multi_source_index.
    monkeypatch.setattr(
        "persistent_local_index.indexer.remove_source_location",
        lambda *_args: SimpleNamespace(removed=True),
    )
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_lifecycle.reconcile_multi_source_index(
            m1,
            m2,
            index_root=index_root,
            engine=engine,
            semantic_space=object(),
            image_embedder=lambda _paths: None,
            authorize_source=lambda _entry: True,
            expected_binding_epoch=0,
        )

    # Stale expected_binding_epoch rejected by resume_multi_source_reconciliation.
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        resume_multi_source_reconciliation(
            tmp_path / "resume.json",
            m1,
            m2,
            index_root=index_root,
            engine=engine,
            semantic_space=object(),
            image_embedder=lambda _paths: None,
            authorize_source=lambda _entry: True,
            expected_binding_epoch=0,
        )

    # Simulate an advisory-lock-bypassing writer advancing the binding mid-run.
    def rogue_advance(_path: Path) -> None:
        binding_path = index_root / multi_source_index._MANIFEST_BINDING
        rogue = {
            "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA_V2,
            "manifest_digest": "f" * 64,
            "generation_id": "gen-1",
            "space_id": "space-1",
            "binding_epoch": 99,
        }
        binding_path.write_text(json.dumps(rogue), encoding="utf-8")

    rogue_engine = _StubEngine(on_index=rogue_advance)
    with pytest.raises(ValueError, match="MULTI_SOURCE_BINDING_EPOCH_CONFLICT"):
        multi_source_index.index_multi_source_manifest(
            m2,
            index_root=index_root,
            engine=rogue_engine,
            semantic_space=object(),
            image_embedder=lambda _paths: None,
            authorize_source=lambda _entry: True,
        )
    # Rogue epoch 99 was NOT overwritten by the stale writer.
    assert multi_source_index._read_manifest_binding(index_root)["binding_epoch"] == 99


def test_recovery_refuses_symlink_hardlink_oversized_and_parent_fsync_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = _SimpleManifest("old", _SimpleEntry("A", "a" * 64, "r1"))
    new = _SimpleManifest("new", _SimpleEntry("A", "b" * 64, "r2"))

    # Create valid journal first.
    valid_path = tmp_path / "valid.json"
    journal = multi_source_recovery.start_or_resume(
        valid_path, old, new, generation_id="g", space_id="s"
    )

    # Symlinked journal refused.
    sym_journal = tmp_path / "sym_journal.json"
    sym_journal.symlink_to(valid_path)
    with pytest.raises(multi_source_recovery.JournalRefusal, match="JOURNAL_SYMLINK_REFUSED"):
        multi_source_recovery.start_or_resume(
            sym_journal, old, new, generation_id="g", space_id="s"
        )

    # Hardlinked journal refused.
    hard_journal = tmp_path / "hard_journal.json"
    os.link(valid_path, hard_journal)
    with pytest.raises(multi_source_recovery.JournalRefusal, match="JOURNAL_HARDLINK_REFUSED"):
        multi_source_recovery.start_or_resume(
            hard_journal, old, new, generation_id="g", space_id="s"
        )
    hard_journal.unlink()

    # Oversized journal refused.
    monkeypatch.setattr(multi_source_recovery, "DEFAULT_MAX_JOURNAL_BYTES", 16)
    with pytest.raises(multi_source_recovery.JournalRefusal, match="JOURNAL_QUOTA_EXCEEDED"):
        multi_source_recovery.start_or_resume(
            valid_path, old, new, generation_id="g", space_id="s"
        )
    monkeypatch.setattr(multi_source_recovery, "DEFAULT_MAX_JOURNAL_BYTES", 64 * 1024 * 1024)

    # Parent directory fsync failure propagates as JournalRefusal during run/_persist.
    real_fsync = os.fsync
    calls = {"n": 0}

    def fail_second_fsync(fd: int) -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("dir fsync EIO")
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", fail_second_fsync)
    with pytest.raises(multi_source_recovery.JournalRefusal, match="dir fsync EIO"):
        journal.run(lambda _e: "INDEXED", lambda _loc: None)
