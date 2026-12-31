"""Synthetic unit and protocol tests for capability-scoped Personal MCP session policy."""
from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import Any

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import (
    mcp_server,
    personal_delivery,
    personal_index_control,
    personal_management,
)
from vip_fvs.personal_delivery import DeliveryService, PersonalMcpSessionPolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry

_PR597_TOOLS = (
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
    "collection_list",
    "collection_detail",
    "collection_save",
)

_ALL_16_PERSONAL_TOOLS = (
    "library_list",
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_filmstrip", "library_contact_sheet",
    "library_open_moment",
    "library_shortlist",
    *_PR597_TOOLS,
)

_GOVERNED_MANAGEMENT_COLLECTION_CODES = (
    "COLLECTION_ACCESS_DENIED",
    "COLLECTION_NOT_FOUND",
    "COLLECTION_NAME_IN_USE",
    "LIBRARY_BUSY",
    "LIBRARY_OFFLINE",
)


def _sample_tool_args(library_id: str) -> dict[str, dict[str, Any]]:
    return {
        "library_folders": {},
        "library_register": {"folder": "studio"},
        "library_index": {"library_id": library_id},
        "library_cancel": {"library_id": library_id, "job_id": "job-1"},
        "library_retry": {"library_id": library_id, "job_id": "job-1"},
        "collection_list": {},
        "collection_detail": {"collection_id": "col-1"},
        "collection_save": {
            "title": "Practice",
            "english_query": "barre",
            "library_ids": [library_id],
            "reviewed_refs": ["a" * 32],
        },
        "library_shortlist": {
            "library_ids": [library_id],
            "english_query": "barre",
        },
    }


def _run_client_session(server: Any, action: Any) -> Any:
    async def _run() -> Any:
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                result = await action(client)
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def _call_tool(server: Any, name: str, arguments: dict[str, Any] | None = None) -> Any:
    return _run_client_session(server, lambda client: client.call_tool(name, arguments))


def _list_tool_names(server: Any) -> list[str]:
    listed = _run_client_session(server, lambda client: client.list_tools())
    return [tool.name for tool in listed.tools]


def _make_recording_handler(called: list[str], name: str) -> Any:
    def _handler(**_kw: Any) -> dict[str, str]:
        called.append(name)
        return {"status": "OK"}

    return _handler


def _assert_unauthorized_targets(
    policy: PersonalMcpSessionPolicy,
    cases: tuple[tuple[str, dict[str, Any]], ...],
) -> None:
    called: list[str] = []
    handlers = {name: _make_recording_handler(called, name) for name, _args in cases}
    server = mcp_server._make_server(handlers, session_policy=policy)
    for name, args in cases:
        _assert_tool_error(server, name, args, "LIBRARY_UNAUTHORIZED")
    assert called == []


def _assert_tool_error(
    server: Any,
    name: str,
    args: dict[str, Any],
    code: str,
) -> None:
    res = _call_tool(server, name, args)
    assert res.is_error is True
    assert json.loads(res.content[0].text) == {"status": "ERROR", "error_code": code}


