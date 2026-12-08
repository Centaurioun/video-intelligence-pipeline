from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import sys

import pytest

pytest.importorskip("mcp")


def test_ordinary_startup_is_disabled_and_injected_stdio_searches(tmp_path: Path):
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from tests.vip_fvs.integration.test_mcp_server import _manifest
    from tests.vip_fvs.integration.test_video_reference_compatibility import _write_serving_config
    from tests.vip_fvs.integration.test_video_reference_retrieval import _make_reference_fixture

    repo = Path(__file__).resolve().parents[3]
    fixture = _make_reference_fixture(tmp_path)
    config = _write_serving_config(fixture, tmp_path / "serving.json")
    manifest_source = tmp_path / "manifest-source.bin"
    manifest_source.write_bytes(b"synthetic test manifest source")
    _, manifest = _manifest((manifest_source,))
    point_index = tmp_path / "point-index"
    point_index.mkdir()
    env = os.environ.copy()
    for key in tuple(env):
        if key.startswith("VIP_FVS_"):
            env.pop(key)
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments")))

    async def listed(params):
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                return {tool.name for tool in (await client.list_tools()).tools}

    ordinary = StdioServerParameters(
        command=sys.executable,
        args=["-m", "vip_fvs.mcp_server", "--manifest", str(manifest),
              "--index-root", str(point_index), "--fake-embedder"],
        cwd=repo, env=env,
    )
    assert "search_by_video" not in asyncio.run(asyncio.wait_for(listed(ordinary), timeout=20))

    bootstrap = repo / "tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py"
    injected = StdioServerParameters(
        command=sys.executable,
        args=[str(bootstrap), "--manifest", str(manifest), "--index-root", str(point_index),
              "--config", str(config), "--registry-commitment", fixture["registry_commitment"]],
        cwd=repo, env=env,
    )

    async def search():
        async with stdio_client(injected) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                tools = {tool.name for tool in (await client.list_tools()).tools}
                assert "search_by_video" in tools
                # This startup has no trusted visual evidence configuration.
                assert "inspect_visual_evidence" not in tools
                result = await client.call_tool(
                    "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 5}
                )
                assert not result.is_error
                return json.loads(result.content[0].text)

    payload = asyncio.run(asyncio.wait_for(search(), timeout=20))
    assert payload["status"] == "OK"
    assert payload["hits"]
