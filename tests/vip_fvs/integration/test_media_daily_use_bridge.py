from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

_UNIT_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "unit"
sys.path.insert(0, str(_UNIT_FIXTURE_DIR))
_media_fixtures = __import__("test_media_presentation")


def _manifest_context(tmp_path: Path, count: int = 101):
    entries = tuple(SimpleNamespace(
        occurrence_id=f"occ-{index:03}",
        occurrence_identity_state="VERIFIED",
        revision_id=f"rev-{index:03}",
        source_sha256=f"{index + 1:064x}",
        selected_stream_index=0,
        source_path=(tmp_path / f"source-{index:03}.mp4") if index < count - 1 else None,
        display_name=f"source-{index:03}.mp4",
    ) for index in range(count))
    manifest = SimpleNamespace(entries=entries, manifest_digest="a" * 64)
    index_root = tmp_path / "index"
    index_root.mkdir(exist_ok=True)
    return SimpleNamespace(manifest=manifest, index_root=index_root, preview_cache_root=None)


def _workspace(context, tmp_path):
    from vip_fvs.desktop_workspace import DesktopWorkspace

    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3")
    workspace._index_binding = lambda: None
    return workspace


def _request(server, operation="media_status", arguments=None):
    line = json.dumps({
        "protocol_version": 1,
        "request_id": "status-1",
        "operation": operation,
        "arguments": {} if arguments is None else arguments,
    }, separators=(",", ":")).encode()
    return json.loads(server.handle_line(line))


def _server(context, workspace, service=None):
    from vip_fvs.bridge import BridgeServer

    server = BridgeServer(context, media_presentation_service=service)
    server._workspace = workspace
    return server


