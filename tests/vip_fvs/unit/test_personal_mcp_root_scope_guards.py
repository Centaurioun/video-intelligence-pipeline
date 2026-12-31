"""Synthetic unit tests for single-folder MCP root-scope guards in delivery and dispatch."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import personal_delivery, personal_management, portable_catalog, portable_mcp
from vip_fvs._personal_delivery_mcp import (
    McpDispatchContext,
    resolve_production_mcp_grants,
)
from vip_fvs._personal_folder_visibility import visible_folder_rules
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.collections import CollectionStore
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_index_control import FolderManager, folder_operation
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry

_LIVE_ID = "lib_11111111111111111111111111111111"
_PORTABLE_ID = "lib_22222222222222222222222222222222"
_HIDDEN_ID = "lib_33333333333333333333333333333333"


@dataclass(frozen=True)
class _ScopeFixture:
    workspace: Path
    state: Path
    allowed_root: Path
    hidden_root: Path
    management_path: Path


def _seed_live_library(state: Path, lib_id: str, name: str, root: Path) -> None:
    db = PersonalLibraryRegistry(state / "registry")
    try:
        conn = sqlite3.connect(state / "registry")
        try:
            conn.execute(
                "INSERT INTO libraries(library_id, name, root_path, created_at, updated_at)"
                " VALUES(?, ?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
                (lib_id, name, str(root)),
            )
            conn.commit()
        finally:
            conn.close()
    finally:
        db.close()
    st = root.lstat()
    binding = state / lib_id
    binding.write_text(json.dumps([str(root), st.st_dev, st.st_ino]))
    binding.chmod(0o600)


def _folder_rule(path: Path) -> dict[str, object]:
    st = path.lstat()
    return {
        "path": str(path),
        "device": st.st_dev,
        "inode": st.st_ino,
        "register": True,
        "index": True,
    }


def _build_scope_fixture(tmp_path: Path) -> _ScopeFixture:
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    state = workspace / "personal"
    state.mkdir(mode=0o700)
    config_dir = workspace / "config"
    config_dir.mkdir(mode=0o700)
    allowed_root = tmp_path / "allowed_media"
    allowed_root.mkdir()
    hidden_root = tmp_path / "secret_media"
    hidden_root.mkdir()

    _seed_live_library(state, _LIVE_ID, "Allowed Live", allowed_root)
    _seed_live_library(state, _HIDDEN_ID, "Hidden Live", hidden_root)
    JobStore(state / "jobs").close()

    management_path = config_dir / "management.json"
    management_path.write_text(json.dumps({
        "collection_read": True,
        "collection_write": True,
        "folders": {
            "allowed_alias": _folder_rule(allowed_root),
            "secret_alias": _folder_rule(hidden_root),
        },
    }))
    management_path.chmod(0o600)
    return _ScopeFixture(workspace, state, allowed_root, hidden_root, management_path)


def _portable_reader(*, search: bool = True, visual: bool = True) -> portable_catalog.Reader:
    return portable_catalog.Reader(_PORTABLE_ID, "Secret Portable", search, visual, "a" * 64)


def _invoke_mcp(
    fx: _ScopeFixture,
    operation: str,
    args: dict[str, object],
    policy: PersonalMcpSessionPolicy,
) -> dict[str, object]:
    return personal_delivery._invoke_personal_mcp_operation(
        fx.state,
        None,
        fx.allowed_root,
        operation,
        args,
        session_policy=policy,
        frame_policy=FrameDisclosurePolicy(allow_frame_disclosure=True),
    )


def _assert_no_portable_leak(result: dict[str, object], fx: _ScopeFixture) -> None:
    assert result["status"] == "ERROR"
    assert result["error_code"] in {"LIBRARY_UNAUTHORIZED", "LIBRARY_SCOPE_DENIED"}
    serialized = json.dumps(result)
    for forbidden in ("Secret Portable", "OFFLINE", str(fx.workspace), str(fx.hidden_root)):
        assert forbidden not in serialized


def test_single_folder_grants_and_library_list_isolate_live_library(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {_PORTABLE_ID: _portable_reader()})

    allow_all, allowed_ids = resolve_production_mcp_grants(fx.workspace, fx.state, fx.allowed_root)
    assert allow_all is False
    assert allowed_ids == frozenset({_LIVE_ID})

    policy = PersonalMcpSessionPolicy(
        "single-root", allow_all_registered=allow_all, allowed_library_ids=allowed_ids,
    )
    listed = _invoke_mcp(fx, "library_list", {}, policy)
    assert listed["status"] == "OK"
    assert [item["library_id"] for item in listed["libraries"]] == [_LIVE_ID]


@pytest.mark.parametrize(
    ("operation", "args"),
    [
        ("library_status", {"library_id": _PORTABLE_ID}),
        ("library_search", {"library_id": _PORTABLE_ID, "english_query": "sunset", "top_k": 3}),
        ("library_filmstrip", {"library_id": _PORTABLE_ID, "generation": "a" * 64}),
        ("library_contact_sheet", {"library_id": _PORTABLE_ID, "generation": "a" * 64}),
    ],
)
def test_single_folder_denies_portable_operations_without_leak(tmp_path, monkeypatch, operation, args):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {_PORTABLE_ID: _portable_reader()})

    allow_all, allowed_ids = resolve_production_mcp_grants(fx.workspace, fx.state, fx.allowed_root)
    policy = PersonalMcpSessionPolicy(
        "single-root",
        allow_all_registered=allow_all,
        allowed_library_ids=allowed_ids,
        allow_frame_bytes=True,
    )
    result = _invoke_mcp(fx, operation, args, policy)
    _assert_no_portable_leak(result, fx)


def test_defense_in_depth_wildcard_policy_blocks_portable_and_hidden_aliases(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {_PORTABLE_ID: _portable_reader()})
    wildcard = PersonalMcpSessionPolicy(
        "wildcard-single-root",
        allow_all_registered=True,
        allow_frame_bytes=True,
        allow_library_management=True,
        allow_collection_read=True,
    )
    db = PersonalLibraryRegistry(fx.state / "registry")
    jobs = JobStore(fx.state / "jobs")
    try:
        view = personal_delivery.DeliveryService(
            fx.state, db, jobs, None, allowed=fx.allowed_root, desktop=False, session_policy=wildcard,
        )
        list_ctx = McpDispatchContext("library_list", {}, wildcard, FrameDisclosurePolicy(), None)
        assert portable_mcp.dispatch(view, [_LIVE_ID], list_ctx) is None
        visual_ctx = McpDispatchContext(
            "library_filmstrip",
            {"library_id": _PORTABLE_ID, "generation": "a" * 64},
            wildcard,
            FrameDisclosurePolicy(allow_frame_disclosure=True),
            None,
        )
        with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
            portable_mcp.dispatch(view, [_LIVE_ID], visual_ctx)

        folders = json.loads(fx.management_path.read_text())["folders"]
        visible = visible_folder_rules(view, wildcard, db, folders)
        assert list(visible) == ["allowed_alias"]
        assert personal_management._permitted_readers(view, wildcard) == {}
    finally:
        jobs.close()
        db.close()


def test_defense_in_depth_management_read_blocks_portable_under_allowed_root(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {_PORTABLE_ID: _portable_reader()})
    wildcard = PersonalMcpSessionPolicy(
        "wildcard-col", allow_all_registered=True, allow_collection_read=True,
    )
    db = PersonalLibraryRegistry(fx.state / "registry")
    jobs = JobStore(fx.state / "jobs")
    store = CollectionStore(fx.state / "collections.sqlite3")
    store.close()
    try:
        view = personal_delivery.DeliveryService(
            fx.state, db, jobs, None, allowed=fx.allowed_root, desktop=False, session_policy=wildcard,
        )
        captured: list[set[str]] = []

        def fake_page(collection_store, allowed_libs, request, context):
            captured.append(set(allowed_libs))
            return {"status": "OK", "collections": [], "next_cursor": None, "has_more": False, "total": 0}

        monkeypatch.setattr(personal_management, "collection_page", fake_page)
        mgmt = personal_management.Management(view, wildcard, fx.management_path)
        result = mgmt.read()
        assert result["status"] == "OK"
        assert captured == [{_LIVE_ID}]
    finally:
        jobs.close()
        db.close()


def test_single_folder_alias_filtering_via_library_folders_operation(tmp_path):
    fx = _build_scope_fixture(tmp_path)
    wildcard = PersonalMcpSessionPolicy(
        "folders-single-root", allow_all_registered=True, allow_library_management=True,
    )
    service = SimpleNamespace(
        state=fx.state,
        allowed=fx.allowed_root,
        client=None,
        is_authorized=lambda item: item.library_id == _LIVE_ID,
    )
    manager = FolderManager(service, wildcard, fx.management_path)
    result = folder_operation(manager, "library_folders")
    assert result["status"] == "OK"
    assert result["folders"] == ["allowed_alias"]
    assert "secret_alias" not in json.dumps(result)


def test_unrestricted_session_preserves_portable_and_handles_revocation(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    readers = {_PORTABLE_ID: _portable_reader()}
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: dict(readers))
    monkeypatch.setattr(portable_catalog, "open_reader", lambda *a, **kw: tmp_path)
    monkeypatch.setattr(
        portable_catalog,
        "inspect",
        lambda root: (SimpleNamespace(sha256="a" * 64), SimpleNamespace(expected_coverage=("v1",)), None),
    )

    allow_all, allowed_ids = resolve_production_mcp_grants(fx.workspace, fx.state, None)
    assert allow_all is False
    assert allowed_ids == frozenset({_LIVE_ID, _HIDDEN_ID, _PORTABLE_ID})

    policy = PersonalMcpSessionPolicy(
        "unrestricted",
        allow_all_registered=allow_all,
        allowed_library_ids=allowed_ids,
        allow_frame_bytes=True,
    )
    listed = personal_delivery._invoke_personal_mcp_operation(
        fx.state, None, None, "library_list", {}, session_policy=policy,
    )
    assert {item["library_id"] for item in listed["libraries"]} == {_LIVE_ID, _HIDDEN_ID, _PORTABLE_ID}

    status_ok = personal_delivery._invoke_personal_mcp_operation(
        fx.state, None, None, "library_status", {"library_id": _PORTABLE_ID}, session_policy=policy,
    )
    assert status_ok["status"] == "OK"
    assert status_ok["portable"] is True

    readers[_PORTABLE_ID] = _portable_reader(search=False, visual=False)
    listed_after = personal_delivery._invoke_personal_mcp_operation(
        fx.state, None, None, "library_list", {}, session_policy=policy,
    )
    assert _PORTABLE_ID not in {item["library_id"] for item in listed_after["libraries"]}
    status_denied = personal_delivery._invoke_personal_mcp_operation(
        fx.state, None, None, "library_status", {"library_id": _PORTABLE_ID}, session_policy=policy,
    )
    _assert_no_portable_leak(status_denied, fx)


def test_unrestricted_empty_grants_keeps_allow_all_registered(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {})

    allow_all, allowed_ids = resolve_production_mcp_grants(fx.workspace, fx.state, None)
    assert allow_all is True
    assert allowed_ids == frozenset()


def test_personal_delivery_main_wires_single_folder_policy(tmp_path, monkeypatch):
    fx = _build_scope_fixture(tmp_path)
    monkeypatch.setattr(portable_catalog, "listing", lambda ws: {_PORTABLE_ID: _portable_reader()})
    monkeypatch.setenv("VIP_WORKSPACE", str(fx.workspace))
    monkeypatch.setenv("VIP_RUNTIME_RELEASE_PATH", str(tmp_path / "release"))
    monkeypatch.delenv("VIP_CP05_FIXTURE", raising=False)
    monkeypatch.setattr("sys.argv", ["personal_delivery", "mcp"])
    monkeypatch.setattr(personal_delivery, "validate_release_environment", lambda *a: None)
    monkeypatch.setattr(
        personal_delivery,
        "load_production_config_and_settings",
        lambda ws: ({"allow_mcp_frame_disclosure": False}, object(), fx.allowed_root),
    )
    monkeypatch.setattr(personal_delivery, "prepare_private_state_dir", lambda ws: fx.state)
    monkeypatch.setattr(personal_delivery, "_release_moment_opener", lambda ws, rel: None)

    captured: dict[str, object] = {}

    def fake_run_surface(mode, state, config, allowed, **kwargs):
        captured["policy"] = kwargs["session_policy"]

    monkeypatch.setattr(personal_delivery, "run_surface", fake_run_surface)
    personal_delivery.main()
    policy = captured["policy"]
    assert policy.allow_all_registered is False
    assert policy.allowed_library_ids == frozenset({_LIVE_ID})
