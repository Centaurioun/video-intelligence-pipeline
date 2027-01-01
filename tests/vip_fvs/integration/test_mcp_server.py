from __future__ import annotations

import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from vip_fvs.mcp_server import _invoke_handler


def _manifest(source_paths: tuple[Path, ...]):
    from vip_fvs.source_adapter import (
        MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )

    entries = tuple(sorted((
        SourceManifestEntry(
            revision_id=f"revision-{index}", content_id=f"content-{index}",
            source_path=path, source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            selected_stream_index=0, selection_source="synthetic-test",
            inventory_digest=hashlib.sha256(f"inventory-{index}".encode()).hexdigest(),
            policy_decision_ref=f"synthetic-policy-{index}", custody_state="PRESERVED",
            occurrence_id=f"synthetic-occurrence-{index}",
            occurrence_identity_state="VERIFIED",
        )
        for index, path in enumerate(source_paths)
    ), key=lambda entry: (entry.revision_id.encode(), str(entry.source_path).encode())))
    body = _manifest_body(entries, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    digest = hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest()
    manifest = MultiSourceManifest(entries, digest, MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)
    path = source_paths[0].parent / "manifest.json"
    save_multi_source_manifest(manifest, path)
    return manifest, path


def _create_index(tmp_path: Path, *, model_profile_path: Path | None = None) -> tuple[Path, Path]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("ffmpeg unavailable for generated synthetic index")
    sources = (tmp_path / "red.mp4", tmp_path / "blue.mp4")
    for source, color in zip(sources, ("red", "blue")):
        subprocess.run([
            ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
            f"color=c={color}:s=64x48:d=1:r=2", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", str(source),
        ], check=True, capture_output=True)
    manifest, manifest_path = _manifest(sources)
    from vip_fvs.cli import _fake_profile_runtime, _fake_runtime
    from vip_fvs.multi_source_index import index_multi_source_manifest
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    runtime = _fake_profile_runtime(str(model_profile_path)) if model_profile_path else _fake_runtime()
    result = index_multi_source_manifest(
        manifest, index_root=tmp_path / "index",
        engine=PersistentLocalSemanticIndexEngine(), semantic_space=runtime.semantic_space,
        image_embedder=runtime.image_embedder, authorize_source=lambda _entry: True,
    )
    assert len(result.results) == len(sources)
    assert all(row.error is None and row.disposition == "INDEXED" for row in result.results)
    return manifest_path, tmp_path / "index"


def _server_params(
    manifest_path: Path, index_root: Path, repo: Path,
    *, model_profile_path: Path | None = None,
):
    import mcp
    from mcp.client.stdio import StdioServerParameters

    environment = os.environ.copy()
    environment.pop("VIP_FVS_TRUST_CONFIG", None)
    environment.pop("VIP_FVS_ACTIVATION_SLOT", None)
    mcp_site = str(Path(mcp.__file__).resolve().parent.parent)
    environment["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(repo / "src"), str(repo / "experiments"), mcp_site,
                          environment.get("PYTHONPATH", "")) if item
    )
    args = ["-m", "vip_fvs.mcp_server", "--manifest", str(manifest_path),
            "--index-root", str(index_root), "--fake-embedder"]
    if model_profile_path is not None:
        args.extend(("--model-profile-json", str(model_profile_path)))
    return StdioServerParameters(
        command=sys.executable,
        args=args,
        cwd=repo,
        env=environment,
    )


