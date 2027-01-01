"""End-to-end MCP/CLI parity tests for multi-query fallback and personal library search."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from types import SimpleNamespace

import anyio
import numpy as np
from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client
from mcp.shared.message import SessionMessage

from tests.vip_fvs.integration.test_mcp_server import _create_index, _read_json_result, _server_params
from vip_fvs import mcp_server, personal_library_publication as pub, personal_mcp_cli
from vip_fvs.cli import _fake_profile_runtime
from vip_fvs.cli_multi_source import _synthetic_profile
from vip_fvs.multi_query import discover_with_terminology
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import load_multi_source_manifest
from vip_fvs.trusted_discovery_context import build_trusted_discovery_context

_E12_QUERIES = ("red dance", "blue", "arabesque")

_FIVE_LIBRARY_SOURCES = [
    ("occ-a", "rev-a", "1" * 64, "private/one/clip.mov"),
    ("occ-b", "rev-b", "2" * 64, "private/two/clip.mov"),
    ("occ-c", "rev-c", "3" * 64, "private/three/same.mov"),
    ("occ-d", "rev-d", "4" * 64, "private/four/same.mov"),
    ("occ-e", "rev-e", "5" * 64, "private/five/echo.mov"),
]


def _unit_pair(c0: float) -> list[float]:
    return [c0, float(np.sqrt(1.0 - c0**2))]


def _five_source_window_specs():
    return [
        ("occ-a", "rev-a", "wf-00", 0, 0, 90000, 1, 90000, [1.0, 0.0]),
        ("occ-a", "rev-a", "wf-01", 0, 45000, 135000, 1, 90000, _unit_pair(0.998)),
        ("occ-a", "rev-a", "wf-02", 0, 90000, 180000, 1, 90000, _unit_pair(0.995)),
        ("occ-a", "rev-a", "wf-03", 0, 900000, 990000, 1, 90000, _unit_pair(0.990)),
        ("occ-a", "rev-a", "wf-04", 1, 50000, 80000, 1, 1000, _unit_pair(0.985)),
        ("occ-b", "rev-b", "wf-05", 0, 0, 3003, 1001, 30000, _unit_pair(0.940)),
        ("occ-d", "rev-d", "wf-07", 1, 1000, 2000, 1, 1000, _unit_pair(0.930)),
        ("occ-c", "rev-c", "wf-06", 0, 120, 240, 1, 60, _unit_pair(0.930)),
        ("occ-e", "rev-e", "wf-08", 0, 15, 45, 1, 30, _unit_pair(0.920)),
    ]


def _partition_labels(items: list[dict[str, object]], key: str) -> list[int]:
    mapping: dict[object, int] = {}
    labels = []
    for item in items:
        value = item[key]
        if value not in mapping:
            mapping[value] = len(mapping)
        labels.append(mapping[value])
    return labels


def _run_cli_query_multi(
    repo: Path,
    cli_paths: tuple[Path, Path, Path],
    query: str,
    *,
    extra_args: tuple[str, ...] = (),
) -> dict[str, object]:
    manifest_path, index_root, profile_path = cli_paths
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo / 'src'}:{repo / 'experiments'}:{repo / 'scripts'}",
    )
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


async def _run_mcp_stdio_queries(repo: Path, cli_paths: tuple[Path, Path, Path]):
    manifest_path, index_root, profile_path = cli_paths
    results = {}
    details = {}
    async with stdio_client(_server_params(
        manifest_path, index_root, repo, model_profile_path=profile_path,
    )) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            await client.initialize()
            for q in _E12_QUERIES:
                res = _read_json_result(await client.call_tool("search", {"query": q, "top_k": 5}))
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


def _assert_cli_mcp_query_parity(cli_res, mcp_res, details) -> None:
    assert cli_res["status"] == mcp_res["status"] == "OK"
    assert len(cli_res["candidates"]) == len(mcp_res["candidates"]) > 0
    assert _partition_labels(cli_res["candidates"], "source_revision_ref") == _partition_labels(
        mcp_res["candidates"], "source_revision_ref",
    )
    assert _partition_labels(cli_res["candidates"], "source_occurrence_ref") == _partition_labels(
        mcp_res["candidates"], "source_occurrence_ref",
    )
    for cli_c, mcp_c, detail in zip(cli_res["candidates"], mcp_res["candidates"], details, strict=True):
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


def _assert_local_fallback_parity(cli_paths: tuple[Path, Path, Path], mcp_intel, monkeypatch) -> None:
    manifest_path, index_root, profile_path = cli_paths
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


def test_e12_and_e21_multi_query_cli_mcp_parity_fallback_and_refusals(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[3]
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path, model_profile_path=profile_path)
    cli_paths = (manifest_path, index_root, profile_path)

    cli_outputs = {q: _run_cli_query_multi(repo, cli_paths, q) for q in _E12_QUERIES}
    cli_no_match = _run_cli_query_multi(
        repo, cli_paths, "red dance", extra_args=("--codec", "not-a-real-codec"),
    )
    assert cli_no_match["status"] == "NO_MATCH"
    assert cli_no_match["candidates"] == []

    mcp_outputs, mcp_details, mcp_no_match, mcp_intel, mcp_stale_ref = asyncio.run(
        _run_mcp_stdio_queries(repo, cli_paths)
    )
    assert mcp_no_match["status"] == "NO_MATCH"
    assert mcp_no_match["candidates"] == []
    assert mcp_stale_ref["status"] == "ERROR"
    assert mcp_stale_ref["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"

    for q in _E12_QUERIES:
        _assert_cli_mcp_query_parity(cli_outputs[q], mcp_outputs[q], mcp_details[q])

    _assert_local_fallback_parity(cli_paths, mcp_intel, monkeypatch)


def _build_five_source_publication(window_specs):
    manifest = SimpleNamespace(sha256="c" * 64, coverage_state="COMPLETE", excluded_occurrences=[])
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="g" * 64,
        video_revision_id="11111111-1111-4111-8111-111111111111",
        video_space_id="s" * 64,
        video_policy_id="p" * 64,
        runtime_identity={},
        declared_inventory=[
            dict(occurrence_id=occ, source_revision_id=rev, source_sha256=sha, relative_path=rel)
            for occ, rev, sha, rel in _FIVE_LIBRARY_SOURCES
        ],
        expected_coverage=[
            dict(
                window_fingerprint=wf, expected_ordinal=idx, stream_index=s_idx,
                start_pts=s_pts, end_pts_exclusive=e_pts, timebase_num=tb_n, timebase_den=tb_d,
                occurrence_bindings=[dict(occurrence_id=occ, source_revision_id=rev)],
            )
            for idx, (occ, rev, wf, s_idx, s_pts, e_pts, tb_n, tb_d, _vec) in enumerate(window_specs)
        ],
    )
    matrix = np.array([vec for *_, vec in window_specs], dtype=np.float32)
    return manifest, identity, matrix


async def _run_personal_mcp_and_cli_session(server, key: str):
    client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
    server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
    async with anyio.create_task_group() as group:
        group.start_soon(
            server.run, server_receive, server_send, server.create_initialization_options(),
        )
        async with ClientSession(client_receive, client_send) as client:
            await client.initialize()
            name_v, args_v = personal_mcp_cli.parse(["search", key, "--english-query", "dance", "--top-k", "5"])
            assert name_v == "library_search" and args_v["mode"] == "VIDEO"
            cli_video = await personal_mcp_cli.fetch_request(client, name_v, args_v)
            mcp_video = json.loads((await client.call_tool(
                "library_search", {"library_id": key, "query": "dance", "mode": "VIDEO", "top_k": 5},
            )).content[0].text)

            name_m, args_m = personal_mcp_cli.parse([
                "search", key, "--english-query", "dance", "--mode", "MOMENT", "--top-k", "5",
            ])
            cli_moment = await personal_mcp_cli.fetch_request(client, name_m, args_m)
            mcp_moment = json.loads((await client.call_tool(
                "library_search", {"library_id": key, "query": "dance", "mode": "MOMENT", "top_k": 5},
            )).content[0].text)

            pages = []
            for page_num in (1, 2, 3):
                p_name, p_args = personal_mcp_cli.parse([
                    "search", key, "--english-query", "dance", "--mode", "VIDEO",
                    "--top-k", "2", "--page", str(page_num),
                ])
                pages.append(await personal_mcp_cli.fetch_request(client, p_name, p_args))
        await client_send.aclose()
        await client_receive.aclose()
        group.cancel_scope.cancel()
    return cli_video, mcp_video, cli_moment, mcp_moment, pages


def test_personal_library_search_mcp_and_shared_cli_parity_across_five_sources(
    tmp_path, monkeypatch,
):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    try:
        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,),
            client=SimpleNamespace(client_id="parity-client", embed_texts=lambda texts, timeout: [[1.0, 0.0]]),
        )
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        window_specs = _five_source_window_specs()
        manifest, identity, matrix = _build_five_source_publication(window_specs)
        monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "t"))
        monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)

        handlers = service.mcp_handlers([key], client_id="parity-client")
        server = mcp_server._make_server(handlers)
        cli_video, mcp_video, cli_moment, mcp_moment, pages = anyio.run(
            _run_personal_mcp_and_cli_session, server, key,
        )
        direct_video = handlers["library_search"](library_id=key, query="dance", mode="VIDEO", top_k=5)
        direct_moment = handlers["library_search"](library_id=key, query="dance", mode="MOMENT", top_k=5)

        assert cli_video["hits"] == mcp_video["hits"] == direct_video["hits"]
        assert [h["source_sha256"] for h in cli_video["hits"]] == [sha for _, _, sha, _ in _FIVE_LIBRARY_SOURCES]
        assert all("relative_path" not in h for h in cli_video["hits"])

        assert cli_moment["hits"] == mcp_moment["hits"] == direct_moment["hits"]
        assert [h["occurrence_id"] for h in cli_moment["hits"]] == ["occ-a"] * 5
        assert [
            (h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
            for h in cli_moment["hits"]
        ] == [(s[3], s[4], s[5], s[6], s[7]) for s in window_specs[:5]]

        paged_hits = pages[0]["hits"] + pages[1]["hits"] + pages[2]["hits"]
        assert [h["occurrence_id"] for h in paged_hits] == ["occ-a", "occ-b", "occ-c", "occ-d", "occ-e"]
        assert [h["rank"] for h in paged_hits] == [1, 2, 3, 4, 5]
    finally:
        registry.close()
        jobs.close()
