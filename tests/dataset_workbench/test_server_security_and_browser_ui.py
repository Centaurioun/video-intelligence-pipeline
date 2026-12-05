from __future__ import annotations

from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import urllib.error
import urllib.request

from PIL import Image
import pytest

from dataset_workbench.cli import main as workbench_cli
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.server import create_workbench_server

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def _extract_workbench_token(html_doc: str) -> str:
    match = re.search(r'<meta\s+name="workbench-token"\s+content="([^"]+)"', html_doc)
    assert match is not None, "missing workbench-token meta tag in GET / HTML"
    return match.group(1)


def _seed_workspace(
    tmp_path: Path,
    *,
    filenames: tuple[str, ...] = (
        "ballet_arabesque_01.png",
        "ballet_plie_02.png",
        "ballet_tendu_03.png",
        "ballet_retire_04.png",
    ),
    grant_rights: bool = True,
) -> tuple[Path, Path]:
    src = tmp_path / "src_imgs"
    src.mkdir(parents=True, exist_ok=True)
    for idx, fname in enumerate(filenames):
        img = Image.new("RGB", (360, 320), (35 + 40 * (idx % 5), 70 + 25 * (idx % 4), 120))
        img.save(src / fname, format="PNG")
    ws = tmp_path / "ws"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src)]) == 0
    if grant_rights:
        assert (
            workbench_cli(
                [
                    "set-rights",
                    "--workspace",
                    str(ws),
                    "--all",
                    "--eval-eligible",
                    "true",
                    "--third-party-ai",
                    "true",
                    "--minors-excluded",
                    "true",
                    "--license-ref",
                    "owner_sec_test_01",
                ]
            )
            == 0
        )
    return ws, src


