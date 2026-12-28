"""Unit tests for bounded offline multi-query fan-out and RRF fusion (B21)."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import MetadataFilter

from vip_fvs.discovery_service import (
    DiscoveryCandidate,
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    DiscoveryResult,
)
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.multi_query import (
    MAX_FANOUT,
    MAX_FUSION_TOP_K,
    _RRF_K,
    discover_multi_query,
    discover_with_terminology,
)
from vip_fvs.semantic_index import SearchHit, SemanticSpace
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model",
        frozen_revision="fixture-r1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=2,
        dtype="float32",
        normalization="l2",
    )


class _Engine:
    def __init__(self, hits_by_query: dict[str, tuple[SearchHit, ...]] | None = None) -> None:
        self.spec = build_generation_spec(_space())
        self.hits_by_query = hits_by_query or {}
        self.calls: list[tuple[tuple[str, ...], object | None]] = []

    def build_generation_spec(self, space: SemanticSpace):
        assert space == _space()
        return self.spec

    def query(self, index_root, spec, texts, text_embedder, *, top_k: int):
        self.calls.append((tuple(texts), None))
        return {text: tuple(self.hits_by_query.get(text, ())[:top_k]) for text in texts}

    def query_multi_locations(
        self,
        index_root,
        spec,
        texts,
        text_embedder,
        *,
        top_k: int,
        metadata_filter=None,
        coverage_out=None,
    ):
        self.calls.append((tuple(texts), metadata_filter))
        if coverage_out is not None:
            coverage_out.append(SimpleNamespace(state="PARTIAL", unknown_rows=3))
        return {text: tuple(self.hits_by_query.get(text, ())[:top_k]) for text in texts}


def _context(
    tmp_path: Path,
    hits_by_query: dict[str, tuple[SearchHit, ...]] | None = None,
    *,
    ref_capacity: int = 100,
) -> tuple[DiscoveryExecutionContext, _Engine]:
    runtime = checked_runtime(
        image_embedder=lambda p: np.ones((len(p), 2), dtype=np.float32),
        text_embedder=lambda t: np.ones((len(t), 2), dtype=np.float32),
        semantic_space=_space(),
        fake=True,
        runtime_identity="fixture-runtime",
    )
    entry_a = SourceManifestEntry(
        revision_id="rev-a",
        content_id="content-a",
        source_path=Path("/fixture/a.mp4"),
        source_sha256="a" * 64,
        selected_stream_index=0,
        selection_source="explicit",
        inventory_digest="b" * 64,
        policy_decision_ref="policy-a",
        custody_state="synthetic",
        occurrence_id="occ-a",
        occurrence_identity_state="VERIFIED",
    )
    entry_b = SourceManifestEntry(
        revision_id="rev-b",
        content_id="content-b",
        source_path=Path("/fixture/b.mp4"),
        source_sha256="d" * 64,
        selected_stream_index=1,
        selection_source="explicit",
        inventory_digest="e" * 64,
        policy_decision_ref="policy-b",
        custody_state="synthetic",
        occurrence_id="occ-b",
        occurrence_identity_state="VERIFIED",
    )
    manifest = MultiSourceManifest((entry_a, entry_b), "c" * 64)
    engine = _Engine(hits_by_query)
    ctx = DiscoveryExecutionContext(
        index_root=tmp_path / "index",
        manifest=manifest,
        runtime=runtime,
        semantic_space=_space(),
        engine=engine,
        reference_store=DiscoveryReferenceStore(max_candidates=ref_capacity),
    )
    return ctx, engine


def _hit(path: str, digest: str, *, rank: int, score: float, pts: int, stream: int) -> SearchHit:
    return SearchHit(
        query="",
        rank=rank,
        score=score,
        row_id=rank,
        source_path=path,
        source_sha256=digest,
        pts=pts,
        timebase_num=1,
        timebase_den=30,
        timestamp_human="00:00:01.000",
        thumbnail_path=None,
        thumbnail_status="MISSING",
        stream_index=stream,
    )


@pytest.mark.parametrize(
    "bad_queries",
    [
        "plie",
        b"plie",
        (),
        ("a", "b", "c", "d", "e"),
        ("plie", "   "),
        ("plie", "plie"),
    ],
)
def test_discover_multi_query_rejects_invalid_query_sets(tmp_path: Path, bad_queries) -> None:
    ctx, _ = _context(tmp_path)
    with pytest.raises(ValueError, match="INVALID_MULTI_QUERY_SET"):
        discover_multi_query(bad_queries, context=ctx)


@pytest.mark.parametrize("bad_top_k", [True, False, 0, -1, MAX_FUSION_TOP_K + 1])
def test_discover_multi_query_rejects_invalid_top_k(tmp_path: Path, bad_top_k) -> None:
    ctx, _ = _context(tmp_path)
    with pytest.raises(ValueError, match="INVALID_MULTI_QUERY_TOP_K"):
        discover_multi_query(("plie",), context=ctx, top_k=bad_top_k)
    with pytest.raises(ValueError, match="INVALID_MULTI_QUERY_TOP_K"):
        discover_multi_query(("plie",), context=ctx, per_query_top_k=bad_top_k)


def test_discover_multi_query_rrf_fuses_and_deduplicates_within_query(tmp_path: Path) -> None:
    hit_a_1 = _hit("/fixture/a.mp4", "a" * 64, rank=1, score=0.9, pts=10, stream=0)
    hit_a_dup = _hit("/fixture/a.mp4", "a" * 64, rank=2, score=0.85, pts=10, stream=0)
    hit_b_2 = _hit("/fixture/b.mp4", "d" * 64, rank=3, score=0.8, pts=20, stream=1)
    hit_b_1 = _hit("/fixture/b.mp4", "d" * 64, rank=1, score=0.95, pts=20, stream=1)
    hit_a_2 = _hit("/fixture/a.mp4", "a" * 64, rank=2, score=0.7, pts=10, stream=0)
    ctx, _ = _context(
        tmp_path,
        hits_by_query={
            "plie": (hit_a_1, hit_a_dup, hit_b_2),
            "plié": (hit_b_1, hit_a_2),
        },
        ref_capacity=3,
    )

    result = discover_multi_query(("plie", "plié"), context=ctx, top_k=2, per_query_top_k=3)

    assert result.status == "OK"
    assert result.queries == ("plie", "plié")
    assert len(result.candidates) == 2
    first, second = result.candidates
    assert first.rank == 1
    assert first.fused_score == pytest.approx(1.0 / (_RRF_K + 1) + 1.0 / (_RRF_K + 2))
    assert len(first.query_scores) == 2
    assert second.rank == 2
    assert second.fused_score == pytest.approx(1.0 / (_RRF_K + 3) + 1.0 / (_RRF_K + 1))


def test_discover_multi_query_returns_honest_no_match_and_metadata_coverage(tmp_path: Path) -> None:
    ctx, engine = _context(tmp_path, hits_by_query={"plie": (), "plié": ()})
    filt = MetadataFilter(codec="h264")

    result = discover_multi_query(("plie", "plié"), context=ctx, metadata_filter=filt)

    assert result.status == "NO_MATCH"
    assert result.candidates == ()
    assert result.metadata_filter_state == "PARTIAL"
    assert result.metadata_unknown_rows == 3
    assert all(call[1] == filt for call in engine.calls)


def test_discover_multi_query_abstains_on_error_or_context_change(tmp_path: Path) -> None:
    ctx, engine = _context(tmp_path)
    with patch("vip_fvs.multi_query.discover", return_value=DiscoveryResult("ERROR", "NOT_OBSERVED", (), "INDEX_FILE_MISSING")):
        err_result = discover_multi_query(("plie",), context=ctx)
    assert err_result.status == "ABSTAIN"
    assert err_result.error_code == "INDEX_FILE_MISSING"

    calls = {"n": 0}
    orig_build = engine.build_generation_spec

    def shifting_spec(space):
        calls["n"] += 1
        spec = orig_build(space)
        if calls["n"] >= 3:
            return replace(spec, generation_id="f" * 64)
        return spec

    engine.build_generation_spec = shifting_spec  # type: ignore[method-assign]
    shifted = discover_multi_query(("plie",), context=ctx)
    assert shifted.status == "ABSTAIN"
    assert shifted.error_code == "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH"


def test_discover_with_terminology_bounds_fanout_and_preserves_original_and_filter(tmp_path: Path) -> None:
    hit_a = _hit("/fixture/a.mp4", "a" * 64, rank=1, score=0.9, pts=10, stream=0)
    ctx, engine = _context(
        tmp_path,
        hits_by_query={
            "plie": (hit_a,),
            "plié": (hit_a,),
        },
    )
    filt = MetadataFilter(codec="h264")
    result = discover_with_terminology(
        "plie",
        context=ctx,
        metadata_filter=filt,
        assisted_expander=lambda *_: (_ for _ in ()).throw(RuntimeError("offline")),
    )
    assert result.original_query == "plie"
    assert result.retrieval.status == "OK"
    assert result.retrieval.queries[0] == "plie"
    assert len(result.retrieval.queries) <= MAX_FANOUT
    assert "plié" in result.retrieval.queries
    assert all(call[1] == filt for call in engine.calls)
