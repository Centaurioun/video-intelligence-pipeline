"""Model-free unit & adversarial controls for RC03 server-owned search receipt attribution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub
from vip_fvs import personal_production as prod
from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import CollectionStore
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_delivery import (
    DeliveryService,
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
    _resolve_personal_library_id,
)
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.video_retrieval import VideoSpaceBinding, derive_video_space_id


def _synthetic_binding(model_identity: str = "synthetic-model-v1") -> tuple[dict[str, object], VideoSpaceBinding]:
    space = VideoSpaceBinding(
        runtime_identity="runtime_v1",
        video_space_id="placeholder",
        model_identity=model_identity,
        processor_identity="synthetic-processor-v1",
        encoder_contract_id="synthetic-encoder-v1",
        dimension=2,
    ).canonical_space()
    space_id = derive_video_space_id(space)
    binding = VideoSpaceBinding(
        runtime_identity="runtime_v1",
        video_space_id=space_id,
        model_identity=model_identity,
        processor_identity="synthetic-processor-v1",
        encoder_contract_id="synthetic-encoder-v1",
        dimension=2,
    )
    return space, binding


def _bridge_call(server: BridgeServer, operation: str, arguments: dict) -> dict:
    raw = (json.dumps({"protocol_version": 1, "request_id": "req-1", "operation": operation, "arguments": arguments}) + "\n").encode("utf-8")
    return json.loads(server.handle_line(raw).decode("utf-8"))


def _error_code(resp: dict) -> str | None:
    return resp.get("error_code") or (resp.get("result") or {}).get("error_code")


def _make_window(occ_id: str, rev_id: str, wf: str, ordinal: int) -> dict:
    start_pts = ordinal * 9000
    return {
        "window_fingerprint": wf,
        "expected_ordinal": ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": start_pts + 9000,
        "timebase_num": 1,
        "timebase_den": 9000,
        "occurrence_bindings": ({"occurrence_id": occ_id, "source_revision_id": rev_id},),
    }


def _make_generation(
    *,
    manifest_sha: str,
    generation_id: str,
    model_identity: str = "synthetic-model-v1",
) -> tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace]:
    w1 = _make_window("occ_001", "srev_001", "b" * 64, 0)
    w2 = _make_window("occ_002", "srev_002", "d" * 64, 1)
    space, binding = _synthetic_binding(model_identity)
    manifest = SimpleNamespace(
        sha256=manifest_sha,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        included_occurrence_ids=("occ_001", "occ_002"),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id=generation_id,
        video_revision_id="rev_001",
        video_space_id=binding.video_space_id,
        video_policy_id="policy_v1",
        runtime_identity=binding.runtime_identity,
        space=space,
        declared_inventory=(
            {"occurrence_id": "occ_001", "source_revision_id": "srev_001", "source_sha256": "3" * 64},
            {"occurrence_id": "occ_002", "source_revision_id": "srev_002", "source_sha256": "4" * 64},
        ),
        expected_coverage=(w1, w2),
    )
    snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(occurrence_id="occ_001", source_revision_id="srev_001", relative_path="a.mp4", sha256="3" * 64),
            SimpleNamespace(occurrence_id="occ_002", source_revision_id="srev_002", relative_path="b.mp4", sha256="4" * 64),
        ),
    )
    return manifest, identity, snapshot


def _build_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    state = tmp_path / "state"
    state.mkdir(parents=True, mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_a_dir = (tmp_path / "library_a").resolve()
    lib_b_dir = (tmp_path / "library_b").resolve()
    lib_a_dir.mkdir(mode=0o700)
    lib_b_dir.mkdir(mode=0o700)

    _space, binding = _synthetic_binding()

    class _UnitTextClient:
        video_space_binding = binding

        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=_UnitTextClient(), allowed=None, desktop=True)
    lib_a = service.desktop("library_create", {"path": str(lib_a_dir)})["library_id"]
    lib_b = service.desktop("library_create", {"path": str(lib_b_dir)})["library_id"]

    gen_a = _make_generation(manifest_sha="a" * 64, generation_id="c" * 64)
    gen_b = _make_generation(manifest_sha="e" * 64, generation_id="f" * 64)
    active: dict[str, tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace]] = {lib_a: gen_a, lib_b: gen_b}
    matrix = np.array([[1.0, 0.0], [0.5, np.sqrt(0.75)]], dtype="<f4")
    matrix.setflags(write=False)

    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: (active[lid][0], active[lid][1]))
    monkeypatch.setattr(pub, "completed_generation_with_inventory", lambda _idx, lid, _jobs: active[lid])
    monkeypatch.setattr(pub, "_matrix", lambda _idx, _m, _id: matrix)
    monkeypatch.setattr(prod, "validate_identity", lambda _identity: None)

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, service, verifier)
    server = BridgeServer(object(), library_management=service, personal_workspace=workspace)
    return {
        "server": server,
        "service": service,
        "registry": registry,
        "jobs": jobs,
        "state": state,
        "lib_a": lib_a,
        "lib_b": lib_b,
        "active": active,
    }


def _close_env(env: dict) -> None:
    env["server"].close()
    env["jobs"].close()
    env["registry"].close()


def _create_collection(server: BridgeServer, title: str) -> str:
    resp = _bridge_call(server, "collection_create", {"title": title})
    assert resp["status"] == "OK", resp
    return resp["result"]["collection"]["collection_id"]


def _hit_payload(library_id: str, search_res: dict, hit_item: dict, **overrides) -> dict:
    payload = {
        "library_id": library_id,
        "generation": search_res["generation"],
        "occurrence_id": hit_item["occurrence_id"],
        "window_fingerprint": hit_item["window_fingerprint"],
        "score": hit_item["score"],
        "start_pts": hit_item["start_pts"],
        "end_pts_exclusive": hit_item["end_pts_exclusive"],
        "timebase_num": hit_item["timebase_num"],
        "timebase_den": hit_item["timebase_den"],
    }
    if "search_receipt" in hit_item:
        payload["search_receipt"] = hit_item["search_receipt"]
    payload.update(overrides)
    return payload


def test_desktop_search_mints_receipt_and_preserves_mcp_search_shape(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Desktop library_search mints opaque search_receipt; MCP handler keeps existing result fields."""
    env = _build_env(tmp_path, monkeypatch)
    try:
        mcp_res = env["service"].mcp_handlers([env["lib_a"]])["library_search"](
            library_id=env["lib_a"], query="blue ocean wave", top_k=2
        )
        assert mcp_res["status"] == "OK"
        assert all("search_receipt" not in hit for hit in mcp_res["hits"])
        assert [hit["relative_path"] for hit in mcp_res["hits"]] == ["a.mp4", "b.mp4"]

        desktop_res = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "blue ocean wave", "top_k": 2}
        )["result"]
        assert len(desktop_res["hits"]) == 2
        assert [hit["relative_path"] for hit in desktop_res["hits"]] == ["a.mp4", "b.mp4"]
        receipts = [hit["search_receipt"] for hit in desktop_res["hits"]]
        assert all(isinstance(r, str) and r.startswith("sr-") and len(r) == 51 for r in receipts)
        assert receipts[0] != receipts[1]

        col_id = _create_collection(env["server"], "Parity")
        added = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], desktop_res, desktop_res["hits"][0])},
        )
        assert added["status"] == "OK", added
        ref = added["result"]["reference"]
        hk = ref["hit_key"]
        expected_q_sha = hashlib.sha256(b"blue ocean wave").hexdigest()
        manifest, identity, _ = env["active"][env["lib_a"]]
        assert ref["original_query"] == "blue ocean wave"
        assert ref["evidence_class"] == "MATCHED"
        assert hk["query_sha256"] == expected_q_sha == desktop_res["query_sha256"]
        assert hk["query_id"] == f"q-{expected_q_sha[:16]}" == desktop_res["query_id"]
        assert hk["snapshot_sha256"] == manifest.sha256 == desktop_res["snapshot_sha256"]
        assert hk["generation_id"] == identity.video_generation_id == desktop_res["generation_id"]
        assert hk["compatibility_sha256"] == pub.compatibility_digest(identity) == desktop_res["compatibility_sha256"]
    finally:
        _close_env(env)


