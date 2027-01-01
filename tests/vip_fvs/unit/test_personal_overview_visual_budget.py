"""Synthetic unit tests for shared visual budget enforcement and adaptive overview fit."""
from __future__ import annotations

import base64
import hashlib
import io
import random
from types import SimpleNamespace

from PIL import Image
import pytest

from vip_fvs import mcp_server, personal_frame_evidence, personal_overview, portable_catalog, portable_mcp
from vip_fvs._personal_delivery_mcp import personal_mcp_error_response
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs._personal_visual_budget import (
    DEFAULT_VISUAL_RESPONSE_BUDGET_BYTES,
    enforce_visual_response_budget,
    fits_visual_response_budget,
    is_valid_visual_response_budget,
    resolve_visual_response_budget,
    serialized_visual_envelope_bytes,
)
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy


def _noisy_card(index: int, *, width: int = 256, height: int = 160, quality: int = 85):
    rng = random.Random(1000 + index)
    raw = bytes(rng.getrandbits(8) for _ in range(width * height * 3))
    buf = io.BytesIO()
    Image.frombytes("RGB", (width, height), raw).save(buf, "JPEG", quality=quality)
    data = buf.getvalue()
    entry = dict(
        derivative_id=f"d-{index}",
        sample_id=f"s-{index}",
        stream_index=0,
        profile="CARD",
        window_fingerprint="wf-1",
        source_revision_id="rev-1",
        pts=1001 * index,
        timebase_num=1,
        timebase_den=30000,
        render_sha256=hashlib.sha256(data).hexdigest(),
    )
    return entry["derivative_id"], entry, data


def _stub_overview_source(monkeypatch, cards):
    binding = dict(occurrence_id="occ-1", source_revision_id="rev-1")
    window = dict(stream_index=0, window_fingerprint="wf-1", occurrence_bindings=[binding])
    identity = SimpleNamespace(expected_coverage=[window])
    manifest = SimpleNamespace(sha256="gen-1")
    monkeypatch.setattr(personal_overview.pub, "completed_generation", lambda *_: (manifest, identity))
    monkeypatch.setattr(personal_overview.ps, "preview_entries", lambda *a, **kw: iter(cards))
    return SimpleNamespace(state=None, index=None, jobs=None)


def test_shared_visual_budget_validation_and_exact_mcp_envelope_parity() -> None:
    assert is_valid_visual_response_budget(1) is True
    assert is_valid_visual_response_budget(32768) is True
    for bad in (0, -1, True, False, None, "32768", 32768.0):
        assert is_valid_visual_response_budget(bad) is False
        with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
            resolve_visual_response_budget(SimpleNamespace(max_serialized_response_bytes=bad))

    assert resolve_visual_response_budget(None) == DEFAULT_VISUAL_RESPONSE_BUDGET_BYTES
    assert resolve_visual_response_budget(FrameDisclosurePolicy(True, 32768)) == 32768
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        resolve_visual_response_budget(SimpleNamespace())

    bundle = {"status": "OK", "budget": {"max_serialized_response_bytes": 4096}, "frames": [{"pts": 0}]}
    images = [{"data_base64": "AAAA", "mime_type": "image/jpeg"}]
    expected_bytes = serialized_visual_envelope_bytes(bundle, images)
    content, is_error = mcp_server._format_visual_bundle(
        {"status": "OK", "bundle": bundle, "images": images},
        tool_name="library_filmstrip",
    )
    assert is_error is False
    assert expected_bytes == mcp_server._serialized_envelope_bytes(content)
    assert personal_frame_evidence._serialized_frame_envelope_bytes(bundle, images) == expected_bytes

    assert fits_visual_response_budget(bundle, images, expected_bytes) is True
    assert fits_visual_response_budget(bundle, images, expected_bytes - 1) is False
    enforce_visual_response_budget(bundle, images, expected_bytes)
    with pytest.raises(ValueError, match="RESPONSE_BUDGET_EXCEEDED"):
        enforce_visual_response_budget(bundle, images, expected_bytes - 1)


def test_frame_evidence_rejects_invalid_and_tight_budgets_without_resizing() -> None:
    view = SimpleNamespace(registry=None, allowed=None, is_authorized=lambda _: True, restore=lambda _: True)
    args = {"library_id": "lib_" + "a" * 32, "source_ref": "occ-1"}
    for bad_budget in (0, -10, True, False):
        policy = FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=bad_budget)
        result = personal_frame_evidence.inspect_personal_frame_evidence(view, [args["library_id"]], args, policy)
        assert result == {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}


