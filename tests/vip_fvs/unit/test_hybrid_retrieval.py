from itertools import permutations

import pytest

from vip_fvs.hybrid_retrieval import (
    DensePointHit, HybridStatus, HybridUnavailable, fuse_hybrid,
)
from vip_fvs.lexical_sidecar import (
    LexicalHit, LexicalScope, LexicalSearchResult, LexicalSidecar, LexicalSourceRecord,
    PointIdentity, SidecarState, stable_point_key,
)

SNAPSHOT = "a" * 64


def _scope(generation="g", revision="r", space="s", runtime="rt"):
    return LexicalScope(generation, revision, "POINT", space, runtime)


def _identity(scope=None, occurrence="occ-a", pts=10):
    scope = scope or _scope()
    return PointIdentity(scope.generation_id, scope.revision_id, scope.representation,
                         scope.semantic_space_id, scope.runtime_identity, occurrence,
                         pts, 1, 25, 0, "VERIFIED", "VERIFIED")


def _dense(identity=None, rank=1, query="original"):
    return DensePointHit(identity or _identity(), rank, "dense-payload", query)


def _lexical_result(tmp_path, scope=None, snapshot=SNAPSHOT, text="arabesque dancer"):
    scope = scope or _scope()
    identity = _identity(scope)
    record = LexicalSourceRecord(stable_point_key(identity), identity, text,
                                 "manifest", "b" * 64)
    sidecar = LexicalSidecar(tmp_path / "lexical.sqlite3", scope, snapshot)
    sidecar.rebuild((record,))
    return sidecar.search("arabesque dancer", limit=5,
                          exact_terms=("arabesque",),
                          exact_term_provenance="catalog-v2")


def test_rrf_k60_preserves_exact_match_channel_and_query_provenance(tmp_path):
    scope = _scope()
    lexical = _lexical_result(tmp_path, scope)
    result = fuse_hybrid((_dense(_identity(scope), 1),), lexical,
                         expected_scope=scope, expected_metadata_snapshot_id=SNAPSHOT)
    candidate = result.candidates[0]
    assert result.status is HybridStatus.HYBRID
    assert candidate.score == pytest.approx(1 / 61 + 1 / 61)
    assert candidate.exact_term_matches == ("arabesque",)
    assert candidate.exact_term_provenance == (("arabesque", "catalog-v2"),)
    assert candidate.channel_ranks == (("DENSE", 1), ("LEXICAL_FTS5", 1))
    assert candidate.query_provenance == (("DENSE", "original"), ("LEXICAL_FTS5", "arabesque dancer"))


def test_cross_generation_space_and_runtime_lexical_scope_are_refused(tmp_path):
    for foreign in (_scope(generation="g2"), _scope(space="s2"), _scope(runtime="rt2")):
        lexical = _lexical_result(tmp_path / (foreign.generation_id + foreign.semantic_space_id + foreign.runtime_identity), foreign)
        with pytest.raises(HybridUnavailable):
            fuse_hybrid((), lexical, expected_scope=_scope(), expected_metadata_snapshot_id=SNAPSHOT)


def test_dense_opaque_key_and_mismatched_point_identity_are_refused(tmp_path):
    with pytest.raises((TypeError, ValueError)):
        DensePointHit("opaque-session-ref", 1, "payload", "query")
    scope = _scope()
    foreign_identity = _identity(_scope(space="s2"))
    with pytest.raises(HybridUnavailable):
        fuse_hybrid((_dense(foreign_identity),),
                    LexicalSearchResult(SidecarState.ABSENT, scope, SNAPSHOT, "q", ()),
                    expected_scope=scope, expected_metadata_snapshot_id=SNAPSHOT)


def test_retained_hit_after_metadata_update_and_deleted_snapshot_cannot_contribute(tmp_path):
    scope = _scope()
    stale = _lexical_result(tmp_path, scope, SNAPSHOT)
    unavailable = LexicalSearchResult(SidecarState.UNAVAILABLE, scope, "c" * 64, "q", (), "SNAPSHOT_STALE")
    with pytest.raises(HybridUnavailable):
        fuse_hybrid((), stale, expected_scope=scope,
                    expected_metadata_snapshot_id="c" * 64)
    with pytest.raises(HybridUnavailable):
        fuse_hybrid((), unavailable, expected_scope=scope,
                    expected_metadata_snapshot_id="c" * 64)


