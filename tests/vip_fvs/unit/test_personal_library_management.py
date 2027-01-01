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


def test_library_catalog_occurrence_and_revision_filters(management, monkeypatch):
    import vip_fvs.personal_library_management as management_module

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    generation = "b" * 64
    entries = tuple(
        SimpleNamespace(
            occurrence_id=f"occ-{i:03}",
            source_revision_id=f"rev-{i:03}",
            relative_path=f"clips/video-{i:03}.mov",
            sha256=f"{i + 1:064x}",
        )
        for i in range(80)
    ) + (
        SimpleNamespace(
            occurrence_id="occ-075",
            source_revision_id="rev-075-alt",
            relative_path="clips/video-075-alt.mov",
            sha256="f" * 64,
        ),
    )
    manifest = SimpleNamespace(
        sha256=generation,
        included_occurrence_ids=tuple(entry.occurrence_id for entry in entries),
    )
    inventory = SimpleNamespace(entries=entries)
    monkeypatch.setattr(
        management_module,
        "completed_generation_with_inventory",
        lambda *_args: (manifest, object(), inventory),
    )

    # Matching entry beyond index 50 resolves in one targeted call.
    by_occ = service.desktop(
        "library_catalog",
        {"library_id": key, "occurrence_id": "occ-075", "limit": 1, "offset": 0},
    )
    assert by_occ["status"] == "OK"
    assert by_occ["generation"] == generation
    assert by_occ["total"] == 2
    assert by_occ["offset"] == 0
    assert len(by_occ["items"]) == 1
    assert by_occ["items"][0]["occurrence_id"] == "occ-075"
    assert by_occ["items"][0]["source_revision_id"] == "rev-075"

    # Narrowing with source_revision_id selects only the matching revision.
    by_occ_rev = service.desktop(
        "library_catalog",
        {
            "library_id": key,
            "occurrence_id": "occ-075",
            "source_revision_id": "rev-075-alt",
            "limit": 1,
            "offset": 0,
        },
    )
    assert by_occ_rev["total"] == 1
    assert len(by_occ_rev["items"]) == 1
    assert by_occ_rev["items"][0]["source_revision_id"] == "rev-075-alt"
    assert by_occ_rev["items"][0]["relative_path"] == "clips/video-075-alt.mov"

    # Non-matching filter returns empty items and total == 0 with active generation.
    missing = service.desktop(
        "library_catalog",
        {"library_id": key, "occurrence_id": "occ-999", "limit": 1, "offset": 0},
    )
    assert missing["generation"] == generation
    assert missing["items"] == []
    assert missing["total"] == 0

    wrong_rev = service.desktop(
        "library_catalog",
        {
            "library_id": key,
            "occurrence_id": "occ-075",
            "source_revision_id": "rev-missing",
            "limit": 1,
            "offset": 0,
        },
    )
    assert wrong_rev["items"] == []
    assert wrong_rev["total"] == 0

    # Unfiltered pagination remains unchanged.
    page1 = service.desktop("library_catalog", {"library_id": key, "limit": 50, "offset": 0})
    page2 = service.desktop("library_catalog", {"library_id": key, "limit": 50, "offset": 50})
    assert page1["total"] == 81 and len(page1["items"]) == 50
    assert page2["total"] == 81 and len(page2["items"]) == 31


