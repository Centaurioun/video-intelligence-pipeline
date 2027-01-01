"""Unit tests for separating portable reader grants from live MCP session policy scope."""
from __future__ import annotations

import hashlib
import json
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import personal_delivery, portable_mcp
from vip_fvs import personal_index_control as pm
from vip_fvs import portable_catalog as pc
from vip_fvs._personal_delivery_mcp import build_main_session_policy
from vip_fvs._personal_folder_visibility import visible_folder_rules
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy, validate_personal_mcp_policy
from vip_fvs.collections import (
    CollectionStore,
    HitKey,
    VerifiedWindowReference,
    WindowReferenceCandidate,
)
from vip_fvs.personal_frame_evidence import FrameDisclosurePolicy
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_management import Management
from vip_fvs.personal_mcp_cursor import _folder_scope

_PORTABLE_ID = "lib_" + "2" * 32
_PORTABLE_OTHER = "lib_" + "3" * 32


def _bind_live_library(state: Path, registry: PersonalLibraryRegistry, name: str, root: Path) -> str:
    root.mkdir(parents=True, exist_ok=True)
    lib_id = registry.create(name, str(root)).library_id
    st = root.lstat()
    binding = state / lib_id
    binding.write_text(json.dumps([str(root), st.st_dev, st.st_ino]), encoding="utf-8")
    binding.chmod(0o600)
    return lib_id


def _setup_workspace(tmp_path: Path) -> dict[str, object]:
    workspace = tmp_path / "workspace"
    state = workspace / "personal"
    state.mkdir(parents=True, mode=0o700)
    allowed_root = tmp_path / "allowed_videos"
    other_root = tmp_path / "secret_videos"
    with closing(PersonalLibraryRegistry(state / "registry")) as db:
        lib_allowed = _bind_live_library(state, db, "Allowed Live", allowed_root)
        lib_other = _bind_live_library(state, db, "Other Live", other_root)
    return {
        "workspace": workspace,
        "state": state,
        "allowed_root": allowed_root,
        "other_root": other_root,
        "lib_allowed": lib_allowed,
        "lib_other": lib_other,
    }


def _portable_reader(library_id: str = _PORTABLE_ID) -> pc.Reader:
    return pc.Reader(library_id, "Secret Portable", True, True, "gen-" + "a" * 60)


def _write_management_config(workspace: Path, payload: dict[str, object]) -> Path:
    config_dir = workspace / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "management.json"
    config_path.write_text(json.dumps(payload), encoding="utf-8")
    config_path.chmod(0o600)
    return config_path


class _AcceptVerifier:
    def verify(self, candidate: WindowReferenceCandidate) -> VerifiedWindowReference:
        return VerifiedWindowReference(
            hit_key=candidate.hit_key,
            original_query=candidate.original_query,
            original_rank=candidate.original_rank,
            score=candidate.score,
            evidence_class=candidate.evidence_class,
        )


def _seed_portable_collection(state: Path, library_id: str, title: str) -> str:
    digest = "a" * 64
    hit_key = HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=hashlib.sha256(b"dog").hexdigest(),
        snapshot_sha256=digest,
        compatibility_sha256=digest,
        generation_id=digest,
        revision_id="rev_" + "1" * 32,
        row_id=0,
        expected_ordinal=0,
        window_fingerprint=digest,
        occurrence_id="occ_" + "1" * 32,
        source_revision_id="rev_" + "1" * 32,
        source_sha256=digest,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=100,
        timebase_num=1,
        timebase_den=30,
    )
    candidate = WindowReferenceCandidate(
        hit_key=hit_key,
        original_query="dog",
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )
    with closing(
        CollectionStore(state / "collections.sqlite3", window_reference_verifier=_AcceptVerifier()),
    ) as store:
        col = store.create(title)
        store.add_window_reference(col.collection_id, candidate)
        return col.collection_id


def test_policy_allows_portable_library_and_wildcard_isolation() -> None:
    empty = PersonalMcpSessionPolicy("sess-empty")
    assert empty.allowed_portable_library_ids == frozenset()
    assert empty.allows_portable_library(_PORTABLE_ID) is False
    assert empty.has_any_library_access() is False
    assert validate_personal_mcp_policy(empty, "library_status", {"library_id": _PORTABLE_ID}) == {
        "status": "ERROR",
        "error_code": "LIBRARY_UNAUTHORIZED",
    }

    wildcard = PersonalMcpSessionPolicy("sess-wild", allow_all_registered=True)
    assert wildcard.allows_library(_PORTABLE_ID) is True
    assert wildcard.allows_portable_library(_PORTABLE_ID) is False

    unrestricted = PersonalMcpSessionPolicy(
        "sess-unrestricted",
        allow_all_registered=True,
        allowed_portable_library_ids=frozenset({_PORTABLE_ID}),
    )
    assert unrestricted.allows_portable_library(_PORTABLE_ID) is True
    assert unrestricted.allows_portable_library(_PORTABLE_OTHER) is False

    compat = PersonalMcpSessionPolicy(
        "sess-compat",
        allowed_library_ids=frozenset({_PORTABLE_ID}),
        allow_all_registered=False,
    )
    assert compat.allows_portable_library(_PORTABLE_ID) is True
    assert compat.allows_portable_library(_PORTABLE_OTHER) is False

    portable_only = PersonalMcpSessionPolicy(
        "sess-portable-only",
        allowed_portable_library_ids=frozenset({_PORTABLE_ID}),
    )
    assert portable_only.has_any_library_access() is True
    assert validate_personal_mcp_policy(
        portable_only, "library_status", {"library_id": _PORTABLE_ID},
    ) is None
    assert validate_personal_mcp_policy(
        portable_only, "library_status", {"library_id": _PORTABLE_OTHER},
    ) == {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}


