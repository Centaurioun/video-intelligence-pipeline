"""Generated VFR contract for supplied retrieval hits and separate refinement.

The retrieval hit is test supplied; this does not exercise ranking or index I/O.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import SearchHit
from vip_fvs import retrieval_adapter
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace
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


def test_persistent_engine_ranks_generated_vfr_hits_with_container_pts(tmp_path: Path) -> None:
    """Exercise real index persistence, decode, ranking, and PTS provenance."""
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("ffmpeg/ffprobe unavailable")

    source = tmp_path / "generated-nonuniform-vfr.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "testsrc=size=64x48:rate=25:duration=1.2", "-vf",
            "select='not(mod(n\\,2))+not(mod(n\\,7))'", "-fps_mode", "vfr",
            "-c:v", "mpeg4", str(source),
        ],
        capture_output=True, text=True, check=True,
    )
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=index,time_base", "-show_entries", "frame=pts,pts_time", "-of", "json", str(source)],
        capture_output=True, text=True, check=True,
    ).stdout)
    stream = probe["streams"][0]
    numerator, denominator = (int(value) for value in stream["time_base"].split("/"))
    source_pts = [frame["pts"] for frame in probe["frames"]]
    assert numerator > 0 and denominator > 0
    assert len(source_pts) > 2 and len(set(source_pts)) == len(source_pts)
    assert len({right - left for left, right in zip(source_pts, source_pts[1:])}) > 1

    vectors: list[np.ndarray] = []

    def image_embedder(paths) -> np.ndarray:
        rows = np.zeros((len(paths), 768), dtype=np.float32)
        for row in rows:
            row[len(vectors)] = 1.0
            vectors.append(row.copy())
        return rows

    def text_embedder(texts) -> np.ndarray:
        assert texts == ["generated frame two"]
        return vectors[1][None, :]

    space = SemanticSpace(
        model_identity="synthetic-vfr-test", frozen_revision="fixture-v1",
        weights_sha256="0" * 64, processor_digest="synthetic",
        image_preprocessing_digest="synthetic", text_preprocessing_contract="fixture",
        embedding_dim=768, dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    # This fixture's output stream is ~35 frames/s with distinct 40/80 ms gaps;
    # sample at 50 ms so the persisted rows retain more than one source point.
    spec = build_generation_spec(space, sampling_interval_seconds=0.05)
    index_root = tmp_path / "persistent-index"
    engine.index_source(source, index_root, spec, image_embedder)
    results = engine.query(index_root, spec, ["generated frame two"], text_embedder, top_k=32)

    hits = results["generated frame two"]
    assert len(hits) > 1
    assert hits[0].rank == 1 and hits[0].score == pytest.approx(1.0)
    assert hits[0].row_id == 1
    assert type(hits[0].pts) is int
    assert hits[0].pts in source_pts
    assert all(type(hit.pts) is int and hit.pts in source_pts for hit in hits)
    assert all((hit.timebase_num, hit.timebase_den) == (numerator, denominator) for hit in hits)
    assert all(hit.source_sha256 == hashlib.sha256(source.read_bytes()).hexdigest() for hit in hits)
    assert len({hit.pts for hit in hits}) == len(hits)
