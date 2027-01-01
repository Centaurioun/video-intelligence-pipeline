import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tempfile
import pytest

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


@pytest.fixture
def short_root():
    from personal_library_fixture import portable_temp_root

    with tempfile.TemporaryDirectory(dir=portable_temp_root()) as folder:
        yield Path(folder)


def _assert_mcp_without_paths(mcp_result, desktop_result):
    assert not any(map(lambda h: "relative_path" in h, mcp_result["hits"]))
    expected = list(map(dict, desktop_result["hits"]))
    list(map(lambda h: h.pop("relative_path", None), expected))
    assert mcp_result == dict(desktop_result, hits=expected, has_more=False, next_cursor=None)


async def _check_scoped_client(client, own, foreign):
    listing = await client.call_tool("library_list", {})
    assert not listing.is_error
    libraries = json.loads(listing.content[0].text)["libraries"]
    assert [item["library_id"] for item in libraries] == [own]
    for tool, args in (("library_status", {}), ("library_search", {"query": "fixture", "mode": "VIDEO", "compact": True})):
        denied = await client.call_tool(tool, dict(args, library_id=foreign))
        assert denied.is_error
        assert json.loads(denied.content[0].text) == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}


async def _check_compact_video(client, args, desktop):
    result = await client.call_tool("library_search", dict(args, mode="VIDEO", compact=True))
    assert not result.is_error
    payload = json.loads(result.content[0].text)
    assert payload["generation"] == desktop["generation"]
    assert payload["coverage"] == desktop["coverage"]
    assert len(payload["hits"]) == 2
    for hit, expected in zip(payload["hits"], desktop["hits"], strict=True):
        assert "relative_path" not in hit
        for field in ("rank", "occurrence_id", "source_revision_id", "stream_index", "start_pts",
                      "end_pts_exclusive", "timebase_num", "timebase_den", "evidence_class"):
            assert hit[field] == expected[field]


async def _check_local_term_search(client, original, translated):
    search = next(tool for tool in (await client.list_tools()).tools if tool.name == "library_search")
    option = search.model_dump(by_alias=True)["inputSchema"]["properties"]["expand_terms"]
    assert option["type"] == "boolean" and option["default"] is False

    query = "  piruet  "
    args = dict(query=query, top_k=1)

    async def page(**options):
        result = await client.call_tool("library_search", dict(args, **options))
        assert not result.is_error, result
        return json.loads(result.content[0].text)

    direct = await page(top_k=2)
    assert "query_assistance" not in direct
    assert [hit["library_id"] for hit in direct["hits"]] == [original, translated]
    first = await page(expand_terms=True)
    plan = first["query_assistance"]
    assert plan["mode"] == "LOCAL_TERMS"
    assert plan["variants"][:2] == [
        {"text": query, "role": "original"}, {"text": "pirouette", "role": "canonical_fr"},
    ]
    cursor = first["next_cursor"]
    assert cursor and len(first["hits"]) == 1
    rejected = await client.call_tool("library_search", dict(args, cursor=cursor))
    assert rejected.is_error
    assert json.loads(rejected.content[0].text)["error_code"] == "LIBRARY_CURSOR_MISMATCH"
    last = await page(expand_terms=True, cursor=cursor)
    assert last["query_assistance"] == plan and not last["has_more"]
    hits = first["hits"] + last["hits"]
    assert [hit["library_id"] for hit in hits] == [translated, original]
    assert hits == [
        dict(
            direct["hits"][1],
            rank=1,
            score=pytest.approx(1.0),
            matched_variant={"text": "pirouette", "role": "canonical_fr"},
        ),
        dict(
            direct["hits"][0],
            rank=2,
            score=pytest.approx(0.8),
            matched_variant={"text": query, "role": "original"},
        ),
    ]
    assert all("relative_path" not in hit for hit in hits)
    assert await page(top_k=2, expand_terms=False) == direct


