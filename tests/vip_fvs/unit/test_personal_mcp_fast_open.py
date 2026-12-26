import asyncio
import json
import os
import threading
import time

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import personal_delivery
from vip_fvs.mcp_server import _make_server
from vip_fvs.personal_library_jobs import JobError, JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry, RegistryError


def _setup_personal_mcp_state(tmp_path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib_root = tmp_path / "clips"
    lib_root.mkdir()

    reg = PersonalLibraryRegistry(state / "registry")
    lib = reg.create("Clips", str(lib_root))
    reg.close()
    JobStore(state / "jobs").close()

    st = lib_root.lstat()
    (state / lib.library_id).write_text(json.dumps([str(lib_root), st.st_dev, st.st_ino]))
    verified_inodes = personal_delivery._verify_personal_mcp_stores(state)
    assert verified_inodes["registry"] is not None
    assert verified_inodes["jobs"] is not None
    return state, lib_root, lib, verified_inodes


def _install_mcp_open_spies(monkeypatch):
    open_calls: list[tuple[str, bool, bool]] = []
    restore_calls: list[str] = []
    real_reg = PersonalLibraryRegistry
    real_jobs = JobStore
    real_restore = personal_delivery.DeliveryService.restore

    class SpyRegistry(real_reg):
        def __init__(self, database, *, verify_integrity=True, read_only=False):
            open_calls.append(("registry", verify_integrity, read_only))
            super().__init__(database, verify_integrity=verify_integrity, read_only=read_only)

    class SpyJobStore(real_jobs):
        def __init__(self, database, *, verify_integrity=True, read_only=False):
            open_calls.append(("jobs", verify_integrity, read_only))
            super().__init__(database, verify_integrity=verify_integrity, read_only=read_only)

    def spy_restore(self, item):
        restore_calls.append(item.library_id)
        return real_restore(self, item)

    monkeypatch.setattr("vip_fvs.personal_library_registry.PersonalLibraryRegistry", SpyRegistry)
    monkeypatch.setattr(personal_delivery, "JobStore", SpyJobStore)
    monkeypatch.setattr(personal_delivery.DeliveryService, "restore", spy_restore)
    return open_calls, restore_calls, real_reg, real_jobs


def test_personal_mcp_operation_uses_fast_open_and_restores_once(monkeypatch, tmp_path):
    state, _lib_root, lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    open_calls, restore_calls, _real_reg, _real_jobs = _install_mcp_open_spies(monkeypatch)

    result = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, verified_inodes=verified_inodes,
    )
    assert result == {"status": "OK", "libraries": [{"library_id": lib.library_id, "name": "Clips"}]}
    assert open_calls == [("registry", False, True), ("jobs", False, True)]
    assert restore_calls == [lib.library_id]


def test_personal_mcp_operation_falls_back_to_full_integrity_on_inode_change(
    monkeypatch, tmp_path,
):
    state, lib_root, lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    open_calls, restore_calls, real_reg, real_jobs = _install_mcp_open_spies(monkeypatch)

    # Hold hardlinks to original inodes so the filesystem cannot recycle them during os.replace.
    os.link(state / "jobs", state / "jobs.orig_inode_hold")
    os.link(state / "registry", state / "registry.orig_inode_hold")

    # Replace jobs file with a new inode containing corrupt bytes -> falls back to verify_integrity=True.
    corrupt_jobs = state / "jobs.replacement"
    corrupt_jobs.write_bytes(b"corrupt sqlite bytes")
    os.replace(corrupt_jobs, state / "jobs")
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_status", {"library_id": lib.library_id},
            verified_inodes=verified_inodes,
        )
    assert open_calls == [("registry", False, True), ("jobs", True, True)]

    # Replace registry and jobs files with new valid inodes -> falls back to verify_integrity=True and succeeds.
    replacement_jobs = state / "jobs.valid"
    real_jobs(replacement_jobs).close()
    os.replace(replacement_jobs, state / "jobs")
    replacement_reg = state / "registry.valid"
    new_reg = real_reg(replacement_reg)
    new_lib = new_reg.create("Fresh", str(lib_root))
    new_reg.close()
    os.replace(replacement_reg, state / "registry")
    st = lib_root.lstat()
    (state / new_lib.library_id).write_text(json.dumps([str(lib_root), st.st_dev, st.st_ino]))

    open_calls.clear()
    restore_calls.clear()
    refreshed = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, verified_inodes=verified_inodes,
    )
    assert refreshed == {"status": "OK", "libraries": [{"library_id": new_lib.library_id, "name": "Fresh"}]}
    assert open_calls == [("registry", True, True), ("jobs", True, True)]
    assert restore_calls == [new_lib.library_id]


def test_personal_mcp_operation_fails_closed_when_registry_missing(tmp_path):
    state, _lib_root, _lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    (state / "registry").unlink()
    with pytest.raises(RegistryError, match="REGISTRY_INTEGRITY_FAILED"):
        personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_list", {}, verified_inodes=verified_inodes,
        )
    assert not (state / "registry").exists()


async def _run_concurrent_list_calls(server):
    client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
    server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
    async with anyio.create_task_group() as group:
        group.start_soon(
            server.run, server_receive, server_send, server.create_initialization_options(),
        )
        async with ClientSession(client_receive, client_send) as client:
            await client.initialize()
            t1 = asyncio.create_task(client.call_tool("library_list", {}))
            t2 = asyncio.create_task(client.call_tool("library_list", {}))
            loop_ticks = 0
            while not (t1.done() and t2.done()):
                loop_ticks += 1
                await asyncio.sleep(0.005)
            r1, r2 = await asyncio.gather(t1, t2)
        await client_send.aclose()
        await client_receive.aclose()
        group.cancel_scope.cancel()
    return r1, r2, loop_ticks


def test_mcp_server_offload_handlers_runs_in_worker_thread_under_discovery_lock():
    event_loop_thread = threading.get_ident()
    seen_threads: list[int] = []
    active = 0
    max_active = 0
    guard = threading.Lock()

    def slow_list():
        nonlocal active, max_active
        seen_threads.append(threading.get_ident())
        with guard:
            active += 1
            max_active = max(max_active, active)
        time.sleep(0.03)
        with guard:
            active -= 1
        return {"status": "OK", "libraries": []}

    server = _make_server({"library_list": slow_list}, offload_handlers=True)
    r1, r2, loop_ticks = asyncio.run(_run_concurrent_list_calls(server))
    assert r1.is_error is False and r2.is_error is False
    assert json.loads(r1.content[0].text) == {"status": "OK", "libraries": []}
    assert len(seen_threads) == 2
    assert all(tid != event_loop_thread for tid in seen_threads)
    assert max_active == 1
    assert loop_ticks >= 2
