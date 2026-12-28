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
    assert result == {
        "status": "OK",
        "hits": [],
        "total": 0,
        "has_more": False,
        "next_cursor": None,
    }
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


def _authenticated_reconciler(jobs, state_dir):
    from persistent_local_index.storage import WriterLock
    from vip_fvs.personal_library_jobs import ExecutionObservation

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

    return authenticated_reconcile


def test_library_reconcile_transitions_interrupted_uncertain_to_failed_and_unblocks_retry(
    tmp_path,
):
    from vip_fvs.personal_library_jobs import (
        JobError, reconcile_interrupted_job,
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

        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,),
            enqueue=lambda lib: enqueued.append(lib.library_id) or jobs.create_job(
                lib.library_id, unit_ids=("u-retry",)
            ),
            reconcile=_authenticated_reconciler(jobs, state_dir),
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


def _setup_video_mode_search(management, monkeypatch):
    import numpy as np
    from vip_fvs import personal_library_publication as pub

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    service.client = SimpleNamespace(embed_texts=lambda texts, timeout: [[1., 0.]])
    manifest = SimpleNamespace(sha256="a"*64, coverage_state="COMPLETE", excluded_occurrences=[])
    windows = [
        dict(window_fingerprint=str(i), stream_index=0, start_pts=i*90,
             end_pts_exclusive=(i+1)*90, timebase_num=1, timebase_den=90,
             occurrence_bindings=[dict(occurrence_id=occ, source_revision_id="same")])
        for i, occ in enumerate(("A", "A", "B", "C"))
    ]
    identity = SimpleNamespace(
        generation={"qualification_mode": "GENERATED"}, video_generation_id="g",
        video_revision_id="r", video_space_id="s", video_policy_id="p", runtime_identity={},
        declared_inventory=[
            dict(occurrence_id=o, source_sha256="b"*64, relative_path=f"private/folder/{o}.mov")
            for o in "ABC"
        ],
        expected_coverage=windows)
    monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *a: (manifest, identity, "t"))
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: np.array([[1, 0], [4, 1], [2, 1], [1, 1]]))
    search = service.mcp_handlers([key])["library_search"]
    args = dict(library_id=key, query="dance", top_k=3)
    return service, search, args


def _assert_no_relative_path(hits):
    for hit in hits:
        assert "relative_path" not in hit


def test_mcp_video_mode_groups_before_limit_and_preserves_moments(management, monkeypatch):
    from vip_fvs import mcp_server

    service, search, args = _setup_video_mode_search(management, monkeypatch)
    assert mcp_server._valid_arguments("library_search", dict(args, mode="VIDEO"))
    assert search(**args) == search(**args, mode="MOMENT")
    assert [h["occurrence_id"] for h in search(**args)["hits"]] == ["A", "A", "B"]
    hits = search(**args, mode="VIDEO")["hits"]
    assert [(h["occurrence_id"], h["rank"], h["start_pts"]) for h in hits] == [
        ("A", 1, 0), ("B", 2, 180), ("C", 3, 270)]
    for bad in (True, "video", None, []):
        assert not mcp_server._valid_arguments("library_search", dict(args, mode=bad))
        with pytest.raises(ValueError):
            search(**args, mode=bad)
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        service.mcp_handlers([])["library_search"](**args, mode="VIDEO")


def test_mcp_video_and_moment_modes_redact_paths_while_desktop_keeps_them(management, monkeypatch):
    service, search, args = _setup_video_mode_search(management, monkeypatch)
    _assert_no_relative_path(search(**args)["hits"])
    _assert_no_relative_path(search(**args, compact=True)["hits"])
    _assert_no_relative_path(search(**args, mode="VIDEO")["hits"])
    _assert_no_relative_path(search(**args, mode="VIDEO", compact=True)["hits"])
    desktop_hits = service.desktop("library_search", args)["hits"]
    assert [h["relative_path"] for h in desktop_hits] == [
        "private/folder/A.mov", "private/folder/A.mov", "private/folder/B.mov"]


def _setup_cursor_search_fixture(management, monkeypatch):
    import numpy as np
    from vip_fvs import personal_library_publication as pub

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    other_folder = folder.parent / "relinked"
    other_key = service.desktop("library_create", {"path": str(other_folder)})["library_id"]
    service.client = SimpleNamespace(client_id="client-alpha", embed_texts=lambda texts, timeout: [[1., 0.]])

    gen_state = {"sha": "a" * 64}
    windows = [
        dict(window_fingerprint=str(i), stream_index=0, start_pts=i * 90,
             end_pts_exclusive=(i + 1) * 90, timebase_num=1, timebase_den=90,
             occurrence_bindings=[dict(occurrence_id=occ, source_revision_id="same")])
        for i, occ in enumerate(("A", "A", "B", "C"))
    ]
    identity = SimpleNamespace(
        generation={"qualification_mode": "GENERATED"}, video_generation_id="g",
        video_revision_id="r", video_space_id="s", video_policy_id="p", runtime_identity={},
        declared_inventory=[dict(occurrence_id=o, source_sha256="b" * 64) for o in "ABC"],
        expected_coverage=windows,
    )
    monkeypatch.setattr(
        pub,
        "_completed_generation_for_caller",
        lambda *_a: (
            SimpleNamespace(sha256=gen_state["sha"], coverage_state="COMPLETE", excluded_occurrences=[]),
            identity,
            "t",
        ),
    )
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: np.array([[1, 0], [4, 1], [2, 1], [1, 1]]))
    return service, key, other_key, gen_state


