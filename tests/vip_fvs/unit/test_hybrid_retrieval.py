"""Unit tests for validated hybrid dense + FTS5 RRF fusion (B21/B22)."""
from __future__ import annotations

import pytest

from vip_fvs.hybrid_retrieval import (
    RRF_K,
    DensePointHit,
    HybridStatus,
    HybridUnavailable,
    fuse_hybrid,
)
from vip_fvs.lexical_sidecar import (
    LexicalHit,
    LexicalScope,
    LexicalSearchResult,
    PointIdentity,
    SidecarState,
    stable_point_key,
)

_SNAPSHOT_A = "a" * 64
_SNAPSHOT_B = "b" * 64


def _scope(gen: str = "g1", rev: str = "rev-1") -> LexicalScope:
    return LexicalScope(
        generation_id=gen,
        revision_id=rev,
        representation="POINT",
        semantic_space_id="space-1",
        runtime_identity="runtime-1",
    )


def _identity(pts: int, *, occ: str = "occ-1", rev: str = "rev-1") -> PointIdentity:
    return PointIdentity(
        generation_id="g1",
        source_revision_id=rev,
        representation="POINT",
        semantic_space_id="space-1",
        runtime_identity="runtime-1",
        occurrence_id=occ,
        source_sample_pts=pts,
        source_timebase_num=1,
        source_timebase_den=30,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
    )


def _lex_hit(
    identity: PointIdentity,
    rank: int,
    *,
    query: str = "plié",
    snapshot: str = _SNAPSHOT_A,
    exact_terms: tuple[str, ...] = ("plié",),
    exact_prov: str | None = "terminology:ALIAS:plie",
) -> LexicalHit:
    return LexicalHit(
        point_key=stable_point_key(identity),
        identity=identity,
        metadata_snapshot_id=snapshot,
        text="ballet plié at barre",
        provenance_ref="prov-1",
        source_digest="c" * 64,
        rank=rank,
        query=query,
        exact_term_matches=exact_terms,
        exact_term_provenance=exact_prov,
    )


def test_fuse_hybrid_combines_ranks_with_rrf_k60_and_preserves_provenance() -> None:
    scope = _scope()
    id_shared = _identity(100, occ="occ-1")
    id_dense_only = _identity(200, occ="occ-2")
    id_lex_only = _identity(300, occ="occ-3")

    dense_hits = (
        DensePointHit(id_shared, rank=2, payload={"dense_score": 0.7}, query="plie"),
        DensePointHit(id_dense_only, rank=1, payload={"dense_score": 0.9}, query="plie"),
    )
    lexical_result = LexicalSearchResult(
        state=SidecarState.AVAILABLE,
        scope=scope,
        metadata_snapshot_id=_SNAPSHOT_A,
        query="plie",
        hits=(
            _lex_hit(id_shared, rank=1),
            _lex_hit(id_lex_only, rank=2, exact_terms=(), exact_prov=None),
        ),
    )

    result = fuse_hybrid(
        dense_hits,
        lexical_result,
        expected_scope=scope,
        expected_metadata_snapshot_id=_SNAPSHOT_A,
    )

    assert result.status is HybridStatus.HYBRID
    assert result.candidates[0].identity == id_shared
    assert result.candidates[0].score == pytest.approx(1.0 / (RRF_K + 2) + 1.0 / (RRF_K + 1))
    assert result.candidates[0].channel_ranks == (("DENSE", 2), ("LEXICAL_FTS5", 1))
    assert result.candidates[0].exact_term_matches == ("plié",)
    assert result.candidates[0].exact_term_provenance == (("plié", "terminology:ALIAS:plie"),)