def test_stdio_profile_selection_binds_query_runtime_to_index(tmp_path: Path) -> None:
    from vip_fvs.cli_multi_source import _synthetic_profile
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client

    repo = Path(__file__).resolve().parents[3]
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path, model_profile_path=profile_path)

    async def query_with_profile(
        profile: Path | None, arguments: dict[str, object] | None = None,
        selected_index: Path | None = None,
    ):
        async with stdio_client(_server_params(
            manifest_path, selected_index or index_root, repo, model_profile_path=profile,
        )) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                return _read_json_result(await client.call_tool(
                    "search", arguments or {"query": "red dance", "top_k": 5}
                ))

    default_result = asyncio.run(query_with_profile(None))
    assert default_result["status"] == "ERROR"
    assert default_result["error_code"] == "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"

    compatible_result = asyncio.run(query_with_profile(profile_path))
    assert compatible_result["status"] == "OK"
    assert len(compatible_result["candidates"]) == 2
    for candidate in compatible_result["candidates"]:
        assert candidate["evidence_class"] == "MATCHED"
        assert candidate["occurrence_identity_state"] == "VERIFIED"
        assert candidate["stream_attribution_state"] == "VERIFIED"
        assert candidate["selected_stream_index"] == 0
        assert candidate["source_sample_pts"] == 0
        assert candidate["source_timebase_num"] == 1
        assert type(candidate["source_timebase_den"]) is int
        assert candidate["source_timebase_den"] > 0
    serialized = json.dumps(compatible_result)
    assert str(tmp_path) not in serialized
    assert "source_path" not in serialized and "source_sha256" not in serialized

    async def resolve_and_reject_client_override() -> tuple[
        dict[str, object], dict[str, object], str,
    ]:
        async with stdio_client(_server_params(
            manifest_path, index_root, repo, model_profile_path=profile_path,
        )) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                search = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "top_k": 5}
                ))
                candidate_ref = search["candidates"][0]["candidate_ref"]
                detail = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": candidate_ref}
                ))
                override = await client.call_tool(
                    "search", {"query": "red dance", "model_profile_json": str(profile_path)}
                )
                return detail, _read_json_result(override), candidate_ref

    detail, override, candidate_ref = asyncio.run(resolve_and_reject_client_override())
    assert detail["status"] == "OK"
    assert detail["candidate"]["candidate_ref"] == candidate_ref
    assert (
        override["error_code"] == "MCP_ARGUMENTS_INVALID"
        or "Additional properties are not allowed" in override["error_code"]
    )

    incompatible_profile = tmp_path / "incompatible-profile.json"
    incompatible = _synthetic_profile()
    incompatible.update({
        "profile_id": "vip-v2-siglip2-so400m-384",
        "model_id": "google/siglip2-so400m-patch14-384",
        "image_size": 384,
        "patch_size": 14,
        "embedding_dim": 1152,
        "text_preprocessing_contract": "vip-v2-siglip2-so400m-384:text-synthetic:v1",
    })
    incompatible_profile.write_text(json.dumps(incompatible, sort_keys=True), encoding="utf-8")
    incompatible_result = asyncio.run(query_with_profile(incompatible_profile))
    assert incompatible_result["status"] == "ERROR"
    assert incompatible_result["error_code"] == "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"

    tampered_index = tmp_path / "index-tampered"
    shutil.copytree(index_root, tampered_index)
    binding_path = tampered_index / ".vip_fvs_multi_source_binding.json"
    binding = json.loads(binding_path.read_text(encoding="utf-8"))
    binding["generation_id"] = "0" * 64
    binding_path.write_text(json.dumps(binding, sort_keys=True), encoding="utf-8")
    tampered_result = asyncio.run(query_with_profile(profile_path, selected_index=tampered_index))
    assert tampered_result["status"] == "ERROR"
    assert tampered_result["error_code"] == "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"


