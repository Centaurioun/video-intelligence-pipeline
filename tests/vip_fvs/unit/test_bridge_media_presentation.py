from __future__ import annotations

import json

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


def _response(query_id: str, hit=None):
    return {"protocol_version": 1, "request_id": "q", "status": "OK", "result": {
        "status": "OK", "query_id": query_id, "query_sha256": "c" * 64,
        "snapshot_sha256": "d" * 64, "compatibility_sha256": "e" * 64,
        "hits": [_hit() if hit is None else hit],
    }}


def _stage(registry, response):
    registry.stage_response(response, json.dumps(response, separators=(",", ":")).encode() + b"\n")


def test_acknowledged_registry_replaces_only_after_exact_ack():
    registry = MediaAcceptedHitRegistry()
    a = _response("A")
    _stage(registry, a)
    assert registry.acknowledge("A", "c" * 64, "d" * 64, "e" * 64)["accepted_hit_count"] == 1
    identity_a = next(iter(registry._acknowledged[("A", "c" * 64)].values()))
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    b = _response("B")
    _stage(registry, b)
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    try:
        registry.acknowledge("B", "c" * 64, "0" * 64, "e" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("wrong acknowledgement accepted")
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())
    registry.acknowledge("B", "c" * 64, "d" * 64, "e" * 64)
    assert not registry.resolve_hit(type("K", (), {"to_dict": lambda self: identity_a})())


def test_registry_does_not_stage_error_or_oversized_wire_result():
    registry = MediaAcceptedHitRegistry()
    response = _response("A")
    wire = json.dumps(response).encode() + b"\n"
    registry.stage_response(response, wire)
    registry.stage_response(response, b"x" * (MAX_LINE_BYTES + 1))
    registry.acknowledge("A", "c" * 64, "d" * 64, "e" * 64)
    registry.stage_response({**response, "status": "ERROR"}, wire)
    assert not registry._staged


def test_oversize_encoder_fallback_and_unacknowledged_search_keep_prior_hit():
    from vip_fvs.bridge import BridgeServer
    registry = MediaAcceptedHitRegistry()
    a = _response("A")
    _stage(registry, a)
    registry.acknowledge("A", "c" * 64, "d" * 64, "e" * 64)
    prior = next(iter(registry._acknowledged[("A", "c" * 64)].values()))
    b = _response("B")
    oversized = dict(b)
    oversized["result"] = {**b["result"], "unused": "z" * MAX_LINE_BYTES}
    wire_fallback = BridgeServer._encode(oversized)
    registry.stage_response(oversized, wire_fallback)
    _stage(registry, b)  # delivery happened; cancellation before ack leaves A active
    assert registry.resolve_hit(type("K", (), {"to_dict": lambda self: prior})())
    assert not any(key[0] == "B" for key in registry._acknowledged)


def test_late_ack_for_older_delivered_search_is_rejected():
    registry = MediaAcceptedHitRegistry()
    _stage(registry, _response("A"))
    _stage(registry, _response("B"))
    try:
        registry.acknowledge("A", "c" * 64, "d" * 64, "e" * 64)
    except ValueError:
        pass
    else:
        raise AssertionError("late acknowledgement promoted an older response")
    assert not registry._acknowledged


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
    assert not any(name.startswith("media_accept_") for name in server.operations)
    reply = json.loads(server.handle_line(b'{"protocol_version":1,"request_id":"x","operation":"media_accept_catalog","arguments":{"scope":{}}}'))
    assert reply["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"
