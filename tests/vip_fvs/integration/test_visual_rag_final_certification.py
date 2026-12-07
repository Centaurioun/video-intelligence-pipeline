"""Final end-to-end certification tests for Task 066 (Q66-01..Q66-08): real synthetic search -> inspection."""
from __future__ import annotations

import asyncio
import base64
import dataclasses
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest

from tests.vip_fvs.integration.test_desktop_shared_retrieval import _build_desktop_fixtures
from tests.vip_fvs.unit.test_visual_rag_grounding import _serialize_binding_manifest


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


def _png_bytes(color: tuple[int, int, int], size: tuple[int, int] = (16, 16)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _build_e2e_visual_rag_fixture(
    tmp_path: Path,
    *,
    allow_image_bytes: bool = True,
    max_serialized_response_bytes: int | None = None,
) -> dict:
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation,
        read_admitted_video_revision,
        video_revision_paths,
    )
    import vip_fvs.cli as cli
    from vip_fvs.visual_rag_contracts import (
        NativePtsFrameBinding,
        NativePtsFrameBindingManifest,
        RationalTimebase,
        build_signed_binding_manifest_payload,
    )

    fixtures = _build_desktop_fixtures(tmp_path)
    hybrid_cfg = json.loads(fixtures["hybrid_cfg_path"].read_text(encoding="utf-8"))
    snap = hybrid_cfg["snapshot"]
    scope = snap["scope"]
    pt_rec0 = snap["records"][0]
    pt_gen_id = scope["generation_id"]
    pt_space_id = scope["semantic_space_id"]
    pt_runtime_id = scope["runtime_identity"]

    vd_id = fixtures["video_identity"]
    vd_trust = fixtures["video_trust"]
    vd_paths = video_revision_paths(fixtures["video_root"], vd_id.video_generation_id, vd_id.video_revision_id)
    vd_snap = read_admitted_video_revision(
        vd_paths,
        AdmissionTrustExpectation(
            vd_id.video_generation_id,
            vd_id.video_revision_id,
            vd_trust.admission_receipt_sha256,
            expected_qualification_mode="SYNTHETIC",
        ),
    )
    vd_win = vd_snap.records[0]
    vd_meta = vd_win.metadata
    vd_occ = vd_win.occurrence_bindings[0]

    frames_dir = tmp_path / "vis_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    pt_raw = _png_bytes((220, 20, 20), (16, 16))
    pt_sha = hashlib.sha256(pt_raw).hexdigest()
    (frames_dir / "pt_frame.png").write_bytes(pt_raw)

    vd_raw = _png_bytes((20, 220, 20), (16, 16))
    vd_sha = hashlib.sha256(vd_raw).hexdigest()
    (frames_dir / "vd_frame.png").write_bytes(vd_raw)

    tb = RationalTimebase(1, 1000)
    pt_bm_body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": pt_gen_id,
        "source_revision_id": pt_rec0["source_revision_id"],
        "source_sha256": pt_rec0["source_digest"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [
            {
                "binding_id": "pt-bind-0",
                "source_revision_id": pt_rec0["source_revision_id"],
                "source_sha256": pt_rec0["source_digest"],
                "stream_index": pt_rec0["selected_stream_index"],
                "sample_pts": pt_rec0["source_sample_pts"],
                "timebase_num": tb.num,
                "timebase_den": tb.den,
                "coordinate_domain": "SYNTHETIC_PTS",
                "artifact_sha256": pt_sha,
                "relative_path": "pt_frame.png",
                "mime_type": "image/png",
                "width": 16,
                "height": 16,
                "configuration_digest": "a" * 64,
            }
        ],
    }
    pt_bm_payload, pt_bm_sha = build_signed_binding_manifest_payload(pt_bm_body)
    pt_bm_path = tmp_path / "pt_binding_manifest.json"
    pt_bm_path.write_text(json.dumps(pt_bm_payload), encoding="utf-8")

    # Bind to all sample_pts in the video window [start_pts, end_pts_exclusive) or start_pts
    vd_bm_body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": vd_id.video_generation_id,
        "source_revision_id": vd_occ.source_revision_id,
        "source_sha256": vd_meta["source_sha256"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [
            {
                "binding_id": "vd-bind-0",
                "source_revision_id": vd_occ.source_revision_id,
                "source_sha256": vd_meta["source_sha256"],
                "stream_index": vd_meta["stream_index"],
                "sample_pts": vd_meta["start_pts"],
                "timebase_num": vd_meta["timebase_num"],
                "timebase_den": vd_meta["timebase_den"],
                "coordinate_domain": "SYNTHETIC_PTS",
                "artifact_sha256": vd_sha,
                "relative_path": "vd_frame.png",
                "mime_type": "image/png",
                "width": 16,
                "height": 16,
                "configuration_digest": "b" * 64,
            }
        ],
    }
    vd_bm_payload, vd_bm_sha = build_signed_binding_manifest_payload(vd_bm_body)
    vd_bm_path = tmp_path / "vd_binding_manifest.json"
    vd_bm_path.write_text(json.dumps(vd_bm_payload), encoding="utf-8")

    pt_snap_path = tmp_path / "pt_snapshot.json"
    pt_snap_path.write_text(json.dumps(snap), encoding="utf-8")

    fake_rt = cli._fake_runtime()
    pt_space = fake_rt.semantic_space

    vis_cfg = {
        "disclosure": {
            "scope": "SYNTHETIC_LOCAL_TEST_CLIENT" if allow_image_bytes else "METADATA_ONLY",
            "authorized_synthetic_only": allow_image_bytes,
            "authorized_generation_ids": [pt_gen_id, vd_id.video_generation_id],
            "authorized_artifact_root": str(frames_dir),
        },
        "artifact_root": str(frames_dir),
        "binding_manifests": [
            {"path": str(pt_bm_path), "expected_sha256": pt_bm_sha, "allowed_root": str(tmp_path)},
            {"path": str(vd_bm_path), "expected_sha256": vd_bm_sha, "allowed_root": str(tmp_path)},
        ],
        "point_index": {
            "index_root": str(fixtures["index_root"]),
            "manifest_path": str(fixtures["manifest_path"]),
            "manifest_allowed_root": str(tmp_path),
            "semantic_space": dataclasses.asdict(pt_space),
            "snapshot_path": str(pt_snap_path),
            "expected_snapshot_sha256": hybrid_cfg["expected_snapshot_sha256"],
            "runtime_identity": pt_runtime_id,
            "source_manifest_paths": [str(fixtures["source_manifest_path"])],
            "allowed_inventory_root": str(tmp_path),
        },
        "video_index": {
            "index_root": str(fixtures["video_root"]),
            "generation_id": vd_id.video_generation_id,
            "revision_id": vd_id.video_revision_id,
            "admission_receipt_sha256": vd_trust.admission_receipt_sha256,
            "expected_mode": "SYNTHETIC",
        },
        "trusted_coordinate_domain": "SYNTHETIC_PTS",
    }
    if max_serialized_response_bytes is not None:
        vis_cfg["budget"] = {"max_serialized_response_bytes": max_serialized_response_bytes}

    vis_cfg_path = tmp_path / "visual_rag_config.json"
    vis_cfg_path.write_text(json.dumps(vis_cfg), encoding="utf-8")

    return {
        "fixtures": fixtures,
        "vis_cfg_path": vis_cfg_path,
        "pt_gen_id": pt_gen_id,
        "pt_space_id": pt_space_id,
        "pt_source_sha256": pt_rec0["source_digest"],
        "pt_sha": pt_sha,
        "vd_sha": vd_sha,
        "vd_gen_id": vd_id.video_generation_id,
        "vd_rev_id": vd_id.video_revision_id,
        "vd_space_id": vd_snap.video_space_id,
        "vd_profile_fp": vd_snap.runtime_identity,
    }