def test_generated_local_terms_over_mcp_stdio(short_root):
    from personal_library_fixture import RELEASE, prepare
    from tests.vip_fvs.unit.test_personal_query_vector_lru import _publish_synthetic_library
    from vip_fvs.personal_model_controller import PersonalModelController

    root = prepare(short_root)
    original, _ = _publish_synthetic_library(root, short_root / "a", "a.mp4", [0.8, 0.6])
    translated, _ = _publish_synthetic_library(root, short_root / "b", "b.mp4", [0.0, 1.0])

    class GeneratedTextWorker:
        def request(self, request, *, timeout):
            assert request["operation"] == "EMBED_TEXTS"
            vectors = [[0.0, 1.0] if text == "pirouette" else [1.0, 0.0] for text in request["texts"]]
            return {"kind": "result", "result": {"vectors": vectors}}

    async def exercise():
        script = str(Path(__file__).with_name("personal_library_fixture.py"))
        params = StdioServerParameters(
            command=sys.executable, args=[script, "mcp", str(root), original, translated],
            env={"PYTHONPATH": os.environ["PYTHONPATH"], "PYTHONDONTWRITEBYTECODE": "1"},
        )
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            await _check_local_term_search(client, original, translated)

    controller = PersonalModelController(root / "owner.sock", GeneratedTextWorker(), RELEASE)
    try:
        asyncio.run(exercise())
    finally:
        controller.close()


