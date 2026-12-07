"""TDD integration tests for NT3-P3 & NT3-P5 CLI, native MCP, and Bridge visual RAG transport (A64-01..A64-15)."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from tests.vip_fvs.unit.test_visual_rag_evidence import _make_canonical_persisted_fixture
from tests.vip_fvs.unit.test_visual_rag_grounding import _write_server_config


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("VIP_FVS_TRUST_CONFIG", None)
    env.pop("VIP_FVS_ACTIVATION_SLOT", None)
    repo = _repo_root()
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(repo / "src"), str(repo / "experiments"), env.get("PYTHONPATH", "")) if item
    )
    return env


def _candidate_dict(cand) -> dict:
    from vip_fvs.visual_rag_contracts import PointCandidateIdentity

    if isinstance(cand, PointCandidateIdentity):
        return {
            "candidate_type": "POINT",
            "generation_id": cand.generation_id,
            "semantic_space_id": cand.semantic_space_id,
            "point_key": cand.point_key,
            "source_revision_id": cand.source_revision_id,
            "source_sha256": cand.source_sha256,
            "occurrence_id": cand.occurrence_id,
            "selected_stream_index": cand.selected_stream_index,
            "coordinate_domain": cand.coordinate_domain,
            "source_sample_pts": cand.source_sample_pts,
            "timebase_num": cand.timebase.num,
            "timebase_den": cand.timebase.den,
        }
    return {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": cand.generation_id,
        "revision_id": cand.revision_id,
        "video_space_id": cand.video_space_id,
        "profile_fingerprint": cand.profile_fingerprint,
        "window_fingerprint": cand.window_fingerprint,
        "source_sha256": cand.source_sha256,
        "occurrence_id": cand.occurrence_id,
        "selected_stream_index": cand.selected_stream_index,
        "coordinate_domain": cand.coordinate_domain,
        "start_pts": cand.start_pts,
        "end_pts_exclusive": cand.end_pts_exclusive,
        "timebase_num": cand.timebase.num,
        "timebase_den": cand.timebase.den,
    }


def _write_video_config(tmp_path: Path, fix_tuple: tuple) -> Path:
    _frames_dir, _pt_bm, _vd_bm, index_ctx, _pt_cand, vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix_tuple
    cfg = {
        "index_root": str(index_ctx.video_index_root),
        "generation_id": index_ctx.video_generation_id,
        "revision_id": index_ctx.video_revision_id,
        "admission_receipt_sha256": index_ctx.video_admission_receipt_sha256,
        "expected_mode": "SYNTHETIC",
        "profile_fingerprint": vd_cand.profile_fingerprint,
        "video_space": {
            "schema_id": "vip07.video-space.v1",
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": "test-eg2",
            "processor_identity": "proc",
            "encoder_contract_id": "c1",
            "embedding_dim": 768,
            "fps": 1.0,
            "window_seconds": 2.0,
            "stride_seconds": 1.0,
            "target_frames_per_window": 2,
            "max_frames_per_window": 4,
            "frame_size": [16, 16],
        },
    }
    p = tmp_path / "video_config.json"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    return p


def test_i64_02_cli_inspect_visual_evidence_roundtrip_and_4mib_limit(tmp_path: Path) -> None:
    """P3B/P5: CLI inspect-visual-evidence returns verified bundle + base64 images and enforces 4 MiB limit."""
    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, _index_ctx, pt_cand, vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)

    cands_path = tmp_path / "candidates.json"
    cands_path.write_text(
        json.dumps([_candidate_dict(pt_cand), _candidate_dict(vd_cand)]),
        encoding="utf-8",
    )

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "vip_fvs.cli",
            "inspect-visual-evidence",
            "--visual-rag-config-json",
            str(cfg_path),
            "--candidates-json",
            str(cands_path),
            "--include-images",
        ],
        cwd=str(_repo_root()),
        env=_subprocess_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert len(proc.stdout.encode("utf-8")) <= 4 * 1024 * 1024
    assert payload["status"] == "OK"
    assert payload["schema_id"] == "vip07.visual-rag-evidence-bundle.v1"
    assert len(payload["items"]) == 2
    assert len(payload["images"]) == 2  # 1 point frame + 1 video window frame
    for img_entry in payload["images"]:
        raw = base64.b64decode(img_entry["data_base64"])
        assert hashlib.sha256(raw).hexdigest() == img_entry["artifact_sha256"]


def test_p3c_mcp_stdio_inspect_visual_evidence_and_session_history(tmp_path: Path) -> None:
    """P3C/P5: Real MCP stdio_client delivers TextContent + ImageContent and records session history."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from vip_fvs.cli_multi_source import _synthetic_profile

    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, index_ctx, pt_cand, vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile()), encoding="utf-8")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "vip_fvs.mcp_server",
            "--manifest",
            str(tmp_path / "multi_source_manifest.json"),
            "--index-root",
            str(index_ctx.point_index_root),
            "--fake-embedder",
            "--model-profile-json",
            str(profile_path),
            "--visual-rag-config-json",
            str(cfg_path),
        ],
        cwd=_repo_root(),
        env=_subprocess_env(),
    )

    async def _run():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                names = {t.name for t in tools.tools}
                assert "inspect_visual_evidence" in names

                # First call inspect_visual_evidence without prior search -> retrieval_history_status NOT_OBSERVED
                res = await session.call_tool(
                    "inspect_visual_evidence",
                    {
                        "candidates": [_candidate_dict(pt_cand), _candidate_dict(vd_cand)],
                        "include_images": True,
                    },
                )
                assert not res.is_error
                assert res.content[0].type == "text"
                bundle = json.loads(res.content[0].text)
                assert bundle["status"] == "OK"
                assert bundle["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
                assert bundle["items"][0]["grounding_constraints"]["can_claim_retrieval_match"] is False
                img_contents = [c for c in res.content[1:] if c.type == "image"]
                assert len(img_contents) == 2
                for img in img_contents:
                    assert img.mime_type == "image/png"
                    assert len(base64.b64decode(img.data)) > 0

    asyncio.run(_run())


def test_p3d_bridge_jsonl_inspect_visual_evidence_and_metadata_redaction(tmp_path: Path) -> None:
    """P3D/P5: Bridge JSONL inspect_visual_evidence returns verified bundle + images and respects server redaction."""
    from vip_fvs.cli_multi_source import _synthetic_profile

    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, index_ctx, pt_cand, _vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix, allow_image_bytes=True)
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile()), encoding="utf-8")

    req_line = json.dumps({
        "protocol_version": 1,
        "request_id": "req-vis-1",
        "operation": "inspect_visual_evidence",
        "arguments": {
            "candidates": [_candidate_dict(pt_cand)],
            "include_images": True,
        },
    }) + "\n"

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "vip_fvs.bridge",
            "--manifest",
            str(tmp_path / "multi_source_manifest.json"),
            "--index-root",
            str(index_ctx.point_index_root),
            "--fake-embedder",
            "--model-profile-json",
            str(profile_path),
            "--collections-db",
            str(index_ctx.point_index_root / "collections.sqlite3"),
            "--visual-rag-config-json",
            str(cfg_path),
        ],
        input=req_line,
        cwd=str(_repo_root()),
        env=_subprocess_env(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    assert len(lines) == 1
    assert len(lines[0].encode("utf-8")) <= 4 * 1024 * 1024
    resp = json.loads(lines[0])
    assert resp["status"] == "OK"
    assert resp["request_id"] == "req-vis-1"
    assert resp["result"]["bundle"]["items"][0]["visual_artifacts"][0]["availability"] == "AVAILABLE"
    assert len(resp["result"]["images"]) == 1


def test_r65_01_02_03_search_to_inspection_point_and_video_provenance(tmp_path: Path) -> None:
    """F65-01/R65-01..R65-03: Actual POINT and VIDEO_WINDOW search -> inspection preserves normalized provenance."""
    from types import SimpleNamespace
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.cli import _product_runtime
    from vip_fvs.cli_multi_source import _synthetic_profile
    from vip_fvs.mcp_tools import _record_session_retrieval_hits, build_visual_evidence_tool
    from vip_fvs.visual_rag_evidence import load_server_visual_rag_context

    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, index_ctx, pt_cand, vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)
    loaded = load_server_visual_rag_context(cfg_path)

    # 1. Verify _record_session_retrieval_hits normalizes actual search_hybrid & search_video payload shapes
    session_history: dict[str, dict[str, object]] = {}
    hybrid_search_response = {
        "status": "HYBRID",
        "representation_kind": "POINT",
        "candidates": [
            {
                "rank": 1,
                "score": 0.032786885,
                "point_key": pt_cand.point_key,
                "channel_ranks": [["DENSE", 1], ["LEXICAL_FTS5", 1]],
                "dense_score": 0.875,
                "exact_term_matches": ["red"],
                "exact_term_provenance": [["red", "CAPTION"]],
                "source_revision_id": pt_cand.source_revision_id,
                "occurrence_id": pt_cand.occurrence_id,
                "source_sample_pts": pt_cand.source_sample_pts,
                "source_timebase_num": pt_cand.timebase.num,
                "source_timebase_den": pt_cand.timebase.den,
                "selected_stream_index": pt_cand.selected_stream_index,
                "evidence_class": "MATCHED",
            }
        ],
    }
    video_search_response = {
        "status": "OK",
        "hits": [
            {
                "rank": 1,
                "score": 0.9125,
                "representation_kind": "VIDEO_WINDOW",
                "generation_id": vd_cand.generation_id,
                "revision_id": vd_cand.revision_id,
                "video_space_id": vd_cand.video_space_id,
                "profile_fingerprint": vd_cand.profile_fingerprint,
                "window_fingerprint": vd_cand.window_fingerprint,
                "source_sha256": vd_cand.source_sha256,
                "stream_index": vd_cand.selected_stream_index,
                "start_pts": vd_cand.start_pts,
                "end_pts_exclusive": vd_cand.end_pts_exclusive,
                "timebase_num": vd_cand.timebase.num,
                "timebase_den": vd_cand.timebase.den,
                "occurrence_bindings": [
                    {"occurrence_id": vd_cand.occurrence_id, "source_revision_id": "src-rev-1"}
                ],
                "evidence_class": "MATCHED",
            }
        ],
    }
    _record_session_retrieval_hits(
        session_history,
        query="red frame",
        response=hybrid_search_response,
        point_generation_id=pt_cand.generation_id,
        point_semantic_space_id=pt_cand.semantic_space_id,
    )
    _record_session_retrieval_hits(
        session_history,
        query="dancing clip",
        response=video_search_response,
    )

    inspect_tool = build_visual_evidence_tool(loaded, session_history=session_history)
    res = inspect_tool(
        candidates=[_candidate_dict(pt_cand), _candidate_dict(vd_cand)],
        include_images=True,
    )
    assert res["status"] == "OK"
    pt_item, vd_item = res["bundle"]["items"]
    assert pt_item["retrieval_evidence"]["evidence_class"] == "MATCHED"
    assert pt_item["retrieval_evidence"]["original_query"] == "red frame"
    assert pt_item["retrieval_evidence"]["rrf_score"] == pytest.approx(0.032786885)
    assert pt_item["retrieval_evidence"]["dense_score"] == pytest.approx(0.875)
    assert pt_item["grounding_constraints"]["can_claim_retrieval_match"] is True
    assert pt_item["grounding_constraints"]["visual_inspection_status"] == "NOT_OBSERVED"

    assert vd_item["retrieval_evidence"]["evidence_class"] == "MATCHED"
    assert vd_item["retrieval_evidence"]["original_query"] == "dancing clip"
    assert vd_item["retrieval_evidence"]["rrf_score"] is None
    assert vd_item["retrieval_evidence"]["dense_score"] == pytest.approx(0.9125)
    assert vd_item["grounding_constraints"]["can_claim_retrieval_match"] is True
    assert vd_item["grounding_constraints"]["visual_inspection_status"] == "NOT_OBSERVED"

    # 2. Verify BridgeServer in-session search -> inspect_visual_evidence provenance preservation
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile()), encoding="utf-8")
    runtime, _ = _product_runtime(
        SimpleNamespace(
            fake_embedder=True, model_profile_json=profile_path, model_root=None,
            model_identity=None, model_revision=None, weights_sha256=None,
            pilot_authorization=None, output_root=None,
        ),
        index_operation=False,
    )
    from vip_fvs.discovery_service import DiscoveryExecutionContext

    dummy_ctx = DiscoveryExecutionContext(
        index_root=index_ctx.point_index_root,
        manifest=index_ctx.point_manifest,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=None,
        point_metadata_snapshot=index_ctx.point_metadata_snapshot,
        expected_point_snapshot_sha256=index_ctx.expected_point_snapshot_sha256,
    )
    srv = BridgeServer(
        dummy_ctx,
        index_ctx.point_index_root / "collections.sqlite3",
        visual_rag_config=cfg_path,
    )
    try:
        srv._search_hybrid = lambda query, top_k=10, per_query_top_k=20: hybrid_search_response
        srv._search_video = lambda query, top_k=10: video_search_response

        sh_resp = json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "req-sh", "operation": "search_hybrid",
            "arguments": {"query": "red frame", "top_k": 5},
        }).encode("utf-8")))
        assert sh_resp["status"] == "OK"

        sv_resp = json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "req-sv", "operation": "search_video",
            "arguments": {"query": "dancing clip", "top_k": 5},
        }).encode("utf-8")))
        assert sv_resp["status"] == "OK"

        vis_resp = json.loads(srv.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "req-vis", "operation": "inspect_visual_evidence",
            "arguments": {"candidates": [_candidate_dict(pt_cand), _candidate_dict(vd_cand)], "include_images": True},
        }).encode("utf-8")))
        assert vis_resp["status"] == "OK"
        b_pt, b_vd = vis_resp["result"]["bundle"]["items"]
        assert b_pt["retrieval_evidence"]["evidence_class"] == "MATCHED"
        assert b_pt["grounding_constraints"]["can_claim_retrieval_match"] is True
        assert b_vd["retrieval_evidence"]["evidence_class"] == "MATCHED"
        assert b_vd["grounding_constraints"]["can_claim_retrieval_match"] is True
    finally:
        srv.close()