def test_portable_mcp_dispatch_threads_effective_policy_with_safe_fallback(tmp_path, monkeypatch) -> None:
    key = "lib_" + "2" * 32
    seen: list[object] = []

    def capture_overview(view, ids, op, args, *, snapshot=None, policy=None):
        seen.append((snapshot, policy))
        return {"status": "OK", "bundle": {"status": "OK"}, "images": []}

    monkeypatch.setattr(portable_mcp, "overview", capture_overview)
    monkeypatch.setattr(portable_mcp, "completed_generation", lambda *_: (SimpleNamespace(sha256="gen-1"), None))
    monkeypatch.setattr(portable_catalog, "listing", lambda *_: {})

    live_view = SimpleNamespace(
        state=tmp_path / "personal",
        index=tmp_path / "index",
        jobs=None,
        registry=SimpleNamespace(get=lambda _: object()),
        is_authorized=lambda _: True,
    )
    session = PersonalMcpSessionPolicy("sess", allowed_library_ids=frozenset({key}), allow_frame_bytes=True)
    tight = FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=32768)
    args = {"library_id": key, "generation": "gen-1"}

    portable_mcp.dispatch(
        live_view,
        [key],
        SimpleNamespace(operation="library_filmstrip", args=args, session_policy=session, effective_policy=tight),
    )
    portable_mcp.dispatch(
        live_view,
        [key],
        SimpleNamespace(operation="library_filmstrip", args=args, session_policy=session),
    )

    reader = portable_catalog.Reader(key, "Remote", True, True, "digest")
    monkeypatch.setattr(portable_catalog, "listing", lambda *_: {key: reader})
    monkeypatch.setattr(portable_catalog, "get_reader", lambda _, alias: reader if alias == key else None)
    monkeypatch.setattr(portable_catalog, "open_reader", lambda *a, **kw: tmp_path / "reader")
    portable_mcp.dispatch(
        live_view,
        [],
        SimpleNamespace(operation="library_contact_sheet", args=args, session_policy=session, effective_policy=tight),
    )
    assert seen == [(None, tight), (None, None), (tmp_path / "reader", tight)]


def test_filmstrip_adaptive_trimming_preserves_pagination_and_fits_tight_budget(monkeypatch) -> None:
    cards = [_noisy_card(i, width=160, height=100, quality=75) for i in range(6)]
    view = _stub_overview_source(monkeypatch, cards)
    policy = FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=32768)
    base_args = dict(library_id="lib-1", generation="gen-1", source_ref="occ-1", stream_index=0)

    # Confirm 4 full frames would exceed 32,768 bytes so adaptive trimming is exercised.
    unbounded = personal_overview.overview(view, {"lib-1"}, "library_filmstrip", base_args)
    assert len(unbounded["bundle"]["frames"]) == 4
    assert serialized_visual_envelope_bytes(unbounded["bundle"], unbounded["images"]) > 32768

    delivered_pts: list[int] = []
    offset = 0
    pages = 0
    while True:
        req = dict(base_args, frame_offset=offset) if pages else dict(base_args)
        result = personal_overview.overview(view, {"lib-1"}, "library_filmstrip", req, policy=policy)
        bundle = result["bundle"]
        images = result["images"]
        assert bundle["budget"]["max_serialized_response_bytes"] == 32768
        assert 1 <= len(bundle["frames"]) < 4 or offset + len(bundle["frames"]) == len(cards)
        assert len(images) == len(bundle["frames"])
        assert serialized_visual_envelope_bytes(bundle, images) <= 32768
        content, is_error = mcp_server._format_visual_bundle(result, tool_name="library_filmstrip")
        assert is_error is False
        assert mcp_server._serialized_envelope_bytes(content) <= 32768

        delivered_pts.extend(frame["pts"] for frame in bundle["frames"])
        next_offset = bundle["next_offset"]
        pages += 1
        if next_offset is None:
            break
        assert next_offset == offset + len(bundle["frames"])
        offset = next_offset

    assert pages >= 3
    assert delivered_pts == [1001 * i for i in range(6)]


def test_contact_sheet_adaptive_downscale_fits_tight_budget_without_mutating_cards(monkeypatch) -> None:
    cards = [_noisy_card(i, width=256, height=160, quality=85) for i in range(12)]
    original_bytes = [data for _, _, data in cards]
    view = _stub_overview_source(monkeypatch, cards)
    policy = FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=32768)
    args = dict(library_id="lib-1", generation="gen-1", source_ref="occ-1", stream_index=0)

    result = personal_overview.overview(view, {"lib-1"}, "library_contact_sheet", args, policy=policy)
    bundle = result["bundle"]
    images = result["images"]

    assert bundle["budget"]["max_serialized_response_bytes"] == 32768
    assert bundle["layout"] == "CONTACT_SHEET"
    assert bundle["columns"] == 4
    assert bundle["next_offset"] is None
    assert len(bundle["frames"]) == 12
    assert len(images) == 1
    assert serialized_visual_envelope_bytes(bundle, images) <= 32768

    decoded = base64.b64decode(images[0]["data_base64"])
    assert images[0]["artifact_sha256"] == hashlib.sha256(decoded).hexdigest()
    with Image.open(io.BytesIO(decoded)) as rendered:
        assert rendered.width < 4 * 256
        assert rendered.height < 3 * 160

    content, is_error = mcp_server._format_visual_bundle(result, tool_name="library_contact_sheet")
    assert is_error is False
    assert mcp_server._serialized_envelope_bytes(content) <= 32768
    assert [data for _, _, data in cards] == original_bytes


@pytest.mark.parametrize("operation", ["library_filmstrip", "library_contact_sheet"])
@pytest.mark.parametrize("bad_budget", [256, 0, -1, True, False])
def test_overview_fails_closed_with_response_budget_exceeded(monkeypatch, operation: str, bad_budget) -> None:
    cards = [_noisy_card(i, width=256, height=160, quality=85) for i in range(4)]
    view = _stub_overview_source(monkeypatch, cards)
    policy = FrameDisclosurePolicy(allow_frame_disclosure=True, max_serialized_response_bytes=bad_budget)
    args = dict(library_id="lib-1", generation="gen-1", source_ref="occ-1", stream_index=0)

    with pytest.raises(ValueError, match="^RESPONSE_BUDGET_EXCEEDED$") as exc_info:
        personal_overview.overview(view, {"lib-1"}, operation, args, policy=policy)
    assert personal_mcp_error_response(operation, exc_info.value) == {
        "status": "ERROR",
        "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }
