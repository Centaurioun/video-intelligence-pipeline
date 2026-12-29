from __future__ import annotations

import hashlib
import json

from vip_fvs.bridge import BridgeServer


def test_actual_pilot_search_and_registry_staging_characterization(tmp_path, monkeypatch):
    class PilotSession:
        def __init__(self):
            self.closed = False
        def close(self):
            self.closed = True

    def rpc(srv, req_id, op, args):
        return json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": req_id,
            "operation": op,
            "arguments": args,
        }, separators=(",", ":")).encode()))

    # Unconfigured omits operation from server.operations -> BRIDGE_OPERATION_UNSUPPORTED
    unconfigured = BridgeServer(object())
    try:
        assert "search_actual_pilot_video" not in unconfigured.operations
        resp = rpc(unconfigured, "ap-unavail", "search_actual_pilot_video", {"query": "ballet"})
        assert resp["status"] == "ERROR"
        assert resp["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
    finally:
        unconfigured.close()

    session = PilotSession()
    srv = BridgeServer(object(), actual_pilot_retrieval_session=session)
    try:
        assert "search_actual_pilot_video" in srv.operations
        assert "media_accept_snapshot" in srv.operations

        query = "ballet turn"
        query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
        snapshot_sha = "1" * 64
        compat_sha = "2" * 64

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda _s, *, query, top_k=10: {
                "status": "OK",
                "runtime_mode": "REAL_EG2",
                "generation_id": "gen-ap",
                "revision_id": "rev-ap",
                "profile_fingerprint": compat_sha,
                "authority_receipt": {
                    "authority_id": "auth-ap-1",
                    "query_sha256": query_sha,
                    "admission_receipt_sha256": snapshot_sha,
                },
                "hits": [{
                    "rank": 1,
                    "score": 0.91,
                    "evidence_class": "MATCHED",
                    "window_fingerprint": "3" * 64,
                    "source_sha256": "4" * 64,
                    "stream_index": 0,
                    "start_pts": 10,
                    "end_pts_exclusive": 40,
                    "timebase_num": 1,
                    "timebase_den": 30,
                    "occurrence_bindings": [{
                        "occurrence_id": "occ-ap-1",
                        "source_revision_id": "src-rev-ap-1",
                        "authorization_ref": "auth-ref-1",
                        "temporal_binding_sha256": "5" * 64,
                    }],
                }],
            },
        )
        ok = rpc(srv, "ap-ok", "search_actual_pilot_video", {"query": query, "top_k": 3})
        assert ok["status"] == "OK"
        assert ok["result"]["media_accept_snapshot"] == {
            "query_id": "auth-ap-1",
            "query_sha256": query_sha,
            "snapshot_sha256": snapshot_sha,
            "compatibility_sha256": compat_sha,
        }
        ack = rpc(srv, "ap-ack", "media_accept_snapshot", ok["result"]["media_accept_snapshot"])
        assert ack["status"] == "OK"
        assert ack["result"] == {"status": "OK", "query_id": "auth-ap-1", "accepted_hit_count": 1}

        # Structured ValueError vs freeform ValueError vs unexpected Exception
        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("PILOT_BUDGET_EXCEEDED:limit")),
        )
        err1 = rpc(srv, "ap-err1", "search_actual_pilot_video", {"query": query})
        assert err1["result"] == {"status": "ERROR", "error_code": "PILOT_BUDGET_EXCEEDED", "hits": []}

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(ValueError("lowercase failure")),
        )
        err2 = rpc(srv, "ap-err2", "search_actual_pilot_video", {"query": query})
        assert err2["result"] == {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}

        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("boom")),
        )
        err3 = rpc(srv, "ap-err3", "search_actual_pilot_video", {"query": query})
        assert err3["result"] == {"status": "ERROR", "error_code": "ACTUAL_PILOT_RETRIEVAL_FAILED", "hits": []}
    finally:
        srv.close()
    assert session.closed is True


def test_search_by_video_commit_and_discard_on_encode_overflow_characterization():
    from vip_fvs.bridge import MAX_LINE_BYTES

    events = []

    class VideoSearchStub:
        def __init__(self, payload):
            self.payload = payload

        def __call__(self, *, reference_id, top_k):
            return self.payload

        def commit_session_history(self):
            events.append("commit")

        def discard_session_history(self):
            events.append("discard")

    server = BridgeServer(object())
    try:
        server._search_by_video = VideoSearchStub({"status": "OK", "hits": []})
        ok = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "v-ok",
            "operation": "search_by_video", "arguments": {"reference_id": "ref-1"},
        }).encode()))
        assert ok["status"] == "OK"
        assert events == ["commit"]

        events.clear()
        server._search_by_video = VideoSearchStub({"status": "OK", "hits": ["x" * MAX_LINE_BYTES]})
        overflow = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "v-big",
            "operation": "search_by_video", "arguments": {"reference_id": "ref-1"},
        }).encode()))
        assert overflow["status"] == "ERROR"
        assert overflow["error_code"] == "BRIDGE_RESPONSE_TOO_LARGE"
        assert events == ["discard"]
    finally:
        server.close()


def test_bridge_startup_validation_characterization(tmp_path):
    import argparse
    from tests.vip_fvs.integration.test_desktop_shared_retrieval import _build_desktop_fixtures
    from vip_fvs.bridge import _build_server, main

    fx = _build_desktop_fixtures(tmp_path / "workspace")
    # Missing --collections-db via _build_server
    try:
        _build_server(argparse.Namespace(collections_db=None))
    except ValueError as exc:
        assert str(exc) == "COLLECTION_STORE_REQUIRED"
    else:
        raise AssertionError("expected COLLECTION_STORE_REQUIRED")

    # Outside index root
    outside_db = tmp_path / "outside.sqlite3"
    outside_db.touch()
    rc = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(outside_db),
        "--fake-embedder",
    ])
    assert rc == 2

    # Missing runtime mode (--fake-embedder omitted and no real-eg2)
    rc_no_mode = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(fx["collections_db"]),
    ])
    assert rc_no_mode == 2

    # Incomplete media presentation flags
    rc_media_flags = main([
        "--manifest", str(fx["manifest_path"]),
        "--index-root", str(fx["index_root"]),
        "--collections-db", str(fx["collections_db"]),
        "--fake-embedder",
        "--media-presentation-config", str(fx["manifest_path"]),
    ])
    assert rc_media_flags == 2
