from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import zlib

import pytest



_SYNTHETIC_PNG_SHA256 = "26660bd8ce9f697a4f5674cc5fa5577dd3bfc0ad6501572c745b172191f3a063"


def _synthetic_png() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack("!I", len(data)) + body + struct.pack("!I", zlib.crc32(body) & 0xffffffff)
    signature = b"\x89PNG\r\n\x1a\n"
    header = struct.pack("!2I5B", 8, 8, 8, 2, 0, 0, 0)
    pixels = b"".join(b"\x00" + bytes((11, 22, 33)) * 8 for _ in range(8))
    return signature + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


def _write_stdio_visual_config(tmp_path: Path, fixture: dict) -> Path:
    from vip_fvs.visual_rag_contracts import build_signed_binding_manifest_payload
    identity = fixture["identity"]
    expected = identity.expected_coverage[0]
    image = _synthetic_png()
    assert hashlib.sha256(image).hexdigest() == _SYNTHETIC_PNG_SHA256
    artifact_root = tmp_path / "visual-artifacts"
    artifact_root.mkdir()
    (artifact_root / "frame.png").write_bytes(image)
    occurrence = expected["occurrence_bindings"][0]
    revision = occurrence["source_revision_id"]
    body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": identity.video_generation_id,
        "source_revision_id": revision,
        "source_sha256": expected["source_sha256"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [{
            "binding_id": "stdio-synthetic-frame", "source_revision_id": revision,
            "source_sha256": expected["source_sha256"], "stream_index": expected["stream_index"],
            "sample_pts": expected["start_pts"], "timebase_num": expected["timebase_num"],
            "timebase_den": expected["timebase_den"], "coordinate_domain": "SYNTHETIC_PTS",
            "artifact_sha256": _SYNTHETIC_PNG_SHA256, "relative_path": "frame.png",
            "mime_type": "image/png", "width": 8, "height": 8,
            "configuration_digest": "e" * 64,
        }],
    }
    manifest, digest = build_signed_binding_manifest_payload(body)
    manifest_path = tmp_path / "visual-bindings.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    cfg = {
        "disclosure": {"scope": "SYNTHETIC_LOCAL_TEST_CLIENT", "authorized_synthetic_only": True,
                       "authorized_generation_ids": [identity.video_generation_id],
                       "authorized_artifact_root": str(artifact_root)},
        "artifact_root": str(artifact_root),
        "binding_manifests": [{"path": str(manifest_path), "expected_sha256": digest,
                               "allowed_root": str(tmp_path)}],
        "video_index": {"index_root": str(fixture["index_root"]),
                        "generation_id": identity.video_generation_id,
                        "revision_id": identity.video_revision_id,
                        "admission_receipt_sha256": fixture["admission_digest"],
                        "expected_mode": "SYNTHETIC"},
        "trusted_coordinate_domain": "SYNTHETIC_PTS",
    }
    config_path = tmp_path / "visual-config.json"
    config_path.write_text(json.dumps(cfg), encoding="utf-8")
    return config_path


def _assert_ordinary_startup(ordinary, tmp_path, config, commitment):
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    env = ordinary.env
    async def listed(params):
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                return {tool.name for tool in (await client.list_tools()).tools}

    # A configured path without its independent registry commitment must not
    # be opened. Use a nonexistent path so any accidental read fails startup.
    partial_authority_env = dict(env)
    partial_authority_env["VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON"] = str(
        tmp_path / "must-not-open-without-commitment.json"
    )
    ordinary = StdioServerParameters(
        command=ordinary.command, args=ordinary.args, cwd=ordinary.cwd,
        env=partial_authority_env,
    )
    ordinary_tools = asyncio.run(asyncio.wait_for(listed(ordinary), timeout=20))
    assert "search_by_video" not in ordinary_tools
    assert "inspect_visual_evidence" not in ordinary_tools

    # Ordinary startup with both trusted inputs must serve through the product
    # MCP entry point and retain the reference query's own attribution.
    configured_env = dict(env)
    configured_env["VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON"] = str(config)
    configured_env["VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256"] = commitment
    configured = StdioServerParameters(
        command=ordinary.command, args=ordinary.args, cwd=ordinary.cwd,
        env=configured_env,
    )

    async def ordinary_search():
        async with stdio_client(configured) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                tools = {tool.name for tool in (await client.list_tools()).tools}
                assert "search_by_video" in tools
                result = await client.call_tool(
                    "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 5}
                )
                assert not result.is_error
                return json.loads(result.content[0].text)

    ordinary_payload = asyncio.run(asyncio.wait_for(ordinary_search(), timeout=20))
    assert ordinary_payload["status"] == "OK"
    assert ordinary_payload["hits"]
    assert ordinary_payload["query_provenance"]["query_modality"] == "VIDEO_REFERENCE"
    assert ordinary_payload["query_provenance"]["reference_id"] == "p3-video-reference-9"

    mismatch_env = dict(configured_env)
    mismatch_env["VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256"] = "0" * 64
    refused = subprocess.run(
        [ordinary.command, *ordinary.args], cwd=ordinary.cwd, env=mismatch_env,
        input="", capture_output=True, text=True, timeout=20,
    )
    assert refused.returncode == 2
    assert refused.stdout == ""
    assert refused.stderr == "MCP_SERVER_STARTUP_FAILED\n"
    return mismatch_env


