"""Unit tests for shared discovery facade and opaque reference store (B22)."""
from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import MetadataFilter

from vip_fvs.discovery_service import (
    MAX_DISCOVERY_QUERY_CHARS,
    MAX_DISCOVERY_TOP_K,
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    DiscoveryRequest,
    SimilarityMode,
    SimilarityRequest,
    discover,
    discover_similar,
    resolve_candidate_reference,
)
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.multi_source_retrieval import NativeTemporalEvidence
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
    def __init__(self, hits: tuple[SearchHit, ...] = (), similar_hits: tuple[SearchHit, ...] = ()) -> None:
        self.spec = build_generation_spec(_space())
        self.hits = hits
        self.similar_hits = similar_hits
        self.fail_with: Exception | None = None

    def build_generation_spec(self, space: SemanticSpace):
        assert space == _space()
        return self.spec

    def query(self, index_root, spec, texts, text_embedder, *, top_k: int):
        if self.fail_with is not None:
            raise self.fail_with
        def _with_query(hit, text: str):
            if dataclasses.is_dataclass(hit):
                return dataclasses.replace(hit, query=text)
            return SimpleNamespace(**{**vars(hit), "query": text})
        return {text: tuple(_with_query(hit, text) for hit in self.hits[:top_k]) for text in texts}

    def query_similar(self, index_root, spec, row_id: int, *, mode: str, top_k: int, **kwargs):
        return self.similar_hits[:top_k]


def _context(tmp_path: Path, hits: tuple[SearchHit, ...] = (), similar_hits: tuple[SearchHit, ...] = ()):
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
    engine = _Engine(hits, similar_hits)
    ctx = DiscoveryExecutionContext(
        index_root=tmp_path / "index",
        manifest=manifest,
        runtime=runtime,
        semantic_space=_space(),
        engine=engine,
        source_availability_by_revision={"rev-a": "AVAILABLE", "rev-b": "UNAVAILABLE"},
    )
    return ctx, engine


