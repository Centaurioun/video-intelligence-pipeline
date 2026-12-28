"""Synthetic tests proving read-only fan-out decoupling from MCP and SQLite locks."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from dataclasses import dataclass, replace
import hashlib
import io
import json
import os
from pathlib import Path
import threading
from types import SimpleNamespace
from typing import Any

import mcp.types as types
from PIL import Image
import pytest

from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    build_video_identity,
    open_video_revision,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs import (
    collections as collections_mod,
    mcp_server,
    personal_delivery,
    personal_library_publication as pub_mod,
    personal_preview_adapter,
)
from vip_fvs._mcp_concurrency import AsyncRWCoordinator
from vip_fvs._personal_collection_save import ShortlistContext, run_scoped_shortlist
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs._personal_request_scope import ReviewRefRegistry
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_library_indexing import (
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_management import Management, workspace
from vip_fvs.personal_model_ipc import ReleaseIdentity


class _CountingClient:
    """Thread-safe deterministic synthetic embedding client with call counters."""

    def __init__(self, dim: int = 2) -> None:
        self._release = ReleaseIdentity("generated-video-profile", "r1", "a" * 64)
        self._dim = dim
        self._lock = threading.Lock()
        self.embed_text_calls: list[list[str]] = []

    def embed_texts(self, texts: list[str], *, timeout: float = 10) -> list[list[float]]:
        with self._lock:
            self.embed_text_calls.append(list(texts))
        vec = [0.0] * self._dim
        vec[0] = 1.0
        return [vec for _ in texts]

    def embed_videos(self, videos: list[list[bytes]], *, timeout: float = 10) -> list[list[float]]:
        vectors = []
        for idx, _ in enumerate(videos):
            vec = [0.0] * self._dim
            vec[0] = 0.9 - (idx % 5) * 0.05
            vec[1] = (1.0 - vec[0] ** 2) ** 0.5
            vectors.append(vec)
        return vectors


class _FakeExecutionOwner:
    def __init__(self, job_id: str, execution_id: str) -> None:
        self.job_id = job_id
        self.execution_id = execution_id

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        matched = (job_id, execution_id) == (self.job_id, self.execution_id)
        return ExecutionObservation(matched, job_id, execution_id, running=matched)


@dataclass(frozen=True)
class _LibrarySeedConfig:
    name: str
    file_count: int = 1
    seed_previews: bool = False


@dataclass(frozen=True)
class _PreviewSeedContext:
    state: Path
    library_id: str
    generation_id: str


def _jpeg_bytes(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, format="JPEG")
    return buf.getvalue()


def _build_entry_spec(base_expected: dict, base_declared: dict, entry: Any, idx: int):
    frame_bytes = f"frame-{entry.occurrence_id}-{idx}".encode("utf-8")
    frame_sha = hashlib.sha256(frame_bytes).hexdigest()
    window = OrderedVideoWindow(
        entry.sha256,
        base_expected["stream_index"],
        base_expected["start_pts"],
        base_expected["end_pts_exclusive"],
        base_expected["timebase_num"],
        base_expected["timebase_den"],
        base_expected["construction_id"],
        base_expected["sampling_policy_id"],
        base_expected["sampling_policy_version"],
        (OrderedVideoFrame(f"f-{idx}", base_expected["start_pts"], frame_sha, frame_bytes),),
    )
    wfp = ordered_video_window_fingerprint(window)
    auth_ref = "generated-root-capability"
    binding = {
        "occurrence_id": entry.occurrence_id,
        "source_revision_id": entry.source_revision_id,
        "authorization_ref": auth_ref,
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=wfp,
            occurrence_id=entry.occurrence_id,
            source_revision_id=entry.source_revision_id,
            source_sha256=entry.sha256,
            authorization_ref=auth_ref,
            stream_index=window.stream_index,
            start_pts=window.start_pts,
            end_pts_exclusive=window.end_pts_exclusive,
            timebase_num=window.timebase_num,
            timebase_den=window.timebase_den,
        ),
    }
    exp = dict(
        base_expected,
        expected_ordinal=idx,
        source_sha256=entry.sha256,
        window_fingerprint=wfp,
        occurrence_bindings=(binding,),
    )
    dec = dict(
        base_declared,
        inventory_ordinal=idx,
        occurrence_id=entry.occurrence_id,
        source_revision_id=entry.source_revision_id,
        source_sha256=entry.sha256,
        authorization_ref=auth_ref,
    )
    return exp, dec, VideoWindowUnit(entry=entry, window=window, occurrence_bindings=(binding,))


def _build_multi_entry_spec(entries: tuple[Any, ...]):
    template = VideoBuildSpec.synthetic_fixture()
    base_expected = dict(template.expected_coverage[0])
    base_declared = dict(template.declared_inventory[0])
    expected_list, declared_list, units = [], [], []
    for idx, entry in enumerate(entries):
        exp, dec, unit = _build_entry_spec(base_expected, base_declared, entry, idx)
        expected_list.append(exp)
        declared_list.append(dec)
        units.append(unit)
    spec = replace(
        template,
        declared_inventory=tuple(declared_list),
        expected_coverage=tuple(expected_list),
    )
    return spec, tuple(units)


def _bind_library(state: Path, library_id: str, root: Path) -> None:
    st = root.lstat()
    (state / library_id).write_text(json.dumps([str(root), st.st_dev, st.st_ino]))


def _seed_library_previews(ctx: _PreviewSeedContext, identity: Any, inventory: Any) -> None:
    preview_svc = personal_preview_adapter.PersonalPreviewService(ctx.state)
    cache = preview_svc.cache_for(ctx.library_id)
    entries = {(e.occurrence_id, e.source_revision_id): e for e in inventory.entries}
    for idx, window in enumerate(identity.expected_coverage):
        binding = window["occurrence_bindings"][0]
        entry = entries[(binding["occurrence_id"], binding["source_revision_id"])]
        raw = _jpeg_bytes(((idx * 37) % 255, (idx * 71) % 255, (idx * 113) % 255))
        for profile in ("CARD", "SELECTED"):
            cache.put_derivative(
                generation_id=ctx.generation_id,
                source_revision_id=entry.source_revision_id,
                source_sha256=entry.sha256,
                stream_index=int(window["stream_index"]),
                window_fingerprint=window["window_fingerprint"],
                sample_id=f"s-{idx}",
                pts=int(window["start_pts"]),
                timebase_num=int(window["timebase_num"]),
                timebase_den=int(window["timebase_den"]),
                profile=profile,
                raw_frame_bytes=raw,
            )


def _index_and_publish(state: Path, root: Path, library_id: str, client: _CountingClient):
    jobs = JobStore(state / "jobs")
    index_dir = state / "index"
    index_dir.mkdir(exist_ok=True)
    try:
        inv_root = InventoryRoot.create(root, library_id)
        inventory = scan_inventory(inv_root)
        spec, units = _build_multi_entry_spec(inventory.entries)
        identity = build_video_identity(spec)
        paths = video_revision_paths(index_dir, identity.video_generation_id, identity.video_revision_id)
        job = jobs.begin_preparation(library_id)
        jobs.finish_preparation(job.job_id, job.execution_id, tuple(u.fingerprint for u in units))
        job = jobs.transition(job.job_id, "RUNNING", execution_id=f"exec-{library_id}")
        owner = _FakeExecutionOwner(job.job_id, job.execution_id)
        with open_video_revision(paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=inv_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=owner,
                video_store=store,
                units=units,
                client=client,
                batch_size=4,
            )
        finish_video_index_job(paths, identity, inv_root, inventory, jobs, job.job_id, owner)
        expected_cur = pub_mod.current_record_token(index_dir, library_id)
        manifest = pub_mod.publish(
            index_dir, inv_root, inventory, jobs, job.job_id, identity, expected_current=expected_cur,
        )
        return manifest, identity, inventory
    finally:
        jobs.close()


def _publish_synthetic_library(
    state: Path,
    root: Path,
    client: _CountingClient,
    cfg: _LibrarySeedConfig,
) -> tuple[str, str]:
    root.mkdir(parents=True, exist_ok=True)
    for idx in range(cfg.file_count):
        (root / f"{cfg.name}_clip_{idx:03d}.mp4").write_bytes(f"video-{cfg.name}-{idx}".encode("utf-8"))
    db = PersonalLibraryRegistry(state / "registry")
    try:
        item = db.create(cfg.name, str(root))
        _bind_library(state, item.library_id, root)
    finally:
        db.close()
    manifest, identity, inventory = _index_and_publish(state, root, item.library_id, client)
    if cfg.seed_previews:
        _seed_library_previews(_PreviewSeedContext(state, item.library_id, manifest.sha256), identity, inventory)
    return item.library_id, manifest.sha256


def _write_management_config(config_path: Path, *, collection_write: bool = True) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps({"collection_write": collection_write, "collection_read": True}))
    os.chmod(config_path, 0o600)


def _make_eight_library_fixture(tmp_path: Path, *, file_count: int = 1, seed_previews: bool = True):
    state = tmp_path / "state"
    state.mkdir()
    client = _CountingClient()
    library_ids = []
    for idx in range(8):
        cfg = _LibrarySeedConfig(name=f"lib{idx}", file_count=file_count, seed_previews=seed_previews)
        lid, _gen = _publish_synthetic_library(state, tmp_path / f"lib_{idx}", client, cfg)
        library_ids.append(lid)
    policy = PersonalMcpSessionPolicy(
        session_id="session-decouple-1",
        allowed_library_ids=frozenset(library_ids),
        allow_frame_bytes=True,
    )
    frame_policy = FrameDisclosurePolicy(allow_frame_disclosure=True)
    service = SimpleNamespace(state=state, client=client, allowed=None)
    return state, client, library_ids, policy, frame_policy, service


def _install_shortlist_counters(monkeypatch):
    counts: dict[str, list[str]] = {"loads": [], "restores": [], "previews": []}
    orig_load = pub_mod.completed_generation_with_inventory
    orig_restore = personal_delivery.DeliveryService.restore
    orig_resolve = personal_preview_adapter.PersonalPreviewService._resolve_verified_window

    def counted_load(index, library_id, jobs):
        counts["loads"].append(library_id)
        return orig_load(index, library_id, jobs)

    def counted_restore(self, item):
        counts["restores"].append(item.library_id)
        return orig_restore(self, item)

    def counted_resolve(self, *args):
        counts["previews"].append(args[3])
        return orig_resolve(self, *args)

    monkeypatch.setattr(pub_mod, "completed_generation_with_inventory", counted_load)
    monkeypatch.setattr(personal_delivery.DeliveryService, "restore", counted_restore)
    monkeypatch.setattr(personal_preview_adapter.PersonalPreviewService, "_resolve_verified_window", counted_resolve)
    return counts


def test_shortlist_eight_libraries_single_embed_single_load_single_preview(tmp_path, monkeypatch):
    _state, client, library_ids, policy, frame_policy, service = _make_eight_library_fixture(
        tmp_path, file_count=1, seed_previews=True,
    )
    counts = _install_shortlist_counters(monkeypatch)
    ctx = ShortlistContext(service, policy, frame_policy, ReviewRefRegistry())
    result = run_scoped_shortlist(
        ctx,
        {"library_ids": library_ids, "english_query": "sunset beach", "diverse": True},
    )
    assert result["status"] == "OK"
    assert len(result["hits"]) == 8
    assert len(client.embed_text_calls) == 1
    assert sorted(counts["loads"]) == sorted(library_ids)
    assert len(counts["restores"]) == 8
    assert len(counts["previews"]) == 8


def _record_probe(probes: dict[str, Any], bucket: str, value: str, label: str) -> None:
    if bucket:
        probes[bucket].append(value)
    if probes["in_batch"]:
        probes["inside_batch"].append(label)


def _make_atomic_probe(orig_atomic, probes: dict[str, Any]):
    @contextmanager
    def tracked_atomic(self):
        with orig_atomic(self):
            probes["in_batch"] = True
            try:
                yield
            finally:
                probes["in_batch"] = False

    return tracked_atomic


def _install_save_batch_probes(monkeypatch):
    probes: dict[str, Any] = {
        "in_batch": False,
        "inside_batch": [],
        "loads": [],
        "restores": [],
        "searches": [],
    }
    orig_load = pub_mod.completed_generation_with_inventory
    orig_restore = personal_delivery.DeliveryService.restore
    orig_verify = personal_delivery.DeliveryWindowReferenceVerifier.verify
    orig_search = pub_mod.search

    monkeypatch.setattr(
        collections_mod.CollectionStore,
        "atomic_batch",
        _make_atomic_probe(collections_mod.CollectionStore.atomic_batch, probes),
    )
    monkeypatch.setattr(
        pub_mod,
        "completed_generation_with_inventory",
        lambda index, library_id, jobs: (
            _record_probe(probes, "loads", library_id, "completed_generation"),
            orig_load(index, library_id, jobs),
        )[1],
    )
    monkeypatch.setattr(
        personal_delivery.DeliveryService,
        "restore",
        lambda self, item: (
            _record_probe(probes, "restores", item.library_id, "restore"),
            orig_restore(self, item),
        )[1],
    )
    monkeypatch.setattr(
        personal_delivery.DeliveryWindowReferenceVerifier,
        "verify",
        lambda self, candidate: (
            _record_probe(probes, "", "", "verify"),
            orig_verify(self, candidate),
        )[1],
    )
    monkeypatch.setattr(
        pub_mod,
        "search",
        lambda *args, **kwargs: (
            probes["searches"].append(args[1]),
            orig_search(*args, **kwargs),
        )[1],
    )
    return probes


def _build_hundred_hit_fixture(tmp_path: Path):
    state = tmp_path / "state"
    state.mkdir()
    client = _CountingClient()
    library_ids = []
    for idx in range(4):
        cfg = _LibrarySeedConfig(name=f"lib{idx}", file_count=25, seed_previews=False)
        lid, _gen = _publish_synthetic_library(state, tmp_path / f"lib_{idx}", client, cfg)
        library_ids.append(lid)
    policy = PersonalMcpSessionPolicy(session_id="session-save-100", allowed_library_ids=frozenset(library_ids))
    service = SimpleNamespace(state=state, client=client, allowed=None)
    review_registry = ReviewRefRegistry()
    shortlist_res = run_scoped_shortlist(
        ShortlistContext(service, policy, None, review_registry),
        {"library_ids": library_ids, "english_query": "dance rehearsal", "alternatives": 15},
    )
    assert shortlist_res["status"] == "OK" and len(shortlist_res["hits"]) == 100
    config_path = tmp_path / "config" / "management.json"
    _write_management_config(config_path)
    return service, policy, config_path, review_registry, client, library_ids, shortlist_res["hits"]


def test_collection_save_100_reviewed_refs_zero_search_and_minimal_atomic_batch(tmp_path, monkeypatch):
    service, policy, config_path, review_registry, client, library_ids, hits = _build_hundred_hit_fixture(tmp_path)
    reviewed_refs = [h["review_ref"] for h in hits]
    client.embed_text_calls.clear()
    probes = _install_save_batch_probes(monkeypatch)

    manager = Management(service, policy, config_path, review_registry=review_registry)
    saved = manager.write(
        None,
        "Hundred Clips",
        library_ids=library_ids,
        english_query="dance rehearsal",
        reviewed_refs=reviewed_refs,
    )
    assert saved["status"] == "OK" and saved["created"] is True and saved["count"] == 100
    assert probes["searches"] == []
    assert client.embed_text_calls == []
    assert len(probes["restores"]) == 4
    assert len(probes["loads"]) == 4
    assert probes["inside_batch"] == []

    resaved = manager.write(
        None,
        "Hundred Clips",
        library_ids=library_ids,
        english_query="dance rehearsal",
        reviewed_refs=reviewed_refs,
    )
    assert resaved["status"] == "OK" and resaved["created"] is False
    assert resaved["collection_id"] == saved["collection_id"]


def test_collection_save_legacy_opaque_refs_fallback_path(tmp_path):
    service, policy, config_path, _reg, client, library_ids, hits = _build_hundred_hit_fixture(tmp_path)
    reviewed_refs = [h["review_ref"] for h in hits[:3]]
    client.embed_text_calls.clear()
    # Empty registry simulates legacy opaque refs without session metadata.
    manager = Management(service, policy, config_path, review_registry=ReviewRefRegistry())
    saved = manager.write(
        None,
        "Legacy Fallback",
        library_ids=library_ids,
        english_query="dance rehearsal",
        reviewed_refs=reviewed_refs,
    )
    assert saved["status"] == "OK" and saved["created"] is True and saved["count"] == 3
    assert len(client.embed_text_calls) == 1


def test_collection_save_fail_closed_on_revoked_library_stale_generation_and_query_mismatch(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    client = _CountingClient()
    root = tmp_path / "lib_0"
    lid, _gen = _publish_synthetic_library(state, root, client, _LibrarySeedConfig(name="lib0", file_count=2))
    policy = PersonalMcpSessionPolicy(session_id="session-fc", allowed_library_ids=frozenset({lid}))
    service = SimpleNamespace(state=state, client=client, allowed=None)
    review_registry = ReviewRefRegistry()
    shortlist_res = run_scoped_shortlist(
        ShortlistContext(service, policy, None, review_registry),
        {"library_ids": [lid], "english_query": "ocean waves"},
    )
    refs = [h["review_ref"] for h in shortlist_res["hits"]]
    config_path = tmp_path / "config" / "management.json"
    _write_management_config(config_path)

    client.embed_text_calls.clear()
    mgr = Management(service, policy, config_path, review_registry=review_registry)
    assert mgr.write(None, "Bad Query", library_ids=[lid], english_query="snow", reviewed_refs=refs) == {
        "status": "ERROR", "error_code": "STALE_REVIEW",
    }
    assert client.embed_text_calls == []

    revoked_policy = PersonalMcpSessionPolicy(session_id="session-fc", allowed_library_ids=frozenset())
    revoked_mgr = Management(service, revoked_policy, config_path, review_registry=review_registry)
    assert revoked_mgr.write(None, "Revoked", library_ids=[lid], english_query="ocean waves", reviewed_refs=refs) == {
        "status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED",
    }

    other_policy = PersonalMcpSessionPolicy(session_id="session-other", allowed_library_ids=frozenset({lid}))
    other_mgr = Management(service, other_policy, config_path, review_registry=review_registry)
    assert other_mgr.write(None, "Bogus", library_ids=[lid], english_query="ocean waves", reviewed_refs=["0" * 32]) == {
        "status": "ERROR", "error_code": "STALE_REVIEW",
    }

    (root / "lib0_extra.mp4").write_bytes(b"new-video-content")
    _index_and_publish(state, root, lid, client)

    client.embed_text_calls.clear()
    assert mgr.write(None, "Stale Gen", library_ids=[lid], english_query="ocean waves", reviewed_refs=refs) == {
        "status": "ERROR", "error_code": "STALE_REVIEW",
    }
    assert client.embed_text_calls == []

    with workspace(service, policy, restore_on_init=False) as (ws, _allowed):
        with pytest.raises(ValueError, match="STALE_GENERATION"):
            ws.prepare_verified_window_reference(dict(shortlist_res["hits"][0], query="ocean waves"))


class _ConcurrencyHarness:
    """Tracks reader/writer overlap for MCP server concurrency tests."""

    def __init__(self) -> None:
        self.shortlist_entered = threading.Event()
        self.release_shortlist = threading.Event()
        self.overlaps: list[str] = []
        self._lock = threading.Lock()
        self._readers = 0
        self._writers = 0

    def slow_shortlist(self, **_kw):
        with self._lock:
            self._readers += 1
            if self._writers > 0:
                self.overlaps.append("reader_during_writer")
        self.shortlist_entered.set()
        self.release_shortlist.wait(timeout=5.0)
        with self._lock:
            self._readers -= 1
        return {"status": "OK", "hits": [], "selections": [], "shortfall": 1}

    def fast_status(self, **kw):
        with self._lock:
            if self._writers > 0:
                self.overlaps.append("status_during_writer")
        return {"status": "OK", "library_id": kw["library_id"], "state": "IDLE"}

    def mutating_save(self, **_kw):
        with self._lock:
            if self._readers > 0 or self._writers > 0:
                self.overlaps.append("writer_overlap")
            self._writers += 1
        try:
            return {"status": "OK", "collection_id": "col-1", "count": 1, "created": True}
        finally:
            with self._lock:
                self._writers -= 1


def test_mcp_server_concurrent_readonly_and_exclusive_mutations():
    harness = _ConcurrencyHarness()
    server = mcp_server._make_server({
        "library_shortlist": harness.slow_shortlist,
        "library_status": harness.fast_status,
        "collection_save": harness.mutating_save,
    })

    async def scenario():
        call_tool = server._request_handlers["tools/call"].handler
        shortlist_params = types.CallToolRequestParams(
            name="library_shortlist",
            arguments={"library_ids": ["lib1"], "english_query": "sunset"},
        )
        status_params = types.CallToolRequestParams(
            name="library_status",
            arguments={"library_id": "lib1"},
        )
        save_params = types.CallToolRequestParams(
            name="collection_save",
            arguments={
                "title": "Test",
                "english_query": "sunset",
                "library_ids": ["lib1"],
                "reviewed_refs": ["a" * 32],
            },
        )
        shortlist_task = asyncio.create_task(call_tool(None, shortlist_params))
        await asyncio.to_thread(harness.shortlist_entered.wait, 5.0)
        assert harness.shortlist_entered.is_set()

        status_res = await asyncio.wait_for(call_tool(None, status_params), timeout=2.0)
        assert not status_res.is_error
        assert not shortlist_task.done()

        save_task = asyncio.create_task(call_tool(None, save_params))
        await asyncio.sleep(0.05)
        assert not save_task.done()

        harness.release_shortlist.set()
        shortlist_res, save_res = await asyncio.gather(shortlist_task, save_task)
        assert not shortlist_res.is_error
        assert not save_res.is_error

    asyncio.run(scenario())
    assert harness.overlaps == []


def test_async_rw_coordinator_caps_concurrent_readers():
    coordinator = AsyncRWCoordinator(max_readers=2)
    active = 0
    peak = 0
    gate = asyncio.Event()

    async def reader():
        nonlocal active, peak
        async with coordinator.read_lock():
            active += 1
            peak = max(peak, active)
            await gate.wait()
            active -= 1

    async def scenario():
        tasks = [asyncio.create_task(reader()) for _ in range(4)]
        await asyncio.sleep(0.05)
        assert peak == 2
        gate.set()
        await asyncio.gather(*tasks)

    asyncio.run(scenario())
    assert peak == 2