def _http_raw(
    port: int,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        raw = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_headers, raw
    finally:
        conn.close()


def test_loopback_binding_and_http_security_hardening(tmp_path: Path) -> None:
    ws, _ = _seed_workspace(tmp_path)

    with pytest.raises(ValueError, match="LOOPBACK_HOST_ONLY"):
        create_workbench_server(ws, host="0.0.0.0", port=0)

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"

        # 1. GET / sets HttpOnly; SameSite=Strict; Path=/media/ cookie, CSP, meta token, zero CORS
        status, headers, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        assert status == 200
        assert "access-control-allow-origin" not in headers
        assert headers.get("content-security-policy") == (
            "default-src 'self'; script-src 'self'; img-src 'self'"
        )
        assert headers.get("x-content-type-options") == "nosniff"
        assert headers.get("x-frame-options") == "DENY"
        assert headers.get("referrer-policy") == "no-referrer"
        assert headers.get("cache-control") == "no-store"

        set_cookie = headers.get("set-cookie", "")
        assert "wb_session=" in set_cookie
        assert "HttpOnly" in set_cookie
        assert "SameSite=Strict" in set_cookie
        assert "Path=/media/" in set_cookie

        html_text = raw_html.decode("utf-8")
        token = _extract_workbench_token(html_text)
        cookie_pair = set_cookie.split(";", 1)[0]

        # 2. Reject bad Host (403) and missing Host (403)
        st_bad_host, hdr_bad_host, _ = _http_raw(
            port, "GET", "/api/assets", headers={"Host": "evil.example", "X-Workbench-Token": token}
        )
        assert st_bad_host == 403
        assert "access-control-allow-origin" not in hdr_bad_host

        # 3. Reject cross-origin Origin and Sec-Fetch-Site (403)
        st_origin, hdr_origin, _ = _http_raw(
            port,
            "GET",
            "/api/assets",
            headers={"Host": base_host, "Origin": "http://evil.example", "X-Workbench-Token": token},
        )
        assert st_origin == 403
        assert "access-control-allow-origin" not in hdr_origin

        st_fetch_site, _, _ = _http_raw(
            port,
            "GET",
            "/api/assets",
            headers={"Host": base_host, "Sec-Fetch-Site": "cross-site", "X-Workbench-Token": token},
        )
        assert st_fetch_site == 403

        # 4. Reject /api/* without or with wrong X-Workbench-Token (403)
        for api_path in (
            "/api/assets",
            "/api/gallery",
            "/api/dedup",
            "/api/followup",
            "/api/consensus",
            "/api/rules",
            "/api/queue",
            "/api/adjudicate",
            "/api/split",
            "/api/curation",
            "/api/stats",
        ):
            st_no_tok, hdr_no_tok, _ = _http_raw(port, "GET", api_path, headers={"Host": base_host})
            assert st_no_tok == 403
            assert "access-control-allow-origin" not in hdr_no_tok

            st_bad_tok, _, _ = _http_raw(
                port,
                "GET",
                api_path,
                headers={"Host": base_host, "X-Workbench-Token": "wrong-token"},
            )
            assert st_bad_tok == 403

        # Reject PATCH /api/rights without token (403)
        st_patch_no_tok, _, _ = _http_raw(
            port,
            "PATCH",
            "/api/rights",
            headers={"Host": base_host, "Content-Type": "application/json", "Content-Length": "2"},
            body=b"{}",
        )
        assert st_patch_no_tok == 403

        # 5. Reject > 10 MiB POST body (413)
        st_big, hdr_big, _ = _http_raw(
            port,
            "POST",
            "/api/reviews",
            headers={
                "Host": base_host,
                "X-Workbench-Token": token,
                "Content-Type": "application/json",
                "Content-Length": str(10 * 1024 * 1024 + 1),
            },
            body=b"{}",
        )
        assert st_big == 413
        assert "access-control-allow-origin" not in hdr_big

        # 6. /media/* requires wb_session cookie and blocks traversal + symlink escapes
        st_assets, _, raw_assets = _http_raw(
            port, "GET", "/api/assets", headers={"Host": base_host, "X-Workbench-Token": token}
        )
        assert st_assets == 200
        assets_doc = json.loads(raw_assets.decode("utf-8"))
        thumb_name = Path(assets_doc["assets"][0]["thumb_relpath"]).name

        st_no_cookie, _, _ = _http_raw(
            port, "GET", f"/media/thumbs/{thumb_name}", headers={"Host": base_host}
        )
        assert st_no_cookie == 403

        for bad_media in (
            "/media/../workbench.sqlite",
            "/media/thumbs/..%2Fworkbench.sqlite",
            "/media/thumbs/../secret.png",
            "/media/vault/originals/secret.png",
        ):
            st_trav, _, _ = _http_raw(
                port,
                "GET",
                bad_media,
                headers={"Host": base_host, "Cookie": cookie_pair},
            )
            assert st_trav in (403, 404)

        # Symlink inside cache/thumbs/ must be rejected via O_NOFOLLOW (403)
        outside_secret = tmp_path / "outside_secret.png"
        outside_secret.write_bytes(b"SECRET_PNG")
        symlink_thumb = ws / "cache" / "thumbs" / "evil_symlink.png"
        symlink_thumb.symlink_to(outside_secret)
        st_sym, _, _ = _http_raw(
            port,
            "GET",
            "/media/thumbs/evil_symlink.png",
            headers={"Host": base_host, "Cookie": cookie_pair},
        )
        assert st_sym == 403

        # Valid thumb loads 200 with cookie
        st_ok_thumb, _, thumb_bytes = _http_raw(
            port,
            "GET",
            f"/media/thumbs/{thumb_name}",
            headers={"Host": base_host, "Cookie": cookie_pair},
        )
        assert st_ok_thumb == 200
        assert thumb_bytes.startswith(b"\x89PNG")
    finally:
        server.shutdown()
        server.server_close()


def test_screens_1_to_3_apis_dedup_fts5_rights_permuted_partial_and_followup(
    tmp_path: Path,
) -> None:
    # Seed initial empty workspace, then test bulk import via UI API /api/import
    ws = tmp_path / "ws_api"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0

    src = tmp_path / "bulk_src"
    src.mkdir()
    base_img = Image.new("RGB", (360, 320), (40, 120, 180))
    base_img.save(src / "ballet_arabesque_01.png", format="PNG")
    # Save identical pixel copy under a different filename/metadata so dedup clusters them
    base_img.save(src / "ballet_arabesque_copy.jpg", format="JPEG", quality=98)
    Image.new("RGB", (360, 320), (200, 40, 90)).save(src / "ballet_plie_02.png", format="PNG")
    Image.new("RGB", (360, 320), (15, 200, 75)).save(src / "ballet_tendu_03.png", format="PNG")

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"
        _, headers, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        token = _extract_workbench_token(raw_html.decode("utf-8"))
        cookie_pair = headers["set-cookie"].split(";", 1)[0]

        def _api(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            req_headers = {"Host": base_host, "X-Workbench-Token": token}
            raw_body: bytes | None = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                req_headers["Content-Type"] = "application/json"
                req_headers["Content-Length"] = str(len(raw_body))
            st, _, raw = _http_raw(port, method, path, headers=req_headers, body=raw_body)
            return st, json.loads(raw.decode("utf-8"))

        # Screen 1a: Bulk import via /api/import + FTS5 multilingual search (/api/gallery)
        st, imp_doc = _api("POST", "/api/import", {"folder": str(src), "source_domain": "studio_local"})
        assert st == 200
        assert imp_doc["ingested_count"] == 4

        st, gal_doc = _api("GET", "/api/gallery?q=arabesk")
        assert st == 200
        assert gal_doc["total_count"] >= 2
        assert any("AMBIGUOUS_TERM" in w for w in gal_doc["ambiguous_term_warnings"])

        # Screen 1b: Dedup cluster inspection via /api/dedup (GET & POST)
        st, dedup_doc = _api("GET", "/api/dedup")
        assert st == 200
        assert dedup_doc["total_assets"] == 4
        assert dedup_doc["duplicate_clusters"] >= 1
        assert len(dedup_doc["clusters"]) >= 1

        st, dedup_run = _api("POST", "/api/dedup", {"phash_threshold": 8, "dhash_threshold": 10})
        assert st == 200
        assert dedup_run["duplicate_clusters"] >= 1

        # Screen 1c: 4-flag rights editing (strict non-fabrication + per-asset PATCH/POST)
        first_asset_id = gal_doc["items"][0]["asset_id"]
        st_bad_rights, err_rights = _api(
            "POST",
            "/api/rights",
            {
                "asset_id": first_asset_id,
                "catalogue_eligible": True,
                "eval_eligible": True,
                "third_party_ai_processing_eligible": True,
                "training_eligible": True,
                "minors_excluded": True,
                "license_or_grant_ref": "owner_manual_test",
                "derived_artifact_cleared": False,
            },
        )
        assert st_bad_rights == 400
        assert "DERIVED_ARTIFACT_CLEARED_REQUIRED" in err_rights["error"]

        st_ok_rights, ok_rights = _api(
            "POST",
            "/api/rights",
            {
                "all": True,
                "catalogue_eligible": True,
                "eval_eligible": True,
                "third_party_ai_processing_eligible": True,
                "training_eligible": False,
                "minors_excluded": True,
                "pii_redacted": True,
                "license_or_grant_ref": "owner_manual_eval_only",
            },
        )
        assert st_ok_rights == 200
        assert ok_rights["updated_count"] == 4

        # Screen 2: 4/6/9/12 contact-sheet + adaptive intensity (1+1 / 3+3 / 5+5) + permuted sheets
        st_sheets, sheets_doc = _api(
            "POST",
            "/api/sheets",
            {
                "grid_size": 4,
                "mode": "permuted",
                "intensity": "1+1",
                "presentation_seed": "ui_perm_seed",
            },
        )
        assert st_sheets == 200
        assert "sheets" in sheets_doc
        assert len(sheets_doc["sheets"]) == 2
        orders = [[t["asset_id"] for t in s["tiles"]] for s in sheets_doc["sheets"]]
        assert orders[0] != orders[1]
        sheet_id = sheets_doc["sheets"][0]["sheet_id"]

        st_prompt, prompt_doc = _api(
            "POST",
            "/api/prompts",
            {"sheet_id": sheet_id, "target_hint": "openai_chatgpt"},
        )
        assert st_prompt == 200
        assert "T01" in prompt_doc["prompt_text"]
        assert "ballet_arabesque_01" not in prompt_doc["prompt_text"]

        # Screen 3a: Raw JSON paste validator with markdown fences + PARTIAL_RECOVERED
        partial_payload = {
            "schema_version": "ft1_silver_panel_response.v1",
            "sheet_id": sheet_id,
            "profile_sha256": prompt_doc["profile_sha256"],
            "prompt_sha256": prompt_doc["prompt_sha256"],
            "provider_family": "openai_chatgpt",
            "observed_model_id": "gpt-ui-test",
            "tiles": [
                {
                    "slot_id": f"T0{idx}",
                    "image_observed": True,
                    "camera_angle": "profile_90",
                    "visibility_flags": ["clear_full_body"],
                    "anatomical_observations": {},
                    "concepts": {"passe": "present_strict"} if idx == 4 else {"arabesque": "present_strict"},
                    "abstention_reason": "NONE",
                    "brief_visual_evidence": "<img src=x onerror=window.__xss=1> synthetic note",
                }
                for idx in range(1, 5)
            ],
        }
        fenced_raw = f"```json\n{json.dumps(partial_payload)}\n```"
        st_rev, rev_doc = _api(
            "POST",
            "/api/reviews",
            {
                "sheet_id": sheet_id,
                "provider_family": "openai_chatgpt",
                "observed_model_id": "gpt-ui-test",
                "raw_text": fenced_raw,
                "allow_partial_recovery": True,
            },
        )
        assert st_rev == 200
        assert rev_doc["import_status"] == "PARTIAL_RECOVERED"
        assert rev_doc["committed_tiles"] == ["T01", "T02", "T03"]
        assert rev_doc["rejected_tiles"] == ["T04"]
        assert len(rev_doc["errors"]) == 1

        # Screen 3b: Blind full-res follow-up packet export (/api/followup + /media/followups/*)
        st_fup, fup_doc = _api(
            "POST",
            "/api/followup",
            {"asset_id": first_asset_id, "target_hint": "google_gemini"},
        )
        assert st_fup == 200
        assert fup_doc["followup_id"].startswith("fup_")
        assert fup_doc["asset_id"] == first_asset_id
        assert fup_doc["media_followup_url"].startswith("/media/followups/followup_")
        assert "ballet_arabesque" not in fup_doc["prompt_text"]

        st_fup_img, _, fup_bytes = _http_raw(
            port,
            "GET",
            fup_doc["media_followup_url"],
            headers={"Host": base_host, "Cookie": cookie_pair},
        )
        assert st_fup_img == 200
        assert fup_bytes.startswith(b"\x89PNG")

        st_fup_list, fup_list_doc = _api("GET", "/api/followup")
        assert st_fup_list == 200
        assert any(p["followup_id"] == fup_doc["followup_id"] for p in fup_list_doc["followups"])
    finally:
        server.shutdown()
        server.server_close()


def test_screens_4_and_5_apis_consensus_rules_queue_adjudicate_split_curation_stats_and_sidecars(
    tmp_path: Path,
) -> None:
    ws = tmp_path / "ws_phase3_api"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0

    src = tmp_path / "phase3_src"
    from PIL import ImageDraw

    for g_idx in range(4):
        gdir = src / f"studio_{g_idx}"
        gdir.mkdir(parents=True)
        for i in range(2):
            img = Image.new(
                "RGB",
                (340, 320),
                (30 + 50 * g_idx, 50 + 40 * i, 90 + 25 * g_idx),
            )
            draw = ImageDraw.Draw(img)
            # Distinct geometric layout per studio so perceptual hashing keeps studios separate
            x0 = 20 + g_idx * 65 + i * 20
            y0 = 20 + g_idx * 45
            draw.rectangle((x0, y0, x0 + 80, y0 + 130), fill=(240, 220, 40), outline=(0, 0, 0))
            draw.ellipse((240 - g_idx * 55, 180, 315 - g_idx * 55, 285), fill=(40, 200, 230))
            img.save(gdir / f"ballet_pose_{g_idx}_{i}.png", format="PNG")

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"
        _, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        token = _extract_workbench_token(raw_html.decode("utf-8"))

        def _api(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            req_headers = {"Host": base_host, "X-Workbench-Token": token}
            raw_body: bytes | None = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                req_headers["Content-Type"] = "application/json"
                req_headers["Content-Length"] = str(len(raw_body))
            st, _, raw = _http_raw(port, method, path, headers=req_headers, body=raw_body)
            return st, json.loads(raw.decode("utf-8"))

        st, imp = _api("POST", "/api/import", {"folder": str(src), "source_domain": "phase3_api"})
        assert st == 200 and imp["ingested_count"] == 8

        st, _ = _api(
            "POST",
            "/api/rights",
            {
                "all": True,
                "catalogue_eligible": True,
                "eval_eligible": True,
                "third_party_ai_processing_eligible": True,
                "training_eligible": True,
                "minors_excluded": True,
                "pii_redacted": True,
                "derived_artifact_cleared": True,
                "retention_deletion_ref": "ret_phase3_api",
                "license_or_grant_ref": "owner_phase3_api",
            },
        )
        assert st == 200

        st, sheet_doc = _api(
            "POST",
            "/api/sheets",
            {"grid_size": 9, "mode": "quick", "presentation_seed": "p3_seed"},
        )
        assert st == 200
        sheet_id = sheet_doc["sheet_id"]
        st, prompt_doc = _api("POST", "/api/prompts", {"sheet_id": sheet_id, "target_hint": "generic_vlm"})
        assert st == 200

        st, assets_doc = _api("GET", "/api/assets")
        assert st == 200
        fname_by_aid = {a["asset_id"]: a["original_filename"] for a in assets_doc["assets"]}

        for family, model_id in (("openai_chatgpt", "gpt-p3"), ("google_gemini", "gem-p3")):
            tiles = []
            for tile in sheet_doc["tiles"]:
                slot_id = tile["slot_id"]
                aid = tile["asset_id"]
                fname = fname_by_aid[aid]
                # ballet_pose_{g_idx}_{i}.png
                parts = fname.rsplit(".", 1)[0].split("_")
                g_idx, i_idx = int(parts[2]), int(parts[3])
                if g_idx == 0 and i_idx == 0:
                    concepts = {"arabesque": "present_strict" if family == "openai_chatgpt" else "absent", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_straight"}
                elif g_idx == 0 and i_idx == 1:
                    concepts = {"arabesque": "present_strict", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_bent"}
                elif i_idx == 0:
                    concepts = {"arabesque": "present_strict", "plie": "absent"}
                    anat = {"working_leg_knee_state": "visibly_straight"}
                else:
                    concepts = {"arabesque": "absent", "plie": "present_strict"}
                    anat = {"working_leg_knee_state": "visibly_bent"}
                tiles.append(
                    {
                        "slot_id": slot_id,
                        "image_observed": True,
                        "camera_angle": "profile_90",
                        "visibility_flags": ["clear_full_body"],
                        "anatomical_observations": anat,
                        "concepts": concepts,
                        "abstention_reason": "NONE",
                        "brief_visual_evidence": "phase 3 ui test",
                    }
                )
            st, rev = _api(
                "POST",
                "/api/reviews",
                {
                    "sheet_id": sheet_id,
                    "provider_family": family,
                    "observed_model_id": model_id,
                    "raw_text": json.dumps(
                        {
                            "schema_version": "ft1_silver_panel_response.v1",
                            "sheet_id": sheet_id,
                            "profile_sha256": prompt_doc["profile_sha256"],
                            "prompt_sha256": prompt_doc["prompt_sha256"],
                            "provider_family": family,
                            "observed_model_id": model_id,
                            "tiles": tiles,
                        }
                    ),
                },
            )
            assert st == 200 and rev["import_status"] == "COMMITTED"

        # Screen 4 APIs: /api/consensus, /api/rules, /api/queue, /api/adjudicate
        st, cons = _api("POST", "/api/consensus", {"panel_profile": "adaptive_1x1_starter"})
        assert st == 200
        assert cons["human_gold_accepted"] is False
        assert "pabak" in cons["cross_family_metrics"]

        st, rules = _api("POST", "/api/rules", {"run_mediapipe": True})
        assert st == 200
        assert rules["evaluated_assets"] == 8
        assert any(r["rule_outcome"] == "RULE_CONFLICT" for r in rules["rule_evaluations"])

        st, queue_doc = _api("GET", "/api/queue?audit_seed=p3_ui_audit")
        assert st == 200
        assert len(queue_doc["items"]) >= 2
        assert queue_doc["items"][0]["media_fullres_url"].startswith("/media/originals/")

        target_item = queue_doc["items"][0]
        st, adj = _api(
            "POST",
            "/api/adjudicate",
            {
                "asset_id": target_item["asset_id"],
                "concept_id": target_item["concept_id"],
                "relevance_state": "STRICT",
                "queue_origin": f"P{target_item['tier']}",
                "blind_mode": True,
                "notes": "verified in screen 4",
            },
        )
        assert st == 200
        assert adj["adjudication_id"].startswith("adj_")

        # Screen 5 APIs: /api/split, /api/curation, /api/stats, /api/export-preview
        st, split_doc = _api("POST", "/api/split", {"split_mode": "three_split", "seed": "p3_ui_split"})
        assert st == 200
        assert split_doc["leakage_verified"] is True
        assert set(split_doc["split_counts"]) == {"train", "val", "test"}

        st, cur_doc = _api(
            "POST",
            "/api/curation",
            {"mnrl_batch_size": 2, "split_mode": "three_split", "seed": "p3_ui_split"},
        )
        assert st == 200
        assert cur_doc["triplet_count"] >= 1
        assert "triplets" in cur_doc

        st, stats_doc = _api("GET", "/api/stats")
        assert st == 200
        assert stats_doc["total_assets"] == 8
        assert "power_assessment" in stats_doc

        st, exp_doc = _api(
            "POST",
            "/api/export-preview",
            {"bundle_id": "p3-ui-silver-v1", "split_mode": "three_split"},
        )
        assert st == 200
        assert exp_doc["validation_valid"] is True
        assert exp_doc["human_gold_accepted"] is False
        assert len(exp_doc["sidecars"]) == 6
    finally:
        server.shutdown()
        server.server_close()


def test_app_js_uses_textcontent_only_zero_innerhtml() -> None:
    import ast

    static_dir = Path(__file__).resolve().parents[2] / "experiments" / "dataset_workbench" / "static"
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    for forbidden in (".innerHTML", ".outerHTML", "insertAdjacentHTML", "document.write"):
        assert forbidden not in app_js, f"forbidden DOM sink {forbidden} found in app.js"
    assert ".textContent" in app_js

    server_py = (static_dir.parent / "server.py").read_text(encoding="utf-8")
    tree = ast.parse(server_py)
    imported_modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)
    for required_phase3 in (
        "dataset_workbench.consensus",
        "dataset_workbench.rules_engine",
        "dataset_workbench.mediapipe_adapter",
        "dataset_workbench.queue",
        "dataset_workbench.splitting",
        "dataset_workbench.curation",
        "dataset_workbench.stats",
    ):
        assert required_phase3 in imported_modules, (
            f"Phase 3 server.py must wire {required_phase3}"
        )
    for forbidden_ml in ("torch", "transformers"):
        assert forbidden_ml not in imported_modules


def test_native_headless_chrome_dom_hydration_xss_safety_and_request_logs(
    tmp_path: Path,
) -> None:
    if not CHROME_BIN.exists():
        pytest.skip(f"Google Chrome not installed at {CHROME_BIN}")

    xss_name = "<img src=x onerror=window.__xss=1>.png"
    ws, _ = _seed_workspace(
        tmp_path,
        filenames=(xss_name, "ballet_arabesque_01.png", "ballet_plie_02.png"),
        grant_rights=True,
    )

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    chrome_profile = tmp_path / "chrome_profile"
    chrome_profile.mkdir()
    try:
        cmd = [
            str(CHROME_BIN),
            "--headless",
            "--no-sandbox",
            "--disable-gpu",
            f"--user-data-dir={chrome_profile}",
            "--virtual-time-budget=2500",
            "--dump-dom",
            f"http://127.0.0.1:{port}/",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        assert proc.returncode == 0, f"Chrome failed: {proc.stderr}"
        dom = proc.stdout

        # 1. Hydrated asset cards (ast_*), all 5 active navigation tabs, and Screen 4/5 controls present
        assert "ast_" in dom
        assert 'class="asset-card"' in dom or "asset-card" in dom
        for screen_name in ("gallery", "sheets", "reviews", "queue", "export"):
            assert f'data-screen="{screen_name}"' in dom
        assert 'id="queue-blind-mode"' in dom
        assert 'id="btn-save-adjudication"' in dom
        assert 'id="stats-panel"' in dom
        assert 'id="btn-run-split"' in dom
        assert 'id="btn-mine-triplets"' in dom
        assert "Awaiting `consensus`" not in dom

        # 2. XSS filename rendered strictly as escaped textContent, never injected as an element
        assert re.search(r"<img\b[^>]*onerror", dom, re.IGNORECASE) is None
        assert '<img src="x"' not in dom
        assert "&lt;img src=x onerror=window.__xss=1&gt;.png" in dom

        # 3. Zero JS error sentinel & workbench ready flag
        assert 'data-workbench-ready="true"' in dom
        assert 'data-js-errors="0"' in dom

        # 4. Server request log recorded 200 on GET /, GET /api/assets, /api/queue, /api/stats, and /media/thumbs/...
        logs = server.request_log
        assert any(e["method"] == "GET" and e["path"] == "/" and e["status"] == 200 for e in logs)
        assert any(
            e["method"] == "GET" and e["path"].startswith("/api/assets") and e["status"] == 200
            for e in logs
        )
        assert any(
            e["method"] == "GET" and e["path"].startswith("/api/queue") and e["status"] == 200
            for e in logs
        )
        assert any(
            e["method"] == "GET" and e["path"].startswith("/api/stats") and e["status"] == 200
            for e in logs
        )
        assert any(
            e["method"] == "GET" and e["path"].startswith("/media/thumbs/") and e["status"] == 200
            for e in logs
        )
    finally:
        server.shutdown()
        server.server_close()


def test_server_input_validation_sheets_offset_and_ui_controls(tmp_path: Path) -> None:
    from PIL import ImageDraw

    src = tmp_path / "multi_grp_src"
    for g in range(3):
        gdir = src / f"studio_{g}"
        gdir.mkdir(parents=True)
        for i in range(2):
            img = Image.new("RGB", (360, 320), (35 + 60 * g, 70 + 50 * i, 120))
            draw = ImageDraw.Draw(img)
            x0 = 20 + g * 80 + i * 25
            y0 = 20 + g * 50
            draw.rectangle((x0, y0, x0 + 90, y0 + 120), fill=(240, 210, 40), outline=(0, 0, 0))
            draw.ellipse((250 - g * 65, 160, 330 - g * 65, 280), fill=(30, 210, 230))
            img.save(gdir / f"sample_{g}_{i}.png", format="PNG")
    ws = tmp_path / "ws"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src)]) == 0
    assert (
        workbench_cli(
            [
                "set-rights",
                "--workspace",
                str(ws),
                "--all",
                "--eval-eligible",
                "true",
                "--third-party-ai",
                "true",
                "--minors-excluded",
                "true",
                "--license-ref",
                "owner_sec_test_01",
            ]
        )
        == 0
    )
    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"
        _, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        html_doc = raw_html.decode("utf-8")
        token = _extract_workbench_token(html_doc)

        def _api(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            req_headers = {"Host": base_host, "X-Workbench-Token": token}
            raw_body: bytes | None = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                req_headers["Content-Type"] = "application/json"
                req_headers["Content-Length"] = str(len(raw_body))
            st, _, raw = _http_raw(port, method, path, headers=req_headers, body=raw_body)
            return st, json.loads(raw.decode("utf-8"))

        # Finding #2: empty / whitespace / missing folder rejected with 400 FOLDER_PATH_REQUIRED
        for bad_import in ({}, {"folder": ""}, {"folder": "   "}, {"folder": None}):
            st, err = _api("POST", "/api/import", bad_import)
            assert st == 400
            assert "FOLDER_PATH_REQUIRED" in err["error"]

        # Finding #6: non-bool fields on POST /api/rights rejected with 400 INVALID_BOOL_FIELD
        st, err = _api(
            "POST",
            "/api/rights",
            {
                "all": True,
                "catalogue_eligible": True,
                "eval_eligible": "false",
                "third_party_ai_processing_eligible": True,
                "minors_excluded": True,
                "license_or_grant_ref": "owner_sec_test",
            },
        )
        assert st == 400
        assert "INVALID_BOOL_FIELD" in err["error"]

        # Finding #7: non-int / TypeError numeric fields rejected with 400 instead of 500
        for method, path, payload in (
            ("GET", "/api/curation?mnrl_batch_size=abc", None),
            ("POST", "/api/dedup", {"phash_threshold": [1, 2]}),
            ("POST", "/api/sheets", {"grid_size": None}),
            ("POST", "/api/curation", {"mnrl_batch_size": True}),
            ("POST", "/api/export-preview", {"mnrl_batch_size": {"x": 1}}),
        ):
            st, err = _api(method, path, payload)
            assert st == 400, f"expected 400 for {method} {path}, got {st}: {err}"

        # Finding #4: POST /api/sheets supports offset to paginate past first grid_size assets (quick & permuted)
        st, s_off0 = _api("POST", "/api/sheets", {"grid_size": 4, "mode": "quick", "offset": 0, "presentation_seed": "off_s"})
        assert st == 200
        st, s_off2 = _api("POST", "/api/sheets", {"grid_size": 4, "mode": "quick", "offset": 2, "presentation_seed": "off_s"})
        assert st == 200
        ids0 = [t["asset_id"] for t in s_off0["tiles"]]
        ids2 = [t["asset_id"] for t in s_off2["tiles"]]
        assert len(ids0) == 4 and len(ids2) == 4
        assert ids0 != ids2

        st, s_perm_off2 = _api(
            "POST",
            "/api/sheets",
            {"grid_size": 4, "mode": "permuted", "intensity": "1+1", "offset": 2, "presentation_seed": "off_p"},
        )
        assert st == 200
        assert len(s_perm_off2["sheets"]) == 2
        assert {t["asset_id"] for t in s_perm_off2["sheets"][0]["tiles"]} == set(ids2)

        # Minor-1: POST /api/export-preview forwards require_training_rights in three_split
        st, exp_err = _api(
            "POST",
            "/api/export-preview",
            {"bundle_id": "no-train-fail", "split_mode": "three_split", "require_training_rights": True},
        )
        assert st == 400
        assert "TRAINING_RIGHTS_REQUIRED_FOR_THREE_SPLIT" in exp_err["error"]

        # UI controls for Screen 2 offset, Screen 3 follow-up review mode, Screen 5 require_training_rights
        for required_id in (
            'id="sheet-offset"',
            'id="review-target-mode"',
            'id="review-followup-id"',
            'id="export-require-training-rights"',
        ):
            assert required_id in html_doc, f"Missing UI control {required_id} in index.html"

        static_dir = Path(__file__).resolve().parents[2] / "experiments" / "dataset_workbench" / "static"
        app_js = (static_dir / "app.js").read_text(encoding="utf-8")
        assert "/api/followup-review" in app_js
        assert "FOLDER_PATH_REQUIRED" in app_js
    finally:
        server.shutdown()
        server.server_close()


def test_followup_review_api_and_cli_roundtrip(tmp_path: Path) -> None:
    ws, _ = _seed_workspace(tmp_path, filenames=("fup_test_01.png",), grant_rights=True)
    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_host = f"127.0.0.1:{port}"
        _, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": base_host})
        token = _extract_workbench_token(raw_html.decode("utf-8"))

        def _api(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
            req_headers = {"Host": base_host, "X-Workbench-Token": token}
            raw_body: bytes | None = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                req_headers["Content-Type"] = "application/json"
                req_headers["Content-Length"] = str(len(raw_body))
            st, _, raw = _http_raw(port, method, path, headers=req_headers, body=raw_body)
            return st, json.loads(raw.decode("utf-8"))

        st, assets_doc = _api("GET", "/api/assets")
        assert st == 200
        asset_id = assets_doc["assets"][0]["asset_id"]

        st, fup_doc = _api("POST", "/api/followup", {"asset_id": asset_id, "target_hint": "openai_chatgpt"})
        assert st == 200
        fup_id = fup_doc["followup_id"]

        st, fup_list = _api("GET", "/api/followup")
        assert st == 200
        assert any(p["followup_id"] == fup_id and p["asset_id"] == asset_id for p in fup_list["followups"])

        fup_resp = {
            "schema_version": "ft1_silver_fullres_followup_response.v1",
            "followup_id": fup_id,
            "profile_sha256": fup_doc.get("profile_sha256") or "",
            "prompt_sha256": fup_doc["prompt_sha256"],
            "image_sha256": fup_doc["image_sha256"],
            "provider_family": "openai_chatgpt",
            "observed_model_id": "gpt-followup-test",
            "image_observed": True,
            "camera_angle": "profile_90",
            "visibility_flags": ["clear_full_body"],
            "anatomical_observations": {"working_leg_knee_state": "visibly_straight"},
            "concepts": {"arabesque": "present_strict"},
            "abstention_reason": "NONE",
            "brief_visual_evidence": "Full-res follow-up check.",
        }
        # Fill profile_sha256 from /api/consensus or DB if not in POST /api/followup response
        if not fup_resp["profile_sha256"]:
            with closing(open_workspace_db(ws)) as db:
                row = db.execute("SELECT profile_sha256 FROM domain_profiles LIMIT 1").fetchone()
                assert row is not None
                fup_resp["profile_sha256"] = str(row[0])

        st, rev_doc = _api(
            "POST",
            "/api/followup-review",
            {
                "followup_id": fup_id,
                "provider_family": "openai_chatgpt",
                "observed_model_id": "gpt-followup-test",
                "raw_text": json.dumps(fup_resp),
            },
        )
        assert st == 200
        assert rev_doc["import_status"] == "COMMITTED"
        assert rev_doc["followup_id"] == fup_id

        st, revs = _api("GET", "/api/reviews")
        assert st == 200
        matched = [s for s in revs["sessions"] if s["session_id"] == rev_doc["session_id"]]
        assert len(matched) == 1
        assert matched[0]["sheet_id"] is None
        assert matched[0]["followup_id"] == fup_id

        # Also test POST /api/reviews dispatch when followup_id is provided without sheet_id
        fup_resp_claude = dict(fup_resp)
        fup_resp_claude["provider_family"] = "anthropic_claude"
        fup_resp_claude["observed_model_id"] = "claude-followup-api"
        st, rev_via_reviews = _api(
            "POST",
            "/api/reviews",
            {
                "followup_id": fup_id,
                "provider_family": "anthropic_claude",
                "observed_model_id": "claude-followup-api",
                "raw_text": json.dumps(fup_resp_claude),
            },
        )
        assert st == 200
        assert rev_via_reviews["import_status"] == "COMMITTED"
        assert rev_via_reviews["followup_id"] == fup_id

        # Also test CLI ingest-followup parity
        fup_resp_gem = dict(fup_resp)
        fup_resp_gem["provider_family"] = "google_gemini"
        fup_resp_gem["observed_model_id"] = "gemini-followup-cli"
        resp_file = tmp_path / "followup_gem.json"
        resp_file.write_text(json.dumps(fup_resp_gem), encoding="utf-8")
        assert (
            workbench_cli(
                [
                    "ingest-followup",
                    "--workspace",
                    str(ws),
                    "--followup-id",
                    fup_id,
                    "--provider-family",
                    "google_gemini",
                    "--model-id",
                    "gemini-followup-cli",
                    "--response-file",
                    str(resp_file),
                ]
            )
            == 0
        )
    finally:
        server.shutdown()
        server.server_close()