def test_dense_sparse_and_hybrid_states_are_distinct_and_deterministic(tmp_path):
    scope = _scope()
    absent = LexicalSearchResult(SidecarState.ABSENT, scope, SNAPSHOT, "q", ())
    empty = LexicalSearchResult(SidecarState.EMPTY, scope, SNAPSHOT, "q", ())
    dense = (_dense(_identity(scope), 2),)
    assert fuse_hybrid(dense, absent, expected_scope=scope,
                       expected_metadata_snapshot_id=SNAPSHOT).status is HybridStatus.DENSE_ONLY
    assert fuse_hybrid(dense, empty, expected_scope=scope,
                       expected_metadata_snapshot_id=SNAPSHOT).status is HybridStatus.DENSE_ONLY
    lexical = _lexical_result(tmp_path, scope)
    assert fuse_hybrid((), lexical, expected_scope=scope,
                       expected_metadata_snapshot_id=SNAPSHOT).status is HybridStatus.SPARSE_ONLY
    assert fuse_hybrid(dense, lexical, expected_scope=scope,
                       expected_metadata_snapshot_id=SNAPSHOT).status is HybridStatus.HYBRID


def test_duplicate_rank_handling_selects_best_valid_rank_independent_of_order(tmp_path):
    identity = _identity()
    empty = LexicalSearchResult(SidecarState.EMPTY, _scope(), SNAPSHOT, "q", ())
    first = fuse_hybrid((_dense(identity, 5), _dense(identity, 1)), empty,
                        expected_scope=_scope(), expected_metadata_snapshot_id=SNAPSHOT)
    reverse = fuse_hybrid((_dense(identity, 1), _dense(identity, 5)), empty,
                          expected_scope=_scope(), expected_metadata_snapshot_id=SNAPSHOT)
    assert first.candidates == reverse.candidates
    assert first.candidates[0].score == pytest.approx(1 / 61)


def test_equal_rank_conflicting_duplicates_are_refused_in_both_orders():
    identity = _identity()
    first = DensePointHit(identity, 1, "payload-a", "query-a", ("arabesque",), "catalog-a")
    second = DensePointHit(identity, 1, "payload-b", "query-b", ("tendu",), "catalog-b")
    empty = LexicalSearchResult(SidecarState.EMPTY, _scope(), SNAPSHOT, "q", ())
    for contributions in ((first, second), (second, first)):
        with pytest.raises(HybridUnavailable):
            fuse_hybrid(contributions, empty, expected_scope=_scope(),
                        expected_metadata_snapshot_id=SNAPSHOT)

    lexical_first = LexicalHit(stable_point_key(identity), identity, SNAPSHOT,
                               "Arabesque", "manifest", "b" * 64, 1,
                               "query-a", ("arabesque",), "catalog-a")
    lexical_second = LexicalHit(stable_point_key(identity), identity, SNAPSHOT,
                                "Arabesque", "manifest", "b" * 64, 1,
                                "query-b", ("tendu",), "catalog-b")
    for hits in ((lexical_first, lexical_second), (lexical_second, lexical_first)):
        result = LexicalSearchResult(SidecarState.AVAILABLE, _scope(), SNAPSHOT,
                                     "q", hits)
        with pytest.raises(HybridUnavailable):
            fuse_hybrid((), result, expected_scope=_scope(),
                        expected_metadata_snapshot_id=SNAPSHOT)


@pytest.mark.parametrize("order", tuple(permutations((0, 1, 2))))
def test_nonwinning_equal_rank_dense_conflicts_are_refused_in_every_order(order):
    identity = _identity()
    contributions = (
        DensePointHit(identity, 2, "payload-a", "query-a", ("arabesque",), "catalog-a"),
        DensePointHit(identity, 2, "payload-b", "query-b", ("tendu",), "catalog-b"),
        DensePointHit(identity, 1, "best-payload", "best-query"),
    )
    empty = LexicalSearchResult(SidecarState.EMPTY, _scope(), SNAPSHOT, "q", ())
    with pytest.raises(HybridUnavailable, match="^HYBRID_CONFLICTING_EQUAL_RANK_DENSE_DUPLICATE$"):
        fuse_hybrid(tuple(contributions[index] for index in order), empty,
                    expected_scope=_scope(), expected_metadata_snapshot_id=SNAPSHOT)


