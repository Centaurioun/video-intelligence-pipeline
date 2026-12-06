import hashlib

from vip_fvs.hybrid_retrieval import DensePointHit, fuse_hybrid
from vip_fvs.lexical_sidecar import LexicalScope, LexicalSidecar, LexicalSourceRecord, stable_point_key


def test_reopened_fts5_sidecar_contributes_source_attributed_points_to_rrf(tmp_path):
    scope = LexicalScope("generation", "revision", "POINT", "space")
    identity = dict(generation_id="generation", source_revision_id="revision",
                    occurrence_id="occurrence", sample_pts=9000, timebase_num=1,
                    timebase_den=90000, selected_stream_index=0, semantic_space_id="space")
    key = stable_point_key(**identity)
    text = "Arabesque dancer"
    source = LexicalSourceRecord(key, "revision", "occurrence", 9000, 1, 90000, 0,
                                 text, "manifest:fixture", hashlib.sha256(text.encode()).hexdigest())
    path = tmp_path / "sidecar.sqlite3"
    LexicalSidecar(path, scope).rebuild((source,))
    lexical = LexicalSidecar(path, scope).search("arabesque", limit=5)
    dense = DensePointHit(key, 2, object(), "generation", "revision", "POINT", "space")
    result = fuse_hybrid((dense,), lexical, expected_scope=scope)
    assert result[0].point_key == key
    assert result[0].source_identity == ("revision", "occurrence", 9000, 1, 90000, 0)
    assert result[0].channel_ranks == (("DENSE", 2), ("LEXICAL_FTS5", 1))
