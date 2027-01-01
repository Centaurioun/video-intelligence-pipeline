"""Generated collection fixtures exercise revocation at the MCP delivery boundary."""
from contextlib import closing
from dataclasses import replace
from types import SimpleNamespace

import pytest
from _personal_frame_evidence_test_helpers import (
    make_fake_frame_generation,
    setup_synthetic_frame_library,
)

from vip_fvs import personal_library_publication, personal_management, portable_catalog
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.collections import CollectionStore
from vip_fvs.personal_shortlist import shortlist


@pytest.fixture
def live_collection(tmp_path, monkeypatch):
    fx = replace(setup_synthetic_frame_library(tmp_path, monkeypatch), wf_early="a" * 64)
    manifest, identity, snapshot = make_fake_frame_generation(fx)
    identity.video_generation_id = "c" * 64
    identity.video_revision_id = "d" * 64
    identity.video_space_id = "space-synthetic-v1"
    identity.video_policy_id = "policy-synthetic-v1"
    identity.runtime_identity = "synthetic"
    monkeypatch.setattr(personal_library_publication, "completed_generation_with_inventory",
                        lambda *_: (manifest, identity, snapshot))
    monkeypatch.setattr(personal_library_publication, "completed_generation", lambda *_: (manifest, identity))

    path = tmp_path / "management.json"
    path.write_text('{"collection_read": true, "collection_write": true}')
    path.chmod(0o600)
    policy = PersonalMcpSessionPolicy(
        "test", allowed_library_ids={fx.lib_id}, allow_collection_read=True, allow_collection_write=True,
    )
    service = SimpleNamespace(state=fx.state, allowed=fx.media, client=None)
    manager = personal_management.Management(service, policy, path)

    def search(**kwargs):
        assert kwargs["library_id"] == fx.lib_id
        hit = dict(
            source_sha256=fx.source_sha, occurrence_id=fx.occ_id, window_fingerprint=fx.wf_early,
            rank=1, score=0.8, evidence_class="MATCHED", stream_index=0, start_pts=0,
            end_pts_exclusive=30, timebase_num=1, timebase_den=30,
        )
        return dict(status="OK", generation=fx.gen_sha, hits=[hit])

    query = dict(library_ids=[fx.lib_id], english_query="barre")
    review_ref = shortlist(search, **query)["hits"][0]["review_ref"]
    args = dict(title="Private picks", reviewed_refs=[review_ref], **query)
    return manager, fx.state / fx.lib_id, search, args


def _revoke_after(operation, path):
    def revoking(*args, **kwargs):
        result = operation(*args, **kwargs)
        path.write_text("{}")
        return result

    return revoking


def _revoke_after_store_call(monkeypatch, name, path):
    monkeypatch.setattr(CollectionStore, name, _revoke_after(getattr(CollectionStore, name), path))


@pytest.mark.parametrize("detail", [False, True])
@pytest.mark.parametrize("root_scoped", [False, True])
def test_collection_read_withholds_result_when_live_binding_revoked(
    live_collection, monkeypatch, detail, root_scoped,
):
    manager, binding, search, args = live_collection
    if root_scoped:
        monkeypatch.setattr(portable_catalog, "listing", lambda *_: pytest.fail("portable lookup"))
    else:
        manager.service.allowed = None
    saved = manager.write(search, **args)
    collection_id = saved["collection_id"] if detail else None
    result = manager.read(collection_id)
    if detail:
        assert result["hits"][0]["library_id"] == binding.name
    else:
        assert result["total"] == 1
    _revoke_after_store_call(monkeypatch, "list_window_references", binding)
    assert manager.read(collection_id) == {"status": "ERROR", "error_code": "COLLECTION_ACCESS_DENIED"}


def test_collection_read_keeps_authorized_offline_library(live_collection):
    manager, _, search, args = live_collection
    saved = manager.write(search, **args)
    manager.service.allowed.rmdir()
    assert manager.read(saved["collection_id"])["title"] == "Private picks"


@pytest.mark.parametrize("stage", ["search", "list_collections", "add_window_reference"])
@pytest.mark.parametrize("grant, code", [("live", "LIBRARY_SCOPE_DENIED"), ("write", "COLLECTION_ACCESS_DENIED")])
def test_collection_save_does_not_persist_after_revocation(live_collection, monkeypatch, stage, grant, code):
    manager, binding, search, args = live_collection
    path = binding if grant == "live" else manager.path
    if stage == "search":
        save_search = _revoke_after(search, path)
    else:
        _revoke_after_store_call(monkeypatch, stage, path)
        save_search = search
    if stage != "add_window_reference":
        monkeypatch.setattr(CollectionStore, "create", lambda *_: pytest.fail("write after revocation"))

    result = personal_management.collection_call(manager.write, search=save_search, **args)
    assert result == {"status": "ERROR", "error_code": code}
    with closing(CollectionStore(binding.parent / "collections.sqlite3")) as store:
        assert store.list_collections() == ()


def test_collection_save_withholds_search_diagnostics_after_write_revocation(live_collection):
    manager, _, _, args = live_collection

    def offline(**kwargs):
        return dict(status="ERROR", error_code="LIBRARY_OFFLINE")

    assert manager.write(offline, **args)["error_code"] == "LIBRARY_OFFLINE"
    result = manager.write(_revoke_after(offline, manager.path), **args)
    assert result == {"status": "ERROR", "error_code": "COLLECTION_ACCESS_DENIED"}


def test_collection_retry_withholds_existing_id_after_live_revocation(live_collection, monkeypatch):
    manager, binding, search, args = live_collection
    assert manager.write(search, **args)["created"] is True
    assert manager.write(search, **args)["created"] is False
    _revoke_after_store_call(monkeypatch, "list_window_references", binding)
    assert manager.write(search, **args) == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