def _write_management_config(
    path: Path,
    folders: dict[str, Path],
    extra: dict[str, Any] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    folder_entries = {
        alias: {
            "path": str(folder),
            "device": folder.stat().st_dev,
            "inode": folder.stat().st_ino,
            "register": True,
            "index": True,
        }
        for alias, folder in folders.items()
    }
    payload: dict[str, Any] = {
        "folders": folder_entries,
        "collection_read": True,
        "collection_write": True,
    }
    if extra:
        payload.update(extra)
    path.write_text(json.dumps(payload), encoding="utf-8")
    path.chmod(0o600)


def _capture_surface_server(
    service: DeliveryService,
    policy: PersonalMcpSessionPolicy,
    monkeypatch: pytest.MonkeyPatch,
) -> Any:
    captured: list[Any] = []

    async def _fake_serve(server: Any) -> None:
        captured.append(server)

    monkeypatch.setattr(mcp_server, "_serve", _fake_serve)
    personal_delivery._run_personal_mcp_surface(service, session_policy=policy)
    return captured[0]


def _create_libraries(state: Path, dirs: dict[str, Path], names: tuple[str, ...]) -> dict[str, str]:
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
        return {
            name: desktop.desktop("library_create", {"path": str(dirs[name])})["library_id"]
            for name in names
        }
    finally:
        jobs.close()
        registry.close()


def _setup_workspace(tmp_path: Path) -> dict[str, Any]:
    workspace = tmp_path / "workspace"
    state = workspace / "personal"
    state.mkdir(parents=True, mode=0o700)
    dirs = {
        "a": tmp_path / "studio_a",
        "b": tmp_path / "studio_b",
        "revoked": tmp_path / "studio_revoked",
        "unregistered": tmp_path / "studio_unregistered",
    }
    for folder in dirs.values():
        folder.mkdir()
    ids = _create_libraries(state, dirs, ("a", "b", "revoked"))
    (state / ids["revoked"]).unlink()
    config = workspace / "config" / "management.json"
    _write_management_config(config, dirs)
    return {"state": state, "config": config, "dirs": dirs, "ids": ids}


def _setup_paged_folder_workspace(tmp_path: Path) -> dict[str, Any]:
    workspace = tmp_path / "paged_workspace"
    state = workspace / "personal"
    state.mkdir(parents=True, mode=0o700)
    names = (
        "alpha_ok",
        "beta_other_lib",
        "delta_ok",
        "epsilon_unregistered",
        "gamma_revoked",
        "zeta_ok",
    )
    dirs = {name: tmp_path / name for name in names}
    for folder in dirs.values():
        folder.mkdir()
    registered = ("alpha_ok", "beta_other_lib", "delta_ok", "gamma_revoked", "zeta_ok")
    ids = _create_libraries(state, dirs, registered)
    (state / ids["gamma_revoked"]).unlink()
    config = workspace / "config" / "management.json"
    _write_management_config(config, dirs)
    return {"state": state, "config": config, "dirs": dirs, "ids": ids}


@contextmanager
def _delivery_service(state: Path) -> Iterator[DeliveryService]:
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        yield DeliveryService(state, registry, jobs, client=object(), allowed=None, desktop=False)
    finally:
        jobs.close()
        registry.close()


def test_capability_flags_default_false_immutable_and_strict_bool() -> None:
    policy = PersonalMcpSessionPolicy(session_id="sess-default")
    assert policy.allow_library_management is False
    assert policy.allow_collection_read is False
    assert policy.allow_collection_write is False
    assert policy.has_any_management_capability() is False

    with pytest.raises(FrozenInstanceError):
        policy.allow_library_management = True  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        policy.allow_collection_read = True  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        policy.allow_collection_write = True  # type: ignore[misc]

    bad_kwargs = (
        {"allow_library_management": 1},
        {"allow_collection_read": "true"},
        {"allow_collection_write": None},
    )
    for kwargs in bad_kwargs:
        with pytest.raises(ValueError, match="PERSONAL_MCP_SESSION_POLICY_INVALID"):
            PersonalMcpSessionPolicy(session_id="sess-bad", **kwargs)  # type: ignore[arg-type]


def test_all_16_personal_tools_are_registered() -> None:
    assert set(_ALL_16_PERSONAL_TOOLS).issubset(mcp_server._PERSONAL_LIBRARY_TOOLS)
    assert len(mcp_server._PERSONAL_LIBRARY_TOOLS) == 16


def test_restricted_policy_denies_all_pr597_tools_and_attaches_none(tmp_path: Path) -> None:
    fixture = _setup_workspace(tmp_path)
    lib_a = fixture["ids"]["a"]
    policy = PersonalMcpSessionPolicy(
        session_id="sess-restricted",
        allowed_library_ids=frozenset({lib_a}),
    )

    called: list[str] = []
    handlers = {
        name: _make_recording_handler(called, name)
        for name in _PR597_TOOLS
    }
    server = mcp_server._make_server(handlers, session_policy=policy)
    args_by_tool = _sample_tool_args(lib_a)
    for tool_name in _PR597_TOOLS:
        res = _call_tool(server, tool_name, args_by_tool[tool_name])
        assert res.is_error is True
        payload = json.loads(res.content[0].text)
        assert payload["status"] == "ERROR"
        assert "candidates" not in payload
    assert called == []

    with _delivery_service(fixture["state"]) as service:
        attached = {"library_search": lambda **kw: {"status": "OK", "hits": []}}
        personal_management.attach_management(attached, service, policy, fixture["config"])
        assert set(attached) == {"library_search"}


def test_multi_library_targets_fail_closed_with_library_unauthorized() -> None:
    lib_allowed = LibraryId.new().value
    lib_denied = LibraryId.new().value
    policy = PersonalMcpSessionPolicy(
        session_id="sess-multi",
        allowed_library_ids=frozenset({lib_allowed}),
        allow_collection_write=True,
    )
    cases = (
        ("library_shortlist", {"library_ids": [lib_allowed, lib_denied], "english_query": "sunset"}),
        (
            "collection_save",
            {
                "title": "Evening",
                "english_query": "sunset",
                "library_ids": [lib_allowed, lib_denied],
                "reviewed_refs": ["a" * 32],
            },
        ),
    )
    _assert_unauthorized_targets(policy, cases)


def test_single_library_management_targets_enforce_allowed_library_ids() -> None:
    lib_allowed = LibraryId.new().value
    lib_denied = LibraryId.new().value
    policy = PersonalMcpSessionPolicy(
        session_id="sess-mgmt",
        allowed_library_ids=frozenset({lib_allowed}),
        allow_library_management=True,
    )
    cases = (
        ("library_index", {"library_id": lib_denied}),
        ("library_cancel", {"library_id": lib_denied, "job_id": "job-1"}),
        ("library_retry", {"library_id": lib_denied, "job_id": "job-1"}),
    )
    _assert_unauthorized_targets(policy, cases)


def test_granular_collection_read_isolation_in_attach_and_surface(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _setup_workspace(tmp_path)
    lib_a = fixture["ids"]["a"]
    policy = PersonalMcpSessionPolicy(
        session_id="sess-col-read",
        allowed_library_ids=frozenset({lib_a}),
        allow_collection_read=True,
        allow_library_management=False,
        allow_collection_write=False,
    )
    forbidden = frozenset(_PR597_TOOLS) - {"collection_list", "collection_detail"}
    with _delivery_service(fixture["state"]) as service:
        attached = {"library_search": lambda **kw: {"status": "OK", "hits": []}}
        personal_management.attach_management(attached, service, policy, fixture["config"])
        assert {"collection_list", "collection_detail"}.issubset(attached)
        assert not (set(attached) & forbidden)

        server = _capture_surface_server(service, policy, monkeypatch)
        tool_names = set(_list_tool_names(server))
        assert {"collection_list", "collection_detail"}.issubset(tool_names)
        assert not (tool_names & forbidden)


def test_trusted_local_config_compatibility_exposes_configured_tools_in_tools_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _setup_workspace(tmp_path)
    _write_management_config(
        fixture["config"],
        fixture["dirs"],
        extra={
            "session_capabilities": {
                "allow_library_management": True,
                "allow_collection_read": True,
                "allow_collection_write": True,
            },
        },
    )
    launcher_policy = PersonalMcpSessionPolicy(
        session_id="codex-local-1",
        allowed_library_ids=frozenset({fixture["ids"]["a"]}),
        allow_frame_bytes=True,
        allow_relative_path=False,
    )
    with _delivery_service(fixture["state"]) as service:
        server = _capture_surface_server(service, launcher_policy, monkeypatch)
        tool_names = set(_list_tool_names(server))
        assert set(_PR597_TOOLS).issubset(tool_names)
        folders_res = _call_tool(server, "library_folders", {})
        assert folders_res.is_error is False
        assert json.loads(folders_res.content[0].text) == {
            "status": "OK",
            "folders": ["a"],
            "next_cursor": None,
            "has_more": False,
            "total": 1,
        }
        _assert_tool_error(
            server, "library_index", {"library_id": fixture["ids"]["b"]}, "LIBRARY_UNAUTHORIZED",
        )


def test_restricted_sessions_remain_fail_closed_in_tools_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _setup_workspace(tmp_path)
    lib_a = fixture["ids"]["a"]
    pr597_set = frozenset(_PR597_TOOLS)
    base_policy = PersonalMcpSessionPolicy(
        session_id="sess-restricted",
        allowed_library_ids=frozenset({lib_a}),
    )
    with _delivery_service(fixture["state"]) as service:
        assert not (set(_list_tool_names(_capture_surface_server(service, base_policy, monkeypatch))) & pr597_set)

        _write_management_config(
            fixture["config"],
            fixture["dirs"],
            extra={
                "session_capabilities": {
                    "allow_library_management": True,
                    "allow_collection_read": True,
                    "allow_collection_write": True,
                },
            },
        )
        cloud_policy = PersonalMcpSessionPolicy(
            session_id="sess-cloud",
            client_tier="CLOUD",
            allowed_library_ids=frozenset({lib_a}),
        )
        empty_policy = PersonalMcpSessionPolicy(session_id="sess-empty")
        for denied_policy in (cloud_policy, empty_policy):
            names = set(_list_tool_names(_capture_surface_server(service, denied_policy, monkeypatch)))
            assert not (names & pr597_set)

        fixture["config"].chmod(0o644)
        insecure_names = set(_list_tool_names(_capture_surface_server(service, base_policy, monkeypatch)))
        assert not (insecure_names & pr597_set)


def test_trusted_local_config_never_creates_implicit_grants(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _setup_workspace(tmp_path)
    _write_management_config(
        fixture["config"],
        fixture["dirs"],
        extra={
            "collection_read": True,
            "collection_write": False,
            "session_capabilities": {
                "allow_library_management": "true",
                "allow_collection_read": True,
                "allow_collection_write": True,
            },
        },
    )
    launcher_policy = PersonalMcpSessionPolicy(
        session_id="codex-partial",
        allowed_library_ids=frozenset({fixture["ids"]["a"]}),
    )
    forbidden = frozenset(_PR597_TOOLS) - {"collection_list", "collection_detail"}
    with _delivery_service(fixture["state"]) as service:
        tool_names = set(_list_tool_names(_capture_surface_server(service, launcher_policy, monkeypatch)))
        assert {"collection_list", "collection_detail"}.issubset(tool_names)
        assert not (tool_names & forbidden)


def test_library_folders_filters_aliases_for_scoped_sessions(tmp_path: Path) -> None:
    fixture = _setup_workspace(tmp_path)
    lib_a = fixture["ids"]["a"]
    lib_revoked = fixture["ids"]["revoked"]
    with _delivery_service(fixture["state"]) as service:
        scoped_policy = PersonalMcpSessionPolicy(
            session_id="sess-scoped-folders",
            allowed_library_ids=frozenset({lib_a, lib_revoked}),
            allow_all_registered=False,
            allow_library_management=True,
        )
        scoped_mgr = personal_index_control.FolderManager(service, scoped_policy, fixture["config"])
        scoped_res = personal_index_control.folder_operation(scoped_mgr, "library_folders")
        assert scoped_res == {
            "status": "OK",
            "folders": ["a"],
            "next_cursor": None,
            "has_more": False,
            "total": 1,
        }

        all_policy = PersonalMcpSessionPolicy(
            session_id="sess-all-folders",
            allow_all_registered=True,
            allow_library_management=True,
        )
        all_mgr = personal_index_control.FolderManager(service, all_policy, fixture["config"])
        all_res = personal_index_control.folder_operation(all_mgr, "library_folders")
        assert all_res == {
            "status": "OK",
            "folders": ["a", "b", "revoked", "unregistered"],
            "next_cursor": None,
            "has_more": False,
            "total": 4,
        }


def test_library_folders_filters_forbidden_folders_before_pagination_across_pages(
    tmp_path: Path,
) -> None:
    fx = _setup_paged_folder_workspace(tmp_path)
    ids = fx["ids"]
    policy = PersonalMcpSessionPolicy(
        session_id="sess-paged-folders",
        allowed_library_ids=frozenset({ids["alpha_ok"], ids["delta_ok"], ids["gamma_revoked"], ids["zeta_ok"]}),
        allow_all_registered=False,
        allow_library_management=True,
    )
    with _delivery_service(fx["state"]) as service:
        mgr = personal_index_control.FolderManager(service, policy, fx["config"])
        page1 = personal_index_control.folder_operation(mgr, "library_folders", limit=2)
        assert page1["status"] == "OK"
        assert page1["folders"] == ["alpha_ok", "delta_ok"]
        assert page1["total"] == 3
        assert page1["has_more"] is True
        cursor = page1["next_cursor"]
        assert isinstance(cursor, str) and cursor

        extra_forbidden = tmp_path / "aaa_hidden_unregistered"
        extra_forbidden.mkdir()
        updated_dirs = dict(fx["dirs"], aaa_hidden_unregistered=extra_forbidden)
        _write_management_config(fx["config"], updated_dirs)

        page2 = personal_index_control.folder_operation(mgr, "library_folders", limit=2, cursor=cursor)
        assert page2 == {
            "status": "OK",
            "folders": ["zeta_ok"],
            "next_cursor": None,
            "has_more": False,
            "total": 3,
        }

        (fx["state"] / ids["zeta_ok"]).unlink()
        stale = personal_index_control.folder_operation(mgr, "library_folders", limit=2, cursor=cursor)
        assert stale == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_STALE"}


def _assert_folder_ops_error(
    mgr: Any,
    ops: tuple[tuple[str, dict[str, Any]], ...],
    expected_code: str,
) -> None:
    for op, kw in ops:
        assert personal_index_control.folder_operation(mgr, op, **kw) == {
            "status": "ERROR",
            "error_code": expected_code,
        }


def test_offline_vs_denied_under_capability_scoped_session_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _setup_workspace(tmp_path)
    lib_a, lib_b, lib_revoked = fx["ids"]["a"], fx["ids"]["b"], fx["ids"]["revoked"]
    for key in ("a", "b", "revoked"):
        fx["dirs"][key].rmdir()

    auth_ops = (
        ("library_index", {"library_id": lib_a}),
        ("library_retry", {"library_id": lib_a}),
        ("library_register", {"folder": "a"}),
    )
    denied_ops = (
        ("library_index", {"library_id": lib_b}),
        ("library_index", {"library_id": lib_revoked}),
        ("library_register", {"folder": "b"}),
        ("library_register", {"folder": "revoked"}),
    )
    with _delivery_service(fx["state"]) as service:
        mgmt_policy = PersonalMcpSessionPolicy(
            session_id="sess-offline-ok",
            allowed_library_ids=frozenset({lib_a, lib_revoked}),
            allow_library_management=True,
        )
        mgmt_mgr = personal_index_control.FolderManager(service, mgmt_policy, fx["config"])
        _assert_folder_ops_error(mgmt_mgr, auth_ops, "LIBRARY_OFFLINE")
        monkeypatch.setattr(
            personal_index_control, "dispatch_job",
            lambda _state, op, args: {"status": "OK", "op": op, "args": args},
        )
        cancel_res = personal_index_control.folder_operation(
            mgmt_mgr, "library_cancel", library_id=lib_a, job_id="job-1",
        )
        assert cancel_res["status"] == "OK"
        _assert_folder_ops_error(mgmt_mgr, denied_ops, "LIBRARY_SCOPE_DENIED")

        no_mgmt_policy = PersonalMcpSessionPolicy(
            session_id="sess-no-mgmt",
            allowed_library_ids=frozenset({lib_a}),
            allow_library_management=False,
        )
        no_mgmt_mgr = personal_index_control.FolderManager(service, no_mgmt_policy, fx["config"])
        _assert_folder_ops_error(no_mgmt_mgr, auth_ops, "LIBRARY_SCOPE_DENIED")


def test_library_register_denies_hidden_unregistered_alias_mounted_and_unmounted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _setup_workspace(tmp_path)
    desktop_calls: list[tuple[str, dict[str, Any]]] = []
    pin_calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        personal_index_control, "desktop_call",
        lambda _state, op, args: desktop_calls.append((op, args)) or {"status": "OK", "library_id": "unexpected"},
    )
    monkeypatch.setattr(
        personal_index_control, "pinned_folder",
        lambda rule, _state, _allowed: pin_calls.append(rule) or Path(rule["path"]),
    )
    policy = PersonalMcpSessionPolicy(
        session_id="sess-restricted-register",
        allowed_library_ids=frozenset({fx["ids"]["a"], fx["ids"]["revoked"]}),
        allow_all_registered=False,
        allow_library_management=True,
    )
    with _delivery_service(fx["state"]) as service:
        mgr = personal_index_control.FolderManager(service, policy, fx["config"])
        for alias in ("unregistered", "b", "revoked"):
            assert personal_index_control.folder_operation(mgr, "library_register", folder=alias) == {
                "status": "ERROR",
                "error_code": "LIBRARY_SCOPE_DENIED",
            }
        for alias in ("unregistered", "b", "revoked"):
            fx["dirs"][alias].rmdir()
            assert personal_index_control.folder_operation(mgr, "library_register", folder=alias) == {
                "status": "ERROR",
                "error_code": "LIBRARY_SCOPE_DENIED",
            }
    assert desktop_calls == []
    assert pin_calls == []


def test_library_register_authorized_and_unrestricted_sessions_preserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _setup_workspace(tmp_path)
    lib_a = fx["ids"]["a"]
    desktop_calls: list[tuple[str, dict[str, Any]]] = []

    def _fake_desktop_call(_state: Path, op: str, args: dict[str, Any]) -> dict[str, Any]:
        desktop_calls.append((op, args))
        return {"status": "OK", "library_id": "lib-created-1"}

    monkeypatch.setattr(personal_index_control, "desktop_call", _fake_desktop_call)
    scoped_policy = PersonalMcpSessionPolicy(
        session_id="sess-scoped-ok",
        allowed_library_ids=frozenset({lib_a}),
        allow_all_registered=False,
        allow_library_management=True,
    )
    all_policy = PersonalMcpSessionPolicy(
        session_id="sess-all-ok",
        allow_all_registered=True,
        allow_library_management=True,
    )
    with _delivery_service(fx["state"]) as service:
        scoped_mgr = personal_index_control.FolderManager(service, scoped_policy, fx["config"])
        assert personal_index_control.folder_operation(scoped_mgr, "library_register", folder="a") == {
            "status": "OK",
            "library_id": lib_a,
            "created": False,
        }
        fx["dirs"]["a"].rmdir()
        assert personal_index_control.folder_operation(scoped_mgr, "library_register", folder="a") == {
            "status": "ERROR",
            "error_code": "LIBRARY_OFFLINE",
        }
        assert desktop_calls == []

        all_mgr = personal_index_control.FolderManager(service, all_policy, fx["config"])
        created = personal_index_control.folder_operation(all_mgr, "library_register", folder="unregistered")
        assert created == {
            "status": "OK",
            "library_id": "lib-created-1",
            "created": True,
            "requires_session_refresh": True,
        }
        assert desktop_calls == [("library_create", {"path": str(fx["dirs"]["unregistered"])})]


def test_folder_manager_direct_manage_and_create_library_guards(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fx = _setup_workspace(tmp_path)
    desktop_calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(
        personal_index_control, "desktop_call",
        lambda _state, op, args: desktop_calls.append((op, args)) or {"status": "OK", "library_id": "unexpected"},
    )
    scoped_policy = PersonalMcpSessionPolicy(
        session_id="sess-direct-guard",
        allowed_library_ids=frozenset({fx["ids"]["a"]}),
        allow_all_registered=False,
        allow_library_management=True,
    )
    with _delivery_service(fx["state"]) as service:
        mgr = personal_index_control.FolderManager(service, scoped_policy, fx["config"])
        registry = PersonalLibraryRegistry(fx["state"] / "registry")
        try:
            for args in ({"folder": "unregistered"}, {"folder": "missing_alias"}, {}):
                assert mgr.manage(registry, "library_register", args) == {
                    "status": "ERROR",
                    "error_code": "LIBRARY_SCOPE_DENIED",
                }
        finally:
            registry.close()
        unreg_rule = {
            "path": str(fx["dirs"]["unregistered"]),
            "device": fx["dirs"]["unregistered"].stat().st_dev,
            "inode": fx["dirs"]["unregistered"].stat().st_ino,
            "register": True,
        }
        assert mgr._create_library(unreg_rule) == {
            "status": "ERROR",
            "error_code": "LIBRARY_SCOPE_DENIED",
        }
    assert desktop_calls == []


@pytest.mark.parametrize("tool_name", _ALL_16_PERSONAL_TOOLS)
def test_all_16_personal_tools_omit_candidates_in_unexpected_errors(tool_name: str) -> None:
    payload = mcp_server._unexpected_error_payload(tool_name)
    assert payload["status"] == "ERROR"
    assert payload["error_code"] == "DISCOVERY_FAILED"
    assert "candidates" not in payload
    if tool_name in _PR597_TOOLS:
        assert payload == {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}


@pytest.mark.parametrize("tool_name", _PR597_TOOLS)
@pytest.mark.parametrize("code", _GOVERNED_MANAGEMENT_COLLECTION_CODES)
def test_pr597_governed_refusal_codes_project_cleanly(tool_name: str, code: str) -> None:
    projected = mcp_server._project_public_refusal_code(ValueError(code), tool_name=tool_name)
    assert projected == code
    content, is_error = mcp_server._invoke_handler(
        lambda **_kw: (_ for _ in ()).throw(ValueError(code)),
        {},
        tool_name=tool_name,
    )
    assert is_error is True
    assert json.loads(content[0].text) == {"status": "ERROR", "error_code": code}
