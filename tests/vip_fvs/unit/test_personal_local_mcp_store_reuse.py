"""Unit tests for personal MCP SQLite store reuse, freshness, and fail-closed recovery."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from types import SimpleNamespace

import pytest

from vip_fvs import mcp_server, personal_delivery
from vip_fvs.personal_library_jobs import JobError, JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry, RegistryError


def _call_mcp_tool(server, name: str, arguments: dict):
    import anyio
    from mcp.client.session import ClientSession
    from mcp.shared.message import SessionMessage

    async def _run():
        c_send, s_recv = anyio.create_memory_object_stream[SessionMessage](0)
        s_send, c_recv = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as tg:
            tg.start_soon(
                server.run, s_recv, s_send, server.create_initialization_options(),
            )
            async with ClientSession(c_recv, c_send) as client:
                await client.initialize()
                result = await client.call_tool(name, arguments)
                await c_send.aclose()
                await c_recv.aclose()
            tg.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def _patch_counter(monkeypatch, spec: tuple, counts: dict[str, int], key: str) -> None:
    target, attr = spec
    orig = getattr(target, attr)

    def wrapped(self, *args, **kwargs):
        counts[key] += 1
        return orig(self, *args, **kwargs)

    monkeypatch.setattr(target, attr, wrapped)


def _install_store_spies(monkeypatch):
    counts = {"reg_init": 0, "job_validate": 0, "restore": 0}
    handler_threads: list[int] = []
    _patch_counter(monkeypatch, (PersonalLibraryRegistry, "_initialize"), counts, "reg_init")
    _patch_counter(monkeypatch, (JobStore, "_validate_existing"), counts, "job_validate")
    orig_restore = personal_delivery.DeliveryService.restore

    def spy_restore(self, item):
        counts["restore"] += 1
        handler_threads.append(threading.get_ident())
        return orig_restore(self, item)

    monkeypatch.setattr(personal_delivery.DeliveryService, "restore", spy_restore)
    return counts, handler_threads


def _start_mcp_server(monkeypatch, env):
    mcp_service = personal_delivery.DeliveryService(
        env.state, env.registry, env.jobs, None, allowed=None, desktop=False,
    )
    captured_servers = []

    async def fake_serve(server):
        captured_servers.append(server)

    monkeypatch.setattr(mcp_server, "_serve", fake_serve)
    personal_delivery._run_personal_mcp_surface(env.state, None, None, mcp_service)
    return captured_servers[0]


def _commit_external_update(env) -> str:
    ext_reg = PersonalLibraryRegistry(env.state / "registry")
    ext_jobs = JobStore(env.state / "jobs")
    try:
        ext_desktop = personal_delivery.DeliveryService(
            env.state, ext_reg, ext_jobs, None, allowed=None, desktop=True,
        )
        lib_b = ext_desktop.desktop("library_create", {"path": str(env.folder_b)})["library_id"]
        ext_jobs.create_job(env.lib_a, unit_ids=("unit-1",))
        return lib_b
    finally:
        ext_jobs.close()
        ext_reg.close()


def _invoke_mcp(env, operation: str, args: dict):
    return personal_delivery._invoke_personal_mcp_operation(
        env.state, None, None, operation, args, stores=env.stores,
    )


@pytest.fixture
def mcp_store_env(tmp_path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder_a = tmp_path / "lib_a"
    folder_b = tmp_path / "lib_b"
    folder_a.mkdir()
    folder_b.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    stores = personal_delivery._PersonalMcpStoreCache(state, registry=registry, jobs=jobs)
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, None, allowed=None, desktop=True,
        )
        lib_a = desktop.desktop("library_create", {"path": str(folder_a)})["library_id"]
        yield SimpleNamespace(
            state=state,
            folder_a=folder_a,
            folder_b=folder_b,
            registry=registry,
            jobs=jobs,
            stores=stores,
            lib_a=lib_a,
        )
    finally:
        stores.close()
        jobs.close()
        registry.close()


def test_personal_mcp_reuses_startup_stores_and_runs_off_event_loop(monkeypatch, mcp_store_env):
    loop_thread = threading.get_ident()
    server = _start_mcp_server(monkeypatch, mcp_store_env)
    counts, handler_threads = _install_store_spies(monkeypatch)

    res_list = _call_mcp_tool(server, "library_list", {})
    assert not res_list.is_error
    payload = json.loads(res_list.content[0].text)
    assert [item["library_id"] for item in payload["libraries"]] == [mcp_store_env.lib_a]
    assert counts == {"reg_init": 0, "job_validate": 0, "restore": 1}
    assert handler_threads
    assert all(tid != loop_thread for tid in handler_threads)

    res_status = _call_mcp_tool(server, "library_status", {"library_id": mcp_store_env.lib_a})
    assert not res_status.is_error
    assert json.loads(res_status.content[0].text)["state"] == "IDLE"
    assert counts == {"reg_init": 0, "job_validate": 0, "restore": 2}


def test_personal_mcp_observes_external_commits_without_reopening(monkeypatch, mcp_store_env):
    server = _start_mcp_server(monkeypatch, mcp_store_env)
    counts, _ = _install_store_spies(monkeypatch)
    lib_b = _commit_external_update(mcp_store_env)

    counts.update({"reg_init": 0, "job_validate": 0, "restore": 0})
    res_list = _call_mcp_tool(server, "library_list", {})
    assert not res_list.is_error
    ids = {item["library_id"] for item in json.loads(res_list.content[0].text)["libraries"]}
    assert ids == {mcp_store_env.lib_a, lib_b}
    assert counts == {"reg_init": 0, "job_validate": 0, "restore": 2}

    res_status = _call_mcp_tool(server, "library_status", {"library_id": mcp_store_env.lib_a})
    assert not res_status.is_error
    assert json.loads(res_status.content[0].text)["state"] == "QUEUED"
    assert counts == {"reg_init": 0, "job_validate": 0, "restore": 4}


def test_personal_mcp_registry_replacement_triggers_revalidation(
    monkeypatch, mcp_store_env, tmp_path,
):
    replacement_reg_path = tmp_path / "replacement_registry"
    rep_reg = PersonalLibraryRegistry(replacement_reg_path)
    rep_lib = rep_reg.create("Replaced", str(mcp_store_env.folder_a))
    rep_reg.close()
    os.chmod(replacement_reg_path, 0o600)

    counts, _ = _install_store_spies(monkeypatch)
    os.replace(replacement_reg_path, mcp_store_env.state / "registry")
    binding = (mcp_store_env.state / mcp_store_env.lib_a).read_bytes()
    (mcp_store_env.state / rep_lib.library_id).write_bytes(binding)

    result = _invoke_mcp(mcp_store_env, "library_list", {})
    assert result["status"] == "OK"
    assert [item["library_id"] for item in result["libraries"]] == [rep_lib.library_id]
    assert counts["reg_init"] == 1


def test_personal_mcp_corrupt_jobs_replacement_fails_closed_and_recovers(mcp_store_env, tmp_path):
    corrupt_jobs = tmp_path / "corrupt_jobs"
    corrupt_jobs.write_bytes(b"corrupt-sqlite-bytes")
    os.replace(corrupt_jobs, mcp_store_env.state / "jobs")

    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        _invoke_mcp(mcp_store_env, "library_status", {"library_id": mcp_store_env.lib_a})

    valid_jobs = tmp_path / "valid_jobs"
    JobStore(valid_jobs).close()
    os.replace(valid_jobs, mcp_store_env.state / "jobs")
    result = _invoke_mcp(mcp_store_env, "library_status", {"library_id": mcp_store_env.lib_a})
    assert result["status"] == "OK"


def test_personal_mcp_corrupt_registry_replacement_fails_closed_and_recovers(
    mcp_store_env, tmp_path,
):
    corrupt_reg = tmp_path / "corrupt_registry"
    corrupt_reg.write_bytes(b"not-a-sqlite-db")
    os.chmod(corrupt_reg, 0o600)
    os.replace(corrupt_reg, mcp_store_env.state / "registry")

    with pytest.raises(RegistryError, match="REGISTRY_INTEGRITY_FAILED"):
        _invoke_mcp(mcp_store_env, "library_list", {})

    fresh_reg = tmp_path / "fresh_registry"
    PersonalLibraryRegistry(fresh_reg).close()
    os.chmod(fresh_reg, 0o600)
    os.replace(fresh_reg, mcp_store_env.state / "registry")
    assert _invoke_mcp(mcp_store_env, "library_list", {})["status"] == "OK"


def test_personal_mcp_in_place_database_error_revalidates_and_fails_closed(
    monkeypatch, mcp_store_env,
):
    (mcp_store_env.state / "jobs").write_bytes(b"in-place-corrupt-jobs")

    def raise_db_error(*_args, **_kwargs):
        raise sqlite3.DatabaseError("database disk image is malformed")

    monkeypatch.setattr(personal_delivery, "_execute_personal_mcp_view", raise_db_error)
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        _invoke_mcp(mcp_store_env, "library_list", {})