def test_fuse_hybrid_status_modes_dense_only_sparse_only_and_no_match() -> None:
    scope = _scope()
    id_a = _identity(100)

    dense_only = fuse_hybrid(
        (DensePointHit(id_a, rank=1, payload=None, query="plie"),),
        LexicalSearchResult(SidecarState.ABSENT, scope, _SNAPSHOT_A, "plie", ()),
        expected_scope=scope,
        expected_metadata_snapshot_id=_SNAPSHOT_A,
    )
    assert dense_only.status is HybridStatus.DENSE_ONLY

    sparse_only = fuse_hybrid(
        (),
        LexicalSearchResult(SidecarState.AVAILABLE, scope, _SNAPSHOT_A, "plie", (_lex_hit(id_a, rank=1),)),
        expected_scope=scope,
        expected_metadata_snapshot_id=_SNAPSHOT_A,
    )
    assert sparse_only.status is HybridStatus.SPARSE_ONLY

    no_match = fuse_hybrid(
        (),
        LexicalSearchResult(SidecarState.EMPTY, scope, _SNAPSHOT_A, "plie", ()),
        expected_scope=scope,
        expected_metadata_snapshot_id=_SNAPSHOT_A,
    )
    assert no_match.status is HybridStatus.NO_MATCH
    assert no_match.candidates == ()


def test_fuse_hybrid_deduplicates_channel_best_rank_and_rejects_conflicting_equal_rank() -> None:
    scope = _scope()
    id_a = _identity(100)
    empty_lex = LexicalSearchResult(SidecarState.EMPTY, scope, _SNAPSHOT_A, "plie", ())

    deduped = fuse_hybrid(
        (
            DensePointHit(id_a, rank=3, payload={"v": 3}, query="plie"),
            DensePointHit(id_a, rank=1, payload={"v": 1}, query="plie"),
        ),
        empty_lex,
        expected_scope=scope,
        expected_metadata_snapshot_id=_SNAPSHOT_A,
    )
    assert deduped.candidates[0].channel_ranks == (("DENSE", 1),)

    with pytest.raises(HybridUnavailable, match="HYBRID_CONFLICTING_EQUAL_RANK_DENSE_DUPLICATE"):
        fuse_hybrid(
            (
                DensePointHit(id_a, rank=1, payload={"v": 1}, query="plie"),
                DensePointHit(id_a, rank=1, payload={"v": 2}, query="plie"),
            ),
            empty_lex,
            expected_scope=scope,
            expected_metadata_snapshot_id=_SNAPSHOT_A,
        )


def test_fuse_hybrid_refuses_scope_snapshot_and_unavailable_sidecar() -> None:
    scope = _scope()
    other_scope = _scope(gen="g2")
    id_other = PointIdentity(
        generation_id="g2",
        source_revision_id="rev-1",
        representation="POINT",
        semantic_space_id="space-1",
        runtime_identity="runtime-1",
        occurrence_id="occ-1",
        source_sample_pts=10,
        source_timebase_num=1,
        source_timebase_den=30,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
    )

    with pytest.raises(HybridUnavailable, match="HYBRID_LEXICAL_SCOPE_OR_SNAPSHOT_MISMATCH"):
        fuse_hybrid(
            (),
            LexicalSearchResult(SidecarState.EMPTY, other_scope, _SNAPSHOT_A, "plie", ()),
            expected_scope=scope,
            expected_metadata_snapshot_id=_SNAPSHOT_A,
        )

    with pytest.raises(HybridUnavailable, match="HYBRID_LEXICAL_SCOPE_OR_SNAPSHOT_MISMATCH"):
        fuse_hybrid(
            (),
            LexicalSearchResult(SidecarState.EMPTY, scope, _SNAPSHOT_B, "plie", ()),
            expected_scope=scope,
            expected_metadata_snapshot_id=_SNAPSHOT_A,
        )

    with pytest.raises(HybridUnavailable, match="LEXICAL_PAYLOAD_DIGEST_MISMATCH"):
        fuse_hybrid(
            (),
            LexicalSearchResult(
                SidecarState.UNAVAILABLE,
                scope,
                _SNAPSHOT_A,
                "plie",
                (),
                error_code="LEXICAL_PAYLOAD_DIGEST_MISMATCH",
            ),
            expected_scope=scope,
            expected_metadata_snapshot_id=_SNAPSHOT_A,
        )

    with pytest.raises(HybridUnavailable, match="HYBRID_SCOPE_MISMATCH"):
        fuse_hybrid(
            (DensePointHit(id_other, rank=1, payload=None, query="plie"),),
            LexicalSearchResult(SidecarState.EMPTY, scope, _SNAPSHOT_A, "plie", ()),
            expected_scope=scope,
            expected_metadata_snapshot_id=_SNAPSHOT_A,
        )
