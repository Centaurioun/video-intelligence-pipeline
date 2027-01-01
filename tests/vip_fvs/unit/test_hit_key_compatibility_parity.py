"""Unit tests for canonical HitKey compatibility_sha256, generation_id, and snapshot_sha256 parity."""
from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from vip_fvs import personal_delivery as delivery_mod
from vip_fvs import personal_library_publication as pub_mod
from vip_fvs._personal_delivery_collections import resolve_personal_library_id
from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_delivery import (
    DeliveryService,
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
)
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_publication import (
    identity_compatibility_sha256,
    rank_publication,
)
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.portable_collections import rebind


def _make_sealed_fixture() -> tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace]:
    manifest_sha = "1" * 64
    video_gen_id = "2" * 64
    window_fp = "3" * 64
    source_sha = "4" * 64
    window = {
        "window_fingerprint": window_fp,
        "source_sha256": source_sha,
        "expected_ordinal": 0,
        "stream_index": 0,
        "start_pts": 100,
        "end_pts_exclusive": 250,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": (
            {"occurrence_id": "occ-1", "source_revision_id": "rev-1", "relative_path": "clip.mp4"},
        ),
    }
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id=video_gen_id,
        video_revision_id="vid-rev-1",
        video_space_id="space-parity-v1",
        video_policy_id="policy-parity-v1",
        runtime_identity="runtime-parity-v1",
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "rev-1",
                "relative_path": "clip.mp4",
                "source_sha256": source_sha,
            },
        ),
        expected_coverage=(window,),
    )
    manifest = SimpleNamespace(
        sha256=manifest_sha,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(
                occurrence_id="occ-1",
                source_revision_id="rev-1",
                relative_path="clip.mp4",
                sha256=source_sha,
            ),
        ),
    )
    return manifest, identity, snapshot


def _rank_expected(lib_id: str, manifest: SimpleNamespace, identity: SimpleNamespace) -> dict:
    return rank_publication(
        lib_id,
        "sunset waves",
        manifest,
        identity,
        np.array([0.85], dtype=np.float32),
        5,
        "MOMENT",
        0,
        False,
    )


def _setup_delivery_env(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    sealed: tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace],
) -> tuple[DeliveryService, PersonalLibraryRegistry, JobStore, str, Path]:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
    lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
    manifest, identity, snapshot = sealed

    monkeypatch.setattr(
        pub_mod,
        "completed_generation_with_inventory",
        lambda *_a: (manifest, identity, snapshot),
    )
    monkeypatch.setattr(
        pub_mod,
        "completed_generation",
        lambda *_a: (manifest, identity),
    )
    monkeypatch.setattr(
        delivery_mod,
        "resolve_playback",
        lambda *_a, **_kw: {
            "status": "OK",
            "source_path": str(media / "clip.mp4"),
            "source_pts": 100,
            "stream_start_pts": 0,
            "relative_pts": 100,
            "timebase_num": 1,
            "timebase_den": 30,
        },
    )
    return service, registry, jobs, lib_id, state


def test_identity_compatibility_sha256_matches_rank_publication() -> None:
    manifest, identity, _snapshot = _make_sealed_fixture()
    ranked = _rank_expected("lib_" + "a" * 32, manifest, identity)

    digest = identity_compatibility_sha256(identity)
    assert ranked["compatibility_sha256"] == digest
    assert ranked["generation_id"] == identity.video_generation_id
    assert ranked["snapshot_sha256"] == manifest.sha256
    assert digest != identity.video_generation_id
    assert ranked["generation_id"] != ranked["snapshot_sha256"]


