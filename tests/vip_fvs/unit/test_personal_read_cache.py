"""Synthetic tests for SealedGenerationCache, QueryVectorCache, and MCP read reuse."""
from __future__ import annotations

import hashlib
import io
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import anyio
import numpy as np
import pytest
from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    build_video_identity,
    open_video_revision,
    temporal_binding_sha256,
    video_revision_paths,
)
from PIL import Image

from vip_fvs import mcp_server, personal_delivery
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.media_presentation_contracts import HitKey, MediaScope
from vip_fvs.personal_delivery import (
    DeliveryService,
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
)
from vip_fvs.personal_frame_evidence import (
    FrameDisclosurePolicy,
    inspect_personal_frame_evidence,
)
from vip_fvs.personal_library_indexing import (
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_publication import publish
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_management import attach_management
from vip_fvs.personal_preview_adapter import PersonalPreviewService
from vip_fvs.personal_read_cache import (
    CachingModelClient,
    QueryVectorCache,
    SealedGenerationCache,
)
from vip_fvs.personal_shortlist import shortlist


class _CountingFakeClient:
    """Deterministic unit-norm fake model client counting embed_texts calls."""

    def __init__(self, *, dims: int = 2, release_tag: str = "synthetic-v1") -> None:
        self._dims = dims
        self._release = SimpleNamespace(tag=release_tag, production_images=False)
        self._client_id = "test-mcp-client"
        self.embed_calls = 0

    def embed_texts(self, texts, *, timeout: float = 10) -> list[list[float]]:
        self.embed_calls += 1
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vals = [digest[i] + 1.0 for i in range(self._dims)]
            raw = np.array(vals, dtype=np.float64)
            unit = raw / np.linalg.norm(raw)
            vectors.append(unit.tolist())
        return vectors


class _FakeExecutionOwner:
    """In-process execution owner and video embedder for synthetic indexing."""

    def __init__(self, execution_id: str) -> None:
        self.execution_id = execution_id

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        return ExecutionObservation(
            job_id=job_id,
            execution_id=execution_id,
            running=True,
            authority_confirmed=True,
        )

    def embed_videos(self, videos, *, timeout: float = 10) -> list[list[float]]:
        return [[0.6, 0.8] for _ in videos]


class _NoScanCoverage:
    """List wrapper that raises if linearly iterated after cache indexing."""

    def __init__(self, items: list[dict]) -> None:
        self._items = items
        self.forbid_iteration = False

    def __len__(self) -> int:
        return len(self._items)

    def __getitem__(self, index: int) -> dict:
        return self._items[index]

    def __iter__(self):
        if self.forbid_iteration:
            raise AssertionError("Unexpected linear scan over expected_coverage")
        return iter(self._items)


def _build_entry_unit(
    template: VideoBuildSpec,
    entry,
    index: int,
) -> tuple[dict, dict, VideoWindowUnit]:
    base_cov = dict(template.expected_coverage[0])
    frame_payload = f"frame-{entry.occurrence_id}-{index}".encode()
    frame_sha = hashlib.sha256(frame_payload).hexdigest()
    window = OrderedVideoWindow(
        entry.sha256,
        base_cov["stream_index"],
        base_cov["start_pts"],
        base_cov["end_pts_exclusive"],
        base_cov["timebase_num"],
        base_cov["timebase_den"],
        base_cov["construction_id"],
        base_cov["sampling_policy_id"],
        base_cov["sampling_policy_version"],
        (OrderedVideoFrame(
            f"f-{index}", base_cov["start_pts"], frame_sha, frame_payload,
        ),),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    auth_ref = "generated-root-capability"
    binding = {
        "occurrence_id": entry.occurrence_id,
        "source_revision_id": entry.source_revision_id,
        "authorization_ref": auth_ref,
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=fingerprint,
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
    base_cov.update(
        expected_ordinal=index,
        source_sha256=entry.sha256,
        window_fingerprint=fingerprint,
        occurrence_bindings=(binding,),
    )
    declared = dict(template.declared_inventory[0])
    declared.update(
        inventory_ordinal=index,
        occurrence_id=entry.occurrence_id,
        source_revision_id=entry.source_revision_id,
        source_sha256=entry.sha256,
        authorization_ref=auth_ref,
    )
    unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=(binding,))
    return declared, base_cov, unit


def _seal_synthetic_generation(
    state: Path,
    library_id: str,
    root: InventoryRoot,
    jobs: JobStore,
) -> tuple[object, object]:
    inventory = scan_inventory(root)
    template = VideoBuildSpec.synthetic_fixture()
    built = [
        _build_entry_unit(template, entry, idx)
        for idx, entry in enumerate(inventory.entries)
    ]
    spec = replace(
        template,
        declared_inventory=tuple(item[0] for item in built),
        expected_coverage=tuple(item[1] for item in built),
    )
    units = tuple(item[2] for item in built)
    identity = build_video_identity(spec)
    paths = video_revision_paths(
        state / "index", identity.video_generation_id, identity.video_revision_id,
    )
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    exec_id = f"exec-{job.job_id}"
    jobs.transition(job.job_id, "RUNNING", execution_id=exec_id)
    owner = _FakeExecutionOwner(exec_id)
    with open_video_revision(paths, identity, create=True) as store:
        execute_video_index_job(
            inventory_root=root,
            inventory=inventory,
            job_store=jobs,
            job_id=job.job_id,
            execution_owner=owner,
            video_store=store,
            units=units,
            client=owner,
            batch_size=min(len(units), 4),
        )
    finish_video_index_job(
        paths, identity, root, inventory, jobs, job.job_id, owner,
    )
    expected_current = pub.current_record_token(state / "index", library_id)
    manifest = publish(
        state / "index",
        root,
        inventory,
        jobs,
        job.job_id,
        identity,
        expected_current=expected_current,
    )
    return manifest, identity


def _write_binding(state: Path, library_id: str, media_dir: Path) -> None:
    st = media_dir.lstat()
    binding = [str(media_dir), st.st_dev, st.st_ino]
    path = state / library_id
    path.write_text(json.dumps(binding), encoding="utf-8")
    path.chmod(0o600)


def _create_indexed_library(
    state: Path,
    media_parent: Path,
    name: str,
    clip_count: int,
) -> tuple[str, Path, object]:
    media_dir = media_parent / name
    media_dir.mkdir(parents=True, exist_ok=True)
    for idx in range(clip_count):
        clip = media_dir / f"{name}_clip_{idx:02d}.mp4"
        clip.write_bytes(f"synthetic-video-{name}-{idx}".encode())
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        item = registry.create(name, str(media_dir))
        _write_binding(state, item.library_id, media_dir)
        root = InventoryRoot.create(media_dir, item.library_id)
        manifest, _identity = _seal_synthetic_generation(
            state, item.library_id, root, jobs,
        )
        return item.library_id, media_dir, manifest
    finally:
        jobs.close()
        registry.close()


def _init_personal_state(tmp_path: Path) -> tuple[Path, Path]:
    base = tmp_path / "workspace"
    state = base / "state"
    config_dir = base / "config"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    config_dir.mkdir(mode=0o700)
    mgmt_cfg = config_dir / "management.json"
    mgmt_cfg.write_text(
        json.dumps({"collection_read": True, "collection_write": True}),
        encoding="utf-8",
    )
    mgmt_cfg.chmod(0o600)
    return state, mgmt_cfg


def _build_mcp_handlers(
    state: Path,
    mgmt_cfg: Path,
    raw_client: _CountingFakeClient,
    library_ids: list[str],
) -> tuple[dict, SealedGenerationCache, CachingModelClient, PersonalMcpSessionPolicy]:
    policy = PersonalMcpSessionPolicy(
        session_id="mcp-test-session",
        allowed_library_ids=frozenset(library_ids),
        allow_frame_bytes=True,
    )
    frame_policy = FrameDisclosurePolicy(allow_frame_disclosure=True)
    gen_cache = SealedGenerationCache()
    cached_client = CachingModelClient(raw_client)
    surface_service = SimpleNamespace(
        state=state,
        client=cached_client,
        allowed=None,
        generation_cache=gen_cache,
    )

    def _dynamic(op: str):
        return lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state,
            cached_client,
            None,
            op,
            args,
            session_policy=policy,
            frame_policy=frame_policy,
            generation_cache=gen_cache,
        )

    handlers = {
        "library_list": _dynamic("library_list"),
        "library_status": _dynamic("library_status"),
        "library_search": _dynamic("library_search"),
        "library_inspect_frame": _dynamic("library_inspect_frame"),
    }
    handlers["library_shortlist"] = lambda **kw: shortlist(
        handlers["library_search"], inspect=handlers["library_inspect_frame"], **kw,
    )
    attach_management(handlers, surface_service, policy, mgmt_cfg)
    return handlers, gen_cache, cached_client, policy


def _lock_cached_coverages(gen_cache: SealedGenerationCache) -> None:
    for entry in gen_cache._entries.values():
        wrapped = _NoScanCoverage(list(entry.identity.expected_coverage))
        wrapped.forbid_iteration = True
        object.__setattr__(entry.identity, "expected_coverage", wrapped)


def test_shortlist_then_collection_save_reuses_query_vector_and_o1_maps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, mgmt_cfg = _init_personal_state(tmp_path)
    media_root = tmp_path / "media"
    lib_ids = [
        _create_indexed_library(state, media_root, f"lib{idx}", clip_count=13)[0]
        for idx in range(8)
    ]
    raw_client = _CountingFakeClient()
    handlers, gen_cache, _cached_client, _policy = _build_mcp_handlers(
        state, mgmt_cfg, raw_client, lib_ids,
    )

    load_calls = 0
    orig_load = pub.completed_generation_with_inventory

    def _counting_load(index: Path, library_id: str, jobs):
        nonlocal load_calls
        load_calls += 1
        return orig_load(index, library_id, jobs)

    restore_calls = 0
    orig_restore_live = DeliveryService._restore_live

    def _counting_restore(self, item):
        nonlocal restore_calls
        restore_calls += 1
        return orig_restore_live(self, item)

    monkeypatch.setattr(pub, "completed_generation_with_inventory", _counting_load)
    monkeypatch.setattr(DeliveryService, "_restore_live", _counting_restore)

    shortlist_res = handlers["library_shortlist"](
        library_ids=lib_ids, english_query="ballet rehearsal", alternatives=3,
    )
    assert shortlist_res["status"] == "OK"
    assert len(shortlist_res["hits"]) == 100
    assert raw_client.embed_calls == 1
    assert load_calls == 8

    _lock_cached_coverages(gen_cache)
    restore_calls = 0
    reviewed_refs = [hit["review_ref"] for hit in shortlist_res["hits"]]
    save_res = handlers["collection_save"](
        library_ids=lib_ids,
        english_query="ballet rehearsal",
        reviewed_refs=reviewed_refs,
        title="Rehearsal Selection",
    )
    assert save_res["status"] == "OK"
    assert save_res["count"] == 100
    assert save_res["created"] is True
    assert raw_client.embed_calls == 1
    assert load_calls == 8
    assert restore_calls <= 8 * 8 + 8


def test_new_generation_token_invalidates_cache_and_rejects_stale_refs(
    tmp_path: Path,
) -> None:
    state, mgmt_cfg = _init_personal_state(tmp_path)
    media_root = tmp_path / "media"
    lib_id, media_dir, old_manifest = _create_indexed_library(
        state, media_root, "lib0", clip_count=3,
    )
    raw_client = _CountingFakeClient()
    handlers, gen_cache, _cached_client, _policy = _build_mcp_handlers(
        state, mgmt_cfg, raw_client, [lib_id],
    )

    first = handlers["library_shortlist"](
        library_ids=[lib_id], english_query="studio warmup",
    )
    assert first["status"] == "OK"
    assert len(gen_cache) == 1
    old_refs = [hit["review_ref"] for hit in first["hits"]]

    (media_dir / "new_clip.mp4").write_bytes(b"fresh-clip-payload")
    jobs = JobStore(state / "jobs")
    try:
        root = InventoryRoot.create(media_dir, lib_id)
        new_manifest, _ = _seal_synthetic_generation(state, lib_id, root, jobs)
    finally:
        jobs.close()
    assert new_manifest.sha256 != old_manifest.sha256

    stale_save = handlers["collection_save"](
        library_ids=[lib_id],
        english_query="studio warmup",
        reviewed_refs=old_refs,
        title="Stale Save",
    )
    assert stale_save["status"] == "ERROR"
    assert stale_save["error_code"] == "STALE_REVIEW"
    assert gen_cache.misses >= 2

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    store = CollectionStore(state / "collections.sqlite3")
    try:
        view = DeliveryService(
            state, registry, jobs, raw_client, allowed=None, generation_cache=gen_cache,
        )
        verifier = DeliveryWindowReferenceVerifier(view)
        ws = PersonalCollectionWorkspace(store, view, verifier)
        col = store.create("Direct Stale Check")
        stale_hit = dict(first["hits"][0], query="studio warmup")
        with pytest.raises(ValueError, match="STALE_GENERATION"):
            ws.add_window_reference(col.collection_id, stale_hit)
    finally:
        store.close()
        jobs.close()
        registry.close()


def _offline_candidate(library_id: str, manifest_sha: str, hit: dict):
    hit_key = HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=hashlib.sha256(b"warm cache").hexdigest(),
        snapshot_sha256=manifest_sha,
        compatibility_sha256="0" * 64,
        generation_id=manifest_sha,
        revision_id="rev",
        row_id=0,
        expected_ordinal=0,
        window_fingerprint=hit["window_fingerprint"],
        occurrence_id=hit["occurrence_id"],
        source_revision_id="rev",
        source_sha256="0" * 64,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=30,
        timebase_num=1,
        timebase_den=10,
    )
    return WindowReferenceCandidate(
        hit_key=hit_key,
        original_query="warm cache",
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )


