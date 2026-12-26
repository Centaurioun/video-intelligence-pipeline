"""Link-safety, fsync-failure, and flock concurrency tests for multi-source recovery and binding."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from vip_fvs import multi_source_index, multi_source_lifecycle, multi_source_recovery
from vip_fvs.multi_source_recovery import JournalRefusal, start_or_resume
from vip_fvs.real_source_service import resume_multi_source_reconciliation
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


class _Entry:
    def __init__(self, locator: str, digest: str, revision: str) -> None:
        self.source_path = Path(locator)
        self.source_sha256 = digest
        self.revision_id = revision


class _Manifest:
    def __init__(self, label: str, *entries: _Entry) -> None:
        self.entries = tuple(entries)
        self.manifest_digest = hashlib.sha256(label.encode("utf-8")).hexdigest()


def _pair() -> tuple[_Manifest, _Manifest]:
    old = _Manifest("old", _Entry("A", "a" * 64, "r1"), _Entry("gone", "b" * 64, "r2"))
    new = _Manifest("new", _Entry("A", "c" * 64, "r3"), _Entry("added", "b" * 64, "r4"))
    return old, new


def _real_manifest(tmp_path: Path, name: str, payload: bytes) -> MultiSourceManifest:
    src = tmp_path / name
    src.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    entry = SourceManifestEntry(
        revision_id=f"rev:{name}",
        content_id=f"content:{name}",
        source_path=src,
        source_sha256=digest,
        selected_stream_index=0,
        selection_source="generated-fixture",
        inventory_digest="1" * 64,
        policy_decision_ref="fixture-policy",
        custody_state="PRESERVED",
    )
    manifest_digest = hashlib.sha256(f"manifest:{name}:{digest}".encode("utf-8")).hexdigest()
    return MultiSourceManifest((entry,), manifest_digest)


class _TrackingEngine:
    def __init__(self, delay: float = 0.03) -> None:
        self.delay = delay
        self._guard = threading.Lock()
        self.active = 0
        self.max_active = 0
        self.calls = 0

    def build_generation_spec(self, _space: object) -> SimpleNamespace:
        return SimpleNamespace(generation_id="gen-concurrent", space_id="space-concurrent")

    def index_source(self, path: Path, *_rest: object) -> SimpleNamespace:
        with self._guard:
            self.active += 1
            self.calls += 1
            self.max_active = max(self.max_active, self.active)
        try:
            time.sleep(self.delay)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            return SimpleNamespace(
                disposition="INDEXED",
                source_sha256=digest,
                path=str(path),
                row_start=0,
                row_end=1,
                error=None,
            )
        finally:
            with self._guard:
                self.active -= 1


def test_start_or_resume_refuses_symlinks_hardlinks_non_regular_and_symlink_parent(tmp_path: Path) -> None:
    old, new = _pair()
    seed = tmp_path / "seed.json"
    start_or_resume(seed, old, new, generation_id="g", space_id="s")

    symlink_journal = tmp_path / "sym_journal.json"
    symlink_journal.symlink_to(seed)
    with pytest.raises(JournalRefusal):
        start_or_resume(symlink_journal, old, new, generation_id="g", space_id="s")

    dangling_journal = tmp_path / "dangling_journal.json"
    dangling_journal.symlink_to(tmp_path / "missing_target.json")
    with pytest.raises(JournalRefusal):
        start_or_resume(dangling_journal, old, new, generation_id="g", space_id="s")

    hardlink_journal = tmp_path / "hardlink_journal.json"
    os.link(seed, hardlink_journal)
    with pytest.raises(JournalRefusal):
        start_or_resume(hardlink_journal, old, new, generation_id="g", space_id="s")

    dir_journal = tmp_path / "dir_journal.json"
    dir_journal.mkdir()
    with pytest.raises(JournalRefusal):
        start_or_resume(dir_journal, old, new, generation_id="g", space_id="s")

    real_parent = tmp_path / "real_parent"
    real_parent.mkdir()
    sym_parent = tmp_path / "sym_parent"
    sym_parent.symlink_to(real_parent)
    with pytest.raises(JournalRefusal):
        start_or_resume(sym_parent / "journal.json", old, new, generation_id="g", space_id="s")


def test_start_or_resume_refuses_oversized_journal_and_tampered_lockfile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old, new = _pair()
    journal_path = tmp_path / "oversized.json"
    start_or_resume(journal_path, old, new, generation_id="g", space_id="s")

    monkeypatch.setattr(multi_source_recovery, "_MAX_JOURNAL_BYTES", 32)
    with pytest.raises(JournalRefusal):
        start_or_resume(journal_path, old, new, generation_id="g", space_id="s")

    monkeypatch.undo()
    decoy = tmp_path / "decoy.lock"
    decoy.write_bytes(b"")
    sym_lock_journal = tmp_path / "sym_lock.json"
    (tmp_path / ".sym_lock.json.lock").symlink_to(decoy)
    with pytest.raises(JournalRefusal):
        start_or_resume(sym_lock_journal, old, new, generation_id="g", space_id="s")

    hard_lock_journal = tmp_path / "hard_lock.json"
    os.link(decoy, tmp_path / ".hard_lock.json.lock")
    with pytest.raises(JournalRefusal):
        start_or_resume(hard_lock_journal, old, new, generation_id="g", space_id="s")


def test_persist_refuses_symlinks_hardlinks_non_regular_and_symlink_parent(tmp_path: Path) -> None:
    old, new = _pair()
    journal_path = tmp_path / "journal.json"
    journal = start_or_resume(journal_path, old, new, generation_id="g", space_id="s")
    decoy = tmp_path / "decoy.json"
    decoy.write_bytes(b"{}")

    journal_path.unlink()
    journal_path.symlink_to(decoy)
    with pytest.raises(JournalRefusal):
        journal._persist()

    journal_path.unlink()
    os.link(decoy, journal_path)
    with pytest.raises(JournalRefusal):
        journal._persist()

    journal_path.unlink()
    journal_path.mkdir()
    with pytest.raises(JournalRefusal):
        journal._persist()

    real_parent = tmp_path / "real_dir"
    real_parent.mkdir()
    sym_parent = tmp_path / "sym_dir"
    sym_parent.symlink_to(real_parent)
    journal.path = sym_parent / "journal.json"
    with pytest.raises(JournalRefusal):
        journal._persist()


def test_persist_raises_journal_refusal_on_parent_dir_fsync_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old, new = _pair()
    journal_path = tmp_path / "journal.json"
    journal = start_or_resume(journal_path, old, new, generation_id="g", space_id="s")

    real_fsync = os.fsync
    dir_fsync_attempted = False

    def fail_dir_fsync(fd: int) -> None:
        nonlocal dir_fsync_attempted
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            dir_fsync_attempted = True
            raise OSError("simulated parent dir fsync failure")
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", fail_dir_fsync)
    with pytest.raises(JournalRefusal, match="journal persistence failed"):
        journal._persist()
    assert dir_fsync_attempted is True


def test_binding_lockfile_link_checks_in_index_root_validation(tmp_path: Path) -> None:
    decoy = tmp_path / "decoy"
    decoy.write_bytes(b"")

    sym_root = tmp_path / "sym_root"
    sym_root.mkdir()
    (sym_root / multi_source_index._MANIFEST_BINDING_LOCK).symlink_to(decoy)
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index._validate_index_root_nofollow(sym_root)

    hard_root = tmp_path / "hard_root"
    hard_root.mkdir()
    os.link(decoy, hard_root / multi_source_index._MANIFEST_BINDING_LOCK)
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index._persist_manifest_binding(
            hard_root,
            {
                "schema_version": multi_source_index._MANIFEST_BINDING_SCHEMA,
                "manifest_digest": "a" * 64,
                "generation_id": "g",
                "space_id": "s",
            },
        )

    dir_root = tmp_path / "dir_root"
    dir_root.mkdir()
    (dir_root / multi_source_index._MANIFEST_BINDING_LOCK).mkdir()
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_BINDING_INVALID"):
        multi_source_index._validate_index_root_nofollow(dir_root)


def test_concurrent_index_multi_source_manifest_serializes_cleanly(tmp_path: Path) -> None:
    manifest_a = _real_manifest(tmp_path, "clip_a.bin", b"alpha-bytes")
    manifest_b = _real_manifest(tmp_path, "clip_b.bin", b"beta-bytes")
    idx_root = tmp_path / "idx_index"
    engine = _TrackingEngine()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(
                multi_source_index.index_multi_source_manifest,
                manifest_a if i % 2 == 0 else manifest_b,
                index_root=idx_root,
                engine=engine,
                semantic_space=object(),
                image_embedder=lambda _p: None,
                authorize_source=lambda _e: True,
            )
            for i in range(4)
        ]
        for fut in futs:
            fut.result()
    assert engine.max_active == 1
    binding = json.loads((idx_root / multi_source_index._MANIFEST_BINDING).read_text(encoding="utf-8"))
    assert binding["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA


def test_concurrent_reconcile_multi_source_index_serializes_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import persistent_local_index.indexer as indexer

    monkeypatch.setattr(indexer, "remove_source_location", lambda *_args: SimpleNamespace(removed=True))
    manifest_a = _real_manifest(tmp_path, "clip_a.bin", b"alpha-bytes")
    manifest_b = _real_manifest(tmp_path, "clip_b.bin", b"beta-bytes")
    empty = _Manifest("empty")
    rec_root = tmp_path / "idx_reconcile"
    engine = _TrackingEngine()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(
                multi_source_lifecycle.reconcile_multi_source_index,
                empty,
                manifest_a if i % 2 == 0 else manifest_b,
                index_root=rec_root,
                engine=engine,
                semantic_space=object(),
                image_embedder=lambda _p: None,
                authorize_source=lambda _e: True,
            )
            for i in range(4)
        ]
        for fut in futs:
            fut.result()
    assert engine.max_active == 1
    binding = json.loads((rec_root / multi_source_index._MANIFEST_BINDING).read_text(encoding="utf-8"))
    assert binding["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA


def test_concurrent_resume_multi_source_reconciliation_serializes_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import persistent_local_index.indexer as indexer

    monkeypatch.setattr(indexer, "remove_source_location", lambda *_args: SimpleNamespace(removed=True))
    manifest_a = _real_manifest(tmp_path, "clip_a.bin", b"alpha-bytes")
    empty = _Manifest("empty")
    res_root = tmp_path / "idx_resume"
    journal_path = tmp_path / "resume_journal.json"
    engine = _TrackingEngine()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(
                resume_multi_source_reconciliation,
                journal_path,
                empty,
                manifest_a,
                index_root=res_root,
                engine=engine,
                semantic_space=object(),
                image_embedder=lambda _p: None,
                authorize_source=lambda _e: True,
            )
            for _ in range(4)
        ]
        for fut in futs:
            fut.result()
    assert engine.max_active == 1
    assert engine.calls == 1
    saved_journal = json.loads(journal_path.read_text(encoding="utf-8"))
    assert saved_journal["schema"] == multi_source_recovery.SCHEMA
    assert all(op["state"] == "COMPLETE" for op in saved_journal["operations"])
    binding = json.loads((res_root / multi_source_index._MANIFEST_BINDING).read_text(encoding="utf-8"))
    assert binding["manifest_digest"] == manifest_a.manifest_digest


def test_multiprocess_journal_and_binding_locking_serializes_cleanly(tmp_path: Path) -> None:
    journal_path = tmp_path / "mp_journal.json"
    index_root = tmp_path / "mp_index"
    worker_script = (
        "import hashlib, json, sys, time\n"
        "from pathlib import Path\n"
        "from vip_fvs.multi_source_index import _MANIFEST_BINDING_SCHEMA, _persist_manifest_binding\n"
        "from vip_fvs.multi_source_recovery import start_or_resume\n"
        "class E:\n"
        "    def __init__(self, loc, dig, rev):\n"
        "        self.source_path, self.source_sha256, self.revision_id = Path(loc), dig, rev\n"
        "class M:\n"
        "    def __init__(self, label, *entries):\n"
        "        self.entries = tuple(entries)\n"
        "        self.manifest_digest = hashlib.sha256(label.encode()).hexdigest()\n"
        "jp, ir, worker_id = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]\n"
        "old = M('old')\n"
        "new = M('new', E('clip.mp4', 'a' * 64, 'r1'))\n"
        "j = start_or_resume(jp, old, new, generation_id='g1', space_id='s1')\n"
        "def slow_index(_e):\n"
        "    time.sleep(0.05)\n"
        "    return 'INDEXED'\n"
        "j.run(slow_index, lambda _loc: None)\n"
        "_persist_manifest_binding(ir, {\n"
        "    'schema_version': _MANIFEST_BINDING_SCHEMA,\n"
        "    'manifest_digest': new.manifest_digest,\n"
        "    'generation_id': 'g1',\n"
        "    'space_id': f's-{worker_id}',\n"
        "})\n"
    )
    env = dict(os.environ)
    repo_root = Path(__file__).resolve().parents[3]
    env["PYTHONPATH"] = os.pathsep.join([str(repo_root), str(repo_root / "src"), str(repo_root / "experiments")])
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", worker_script, str(journal_path), str(index_root), str(idx)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for idx in range(3)
    ]
    for proc in procs:
        stdout, stderr = proc.communicate(timeout=30)
        assert proc.returncode == 0, f"worker failed: {stdout}\n{stderr}"

    saved_journal = json.loads(journal_path.read_text(encoding="utf-8"))
    assert saved_journal["schema"] == multi_source_recovery.SCHEMA
    assert all(op["state"] == "COMPLETE" for op in saved_journal["operations"])
    saved_binding = json.loads((index_root / multi_source_index._MANIFEST_BINDING).read_text(encoding="utf-8"))
    assert saved_binding["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA
    assert saved_binding["space_id"] in {"s-0", "s-1", "s-2"}