def test_build_main_session_policy_single_folder_vs_unrestricted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = _setup_workspace(tmp_path)
    monkeypatch.setattr(pc, "listing", lambda _ws: {_PORTABLE_ID: _portable_reader()})

    single = build_main_session_policy(env["workspace"], env["state"], env["allowed_root"], True)
    assert single.allow_all_registered is True
    assert single.allowed_library_ids == frozenset()
    assert single.allowed_portable_library_ids == frozenset()
    assert single.allows_portable_library(_PORTABLE_ID) is False
    assert single.allow_frame_bytes is True

    no_root = build_main_session_policy(env["workspace"], env["state"], None, False)
    assert no_root.allow_all_registered is False
    assert no_root.allowed_library_ids == frozenset({_PORTABLE_ID})
    assert no_root.allowed_portable_library_ids == frozenset({_PORTABLE_ID})
    assert no_root.allows_portable_library(_PORTABLE_ID) is True
    assert no_root.allow_frame_bytes is False


def test_single_folder_library_list_and_portable_denial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = _setup_workspace(tmp_path)
    monkeypatch.setattr(pc, "listing", lambda _ws: {_PORTABLE_ID: _portable_reader()})
    policy = build_main_session_policy(env["workspace"], env["state"], env["allowed_root"], True)
    frame_policy = FrameDisclosurePolicy(allow_frame_disclosure=True)

    listed = personal_delivery._invoke_personal_mcp_operation(
        env["state"], None, env["allowed_root"], "library_list", {},
        session_policy=policy, frame_policy=frame_policy,
    )
    assert listed["status"] == "OK"
    assert [item["library_id"] for item in listed["libraries"]] == [env["lib_allowed"]]

    denied_ops = (
        ("library_status", {"library_id": _PORTABLE_ID}),
        ("library_search", {"library_id": _PORTABLE_ID, "query": "dog"}),
        ("library_filmstrip", {"library_id": _PORTABLE_ID, "generation": "gen-" + "a" * 60}),
        ("library_contact_sheet", {"library_id": _PORTABLE_ID, "generation": "gen-" + "a" * 60}),
    )
    for op, args in denied_ops:
        res = personal_delivery._invoke_personal_mcp_operation(
            env["state"], None, env["allowed_root"], op, args,
            session_policy=policy, frame_policy=frame_policy,
        )
        assert res["status"] == "ERROR"
        assert res["error_code"] in {"LIBRARY_UNAUTHORIZED", "LIBRARY_SCOPE_DENIED"}
        serialized = json.dumps(res)
        assert "Secret Portable" not in serialized
        assert "OFFLINE" not in serialized


def test_single_folder_alias_filtering_and_cursor_scope(tmp_path: Path) -> None:
    env = _setup_workspace(tmp_path)
    allowed_root: Path = env["allowed_root"]
    other_root: Path = env["other_root"]
    rules = {
        "allowed_alias": {
            "path": str(allowed_root),
            "device": allowed_root.stat().st_dev,
            "inode": allowed_root.stat().st_ino,
            "register": True,
        },
        "secret_alias": {
            "path": str(other_root),
            "device": other_root.stat().st_dev,
            "inode": other_root.stat().st_ino,
            "register": True,
        },
    }
    config_path = _write_management_config(env["workspace"], {"folders": rules})
    service = SimpleNamespace(state=env["state"], allowed=allowed_root, client=object())
    scoped_policy = PersonalMcpSessionPolicy(
        "sess-single",
        allowed_library_ids=frozenset({env["lib_allowed"]}),
        allow_library_management=True,
    )
    wildcard_policy = PersonalMcpSessionPolicy(
        "sess-wild",
        allow_all_registered=True,
        allow_library_management=True,
    )

    with closing(PersonalLibraryRegistry(env["state"] / "registry")) as db:
        assert list(visible_folder_rules(service, scoped_policy, db, rules)) == ["allowed_alias"]
        assert list(visible_folder_rules(service, wildcard_policy, db, rules)) == ["allowed_alias"]
        assert _folder_scope(scoped_policy, db, service) == (env["lib_allowed"],)
        assert _folder_scope(wildcard_policy, db, service) == (env["lib_allowed"],)

    mgr = pm.FolderManager(service, scoped_policy, config_path)
    listed = pm.folder_operation(mgr, "library_folders")
    assert listed["status"] == "OK"
    assert listed["folders"] == ["allowed_alias"]


