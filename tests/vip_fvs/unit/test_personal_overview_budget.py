import hashlib
import io
import json
import random
from types import SimpleNamespace

import pytest
from PIL import Image

from vip_fvs import personal_delivery
from vip_fvs import personal_library_publication as pub
from vip_fvs import portable_catalog as pc
from vip_fvs import portable_mcp as bridge
from vip_fvs import portable_snapshot as ps
from vip_fvs._mcp_tool_schemas import DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES
from vip_fvs._personal_delivery_mcp import McpDispatchContext, personal_mcp_error_response
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.mcp_server import _format_visual_bundle
from vip_fvs.personal_frame_evidence import (
    FrameDisclosurePolicy,
    _serialized_frame_envelope_bytes,
)
from vip_fvs.personal_overview import overview


def _overview_args(library_id="reader"):
    return {"library_id": library_id, "generation": "current", "source_ref": "source", "stream_index": 0}


def _card(index, *, noisy=False):
    buffer = io.BytesIO()
    if noisy:
        raw = random.Random(index + 1).randbytes(256 * 160 * 3)
        Image.frombytes("RGB", (256, 160), raw).save(buffer, "JPEG", quality=85)
    else:
        Image.new("RGB", (16, 10), (index * 30, 0, 0)).save(buffer, "JPEG")
    data = buffer.getvalue()
    entry = {
        "derivative_id": str(index),
        "sample_id": str(index),
        "stream_index": 0,
        "profile": "CARD",
        "window_fingerprint": "window",
        "source_revision_id": "revision",
        "pts": 1001 * index,
        "timebase_num": 1,
        "timebase_den": 30000,
        "render_sha256": hashlib.sha256(data).hexdigest(),
    }
    return index, entry, data


def _stub_overview_cards(monkeypatch, cards):
    binding = {"occurrence_id": "source", "source_revision_id": "revision"}
    window = {"stream_index": 0, "window_fingerprint": "window", "occurrence_bindings": [binding]}
    identity = SimpleNamespace(expected_coverage=[window])
    manifest = SimpleNamespace(sha256="current")
    monkeypatch.setattr(ps, "read", lambda *_: b'{"library":"original"}')
    monkeypatch.setattr(ps, "inspect", lambda *_: (manifest, identity, None))
    monkeypatch.setattr(pub, "completed_generation", lambda *_: (manifest, identity))
    monkeypatch.setattr(ps, "preview_entries", lambda *a, **kw: iter(cards))


def test_overview_enforces_effective_budget_and_mcp_envelope_boundary(monkeypatch, tmp_path):
    _stub_overview_cards(monkeypatch, [_card(i) for i in range(6)])
    args = _overview_args()
    ok = overview(
        None, {"reader"}, "library_contact_sheet", args,
        snapshot=tmp_path, max_serialized_response_bytes=65536,
    )
    assert ok["status"] == "OK"
    assert ok["bundle"]["budget"]["max_serialized_response_bytes"] == 65536
    _, is_error = _format_visual_bundle(ok, tool_name="library_contact_sheet")
    assert is_error is False

    exact_cap = _serialized_frame_envelope_bytes(ok["bundle"], ok["images"])
    exact = overview(
        None, {"reader"}, "library_contact_sheet", args,
        snapshot=tmp_path, max_serialized_response_bytes=exact_cap,
    )
    assert exact["status"] == "OK"
    assert exact["bundle"]["budget"]["max_serialized_response_bytes"] == exact_cap

    raw_bytes = len(json.dumps(exact, ensure_ascii=False, separators=(",", ":")).encode())
    envelope_bytes = _serialized_frame_envelope_bytes(exact["bundle"], exact["images"])
    assert raw_bytes < envelope_bytes

    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED") as exc_info:
        overview(
            None, {"reader"}, "library_contact_sheet", args,
            snapshot=tmp_path, max_serialized_response_bytes=envelope_bytes - 1,
        )
    assert personal_mcp_error_response("library_contact_sheet", exc_info.value) == {
        "status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }


@pytest.mark.parametrize("bad_budget", [0, -1, True, False])
def test_overview_rejects_invalid_budget_fail_closed(monkeypatch, tmp_path, bad_budget):
    _stub_overview_cards(monkeypatch, [_card(0)])
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        overview(
            None, {"reader"}, "library_filmstrip", _overview_args(),
            snapshot=tmp_path, max_serialized_response_bytes=bad_budget,
        )


@pytest.mark.parametrize("mode,operation", [
    ("live", "library_filmstrip"),
    ("live", "library_contact_sheet"),
    ("reader", "library_filmstrip"),
    ("reader", "library_contact_sheet"),
])
def test_portable_dispatch_threads_effective_policy_budget(monkeypatch, tmp_path, mode, operation):
    _stub_overview_cards(monkeypatch, [_card(i, noisy=True) for i in range(6)])
    key = "lib_" + "2" * 32
    args = _overview_args(key)
    policy = PersonalMcpSessionPolicy("test", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)
    readers_by_mode = {"reader": {key: pc.Reader(key, "Remote", True, True, "digest")}, "live": {}}
    ids_by_mode = {"live": [key], "reader": []}
    readers, ids = readers_by_mode[mode], ids_by_mode[mode]
    monkeypatch.setattr(pc, "listing", lambda workspace: readers)
    monkeypatch.setattr(pc, "open_reader", lambda *a, **kw: tmp_path)
    monkeypatch.setattr(bridge, "completed_generation", lambda *a: (SimpleNamespace(sha256="current"), None))
    view = SimpleNamespace(
        state=tmp_path / "personal", index=tmp_path / "index", jobs=None,
        registry=SimpleNamespace(get=lambda k: SimpleNamespace(library_id=k)),
        is_authorized=lambda item: True,
    )

    tight_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 32_768), None)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED") as exc_info:
        bridge.dispatch(view, ids, tight_ctx)
    assert personal_mcp_error_response(operation, exc_info.value) == {
        "status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }

    fit_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 200_000), None)
    fitted = bridge.dispatch(view, ids, fit_ctx)
    assert fitted["status"] == "OK"
    assert fitted["bundle"]["budget"]["max_serialized_response_bytes"] == 200_000

    bad_ctx = McpDispatchContext(operation, args, policy, FrameDisclosurePolicy(True, 0), None)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        bridge.dispatch(view, ids, bad_ctx)

    legacy_ctx = SimpleNamespace(operation=operation, args=args, session_policy=policy)
    fallback = bridge.dispatch(view, ids, legacy_ctx)
    assert fallback["bundle"]["budget"]["max_serialized_response_bytes"] == DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES


def test_personal_delivery_overview_tight_budget_returns_response_budget_exceeded(monkeypatch, tmp_path):
    _stub_overview_cards(monkeypatch, [_card(i, noisy=True) for i in range(6)])
    key = "lib_" + "3" * 32
    state = tmp_path / "personal"
    state.mkdir()
    readers = {key: pc.Reader(key, "Remote", True, True, "digest")}
    monkeypatch.setattr(pc, "listing", lambda workspace: readers)
    monkeypatch.setattr(pc, "open_reader", lambda *a, **kw: tmp_path)
    session = PersonalMcpSessionPolicy("test", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)
    args = _overview_args(key)
    for operation in ("library_filmstrip", "library_contact_sheet"):
        result = personal_delivery._invoke_personal_mcp_operation(
            state, None, None, operation, args,
            session_policy=session,
            frame_policy=FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=32_768),
        )
        assert result == {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