@pytest.mark.parametrize(
    "override",
    [
        {"search_receipt": None},
        {"search_receipt": ""},
        {"search_receipt": "sr-" + "0" * 48},
        {"search_receipt": None, "query": "caller supplied query"},
        {"search_receipt": "sr-" + "1" * 48, "query": "caller supplied query"},
    ],
)
def test_missing_or_forged_receipt_fails_closed_even_with_caller_query(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, override: dict
) -> None:
    """Callers cannot manufacture a receipt or bypass server attribution by supplying hit['query']."""
    env = _build_env(tmp_path, monkeypatch)
    try:
        col_id = _create_collection(env["server"], "Forged")
        search_res = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "real query", "top_k": 2}
        )["result"]
        payload = _hit_payload(env["lib_a"], search_res, search_res["hits"][0], **override)
        if payload.get("search_receipt") is None:
            payload.pop("search_receipt", None)
        resp = _bridge_call(env["server"], "collection_add_window", {"collection_id": col_id, "hit": payload})
        assert resp["status"] == "ERROR", resp
        assert _error_code(resp) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"
    finally:
        _close_env(env)


def test_two_queries_same_hit_and_stale_first_query_replay_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two queries returning the same hit bind distinct receipts; replaying Q1 after Q2 fails closed."""
    env = _build_env(tmp_path, monkeypatch)
    try:
        col_id = _create_collection(env["server"], "Two Queries")
        s1 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "first query", "top_k": 2}
        )["result"]
        hit1 = s1["hits"][0]
        save1 = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s1, hit1)},
        )
        assert save1["status"] == "OK", save1
        assert save1["result"]["reference"]["original_query"] == "first query"

        s2 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "second query", "top_k": 2}
        )["result"]
        hit2 = s2["hits"][0]
        assert hit2["occurrence_id"] == hit1["occurrence_id"]
        assert hit2["window_fingerprint"] == hit1["window_fingerprint"]
        assert hit2["search_receipt"] != hit1["search_receipt"]

        # Replaying stale first-query hit (with stale receipt_1) fails closed; never relabeled as Q2
        stale_col = _create_collection(env["server"], "Stale Replay Target")
        replay_with_r1 = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": stale_col, "hit": _hit_payload(env["lib_a"], s1, hit1)},
        )
        assert replay_with_r1["status"] == "ERROR"
        assert _error_code(replay_with_r1) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # Replaying without receipt cannot recover Q2 by (library, generation, occurrence, window)
        no_receipt_payload = _hit_payload(env["lib_a"], s1, hit1)
        no_receipt_payload.pop("search_receipt")
        replay_no_receipt = _bridge_call(
            env["server"], "collection_add_window", {"collection_id": stale_col, "hit": no_receipt_payload}
        )
        assert replay_no_receipt["status"] == "ERROR"
        assert _error_code(replay_no_receipt) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # Misattributed query paired with active receipt_2 fails closed
        misattributed = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": stale_col, "hit": _hit_payload(env["lib_a"], s2, hit2, query="first query")},
        )
        assert misattributed["status"] == "ERROR"
        assert _error_code(misattributed) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # Active Q2 hit saves cleanly with Q2 provenance alongside Q1's earlier save
        save2 = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s2, hit2)},
        )
        assert save2["status"] == "OK", save2
        assert save2["result"]["reference"]["original_query"] == "second query"
        refs = _bridge_call(env["server"], "collection_list_references", {"collection_id": col_id})["result"]["references"]
        assert [r["original_query"] for r in refs] == ["first query", "second query"]
    finally:
        _close_env(env)


def test_legitimate_repeated_use_across_collections_and_duplicate_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Valid active receipt may be reused across collections and after removal; duplicate in same collection fails."""
    env = _build_env(tmp_path, monkeypatch)
    try:
        col_a = _create_collection(env["server"], "Collection A")
        col_b = _create_collection(env["server"], "Collection B")
        s1 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "sunset", "top_k": 2}
        )["result"]
        payload = _hit_payload(env["lib_a"], s1, s1["hits"][0])

        first_a = _bridge_call(env["server"], "collection_add_window", {"collection_id": col_a, "hit": payload})
        assert first_a["status"] == "OK", first_a

        # Legitimate repeated use in another collection succeeds
        first_b = _bridge_call(env["server"], "collection_add_window", {"collection_id": col_b, "hit": payload})
        assert first_b["status"] == "OK", first_b
        assert first_b["result"]["reference"]["original_query"] == "sunset"

        # Duplicate save in the same collection is rejected by CollectionStore's UNIQUE contract
        dup_a = _bridge_call(env["server"], "collection_add_window", {"collection_id": col_a, "hit": payload})
        assert dup_a["status"] == "ERROR", dup_a
        assert _error_code(dup_a) == "COLLECTION_WINDOW_REFERENCE_DUPLICATE"

        # Removing from Collection A and re-saving with the same active receipt succeeds
        sel_id = first_a["result"]["reference"]["selection_id"]
        removed = _bridge_call(
            env["server"], "collection_remove_window", {"collection_id": col_a, "selection_id": sel_id}
        )
        assert removed["status"] == "OK", removed
        resaved = _bridge_call(env["server"], "collection_add_window", {"collection_id": col_a, "hit": payload})
        assert resaved["status"] == "OK", resaved
    finally:
        _close_env(env)


