"""Generated VFR contract for supplied retrieval hits and separate refinement.

The retrieval hit is test supplied; this does not exercise ranking or index I/O.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from persistent_local_index.search import SearchHit
from vip_fvs import retrieval_adapter
from vip_fvs.refinement_adapter import refine_retrieval_candidate


def test_supplied_point_hit_preserves_source_pts_without_becoming_cut_authority(
    tmp_path: Path, monkeypatch,
) -> None:
    source = tmp_path / "generated-vfr.mp4"
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 80, 120, 40)))
    measured = parse_iso_bmff_timing(source)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert measured["pts_ticks"] == (0, 40, 80, 160, 280)

    # Deterministic test-only vector mapping guarantees a winner without model
    # execution or access to persistent index internals.
    point_vectors = {160: (1.0, 0.0), 280: (0.0, 1.0)}
    query_vector = (1.0, 0.0)
    ranked_pts = sorted(
        point_vectors,
        key=lambda pts: -sum(a * b for a, b in zip(query_vector, point_vectors[pts])),
    )
    hits = tuple(
        SearchHit(
            query="target phrase", rank=rank,
            score=sum(a * b for a, b in zip(query_vector, point_vectors[pts])), row_id=pts,
            source_path=str(source), source_sha256=digest, pts=pts,
            timebase_num=1, timebase_den=1000,
            timestamp_human=f"00:00:00.{pts:03d}", thumbnail_path=None,
            thumbnail_status="MISSING", stream_index=0,
        )
        for rank, pts in enumerate(ranked_pts, start=1)
    )
    monkeypatch.setattr(retrieval_adapter, "index_inputs", lambda *args: None)
    monkeypatch.setattr(
        retrieval_adapter, "query_generation",
        lambda root, spec, texts, embedder, *, top_k: {texts[0]: hits[:top_k]},
    )
    retrieval = retrieval_adapter.retrieve(
        {"source_path": source, "source_sha256": digest}, "target phrase",
        tmp_path / "index", fake_embedder=True,
    )

    assert len(retrieval.hits) == 2
    point = retrieval.hits[0]
    assert point.rank == 1 and point.pts == 160
    assert type(point.pts) is int
    assert (point.timebase_num, point.timebase_den) == (1, 1000)

    result = refine_retrieval_candidate(
        point, source_revision_id="generated-vfr", requested_pts=(160, 280),
        stream_index=0, selected_stream_index=0, attempt_id="generated-vfr-refine",
    )
    candidate = result.candidate
    assert candidate["time_base_or_rate"] == {"num": 1, "den": 1000}
    assert candidate["time_domain"] == "semantic_seconds"
    assert candidate["evidence_class"] == "MATCHED"
    assert candidate["binding_eligible"] is False
    assert candidate["refinement_eligibility"] == "NOT_ELIGIBLE"
    assert (candidate["start"], candidate["end"]) == (0, 1)
    assert "source_pts_interval" not in candidate
    assert result.measured_refinement["evidence_class"] == "MEASURED"
    assert result.measured_refinement["time_domain"] == "source_pts"
    assert result.measured_refinement["start_ticks"] == 160
    assert result.measured_refinement["end_ticks"] == 280
    assert result.measured_refinement["time_base"] == {"num": 1, "den": 1000}
    assert "frame_index" not in candidate and "cut" not in candidate
