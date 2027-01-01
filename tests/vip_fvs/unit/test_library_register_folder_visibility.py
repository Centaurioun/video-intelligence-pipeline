"""Synthetic unit tests for folder visibility enforcement during library_register."""
from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from vip_fvs import personal_index_control
from vip_fvs.personal_delivery import DeliveryService, PersonalMcpSessionPolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


def _write_management_config(path: Path, folders: dict[str, Path]) -> None:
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
    payload = {
        "folders": folder_entries,
        "collection_read": True,
        "collection_write": True,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    path.chmod(0o600)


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
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
        ids = {
            name: desktop.desktop("library_create", {"path": str(dirs[name])})["library_id"]
            for name in ("a", "b", "revoked")
        }
    finally:
        jobs.close()
        registry.close()
    (state / ids["revoked"]).unlink()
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


def _assert_scope_denied(mgr: personal_index_control.FolderManager, aliases: tuple[str, ...]) -> None:
    for alias in aliases:
        assert personal_index_control.folder_operation(mgr, "library_register", folder=alias) == {
            "status": "ERROR",
            "error_code": "LIBRARY_SCOPE_DENIED",
        }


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
    hidden = ("unregistered", "b", "revoked")
    with _delivery_service(fx["state"]) as service:
        mgr = personal_index_control.FolderManager(service, policy, fx["config"])
        _assert_scope_denied(mgr, hidden)
        for alias in hidden:
            fx["dirs"][alias].rmdir()
        _assert_scope_denied(mgr, hidden)
    assert desktop_calls == []
    assert pin_calls == []


def test_empty_single_root_can_register_only_its_pinned_alias(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    root, sibling = tmp_path / "root", tmp_path / "other"
    root.mkdir()
    sibling.mkdir()
    config = tmp_path / "config/management.json"
    _write_management_config(config, {"chosen": root, "other": sibling})
    calls = []
    monkeypatch.setattr(
        personal_index_control, "desktop_call",
        lambda _, op, args: calls.append((op, args)) or {"status": "OK", "library_id": "created"},
    )
    policy = PersonalMcpSessionPolicy(
        "single-root", allow_all_registered=True, allow_library_management=True,
    )
    with _delivery_service(state) as service:
        service.allowed = root
        mgr = personal_index_control.FolderManager(service, policy, config)
        _assert_scope_denied(mgr, ("other",))
        root.rename(tmp_path / "saved")
        root.mkdir()
        assert personal_index_control.folder_operation(mgr, "library_register", folder="chosen") == {
            "status": "ERROR", "error_code": "LIBRARY_OFFLINE",
        }
        assert not calls
        root.rmdir()
        (tmp_path / "saved").rename(root)
        result = personal_index_control.folder_operation(mgr, "library_register", folder="chosen")
        assert result == dict(status="OK", library_id="created", created=True,
                              requires_session_refresh=True)
        assert calls == [("library_create", {"path": str(root)})]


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
        unreg_dir = fx["dirs"]["unregistered"]
        unreg_rule = {
            "path": str(unreg_dir),
            "device": unreg_dir.stat().st_dev,
            "inode": unreg_dir.stat().st_ino,
            "register": True,
        }
        assert mgr._create_library(unreg_rule) == {
            "status": "ERROR",
            "error_code": "LIBRARY_SCOPE_DENIED",
        }
    assert desktop_calls == []