def test_revocation_and_offline_mount_fail_closed_without_leaking_cache(
    tmp_path: Path,
) -> None:
    state, mgmt_cfg = _init_personal_state(tmp_path)
    media_root = tmp_path / "media"
    lib_revoked, _revoked_dir, _ = _create_indexed_library(
        state, media_root, "revoked_lib", clip_count=2,
    )
    lib_offline, offline_dir, offline_manifest = _create_indexed_library(
        state, media_root, "offline_lib", clip_count=2,
    )
    raw_client = _CountingFakeClient()
    handlers, gen_cache, _cached_client, _policy = _build_mcp_handlers(
        state, mgmt_cfg, raw_client, [lib_revoked, lib_offline],
    )

    warmed = handlers["library_shortlist"](
        library_ids=[lib_revoked, lib_offline], english_query="warm cache",
    )
    assert warmed["status"] == "OK"
    assert len(gen_cache) == 2

    (state / lib_revoked).unlink()
    revoked_search = handlers["library_search"](
        library_id=lib_revoked, query="warm cache",
    )
    assert revoked_search["status"] == "ERROR"
    assert revoked_search["error_code"] == "LIBRARY_SCOPE_DENIED"
    assert revoked_search["hits"] == []

    offline_dir.rename(media_root / "offline_lib_unmounted")
    offline_hit = next(h for h in warmed["hits"] if h["library_id"] == lib_offline)
    frame_res = handlers["library_inspect_frame"](
        library_id=lib_offline,
        source_ref=offline_hit["occurrence_id"],
        window_fingerprint=offline_hit["window_fingerprint"],
    )
    assert frame_res["status"] == "ERROR"
    assert frame_res["error_code"] == "LIBRARY_UNAUTHORIZED"

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    store = CollectionStore(state / "collections.sqlite3")
    try:
        view = DeliveryService(
            state,
            registry,
            jobs,
            raw_client,
            allowed=None,
            generation_cache=gen_cache,
            memoize_restore_within_request=True,
        )
        verifier = DeliveryWindowReferenceVerifier(view)
        ws = PersonalCollectionWorkspace(store, view, verifier)
        col = store.create("Offline Check")
        hit_payload = dict(offline_hit, query="warm cache")
        with pytest.raises(ValueError, match="LIBRARY_OFFLINE"):
            ws.add_window_reference(col.collection_id, hit_payload)
        candidate = _offline_candidate(
            lib_offline, offline_manifest.sha256, offline_hit,
        )
        with pytest.raises(ValueError, match="LIBRARY_OFFLINE"):
            verifier.verify(candidate)
    finally:
        store.close()
        jobs.close()
        registry.close()


