"""Unit and MCP transport tests for PERSONAL_AUTHORIZED_MCP visual evidence."""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import anyio
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
from PIL import Image
import pytest

from vip_fvs import mcp_server, personal_delivery
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.personal_preview_adapter import PersonalPreviewCache, PersonalPreviewService
from vip_fvs.personal_visual_evidence import (
    PersonalVisualEvidenceContext,
    inspect_personal_visual_evidence,
)
from vip_fvs.visual_rag_contracts import (
    DisclosureScope,
    PERSONAL_MCP_MAX_FRAME_RAW_BYTES,
    PERSONAL_MCP_MAX_TOTAL_RAW_BYTES,
    ServerDisclosureContext,
    VisualRagBudget,
    personal_mcp_visual_budget,
)


def _sample_png_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(buf, format="PNG")
    return buf.getvalue()


def _make_candidate(
    lib_id: str,
    *,
    gen_id: str | None = None,
    occ_id: str = "occ-1",
    window_fp: str | None = None,
) -> dict[str, object]:
    return {
        "candidate_type": "PERSONAL_WINDOW",
        "library_id": lib_id,
        "generation_id": gen_id or ("a" * 64),
        "occurrence_id": occ_id,
        "window_fingerprint": window_fp or ("b" * 64),
    }


def _call_mcp(server, name: str, arguments: dict[str, object]):
    async def _run():
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                tools = await client.list_tools()
                result = await client.call_tool(name, arguments)
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return tools, result

    return anyio.run(_run)


def _assert_openai_strict_object(node: dict[str, object]) -> None:
    props = node.get("properties")
    assert isinstance(props, dict)
    assert node.get("additionalProperties") is False
    for prop in props.values():
        _assert_openai_strict_schema(prop)


def _assert_openai_strict_schema(node: object) -> None:
    if not isinstance(node, dict):
        return
    assert "oneOf" not in node and "anyOf" not in node
    node_type = node.get("type")
    assert node_type is None or isinstance(node_type, str), f"Union type forbidden: {node_type}"
    if node_type == "object":
        _assert_openai_strict_object(node)
    elif node_type == "array":
        _assert_openai_strict_schema(node.get("items"))


class _StubPreviewService:
    """In-memory PersonalPreviewService stub for deterministic synthetic tests."""

    def __init__(self, cache: PersonalPreviewCache, lib_id: str, gen_id: str, window_fp: str) -> None:
        self._cache = cache
        self._rec = cache.put_derivative(
            generation_id=gen_id,
            source_revision_id="rev-1",
            source_sha256="c" * 64,
            stream_index=0,
            window_fingerprint=window_fp,
            sample_id="sample-1",
            pts=90,
            timebase_num=1,
            timebase_den=30,
            profile="CARD",
            raw_frame_bytes=_sample_png_bytes(),
        )
        self.lib_id = lib_id
        self.gen_id = gen_id
        self.window_fp = window_fp
        self.calls = 0

    def personal_manifest(self, scope, *, limit: int = 8, offset: int = 0) -> dict:
        self.calls += 1
        sample = {
            "sample_id": self._rec.sample_id,
            "pts": self._rec.pts,
            "timebase_num": self._rec.timebase_num,
            "timebase_den": self._rec.timebase_den,
            "timing_basis": "SOURCE_NATIVE_PTS",
            "requested_position": None,
            "media_state": "READY",
            "derivative_id": self._rec.derivative_id,
            "profile": "CARD",
            "artifact_sha256": self._rec.render_sha256,
            "mime": "image/jpeg",
            "byte_length": self._rec.size_bytes,
            "width": self._rec.width,
            "height": self._rec.height,
            "parent_commitment_sha256": "d" * 64,
        }
        return {
            "status": "OK",
            "scope": scope.to_dict(),
            "samples": [sample],
            "manifest_commitment_sha256": "e" * 64,
            "physical_sample_count": 1,
            "rendition_count": 1,
            "limit": limit,
            "offset": offset,
            "next_offset": None,
        }

    def personal_image(self, scope, derivative_id: str) -> dict:
        raw = self._cache.get_derivative(derivative_id)
        assert raw is not None
        return {
            "status": "OK",
            "scope": scope.to_dict(),
            "sample": {"derivative_id": derivative_id},
            "manifest_commitment_sha256": "e" * 64,
            "image_bytes_base64": base64.b64encode(raw).decode("ascii"),
            "image_byte_length": len(raw),
        }


