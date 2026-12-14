"""Scratch-only G2-B harness; server child uses the accepted synthetic executor seam."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys


def serve() -> int:
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.mcp_server import _make_server, _serve
    from vip_fvs.mcp_tools import build_personal_local_library_search_tool
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )

    root = Path(os.environ["VIP_G2B_SCRATCH"])
    state_root = root / "state"
    state_root.mkdir(parents=True, exist_ok=True)
    identity_path = root / "synthetic-direct-modality.json"
    identity_path.write_bytes(b"synthetic direct modality identity")
    value = _authorization(
        _root=state_root, _direct_path=identity_path,
        query_budget=1, constructor_budget=1,
        expires_at="2027-01-01T00:00:00Z",
    )
    raw = canonical_bytes(value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=authorization, directory=root / "session", initialize=True,
    )

    class SyntheticExecutor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome(
                "COMPLETED", constructor_entries=1,
                query_encoding_attempts=1, query_encoding_successes=1,
            )
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode("utf-8")).hexdigest(),
                compatibility_sha256=value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=0.75, generation_id="generation-synthetic",
                    revision_id="revision-synthetic", row_id=1, expected_ordinal=0,
                    window_fingerprint="window-synthetic", occurrence_id="occurrence-synthetic",
                    source_revision_id="source-revision-synthetic", source_sha256="a" * 64,
                    stream_index=0, start_pts=45, end_pts_exclusive=90,
                    timebase_num=1, timebase_den=30,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "synthetic-policy"},
                ),),
            )

    server = _make_server(
        {"search_personal_local_library": build_personal_local_library_search_tool(
            session, SyntheticExecutor(),
        )},
        personal_local_library_search_session=session,
    )
    try:
        asyncio.run(_serve(server))
        return 0
    finally:
        session.close()
        (root / "session-retired.json").write_text(
            json.dumps({"session_closed": session._closed, "synthetic_executor": True}),
            encoding="utf-8",
        )


async def exercise(script: Path) -> None:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    root = Path(os.environ["VIP_G2B_SCRATCH"])
    params = StdioServerParameters(
        command=sys.executable, args=[str(script), "--server"],
        cwd=os.environ["VIP_G2B_SOURCE"], env=os.environ.copy(),
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            initialized = await client.initialize()
            assert initialized.server_info.name == "vip-fvs"
            listed = await client.list_tools()
            assert [tool.name for tool in listed.tools] == ["search_personal_local_library"]
            success = await client.call_tool(
                "search_personal_local_library", {"query": "synthetic query", "top_k": 1},
            )
            result = json.loads(success.content[0].text)
            hit = result["hits"][0]
            assert result["status"] == "OK" and result["query_id"]
            assert result["snapshot_sha256"] and result["query_sha256"]
            assert hit["occurrence_id"] == "occurrence-synthetic"
            assert hit["source_revision_id"] == "source-revision-synthetic"
            assert hit["source_sha256"] == "a" * 64
            assert (hit["start_pts"], hit["end_pts_exclusive"]) == (45, 90)
            assert (hit["timebase_num"], hit["timebase_den"]) == (1, 30)
            assert type(hit["start_pts"]) is int and type(hit["timebase_den"]) is int
            assert hit["evidence_class"] == "MATCHED"
            denied = await client.call_tool(
                "search_personal_local_library", {"query": "second exhausted query", "top_k": 1},
            )
            refused = json.loads(denied.content[0].text)
            assert denied.isError is True
            assert refused["status"] == "ERROR"
            assert refused["error_code"] == "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", action="store_true")
    args = parser.parse_args()
    if args.server:
        return serve()
    script = Path(__file__).resolve()
    asyncio.run(exercise(script))
    receipt = Path(os.environ["VIP_G2B_SCRATCH"]) / "session-retired.json"
    state = json.loads(receipt.read_text(encoding="utf-8"))
    assert state == {"session_closed": True, "synthetic_executor": True}
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
