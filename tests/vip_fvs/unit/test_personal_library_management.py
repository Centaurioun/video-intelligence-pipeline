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


def _setup_catalog_bridge(management, monkeypatch, *, count=75):
    import vip_fvs.personal_library_management as management_module
    from vip_fvs.bridge import BridgeServer

    service, folder = management
    bridge = BridgeServer(object(), library_management=service)

    def call(op, **args):
        request = {
            "protocol_version": 1,
            "request_id": "test",
            "operation": "library_" + op,
            "arguments": args,
        }
        return json.loads(bridge.handle_line(json.dumps(request).encode()))

    key = call("create", path=str(folder))["result"]["library_id"]
    generation = "b" * 64
    entries = tuple(
        SimpleNamespace(
            occurrence_id=f"occ-{idx:03d}",
            source_revision_id=f"rev-{idx:03d}",
            relative_path=f"clips/video_{idx:03d}.mp4",
            sha256=f"{idx:064x}",
        )
        for idx in range(count)
    )
    manifest = SimpleNamespace(sha256=generation, included_occurrence_ids=tuple(e.occurrence_id for e in entries[:-1]))
    inventory = SimpleNamespace(entries=entries)
    monkeypatch.setattr(management_module, "completed_generation_with_inventory",
                        lambda *_args: (manifest, object(), inventory))
    return service, bridge, call, key, generation


def test_library_catalog_pagination_and_targeted_occurrence_lookup(management, monkeypatch):
    _, bridge, call, key, generation = _setup_catalog_bridge(management, monkeypatch)
    try:
        page = call("catalog", library_id=key, limit=10, offset=50)
        assert page["status"] == "OK"
        assert page["result"]["generation"] == generation
        assert page["result"]["total"] == 75
        assert page["result"]["offset"] == 50
        assert [item["occurrence_id"] for item in page["result"]["items"]] == [f"occ-{i:03d}" for i in range(50, 60)]

        targeted = call("catalog", library_id=key, occurrence_id="occ-074", limit=1, offset=0)
        assert targeted["status"] == "OK"
        assert targeted["result"]["generation"] == generation
        assert targeted["result"]["total"] == 1
        assert targeted["result"]["offset"] == 0
        assert targeted["result"]["items"] == [{
            "occurrence_id": "occ-074",
            "source_revision_id": "rev-074",
            "relative_path": "clips/video_074.mp4",
            "source_sha256": f"{74:064x}",
            "index_state": "EXCLUDED",
        }]

        indexed_hit = call("catalog", library_id=key, occurrence_id="occ-060", limit=1, offset=0)
        assert indexed_hit["status"] == "OK"
        assert indexed_hit["result"]["total"] == 1
        assert indexed_hit["result"]["items"][0]["occurrence_id"] == "occ-060"
        assert indexed_hit["result"]["items"][0]["index_state"] == "INDEXED"
    finally:
        bridge.close()


def test_library_catalog_targeted_occurrence_missing_and_offset(management, monkeypatch):
    _, bridge, call, key, generation = _setup_catalog_bridge(management, monkeypatch)
    try:
        missing = call("catalog", library_id=key, occurrence_id="occ-missing", limit=1, offset=0)
        assert missing["status"] == "OK"
        assert missing["result"]["generation"] == generation
        assert missing["result"]["items"] == []
        assert missing["result"]["total"] == 0
        assert missing["result"]["offset"] == 0

        past_offset = call("catalog", library_id=key, occurrence_id="occ-060", limit=1, offset=1)
        assert past_offset["status"] == "OK"
        assert past_offset["result"]["items"] == []
        assert past_offset["result"]["total"] == 1
        assert past_offset["result"]["offset"] == 1
    finally:
        bridge.close()


def test_library_catalog_rejects_invalid_arguments_and_stays_off_mcp(management, monkeypatch):
    service, bridge, call, key, _ = _setup_catalog_bridge(management, monkeypatch)
    try:
        for bad_args in (
            {"occurrence_id": ""},
            {"occurrence_id": "   "},
            {"occurrence_id": None},
            {"occurrence_id": 123},
            {"occurrence_id": True},
            {"occurrence_id": ["occ-060"]},
            {"occurrence_id": "occ-060", "limit": 0},
            {"occurrence_id": "occ-060", "limit": 101},
            {"occurrence_id": "occ-060", "offset": -1},
        ):
            resp = call("catalog", library_id=key, **bad_args)
            assert resp["status"] == "ERROR"
            assert resp["error_code"] == "BRIDGE_ARGUMENTS_INVALID"

        assert "library_catalog" not in service.mcp_handlers(frozenset({key}))
    finally:
        bridge.close()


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


