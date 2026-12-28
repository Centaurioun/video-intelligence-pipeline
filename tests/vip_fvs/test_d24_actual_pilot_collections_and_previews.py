"""TDD tests for D24 Check 2 (actual-pilot collection saving) & Check 4 (admitted previews)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import pytest

from vip_fvs import bridge
from vip_fvs import preview_catalog
from vip_fvs.preview_cache import PreviewDisposition


_SHA_A = "a" * 64
_SHA_B = "b" * 64
_SHA_C = "c" * 64
_SHA_D = "d" * 64
_SHA_E = "e" * 64
_SHA_F = "f" * 64
_SHA_1 = "1" * 64
_SHA_2 = "2" * 64
_SHA_3 = "3" * 64


def _make_actual_pilot_result(query: str, *, hits: list[dict] | None = None, status: str = "OK") -> dict:
    query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    default_hits = [
        {
            "rank": 1,
            "score": 0.690915,
            "window_fingerprint": _SHA_A,
            "source_sha256": _SHA_B,
            "occurrence_bindings": [
                {
                    "occurrence_id": "c11-occ-04-0611d1b98eb8",
                    "source_revision_id": f"sha256:{_SHA_B}",
                    "authorization_ref": "auth-ref-04",
                    "temporal_binding_sha256": _SHA_1,
                }
            ],
            "stream_index": 0,
            "start_pts": 122880,
            "end_pts_exclusive": 245760,
            "timebase_num": 1,
            "timebase_den": 15360,
            "evidence_class": "MATCHED",
        },
        {
            "rank": 5,
            "score": 0.678768,
            "window_fingerprint": _SHA_C,
            "source_sha256": _SHA_D,
            "occurrence_bindings": [
                {
                    "occurrence_id": "c11-occ-07-4dc8639e1dc8",
                    "source_revision_id": f"sha256:{_SHA_D}",
                    "authorization_ref": "auth-ref-07",
                    "temporal_binding_sha256": _SHA_2,
                }
            ],
            "stream_index": 0,
            "start_pts": 1105920,
            "end_pts_exclusive": 1228800,
            "timebase_num": 1,
            "timebase_den": 15360,
            "evidence_class": "MATCHED",
        },
    ]
    resolved_hits = default_hits if hits is None else hits
    return {
        "status": status,
        "generation_id": "7bfcfae2b1ef2ec198bdeef0005c5410561e46375e84f2736717aae04a82cb19",
        "revision_id": "33333333-4444-4555-8666-777777777777",
        "video_space_id": "eg2-real-video-space-v1",
        "profile_fingerprint": _SHA_E,
        "hits": resolved_hits,
        "authority_receipt": {
            "authority_id": "pilot-run-d24-001",
            "authority_sha256": _SHA_F,
            "admission_receipt_sha256": _SHA_3,
            "query_sha256": query_sha,
            "operational_release_sha256": None,
            "limitation_marker": "DISCOVERY_V1_OPEN_QUERY_AUTHORITY_PENDING",
            "authority_mode": "LOCAL_POLICY",
            "local_policy_sha256": _SHA_1,
        },
        "limitation_marker": "DISCOVERY_V1_OPEN_QUERY_AUTHORITY_PENDING",
        "runtime_mode": "REAL_EG2",
    }


def _dummy_context(tmp_path: Path) -> argparse.Namespace:
    return argparse.Namespace(
        manifest=None,
        index_root=tmp_path,
        runtime=None,
        semantic_space=None,
        engine=None,
        point_metadata_snapshot=None,
        expected_point_snapshot_sha256=None,
    )


def _rpc(server: bridge.BridgeServer, req_id: str, operation: str, arguments: dict) -> dict:
    raw = json.dumps(
        {
            "protocol_version": 1,
            "request_id": req_id,
            "operation": operation,
            "arguments": arguments,
        }
    ).encode("utf-8")
    return json.loads(server.handle_line(raw).decode("utf-8"))


class _DummySession:
    def close(self) -> None:
        pass


def _hit_key_from_actual_pilot(result: dict, hit: dict, binding_index: int = 0) -> dict:
    binding = hit["occurrence_bindings"][binding_index]
    receipt = result["authority_receipt"]
    return {
        "query_id": receipt["authority_id"],
        "query_sha256": receipt["query_sha256"],
        "snapshot_sha256": receipt["admission_receipt_sha256"],
        "compatibility_sha256": result["profile_fingerprint"],
        "generation_id": result["generation_id"],
        "revision_id": result["revision_id"],
        "row_id": 0,
        "expected_ordinal": 0,
        "window_fingerprint": hit["window_fingerprint"],
        "occurrence_id": binding["occurrence_id"],
        "source_revision_id": binding["source_revision_id"],
        "source_sha256": hit["source_sha256"],
        "stream_index": hit["stream_index"],
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
    }


# ---------------------------------------------------------------------------
# D24 Check 2: Bridge actual-pilot staging + collection_add_window
# ---------------------------------------------------------------------------


def test_actual_pilot_bridge_exposes_media_accept_snapshot(tmp_path: Path) -> None:
    ctx = _dummy_context(tmp_path)
    without_session = bridge.BridgeServer(ctx, collections_path=tmp_path / "c1.sqlite3")
    try:
        assert "search_actual_pilot_video" not in without_session.operations
        assert "media_accept_snapshot" not in without_session.operations
    finally:
        without_session.close()

    with_session = bridge.BridgeServer(
        ctx,
        collections_path=tmp_path / "c2.sqlite3",
        actual_pilot_retrieval_session=_DummySession(),
    )
    try:
        assert "search_actual_pilot_video" in with_session.operations
        assert "media_accept_snapshot" in with_session.operations
    finally:
        with_session.close()


def test_actual_pilot_search_stages_hits_and_saves_to_collection_with_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    query = "ballet dancer performing a pirouette on stage"
    expected_payload = _make_actual_pilot_result(query)
    monkeypatch.setattr(
        "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
        lambda session, *, query, top_k=10: dict(expected_payload),
    )

    db_path = tmp_path / "collections.sqlite3"
    ctx = _dummy_context(tmp_path)
    server = bridge.BridgeServer(
        ctx,
        collections_path=db_path,
        actual_pilot_retrieval_session=_DummySession(),
    )
    try:
        created = _rpc(server, "col-1", "collection_create", {"title": "D24 Real Ballet Moments"})
        assert created["status"] == "OK"
        collection_id = created["result"]["collection"]["collection_id"]

        search_env = _rpc(
            server,
            "search-1",
            "search_actual_pilot_video",
            {"query": query, "top_k": 20},
        )
        assert search_env["status"] == "OK"
        result = search_env["result"]
        # Exact response parity preserved for all core actual-pilot fields + additive media_accept_snapshot.
        for key, value in expected_payload.items():
            assert result[key] == value
        snap = result["media_accept_snapshot"]
        assert snap == {
            "query_id": expected_payload["authority_receipt"]["authority_id"],
            "query_sha256": expected_payload["authority_receipt"]["query_sha256"],
            "snapshot_sha256": expected_payload["authority_receipt"]["admission_receipt_sha256"],
            "compatibility_sha256": expected_payload["profile_fingerprint"],
        }

        hit_0_key = _hit_key_from_actual_pilot(result, result["hits"][0])
        hit_1_key = _hit_key_from_actual_pilot(result, result["hits"][1])

        # Fail closed BEFORE media_accept_snapshot.
        unacked = _rpc(
            server,
            "add-unacked",
            "collection_add_window",
            {"collection_id": collection_id, "hit": hit_0_key},
        )
        assert unacked["status"] == "ERROR"
        assert unacked["result"]["error_code"] == "COLLECTION_WINDOW_HIT_UNACKNOWLEDGED"

        # Acknowledge snapshot.
        receipt = result["authority_receipt"]
        ack = _rpc(
            server,
            "ack-1",
            "media_accept_snapshot",
            {
                "query_id": receipt["authority_id"],
                "query_sha256": receipt["query_sha256"],
                "snapshot_sha256": receipt["admission_receipt_sha256"],
                "compatibility_sha256": result["profile_fingerprint"],
            },
        )
        assert ack["status"] == "OK"
        assert ack["result"]["status"] == "OK"
        assert ack["result"]["query_id"] == receipt["authority_id"]
        assert ack["result"]["accepted_hit_count"] == 2

        # Save both real hits.
        add_0 = _rpc(
            server,
            "add-0",
            "collection_add_window",
            {"collection_id": collection_id, "hit": hit_0_key},
        )
        assert add_0["status"] == "OK"
        ref_0 = add_0["result"]["reference"]
        assert ref_0["hit_key"]["start_pts"] == 122880
        assert ref_0["hit_key"]["end_pts_exclusive"] == 245760
        assert ref_0["hit_key"]["timebase_num"] == 1
        assert ref_0["hit_key"]["timebase_den"] == 15360
        assert ref_0["hit_key"]["occurrence_id"] == "c11-occ-04-0611d1b98eb8"
        assert ref_0["original_query"] == query
        assert ref_0["original_rank"] == 1

        add_1 = _rpc(
            server,
            "add-1",
            "collection_add_window",
            {"collection_id": collection_id, "hit": hit_1_key},
        )
        assert add_1["status"] == "OK"
        ref_1 = add_1["result"]["reference"]
        assert ref_1["hit_key"]["start_pts"] == 1105920
        assert ref_1["hit_key"]["end_pts_exclusive"] == 1228800
        assert ref_1["hit_key"]["occurrence_id"] == "c11-occ-07-4dc8639e1dc8"

        # Tampered PTS / occurrence / row_id MUST fail closed.
        for field, bad_val in (
            ("start_pts", 122881),
            ("end_pts_exclusive", 245761),
            ("occurrence_id", "c11-occ-99-tampered"),
            ("source_revision_id", f"sha256:{_SHA_F}"),
            ("row_id", 1),
        ):
            tampered = dict(hit_0_key)
            tampered[field] = bad_val
            denied = _rpc(
                server,
                f"tamper-{field}",
                "collection_add_window",
                {"collection_id": collection_id, "hit": tampered},
            )
            assert denied["status"] == "ERROR"
            assert denied["result"]["error_code"] == "COLLECTION_WINDOW_HIT_UNACKNOWLEDGED"
    finally:
        server.close()

    # Restart simulation: fresh BridgeServer on the same SQLite DB reopens both saved windows.
    restarted = bridge.BridgeServer(
        ctx,
        collections_path=db_path,
        actual_pilot_retrieval_session=_DummySession(),
    )
    try:
        listed = _rpc(
            restarted,
            "list-1",
            "collection_list_references",
            {"collection_id": collection_id},
        )
        assert listed["status"] == "OK"
        refs = listed["result"]["references"]
        assert len(refs) == 2
        assert [(r["hit_key"]["occurrence_id"], r["hit_key"]["start_pts"], r["hit_key"]["end_pts_exclusive"]) for r in refs] == [
            ("c11-occ-04-0611d1b98eb8", 122880, 245760),
            ("c11-occ-07-4dc8639e1dc8", 1105920, 1228800),
        ]
    finally:
        restarted.close()


def test_actual_pilot_search_fail_closed_on_no_match_and_empty_or_malformed_bindings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    query = "ballet dancer"
    ctx = _dummy_context(tmp_path)
    server = bridge.BridgeServer(
        ctx,
        collections_path=tmp_path / "collections.sqlite3",
        actual_pilot_retrieval_session=_DummySession(),
    )
    try:
        # 1) NO_MATCH is not staged.
        no_match = _make_actual_pilot_result(query, hits=[], status="NO_MATCH")
        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda session, *, query, top_k=10: dict(no_match),
        )
        env = _rpc(server, "nm-1", "search_actual_pilot_video", {"query": query, "top_k": 5})
        assert env["status"] == "NO_MATCH"
        receipt = no_match["authority_receipt"]
        ack = _rpc(
            server,
            "ack-nm",
            "media_accept_snapshot",
            {
                "query_id": receipt["authority_id"],
                "query_sha256": receipt["query_sha256"],
                "snapshot_sha256": receipt["admission_receipt_sha256"],
                "compatibility_sha256": no_match["profile_fingerprint"],
            },
        )
        assert ack["status"] == "ERROR"
        assert ack["result"]["error_code"] == "MEDIA_ACK_NOT_STAGED"

        # 2) Empty occurrence_bindings produces 0 staged hits (unbound hits cannot be saved).
        unbound_hit = _make_actual_pilot_result(query)["hits"][0]
        unbound_hit["occurrence_bindings"] = []
        unbound_payload = _make_actual_pilot_result(query, hits=[unbound_hit], status="OK")
        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda session, *, query, top_k=10: dict(unbound_payload),
        )
        env2 = _rpc(server, "ub-1", "search_actual_pilot_video", {"query": query, "top_k": 5})
        assert env2["status"] == "OK"
        ack2 = _rpc(
            server,
            "ack-ub",
            "media_accept_snapshot",
            {
                "query_id": receipt["authority_id"],
                "query_sha256": receipt["query_sha256"],
                "snapshot_sha256": receipt["admission_receipt_sha256"],
                "compatibility_sha256": unbound_payload["profile_fingerprint"],
            },
        )
        assert ack2["status"] == "OK"
        assert ack2["result"]["accepted_hit_count"] == 0

        # 3) Malformed binding (missing temporal_binding_sha256) fails closed and stages nothing.
        bad_hit = _make_actual_pilot_result(query)["hits"][0]
        bad_hit["occurrence_bindings"] = [
            {
                "occurrence_id": "c11-occ-04-0611d1b98eb8",
                "source_revision_id": f"sha256:{_SHA_B}",
                "authorization_ref": "auth-ref-04",
            }
        ]
        bad_payload = _make_actual_pilot_result(query, hits=[bad_hit], status="OK")
        monkeypatch.setattr(
            "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
            lambda session, *, query, top_k=10: dict(bad_payload),
        )
        env3 = _rpc(server, "bad-1", "search_actual_pilot_video", {"query": query, "top_k": 5})
        assert env3["status"] == "OK"
        ack3 = _rpc(
            server,
            "ack-bad",
            "media_accept_snapshot",
            {
                "query_id": receipt["authority_id"],
                "query_sha256": receipt["query_sha256"],
                "snapshot_sha256": receipt["admission_receipt_sha256"],
                "compatibility_sha256": bad_payload["profile_fingerprint"],
            },
        )
        assert ack3["status"] == "ERROR"
        assert ack3["result"]["error_code"] == "MEDIA_ACK_NOT_STAGED"
    finally:
        server.close()


def test_actual_pilot_multi_occurrence_bindings_stages_each_verified_binding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    query = "ballet pirouette"
    base = _make_actual_pilot_result(query)
    hit = base["hits"][0]
    hit["occurrence_bindings"].append(
        {
            "occurrence_id": "c11-occ-04-copy-2",
            "source_revision_id": f"sha256:{_SHA_B}",
            "authorization_ref": "auth-ref-04-copy-2",
            "temporal_binding_sha256": _SHA_2,
        }
    )
    payload = _make_actual_pilot_result(query, hits=[hit], status="OK")
    monkeypatch.setattr(
        "vip_fvs.actual_pilot_search_transport.execute_actual_pilot_video_search",
        lambda session, *, query, top_k=10: dict(payload),
    )

    server = bridge.BridgeServer(
        _dummy_context(tmp_path),
        collections_path=tmp_path / "collections.sqlite3",
        actual_pilot_retrieval_session=_DummySession(),
    )
    try:
        col = _rpc(server, "col-m", "collection_create", {"title": "Multi Occ"})
        collection_id = col["result"]["collection"]["collection_id"]
        search_env = _rpc(server, "s-m", "search_actual_pilot_video", {"query": query, "top_k": 5})
        result = search_env["result"]
        receipt = result["authority_receipt"]
        ack = _rpc(
            server,
            "ack-m",
            "media_accept_snapshot",
            {
                "query_id": receipt["authority_id"],
                "query_sha256": receipt["query_sha256"],
                "snapshot_sha256": receipt["admission_receipt_sha256"],
                "compatibility_sha256": result["profile_fingerprint"],
            },
        )
        assert ack["status"] == "OK"
        assert ack["result"]["accepted_hit_count"] == 2

        for idx in (0, 1):
            key = _hit_key_from_actual_pilot(result, result["hits"][0], binding_index=idx)
            saved = _rpc(
                server,
                f"save-{idx}",
                "collection_add_window",
                {"collection_id": collection_id, "hit": key},
            )
            assert saved["status"] == "OK"
    finally:
        server.close()


# ---------------------------------------------------------------------------
# D24 Check 4: render_admitted_preview in preview_catalog.py
# ---------------------------------------------------------------------------


def _generate_test_mp4(path: Path, *, size: str = "640x360", duration: int = 6) -> None:
    from tests.vip_fvs.tool_paths import require_ffmpeg_or_skip

    ffmpeg = require_ffmpeg_or_skip("ffmpeg not installed")
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-nostdin",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={size}:rate=10:duration={duration}",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-y",
            str(path),
        ],
        check=True,
        capture_output=True,
        timeout=30,
    )
    os.chmod(path, 0o444)


def test_render_admitted_preview_contact_sheet_and_filmstrip_without_synthetic_opt_in(
    tmp_path: Path,
) -> None:
    source = tmp_path / "admitted_sample.mp4"
    _generate_test_mp4(source)
    before_bytes = source.read_bytes()
    before_sha = hashlib.sha256(before_bytes).hexdigest()
    before_mtime = source.stat().st_mtime_ns

    cache_root = tmp_path / "preview-cache"
    revision_id = f"sha256:{before_sha}"

    row_sheet = preview_catalog.render_admitted_preview(
        source,
        cache_root,
        source_revision_id=revision_id,
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    row_strip = preview_catalog.render_admitted_preview(
        source,
        cache_root,
        source_revision_id=revision_id,
        stream_index=0,
        kind="FILMSTRIP",
    )

    assert row_sheet["preview_kind"] == "CONTACT_SHEET"
    assert row_strip["preview_kind"] == "FILMSTRIP"
    assert stat.S_IMODE(cache_root.stat().st_mode) == 0o700
    assert stat.S_IMODE((cache_root / "catalog.json").stat().st_mode) == 0o600
    assert stat.S_IMODE((cache_root / row_sheet["preview_ref"]).stat().st_mode) == 0o600
    assert stat.S_IMODE((cache_root / row_strip["preview_ref"]).stat().st_mode) == 0o600

    for kind, expected_layout in (("CONTACT_SHEET", "3x2"), ("FILMSTRIP", "6x1")):
        disposition, metadata, artifact = preview_catalog.resolve_cached_preview(
            cache_root,
            source_revision_id=revision_id,
            stream_index=0,
            kind=kind,
        )
        assert disposition is PreviewDisposition.ADMITTED
        assert metadata is not None
        assert metadata["layout"] == expected_layout
        assert metadata["frame_count"] == 6
        assert artifact is not None
        assert artifact.startswith(b"\xff\xd8")
        assert len(artifact) <= preview_catalog.MAX_PREVIEW_BYTES

    # Zero mutation of read-only source video.
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before_sha
    assert source.stat().st_mtime_ns == before_mtime


def test_render_admitted_preview_enforces_40kib_cap_and_portrait_compression(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1) Hard 40 KiB cap enforced even if ffmpeg produces >40 KiB.
    source = tmp_path / "dummy.mp4"
    source.write_bytes(b"not-used-by-mock-ffmpeg")
    os.chmod(source, 0o444)
    cache_root = tmp_path / "cache-oversized"

    def fake_run(cmd, **kwargs):
        out_path = Path(cmd[-1])
        out_path.write_bytes(b"\xff\xd8" + b"\x00" * (preview_catalog.MAX_PREVIEW_BYTES + 1))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(preview_catalog.subprocess, "run", fake_run)
    with pytest.raises(ValueError, match="CACHED_PREVIEW_UNAVAILABLE"):
        preview_catalog.render_admitted_preview(
            source,
            cache_root,
            source_revision_id=f"sha256:{_SHA_A}",
            stream_index=0,
            kind="CONTACT_SHEET",
        )
    assert not (cache_root / "catalog.json").exists()

    # 2) Real portrait 1080x1920 high-detail video stays <= 40 KiB.
    monkeypatch.undo()
    portrait = tmp_path / "portrait.mp4"
    _generate_test_mp4(portrait, size="1080x1920", duration=6)
    portrait_cache = tmp_path / "cache-portrait"
    row = preview_catalog.render_admitted_preview(
        portrait,
        portrait_cache,
        source_revision_id=f"sha256:{_SHA_B}",
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    disp, _, artifact = preview_catalog.resolve_cached_preview(
        portrait_cache,
        source_revision_id=f"sha256:{_SHA_B}",
        stream_index=0,
        kind="CONTACT_SHEET",
    )
    assert disp is PreviewDisposition.ADMITTED
    assert artifact is not None
    assert artifact.startswith(b"\xff\xd8")
    assert len(artifact) <= preview_catalog.MAX_PREVIEW_BYTES
    assert row["preview_ref"]


def test_render_admitted_preview_refuses_symlinks_and_relative_paths(tmp_path: Path) -> None:
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real_source = real_dir / "video.mp4"
    _generate_test_mp4(real_source, duration=2)

    link_source = tmp_path / "link.mp4"
    link_source.symlink_to(real_source)

    link_dir = tmp_path / "link-dir"
    link_dir.symlink_to(real_dir, target_is_directory=True)

    real_cache = tmp_path / "real-cache"
    real_cache.mkdir(mode=0o700)
    link_cache = tmp_path / "link-cache"
    link_cache.symlink_to(real_cache, target_is_directory=True)

    rev = f"sha256:{_SHA_C}"

    # Symlinked source file
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            link_source, real_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked source ancestor directory
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            link_dir / "video.mp4", real_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked cache root
    with pytest.raises(ValueError, match="PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
        preview_catalog.render_admitted_preview(
            real_source, link_cache, source_revision_id=rev, stream_index=0
        )

    # Symlinked cache root ancestor
    with pytest.raises(ValueError, match="PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
        preview_catalog.render_admitted_preview(
            real_source, link_dir / "nested-cache", source_revision_id=rev, stream_index=0
        )

    # Relative path refused
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            Path("relative.mp4"), real_cache, source_revision_id=rev, stream_index=0
        )


def test_render_admitted_preview_revision_binding_and_synthetic_opt_in_preserved(
    tmp_path: Path,
) -> None:
    source = tmp_path / "sample.mp4"
    _generate_test_mp4(source, duration=2)
    cache_root = tmp_path / "cache"

    # Raw 64-hex digest (missing sha256: prefix) is refused by PreviewCacheIdentity.
    with pytest.raises(ValueError):
        preview_catalog.render_admitted_preview(
            source, cache_root, source_revision_id=_SHA_A, stream_index=0
        )

    # render_synthetic_preview still requires synthetic_opt_in=True.
    with pytest.raises(ValueError, match="SYNTHETIC_PREVIEW_OPT_IN_REQUIRED"):
        preview_catalog.render_synthetic_preview(
            source, cache_root, source_revision_id=f"sha256:{_SHA_A}", stream_index=0
        )

    # Admitted preview bound to revision A is MISSING for revision B.
    preview_catalog.render_admitted_preview(
        source, cache_root, source_revision_id=f"sha256:{_SHA_A}", stream_index=0
    )
    disp_b, _, _ = preview_catalog.resolve_cached_preview(
        cache_root, source_revision_id=f"sha256:{_SHA_B}", stream_index=0, kind="CONTACT_SHEET"
    )
    assert disp_b is PreviewDisposition.MISSING
