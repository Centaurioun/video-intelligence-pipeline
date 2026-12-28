"""Generated Desktop bridge and MCP routes share one model owner."""
from __future__ import annotations

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import stat
import sys
import tempfile
import threading
import time

import pytest

_UNIT_DIR = str(Path(__file__).resolve().parents[1] / "unit")
if _UNIT_DIR not in sys.path:
    sys.path.insert(0, _UNIT_DIR)

from vip_fvs.personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian
from vip_fvs.personal_model_ipc import ReleaseIdentity


def _route_worker(connection, pid_path: str):
    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        message = connection.recv()
        if message.get("kind") == "close":
            return
        if "slow" in message.get("texts", []):
            time.sleep(.25)
        connection.send({"kind": "result", "result": {
            "vectors": [[1.0, 0.0] for _ in message.get("texts", [])],
        }})


@pytest.fixture
def short_socket_dir(tmp_path: Path):
    if len(str(tmp_path / "owner.sock").encode("utf-8")) <= 95:
        yield tmp_path
        return
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-") as td:
        sock_dir = Path(td)
        os.chmod(sock_dir, 0o700)
        info = sock_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700
        yield sock_dir


def test_bridge_and_mcp_executor_routes_share_one_owner_concurrently(tmp_path, short_socket_dir):
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.mcp_tools import build_personal_local_library_search_tool
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )

    root = tmp_path / "state"
    root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"generated identity")
    auth_value = _authorization(_root=root, _direct_path=identity_path)
    raw = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    desktop_session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "desktop-session", initialize=True,
    )
    mcp_session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "mcp-session", initialize=True,
    )

    release = ReleaseIdentity("synthetic-video-profile", "r1", "a" * 64)
    sock_path = short_socket_dir / "owner.sock"
    guardian = WorkerGuardian(tmp_path / "owner.lock", _route_worker, (str(tmp_path / "worker.pid"),))
    controller = None
    desktop_client = None
    mcp_client = None
    bridge = None
    try:
        controller = PersonalModelController(sock_path, guardian, release)
        desktop_client = PersonalModelExecutionClient(sock_path, release, client_id="desktop")
        mcp_client = PersonalModelExecutionClient(sock_path, release, client_id="mcp")
        entered = {"desktop": threading.Event(), "mcp": threading.Event()}
        result_ids: dict[str, str] = {}

        class OwnerBackedExecutor:
            def __init__(self, name, client):
                self.name, self.client = name, client

            def execute(self, lease):
                vectors = self.client.embed_texts((lease.query,), timeout=3)
                assert vectors == [[1.0, 0.0]]
                entered[self.name].set()
                lease.construction_gate.claim_constructor()
                lease.construction_gate.record_constructor_completion()
                lease.record_outcome("COMPLETED", constructor_entries=1,
                    query_encoding_attempts=1, query_encoding_successes=1)
                result = PersonalLocalLibrarySearchResult(
                    query_id=lease.query_id,
                    snapshot_sha256=lease.snapshot_sha256,
                    query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                    compatibility_sha256=auth_value["compatibility_sha256"],
                    hits=(PersonalLocalLibrarySearchHit(
                        rank=1, score=.75, generation_id="generation-generated",
                        revision_id="revision-generated", row_id=1, expected_ordinal=0,
                        window_fingerprint="window-generated", occurrence_id="occurrence-generated",
                        source_revision_id="source-revision-generated", source_sha256="b" * 64,
                        stream_index=0, start_pts=1001, end_pts_exclusive=2003,
                        timebase_num=1001, timebase_den=30000,
                        processor_receipt={"processor_id": "generated"},
                        policy={"sampling_policy_id": "generated"},
                    ),),
                )
                result_ids[self.name] = result.query_id
                return result

        bridge = BridgeServer(object(), personal_local_library_search_session=desktop_session,
            personal_local_library_search_executor=OwnerBackedExecutor("desktop", desktop_client))
        mcp_tool = build_personal_local_library_search_tool(
            mcp_session, OwnerBackedExecutor("mcp", mcp_client),
        )
        request = json.dumps({"protocol_version": 1, "request_id": "desktop-call",
            "operation": "search_personal_local_library",
            "arguments": {"query": "desktop query", "top_k": 1}}).encode()

        def call_bridge():
            return json.loads(bridge.handle_line(request))

        with ThreadPoolExecutor(max_workers=2) as pool:
            desktop_future = pool.submit(call_bridge)
            mcp_future = pool.submit(mcp_tool, query="mcp query", top_k=1)
            desktop = desktop_future.result(timeout=8)
            mcp = mcp_future.result(timeout=8)

        assert desktop["status"] == "OK"
        assert mcp["status"] == "OK"
        assert entered["desktop"].is_set() and entered["mcp"].is_set()
        assert result_ids["desktop"] != result_ids["mcp"]
        worker_pid = int((tmp_path / "worker.pid").read_text())
        assert guardian.lifecycle == "READY"
        for response in (desktop["result"], mcp):
            hit = response["hits"][0]
            assert (hit["start_pts"], hit["end_pts_exclusive"],
                    hit["timebase_num"], hit["timebase_den"]) == (1001, 2003, 1001, 30000)
            assert hit["generation_id"] == "generation-generated"
            assert hit["revision_id"] == "revision-generated"
        with ThreadPoolExecutor(max_workers=1) as pool:
            disconnected = pool.submit(desktop_client.embed_texts, ("slow",), timeout=2)
            deadline = time.monotonic() + 1
            while desktop_client.active_request_id is None and time.monotonic() < deadline:
                time.sleep(.005)
            assert desktop_client.active_request_id is not None
            desktop_client.close()
            with pytest.raises(PersonalModelExecutionError):
                disconnected.result(timeout=2)
        assert mcp_client.embed_texts(("after desktop close",), timeout=2) == [[1.0, 0.0]]
        assert int((tmp_path / "worker.pid").read_text()) == worker_pid
        assert guardian.lifecycle == "READY"
    finally:
        if bridge is not None:
            bridge.close()
        mcp_session.close()
        if desktop_client is not None:
            desktop_client.close()
        if mcp_client is not None:
            mcp_client.close()
        if controller is not None:
            controller.close()
        guardian.close()