@pytest.mark.parametrize("order", tuple(permutations((0, 1, 2))))
def test_nonwinning_equal_rank_lexical_conflicts_are_refused_in_every_order(order):
    identity = _identity()
    point_key = stable_point_key(identity)
    contributions = (
        LexicalHit(point_key, identity, SNAPSHOT, "Arabesque", "manifest", "b" * 64,
                   2, "query-a", ("arabesque",), "catalog-a"),
        LexicalHit(point_key, identity, SNAPSHOT, "Arabesque", "manifest", "b" * 64,
                   2, "query-b", ("tendu",), "catalog-b"),
        LexicalHit(point_key, identity, SNAPSHOT, "Arabesque", "manifest", "b" * 64,
                   1, "best-query"),
    )
    result = LexicalSearchResult(SidecarState.AVAILABLE, _scope(), SNAPSHOT, "q",
                                 tuple(contributions[index] for index in order))
    with pytest.raises(HybridUnavailable, match="^HYBRID_CONFLICTING_EQUAL_RANK_LEXICAL_DUPLICATE$"):
        fuse_hybrid((), result, expected_scope=_scope(),
                    expected_metadata_snapshot_id=SNAPSHOT)


def test_equivalent_equal_rank_duplicates_are_idempotent():
    identity = _identity()
    hit = DensePointHit(identity, 1, "same-payload", "same-query")
    empty = LexicalSearchResult(SidecarState.EMPTY, _scope(), SNAPSHOT, "q", ())
    single = fuse_hybrid((hit,), empty, expected_scope=_scope(),
                         expected_metadata_snapshot_id=SNAPSHOT)
    duplicate = fuse_hybrid((hit, hit), empty, expected_scope=_scope(),
                            expected_metadata_snapshot_id=SNAPSHOT)
    assert duplicate == single


def test_exact_evidence_from_discarded_rank_is_not_reported():
    identity = _identity()
    preferred = DensePointHit(identity, 1, "payload", "query-a")
    discarded = DensePointHit(identity, 2, "payload", "query-b", ("tendu",), "source-B")
    empty = LexicalSearchResult(SidecarState.EMPTY, _scope(), SNAPSHOT, "q", ())
    result = fuse_hybrid((preferred, discarded), empty, expected_scope=_scope(),
                         expected_metadata_snapshot_id=SNAPSHOT)
    assert result.candidates[0].exact_term_matches == ()
    assert result.candidates[0].exact_term_provenance == ()


def test_exact_term_assertions_retain_their_individual_provenance(tmp_path):
    scope = _scope()
    identity = _identity(scope)
    dense = DensePointHit(identity, 1, "dense", "dense query", ("tendu",), "source-A")
    record = LexicalSourceRecord(stable_point_key(identity), identity, "Arabesque",
                                 "manifest", "b" * 64)
    sidecar = LexicalSidecar(tmp_path / "lexical.sqlite3", scope, SNAPSHOT)
    sidecar.rebuild((record,))
    lexical = sidecar.search("arabesque", limit=5, exact_terms=("arabesque",),
                             exact_term_provenance="source-B")
    result = fuse_hybrid((dense,), lexical, expected_scope=scope,
                         expected_metadata_snapshot_id=SNAPSHOT)
    assert result.candidates[0].exact_term_provenance == (
        ("arabesque", "source-B"), ("tendu", "source-A")
    )


def test_dense_and_sparse_same_key_must_have_identical_full_identity(tmp_path):
    scope = _scope()
    lexical = _lexical_result(tmp_path, scope)
    foreign = _identity(scope, occurrence="occ-a", pts=11)
    # Same arbitrary key is impossible through the typed constructor. A real
    # disagreement in identity therefore yields distinct stable candidates.
    dense = _dense(foreign)
    result = fuse_hybrid((dense,), lexical, expected_scope=scope,
                         expected_metadata_snapshot_id=SNAPSHOT)
    assert len(result.candidates) == 2
    assert {item.point_key for item in result.candidates} == {
        stable_point_key(foreign), lexical.hits[0].point_key,
    }
