"""TDD Task 6: read-only exact query with deterministic ordering and no decode.

The query surface is the cheapest and most reused part of the system, so its
*non-actions* are asserted as strictly as its actions:

* it must never invoke FFmpeg / decode source video;
* it must never image-re-embed indexed media (no `image_embedder` dependency);
* it must never mutate index state;
* inactive/superseded rows must never win;
* ties must order deterministically without float timestamp comparison.
"""
from __future__ import annotations

import hashlib
import inspect
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.search as search
from persistent_local_index.indexer import index_inputs, index_one_source
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import (
    SampleMeta,
    SearchHit,
    exact_top_k,
    query_generation,
)
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_spec,
    make_text_embedder,
    requires_ffmpeg,
    synth_video,
)

ROW_WIDTH = 768 * 4


# --- hand-built fixtures (no video needed) ---------------------------------


def _meta(row_id: int, *, active: bool = True, sha: str = "a" * 64,
          pts: int = 0, num: int = 1, den: int = 1000) -> SampleMeta:
    return SampleMeta(
        row_id=row_id,
        source_sha256=sha,
        source_path=f"/media/{sha[:4]}.mp4",
        pts=pts,
        timebase_num=num,
        timebase_den=den,
        timestamp_human=f"00:00:{pts * num / den:06.3f}",
        thumbnail_path=f"thumbs/{row_id}.jpg",
        active=active,
    )


def _matrix(*vectors) -> np.ndarray:
    return np.stack([np.asarray(v, dtype=np.float32) for v in vectors]).astype(np.float32)


def _axis(index: int, value: float = 1.0) -> np.ndarray:
    vector = np.zeros(768, dtype=np.float32)
    vector[index] = value
    return vector


# --- exact search ----------------------------------------------------------


def test_exact_top_k_returns_descending_scores():
    query = _axis(0)
    vectors = _matrix(_axis(0), _axis(0) * 0.5, _axis(1))
    metadata = {0: _meta(0), 1: _meta(1), 2: _meta(2)}
    hits = exact_top_k(vectors, query, metadata, 3)
    assert [h.rank for h in hits] == [1, 2, 3]
    assert hits[0].row_id == 0
    assert hits[0].score == pytest.approx(1.0)
    assert hits[0].score >= hits[1].score >= hits[2].score


def test_exact_top_k_respects_top_k_limit():
    vectors = _matrix(*[_axis(0, 1.0 - i * 0.01) for i in range(10)])
    metadata = {i: _meta(i) for i in range(10)}
    assert len(exact_top_k(vectors, _axis(0), metadata, 3)) == 3
    assert len(exact_top_k(vectors, _axis(0), metadata, 50)) == 10


def test_exact_top_k_masks_inactive_rows():
    query = _axis(0)
    # row 0 would win on score but is inactive
    vectors = _matrix(_axis(0), _axis(0) * 0.5)
    metadata = {0: _meta(0, active=False), 1: _meta(1)}
    hits = exact_top_k(vectors, query, metadata, 5)
    assert [h.row_id for h in hits] == [1]
    assert all(h.score > -np.inf for h in hits)


def test_unknown_or_inactive_rows_are_never_returned():
    vectors = _matrix(_axis(0))
    metadata = {99: _meta(99)}  # row_id 99 does not exist in the matrix
    hits = exact_top_k(vectors, _axis(0), metadata, 5)
    assert hits == ()


def test_ties_break_deterministically_by_source_then_pts_then_row():
    query = _axis(0)
    # All four rows have identical score 1.0.
    vectors = _matrix(_axis(0), _axis(0), _axis(0), _axis(0))
    metadata = {
        0: _meta(0, sha="b" * 64, pts=100),
        1: _meta(1, sha="a" * 64, pts=200),
        2: _meta(2, sha="a" * 64, pts=100),
        3: _meta(3, sha="a" * 64, pts=100),
    }
    first = exact_top_k(vectors, query, metadata, 4)
    assert [h.row_id for h in first] == [2, 3, 1, 0]
    for _ in range(5):
        assert [h.row_id for h in exact_top_k(vectors, query, metadata, 4)] == [2, 3, 1, 0]


def test_tie_order_uses_normalized_rational_pts_not_float_seconds():
    """1/3 s and 2/6 s are the same instant; ordering must be exact-rational."""
    query = _axis(0)
    vectors = _matrix(_axis(0), _axis(0), _axis(0))
    metadata = {
        0: _meta(0, sha="a" * 64, pts=2, num=1, den=6),   # 0.3333...
        1: _meta(1, sha="a" * 64, pts=1, num=1, den=3),   # 0.3333... (same instant)
        2: _meta(2, sha="a" * 64, pts=1, num=1, den=6),   # 0.1666... (earlier)
    }
    hits = exact_top_k(vectors, query, metadata, 11)
    # earlier instant first; the two equal instants then order by row_id
    assert [h.row_id for h in hits] == [2, 0, 1]