def test_inspect_visual_evidence_schema_passes_strict_openai_rules() -> None:
    tool = next(t for t in mcp_server._TOOLS if t.name == "inspect_visual_evidence")
    _assert_openai_strict_schema(tool.inputSchema)


def test_personal_authorized_mcp_fails_closed_by_default_and_isolates_synthetic(tmp_path: Path) -> None:
    lib_id = LibraryId.new().value
    gen_id = "a" * 64

    default_ctx = ServerDisclosureContext(scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP)
    assert default_ctx.allows_personal_image_bytes is False
    assert default_ctx.allows_image_bytes is False
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        default_ctx.require_personal_image_disclosure(library_id=lib_id)

    empty_libs = ServerDisclosureContext(
        scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
        authorized_personal_mcp=True,
    )
    assert empty_libs.allows_personal_image_bytes is False

    mixed = ServerDisclosureContext(
        scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
        authorized_synthetic_only=True,
        authorized_personal_mcp=True,
        authorized_library_ids=frozenset({lib_id}),
    )
    assert mixed.allows_personal_image_bytes is False
    assert mixed.allows_image_bytes is False

    personal_ok = ServerDisclosureContext(
        scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
        authorized_personal_mcp=True,
        authorized_library_ids=frozenset({lib_id}),
    )
    assert personal_ok.allows_personal_image_bytes is True
    assert personal_ok.allows_image_bytes is False
    personal_ok.require_personal_image_disclosure(library_id=lib_id)
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        personal_ok.require_synthetic_image_disclosure(
            generation_id=gen_id, coordinate_domain="SYNTHETIC_PTS", artifact_root=tmp_path,
        )

    synthetic_ok = ServerDisclosureContext(
        scope=DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT,
        authorized_synthetic_only=True,
        authorized_generation_ids=frozenset({gen_id}),
        authorized_artifact_root=tmp_path,
    )
    assert synthetic_ok.allows_personal_image_bytes is False
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        synthetic_ok.require_personal_image_disclosure(library_id=lib_id)


def test_personal_mcp_budget_rejects_caps_above_personal_limits() -> None:
    default_budget = personal_mcp_visual_budget()
    assert default_budget.max_total_raw_bytes == PERSONAL_MCP_MAX_TOTAL_RAW_BYTES
    tight = VisualRagBudget(max_total_raw_bytes=1024, max_total_base64_bytes=2048,
                            max_frames_per_candidate=1, max_total_frames=2,
                            max_metadata_bytes=16384, max_serialized_response_bytes=32768)
    assert personal_mcp_visual_budget(tight) == tight
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        personal_mcp_visual_budget(VisualRagBudget())


def test_inspect_personal_visual_evidence_enforces_opt_in_and_byte_caps(tmp_path: Path) -> None:
    lib_id = LibraryId.new().value
    other_id = LibraryId.new().value
    gen_id, window_fp = "a" * 64, "b" * 64
    cache = PersonalPreviewCache(tmp_path, lib_id)
    stub = _StubPreviewService(cache, lib_id, gen_id, window_fp)
    cand = _make_candidate(lib_id, gen_id=gen_id, window_fp=window_fp)

    disabled = PersonalVisualEvidenceContext(
        preview_service=stub,
        disclosure=ServerDisclosureContext(
            scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
            authorized_personal_mcp=False,
            authorized_library_ids=frozenset({lib_id}),
        ),
    )
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_personal_visual_evidence([cand], disabled, include_images=True)
    assert stub.calls == 0

    enabled_disclosure = ServerDisclosureContext(
        scope=DisclosureScope.PERSONAL_AUTHORIZED_MCP,
        authorized_personal_mcp=True,
        authorized_library_ids=frozenset({lib_id}),
    )
    enabled = PersonalVisualEvidenceContext(preview_service=stub, disclosure=enabled_disclosure)

    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_personal_visual_evidence(
            [_make_candidate(other_id, gen_id=gen_id, window_fp=window_fp)],
            enabled,
            include_images=True,
        )

    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_personal_visual_evidence(
            [cand], enabled, include_images=True, request_source_context_preview="card",
        )

    meta_only = inspect_personal_visual_evidence([cand], enabled, include_images=False)
    assert meta_only["status"] == "OK"
    assert meta_only["images"] == []
    assert meta_only["bundle"]["items"][0]["visual_artifacts"][0]["availability"] == "METADATA_ONLY"

    ok = inspect_personal_visual_evidence([cand], enabled, include_images=True)
    assert ok["status"] == "OK"
    assert len(ok["images"]) == 1
    raw = base64.b64decode(ok["images"][0]["data_base64"])
    assert 0 < len(raw) <= PERSONAL_MCP_MAX_FRAME_RAW_BYTES
    assert hashlib.sha256(raw).hexdigest() == ok["images"][0]["artifact_sha256"]
    serialized = json.dumps(ok["bundle"])
    assert "relative_path" not in serialized
    assert str(tmp_path) not in serialized

    tiny_budget = VisualRagBudget(
        max_candidates=4,
        max_frames_per_candidate=1,
        max_total_frames=2,
        max_total_raw_bytes=16,
        max_total_base64_bytes=64,
        max_metadata_bytes=16384,
        max_serialized_response_bytes=32768,
    )
    tight_ctx = PersonalVisualEvidenceContext(
        preview_service=stub, disclosure=enabled_disclosure, budget=tiny_budget,
    )
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        inspect_personal_visual_evidence([cand], tight_ctx, include_images=True)