def test_single_folder_collection_read_excludes_portable_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = _setup_workspace(tmp_path)
    monkeypatch.setattr(pc, "listing", lambda _ws: {_PORTABLE_ID: _portable_reader()})
    config_path = _write_management_config(env["workspace"], {"collection_read": True})
    col_id = _seed_portable_collection(env["state"], _PORTABLE_ID, "Portable Hits")
    service = SimpleNamespace(state=env["state"], allowed=env["allowed_root"], client=object())
    policy = PersonalMcpSessionPolicy(
        "sess-single",
        allowed_library_ids=frozenset({env["lib_allowed"]}),
        allow_collection_read=True,
    )
    manager = Management(service, policy, config_path)
    assert manager.read()["collections"] == []
    assert manager.read(collection_id=col_id) == {
        "status": "ERROR",
        "error_code": "COLLECTION_NOT_FOUND",
    }


def test_unrestricted_portable_preservation_and_revocation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = _setup_workspace(tmp_path)
    readers: dict[str, pc.Reader] = {_PORTABLE_ID: _portable_reader()}
    monkeypatch.setattr(pc, "listing", lambda _ws: dict(readers))
    monkeypatch.setattr(pc, "get_reader", lambda _ws, key: readers.get(key))
    monkeypatch.setattr(pc, "open_reader", lambda *_args, **_kw: tmp_path)
    monkeypatch.setattr(
        pc,
        "search",
        lambda _root, alias, _client, query, **_kw: {
            "status": "OK",
            "library_id": alias,
            "generation": "a" * 64,
            "hits": [{"rank": 1, "score": 0.9, "occurrence_id": "occ_" + "1" * 32}],
        },
    )
    policy = PersonalMcpSessionPolicy(
        "sess-unrestricted",
        allow_all_registered=True,
        allowed_portable_library_ids=frozenset({_PORTABLE_ID}),
    )
    client = object()

    listed = personal_delivery._invoke_personal_mcp_operation(
        env["state"], client, None, "library_list", {}, session_policy=policy,
    )
    assert {item["library_id"] for item in listed["libraries"]} == {
        env["lib_allowed"], env["lib_other"], _PORTABLE_ID,
    }
    searched = personal_delivery._invoke_personal_mcp_operation(
        env["state"], client, None, "library_search", {"library_id": _PORTABLE_ID, "query": "dog"},
        session_policy=policy,
    )
    assert searched["status"] == "OK"
    assert searched["library_id"] == _PORTABLE_ID
    assert searched["hits"][0]["occurrence_id"] == "occ_" + "1" * 32

    readers.clear()
    after_list = personal_delivery._invoke_personal_mcp_operation(
        env["state"], client, None, "library_list", {}, session_policy=policy,
    )
    assert _PORTABLE_ID not in {item["library_id"] for item in after_list["libraries"]}
    revoked_status = personal_delivery._invoke_personal_mcp_operation(
        env["state"], client, None, "library_status", {"library_id": _PORTABLE_ID},
        session_policy=policy,
    )
    assert revoked_status["status"] == "ERROR"
    assert revoked_status["error_code"] in {"LIBRARY_UNAUTHORIZED", "LIBRARY_SCOPE_DENIED"}
    assert "Secret Portable" not in json.dumps(revoked_status)
    assert "OFFLINE" not in json.dumps(revoked_status)


def test_wildcard_policy_denies_portable_in_dispatch_and_management(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    env = _setup_workspace(tmp_path)
    monkeypatch.setattr(pc, "listing", lambda _ws: {_PORTABLE_ID: _portable_reader()})
    monkeypatch.setattr(pc, "get_reader", lambda _ws, key: _portable_reader() if key == _PORTABLE_ID else None)
    config_path = _write_management_config(env["workspace"], {"collection_read": True})
    col_id = _seed_portable_collection(env["state"], _PORTABLE_ID, "Wildcard Portable")
    policy = PersonalMcpSessionPolicy(
        "sess-wild",
        allow_all_registered=True,
        allow_frame_bytes=True,
        allow_collection_read=True,
    )

    view = SimpleNamespace(state=env["state"], registry=None)
    ctx_visual = SimpleNamespace(
        operation="library_filmstrip", args={"library_id": _PORTABLE_ID}, session_policy=policy,
    )
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        portable_mcp.dispatch(view, [], ctx_visual)
    ctx_status = SimpleNamespace(
        operation="library_status", args={"library_id": _PORTABLE_ID}, session_policy=policy,
    )
    assert portable_mcp.dispatch(view, [], ctx_status) is None

    service = SimpleNamespace(state=env["state"], allowed=None, client=object())
    manager = Management(service, policy, config_path)
    assert manager.read()["collections"] == []
    assert manager.read(collection_id=col_id) == {
        "status": "ERROR",
        "error_code": "COLLECTION_NOT_FOUND",
    }