def test_discovery_and_similarity_request_validation() -> None:
    with pytest.raises(ValueError, match="DISCOVERY_QUERY_REQUIRED"):
        DiscoveryRequest("   ")
    with pytest.raises(ValueError, match="DISCOVERY_QUERY_TOO_LONG"):
        DiscoveryRequest("x" * (MAX_DISCOVERY_QUERY_CHARS + 1))
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        DiscoveryRequest("plie", top_k=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        DiscoveryRequest("plie", top_k=MAX_DISCOVERY_TOP_K + 1)
    with pytest.raises(ValueError, match="INVALID_METADATA_FILTER"):
        DiscoveryRequest("plie", metadata_filter={"codec": "h264"})  # type: ignore[arg-type]
    assert DiscoveryRequest("plie", metadata_filter=MetadataFilter(codec="h264")).top_k == 5

    with pytest.raises(ValueError, match="SIMILARITY_MODE_INVALID"):
        SimilarityRequest("ref-1", "MOMENT")  # type: ignore[arg-type]


def test_discover_projects_path_free_b22_candidates_with_vfr_interval_and_resolves_ref(tmp_path: Path) -> None:
    ctx, engine = _context(tmp_path)
    interval = NativeTemporalEvidence(
        start_pts=1001,
        end_pts_exclusive=4004,
        timebase_num=1001,
        timebase_den=30000,
        source_revision_id="rev-a",
        source_sha256="a" * 64,
        occurrence_id="occ-a",
        stream_index=0,
        generation_id=engine.spec.generation_id,
        space_id=engine.spec.space_id,
        provenance="RETRIEVAL_WINDOW",
    )
    hit = SimpleNamespace(
        query="plie",
        rank=1,
        score=0.92,
        row_id=4,
        source_path="/fixture/a.mp4",
        source_sha256="a" * 64,
        pts=1001,
        timebase_num=1001,
        timebase_den=30000,
        timestamp_human="00:00:00.033",
        thumbnail_path=None,
        thumbnail_status="NOT_OBSERVED",
        stream_index=0,
        temporal_interval_evidence=interval,
    )
    engine.hits = (hit,)

    result = discover(DiscoveryRequest("plie", top_k=5), context=ctx)

    assert result.status == "OK"
    assert result.index_availability == "AVAILABLE"
    assert len(result.candidates) == 1
    cand = result.candidates[0]
    assert "/fixture/a.mp4" not in repr(cand)
    assert cand.evidence_class == "MATCHED"
    assert cand.binding_eligible is False
    assert cand.candidate_type == "INTERVAL"
    assert cand.interval_availability == "AVAILABLE"
    assert cand.interval_start_pts == 1001
    assert cand.interval_end_pts_exclusive == 4004
    assert cand.interval_timebase_num == 1001
    assert cand.interval_timebase_den == 30000
    assert cand.interval_provenance == "RETRIEVAL_WINDOW"
    assert cand.source_availability == "AVAILABLE"
    assert cand.preview_availability == "NOT_OBSERVED"

    binding = resolve_candidate_reference(ctx, cand.candidate_ref)
    assert binding.source_revision_id == "rev-a"
    assert binding.source_occurrence_id == "occ-a"

    with pytest.raises(ValueError, match="DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
        resolve_candidate_reference(ctx, "unknown-ref")


def test_discover_honest_no_match_and_safe_unavailable_errors(tmp_path: Path) -> None:
    ctx, engine = _context(tmp_path, hits=())
    empty = discover(DiscoveryRequest("unmatched"), context=ctx)
    assert empty.status == "NO_MATCH"
    assert empty.index_availability == "AVAILABLE"
    assert empty.candidates == ()

    engine.fail_with = ValueError("INDEX_FILE_MISSING: /secret/local/path")
    unavail = discover(DiscoveryRequest("plie"), context=ctx)
    assert unavail.status == "UNAVAILABLE"
    assert unavail.index_availability == "UNAVAILABLE"
    assert unavail.error_code == "INDEX_FILE_MISSING"


def test_discover_similar_moment_and_video_modes(tmp_path: Path) -> None:
    seed_hit = SearchHit(
        query="plie",
        rank=1,
        score=0.9,
        row_id=0,
        source_path="/fixture/a.mp4",
        source_sha256="a" * 64,
        pts=100,
        timebase_num=1,
        timebase_den=30,
        timestamp_human="00:00:03.333",
        thumbnail_path=None,
        thumbnail_status="MISSING",
        stream_index=0,
    )
    sim_b1 = SearchHit(
        query="",
        rank=1,
        score=0.81,
        row_id=1,
        source_path="/fixture/b.mp4",
        source_sha256="d" * 64,
        pts=200,
        timebase_num=1,
        timebase_den=30,
        timestamp_human="00:00:06.666",
        thumbnail_path=None,
        thumbnail_status="PRESENT",
        stream_index=1,
    )
    sim_b2 = dataclasses.replace(sim_b1, rank=2, score=0.75, row_id=2, pts=300)
    ctx, _ = _context(tmp_path, hits=(seed_hit,), similar_hits=(sim_b1, sim_b2))

    first = discover(DiscoveryRequest("plie"), context=ctx)
    seed_ref = first.candidates[0].candidate_ref

    moment = discover_similar(SimilarityRequest(seed_ref, SimilarityMode.MOMENT, top_k=5), context=ctx)
    assert moment.status == "OK"
    assert len(moment.candidates) == 2
    assert all(c.query is None and c.preview_availability == "AVAILABLE" for c in moment.candidates)

    video = discover_similar(SimilarityRequest(seed_ref, SimilarityMode.VIDEO, top_k=5), context=ctx)
    assert video.status == "OK"
    assert len(video.candidates) == 1
    assert video.candidates[0].score == 0.81


def test_reference_store_eviction_and_scope_invalidation() -> None:
    store = DiscoveryReferenceStore(max_candidates=2)
    scope_a = ("scope", "a")
    scope_b = ("scope", "b")
    store.activate_scope(scope_a)
    dummy = SimpleNamespace()
    assert store.register("r1", dummy, scope=scope_a) is True  # type: ignore[arg-type]
    assert store.register("r2", dummy, scope=scope_a) is True  # type: ignore[arg-type]
    assert store.register("r3", dummy, scope=scope_a) is True  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
        store.resolve("r1", scope=scope_a)
    assert store.resolve("r2", scope=scope_a) is dummy
    assert store.register("r4", dummy, scope=scope_b) is False  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION"):
        store.resolve("r2", scope=scope_b)
