"""Unit tests for policy-gated Personal MCP frame-evidence delivery (`library_inspect_frame`)."""
from __future__ import annotations

import json

import pytest

from _personal_frame_evidence_test_helpers import (
    assert_bounded_jpeg_content,
    assert_frame_refusal_no_leak,
    setup_synthetic_frame_library,
)
from test_mcp_refusal_codes_and_schemas import _call_server_tool

from vip_fvs import mcp_server
from vip_fvs import personal_delivery
from vip_fvs.personal_library_registry import LibraryId


def _make_frame_server(fx, allowed_root, frame_policy=None):
    return mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            fx.state, None, allowed_root, "library_inspect_frame", args, frame_policy=frame_policy,
            session_policy=personal_delivery.PersonalMcpSessionPolicy(
                "fixture", allow_all_registered=True, allow_frame_bytes=True,
            ),
        ),
    })


def test_personal_mcp_frame_evidence_fails_closed_when_unauthorized_or_revoked(
    tmp_path, monkeypatch,
) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    unknown_id = LibraryId.new().value

    default_server = _make_frame_server(fx, fx.media)
    for target_id in (fx.lib_id, unknown_id):
        res = _call_server_tool(
            default_server,
            "library_inspect_frame",
            {"library_id": target_id, "source_ref": fx.occ_id, "timestamp_ms": 0},
        )
        assert_frame_refusal_no_leak(res, "VISUAL_DISCLOSURE_UNAUTHORIZED", tmp_path)

    revoked_root = tmp_path / "different_allowed_root"
    revoked_root.mkdir()
    allow_policy = personal_delivery.FrameDisclosurePolicy(allow_frame_disclosure=True)
    revoked_server = _make_frame_server(fx, revoked_root, frame_policy=allow_policy)
    for target_id in (fx.lib_id, unknown_id):
        res = _call_server_tool(
            revoked_server,
            "library_inspect_frame",
            {"library_id": target_id, "source_ref": fx.occ_id},
        )
        assert_frame_refusal_no_leak(res, "LIBRARY_UNAUTHORIZED", tmp_path)


@pytest.mark.parametrize(("context", "offline", "expected_code"), [
    (False, False, "LIBRARY_UNAUTHORIZED"),
    (True, False, "LIBRARY_UNAUTHORIZED"),
    (False, True, "LIBRARY_OFFLINE"),
])
def test_frame_inspection_discards_cached_images_on_access_loss_during_sampling(
    tmp_path, monkeypatch, context, offline, expected_code,
) -> None:
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    server = _make_frame_server(fx, fx.media, personal_delivery.FrameDisclosurePolicy(True))
    args = dict(library_id=fx.lib_id, source_ref=fx.occ_id)
    if context:
        args.update(context_generation=fx.gen_sha, window_fingerprint=fx.wf_early, max_frames=3)

    read_image = PersonalPreviewService.personal_image

    def lose_access_after_read(service, scope, derivative_id):
        result = read_image(service, scope, derivative_id)
        if offline:
            fx.media.rmdir()
        else:
            (fx.state / fx.lib_id).unlink(missing_ok=True)
        return result

    monkeypatch.setattr(PersonalPreviewService, "personal_image", lose_access_after_read)
    result = _call_server_tool(server, "library_inspect_frame", args)
    assert_frame_refusal_no_leak(result, expected_code, tmp_path)


def test_frame_inspection_discards_motion_images_on_revocation_during_sampling(
    tmp_path, monkeypatch,
) -> None:
    from PIL import Image
    from vip_fvs import personal_motion

    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    server = _make_frame_server(fx, fx.media, personal_delivery.FrameDisclosurePolicy(True))
    args = dict(library_id=fx.lib_id, source_ref=fx.occ_id, context_generation=fx.gen_sha,
                window_fingerprint=fx.wf_early, max_frames=4, motion_offset_ms=0)

    def revoke_during_decode(*_args):
        (fx.state / fx.lib_id).unlink()
        return [(0, 0, Image.new("RGB", (64, 48)))]

    monkeypatch.setattr(personal_motion, "_verified_samples", revoke_during_decode)
    result = _call_server_tool(server, "library_inspect_frame", args)
    assert_frame_refusal_no_leak(result, "LIBRARY_UNAUTHORIZED", tmp_path)


