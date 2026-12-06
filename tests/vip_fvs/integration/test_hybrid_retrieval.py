import hashlib

from vip_fvs.hybrid_retrieval import DensePointHit, HybridStatus, fuse_hybrid
from vip_fvs.lexical_sidecar import (
    LexicalScope, LexicalSidecar, LexicalSourceRecord, PointIdentity, stable_point_key,
)


def test_reopened_sidecar_fuses_only_same_scoped_pts_identity(tmp_path):
    scope = LexicalScope("generation", "revision", "POINT", "space", "profile-v1")
    identity = PointIdentity("generation", "revision", "POINT", "space", "profile-v1",
                             "occurrence", 9000, 1, 90000, 0, "VERIFIED", "VERIFIED")
    key = stable_point_key(identity)
    text = "Arabesque dancer"
    record = LexicalSourceRecord(key, identity, text, "manifest:fixture",
                                 hashlib.sha256(text.encode()).hexdigest())
    sidecar = LexicalSidecar(tmp_path / "lexical.sqlite3", scope, "a" * 64)
    sidecar.rebuild((record,))
    lexical = LexicalSidecar(tmp_path / "lexical.sqlite3", scope, "a" * 64).search(
        "arabesque", limit=5, exact_terms=("arabesque",),
        exact_term_provenance="builtin-exploratory-v2")
    dense = DensePointHit(identity, 2, object(), "original query")
    result = fuse_hybrid((dense,), lexical, expected_scope=scope,
                         expected_metadata_snapshot_id="a" * 64)
    assert result.status is HybridStatus.HYBRID
    assert result.candidates[0].point_key == key
    assert result.candidates[0].identity == identity
    assert result.candidates[0].source_identity == (
        "revision", "occurrence", 9000, 1, 90000, 0)
    assert result.candidates[0].channel_ranks == (("DENSE", 2), ("LEXICAL_FTS5", 1))
