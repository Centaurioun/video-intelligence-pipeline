"""Synthetic unit tests separating authorization from reachability in Personal MCP handlers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest
from _personal_frame_evidence_test_helpers import (
    assert_frame_refusal_no_leak,
    setup_synthetic_frame_library,
)
from test_mcp_refusal_codes_and_schemas import _call_server_tool

from vip_fvs import mcp_server, personal_delivery, personal_management
from vip_fvs import personal_index_control as index_control
from vip_fvs.collections import CollectionStore
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


@dataclass(frozen=True)
class _FolderFixture:
    state: Path
    media: Path
    config: Path
    lib_id: str
    service: personal_delivery.DeliveryService


class _ValueErrorSubclass(ValueError):
    """Non-exact ValueError subclass used to prove exact-type matching."""


def _write_folder_config(
    config: Path, media: Path, *, register: bool = True,
) -> None:
    stat = media.lstat()
    rule = {
        "path": str(media),
        "device": stat.st_dev,
        "inode": stat.st_ino,
        "register": register,
        "index": True,
    }
    config.write_text(json.dumps({"folders": {"studio_secret": rule}}))
    config.chmod(0o600)


def _setup_folder_fixture(tmp_path: Path) -> _FolderFixture:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    media = tmp_path / "private_drive_mount"
    media.mkdir()
    config = tmp_path / "management.json"
    _write_folder_config(config, media)

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, None, allowed=media, desktop=True,
        )
        lib_id = desktop.desktop("library_create", {"path": str(media)})["library_id"]
    finally:
        jobs.close()
        registry.close()

    empty_registry = SimpleNamespace(libraries=lambda: ())
    service = personal_delivery.DeliveryService(
        state, empty_registry, None, None, allowed=media, desktop=False,
    )
    return _FolderFixture(state=state, media=media, config=config, lib_id=lib_id, service=service)


def _allow_policy(lib_id: str) -> personal_delivery.PersonalMcpSessionPolicy:
    return personal_delivery.PersonalMcpSessionPolicy(
        "fixture", allowed_library_ids=(lib_id,), allow_library_management=True,
    )


def _unrestricted_management_policy() -> personal_delivery.PersonalMcpSessionPolicy:
    return personal_delivery.PersonalMcpSessionPolicy(
        "fixture-all", allow_all_registered=True, allow_library_management=True,
    )


def _empty_policy() -> personal_delivery.PersonalMcpSessionPolicy:
    return personal_delivery.PersonalMcpSessionPolicy("fixture", allowed_library_ids=())


def _assert_no_leak(result: dict[str, object], expected_code: str, tmp_path: Path) -> None:
    assert result == {"status": "ERROR", "error_code": expected_code}
    serialized = json.dumps(result)
    for forbidden in (str(tmp_path), "private_drive_mount", "studio_secret"):
        assert forbidden not in serialized


def _folder_ops(lib_id: str) -> tuple[tuple[str, dict[str, str]], ...]:
    return (
        ("library_index", {"library_id": lib_id}),
        ("library_retry", {"library_id": lib_id}),
        ("library_register", {"folder": "studio_secret"}),
    )


def _disconnect_media(media: Path, tmp_path: Path, mode: str) -> None:
    if mode == "removed":
        media.rmdir()
        return
    media.rename(tmp_path / "former_mount")
    media.mkdir()


def _assert_folder_ops_error(
    manager: index_control.FolderManager,
    lib_id: str,
    expected_code: str,
    tmp_path: Path | None = None,
) -> None:
    for op, kwargs in _folder_ops(lib_id):
        result = index_control.folder_operation(manager, op, **kwargs)
        if tmp_path is not None:
            _assert_no_leak(result, expected_code, tmp_path)
        else:
            assert result == {"status": "ERROR", "error_code": expected_code}


def _frame_session_policy(allowed_ids: tuple[str, ...]):
    return personal_delivery.PersonalMcpSessionPolicy(
        "fixture", allowed_library_ids=allowed_ids, allow_frame_bytes=True,
    )


def _call_frame_inspect(fx, allowed_ids: tuple[str, ...]):
    frame_policy = personal_delivery.FrameDisclosurePolicy(allow_frame_disclosure=True)
    session_policy = _frame_session_policy(allowed_ids)
    server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            fx.state, None, fx.media, "library_inspect_frame", args,
            frame_policy=frame_policy, session_policy=session_policy,
        ),
    })
    return _call_server_tool(
        server, "library_inspect_frame",
        {"library_id": fx.lib_id, "source_ref": fx.occ_id},
    )


def _make_collection_hit(fx, *, generation=None, start_pts=0) -> dict[str, object]:
    return {
        "library_id": fx.lib_id,
        "generation": generation if generation is not None else fx.gen_sha,
        "occurrence_id": fx.occ_id,
        "window_fingerprint": fx.wf_early,
        "start_pts": start_pts,
        "end_pts_exclusive": 30,
        "timebase_num": 1,
        "timebase_den": 30,
        "score": 0.9,
        "rank": 1,
        "evidence_class": "MATCHED",
    }


def _collection_count(state: Path) -> int:
    with closing(CollectionStore(state / "collections.sqlite3")) as store:
        return len(store.list_collections(limit=100, offset=0))


def _run_collection_save(fx, policy, hit: dict[str, object]) -> dict[str, object]:
    service = SimpleNamespace(state=fx.state, client=None, allowed=fx.media)

    def _do_save(title: str):
        with personal_management.workspace(service, policy) as scope:
            return personal_management.save(scope, title, "barre", [hit])

    return personal_management.collection_call(_do_save, title="Practice")


def _assert_save_fails_and_rolls_back(
    fx, policy, hit: dict[str, object], expected_code: str,
) -> None:
    assert _run_collection_save(fx, policy, hit) == {
        "status": "ERROR",
        "error_code": expected_code,
    }
    assert _collection_count(fx.state) == 0


def _assert_frame_and_save_denied(
    frame_fx, allowed_ids: tuple[str, ...], tmp_path: Path,
) -> None:
    res = _call_frame_inspect(frame_fx, allowed_ids)
    assert_frame_refusal_no_leak(res, "LIBRARY_UNAUTHORIZED", tmp_path)
    _assert_save_fails_and_rolls_back(
        frame_fx,
        _frame_session_policy(allowed_ids),
        _make_collection_hit(frame_fx),
        "LIBRARY_SCOPE_DENIED",
    )


@pytest.mark.parametrize("disconnect_mode", ["removed", "inode_replaced"])
def test_disconnected_authorized_folder_ops_return_library_offline(
    tmp_path: Path, disconnect_mode: str,
) -> None:
    fx = _setup_folder_fixture(tmp_path)
    manager = index_control.FolderManager(fx.service, _allow_policy(fx.lib_id), fx.config)

    _disconnect_media(fx.media, tmp_path, disconnect_mode)
    _assert_folder_ops_error(manager, fx.lib_id, "LIBRARY_OFFLINE")


@pytest.mark.parametrize("disconnect_mode", ["removed", "inode_replaced"])
def test_unregistered_approved_offline_folder_returns_library_offline(
    tmp_path: Path, disconnect_mode: str,
) -> None:
    fx = _setup_folder_fixture(tmp_path)
    unregistered = tmp_path / "unregistered_offline"
    unregistered.mkdir()
    _write_folder_config(fx.config, unregistered)
    _disconnect_media(unregistered, tmp_path, disconnect_mode)

    service = personal_delivery.DeliveryService(
        fx.state, SimpleNamespace(libraries=lambda: ()), None, None, allowed=None, desktop=False,
    )
    restricted = index_control.FolderManager(service, _allow_policy(fx.lib_id), fx.config)
    _assert_no_leak(
        index_control.folder_operation(restricted, "library_register", folder="studio_secret"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )
    manager = index_control.FolderManager(service, _unrestricted_management_policy(), fx.config)
    _assert_no_leak(
        index_control.folder_operation(manager, "library_register", folder="studio_secret"),
        "LIBRARY_OFFLINE",
        tmp_path,
    )


def test_pinned_folder_mismatch_and_unregistered_fail_closed_cases(
    tmp_path: Path, monkeypatch,
) -> None:
    fx = _setup_folder_fixture(tmp_path)
    manager = index_control.FolderManager(fx.service, _allow_policy(fx.lib_id), fx.config)

    monkeypatch.setattr(
        index_control, "pinned_folder",
        lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("LIBRARY_OFFLINE")),
    )
    for op, kwargs in (
        ("library_index", {"library_id": fx.lib_id}),
        ("library_register", {"folder": "studio_secret"}),
    ):
        assert index_control.folder_operation(manager, op, **kwargs) == {
            "status": "ERROR",
            "error_code": "LIBRARY_OFFLINE",
        }
    monkeypatch.undo()

    _assert_no_leak(
        index_control.folder_operation(manager, "library_register", folder="unknown_alias"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )

    no_mgmt = index_control.FolderManager(fx.service, _empty_policy(), fx.config)
    _assert_no_leak(
        index_control.folder_operation(no_mgmt, "library_register", folder="studio_secret"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )

    unregistered = tmp_path / "unregistered_root"
    unregistered.mkdir()
    _write_folder_config(fx.config, unregistered, register=False)
    unreg_service = personal_delivery.DeliveryService(
        fx.state, SimpleNamespace(libraries=lambda: ()), None, None, allowed=None, desktop=False,
    )
    unreg_manager = index_control.FolderManager(
        unreg_service, _unrestricted_management_policy(), fx.config,
    )
    _assert_no_leak(
        index_control.folder_operation(unreg_manager, "library_register", folder="studio_secret"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )

    _write_folder_config(fx.config, unregistered, register=True)
    scoped_service = personal_delivery.DeliveryService(
        fx.state, SimpleNamespace(libraries=lambda: ()), None, None, allowed=fx.media, desktop=False,
    )
    scoped_manager = index_control.FolderManager(
        scoped_service, _unrestricted_management_policy(), fx.config,
    )
    _assert_no_leak(
        index_control.folder_operation(scoped_manager, "library_register", folder="studio_secret"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )

    symlink_root = tmp_path / "symlink_root"
    symlink_root.symlink_to(unregistered)
    _write_folder_config(fx.config, symlink_root, register=True)
    _assert_no_leak(
        index_control.folder_operation(unreg_manager, "library_register", folder="studio_secret"),
        "LIBRARY_SCOPE_DENIED",
        tmp_path,
    )


def test_offline_authorized_library_cancel_does_not_require_live_root(
    tmp_path: Path, monkeypatch,
) -> None:
    fx = _setup_folder_fixture(tmp_path)
    manager = index_control.FolderManager(fx.service, _allow_policy(fx.lib_id), fx.config)
    dispatched: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        index_control, "dispatch_job",
        lambda _state, op, args: dispatched.append((op, args)) or {"status": "OK", "canceled": True},
    )

    fx.media.rmdir()
    res = index_control.folder_operation(
        manager, "library_cancel", library_id=fx.lib_id, job_id="job-1",
    )
    assert res == {"status": "OK", "canceled": True}
    assert dispatched == [("library_cancel", {"library_id": fx.lib_id, "job_id": "job-1"})]


def test_offline_authorized_frame_inspection_returns_library_offline(
    tmp_path: Path, monkeypatch,
) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    fx.media.rmdir()
    res = _call_frame_inspect(fx, (fx.lib_id,))
    assert_frame_refusal_no_leak(res, "LIBRARY_OFFLINE", tmp_path)


@pytest.mark.parametrize("offline", [False, True])
def test_revoked_and_out_of_scope_libraries_fail_closed_without_disclosure(
    tmp_path: Path, monkeypatch, offline: bool,
) -> None:
    fx = _setup_folder_fixture(tmp_path)
    if offline:
        fx.media.rmdir()

    out_of_scope = index_control.FolderManager(fx.service, _empty_policy(), fx.config)
    _assert_folder_ops_error(out_of_scope, fx.lib_id, "LIBRARY_SCOPE_DENIED", tmp_path)

    (fx.state / fx.lib_id).unlink()
    revoked = index_control.FolderManager(fx.service, _allow_policy(fx.lib_id), fx.config)
    _assert_folder_ops_error(revoked, fx.lib_id, "LIBRARY_SCOPE_DENIED", tmp_path)

    frame_root = tmp_path / "frame"
    frame_root.mkdir()
    frame_fx = setup_synthetic_frame_library(frame_root, monkeypatch)
    if offline:
        frame_fx.media.rmdir()
    _assert_frame_and_save_denied(frame_fx, (), tmp_path)

    (frame_fx.state / frame_fx.lib_id).unlink()
    _assert_frame_and_save_denied(frame_fx, (frame_fx.lib_id,), tmp_path)


def test_collection_save_preserves_domain_errors_and_rolls_back(
    tmp_path: Path, monkeypatch,
) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    policy = _allow_policy(fx.lib_id)

    _assert_save_fails_and_rolls_back(
        fx, policy, _make_collection_hit(fx, generation="f" * 64), "STALE_GENERATION",
    )
    _assert_save_fails_and_rolls_back(
        fx, policy, _make_collection_hit(fx, start_pts=5), "WINDOW_TIMING_MISMATCH",
    )
    fx.media.rmdir()
    _assert_save_fails_and_rolls_back(
        fx, policy, _make_collection_hit(fx), "LIBRARY_OFFLINE",
    )


@pytest.mark.parametrize(
    "exc",
    [
        ValueError("COLLECTION_TITLE_INVALID"),
        ValueError("COLLECTION_DATABASE_CORRUPT"),
        ValueError("LIBRARY_NOT_FOUND"),
        ValueError("LIBRARY_OFFLINE", "/private/secret"),
        ValueError("COLLECTION_NOT_FOUND", "/private/secret"),
        _ValueErrorSubclass("LIBRARY_OFFLINE"),
        _ValueErrorSubclass("COLLECTION_NOT_FOUND"),
        OSError("LIBRARY_OFFLINE"),
        sqlite3.OperationalError("database is locked"),
    ],
)
def test_collection_call_keeps_non_allowlisted_errors_fail_closed(exc: Exception) -> None:
    def _raise(**_kw):
        raise exc

    assert personal_management.collection_call(_raise, title="Practice") == {
        "status": "ERROR",
        "error_code": "COLLECTION_UNAVAILABLE",
    }
    assert personal_management.collection_call(_raise, collection_id="col-1") == {
        "status": "ERROR",
        "error_code": "COLLECTION_UNAVAILABLE",
    }


def test_collection_detail_preserves_not_found_and_storage_unavailable(tmp_path: Path) -> None:
    def _raise_not_found(**_kw):
        raise ValueError("COLLECTION_NOT_FOUND")

    assert personal_management.collection_call(_raise_not_found, collection_id="col-1") == {
        "status": "ERROR",
        "error_code": "COLLECTION_NOT_FOUND",
    }
    assert personal_management.collection_call(_raise_not_found, title="Practice") == {
        "status": "ERROR",
        "error_code": "COLLECTION_UNAVAILABLE",
    }

    with closing(CollectionStore(tmp_path / "collections.sqlite3")) as store:
        created = store.create("Hidden")
        assert personal_management.collection_call(
            personal_management._collection_detail,
            store=store,
            collection_id=created.collection_id,
            allowed=set(),
        ) == {"status": "ERROR", "error_code": "COLLECTION_NOT_FOUND"}
        assert personal_management.collection_call(
            personal_management._collection_detail,
            store=store,
            collection_id="not-a-uuid",
            allowed=set(),
        ) == {"status": "ERROR", "error_code": "COLLECTION_NOT_FOUND"}


@pytest.mark.parametrize("code", ["LIBRARY_OFFLINE", "STALE_GENERATION", "WINDOW_TIMING_MISMATCH"])
def test_collection_detail_does_not_inherit_save_errors(code):
    def fail(**kwargs):
        raise ValueError(code)

    result = personal_management.collection_call(fail, collection_id="col-1")
    assert result["error_code"] == "COLLECTION_UNAVAILABLE"