def test_changed_occurrence_window_or_library_with_valid_receipt_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A valid receipt for hit 1 cannot be substituted onto hit 2 or onto another library."""
    env = _build_env(tmp_path, monkeypatch)
    try:
        col_id = _create_collection(env["server"], "Substitution")
        s_a = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "ballet", "top_k": 2}
        )["result"]
        s_b = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_b"], "query": "ocean", "top_k": 2}
        )["result"]
        hit_a0, hit_a1 = s_a["hits"][0], s_a["hits"][1]
        hit_b0 = s_b["hits"][0]

        # Substitute hit_a0's receipt onto hit_a1 (different occurrence/window in same generation)
        swapped_window = _hit_payload(env["lib_a"], s_a, hit_a1, search_receipt=hit_a0["search_receipt"])
        resp_swapped = _bridge_call(
            env["server"], "collection_add_window", {"collection_id": col_id, "hit": swapped_window}
        )
        assert resp_swapped["status"] == "ERROR"
        assert _error_code(resp_swapped) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # Substitute hit_a0's receipt onto lib_b's hit_b0
        swapped_lib = _hit_payload(env["lib_b"], s_b, hit_b0, search_receipt=hit_a0["search_receipt"])
        resp_lib = _bridge_call(
            env["server"], "collection_add_window", {"collection_id": col_id, "hit": swapped_lib}
        )
        assert resp_lib["status"] == "ERROR"
        assert _error_code(resp_lib) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # Searching lib_b did NOT invalidate lib_a's active receipt
        valid_a = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s_a, hit_a0)},
        )
        assert valid_a["status"] == "OK", valid_a
        assert valid_a["result"]["reference"]["original_query"] == "ballet"
    finally:
        _close_env(env)


def test_changed_generation_republish_and_offline_invalidation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Changed generation/compatibility, republish, and offline transitions invalidate receipts."""
    env = _build_env(tmp_path, monkeypatch)
    service: DeliveryService = env["service"]
    try:
        col_id = _create_collection(env["server"], "Invalidation")
        s1 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "mountain", "top_k": 2}
        )["result"]
        hit1 = s1["hits"][0]

        # 1a. Changed generation (new manifest + generation_id) rejects old receipt
        env["active"][env["lib_a"]] = _make_generation(manifest_sha="9" * 64, generation_id="8" * 64)
        stale_gen = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s1, hit1, generation="9" * 64)},
        )
        assert stale_gen["status"] == "ERROR"
        assert _error_code(stale_gen) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # 1b. Changed compatibility identity (same manifest + generation_id, different space_id) rejects old receipt
        env["active"][env["lib_a"]] = _make_generation(
            manifest_sha=s1["generation"], generation_id=s1["generation_id"], model_identity="synthetic-model-v2"
        )
        stale_compat = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s1, hit1)},
        )
        assert stale_compat["status"] == "ERROR"
        assert _error_code(stale_compat) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # 2. Republish invalidation clears receipts for the library
        env["active"][env["lib_a"]] = _make_generation(
            manifest_sha=s1["generation"], generation_id=s1["generation_id"]
        )
        s2 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "forest", "top_k": 2}
        )["result"]
        hit2 = s2["hits"][0]
        assert service.resolve_search_receipt(hit2["search_receipt"]) is not None
        service.clear_staged_search_hits(env["lib_a"])
        assert service.resolve_search_receipt(hit2["search_receipt"]) is None
        after_republish = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s2, hit2)},
        )
        assert after_republish["status"] == "ERROR"
        assert _error_code(after_republish) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"

        # 3. Offline invalidation clears receipts when restore() returns False
        s3 = _bridge_call(
            env["server"], "library_search", {"library_id": env["lib_a"], "query": "river", "top_k": 2}
        )["result"]
        hit3 = s3["hits"][0]
        assert service.resolve_search_receipt(hit3["search_receipt"]) is not None
        binding_path = env["state"] / env["lib_a"]
        binding_bytes = binding_path.read_bytes()
        binding_path.unlink()
        assert service.restore(env["registry"].get(env["lib_a"])) is False
        assert service.resolve_search_receipt(hit3["search_receipt"]) is None

        # Even if library comes back online, pre-offline receipt remains invalidated
        binding_path.write_bytes(binding_bytes)
        assert service.restore(env["registry"].get(env["lib_a"])) is True
        after_offline = _bridge_call(
            env["server"],
            "collection_add_window",
            {"collection_id": col_id, "hit": _hit_payload(env["lib_a"], s3, hit3)},
        )
        assert after_offline["status"] == "ERROR"
        assert _error_code(after_offline) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"
    finally:
        _close_env(env)


