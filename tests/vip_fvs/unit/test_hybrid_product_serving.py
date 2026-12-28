"""Unit tests for shared read-only hybrid POINT product serving (B21/B22)."""
from __future__ import annotations

import dataclasses
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import MetadataFilter

from vip_fvs._hybrid_lexical_variants import (
    _fuse_lexical_variant_hits,
    _lexical_query_variants,
)
from vip_fvs.discovery_service import DiscoveryExecutionContext
from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid
from vip_fvs.hybrid_retrieval import HybridUnavailable
from vip_fvs.lexical_sidecar import (
    LexicalHit,
    LexicalScope,
    LexicalSearchResult,
    LexicalSidecar,
    PointIdentity,
    SidecarState,
    _exact_term_matches,
    stable_point_key,
)
from vip_fvs.local_semantic import checked_runtime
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
    def __init__(
        self,
        hits_by_query: dict[str, tuple[SearchHit, ...]],
        *,
        active: bool = True,
        pts_values: tuple[int, ...] = (1001,),
    ) -> None:
        self.spec = build_generation_spec(_space())
        self.hits_by_query = hits_by_query
        self.active = active
        self.pts_values = pts_values

    def build_generation_spec(self, space: SemanticSpace):
        assert space == _space()
        return self.spec

    def query(self, index_root, spec, texts, text_embedder, *, top_k: int):
        return {
            text: tuple(dataclasses.replace(hit, query=text) for hit in self.hits_by_query.get(text, ())[:top_k])
            for text in texts
        }

    def resolve_canonical_points(
        self,
        index_root,
        spec,
        *,
        source_sha256: str,
        stream_index: int,
        expected_attestation_sha256=None,
    ):
        return tuple(
            SimpleNamespace(
                active=self.active,
                source_sha256=source_sha256,
                stream_index=stream_index,
                pts=pts,
                timebase_num=1001,
                timebase_den=30000,
                registered_locations=("/fixture/a.mp4",),
            )
            for pts in self.pts_values
        )


def _snapshot_record(pts: int, text: str, provenance_ref: str) -> PointMetadataSnapshotRecord:
    return PointMetadataSnapshotRecord(
        source_revision_id="rev-a",
        occurrence_id="occ-a",
        source_sample_pts=pts,
        source_timebase_num=1001,
        source_timebase_den=30000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
        text=text,
        provenance_ref=provenance_ref,
        source_digest="a" * 64,
    )