def test_lru_eviction_and_mcp_lifespan_shutdown_clears_caches(tmp_path: Path) -> None:
    state, _mgmt_cfg = _init_personal_state(tmp_path)
    media_root = tmp_path / "media"
    lib_ids = [
        _create_indexed_library(state, media_root, f"cap_{idx}", clip_count=1)[0]
        for idx in range(4)
    ]
    gen_cache = SealedGenerationCache(max_entries=2)
    jobs = JobStore(state / "jobs")
    try:
        for lib_id in lib_ids:
            gen_cache.get_or_load(state / "index", lib_id, jobs)
            assert len(gen_cache) <= 2
        assert gen_cache.evictions == 2
    finally:
        jobs.close()

    raw_client = _CountingFakeClient()
    q_cache = QueryVectorCache(max_entries=2)
    cached_client = CachingModelClient(raw_client, q_cache)
    for query in ("alpha", "beta", "gamma", "delta"):
        cached_client.embed_texts([query], timeout=10)
        assert len(q_cache) <= 2
    assert q_cache.evictions == 2
    assert not q_cache.put("rel", "sha", [2.0, 0.0])
    assert all("alpha" not in str(k) for k in q_cache._entries)

    server = mcp_server._make_server(
        {},
        cleanup_callbacks=(gen_cache.clear, cached_client.clear_cache),
    )

    async def _run_lifespan() -> None:
        async with server.lifespan(server):
            assert len(gen_cache) == 2
            assert len(q_cache) == 2

    anyio.run(_run_lifespan)
    assert len(gen_cache) == 0
    assert len(q_cache) == 0


