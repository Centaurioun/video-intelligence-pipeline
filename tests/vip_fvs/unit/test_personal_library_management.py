import json
from types import SimpleNamespace

import pytest

from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_library_jobs import JobStore


@pytest.fixture
def management(tmp_path):
    from vip_fvs.personal_library_management import LibraryManagement
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    other = tmp_path / "relinked"
    other.mkdir()
    try:
        yield LibraryManagement(registry, jobs, tmp_path / "index", (folder, other)), folder
    finally:
        registry.close()
        jobs.close()


def test_desktop_scope_relink_progress_cancel_and_retry(management):
    from vip_fvs.bridge import BridgeServer
    service, folder = management
    assert "library_create" not in BridgeServer(object()).operations
    bridge = BridgeServer(object(), library_management=service)
    def call(op, **args):
        request = dict(protocol_version=1, request_id="test", operation="library_" + op, arguments=args)
        return json.loads(bridge.handle_line(json.dumps(request).encode()))
    assert call("create", path=str(folder.parent))["status"] == "ERROR"
    library = call("create", path=str(folder))["result"]
    key = library["library_id"]
    assert str(folder) not in json.dumps(call("list"))
    assert call("list")["result"]["libraries"] == [dict(library_id=key, name="generated")]
    assert call("status", library_id=key)["result"]["coverage"] == "UNPUBLISHED"
    job = service.jobs.create_job(key, unit_ids=("u",))
    assert call("status", library_id=key)["result"]["job_id"] == job.job_id
    args = dict(library_id=key, job_id=job.job_id)
    assert call("cancel", **args)["result"]["state"] == "CANCELLED"
    assert call("retry", **args)["status"] == "ERROR"
    folder.rename(folder.parent / "offline")
    assert call("status", library_id=key)["result"]["availability"] == "OFFLINE"
    assert call("relink", library_id=key, path=str(folder.parent / "relinked"))["status"] == "OK"
    assert call("status", library_id=key)["result"]["availability"] == "AVAILABLE"
    bridge.close()


def test_mcp_scope_and_closed_schema(management):
    from vip_fvs import mcp_server
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    handlers = service.mcp_handlers(frozenset({key}))
    assert {t.name for t in mcp_server._enabled_tool_specs(handlers)} == {
        "library_list", "library_status", "library_search"}
    assert not mcp_server._valid_arguments("library_status", {"library_id": key, "path": str(folder)})
    assert not mcp_server._valid_arguments("library_search", {"library_id": key, "query": "x", "top_k": True})
    assert handlers["library_status"](library_id=key)["coverage"] == "UNPUBLISHED"
    assert service.mcp_handlers(frozenset())["library_list"]()["libraries"] == []
    with pytest.raises(ValueError):
        service.mcp_handlers(frozenset())["library_status"](library_id=key)
    with pytest.raises((TypeError, ValueError)):
        handlers["library_list"](path=str(folder))


def test_library_catalog_reconcile_and_error_code_preservation(management):
    from vip_fvs.bridge import BridgeServer

    service, folder = management
    bridge = BridgeServer(object(), library_management=service)

    def call(op, **args):
        request = dict(protocol_version=1, request_id="test", operation="library_" + op, arguments=args)
        return json.loads(bridge.handle_line(json.dumps(request).encode()))

    key = call("create", path=str(folder))["result"]["library_id"]
    cat = call("catalog", library_id=key, limit=10, offset=0)
    assert cat["status"] == "OK"
    assert cat["result"]["items"] == []
    assert cat["result"]["total"] == 0
    assert cat["result"]["offset"] == 0
    assert cat["result"]["generation"] is None

    missing_generation = call("samples", library_id=key, generation="not-published",
                              occurrence_id="occ-1", source_revision_id="rev-1")
    assert missing_generation["status"] == "ERROR"
    assert missing_generation["error_code"] == "LIBRARY_GENERATION_UNAVAILABLE"
    oversized = call("samples", library_id=key, generation="x",
                     occurrence_id="occ-1", source_revision_id="rev-1", limit=33)
    assert oversized["status"] == "ERROR"
    assert oversized["error_code"] == "BRIDGE_ARGUMENTS_INVALID"

    job = service.jobs.create_job(key, unit_ids=("u",))
    denied = call("reconcile", library_id=key, job_id="wrong-job-id")
    assert denied["status"] == "ERROR"
    assert denied["error_code"] == "LIBRARY_RECONCILE_DENIED"

    ok = call("reconcile", library_id=key, job_id=job.job_id)
    assert ok["status"] == "OK"
    assert ok["result"]["job_id"] == job.job_id
    assert ok["result"]["state"] == job.state
    bridge.close()


