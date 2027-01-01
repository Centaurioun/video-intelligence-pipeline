"""Hardening tests for MCP config/argument validation and personal library registry."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sqlite3
from unittest.mock import patch

import pytest

from vip_fvs.mcp_server import _build_server, _valid_arguments
from vip_fvs.personal_library_registry import PersonalLibraryRegistry, RegistryError


class TestMcpArgumentBounds:
    def test_query_within_1024_utf8_bytes_allowed(self) -> None:
        assert _valid_arguments("search", {"query": "a" * 1024}) is True
        # 512 2-byte UTF-8 characters == 1024 bytes
        assert _valid_arguments("search", {"query": "é" * 512}) is True

    def test_oversized_query_rejected(self) -> None:
        assert _valid_arguments("search", {"query": "a" * 1025}) is False
        # 513 2-byte UTF-8 characters == 1026 bytes (> 1024)
        assert _valid_arguments("search", {"query": "é" * 513}) is False

    @pytest.mark.parametrize(
        "tool_name,key,extra",
        [
            ("library_status", "library_id", {}),
            ("library_search", "library_id", {"query": "ok", "top_k": 5}),
            ("candidate_detail", "candidate_ref", {}),
            ("similarity", "candidate_ref", {"mode": "MOMENT"}),
            ("search_by_image", "reference_id", {}),
            ("search_by_video", "reference_id", {}),
        ],
    )
    def test_oversized_id_rejected(self, tool_name: str, key: str, extra: dict) -> None:
        assert _valid_arguments(tool_name, {key: "x" * 256, **extra}) is True
        assert _valid_arguments(tool_name, {key: "x" * 257, **extra}) is False


class TestMcpConfigNofollow:
    @pytest.mark.parametrize(
        "attr_name",
        [
            "video_config_json",
            "hybrid_config_json",
            "visual_rag_config_json",
            "image_reference_config_json",
        ],
    )
    def test_symlinked_config_file_rejected(self, tmp_path: Path, attr_name: str) -> None:
        manifest = tmp_path / "manifest.json"
        manifest.write_text("{}", encoding="utf-8")
        index_root = tmp_path / "index"
        index_root.mkdir()
        target = tmp_path / "real_config.json"
        target.write_text("{}", encoding="utf-8")
        link = tmp_path / "link_config.json"
        link.symlink_to(target)

        ns_kwargs = {
            "manifest": str(manifest),
            "index_root": str(index_root),
            "fake_embedder": True,
            "model_profile_json": None,
            "source_manifest_json": [],
            "video_config_json": None,
            "hybrid_config_json": None,
            "visual_rag_config_json": None,
            "image_reference_config_json": None,
        }
        ns_kwargs[attr_name] = str(link)
        args = argparse.Namespace(**ns_kwargs)

        with patch("vip_fvs.cli._product_runtime") as mock_runtime:
            mock_runtime.return_value = (object(), None)
            with pytest.raises(ValueError):
                _build_server(args)


class TestPersonalLibraryRegistryHardening:
    def test_symlinked_registry_db_rejected(self, tmp_path: Path) -> None:
        real_db = tmp_path / "real.sqlite"
        conn = sqlite3.connect(real_db)
        conn.close()
        os.chmod(real_db, 0o600)
        link_db = tmp_path / "link.sqlite"
        link_db.symlink_to(real_db)

        with pytest.raises(RegistryError):
            PersonalLibraryRegistry(link_db)

    def test_world_readable_registry_db_rejected(self, tmp_path: Path) -> None:
        db_path = tmp_path / "open.sqlite"
        conn = sqlite3.connect(db_path)
        conn.close()
        os.chmod(db_path, 0o644)

        with pytest.raises(RegistryError):
            PersonalLibraryRegistry(db_path)

    def test_private_regular_registry_db_allowed(self, tmp_path: Path) -> None:
        db_path = tmp_path / "private.sqlite"
        reg = PersonalLibraryRegistry(db_path)
        try:
            assert db_path.exists()
        finally:
            reg.close()


class TestE11McpStdioStartupAndDispatch:
    def test_stdio_client_connects_lists_readonly_tools_and_exits_cleanly_on_eof(
        self, tmp_path: Path,
    ) -> None:
        import asyncio
        import json
        import sys
        from mcp.client.session import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client

        repo = Path(__file__).resolve().parents[3]
        script = (
            "import asyncio\n"
            "from vip_fvs.mcp_server import _make_server, _serve\n"
            "handlers = {\n"
            "    'library_list': lambda: {'status': 'OK', 'libraries': [{'library_id': 'lib_1', 'name': 'synth'}]},\n"
            "    'library_status': lambda library_id: {'status': 'OK', 'library_id': library_id, 'state': 'IDLE'},\n"
            "    'library_search': lambda library_id, query, top_k=10: {\n"
            "        'status': 'OK', 'library_id': library_id, 'query': query, 'top_k': top_k, 'hits': [],\n"
            "    },\n"
            "    'search_by_video': lambda reference_id, top_k=5: {'status': 'OK', 'hits': []},\n"
            "}\n"
            "asyncio.run(_serve(_make_server(handlers, session_transport='single_peer_stdio')))\n"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            p for p in (str(repo / "src"), str(repo / "experiments"), env.get("PYTHONPATH", "")) if p
        )
        params = StdioServerParameters(
            command=sys.executable,
            args=["-c", script],
            cwd=tmp_path,
            env=env,
        )

        async def exercise():
            async with stdio_client(params) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as client:
                    init = await client.initialize()
                    assert init.server_info.name == "vip-fvs"
                    tools = (await client.list_tools()).tools
                    by_name = {t.name: t for t in tools}
                    assert set(by_name) == {
                        "library_list",
                        "library_status",
                        "library_search",
                        "search_by_video",
                    }
                    for t in tools:
                        ann = t.annotations.model_dump(by_alias=True)
                        assert ann["readOnlyHint"] is True
                        assert ann["destructiveHint"] is False
                        assert ann["openWorldHint"] is False
                        assert t.inputSchema["additionalProperties"] is False
                    res = await client.call_tool("library_list", {})
                    assert res.is_error is False
                    assert json.loads(res.content[0].text) == {
                        "status": "OK",
                        "libraries": [{"library_id": "lib_1", "name": "synth"}],
                    }

        asyncio.run(asyncio.wait_for(exercise(), timeout=15))

    def test_search_by_video_disabled_without_single_peer_stdio_transport(self) -> None:
        import anyio
        import json
        from mcp.client.session import ClientSession
        from mcp.shared.message import SessionMessage
        from vip_fvs.mcp_server import _make_server

        server = _make_server({"search_by_video": lambda reference_id, top_k=5: {"status": "OK"}})

        async def run():
            c2s_send, c2s_recv = anyio.create_memory_object_stream[SessionMessage](0)
            s2c_send, s2c_recv = anyio.create_memory_object_stream[SessionMessage](0)
            async with anyio.create_task_group() as tg:
                tg.start_soon(server.run, c2s_recv, s2c_send, server.create_initialization_options())
                async with ClientSession(s2c_recv, c2s_send) as client:
                    await client.initialize()
                    listed = await client.list_tools()
                    assert listed.tools == []
                    res = await client.call_tool("search_by_video", {"reference_id": "ref-1"})
                    assert res.is_error is True
                    assert json.loads(res.content[0].text) == {
                        "status": "ERROR",
                        "error_code": "MCP_TOOL_UNKNOWN",
                    }
                await c2s_send.aclose()
                await s2c_recv.aclose()
                tg.cancel_scope.cancel()

        anyio.run(run)

    def test_cli_entrypoint_refuses_missing_manifest_fail_closed(self, tmp_path: Path) -> None:
        import subprocess
        import sys

        repo = Path(__file__).resolve().parents[3]
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            p for p in (str(repo / "src"), str(repo / "experiments"), env.get("PYTHONPATH", "")) if p
        )
        missing_manifest = tmp_path / "missing-manifest.json"
        index_root = tmp_path / "index"
        index_root.mkdir()
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "vip_fvs.mcp_server",
                "--manifest",
                str(missing_manifest),
                "--index-root",
                str(index_root),
                "--fake-embedder",
            ],
            cwd=repo,
            env=env,
            input="",
            capture_output=True,
            text=True,
            timeout=15,
        )
        assert proc.returncode == 2
        assert proc.stdout == ""
        assert proc.stderr == "MCP_SERVER_STARTUP_FAILED\n"
        assert str(tmp_path) not in proc.stderr


class TestE12McpParityAndRefusalContracts:
    @staticmethod
    def _call_tool(server, name: str, arguments: dict[str, object]):
        import anyio
        from mcp.client.session import ClientSession
        from mcp.shared.message import SessionMessage

        async def _run():
            c2s_send, c2s_recv = anyio.create_memory_object_stream[SessionMessage](0)
            s2c_send, s2c_recv = anyio.create_memory_object_stream[SessionMessage](0)
            async with anyio.create_task_group() as tg:
                tg.start_soon(server.run, c2s_recv, s2c_send, server.create_initialization_options())
                async with ClientSession(s2c_recv, c2s_send) as client:
                    await client.initialize()
                    res = await client.call_tool(name, arguments)
                await c2s_send.aclose()
                await s2c_recv.aclose()
                tg.cancel_scope.cancel()
            return res

        return anyio.run(_run)

    def test_stale_handle_incompatible_reference_and_unauthorized_library_refusals(self) -> None:
        import json
        from types import SimpleNamespace
        from vip_fvs.mcp_server import _make_server
        from vip_fvs.mcp_tools import build_candidate_detail_tool, build_search_by_image_tool
        from vip_fvs.query_modality import QueryModality

        # 1) Stale candidate handle -> DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED / CONTEXT_CHANGED
        with patch(
            "vip_fvs.mcp_tools._resolve_candidate_reference",
            side_effect=ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
        ):
            stale_detail = build_candidate_detail_tool(object())("stale-cand-ref")
        assert stale_detail == {
            "status": "ERROR",
            "error_code": "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
            "candidate": None,
        }

        with patch(
            "vip_fvs.mcp_tools._resolve_candidate_reference",
            side_effect=ValueError("DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION"),
        ):
            changed_detail = build_candidate_detail_tool(object())("stale-cand-ref")
        assert changed_detail == {
            "status": "ERROR",
            "error_code": "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
            "candidate": None,
        }

        # 2) Incompatible / missing / disabled image reference over MCP server
        class _FailingEngine:
            def __init__(self, exc: Exception) -> None:
                self._exc = exc

            def query_image_reference(self, *_a, **_kw):
                raise self._exc

        img_entry = SimpleNamespace(
            reference_id="ref-img",
            modality=QueryModality.IMAGE_REFERENCE,
            provenance_ref="prov-1",
            source_revision_id="rev-1",
        )
        vid_entry = SimpleNamespace(modality=QueryModality.VIDEO_REFERENCE)
        base_ctx = dict(
            enabled=True,
            registry=SimpleNamespace(entries={"ref-img": img_entry, "ref-vid": vid_entry}),
            startup_context=SimpleNamespace(allow_image_reference=True, expected_profile_fingerprint="a" * 64),
            index_root="/tmp/idx",
            generation_spec=object(),
            runtime=object(),
            expected_attestation_sha256="b" * 64,
            metadata_snapshot=object(),
            expected_metadata_snapshot_sha256="c" * 64,
            expected_metadata_scope=object(),
            expected_manifest_digest="d" * 64,
        )
        for exc, ref_id, expected_code in (
            (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-missing", "REFERENCE_UNKNOWN_OR_EXPIRED"),
            (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-vid", "REFERENCE_MODALITY_MISMATCH"),
            (ValueError("REFERENCE_NOT_ACTIVE"), "ref-img", "REFERENCE_NOT_ACTIVE"),
            (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-img", "REFERENCE_DIGEST_MISMATCH"),
            (ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH"), "ref-img", "REFERENCE_ADMISSION_FAILED"),
        ):
            tool = build_search_by_image_tool(SimpleNamespace(engine=_FailingEngine(exc), **base_ctx))
            res = self._call_tool(_make_server({"search_by_image": tool}), "search_by_image", {"reference_id": ref_id})
            assert res.is_error is True
            assert json.loads(res.content[0].text) == {"status": "ERROR", "error_code": expected_code}

        disabled_res = self._call_tool(
            _make_server({"search_by_image": build_search_by_image_tool(SimpleNamespace(enabled=False))}),
            "search_by_image",
            {"reference_id": "ref-img"},
        )
        assert disabled_res.is_error is True
        assert json.loads(disabled_res.content[0].text) == {
            "status": "ERROR",
            "error_code": "IMAGE_REFERENCE_DISABLED",
        }

        # 3) Unauthorized / missing / corrupt library over MCP server (works without personal_delivery)
        def deny_scope(**_kw):
            raise ValueError("LIBRARY_SCOPE_DENIED")

        def not_found(**_kw):
            raise KeyError("LIBRARY_NOT_FOUND")

        def stale_v1_gen(**_kw):
            raise ValueError("GENERATION_RECORD_INCOMPATIBLE_V1: /private/secret/gen")

        srv = _make_server({
            "library_status": deny_scope,
            "library_search": stale_v1_gen,
            "search": deny_scope,
        })
        denied_status = self._call_tool(srv, "library_status", {"library_id": "lib_1"})
        assert denied_status.is_error is True
        assert json.loads(denied_status.content[0].text) == {
            "status": "ERROR",
            "error_code": "LIBRARY_SCOPE_DENIED",
        }
        # LIBRARY_SCOPE_DENIED must NOT leak as governed code on non-library tools
        denied_search = self._call_tool(srv, "search", {"query": "arabesque"})
        assert denied_search.is_error is True
        assert json.loads(denied_search.content[0].text) == {
            "status": "ERROR",
            "error_code": "DISCOVERY_FAILED",
            "candidates": [],
        }
        # Corrupt/v1 generation fails closed cleanly without leaking paths
        stale_search = self._call_tool(srv, "library_search", {"library_id": "lib_1", "query": "arabesque"})
        assert stale_search.is_error is True
        assert json.loads(stale_search.content[0].text) == {
            "status": "ERROR",
            "error_code": "DISCOVERY_FAILED",
            "hits": [],
        }
        assert "/private/secret" not in stale_search.content[0].text

        missing_srv = _make_server({"library_status": not_found})
        missing_res = self._call_tool(missing_srv, "library_status", {"library_id": "lib_missing"})
        assert missing_res.is_error is True
        assert json.loads(missing_res.content[0].text) == {
            "status": "ERROR",
            "error_code": "LIBRARY_NOT_FOUND",
        }

    def test_evidence_classes_not_observed_separation_and_integer_pts_parity(self) -> None:
        from types import SimpleNamespace
        from vip_fvs.mcp_tools import _project_candidate, build_search_tool

        def make_cand(**overrides):
            base = dict(
                candidate_ref="cand-1",
                generation_ref="gen-1",
                semantic_space_ref="space-1",
                source_revision_ref="rev-1",
                source_occurrence_ref="occ-1",
                query="arabesque",
                rank=1,
                score=0.9,
                candidate_type="INTERVAL",
                interval_availability="AVAILABLE",
                interval_start_pts=-1001,
                interval_end_pts_exclusive=2002,
                interval_timebase_num=1001,
                interval_timebase_den=30000,
                interval_provenance="EDITORIAL_BOUNDARY",
                evidence_class="MATCHED",
                binding_eligible=True,
                source_sample_pts=-1001,
                source_timebase_num=1001,
                source_timebase_den=30000,
                selected_stream_index=0,
                stream_attribution_state="VERIFIED",
                occurrence_identity_state="VERIFIED",
                source_availability=None,
                preview_availability="NOT_OBSERVED",
            )
            base.update(overrides)
            return SimpleNamespace(**base)

        for cls in ("MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"):
            proj = _project_candidate(make_cand(evidence_class=cls))
            assert proj["evidence_class"] == cls
            assert proj["source_availability"] == "UNKNOWN"
            assert proj["source_availability_evidence"] == "NOT_OBSERVED"
            assert proj["preview_availability"] == "NOT_OBSERVED"
            assert type(proj["source_sample_pts"]) is int and proj["source_sample_pts"] == -1001
            assert type(proj["interval_start_pts"]) is int and proj["interval_start_pts"] == -1001
            assert type(proj["interval_end_pts_exclusive"]) is int and proj["interval_end_pts_exclusive"] == 2002
            assert type(proj["source_timebase_num"]) is int and proj["source_timebase_num"] == 1001
            assert type(proj["source_timebase_den"]) is int and proj["source_timebase_den"] == 30000

        for bad_kwargs in (
            {"evidence_class": "NOT_OBSERVED"},
            {"evidence_class": "GUESSED"},
            {"source_sample_pts": 1.5},
            {"source_sample_pts": True},
            {"source_timebase_num": 0},
            {"source_timebase_den": -1},
            {"interval_timebase_den": 29.97},
            {"selected_stream_index": True},
            {"selected_stream_index": -1},
        ):
            out = build_search_tool(
                object(),
                discover_candidates=lambda *_a, _kw=bad_kwargs, **_k: SimpleNamespace(
                    status="OK",
                    index_availability="AVAILABLE",
                    error_code=None,
                    candidates=(make_cand(**_kw),),
                ),
            )("arabesque")
            assert out["status"] == "ERROR"
            assert out["error_code"] == "DISCOVERY_FAILED"
            assert out["candidates"] == []

    def test_personal_library_publication_search_direct_vs_mcp_parity_and_b22_schema(
        self, tmp_path: Path, monkeypatch,
    ) -> None:
        import json
        from types import MappingProxyType
        import numpy as np
        from vip_fvs import personal_library_publication as pub
        from vip_fvs.mcp_server import _make_server
        from vip_fvs.mcp_tools import build_personal_local_library_search_tool
        from vip_fvs.personal_local_library_search import (
            PersonalLocalLibrarySearchHit,
            PersonalLocalLibrarySearchResult,
        )
        from vip_fvs.personal_local_library_session import (
            PersonalLocalLibrarySearchDenied,
            PersonalLocalLibrarySearchSession,
            PersonalLocalLibrarySearchSessionAuthorization,
        )

        # 1) Direct personal_library_publication.search vs MCP library_search parity
        matrix = np.array([[0.8, 0.6], [0.8, 0.6]], dtype="<f4")
        matrix.setflags(write=False)

        class _Client:
            _release = None

            def embed_texts(self, texts, timeout=10):
                assert texts == ["arabesque"]
                return [[0.8, 0.6]]

        manifest = type("M", (), {
            "sha256": "b" * 64,
            "coverage_state": "COMPLETE",
            "excluded_occurrences": (),
        })()
        identity = type("I", (), {
            "generation": {"qualification_mode": "SYNTHETIC"},
            "video_generation_id": "gen-pub-1",
            "video_revision_id": "rev-pub-1",
            "video_space_id": "space-pub-1",
            "video_policy_id": "policy-pub-1",
            "runtime_identity": "rt-pub-1",
            "declared_inventory": (
                {"occurrence_id": "occ-2", "source_revision_id": "srev-2", "relative_path": "b.mp4", "source_sha256": "2" * 64},
                {"occurrence_id": "occ-1", "source_revision_id": "srev-1", "relative_path": "a.mp4", "source_sha256": "1" * 64},
            ),
            "expected_coverage": (
                {
                    "window_fingerprint": "wf-b",
                    "expected_ordinal": 0,
                    "stream_index": 0,
                    "start_pts": 1001,
                    "end_pts_exclusive": 2002,
                    "timebase_num": 1001,
                    "timebase_den": 30000,
                    "occurrence_bindings": ({"occurrence_id": "occ-2", "source_revision_id": "srev-2"},),
                },
                {
                    "window_fingerprint": "wf-a",
                    "expected_ordinal": 1,
                    "stream_index": 1,
                    "start_pts": -1001,
                    "end_pts_exclusive": 1001,
                    "timebase_num": 1001,
                    "timebase_den": 30000,
                    "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "srev-1"},),
                },
            ),
        })()
        monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "b" * 64))
        monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)

        direct = pub.search(tmp_path, "lib_1", object(), _Client(), "arabesque", top_k=2)
        mcp_srv = _make_server({
            "library_search": lambda library_id, query, top_k=10: {
                "status": "OK",
                **pub.search(tmp_path, library_id, object(), _Client(), query, top_k=top_k),
            }
        })
        mcp_res = self._call_tool(mcp_srv, "library_search", {"library_id": "lib_1", "query": "arabesque", "top_k": 2})
        assert mcp_res.is_error is False
        mcp_payload = json.loads(mcp_res.content[0].text)
        for key in (
            "generation",
            "generation_id",
            "revision_id",
            "library_id",
            "snapshot_sha256",
            "compatibility_sha256",
            "query_id",
            "query_sha256",
            "coverage",
            "excluded",
        ):
            assert mcp_payload[key] == direct[key]
        assert mcp_payload["hits"] == direct["hits"]
        assert all(h["video_space_id"] == "space-pub-1" for h in mcp_payload["hits"])
        # Tie-break order: wf-a before wf-b, exact integer VFR rational timebase & signed PTS preserved
        assert [h["window_fingerprint"] for h in mcp_payload["hits"]] == ["wf-a", "wf-b"]
        assert (
            mcp_payload["hits"][0]["stream_index"],
            mcp_payload["hits"][0]["start_pts"],
            mcp_payload["hits"][0]["end_pts_exclusive"],
            mcp_payload["hits"][0]["timebase_num"],
            mcp_payload["hits"][0]["timebase_den"],
        ) == (1, -1001, 1001, 1001, 30000)
        assert all(h["evidence_class"] == "MATCHED" and h["binding_eligible"] is False for h in mcp_payload["hits"])

        # Multi-binding window also emits evidence_class == "MATCHED" and binding_eligible is False
        multi_identity = type("I", (type(identity),), {
            "expected_coverage": (
                {
                    **identity.expected_coverage[0],
                    "occurrence_bindings": (
                        {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                        {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                    ),
                },
                identity.expected_coverage[1],
            ),
        })()
        monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, multi_identity, "b" * 64))
        multi_mcp_res = self._call_tool(mcp_srv, "library_search", {"library_id": "lib_1", "query": "arabesque", "top_k": 3})
        assert multi_mcp_res.is_error is False
        multi_mcp_payload = json.loads(multi_mcp_res.content[0].text)
        assert len(multi_mcp_payload["hits"]) == 3
        assert all(h["evidence_class"] == "MATCHED" and h["binding_eligible"] is False for h in multi_mcp_payload["hits"])

        # 2) PersonalLocalLibrarySearchResult (B22) thawing + refusal parity without personal_local_search_transport
        class _DummySession(PersonalLocalLibrarySearchSession):
            def __init__(self) -> None:
                pass

        with pytest.raises(TypeError, match="LIBRARY_SEARCH_SESSION_REQUIRED"):
            build_personal_local_library_search_tool(_DummySession(), object())

        dummy_session = PersonalLocalLibrarySearchSession.__new__(PersonalLocalLibrarySearchSession)
        dummy_executor = type("E", (), {"execute": lambda self, lease: None})()
        b22_result = PersonalLocalLibrarySearchResult(
            query_id="q-b22",
            snapshot_sha256="a" * 64,
            query_sha256="b" * 64,
            compatibility_sha256="c" * 64,
            hits=(PersonalLocalLibrarySearchHit(
                rank=1,
                score=0.95,
                generation_id="gen-b22",
                revision_id="rev-b22",
                row_id=0,
                expected_ordinal=0,
                window_fingerprint="wf-b22",
                occurrence_id="occ-b22",
                source_revision_id="srev-b22",
                source_sha256="d" * 64,
                stream_index=0,
                start_pts=1001,
                end_pts_exclusive=2002,
                timebase_num=1001,
                timebase_den=30000,
                processor_receipt=MappingProxyType({"nested": MappingProxyType({"k": "v"})}),
                policy=MappingProxyType({"rules": ("r1", "r2")}),
                evidence_class="MATCHED",
                binding_eligible=False,
            ),),
        )
        with patch("vip_fvs.mcp_tools.execute_personal_local_library_search", return_value=b22_result):
            tool = build_personal_local_library_search_tool(dummy_session, dummy_executor)
            b22_mcp = self._call_tool(
                _make_server({"search_personal_local_library": tool}),
                "search_personal_local_library",
                {"query": "arabesque", "top_k": 1},
            )
        assert b22_mcp.is_error is False
        b22_payload = json.loads(b22_mcp.content[0].text)
        assert b22_payload["status"] == "OK"
        assert b22_payload["hits"][0]["processor_receipt"] == {"nested": {"k": "v"}}
        assert b22_payload["hits"][0]["policy"] == {"rules": ["r1", "r2"]}
        assert b22_payload["hits"][0]["evidence_class"] == "MATCHED"
        assert b22_payload["hits"][0]["source_availability"] == "UNKNOWN"
        assert b22_payload["hits"][0]["source_availability_evidence"] == "NOT_OBSERVED"

        with patch(
            "vip_fvs.mcp_tools.execute_personal_local_library_search",
            side_effect=PersonalLocalLibrarySearchDenied("LIBRARY_SNAPSHOT_MEMBERSHIP_CHANGED"),
        ):
            denied_b22 = self._call_tool(
                _make_server({"search_personal_local_library": tool}),
                "search_personal_local_library",
                {"query": "arabesque", "top_k": 1},
            )
        assert denied_b22.is_error is True
        assert json.loads(denied_b22.content[0].text) == {
            "status": "ERROR",
            "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED",
            "hits": [],
        }
