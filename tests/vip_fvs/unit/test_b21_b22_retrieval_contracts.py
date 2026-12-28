"""TDD contract tests covering B21 (query expansion/fallback) and B22 (attributed temporal results)."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import MetadataFilter

from vip_fvs.discovery_service import (
    DiscoveryExecutionContext,
    DiscoveryRequest,
    discover,
)
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.multi_query import discover_with_terminology
from vip_fvs.multi_source_retrieval import NativeTemporalEvidence
from vip_fvs.personal_local_library_search import (
    PersonalLocalLibrarySearchHit,
    PersonalLocalLibrarySearchResult,
    _tie_key,
)
from vip_fvs.personal_local_search_transport import serialize_personal_local_library_search_b22
from vip_fvs.query_modality import TerminologyStatus, normalize_lookup_text, resolve_terminology
from vip_fvs.semantic_index import SemanticSpace
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="b21-b22-fixture-model",
        frozen_revision="r1",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=2,
        dtype="float32",
        normalization="l2",
    )


class _Engine:
    def __init__(self, hits=()) -> None:
        self.spec = build_generation_spec(_space())
        self.hits = hits
        self.filters_seen: list[MetadataFilter | None] = []
        self.queries_seen: list[tuple[str, ...]] = []

    def build_generation_spec(self, space: SemanticSpace):
        assert space == _space()
        return self.spec

    def query(self, index_root, spec, texts, text_embedder, *, top_k: int):
        self.queries_seen.append(tuple(texts))
        self.filters_seen.append(None)
        return {text: tuple(self.hits[:top_k]) for text in texts}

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
        self.queries_seen.append(tuple(texts))
        self.filters_seen.append(metadata_filter)
        if coverage_out is not None:
            coverage_out.append(SimpleNamespace(state="COMPLETE", unknown_rows=0))
        return {text: tuple(self.hits[:top_k]) for text in texts}


def _context(tmp_path: Path, hits=()) -> tuple[DiscoveryExecutionContext, _Engine]:
    runtime = checked_runtime(
        image_embedder=lambda p: np.ones((len(p), 2), dtype=np.float32),
        text_embedder=lambda t: np.ones((len(t), 2), dtype=np.float32),
        semantic_space=_space(),
        fake=True,
        runtime_identity="fixture-runtime",
    )
    entry = SourceManifestEntry(
        revision_id="rev-vfr-1",
        content_id="content-vfr",
        source_path=Path("/fixture/vfr.mp4"),
        source_sha256="a" * 64,
        selected_stream_index=0,
        selection_source="explicit",
        inventory_digest="b" * 64,
        policy_decision_ref="policy-vfr",
        custody_state="synthetic",
        occurrence_id="occ-vfr-1",
        occurrence_identity_state="VERIFIED",
    )
    manifest = MultiSourceManifest((entry,), "c" * 64)
    engine = _Engine(hits)
    ctx = DiscoveryExecutionContext(
        index_root=tmp_path / "index",
        manifest=manifest,
        runtime=runtime,
        semantic_space=_space(),
        engine=engine,
    )
    return ctx, engine


# --- B21: Query Expansion, Turkish Phonetic/Suffix Aliases, Ambiguity, & Unavailable-AI Fallback ---

def test_b21_accented_french_and_turkish_phonetic_and_suffix_aliases() -> None:
    assert normalize_lookup_text("İSTANBUL plié") == "istanbul plie"
    assert normalize_lookup_text("de\u0301gage\u0301") == "degage"

    for french in ("plié", "développé", "dégagé", "relevé"):
        res = resolve_terminology(french.upper())
        assert res.status is TerminologyStatus.CANONICAL
        assert res.canonical_terms == (french,)
        assert res.original_query == french.upper()

    # Turkish phonetic and inflected suffix forms (suffixes stripped on stems >= 4 chars).
    turkish_cases = {
        "atitüd": "attitude",
        "pliyeler": "plié",
        "plieler": "plié",
        "degajeden": "dégagé",
        "pirüetler": "pirouette",
        "tendular": "tendu",
        "röleveye": "relevé",
    }
    for surface, expected_canonical in turkish_cases.items():
        res = resolve_terminology(surface)
        assert res.status is TerminologyStatus.ALIAS, surface
        assert res.canonical_terms == (expected_canonical,), surface
        assert res.original_query == surface
        assert expected_canonical in res.query_variants


def test_b21_ambiguous_arabesk_and_pile_flag_ambiguity_without_blind_expansion() -> None:
    from vip_fvs.terminology_catalog import resolve_terms

    arabesk = resolve_terminology("arabesk")
    assert arabesk.status is TerminologyStatus.AMBIGUOUS
    assert arabesk.canonical_terms == ("arabesque",)
    assert arabesk.matches[0].ambiguous is True
    assert arabesk.query_variants == ("arabesk",)
    assert isinstance(arabesk.matches[0].ambiguity_notes, str) and arabesk.matches[0].ambiguity_notes
    assert resolve_terms("arabesk").ambiguity_warnings == ("AMBIGUOUS_TERM:arabesk->arabesque",)

    arabesk_music = resolve_terminology("arabesk müzik")
    assert arabesk_music.status is TerminologyStatus.ALIAS
    assert arabesk_music.canonical_terms == ("musique arabesk",)
    assert "arabesque" not in arabesk_music.canonical_terms

    arabesk_suffix = resolve_terminology("arabeski")
    assert arabesk_suffix.status is TerminologyStatus.AMBIGUOUS
    assert arabesk_suffix.canonical_terms == ("arabesque",)


def test_b21_unavailable_ai_fallback_preserves_original_query_and_metadata_constraints(tmp_path: Path) -> None:
    ctx, engine = _context(tmp_path, hits=())
    constraints = MetadataFilter(codec="hevc", min_width=1920, stream_index=0)
    original = "  plieler  "

    for bad_expander in (
        None,
        lambda *_: (),
        lambda *_: "not-a-sequence",
        lambda *_: ("", "   "),
        lambda *_: (_ for _ in ()).throw(ConnectionError("AI assistant unreachable")),
    ):
        engine.queries_seen.clear()
        engine.filters_seen.clear()
        result = discover_with_terminology(
            original,
            context=ctx,
            metadata_filter=constraints,
            assisted_expander=bad_expander,  # type: ignore[arg-type]
        )
        assert result.original_query == original
        assert result.terminology.canonical_terms == ("plié",)
        assert result.retrieval.status == "NO_MATCH"
        assert result.retrieval.queries[0] == original
        assert "plié" in result.retrieval.queries
        assert all(f == constraints for f in engine.filters_seen)


# --- B22: Attributed Temporal Results, VFR Windows, 5 Evidence Classes vs NOT_OBSERVED, Honest Empty ---

def test_b22_vfr_windows_exact_integer_pts_rational_timebase_and_occurrence_ordering() -> None:
    def make_hit(occ: str, start: int, end: int, num: int, den: int) -> PersonalLocalLibrarySearchHit:
        return PersonalLocalLibrarySearchHit(
            rank=1,
            score=0.75,
            generation_id="g" * 64,
            revision_id="r1",
            row_id=0,
            expected_ordinal=0,
            window_fingerprint="w" * 64,
            occurrence_id=occ,
            source_revision_id=f"src-{occ}",
            source_sha256="a" * 64,
            stream_index=0,
            start_pts=start,
            end_pts_exclusive=end,
            timebase_num=num,
            timebase_den=den,
            processor_receipt={"evidence_scope": "measured_decode"},
            policy={"source_time_policy_id": "source-pts-v1"},
        )

    # Same source_sha256, different occurrences and non-uniform VFR rational timebases.
    vfr_a = make_hit("occ-vfr-1", 1001, 3503, 1001, 30000)
    vfr_b = make_hit("occ-vfr-2", 9000, 99000, 1, 90000)
    assert Fraction(vfr_a.start_pts * vfr_a.timebase_num, vfr_a.timebase_den) == Fraction(1002001, 30000)
    assert Fraction(vfr_b.start_pts * vfr_b.timebase_num, vfr_b.timebase_den) == Fraction(1, 10)
    assert _tie_key(0.75, vfr_a) < _tie_key(0.75, vfr_b)

    result = PersonalLocalLibrarySearchResult(
        query_id="q-vfr",
        snapshot_sha256="s" * 64,
        query_sha256="q" * 64,
        compatibility_sha256="c" * 64,
        hits=(vfr_a, replace(vfr_b, rank=2)),
    )
    wire = serialize_personal_local_library_search_b22(result)
    assert [
        (h["occurrence_id"], h["source_revision_id"], h["stream_index"],
         h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
        for h in wire["hits"]
    ] == [
        ("occ-vfr-1", "src-occ-vfr-1", 0, 1001, 3503, 1001, 30000),
        ("occ-vfr-2", "src-occ-vfr-2", 0, 9000, 99000, 1, 90000),
    ]
    assert all(type(h["start_pts"]) is int and type(h["timebase_den"]) is int for h in wire["hits"])
    assert all(h["evidence_class"] == "MATCHED" and h["binding_eligible"] is False for h in wire["hits"])


def test_b22_five_evidence_classes_distinct_from_not_observed_and_honest_empty(tmp_path: Path) -> None:
    approved_five = frozenset({
        "MEASURED",
        "MATCHED",
        "VISUALLY_OBSERVED",
        "AUDIO_OBSERVED",
        "EDITORIAL_INFERENCE",
    })
    assert "NOT_OBSERVED" not in approved_five

    ctx, engine = _context(tmp_path, hits=())
    empty = discover(DiscoveryRequest("nonexistent movement"), context=ctx)
    assert empty.status == "NO_MATCH"
    assert empty.index_availability == "AVAILABLE"
    assert empty.candidates == ()

    # When an interval is supplied, discovery emits MATCHED evidence_class with
    # NOT_OBSERVED kept strictly on availability/status fields.
    interval = NativeTemporalEvidence(
        start_pts=3003,
        end_pts_exclusive=6006,
        timebase_num=1001,
        timebase_den=30000,
        source_revision_id="rev-vfr-1",
        source_sha256="a" * 64,
        occurrence_id="occ-vfr-1",
        stream_index=0,
        generation_id=engine.spec.generation_id,
        space_id=engine.spec.space_id,
        provenance="RETRIEVAL_WINDOW",
    )
    engine.hits = (
        SimpleNamespace(
            query="plié",
            rank=1,
            score=0.88,
            row_id=0,
            source_path="/fixture/vfr.mp4",
            source_sha256="a" * 64,
            pts=3003,
            timebase_num=1001,
            timebase_den=30000,
            timestamp_human="00:00:00.100",
            thumbnail_path=None,
            thumbnail_status="NOT_OBSERVED",
            stream_index=0,
            temporal_interval_evidence=interval,
        ),
    )
    found = discover(DiscoveryRequest("plié"), context=ctx)
    assert found.status == "OK"
    cand = found.candidates[0]
    assert cand.evidence_class in approved_five
    assert cand.evidence_class == "MATCHED"
    assert cand.source_availability == "NOT_OBSERVED"
    assert cand.preview_availability == "NOT_OBSERVED"
    assert cand.interval_availability == "AVAILABLE"
    assert cand.interval_start_pts == 3003 and cand.interval_end_pts_exclusive == 6006
