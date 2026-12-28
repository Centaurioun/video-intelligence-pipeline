"""FFmpeg-dependent personal delivery recovery tests."""
from __future__ import annotations

from pathlib import Path
import sys
import time

import pytest

from tests.vip_fvs.tool_paths import require_media_tools


def test_synthetic_milestone1_cfr_vfr_surface_and_source_identity_playback(
    tmp_path: Path,
) -> None:
    require_media_tools(reason="ffmpeg/ffprobe unavailable")
    integration_dir = str(Path(__file__).resolve().parents[1] / "integration")
    if integration_dir not in sys.path:
        sys.path.insert(0, integration_dir)
    from personal_library_fixture import synthesize_cfr_vfr_media, synthetic_milestone1_surface
    from vip_fvs.media_presentation_contracts import MediaScope

    media_dir = tmp_path / "media"
    cfr_path, vfr_path = synthesize_cfr_vfr_media(media_dir)
    with synthetic_milestone1_surface(tmp_path, media_dir, with_bridge=False) as env:
        service = env["service"]
        workspace = env["workspace"]
        preview_service = env["preview_service"]

        lib_id = service.desktop("library_create", {"path": str(media_dir)})["library_id"]
        service.desktop("library_index", {"library_id": lib_id})
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            status = service.desktop("library_status", {"library_id": lib_id})
            if status.get("coverage") == "COMPLETE":
                break
            assert status.get("state") != "FAILED", status
            time.sleep(0.05)
        else:
            pytest.fail(f"Synthetic indexing did not complete: {status}")

        gen = status["generation"]
        catalog = service.desktop("library_catalog", {"library_id": lib_id, "limit": 50, "offset": 0})
        assert catalog["total"] == 2
        by_name = {Path(item["relative_path"]).name: item for item in catalog["items"]}
        assert set(by_name) == {"synthetic_cfr.mp4", "synthetic_vfr.mp4"}

        search_res = service.desktop("library_search", {"library_id": lib_id, "query": "synthetic", "top_k": 10})
        assert len(search_res["hits"]) >= 2

        col_id = workspace.store.create("M1 CFR+VFR").collection_id
        for name, expected_path in (("synthetic_cfr.mp4", cfr_path), ("synthetic_vfr.mp4", vfr_path)):
            occ_id = by_name[name]["occurrence_id"]
            rev_id = by_name[name]["source_revision_id"]
            hit = next(h for h in search_res["hits"] if h["occurrence_id"] == occ_id)

            # library_playback succeeds for SYNTHETIC identity
            pb = service.desktop("library_playback", {
                "library_id": lib_id,
                "occurrence_id": occ_id,
                "window_fingerprint": hit["window_fingerprint"],
                "generation": gen,
            })
            assert pb["status"] == "OK"
            assert pb["source_path"] == str(expected_path)
            assert pb["source_pts"] == hit["start_pts"]

            # PersonalPreviewService manifest + image succeed for SYNTHETIC identity
            scope = MediaScope.from_dict({
                "kind": "RETAINED_WINDOW",
                "selection_id": f"personal:{lib_id}:{gen}:{occ_id}:{hit['window_fingerprint']}",
            })
            manifest_res = preview_service.personal_manifest(scope, limit=8, offset=0)
            assert manifest_res["status"] == "OK"
            ready_samples = [s for s in manifest_res["samples"] if s["media_state"] == "READY"]
            assert len(ready_samples) == 2
            img_res = preview_service.personal_image(scope, ready_samples[0]["derivative_id"])
            assert img_res["status"] == "OK" and img_res["image_byte_length"] > 0

            # Save WINDOW reference & reopen seek request (Finding 4 & 5)
            saved = workspace.add_window_reference(col_id, {
                "library_id": lib_id,
                "generation": gen,
                "occurrence_id": occ_id,
                "window_fingerprint": hit["window_fingerprint"],
                "score": hit["score"],
                "start_pts": hit["start_pts"],
                "end_pts_exclusive": hit["end_pts_exclusive"],
                "timebase_num": hit["timebase_num"],
                "timebase_den": hit["timebase_den"],
                "query": "synthetic",
                "rank": hit["rank"],
                "evidence_class": "MATCHED",
            })
            sel_id = saved["reference"]["selection_id"]
            seek_res = workspace.collection_seek_request(col_id, sel_id)
            assert seek_res["status"] == "OK"
            assert seek_res["seek_request"]["selection_kind"] == "WINDOW"
            assert seek_res["seek_request"]["source_revision_id"] == rev_id

        # If bridge module is importable (once mcp_tools is present), verify _personal_identity_playback_response too;
        # otherwise test the standalone logic directly if available.
        try:
            from vip_fvs.bridge import _personal_identity_playback_response
        except ModuleNotFoundError:
            return
        vfr_occ = by_name["synthetic_vfr.mp4"]["occurrence_id"]
        vfr_rev = by_name["synthetic_vfr.mp4"]["source_revision_id"]
        vfr_pb = _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )
        assert vfr_pb["status"] == "OK"
        assert vfr_pb["availability"] == "AVAILABLE"
        assert vfr_pb["source_locator"] == str(vfr_path)
        assert vfr_pb["source_path"] == str(vfr_path)
        assert vfr_pb["occurrence_identity_state"] == "VERIFIED"
        assert vfr_pb["custody_state"] == "PRESERVED"
        assert vfr_pb["playback_identity_continuity"] == "NOT_ESTABLISHED"
        assert vfr_pb["timebase_num"] == 1 and vfr_pb["timebase_den"] == 12000

        # Fail-closed drift checks: wrong revision, modified bytes, missing file
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id="rev_wrong",
        )["status"] == "UNAVAILABLE"
        orig_bytes = vfr_path.read_bytes()
        vfr_path.write_bytes(orig_bytes + b"drift")
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )["status"] == "UNAVAILABLE"
        vfr_path.write_bytes(orig_bytes)
        vfr_path.rename(media_dir / "moved.mp4")
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )["status"] == "UNAVAILABLE"