def _seed_preview_derivatives(
    preview_service: PersonalPreviewService,
    lib_id: str,
    manifest_sha: str,
    entry,
) -> tuple[dict, dict]:
    window = entry.identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    inv_entry = entry.entry_by_occ_rev[
        (binding["occurrence_id"], binding["source_revision_id"])
    ]
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (120, 40, 200)).save(buf, "PNG")
    png_bytes = buf.getvalue()
    cache = preview_service.cache_for(lib_id)
    for profile in ("CARD", "SELECTED"):
        cache.put_derivative(
            generation_id=manifest_sha,
            source_revision_id=inv_entry.source_revision_id,
            source_sha256=inv_entry.sha256,
            stream_index=int(window["stream_index"]),
            window_fingerprint=window["window_fingerprint"],
            sample_id=f"w-{window['window_fingerprint'][:16]}-p0",
            pts=int(window["start_pts"]),
            timebase_num=int(window["timebase_num"]),
            timebase_den=int(window["timebase_den"]),
            profile=profile,
            raw_frame_bytes=png_bytes,
        )
    return window, binding


def _fail_reload(*_args, **_kwargs):
    raise AssertionError("Should hit SealedGenerationCache")


def test_frame_evidence_single_pass_preview_without_double_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, _mgmt_cfg = _init_personal_state(tmp_path)
    media_root = tmp_path / "media"
    lib_id, _media_dir, manifest = _create_indexed_library(
        state, media_root, "preview_lib", clip_count=1,
    )
    gen_cache = SealedGenerationCache()
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        view = DeliveryService(
            state,
            registry,
            jobs,
            _CountingFakeClient(),
            allowed=None,
            generation_cache=gen_cache,
            memoize_restore_within_request=True,
        )
        entry = gen_cache.get_or_load(state / "index", lib_id, jobs)
        preview_service = PersonalPreviewService(state, service=view)
        view.preview_service = preview_service
        window, binding = _seed_preview_derivatives(
            preview_service, lib_id, manifest.sha256, entry,
        )

        resolve_calls = 0
        orig_resolve = preview_service._resolve_verified_window

        def _counting_resolve(*args, **kwargs):
            nonlocal resolve_calls
            resolve_calls += 1
            return orig_resolve(*args, **kwargs)

        monkeypatch.setattr(
            preview_service, "_resolve_verified_window", _counting_resolve,
        )
        monkeypatch.setattr(pub, "completed_generation_with_inventory", _fail_reload)

        result = inspect_personal_frame_evidence(
            view,
            [lib_id],
            {
                "library_id": lib_id,
                "source_ref": binding["occurrence_id"],
                "window_fingerprint": window["window_fingerprint"],
                "profile": "CARD",
            },
            FrameDisclosurePolicy(allow_frame_disclosure=True),
        )
        assert result["status"] == "OK"
        assert resolve_calls == 1

        scope = MediaScope.from_dict({
            "kind": "RETAINED_WINDOW",
            "selection_id": (
                f"personal:{lib_id}:{manifest.sha256}:"
                f"{binding['occurrence_id']}:{window['window_fingerprint']}"
            ),
        })
        derivative_id = result["bundle"]["frames"][0]["derivative_id"]
        resolve_calls = 0
        img_res = preview_service.personal_image(scope, derivative_id)
        assert img_res["status"] == "OK"
        assert resolve_calls == 1
    finally:
        jobs.close()
        registry.close()