def _sample_window(
    window_id: tuple[str, int],
    pts_span: tuple[int, int, int],
    binding: tuple[str, str],
) -> dict[str, object]:
    wf, ordinal = window_id
    start_pts, end_pts, den = pts_span
    occ_id, rev_id = binding
    return {
        "window_fingerprint": wf,
        "expected_ordinal": ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": end_pts,
        "timebase_num": 1,
        "timebase_den": den,
        "occurrence_bindings": ({"occurrence_id": occ_id, "source_revision_id": rev_id},),
    }


def _setup_first_sample_catalog_bridge(management, monkeypatch):
    import vip_fvs.personal_library_management as management_module
    from vip_fvs.bridge import BridgeServer

    service, folder = management
    bridge = BridgeServer(object(), library_management=service)

    def call(op, **args):
        request = {"protocol_version": 1, "request_id": "test", "operation": "library_" + op, "arguments": args}
        return json.loads(bridge.handle_line(json.dumps(request).encode()))

    key = call("create", path=str(folder))["result"]["library_id"]
    generation = "c" * 64
    entries = (
        SimpleNamespace(occurrence_id="occ-1", source_revision_id="rev-1",
                        relative_path="clips/a.mp4", sha256="1" * 64),
        SimpleNamespace(occurrence_id="occ-2", source_revision_id="rev-2",
                        relative_path="clips/b.mp4", sha256="2" * 64),
        SimpleNamespace(occurrence_id="occ-excl", source_revision_id="rev-excl",
                        relative_path="clips/excluded.mp4", sha256="3" * 64),
    )
    manifest = SimpleNamespace(sha256=generation, included_occurrence_ids=("occ-1", "occ-2"))
    expected_coverage = (
        _sample_window(("wf-1-late", 10), (30, 60, 30), ("occ-1", "rev-1")),
        _sample_window(("wf-1-early-long", 1), (30, 120, 60), ("occ-1", "rev-1")),
        _sample_window(("wf-1-winner", 5), (15, 30, 30), ("occ-1", "rev-1")),
        _sample_window(("wf-2-ord4", 4), (10, 20, 24), ("occ-2", "rev-2")),
        _sample_window(("wf-2-ord2", 2), (20, 40, 48), ("occ-2", "rev-2")),
    )
    identity = SimpleNamespace(
        declared_inventory=(
            {"occurrence_id": "occ-1", "source_revision_id": "rev-1"},
            {"occurrence_id": "occ-2", "source_revision_id": "rev-2"},
        ),
        expected_coverage=expected_coverage,
    )
    inventory = SimpleNamespace(entries=entries)
    monkeypatch.setattr(management_module, "completed_generation_with_inventory",
                        lambda *_args: (manifest, identity, inventory))
    monkeypatch.setattr(management_module, "completed_generation",
                        lambda *_args: (manifest, identity))
    return bridge, call, key, generation


def test_library_catalog_include_first_sample_fraction_pts_parity(management, monkeypatch):
    bridge, call, key, generation = _setup_first_sample_catalog_bridge(management, monkeypatch)
    try:
        batched = call("catalog", library_id=key, limit=10, offset=0, include_first_sample=True)
        assert batched["status"] == "OK"
        by_occ = {item["occurrence_id"]: item for item in batched["result"]["items"]}
        for occ_id, rev_id, expected_wf in (("occ-1", "rev-1", "wf-1-winner"), ("occ-2", "rev-2", "wf-2-ord2")):
            sample_resp = call("samples", library_id=key, generation=generation,
                               occurrence_id=occ_id, source_revision_id=rev_id, limit=1, offset=0)
            assert sample_resp["status"] == "OK"
            assert by_occ[occ_id]["first_sample"] == sample_resp["result"]["samples"][0]
            assert by_occ[occ_id]["first_sample"]["window_fingerprint"] == expected_wf
        assert by_occ["occ-excl"]["first_sample"] is None
    finally:
        bridge.close()


