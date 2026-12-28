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