async def _assert_metadata_only(injected, env, denied_config, candidate):
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    args = [*injected.args[:-1], str(denied_config)]
    denied_params = StdioServerParameters(command=injected.command, args=args, cwd=injected.cwd, env=env)
    async with stdio_client(denied_params) as (denied_read, denied_write):
        async with ClientSession(denied_read, denied_write) as denied_client:
            await denied_client.initialize()
            denied = await denied_client.call_tool("inspect_visual_evidence", {
                "candidates": [candidate], "include_images": True,
            })
            assert not denied.is_error
            denied_bundle = json.loads(denied.content[0].text)
            assert "DISCLOSURE_NOT_AUTHORIZED" in denied_bundle["items"][0]["grounding_constraints"]["abstention_reasons"]
            assert not any(getattr(item, "type", None) == "image" for item in denied.content)


async def _search_with_evidence(injected, env, tmp_path, visual_config):
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    async with stdio_client(injected) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            await client.initialize()
            tools = {tool.name for tool in (await client.list_tools()).tools}
            assert "search_by_video" in tools
            assert "inspect_visual_evidence" in tools
            result = await client.call_tool(
                "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 5}
            )
            assert not result.is_error
            payload = json.loads(result.content[0].text)
            hit = payload["hits"][0]
            candidate = {
                "candidate_type": "VIDEO_WINDOW", "generation_id": hit["generation_id"],
                "revision_id": hit["revision_id"], "video_space_id": hit["video_space_id"],
                "profile_fingerprint": hit["profile_fingerprint"],
                "window_fingerprint": hit["window_fingerprint"], "source_sha256": hit["source_sha256"],
                "occurrence_id": hit["occurrence_bindings"][0]["occurrence_id"],
                "selected_stream_index": hit["stream_index"], "coordinate_domain": "SYNTHETIC_PTS",
                "start_pts": hit["start_pts"], "end_pts_exclusive": hit["end_pts_exclusive"],
                "timebase_num": hit["timebase_num"], "timebase_den": hit["timebase_den"],
            }
            inspected = await client.call_tool("inspect_visual_evidence", {
                "candidates": [candidate], "include_images": True,
            })
            assert not inspected.is_error
            images = [item for item in inspected.content if getattr(item, "type", None) == "image"]
            assert len(images) == 1
            returned = images[0].data
            raw = base64.b64decode(returned) if isinstance(returned, str) else returned
            assert hashlib.sha256(raw).hexdigest() == _SYNTHETIC_PNG_SHA256

            metadata = await client.call_tool("inspect_visual_evidence", {
                "candidates": [candidate], "include_images": False,
            })
            assert not metadata.is_error
            metadata_bundle = json.loads(metadata.content[0].text)
            assert metadata_bundle["items"][0]["visual_artifacts"][0]["availability"] == "METADATA_ONLY"
            assert not any(getattr(item, "type", None) == "image" for item in metadata.content)

            mismatched = dict(candidate, generation_id="f" * 64)
            refused = await client.call_tool("inspect_visual_evidence", {
                "candidates": [mismatched], "include_images": True,
            })
            assert refused.is_error
            assert json.loads(refused.content[0].text)["error_code"] == "CANDIDATE_IDENTITY_UNVERIFIED"

            # Artifact bytes changed after the trusted manifest was frozen.
            (tmp_path / "visual-artifacts" / "frame.png").write_bytes(b"tampered synthetic image")
            bad_artifact = await client.call_tool("inspect_visual_evidence", {
                "candidates": [candidate], "include_images": True,
            })
            assert bad_artifact.is_error
            assert json.loads(bad_artifact.content[0].text)["error_code"] == "VISUAL_EVIDENCE_DIGEST_MISMATCH"

            denied_doc = json.loads(visual_config.read_text(encoding="utf-8"))
            denied_doc["disclosure"] = {
                "scope": "METADATA_ONLY", "authorized_synthetic_only": False,
            }
            denied_config = tmp_path / "metadata-only-config.json"
            denied_config.write_text(json.dumps(denied_doc), encoding="utf-8")
            await _assert_metadata_only(injected, env, denied_config, candidate)
            return payload


