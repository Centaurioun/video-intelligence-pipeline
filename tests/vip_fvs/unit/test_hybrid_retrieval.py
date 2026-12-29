"""Unit tests for validated hybrid dense + FTS5 RRF fusion (B21/B22)."""
from __future__ import annotations

from pathlib import Path

import pytest

from vip_fvs.hybrid_retrieval import (
    RRF_K,
    DensePointHit,
    HybridStatus,
    HybridUnavailable,
    fuse_hybrid,
)
from vip_fvs.lexical_sidecar import (
    _MAX_FTS_TOTAL_TOKENS,
    LexicalHit,
    LexicalScope,
    LexicalSearchResult,
    LexicalSidecar,
    LexicalSourceRecord,
    PointIdentity,
    SidecarState,
    _exact_term_matches,
    _safe_fts_query,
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


def _build_sidecar_with_text(tmp_path: Path, text: str) -> LexicalSidecar:
    scope = _scope()
    identity = _identity(100)
    record = LexicalSourceRecord(
        point_key=stable_point_key(identity),
        identity=identity,
        text=text,
        provenance_ref="prov-1",
        source_digest="c" * 64,
    )
    sidecar = LexicalSidecar(tmp_path / "lexical.sqlite3", scope, _SNAPSHOT_A, storage_root=tmp_path)
    sidecar.rebuild((record,))
    return sidecar


@pytest.mark.parametrize(
    ("query", "exact_terms", "expected"),
    [
        ("pliye", ("plié",), '"pliye" OR "plié"'),
        ("plié", ("plié",), '"plié"'),
        ("atitüd", ("attitude derrière",), '"atitüd" OR "attitude derrière"'),
        ("pliye pliye", ("plié", "plié"), '"pliye" OR "plié"'),
        ('plié "NOT" NEAR* (tendu:1)', ('"dégagé":*', "NOT ()"), '"plié" OR "NOT" OR "NEAR" OR "tendu" OR "1" OR "dégagé"'),
    ],
)
def test_safe_fts_query_quotes_deduplicates_and_neutralizes_operators(
    query: str,
    exact_terms: tuple[str, ...],
    expected: str,
) -> None:
    assert _safe_fts_query(query, exact_terms=exact_terms) == expected


@pytest.mark.parametrize(
    ("text", "terms", "expected"),
    [
        (
            "Act I rehearsal: plié, tendu, and arabesque.",
            ("plié", "tendu", "arabesque"),
            ("plié", "tendu", "arabesque"),
        ),
        (
            "Act II: attitude derrière, then grand jeté!",
            ("attitude derrière", "grand jeté"),
            ("attitude derrière", "grand jeté"),
        ),
        (
            "Act II: attitude and then derrière.",
            ("attitude derrière",),
            (),
        ),
    ],
)
def test_exact_term_matches_handles_punctuation_and_contiguous_phrases(
    text: str,
    terms: tuple[str, ...],
    expected: tuple[str, ...],
) -> None:
    assert _exact_term_matches(text, terms) == expected


@pytest.mark.parametrize(
    ("query", "exact_terms", "expected_state"),
    [
        ('pliye NOT "barre" NEAR/2 (text:*)', ("plié",), SidecarState.AVAILABLE),
        ("pliye", ('"plié" OR NOT *', "text:arabesque()"), SidecarState.EMPTY),
        ("pliye", ("!!!", "plié"), SidecarState.AVAILABLE),
    ],
)
def test_lexical_sidecar_search_neutralizes_fts5_operators_and_punctuation(
    tmp_path: Path,
    query: str,
    exact_terms: tuple[str, ...],
    expected_state: SidecarState,
) -> None:
    sidecar = _build_sidecar_with_text(tmp_path, "Act I rehearsal: plié, tendu, and arabesque.")

    result = sidecar.search(
        query,
        limit=5,
        exact_terms=exact_terms,
        exact_term_provenance="terminology:ALIAS:pliye",
    )

    assert result.state is expected_state
    assert result.error_code is None


def test_safe_fts_query_and_sidecar_search_fail_closed_on_token_cap_overflow(tmp_path: Path) -> None:
    oversized_term = " ".join(f"tok{index}" for index in range(_MAX_FTS_TOTAL_TOKENS))
    with pytest.raises(ValueError, match="INVALID_LEXICAL_QUERY"):
        _safe_fts_query("pliye", exact_terms=(oversized_term,))

    sidecar = _build_sidecar_with_text(tmp_path, "Act I rehearsal: plié, tendu, and arabesque.")
    result = sidecar.search(
        "pliye",
        limit=5,
        exact_terms=(oversized_term,),
        exact_term_provenance="terminology:ALIAS:pliye",
    )
    assert result.state is SidecarState.UNAVAILABLE
    assert result.hits == ()
