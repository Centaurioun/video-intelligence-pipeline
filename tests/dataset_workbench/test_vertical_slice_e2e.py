from __future__ import annotations

from contextlib import closing
import http.client
import io
import json
import re
import threading
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

import pytest
from PIL import Image

from dataset_workbench.cli import main as workbench_cli
from dataset_workbench.export_eg2 import ExportPreview, export_silver_bundle
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.schema import open_workspace_db


def _extract_workbench_token(html: str) -> str:
    match = re.search(r'<meta\s+name="workbench-token"\s+content="([^"]+)"', html)
    assert match is not None, "missing workbench-token meta tag in GET / HTML"
    return match.group(1)


def test_smallest_useful_vertical_slice_cli_1plus1_to_eg2_bundle(tmp_path: Path) -> None:
    src = tmp_path / "ballet_imgs"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (360, 360), (40 * i, 90, 140)).save(src / f"img_{i}.png")
    ws = tmp_path / "ws"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src)]) == 0
    assert workbench_cli([
        "set-rights", "--workspace", str(ws), "--all",
        "--eval-eligible", "true", "--third-party-ai", "true",
        "--minors-excluded", "true", "--license-ref", "owner_pilot_01",
    ]) == 0

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["sheet", "--workspace", str(ws), "--grid", "4", "--seed", "s1"]) == 0
    sheet_id = json.loads(buf.getvalue())["sheet_id"]

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["prompt", "--workspace", str(ws), "--sheet-id", sheet_id]) == 0
    prompt_pkt = json.loads(buf.getvalue())

    for family, model_id in (("openai_chatgpt", "gpt-test"), ("google_gemini", "gemini-test")):
        resp = {
            "schema_version": "ft1_silver_panel_response.v1",
            "sheet_id": sheet_id,
            "profile_sha256": prompt_pkt["profile_sha256"],
            "prompt_sha256": prompt_pkt["prompt_sha256"],
            "provider_family": family,
            "observed_model_id": model_id,
            "tiles": [
                {
                    "slot_id": f"T0{idx}", "image_observed": True, "camera_angle": "profile_90",
                    "visibility_flags": ["clear_full_body"], "anatomical_observations": {},
                    "concepts": {"arabesque": "present_strict" if idx == 1 else "absent"},
                    "abstention_reason": "NONE", "brief_visual_evidence": "synthetic fixture",
                }
                for idx in range(1, 5)
            ],
        }
        resp_path = tmp_path / f"{family}.json"
        resp_path.write_text(json.dumps(resp), encoding="utf-8")
        assert workbench_cli([
            "ingest-review", "--workspace", str(ws), "--sheet-id", sheet_id,
            "--provider-family", family, "--model-id", model_id, "--response-file", str(resp_path),
        ]) == 0

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["export-eg2", "--workspace", str(ws), "--bundle-id", "ft1-silver-slice-v1", "--split-mode", "eval_only"]) == 0
    export_receipt = json.loads(buf.getvalue())
    bundle_data = json.loads((ws / export_receipt["bundle_path"]).read_text(encoding="utf-8"))
    assert export_receipt["validation_valid"] is True
    assert bundle_data["human_gold_accepted"] is False
    assert export_receipt["split_counts"] == {"test": 4, "train": 0, "val": 0}

    # Verify QuerySpec.concept_id, 1 JudgmentRecord per (query_id, sample_id), and evidence_class rules
    queries = bundle_data["queries"]
    assert len(queries) >= 1
    assert all(q["concept_id"] for q in queries)
    arabesque_q = next(q for q in queries if q["concept_id"] == "arabesque")
    judgments = bundle_data["judgments"]
    pairs = [(j["query_id"], j["sample_id"]) for j in judgments]
    assert len(pairs) == len(set(pairs))
    arabesque_judgments = [j for j in judgments if j["query_id"] == arabesque_q["query_id"]]
    assert len(arabesque_judgments) == 4
    assert sum(1 for j in arabesque_judgments if j["relevance_state"] == "STRICT") == 1
    assert sum(1 for j in arabesque_judgments if j["relevance_state"] == "IRRELEVANT") == 3
    assert all(j["evidence_class"] == "EDITORIAL_INFERENCE" for j in arabesque_judgments)
    assert all(j["evidence_status"] == "OBSERVED" for j in arabesque_judgments)

    # Also verify human adjudication -> VISUALLY_OBSERVED when synthetic_only=False, and SYNTHETIC_FIXTURE when synthetic_only=True
    with closing(open_workspace_db(ws)) as db:
        profile = load_domain_profile("ballet_v2")
        first_asset_id = bundle_data["samples"][0]["sample_id"]
        db.execute(
            """
            INSERT INTO human_adjudications (
                adjudication_id, asset_id, concept_id, relevance_state,
                queue_origin, reviewer_id, blind_mode, notes, created_at
            ) VALUES ('adj_test_01', ?, 'arabesque', 'BROAD_ONLY', 'MANUAL_REVIEW', 'owner_local', 1, 'ok', '2026-12-05T00:00:00Z')
            """,
            (first_asset_id,),
        )
        db.commit()

        real_preview = export_silver_bundle(
            db, ws, profile, bundle_id="ft1-silver-human-obs-v1", split_mode="eval_only", synthetic_only=False
        )
        assert isinstance(real_preview, ExportPreview)
        assert real_preview.validation_valid is True
        assert real_preview.human_gold_accepted is False
        real_bundle = json.loads((ws / real_preview.bundle_path).read_text(encoding="utf-8"))
        adj_judgment = next(
            j for j in real_bundle["judgments"]
            if j["query_id"] == arabesque_q["query_id"] and j["sample_id"] == first_asset_id
        )
        assert adj_judgment["relevance_state"] == "BROAD_ONLY"
        assert adj_judgment["evidence_class"] == "VISUALLY_OBSERVED"
        assert adj_judgment["adjudication_ref"] == "adj_test_01"

        synth_preview = export_silver_bundle(
            db, ws, profile, bundle_id="ft1-silver-synth-v1", split_mode="eval_only", synthetic_only=True
        )
        assert synth_preview.validation_valid is True
        assert synth_preview.human_gold_accepted is False
        synth_bundle = json.loads((ws / synth_preview.bundle_path).read_text(encoding="utf-8"))
        assert all(j["evidence_status"] == "SYNTHETIC_FIXTURE" for j in synth_bundle["judgments"])
        assert all(j["evidence_class"] == "EDITORIAL_INFERENCE" for j in synth_bundle["judgments"])


