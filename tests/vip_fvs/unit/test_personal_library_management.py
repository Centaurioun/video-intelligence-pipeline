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


def test_library_catalog_occurrence_id_filter_and_pagination(management, monkeypatch):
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
        for idx in range(75)
    )
    included = tuple(entry.occurrence_id for entry in entries[:-1])
    manifest = SimpleNamespace(sha256=generation, included_occurrence_ids=included)
    inventory = SimpleNamespace(entries=entries)
    monkeypatch.setattr(management_module, "completed_generation_with_inventory",
                        lambda *_args: (manifest, object(), inventory))

    # Unfiltered pagination preserves baseline limit/offset/total behavior
    page = call("catalog", library_id=key, limit=10, offset=50)
    assert page["status"] == "OK"
    assert page["result"]["generation"] == generation
    assert page["result"]["total"] == 75
    assert page["result"]["offset"] == 50
    assert [item["occurrence_id"] for item in page["result"]["items"]] == [f"occ-{i:03d}" for i in range(50, 60)]

    # Targeted lookup resolves an occurrence past index 50 in a single call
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

    # Targeted lookup for indexed occurrence past index 50
    indexed_hit = call("catalog", library_id=key, occurrence_id="occ-060", limit=1, offset=0)
    assert indexed_hit["status"] == "OK"
    assert indexed_hit["result"]["total"] == 1
    assert indexed_hit["result"]["items"][0]["occurrence_id"] == "occ-060"
    assert indexed_hit["result"]["items"][0]["index_state"] == "INDEXED"

    # Targeted lookup for missing occurrence returns empty items with total == 0
    missing = call("catalog", library_id=key, occurrence_id="occ-missing", limit=1, offset=0)
    assert missing["status"] == "OK"
    assert missing["result"]["generation"] == generation
    assert missing["result"]["items"] == []
    assert missing["result"]["total"] == 0
    assert missing["result"]["offset"] == 0

    # Offset past filtered match preserves offset and total semantics
    past_offset = call("catalog", library_id=key, occurrence_id="occ-060", limit=1, offset=1)
    assert past_offset["status"] == "OK"
    assert past_offset["result"]["items"] == []
    assert past_offset["result"]["total"] == 1
    assert past_offset["result"]["offset"] == 1

    # Invalid occurrence_id values and out-of-range limit/offset are rejected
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

    # library_catalog remains excluded from MCP handlers
    assert "library_catalog" not in service.mcp_handlers(frozenset({key}))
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