def test_personal_mcp_frame_evidence_returns_bounded_jpeg_outside_index_and_no_paths(
    tmp_path, monkeypatch,
) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    allow_policy = personal_delivery.FrameDisclosurePolicy(allow_frame_disclosure=True)
    server = _make_frame_server(fx, fx.media, frame_policy=allow_policy)
    res = _call_server_tool(
        server,
        "library_inspect_frame",
        {"library_id": fx.lib_id, "source_ref": fx.occ_id, "timestamp_ms": 5100, "max_frames": 2, "profile": "CARD"},
    )
    assert res.is_error is False
    assert len(res.content) == 3
    bundle_raw = res.content[0].text
    for forbidden in (str(tmp_path), "private_media_vault", "secret_family_clip", "relative_path", "root_path"):
        assert forbidden not in bundle_raw

    bundle = json.loads(bundle_raw)
    assert bundle["status"] == "OK"
    assert bundle["library_id"] == fx.lib_id
    assert bundle["frame_count"] == 2
    assert [f["window_fingerprint"] for f in bundle["frames"]] == [fx.wf_late, fx.wf_early]
    assert bundle["frames"][0]["evidence_class"] == "VISUALLY_OBSERVED"
    assert bundle["frames"][0]["timing_basis"] == "SOURCE_NATIVE_PTS"
    for idx, image_item in enumerate(res.content[1:]):
        assert_bounded_jpeg_content(image_item, bundle["frames"][idx]["byte_length"])
    assert list((fx.state / "index").rglob("*.jpg")) == []
    assert len(list((fx.state / "preview-cache" / fx.lib_id).glob("*.jpg"))) >= 2

    sha_res = _call_server_tool(
        server, "library_inspect_frame", {"library_id": fx.lib_id, "source_sha256": fx.source_sha, "max_frames": 1},
    )
    assert sha_res.is_error is False
    assert len(sha_res.content) == 2


def test_personal_mcp_frame_evidence_enforces_response_byte_budget_and_arg_bounds(
    tmp_path, monkeypatch,
) -> None:
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    tight_policy = personal_delivery.FrameDisclosurePolicy(
        allow_frame_disclosure=True, max_serialized_response_bytes=256,
    )
    tight_server = _make_frame_server(fx, fx.media, frame_policy=tight_policy)
    res = _call_server_tool(tight_server, "library_inspect_frame", {"library_id": fx.lib_id, "source_ref": fx.occ_id})
    assert_frame_refusal_no_leak(res, "RESPONSE_BUDGET_EXCEEDED", tmp_path)

    overflow_payload = {
        "status": "OK",
        "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 10}},
        "images": [{"data_base64": "AAAA", "mime_type": "image/jpeg"}],
    }
    err_content, err_flag = mcp_server._invoke_handler(
        lambda **_kw: overflow_payload, {}, tool_name="library_inspect_frame",
    )
    assert err_flag is True
    assert json.loads(err_content[0].text) == {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}

    for bad_args in (
        {"library_id": fx.lib_id},
        {"library_id": fx.lib_id, "source_ref": "occ-1", "max_frames": 0},
        {"library_id": fx.lib_id, "source_ref": "occ-1", "max_frames": 5},
        {"library_id": fx.lib_id, "source_ref": "occ-1", "max_frames": True},
        {"library_id": fx.lib_id, "source_ref": "occ-1", "timestamp_ms": -1},
        {"library_id": fx.lib_id, "source_ref": "occ-1", "profile": "ORIGINAL"},
    ):
        assert mcp_server._valid_arguments("library_inspect_frame", bad_args) is False


def test_frame_tool_requires_both_disclosure_grants(monkeypatch):
    from types import SimpleNamespace

    service = SimpleNamespace(mcp_handlers=lambda _: {"library_list": None})
    exposed = []

    async def capture(server):
        exposed.append("library_inspect_frame" in server)

    monkeypatch.setattr(mcp_server, "_serve", capture)
    monkeypatch.setattr(mcp_server, "_make_server", lambda handlers, **kwargs: handlers)
    for session, frames in ((False, False), (False, True), (True, False), (True, True)):
        personal_delivery._run_personal_mcp_surface(
            service,
            session_policy=personal_delivery.PersonalMcpSessionPolicy(
                "local", allow_all_registered=True, allow_frame_bytes=session,
            ),
            frame_policy=personal_delivery.FrameDisclosurePolicy(allow_frame_disclosure=frames),
        )
    assert exposed == [False, False, False, True]


def test_explicit_open_requires_bound_hit_and_rechecks_permission(tmp_path):
    from vip_fvs.personal_moment import MomentOpener
    from types import SimpleNamespace
    config = tmp_path / "config"
    config.mkdir(mode=0o700)
    config.chmod(0o700)
    settings = config / "playback.json"
    key = LibraryId.new().value
    args = dict(library_id=key, generation="a"*64, occurrence_id="occ-1", window_fingerprint="b"*64)
    calls = []

    def resolve(request):
        calls.append("library_playback")
        raise ValueError("STALE_PLAYBACK_GENERATION")

    view = SimpleNamespace(resolve_moment=resolve)
    opener = MomentOpener(settings, tmp_path / "helper")
    server = mcp_server._make_server({
        "library_open_moment": lambda **kw: opener.open(view, [key], kw),
    })

    def code(**kw):
        res = _call_server_tool(server, "library_open_moment", kw)
        assert res.is_error
        return json.loads(res.content[0].text)["error_code"]

    assert code(**args) == "PLAYBACK_DENIED"
    settings.write_text(json.dumps({"playback_library_ids": [key]}))
    settings.chmod(0o600)
    assert code(**args, path="/tmp/other") == "MCP_ARGUMENTS_INVALID"
    assert code(**args) == "STALE_PLAYBACK_GENERATION"
    settings.write_text("{}")
    settings.chmod(0o600)
    assert code(**args) == "PLAYBACK_DENIED"
    assert calls == ["library_playback"]


