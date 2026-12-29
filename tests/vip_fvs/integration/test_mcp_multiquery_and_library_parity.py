"""End-to-end MCP/CLI parity tests for personal library search."""
from __future__ import annotations

import json
from types import SimpleNamespace

import anyio
import numpy as np
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server, personal_library_publication as pub, personal_mcp_cli
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry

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


def _build_five_source_publication(window_specs):
    manifest = SimpleNamespace(sha256="c" * 64, coverage_state="COMPLETE", excluded_occurrences=[])
    identity = SimpleNamespace(
        generation={"qualification_mode": "GENERATED"},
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