def test_mcp_search_cursor_pagination_preserves_video_and_moment_grouping(management, monkeypatch):
    service, key, other_key, _gen_state = _setup_cursor_search_fixture(management, monkeypatch)
    search_fn = service.mcp_handlers([key, other_key])["library_search"]

    v_page1 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2)
    assert v_page1["total"] == 3
    assert v_page1["has_more"] is True
    assert isinstance(v_page1["next_cursor"], str)
    assert [(h["occurrence_id"], h["rank"], h["start_pts"]) for h in v_page1["hits"]] == [
        ("A", 1, 0),
        ("B", 2, 180),
    ]
    v_page2 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=v_page1["next_cursor"])
    assert v_page2["total"] == 3
    assert v_page2["has_more"] is False
    assert v_page2["next_cursor"] is None
    assert [(h["occurrence_id"], h["rank"], h["start_pts"]) for h in v_page2["hits"]] == [("C", 3, 270)]

    m_page1 = search_fn(library_id=key, query="dance", mode="MOMENT", top_k=2, compact=True)
    assert m_page1["total"] == 4
    assert m_page1["has_more"] is True
    assert [(h["occurrence_id"], h["rank"]) for h in m_page1["hits"]] == [("A", 1), ("A", 2)]
    assert "relative_path" not in m_page1["hits"][0]
    m_page2 = search_fn(
        library_id=key, query="dance", mode="MOMENT", top_k=2, compact=True, cursor=m_page1["next_cursor"],
    )
    assert m_page2["total"] == 4
    assert m_page2["has_more"] is False
    assert m_page2["next_cursor"] is None
    assert [(h["occurrence_id"], h["rank"]) for h in m_page2["hits"]] == [("B", 3), ("C", 4)]


def test_mcp_search_cursor_rejects_malformed_mismatched_and_stale(management, monkeypatch):
    service, key, other_key, gen_state = _setup_cursor_search_fixture(management, monkeypatch)
    handlers = service.mcp_handlers([key, other_key])
    search_fn = handlers["library_search"]
    cursor = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2)["next_cursor"]

    with pytest.raises(ValueError, match="LIBRARY_CURSOR_INVALID"):
        search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor="corrupt-cursor")

    list_page = handlers["library_list"](limit=1)
    assert list_page["has_more"] is True
    mismatch_calls = (
        lambda: search_fn(library_id=key, query="other-query", mode="VIDEO", top_k=2, cursor=cursor),
        lambda: search_fn(library_id=key, query="dance", mode="MOMENT", top_k=2, cursor=cursor),
        lambda: search_fn(library_id=other_key, query="dance", mode="VIDEO", top_k=2, cursor=cursor),
        lambda: search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=list_page["next_cursor"]),
        lambda: handlers["library_list"](limit=1, cursor=cursor),
        lambda: service.mcp_handlers([key])["library_search"](
            library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=cursor,
        ),
        lambda: service.mcp_handlers([key, other_key], client_id="client-beta")["library_search"](
            library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=cursor,
        ),
    )
    for call in mismatch_calls:
        with pytest.raises(ValueError, match="LIBRARY_CURSOR_MISMATCH"):
            call()

    gen_state["sha"] = "f" * 64
    with pytest.raises(ValueError, match="LIBRARY_CURSOR_STALE"):
        search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=cursor)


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


def test_library_status_never_discloses_unstructured_job_errors(management):
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    job = service.jobs.begin_preparation(key)
    service.jobs.transition(job.job_id, "FAILED", error_code="read failed at /private/clip.mov")
    for result in (
        service.desktop("library_status", {"library_id": key}),
        service.mcp_handlers([key])["library_status"](library_id=key),
    ):
        assert result["error_code"] == "INDEXING_FAILED"
        assert "/private/" not in str(result)


def test_legacy_index_is_diagnosed_without_using_it_for_search(management):
    import hashlib
    from gate0.canonical_json import canonical_bytes

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    directory = service.index / key
    directory.mkdir(parents=True)
    manifest = {"library_id": key, "schema_id": "vip.personal-local.library-generation-manifest.v1"}
    token = hashlib.sha256(canonical_bytes(manifest)).hexdigest()
    record = dict(manifest=manifest, inventory={}, generation="old", revision="old", job_id="old")
    (directory / token).write_bytes(canonical_bytes(record))
    (directory / "current").write_text(token)
    service.client = object()
    handlers = service.mcp_handlers({key})
    status = handlers["library_status"](library_id=key)
    assert status["coverage"] == "INVALID"
    assert status.get("error_code") == "LIBRARY_INDEX_VERIFICATION_FAILED"
    response = handlers["library_search"](library_id=key, query="barre")
    assert response == {"status": "ERROR", "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED", "hits": []}
    (directory / token).write_bytes(canonical_bytes(dict(record, manifest={"other": 1})))
    assert handlers["library_status"](library_id=key).get("error_code") == "LIBRARY_INDEX_VERIFICATION_FAILED"
