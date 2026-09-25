"""TDD Task 5: index-level integrity — contiguous rows, exact provenance, invariants.

These tests assert the properties that make the index trustworthy rather than
merely populated: half-open contiguous row ranges, one vector row per sample row,
vectors bound to their own samples, digest-addressable reuse, and no cross-source
row aliasing.
"""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.indexer import discover_inputs, index_inputs, index_one_source
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import load_manifest
from persistent_local_index.storage import (
    WriterLock,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_spec,
    requires_ffmpeg,
    synth_video,
)

pytestmark = requires_ffmpeg

ROW_WIDTH = 768 * 4


@pytest.fixture()
def index_root(tmp_path: Path) -> Path:
    return tmp_path / "index-root"


def test_row_ranges_are_half_open_and_contiguous(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    b = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    c = synth_video(media / "c.mp4", colour="green", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()

    results = [index_one_source(v, generation, spec, embedder) for v in (a, b, c)]
    assert [r.disposition for r in results] == ["INDEXED"] * 3
    assert results[0].row_start == 0
    for previous, current in zip(results, results[1:]):
        assert current.row_start == previous.row_end, "row ranges must be contiguous"
    conn = connect_db(generation)
    rows, byte_count = read_committed_counts(conn)
    assert rows == results[-1].row_end
    assert byte_count == rows * ROW_WIDTH
    spans = conn.execute(
        "SELECT row_start, row_end FROM source_objects ORDER BY row_start"
    ).fetchall()
    assert [(s[0], s[1]) for s in spans] == [
        (r.row_start, r.row_end) for r in results
    ]
    conn.close()


def test_one_vector_row_per_sample_row(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    spec = make_spec()
    summary = index_inputs(media, index_root, spec, make_image_embedder())
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    sample_rows = conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
    committed_rows, committed_bytes = read_committed_counts(conn)
    conn.close()
    assert summary.indexed == 2
    assert committed_rows == sample_rows
    assert committed_bytes == committed_rows * ROW_WIDTH


def test_committed_vector_prefix_matches_staged_embedding_order(
    index_root: Path, tmp_path: Path
):
    """Row i's persisted vector is the embedding of row i's own embedded image.

    The embedder records the byte digest of each image it was handed, so the
    persisted matrix can be checked position-by-position against the embedding
    that produced it.
    """
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    b = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    results = []
    for video in (a, b):
        results.append(index_one_source(video, generation, spec, embedder))

    conn = connect_db(generation)
    committed_rows, _ = read_committed_counts(conn)
    vectors = np.frombuffer(generation.vectors.read_bytes(), dtype="<f4").reshape(
        committed_rows, 768
    )
    rows = conn.execute(
        "SELECT row_id, source_sha256, thumbnail_relpath FROM samples ORDER BY row_id"
    ).fetchall()
    conn.close()

    assert len(rows) == committed_rows
    # Sources are indexed sequentially, so concatenating each call's recorded
    # digests in call order reproduces the exact persisted row order.
    expected_digests: list[str] = [
        digest for call_digests in embedder.digests for digest in call_digests
    ]
    assert len(expected_digests) == committed_rows
    for row in rows:
        thumb = generation.root / row["thumbnail_relpath"]
        assert thumb.is_file(), "thumbnail must be published for every row"
        expected = deterministic_vector(expected_digests[row["row_id"]])
        np.testing.assert_allclose(
            vectors[row["row_id"]], expected, rtol=0, atol=1e-6,
            err_msg=f"vector row {row['row_id']} does not match its own embedded image",
        )


def test_duplicate_reuse_preserves_original_vector_rows(index_root: Path, tmp_path: Path):
    """Reusing a digest must not rewrite or shift the original vector rows."""
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    copy = media / "a-copy.mp4"
    shutil.copy2(a, copy)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    first = index_one_source(a, generation, spec, embedder)
    before = generation.vectors.read_bytes()
    second = index_one_source(copy, generation, spec, embedder)
    assert second.disposition == "REUSED_DUPLICATE"
    assert generation.vectors.read_bytes() == before, "duplicate reuse rewrote vectors"
    assert (second.row_start, second.row_end) == (first.row_start, first.row_end)


def test_duplicate_source_does_not_alias_other_sources_rows(
    index_root: Path, tmp_path: Path
):
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    b = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    a_copy = media / "a-copy.mp4"
    shutil.copy2(a, a_copy)

    spec = make_spec()
    embedder = make_image_embedder()
    summary = index_inputs(media, index_root, spec, embedder)
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    committed_rows, _ = read_committed_counts(conn)

    # a and a_copy share one range; b owns a disjoint range
    a_sha, b_sha = sha256_file(a), sha256_file(b)
    range_a = conn.execute(
        "SELECT row_start, row_end FROM source_objects WHERE source_sha256=?", (a_sha,)
    ).fetchone()
    range_b = conn.execute(
        "SELECT row_start, row_end FROM source_objects WHERE source_sha256=?", (b_sha,)
    ).fetchone()
    conn.close()

    assert summary.indexed == 2
    assert summary.reused == 1
    assert len(embedder.calls) == 2, "duplicate must not be re-embedded"
    assert range_a["row_end"] <= range_b["row_start"] or range_b["row_end"] <= range_a["row_start"]
    # exactly one set of rows for the shared digest
    assert range_a["row_end"] - range_a["row_start"] + (
        range_b["row_end"] - range_b["row_start"]
    ) == committed_rows


def test_generation_is_stable_across_invocations(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", seconds=10.0)
    spec = make_spec()
    first = index_inputs(media, index_root, spec, make_image_embedder())
    second = index_inputs(media, index_root, spec, make_image_embedder())
    assert first.generation_id == second.generation_id == spec.generation_id
    generation = open_or_create_generation(index_root, spec)
    assert generation.root.name == spec.generation_id
    assert load_manifest(generation.manifest)["generation_id"] == spec.generation_id


def test_source_revision_is_recorded_per_location_for_duplicate_content(
    index_root: Path, tmp_path: Path
):
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", seconds=10.0)
    b = media / "b.mp4"
    shutil.copy2(a, b)
    spec = make_spec()
    index_inputs(a, index_root, spec, make_image_embedder(), source_revision_id="rev-a")
    index_inputs(b, index_root, spec, make_image_embedder(), source_revision_id="rev-b")

    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    rows = conn.execute(
        "SELECT path, source_revision_id FROM source_locations ORDER BY path"
    ).fetchall()
    conn.close()
    assert [(row["path"], row["source_revision_id"]) for row in rows] == [
        (str(a), "rev-a"), (str(b), "rev-b")
    ]


def test_source_revision_is_rejected_for_directory_input(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", seconds=10.0)
    with pytest.raises(ValueError, match="SOURCE_REVISION_REQUIRES_FILE_INPUT"):
        index_inputs(media, index_root, make_spec(), make_image_embedder(), source_revision_id="rev")


def test_two_specs_create_two_isolated_generations(tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", seconds=10.0)
    index_root = tmp_path / "shared-root"
    spec_a = make_spec(processor_digest="proc-a")
    spec_b = make_spec(processor_digest="proc-b")
    assert spec_a.generation_id != spec_b.generation_id

    # v1 refuses to co-locate a second, incompatible space under one index root.
    index_inputs(media, index_root, spec_a, make_image_embedder())
    with pytest.raises(ValueError, match="processor_digest"):
        open_or_create_generation(index_root, spec_b)

    # separate roots are the supported isolation: an independent, self-contained space
    other_root = tmp_path / "other-root"
    summary_b = index_inputs(media, other_root, spec_b, make_image_embedder())
    assert summary_b.generation_id == spec_b.generation_id
    assert summary_b.indexed == 1
    generation_a = open_or_create_generation(index_root, spec_a)
    generation_b = open_or_create_generation(other_root, spec_b)
    conn_a = connect_db(generation_a)
    conn_b = connect_db(generation_b)
    rows_a, bytes_a = read_committed_counts(conn_a)
    rows_b, bytes_b = read_committed_counts(conn_b)
    conn_a.close()
    conn_b.close()
    assert (rows_a, bytes_a) == (rows_b, bytes_b), "generations must be independent"
    assert generation_a.root != generation_b.root
    # and each generation's own vectors file holds exactly its own committed prefix
    assert generation_a.vectors.stat().st_size == bytes_a
    assert generation_b.vectors.stat().st_size == bytes_b


def test_failed_source_is_reported_in_summary(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    (media / "broken.mp4").write_bytes(b"not a video at all")
    summary = index_inputs(media, index_root, make_spec(), make_image_embedder())
    assert summary.indexed == 1
    assert summary.failed == 1
    failures = [r for r in summary.results if r.disposition == "FAILED"]
    assert len(failures) == 1
    assert failures[0].error
    assert failures[0].row_start is None


def test_empty_directory_yields_empty_summary(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    media.mkdir(parents=True)
    summary = index_inputs(media, index_root, make_spec(), make_image_embedder())
    assert summary.indexed == summary.skipped == summary.failed == 0
    assert summary.results == ()


def test_discovery_never_escapes_the_input_root(tmp_path: Path):
    root = tmp_path / "authorized"
    outside = tmp_path / "outside"
    synth_video(outside / "secret.mp4", seconds=5.0)
    root.mkdir(parents=True)
    # a symlink pointing outside the authorized root must not be traversed
    (root / "link").symlink_to(outside, target_is_directory=True)
    (root / "video.mp4").symlink_to(outside / "secret.mp4")
    found = discover_inputs(root)
    assert found == (), f"discovery escaped the authorized root: {found}"


def test_vectors_file_never_shrinks_below_committed_across_runs(
    index_root: Path, tmp_path: Path
):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    first = index_one_source(media / "a.mp4", generation, spec, embedder)
    size_after_first = generation.vectors.stat().st_size
    index_one_source(media / "a.mp4", generation, spec, embedder)
    assert generation.vectors.stat().st_size == size_after_first
    assert size_after_first == first.row_end * ROW_WIDTH


# --- DEF-4: lock acquisition ordering --------------------------------------
#
# The writer lock is derivable from generation identity alone, so it can be
# taken *before* the generation exists.  A writer that loses that lock must be
# a pure no-op: no manifest, no database, no schema, no vector file, no
# staging/thumbs directory and no generation_state row may be created by it.


def _tree_snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """Recursive relative-path -> (size, mtime_ns); empty when absent."""
    if not root.exists():
        return {}
    snapshot: dict[str, tuple[int, int]] = {}
    for entry in sorted(root.rglob("*")):
        stat = entry.lstat()
        snapshot[str(entry.relative_to(root))] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


def _generation_state_row_count(database: Path) -> int:
    """Rows in ``generation_state``; 0 when the db or table does not exist."""
    if not database.exists():
        return 0
    conn = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        present = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='generation_state'"
        ).fetchone()
        if present is None:
            return 0
        return int(conn.execute("SELECT COUNT(*) FROM generation_state").fetchone()[0])
    finally:
        conn.close()


def test_lock_refused_writer_creates_no_generation_state(index_root: Path, tmp_path: Path):
    """DEF-4: a lock-refused writer must not create or mutate generation state.

    Only the WriterLock artifacts themselves (the generation directory that
    holds the lock file and the lock file) may exist for a generation that has
    never been opened.  The embedder raises if it is ever reached, proving the
    refusal happened before any media/embedding work.
    """
    media = tmp_path / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    generations_dir = index_root / "generations"
    generation_root = generations_dir / spec.generation_id
    lock_path = generation_paths(generation_root).lock

    def embedder_that_must_never_be_called(paths):
        raise AssertionError(f"refused writer reached the embedder: {list(paths)}")

    with WriterLock(lock_path):
        before = _tree_snapshot(index_root)
        with pytest.raises(RuntimeError) as excinfo:
            index_inputs(media, index_root, spec, embedder_that_must_never_be_called)
        assert str(excinfo.value) == "CONCURRENT_WRITER"
        after = _tree_snapshot(index_root)

    assert before == after, "refused writer mutated the generation tree"
    assert set(after) - set(before) == set(), (
        f"refused writer created {sorted(set(after) - set(before))}"
    )
    assert set(after) == {
        "generations",
        f"generations/{spec.generation_id}",
        f"generations/{spec.generation_id}/writer.lock",
    }, f"unexpected generation state for a refused writer: {sorted(after)}"

    assert not (generation_root / "manifest.json").exists()
    assert not (generation_root / "index.sqlite").exists()
    assert not (generation_root / "vectors.f32").exists()
    assert not (generation_root / "thumbs").exists()
    assert not (generation_root / "staging").exists()
    assert _generation_state_row_count(generation_root / "index.sqlite") == 0


def test_first_time_index_inputs_creates_full_generation_state(
    index_root: Path, tmp_path: Path
):
    """Positive control: a fresh, uncontended writer still creates all state."""
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    summary = index_inputs(media, index_root, spec, make_image_embedder())
    assert summary.indexed == 1
    assert summary.failed == 0

    generation_root = index_root / "generations" / spec.generation_id
    assert (generation_root / "manifest.json").is_file()
    assert (generation_root / "index.sqlite").is_file()
    assert (generation_root / "vectors.f32").is_file()
    assert (generation_root / "thumbs").is_dir()
    assert (generation_root / "staging").is_dir()
    assert _generation_state_row_count(generation_root / "index.sqlite") == 1

    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    committed_rows, _ = read_committed_counts(conn)
    conn.close()
    assert committed_rows > 0, "positive control indexed no rows"
