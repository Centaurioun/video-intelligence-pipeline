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
    with tempfile.TemporaryDirectory(dir="/private/tmp") as folder:
        yield Path(folder)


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
                            denied = await client.call_tool("library_status", {"library_id": other})
                            assert denied.is_error
                            response = await client.call_tool("library_search", args)
                            assert json.loads(response.content[0].text) == desktop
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