def test_pts_time_is_not_compared_as_float():
    """Ordering must use exact rational arithmetic, not float64.

    Asserting that the source merely contains the word ``Fraction`` passes on the
    import statement alone and tests no behaviour.  This exercises the property
    directly: two adjacent integer ticks beyond float64's exact integer range are
    indistinguishable as floats, yet exact rational comparison must order them.
    """
    from fractions import Fraction

    beyond_float_exact = 2**53
    lower = search.pts_instant(beyond_float_exact, 1, 1)
    upper = search.pts_instant(beyond_float_exact + 1, 1, 1)

    assert isinstance(upper, Fraction)
    assert float(beyond_float_exact + 1) == float(beyond_float_exact), (
        "the fixture must actually exceed float64 exact integer range"
    )
    assert upper > lower, "exact rational ordering must distinguish adjacent ticks"
    # Distinct rational presentations of the same instant stay exactly equal.
    assert search.pts_instant(2, 1, 3) == search.pts_instant(4, 1, 6)


def test_equal_score_tie_orders_by_exact_rational_instant_not_float():
    """A tie must be broken by exact rational time, never by lossy float.

    These two instants are indistinguishable as float64 (both round to
    0.3333333333333333) but differ exactly, so a float sort key would fall
    through to ``row_id`` and silently reverse the documented order.
    """
    sha = "a" * 64
    metadata = {
        0: _meta(0, sha=sha, pts=1, num=1, den=3),
        1: _meta(1, sha=sha, pts=3333333333333333, num=1, den=10**16),
    }
    vectors = _matrix(_axis(0), _axis(0))

    hits = exact_top_k(vectors, _axis(0), metadata, 2)

    assert float(1 / 3) == float(3333333333333333 / 10**16), "fixture must be float-equal"
    assert search.pts_instant(1, 1, 3) > search.pts_instant(3333333333333333, 1, 10**16)
    assert [hit.row_id for hit in hits] == [1, 0], (
        "the exact rational instant, not float seconds or row_id, must break the tie"
    )


def test_exact_top_k_rejects_empty_matrix_and_bad_top_k():
    assert exact_top_k(np.zeros((0, 768), dtype=np.float32), _axis(0), {}, 5) == ()
    vectors = _matrix(_axis(0))
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        exact_top_k(vectors, _axis(0), {0: _meta(0)}, 0)


def test_exact_top_k_rejects_query_shape_mismatch():
    with pytest.raises(ValueError, match="QUERY_SHAPE"):
        exact_top_k(_matrix(_axis(0)), np.zeros(10, dtype=np.float32), {0: _meta(0)}, 1)


def test_hit_carries_full_provenance():
    vectors = _matrix(_axis(0))
    metadata = {0: _meta(0, sha="c" * 64, pts=1234)}
    hit = exact_top_k(vectors, _axis(0), metadata, 1)[0]
    assert isinstance(hit, SearchHit)
    assert hit.source_sha256 == "c" * 64
    assert hit.pts == 1234
    assert hit.timebase_den == 1000
    assert hit.thumbnail_path == "thumbs/0.jpg"
    assert hit.thumbnail_status == "PRESENT"
    # Pin the remaining provenance fields explicitly.  A tautology here
    # (e.g. ``hit.query != "" or hit.query == ""``) proves nothing and cannot
    # fail under any implementation.
    assert hit.rank == 1
    assert hit.row_id == 0
    assert hit.source_path == "/media/cccc.mp4"
    assert hit.timebase_num == 1
    assert hit.timestamp_human == "00:00:01.234"


@requires_ffmpeg
def test_query_returns_revision_from_ranked_source_location(tmp_path: Path):
    media = tmp_path / "media"
    source = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    index_inputs(
        source, index_root, spec, make_image_embedder(), source_revision_id="revision-17"
    )
    hit = query_generation(
        index_root, spec, ["red"], make_text_embedder(), top_k=1
    )["red"][0]
    assert hit.source_revision_id == "revision-17"
    assert hit.source_path == str(source)
    assert hit.source_sha256 == sha256_file(source)


# --- query surface non-actions --------------------------------------------


@requires_ffmpeg
def test_query_api_has_no_image_embedder_dependency():
    """Query must be structurally incapable of image re-embedding."""
    signature = inspect.signature(query_generation)
    parameters = set(signature.parameters)
    assert "text_embedder" in parameters
    assert not any("image" in name for name in parameters), (
        f"query surface exposes an image dependency: {sorted(parameters)}"
    )


