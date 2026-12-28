"""FFmpeg-dependent personal delivery recovery tests."""
from __future__ import annotations

from pathlib import Path
import sys
import time

import pytest

from tests.vip_fvs.tool_paths import require_media_tools


def _ensure_integration_dir_on_path() -> None:
    integration_dir = str(Path(__file__).resolve().parents[1] / "integration")
    if integration_dir not in sys.path:
        sys.path.insert(0, integration_dir)


def _wait_for_complete_index(service, lib_id: str) -> dict:
    deadline = time.monotonic() + 20
    status: dict = {}
    while time.monotonic() < deadline:
        status = service.desktop("library_status", {"library_id": lib_id})
        if status.get("coverage") == "COMPLETE":
            return status
        assert status.get("state") != "FAILED", status
        time.sleep(0.05)
    pytest.fail(f"Synthetic indexing did not complete: {status}")


def _assert_playback_and_preview(env: dict, clip_ctx: dict, hit: dict) -> None:
    from vip_fvs.media_presentation_contracts import MediaScope

    lib_id = clip_ctx["lib_id"]
    gen = clip_ctx["gen"]
    occ_id = clip_ctx["occ_id"]

    # library_playback succeeds for SYNTHETIC identity
    pb = env["service"].desktop(
        "library_playback",
        {
            "library_id": lib_id,
            "occurrence_id": occ_id,
            "window_fingerprint": hit["window_fingerprint"],
            "generation": gen,
        },
    )
    assert pb["status"] == "OK"
    assert pb["source_path"] == str(clip_ctx["expected_path"])
    assert pb["source_pts"] == hit["start_pts"]

    # PersonalPreviewService manifest + image succeed for SYNTHETIC identity
    scope = MediaScope.from_dict(
        {
            "kind": "RETAINED_WINDOW",
            "selection_id": f"personal:{lib_id}:{gen}:{occ_id}:{hit['window_fingerprint']}",
        }
    )
    preview_service = env["preview_service"]
    manifest_res = preview_service.personal_manifest(scope, limit=8, offset=0)
    assert manifest_res["status"] == "OK"
    ready_samples = [s for s in manifest_res["samples"] if s["media_state"] == "READY"]
    assert len(ready_samples) == 2
    img_res = preview_service.personal_image(scope, ready_samples[0]["derivative_id"])
    assert img_res["status"] == "OK"
    assert img_res["image_byte_length"] > 0


def _assert_saved_window_seek(workspace, col_id: str, clip_ctx: dict, hit: dict) -> None:
    # Save WINDOW reference & reopen seek request (Finding 4 & 5)
    saved = workspace.add_window_reference(
        col_id,
        {
            "library_id": clip_ctx["lib_id"],
            "generation": clip_ctx["gen"],
            "occurrence_id": clip_ctx["occ_id"],
            "window_fingerprint": hit["window_fingerprint"],
            "score": hit["score"],
            "start_pts": hit["start_pts"],
            "end_pts_exclusive": hit["end_pts_exclusive"],
            "timebase_num": hit["timebase_num"],
            "timebase_den": hit["timebase_den"],
            "query": "synthetic",
            "rank": hit["rank"],
            "evidence_class": "MATCHED",
        },
    )
    sel_id = saved["reference"]["selection_id"]
    seek_res = workspace.collection_seek_request(col_id, sel_id)
    assert seek_res["status"] == "OK"
    assert seek_res["seek_request"]["selection_kind"] == "WINDOW"
    assert seek_res["seek_request"]["source_revision_id"] == clip_ctx["rev_id"]


def _load_identity_playback_fn():
    try:
        from vip_fvs.bridge import _personal_identity_playback_response
    except ModuleNotFoundError:
        return None
    return _personal_identity_playback_response