def test_live_collection_add_matches_rank_publication_digests(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest, identity, snapshot = _make_sealed_fixture()
    service, registry, jobs, lib_id, state = _setup_delivery_env(
        tmp_path, monkeypatch, (manifest, identity, snapshot)
    )
    ranked = _rank_expected(lib_id, manifest, identity)
    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    try:
        ws = PersonalCollectionWorkspace(store, service, verifier)
        col = store.create("Parity")
        window = identity.expected_coverage[0]
        added = ws.add_window_reference(
            col.collection_id,
            {
                "library_id": lib_id,
                "generation": ranked["generation"],
                "occurrence_id": "occ-1",
                "window_fingerprint": window["window_fingerprint"],
                "score": 0.85,
                "start_pts": window["start_pts"],
                "end_pts_exclusive": window["end_pts_exclusive"],
                "timebase_num": window["timebase_num"],
                "timebase_den": window["timebase_den"],
                "query": "sunset waves",
                "rank": 1,
                "evidence_class": "MATCHED",
            },
        )
        assert added["status"] == "OK"
        saved_ref, = store.list_window_references(col.collection_id)
        assert saved_ref.hit_key.compatibility_sha256 == ranked["compatibility_sha256"]
        assert saved_ref.hit_key.generation_id == ranked["generation_id"]
        assert saved_ref.hit_key.snapshot_sha256 == ranked["snapshot_sha256"]
    finally:
        store.close()
        jobs.close()
        registry.close()


def test_portable_rebind_matches_rank_publication_and_repairs_legacy_digests() -> None:
    manifest, identity, _snapshot = _make_sealed_fixture()
    lib_id = "lib_" + "b" * 32
    ranked = _rank_expected(lib_id, manifest, identity)
    window = identity.expected_coverage[0]

    legacy_hit = HitKey(
        query_id="personal:" + lib_id,
        query_sha256=hashlib.sha256(b"sunset waves").hexdigest(),
        snapshot_sha256="9" * 64,
        compatibility_sha256="8" * 64,
        generation_id="9" * 64,
        revision_id="old-rev",
        row_id=5,
        expected_ordinal=5,
        window_fingerprint=window["window_fingerprint"],
        occurrence_id="occ-1",
        source_revision_id="old-source-rev",
        source_sha256=window["source_sha256"],
        stream_index=window["stream_index"],
        start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"],
        timebase_den=window["timebase_den"],
    )

    rebound = rebind(legacy_hit, lib_id, manifest.sha256, identity)
    assert rebound.compatibility_sha256 == ranked["compatibility_sha256"]
    assert rebound.generation_id == ranked["generation_id"]
    assert rebound.snapshot_sha256 == ranked["snapshot_sha256"]


def test_live_collection_read_paths_support_canonical_hit_key_and_reject_stale_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest, identity, snapshot = _make_sealed_fixture()
    service, registry, jobs, lib_id, state = _setup_delivery_env(
        tmp_path, monkeypatch, (manifest, identity, snapshot)
    )
    ranked = _rank_expected(lib_id, manifest, identity)
    window = identity.expected_coverage[0]
    canonical_hit = HitKey(
        query_id=ranked["query_id"],
        query_sha256=ranked["query_sha256"],
        snapshot_sha256=ranked["snapshot_sha256"],
        compatibility_sha256=ranked["compatibility_sha256"],
        generation_id=ranked["generation_id"],
        revision_id=ranked["revision_id"],
        row_id=0,
        expected_ordinal=0,
        window_fingerprint=window["window_fingerprint"],
        occurrence_id="occ-1",
        source_revision_id="rev-1",
        source_sha256=window["source_sha256"],
        stream_index=window["stream_index"],
        start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"],
        timebase_den=window["timebase_den"],
    )

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    try:
        assert resolve_personal_library_id(service, canonical_hit) == lib_id
        stale_hit = replace(canonical_hit, snapshot_sha256="f" * 64)
        assert resolve_personal_library_id(service, stale_hit) is None

        candidate = WindowReferenceCandidate(
            hit_key=canonical_hit,
            original_query="sunset waves",
            original_rank=1,
            score=0.85,
            evidence_class="MATCHED",
        )
        verified = verifier.verify(candidate)
        assert verified.hit_key == canonical_hit

        ws = PersonalCollectionWorkspace(store, service, verifier)
        col = store.create("ReadPaths")
        saved = store.add_window_reference(col.collection_id, candidate)
        seek = ws.collection_seek_request(col.collection_id, saved.selection_id)
        assert seek["status"] == "OK"
    finally:
        store.close()
        jobs.close()
        registry.close()