@requires_ffmpeg
def test_query_never_invokes_ffmpeg_or_video_decode(monkeypatch, tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    calls: list[object] = []
    real_run = subprocess.run

    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real_run(cmd, *a, **k)

    monkeypatch.setattr(subprocess, "run", spy)
    hits = query_generation(
        index_root, spec, ["anything"], make_text_embedder(), top_k=3
    )
    assert hits
    flat = " ".join(
        " ".join(map(str, c)) if isinstance(c, (list, tuple)) else str(c) for c in calls
    )
    assert "ffmpeg" not in flat, "QUERY_DECODED_VIDEO"
    assert "ffprobe" not in flat, "QUERY_PROBED_VIDEO"
    assert "-show_frames" not in flat


@requires_ffmpeg
def test_query_does_not_mutate_index_state(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    vectors_before = generation.vectors.read_bytes()
    db_before = generation.database.read_bytes()
    thumbnails_before = sorted(p.name for p in generation.thumbs.iterdir())

    query_generation(index_root, spec, ["q1", "q2"], make_text_embedder(), top_k=3)

    assert generation.vectors.read_bytes() == vectors_before, "query rewrote vectors"
    assert generation.database.read_bytes() == db_before, "query rewrote the database"
    assert sorted(p.name for p in generation.thumbs.iterdir()) == thumbnails_before


@requires_ffmpeg
def test_query_rejects_semantic_space_mismatch_before_scoring(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    index_one_source(
        media / "a.mp4", open_or_create_generation(index_root, spec), spec, make_image_embedder()
    )
    other = build_generation_spec(
        _space_with_other_processor()
    )
    called = []

    def exploding(texts):
        called.append(texts)
        raise AssertionError("text embedding must not run on a space mismatch")

    with pytest.raises(ValueError, match="processor_digest"):
        query_generation(index_root, other, ["q"], exploding, top_k=3)
    assert called == [], "space mismatch was detected only after embedding"


def _space_with_other_processor():
    from dataclasses import replace

    from conftest import make_semantic_space

    return replace(make_semantic_space(), processor_digest="different-processor")


@requires_ffmpeg
def test_missing_thumbnail_is_reported_without_source_decode(
    monkeypatch, tmp_path: Path
):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    # delete every retained thumbnail: cache loss, not evidence loss
    for thumb in generation.thumbs.iterdir():
        thumb.unlink()

    calls: list[object] = []
    real_run = subprocess.run

    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real_run(cmd, *a, **k)

    monkeypatch.setattr(subprocess, "run", spy)
    hits = query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=3)["q"]
    assert hits
    assert all(hit.thumbnail_status == "MISSING" for hit in hits)
    flat = " ".join(
        " ".join(map(str, c)) if isinstance(c, (list, tuple)) else str(c) for c in calls
    )
    assert "ffmpeg" not in flat, "query decoded source to repair a missing thumbnail"


@requires_ffmpeg
def test_inactive_rows_cannot_win_after_supersession(tmp_path: Path):
    media = tmp_path / "media"
    path = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    first = index_one_source(path, generation, spec, embedder)
    old_sha = first.source_sha256

    synth_video(path, colour="green", seconds=10.0)
    second = index_one_source(path, generation, spec, embedder)
    assert second.source_sha256 != old_sha

    # Query with the OLD digest's own embedding: it must not surface old rows.
    query = deterministic_vector(embedder.digests[0][0]).reshape(1, 768)
    results = query_generation(index_root, spec, ["q"], lambda texts: query, top_k=50)
    hits = results["q"]
    assert hits
    assert all(hit.source_sha256 != old_sha for hit in hits), "inactive rows won search"
    conn = connect_db(generation)
    old_active = conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (old_sha,)
    ).fetchone()[0]
    conn.close()
    assert old_active == 0


@requires_ffmpeg
def test_manifest_commit_count_larger_than_sqlite_fails_closed(tmp_path: Path):
    import json

    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    raw = json.loads(generation.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = raw["committed_rows"] + 5
    generation.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE"):
        query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=3)


@requires_ffmpeg
def test_stale_lower_manifest_mirror_is_tolerated_read_only(tmp_path: Path):
    import json

    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    result = index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    raw = json.loads(generation.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = 0
    generation.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    manifest_bytes = generation.manifest.read_bytes()

    hits = query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=5)["q"]
    assert hits, "stale-lower mirror must still serve the SQLite-committed prefix"
    assert generation.manifest.read_bytes() == manifest_bytes, (
        "read-only query repaired the manifest mirror"
    )


@requires_ffmpeg
def test_vector_file_shorter_than_committed_fails_closed(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())
    with generation.vectors.open("r+b") as fh:
        fh.truncate(ROW_WIDTH // 2)
    with pytest.raises(ValueError, match="VECTOR_FILE_SHORTER_THAN_COMMITTED"):
        query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=3)


@requires_ffmpeg
def test_multiple_queries_share_one_embedding_batch(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    batches: list[list[str]] = []

    def recorder(texts):
        batches.append(list(texts))
        return np.stack([deterministic_vector(t) for t in texts]).astype(np.float32)

    results = query_generation(index_root, spec, ["one", "two", "three"], recorder, top_k=2)
    assert set(results) == {"one", "two", "three"}
    assert len(batches) == 1, "queries must be embedded in one process-wide batch"


@requires_ffmpeg
def test_query_returns_provenance_for_every_hit(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    result = index_one_source(media / "a.mp4", generation, spec, make_image_embedder())

    hits = query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=3)[ "q"]
    assert len(hits) == min(3, result.row_end)
    for hit in hits:
        assert hit.source_sha256 == result.source_sha256
        assert hit.timebase_num > 0 and hit.timebase_den > 0
        assert isinstance(hit.pts, int)
        assert hit.timestamp_human
        assert hit.rank >= 1
