"""Unit tests for personal MCP error allowlists and canonical refusal codes."""
from __future__ import annotations

import hashlib
import io
import json
from types import SimpleNamespace

import pytest
from PIL import Image

from vip_fvs import (
    mcp_server,
    personal_delivery,
    portable_mcp,
)
from vip_fvs import (
    personal_library_management as management_module,
)
from vip_fvs import (
    personal_overview as ov,
)
from vip_fvs import (
    portable_catalog as catalog,
)
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry

_PR751_ERROR_CODES = frozenset({
    "LIBRARY_INDEX_VERIFICATION_FAILED",
    "STALE_GENERATION",
    "STALE_LIBRARY_GENERATION",
    "SOURCE_NOT_FOUND",
    "AMBIGUOUS_SOURCE",
    "NO_CACHED_PREVIEWS",
    "BRIDGE_ARGUMENTS_INVALID",
    "RESPONSE_BUDGET_EXCEEDED",
})

_PRIVATE_ERROR_CODES = frozenset({
    "UNSAFE_STORE",
    "WRONG_LIBRARY",
    "LIBRARY_GENERATION_INVALID",
})


def _create_libraries(tmp_path, names):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folders = [tmp_path / name for name in names]
    for folder in folders:
        folder.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=None, desktop=True,
        )
        ids = [
            desktop.desktop("library_create", {"path": str(folder)})["library_id"]
            for folder in folders
        ]
    finally:
        registry.close()
        jobs.close()
    return state, folders, ids


def _assert_handler_error(invoke, args, tool_name, expected):
    content, is_error = mcp_server._invoke_handler(invoke, args, tool_name=tool_name)
    assert is_error is True
    assert json.loads(content[0].text) == expected


def _assert_personal_mcp_error(invoke, args, tool_name, expected):
    assert invoke(**args) == expected
    _assert_handler_error(invoke, args, tool_name, expected)


def test_personal_mcp_error_allowlist_parity_and_private_exclusions() -> None:
    assert (
        personal_delivery._PERSONAL_MCP_ERROR_CODES
        == mcp_server._PERSONAL_MCP_ERROR_CODES_FALLBACK
    )
    assert _PR751_ERROR_CODES <= personal_delivery._PERSONAL_MCP_ERROR_CODES
    assert _PRIVATE_ERROR_CODES.isdisjoint(personal_delivery._PERSONAL_MCP_ERROR_CODES)


@pytest.mark.parametrize(
    "code,expected_code",
    [
        *((code, code) for code in sorted(_PR751_ERROR_CODES)),
        *((code, "DISCOVERY_FAILED") for code in sorted(_PRIVATE_ERROR_CODES)),
    ],
)
def test_personal_mcp_handler_error_code_projection(code: str, expected_code: str) -> None:
    assert code in (_PR751_ERROR_CODES | _PRIVATE_ERROR_CODES)

    def _raise(**_kwargs):
        raise ValueError(code)

    _assert_handler_error(
        _raise, {}, "library_status", {"status": "ERROR", "error_code": expected_code},
    )


def test_multi_library_search_compatibility_mismatch_preserves_verification_error(
    tmp_path, monkeypatch,
) -> None:
    state, _folders, (lib_a, lib_b) = _create_libraries(tmp_path, ("lib_a", "lib_b"))
    compat = {lib_a: "a" * 64, lib_b: "b" * 64}

    def fake_search(*pos, **_kw):
        key = pos[1]
        return {
            "library_id": key,
            "generation": "g" * 64,
            "compatibility_sha256": compat[key],
            "coverage": "COMPLETE",
            "total": 0,
            "hits": [],
        }

    monkeypatch.setattr(management_module, "search", fake_search)
    policy = PersonalMcpSessionPolicy(
        session_id="mcp-compat-mismatch",
        allowed_library_ids=frozenset({lib_a, lib_b}),
    )
    client = SimpleNamespace(client_id="mcp-compat")
    invoke = lambda **kw: personal_delivery._invoke_personal_mcp_operation(
        state, client, None, "library_search", kw, session_policy=policy,
    )
    expected = {
        "status": "ERROR",
        "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED",
        "hits": [],
    }
    _assert_personal_mcp_error(invoke, {"query": "sunset"}, "library_search", expected)


