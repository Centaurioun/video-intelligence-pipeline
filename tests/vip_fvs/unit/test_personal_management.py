import pytest
from vip_fvs import mcp_server
from vip_fvs.collections import CollectionStore


def test_collection_arguments():
    args = dict(library_ids=["a"], english_query="barre", reviewed_refs=["a"*32], title="Practice")
    assert mcp_server._valid_arguments("collection_save", args)
    assert not mcp_server._valid_arguments("collection_save", dict(args, path="/tmp"))
    assert not mcp_server._valid_arguments("collection_save", dict(args, reviewed_refs=[]))


def test_atomic_collection_failure(tmp_path):
    store = CollectionStore(tmp_path/"test.db")
    try:
        with pytest.raises(ValueError):
            with store.atomic_batch():
                store.create("First")
                store.create("  ")
        assert not store.list_collections()
    finally:
        store.close()


def test_registered_folder_is_pinned_and_denies_replacement(tmp_path):
    from vip_fvs.personal_folder_access import pinned_folder
    root = tmp_path / "media"
    root.mkdir()
    rule = {"path": str(root), "device": root.stat().st_dev, "inode": root.stat().st_ino}
    assert pinned_folder(rule, tmp_path/"state", None) == root
    root.rename(tmp_path/"former")
    root.mkdir()
    with pytest.raises(ValueError):
        pinned_folder(rule, tmp_path/"state", None)


def test_index_tools_reject_client_paths_and_missing_job():
    assert mcp_server._valid_arguments("library_register", dict(folder="studio"))
    assert not mcp_server._valid_arguments("library_register", dict(folder="../studio"))
    assert not mcp_server._valid_arguments("library_index", dict(library_id="x", path="/tmp"))
    assert not mcp_server._valid_arguments("library_cancel", dict(library_id="x"))


def test_management_cli_routes():
    from vip_fvs.personal_mcp_cli import parse
    assert parse(["folders"]) == ("library_folders", {"page": 1})
    assert parse(["register", "studio"]) == ("library_register", {"folder": "studio"})
    assert parse(["collections"]) == ("collection_list", {"page": 1})
    assert parse(["collection", "id"]) == ("collection_detail", {"collection_id": "id"})
    assert parse(["cancel", "lib", "job"]) == ("library_cancel", {"library_id":"lib","job_id":"job"})


def test_registration_revoked_without_calling_bridge(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from vip_fvs import personal_index_control as pm
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir()
    media = tmp_path / "media"
    media.mkdir()
    config = tmp_path / "config.json"
    rule = dict(path=str(media), device=media.stat().st_dev, inode=media.stat().st_ino, register=True)
    config.write_text(json.dumps({"folders":{"studio":rule}}))
    config.chmod(0o600)
    service = SimpleNamespace(state=state, allowed=None)
    calls = []
    def create(root, operation, args):
        calls.append((operation,args))
        db=PersonalLibraryRegistry(root/"registry")
        try:
            item=db.create("studio",args["path"])
            return dict(status="OK",library_id=item.library_id)
        finally:
            db.close()
    monkeypatch.setattr(pm, "desktop_call", create)
    result = pm.folder_operation(pm.FolderManager(service, None, config), "library_register", folder="studio")
    assert result["created"] and result["requires_session_refresh"]
    assert calls == [("library_create", {"path":str(media)})]
    config.write_text("{}")
    assert pm.folder_operation(pm.FolderManager(service, None, config), "library_register", folder="studio")["status"] == "ERROR"
    assert len(calls)==1


def test_index_does_not_start_while_previous_writer_is_draining(tmp_path):
    import fcntl
    from vip_fvs.personal_index_control import writer_busy
    assert not writer_busy(tmp_path)
    with (tmp_path/"preparation.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert writer_busy(tmp_path)
    assert not writer_busy(tmp_path)
