"""Synthetic call-count, batch-verification, and fail-closed tests for request-scoped context."""
from __future__ import annotations

from dataclasses import dataclass
import io
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import numpy as np
from PIL import Image
import pytest

from vip_fvs import personal_delivery as pd
from vip_fvs import personal_frame_evidence as pfe
from vip_fvs import personal_library_publication as pub
from vip_fvs import personal_management as pm
from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_preview_adapter import PersonalPreviewService


class CountingList(list):
    """List wrapper that counts full-list iterations to detect linear scans."""

    def __init__(self, items):
        super().__init__(items)
        self.iter_count = 0

    def __iter__(self):
        self.iter_count += 1
        return super().__iter__()


class CountingEmbedClient:
    """Deterministic unit-norm embedder recording embed_texts call count."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim
        self.calls: list[list[str]] = []

    def embed_texts(self, texts, timeout=10):
        self.calls.append(list(texts))
        vec = np.zeros((1, self.dim), dtype=np.float64)
        vec[0, 0] = 1.0
        return vec.tolist()


@dataclass
class MultiLibraryWorld:
    state: Path
    config_path: Path
    library_ids: list[str]
    roots: dict[str, Path]
    bundles: dict[str, tuple[object, object, object]]
    matrices: dict[str, np.ndarray]
    coverages: dict[str, CountingList]
    client: CountingEmbedClient
    policy: pd.PersonalMcpSessionPolicy
    frame_policy: pd.FrameDisclosurePolicy


def _png_bytes(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_library_bundle(lib_idx: int, lib_id: str, windows_per_lib: int, dim: int):
    gen_sha = f"{lib_idx:064x}"
    entries = []
    declared = []
    coverage = []
    for w_idx in range(windows_per_lib):
        occ_id = f"occ-{lib_idx}-{w_idx:03d}"
        rev_id = f"rev-{lib_idx}-{w_idx:03d}"
        src_sha = f"{(lib_idx * 1000 + w_idx + 1):064x}"
        wf = f"{(lib_idx * 10000 + w_idx + 1):064x}"
        entries.append(SimpleNamespace(
            occurrence_id=occ_id,
            source_revision_id=rev_id,
            sha256=src_sha,
            relative_path=f"clip_{lib_idx}_{w_idx}.mp4",
        ))
        declared.append({
            "occurrence_id": occ_id,
            "source_revision_id": rev_id,
            "relative_path": f"clip_{lib_idx}_{w_idx}.mp4",
            "source_sha256": src_sha,
        })
        coverage.append({
            "window_fingerprint": wf,
            "expected_ordinal": w_idx,
            "stream_index": 0,
            "start_pts": w_idx * 300,
            "end_pts_exclusive": w_idx * 300 + 300,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": ({"occurrence_id": occ_id, "source_revision_id": rev_id},),
        })
    counted_cov = CountingList(coverage)
    manifest = SimpleNamespace(
        sha256=gen_sha,
        library_id=lib_id,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        included_occurrence_ids=tuple(e.occurrence_id for e in entries),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id=f"{(lib_idx + 100):064x}",
        video_revision_id=f"vrev-{lib_idx}",
        video_space_id="synthetic-space-v1",
        video_policy_id="synthetic-policy-v1",
        runtime_identity="synthetic-rt",
        declared_inventory=tuple(declared),
        expected_coverage=counted_cov,
    )
    snapshot = SimpleNamespace(entries=tuple(entries))
    mat = np.zeros((windows_per_lib, dim), dtype=np.float32)
    for row in range(windows_per_lib):
        mat[row, 0] = 0.99 - (row * 0.001)
        mat[row, 1] = float(np.sqrt(max(1e-6, 1.0 - mat[row, 0] ** 2)))
    return (manifest, identity, snapshot), mat, counted_cov


def _seed_previews(state: Path, lib_idx: int, lib_id: str, bundle) -> None:
    manifest, identity, snapshot = bundle
    cache = PersonalPreviewService(state).cache_for(lib_id)
    entries = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
    for w_idx, window in enumerate(list(identity.expected_coverage)[:4]):
        binding = window["occurrence_bindings"][0]
        entry = entries[(binding["occurrence_id"], binding["source_revision_id"])]
        color = ((lib_idx * 31 + w_idx * 17) % 255, (w_idx * 53 + 40) % 255, (lib_idx * 71 + 20) % 255)
        for profile in ("CARD", "SELECTED"):
            cache.put_derivative(
                generation_id=manifest.sha256,
                source_revision_id=entry.source_revision_id,
                source_sha256=entry.sha256,
                stream_index=0,
                window_fingerprint=window["window_fingerprint"],
                sample_id=f"s-{lib_idx}-{w_idx}",
                pts=window["start_pts"],
                timebase_num=1,
                timebase_den=30,
                profile=profile,
                raw_frame_bytes=_png_bytes(color),
            )


def _build_world(tmp_path: Path, monkeypatch, *, num_libs: int = 8, windows_per_lib: int = 14) -> MultiLibraryWorld:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    config_path = tmp_path / "management.json"
    config_path.write_text(json.dumps({"collection_write": True, "collection_read": True}))
    config_path.chmod(0o600)

    roots: dict[str, Path] = {}
    library_ids: list[str] = []
    reg = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = pd.DeliveryService(state, reg, jobs, None, allowed=None, desktop=True)
        for idx in range(num_libs):
            root = tmp_path / f"media_{idx}"
            root.mkdir()
            lid = desktop.desktop("library_create", {"path": str(root)})["library_id"]
            library_ids.append(lid)
            roots[lid] = root
    finally:
        jobs.close()
        reg.close()

    bundles: dict[str, tuple[object, object, object]] = {}
    matrices: dict[str, np.ndarray] = {}
    coverages: dict[str, CountingList] = {}
    for idx, lid in enumerate(library_ids):
        bundle, mat, cov = _make_library_bundle(idx, lid, windows_per_lib, dim=4)
        bundles[lid] = bundle
        matrices[lid] = mat
        coverages[lid] = cov
        _seed_previews(state, idx, lid, bundle)
        cov.iter_count = 0

    monkeypatch.setattr(
        pub, "completed_generation_with_inventory",
        lambda _idx, lid, _jobs: bundles[lid],
    )
    monkeypatch.setattr(
        pub, "_matrix",
        lambda _idx, manifest, _identity, **_kw: matrices[manifest.library_id],
    )
    policy = pd.PersonalMcpSessionPolicy(
        session_id="test-session", allow_all_registered=True, allow_frame_bytes=True,
    )
    frame_policy = pd.FrameDisclosurePolicy(allow_frame_disclosure=True)
    return MultiLibraryWorld(
        state=state,
        config_path=config_path,
        library_ids=library_ids,
        roots=roots,
        bundles=bundles,
        matrices=matrices,
        coverages=coverages,
        client=CountingEmbedClient(dim=4),
        policy=policy,
        frame_policy=frame_policy,
    )


def _wrap_counter(monkeypatch, counts: dict[str, int], spec: tuple[str, object, str]) -> None:
    key, target, attr = spec
    original = getattr(target, attr)

    def wrapped(*args, **kwargs):
        counts[key] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(target, attr, wrapped)


def _instrument_counts(monkeypatch) -> dict[str, int]:
    specs = (
        ("registry_open", PersonalLibraryRegistry, "__init__"),
        ("jobs_open", JobStore, "__init__"),
        ("delivery_init", pd.DeliveryService, "__init__"),
        ("restore", pd.DeliveryService, "restore"),
        ("gen_load", pub, "completed_generation_with_inventory"),
        ("personal_manifest", PersonalPreviewService, "personal_manifest"),
        ("personal_image", PersonalPreviewService, "personal_image"),
        ("collect_windows", pfe, "_collect_matching_windows"),
        ("verifier_verify", pd.DeliveryWindowReferenceVerifier, "verify"),
    )
    counts = {key: 0 for key, _, _ in specs}
    for spec in specs:
        _wrap_counter(monkeypatch, counts, spec)
    return counts


def test_shortlist_8_libraries_diverse_and_similar_to_call_counts(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=8, windows_per_lib=4)
    counts = _instrument_counts(monkeypatch)
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)

    diverse_res = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "sunset beach", "diverse": True},
    )
    assert diverse_res["status"] == "OK"
    assert diverse_res["compared"] == 8
    assert len(world.client.calls) == 1
    assert counts["registry_open"] == 1
    assert counts["jobs_open"] == 1
    assert counts["delivery_init"] == 1
    assert counts["gen_load"] == 8
    assert counts["restore"] == 8
    assert counts["collect_windows"] == 8
    assert counts["personal_manifest"] == 0
    assert counts["personal_image"] == 0
    for lid in world.library_ids:
        assert world.coverages[lid].iter_count == 1

    target_ref = diverse_res["hits"][0]["review_ref"]
    world.client.calls.clear()
    for k in counts:
        counts[k] = 0
    for cov in world.coverages.values():
        cov.iter_count = 0

    similar_res = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "sunset beach", "similar_to": target_ref},
    )
    assert similar_res["status"] == "OK"
    assert similar_res["reference"] == target_ref
    assert len(world.client.calls) == 1
    assert counts["registry_open"] == 1
    assert counts["jobs_open"] == 1
    assert counts["delivery_init"] == 1
    assert counts["gen_load"] == 8
    assert counts["restore"] == 8
    assert counts["collect_windows"] == 9
    assert counts["personal_manifest"] == 0
    assert counts["personal_image"] == 0
    for lid in world.library_ids:
        assert world.coverages[lid].iter_count == 1


def test_shortlist_fails_closed_on_dimension_and_profile_mismatch(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=2, windows_per_lib=2)
    bad_lid = world.library_ids[1]
    world.matrices[bad_lid] = np.ones((2, 8), dtype=np.float32)
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)

    res = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "ocean"},
    )
    assert res["status"] == "OK"
    assert len(world.client.calls) == 1
    assert res["unavailable"] == [{"library_id": bad_lid, "error_code": "DISCOVERY_FAILED"}]

    world.bundles[bad_lid][1].generation["qualification_mode"] = "PERSONAL_LOCAL"
    res2 = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "ocean"},
    )
    assert res2["status"] == "OK"
    assert res2["unavailable"] == [{"library_id": bad_lid, "error_code": "LIBRARY_CLIENT_PROFILE_MISMATCH"}]


def test_collection_save_100_refs_8_libraries_pre_tx_and_atomic(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=8, windows_per_lib=14)
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)
    preview = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "dancers", "alternatives": 15},
    )
    assert preview["status"] == "OK"
    refs = [h["review_ref"] for h in preview["hits"][:100]]
    assert len(refs) == 100

    world.client.calls.clear()
    for cov in world.coverages.values():
        cov.iter_count = 0
    counts = _instrument_counts(monkeypatch)
    events: list[str] = []
    orig_prepare = pd.PersonalCollectionWorkspace.prepare_verified_window_references
    orig_atomic = CollectionStore.atomic_batch

    def trace_prepare(self, hits, query):
        events.append("prepare_start")
        out = orig_prepare(self, hits, query)
        events.append("prepare_done")
        return out

    def trace_atomic(self):
        events.append("atomic_enter")
        return orig_atomic(self)

    monkeypatch.setattr(pd.PersonalCollectionWorkspace, "prepare_verified_window_references", trace_prepare)
    monkeypatch.setattr(CollectionStore, "atomic_batch", trace_atomic)

    manager = pm.Management(service, world.policy, world.config_path)
    saved = manager.write(
        None, "Dance Archive",
        library_ids=world.library_ids, english_query="dancers", reviewed_refs=refs,
    )
    assert saved["status"] == "OK"
    assert saved["created"] is True
    assert saved["count"] == 100
    assert events == ["prepare_start", "prepare_done", "atomic_enter"]
    assert len(world.client.calls) == 1
    assert counts["registry_open"] == 1
    assert counts["jobs_open"] == 1
    assert counts["delivery_init"] == 1
    assert counts["restore"] == 8
    assert counts["gen_load"] == 8
    assert counts["verifier_verify"] == 0
    for lid in world.library_ids:
        assert world.coverages[lid].iter_count == 1

    store = CollectionStore(world.state / "collections.sqlite3")
    try:
        stored_refs = store.list_window_references(saved["collection_id"], limit=100)
        assert len(stored_refs) == 100
    finally:
        store.close()


def test_collection_save_rolls_back_atomically_on_mid_batch_failure(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=2, windows_per_lib=5)
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)
    preview = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "dancers"},
    )
    refs = [h["review_ref"] for h in preview["hits"][:6]]

    orig_insert = CollectionStore._insert_verified_window_reference
    inserted = 0

    def fail_mid_batch(self, key, ref):
        nonlocal inserted
        inserted += 1
        if inserted == 4:
            raise sqlite3.OperationalError("simulated mid-batch disk failure")
        return orig_insert(self, key, ref)

    monkeypatch.setattr(CollectionStore, "_insert_verified_window_reference", fail_mid_batch)
    manager = pm.Management(service, world.policy, world.config_path)
    with pytest.raises(sqlite3.OperationalError):
        manager.write(
            None, "Should Rollback",
            library_ids=world.library_ids, english_query="dancers", reviewed_refs=refs,
        )

    store = CollectionStore(world.state / "collections.sqlite3")
    try:
        assert store.list_collections() == ()
    finally:
        store.close()


def test_zero_cross_request_state_sees_fresh_generation_and_offline_root(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=2, windows_per_lib=2)
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)

    first = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": world.library_ids, "english_query": "waves"},
    )
    assert first["status"] == "OK"
    assert len(world.client.calls) == 1

    lid0 = world.library_ids[0]
    world.bundles[lid0][0].sha256 = "f" * 64
    second = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": [lid0], "english_query": "waves"},
    )
    assert second["status"] == "OK"
    assert second["hits"][0]["generation"] == "f" * 64
    assert len(world.client.calls) == 2


def test_negative_fail_closed_codes(tmp_path, monkeypatch):
    world = _build_world(tmp_path, monkeypatch, num_libs=2, windows_per_lib=2)
    lid0, lid1 = world.library_ids
    service = SimpleNamespace(state=world.state, client=world.client, allowed=None)

    # 1. VISUAL_DISCLOSURE_UNAUTHORIZED
    no_frame_policy = pd.FrameDisclosurePolicy(allow_frame_disclosure=False)
    unauth = pd._invoke_personal_shortlist(
        service, world.policy, no_frame_policy,
        {"library_ids": [lid0], "english_query": "waves", "diverse": True},
    )
    assert unauth == {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}

    # 2. LIBRARY_UNAUTHORIZED (session policy) and LIBRARY_SCOPE_DENIED (save scope)
    scoped_policy = pd.PersonalMcpSessionPolicy(session_id="scoped", allowed_library_ids=frozenset({lid0}))
    scoped = pd._invoke_personal_shortlist(
        service, scoped_policy, world.frame_policy,
        {"library_ids": [lid1], "english_query": "waves"},
    )
    assert scoped["status"] == "ERROR"
    assert scoped["unavailable"] == [{"library_id": lid1, "error_code": "LIBRARY_UNAUTHORIZED"}]

    # 3. STALE_REVIEW
    stale_rev = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": [lid0], "english_query": "waves", "reviewed_refs": ["0" * 32]},
    )
    assert stale_rev == {"status": "ERROR", "error_code": "STALE_REVIEW"}

    # Prepare a valid hit dict for workspace verification error cases.
    ok_res = pd._invoke_personal_shortlist(
        service, world.policy, world.frame_policy,
        {"library_ids": [lid0], "english_query": "waves"},
    )
    base_hit = dict(ok_res["hits"][0])

    with pm.workspace(service, world.policy) as (ws, _allowed):
        denied_save = pm.save((ws, {lid1}), "Denied Scope", "waves", [base_hit])
        assert denied_save == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}

    # 4. STALE_GENERATION
    with pm.workspace(service, world.policy) as (ws, _allowed):
        with pytest.raises(ValueError, match="STALE_GENERATION"):
            ws.prepare_verified_window_references([dict(base_hit, generation="9" * 64)], "waves")

    # 5. WINDOW_TIMING_MISMATCH
    with pm.workspace(service, world.policy) as (ws, _allowed):
        with pytest.raises(ValueError, match="WINDOW_TIMING_MISMATCH"):
            ws.prepare_verified_window_references([dict(base_hit, end_pts_exclusive=999999)], "waves")

    # 6. SOURCE_REVISION_DRIFT (batch verification + DeliveryWindowReferenceVerifier)
    with pm.workspace(service, world.policy) as (ws, _allowed):
        with pytest.raises(ValueError, match="SOURCE_REVISION_DRIFT"):
            ws.prepare_verified_window_references(
                [dict(base_hit, source_revision_id="drifted-rev")], "waves",
            )
        verified = ws.prepare_verified_window_references([base_hit], "waves")[0]
        drifted_key = verified.hit_key.to_dict()
        drifted_key["source_revision_id"] = "drifted-rev"
        from vip_fvs.media_presentation_contracts import HitKey
        cand = WindowReferenceCandidate(
            hit_key=HitKey.from_dict(drifted_key),
            original_query=verified.original_query,
            original_rank=verified.original_rank,
            score=verified.score,
            evidence_class=verified.evidence_class,
        )
        with pytest.raises(ValueError, match="SOURCE_REVISION_DRIFT"):
            ws._verifier.verify(cand)

    # 7. LIBRARY_OFFLINE
    world.roots[lid0].rename(tmp_path / "media_0_moved")
    with pm.workspace(service, world.policy) as (ws, _allowed):
        with pytest.raises(ValueError, match="LIBRARY_OFFLINE"):
            ws.prepare_verified_window_references([base_hit], "waves")