@pytest.mark.parametrize(
    "case,expected_code",
    [
        ("stale_generation", "STALE_GENERATION"),
        ("source_not_found", "SOURCE_NOT_FOUND"),
        ("ambiguous_source", "AMBIGUOUS_SOURCE"),
        ("no_cached_previews", "NO_CACHED_PREVIEWS"),
        ("invalid_frame_offset", "BRIDGE_ARGUMENTS_INVALID"),
        ("budget_exceeded", "RESPONSE_BUDGET_EXCEEDED"),
        ("live_visual_drift", "STALE_GENERATION"),
    ],
)
def test_overview_and_live_visual_errors_preserved_through_mcp(
    monkeypatch, tmp_path, case, expected_code,
) -> None:
    def make_card(index, rev_id):
        buf = io.BytesIO()
        Image.new("RGB", (16, 10), (index * 30, 0, 0)).save(buf, "JPEG")
        data = buf.getvalue()
        entry = {
            "derivative_id": str(index), "sample_id": str(index), "stream_index": 0,
            "profile": "CARD", "window_fingerprint": "window", "source_revision_id": rev_id,
            "pts": 1001 * index, "timebase_num": 1, "timebase_den": 30000,
            "render_sha256": hashlib.sha256(data).hexdigest(),
        }
        return index, entry, data

    state, (folder,), (lib_id,) = _create_libraries(tmp_path, ("media",))
    bindings = [{"occurrence_id": "occ-1", "source_revision_id": "rev-1"}]
    cards_by_case = {
        "ambiguous_source": [make_card(1, "rev-1"), make_card(2, "rev-2")],
        "no_cached_previews": [],
    }
    cards = cards_by_case.get(case, [make_card(1, "rev-1")])
    if case == "ambiguous_source":
        bindings.append({"occurrence_id": "occ-1", "source_revision_id": "rev-2"})

    identity = SimpleNamespace(
        expected_coverage=[{"stream_index": 0, "window_fingerprint": "window", "occurrence_bindings": bindings}],
    )
    monkeypatch.setattr(ov.pub, "completed_generation", lambda *_: (SimpleNamespace(sha256="gen-current"), identity))
    monkeypatch.setattr(ov.ps, "preview_entries", lambda *a, **kw: iter(cards))
    drift_gen = {"live_visual_drift": "gen-drifted"}.get(case, "gen-current")
    monkeypatch.setattr(
        portable_mcp, "completed_generation",
        lambda *_: (SimpleNamespace(sha256=drift_gen), identity),
    )
    budget = {"budget_exceeded": 10}.get(case, ov.DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES)
    monkeypatch.setattr(ov, "DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES", budget)

    args = {"library_id": lib_id, "generation": "gen-current", "source_ref": "occ-1", "stream_index": 0}
    args.update({
        "stale_generation": {"generation": "gen-expired"},
        "source_not_found": {"source_ref": "occ-missing"},
        "invalid_frame_offset": {"frame_offset": 99},
    }.get(case, {}))
    policy = PersonalMcpSessionPolicy(
        session_id="mcp-overview-errors",
        allowed_library_ids=frozenset({lib_id}),
        allow_frame_bytes=True,
    )
    frame_policy = FrameDisclosurePolicy(allow_frame_disclosure=True)
    invoke = lambda **kw: personal_delivery._invoke_personal_mcp_operation(
        state, None, folder, "library_filmstrip", kw,
        session_policy=policy, frame_policy=frame_policy,
    )
    _assert_personal_mcp_error(
        invoke, args, "library_filmstrip", {"status": "ERROR", "error_code": expected_code},
    )


def test_overview_invalid_operation_raises_bridge_arguments_invalid() -> None:
    assert "BRIDGE_ARGUMENTS_INVALID" in _PR751_ERROR_CODES
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        ov.overview(None, {"reader"}, "library_unknown", {"library_id": "reader"})


def test_portable_reader_stale_library_generation_preserved_through_mcp(
    monkeypatch, tmp_path,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    reader_id = "lib_" + "c" * 32
    reader = catalog.Reader(reader_id, "Portable", True, True, "gen-expected")
    monkeypatch.setattr(catalog, "listing", lambda _ws: {reader_id: reader})
    monkeypatch.setattr(catalog.store, "current", lambda _base: (tmp_path / "gen-drifted", None))

    policy = PersonalMcpSessionPolicy(
        session_id="mcp-reader-drift",
        allowed_library_ids=frozenset({reader_id}),
    )
    invoke = lambda **kw: personal_delivery._invoke_personal_mcp_operation(
        state, None, (), "library_status", kw, session_policy=policy,
    )
    _assert_personal_mcp_error(
        invoke, {"library_id": reader_id}, "library_status",
        {"status": "ERROR", "error_code": "STALE_LIBRARY_GENERATION"},
    )