def test_library_catalog_binds_published_generation(management, monkeypatch):
    import vip_fvs.personal_library_management as management_module

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    generation = "a" * 64
    manifest = SimpleNamespace(sha256=generation, included_occurrence_ids=())
    inventory = SimpleNamespace(entries=())
    monkeypatch.setattr(management_module, "completed_generation_with_inventory",
                        lambda *_args: (manifest, object(), inventory))

    catalog = service.desktop("library_catalog", {"library_id": key, "limit": 10, "offset": 0})

    assert catalog["generation"] == generation


def test_library_search_omitted_top_k_defaults_to_ten(management, monkeypatch):
    from vip_fvs import mcp_server
    import vip_fvs.personal_library_management as management_module

    service, folder = management
    service.client = object()
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    captured = {}

    def fake_search(index, library_id, jobs, client, query, *, top_k):
        captured["library_id"] = library_id
        captured["query"] = query
        captured["top_k"] = top_k
        return {"hits": []}

    monkeypatch.setattr(management_module, "search", fake_search)

    assert mcp_server._valid_arguments("library_search", {"library_id": key, "query": "dance"}) is True
    handlers = service.mcp_handlers(frozenset({key}))
    result = handlers["library_search"](library_id=key, query="dance")
    assert result == {"status": "OK", "hits": []}
    assert captured == {"library_id": key, "query": "dance", "top_k": 10}


def test_library_reconcile_fails_closed_without_authenticated_reconcile_callback(management):
    from vip_fvs.personal_library_jobs import JobError, reconcile_interrupted_job

    service, folder = management
    assert service._reconcile is None
    assert not hasattr(service, "_default_reconcile_job")
    enqueued = []
    service.enqueue = lambda lib: enqueued.append(lib.library_id) or service.jobs.create_job(
        lib.library_id, unit_ids=("u-retry",)
    )
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    job = service.jobs.create_job(key, unit_ids=("u-1", "u-2"))
    service.jobs.transition(job.job_id, "RUNNING", execution_id="exec-mgmt-unauth")
    service.jobs.checkpoint(job.job_id, "u-1", artifact_ref="art-1")
    reconcile_interrupted_job(service.jobs, job.job_id, owner=None)
    assert service.jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"

    with pytest.raises(ValueError, match="LIBRARY_RECONCILE_DENIED"):
        service.desktop("library_reconcile", {"library_id": key, "job_id": job.job_id})
    with pytest.raises(ValueError, match="LIBRARY_RECONCILE_DENIED"):
        service.desktop("library_reconcile", {
            "library_id": key, "job_id": job.job_id, "execution_id": "exec-mgmt-unauth",
        })

    assert service.jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"
    assert service.jobs.checkpoint_refs(job.job_id) == {"u-1": "art-1"}
    with pytest.raises(JobError, match="JOB_EXECUTION_UNRESOLVED"):
        service.desktop("library_retry", {"library_id": key, "job_id": job.job_id})
    assert enqueued == []


def test_library_reconcile_transitions_interrupted_uncertain_to_failed_and_unblocks_retry(
    tmp_path,
):
    from persistent_local_index.storage import WriterLock
    from vip_fvs.personal_library_jobs import (
        ExecutionObservation, JobError, reconcile_interrupted_job,
    )
    from vip_fvs.personal_library_management import LibraryManagement

    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    state_dir = tmp_path / "state"
    state_dir.mkdir()
    try:
        enqueued = []

        def authenticated_reconcile(library_id: str, job_id: str, execution_id: str):
            with WriterLock(state_dir / "preparation.lock"):
                lifetime = f"reconcile:{execution_id}"

                class _AuthenticatedOwner:
                    def inspect(self, jid: str, eid: str) -> ExecutionObservation:
                        matched = (jid == job_id and eid == execution_id)
                        return ExecutionObservation(
                            authority_confirmed=matched,
                            job_id=jid,
                            execution_id=eid,
                            running=False,
                            controller_lifetime=lifetime if matched else None,
                        )

                return jobs.reconcile_interrupted(
                    job_id,
                    _AuthenticatedOwner(),
                    library_id=library_id,
                    execution_id=execution_id,
                    controller_lifetime=lifetime,
                    lock_free_confirmed=True,
                    preparation_lock_free=True,
                )

        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,),
            enqueue=lambda lib: enqueued.append(lib.library_id) or jobs.create_job(
                lib.library_id, unit_ids=("u-retry",)
            ),
            reconcile=authenticated_reconcile,
        )
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        job = jobs.create_job(key, unit_ids=("u-1", "u-2"))
        jobs.transition(job.job_id, "RUNNING", execution_id="exec-mgmt-1")
        jobs.checkpoint(job.job_id, "u-1", artifact_ref="art-1")
        reconcile_interrupted_job(jobs, job.job_id, owner=None)
        assert jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"

        with pytest.raises(JobError, match="JOB_EXECUTION_UNRESOLVED"):
            service.desktop("library_retry", {"library_id": key, "job_id": job.job_id})

        with pytest.raises(ValueError, match="LIBRARY_RECONCILE_DENIED"):
            service.desktop("library_reconcile", {
                "library_id": key, "job_id": job.job_id, "execution_id": "wrong-exec",
            })

        reconciled = service.desktop("library_reconcile", {"library_id": key, "job_id": job.job_id})
        assert reconciled == {
            "status": "OK",
            "library_id": key,
            "job_id": job.job_id,
            "state": "FAILED",
        }
        assert jobs.checkpoint_refs(job.job_id) == {"u-1": "art-1"}

        retried = service.desktop("library_retry", {"library_id": key, "job_id": job.job_id})
        assert retried["status"] == "OK"
        assert retried["state"] == "QUEUED"
        assert enqueued == [key]
    finally:
        registry.close()
        jobs.close()


