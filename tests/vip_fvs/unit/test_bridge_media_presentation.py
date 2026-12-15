from __future__ import annotations

import json
import hashlib

from vip_fvs.bridge import MAX_LINE_BYTES, MediaAcceptedHitRegistry


def _hit():
    return {
        "generation_id": "g", "revision_id": "r", "row_id": 1, "expected_ordinal": 0,
        "window_fingerprint": "a" * 64, "occurrence_id": "o", "source_revision_id": "sr",
        "source_sha256": "b" * 64, "stream_index": 0, "start_pts": 0,
        "end_pts_exclusive": 100, "timebase_num": 1, "timebase_den": 1000,
        "rank": 1, "score": 0.8, "processor_receipt": {"processor_id": "fixture"},
        "policy": {"policy_id": "fixture"}, "evidence_class": "MATCHED", "binding_eligible": False,
    }


_QUERY = "submitted second query"
_QUERY_SHA = hashlib.sha256(_QUERY.encode()).hexdigest()


def _response(query_id: str, hit=None, *, query=_QUERY, status="OK"):
    hits = [] if hit == [] else [_hit() if hit is None else hit]
    return {"protocol_version": 1, "request_id": "q", "status": status, "result": {
        "status": status, "operation": "personal-local-library-search", "query_id": query_id,
        "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "snapshot_sha256": "d" * 64, "compatibility_sha256": "e" * 64,
        "hits": hits,
    }}


def _stage(registry, response, query="submitted second query"):
    wire = json.dumps(response, separators=(",", ":")).encode() + b"\n"
    registry.stage_response(response, wire, query=query)


def test_acknowledged_registry_replaces_only_after_exact_ack():
    registry = MediaAcceptedHitRegistry()
    a = _response("A")
    _stage(registry, a)
    assert registry.acknowledge("A", _QUERY_SHA, "d" * 64, "e" * 64)["accepted_hit_count"] == 1
    identity_a = next(iter(registry._acknowledged[("A", _QUERY_SHA)]["hits"].values()))["identity"]
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    b = _response("B")
    _stage(registry, b)
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    identity_b = next(iter(registry._staged[("B", _QUERY_SHA)]["hits"].values()))["identity"]
    key_a = type("K", (), {"to_dict": lambda self: identity_a})()
    key_b = type("K", (), {"to_dict": lambda self: identity_b})()
    assert not registry.resolve_hit(key_b)
    try:
        registry.acknowledge("B", _QUERY_SHA, "0" * 64, "e" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("wrong acknowledgement accepted")
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    registry.acknowledge("B", _QUERY_SHA, "d" * 64, "e" * 64)
    assert not registry.resolve_hit(key_a)
    assert registry.resolve_hit(key_b)


def test_registry_does_not_stage_error_or_oversized_wire_result():
    registry = MediaAcceptedHitRegistry()
    response = _response("A")
    wire = json.dumps(response).encode() + b"\n"
    registry.stage_response(response, wire, query=_QUERY)
    registry.stage_response(response, b"x" * (MAX_LINE_BYTES + 1), query=_QUERY)
    registry.acknowledge("A", _QUERY_SHA, "d" * 64, "e" * 64)
    registry.stage_response({**response, "status": "ERROR"}, wire, query=_QUERY)
    assert not registry._staged


def test_oversize_encoder_fallback_and_unacknowledged_search_keep_prior_hit():
    from vip_fvs.bridge import BridgeServer
    registry = MediaAcceptedHitRegistry()
    a = _response("A")
    _stage(registry, a)
    registry.acknowledge("A", _QUERY_SHA, "d" * 64, "e" * 64)
    prior = next(iter(registry._acknowledged[("A", _QUERY_SHA)]["hits"].values()))["identity"]
    b = _response("B")
    oversized = dict(b)
    oversized["result"] = {**b["result"], "unused": "z" * MAX_LINE_BYTES}
    wire_fallback = BridgeServer._encode(oversized)
    registry.stage_response(oversized, wire_fallback, query=_QUERY)
    _stage(registry, b)  # delivery happened; cancellation before ack leaves A active
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: prior})())
    assert not any(key[0] == "B" for key in registry._acknowledged)