def test_open_busy_denied_timeout_and_bad_receipt(tmp_path):
    import fcntl
    from types import SimpleNamespace
    from vip_fvs.personal_moment import MomentOpener
    config = tmp_path / "config"
    config.mkdir(mode=0o700)
    config.chmod(0o700)
    settings = config / "playback.json"
    settings.write_text(json.dumps({"playback_library_ids": ["lib"]}))
    settings.chmod(0o600)
    helper = tmp_path / "helper"
    opener = MomentOpener(settings, helper, hidden=True, timeout=.2)
    view = SimpleNamespace(resolve_moment=lambda _: {})
    args = {"library_id": "lib"}
    assert opener.open(view, [], args)["error_code"] == "PLAYBACK_DENIED"
    with settings.with_suffix(".playback.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert opener.open(view, ["lib"], args)["error_code"] == "PLAYBACK_BUSY"
    helper.write_text("#!/bin/sh\nexec /bin/sleep 2\n")
    helper.chmod(0o700)
    assert opener.open(view, ["lib"], args)["error_code"] == "PLAYBACK_TIMEOUT"
    helper.write_text("#!/bin/sh\necho broken\n")
    assert opener.open(view, ["lib"], args)["error_code"] == "PLAYBACK_UNVERIFIED"


def test_release_playback_requires_packaged_helper_and_permission(tmp_path):
    from vip_fvs.personal_delivery import _release_moment_opener
    config = tmp_path / "config"
    config.mkdir(mode=0o700)
    config.chmod(0o700)
    settings = config / "playback.json"
    helper = tmp_path / "application" / "bin" / "VIPMomentPlayer"
    helper.parent.mkdir(parents=True)
    assert _release_moment_opener(tmp_path, tmp_path) is None
    settings.write_text(json.dumps({"playback_library_ids": ["lib"]}))
    settings.chmod(0o600)
    assert _release_moment_opener(tmp_path, tmp_path) is None
    helper.write_text("fixture")
    helper.chmod(0o700)
    opener = _release_moment_opener(tmp_path, tmp_path)
    assert opener.helper == helper and opener.permitted() == {"lib"}
    settings.write_text("{}")
    settings.chmod(0o600)
    assert not opener.permitted()
    assert _release_moment_opener(tmp_path, tmp_path) is None


def test_context_is_chronological_bound_and_explicit_about_missing_side(tmp_path, monkeypatch):
    fx = setup_synthetic_frame_library(tmp_path, monkeypatch)
    server = _make_frame_server(fx, fx.media, personal_delivery.FrameDisclosurePolicy(True))
    args = dict(library_id=fx.lib_id, source_ref=fx.occ_id, context_generation=fx.gen_sha,
                window_fingerprint=fx.wf_late, max_frames=3)

    def inspect(**changes):
        reply = _call_server_tool(server, "library_inspect_frame", args | changes)
        return json.loads(reply.content[0].text)

    result = inspect()
    assert result["status"] == "OK"
    assert [f["position"] for f in result["frames"]] == ["before", "hit"]
    assert result["missing_positions"] == ["after"]
    assert inspect(window_fingerprint=fx.wf_early)["missing_positions"] == ["before"]
    assert inspect(context_generation="0"*64)["error_code"] == "STALE_FRAME_GENERATION"
    for change in (dict(max_frames=1), dict(timestamp_ms=0), dict(source_ref="unknown")):
        assert inspect(**change)["status"] == "ERROR"


def test_dense_inspection_requires_bound_window_and_four_samples():
    from vip_fvs.personal_frame_evidence import _validate_personal_frame_args
    args = dict(library_id="lib", source_ref="occ", window_fingerprint="wf",
                context_generation="gen", max_frames=4, motion_offset_ms=2000)
    assert mcp_server._valid_arguments("library_inspect_frame", args)
    assert _validate_personal_frame_args(args)["motion_offset_ms"] == 2000
    for change in (dict(context_generation=None), dict(max_frames=3),
                   dict(motion_offset_ms=True), dict(motion_offset_ms=-1)):
        with pytest.raises(ValueError):
            _validate_personal_frame_args(args | change)