def test_resolve_personal_library_id_canonical_legacy_and_cross_generation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_resolve_personal_library_id supports legacy personal:, canonical HitKey, and unambiguous cross-gen fallback."""
    def _make_hk(query_id: str, snapshot_sha: str, generation_id: str) -> HitKey:
        q_sha = hashlib.sha256(b"ballet").hexdigest()
        return HitKey(
            query_id=query_id,
            query_sha256=q_sha,
            snapshot_sha256=snapshot_sha,
            compatibility_sha256="d" * 64,
            generation_id=generation_id,
            revision_id="rev_1",
            row_id=0,
            expected_ordinal=0,
            window_fingerprint="e" * 64,
            occurrence_id="occ_1",
            source_revision_id="srev_1",
            source_sha256="f" * 64,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=100,
            timebase_num=1,
            timebase_den=30,
        )

    lib_a = SimpleNamespace(library_id="lib_" + "1" * 32)
    lib_b = SimpleNamespace(library_id="lib_" + "2" * 32)
    service = SimpleNamespace(
        registry=SimpleNamespace(libraries=lambda: [lib_a, lib_b]),
        index=Path("/unused"),
        jobs=None,
    )

    assert _resolve_personal_library_id(service, _make_hk(f"personal:{lib_a.library_id}", "1" * 64, "2" * 64)) == lib_a.library_id

    gen_map = {
        lib_a.library_id: (SimpleNamespace(sha256="1" * 64), SimpleNamespace(video_generation_id="2" * 64, expected_coverage=())),
        lib_b.library_id: (SimpleNamespace(sha256="3" * 64), SimpleNamespace(video_generation_id="4" * 64, expected_coverage=())),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: gen_map[lid])
    assert _resolve_personal_library_id(service, _make_hk("q-abcdef1234567890", "1" * 64, "9" * 64)) == lib_a.library_id
    assert _resolve_personal_library_id(service, _make_hk("q-abcdef1234567890", "9" * 64, "4" * 64)) == lib_b.library_id

    shared_window = {"window_fingerprint": "e" * 64, "occurrence_bindings": ({"occurrence_id": "occ_1", "source_revision_id": "srev_1"},)}
    reindexed = {
        lib_a.library_id: (SimpleNamespace(sha256="7" * 64), SimpleNamespace(video_generation_id="8" * 64, expected_coverage=(shared_window,))),
        lib_b.library_id: (SimpleNamespace(sha256="5" * 64), SimpleNamespace(video_generation_id="6" * 64, expected_coverage=())),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: reindexed[lid])
    cross_hk = _make_hk("q-abcdef1234567890", "1" * 64, "2" * 64)
    assert _resolve_personal_library_id(service, cross_hk) == lib_a.library_id

    ambiguous = {
        lib_a.library_id: (SimpleNamespace(sha256="7" * 64), SimpleNamespace(video_generation_id="8" * 64, expected_coverage=(shared_window,))),
        lib_b.library_id: (SimpleNamespace(sha256="5" * 64), SimpleNamespace(video_generation_id="6" * 64, expected_coverage=(shared_window,))),
    }
    monkeypatch.setattr(pub, "completed_generation", lambda _idx, lid, _jobs: ambiguous[lid])
    assert _resolve_personal_library_id(service, cross_hk) is None


def _harness_rpc(proc, req_id: str, operation: str, arguments: dict) -> dict:
    payload = json.dumps(
        {"protocol_version": 1, "request_id": req_id, "operation": operation, "arguments": arguments},
        separators=(",", ":"),
    )
    proc.stdin.write(payload + "\n")
    proc.stdin.flush()
    return json.loads(proc.stdout.readline())


def _harness_hit_dict(library_id: str, generation: str, hit: dict, receipt: str | None) -> dict:
    body = {
        "library_id": library_id,
        "generation": generation,
        "occurrence_id": hit["occurrence_id"],
        "window_fingerprint": hit["window_fingerprint"],
        "score": hit["score"],
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
    }
    if receipt is not None:
        body["search_receipt"] = receipt
    return body


def test_rc03_receipt_bridge_harness_ndjson_roundtrip_and_negative_controls() -> None:
    """Verify the cross-language NDJSON harness serves real BridgeServer positive & negative controls."""
    import os
    import subprocess
    import sys

    repo_root = Path(__file__).resolve().parents[3]
    harness = repo_root / "tests" / "vip_fvs" / "integration" / "rc03_receipt_bridge_harness.py"
    env = dict(os.environ, PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}")
    proc = subprocess.Popen(
        [sys.executable, str(harness)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        meta = json.loads(proc.stdout.readline())
        col_id = _harness_rpc(proc, "c1", "collection_create", {"title": "Harness"})["result"]["collection"]["collection_id"]
        s1 = _harness_rpc(proc, "s1", "library_search", {"library_id": meta["library_a"], "query": "first", "top_k": 5})["result"]
        s2 = _harness_rpc(proc, "s2", "library_search", {"library_id": meta["library_a"], "query": "second", "top_k": 5})["result"]
        sb = _harness_rpc(proc, "sb", "library_search", {"library_id": meta["library_b"], "query": "other", "top_k": 5})["result"]
        h0, h1 = s2["hits"][0], s2["hits"][1]

        # Positive control with exact staged receipt
        ok = _harness_rpc(
            proc, "a0", "collection_add_window",
            {"collection_id": col_id, "hit": _harness_hit_dict(meta["library_a"], meta["generation_a"], h0, h0["search_receipt"])},
        )
        assert ok["status"] == "OK", ok
        assert ok["result"]["reference"]["original_query"] == "second"

        # Negative controls: omitted, forged, stale, swapped, cross-library
        bad_receipts = [None, "sr-" + "0" * 48, s1["hits"][0]["search_receipt"], h1["search_receipt"], sb["hits"][0]["search_receipt"]]
        for idx, bad_receipt in enumerate(bad_receipts):
            resp = _harness_rpc(
                proc, f"n{idx}", "collection_add_window",
                {"collection_id": col_id, "hit": _harness_hit_dict(meta["library_a"], meta["generation_a"], h0, bad_receipt)},
            )
            assert resp["status"] == "ERROR"
            assert _error_code(resp) == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def _valid_candidate_from_env(env: dict, *, library_id: str | None = None, query: str = "sunset") -> tuple[HitKey, object]:
    from vip_fvs.collections import WindowReferenceCandidate

    lid = library_id or env["lib_a"]
    manifest, identity, snapshot = env["active"][lid]
    window = identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    entry = snapshot.entries[0]
    q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    hk = HitKey(
        query_id=f"q-{q_sha[:16]}",
        query_sha256=q_sha,
        snapshot_sha256=manifest.sha256,
        compatibility_sha256=pub.compatibility_digest(identity),
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        row_id=0,
        expected_ordinal=int(window.get("expected_ordinal", 0)),
        window_fingerprint=window["window_fingerprint"],
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=entry.sha256,
        stream_index=int(window["stream_index"]),
        start_pts=int(window["start_pts"]),
        end_pts_exclusive=int(window["end_pts_exclusive"]),
        timebase_num=int(window["timebase_num"]),
        timebase_den=int(window["timebase_den"]),
    )
    cand = WindowReferenceCandidate(
        hit_key=hk,
        original_query=query,
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )
    return hk, cand


@pytest.mark.parametrize(
    ("field_name", "mutated_value", "expected_match"),
    [
        ("snapshot_sha256", "9" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("compatibility_sha256", "9" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("generation_id", "gen_tampered", "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("revision_id", "rev_tampered", "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("row_id", 1, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("expected_ordinal", 99, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("source_revision_id", "srev_tampered", "SOURCE_REVISION_DRIFT"),
        ("source_sha256", "8" * 64, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("stream_index", 1, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("start_pts", 123, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("end_pts_exclusive", 9999, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("timebase_num", 2, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
        ("timebase_den", 2997, "COLLECTION_WINDOW_REFERENCE_UNVERIFIED"),
    ],
)
def test_delivery_window_reference_verifier_rejects_every_tampered_sealed_hitkey_field(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    field_name: str,
    mutated_value: object,
    expected_match: str,
) -> None:
    """DeliveryWindowReferenceVerifier must reject any mismatch across all sealed HitKey fields."""
    from dataclasses import replace
    from vip_fvs.collections import WindowReferenceCandidate

    env = _build_env(tmp_path, monkeypatch)
    try:
        verifier = DeliveryWindowReferenceVerifier(env["service"])
        hk, valid_cand = _valid_candidate_from_env(env)
        assert verifier.verify(valid_cand).hit_key == hk

        tampered_hk = replace(hk, query_id=f"personal:{env['lib_a']}", **{field_name: mutated_value})
        tampered_cand = WindowReferenceCandidate(
            hit_key=tampered_hk,
            original_query=valid_cand.original_query,
            original_rank=valid_cand.original_rank,
            score=valid_cand.score,
            evidence_class="MATCHED",
        )
        with pytest.raises(ValueError, match=expected_match):
            verifier.verify(tampered_cand)
    finally:
        _close_env(env)


def test_delivery_window_reference_verifier_rejects_non_hitkey_and_missing_snapshot_entry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DeliveryWindowReferenceVerifier must require exact HitKey type and fail closed if inventory entry is missing."""
    from vip_fvs.collections import WindowReferenceCandidate

    class _HitKeySubclass(HitKey):
        pass

    env = _build_env(tmp_path, monkeypatch)
    try:
        verifier = DeliveryWindowReferenceVerifier(env["service"])
        hk, valid_cand = _valid_candidate_from_env(env)

        dict_cand = WindowReferenceCandidate(
            hit_key=hk.to_dict(),  # type: ignore[arg-type]
            original_query=valid_cand.original_query,
            original_rank=1,
            score=0.9,
            evidence_class="MATCHED",
        )
        with pytest.raises(ValueError, match="INVALID_HIT_KEY"):
            verifier.verify(dict_cand)

        sub_hk = _HitKeySubclass(**hk.to_dict())
        sub_cand = WindowReferenceCandidate(
            hit_key=sub_hk,
            original_query=valid_cand.original_query,
            original_rank=1,
            score=0.9,
            evidence_class="MATCHED",
        )
        with pytest.raises(ValueError, match="INVALID_HIT_KEY"):
            verifier.verify(sub_cand)

        manifest, identity, _snapshot = env["active"][env["lib_a"]]
        env["active"][env["lib_a"]] = (manifest, identity, SimpleNamespace(entries=()))
        with pytest.raises(ValueError, match="WINDOW_REFERENCE_NOT_FOUND"):
            verifier.verify(valid_cand)
    finally:
        _close_env(env)