@pytest.mark.parametrize(
    "bad_args",
    [
        {"occurrence_id": ""},
        {"occurrence_id": "   "},
        {"occurrence_id": 123},
        {"occurrence_id": None},
        {"occurrence_id": ["occ-1"]},
        {"source_revision_id": "rev-1"},
        {"occurrence_id": "occ-1", "source_revision_id": ""},
        {"occurrence_id": "occ-1", "source_revision_id": "  "},
        {"occurrence_id": "occ-1", "source_revision_id": 42},
        {"occurrence_id": "occ-1", "source_revision_id": None},
    ],
)
def test_library_catalog_rejects_invalid_filter_arguments(management, bad_args):
    from vip_fvs.personal_library_management import LibraryManagement

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    args = {"library_id": key, **bad_args}
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        LibraryManagement.validate_arguments("library_catalog", args, values=True)
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        service.desktop("library_catalog", args)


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
        generation={"qualification_mode": "SYNTHETIC"}, video_generation_id="g",
        video_revision_id="r", video_space_id="s", video_policy_id="p", runtime_identity={},
        declared_inventory=[
            dict(occurrence_id=o, source_sha256="b"*64, relative_path=f"private/folder/{o}.mov")
            for o in "ABC"
        ],
        expected_coverage=windows)
    raw_matrix = np.array([[1.0, 0.0], [4.0, 1.0], [2.0, 1.0], [1.0, 1.0]])
    unit_matrix = raw_matrix / np.linalg.norm(raw_matrix, axis=1, keepdims=True)
    monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *a: (manifest, identity, "t"))
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: unit_matrix)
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
        generation={"qualification_mode": "SYNTHETIC"}, video_generation_id="g",
        video_revision_id="r", video_space_id="s", video_policy_id="p", runtime_identity={},
        declared_inventory=[dict(occurrence_id=o, source_sha256="b" * 64) for o in "ABC"],
        expected_coverage=windows,
    )
    raw_matrix = np.array([[1.0, 0.0], [4.0, 1.0], [2.0, 1.0], [1.0, 1.0]])
    unit_matrix = raw_matrix / np.linalg.norm(raw_matrix, axis=1, keepdims=True)
    monkeypatch.setattr(
        pub,
        "_completed_generation_for_caller",
        lambda *_a: (
            SimpleNamespace(sha256=gen_state["sha"], coverage_state="COMPLETE", excluded_occurrences=[]),
            identity,
            "t",
        ),
    )
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: unit_matrix)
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


def _setup_five_source_publication_fixture(management, monkeypatch):
    import numpy as np
    from vip_fvs import personal_library_publication as pub

    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    service.client = SimpleNamespace(client_id="client-five", embed_texts=lambda texts, timeout: [[1.0, 0.0]])
    manifest = SimpleNamespace(sha256="e" * 64, coverage_state="COMPLETE", excluded_occurrences=[])

    # 5 distinct source_sha256 videos; occ-b and occ-c share the same filename ("clip.mov")
    # in different folders, proving VIDEO mode groups by (occurrence_id, source_revision_id)
    # and never collapses by basename.
    sources = [
        ("occ-a", "rev-a", "1" * 64, "private/dir_a/alpha.mov"),
        ("occ-b", "rev-b", "2" * 64, "private/dir_b/clip.mov"),
        ("occ-c", "rev-c", "3" * 64, "private/dir_c/clip.mov"),
        ("occ-d", "rev-d", "4" * 64, "private/dir_d/delta.mov"),
        ("occ-e", "rev-e", "5" * 64, "private/dir_e/echo.mov"),
    ]
    # 9 windows: occ-a contributes top-5 overlapping / VFR-jump / stream-1 windows;
    # occ-b..occ-e follow, with an exact score tie between occ-c and occ-d.
    window_specs = [
        ("occ-a", "rev-a", "wf-00", 0, 0, 90000, 1, 90000, [1.0, 0.0]),
        ("occ-a", "rev-a", "wf-01", 0, 45000, 135000, 1, 90000, [0.998, float(np.sqrt(1.0 - 0.998**2))]),
        ("occ-a", "rev-a", "wf-02", 0, 90000, 180000, 1, 90000, [0.995, float(np.sqrt(1.0 - 0.995**2))]),
        ("occ-a", "rev-a", "wf-03", 0, 900000, 990000, 1, 90000, [0.990, float(np.sqrt(1.0 - 0.990**2))]),
        ("occ-a", "rev-a", "wf-04", 1, 50000, 80000, 1, 1000, [0.985, float(np.sqrt(1.0 - 0.985**2))]),
        ("occ-b", "rev-b", "wf-05", 0, 0, 3003, 1001, 30000, [0.940, float(np.sqrt(1.0 - 0.940**2))]),
        ("occ-d", "rev-d", "wf-07", 1, 1000, 2000, 1, 1000, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
        ("occ-c", "rev-c", "wf-06", 0, 120, 240, 1, 60, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
        ("occ-e", "rev-e", "wf-08", 0, 15, 45, 1, 30, [0.920, float(np.sqrt(1.0 - 0.920**2))]),
    ]
    windows = [
        dict(
            window_fingerprint=wf, expected_ordinal=idx, stream_index=s_idx,
            start_pts=s_pts, end_pts_exclusive=e_pts, timebase_num=tb_n, timebase_den=tb_d,
            occurrence_bindings=[dict(occurrence_id=occ, source_revision_id=rev)],
        )
        for idx, (occ, rev, wf, s_idx, s_pts, e_pts, tb_n, tb_d, _vec) in enumerate(window_specs)
    ]
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="g" * 64,
        video_revision_id="11111111-1111-4111-8111-111111111111",
        video_space_id="s" * 64,
        video_policy_id="p" * 64,
        runtime_identity={},
        declared_inventory=[
            dict(occurrence_id=occ, source_revision_id=rev, source_sha256=sha, relative_path=rel)
            for occ, rev, sha, rel in sources
        ],
        expected_coverage=windows,
    )
    matrix = np.array([vec for *_, vec in window_specs], dtype=np.float32)
    monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "t"))
    monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)
    return service, key, identity, window_specs