def test_library_catalog_include_first_sample_compat_and_validation(management, monkeypatch):
    bridge, call, key, _generation = _setup_first_sample_catalog_bridge(management, monkeypatch)
    try:
        legacy = call("catalog", library_id=key, limit=10, offset=0)
        assert legacy["status"] == "OK"
        assert all("first_sample" not in item for item in legacy["result"]["items"])

        explicit_false = call("catalog", library_id=key, limit=10, offset=0, include_first_sample=False)
        assert explicit_false["status"] == "OK"
        assert all("first_sample" not in item for item in explicit_false["result"]["items"])

        for bad in (1, 0, "true", None, []):
            resp = call("catalog", library_id=key, include_first_sample=bad)
            assert resp["status"] == "ERROR"
            assert resp["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
    finally:
        bridge.close()


def _status_pair(service, key):
    desktop_status = service.desktop("library_status", {"library_id": key})
    mcp_status = service.mcp_handlers(frozenset({key}))["library_status"](library_id=key)
    return desktop_status, mcp_status


def test_library_status_masks_pre_unit_totals_and_emits_error_code_for_desktop_and_mcp(management):
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]

    # IDLE omits error_code and reports total == 0
    for status in _status_pair(service, key):
        assert status["state"] == "IDLE"
        assert status["completed"] == 0
        assert status["total"] == 0
        assert "error_code" not in status

    # Pre-unit FAILED with persisted error_code masks placeholder total to 0 and emits error_code
    failed_prep = service.jobs.begin_preparation(key)
    service.jobs.transition(failed_prep.job_id, "FAILED", error_code="DECODE_TIMEOUT")
    for status in _status_pair(service, key):
        assert status["state"] == "FAILED"
        assert status["job_id"] == failed_prep.job_id
        assert status["completed"] == 0
        assert status["total"] == 0
        assert status["error_code"] == "DECODE_TIMEOUT"

    # Pre-unit CANCELLED via library_cancel masks placeholder total to 0 and omits error_code
    cancelled_prep = service.jobs.begin_preparation(key)
    cancel_reply = service.desktop("library_cancel", {"library_id": key, "job_id": cancelled_prep.job_id})
    assert cancel_reply["state"] == "CANCELLED"
    for status in _status_pair(service, key):
        assert status["state"] == "CANCELLED"
        assert status["job_id"] == cancelled_prep.job_id
        assert status["completed"] == 0
        assert status["total"] == 0
        assert "error_code" not in status

    # Pre-unit INTERRUPTED_UNCERTAIN masks placeholder total to 0 and emits LIVE_OWNERSHIP_UNCONFIRMED
    interrupted_prep = service.jobs.begin_preparation(key)
    service.jobs.transition(interrupted_prep.job_id, "INTERRUPTED_UNCERTAIN")
    for status in _status_pair(service, key):
        assert status["state"] == "INTERRUPTED_UNCERTAIN"
        assert status["job_id"] == interrupted_prep.job_id
        assert status["completed"] == 0
        assert status["total"] == 0
        assert status["error_code"] == "LIVE_OWNERSHIP_UNCONFIRMED"


def test_library_status_preserves_genuine_one_unit_total_and_omits_none_error_code(management):
    service, folder = management
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]

    # Genuine 1-unit post-preparation job that fails preserves total == 1 and emits error_code
    prep = service.jobs.begin_preparation(key)
    queued = service.jobs.finish_preparation(prep.job_id, prep.execution_id, ("a" * 64,))
    service.jobs.transition(queued.job_id, "RUNNING", execution_id="exec-1")
    service.jobs.transition(queued.job_id, "FAILED", error_code="MODEL_EXECUTION_FAILED")
    for status in _status_pair(service, key):
        assert status["state"] == "FAILED"
        assert status["job_id"] == queued.job_id
        assert status["completed"] == 0
        assert status["total"] == 1
        assert status["error_code"] == "MODEL_EXECUTION_FAILED"

    # Genuine 1-unit post-preparation job that fails with error_code=None preserves total == 1 and omits error_code
    clean_job = service.jobs.create_job(key, unit_ids=("b" * 64,))
    service.jobs.transition(clean_job.job_id, "RUNNING", execution_id="exec-2")
    service.jobs.transition(clean_job.job_id, "FAILED", error_code=None)
    for status in _status_pair(service, key):
        assert status["state"] == "FAILED"
        assert status["job_id"] == clean_job.job_id
        assert status["completed"] == 0
        assert status["total"] == 1
        assert "error_code" not in status


def test_delivery_service_library_status_reads_latest_job_once(tmp_path, monkeypatch):
    from vip_fvs.personal_delivery import DeliveryService

    state = tmp_path / "state"
    state.mkdir()
    folder = tmp_path / "generated"
    folder.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, client=None, allowed=folder, desktop=True)
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        prep = jobs.begin_preparation(key)
        jobs.transition(prep.job_id, "FAILED", error_code="STAGING_EXHAUSTED")

        latest_calls = []
        original_latest = jobs.latest

        def counted_latest(library_id):
            latest_calls.append(library_id)
            return original_latest(library_id)

        monkeypatch.setattr(jobs, "latest", counted_latest)
        status = service.desktop("library_status", {"library_id": key})
        assert status["state"] == "FAILED"
        assert status["total"] == 0
        assert status["completed"] == 0
        assert status["error_code"] == "STAGING_EXHAUSTED"
        assert latest_calls == [key]
    finally:
        registry.close()
        jobs.close()
