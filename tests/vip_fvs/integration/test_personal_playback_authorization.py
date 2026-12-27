"""Integration tests for unified personal playback authorization across Discover and Collections."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path

import pytest

from tests.vip_fvs.integration.test_rc02_end_to_end_generated import (
    _bridge_call,
    _build_sealed_generated_library,
    _open_rc02_collection_bridge,
    _stage_search_receipt_for_window,
    _swift_hit_payload,
)
from vip_fvs.bridge import BridgeServer


def _assert_unavailable_playback(resp: dict) -> None:
    assert resp["status"] == "UNAVAILABLE", resp
    assert resp["result"] == {
        "status": "UNAVAILABLE",
        "availability": "UNAVAILABLE",
        "source_locator": None,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
    }


def _save_window_reference(server: BridgeServer, env: dict) -> tuple[str, str]:
    created = _bridge_call(server, "collection_create", {"title": "Unified Playback"})
    col_id = created["result"]["collection"]["collection_id"]
    swift_hit = _swift_hit_payload(env)
    swift_hit["search_receipt"] = _stage_search_receipt_for_window(server, env, "unified query")
    added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": swift_hit})
    assert added["status"] == "OK", added
    return col_id, added["result"]["reference"]["selection_id"]


def _discover_playback_args(env: dict) -> dict:
    return {
        "library_id": env["library_id"],
        "occurrence_id": env["binding"]["occurrence_id"],
        "window_fingerprint": env["window"]["window_fingerprint"],
        "generation": env["generation"],
    }


def _collection_playback_args(env: dict, col_id: str, selection_id: str) -> dict:
    return {
        "occurrence_id": env["binding"]["occurrence_id"],
        "source_revision_id": env["binding"]["source_revision_id"],
        "collection_id": col_id,
        "selection_id": selection_id,
        "window_fingerprint": env["window"]["window_fingerprint"],
    }


@contextmanager
def _open_playback_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    env = _build_sealed_generated_library(tmp_path, monkeypatch)
    server, _ws, _store = _open_rc02_collection_bridge(env)
    try:
        col_id, selection_id = _save_window_reference(server, env)
        yield server, env, _collection_playback_args(env, col_id, selection_id)
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def _assert_verified_playback_parity(playback: dict, discover_res: dict, env: dict) -> None:
    window, binding = env["window"], env["binding"]
    assert playback["status"] == "OK", playback
    res = playback["result"]
    assert res["status"] == "OK"
    assert res["availability"] == "AVAILABLE"
    assert Path(res["source_locator"]).resolve() == env["clip"].resolve()
    assert res["occurrence_id"] == binding["occurrence_id"]
    assert res["occurrence_identity_state"] == "VERIFIED"
    assert res["custody_state"] == "PRESERVED"
    assert res["source_revision_id"] == binding["source_revision_id"]
    assert res["playback_identity_continuity"] == "NOT_ESTABLISHED"
    assert res["source_pts"] == discover_res["source_pts"] == window["start_pts"]
    assert res["stream_start_pts"] == discover_res["stream_start_pts"]
    assert res["relative_pts"] == discover_res["relative_pts"]
    assert res["timebase_num"] == discover_res["timebase_num"] == window["timebase_num"]
    assert res["timebase_den"] == discover_res["timebase_den"] == window["timebase_den"]


def test_unified_personal_playback_parity_and_single_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Discover library_playback and Collections source_identity_playback share
    DeliveryService authorization and avoid double staging/ffprobe."""
    import vip_fvs.personal_delivery as delivery_mod

    with _open_playback_fixture(tmp_path, monkeypatch) as (server, env, playback_args):
        discover_resp = _bridge_call(server, "library_playback", _discover_playback_args(env))
        assert discover_resp["status"] == "OK", discover_resp

        calls: list[int] = []
        orig_resolve = delivery_mod.resolve_playback
        monkeypatch.setattr(
            delivery_mod, "resolve_playback", lambda *a, **kw: (calls.append(1), orig_resolve(*a, **kw))[1]
        )
        seek_args = {"collection_id": playback_args["collection_id"], "selection_id": playback_args["selection_id"]}
        seek = _bridge_call(server, "collection_seek_request", seek_args)
        assert seek["status"] == "OK", seek
        assert "source_locator" not in seek["result"]
        assert len(calls) == 0

        playback = _bridge_call(server, "source_identity_playback", playback_args)
        assert len(calls) == 1
        _assert_verified_playback_parity(playback, discover_resp["result"], env)


def test_unified_personal_playback_allows_unscoped_unique_identity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unscoped source_identity_playback resolves a unique occurrence/revision in scope."""
    with _open_playback_fixture(tmp_path, monkeypatch) as (server, env, _playback_args):
        binding = env["binding"]
        unscoped = _bridge_call(
            server,
            "source_identity_playback",
            {"occurrence_id": binding["occurrence_id"], "source_revision_id": binding["source_revision_id"]},
        )
        assert unscoped["status"] == "OK"
        assert Path(unscoped["result"]["source_locator"]).resolve() == env["clip"].resolve()


def test_unified_personal_playback_refuses_revision_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Revision mismatch fails closed with SOURCE_PLAYBACK_UNAVAILABLE."""
    with _open_playback_fixture(tmp_path, monkeypatch) as (server, _env, playback_args):
        mismatched = {**playback_args, "source_revision_id": "rev_mismatched"}
        _assert_unavailable_playback(_bridge_call(server, "source_identity_playback", mismatched))


def test_unified_personal_playback_refuses_cross_library_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cross-library scope denial rejects both Discover and Collections playback."""
    with _open_playback_fixture(tmp_path, monkeypatch) as (server, env, playback_args):
        other_root = (tmp_path / "other_scope_root").resolve()
        other_root.mkdir(mode=0o700)
        original_allowed = env["service"].allowed
        env["service"].allowed = other_root
        try:
            _assert_unavailable_playback(_bridge_call(server, "source_identity_playback", playback_args))
            cross_discover = _bridge_call(server, "library_playback", _discover_playback_args(env))
            assert cross_discover["status"] == "ERROR"
            assert cross_discover["error_code"] == "LIBRARY_SCOPE_DENIED"
        finally:
            env["service"].allowed = original_allowed


def test_unified_personal_playback_refuses_same_size_content_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Same-size, same-mtime content drift fails closed during SHA-256 verification."""
    with _open_playback_fixture(tmp_path, monkeypatch) as (server, env, playback_args):
        raw_bytes = bytearray(env["clip"].read_bytes())
        orig_stat = env["clip"].stat()
        raw_bytes[-1] ^= 0xFF
        env["clip"].write_bytes(bytes(raw_bytes))
        os.utime(env["clip"], ns=(orig_stat.st_atime_ns, orig_stat.st_mtime_ns))
        _assert_unavailable_playback(_bridge_call(server, "source_identity_playback", playback_args))


def test_legacy_bridge_preserves_source_identity_playback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Legacy BridgeServer without personal_workspace preserves _identity_playback_response."""
    with _open_playback_fixture(tmp_path, monkeypatch) as (_server, env, _playback_args):
        binding = env["binding"]
        legacy_server = BridgeServer(object())
        try:
            legacy_resp = _bridge_call(
                legacy_server,
                "source_identity_playback",
                {"occurrence_id": binding["occurrence_id"], "source_revision_id": binding["source_revision_id"]},
            )
            _assert_unavailable_playback(legacy_resp)
        finally:
            legacy_server.close()