def test_personal_mcp_surface_wires_inspect_visual_evidence_and_fails_closed_by_default(
    tmp_path: Path, monkeypatch,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "PrivateFamily"
    folder.mkdir()
    other_folder = tmp_path / "OtherScope"
    other_folder.mkdir()
    reg = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        creator = personal_delivery.DeliveryService(state, reg, jobs, None, allowed=folder, desktop=True)
        lib_id = creator.desktop("library_create", {"path": str(folder)})["library_id"]
    finally:
        jobs.close()
        reg.close()

    gen_id, window_fp = "a" * 64, "b" * 64
    cache = PersonalPreviewCache(state, lib_id)
    stub = _StubPreviewService(cache, lib_id, gen_id, window_fp)
    monkeypatch.setattr(PersonalPreviewService, "personal_manifest", stub.personal_manifest)
    monkeypatch.setattr(PersonalPreviewService, "personal_image", stub.personal_image)

    cand = _make_candidate(lib_id, gen_id=gen_id, window_fp=window_fp)
    base_service = SimpleNamespace(
        mcp_handlers=lambda _ids: {"library_list": None, "library_status": None, "library_search": None},
        allow_personal_mcp_visual_evidence=False,
    )

    default_handlers = personal_delivery._build_personal_mcp_handlers(state, None, folder, base_service)
    tools, denied = _call_mcp(
        mcp_server._make_server(default_handlers),
        "inspect_visual_evidence",
        {"candidates": [cand], "include_images": True},
    )
    assert "inspect_visual_evidence" in {t.name for t in tools.tools}
    assert denied.is_error is True
    assert json.loads(denied.content[0].text) == {
        "status": "ERROR",
        "error_code": "DISCLOSURE_NOT_AUTHORIZED",
    }

    base_service.allow_personal_mcp_visual_evidence = True
    enabled_handlers = personal_delivery._build_personal_mcp_handlers(state, None, folder, base_service)
    _, ok = _call_mcp(
        mcp_server._make_server(enabled_handlers),
        "inspect_visual_evidence",
        {"candidates": [cand], "include_images": True},
    )
    assert ok.is_error is False
    assert ok.content[0].type == "text"
    assert ok.content[1].type == "image"
    assert ok.content[1].mime_type == "image/jpeg"
    assert "PrivateFamily" not in ok.content[0].text
    assert str(folder) not in ok.content[0].text

    # Revoking scope (allowed changed to other_folder) fails closed with DISCLOSURE_NOT_AUTHORIZED, never OFFLINE.
    revoked_handlers = personal_delivery._build_personal_mcp_handlers(state, None, other_folder, base_service)
    _, revoked = _call_mcp(
        mcp_server._make_server(revoked_handlers),
        "inspect_visual_evidence",
        {"candidates": [cand], "include_images": True},
    )
    assert revoked.is_error is True
    payload = json.loads(revoked.content[0].text)
    assert payload == {"status": "ERROR", "error_code": "DISCLOSURE_NOT_AUTHORIZED"}
    assert "OFFLINE" not in revoked.content[0].text
    assert "PrivateFamily" not in revoked.content[0].text
