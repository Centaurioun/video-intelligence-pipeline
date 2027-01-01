"""Unit tests for fused multi-query best-variant attribution and tie-breaking."""
from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index.model_space import build_generation_spec

from vip_fvs.discovery_service import (
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    _resolve_candidate_reference,
)
from vip_fvs.hybrid_product_serving import _best_matched_query, search_admitted_points_hybrid
from vip_fvs.lexical_sidecar import LexicalScope
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.multi_query import _RRF_K, FusedCandidate, QueryScore, discover_multi_query
from vip_fvs.point_metadata_snapshot import (
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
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
    def __init__(self, hits_by_query: dict[str, tuple[SearchHit, ...]]) -> None:
        self.spec = build_generation_spec(_space())
        self.hits_by_query = hits_by_query

    def build_generation_spec(self, space: SemanticSpace):
        assert space == _space()
        return self.spec

    def query(self, *args, top_k: int):
        texts = args[2]
        return {
            text: tuple(
                dataclasses.replace(hit, query=text)
                for hit in self.hits_by_query.get(text, ())[:top_k]
            )
            for text in texts
        }

    def resolve_canonical_points(self, index_root, spec, **kwargs):
        return (
            SimpleNamespace(
                active=True,
                source_sha256=kwargs["source_sha256"],
                stream_index=kwargs["stream_index"],
                pts=1001,
                timebase_num=1001,
                timebase_den=30000,
                registered_locations=("/fixture/a.mp4",),
            ),
        )


def _hit(rank: int, score: float, *, pts: int = 1001) -> SearchHit:
    return SearchHit(
        query="",
        rank=rank,
        score=score,
        row_id=rank,
        source_path="/fixture/a.mp4",
        source_sha256="a" * 64,
        pts=pts,
        timebase_num=1001,
        timebase_den=30000,
        timestamp_human="00:00:00.033",
        thumbnail_path=None,
        thumbnail_status="MISSING",
        stream_index=0,
    )


def _build_context(
    tmp_path: Path,
    hits_by_query: dict[str, tuple[SearchHit, ...]],
    *,
    with_hybrid: bool = False,
) -> DiscoveryExecutionContext:
    index_root = tmp_path / "index"
    index_root.mkdir(parents=True, exist_ok=True)
    runtime = checked_runtime(
        image_embedder=lambda p: np.ones((len(p), 2), dtype=np.float32),
        text_embedder=lambda t: np.ones((len(t), 2), dtype=np.float32),
        semantic_space=_space(),
        fake=True,
        runtime_identity="fixture-runtime",
    )
    entry = SourceManifestEntry(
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
    manifest = MultiSourceManifest((entry,), "c" * 64)
    engine = _Engine(hits_by_query)
    if not with_hybrid:
        return DiscoveryExecutionContext(
            index_root=index_root,
            manifest=manifest,
            runtime=runtime,
            semantic_space=_space(),
            engine=engine,
            reference_store=DiscoveryReferenceStore(max_candidates=10),
        )
    derived_root = tmp_path / "derived"
    derived_root.mkdir(parents=True, exist_ok=True)
    sidecar_path = derived_root / "lexical.sqlite3"
    scope = LexicalScope(
        generation_id=engine.spec.generation_id,
        revision_id=entry.revision_id,
        representation="POINT",
        semantic_space_id=engine.spec.space_id,
        runtime_identity="fixture-runtime",
    )
    record = PointMetadataSnapshotRecord(
        source_revision_id=entry.revision_id,
        occurrence_id="occ-a",
        source_sample_pts=1001,
        source_timebase_num=1001,
        source_timebase_den=30000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
        text="plié ballet warm-up at the barre",
        provenance_ref="prov-a",
        source_digest=entry.source_sha256,
    )
    snapshot = build_point_metadata_snapshot(
        scope, (record,), manifest_digest=manifest.manifest_digest
    )
    ctx = DiscoveryExecutionContext(
        index_root=index_root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=_space(),
        engine=engine,
        point_metadata_snapshot=snapshot,
        expected_point_snapshot_sha256=snapshot.snapshot_digest,
        derived_storage_root=derived_root,
        point_sidecar_path=sidecar_path,
    )
    materialize_point_lexical_sidecar(
        ctx,
        snapshot,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=derived_root,
    )
    return ctx


def _hits_at_rank(rank: int, score: float, *, filler_base: int) -> tuple[SearchHit, ...]:
    fillers = tuple(
        _hit(i, round(0.99 - i * 0.01, 2), pts=filler_base + i)
        for i in range(1, rank)
    )
    return fillers + (_hit(rank, score, pts=1001),)


@dataclasses.dataclass(frozen=True)
class _VariantCase:
    first_rank: int
    first_score: float
    second_rank: int
    second_score: float
    expected_query: str
    expected_rank: int
    expected_score: float


@pytest.mark.parametrize(
    "case",
    [
        _VariantCase(5, 0.2, 1, 0.9, "plié", 1, 0.9),
        _VariantCase(1, 0.9, 5, 0.2, "plie", 1, 0.9),
        _VariantCase(2, 0.5, 2, 0.9, "plié", 2, 0.9),
        _VariantCase(2, 0.7, 2, 0.7, "plie", 2, 0.7),
    ],
)
def test_discover_multi_query_selects_best_variant_and_preserves_rrf(
    tmp_path: Path, case: _VariantCase
) -> None:
    hits = {
        "plie": _hits_at_rank(case.first_rank, case.first_score, filler_base=2000),
        "plié": _hits_at_rank(case.second_rank, case.second_score, filler_base=3000),
    }
    ctx = _build_context(tmp_path, hits)

    result = discover_multi_query(("plie", "plié"), context=ctx, top_k=10, per_query_top_k=5)

    assert result.status == "OK"
    fused = next(c for c in result.candidates if c.candidate.source_sample_pts == 1001)
    assert fused.candidate.query == case.expected_query
    assert fused.candidate.rank == case.expected_rank
    assert fused.candidate.score == pytest.approx(case.expected_score)
    expected_rrf = (
        1.0 / (_RRF_K + case.first_rank) + 1.0 / (_RRF_K + case.second_rank)
    )
    assert fused.fused_score == pytest.approx(expected_rrf)
    binding = _resolve_candidate_reference(ctx, fused.candidate.candidate_ref)
    assert binding.candidate.query == case.expected_query


def test_discover_multi_query_representative_is_invariant_to_variant_order(
    tmp_path: Path,
) -> None:
    hits = {
        "plie": _hits_at_rank(5, 0.2, filler_base=2000),
        "plié": _hits_at_rank(1, 0.9, filler_base=3000),
    }
    ctx_ab = _build_context(tmp_path / "ab", hits)
    ctx_ba = _build_context(tmp_path / "ba", hits)

    res_ab = discover_multi_query(("plie", "plié"), context=ctx_ab, top_k=10, per_query_top_k=5)
    res_ba = discover_multi_query(("plié", "plie"), context=ctx_ba, top_k=10, per_query_top_k=5)

    cand_ab = next(c for c in res_ab.candidates if c.candidate.source_sample_pts == 1001)
    cand_ba = next(c for c in res_ba.candidates if c.candidate.source_sample_pts == 1001)
    assert cand_ab.candidate.query == cand_ba.candidate.query == "plié"
    assert cand_ab.candidate.rank == cand_ba.candidate.rank == 1
    assert cand_ab.candidate.score == pytest.approx(cand_ba.candidate.score)
    assert cand_ab.fused_score == pytest.approx(cand_ba.fused_score)


@pytest.mark.parametrize(
    "case",
    [
        _VariantCase(5, 0.2, 1, 0.9, "plié", 1, 0.9),
        _VariantCase(2, 0.5, 2, 0.9, "plié", 2, 0.9),
        _VariantCase(2, 0.7, 2, 0.7, "plie", 2, 0.7),
    ],
)
def test_hybrid_serving_attributes_dense_hit_to_strongest_variant(
    tmp_path: Path, case: _VariantCase
) -> None:
    hits = {
        "plie": _hits_at_rank(case.first_rank, case.first_score, filler_base=2000),
        "plié": _hits_at_rank(case.second_rank, case.second_score, filler_base=3000),
    }
    ctx = _build_context(tmp_path, hits, with_hybrid=True)

    response = search_admitted_points_hybrid(query="plie", context=ctx, top_k=10, per_query_top_k=5)

    assert response["status"] == "HYBRID"
    cand = next(c for c in response["candidates"] if c["source_sample_pts"] == 1001)
    assert ["DENSE", case.expected_query] in cand["query_provenance"]
    assert cand["dense_score"] == pytest.approx(case.expected_score)


def test_best_matched_query_falls_back_on_empty_query_scores() -> None:
    empty_fused = FusedCandidate(rank=1, candidate=None, fused_score=0.0, query_scores=())
    assert _best_matched_query(empty_fused, "original") == "original"

    tied = FusedCandidate(
        rank=1,
        candidate=None,
        fused_score=0.0,
        query_scores=(QueryScore("v1", 2, 0.8), QueryScore("v2", 2, 0.8)),
    )
    assert _best_matched_query(tied, "original") == "v1"