def test_loopback_http_server_vertical_slice_and_persistence_across_restart(tmp_path: Path) -> None:
    from dataset_workbench.server import create_workbench_server

    src = tmp_path / "imgs"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (320, 320), (50 * i, 100, 150)).save(src / f"sample_{i}.png")

    ws = tmp_path / "ws_http"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src)]) == 0
    assert workbench_cli([
        "set-rights", "--workspace", str(ws), "--all",
        "--eval-eligible", "true", "--third-party-ai", "true",
        "--minors-excluded", "true", "--license-ref", "owner_http_01",
    ]) == 0

    server1 = create_workbench_server(ws, host="127.0.0.1", port=0)
    port1 = server1.server_address[1]
    thread1 = threading.Thread(target=server1.serve_forever, daemon=True)
    thread1.start()
    try:
        base_url = f"http://127.0.0.1:{port1}"

        # 1. GET / issues Set-Cookie (HttpOnly; SameSite=Strict; Path=/media/) + <meta name="workbench-token"> + zero CORS
        with urllib.request.urlopen(f"{base_url}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "Access-Control-Allow-Origin" not in resp.headers
            set_cookie = resp.headers.get("Set-Cookie", "")
            assert "wb_session=" in set_cookie
            assert "HttpOnly" in set_cookie
            assert "SameSite=Strict" in set_cookie
            assert "Path=/media/" in set_cookie
            token = _extract_workbench_token(html)
            cookie_val = set_cookie.split(";", 1)[0]

        def _api(method: str, path: str, body: dict | None = None, *, use_token: bool = True) -> tuple[int, dict]:
            data = json.dumps(body).encode("utf-8") if body is not None else None
            headers = {"Host": f"127.0.0.1:{port1}"}
            if body is not None:
                headers["Content-Type"] = "application/json"
            if use_token:
                headers["X-Workbench-Token"] = token
            req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                with exc:
                    return exc.code, json.loads(exc.read().decode("utf-8"))

        # Missing token rejected with 403
        status_unauth, _ = _api("GET", "/api/assets", use_token=False)
        assert status_unauth == 403

        # Spoofed Host & cross-origin rejected with 403
        conn = http.client.HTTPConnection("127.0.0.1", port1, timeout=5)
        conn.request("GET", "/api/assets", headers={"Host": "evil.example", "X-Workbench-Token": token})
        spoof_resp = conn.getresponse()
        spoof_resp.read()
        assert spoof_resp.status == 403
        conn.close()

        conn_orig = http.client.HTTPConnection("127.0.0.1", port1, timeout=5)
        conn_orig.request(
            "GET",
            "/api/assets",
            headers={
                "Host": f"127.0.0.1:{port1}",
                "Origin": "http://evil.example",
                "X-Workbench-Token": token,
            },
        )
        orig_resp = conn_orig.getresponse()
        orig_resp.read()
        assert orig_resp.status == 403
        conn_orig.close()

        # > 10 MiB POST body rejected with 413
        conn_big = http.client.HTTPConnection("127.0.0.1", port1, timeout=5)
        conn_big.request(
            "POST",
            "/api/reviews",
            body=b"{}",
            headers={
                "Host": f"127.0.0.1:{port1}",
                "X-Workbench-Token": token,
                "Content-Type": "application/json",
                "Content-Length": str(10 * 1024 * 1024 + 1),
            },
        )
        big_resp = conn_big.getresponse()
        big_resp.read()
        assert big_resp.status == 413
        conn_big.close()

        # 2. /api/assets lists all 4 assets and /api/rights updates rights
        status, assets_doc = _api("GET", "/api/assets")
        assert status == 200
        assert len(assets_doc["assets"]) == 4
        asset_ids = [a["asset_id"] for a in assets_doc["assets"]]
        status_rights, rights_doc = _api(
            "POST",
            "/api/rights",
            {
                "asset_ids": asset_ids,
                "catalogue_eligible": True,
                "eval_eligible": True,
                "third_party_ai_processing_eligible": True,
                "minors_excluded": True,
                "license_or_grant_ref": "owner_http_01",
            },
        )
        assert status_rights == 200
        assert rights_doc["updated_count"] == 4
        first_thumb = assets_doc["assets"][0]["thumb_relpath"]
        assert first_thumb.startswith("cache/thumbs/")
        thumb_name = Path(first_thumb).name

        # 3. /media/thumbs/* requires wb_session cookie and blocks traversal
        with pytest.raises(urllib.error.HTTPError) as exc_no_cookie:
            urllib.request.urlopen(f"{base_url}/media/thumbs/{thumb_name}")
        assert exc_no_cookie.value.code == 403
        exc_no_cookie.value.close()

        trav_req = urllib.request.Request(
            f"{base_url}/media/thumbs/..%2Fworkbench.sqlite",
            headers={"Cookie": cookie_val},
        )
        with pytest.raises(urllib.error.HTTPError) as exc_trav:
            urllib.request.urlopen(trav_req)
        assert exc_trav.value.code == 403
        exc_trav.value.close()

        media_req = urllib.request.Request(
            f"{base_url}/media/thumbs/{thumb_name}",
            headers={"Cookie": cookie_val},
        )
        with urllib.request.urlopen(media_req) as mresp:
            assert mresp.status == 200
            assert mresp.read().startswith(b"\x89PNG")

        # 4. /api/sheets creates sheet, /api/prompts renders prompt
        status, sheet_doc = _api("POST", "/api/sheets", {"asset_ids": asset_ids, "grid_size": 4, "presentation_seed": "http_s1"})
        assert status == 200
        sheet_id = sheet_doc["sheet_id"]

        status, sheets_list = _api("GET", "/api/sheets")
        assert status == 200
        assert any(s["sheet_id"] == sheet_id for s in sheets_list["sheets"])

        status, prompt_doc = _api("POST", "/api/prompts", {"sheet_id": sheet_id, "target_hint": "openai_chatgpt"})
        assert status == 200
        assert "T01" in prompt_doc["prompt_text"]

        status, prompts_list = _api("GET", "/api/prompts")
        assert status == 200
        assert any(p["sheet_id"] == sheet_id for p in prompts_list["prompts"])

        # 5. /api/reviews ingests 1+1 responses
        for family, model_id in (("openai_chatgpt", "gpt-test"), ("google_gemini", "gemini-test")):
            resp_payload = {
                "schema_version": "ft1_silver_panel_response.v1",
                "sheet_id": sheet_id,
                "profile_sha256": prompt_doc["profile_sha256"],
                "prompt_sha256": prompt_doc["prompt_sha256"],
                "provider_family": family,
                "observed_model_id": model_id,
                "tiles": [
                    {
                        "slot_id": f"T0{idx}", "image_observed": True, "camera_angle": "profile_90",
                        "visibility_flags": ["clear_full_body"], "anatomical_observations": {},
                        "concepts": {"arabesque": "present_strict" if idx == 1 else "absent"},
                        "abstention_reason": "NONE", "brief_visual_evidence": "http slice",
                    }
                    for idx in range(1, 5)
                ],
            }
            status, rev_doc = _api(
                "POST",
                "/api/reviews",
                {
                    "sheet_id": sheet_id,
                    "provider_family": family,
                    "observed_model_id": model_id,
                    "raw_text": json.dumps(resp_payload),
                },
            )
            assert status == 200
            assert rev_doc["import_status"] == "COMMITTED"

        status, reviews_list = _api("GET", "/api/reviews")
        assert status == 200
        assert len(reviews_list["sessions"]) == 2

        # 6. /api/export-preview exports bundle
        status, exp_doc = _api("POST", "/api/export-preview", {"bundle_id": "http-silver-v1", "split_mode": "eval_only"})
        assert status == 200
        assert exp_doc["validation_valid"] is True
        assert exp_doc["human_gold_accepted"] is False
    finally:
        server1.shutdown()
        server1.server_close()

    # 7. Restart server on same workspace and verify full DB persistence
    server2 = create_workbench_server(ws, host="127.0.0.1", port=0)
    port2 = server2.server_address[1]
    thread2 = threading.Thread(target=server2.serve_forever, daemon=True)
    thread2.start()
    try:
        base_url2 = f"http://127.0.0.1:{port2}"
        with urllib.request.urlopen(f"{base_url2}/") as resp2:
            token2 = _extract_workbench_token(resp2.read().decode("utf-8"))
        for endpoint, key, expected_min in (
            ("/api/assets", "assets", 4),
            ("/api/sheets", "sheets", 1),
            ("/api/reviews", "sessions", 2),
            ("/api/export-preview", "manifests", 1),
        ):
            req = urllib.request.Request(
                f"{base_url2}{endpoint}",
                headers={"Host": f"127.0.0.1:{port2}", "X-Workbench-Token": token2},
            )
            with urllib.request.urlopen(req) as r:
                assert r.status == 200
                data = json.loads(r.read().decode("utf-8"))
                assert len(data[key]) >= expected_min
    finally:
        server2.shutdown()
        server2.server_close()