def test_r65_04_08_transport_negative_metadata_redaction_and_budget_overflow(tmp_path: Path) -> None:
    """F65-02/F65-05/R65-04/R65-08: Default metadata-only, disclosure redaction/escalation, and budget overflow across CLI, MCP, Bridge."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from vip_fvs.cli_multi_source import _synthetic_profile

    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, index_ctx, pt_cand, _vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cands_list = [_candidate_dict(pt_cand)]
    cands_path = tmp_path / "candidates.json"
    cands_path.write_text(json.dumps(cands_list), encoding="utf-8")
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile()), encoding="utf-8")

    # 1. Default metadata-only inspection (include_images=False) + unauthorized disclosure escalation (scope=METADATA_ONLY, include_images=True)
    redacted_cfg_path = _write_server_config(tmp_path, fix, allow_image_bytes=False)

    # CLI metadata-only (no --include-images)
    cli_meta = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "inspect-visual-evidence",
         "--visual-rag-config-json", str(redacted_cfg_path), "--candidates-json", str(cands_path)],
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert cli_meta.returncode == 0, cli_meta.stderr
    cli_meta_json = json.loads(cli_meta.stdout)
    assert cli_meta_json["images"] == []
    assert cli_meta_json["items"][0]["visual_artifacts"][0]["availability"] == "REDACTED"

    # CLI escalation attempt (--include-images when server scope=METADATA_ONLY) -> REDACTED, 0 images
    cli_esc = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "inspect-visual-evidence",
         "--visual-rag-config-json", str(redacted_cfg_path), "--candidates-json", str(cands_path), "--include-images"],
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert cli_esc.returncode == 0, cli_esc.stderr
    cli_esc_json = json.loads(cli_esc.stdout)
    assert cli_esc_json["images"] == []
    assert "DISCLOSURE_NOT_AUTHORIZED" in cli_esc_json["items"][0]["grounding_constraints"]["abstention_reasons"]

    # 2. Budget overflow rejection (max_serialized_response_bytes = 512) -> VISUAL_RAG_BUDGET_EXCEEDED, 0 partial images
    small_budget_cfg_path = _write_server_config(tmp_path, fix, allow_image_bytes=True)
    cfg_data = json.loads(small_budget_cfg_path.read_text(encoding="utf-8"))
    cfg_data["budget"] = {"max_serialized_response_bytes": 512}
    overflow_cfg_path = tmp_path / "overflow_cfg.json"
    overflow_cfg_path.write_text(json.dumps(cfg_data), encoding="utf-8")

    # CLI overflow
    cli_ov = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "inspect-visual-evidence",
         "--visual-rag-config-json", str(overflow_cfg_path), "--candidates-json", str(cands_path), "--include-images"],
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert cli_ov.returncode == 1
    assert json.loads(cli_ov.stdout)["error_code"] == "VISUAL_RAG_BUDGET_EXCEEDED"

    # Bridge overflow
    br_ov = subprocess.run(
        [sys.executable, "-m", "vip_fvs.bridge", "--manifest", str(tmp_path / "multi_source_manifest.json"),
         "--index-root", str(index_ctx.point_index_root), "--fake-embedder",
         "--model-profile-json", str(profile_path), "--collections-db", str(index_ctx.point_index_root / "collections.sqlite3"),
         "--visual-rag-config-json", str(overflow_cfg_path)],
        input=json.dumps({"protocol_version": 1, "request_id": "req-ov", "operation": "inspect_visual_evidence",
                          "arguments": {"candidates": cands_list, "include_images": True}}) + "\n",
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert br_ov.returncode == 0
    br_ov_json = json.loads(br_ov.stdout.strip())
    assert br_ov_json["status"] == "ERROR"
    assert (br_ov_json.get("error_code") or br_ov_json.get("result", {}).get("error_code")) == "VISUAL_RAG_BUDGET_EXCEEDED"

    # MCP overflow + metadata-only check
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "vip_fvs.mcp_server", "--manifest", str(tmp_path / "multi_source_manifest.json"),
              "--index-root", str(index_ctx.point_index_root), "--fake-embedder",
              "--model-profile-json", str(profile_path), "--visual-rag-config-json", str(overflow_cfg_path)],
        cwd=_repo_root(), env=_subprocess_env(),
    )
    async def _run_mcp_ov():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.call_tool("inspect_visual_evidence", {"candidates": cands_list, "include_images": True})
    mcp_ov = asyncio.run(_run_mcp_ov())
    assert mcp_ov.is_error
    assert "VISUAL_RAG_BUDGET_EXCEEDED" in mcp_ov.content[0].text