def test_five_source_video_vs_moment_modes_ties_same_name_privacy_and_cursors(
    management, monkeypatch,
):
    import numpy as np
    from vip_fvs import personal_library_publication as pub

    service, key, identity, window_specs = _setup_five_source_publication_fixture(management, monkeypatch)
    search_fn = service.mcp_handlers([key])["library_search"]

    # 1) VIDEO mode returns 5 distinct source_sha256 videos even when occ-a holds top-5 windows.
    video_5 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=5)
    assert video_5["total"] == 5
    assert video_5["has_more"] is False
    assert video_5["next_cursor"] is None
    assert [h["source_sha256"] for h in video_5["hits"]] == [
        "1" * 64, "2" * 64, "3" * 64, "4" * 64, "5" * 64,
    ]
    assert [h["occurrence_id"] for h in video_5["hits"]] == [
        "occ-a", "occ-b", "occ-c", "occ-d", "occ-e",
    ]
    assert [h["rank"] for h in video_5["hits"]] == [1, 2, 3, 4, 5]
    # Exact tie between wf-06 (occ-c) and wf-07 (occ-d) breaks deterministically by window_fingerprint.
    assert [(h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
            for h in video_5["hits"]] == [
        (0, 0, 90000, 1, 90000),
        (0, 0, 3003, 1001, 30000),
        (0, 120, 240, 1, 60),
        (1, 1000, 2000, 1, 1000),
        (0, 15, 45, 1, 30),
    ]
    _assert_no_relative_path(video_5["hits"])

    # 2) Fewer sources than top_k returns all 5 distinct sources without padding/failure.
    video_10 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=10)
    assert video_10 == video_5

    # 3) MOMENT mode preserves valid repeated moments from occ-a + native integer PTS/timebase.
    moment_5 = search_fn(library_id=key, query="dance", mode="MOMENT", top_k=5)
    assert moment_5["total"] == 9
    assert moment_5["has_more"] is True
    assert [h["occurrence_id"] for h in moment_5["hits"]] == ["occ-a"] * 5
    assert [(h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
            for h in moment_5["hits"]] == [
        (s[3], s[4], s[5], s[6], s[7]) for s in window_specs[:5]
    ]
    _assert_no_relative_path(moment_5["hits"])

    # 4) Desktop keeps relative_path while MCP redacts it.
    desktop_hits = service.desktop("library_search", dict(library_id=key, query="dance", top_k=5))["hits"]
    assert all(h["relative_path"] == "private/dir_a/alpha.mov" for h in desktop_hits)

    # 5) Stable cursor continuation across pages in VIDEO mode (2 + 2 + 1 = 5 distinct sources).
    p1 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2)
    p2 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=p1["next_cursor"])
    p3 = search_fn(library_id=key, query="dance", mode="VIDEO", top_k=2, cursor=p2["next_cursor"])
    assert p1["has_more"] is True and p2["has_more"] is True and p3["has_more"] is False
    assert p3["next_cursor"] is None
    paged_hits = p1["hits"] + p2["hits"] + p3["hits"]
    assert [h["occurrence_id"] for h in paged_hits] == ["occ-a", "occ-b", "occ-c", "occ-d", "occ-e"]
    assert [h["rank"] for h in paged_hits] == [1, 2, 3, 4, 5]

    # 6) Empty coverage handles both VIDEO and MOMENT cleanly.
    identity.expected_coverage = []
    monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: np.empty((0, 2), dtype=np.float32))
    for mode in ("VIDEO", "MOMENT"):
        empty = search_fn(library_id=key, query="dance", mode=mode, top_k=5)
        assert empty["status"] == "OK"
        assert empty["hits"] == []
        assert empty["total"] == 0
        assert empty["has_more"] is False
        assert empty["next_cursor"] is None
