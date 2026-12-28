"""TDD unit tests for src/vip_fvs/candidate_quality.py (W1/M1)."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import pytest

from gate0.policy import PolicyDecision
from vip_fvs import candidate_quality, source_adapter
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
from vip_fvs.multi_source_retrieval import MultiSourceRetrievalCandidate
from vip_fvs.reels_contracts import (
    CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
    MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
)
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_semantic_space, fake_text_embedder


def _cand(
    *,
    query: str = "red clip",
    rank: int = 1,
    score: float = 0.9,
    revision_id: str = "rev_a",
    occurrence_id: str = "occ_a",
    source_path: str = "/tmp/a.mp4",
    source_sha256: str = "1" * 64,
    pts: int = 25,
    tb_num: int = 1,
    tb_den: int = 25,
    row_id: int = 1,
    selected_stream_index: int | None = 0,
    stream_attribution_state: str = "VERIFIED",
) -> MultiSourceRetrievalCandidate:
    return MultiSourceRetrievalCandidate(
        query=query,
        rank=rank,
        score=score,
        revision_id=revision_id,
        content_id="cnt_1",
        source_path=source_path,
        source_sha256=source_sha256,
        generation_id="gen_1",
        space_id="space_1",
        source_sample_pts=pts,
        source_timebase_num=tb_num,
        source_timebase_den=tb_den,
        timestamp_human="00:00:01.000",
        thumbnail_path=None,
        thumbnail_status="MISSING",
        candidate_type="POINT",
        evidence_class="MATCHED",
        binding_eligible=False,
        occurrence_id=occurrence_id,
        occurrence_identity_state="VERIFIED",
        row_id=row_id,
        selected_stream_index=selected_stream_index,
        stream_attribution_state=stream_attribution_state,  # type: ignore[arg-type]
        inventory_digest="2" * 64,
    )


def test_cross_source_diversity_caps_and_deferred_preservation() -> None:
    c1 = _cand(rank=1, score=0.95, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", pts=25, row_id=1)
    c2 = _cand(rank=2, score=0.94, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", pts=100, row_id=2)
    c3 = _cand(rank=3, score=0.90, revision_id="rev_b", occurrence_id="occ_b", source_path="/tmp/b.mp4", source_sha256="3" * 64, pts=25, row_id=3)

    rt = CheckedLocalSemanticRuntime(
        image_embedder=fake_image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=fake_semantic_space(),
        fake=True,
    )
    cfg = candidate_quality.CandidateQualityConfig(
        max_per_occurrence=1,
        prefer_cross_source_diversity=True,
        require_verified_stream=True,
    )
    report = candidate_quality.diversify_candidates(
        (c1, c2, c3), runtime=rt, config=cfg, query="red clip"
    )
    assert [v.candidate.occurrence_id for v in report.selected_candidates] == ["occ_a", "occ_b"]
    assert [v.diversified_rank for v in report.selected_candidates] == [1, 2]
    assert len(report.deferred_candidates) == 1
    assert report.deferred_candidates[0].selection_disposition == "DEFERRED_BY_DIVERSITY_CAP"
    assert report.deferred_candidates[0].candidate.row_id == 2
    assert report.coverage.embedding_mode == "SYNTHETIC_FAKE_EMBEDDINGS"
    assert report.coverage.semantic_quality_claimed is False
    assert report.coverage.synthetic_embeddings_notice is not None
    assert report.coverage.empty_result_status == "HAS_CANDIDATES"


def test_presentation_only_duplicate_and_near_duplicate_grouping() -> None:
    # Identical content occurrences at exact same rational PTS across two files.
    dup_a = _cand(rank=1, score=0.9, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", source_sha256="a" * 64, pts=25, tb_num=1, tb_den=25, row_id=1)
    dup_b = _cand(rank=2, score=0.9, revision_id="rev_b", occurrence_id="occ_b", source_path="/tmp/b.mp4", source_sha256="a" * 64, pts=1000, tb_num=1, tb_den=1000, row_id=2)
    # Near-duplicate within 1s on same source.
    near_a2 = _cand(rank=3, score=0.85, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", source_sha256="a" * 64, pts=50, tb_num=1, tb_den=25, row_id=3)

    groups = candidate_quality.group_presentation_duplicates(
        (dup_a, dup_b, near_a2),
        near_duplicate_window_seconds=Fraction(2, 1),
    )
    kinds = {g.group_kind for g in groups}
    assert "IDENTICAL_CONTENT_OCCURRENCES" in kinds
    assert "TEMPORAL_PROXIMITY_SAME_SOURCE" in kinds
    for g in groups:
        assert g.presentation_only is True
        assert g.source_deletion_performed is False
        assert g.representative.candidate_type == "POINT"


def test_coverage_limitations_missing_source_empty_result_and_unestablished_stream(tmp_path: Path) -> None:
    media = tmp_path / "media"
    media.mkdir()
    p1 = media / "one.mp4"
    p2 = media / "two.mp4"
    p1.write_bytes(b"one")
    p2.write_bytes(b"two")
    b1 = source_adapter.inventory_source(
        p1, tmp_path / "i1",
        PolicyDecision("p1", ("r1",), "DISCOVER", "SYNTHETIC", ("source_manifest", "discovery_authorization"), "local_only", "SOURCE_REFERENCE", "2099-01-01T00:00:00Z", None, "a" * 64, "ALLOW", True),
        occurrence_id="occ_1", revision_id="r1", now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    b2 = source_adapter.inventory_source(
        p2, tmp_path / "i2",
        PolicyDecision("p2", ("r2",), "DISCOVER", "SYNTHETIC", ("source_manifest", "discovery_authorization"), "local_only", "SOURCE_REFERENCE", "2099-01-01T00:00:00Z", None, "a" * 64, "ALLOW", True),
        occurrence_id="occ_2", revision_id="r2", now="2026-01-01T00:00:00Z",
        expected_egress_manifest_digest="a" * 64,
    )
    manifest = source_adapter.build_multi_source_manifest((b1, b2), schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)

    empty_report = candidate_quality.diversify_candidates((), manifest=manifest, query="none")
    assert empty_report.coverage.empty_result_status == "NO_MATCHING_CANDIDATES"
    assert empty_report.coverage.manifest_occurrence_count == 2
    assert empty_report.coverage.represented_occurrence_count == 0
    assert len(empty_report.coverage.unrepresented_occurrences) == 2

    # Unestablished stream fails closed when require_verified_stream=True.
    bad_cand = _cand(selected_stream_index=None, stream_attribution_state="UNESTABLISHED")
    with pytest.raises(ValueError, match=CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        candidate_quality.diversify_candidates(
            (bad_cand,),
            config=candidate_quality.CandidateQualityConfig(require_verified_stream=True),
            query="q",
        )


def test_query_formulation_comparison_and_tie_breaks() -> None:
    c1 = _cand(query="red", rank=2, score=0.8, revision_id="rev_b", occurrence_id="occ_b", source_path="/tmp/b.mp4", source_sha256="2" * 64, row_id=2)
    c2 = _cand(query="red", rank=1, score=0.8, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", source_sha256="1" * 64, row_id=1)
    c3 = _cand(query="crimson", rank=1, score=0.75, revision_id="rev_a", occurrence_id="occ_a", source_path="/tmp/a.mp4", source_sha256="1" * 64, row_id=1)

    cmp_report = candidate_quality.compare_query_formulations({"red": (c1, c2), "crimson": (c3,)})
    assert len(cmp_report.entries) == 2
    assert cmp_report.pairwise_jaccard["crimson|red"] == pytest.approx(0.5)
    # Deterministic tie break puts source_sha256 "1"*64 before "2"*64.
    red_report = candidate_quality.diversify_candidates((c1, c2), query="red")
    assert [v.candidate.source_sha256 for v in red_report.selected_candidates] == ["1" * 64, "2" * 64]

    with pytest.raises(ValueError, match="NO_QUERIES"):
        candidate_quality.compare_query_formulations({})


def test_compare_query_formulations_normalizes_cross_timebase_instants() -> None:
    # 10 @ 1/25 == 20 @ 1/50 == 2/5 seconds for the same occurrence.
    c_25 = _cand(query="q1", rank=1, score=0.9, occurrence_id="occ_a", pts=10, tb_num=1, tb_den=25, row_id=1)
    c_50 = _cand(query="q2", rank=1, score=0.8, occurrence_id="occ_a", pts=20, tb_num=1, tb_den=50, row_id=2)
    c_other = _cand(query="q2", rank=2, score=0.7, occurrence_id="occ_a", pts=21, tb_num=1, tb_den=50, row_id=3)

    same_cmp = candidate_quality.compare_query_formulations({"q1": (c_25,), "q2": (c_50,)})
    assert same_cmp.pairwise_jaccard["q1|q2"] == pytest.approx(1.0)

    partial_cmp = candidate_quality.compare_query_formulations({"q1": (c_25,), "q2": (c_50, c_other)})
    assert partial_cmp.pairwise_jaccard["q1|q2"] == pytest.approx(0.5)


def test_bounded_cluster_span_prevents_chaining_on_4_5s_cadence() -> None:
    # Consecutive 4.5s hits on a single source: 0.0s, 4.5s, 9.0s, 13.5s.
    hits = tuple(
        _cand(
            rank=idx + 1,
            score=0.95 - idx * 0.05,
            pts=pts,
            tb_num=1,
            tb_den=10,
            row_id=idx + 1,
        )
        for idx, pts in enumerate((0, 45, 90, 135))
    )

    # Direct callers still get the 2.0s default unless they pass their cadence.
    assert candidate_quality.group_presentation_duplicates(hits) == ()

    # Default max_cluster_span_seconds=None bounds span to near_duplicate_window_seconds (4.5s).
    groups_4_5 = candidate_quality.group_presentation_duplicates(
        hits, near_duplicate_window_seconds=Fraction(9, 2)
    )
    assert len(groups_4_5) == 2
    assert [len(g.members) for g in groups_4_5] == [2, 2]
    assert [{m.source_sample_pts for m in g.members} for g in groups_4_5] == [
        {0, 45},
        {90, 135},
    ]
    for grp in groups_4_5:
        assert grp.group_kind == "TEMPORAL_PROXIMITY_SAME_SOURCE"
        assert grp.presentation_only is True
        assert grp.source_deletion_performed is False
        assert grp.representative.candidate_type == "POINT"
        assert grp.representative.evidence_class == "MATCHED"
        assert grp.representative.binding_eligible is False

    # Explicit 9.0s max span groups 0.0s, 4.5s, 9.0s and splits before 13.5s.
    groups_9_0 = candidate_quality.group_presentation_duplicates(
        hits,
        near_duplicate_window_seconds=Fraction(9, 2),
        max_cluster_span_seconds=Fraction(9, 1),
    )
    assert len(groups_9_0) == 1
    assert {m.source_sample_pts for m in groups_9_0[0].members} == {0, 45, 90}

    # Step-gap is still enforced even when total span would allow inclusion.
    gapped = (
        _cand(rank=1, score=0.9, pts=0, tb_num=1, tb_den=10, row_id=1),
        _cand(rank=2, score=0.85, pts=15, tb_num=1, tb_den=10, row_id=2),
        _cand(rank=3, score=0.8, pts=50, tb_num=1, tb_den=10, row_id=3),
    )
    gapped_groups = candidate_quality.group_presentation_duplicates(
        gapped,
        near_duplicate_window_seconds=Fraction(2, 1),
        max_cluster_span_seconds=Fraction(6, 1),
    )
    assert len(gapped_groups) == 1
    assert {m.source_sample_pts for m in gapped_groups[0].members} == {0, 15}


def test_config_and_grouping_validate_and_serialize_max_cluster_span() -> None:
    default_cfg = candidate_quality.CandidateQualityConfig()
    assert default_cfg.near_duplicate_window_seconds == Fraction(2, 1)
    assert default_cfg.max_cluster_span_seconds is None
    assert default_cfg.to_record()["max_cluster_span_seconds"] is None

    explicit_cfg = candidate_quality.CandidateQualityConfig(
        near_duplicate_window_seconds=(9, 2),  # type: ignore[arg-type]
        max_cluster_span_seconds=(18, 2),  # type: ignore[arg-type]
    )
    assert explicit_cfg.near_duplicate_window_seconds == Fraction(9, 2)
    assert explicit_cfg.max_cluster_span_seconds == Fraction(9, 1)
    rec = explicit_cfg.to_record()
    assert rec["near_duplicate_window_seconds"] == {"numerator": 9, "denominator": 2}
    assert rec["max_cluster_span_seconds"] == {"numerator": 9, "denominator": 1}

    with pytest.raises(ValueError, match="non-negative"):
        candidate_quality.CandidateQualityConfig(max_cluster_span_seconds=Fraction(-1, 2))
    with pytest.raises(ValueError, match="max_cluster_span_seconds"):
        candidate_quality.CandidateQualityConfig(
            near_duplicate_window_seconds=Fraction(9, 2),
            max_cluster_span_seconds=Fraction(4, 1),
        )
    with pytest.raises(ValueError, match="tuple"):
        candidate_quality.CandidateQualityConfig(max_cluster_span_seconds=(1, 0))  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Fraction"):
        candidate_quality.CandidateQualityConfig(max_cluster_span_seconds=4.5)  # type: ignore[arg-type]

    sample = (_cand(rank=1, pts=0, row_id=1), _cand(rank=2, pts=25, row_id=2))
    with pytest.raises(ValueError, match="non-negative"):
        candidate_quality.group_presentation_duplicates(
            sample, max_cluster_span_seconds=Fraction(-1, 1)
        )
    with pytest.raises(ValueError, match="max_cluster_span_seconds"):
        candidate_quality.group_presentation_duplicates(
            sample,
            near_duplicate_window_seconds=Fraction(9, 2),
            max_cluster_span_seconds=Fraction(2, 1),
        )


def test_diversify_candidates_preserves_multi_group_membership() -> None:
    dup_a = _cand(
        rank=1, score=0.95, revision_id="rev_a", occurrence_id="occ_a",
        source_path="/tmp/a.mp4", source_sha256="a" * 64, pts=25, tb_num=1, tb_den=25, row_id=1,
    )
    dup_b = _cand(
        rank=2, score=0.90, revision_id="rev_b", occurrence_id="occ_b",
        source_path="/tmp/b.mp4", source_sha256="a" * 64, pts=1000, tb_num=1, tb_den=1000, row_id=2,
    )
    near_a2 = _cand(
        rank=3, score=0.85, revision_id="rev_a", occurrence_id="occ_a",
        source_path="/tmp/a.mp4", source_sha256="a" * 64, pts=50, tb_num=1, tb_den=25, row_id=3,
    )
    solo = _cand(
        rank=4, score=0.70, revision_id="rev_c", occurrence_id="occ_c",
        source_path="/tmp/c.mp4", source_sha256="c" * 64, pts=250, tb_num=1, tb_den=25, row_id=4,
    )

    report = candidate_quality.diversify_candidates(
        (dup_a, dup_b, near_a2, solo),
        config=candidate_quality.CandidateQualityConfig(
            near_duplicate_window_seconds=Fraction(2, 1),
            max_cluster_span_seconds=Fraction(2, 1),
        ),
        query="multi group",
    )
    assert len(report.duplicate_groups) == 2
    expected_ids = tuple(g.group_id for g in report.duplicate_groups)

    views_by_row = {v.candidate.row_id: v for v in report.selected_candidates}
    view_a = views_by_row[1]
    assert view_a.duplicate_group_ids == expected_ids
    assert view_a.duplicate_group_id == expected_ids[0]
    assert view_a.to_record()["duplicate_group_ids"] == list(expected_ids)
    assert view_a.to_record()["duplicate_group_id"] == expected_ids[0]

    view_solo = views_by_row[4]
    assert view_solo.duplicate_group_id is None
    assert view_solo.duplicate_group_ids == ()
    assert view_solo.to_record()["duplicate_group_ids"] == []

