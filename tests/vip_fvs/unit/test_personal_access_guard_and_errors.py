"""Synthetic unit tests for shared Personal MCP access guard and typed domain errors."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest
from _personal_frame_evidence_test_helpers import (
    assert_frame_refusal_no_leak,
    setup_synthetic_frame_library,
)
from test_mcp_refusal_codes_and_schemas import _call_server_tool

from vip_fvs import mcp_server, personal_delivery
from vip_fvs import personal_index_control as index_control
from vip_fvs import personal_library_publication as pub_mod
from vip_fvs.collections import CollectionStore
from vip_fvs.personal_access_errors import (
    LibraryOfflineError,
    PersonalDomainError,
    StaleGenerationError,
    WindowTimingMismatchError,
    require_authorized_online,
)
from vip_fvs.personal_folder_access import pinned_folder
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.personal_management import Management, collection_call


def _write_config(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    path.chmod(0o600)
    return path


def _make_authorized_library(tmp_path: Path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "private_media_vault"
    media.mkdir()
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as jobs:
        svc = personal_delivery.DeliveryService(state, db, jobs, None, allowed=media, desktop=True)
        lib_id = svc.desktop("library_create", {"path": str(media)})["library_id"]
    return state, media, lib_id


def _folder_manager(state: Path, media: Path, config: Path, policy):
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as jobs:
        svc = personal_delivery.DeliveryService(state, db, jobs, None, allowed=media, desktop=False)
        return index_control.FolderManager(svc, policy, config)


def _assert_no_disclosure(payload: dict, expected_code: str, tmp_path: Path) -> None:
    assert payload == {"status": "ERROR", "error_code": expected_code}
    serialized = json.dumps(payload)
    assert "private_media_vault" not in serialized
    assert str(tmp_path) not in serialized


def _make_collection_fixture(tmp_path: Path, monkeypatch):
    state, media, lib_id = _make_authorized_library(tmp_path)
    gen_sha = "a" * 64
    wf = "b" * 64
    occ_id = "occ-1"
    rev_id = "rev-1"
    binding = [{"occurrence_id": occ_id, "source_revision_id": rev_id}]
    manifest = SimpleNamespace(sha256=gen_sha)
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="c" * 64,
        video_revision_id="d" * 64,
        expected_coverage=[{
            "window_fingerprint": wf,
            "stream_index": 0,
            "start_pts": 0,
            "end_pts_exclusive": 30,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": binding,
        }],
    )
    entry = SimpleNamespace(
        occurrence_id=occ_id,
        source_revision_id=rev_id,
        sha256="e" * 64,
        relative_path="clip.mp4",
    )
    bundle = (manifest, identity, SimpleNamespace(entries=(entry,)))
    monkeypatch.setattr(pub_mod, "completed_generation_with_inventory", lambda *_a, **_kw: bundle)
    return SimpleNamespace(state=state, media=media, lib_id=lib_id, gen_sha=gen_sha, wf=wf, occ_id=occ_id)


def _collection_search_stub(fx, *, generation: str | None = None, end_pts: int = 30):
    def search(**_kw):
        return {
            "status": "OK",
            "generation": generation or fx.gen_sha,
            "hits": [{
                "source_sha256": "e" * 64,
                "score": 0.9,
                "evidence_class": "MATCHED",
                "rank": 1,
                "occurrence_id": fx.occ_id,
                "window_fingerprint": fx.wf,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": end_pts,
                "timebase_num": 1,
                "timebase_den": 30,
            }],
        }
    return search


def test_typed_domain_errors_preserve_value_error_compatibility() -> None:
    cases = (
        (LibraryOfflineError, "LIBRARY_OFFLINE"),
        (StaleGenerationError, "STALE_GENERATION"),
        (WindowTimingMismatchError, "WINDOW_TIMING_MISMATCH"),
    )
    for cls, expected_code in cases:
        exc = cls()
        assert isinstance(exc, PersonalDomainError)
        assert isinstance(exc, ValueError)
        assert exc.error_code == expected_code
        assert str(exc) == expected_code


class _FakeAccessService:
    def __init__(self, calls: list[str], authorized: bool, online: bool) -> None:
        self._calls = calls
        self._authorized = authorized
        self._online = online

    def is_authorized(self, _item) -> bool:
        self._calls.append("is_authorized")
        return self._authorized

    def restore(self, _item) -> bool:
        self._calls.append("restore")
        return self._online


def test_require_authorized_online_checks_authorization_before_reachability() -> None:
    calls: list[str] = []
    item = SimpleNamespace(library_id="lib-1")

    with pytest.raises(PersonalDomainError) as denied_policy:
        require_authorized_online(
            _FakeAccessService(calls, True, False), frozenset(), item, denial_code="LIBRARY_UNAUTHORIZED",
        )
    assert denied_policy.value.error_code == "LIBRARY_UNAUTHORIZED"
    assert calls == []

    with pytest.raises(PersonalDomainError) as denied_binding:
        require_authorized_online(
            _FakeAccessService(calls, False, False), frozenset({"lib-1"}), item, denial_code="LIBRARY_SCOPE_DENIED",
        )
    assert denied_binding.value.error_code == "LIBRARY_SCOPE_DENIED"
    assert calls == ["is_authorized"]

    calls.clear()
    with pytest.raises(LibraryOfflineError) as offline:
        require_authorized_online(
            _FakeAccessService(calls, True, False), frozenset({"lib-1"}), item, denial_code="LIBRARY_SCOPE_DENIED",
        )
    assert offline.value.error_code == "LIBRARY_OFFLINE"
    assert calls == ["is_authorized", "restore"]


def test_pinned_folder_raises_library_offline_error_on_replacement(tmp_path: Path) -> None:
    root = tmp_path / "media"
    root.mkdir()
    rule = {"path": str(root), "device": root.stat().st_dev, "inode": root.stat().st_ino}
    root.rename(tmp_path / "moved")
    root.mkdir()
    with pytest.raises(LibraryOfflineError) as exc_info:
        pinned_folder(rule, tmp_path / "state", None)
    assert isinstance(exc_info.value, ValueError)
    assert str(exc_info.value) == "LIBRARY_OFFLINE"


def test_folder_tools_return_library_offline_for_authorized_unmounted_library(tmp_path: Path) -> None:
    state, media, lib_id = _make_authorized_library(tmp_path)
    stat_info = media.stat()
    rule = {"path": str(media), "device": stat_info.st_dev, "inode": stat_info.st_ino, "register": True, "index": True}
    config = _write_config(tmp_path / "management.json", {"folders": {"studio": rule}})
    policy = personal_delivery.PersonalMcpSessionPolicy("sess-1", allowed_library_ids=frozenset({lib_id}))

    media.rename(tmp_path / "unmounted_media")
    manager = _folder_manager(state, media, config, policy)

    assert index_control.folder_operation(manager, "library_register", folder="studio") == {
        "status": "ERROR", "error_code": "LIBRARY_OFFLINE",
    }
    assert index_control.folder_operation(manager, "library_index", library_id=lib_id) == {
        "status": "ERROR", "error_code": "LIBRARY_OFFLINE",
    }
    assert index_control.folder_operation(manager, "library_retry", library_id=lib_id) == {
        "status": "ERROR", "error_code": "LIBRARY_OFFLINE",
    }


def test_folder_tools_stay_fail_closed_for_revoked_out_of_scope_and_unregistered(tmp_path: Path) -> None:
    state, media, lib_id = _make_authorized_library(tmp_path)
    stat_info = media.stat()
    unreg = tmp_path / "unregistered_drive"
    unreg.mkdir()
    unreg_stat = unreg.stat()
    config = _write_config(tmp_path / "management.json", {
        "folders": {
            "studio": {"path": str(media), "device": stat_info.st_dev, "inode": stat_info.st_ino, "register": True, "index": True},
            "new_drive": {"path": str(unreg), "device": unreg_stat.st_dev, "inode": unreg_stat.st_ino, "register": True},
        },
    })
    unreg.rename(tmp_path / "unreg_unmounted")
    out_of_scope_policy = personal_delivery.PersonalMcpSessionPolicy("sess-oos", allowed_library_ids=frozenset())
    mgr_oos = _folder_manager(state, media, config, out_of_scope_policy)
    for op, kwargs in (
        ("library_register", {"folder": "studio"}),
        ("library_index", {"library_id": lib_id}),
        ("library_retry", {"library_id": lib_id}),
        ("library_register", {"folder": "new_drive"}),
    ):
        _assert_no_disclosure(index_control.folder_operation(mgr_oos, op, **kwargs), "LIBRARY_SCOPE_DENIED", tmp_path)

    (state / lib_id).unlink()
    media.rename(tmp_path / "unmounted_revoked")
    in_scope_policy = personal_delivery.PersonalMcpSessionPolicy("sess-rev", allowed_library_ids=frozenset({lib_id}))
    mgr_rev = _folder_manager(state, media, config, in_scope_policy)
    for op, kwargs in (
        ("library_register", {"folder": "studio"}),
        ("library_index", {"library_id": lib_id}),
        ("library_retry", {"library_id": lib_id}),
    ):
        _assert_no_disclosure(index_control.folder_operation(mgr_rev, op, **kwargs), "LIBRARY_SCOPE_DENIED", tmp_path)


def test_frame_evidence_separates_authorized_offline_from_revoked(tmp_path: Path, monkeypatch) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    frame_policy = personal_delivery.FrameDisclosurePolicy(allow_frame_disclosure=True)
    session_policy = personal_delivery.PersonalMcpSessionPolicy(
        "sess-frame", allowed_library_ids=frozenset({fx.lib_id}), allow_frame_bytes=True,
    )
    server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            fx.state, None, fx.media, "library_inspect_frame", args,
            session_policy=session_policy, frame_policy=frame_policy,
        ),
    })

    fx.media.rename(tmp_path / "unmounted_vault")
    offline_res = _call_server_tool(
        server, "library_inspect_frame", {"library_id": fx.lib_id, "source_ref": fx.occ_id},
    )
    assert_frame_refusal_no_leak(offline_res, "LIBRARY_OFFLINE", tmp_path)

    (fx.state / fx.lib_id).unlink()
    revoked_res = _call_server_tool(
        server, "library_inspect_frame", {"library_id": fx.lib_id, "source_ref": fx.occ_id},
    )
    assert_frame_refusal_no_leak(revoked_res, "LIBRARY_UNAUTHORIZED", tmp_path)

    unknown_res = _call_server_tool(
        server, "library_inspect_frame", {"library_id": LibraryId.new().value, "source_ref": fx.occ_id},
    )
    assert_frame_refusal_no_leak(unknown_res, "LIBRARY_UNAUTHORIZED", tmp_path)


def test_collection_save_surfaces_domain_errors_and_rolls_back(tmp_path: Path, monkeypatch) -> None:
    fx = _make_collection_fixture(tmp_path, monkeypatch)
    config = _write_config(tmp_path / "management.json", {"collection_write": True})
    policy = personal_delivery.PersonalMcpSessionPolicy("sess-col", allowed_library_ids=frozenset({fx.lib_id}))
    service = SimpleNamespace(state=fx.state, client=None, allowed=fx.media)
    manager = Management(service, policy, config)
    base_args = {"title": "My Collection", "library_ids": [fx.lib_id], "english_query": "sunset"}

    stale_res = collection_call(
        manager.write, search=_collection_search_stub(fx, generation="f" * 64), **base_args,
    )
    assert stale_res == {"status": "ERROR", "error_code": "STALE_GENERATION"}

    timing_res = collection_call(
        manager.write, search=_collection_search_stub(fx, end_pts=60), **base_args,
    )
    assert timing_res == {"status": "ERROR", "error_code": "WINDOW_TIMING_MISMATCH"}

    fx.media.rename(tmp_path / "unmounted_collection_media")
    offline_res = collection_call(
        manager.write, search=_collection_search_stub(fx), **base_args,
    )
    assert offline_res == {"status": "ERROR", "error_code": "LIBRARY_OFFLINE"}

    (fx.state / fx.lib_id).unlink()
    revoked_res = collection_call(
        manager.write, search=_collection_search_stub(fx), **base_args,
    )
    _assert_no_disclosure(revoked_res, "LIBRARY_SCOPE_DENIED", tmp_path)

    with closing(CollectionStore(fx.state / "collections.sqlite3")) as store:
        assert store.list_collections() == ()


def test_collection_call_keeps_unknown_errors_fail_closed() -> None:
    def boom_value():
        raise ValueError("SOME_INTERNAL_ERROR")

    def boom_sqlite():
        raise sqlite3.OperationalError("locked")

    assert collection_call(boom_value) == {"status": "ERROR", "error_code": "COLLECTION_UNAVAILABLE"}
    assert collection_call(boom_sqlite) == {"status": "ERROR", "error_code": "COLLECTION_UNAVAILABLE"}
    assert collection_call(lambda collection_id: (_ for _ in ()).throw(ValueError("bad")), collection_id="c1") == {
        "status": "ERROR", "error_code": "COLLECTION_NOT_FOUND",
    }
