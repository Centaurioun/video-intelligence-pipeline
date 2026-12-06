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
                assert not res.isError
                assert res.content[0].type == "text"
                bundle = json.loads(res.content[0].text)
                assert bundle["status"] == "OK"
                assert bundle["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
                assert bundle["items"][0]["grounding_constraints"]["can_claim_retrieval_match"] is False
                img_contents = [c for c in res.content[1:] if c.type == "image"]
                assert len(img_contents) == 2
                for img in img_contents:
                    assert img.mimeType == "image/png"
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