@pytest.mark.parametrize(
    ("field_name", "mutated_value"),
    [
        ("stream_index", 1),
        ("start_pts", 450),
        ("end_pts_exclusive", 12345),
        ("timebase_num", 2),
        ("timebase_den", 2997),
    ],
)
def test_collection_seek_request_rejects_tampered_sqlite_hitkey_coordinates_before_playback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    field_name: str,
    mutated_value: int,
) -> None:
    """collection_seek_request must reject tampered stream/PTS/timebase in SQLite before resolve_playback."""
    import sqlite3
    from vip_fvs import personal_delivery as pd

    env = _build_env(tmp_path, monkeypatch)
    try:
        workspace = env["server"]._personal_workspace
        col = workspace.store.create("Seek Tamper")
        _hk, valid_cand = _valid_candidate_from_env(env)
        added = workspace.add_window_reference(col.collection_id, valid_cand)
        sel_id = added["reference"]["selection_id"]

        resolve_calls: list[tuple] = []
        monkeypatch.setattr(pd, "resolve_playback", lambda *args, **kwargs: resolve_calls.append(args))

        ok = workspace.collection_seek_request(col.collection_id, sel_id)
        assert ok["status"] == "OK", ok
        assert ok["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"
        assert len(resolve_calls) == 1

        db_path = env["state"] / "collections.sqlite3"
        with sqlite3.connect(db_path) as conn:
            row = conn.execute(
                "SELECT hit_key_json FROM window_references WHERE selection_id = ?", (sel_id,)
            ).fetchone()
            assert row is not None
            payload = json.loads(row[0])
            payload[field_name] = mutated_value
            conn.execute(
                "UPDATE window_references SET hit_key_json = ? WHERE selection_id = ?",
                (json.dumps(payload, separators=(",", ":")), sel_id),
            )
            conn.commit()

        resolve_calls.clear()
        denied = workspace.collection_seek_request(col.collection_id, sel_id)
        assert denied == {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        assert resolve_calls == []
    finally:
        _close_env(env)


def test_collection_seek_request_survives_cross_generation_reindex(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """collection_seek_request remains AUTHORIZED_AT_RESOLUTION_TIME after library reindex with same source and timing."""
    from vip_fvs import personal_delivery as pd

    env = _build_env(tmp_path, monkeypatch)
    try:
        workspace = env["server"]._personal_workspace
        col = workspace.store.create("Cross Gen Seek")
        _hk, valid_cand = _valid_candidate_from_env(env)
        added = workspace.add_window_reference(col.collection_id, valid_cand)
        sel_id = added["reference"]["selection_id"]

        env["active"][env["lib_a"]] = _make_generation(manifest_sha="7" * 64, generation_id="8" * 64)
        b_manifest, b_identity, b_snapshot = env["active"][env["lib_b"]]
        env["active"][env["lib_b"]] = (
            b_manifest,
            SimpleNamespace(**{**b_identity.__dict__, "expected_coverage": ()}),
            b_snapshot,
        )
        monkeypatch.setattr(pd, "resolve_playback", lambda *args, **kwargs: None)

        res = workspace.collection_seek_request(col.collection_id, sel_id)
        assert res["status"] == "OK", res
        assert res["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"
        _manifest, identity, snapshot = env["active"][env["lib_a"]]
        window = identity.expected_coverage[0]
        binding = window["occurrence_bindings"][0]
        entry = snapshot.entries[0]
        assert res["seek_request"] == {
            "selection_kind": "WINDOW",
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "source_sha256": entry.sha256,
            "stream_index": int(window["stream_index"]),
            "target_pts": int(window["start_pts"]),
            "end_pts_exclusive": int(window["end_pts_exclusive"]),
            "timebase_num": int(window["timebase_num"]),
            "timebase_den": int(window["timebase_den"]),
        }
    finally:
        _close_env(env)

