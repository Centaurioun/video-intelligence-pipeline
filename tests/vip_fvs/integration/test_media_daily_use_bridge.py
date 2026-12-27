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
