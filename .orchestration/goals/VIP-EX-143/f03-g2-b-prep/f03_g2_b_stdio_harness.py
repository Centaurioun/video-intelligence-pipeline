"""Scratch-only aggregate-library MCP stdio qualification harness.

The synthetic executor uses only identity fields from the authorized synthetic
member in the existing test fixture. Temporal coordinates remain synthetic.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import time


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
    member = value["members"][0]
    raw = canonical_bytes(value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=authorization, directory=root / "session", initialize=True,
    )
    executor_calls = 0

    class SyntheticExecutor:
        def execute(self, lease):
            nonlocal executor_calls
            executor_calls += 1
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
                    rank=1, score=0.75,
                    generation_id=member["video_generation_id"],
                    revision_id=member["video_revision_id"],
                    row_id=1, expected_ordinal=0,
                    window_fingerprint=member["temporal_binding_sha256"],
                    occurrence_id=member["occurrence_id"],
                    source_revision_id=member["source_revision_id"],
                    source_sha256=member["source_sha256"],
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
    serve_returned_normally = False
    serve_error = None
    ledger_events: list[str] = []
    retirement_path = root / "session-retired.json"
    started_ns = time.monotonic_ns()
    try:
        asyncio.run(_serve(server))
        serve_returned_normally = True
        ledger_path = session._directory / "debits.jsonl"
        if ledger_path.exists():
            ledger_events = [
                json.loads(line)["event"]
                for line in ledger_path.read_text(encoding="utf-8").splitlines()
            ]
        return 0
    except BaseException as exc:
        serve_error = type(exc).__name__
        raise
    finally:
        closed_before_fallback = session._closed
        if not session._closed:
            session.close()
        receipt = {
            "child_pid": os.getpid(),
            "serve_returned_normally": serve_returned_normally,
            "serve_error_type": serve_error,
            "session_closed_before_fallback": closed_before_fallback,
            "session_closed_after_fallback": session._closed,
            "executor_calls": executor_calls,
            "ledger_events": ledger_events,
            "elapsed_ns": time.monotonic_ns() - started_ns,
            "synthetic_executor": True,
        }
        retirement_path.write_text(json.dumps(receipt, sort_keys=True), encoding="utf-8")


async def exercise(script: Path) -> None:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from test_personal_local_library_session import _authorization

    root = Path(os.environ["VIP_G2B_SCRATCH"])
    fixture = _authorization(expires_at="2027-01-01T00:00:00Z")
    member = fixture["members"][0]
    env = os.environ.copy()
    env.update({
        "VIP_G2B_EXPECTED_SNAPSHOT_SHA256": fixture["snapshot_sha256"],
        "VIP_G2B_EXPECTED_COMPATIBILITY_SHA256": fixture["compatibility_sha256"],
        "VIP_G2B_EXPECTED_GENERATION_ID": member["video_generation_id"],
        "VIP_G2B_EXPECTED_REVISION_ID": member["video_revision_id"],
        "VIP_G2B_EXPECTED_OCCURRENCE_ID": member["occurrence_id"],
        "VIP_G2B_EXPECTED_SOURCE_REVISION_ID": member["source_revision_id"],
        "VIP_G2B_EXPECTED_SOURCE_SHA256": member["source_sha256"],
        "VIP_G2B_EXPECTED_TEMPORAL_BINDING_SHA256": member["temporal_binding_sha256"],
    })
    params = StdioServerParameters(
        command=sys.executable, args=[str(script), "--server"],
        cwd=os.environ["VIP_G2B_SOURCE"], env=env,
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            initialized = await client.initialize()
            assert initialized.server_info.name == "vip-fvs"
            listed = await client.list_tools()
            assert [tool.name for tool in listed.tools] == ["search_personal_local_library"]
            assert listed.tools[0].input_schema == {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 100},
                },
                "required": ["query"],
                "additionalProperties": False,
            }
            success = await client.call_tool(
                "search_personal_local_library", {"query": "synthetic query", "top_k": 1},
            )
            assert success.is_error is False
            result = json.loads(success.content[0].text)
            assert result["status"] == "OK" and result["operation"] == "personal-local-library-search"
            assert result["query_id"]
            assert result["snapshot_sha256"] == os.environ["VIP_G2B_EXPECTED_SNAPSHOT_SHA256"]
            assert result["query_sha256"] == hashlib.sha256(b"synthetic query").hexdigest()
            assert result["compatibility_sha256"] == os.environ["VIP_G2B_EXPECTED_COMPATIBILITY_SHA256"]
            assert len(result["hits"]) == 1
            hit = result["hits"][0]
            assert hit["generation_id"] == os.environ["VIP_G2B_EXPECTED_GENERATION_ID"]
            assert hit["revision_id"] == os.environ["VIP_G2B_EXPECTED_REVISION_ID"]
            assert hit["occurrence_id"] == os.environ["VIP_G2B_EXPECTED_OCCURRENCE_ID"]
            assert hit["source_revision_id"] == os.environ["VIP_G2B_EXPECTED_SOURCE_REVISION_ID"]
            assert hit["source_sha256"] == os.environ["VIP_G2B_EXPECTED_SOURCE_SHA256"]
            assert hit["window_fingerprint"] == os.environ["VIP_G2B_EXPECTED_TEMPORAL_BINDING_SHA256"]
            assert (hit["start_pts"], hit["end_pts_exclusive"]) == (45, 90)
            assert (hit["timebase_num"], hit["timebase_den"]) == (1, 30)
            assert type(hit["start_pts"]) is int and type(hit["timebase_den"]) is int
            assert hit["evidence_class"] == "MATCHED"
            assert hit["binding_eligible"] is False
            assert len(json.dumps(result, allow_nan=False)) > 0
            assert str(root) not in json.dumps(result)

            denied = await client.call_tool(
                "search_personal_local_library", {"query": "second exhausted query", "top_k": 1},
            )
            assert denied.is_error is True
            refused = json.loads(denied.content[0].text)
            assert refused == {
                "status": "ERROR",
                "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED",
                "hits": [],
            }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", action="store_true")
    args = parser.parse_args()
    if args.server:
        return serve()
    script = Path(__file__).resolve()
    asyncio.run(exercise(script))
    receipt_path = Path(os.environ["VIP_G2B_SCRATCH"]) / "session-retired.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt["serve_returned_normally"] is True
    assert receipt["serve_error_type"] is None
    assert receipt["session_closed_before_fallback"] is True
    assert receipt["session_closed_after_fallback"] is True
    assert receipt["executor_calls"] == 1
    events = receipt["ledger_events"]
    assert events == ["RESERVED", "CONSTRUCTOR_CLAIMED", "CONSTRUCTOR_COMPLETED", "OUTCOME"]
    assert receipt["child_pid"] > 0
    try:
        os.kill(receipt["child_pid"], 0)
    except ProcessLookupError:
        pass
    except PermissionError:
        raise AssertionError("MCP_CHILD_STILL_LIVE")
    else:
        raise AssertionError("MCP_CHILD_STILL_LIVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