def test_metadata_catalog_is_discoverable_without_media_service_and_status_remains_authority_gated(tmp_path):
    context = _manifest_context(tmp_path, count=2)
    workspace = _workspace(context, tmp_path)
    server = _server(context, workspace)
    try:
        assert "media_status" in server.operations
        assert "media_catalog" in server.operations
        assert not {"media_accept_snapshot", "media_manifest", "media_image"} & server.operations
        response = _request(server, "media_catalog", {"filter": {}, "limit": 1, "offset": 0})
        assert response["status"] == "OK"
        assert response["result"]["declared_count"] == 2
        assert response["result"]["filtered_count"] == 2
        assert response["result"]["offset"] == 0
        assert response["result"]["limit"] == 1
        assert response["result"]["next_offset"] == 1
        assert response["result"]["scope"] == {
            "basis": "CURRENT_MANIFEST", "declared_entry_count": 2,
            "archive_coverage_state": "NOT_OBSERVED",
        }
        status = _request(server)
        assert status["status"] == "UNAVAILABLE"
        assert status["result"] == {
            "status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED",
        }
        manifest = _request(server, "media_manifest", {
            "scope": {"kind": "SOURCE", "source": {
                "catalog_sha256": context.manifest.manifest_digest,
                "occurrence_id": "occ-000", "source_revision_id": "rev-000",
                "source_sha256": f"{1:064x}", "stream_index": 0,
            }}, "limit": 8, "offset": 0,
        })
        assert manifest["status"] == "ERROR"
        assert manifest["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
        malformed = _request(server, arguments={"unexpected": True})
        assert malformed["status"] == "ERROR"
        assert malformed["error_code"] == "BRIDGE_ARGUMENTS_INVALID"
        bad_numeric = _request(server, "media_catalog", {"filter": {}, "limit": 1.0, "offset": 0})
        assert bad_numeric["status"] == "ERROR"
        assert bad_numeric["error_code"] == "MEDIA_CATALOG_PAGE_INVALID"
        without_workspace = _server(context, None)
        try:
            assert "media_catalog" not in without_workspace.operations
        finally:
            without_workspace.close()
    finally:
        server.close()


def test_media_status_success_returns_full_metadata_summary_and_closed_eligibility(tmp_path, monkeypatch):
    context = _manifest_context(tmp_path, count=101)
    workspace = _workspace(context, tmp_path)
    workspace._index_state = lambda _entry: ("UNINDEXED", None, None)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    monkeypatch.setattr(Path, "read_bytes", lambda *_args, **_kwargs: (_ for _ in ()).throw(
        AssertionError("media_status must not read source bytes")))
    try:
        response = _request(server)
        assert response["status"] == "OK"
        result = response["result"]
        assert set(result) == {
            "status", "operation_eligibility", "declared_count", "presence_counts",
            "index_counts", "preview_counts", "scope", "coverage_state",
        }
        assert result["status"] == "OK"
        assert result["operation_eligibility"] == {
            "media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
            "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL",
            "media_prepare": "UNAVAILABLE",
        }
        assert result["declared_count"] == 101
        assert result["index_counts"] == {"UNINDEXED": 101}
        assert result["presence_counts"] == {"MISSING": 100, "UNKNOWN": 1}
        assert result["preview_counts"] == {"UNKNOWN": 101}
        assert result["scope"] == {
            "basis": "CURRENT_MANIFEST", "declared_entry_count": 101,
            "archive_coverage_state": "NOT_OBSERVED",
        }
        assert result["coverage_state"] == "UNKNOWN"
    finally:
        server.close()


def test_media_status_denies_expired_authority_before_projection(tmp_path, monkeypatch):
    from vip_fvs import media_presentation

    context = _manifest_context(tmp_path)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    validate_authority = media_presentation._validate_authority
    validation_calls = []

    def recording_validation(authority, *, purpose):
        validation_calls.append(purpose)
        return validate_authority(authority, purpose=purpose)

    monkeypatch.setattr(media_presentation, "_validate_authority", recording_validation)
    monkeypatch.setattr(media_presentation.time, "time", lambda: service.authority.expires_at + 1)
    calls = []
    workspace.media_catalog_summary = lambda: calls.append("projection") or {}
    try:
        response = _request(server)
        assert response["status"] == "ERROR"
        assert response["result"] == {"status": "ERROR", "error_code": "MEDIA_AUTHORITY_EXPIRED"}
        assert calls == []
        assert validation_calls == ["SUMMARY"]
    finally:
        server.close()


def test_media_status_preserves_non_expiry_authority_denial_code(tmp_path, monkeypatch):
    from vip_fvs import media_presentation

    context = _manifest_context(tmp_path)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    monkeypatch.setattr(media_presentation, "_validate_authority", lambda *_args, **_kwargs:
                        (_ for _ in ()).throw(media_presentation.MediaPresentationDenied(
                            "MEDIA_AUTHORITY_OPERATION_DENIED")))
    calls = []
    workspace.media_catalog_summary = lambda: calls.append("projection") or {}
    try:
        response = _request(server)
        assert response["status"] == "ERROR"
        assert response["result"] == {
            "status": "ERROR", "error_code": "MEDIA_AUTHORITY_OPERATION_DENIED",
        }
        assert calls == []
    finally:
        server.close()


def test_media_status_revalidates_expiry_after_projection_and_omits_partial_summary(tmp_path, monkeypatch):
    from vip_fvs import media_presentation

    context = _manifest_context(tmp_path)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    validate_authority = media_presentation._validate_authority
    validation_calls = []

    def recording_validation(authority, *, purpose):
        validation_calls.append(purpose)
        return validate_authority(authority, purpose=purpose)

    monkeypatch.setattr(media_presentation, "_validate_authority", recording_validation)
    clock = {"now": service.authority.expires_at - 1}
    monkeypatch.setattr(media_presentation.time, "time", lambda: clock["now"])

    def expire_during_projection():
        clock["now"] = service.authority.expires_at + 1
        return {"declared_count": 101}

    workspace.media_catalog_summary = expire_during_projection
    try:
        response = _request(server)
        assert response["status"] == "ERROR"
        assert response["result"] == {"status": "ERROR", "error_code": "MEDIA_AUTHORITY_EXPIRED"}
        assert "declared_count" not in response["result"]
        assert "operation_eligibility" not in response["result"]
        assert validation_calls == ["SUMMARY", "SUMMARY"]
    finally:
        server.close()


def test_index_manager_uses_full_manifest_counts_and_conservative_state(tmp_path, monkeypatch):
    from vip_fvs import multi_source_lifecycle

    context = _manifest_context(tmp_path, count=101)
    workspace = _workspace(context, tmp_path)
    workspace._index_binding = lambda: {
        "manifest_digest": context.manifest.manifest_digest,
        "generation_id": "generation-1", "space_id": "space-1",
    }
    workspace._index_state = lambda entry: (
        ("UNINDEXED", None, None) if entry is context.manifest.entries[100]
        else ("INDEXED", "generation-1", "space-1")
    )
    monkeypatch.setattr(multi_source_lifecycle, "plan_multi_source_reconciliation",
                        lambda *_args: SimpleNamespace(operations=()))
    try:
        result = workspace.index_manager()
        assert set(result) == {
            "status", "index_evidence_state", "generation_id", "semantic_space_id",
            "source_count", "reconciliation_preview", "mutation_capability", "activation_state",
        }
        assert result["source_count"] == 101
        assert result["index_evidence_state"] == "NOT_VERIFIED"
        assert result["reconciliation_preview"] == []
    finally:
        workspace.close()


def test_index_manager_empty_manifest_never_claims_bound(tmp_path, monkeypatch):
    from vip_fvs import multi_source_lifecycle

    context = _manifest_context(tmp_path, count=0)
    workspace = _workspace(context, tmp_path)
    workspace._index_binding = lambda: {
        "manifest_digest": context.manifest.manifest_digest,
        "generation_id": "generation-1", "space_id": "space-1",
    }
    monkeypatch.setattr(multi_source_lifecycle, "plan_multi_source_reconciliation",
                        lambda *_args: SimpleNamespace(operations=()))
    try:
        result = workspace.index_manager()
        assert result["source_count"] == 0
        assert result["index_evidence_state"] == "NOT_VERIFIED"
    finally:
        workspace.close()


def test_index_manager_preserves_bound_state_when_all_entries_are_indexed(tmp_path, monkeypatch):
    from vip_fvs import multi_source_lifecycle

    context = _manifest_context(tmp_path, count=3)
    workspace = _workspace(context, tmp_path)
    workspace._index_binding = lambda: {
        "manifest_digest": context.manifest.manifest_digest,
        "generation_id": "generation-1", "space_id": "space-1",
    }
    workspace._index_state = lambda _entry: ("INDEXED", "generation-1", "space-1")
    monkeypatch.setattr(multi_source_lifecycle, "plan_multi_source_reconciliation",
                        lambda *_args: SimpleNamespace(operations=()))
    try:
        result = workspace.index_manager()
        assert result["index_evidence_state"] == "BOUND"
        assert result["source_count"] == 3
    finally:
        workspace.close()


def test_media_status_metadata_only_path_does_not_prepare_decode_or_infer(tmp_path, monkeypatch):
    from vip_fvs import media_derivatives, media_presentation

    context = _manifest_context(tmp_path, count=2)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    monkeypatch.setattr(Path, "read_bytes", lambda *_args, **_kwargs: (_ for _ in ()).throw(
        AssertionError("source byte read")))
    monkeypatch.setattr(media_derivatives, "render_derivative", lambda *_args, **_kwargs: (_ for _ in ()).throw(
        AssertionError("image decode/render")))
    monkeypatch.setattr(media_presentation, "read_verified_prepared_sample",
                        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("prepare/read")))
    server._search = lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("inference/search"))
    workspace._media_metadata_lookup = lambda _context, entry: {
        "match_state": "MATCHED", "occurrence_id": entry.occurrence_id,
        "revision_id": entry.revision_id, "source_sha256": entry.source_sha256,
        "stream_index": entry.selected_stream_index, "index_state": "UNKNOWN",
    }
    try:
        result = _request(server)["result"]
        assert result["declared_count"] == 2
        assert result["index_counts"] == {"UNKNOWN": 2}
    finally:
        server.close()