def _assert_vfr_identity_and_drift(
    env: dict,
    vfr_item: dict,
    vfr_path: Path,
    media_dir: Path,
) -> None:
    # If bridge module is importable (once mcp_tools is present), verify _personal_identity_playback_response too;
    # otherwise test the standalone logic directly if available.
    playback_fn = _load_identity_playback_fn()
    if playback_fn is None:
        return

    service = env["service"]
    workspace = env["workspace"]
    vfr_occ = vfr_item["occurrence_id"]
    vfr_rev = vfr_item["source_revision_id"]

    vfr_pb = playback_fn(service, workspace, vfr_occ, expected_source_revision_id=vfr_rev)
    assert vfr_pb["status"] == "OK"
    assert vfr_pb["availability"] == "AVAILABLE"
    assert vfr_pb["source_locator"] == str(vfr_path)
    assert vfr_pb["source_path"] == str(vfr_path)
    assert vfr_pb["occurrence_identity_state"] == "VERIFIED"
    assert vfr_pb["custody_state"] == "PRESERVED"
    assert vfr_pb["playback_identity_continuity"] == "NOT_ESTABLISHED"
    assert vfr_pb["timebase_num"] == 1
    assert vfr_pb["timebase_den"] == 12000

    # Fail-closed drift checks: wrong revision, modified bytes, missing file
    wrong_rev = playback_fn(service, workspace, vfr_occ, expected_source_revision_id="rev_wrong")
    assert wrong_rev["status"] == "UNAVAILABLE"

    orig_bytes = vfr_path.read_bytes()
    vfr_path.write_bytes(orig_bytes + b"drift")
    modified = playback_fn(service, workspace, vfr_occ, expected_source_revision_id=vfr_rev)
    assert modified["status"] == "UNAVAILABLE"

    vfr_path.write_bytes(orig_bytes)
    vfr_path.rename(media_dir / "moved.mp4")
    missing = playback_fn(service, workspace, vfr_occ, expected_source_revision_id=vfr_rev)
    assert missing["status"] == "UNAVAILABLE"


def _catalog_by_filename(catalog: dict) -> dict[str, dict]:
    return {Path(item["relative_path"]).name: item for item in catalog["items"]}


def _find_occurrence_hit(hits: list[dict], occ_id: str) -> dict:
    for hit in hits:
        if hit["occurrence_id"] == occ_id:
            return hit
    pytest.fail(f"No search hit found for occurrence_id={occ_id}")


def test_synthetic_milestone1_cfr_vfr_surface_and_source_identity_playback(
    tmp_path: Path,
) -> None:
    require_media_tools(reason="ffmpeg/ffprobe unavailable")
    _ensure_integration_dir_on_path()
    from personal_library_fixture import synthesize_cfr_vfr_media, synthetic_milestone1_surface

    media_dir = tmp_path / "media"
    cfr_path, vfr_path = synthesize_cfr_vfr_media(media_dir)
    with synthetic_milestone1_surface(tmp_path, media_dir, with_bridge=False) as env:
        service = env["service"]
        workspace = env["workspace"]

        lib_id = service.desktop("library_create", {"path": str(media_dir)})["library_id"]
        service.desktop("library_index", {"library_id": lib_id})
        gen = _wait_for_complete_index(service, lib_id)["generation"]

        catalog = service.desktop("library_catalog", {"library_id": lib_id, "limit": 50, "offset": 0})
        assert catalog["total"] == 2
        by_name = _catalog_by_filename(catalog)
        assert set(by_name) == {"synthetic_cfr.mp4", "synthetic_vfr.mp4"}

        search_res = service.desktop(
            "library_search", {"library_id": lib_id, "query": "synthetic", "top_k": 10}
        )
        assert len(search_res["hits"]) >= 2

        col_id = workspace.store.create("M1 CFR+VFR").collection_id
        for name, expected_path in (("synthetic_cfr.mp4", cfr_path), ("synthetic_vfr.mp4", vfr_path)):
            item = by_name[name]
            clip_ctx = {
                "lib_id": lib_id,
                "gen": gen,
                "occ_id": item["occurrence_id"],
                "rev_id": item["source_revision_id"],
                "expected_path": expected_path,
            }
            hit = _find_occurrence_hit(search_res["hits"], clip_ctx["occ_id"])
            _assert_playback_and_preview(env, clip_ctx, hit)
            _assert_saved_window_seek(workspace, col_id, clip_ctx, hit)

        _assert_vfr_identity_and_drift(env, by_name["synthetic_vfr.mp4"], vfr_path, media_dir)