def test_ordinary_startup_is_disabled_and_injected_stdio_searches(tmp_path: Path):
    from mcp.client.stdio import StdioServerParameters
    from tests.vip_fvs.integration.test_mcp_server import _manifest
    from tests.vip_fvs.integration.test_video_reference_compatibility import _write_serving_config
    from tests.vip_fvs.integration.test_video_reference_retrieval import _make_reference_fixture

    repo = Path(__file__).resolve().parents[3]
    fixture = _make_reference_fixture(tmp_path)
    config = _write_serving_config(fixture, tmp_path / "serving.json")
    visual_config = _write_stdio_visual_config(tmp_path, fixture)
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

    ordinary = StdioServerParameters(
        command=sys.executable,
        args=["-m", "vip_fvs.mcp_server", "--manifest", str(manifest),
              "--index-root", str(point_index), "--fake-embedder"],
        cwd=repo, env=env,
    )
    mismatch_env = _assert_ordinary_startup(ordinary, tmp_path, config, fixture["registry_commitment"])
    bootstrap = repo / "tests/vip_fvs/integration/mcp_video_reference_stdio_bootstrap.py"
    injected = StdioServerParameters(
        command=sys.executable,
        args=[str(bootstrap), "--manifest", str(manifest), "--index-root", str(point_index),
              "--config", str(config), "--registry-commitment", fixture["registry_commitment"],
              "--visual-rag-config", str(visual_config)],
        # Explicit injection must win even when ambient configuration is
        # incompatible; it must not be replaced by the environment loader.
        cwd=repo, env=mismatch_env,
    )
    search = _search_with_evidence(injected, env, tmp_path, visual_config)
    payload = asyncio.run(asyncio.wait_for(search, timeout=20))
    assert payload["status"] == "OK"
    assert payload["hits"]


def test_real_eg2_startup_does_not_load_synthetic_video_reference_context(
    tmp_path: Path, monkeypatch,
) -> None:
    from argparse import Namespace
    from types import SimpleNamespace

    from vip_fvs import cli, mcp_server, trusted_discovery_context

    from tests.vip_fvs.integration.test_mcp_server import _manifest

    source = tmp_path / "source.bin"
    source.write_bytes(b"synthetic manifest source")
    _record, manifest = _manifest((source,))
    index_root = tmp_path / "index"
    index_root.mkdir()
    monkeypatch.setenv("VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON", str(tmp_path / "invalid.json"))
    monkeypatch.setenv("VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256", "0" * 64)

    real_config = object()
    runtime = SimpleNamespace(semantic_space=object())
    bundle = SimpleNamespace(
        point_local_runtime=lambda: runtime,
        point_runtime=object(),
        video_runtime=object(),
    )
    monkeypatch.setattr(
        trusted_discovery_context, "validate_real_eg2_startup_flags",
        lambda **_kwargs: real_config,
    )
    monkeypatch.setattr(
        trusted_discovery_context, "resolve_process_local_real_eg2_bundle",
        lambda _config: bundle,
    )
    captured = {}

    def build_handlers(**kwargs):
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(mcp_server, "build_product_handlers", build_handlers)

    def forbidden_loader():
        pytest.fail("real EG2 startup attempted synthetic VIDEO_REFERENCE loading")

    monkeypatch.setattr(cli, "_load_cli_video_reference_context", forbidden_loader)
    args = Namespace(
        manifest=str(manifest), index_root=str(index_root), model_profile_json=None,
        source_manifest_json=(), fake_embedder=False, real_eg2_model_root="validated-model-root",
        real_eg2_receipt_json="validated-receipt.json", expected_real_eg2_receipt_sha256="a" * 64,
        video_config_json=None, expected_attestation_sha256=None,
        attribute_verified_occurrences=False, hybrid_config_json=None,
        visual_rag_config_json=None, image_reference_config_json=None,
    )

    mcp_server._build_server(args)
    assert captured["video_reference_context"] is None
