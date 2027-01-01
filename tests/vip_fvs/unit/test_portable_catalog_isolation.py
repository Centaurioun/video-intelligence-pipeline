"""Synthetic unit tests for portable reader catalog fault isolation and live-first MCP routing."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import portable_catalog as pc
from vip_fvs import portable_mcp as bridge
from vip_fvs import portable_snapshot as ps
from vip_fvs._personal_delivery_mcp import McpDispatchContext
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.collections import CollectionStore, VerifiedWindowReference, WindowReferenceCandidate
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_delivery import DeliveryService, _invoke_personal_mcp_operation
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_management import Management

_EMPTY_READER_ID = "lib_" + "b" * 32
_CORRUPT_READER_ID = "lib_" + "c" * 32
_MISMATCH_READER_ID = "lib_" + "d" * 32
_SYMLINK_READER_ID = "lib_" + "e" * 32


def _make_workspace(tmp_path: Path):
    workspace = tmp_path / "workspace"
    state = workspace / "personal"
    state.mkdir(parents=True)
    media = tmp_path / "media"
    media.mkdir()
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as jobs:
        service = DeliveryService(state, db, jobs, None, allowed=media, desktop=True)
        created = service.desktop("library_create", {"path": str(media)})
        live_id = created["library_id"]
    return workspace, state, media, live_id


def _register_healthy_reader(workspace: Path, tmp_path: Path, monkeypatch, *, visual: bool = False) -> str:
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(tmp_path / f"key_{visual}.bin")
    source = tmp_path / f"source_{visual}"
    source.mkdir()
    (source / "payload").write_bytes(b"portable-data")
    ps.seal(source, key, "lib_" + "a" * 32, ["payload"])
    return pc.register(workspace, source, key.public_key(), "Healthy Reader", search=True, visual=visual)


def _seed_damaged_readers(workspace: Path, tmp_path: Path) -> dict[str, Path]:
    readers = workspace / "readers"
    readers.mkdir(exist_ok=True)
    empty = readers / _EMPTY_READER_ID
    empty.mkdir()
    corrupt = readers / _CORRUPT_READER_ID
    corrupt.mkdir()
    (corrupt / "control").write_text("{corrupt-json", encoding="utf-8")
    mismatch = readers / _MISMATCH_READER_ID
    mismatch.mkdir()
    key = ps.new_key(tmp_path / "mismatch.key")
    (mismatch / "control").write_text(json.dumps({
        "public": key.public_key().public_bytes_raw().hex(),
        "library": "lib_" + "9" * 32,
        "registered": True,
        "name": "Secret Mismatch",
        "search": True,
        "visual": True,
        "active": "0" * 64,
    }), encoding="utf-8")
    target = tmp_path / "outside_reader"
    target.mkdir()
    symlink = readers / _SYMLINK_READER_ID
    symlink.symlink_to(target)
    return {"empty": empty, "corrupt": corrupt, "mismatch": mismatch, "symlink": symlink}


def _fake_search_result(alias: str, query: str) -> dict:
    return {
        "library_id": alias,
        "query": query,
        "generation": "g" * 64,
        "compatibility_sha256": "c" * 64,
        "coverage": "COMPLETE",
        "hits": [],
        "total": 0,
    }


@pytest.mark.parametrize("change", [
    {"registered": "false"}, {"active": "invalid"}, {"name": " "}, {"search": 1},
    {"visual": "true"}, {"recovery": None}, None,
])
def test_invalid_control_never_grants_or_hides_siblings(tmp_path, monkeypatch, change):
    workspace, _, _, _ = _make_workspace(tmp_path)
    good = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    bad = _register_healthy_reader(workspace, tmp_path, monkeypatch, visual=True)
    control = workspace / "readers" / bad / "control"
    state = json.loads(control.read_bytes())
    control.write_text(json.dumps(state | change) if change else "[" * 6000 + "]" * 6000)
    assert pc.grants(workspace) == {good}
    assert pc.get_reader(workspace, bad) is None
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        pc.open_reader(workspace, bad, mcp=True)


def test_live_discovery_succeeds_with_damaged_reader_directories(tmp_path, monkeypatch):
    workspace, state, media, live_id = _make_workspace(tmp_path)
    _seed_damaged_readers(workspace, tmp_path)
    policy = PersonalMcpSessionPolicy(
        session_id="sess-live",
        allowed_library_ids=frozenset({live_id}),
    )
    client = SimpleNamespace(client_id="synthetic-client")
    monkeypatch.setattr(
        "vip_fvs.personal_library_management.search",
        lambda index, alias, jobs, _client, query, **kw: _fake_search_result(alias, query),
    )

    listed = _invoke_personal_mcp_operation(state, client, media, "library_list", {}, session_policy=policy)
    assert listed["status"] == "OK"
    assert [item["library_id"] for item in listed["libraries"]] == [live_id]

    status = _invoke_personal_mcp_operation(
        state, client, media, "library_status", {"library_id": live_id}, session_policy=policy,
    )
    assert status["status"] == "OK"
    assert status["library_id"] == live_id

    searched = _invoke_personal_mcp_operation(
        state, client, media, "library_search",
        {"library_id": live_id, "query": "sunset", "top_k": 5},
        session_policy=policy,
    )
    assert searched["status"] == "OK"
    assert searched["library_id"] == live_id

    searched_all = _invoke_personal_mcp_operation(
        state, client, media, "library_search",
        {"query": "sunset", "top_k": 5},
        session_policy=policy,
    )
    assert searched_all["status"] == "OK"
    assert set(searched_all["generations"]) == {live_id}


def test_live_first_fast_path_skips_portable_catalog_for_single_library_live_calls(tmp_path, monkeypatch):
    live_id = "lib_" + "1" * 32
    policy = PersonalMcpSessionPolicy("sess-fast", allowed_library_ids=frozenset({live_id}), allow_frame_bytes=True)
    view = SimpleNamespace(state=tmp_path / "personal", registry=None)

    def _forbid(*args, **kwargs):
        pytest.fail("portable_catalog must not be called for single-library live targets")

    monkeypatch.setattr(pc, "listing", _forbid)
    monkeypatch.setattr(pc, "get_reader", _forbid)

    for op, args in (
        ("library_status", {"library_id": live_id}),
        ("library_search", {"library_id": live_id, "query": "forest", "top_k": 3}),
    ):
        ctx = McpDispatchContext(op, args, policy, FrameDisclosurePolicy(), None)
        assert bridge.dispatch(view, [live_id], ctx) is None

    visual_calls = []
    monkeypatch.setattr(
        bridge, "_live_visual",
        lambda v, ids, ctx: visual_calls.append((ctx.operation, ctx.args["library_id"])) or {"status": "OK", "op": ctx.operation},
    )
    for op in ("library_filmstrip", "library_contact_sheet"):
        ctx = McpDispatchContext(op, {"library_id": live_id}, policy, FrameDisclosurePolicy(True), None)
        assert bridge.dispatch(view, [live_id], ctx) == {"status": "OK", "op": op}
    assert visual_calls == [("library_filmstrip", live_id), ("library_contact_sheet", live_id)]


def test_healthy_portable_reader_isolated_from_damaged_siblings(tmp_path, monkeypatch):
    workspace, state, media, live_id = _make_workspace(tmp_path)
    healthy_id = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    _seed_damaged_readers(workspace, tmp_path)

    entries = pc.listing(workspace)
    assert list(entries) == [healthy_id]
    assert entries[healthy_id].name == "Healthy Reader"

    with monkeypatch.context() as mp:
        mp.setattr(pc, "listing", lambda *a, **kw: pytest.fail("open_reader must not call listing"))
        root = pc.open_reader(workspace, healthy_id, mcp=True)
        assert (root / "payload").read_bytes() == b"portable-data"

    monkeypatch.setattr(
        pc, "inspect",
        lambda _root: (SimpleNamespace(sha256="f" * 64), SimpleNamespace(expected_coverage=[{}]), None),
    )
    monkeypatch.setattr(pc, "search", lambda _root, alias, _client, query, **kw: _fake_search_result(alias, query))

    policy = PersonalMcpSessionPolicy(
        session_id="sess-sibling",
        allowed_library_ids=frozenset({live_id, healthy_id}),
    )
    client = SimpleNamespace(client_id="synthetic-client")

    listed = _invoke_personal_mcp_operation(state, client, None, "library_list", {}, session_policy=policy)
    assert listed["status"] == "OK"
    assert {item["library_id"] for item in listed["libraries"]} == {live_id, healthy_id}

    monkeypatch.setattr(pc, "listing", lambda *a, **kw: pytest.fail("single-library portable call must not scan listing"))
    status = _invoke_personal_mcp_operation(
        state, client, None, "library_status", {"library_id": healthy_id}, session_policy=policy,
    )
    assert status["status"] == "OK"
    assert status["library_id"] == healthy_id
    assert status["portable"] is True

    searched = _invoke_personal_mcp_operation(
        state, client, None, "library_search",
        {"library_id": healthy_id, "query": "ocean", "top_k": 5},
        session_policy=policy,
    )
    assert searched["status"] == "OK"
    assert searched["library_id"] == healthy_id


@pytest.mark.parametrize("failure", [OSError("reader disconnected"), ValueError("EMPTY_INDEX")])
def test_portable_inspection_failure_after_open_keeps_live_results(tmp_path, monkeypatch, failure):
    from test_personal_query_vector_lru import _CountingTextClient, _publish_synthetic_library

    workspace, state, _, _ = _make_workspace(tmp_path)
    live, _ = _publish_synthetic_library(state, tmp_path / "generated", "clip.mp4", [1.0, 0.0])
    reader = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    policy = PersonalMcpSessionPolicy("mixed", allowed_library_ids=frozenset({live, reader}))

    def fail_inspection(root):
        raise failure

    monkeypatch.setattr(pc, "inspect", fail_inspection)
    result = _invoke_personal_mcp_operation(
        state, _CountingTextClient(), None, "library_search", {"query": "dance"}, session_policy=policy,
    )
    assert result["status"] == "OK"
    assert result["coverage"] == "PARTIAL"
    assert result["unavailable"] == {reader: "LIBRARY_INDEX_VERIFICATION_FAILED"}
    assert [hit["library_id"] for hit in result["hits"]] == [live]


def test_portable_profile_and_text_failures_are_not_publication_failures(tmp_path, monkeypatch):
    workspace, state, _, _ = _make_workspace(tmp_path)
    reader = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    policy = PersonalMcpSessionPolicy("portable", allowed_library_ids=frozenset({reader}))
    identity = SimpleNamespace(generation={"qualification_mode": "SYNTHETIC"})
    monkeypatch.setattr(pc, "inspect", lambda root: (None, identity, SimpleNamespace(shape=(1, 2))))

    def search(client):
        return _invoke_personal_mcp_operation(
            state, client, None, "library_search", {"query": "dance"}, session_policy=policy,
        )

    result = search(SimpleNamespace(_release=SimpleNamespace(production_images=True)))
    assert result == {"status": "ERROR", "error_code": "LIBRARY_INDEX_PROFILE_MISMATCH", "hits": []}

    def fail_embedding(texts, *, timeout):
        raise OSError("embedding unavailable")

    with pytest.raises(OSError, match="embedding unavailable"):
        search(SimpleNamespace(embed_texts=fail_embedding))


@pytest.mark.parametrize("damaged_id", [_EMPTY_READER_ID, _CORRUPT_READER_ID, _MISMATCH_READER_ID, _SYMLINK_READER_ID])
def test_damaged_reader_target_fails_closed_without_disclosure(tmp_path, damaged_id):
    workspace, state, media, live_id = _make_workspace(tmp_path)
    _seed_damaged_readers(workspace, tmp_path)

    with pytest.raises(ValueError, match="^LIBRARY_SCOPE_DENIED$"):
        pc.open_reader(workspace, damaged_id, mcp=True)

    policy = PersonalMcpSessionPolicy(
        session_id="sess-damaged",
        allowed_library_ids=frozenset({live_id, damaged_id}),
        allow_frame_bytes=True,
    )
    frame_policy = FrameDisclosurePolicy(allow_frame_disclosure=True)

    view = SimpleNamespace(state=state, registry=None)
    for visual_op in ("library_filmstrip", "library_contact_sheet"):
        ctx = McpDispatchContext(visual_op, {"library_id": damaged_id}, policy, frame_policy, None)
        with pytest.raises(ValueError, match="^LIBRARY_SCOPE_DENIED$"):
            bridge.dispatch(view, [live_id], ctx)

    for op, args in (
        ("library_status", {"library_id": damaged_id}),
        ("library_search", {"library_id": damaged_id, "query": "test", "top_k": 5}),
        ("library_filmstrip", {"library_id": damaged_id}),
        ("library_contact_sheet", {"library_id": damaged_id}),
    ):
        response = _invoke_personal_mcp_operation(
            state, None, media, op, args, session_policy=policy, frame_policy=frame_policy,
        )
        assert response["status"] == "ERROR"
        assert response["error_code"] == "LIBRARY_SCOPE_DENIED"
        serialized = json.dumps(response)
        assert "OFFLINE" not in serialized
        assert "Secret Mismatch" not in serialized
        assert str(workspace) not in serialized
        assert "control" not in serialized


def test_symlinked_readers_root_still_raises_unsafe_store(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (workspace / "readers").symlink_to(outside)

    with pytest.raises(ValueError, match="^UNSAFE_STORE$"):
        pc.listing(workspace)
    with pytest.raises(ValueError, match="^UNSAFE_STORE$"):
        pc.get_reader(workspace, _EMPTY_READER_ID)
    with pytest.raises(ValueError, match="^UNSAFE_STORE$"):
        pc.get_reader(workspace, "not-a-library-id")


def test_startup_grants_and_management_read_exclude_damaged_readers(tmp_path, monkeypatch):
    workspace, state, media, live_id = _make_workspace(tmp_path)
    healthy_id = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    _seed_damaged_readers(workspace, tmp_path)

    assert pc.grants(workspace) == frozenset({healthy_id})

    config_path = workspace / "config" / "management.json"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(json.dumps({"collection_read": True}), encoding="utf-8")
    config_path.chmod(0o600)

    def _verify(candidate):
        return VerifiedWindowReference(
            hit_key=candidate.hit_key,
            original_query=candidate.original_query,
            original_rank=candidate.original_rank,
            score=candidate.score,
            evidence_class=candidate.evidence_class,
        )

    with closing(CollectionStore(state / "collections.sqlite3", window_reference_verifier=SimpleNamespace(verify=_verify))) as store:
        for idx, (title, lib) in enumerate(
            (("Live Picks", live_id), ("Portable Picks", healthy_id), ("Damaged Picks", _EMPTY_READER_ID)),
            start=1,
        ):
            col = store.create(title)
            query = f"q-{idx}"
            key = HitKey(
                query_id=f"personal:{lib}",
                query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
                snapshot_sha256="b" * 64,
                compatibility_sha256="c" * 64,
                generation_id="a" * 64,
                revision_id="d" * 64,
                row_id=idx,
                expected_ordinal=idx,
                source_sha256=f"{idx:064x}",
                occurrence_id=f"occ-{idx}",
                source_revision_id=f"rev-{idx}",
                stream_index=0,
                window_fingerprint=f"{idx:064x}",
                start_pts=0,
                end_pts_exclusive=30,
                timebase_num=1,
                timebase_den=30,
            )
            store.add_window_reference(
                col.collection_id,
                WindowReferenceCandidate(
                    hit_key=key, original_query=query, original_rank=1, score=0.9, evidence_class="MATCHED",
                ),
            )

    policy = PersonalMcpSessionPolicy(
        session_id="sess-mgmt",
        allowed_library_ids=frozenset({live_id, healthy_id, _EMPTY_READER_ID}),
        allow_collection_read=True,
    )
    service = SimpleNamespace(state=state, client=None, allowed=media)
    limited = Management(service, policy, config_path).read()
    assert limited["status"] == "OK"
    assert {item["title"] for item in limited["collections"]} == {"Live Picks"}
    service.allowed = None
    result = Management(service, policy, config_path).read()
    assert result["status"] == "OK"
    assert {item["title"] for item in result["collections"]} == {"Live Picks", "Portable Picks"}


@pytest.mark.parametrize("action", ["permissions", "remove"])
def test_stale_settings_cannot_undo_another_writers_revocation(tmp_path, monkeypatch, action):
    from vip_fvs import portable_settings as settings

    workspace, *_ = _make_workspace(tmp_path)
    alias = _register_healthy_reader(workspace, tmp_path, monkeypatch, visual=True)
    shown = settings.request(workspace, {"action": "status"})["readers"][0]
    assert shown["visual"] and shown["search"]
    # Two windows saw the same grant. Only the first toggle should commit.
    request = dict(library_id=alias, expected_revision=shown["revision"])
    settings.request(workspace, dict(request, action="permissions", search="false", visual="false"))
    revoked = pc.get_reader(workspace, alias)
    assert not revoked.search and not revoked.visual
    with pytest.raises(ValueError, match="^STALE_LIBRARY_GENERATION$"):
        settings.request(workspace, dict(request, action=action, search="true", visual="false"))
    assert pc.get_reader(workspace, alias) == revoked


@pytest.mark.parametrize("revision", [None, "", True, 1, "old"])
def test_permissions_require_current_reader_revision(tmp_path, monkeypatch, revision):
    from vip_fvs import portable_settings as settings

    workspace, *_ = _make_workspace(tmp_path)
    alias = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    initial = pc.get_reader(workspace, alias)
    request = dict(action="permissions", library_id=alias, search="true", visual="true")
    if revision is not None:
        request["expected_revision"] = revision
    with pytest.raises(ValueError, match="^STALE_LIBRARY_GENERATION$"):
        settings.request(workspace, request)
    assert pc.get_reader(workspace, alias) == initial


def test_one_of_two_competing_toggles_can_commit_per_reader_revision(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    workspace, *_ = _make_workspace(tmp_path)
    alias = _register_healthy_reader(workspace, tmp_path, monkeypatch, visual=True)
    shown = pc.get_reader(workspace, alias)
    ready = Barrier(2, timeout=5)

    def update(search):
        ready.wait()
        try:
            pc.set_permissions(workspace, alias, search, False, expected_revision=shown.revision)
        except ValueError as exc:
            assert str(exc) == "STALE_LIBRARY_GENERATION"
            return None
        return search

    with ThreadPoolExecutor(max_workers=2) as writers:
        outcomes = list(writers.map(update, [False, True]))
    assert outcomes.count(None) == 1
    reader = pc.get_reader(workspace, alias)
    assert reader.search is next(value for value in outcomes if value is not None)
    assert not reader.visual and reader.revision != shown.revision


def test_changed_generation_rejects_same_grants_from_old_card(tmp_path, monkeypatch):
    from dataclasses import replace

    workspace, *_ = _make_workspace(tmp_path)
    alias = _register_healthy_reader(workspace, tmp_path, monkeypatch, visual=True)
    current = pc.get_reader(workspace, alias)
    previous = replace(current, active="a" * 64)
    with pytest.raises(ValueError, match="^STALE_LIBRARY_GENERATION$"):
        pc.set_permissions(workspace, alias, False, False, remove=True,
                           expected_revision=previous.revision)
    assert pc.get_reader(workspace, alias) == current


def test_mid_call_revocation_enforced_via_get_reader(tmp_path, monkeypatch):
    workspace, state, _media, _live_id = _make_workspace(tmp_path)
    healthy_id = _register_healthy_reader(workspace, tmp_path, monkeypatch, visual=True)
    policy = PersonalMcpSessionPolicy(
        session_id="sess-revoke",
        allowed_library_ids=frozenset({healthy_id}),
        allow_frame_bytes=True,
    )
    view = SimpleNamespace(state=state, registry=None)
    ctx = McpDispatchContext(
        "library_filmstrip", {"library_id": healthy_id}, policy, FrameDisclosurePolicy(True), None,
    )

    def _revoke_during_overview(*args, **kwargs):
        pc.set_permissions(workspace, healthy_id, False, False, remove=True,
                           expected_revision=pc.get_reader(workspace, healthy_id).revision)
        return {"images": ["hidden"]}

    monkeypatch.setattr(bridge, "overview", _revoke_during_overview)
    with pytest.raises(ValueError, match="^LIBRARY_SCOPE_DENIED$"):
        bridge.dispatch(view, [], ctx)


def test_portable_search_enforces_mode_client_space_and_persisted_vector_norms(tmp_path, monkeypatch):
    import numpy as np

    workspace, state, _, _ = _make_workspace(tmp_path)
    reader = _register_healthy_reader(workspace, tmp_path, monkeypatch)
    policy = PersonalMcpSessionPolicy("portable-hardened", allowed_library_ids=frozenset({reader}))
    unit_client = SimpleNamespace(embed_texts=lambda texts, *, timeout: [[1.0, 0.0]])

    def run_search(identity, matrix, client):
        monkeypatch.setattr(pc, "inspect", lambda _root: (None, identity, matrix))
        return _invoke_personal_mcp_operation(
            state, client, None, "library_search", {"query": "dance"}, session_policy=policy,
        )

    bad_mode_identity = SimpleNamespace(generation={"qualification_mode": "STAGING"})
    assert run_search(
        bad_mode_identity, np.array([[1.0, 0.0]], dtype=np.float32), unit_client,
    ) == {"status": "ERROR", "error_code": "LIBRARY_INDEX_PROFILE_MISMATCH", "hits": []}

    synth_identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_space_id="space-a",
        video_policy_id="policy-a",
        runtime_identity="runtime-a",
    )
    wrong_space_client = SimpleNamespace(
        video_space_id="space-b",
        embed_texts=lambda texts, *, timeout: [[1.0, 0.0]],
    )
    assert run_search(
        synth_identity, np.array([[1.0, 0.0]], dtype=np.float32), wrong_space_client,
    ) == {"status": "ERROR", "error_code": "LIBRARY_CLIENT_PROFILE_MISMATCH", "hits": []}

    non_unit_result = run_search(
        synth_identity, np.array([[2.0, 0.0]], dtype=np.float32), unit_client,
    )
    assert non_unit_result["status"] == "ERROR"
    assert non_unit_result["error_code"] == "LIBRARY_INDEX_VERIFICATION_FAILED"
    assert non_unit_result["unavailable"] == {reader: "LIBRARY_INDEX_VERIFICATION_FAILED"}