def test_library_status_masks_pre_unit_totals_and_emits_error_code_for_desktop_and_mcp(management):
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    mcp_status = service.mcp_handlers(frozenset({key}))["library_status"]

    def assert_both(expected_state, expected_total, expected_error=None):
        for status in (
            service.desktop("library_status", {"library_id": key}),
            mcp_status(library_id=key),
        ):
            assert status["state"] == expected_state
            assert status["completed"] == 0
            assert status["total"] == expected_total
            assert type(status["total"]) is int
            if expected_error is None:
                assert "error_code" not in status
            else:
                assert status["error_code"] == expected_error

    # IDLE omits error_code and reports total == 0.
    assert_both("IDLE", 0, None)

    # Pre-unit FAILED masks placeholder total_units=1 to 0 and emits error_code.
    prep_failed = service.jobs.begin_preparation(key)
    assert_both("PREPARING", 0, None)
    service.jobs.transition(prep_failed.job_id, "FAILED", error_code="STAGING_EXHAUSTED")
    assert_both("FAILED", 0, "STAGING_EXHAUSTED")

    # Pre-unit CANCELLED masks placeholder total_units=1 to 0 and omits error_code.
    prep_cancelled = service.jobs.begin_preparation(key)
    cancelled = service.desktop("library_cancel", {"library_id": key, "job_id": prep_cancelled.job_id})
    assert cancelled["state"] == "CANCELLED"
    assert_both("CANCELLED", 0, None)

    # Pre-unit INTERRUPTED_UNCERTAIN masks placeholder total_units=1 to 0 and emits LIVE_OWNERSHIP_UNCONFIRMED.
    prep_interrupted = service.jobs.begin_preparation(key)
    service.jobs.transition(prep_interrupted.job_id, "INTERRUPTED_UNCERTAIN")
    assert_both("INTERRUPTED_UNCERTAIN", 0, "LIVE_OWNERSHIP_UNCONFIRMED")


def test_library_status_preserves_single_unit_post_preparation_failure_and_omits_none_error(management):
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    mcp_status = service.mcp_handlers(frozenset({key}))["library_status"]

    # Genuine 1-unit post-preparation FAILED job preserves total == 1 and emits error_code.
    job_with_error = service.jobs.create_job(key, unit_ids=("u-1",))
    service.jobs.transition(job_with_error.job_id, "RUNNING", execution_id="exec-1")
    service.jobs.transition(job_with_error.job_id, "FAILED", error_code="INDEXING_FAILED")
    for status in (
        service.desktop("library_status", {"library_id": key}),
        mcp_status(library_id=key),
    ):
        assert status["state"] == "FAILED"
        assert status["completed"] == 0
        assert status["total"] == 1
        assert status["error_code"] == "INDEXING_FAILED"

    # Post-preparation FAILED job with error_code=None omits error_code and preserves total == 1.
    job_no_error = service.jobs.create_job(key, unit_ids=("u-2",))
    service.jobs.transition(job_no_error.job_id, "RUNNING", execution_id="exec-2")
    service.jobs.transition(job_no_error.job_id, "FAILED", error_code=None)
    for status in (
        service.desktop("library_status", {"library_id": key}),
        mcp_status(library_id=key),
    ):
        assert status["state"] == "FAILED"
        assert status["completed"] == 0
        assert status["total"] == 1
        assert "error_code" not in status
