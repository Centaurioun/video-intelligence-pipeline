"""Unit tests for atomic portable reader catalog index and fault quarantine."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import portable_catalog as pc
from vip_fvs import portable_mcp as pmcp
from vip_fvs import portable_settings as psettings
from vip_fvs import portable_snapshot as ps
from vip_fvs._personal_delivery_mcp import (
    McpDispatchContext,
    dispatch_personal_mcp_view,
    personal_mcp_error_response,
)
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_management import Management

_STRAY_ID = "lib_" + "b" * 32
_LIVE_ID = "lib_" + "a" * 32


@dataclass(frozen=True)
class _LiveEntry:
    library_id: str
    name: str


class _FakeRegistry:
    def __init__(self, entries):
        self._entries = {item.library_id: item for item in entries}

    def libraries(self):
        return list(self._entries.values())

    def get(self, key):
        return self._entries.get(key)


class _FakeView:
    def __init__(self, workspace: Path, live_id: str = _LIVE_ID):
        self.state = workspace / "personal"
        self.state.mkdir(parents=True, exist_ok=True)
        self.live_id = live_id
        self.allowed = None
        self.registry = _FakeRegistry([_LiveEntry(live_id, "Live Studio")])
        self.index = object()
        self.jobs = object()
        self.client = object()

    def is_authorized(self, item):
        return item is not None and item.library_id == self.live_id

    def validate_arguments(self, _op, _args):
        return None

    def _scoped_library(self, key, authorized_ids):
        if key not in authorized_ids:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return self.registry.get(key)

    def library_status(self, library_id):
        if library_id != self.live_id:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return {
            "status": "OK",
            "library_id": self.live_id,
            "state": "COMPLETE",
            "can_index": True,
            "generation": "gen_live_1",
            "total": 2,
        }

    def _handle_status(self, ids, library_id):
        if library_id not in ids:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return self.library_status(library_id)

    def _handle_list(self, **_kw):
        return {
            "status": "OK",
            "libraries": [{"library_id": self.live_id, "name": "Live Studio"}],
            "next_cursor": None,
            "has_more": False,
            "total": 1,
        }

    def _handle_search(self, ids, query, library_id=None, **_kw):
        if library_id is not None and library_id not in ids:
            raise ValueError("LIBRARY_SCOPE_DENIED")
        return {
            "status": "OK",
            "hits": [{"library_id": self.live_id, "query": query}],
            "next_cursor": None,
            "has_more": False,
            "total": 1,
        }

    def mcp_handlers(self, ids, *, client_id=None, allow_relative_path=False):
        return {
            "library_status": lambda library_id: self._handle_status(ids, library_id),
            "library_list": self._handle_list,
            "library_search": lambda query, library_id=None, **kw: self._handle_search(
                ids, query, library_id=library_id, **kw
            ),
        }


def _seed_reader(workspace: Path, monkeypatch, name: str = "Studio", lib_char: str = "f"):
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {})
    key = ps.new_key(workspace / f"key_{lib_char}")
    source = workspace / f"incoming_{lib_char}"
    source.mkdir()
    (source / "payload").write_bytes(b"sample")
    ps.seal(source, key, "lib_" + lib_char * 32, ["payload"])
    return pc.register(workspace, source, key.public_key(), name, search=True, visual=True)


def _stub_portable_inspect_and_search(monkeypatch):
    manifest = SimpleNamespace(sha256="gen_portable_1")
    identity = SimpleNamespace(expected_coverage=[{"id": 1}])
    monkeypatch.setattr(pc, "inspect", lambda root: (manifest, identity, None))
    monkeypatch.setattr(
        pc,
        "search",
        lambda root, alias, client, query, **kw: {
            "library_id": alias,
            "generation": "gen_portable_1",
            "compatibility_sha256": "compat_1",
            "coverage": "COMPLETE",
            "hits": [{"library_id": alias, "query": query}],
            "total": 1,
        },
    )


def _make_ctx(operation: str, args: dict, allowed_ids: frozenset[str]):
    policy = PersonalMcpSessionPolicy("session-1", allowed_library_ids=allowed_ids)
    return McpDispatchContext(
        operation=operation,
        args=args,
        session_policy=policy,
        effective_policy=FrameDisclosurePolicy(allow_frame_disclosure=False),
        moment_opener=None,
    )


def _call_mcp(view: _FakeView, ids: list[str], ctx: McpDispatchContext):
    try:
        return dispatch_personal_mcp_view(view, ids, ctx)
    except (ValueError, KeyError, OSError) as exc:
        return personal_mcp_error_response(ctx.operation, exc)


def test_stray_uncommitted_directory_does_not_break_mcp_discovery(tmp_path, monkeypatch):
    alias = _seed_reader(tmp_path, monkeypatch)
    _stub_portable_inspect_and_search(monkeypatch)
    (tmp_path / "readers" / _STRAY_ID).mkdir()

    catalog_doc = json.loads((tmp_path / "readers" / "catalog.json").read_text())
    assert list(catalog_doc["readers"]) == [alias]
    assert list(pc.listing(tmp_path)) == [alias]

    view = _FakeView(tmp_path)
    allowed = frozenset({_LIVE_ID, alias})

    live_status = _call_mcp(view, [_LIVE_ID], _make_ctx("library_status", {"library_id": _LIVE_ID}, allowed))
    assert live_status["status"] == "OK" and live_status["library_id"] == _LIVE_ID

    portable_status = _call_mcp(view, [_LIVE_ID], _make_ctx("library_status", {"library_id": alias}, allowed))
    assert portable_status["status"] == "OK" and portable_status["portable"] is True

    listing = _call_mcp(view, [_LIVE_ID], _make_ctx("library_list", {}, allowed))
    assert listing["status"] == "OK"
    listed_ids = {item["library_id"] for item in listing["libraries"]}
    assert listed_ids == {_LIVE_ID, alias}
    assert _STRAY_ID not in json.dumps(listing)

    search_res = _call_mcp(
        view,
        [_LIVE_ID],
        _make_ctx("library_search", {"query": "dance", "library_id": _LIVE_ID}, allowed),
    )
    assert search_res["status"] == "OK"

    portable_search = _call_mcp(
        view,
        [_LIVE_ID],
        _make_ctx("library_search", {"query": "dance", "library_id": alias}, allowed),
    )
    assert portable_search["status"] == "OK"
    assert portable_search["library_id"] == alias and len(portable_search["hits"]) == 1


@pytest.mark.parametrize("bad_payload", ["{not-json", json.dumps({"version": 99, "readers": {}}), "[]"])
def test_corrupt_catalog_falls_back_to_isolated_scan(tmp_path, monkeypatch, bad_payload):
    alias = _seed_reader(tmp_path, monkeypatch)
    _stub_portable_inspect_and_search(monkeypatch)
    (tmp_path / "readers" / _STRAY_ID).mkdir()
    (tmp_path / "readers" / "catalog.json").write_text(bad_payload)

    assert list(pc.listing(tmp_path)) == [alias]

    view = _FakeView(tmp_path)
    allowed = frozenset({_LIVE_ID, alias})
    listing = _call_mcp(view, [_LIVE_ID], _make_ctx("library_list", {}, allowed))
    assert listing["status"] == "OK"
    assert {item["library_id"] for item in listing["libraries"]} == {_LIVE_ID, alias}


def test_legacy_workspace_without_catalog_scans_and_writes_on_next_mutation(tmp_path, monkeypatch):
    alias = _seed_reader(tmp_path, monkeypatch)
    (tmp_path / "readers" / _STRAY_ID).mkdir()
    catalog_file = tmp_path / "readers" / "catalog.json"
    catalog_file.unlink()

    assert list(pc.listing(tmp_path)) == [alias]
    pc.set_permissions(
        tmp_path, alias, True, False,
        expected_revision=pc.get_reader(tmp_path, alias).revision,
    )
    assert catalog_file.is_file()
    doc = json.loads(catalog_file.read_text())
    assert doc["readers"][alias]["visual"] is False
    assert _STRAY_ID not in doc["readers"]


@pytest.mark.parametrize("remove", [False, True])
def test_authoritative_control_revocation_overrides_stale_catalog(tmp_path, monkeypatch, remove):
    alias = _seed_reader(tmp_path, monkeypatch)
    _stub_portable_inspect_and_search(monkeypatch)
    catalog_file = tmp_path / "readers" / "catalog.json"
    stale_manifest = catalog_file.read_bytes()

    pc.set_permissions(
        tmp_path, alias, False, False,
        expected_revision=pc.get_reader(tmp_path, alias).revision,
        remove=remove,
    )
    catalog_file.write_bytes(stale_manifest)

    assert alias not in pc.grants(tmp_path)
    if remove:
        assert alias not in pc.listing(tmp_path)
    else:
        assert pc.listing(tmp_path)[alias].search is False

    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        pc.open_reader(tmp_path, alias, mcp=True)

    view = _FakeView(tmp_path)
    allowed = frozenset({_LIVE_ID, alias})
    denied = _call_mcp(view, [_LIVE_ID], _make_ctx("library_status", {"library_id": alias}, allowed))
    assert denied == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    assert "OFFLINE" not in json.dumps(denied)
    assert "Studio" not in json.dumps(denied)


def test_desktop_status_reports_healthy_and_quarantined_readers(tmp_path, monkeypatch):
    healthy = _seed_reader(tmp_path, monkeypatch, name="Healthy", lib_char="1")
    damaged = _seed_reader(tmp_path, monkeypatch, name="Damaged", lib_char="2")
    removed = _seed_reader(tmp_path, monkeypatch, name="Removed", lib_char="3")
    pc.set_permissions(
        tmp_path, removed, False, False,
        expected_revision=pc.get_reader(tmp_path, removed).revision,
        remove=True,
    )

    (tmp_path / "readers" / damaged / "control").write_text("{broken")
    (tmp_path / "readers" / _STRAY_ID).mkdir()
    (tmp_path / "personal").mkdir(exist_ok=True)

    status = psettings.request(tmp_path, {"action": "status"})
    assert [r["library_id"] for r in status["readers"]] == [healthy]
    quarantined = {item["library_id"]: item["error"] for item in status["quarantined_readers"]}
    assert set(quarantined) == {damaged, _STRAY_ID}
    assert removed not in quarantined
    assert str(tmp_path) not in json.dumps(status["quarantined_readers"])


def test_mcp_isolation_boundary_protects_live_requests_from_oserror(tmp_path, monkeypatch):
    view = _FakeView(tmp_path)
    allowed = frozenset({_LIVE_ID})
    calls = []

    def boom(workspace):
        calls.append(workspace)
        raise OSError("simulated storage failure")

    monkeypatch.setattr(pc, "listing", boom)

    # Single-library live request bypasses catalog.listing entirely in portable_mcp.dispatch.
    live_status = _call_mcp(view, [_LIVE_ID], _make_ctx("library_status", {"library_id": _LIVE_ID}, allowed))
    assert live_status["status"] == "OK" and live_status["library_id"] == _LIVE_ID
    assert calls == []

    # Multi-library discovery falls back cleanly via _portable_result OSError boundary.
    live_list = _call_mcp(view, [_LIVE_ID], _make_ctx("library_list", {}, allowed))
    assert live_list["status"] == "OK"
    assert [item["library_id"] for item in live_list["libraries"]] == [_LIVE_ID]
    assert len(calls) == 1

    # Even if dispatch itself raises OSError, live single-library status still succeeds.
    monkeypatch.setattr(pmcp, "dispatch", lambda *a, **kw: (_ for _ in ()).throw(OSError("dispatch io")))
    fallback_status = _call_mcp(view, [_LIVE_ID], _make_ctx("library_status", {"library_id": _LIVE_ID}, allowed))
    assert fallback_status["status"] == "OK" and fallback_status["library_id"] == _LIVE_ID


def test_grants_and_management_read_succeed_with_damaged_reader(tmp_path, monkeypatch):
    alias = _seed_reader(tmp_path, monkeypatch)
    (tmp_path / "readers" / _STRAY_ID).mkdir()

    assert pc.grants(tmp_path) == frozenset({alias})

    view = _FakeView(tmp_path)
    policy = PersonalMcpSessionPolicy(
        "session-mgmt",
        allowed_library_ids=frozenset({_LIVE_ID, alias}),
        allow_collection_read=True,
    )
    config = tmp_path / "config" / "management.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"folders": {}, "collection_read": True}))
    config.chmod(0o600)
    mgmt = Management(view, policy, config)
    result = mgmt.read()
    assert result["status"] == "OK" and result["collections"] == []


def test_symlinked_readers_dir_and_catalog_file_rejected(tmp_path, monkeypatch):
    other = tmp_path / "elsewhere"
    other.mkdir()
    (tmp_path / "readers").symlink_to(other)
    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.listing(tmp_path)
    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.listing_report(tmp_path)
    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.open_reader(tmp_path, _LIVE_ID)

    ws2 = tmp_path / "ws2"
    ws2.mkdir()
    _seed_reader(ws2, monkeypatch)
    target = tmp_path / "outside.json"
    target.write_text("{}")
    catalog_file = ws2 / "readers" / "catalog.json"
    catalog_file.unlink()
    catalog_file.symlink_to(target)

    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.listing(ws2)
    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.listing_report(ws2)
    with pytest.raises(ValueError, match="UNSAFE_STORE"):
        pc.grants(ws2)