def test_late_ack_for_older_delivered_search_is_rejected():
    registry = MediaAcceptedHitRegistry()
    _stage(registry, _response("A"))
    _stage(registry, _response("B"))
    try:
        registry.acknowledge("A", _QUERY_SHA, "d" * 64, "e" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("late acknowledgement promoted an older response")
    assert not registry._acknowledged


def test_registry_holds_exactly_one_staged_result():
    registry = MediaAcceptedHitRegistry()
    first = _response("first")
    second = _response("second")
    _stage(registry, first)
    _stage(registry, second)
    assert len(registry._staged) == 1


def test_staged_result_preserves_original_query_and_full_hit_provenance():
    registry = MediaAcceptedHitRegistry()
    second = _response("second")
    _stage(registry, second)
    staged = next(iter(registry._staged.values()))
    assert staged.get("query") == "submitted second query"
    assert "hits" in staged
    hit = next(iter(staged["hits"].values()))
    assert hit["identity"]["query_id"] == "second"
    assert hit["provenance"] == _hit()


def test_no_match_empty_snapshot_ack_and_wrong_ack_preserve_previous_result():
    registry = MediaAcceptedHitRegistry()
    _stage(registry, _response("A"))
    registry.acknowledge("A", _QUERY_SHA, "d" * 64, "e" * 64)
    prior = _window_scope("A").hit
    assert registry.resolve_hit(prior)
    no_match_query = "no match query"
    no_match_sha = hashlib.sha256(no_match_query.encode()).hexdigest()
    no_match = _response("B", hit=[], query=no_match_query, status="NO_MATCH")
    no_match["result"]["snapshot_sha256"] = "2" * 64
    no_match["result"]["compatibility_sha256"] = "3" * 64
    _stage(registry, no_match, query=no_match_query)
    assert len(registry._staged) == 1
    try:
        registry.acknowledge("B", no_match_sha, "9" * 64, "3" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("wrong empty-result acknowledgement accepted")
    assert registry.resolve_hit(prior)
    registry.acknowledge("B", no_match_sha, "2" * 64, "3" * 64)
    assert len(registry._acknowledged) == 1
    accepted = next(iter(registry._acknowledged.values()))
    assert accepted["query_id"] == "B" and accepted["hits"] == {}
    assert not registry.resolve_hit(prior)


def test_bridge_advertises_only_frozen_media_operation_names():
    from vip_fvs.bridge import BridgeServer
    server = BridgeServer.__new__(BridgeServer)
    server._local_v2_session = None
    server._search_by_video = None
    server._personal_local_library_search_session = None
    server._media_presentation = object()
    names = {name for name in server.operations if "media_" in name}
    assert names == {"media_accept_snapshot", "media_catalog", "media_manifest", "media_image", "media_status"}


def test_desktop_media_catalog_filters_full_t3_scope_before_page():
    from types import SimpleNamespace
    from vip_fvs.desktop_workspace import DesktopWorkspace
    entries = tuple(SimpleNamespace(
        occurrence_id=f"occ-{i:03}", occurrence_identity_state="VERIFIED", revision_id=f"r-{i:03}",
        source_sha256=f"{i+1:064x}", selected_stream_index=0, source_path=None,
        display_name=f"source-{i:03}.mp4") for i in range(101))
    context = SimpleNamespace(manifest=SimpleNamespace(entries=entries, manifest_digest="a" * 64))
    workspace = DesktopWorkspace.__new__(DesktopWorkspace)
    workspace.context = context
    workspace._media_metadata_lookup = lambda _context, entry: {
        "match_state": "MATCHED", "occurrence_id": entry.occurrence_id, "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256, "stream_index": 0,
        "index_state": "INDEXED" if entry is entries[-1] else "UNINDEXED"}
    workspace._media_preview_summary = lambda _context: {}
    catalog = getattr(workspace, "media_catalog", None)
    assert callable(catalog)
    result = catalog(filter={"index_state": "INDEXED"}, limit=1, offset=0)
    assert result["declared_count"] == 101 and result["filtered_count"] == 1
    assert result["items"][0]["label"] == "source-100.mp4"
    assert result["next_offset"] is None and result["coverage_state"] == "UNKNOWN"


def test_startup_media_config_is_paired_and_requires_verifier_issued_synthetic_authority(tmp_path):
    import hashlib
    import pytest
    from test_media_presentation import _fixture
    import vip_fvs.bridge as bridge

    loader = getattr(bridge, "_load_media_presentation_startup", None)
    assert callable(loader)
    assert loader(None, None, None) is None
    with pytest.raises(ValueError, match="MEDIA_CONFIG_FLAGS_INCOMPLETE"):
        loader("config.json", None, None)
    service, authority, config_raw, *_ = _fixture(tmp_path)
    path = tmp_path / "media-config.json"
    path.write_bytes(config_raw)
    digest = hashlib.sha256(config_raw).hexdigest()
    with pytest.raises(ValueError, match="MEDIA_AUTHORITY_UNVERIFIED"):
        loader(path, digest, None)
    with pytest.raises(ValueError, match="MEDIA_CONFIG_DIGEST_MISMATCH"):
        loader(path, "0" * 64, authority)
    configured = loader(path, digest, authority)
    assert configured.source_key.to_dict() == service.source_key.to_dict()


def _window_scope(query_id="A"):
    from vip_fvs.media_presentation_contracts import HitKey, MediaScope
    response = _response(query_id)
    hit = _hit()
    identity = {**{name: response["result"][name] for name in
                   ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")},
                **{name: hit[name] for name in (
                    "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint",
                    "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts",
                    "end_pts_exclusive", "timebase_num", "timebase_den")}}
    return MediaScope("WINDOW", hit=HitKey.from_dict(identity))


def test_all_window_media_operations_require_ack_before_any_service_access():
    from vip_fvs.bridge import BridgeServer

    class Service:
        def __init__(self):
            self.calls = []

        def manifest(self, *args):
            self.calls.append("manifest")
            return {"samples": [{"derivative_id": "d", "media_state": "READY", "sample_id": "s",
                                  "profile": "CARD"}], "physical_sample_count": 1, "rendition_count": 1,
                    "next_offset": None, "manifest_commitment_sha256": "f" * 64}

        def summary(self, *args):
            self.calls.append("summary")
            return {}

        @property
        def source_key(self):
            return type("Source", (), {"to_dict": lambda self: {}})()

    service = Service()
    server = BridgeServer.__new__(BridgeServer)
    server._media_presentation = service
    server._accepted_media_hits = MediaAcceptedHitRegistry()
    server._workspace = type("Workspace", (), {"media_source_metadata": lambda *_: {}})()
    scope = _window_scope().to_dict()
    operations = (
        ("media_accept_catalog", {"scope": scope}),
        ("media_accept_manifest", {"scope": scope, "limit": 8, "offset": 0}),
        ("media_accept_image", {"scope": scope, "derivative_id": "d"}),
    )
    for operation, arguments in operations:
        response = server._media_dispatch(operation, arguments)
        assert response.get("error_code") == "MEDIA_HIT_UNACKNOWLEDGED", (operation, response)
    assert service.calls == []


def test_matching_but_unacknowledged_hit_is_denied_before_manifest_service(tmp_path):
    from vip_fvs.bridge import BridgeServer
    from test_media_presentation import _fixture
    from vip_fvs.media_presentation_contracts import HitKey, MediaScope
    service, _, _, admitted, *_ = _fixture(tmp_path)
    admitted_window = admitted["windows"][0]
    physical = admitted_window["window"]
    scope = MediaScope("WINDOW", hit=HitKey(
        query_id="unacknowledged", query_sha256="a" * 64, snapshot_sha256="b" * 64,
        compatibility_sha256="c" * 64, generation_id="g", revision_id="r", row_id=0,
        expected_ordinal=0, window_fingerprint=admitted_window["window_fingerprint"],
        occurrence_id=service.source_key.occurrence_id,
        source_revision_id=service.source_key.source_revision_id,
        source_sha256=service.source_key.source_sha256, stream_index=physical["stream_index"],
        start_pts=physical["start_pts"], end_pts_exclusive=physical["end_pts_exclusive"],
        timebase_num=physical["timebase_num"], timebase_den=physical["timebase_den"]))
    assert service.manifest(scope, 8, 0)["scope"] == scope.to_dict()
    server = BridgeServer.__new__(BridgeServer)
    server._media_presentation = service
    server._accepted_media_hits = MediaAcceptedHitRegistry()
    server._workspace = None
    result = server._media_dispatch("media_accept_manifest", {"scope": scope.to_dict()})
    assert result["error_code"] == "MEDIA_HIT_UNACKNOWLEDGED"


def test_desktop_metadata_callback_uses_manifest_without_source_bytes():
    from types import SimpleNamespace
    from vip_fvs.desktop_workspace import DesktopWorkspace
    from vip_fvs.media_presentation_contracts import SourceKey
    workspace = DesktopWorkspace.__new__(DesktopWorkspace)
    entry = SimpleNamespace(occurrence_id="occ", revision_id="rev", source_sha256="b" * 64,
                            selected_stream_index=0, occurrence_identity_state="VERIFIED")
    workspace.context = SimpleNamespace(manifest=SimpleNamespace(entries=(entry,)))
    workspace._index_state = lambda _entry: ("INDEXED", "g", "space")
    key = SourceKey("a" * 64, "occ", "rev", "b" * 64, 0)
    result = workspace.media_source_metadata(key)
    assert result["source_bytes_read"] is False
    assert result["occurrence_identity_state"] == "VERIFIED"


def test_unconfigured_media_operations_are_not_advertised_and_old_wire_works():
    from vip_fvs.bridge import BridgeServer
    server = BridgeServer(object())
    assert "search" in server.operations and "library" in server.operations
    assert not any(name in server.operations for name in
                    ("media_accept_snapshot", "media_catalog", "media_manifest", "media_image"))
    reply = json.loads(server.handle_line(b'{"protocol_version":1,"request_id":"x","operation":"media_accept_catalog","arguments":{"scope":{}}}'))
    assert reply["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