def test_media_status_without_desktop_workspace_is_unavailable(tmp_path):
    context = _manifest_context(tmp_path, count=0)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, None, service)
    try:
        response = _request(server)
        assert response["status"] == "UNAVAILABLE"
        assert response["result"] == {
            "status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE",
        }
    finally:
        server.close()


def test_legacy_index_manager_route_and_media_prepare_hold_remain_unchanged(tmp_path):
    context = _manifest_context(tmp_path, count=1)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context, workspace, service)
    try:
        assert "media_prepare" not in server.operations
        prepared = _request(server, "media_prepare", {"scope": {"kind": "SOURCE"}})
        assert prepared["status"] == "ERROR"
        assert prepared["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
        legacy = _request(server, "index_manager")
        assert legacy["status"] == "OK"
        assert legacy["result"]["source_count"] == 1
    finally:
        server.close()


def test_d11_bridge_over_50_row_paging_and_missing_index_vs_zero_state(tmp_path):
    # >50-row paging via BridgeServer media_catalog and library
    (tmp_path / "full").mkdir()
    context_105 = _manifest_context(tmp_path / "full", count=105)
    workspace = _workspace(context_105, tmp_path / "full")
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = _server(context_105, workspace, service)
    try:
        p1 = _request(server, "media_catalog", {"filter": {}, "limit": 50, "offset": 0})["result"]
        p2 = _request(server, "media_catalog", {"filter": {}, "limit": 50, "offset": 50})["result"]
        p3 = _request(server, "media_catalog", {"filter": {}, "limit": 50, "offset": 100})["result"]
        assert p1["declared_count"] == 105 and p1["next_offset"] == 50 and len(p1["items"]) == 50
        assert p2["next_offset"] == 100 and len(p2["items"]) == 50
        assert p3["next_offset"] is None and len(p3["items"]) == 5
        assert p1["index_counts"] == {"UNVERIFIED": 105}

        lib1 = _request(server, "library", {"limit": 50, "offset": 0})["result"]
        lib2 = _request(server, "library", {"limit": 50, "offset": 50})["result"]
        lib3 = _request(server, "library", {"limit": 50, "offset": 100})["result"]
        assert lib1["total"] == 105 and len(lib1["sources"]) == 50
        assert len(lib2["sources"]) == 50 and len(lib3["sources"]) == 5
        assert lib1["sources"][0]["index_evidence_state"] == "UNVERIFIED"

        mgr = _request(server, "index_manager")["result"]
        assert mgr["source_count"] == 105
        assert mgr["index_evidence_state"] == "NOT_VERIFIED"
    finally:
        server.close()

    # Zero-source manifest vs missing-index populated manifest
    (tmp_path / "zero").mkdir()
    zero_ctx = _manifest_context(tmp_path / "zero", count=0)
    zero_ws = _workspace(zero_ctx, tmp_path / "zero")
    zero_srv = _server(zero_ctx, zero_ws, service)
    try:
        z_status = _request(zero_srv)["result"]
        assert z_status["declared_count"] == 0 and z_status["index_counts"] == {}
        z_mgr = _request(zero_srv, "index_manager")["result"]
        assert z_mgr["source_count"] == 0 and z_mgr["index_evidence_state"] == "NOT_VERIFIED"
    finally:
        zero_srv.close()


def test_bridge_request_envelope_and_stdio_framing_characterization(tmp_path):
    import io
    from vip_fvs.bridge import MAX_LINE_BYTES, PROTOCOL_VERSION, run_stdio

    context = _manifest_context(tmp_path, count=1)
    workspace = _workspace(context, tmp_path)
    server = _server(context, workspace)
    try:
        # Non-bytes or overlong line
        overlong = json.loads(server.handle_line(b"x" * (MAX_LINE_BYTES + 1)))
        assert overlong == {
            "protocol_version": PROTOCOL_VERSION,
            "request_id": None,
            "status": "ERROR",
            "error_code": "BRIDGE_REQUEST_TOO_LARGE",
        }
        assert json.loads(server.handle_line("not-bytes"))["error_code"] == "BRIDGE_REQUEST_TOO_LARGE"

        # Invalid UTF-8, invalid JSON, duplicate JSON keys, wrong envelope keys
        for bad_line in (
            b"\xff\xfe",
            b"{bad",
            b'{"protocol_version":1,"protocol_version":1,"request_id":"r1","operation":"library","arguments":{}}',
            b'[]',
            b'{"protocol_version":1,"request_id":"r1","operation":"library"}',
            b'{"protocol_version":1,"request_id":"r1","operation":"library","arguments":{},"extra":1}',
        ):
            err = json.loads(server.handle_line(bad_line))
            assert err["status"] == "ERROR"
            assert err["request_id"] is None
            assert err["error_code"] == "BRIDGE_REQUEST_INVALID"

        # Invalid request_id values
        for bad_id in ("", 123, "bad id", "a" * 65):
            err = json.loads(server.handle_line(json.dumps({
                "protocol_version": PROTOCOL_VERSION,
                "request_id": bad_id,
                "operation": "library",
                "arguments": {},
            }).encode()))
            assert err["request_id"] is None
            assert err["error_code"] == "BRIDGE_REQUEST_ID_INVALID"

        # Unsupported protocol_version preserves valid request_id
        for bad_ver in (True, 2, "1", None):
            err = json.loads(server.handle_line(json.dumps({
                "protocol_version": bad_ver,
                "request_id": "ver-1",
                "operation": "library",
                "arguments": {},
            }).encode()))
            assert err["request_id"] == "ver-1"
            assert err["error_code"] == "BRIDGE_PROTOCOL_VERSION_UNSUPPORTED"

        # Unsupported operation or non-dict arguments
        for op, args in (("nope", {}), (123, {}), ("library", [])):
            err = json.loads(server.handle_line(json.dumps({
                "protocol_version": PROTOCOL_VERSION,
                "request_id": "op-1",
                "operation": op,
                "arguments": args,
            }).encode()))
            assert err["request_id"] == "op-1"
            assert err["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"

        # run_stdio: CRLF request, overlong line draining, and EOF without newline
        valid_req = json.dumps({
            "protocol_version": PROTOCOL_VERSION,
            "request_id": "stdio-1",
            "operation": "library",
            "arguments": {},
        }, separators=(",", ":")).encode() + b"\r\n"
        too_large_req = (b"z" * (MAX_LINE_BYTES + 25)) + b"\n"
        unterminated_req = b'{"protocol_version":1'
        stdin = io.BytesIO(valid_req + too_large_req + unterminated_req)
        stdout = io.BytesIO()
        run_stdio(server, stdin=stdin, stdout=stdout)
        lines = [json.loads(raw) for raw in stdout.getvalue().splitlines()]
        assert len(lines) == 3
        assert lines[0]["request_id"] == "stdio-1" and lines[0]["status"] == "OK"
        assert lines[1]["request_id"] is None and lines[1]["error_code"] == "BRIDGE_REQUEST_TOO_LARGE"
        assert lines[2]["request_id"] is None and lines[2]["error_code"] == "BRIDGE_REQUEST_INVALID"
    finally:
        server.close()


def test_bridge_dispatch_validation_and_status_normalization_characterization(tmp_path):
    from vip_fvs.bridge import BridgeServer, MAX_LINE_BYTES

    context = _manifest_context(tmp_path, count=1)
    workspace = _workspace(context, tmp_path)
    server = _server(context, workspace)
    try:
        # Unconfigured operations return explicit UNAVAILABLE codes
        assert _request(server, "search_hybrid", {"query": "q"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "HYBRID_SEARCH_UNCONFIGURED", "candidates": [],
        }
        assert _request(server, "search_video", {"query": "q"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "VIDEO_SEARCH_UNCONFIGURED", "hits": [],
        }
        assert _request(server, "search_by_image", {"reference_id": "ref"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "IMAGE_REFERENCE_DISABLED", "hits": [],
        }
        assert _request(server, "inspect_visual_evidence", {"candidates": [{"a": 1}]})["result"] == {
            "status": "UNAVAILABLE", "error_code": "VISUAL_RAG_UNCONFIGURED",
        }
        assert _request(server, "search_personal_local", {"query": "q"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_SESSION_UNAVAILABLE", "hits": [],
        }
        assert "search_video_v2" not in server.operations
        assert _request(server, "search_video_v2", {"query": "q"})["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
        assert "search_personal_local_library" in server.operations
        assert _request(server, "search_personal_local_library", {"query": "q"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE", "hits": [],
        }

        # Argument validation errors across operations
        bad_cases = (
            ("search", {}),
            ("search", {"query": "q", "extra": 1}),
            ("search_hybrid", {"query": 123}),
            ("search_hybrid", {"query": "q", "top_k": True}),
            ("search_hybrid", {"query": "q", "per_query_top_k": "2"}),
            ("search_video", {"query": 1}),
            ("search_video", {"query": "q", "top_k": False}),
            ("search_personal_local", {"query": "q", "top_k": 0}),
            ("search_personal_local", {"query": "q", "top_k": 101}),
            ("search_by_image", {"reference_id": 123}),
            ("search_by_image", {"reference_id": "r", "top_k": 0}),
            ("inspect_visual_evidence", {"candidates": []}),
            ("inspect_visual_evidence", {"candidates": [{"a": 1}] * 5}),
            ("inspect_visual_evidence", {"candidates": ["not-dict"]}),
            ("inspect_visual_evidence", {"candidates": [{"a": 1}], "include_images": "yes"}),
            ("inspect_visual_evidence", {"candidates": [{"a": 1}], "request_source_context_preview": 1}),
            ("collection_seek_request", {"collection_id": "", "selection_id": "s1"}),
            ("collection_seek_request", {"collection_id": "c1", "selection_id": 2}),
            ("source_identity_playback", {"occurrence_id": "occ", "source_revision_id": ""}),
            ("similarity", {"candidate_ref": "ref"}),
        )
        for op, args in bad_cases:
            resp = _request(server, op, args)
            assert resp["status"] == "ERROR", (op, args, resp)
            assert resp["error_code"] == "BRIDGE_ARGUMENTS_INVALID", (op, args, resp)

        for op, args in (("library", {"limit": True}), ("collection_list", {"offset": "0"})):
            resp = _request(server, op, args)
            assert resp["status"] == "ERROR", (op, args, resp)
            assert resp["result"] == {"status": "ERROR", "error_code": "BRIDGE_ARGUMENTS_INVALID"}

        # Status normalization for HYBRID/DENSE_ONLY/SPARSE_ONLY/ABSTAIN and invalid handler status
        for raw_status, outer_status in (
            ("HYBRID", "OK"), ("DENSE_ONLY", "OK"), ("SPARSE_ONLY", "OK"), ("ABSTAIN", "NO_MATCH"),
        ):
            server._search = lambda *_a, s=raw_status: {"status": s, "candidates": []}
            resp = _request(server, "search", {"query": "q"})
            assert resp["status"] == outer_status
            assert resp["result"]["status"] == raw_status

        server._search = lambda *_a: {"status": "BOGUS"}
        assert _request(server, "search", {"query": "q"})["error_code"] == "BRIDGE_HANDLER_RESPONSE_INVALID"

        # Response encoding limits & non-serializable fallback
        server._search = lambda *_a: {"status": "OK", "blob": "x" * MAX_LINE_BYTES}
        assert _request(server, "search", {"query": "q"})["error_code"] == "BRIDGE_RESPONSE_TOO_LARGE"
        server._search = lambda *_a: {"status": "OK", "bad": object()}
        assert _request(server, "search", {"query": "q"})["error_code"] == "BRIDGE_INTERNAL_ERROR"

        server._visual_rag_max_serialized_bytes = 256
        server._inspect_visual_evidence = lambda **_kw: {"status": "OK", "blob": "x" * 300}
        assert _request(server, "inspect_visual_evidence", {"candidates": [{"a": 1}]})["error_code"] == "VISUAL_RAG_BUDGET_EXCEEDED"

        # _desktop exception mapping
        workspace.collection_detail = lambda _cid: (_ for _ in ()).throw(ValueError("CUSTOM_ERR:detail"))
        assert _request(server, "collection_detail", {"collection_id": "c1"})["result"] == {
            "status": "ERROR", "error_code": "CUSTOM_ERR",
        }
        workspace.collection_detail = lambda _cid: (_ for _ in ()).throw(ValueError("freeform lowercase"))
        assert _request(server, "collection_detail", {"collection_id": "c1"})["result"] == {
            "status": "ERROR", "error_code": "BRIDGE_REQUEST_INVALID",
        }
        workspace.collection_detail = lambda _cid: (_ for _ in ()).throw(RuntimeError("db gone"))
        assert _request(server, "collection_detail", {"collection_id": "c1"})["result"] == {
            "status": "UNAVAILABLE", "error_code": "DESKTOP_WORKSPACE_UNAVAILABLE",
        }

        # source_playback / cached_preview error mapping
        server._source_playback = lambda ref: __import__("vip_fvs.bridge", fromlist=["_source_playback_response"])._source_playback_response(
            lambda _ctx, _ref: (_ for _ in ()).throw(ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED:stale")),
            context, ref,
        )
        pb_err = _request(server, "source_playback", {"candidate_ref": "c"})
        assert pb_err["status"] == "ERROR" and pb_err["result"]["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"

        pv_err = _request(server, "cached_preview", {"candidate_ref": "c", "preview_kind": "CONTACT_SHEET"})
        assert pv_err["status"] == "UNAVAILABLE" and pv_err["result"]["error_code"] == "CACHED_PREVIEW_UNAVAILABLE"

        # local_v2_session enablement + search_video_v2
        class V2Session:
            def __init__(self):
                self.closed = False
            def search(self, query, *, top_k=10):
                return {"status": "OK", "query": query, "top_k": top_k, "hits": []}
            def close(self):
                self.closed = True

        v2 = V2Session()
        v2_srv = BridgeServer(context, local_v2_session=v2)
        try:
            assert "search_video_v2" in v2_srv.operations
            v2_resp = _request(v2_srv, "search_video_v2", {"query": "dance", "top_k": 3})
            assert v2_resp["status"] == "OK"
            assert v2_resp["result"] == {"status": "OK", "query": "dance", "top_k": 3, "hits": []}
        finally:
            v2_srv.close()
        assert v2.closed is True
    finally:
        server.close()


def test_media_dispatch_and_registry_characterization(tmp_path):
    import base64
    from vip_fvs.bridge import BridgeServer, MAX_LINE_BYTES, PROTOCOL_VERSION
    from vip_fvs.media_presentation_contracts import HitKey

    context = _manifest_context(tmp_path, count=1)
    workspace = _workspace(context, tmp_path)
    service, *_ = _media_fixtures._fixture(tmp_path / "authority")
    server = BridgeServer(context, media_presentation_service=service)
    server._workspace = workspace

    class DummyPersonalLibSession:
        def close(self):
            pass

    server._personal_local_library_search_session = DummyPersonalLibSession()
    try:
        query = "ballet jump"
        query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
        snapshot_sha = "b" * 64
        compat_sha = "c" * 64
        hit_key = HitKey(
            query_id="q-1", query_sha256=query_sha, snapshot_sha256=snapshot_sha,
            compatibility_sha256=compat_sha, generation_id="gen-1", revision_id="rev-1",
            row_id=0, expected_ordinal=0, window_fingerprint="d" * 64,
            occurrence_id="occ-000", source_revision_id="rev-000",
            source_sha256=f"{1:064x}", stream_index=0, start_pts=0,
            end_pts_exclusive=100, timebase_num=1, timebase_den=30,
        )
        hit_row = {
            **{k: v for k, v in hit_key.to_dict().items()
               if k not in {"query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"}},
            "rank": 1,
            "score": 0.9,
            "processor_receipt": {"id": "p"},
            "policy": {"id": "pol"},
            "evidence_class": "MATCHED",
            "binding_eligible": False,
        }
        staged_response = {
            "protocol_version": PROTOCOL_VERSION,
            "request_id": "lib-1",
            "status": "OK",
            "result": {
                "query_id": "q-1",
                "snapshot_sha256": snapshot_sha,
                "query_sha256": query_sha,
                "compatibility_sha256": compat_sha,
                "hits": [hit_row],
            },
        }
        encoded = json.dumps(staged_response, separators=(",", ":")).encode("utf-8") + b"\n"
        # Mismatched query digest does not stage
        server._accepted_media_hits.stage_response(staged_response, encoded, query="wrong query")
        assert server._accepted_media_hits._staged == {}

        # Invalid ack format vs unstaged ack
        bad_ack = _request(server, "media_accept_snapshot", {
            "query_id": "", "query_sha256": query_sha,
            "snapshot_sha256": snapshot_sha, "compatibility_sha256": compat_sha,
        })
        assert bad_ack["result"] == {"status": "ERROR", "error_code": "MEDIA_ACK_INVALID"}

        unstaged_ack = _request(server, "media_accept_snapshot", {
            "query_id": "q-1", "query_sha256": query_sha,
            "snapshot_sha256": snapshot_sha, "compatibility_sha256": compat_sha,
        })
        assert unstaged_ack["result"] == {"status": "ERROR", "error_code": "MEDIA_ACK_NOT_STAGED"}

        # Valid stage + ack + resolve_hit + verify
        server._accepted_media_hits.stage_response(staged_response, encoded, query=query)
        ack = _request(server, "media_accept_snapshot", {
            "query_id": "q-1", "query_sha256": query_sha,
            "snapshot_sha256": snapshot_sha, "compatibility_sha256": compat_sha,
        })
        assert ack["result"] == {"status": "OK", "query_id": "q-1", "accepted_hit_count": 1}
        assert server._accepted_media_hits.resolve_hit(hit_key) is True
        candidate = server._accepted_media_hits.resolve_window_reference(hit_key)
        verified = server._accepted_media_hits.verify(candidate)
        assert verified.hit_key == hit_key

        # Unacknowledged WINDOW hit refused by media_manifest
        other_hit = hit_key.to_dict()
        other_hit["row_id"] = 99
        unack_manifest = _request(server, "media_manifest", {
            "scope": {"kind": "WINDOW", "hit": other_hit}, "limit": 8, "offset": 0,
        })
        assert unack_manifest["result"] == {"status": "ERROR", "error_code": "MEDIA_HIT_UNACKNOWLEDGED"}

        # media_image paging, commitment mismatch, rendition unavailable, too large, and success
        source_scope = {"kind": "SOURCE", "source": {
            "catalog_sha256": context.manifest.manifest_digest,
            "occurrence_id": "occ-000", "source_revision_id": "rev-000",
            "source_sha256": f"{1:064x}", "stream_index": 0,
        }}
        bad_deriv = _request(server, "media_image", {"scope": source_scope, "derivative_id": ""})
        assert bad_deriv["result"] == {"status": "ERROR", "error_code": "MEDIA_DERIVATIVE_ID_INVALID"}

        pages = [
            {
                "manifest_commitment_sha256": "e" * 64,
                "samples": [{"derivative_id": "d1", "sample_id": "s1", "profile": "thumb", "media_state": "READY"}],
                "next_offset": 8,
            },
            {
                "manifest_commitment_sha256": "f" * 64,
                "samples": [],
                "next_offset": None,
            },
        ]
        server._media_presentation = type("StubMedia", (), {
            "manifest": lambda _self, _scope, _limit, offset: pages[0 if offset == 0 else 1],
            "image": lambda _self, _scope, _sid, _prof, _comm: {"image_bytes": b"jpeg-bytes"},
        })()
        changed = _request(server, "media_image", {"scope": source_scope, "derivative_id": "d1"})
        assert changed["result"] == {"status": "ERROR", "error_code": "MEDIA_MANIFEST_CHANGED"}

        pages[1]["manifest_commitment_sha256"] = "e" * 64
        missing_rendition = _request(server, "media_image", {"scope": source_scope, "derivative_id": "missing"})
        assert missing_rendition["result"] == {"status": "ERROR", "error_code": "MEDIA_RENDITION_UNAVAILABLE"}

        ok_img = _request(server, "media_image", {"scope": source_scope, "derivative_id": "d1"})
        assert ok_img["status"] == "OK"
        assert base64.b64decode(ok_img["result"]["image_bytes_base64"]) == b"jpeg-bytes"
        assert ok_img["result"]["image_byte_length"] == 10

        server._media_presentation = type("LargeMedia", (), {
            "manifest": lambda _self, _scope, _limit, _offset: {
                "manifest_commitment_sha256": "e" * 64,
                "samples": [{"derivative_id": "d1", "sample_id": "s1", "profile": "thumb", "media_state": "READY"}],
                "next_offset": None,
            },
            "image": lambda _self, _scope, _sid, _prof, _comm: {"image_bytes": b"x" * (40 * 1024 + 1)},
        })()
        too_large = _request(server, "media_image", {"scope": source_scope, "derivative_id": "d1"})
        assert too_large["result"] == {"status": "ERROR", "error_code": "MEDIA_IMAGE_TOO_LARGE"}
        assert MAX_LINE_BYTES == 65_536
    finally:
        server.close()
