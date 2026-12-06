import pytest

from vip_fvs.hybrid_retrieval import DensePointHit, fuse_hybrid, HybridUnavailable
from vip_fvs.lexical_sidecar import LexicalHit, LexicalScope


def _scope():
    return LexicalScope("g", "r", "POINT", "s")


def _dense(key, rank, scope=None):
    value = scope or _scope()
    return DensePointHit(key, rank, "dense-payload", value.generation_id,
                         value.revision_id, value.representation,
                         value.semantic_space_id, exact_term=(rank == 1))


def _lex(key, rank):
    return LexicalHit(key, "r", "occ-" + key, rank * 10, 1, 90000, 0,
                      "exact term", "fixture", "a" * 64, rank)


def test_rrf_uses_k60_deduplicates_within_channel_and_preserves_exact_term():
    results = fuse_hybrid((_dense("a", 1), _dense("a", 2), _dense("b", 2)),
                          (_lex("b", 1), _lex("a", 2)), expected_scope=_scope())
    assert results[0].point_key == "a"
    assert results[0].score == pytest.approx(1 / 61 + 1 / 62)
    assert results[0].exact_term is True
    assert results[0].channel_ranks == (("DENSE", 1), ("LEXICAL_FTS5", 2))


def test_fusion_rejects_cross_generation_or_space_and_never_averages_vectors():
    with pytest.raises(HybridUnavailable):
        fuse_hybrid((_dense("a", 1, LexicalScope("other", "r", "POINT", "s")),),
                    (), expected_scope=_scope())


def test_absent_or_empty_lexical_channel_preserves_dense_only_ordering():
    results = fuse_hybrid((_dense("b", 2), _dense("a", 1)), (), expected_scope=_scope())
    assert tuple(item.point_key for item in results) == ("a", "b")
    assert results[0].channel_ranks == (("DENSE", 1),)
    assert results[0].score == pytest.approx(1 / 61)
