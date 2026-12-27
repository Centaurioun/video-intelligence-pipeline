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


def test_library_catalog_include_first_sample_fraction_pts_parity_and_compat(management, monkeypatch):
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

    try:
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
        # Deliberately unsorted coverage with mixed timebases and equal start_pts ties
        expected_coverage = (
            # occ-1: 30/30 = 1.0s
            {
                "window_fingerprint": "wf-1-late",
                "expected_ordinal": 10,
                "stream_index": 0,
                "start_pts": 30,
                "end_pts_exclusive": 60,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
            },
            # occ-1: 1/2s = 0.5s, end = 2.0s (loses to shorter end below)
            {
                "window_fingerprint": "wf-1-early-long",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 30,
                "end_pts_exclusive": 120,
                "timebase_num": 1,
                "timebase_den": 60,
                "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
            },
            # occ-1: 15/30 = 0.5s, end = 1.0s (wins by Fraction end_pts_exclusive!)
            {
                "window_fingerprint": "wf-1-winner",
                "expected_ordinal": 5,
                "stream_index": 0,
                "start_pts": 15,
                "end_pts_exclusive": 30,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
            },
            # occ-2: exact same start/end Fraction, broken by expected_ordinal (2 < 4)
            {
                "window_fingerprint": "wf-2-ord4",
                "expected_ordinal": 4,
                "stream_index": 0,
                "start_pts": 10,
                "end_pts_exclusive": 20,
                "timebase_num": 1,
                "timebase_den": 24,
                "occurrence_bindings": ({"occurrence_id": "occ-2", "source_revision_id": "rev-2"},),
            },
            {
                "window_fingerprint": "wf-2-ord2",
                "expected_ordinal": 2,
                "stream_index": 0,
                "start_pts": 20,
                "end_pts_exclusive": 40,
                "timebase_num": 1,
                "timebase_den": 48,
                "occurrence_bindings": ({"occurrence_id": "occ-2", "source_revision_id": "rev-2"},),
            },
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

        # Backward compatibility: omitted or False does not include first_sample key
        legacy = call("catalog", library_id=key, limit=10, offset=0)
        assert legacy["status"] == "OK"
        assert all("first_sample" not in item for item in legacy["result"]["items"])

        explicit_false = call("catalog", library_id=key, limit=10, offset=0, include_first_sample=False)
        assert explicit_false["status"] == "OK"
        assert all("first_sample" not in item for item in explicit_false["result"]["items"])

        # Batched first_sample matches library_samples(limit=1, offset=0) exactly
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

        # Non-bool include_first_sample rejected fail-closed
        for bad in (1, 0, "true", None, []):
            resp = call("catalog", library_id=key, include_first_sample=bad)
            assert resp["status"] == "ERROR"
            assert resp["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
    finally:
        bridge.close()