def test_shared_generated_library_lifecycle(short_root):
    from personal_library_fixture import fixture_owner, prepare

    script = str(Path(__file__).with_name("personal_library_fixture.py"))
    root = prepare(short_root)
    folder = root / "Clips"
    sources = {p: p.read_bytes() for p in folder.iterdir()}
    with fixture_owner(root):
        with subprocess.Popen([sys.executable, script, "desktop", str(root)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as bridge:
            def call(operation, **arguments):
                bridge.stdin.write(json.dumps(dict(protocol_version=1, request_id="fixture",
                                    operation="library_" + operation, arguments=arguments)) + "\n")
                bridge.stdin.flush()
                result = json.loads(bridge.stdout.readline())
                assert result["status"] == "OK", result
                return result["result"]

            try:
                key = call("create", path=str(folder))["library_id"]
                other = call("create", path=str(root / "Other"))["library_id"]
                def wait_for(predicate):
                    deadline = time.monotonic() + 12
                    while time.monotonic() < deadline:
                        row = call("status", library_id=key)
                        if predicate(row):
                            return row
                        time.sleep(.04)
                    raise AssertionError(row)

                job = call("index", library_id=key)
                wait_for(lambda row: row["state"] == "RUNNING" and row["completed"] == 1)
                call("cancel", library_id=key, job_id=job["job_id"])
                wait_for(lambda row: row["state"] == "CANCELLED")
                calls_before_retry = len((root / "video-calls").read_text().splitlines())
                call("retry", library_id=key, job_id=job["job_id"])
                status = wait_for(lambda row: row["coverage"] == "PARTIAL")
                assert len((root / "video-calls").read_text().splitlines()) == calls_before_retry + 1
                assert status["completed"] == status["total"] == 2
                args = dict(library_id=key, query="fixture", top_k=2)
                desktop = call("search", **args)
                assert len({h["occurrence_id"] for h in desktop["hits"]}) == 2
                assert all(-1 <= hit["score"] <= 1 for hit in desktop["hits"])
                assert desktop["generation"] == status["generation"]

                async def independent():
                    params = StdioServerParameters(command=sys.executable, args=[script, "mcp", str(root), key],
                        env={"PYTHONPATH": os.environ["PYTHONPATH"], "PYTHONDONTWRITEBYTECODE": "1"})
                    async with stdio_client(params) as streams:
                        async with ClientSession(*streams) as client:
                            await client.initialize()
                            peer_params = StdioServerParameters(
                                command=sys.executable, args=[script, "mcp", str(root), other], env=params.env)
                            async with stdio_client(peer_params) as peer_streams, ClientSession(*peer_streams) as peer:
                                await peer.initialize()
                                await asyncio.gather(_check_scoped_client(client, key, other),
                                                     _check_scoped_client(peer, other, key))
                                unpublished = await peer.call_tool("library_search", dict(args, library_id=other))
                                assert unpublished.is_error
                                assert json.loads(unpublished.content[0].text)["error_code"] == "LIBRARY_NOT_INDEXED"
                                await _check_compact_video(client, args, desktop)
                            first = await client.call_tool("library_search", dict(args, top_k=1))
                            page = json.loads(first.content[0].text)
                            assert page["has_more"] and len(page["hits"]) == 1
                            continuation = dict(args, top_k=1, cursor=page["next_cursor"])
                            async with stdio_client(params) as other_io, ClientSession(*other_io) as same_scope:
                                await same_scope.initialize()
                                rejected = await same_scope.call_tool("library_search", continuation)
                                assert rejected.is_error
                                assert json.loads(rejected.content[0].text)["error_code"] == "LIBRARY_CURSOR_MISMATCH"
                            last = await client.call_tool("library_search", continuation)
                            end = json.loads(last.content[0].text)
                            assert not end["has_more"] and end["next_cursor"] is None
                            assert [h["occurrence_id"] for h in page["hits"] + end["hits"]] == [
                                h["occurrence_id"] for h in desktop["hits"]
                            ]
                            # Closing the peer must leave the first client's scope and results intact.
                            response = await client.call_tool("library_search", args)
                            _assert_mcp_without_paths(json.loads(response.content[0].text), desktop)
                asyncio.run(independent())
                count = lambda: len((root / "video-calls").read_text().splitlines())
                original_count = count()
                call("index", library_id=key)
                def advanced(previous):
                    return wait_for(lambda row: row.get("generation", previous) != previous)
                unchanged = advanced(status["generation"])
                assert count() == original_count
                # A no-op indexing job can publish a new immutable revision for the
                # same source content. Refresh the baseline search so hit revision IDs
                # belong to the currently published generation under test.
                desktop = call("search", **args)
                assert desktop["generation"] == unchanged["generation"]
                clip = folder / "One.mp4"
                assert sources == {p: p.read_bytes() for p in folder.iterdir()}
                clip.write_bytes(sources[clip] + b" changed")
                sources[clip] = clip.read_bytes()
                call("index", library_id=key)
                wait_for(lambda row: row["state"] == "RUNNING")
                start = time.monotonic()
                during = call("search", **args)
                assert time.monotonic() - start < 3
                assert during["generation"] == unchanged["generation"]
                assert during["hits"] == desktop["hits"]
                advanced(unchanged["generation"])
                assert count() == original_count + 1
                updated = call("search", **args)
                before = {h["window_fingerprint"] for h in desktop["hits"]}
                assert len(before & {h["window_fingerprint"] for h in updated["hits"]}) == 1
                desktop = updated
                folder.rename(root / "Offline")
                assert call("status", library_id=key)["availability"] == "OFFLINE"
                assert call("search", **args) == updated
                (root / "Offline").rename(folder)
                assert call("status", library_id=key)["availability"] == "AVAILABLE"
                bridge.stdin.close()
                assert bridge.wait(timeout=6) == 0
                asyncio.run(independent())
                assert len((root / "workers").read_text().splitlines()) == 1
                assert sources == {p: p.read_bytes() for p in folder.iterdir()}
            finally:
                if not bridge.stdin.closed:
                    bridge.stdin.close()


def test_simultaneous_cold_desktop_mcp_one_constructor(short_root):
    from personal_library_fixture import prepare
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    root = prepare(short_root)
    JobStore(root / "jobs").close()
    PersonalLibraryRegistry(root / "registry").close()
    script = str(Path(__file__).with_name("personal_library_fixture.py"))
    (root / "cold").touch()
    async def exercise():
        params = StdioServerParameters(command=sys.executable, args=[script, "mcp", str(root)],
            env={"PYTHONPATH": os.environ["PYTHONPATH"], "PYTHONDONTWRITEBYTECODE": "1"})
        with subprocess.Popen([sys.executable, script, "desktop", str(root)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as desktop:
            try:
                desktop.stdin.write(json.dumps(dict(protocol_version=1, request_id="cold",
                    operation="library_list", arguments={})) + "\n")
                desktop.stdin.flush()
                async with stdio_client(params) as streams:
                    async with ClientSession(*streams) as client:
                        await client.initialize()
                        response = await client.call_tool("library_list", {})
                        assert json.loads(response.content[0].text)["libraries"] == []
                        assert json.loads(desktop.stdout.readline())["status"] == "OK"
                        assert (root / "desktop-ready").exists() and (root / "mcp-ready").exists()
                        assert len((root / "workers").read_text().splitlines()) == 1
                        assert len((root / "controllers").read_text().splitlines()) == 1
                        entries = (root / "trace").read_text().splitlines()
                        assert [row.split()[0] for row in entries] == ["begin", "end", "begin", "end"]
                        assert {row.split()[1][:3] for row in entries} == {"des", "mcp"}
            finally:
                (root / "stop").touch()
                desktop.stdin.close()
    asyncio.run(exercise())
    deadline = time.monotonic() + 6
    while not (root / "stopped").exists() and time.monotonic() < deadline:
        time.sleep(.05)
    assert (root / "stopped").exists() and not (root / "owner.sock").exists()


def test_lost_bridge_cannot_replay_interrupted_window(short_root):
    from personal_library_fixture import prepare, fixture_owner
    from vip_fvs.personal_library_jobs import JobError, JobStore, reconcile_interrupted_job
    root = prepare(short_root)
    script = str(Path(__file__).with_name("personal_library_fixture.py"))
    with fixture_owner(root):
        with subprocess.Popen([sys.executable, script, "desktop", str(root)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as bridge:
            def request(op, **args):
                bridge.stdin.write(json.dumps(dict(protocol_version=1, request_id="interrupt",
                                    operation="library_" + op, arguments=args)) + "\n")
                bridge.stdin.flush()
                return json.loads(bridge.stdout.readline())["result"]
            key = request("create", path=str(root / "Clips"))["library_id"]
            job_id = request("index", library_id=key)["job_id"]
            deadline = time.monotonic() + 5
            try:
                while time.monotonic() < deadline:
                    calls = root / "video-calls"
                    if calls.exists() and len(calls.read_text().splitlines()) == 2:
                        break
                    time.sleep(.01)
                else:
                    pytest.fail("second bounded forward never entered")
            finally:
                bridge.terminate()
                bridge.wait(timeout=4)
        jobs = JobStore(root / "jobs")
        try:
            record = reconcile_interrupted_job(jobs, job_id, None)
            assert record.state == "INTERRUPTED_UNCERTAIN" and record.completed_units == 1
            with pytest.raises(JobError, match="UNRESOLVED"):
                jobs.create_job(key, unit_ids=("replacement",))
            with pytest.raises(JobError, match="UNRESOLVED"):
                with jobs.publication_guard(key):
                    pytest.fail("unresolved execution admitted")
            assert not (root / "index" / key / "current").exists()
        finally:
            jobs.close()
    assert len(calls.read_text().splitlines()) == 2


def test_synthetic_milestone1_bridge_cfr_vfr_end_to_end(short_root):
    import shutil
    from personal_library_fixture import synthesize_cfr_vfr_media, synthetic_milestone1_surface

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe unavailable")

    media_dir = short_root / "media"
    cfr_path, vfr_path = synthesize_cfr_vfr_media(media_dir)
    with synthetic_milestone1_surface(short_root, media_dir, with_bridge=True) as env:
        server = env["bridge"]

        def call(operation, **arguments):
            return json.loads(server.handle_line(json.dumps({
                "protocol_version": 1,
                "request_id": "m1-" + operation,
                "operation": operation,
                "arguments": arguments,
            }).encode()))

        lib_id = call("library_create", path=str(media_dir))["result"]["library_id"]
        assert call("library_index", library_id=lib_id)["status"] == "OK"

        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            status = call("library_status", library_id=lib_id)["result"]
            if status.get("coverage") == "COMPLETE":
                break
            assert status.get("state") != "FAILED", status
            time.sleep(0.05)
        else:
            pytest.fail(f"Synthetic Milestone 1 indexing timed out: {status}")

        gen = status["generation"]
        catalog = call("library_catalog", library_id=lib_id, limit=50, offset=0)["result"]
        by_name = {Path(item["relative_path"]).name: item for item in catalog["items"]}
        assert set(by_name) == {"synthetic_cfr.mp4", "synthetic_vfr.mp4"}

        search_res = call("library_search", library_id=lib_id, query="synthetic", top_k=10)["result"]
        col_id = call("collection_create", title="M1 Bridge")["result"]["collection"]["collection_id"]

        for name, expected_path in (("synthetic_cfr.mp4", cfr_path), ("synthetic_vfr.mp4", vfr_path)):
            occ_id = by_name[name]["occurrence_id"]
            rev_id = by_name[name]["source_revision_id"]
            hit = next(h for h in search_res["hits"] if h["occurrence_id"] == occ_id)

            saved = call("collection_add_window", collection_id=col_id, hit={
                "library_id": lib_id,
                "generation": gen,
                "occurrence_id": occ_id,
                "window_fingerprint": hit["window_fingerprint"],
                "score": hit["score"],
                "start_pts": hit["start_pts"],
                "end_pts_exclusive": hit["end_pts_exclusive"],
                "timebase_num": hit["timebase_num"],
                "timebase_den": hit["timebase_den"],
                "query": "synthetic",
                "rank": hit["rank"],
                "evidence_class": "MATCHED",
            })
            assert saved["status"] == "OK", saved
            sel_id = saved["result"]["reference"]["selection_id"]

            seek = call("collection_seek_request", collection_id=col_id, selection_id=sel_id)
            assert seek["status"] == "OK", seek
            assert seek["result"]["seek_request"]["selection_kind"] == "WINDOW"

            pb = call("source_identity_playback", occurrence_id=occ_id, source_revision_id=rev_id)
            assert pb["status"] == "OK", pb
            assert pb["result"]["availability"] == "AVAILABLE"
            assert pb["result"]["source_locator"] == str(expected_path)
            assert pb["result"]["source_path"] == str(expected_path)
            assert pb["result"]["source_revision_id"] == rev_id
            assert pb["result"]["occurrence_identity_state"] == "VERIFIED"
            assert pb["result"]["custody_state"] == "PRESERVED"
            assert pb["result"]["playback_identity_continuity"] == "NOT_ESTABLISHED"
            assert pb["result"]["timebase_den"] in (9000, 12000)

        # Verify source drift fails closed on source_identity_playback
        vfr_occ = by_name["synthetic_vfr.mp4"]["occurrence_id"]
        vfr_rev = by_name["synthetic_vfr.mp4"]["source_revision_id"]
        orig_bytes = vfr_path.read_bytes()
        vfr_path.write_bytes(orig_bytes + b"tamper")
        drifted = call("source_identity_playback", occurrence_id=vfr_occ, source_revision_id=vfr_rev)
        assert drifted["status"] == "UNAVAILABLE"
        assert drifted["result"]["error_code"] == "SOURCE_PLAYBACK_UNAVAILABLE"
        vfr_path.write_bytes(orig_bytes)