def _dense_hit(query: str, pts: int = 1001, rank: int = 1) -> SearchHit:
    return SearchHit(
        query=query,
        rank=rank,
        score=0.91,
        row_id=0,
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


def _materialize_fixture_context(
    tmp_path: Path,
    records: tuple[PointMetadataSnapshotRecord, ...],
    engine: _Engine,
    *,
    create_sidecar: bool = True,
):
    index_root = tmp_path / "index"
    index_root.mkdir(parents=True, exist_ok=True)
    derived_root = tmp_path / "derived"
    derived_root.mkdir(parents=True, exist_ok=True)
    sidecar_path = derived_root / "lexical.sqlite3"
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
    scope = LexicalScope(
        generation_id=engine.spec.generation_id,
        revision_id=entry.revision_id,
        representation="POINT",
        semantic_space_id=engine.spec.space_id,
        runtime_identity="fixture-runtime",
    )
    snapshot = build_point_metadata_snapshot(scope, records, manifest_digest=manifest.manifest_digest)
    ctx = DiscoveryExecutionContext(
        index_root=index_root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=_space(),
        engine=engine,
        point_metadata_snapshot=snapshot,
        expected_point_snapshot_sha256=snapshot.snapshot_digest,
        derived_storage_root=derived_root,
        point_sidecar_path=sidecar_path if create_sidecar else None,
    )
    if create_sidecar:
        materialize_point_lexical_sidecar(
            ctx,
            snapshot,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            sidecar_path=sidecar_path,
            storage_root=derived_root,
        )
    return ctx, snapshot, sidecar_path, derived_root


def _setup_hybrid_fixture(tmp_path: Path, *, active: bool = True, create_sidecar: bool = True, hits=None):
    default_hit = _dense_hit("plie")
    hits_by_query = hits if hits is not None else {"plie": (default_hit,), "plié": (default_hit,)}
    engine = _Engine(hits_by_query, active=active)
    record = _snapshot_record(1001, "plié ballet warm-up at the barre", "prov-a")
    return _materialize_fixture_context(tmp_path, (record,), engine, create_sidecar=create_sidecar)


def test_search_admitted_points_hybrid_fuses_dense_and_fts5_with_b22_fields(tmp_path: Path) -> None:
    ctx, snapshot, _, _ = _setup_hybrid_fixture(tmp_path)

    response = search_admitted_points_hybrid(query="plie", context=ctx, top_k=5, per_query_top_k=5)

    assert response["operation"] == "query-point-hybrid"
    assert response["status"] == "HYBRID"
    assert response["lexical_state"] == SidecarState.AVAILABLE.value
    assert response["metadata_snapshot_id"] == snapshot.snapshot_digest
    assert response["original_query"] == "plie"
    assert response["terminology"]["canonical_terms"] == ["plié"]
    assert len(response["candidates"]) == 1
    cand = response["candidates"][0]
    assert cand["has_dense_evidence"] is True
    assert cand["has_lexical_evidence"] is True
    assert cand["exact_term_matches"] == ["plié"]
    assert cand["source_sample_pts"] == 1001
    assert cand["source_timebase_num"] == 1001
    assert cand["source_timebase_den"] == 30000
    assert cand["selected_stream_index"] == 0
    assert cand["evidence_class"] == "MATCHED"
    assert cand["binding_eligible"] is False


def test_search_admitted_points_hybrid_falls_back_to_dense_only_when_sidecar_absent(tmp_path: Path) -> None:
    ctx, _, _, _ = _setup_hybrid_fixture(tmp_path, create_sidecar=False)

    response = search_admitted_points_hybrid(query="plie", context=ctx)

    assert response["status"] == "DENSE_ONLY"
    assert response["lexical_state"] == SidecarState.ABSENT.value
    assert response["candidates"][0]["has_dense_evidence"] is True
    assert response["candidates"][0]["has_lexical_evidence"] is False


def test_search_admitted_points_hybrid_returns_honest_no_match(tmp_path: Path) -> None:
    ctx, _, _, _ = _setup_hybrid_fixture(tmp_path, hits={"unmatched": ()})

    response = search_admitted_points_hybrid(query="unmatched", context=ctx)

    assert response["status"] == "NO_MATCH"
    assert response["candidates"] == []


def test_search_admitted_points_hybrid_refuses_metadata_filter_and_inactive_canonical_evidence(tmp_path: Path) -> None:
    ctx, _, _, _ = _setup_hybrid_fixture(tmp_path, active=True)
    with pytest.raises(ValueError, match="HYBRID_METADATA_FILTER_UNSUPPORTED"):
        search_admitted_points_hybrid(
            query="plie",
            context=ctx,
            metadata_filter=MetadataFilter(codec="h264"),
        )

    bad_sidecar_ctx = dataclasses.replace(
        ctx,
        point_sidecar_path=ctx.index_root / "aliased.sqlite3",
        derived_storage_root=ctx.index_root,
    )
    with pytest.raises(ValueError, match="DERIVED_STORAGE_CANNOT_ALIAS_CANONICAL_INDEX"):
        search_admitted_points_hybrid(query="plie", context=bad_sidecar_ctx)

    # Materialize sidecar using an active resolver first, then query with inactive canonical resolver.
    active_ctx, _, _, _ = _setup_hybrid_fixture(tmp_path / "flip", active=True)
    inactive_engine = _Engine({"unmatched": ()}, active=False)
    flipped_ctx = dataclasses.replace(active_ctx, engine=inactive_engine)
    # Query matching lexical text ("barre") when canonical point is inactive -> fail closed.
    with pytest.raises(HybridUnavailable, match="LEXICAL_CANONICAL_MATERIALIZATION_FAILED"):
        search_admitted_points_hybrid(query="barre", context=flipped_ctx)


def test_search_admitted_points_hybrid_binds_candidate_ref_for_hybrid_and_lexical_only_points(
    tmp_path: Path,
) -> None:
    from vip_fvs.discovery_service import resolve_candidate_reference

    # 1. Hybrid hit (dense + lexical) binds candidate_ref while keeping binding_eligible=False.
    ctx, _, _, _ = _setup_hybrid_fixture(tmp_path / "hybrid")
    hybrid_resp = search_admitted_points_hybrid(query="plie", context=ctx, top_k=5, per_query_top_k=5)
    assert hybrid_resp["status"] == "HYBRID"
    hybrid_cand = hybrid_resp["candidates"][0]
    assert isinstance(hybrid_cand["candidate_ref"], str) and hybrid_cand["candidate_ref"]
    assert hybrid_cand["candidate_type"] == "POINT"
    assert hybrid_cand["binding_eligible"] is False
    binding = resolve_candidate_reference(ctx, hybrid_cand["candidate_ref"])
    assert binding.source_revision_id == "rev-a"
    assert binding.source_occurrence_id == "occ-a"
    assert binding.candidate.source_sample_pts == 1001

    # 2. Lexical-only hit (no dense hits) also binds a valid candidate_ref when canonical point is verified.
    lex_ctx, _, _, _ = _setup_hybrid_fixture(tmp_path / "lexonly", hits={"barre": ()})
    lex_resp = search_admitted_points_hybrid(query="barre", context=lex_ctx, top_k=5, per_query_top_k=5)
    assert lex_resp["status"] == "SPARSE_ONLY"
    lex_cand = lex_resp["candidates"][0]
    assert lex_cand["has_dense_evidence"] is False
    assert lex_cand["has_lexical_evidence"] is True
    assert isinstance(lex_cand["candidate_ref"], str) and lex_cand["candidate_ref"]
    assert lex_cand["binding_eligible"] is False
    lex_binding = resolve_candidate_reference(lex_ctx, lex_cand["candidate_ref"])
    assert lex_binding.source_revision_id == "rev-a"
    assert lex_binding.source_occurrence_id == "occ-a"
    assert lex_binding.candidate.source_sample_pts == 1001


def _setup_custom_hybrid_fixture(
    tmp_path: Path,
    records: tuple[PointMetadataSnapshotRecord, ...],
    hits_by_query: dict[str, tuple[SearchHit, ...]],
) -> DiscoveryExecutionContext:
    pts_values = tuple(record.source_sample_pts for record in records)
    engine = _Engine(hits_by_query, active=True, pts_values=pts_values)
    ctx, _, _, _ = _materialize_fixture_context(tmp_path, records, engine, create_sidecar=True)
    return ctx


def test_search_admitted_points_hybrid_fuses_multi_variant_lexical_hits_with_rrf(
    tmp_path: Path,
) -> None:
    records = (
        _snapshot_record(1001, "plié only note at the barre", "prov-canonical"),
        _snapshot_record(2002, "pliye and plié dual-match rehearsal note", "prov-dual"),
    )
    ctx = _setup_custom_hybrid_fixture(tmp_path, records, {})

    response = search_admitted_points_hybrid(query="pliye", context=ctx, top_k=5, per_query_top_k=5)

    assert response["status"] == "SPARSE_ONLY"
    assert [cand["source_sample_pts"] for cand in response["candidates"]] == [2002, 1001]
    assert ["LEXICAL_FTS5", "pliye"] in response["candidates"][0]["query_provenance"]
    assert ["LEXICAL_FTS5", "plié"] in response["candidates"][1]["query_provenance"]


def _make_lexical_hit(
    pts: int,
    rank: int,
    query: str,
    exact_terms: tuple[str, ...] = (),
) -> LexicalHit:
    identity = PointIdentity(
        generation_id="gen-1",
        source_revision_id="rev-a",
        representation="POINT",
        semantic_space_id="space-1",
        runtime_identity="fixture-runtime",
        occurrence_id="occ-a",
        source_sample_pts=pts,
        source_timebase_num=1001,
        source_timebase_den=30000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
    )
    return LexicalHit(
        point_key=stable_point_key(identity),
        identity=identity,
        metadata_snapshot_id="d" * 64,
        text=f"note for {pts}",
        provenance_ref=f"prov-{pts}",
        source_digest="a" * 64,
        rank=rank,
        query=query,
        exact_term_matches=exact_terms,
        exact_term_provenance="terminology:ALIAS:pliye" if exact_terms else None,
    )


@pytest.mark.parametrize(
    ("alias", "canonical", "note_text", "with_dense", "expected_status"),
    [
        ("pliye", "plié", "plié ballet warm-up at the barre", True, "HYBRID"),
        ("pliye", "plié", "plié ballet warm-up at the barre", False, "SPARSE_ONLY"),
        ("degaje", "dégagé", "dégagé combination at the barre", True, "HYBRID"),
        ("degaje", "dégagé", "dégagé combination at the barre", False, "SPARSE_ONLY"),
    ],
)
def test_search_admitted_points_hybrid_alias_variants_recover_canonical_notes(
    tmp_path: Path,
    alias: str,
    canonical: str,
    note_text: str,
    with_dense: bool,
    expected_status: str,
) -> None:
    hits = {alias: (_dense_hit(alias),), canonical: (_dense_hit(canonical),)} if with_dense else {}
    ctx = _setup_custom_hybrid_fixture(tmp_path, (_snapshot_record(1001, note_text, "prov-a"),), hits)

    response = search_admitted_points_hybrid(query=alias, context=ctx, top_k=5, per_query_top_k=5)

    assert response["status"] == expected_status
    assert response["lexical_state"] == SidecarState.AVAILABLE.value
    cand = response["candidates"][0]
    assert cand["has_lexical_evidence"] is True
    assert cand["has_dense_evidence"] is with_dense
    assert cand["exact_term_matches"] == [canonical]
    assert cand["exact_term_provenance"] == [[canonical, f"terminology:ALIAS:{alias}"]]
    assert ["LEXICAL_FTS5", canonical] in cand["query_provenance"]


def test_lexical_query_variants_deduplicates_and_bounds_to_five() -> None:
    variants = _lexical_query_variants(
        " plié ",
        ("plié", "tendu", "dégagé", "arabesque", "relevé", "pirouette"),
    )
    assert variants == ("plié", "tendu", "dégagé", "arabesque", "relevé")


def test_fuse_lexical_variant_hits_rrf_ordering_tie_breaking_and_limit() -> None:
    overlap_v1 = _make_lexical_hit(1001, rank=2, query="pliye", exact_terms=("plié",))
    overlap_v2 = _make_lexical_hit(1001, rank=1, query="plié", exact_terms=("tendu",))
    tie_a = _make_lexical_hit(2002, rank=1, query="pliye")
    tie_b = _make_lexical_hit(3003, rank=1, query="plié")

    fused = _fuse_lexical_variant_hits([tie_b, overlap_v1, tie_a, overlap_v2], limit=2)

    assert len(fused) == 2
    assert fused[0].point_key == overlap_v1.point_key
    assert fused[0].rank == 1
    assert fused[0].query == "plié"
    assert fused[0].exact_term_matches == ("plié", "tendu")
    assert fused[0].exact_term_provenance == "terminology:ALIAS:pliye"
    expected_second = min(tie_a.point_key, tie_b.point_key)
    assert fused[1].point_key == expected_second
    assert fused[1].rank == 2


def test_search_admitted_points_hybrid_fails_closed_when_any_variant_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = _setup_custom_hybrid_fixture(
        tmp_path,
        (_snapshot_record(1001, "plié ballet warm-up at the barre", "prov-a"),),
        {},
    )
    seen_queries: list[str] = []

    def _fake_search(self: LexicalSidecar, query: str, **kwargs) -> LexicalSearchResult:
        seen_queries.append(query)
        if len(seen_queries) == 1:
            return LexicalSearchResult(
                SidecarState.EMPTY,
                self.scope,
                self.metadata_snapshot_id,
                query,
                (),
            )
        return LexicalSearchResult(
            SidecarState.UNAVAILABLE,
            self.scope,
            self.metadata_snapshot_id,
            query,
            (),
            "LEXICAL_PAYLOAD_DIGEST_MISMATCH",
        )

    monkeypatch.setattr(LexicalSidecar, "search", _fake_search)

    with pytest.raises(HybridUnavailable, match="LEXICAL_PAYLOAD_DIGEST_MISMATCH"):
        search_admitted_points_hybrid(query="pliye", context=ctx, top_k=5, per_query_top_k=5)
    assert seen_queries == ["pliye", "plié"]


def test_search_admitted_points_hybrid_preserves_provenance_on_punctuated_notes(
    tmp_path: Path,
) -> None:
    ctx = _setup_custom_hybrid_fixture(
        tmp_path,
        (_snapshot_record(1001, "Act I rehearsal: plié, tendu, and arabesque.", "prov-punct"),),
        {},
    )

    response = search_admitted_points_hybrid(query="pliye", context=ctx, top_k=5, per_query_top_k=5)

    assert response["status"] == "SPARSE_ONLY"
    cand = response["candidates"][0]
    assert cand["exact_term_matches"] == ["plié"]
    assert cand["exact_term_provenance"] == [["plié", "terminology:ALIAS:pliye"]]


@pytest.mark.parametrize(
    ("text", "terms", "expected"),
    [
        (
            "Act I rehearsal: plié, tendu, and arabesque.",
            ("plié", "tendu", "arabesque"),
            ("plié", "tendu", "arabesque"),
        ),
        (
            "Classic grand-jeté, followed by demi-plié!",
            ("grand jeté", "demi plié"),
            ("grand jeté", "demi plié"),
        ),
        (
            "grand rehearsal with jeté",
            ("grand jeté",),
            (),
        ),
    ],
)
def test_exact_term_matches_regex_tokenization(
    text: str,
    terms: tuple[str, ...],
    expected: tuple[str, ...],
) -> None:
    assert _exact_term_matches(text, terms) == expected
