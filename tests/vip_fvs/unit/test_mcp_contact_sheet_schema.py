"""Unit tests for library_contact_sheet frame_offset schema and defaulting clients."""
from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace

import jsonschema
import pytest
from PIL import Image

from vip_fvs import mcp_server, personal_overview

_BASE_ARGS: dict[str, object] = {
    "library_id": "lib",
    "generation": "gen-1",
    "source_ref": "occ-1",
    "stream_index": 0,
}


def _materialize_defaults(tool_name: str) -> dict[str, object]:
    props = mcp_server._TOOL_SCHEMAS[tool_name]["properties"]
    return {
        key: prop["default"]
        for key, prop in props.items()
        if "default" in prop
    }


def _stub_contact_sheet_overview(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> SimpleNamespace:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), "#224466").save(buf, "JPEG")
    jpeg = buf.getvalue()
    identity = SimpleNamespace(
        expected_coverage=[
            {
                "stream_index": 0,
                "window_fingerprint": "win-0",
                "occurrence_bindings": [
                    {"occurrence_id": "occ-1", "source_revision_id": "rev-1"},
                ],
            }
        ]
    )
    manifest = SimpleNamespace(sha256="gen-1")
    entries = [
        {
            "derivative_id": f"d-{idx}",
            "profile": "CARD",
            "stream_index": 0,
            "window_fingerprint": "win-0",
            "source_revision_id": "rev-1",
            "pts": idx * 1000,
            "timebase_num": 1,
            "timebase_den": 90000,
            "sample_id": f"s-{idx}",
            "render_sha256": f"{idx:064x}",
        }
        for idx in range(6)
    ]
    monkeypatch.setattr(
        personal_overview.pub,
        "completed_generation",
        lambda *_a: (manifest, identity),
    )
    monkeypatch.setattr(
        personal_overview.ps,
        "preview_entries",
        lambda *_a, **_kw: ((e["derivative_id"], e, jpeg) for e in entries),
    )
    return SimpleNamespace(state=tmp_path, index=tmp_path, jobs=None)


def test_contact_sheet_schema_omits_frame_offset_default() -> None:
    tools = {tool.name: tool for tool in mcp_server._TOOLS}
    filmstrip = tools["library_filmstrip"]
    contact_sheet = tools["library_contact_sheet"]

    film_props = filmstrip.inputSchema["properties"]
    sheet_props = contact_sheet.inputSchema["properties"]
    assert film_props["frame_offset"] == {
        "type": "integer",
        "minimum": 0,
        "maximum": 11,
        "default": 0,
    }
    assert sheet_props["frame_offset"] == {
        "type": "integer",
        "minimum": 0,
        "maximum": 11,
    }
    assert "default" not in sheet_props["frame_offset"]

    assert contact_sheet.inputSchema["required"] == filmstrip.inputSchema["required"]
    assert contact_sheet.inputSchema["additionalProperties"] is False
    assert contact_sheet.annotations == filmstrip.annotations
    assert sheet_props["stream_index"] == film_props["stream_index"]
    assert "frame_offset" not in _materialize_defaults("library_contact_sheet")
    assert _materialize_defaults("library_filmstrip")["frame_offset"] == 0


@pytest.mark.parametrize("extra", [{}, {"frame_offset": 0}, {"frame_offset": 11}])
def test_contact_sheet_accepts_valid_frame_offset(extra: dict[str, object]) -> None:
    schema = mcp_server._TOOL_SCHEMAS["library_contact_sheet"]
    args = {**_BASE_ARGS, **extra}
    jsonschema.validate(instance=args, schema=schema)
    assert mcp_server._valid_arguments("library_contact_sheet", args) is True


@pytest.mark.parametrize("bad_offset", [-1, 12, True, False, None])
def test_contact_sheet_rejects_invalid_frame_offset(bad_offset: object) -> None:
    schema = mcp_server._TOOL_SCHEMAS["library_contact_sheet"]
    args = {**_BASE_ARGS, "frame_offset": bad_offset}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=args, schema=schema)
    assert mcp_server._valid_arguments("library_contact_sheet", args) is False


def test_contact_sheet_defaulting_client_uses_grid_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    view = _stub_contact_sheet_overview(monkeypatch, tmp_path)
    args = {**_materialize_defaults("library_contact_sheet"), **_BASE_ARGS}
    grid = personal_overview.overview(view, ["lib"], "library_contact_sheet", args)

    frames = grid["bundle"]["frames"]
    assert len(grid["images"]) == 1
    assert grid["bundle"]["layout"] == "CONTACT_SHEET"
    assert grid["bundle"]["next_offset"] is None
    assert [(f["row"], f["column"]) for f in frames] == [
        (0, 0),
        (0, 1),
        (0, 2),
        (0, 3),
        (1, 0),
        (1, 1),
    ]
    assert [f["image_ref"] for f in frames] == ["image_content[0]"] * 6


def test_contact_sheet_explicit_frame_offset_uses_paged_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    view = _stub_contact_sheet_overview(monkeypatch, tmp_path)
    args = {**_BASE_ARGS, "frame_offset": 0}
    paged = personal_overview.overview(view, ["lib"], "library_contact_sheet", args)

    frames = paged["bundle"]["frames"]
    assert len(paged["images"]) == 4
    assert paged["bundle"]["next_offset"] == 4
    assert [f.get("row") for f in frames] == [None] * 4
    assert [f.get("column") for f in frames] == [None] * 4
