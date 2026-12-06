import hashlib
import sqlite3

import pytest

from vip_fvs.lexical_sidecar import (
    LexicalScope, LexicalSidecar, LexicalSourceRecord,
    SidecarUnavailable, stable_point_key,
)


def _scope():
    return LexicalScope("gen-a", "rev-a", "POINT", "space-a")


def _record(key="point-a", text="Arabesque dancer", state="ACTIVE"):
    occurrence = key
    point_key = stable_point_key(generation_id="gen-a", source_revision_id="rev-a",
                                 occurrence_id=occurrence, sample_pts=9000,
                                 timebase_num=1, timebase_den=90000,
                                 selected_stream_index=0, semantic_space_id="space-a")
    return LexicalSourceRecord(point_key, "rev-a", occurrence, 9000, 1, 90000, 0,
                               text, "fixture-manifest", hashlib.sha256(text.encode()).hexdigest(), state)


def test_sidecar_restarts_deterministically_and_binds_scope(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    sidecar = LexicalSidecar(path, _scope())
    sidecar.rebuild((_record(),))
    expected = sidecar.search("arabesque", limit=10)
    reopened = LexicalSidecar(path, _scope())
    assert reopened.search("arabesque", limit=10) == expected
    assert expected[0].point_key == _record().point_key


def test_absent_or_valid_empty_sidecar_means_dense_only(tmp_path):
    path = tmp_path / "missing.sqlite3"
    assert LexicalSidecar(path, _scope()).search("dance", limit=5) == ()
    sidecar = LexicalSidecar(path, _scope())
    sidecar.rebuild(())
    assert sidecar.search("dance", limit=5) == ()


def test_mismatch_corruption_and_bad_fts_query_fail_closed(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    LexicalSidecar(path, _scope()).rebuild((_record(),))
    with pytest.raises(SidecarUnavailable):
        LexicalSidecar(path, LexicalScope("gen-b", "rev-a", "POINT", "space-a")).search("dance", limit=5)
    with pytest.raises(ValueError):
        LexicalSidecar(path, _scope()).search('" OR *', limit=5)
    path.write_bytes(b"not sqlite")
    with pytest.raises(SidecarUnavailable):
        LexicalSidecar(path, _scope()).search("dance", limit=5)


def test_payload_tampering_is_detected_before_sparse_hits_escape(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    LexicalSidecar(path, _scope()).rebuild((_record(),))
    with sqlite3.connect(path) as db:
        db.execute("UPDATE lexical SET text='tampered' WHERE point_key=?", (_record().point_key,))
    with pytest.raises(SidecarUnavailable, match="PAYLOAD_DIGEST"):
        LexicalSidecar(path, _scope()).search("tampered", limit=5)


def test_rebuild_rejects_noncanonical_point_key_and_other_revision(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    bad = LexicalSourceRecord("unstable-ref", "rev-a", "occ-a", 9000, 1, 90000, 0,
                              "term", "manifest", hashlib.sha256(b"term").hexdigest())
    with pytest.raises(SidecarUnavailable, match="POINT_KEY"):
        LexicalSidecar(path, _scope()).rebuild((bad,))
    with pytest.raises(SidecarUnavailable, match="SCOPE"):
        LexicalSidecar(path, _scope()).rebuild((_record(), LexicalSourceRecord(
            "x", "rev-b", "occ-b", 1, 1, 1, 0, "term", "manifest",
            hashlib.sha256(b"term").hexdigest())))


def test_lifecycle_excludes_inactive_and_keys_include_source_native_identity(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    sidecar = LexicalSidecar(path, _scope())
    sidecar.rebuild((_record(), _record("point-b", "Arabesque deleted", "DELETED")))
    results = sidecar.search("arabesque", limit=10)
    assert tuple(item.point_key for item in results) == (_record().point_key,)
    identity = dict(generation_id="gen-a", source_revision_id="rev-a", occurrence_id="occ-a",
                    sample_pts=9000, timebase_num=1, timebase_den=90000,
                    selected_stream_index=0, semantic_space_id="space-a")
    key = stable_point_key(**identity)
    assert key == stable_point_key(**identity)
    assert key != stable_point_key(**{**identity, "sample_pts": 9001})
    assert key != stable_point_key(**{**identity, "generation_id": "gen-b"})
    with pytest.raises(ValueError, match="POINT_ONLY"):
        stable_point_key(**{**identity, "representation": "VIDEO_WINDOW"})
