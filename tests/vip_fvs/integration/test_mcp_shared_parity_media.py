"""FFmpeg-dependent MCP shared parity tests."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client
from tests.vip_fvs.integration.test_mcp_server import (
    _create_index,
    _read_json_result,
    _server_params,
)
from vip_fvs.cli import _fake_profile_runtime
from vip_fvs.cli_multi_source import _synthetic_profile
from vip_fvs.multi_query import discover_with_terminology
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import load_multi_source_manifest
from vip_fvs.trusted_discovery_context import build_trusted_discovery_context


def test_e12_and_e21_multi_query_cli_mcp_parity_fallback_and_refusals(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[3]
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path, model_profile_path=profile_path)
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo / 'src'}:{repo / 'experiments'}:{repo / 'scripts'}",
    )

    def _run_cli(query: str, *, extra_args: tuple[str, ...] = ()) -> dict[str, object]:
        proc = subprocess.run(
            [
                sys.executable, "-m", "vip_fvs.cli", "query-multi",
                "--manifest", str(manifest_path),
                "--index-root", str(index_root),
                "--model-profile-json", str(profile_path),
                "--fake-embedder",
                "--response-version", "discovery-v1",
                "--query", query,
                "--top-k", "5",
                *extra_args,
            ],
            cwd=repo, env=env, capture_output=True, text=True, check=True,
        )
        return json.loads(proc.stdout)

    def _partition_labels(items: list[dict[str, object]], key: str) -> list[int]:
        mapping: dict[object, int] = {}
        labels = []
        for item in items:
            value = item[key]
            if value not in mapping:
                mapping[value] = len(mapping)
            labels.append(mapping[value])
        return labels

    queries = ("red dance", "blue", "arabesque")
    cli_outputs = {q: _run_cli(q) for q in queries}
    cli_no_match = _run_cli("red dance", extra_args=("--codec", "not-a-real-codec"))
    assert cli_no_match["status"] == "NO_MATCH"
    assert cli_no_match["candidates"] == []

    async def _run_mcp_queries():
        results = {}
        details = {}
        async with stdio_client(_server_params(
            manifest_path, index_root, repo, model_profile_path=profile_path,
        )) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                for q in queries:
                    res = _read_json_result(await client.call_tool(
                        "search", {"query": q, "top_k": 5},
                    ))
                    results[q] = res
                    details[q] = [
                        _read_json_result(await client.call_tool(
                            "candidate_detail", {"candidate_ref": c["candidate_ref"]},
                        ))
                        for c in res["candidates"]
                    ]
                no_match = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "metadata_filter": {"codec": "not-a-real-codec"}},
                ))
                intel = _read_json_result(await client.call_tool(
                    "search_intelligence", {"query": "arabesque", "top_k": 5, "per_query_top_k": 5},
                ))
                stale_ref = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": "nonexistent-or-stale-ref"},
                ))
        return results, details, no_match, intel, stale_ref

    mcp_outputs, mcp_details, mcp_no_match, mcp_intel, mcp_stale_ref = asyncio.run(_run_mcp_queries())

    assert mcp_no_match["status"] == "NO_MATCH"
    assert mcp_no_match["candidates"] == []
    assert mcp_stale_ref["status"] == "ERROR"
    assert mcp_stale_ref["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"

    for q in queries:
        cli_res = cli_outputs[q]
        mcp_res = mcp_outputs[q]
        assert cli_res["status"] == mcp_res["status"] == "OK"
        assert len(cli_res["candidates"]) == len(mcp_res["candidates"]) > 0
        assert _partition_labels(cli_res["candidates"], "source_revision_ref") == _partition_labels(
            mcp_res["candidates"], "source_revision_ref",
        )
        assert _partition_labels(cli_res["candidates"], "source_occurrence_ref") == _partition_labels(
            mcp_res["candidates"], "source_occurrence_ref",
        )
        for cli_c, mcp_c, detail in zip(cli_res["candidates"], mcp_res["candidates"], mcp_details[q], strict=True):
            assert (
                cli_c["rank"], cli_c["candidate_type"], cli_c["source_sample_pts"],
                cli_c["source_timebase_num"], cli_c["source_timebase_den"],
                cli_c["selected_stream_index"], cli_c["evidence_class"],
                cli_c["interval_availability"],
            ) == (
                mcp_c["rank"], mcp_c["candidate_type"], mcp_c["source_sample_pts"],
                mcp_c["source_timebase_num"], mcp_c["source_timebase_den"],
                mcp_c["selected_stream_index"], mcp_c["evidence_class"],
                mcp_c["interval_availability"],
            )
            assert abs(cli_c["score"] - mcp_c["score"]) < 1e-9
            assert mcp_c["source_availability"] == "UNKNOWN"
            assert mcp_c["source_availability_evidence"] == "NOT_OBSERVED"
            assert detail["status"] == "OK"
            assert detail["candidate"]["candidate_ref"] == mcp_c["candidate_ref"]

    # E21: Assisted-unavailable fallback to local direct mode with zero external egress
    runtime = _fake_profile_runtime(str(profile_path))
    ctx = build_trusted_discovery_context(
        index_root=index_root,
        manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
    )

    def _forbidden_network(*_a, **_kw):
        raise AssertionError("external cloud egress attempted during local fallback")

    monkeypatch.setattr(socket, "create_connection", _forbidden_network)
    fallback = discover_with_terminology(
        "arabesque",
        context=ctx,
        top_k=5,
        per_query_top_k=5,
        assisted_expander=lambda *_a: (_ for _ in ()).throw(RuntimeError("ASSISTED_UNAVAILABLE")),
    )
    assert fallback.retrieval.status == "OK"
    assert list(fallback.retrieval.queries) == mcp_intel["queries"]
    assert len(fallback.retrieval.candidates) == len(mcp_intel["candidates"])
    for local_c, mcp_c in zip(fallback.retrieval.candidates, mcp_intel["candidates"], strict=True):
        assert (
            local_c.rank,
            local_c.candidate.source_sample_pts,
            local_c.candidate.source_timebase_num,
            local_c.candidate.source_timebase_den,
            local_c.candidate.selected_stream_index,
            local_c.candidate.evidence_class,
        ) == (
            mcp_c["fused_rank"],
            mcp_c["source_sample_pts"],
            mcp_c["source_timebase_num"],
            mcp_c["source_timebase_den"],
            mcp_c["selected_stream_index"],
            mcp_c["evidence_class"],
        )
