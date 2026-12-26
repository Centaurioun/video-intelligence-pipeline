"""Multi-process concurrency integration tests for MultiSourceStateLock and epoch CAS."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import multiprocessing
from pathlib import Path
import time
from types import SimpleNamespace

from vip_fvs import multi_source_index, multi_source_lifecycle
from vip_fvs.multi_source_state_lock import MultiSourceStateLock
from vip_fvs.real_source_service import resume_multi_source_reconciliation
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


@dataclass(frozen=True)
class _WorkerSpec:
    mode: str
    index_root: str
    media_root: str
    filename: str
    revision: str
    expected_epoch: int | None = None


def _manifest_for_existing(source: Path, revision: str) -> MultiSourceManifest:
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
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
    manifest_digest = hashlib.sha256(f"{source.name}:{revision}:{digest}".encode("utf-8")).hexdigest()
    return MultiSourceManifest((entry,), manifest_digest)


def _make_manifest(root: Path, filename: str, payload: bytes, revision: str) -> MultiSourceManifest:
    source = root / filename
    source.write_bytes(payload)
    return _manifest_for_existing(source, revision)


class _ProcessStubEngine:
    def __init__(self, delay_seconds: float = 0.05) -> None:
        self._delay_seconds = delay_seconds
        self.spec = SimpleNamespace(generation_id="gen-mp", space_id="space-mp")

    def build_generation_spec(self, _space):
        return self.spec

    def index_source(self, path: Path, _index_root: Path, _spec, _embedder):
        time.sleep(self._delay_seconds)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return SimpleNamespace(
            path=str(path),
            source_sha256=digest,
            disposition="INDEXED",
            row_start=0,
            row_end=1,
            error=None,
        )


def _worker_hold_lock(index_root_str: str, journal_str: str, hold_seconds: float, queue) -> None:
    with MultiSourceStateLock(index_root=Path(index_root_str), journal_path=Path(journal_str)):
        start = time.monotonic()
        time.sleep(hold_seconds)
        end = time.monotonic()
    queue.put((start, end))


@dataclass(frozen=True)
class _ResumeWorkerSpec:
    index_root: str
    journal_path: str
    prev_path: str
    prev_rev: str
    curr_path: str
    curr_rev: str


def _worker_resume(spec: _ResumeWorkerSpec, queue) -> None:
    import persistent_local_index.indexer as pli_indexer

    pli_indexer.remove_source_location = lambda *_args, **_kwargs: SimpleNamespace(removed=True)
    try:
        previous = _manifest_for_existing(Path(spec.prev_path), spec.prev_rev)
        current = _manifest_for_existing(Path(spec.curr_path), spec.curr_rev)
        journal = resume_multi_source_reconciliation(
            Path(spec.journal_path),
            previous,
            current,
            index_root=Path(spec.index_root),
            engine=_ProcessStubEngine(delay_seconds=0.05),
            semantic_space=object(),
            image_embedder=lambda _paths: None,
            authorize_source=lambda _entry: True,
        )
        queue.put((
            spec.curr_rev,
            "ok",
            current.manifest_digest,
            all(op.state == "COMPLETE" for op in journal.operations),
        ))
    except Exception as exc:  # noqa: BLE001
        queue.put((spec.curr_rev, "err", f"{type(exc).__name__}:{exc}", False))


def _run_index_or_reconcile(spec: _WorkerSpec, current: MultiSourceManifest) -> None:
    common = {
        "index_root": Path(spec.index_root),
        "engine": _ProcessStubEngine(delay_seconds=0.04),
        "semantic_space": object(),
        "image_embedder": lambda _paths: None,
        "authorize_source": lambda _entry: True,
    }
    if spec.expected_epoch is not None:
        common["expected_binding_epoch"] = spec.expected_epoch
    if spec.mode == "index":
        multi_source_index.index_multi_source_manifest(current, **common)
        return
    prev = _manifest_for_existing(Path(spec.media_root) / "seed.mp4", "rev-seed")
    multi_source_lifecycle.reconcile_multi_source_index(prev, current, **common)


def _worker_index_or_reconcile(spec: _WorkerSpec, queue) -> None:
    import persistent_local_index.indexer as pli_indexer

    pli_indexer.remove_source_location = lambda *_args, **_kwargs: SimpleNamespace(removed=True)
    try:
        payload = f"bytes-{spec.revision}".encode("utf-8")
        current = _make_manifest(Path(spec.media_root), spec.filename, payload, spec.revision)
        _run_index_or_reconcile(spec, current)
        queue.put((spec.mode, "ok", current.manifest_digest))
    except Exception as exc:  # noqa: BLE001
        queue.put((spec.mode, "err", f"{type(exc).__name__}:{exc}"))


def _run_and_join(procs: list, timeout: float = 20.0) -> None:
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(timeout=timeout)
        assert proc.exitcode == 0


def test_multiprocess_state_lock_mutual_exclusion(tmp_path: Path) -> None:
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue()
    args = (str(tmp_path / "index"), str(tmp_path / "journal.json"), 0.12, queue)
    _run_and_join([ctx.Process(target=_worker_hold_lock, args=args) for _ in range(3)], timeout=15.0)

    intervals = sorted([queue.get(timeout=5.0) for _ in range(3)], key=lambda item: item[0])
    assert len(intervals) == 3
    for first, second in zip(intervals, intervals[1:]):
        assert first[1] <= second[0] + 1e-4


def test_multiprocess_distinct_concurrent_successors_allow_at_most_one_commit(
    tmp_path: Path,
) -> None:
    """Two concurrent writers proposing distinct successors from the same authoritative
    predecessor: at most one commits at epoch 2; the other refuses before creating its
    journal and leaves the committed binding intact."""
    ctx = multiprocessing.get_context("spawn")
    index_root, media_root = tmp_path / "index", tmp_path / "media"
    media_root.mkdir()
    seed = _make_manifest(media_root, "seed.mp4", b"seed-bytes", "rev-seed")
    cand_a = _make_manifest(media_root, "cand_a.mp4", b"bytes-a", "rev-a")
    cand_b = _make_manifest(media_root, "cand_b.mp4", b"bytes-b", "rev-b")

    multi_source_index.index_multi_source_manifest(
        seed,
        index_root=index_root,
        engine=_ProcessStubEngine(delay_seconds=0.0),
        semantic_space=object(),
        image_embedder=lambda _paths: None,
        authorize_source=lambda _entry: True,
    )
    assert multi_source_index._read_manifest_binding(index_root)["binding_epoch"] == 1

    journal_a = tmp_path / "journal_a.json"
    journal_b = tmp_path / "journal_b.json"
    out_q = ctx.Queue()
    spec_a = _ResumeWorkerSpec(
        str(index_root), str(journal_a),
        str(media_root / "seed.mp4"), "rev-seed",
        str(media_root / "cand_a.mp4"), "rev-a",
    )
    spec_b = _ResumeWorkerSpec(
        str(index_root), str(journal_b),
        str(media_root / "seed.mp4"), "rev-seed",
        str(media_root / "cand_b.mp4"), "rev-b",
    )
    _run_and_join([
        ctx.Process(target=_worker_resume, args=(spec_a, out_q)),
        ctx.Process(target=_worker_resume, args=(spec_b, out_q)),
    ])

    results = [out_q.get(timeout=5.0) for _ in range(2)]
    winners = [item for item in results if item[1] == "ok"]
    losers = [item for item in results if item[1] == "err"]
    assert len(winners) == 1, results
    assert len(losers) == 1, results
    assert winners[0][3] is True
    assert "MULTI_SOURCE_BINDING_EPOCH_CONFLICT" in losers[0][2]

    binding = multi_source_index._read_manifest_binding(index_root)
    assert binding is not None
    assert binding["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA_V2
    assert binding["binding_epoch"] == 2
    assert binding["manifest_digest"] == winners[0][2]

    winner_journal = journal_a if winners[0][0] == "rev-a" else journal_b
    loser_journal = journal_b if winners[0][0] == "rev-a" else journal_a
    assert not loser_journal.exists()
    winner_doc = json.loads(winner_journal.read_text(encoding="utf-8"))
    assert all(op["state"] == "COMPLETE" for op in winner_doc["operations"])
    assert cand_a.manifest_digest != cand_b.manifest_digest


def test_multiprocess_concurrent_identical_idempotent_resume_and_explicit_stale_cas(
    tmp_path: Path,
) -> None:
    """Two concurrent writers executing the same transition on the same journal converge
    idempotently to a single epoch increment; an explicit stale CAS writer still refuses."""
    ctx = multiprocessing.get_context("spawn")
    index_root, media_root = tmp_path / "index", tmp_path / "media"
    media_root.mkdir()
    journal_path = tmp_path / "shared_journal.json"
    seed = _make_manifest(media_root, "seed.mp4", b"seed-bytes", "rev-seed")
    target = _make_manifest(media_root, "clip_resume.mp4", b"resume-bytes", "rev-resume")

    multi_source_index.index_multi_source_manifest(
        seed,
        index_root=index_root,
        engine=_ProcessStubEngine(delay_seconds=0.0),
        semantic_space=object(),
        image_embedder=lambda _paths: None,
        authorize_source=lambda _entry: True,
    )
    assert multi_source_index._read_manifest_binding(index_root)["binding_epoch"] == 1

    resume_q = ctx.Queue()
    resume_spec = _ResumeWorkerSpec(
        str(index_root), str(journal_path),
        str(media_root / "seed.mp4"), "rev-seed",
        str(media_root / "clip_resume.mp4"), "rev-resume",
    )
    _run_and_join([
        ctx.Process(target=_worker_resume, args=(resume_spec, resume_q)),
        ctx.Process(target=_worker_resume, args=(resume_spec, resume_q)),
    ])

    outcomes = [resume_q.get(timeout=5.0) for _ in range(2)]
    assert outcomes == [
        ("rev-resume", "ok", target.manifest_digest, True),
        ("rev-resume", "ok", target.manifest_digest, True),
    ]
    journal_doc = json.loads(journal_path.read_text(encoding="utf-8"))
    assert all(op["state"] == "COMPLETE" for op in journal_doc["operations"])

    binding = multi_source_index._read_manifest_binding(index_root)
    assert binding is not None
    assert binding["schema_version"] == multi_source_index._MANIFEST_BINDING_SCHEMA_V2
    assert binding["binding_epoch"] == 2
    assert binding["manifest_digest"] == target.manifest_digest

    stale_q = ctx.Queue()
    stale_spec = _WorkerSpec("index", str(index_root), str(media_root), "stale.mp4", "rev-stale", 1)
    _run_and_join([ctx.Process(target=_worker_index_or_reconcile, args=(stale_spec, stale_q))], timeout=15.0)
    mode, status, detail = stale_q.get(timeout=5.0)
    assert (mode, status) == ("index", "err")
    assert "MULTI_SOURCE_BINDING_EPOCH_CONFLICT" in detail
    assert multi_source_index._read_manifest_binding(index_root) == binding