def test_stdio_profile_input_validation_is_fail_closed(tmp_path: Path) -> None:
    from vip_fvs.cli_multi_source import _synthetic_profile

    repo = Path(__file__).resolve().parents[3]
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path)
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{not-json", encoding="utf-8")
    symlink = tmp_path / "profile-symlink.json"
    symlink.symlink_to(profile)
    hardlink = tmp_path / "profile-hardlink.json"
    os.link(profile, hardlink)
    non_regular = tmp_path / "profile-fifo"
    os.mkfifo(non_regular)

    bad_paths = (
        tmp_path / "missing.json", malformed, symlink, hardlink, non_regular,
    )
    for path in bad_paths:
        params = _server_params(manifest_path, index_root, repo, model_profile_path=path)
        failed = subprocess.run(
            [params.command, *params.args], cwd=params.cwd, env=params.env,
            input="", capture_output=True, text=True, timeout=15,
        )
        assert failed.returncode == 2
        assert failed.stdout == ""
        assert "MCP_SERVER_STARTUP_FAILED" in failed.stderr
        assert str(path) not in failed.stderr


def _read_json_result(result) -> dict[str, object]:
    text = result.content[0].text
    is_error = getattr(result, "is_error", getattr(result, "isError", False))
    if is_error and not text.lstrip().startswith("{"):
        code = text.rsplit(":", 1)[-1].strip()
        return {"status": "ERROR", "error_code": code, "candidates": []}
    return json.loads(text)


def test_handler_results_keep_status_and_unexpected_errors_are_sanitized() -> None:
    for status in ("NO_MATCH", "UNAVAILABLE"):
        content, is_error = _invoke_handler(lambda **_kwargs: {"status": status, "candidates": []}, {})
        assert is_error is False
        assert json.loads(content[0].text) == {"status": status, "candidates": []}

    def fail(**_kwargs):
        raise RuntimeError("/private/archive/secret.json")

    failed_content, failed_is_error = _invoke_handler(fail, {})
    assert failed_is_error is True
    assert json.loads(failed_content[0].text) == {
        "status": "ERROR", "error_code": "DISCOVERY_FAILED", "candidates": []
    }
    assert "/private" not in failed_content[0].text


def test_stdio_protocol_exposes_only_bounded_discovery_tools(tmp_path: Path) -> None:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client

    repo = Path(__file__).resolve().parents[3]
    manifest_path, index_root = _create_index(tmp_path)

    async def exercise() -> str:
        async with stdio_client(_server_params(manifest_path, index_root, repo)) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                initialized = await client.initialize()
                assert initialized.server_info.name == "vip-fvs"
                assert initialized.capabilities.tools is not None
                tools = await client.list_tools()
                by_name = {tool.name: tool.model_dump(by_alias=True) for tool in tools.tools}
                # The stdio product exposes discovery capabilities only.  Actions
                # owned by the desktop Bridge (preview/playback, saving/reopening,
                # and index management) must not appear as MCP tools.
                assert {"search", "search_intelligence", "similarity", "candidate_detail"}.issubset(set(by_name))
                assert not ({"preview", "play", "save", "reopen", "index", "build_index"} & set(by_name))
                assert all({key: tool["annotations"][key] for key in
                            ("readOnlyHint", "destructiveHint", "openWorldHint")} == {
                    "readOnlyHint": True, "destructiveHint": False, "openWorldHint": False
                } for tool in by_name.values())
                schemas = {name: tool["inputSchema"] for name, tool in by_name.items()}
                expected = {
                    "search": ({"query": "string", "top_k": "integer", "metadata_filter": "object"}, ["query"]),
                    "search_intelligence": ({"query": "string", "top_k": "integer",
                                              "per_query_top_k": "integer", "metadata_filter": "object"}, ["query"]),
                    "similarity": ({"candidate_ref": "string", "mode": "string", "top_k": "integer"},
                                   ["candidate_ref", "mode"]),
                    "candidate_detail": ({"candidate_ref": "string"}, ["candidate_ref"]),
                }
                for name, (properties, required) in expected.items():
                    schema = schemas[name]
                    assert schema["type"] == "object"
                    assert schema["additionalProperties"] is False
                    assert schema["required"] == required
                    assert {key: value["type"] for key, value in schema["properties"].items()} == properties
                    for key in ("top_k", "per_query_top_k"):
                        if key in schema["properties"]:
                            assert schema["properties"][key]["minimum"] == 1
                            assert schema["properties"][key]["maximum"] == 100
                    if "metadata_filter" in schema["properties"]:
                        filter_schema = schema["properties"]["metadata_filter"]
                        assert filter_schema["additionalProperties"] is False
                        assert set(filter_schema["properties"]) == {
                            "codec", "min_width", "max_width", "min_height", "max_height", "stream_index"
                        }
                        assert {key: value["type"] for key, value in
                                filter_schema["properties"].items()} == {
                            "codec": "string", "min_width": "integer", "max_width": "integer",
                            "min_height": "integer", "max_height": "integer", "stream_index": "integer",
                        }
                        for key, value in filter_schema["properties"].items():
                            if key != "codec":
                                assert value["minimum"] == (0 if key == "stream_index" else 1)
                assert schemas["similarity"]["properties"]["mode"]["enum"] == ["MOMENT", "VIDEO"]

                search_result = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "top_k": 5}
                ))
                assert search_result["status"] == "OK"
                assert search_result["candidates"]
                candidate = search_result["candidates"][0]
                candidate_ref = candidate["candidate_ref"]
                serialized = json.dumps(search_result)
                assert str(tmp_path) not in serialized
                assert "source_path" not in serialized and "source_sha256" not in serialized

                no_match = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "metadata_filter": {"codec": "not-a-real-codec"}}
                ))
                assert no_match["status"] == "NO_MATCH"

                detail = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": candidate_ref}
                ))
                assert detail["status"] == "OK"
                assert detail["candidate"]["candidate_ref"] == candidate_ref

                for mode in ("MOMENT", "VIDEO"):
                    similar = _read_json_result(await client.call_tool(
                        "similarity", {"candidate_ref": candidate_ref, "mode": mode, "top_k": 5}
                    ))
                    assert similar["status"] == "OK"
                    assert similar["similarity_mode"] == mode
                    assert similar["candidates"]

                intelligence = _read_json_result(await client.call_tool(
                    "search_intelligence", {"query": "arabesque", "top_k": 5, "per_query_top_k": 5}
                ))
                assert intelligence["status"] == "OK"
                assert intelligence["candidates"]

                # A second query issues fresh opaque refs in the same MCP context.
                # It need not invalidate R1; both the old and new references remain
                # usable while their bindings stay within the active context.
                second_search = _read_json_result(await client.call_tool(
                    "search", {"query": "arabesque", "top_k": 5}
                ))
                assert second_search["status"] == "OK"
                assert second_search["candidates"]
                fresh_ref = second_search["candidates"][0]["candidate_ref"]
                assert fresh_ref != candidate_ref
                old_after_second_search = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": candidate_ref}
                ))
                assert old_after_second_search["status"] == "OK"
                fresh_detail = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": fresh_ref}
                ))
                assert fresh_detail["status"] == "OK"
                assert fresh_detail["candidate"]["candidate_ref"] == fresh_ref

                for tool_name, bad_args in (
                    ("search", {"query": "red", "top_k": True}),
                    ("search", {"query": "red", "unexpected": "value"}),
                    ("search", {"query": "red", "metadata_filter": "not-an-object"}),
                    ("search", {"query": "red", "metadata_filter": {"min_width": True}}),
                    ("search", {"query": "red", "metadata_filter": {"other": 1}}),
                    ("search_intelligence", {"query": "red", "per_query_top_k": 1.5}),
                    ("similarity", {"candidate_ref": candidate_ref, "mode": "moment"}),
                    ("candidate_detail", {"candidate_ref": 17}),
                    ("search", {"query": "red", "runtime": "client-controlled"}),
                    ("search", {"query": "red", "manifest": "client-controlled"}),
                    ("search", {"query": "red", "trust": "client-controlled"}),
                    ("search", {"query": "red", "index_root": "client-controlled"}),
                    ("search", {"query": "red", "expected_attestation_sha256": "client-controlled"}),
                ):
                    invalid = await client.call_tool(tool_name, bad_args)
                    assert invalid.is_error is True
                    assert (
                        "MCP_ARGUMENTS_INVALID" in invalid.content[0].text
                        or "Input validation error" in invalid.content[0].text
                    )
                    assert "client-controlled" not in invalid.content[0].text
                return candidate_ref, fresh_ref

    candidate_ref, fresh_ref = asyncio.run(exercise())

    async def restarted_details() -> tuple[dict[str, object], dict[str, object], str]:
        async with stdio_client(_server_params(manifest_path, index_root, repo)) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                stale = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": candidate_ref}
                ))
                stale_fresh = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": fresh_ref}
                ))
                reacquired = _read_json_result(await client.call_tool(
                    "search", {"query": "arabesque", "top_k": 5}
                ))
                assert reacquired["status"] == "OK" and reacquired["candidates"]
                reacquired_ref = reacquired["candidates"][0]["candidate_ref"]
                detail = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": reacquired_ref}
                ))
                assert detail["status"] == "OK"
                assert detail["candidate"]["candidate_ref"] == reacquired_ref
                return stale, stale_fresh, reacquired_ref

    stale, stale_fresh, reacquired_ref = asyncio.run(restarted_details())
    assert stale["status"] == "ERROR"
    assert stale["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    assert stale_fresh["status"] == "ERROR"
    assert stale_fresh["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"
    assert reacquired_ref != fresh_ref


def test_startup_refusal_and_clean_eof_shutdown(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[3]
    manifest_path, index_root = _create_index(tmp_path)
    params = _server_params(manifest_path, index_root, repo)
    invalid_trust_env = dict(params.env or {})
    invalid_trust_env["VIP_FVS_TRUST_CONFIG"] = str(tmp_path / "missing-trust.json")
    refused = subprocess.run(
        [params.command, *params.args], cwd=params.cwd, env=invalid_trust_env,
        input="", capture_output=True, text=True, timeout=15,
    )
    assert refused.returncode == 2
    assert refused.stdout == ""
    assert "MCP_SERVER_STARTUP_FAILED" in refused.stderr

    closed = subprocess.run(
        [params.command, *params.args], cwd=params.cwd, env=params.env,
        input="", capture_output=True, text=True, timeout=15,
    )
    assert closed.returncode == 0
    assert closed.stdout == ""

    empty_index = tmp_path / "empty-index"
    empty_index.mkdir()
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client

    async def unavailable_search() -> dict[str, object]:
        async with stdio_client(_server_params(manifest_path, empty_index, repo)) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                return _read_json_result(await client.call_tool("search", {"query": "red dance"}))

    unavailable = asyncio.run(unavailable_search())
    assert unavailable["status"] == "UNAVAILABLE"


def test_e11_cli_help_inventory_no_hidden_build_and_readme_startup(tmp_path: Path) -> None:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client
    from vip_fvs.cli_multi_source import _synthetic_profile

    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env.pop("VIP_FVS_TRUST_CONFIG", None)
    env.pop("VIP_FVS_ACTIVATION_SLOT", None)
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(repo / "src"), str(repo / "experiments"), env.get("PYTHONPATH", "")) if item
    )

    help_proc = subprocess.run(
        [sys.executable, "-m", "vip_fvs.mcp_server", "--help"],
        cwd=repo, env=env, capture_output=True, text=True, timeout=15,
    )
    assert help_proc.returncode == 0
    for flag in (
        "--manifest", "--index-root", "--fake-embedder",
        "--model-profile-json", "--source-manifest-json",
        "--attribute-verified-occurrences",
    ):
        assert flag in help_proc.stdout

    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path, model_profile_path=profile_path)

    def _snapshot_tree(root: Path) -> dict[str, str]:
        return {
            str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*"))
            if p.is_file() and not p.name.endswith((".sqlite-shm", ".sqlite-wal"))
        }

    before_index = _snapshot_tree(index_root)
    before_manifest = hashlib.sha256(manifest_path.read_bytes()).hexdigest()

    # Exact README synthetic command shape: includes --fake-embedder + --model-profile-json
    params = _server_params(manifest_path, index_root, repo, model_profile_path=profile_path)

    async def exercise_session() -> tuple[set[str], dict[str, object]]:
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                listed = await client.list_tools()
                names = {tool.name for tool in listed.tools}
                res = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "top_k": 2},
                ))
                return names, res

    tool_names, first_search = asyncio.run(exercise_session())
    # Unconfigured optional routes (search_hybrid, search_video, Bridge-only ops) must not appear.
    assert tool_names == {"search", "search_intelligence", "similarity", "candidate_detail"}
    assert "search_hybrid" not in tool_names
    assert not (
        {"preview", "play", "save", "reopen", "index", "build_index",
         "source_playback", "cached_preview", "collection_create", "library",
         "index_manager", "media_catalog"} & tool_names
    )
    assert first_search["status"] == "OK"
    assert all(
        cand["source_availability"] == "UNKNOWN"
        and cand["source_availability_evidence"] == "NOT_OBSERVED"
        and cand["interval_availability"] == "UNAVAILABLE"
        for cand in first_search["candidates"]
    )
    # Restart succeeds cleanly and mutates zero index/manifest bytes (no hidden build).
    restarted_names, restarted_search = asyncio.run(exercise_session())
    assert restarted_names == tool_names
    assert restarted_search["status"] == "OK"
    assert _snapshot_tree(index_root) == before_index
    for wal_file in index_root.rglob("*.sqlite-wal"):
        assert wal_file.stat().st_size == 0
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == before_manifest