def _point_lookup_from_search_cand(cand: dict, *, gen_id: str, space_id: str, source_sha256: str) -> dict:
    return {
        "candidate_type": "POINT",
        "generation_id": gen_id,
        "semantic_space_id": space_id,
        "point_key": cand["point_key"],
        "source_revision_id": cand["source_revision_id"],
        "source_sha256": source_sha256,
        "occurrence_id": cand["occurrence_id"],
        "selected_stream_index": cand["selected_stream_index"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "source_sample_pts": cand["source_sample_pts"],
        "timebase_num": cand["source_timebase_num"],
        "timebase_den": cand["source_timebase_den"],
    }


def _video_lookup_from_search_hit(hit: dict) -> dict:
    occ = hit["occurrence_bindings"][0]
    return {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": hit["generation_id"],
        "revision_id": hit["revision_id"],
        "video_space_id": hit["video_space_id"],
        "profile_fingerprint": hit["profile_fingerprint"],
        "window_fingerprint": hit["window_fingerprint"],
        "source_sha256": hit["source_sha256"],
        "occurrence_id": occ["occurrence_id"],
        "selected_stream_index": hit["stream_index"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
    }


def test_q66_01_02_04_06_mcp_end_to_end_real_synthetic_search_to_inspection(tmp_path: Path) -> None:
    """Q66-01, Q66-02, Q66-04, Q66-06: Native MCP real search_hybrid & search_video -> inspect_visual_evidence."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    bundle_fix = _build_e2e_visual_rag_fixture(tmp_path)
    fixtures = bundle_fix["fixtures"]

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m", "vip_fvs.mcp_server",
            "--manifest", str(fixtures["manifest_path"]),
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--hybrid-config-json", str(fixtures["hybrid_cfg_path"]),
            "--video-config-json", str(fixtures["video_cfg_path"]),
            "--visual-rag-config-json", str(bundle_fix["vis_cfg_path"]),
            "--source-manifest-json", str(fixtures["source_manifest_path"]),
            "--attribute-verified-occurrences",
        ],
        cwd=_repo_root(),
        env=_subprocess_env(),
    )

    async def _run():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                # Q66-01: Actual synthetic POINT search_hybrid
                sh_res = await session.call_tool("search_hybrid", {"query": "arabesque", "top_k": 5, "per_query_top_k": 2})
                assert not sh_res.is_error
                sh_json = json.loads(sh_res.content[0].text)
                assert sh_json["status"] == "HYBRID"
                # Pick sample at pts=0 (which has binding)
                pt_cand = next(c for c in sh_json["candidates"] if c["source_sample_pts"] == 0)
                pt_lookup = _point_lookup_from_search_cand(
                    pt_cand,
                    gen_id=bundle_fix["pt_gen_id"],
                    space_id=bundle_fix["pt_space_id"],
                    source_sha256=bundle_fix["pt_source_sha256"],
                )

                # Q66-02: Actual synthetic VIDEO_WINDOW search_video
                sv_res = await session.call_tool("search_video", {"query": "a dancer turns", "top_k": 5})
                assert not sv_res.is_error
                sv_json = json.loads(sv_res.content[0].text)
                assert sv_json["status"] == "OK"
                vd_hit = sv_json["hits"][0]
                vd_lookup = _video_lookup_from_search_hit(vd_hit)

                # Q66-06: Metadata-only inspection (include_images=False) -> 0 ImageContent
                meta_res = await session.call_tool("inspect_visual_evidence", {"candidates": [pt_lookup], "include_images": False})
                assert not meta_res.is_error
                assert len(meta_res.content) == 1
                meta_bundle = json.loads(meta_res.content[0].text)
                assert meta_bundle["items"][0]["visual_artifacts"][0]["availability"] == "METADATA_ONLY"

                # Q66-04: Inspect both returned candidates with images=True -> MATCHED provenance & exact digests
                vis_res = await session.call_tool("inspect_visual_evidence", {"candidates": [pt_lookup, vd_lookup], "include_images": True})
                assert not vis_res.is_error
                vis_bundle = json.loads(vis_res.content[0].text)
                pt_item, vd_item = vis_bundle["items"]
                assert pt_item["retrieval_evidence"]["evidence_class"] == "MATCHED"
                assert pt_item["retrieval_evidence"]["original_query"] == "arabesque"
                assert pt_item["retrieval_evidence"]["rank"] == pt_cand["rank"]
                assert pt_item["retrieval_evidence"]["rrf_score"] == pytest.approx(pt_cand["score"])
                assert pt_item["retrieval_evidence"]["dense_score"] == pytest.approx(pt_cand["dense_score"])
                assert pt_item["grounding_constraints"]["can_claim_retrieval_match"] is True

                assert vd_item["retrieval_evidence"]["evidence_class"] == "MATCHED"
                assert vd_item["retrieval_evidence"]["original_query"] == "a dancer turns"
                assert vd_item["retrieval_evidence"]["rank"] == vd_hit["rank"]
                assert vd_item["retrieval_evidence"]["rrf_score"] is None
                assert vd_item["retrieval_evidence"]["dense_score"] == pytest.approx(vd_hit["score"])
                assert vd_item["grounding_constraints"]["can_claim_retrieval_match"] is True

                imgs = [c for c in vis_res.content[1:] if c.type == "image"]
                assert len(imgs) == 2
                assert hashlib.sha256(base64.b64decode(imgs[0].data)).hexdigest() == bundle_fix["pt_sha"]
                assert hashlib.sha256(base64.b64decode(imgs[1].data)).hexdigest() == bundle_fix["vd_sha"]

    asyncio.run(_run())


def test_q66_03_04_05_06_bridge_and_cli_end_to_end(tmp_path: Path) -> None:
    """Q66-03, Q66-04, Q66-05, Q66-06: Live Bridge search->inspect, Bridge metadata-only, and CLI stateless abstention."""
    bundle_fix = _build_e2e_visual_rag_fixture(tmp_path)
    fixtures = bundle_fix["fixtures"]

    proc = subprocess.Popen(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(fixtures["manifest_path"]),
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--collections-db", str(fixtures["collections_db"]),
            "--hybrid-config-json", str(fixtures["hybrid_cfg_path"]),
            "--video-config-json", str(fixtures["video_cfg_path"]),
            "--visual-rag-config-json", str(bundle_fix["vis_cfg_path"]),
            "--source-manifest-json", str(fixtures["source_manifest_path"]),
            "--attribute-verified-occurrences",
        ],
        cwd=_repo_root(),
        env=_subprocess_env(),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert proc.stdin is not None and proc.stdout is not None

        def _rpc(req_id: str, op: str, args: dict) -> dict:
            proc.stdin.write(json.dumps({"protocol_version": 1, "request_id": req_id, "operation": op, "arguments": args}) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            assert line, proc.stderr.read() if proc.stderr else "EOF"
            return json.loads(line)

        sh = _rpc("r1", "search_hybrid", {"query": "arabesque", "top_k": 5, "per_query_top_k": 2})
        assert sh["status"] == "OK"
        pt_cand = next(c for c in sh["result"]["candidates"] if c["source_sample_pts"] == 0)
        pt_lookup = _point_lookup_from_search_cand(
            pt_cand,
            gen_id=bundle_fix["pt_gen_id"],
            space_id=bundle_fix["pt_space_id"],
            source_sha256=bundle_fix["pt_source_sha256"],
        )

        sv = _rpc("r2", "search_video", {"query": "a dancer turns", "top_k": 5})
        assert sv["status"] == "OK"
        vd_hit = sv["result"]["hits"][0]
        vd_lookup = _video_lookup_from_search_hit(vd_hit)

        # Q66-06: Bridge metadata-only
        meta = _rpc("r3", "inspect_visual_evidence", {"candidates": [pt_lookup], "include_images": False})
        assert meta["status"] == "OK"
        assert meta["result"]["images"] == []
        assert meta["result"]["bundle"]["items"][0]["visual_artifacts"][0]["availability"] == "METADATA_ONLY"

        # Q66-03 & Q66-04: Bridge same-process search->inspect with images
        vis = _rpc("r4", "inspect_visual_evidence", {"candidates": [pt_lookup, vd_lookup], "include_images": True})
        assert vis["status"] == "OK"
        b_pt, b_vd = vis["result"]["bundle"]["items"]
        assert b_pt["retrieval_evidence"]["evidence_class"] == "MATCHED"
        assert b_pt["grounding_constraints"]["can_claim_retrieval_match"] is True
        assert b_vd["retrieval_evidence"]["evidence_class"] == "MATCHED"
        assert b_vd["grounding_constraints"]["can_claim_retrieval_match"] is True
        assert len(vis["result"]["images"]) == 2
        proc.stdin.close()
        proc.wait(timeout=5)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)

    # Q66-05: CLI stateless inspection abstains from historical ranking claims
    cands_path = tmp_path / "cli_cands.json"
    cands_path.write_text(json.dumps([pt_lookup, vd_lookup]), encoding="utf-8")
    cli_proc = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "inspect-visual-evidence",
         "--visual-rag-config-json", str(bundle_fix["vis_cfg_path"]),
         "--candidates-json", str(cands_path), "--include-images"],
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert cli_proc.returncode == 0, cli_proc.stderr
    cli_json = json.loads(cli_proc.stdout)
    for item in cli_json["items"]:
        assert item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
        assert item["grounding_constraints"]["can_claim_retrieval_match"] is False


def test_q66_07_transport_specific_overflow_independent_of_core_budget(tmp_path: Path) -> None:
    """Q66-07: Core inspect_visual_evidence fits budget, while transport envelope exceeds budget and is rejected."""
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import (
        inspect_visual_evidence,
        load_server_visual_rag_context,
        parse_candidate_lookup_requests,
    )

    bundle_fix = _build_e2e_visual_rag_fixture(tmp_path)
    fixtures = bundle_fix["fixtures"]
    loaded = load_server_visual_rag_context(bundle_fix["vis_cfg_path"])
    hybrid_cfg = json.loads(fixtures["hybrid_cfg_path"].read_text(encoding="utf-8"))
    rec0 = hybrid_cfg["snapshot"]["records"][0]
    from vip_fvs.point_metadata_snapshot import PointMetadataSnapshotRecord, stable_point_key
    from vip_fvs.lexical_sidecar import LexicalScope

    scope = LexicalScope(**hybrid_cfg["snapshot"]["scope"])
    pt_key = stable_point_key(PointMetadataSnapshotRecord(**rec0).to_point_identity(scope))
    pt_lookup = {
        "candidate_type": "POINT",
        "generation_id": bundle_fix["pt_gen_id"],
        "semantic_space_id": bundle_fix["pt_space_id"],
        "point_key": pt_key,
        "source_revision_id": rec0["source_revision_id"],
        "source_sha256": rec0["source_digest"],
        "occurrence_id": rec0["occurrence_id"],
        "selected_stream_index": rec0["selected_stream_index"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "source_sample_pts": rec0["source_sample_pts"],
        "timebase_num": rec0["source_timebase_num"],
        "timebase_den": rec0["source_timebase_den"],
    }
    parsed = parse_candidate_lookup_requests([pt_lookup])
    core_bundle, core_imgs = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=parsed, include_images=True),
        index_context=loaded.index_context,
        artifact_root=loaded.artifact_root,
        binding_manifest=loaded.binding_manifests,
        disclosure=loaded.disclosure,
    )
    core_total = core_bundle["budget"]["observed_metadata_bytes"] + core_bundle["budget"]["observed_base64_bytes"]
    # Set limit just above core_total (core PASSES), but below transport envelope (CLI/MCP/Bridge FAIL)
    tight_limit = core_total + 15
    tight_cfg = json.loads(bundle_fix["vis_cfg_path"].read_text(encoding="utf-8"))
    tight_cfg["budget"] = {"max_serialized_response_bytes": tight_limit}
    tight_cfg_path = tmp_path / "tight_visual_rag_config.json"
    tight_cfg_path.write_text(json.dumps(tight_cfg), encoding="utf-8")

    # Verify core itself passes with tight_limit
    tight_loaded = load_server_visual_rag_context(tight_cfg_path)
    ok_bundle, _ = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=parsed, include_images=True),
        index_context=tight_loaded.index_context,
        artifact_root=tight_loaded.artifact_root,
        binding_manifest=tight_loaded.binding_manifests,
        disclosure=tight_loaded.disclosure,
        budget=tight_loaded.budget,
    )
    assert ok_bundle["status"] == "OK"

    # CLI transport rejects envelope > tight_limit
    cands_path = tmp_path / "tight_cands.json"
    cands_path.write_text(json.dumps([pt_lookup]), encoding="utf-8")
    cli_ov = subprocess.run(
        [sys.executable, "-m", "vip_fvs.cli", "inspect-visual-evidence",
         "--visual-rag-config-json", str(tight_cfg_path), "--candidates-json", str(cands_path), "--include-images"],
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert cli_ov.returncode == 1
    assert json.loads(cli_ov.stdout)["error_code"] == "VISUAL_RAG_BUDGET_EXCEEDED"

    # Bridge transport rejects envelope > tight_limit
    br_ov = subprocess.run(
        [sys.executable, "-m", "vip_fvs.bridge", "--manifest", str(fixtures["manifest_path"]),
         "--index-root", str(fixtures["index_root"]), "--fake-embedder",
         "--collections-db", str(fixtures["collections_db"]),
         "--visual-rag-config-json", str(tight_cfg_path)],
        input=json.dumps({"protocol_version": 1, "request_id": "req-tight", "operation": "inspect_visual_evidence",
                          "arguments": {"candidates": [pt_lookup], "include_images": True}}) + "\n",
        cwd=str(_repo_root()), env=_subprocess_env(), capture_output=True, text=True, check=False,
    )
    assert br_ov.returncode == 0
    br_json = json.loads(br_ov.stdout.strip())
    assert br_json["status"] == "ERROR"
    assert (br_json.get("error_code") or br_json.get("result", {}).get("error_code")) == "VISUAL_RAG_BUDGET_EXCEEDED"

    # MCP transport rejects content envelope > tight_limit
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "vip_fvs.mcp_server", "--manifest", str(fixtures["manifest_path"]),
              "--index-root", str(fixtures["index_root"]), "--fake-embedder",
              "--visual-rag-config-json", str(tight_cfg_path)],
        cwd=_repo_root(), env=_subprocess_env(),
    )
    async def _run_mcp():
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.call_tool("inspect_visual_evidence", {"candidates": [pt_lookup], "include_images": True})
    mcp_ov = asyncio.run(_run_mcp())
    assert mcp_ov.is_error
    assert "VISUAL_RAG_BUDGET_EXCEEDED" in mcp_ov.content[0].text