def test_stdio_video_history_is_committed_only_in_the_searching_session(tmp_path: Path) -> None:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client

    from tests.vip_fvs.integration.test_desktop_shared_retrieval import _build_desktop_fixtures
    from tests.vip_fvs.integration.test_mcp_video_reference_stdio import _write_stdio_visual_config

    fixtures = _build_desktop_fixtures(tmp_path)
    visual_config = _write_stdio_visual_config(tmp_path, {
        "index_root": fixtures["video_root"],
        "identity": fixtures["video_identity"],
        "admission_digest": fixtures["video_trust"].admission_receipt_sha256,
    })
    repo = Path(__file__).resolve().parents[3]
    params = _server_params(fixtures["manifest_path"], fixtures["index_root"], repo)
    params.env = {k: v for k, v in params.env.items() if not k.startswith("VIP_FVS_")}
    params.args.extend(("--video-config-json", str(fixtures["video_cfg_path"]),
                        "--visual-rag-config-json", str(visual_config)))

    async def inspect(client, candidate):
        result = await client.call_tool("inspect_visual_evidence", {
            "candidates": [candidate], "include_images": False,
        })
        assert not result.is_error and len(result.content) == 1
        return json.loads(result.content[0].text)["items"][0]["retrieval_evidence"]

    async def exercise():
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = {tool.name for tool in (await client.list_tools()).tools}
            assert {"search_video", "inspect_visual_evidence"} <= tools
            query = "a dancer turns"
            result = await client.call_tool("search_video", {"query": query, "top_k": 1})
            assert not result.is_error
            (hit,) = json.loads(result.content[0].text)["hits"]
            candidate = {
                "candidate_type": "VIDEO_WINDOW", "coordinate_domain": "SYNTHETIC_PTS",
                "selected_stream_index": hit["stream_index"],
                "occurrence_id": hit["occurrence_bindings"][0]["occurrence_id"],
                **{key: hit[key] for key in (
                    "generation_id", "revision_id", "video_space_id", "profile_fingerprint",
                    "window_fingerprint", "source_sha256", "start_pts", "end_pts_exclusive",
                    "timebase_num", "timebase_den",
                )},
            }
            evidence = await inspect(client, candidate)
            assert evidence["retrieval_history_status"] == "AVAILABLE"
            assert evidence["evidence_class"] == "MATCHED"
            assert evidence["query_modality"] == "TEXT_VIDEO"
            assert evidence["original_query"] == query
            assert evidence["rank"] == hit["rank"] == 1

            async with stdio_client(params) as peer_streams, ClientSession(*peer_streams) as peer:
                await peer.initialize()
                other = await inspect(peer, candidate)
                assert other["retrieval_history_status"] == "NOT_OBSERVED"
                assert other["original_query"] is None and other["evidence_class"] is None

            refused = await client.call_tool("inspect_visual_evidence", {
                "candidates": [dict(candidate, generation_id="f" * 64)], "include_images": False,
            })
            assert refused.is_error
            assert json.loads(refused.content[0].text)["error_code"] == "CANDIDATE_IDENTITY_UNVERIFIED"
            assert await inspect(client, candidate) == evidence

    asyncio.run(asyncio.wait_for(exercise(), timeout=30))
