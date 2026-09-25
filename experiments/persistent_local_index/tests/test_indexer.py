"""TDD Task 5: index-level integrity — contiguous rows, exact provenance, invariants.

These tests assert the properties that make the index trustworthy rather than
merely populated: half-open contiguous row ranges, one vector row per sample row,
vectors bound to their own samples, digest-addressable reuse, and no cross-source
row aliasing.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3
import stat
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index.indexer import discover_inputs, index_inputs, index_one_source
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import (
    load_manifest,
    read_manifest_committed_rows,
    validate_joined_generation_root,
)
from persistent_local_index.storage import (
    WriterLock,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
    reconcile_vector_tail,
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


# --- post-commit manifest-mirror defect accounting ---------------------------
#
# Rows, vectors and the SQLite authority are durably COMPLETE strictly before the
# informational manifest committed-row mirror is refreshed.  A failure of that
# refresh alone must therefore be reported as a non-fatal defect on an INDEXED
# source (the accepted thumbnail-publication precedent), never as FAILED: a
# FAILED entry whose evidence is live and searchable drives wrong
# retry/cleanup decisions and makes the durable receipt lie about commit state.


class MirrorWriteFailure(RuntimeError):
    """Test-only stand-in for a post-commit manifest refresh defect."""


def _fail_first_manifest_write(monkeypatch, call_log: list[Path]) -> None:
    """Make *only the first* manifest write raise, from inside storage.

    Patching the module attribute that ``storage`` itself calls is what makes the
    failure land on the post-commit mirror refresh; the patched name is restored
    by pytest before any later call, so a retry can still succeed.
    """
    import persistent_local_index.storage as storage_module

    real_write_manifest = storage_module.write_manifest

    def failing_first_write(path, spec, committed_rows):
        call_log.append(Path(path))
        if len(call_log) == 1:
            raise MirrorWriteFailure("mirror device unavailable")
        return real_write_manifest(path, spec, committed_rows)

    monkeypatch.setattr(storage_module, "write_manifest", failing_first_write)


def test_mirror_failure_after_commit_reports_indexed(index_root: Path, tmp_path: Path, monkeypatch):
    """RED: a post-commit mirror failure must not report the source FAILED.

    The mirror write is made to raise after SQLite and the vector file are
    already committed.  The source is durable and searchable, so its disposition
    is INDEXED with a deterministic non-fatal mirror-refresh detail.
    """
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    calls: list[Path] = []
    _fail_first_manifest_write(monkeypatch, calls)

    result = index_one_source(a, generation, spec, make_image_embedder())

    assert len(calls) == 1, "the injected defect must hit exactly the mirror refresh"
    assert result.disposition == "INDEXED", (
        f"committed-and-searchable source reported {result.disposition}"
    )
    assert result.error == (
        "MANIFEST_MIRROR_REFRESH_FAILED:MirrorWriteFailure:mirror device unavailable"
    )
    assert result.row_start is not None and result.row_end is not None
    assert result.row_end > result.row_start

    conn = connect_db(generation)
    try:
        committed_rows, _ = read_committed_counts(conn)
        sample_rows = conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
    finally:
        conn.close()
    assert committed_rows == result.row_end, "rows were not durably committed"
    assert sample_rows == result.row_end
    # the queryable rows are still queryable: the mirror defect caused no rollback
    assert generation.vectors.stat().st_size == committed_rows * ROW_WIDTH


def test_mirror_failure_does_not_roll_back_or_rewrite_committed_rows(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """Requirement 4: never roll back or rewrite committed rows for the mirror."""
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    first = index_one_source(a, generation, spec, make_image_embedder())
    before = generation.vectors.read_bytes()
    _fail_first_manifest_write(monkeypatch, [])

    b = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    result = index_one_source(b, generation, spec, make_image_embedder())

    assert result.disposition == "INDEXED"
    assert result.error is not None
    assert generation.vectors.read_bytes()[: len(before)] == before, (
        "a mirror defect rewrote already committed vectors"
    )


def test_mirror_failure_reports_indexed_in_invocation_summary(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """The accepted disposition must survive the outer per-source path.

    Without an inner typed condition the outer ``except Exception`` reports this
    already-committed source as FAILED, which is the accounting blocker.
    """
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    # create the generation first so the injected defect lands on the
    # post-commit mirror refresh and not on first-time manifest creation
    open_or_create_generation(index_root, spec)
    _fail_first_manifest_write(monkeypatch, [])

    summary = index_inputs(media, index_root, spec, make_image_embedder())

    assert summary.failed == 0, "committed source was counted as a failure"
    assert summary.indexed == 1
    assert summary.results[0].disposition == "INDEXED"
    assert (summary.results[0].error or "").startswith("MANIFEST_MIRROR_REFRESH_FAILED:")


def _fail_manifest_write_after(monkeypatch, prior_writes: int, call_log: list[Path]) -> None:
    """Make the manifest write fail once, after ``prior_writes`` earlier writes."""
    import persistent_local_index.storage as storage_module

    real_write_manifest = storage_module.write_manifest

    def failing_write(path, spec, committed_rows):
        call_log.append(Path(path))
        if len(call_log) == prior_writes + 1:
            raise MirrorWriteFailure("mirror device unavailable")
        return real_write_manifest(path, spec, committed_rows)

    monkeypatch.setattr(storage_module, "write_manifest", failing_write)


def test_mirror_failure_leaves_later_sources_and_counts_intact(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """A mirror defect on one source must not disturb later sources or counts.

    The defect is injected on the *first* source's post-commit refresh inside a
    two-source invocation, so the second source's commit and the generation-level
    committed counts are exercised on a path that has already seen a mirror
    failure.
    """
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    b = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    spec = make_spec()
    open_or_create_generation(index_root, spec)
    _fail_manifest_write_after(monkeypatch, 0, [])

    summary = index_inputs(media, index_root, spec, make_image_embedder())

    assert [r.disposition for r in summary.results] == ["INDEXED", "INDEXED"]
    assert summary.indexed == 2 and summary.failed == 0
    assert summary.results[0].error is not None
    assert summary.results[1].error is None
    assert summary.results[1].row_start == summary.results[0].row_end

    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        committed_rows, committed_bytes = read_committed_counts(conn)
        spans = conn.execute(
            "SELECT row_start, row_end, state FROM source_objects ORDER BY row_start"
        ).fetchall()
        sample_rows = conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
    finally:
        conn.close()

    assert committed_rows == summary.results[1].row_end
    assert committed_bytes == committed_rows * ROW_WIDTH
    assert sample_rows == committed_rows
    assert [(s["row_start"], s["row_end"], s["state"]) for s in spans] == [
        (summary.results[0].row_start, summary.results[0].row_end, "COMPLETE"),
        (summary.results[1].row_start, summary.results[1].row_end, "COMPLETE"),
    ]
    assert sha256_file(a) and sha256_file(b)  # both digests are addressable

    # the second source's own successful mirror refresh reconciles the mirror up
    # to the full committed count, so no stale-low mirror may survive the run
    assert read_manifest_committed_rows(load_manifest(generation.manifest)) == committed_rows
    final = index_inputs(media, index_root, spec, make_image_embedder())
    assert final.skipped == 2, "repaired mirror run must still be a no-op re-index"
    assert final.failed == 0


def test_mirror_failure_does_not_mask_a_subsequent_integrity_failure(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """Requirement 6: a mirror defect must not hide a later genuine failure.

    The mirror refresh fails *and* a data-integrity step that runs strictly after
    it also fails.  The integrity failure must own the report; it may not be
    swallowed into the non-fatal mirror path.
    """
    import persistent_local_index.indexer as indexer_module

    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    _fail_first_manifest_write(monkeypatch, [])

    # This integrity step runs after the association write, so the mirror defect
    # has already been captured as a non-fatal candidate detail by then.
    def broken_supersede(conn, current_sha256):
        raise sqlite3.IntegrityError("SUPERSEDE_INTEGRITY_BROKEN")

    monkeypatch.setattr(indexer_module, "_supersede_unreferenced_objects", broken_supersede)

    result = index_one_source(a, generation, spec, make_image_embedder())

    assert result.disposition == "FAILED", "post-commit integrity failure was masked"
    assert "SUPERSEDE_INTEGRITY_BROKEN" in (result.error or "")
    assert "MANIFEST_MIRROR_REFRESH_FAILED" not in (result.error or ""), (
        "the non-fatal mirror detail displaced the real integrity failure"
    )
    assert result.row_start is None


def test_mirror_failure_without_durable_proof_is_failed(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """The non-fatal path is gated on durable proof, not on the defect alone.

    The same injected mirror defect is used, but the authoritative record is made
    self-inconsistent: the source object owns rows that the generation's committed
    count does not cover.  The committed-range gate must then refuse to certify
    the source, and the source must stay FAILED, so an unproven commit can never
    be laundered into INDEXED.
    """
    import persistent_local_index.indexer as indexer_module

    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    _fail_first_manifest_write(monkeypatch, [])

    calls = {"n": 0}
    real_read_committed_counts = indexer_module.read_committed_counts

    def unproven_counts(conn):
        rows, byte_count = real_read_committed_counts(conn)
        calls["n"] += 1
        # the committed count no longer covers the range the source object claims
        return max(rows - 1, 0), byte_count

    monkeypatch.setattr(indexer_module, "read_committed_counts", unproven_counts)

    result = index_one_source(a, generation, spec, make_image_embedder())

    assert calls["n"] >= 1, "the committed-range gate never read the durable counts"
    assert result.disposition == "FAILED", "an unproven commit was laundered into INDEXED"
    assert "MANIFEST_MIRROR_REFRESH_FAILED" not in (result.error or "")
    assert result.row_start is None


def test_stale_lower_mirror_is_repaired_on_restart(
    index_root: Path, tmp_path: Path, monkeypatch
):
    """Positive control (d): the existing stale-lower repair rule is preserved.

    After a mirror failure the manifest is stale-low while SQLite holds the rows.
    The next writer must reconcile the mirror up to the committed count rather
    than treat the stale mirror as truth.
    """
    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    _fail_first_manifest_write(monkeypatch, [])

    result = index_one_source(a, generation, spec, make_image_embedder())
    assert result.disposition == "INDEXED"
    assert generation.manifest.is_file()

    stale = read_manifest_committed_rows(load_manifest(generation.manifest))
    assert stale < result.row_end, "the injected defect did not leave a stale-lower mirror"

    reopened = open_or_create_generation(index_root, spec)
    conn = connect_db(reopened)
    try:
        committed_rows, _ = reconcile_vector_tail(reopened, conn, ROW_WIDTH)
    finally:
        conn.close()

    assert committed_rows == result.row_end
    assert read_manifest_committed_rows(load_manifest(reopened.manifest)) == result.row_end


def test_pre_commit_failure_is_still_failed(index_root: Path, tmp_path: Path, monkeypatch):
    """Positive control (a): a failure before the authoritative commit is FAILED."""
    import persistent_local_index.indexer as indexer_module

    media = tmp_path / "media"
    a = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)

    def broken_probe(video):
        raise ValueError("PROBE_FAILED")

    monkeypatch.setattr(indexer_module, "probe_stream", broken_probe)
    result = index_one_source(a, generation, spec, make_image_embedder())

    assert result.disposition == "FAILED"
    assert result.error == "ValueError:PROBE_FAILED"
    assert result.row_start is None
    conn = connect_db(generation)
    try:
        committed_rows, _ = read_committed_counts(conn)
    finally:
        conn.close()
    assert committed_rows == 0


def test_normal_run_carries_no_mirror_defect_detail(index_root: Path, tmp_path: Path):
    """Positive control (b): an unaffected run reports INDEXED with no error."""
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    summary = index_inputs(media, index_root, make_spec(), make_image_embedder())
    assert summary.indexed == 1
    assert summary.failed == 0
    assert summary.results[0].disposition == "INDEXED"
    assert summary.results[0].error is None


def test_unchanged_reindex_is_still_skipped_unchanged(index_root: Path, tmp_path: Path):
    """Positive control (c): an unchanged re-index still reports SKIPPED_UNCHANGED."""
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    first = index_inputs(media, index_root, spec, make_image_embedder())
    second = index_inputs(media, index_root, spec, make_image_embedder())
    assert first.indexed == 1
    assert second.skipped == 1
    assert second.failed == 0
    assert second.results[0].disposition == "SKIPPED_UNCHANGED"
    assert second.results[0].error is None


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


# ==========================================================================
# FL2-D1 -- confinement at the ``index_inputs`` PRE-LOCK join
# ==========================================================================
#
# ``index_inputs`` derives ``generation_paths(...).lock`` BEFORE it calls
# ``open_or_create_generation``.  ``WriterLock.__enter__`` then does
# ``lock_path.parent.mkdir(parents=True, exist_ok=True)`` and
# ``os.open(..., O_CREAT)``, so an ESCAPING ``generation_id`` on a duck-typed spec
# (one that never runs ``GenerationSpec.__post_init__``) created REAL directories
# and a ``writer.lock`` file OUTSIDE ``index_root`` -- while the storage join-site
# guard only raised afterwards and never cleaned up.  An absolute id replaced the
# whole join, so ``index_root`` was not even an ancestor.
#
# No pre-existing test combined ``index_inputs`` with an escaping duck-typed id:
# the L2-R6 coverage exercised ``GenerationSpec`` construction and
# ``open_or_create_generation``, never the indexer's own pre-lock join.  That was
# the coverage gap, and these are the regression nodes that close it.


def _fl2d1_duck_spec(generation_id: str):
    """A spec that never ran ``GenerationSpec.__post_init__`` (the D1 threat)."""
    base = make_spec()
    return SimpleNamespace(
        schema_version=base.schema_version,
        generation_id=generation_id,
        space=base.space,
        space_id=base.space_id,
        sampling_policy_id=base.sampling_policy_id,
        sampling_policy_version=base.sampling_policy_version,
        sampling_interval_seconds=base.sampling_interval_seconds,
        selected_stream_policy=base.selected_stream_policy,
    )


def _fl2d1_forms(sandbox: Path) -> dict[str, str]:
    return {
        "traversal_parent": "../escape",
        "absolute_posix": str(sandbox / "PWNED"),
        "slash_simple": "a/b",
        "backslash_simple": "a\\b",
        "windows_drive_abs": "C:\\escape",
        "windows_drive_relative": "C:x",
        "traversal_bare_dotdot": "..",
        "bare_dot": ".",
        "empty": "",
        "nul": "a\x00b",
        "only_backslash": "\\",
        "unc_share": "\\\\server\\share",
    }


def _fl2d1_snapshot(root: Path) -> set[str]:
    root = Path(root)
    if not root.exists():
        return set()
    return {str(path.relative_to(root)) for path in root.rglob("*")}


#: Trees under the repository CWD that OTHER processes legitimately write while
#: this suite runs: git itself, concurrently-running sibling root worktrees, and
#: byte-code / pytest caches.  They are excluded ONLY from the CWD leak snapshot
#: because their churn is not attributable to the code under test, and including
#: them made this node intermittently red in a multi-root session for reasons
#: unrelated to confinement.  Nothing under the sandbox, the index root, the
#: generations tree or the symlink targets is excluded -- those are the trees the
#: node actually polices.
_FL2D1_CWD_VOLATILE_PARTS = frozenset({".git", ".worktrees", "__pycache__", ".pytest_cache"})


def _fl2d1_cwd_snapshot(root: Path) -> set[str]:
    """CWD leak snapshot with only the non-attributable volatile trees removed."""
    root = Path(root)
    if not root.exists():
        return set()
    return {
        str(path.relative_to(root))
        for path in root.rglob("*")
        if not (_FL2D1_CWD_VOLATILE_PARTS & set(path.relative_to(root).parts))
    }


@pytest.mark.parametrize("label", sorted(_fl2d1_forms(Path("/nonexistent")).keys()))
def test_fl2d1_index_inputs_prelock_join_creates_no_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, label: str
):
    """RED before the fix: an escaping duck-typed id created real artifacts.

    The snapshot covers the whole sandbox tree, the PARENT of the intended index
    root and the CWD, so an absolute id that replaces the whole join cannot hide
    outside the snapshot boundary.  The refused call must leave ``created == []``.

    The test runs from its OWN private, freshly-created CWD.  Snapshotting the
    repository root instead made this node intermittently red for reasons that had
    nothing to do with confinement: in a multi-root session other processes
    legitimately write into the repository tree while this suite runs, so any
    unrelated churn looked like a leaked artifact.  A private CWD keeps the leak
    assertion exactly as strong -- arguably stronger, because everything that
    appears there is attributable to the call under test -- while making the node
    deterministic.  Nothing about the sandbox, the index root or the escape
    targets is relaxed.
    """
    sandbox = tmp_path / "sandbox"
    media = sandbox / "media"
    media.mkdir(parents=True)
    index_root = sandbox / "index"
    index_root.mkdir(parents=True)
    private_cwd = tmp_path / "private-cwd"
    private_cwd.mkdir()
    monkeypatch.chdir(private_cwd)
    form = _fl2d1_forms(sandbox)[label]

    before_sandbox = _fl2d1_snapshot(sandbox)
    before_parent = _fl2d1_snapshot(tmp_path)
    before_cwd = _fl2d1_cwd_snapshot(Path.cwd())

    with pytest.raises(ValueError):
        index_inputs(media, index_root, _fl2d1_duck_spec(form), make_image_embedder())

    created = sorted(_fl2d1_snapshot(sandbox) - before_sandbox)
    assert created == [], f"escaping id {label!r} created {created}"
    assert _fl2d1_snapshot(tmp_path) == before_parent, "artifact outside the sandbox"
    cwd_created = sorted(_fl2d1_cwd_snapshot(Path.cwd()) - before_cwd)
    assert cwd_created == [], f"escaping id {label!r} created {cwd_created} in the CWD"


@pytest.mark.parametrize("label", sorted(_fl2d1_forms(Path("/nonexistent")).keys()))
def test_fl2d1_indexer_prelock_join_agrees_with_the_shared_validator(
    tmp_path: Path, label: str
):
    """NON-DRIFT PIN: the indexer pre-lock verdict == the shared validator verdict.

    This is the assertion that keeps the indexer join and the storage join from
    drifting apart: both are decided by one pure validator, so for every form they
    must return the SAME verdict and the SAME token.
    """
    sandbox = tmp_path / "sandbox"
    media = sandbox / "media"
    media.mkdir(parents=True)
    index_root = sandbox / "index"
    index_root.mkdir(parents=True)
    form = _fl2d1_forms(sandbox)[label]

    try:
        validate_joined_generation_root(index_root / "generations", form)
        validator_verdict = "ACCEPTED"
    except ValueError as exc:
        validator_verdict = f"REFUSED:{exc}"

    try:
        index_inputs(media, index_root, _fl2d1_duck_spec(form), make_image_embedder())
        indexer_verdict = "ACCEPTED"
    except ValueError as exc:
        indexer_verdict = f"REFUSED:{exc}"

    assert indexer_verdict == validator_verdict, (
        f"layer divergence for {label!r}: validator={validator_verdict!r} "
        f"indexer={indexer_verdict!r}"
    )
    assert indexer_verdict.startswith("REFUSED")


def test_fl2d1_every_refusal_is_a_typed_deterministic_value_error(tmp_path: Path):
    """A refusal must be a typed ValueError, never an incidental OSError/NUL error.

    Before the fix a NUL id failed closed with ``ValueError: lstat: embedded null
    character in path`` and the backslash/drive forms were not refused at all; the
    typed token is what makes the verdict deterministic and reviewable.
    """
    sandbox = tmp_path / "sandbox"
    media = sandbox / "media"
    media.mkdir(parents=True)
    index_root = sandbox / "index"
    for label, form in sorted(_fl2d1_forms(sandbox).items()):
        if form == str(sandbox / "PWNED"):
            form = str(tmp_path / "PWNED")
        try:
            index_inputs(media, index_root, _fl2d1_duck_spec(form), make_image_embedder())
            raise AssertionError(f"{label!r} was accepted")
        except ValueError as exc:
            assert "GENERATION_ID_" in str(exc) or str(exc).startswith(
                "GENERATION_ROOT_ESCAPES"
            ), f"{label!r} raised an untyped refusal: {exc}"


def test_fl2d1_lone_nul_form_creates_nothing_even_at_the_prelock_join(tmp_path: Path):
    """The NUL form is refused by the string rule before any path is derived."""
    sandbox = tmp_path / "sandbox"
    media = sandbox / "media"
    media.mkdir(parents=True)
    index_root = sandbox / "index"
    before = _fl2d1_snapshot(sandbox)
    with pytest.raises(ValueError, match="GENERATION_ID_CONTAINS_NUL"):
        index_inputs(media, index_root, _fl2d1_duck_spec("a\x00b"), make_image_embedder())
    assert _fl2d1_snapshot(sandbox) - before == set()


def test_fl2d1_validator_derived_path_is_the_path_the_indexer_locks(
    tmp_path: Path, index_root: Path
):
    """The indexer must lock the validator's path, not a re-derived join.

    If the indexer re-derived its own path, a future change to the shared
    validator would silently stop protecting this call site.  Proving the lock
    path equals ``validate_joined_generation_root(...).lock`` binds them.
    """
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()

    expected_lock = validate_joined_generation_root(
        index_root / "generations", spec.generation_id
    ) / "writer.lock"
    index_inputs(media, index_root, spec, make_image_embedder())

    assert expected_lock.is_file(), "the lock path is not the validator's path"
    assert expected_lock == index_root / "generations" / spec.generation_id / "writer.lock"


def test_fl2d1_derived_64_hex_id_still_works_end_to_end(index_root: Path, tmp_path: Path):
    """POSITIVE CONTROL: a normal derived 64-hex id opens, indexes and queries.

    "Queries" here means the authoritative SQLite state readable through the same
    storage authority the query path uses -- committed rows exist, the vector file
    covers them, and the manifest mirrors the count.  Nothing on the refusal path
    may have perturbed this.
    """
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    assert len(spec.generation_id) == 64

    summary = index_inputs(media, index_root, spec, make_image_embedder())
    assert summary.indexed == 1
    assert summary.failed == 0
    assert summary.generation_id == spec.generation_id

    generation_root = index_root / "generations" / spec.generation_id
    generation = open_or_create_generation(index_root, spec)
    assert generation.root == generation_root

    conn = connect_db(generation)
    try:
        committed_rows, committed_bytes = read_committed_counts(conn)
        stored_id = conn.execute(
            "SELECT generation_id FROM generation_state"
        ).fetchone()[0]
    finally:
        conn.close()

    assert stored_id == spec.generation_id
    # ``indexed`` counts SOURCES; ``row_end`` is the committed row count this
    # invocation appended (3 measured samples for a 10s synthetic video).
    assert summary.results[0].row_end == committed_rows
    assert committed_rows > 1, "positive control indexed no rows"
    assert committed_bytes == committed_rows * ROW_WIDTH
    assert generation.vectors.stat().st_size >= committed_bytes
    assert load_manifest(generation.manifest)["committed_rows"] == committed_rows


def test_fl2d1_legitimate_existing_generation_still_resumes(index_root: Path, tmp_path: Path):
    """POSITIVE CONTROL: a legitimate existing generation still resumes.

    A resume after a refused escaping call must find the SAME generation intact:
    the refusal cannot have consumed the lock path or perturbed the tree.
    """
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()

    first = index_inputs(media, index_root, spec, make_image_embedder())
    assert first.indexed == 1

    generation_root = index_root / "generations" / spec.generation_id
    before = _fl2d1_snapshot(generation_root)

    # A refused escaping writer must not touch the legitimate generation.
    with pytest.raises(ValueError):
        index_inputs(
            media, index_root, _fl2d1_duck_spec("../escape"), make_image_embedder()
        )
    assert _fl2d1_snapshot(generation_root) == before, "refusal perturbed a live generation"

    # POSITIVE CONTROL: the legitimate generation still resumes.
    second = index_inputs(media, index_root, spec, make_image_embedder())
    assert second.skipped == 1
    assert second.failed == 0
    assert second.generation_id == spec.generation_id

    conn = connect_db(open_or_create_generation(index_root, spec))
    try:
        committed_rows, _ = read_committed_counts(conn)
    finally:
        conn.close()
    assert committed_rows == first.results[0].row_end


# ==========================================================================
# L2-R6b -- FILESYSTEM INDIRECTION / SYMLINK confinement
# ==========================================================================
#
# ``validate_joined_generation_root`` is deliberately filesystem-free (see
# ``test_fl2d2_shared_validator_is_filesystem_free_and_pure``): it proves only
# lexical/token confinement.  It therefore cannot see that an ALREADY-EXISTING
# symlink redirects the managed path.  ``index_inputs`` derived
# ``generation_paths(index_root/"generations"/id).lock`` BEFORE any
# filesystem-indirection check and ``WriterLock.__enter__`` then did
# ``parent.mkdir(parents=True, exist_ok=True)`` (Python accepts an existing
# directory symlink) plus ``os.open(..., O_CREAT)`` (which FOLLOWS the symlinked
# parent) -- so the writer lock, manifest, SQLite database, vector file,
# ``thumbs/`` and ``staging/`` were all created in the EXTERNAL target.
#
# These nodes are the pre-lock half of the fix: the same shared
# ``validate_confined_generation_root`` decision both join sites call must refuse
# the indirection BEFORE any lock path is derived.


def _l2r6b_snapshot(root: Path) -> dict[str, str]:
    """Type-and-content fingerprint of a subtree (used for byte/tree equality)."""
    root = Path(root)
    if not os.path.lexists(str(root)):
        return {"<absent>": "absent"}
    snapshot: dict[str, str] = {}
    if os.path.islink(str(root)):
        snapshot["."] = f"symlink->{os.readlink(str(root))}"
    for directory, subdirectories, filenames in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        subdirectories.sort()
        for name in sorted(subdirectories):
            child = directory_path / name
            relative = str(child.relative_to(root))
            if os.path.islink(str(child)):
                snapshot[relative] = f"symlink->{os.readlink(str(child))}"
            else:
                snapshot[relative] = "dir"
        for name in sorted(filenames):
            child = directory_path / name
            relative = str(child.relative_to(root))
            if os.path.islink(str(child)):
                snapshot[relative] = f"symlink->{os.readlink(str(child))}"
            else:
                snapshot[relative] = f"file:{hashlib.sha256(child.read_bytes()).hexdigest()}"
    return snapshot


def test_l2r6b_index_inputs_child_symlink_escape_is_refused(tmp_path: Path):
    """CASE A: a valid-id child symlink to an external dir must be refused.

    RED before the fix: ``index_inputs`` created ``writer.lock``, ``manifest.json``,
    ``index.sqlite``, ``vectors.f32``, ``thumbs/`` and ``staging/`` in the EXTERNAL
    target.  GREEN: a typed refusal, an unchanged external target and NO external
    writer.lock/manifest/db/vector/thumb/staging artifact.
    """
    sandbox = tmp_path / "sandbox"
    index_root = sandbox / "index"
    (index_root / "generations").mkdir(parents=True)
    media = sandbox / "media"
    media.mkdir()
    external = sandbox / "external"
    external.mkdir()

    spec = make_spec()
    assert len(spec.generation_id) == 64
    child = index_root / "generations" / spec.generation_id
    os.symlink(str(external), str(child))
    link_target = os.readlink(str(child))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(
        ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"
    ) as refusal:
        index_inputs(media, index_root, spec, make_image_embedder())

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, (
        "index_inputs wrote artifacts into the EXTERNAL symlink target: "
        f"{escaped} (refusal was {refusal.value!r})"
    )
    assert after_external == before_external, "the external target was mutated"
    for forbidden in ("writer.lock", "manifest.json", "index.sqlite", "vectors.f32",
                      "thumbs", "staging"):
        assert not os.path.lexists(str(external / forbidden)), forbidden
    assert _l2r6b_snapshot(index_root) == before_managed, (
        "the refused call perturbed the managed index root"
    )
    assert child.is_symlink(), "the pre-existing symlink must not be unlinked"
    assert os.readlink(str(child)) == link_target, "the symlink was rewritten"


def test_l2r6b_index_inputs_dangling_child_symlink_is_refused(tmp_path: Path):
    """A DANGLING child symlink (``lexists`` true, target absent) is still refused."""
    sandbox = tmp_path / "sandbox"
    index_root = sandbox / "index"
    (index_root / "generations").mkdir(parents=True)
    media = sandbox / "media"
    media.mkdir()

    spec = make_spec()
    absent_target = sandbox / "never-created"
    child = index_root / "generations" / spec.generation_id
    os.symlink(str(absent_target), str(child))
    assert os.path.lexists(str(child)) and not child.exists()

    before_managed = _l2r6b_snapshot(index_root)
    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        index_inputs(media, index_root, spec, make_image_embedder())

    assert not os.path.lexists(str(absent_target)), "the dangling target was created"
    assert _l2r6b_snapshot(index_root) == before_managed
    assert child.is_symlink(), "the dangling symlink must not be unlinked"


def test_l2r6b_index_inputs_generations_dir_symlink_escape_is_refused(tmp_path: Path):
    """CASE C: ``index_root/generations`` itself being a symlink must be refused.

    RED before the fix: a whole generation tree (``<id>/manifest.json``,
    ``<id>/index.sqlite``, ... ``<id>/writer.lock``) appeared in the EXTERNAL target.
    """
    sandbox = tmp_path / "sandbox"
    index_root = sandbox / "index"
    index_root.mkdir(parents=True)
    media = sandbox / "media"
    media.mkdir()
    external = sandbox / "external"
    external.mkdir()

    spec = make_spec()
    os.symlink(str(external), str(index_root / "generations"))
    link_target = os.readlink(str(index_root / "generations"))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        index_inputs(media, index_root, spec, make_image_embedder())

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, f"a whole generation tree appeared externally: {escaped}"
    assert after_external == before_external
    # A byte/tree fingerprint over BOTH trees is what makes a refusal through the
    # symlinked managed directory observable: ``os.walk(followlinks=False)`` does
    # not descend a directory symlink, so the managed-root snapshot alone cannot
    # see the generation tree that the unguarded path created externally.
    assert _l2r6b_snapshot(index_root) | after_external == before_managed | before_external
    assert (index_root / "generations").is_symlink(), "the symlink must not be unlinked"
    assert os.readlink(str(index_root / "generations")) == link_target


def test_l2r6b_index_inputs_generations_dir_symlink_with_real_child_is_refused(
    tmp_path: Path,
):
    """Rule 1 alone must refuse the managed ``generations`` symlink.

    When the external target ALREADY contains a REAL directory named exactly like
    the selected generation, the child-symlink rule cannot fire (the child's
    ``lstat`` type is a real directory, not a link), so the ONLY defense left is
    "the managed ``generations`` directory must not itself be a symlink".  This is
    the node that pins that rule at the pre-lock ``index_inputs`` join.
    """
    sandbox = tmp_path / "sandbox"
    index_root = sandbox / "index"
    index_root.mkdir(parents=True)
    media = sandbox / "media"
    media.mkdir()
    external = sandbox / "external"
    (external / "PLACEHOLDER").mkdir(parents=True)

    spec = make_spec()
    # The external target already holds a REAL generation-id-named directory.
    (external / spec.generation_id).mkdir()
    os.symlink(str(external), str(index_root / "generations"))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(ValueError, match="MANAGED_GENERATIONS_DIR_IS_SYMLINK"):
        index_inputs(media, index_root, spec, make_image_embedder())

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, f"artifacts were created through the managed symlink: {escaped}"
    for forbidden in ("writer.lock", "manifest.json", "index.sqlite", "vectors.f32",
                      "thumbs", "staging"):
        assert not os.path.lexists(str(external / spec.generation_id / forbidden))
    assert _l2r6b_snapshot(index_root) == before_managed
    assert (index_root / "generations").is_symlink()


def test_l2r6b_index_inputs_sibling_alias_is_refused_not_adopted(tmp_path: Path):
    """CASE D: a child symlink aliasing a real sibling must never be adopted.

    The alias is INSIDE ``generations``, so it is not an out-of-root escape: it is
    an identity substitution.  Refusing it must leave the sibling's identity
    (manifest and SQLite ``generation_state``) byte-unchanged.
    """
    sandbox = tmp_path / "sandbox"
    index_root = sandbox / "index"
    (index_root / "generations").mkdir(parents=True)
    media = sandbox / "media"
    media.mkdir()

    sibling_spec = make_spec(model_identity="sibling-model")
    selected_spec = make_spec()
    assert sibling_spec.generation_id != selected_spec.generation_id

    # The sibling is a REAL, honest generation with its own identity.
    sibling_paths = open_or_create_generation(index_root, sibling_spec)
    assert sibling_paths.root.is_dir() and not sibling_paths.root.is_symlink()

    selected_child = index_root / "generations" / selected_spec.generation_id
    os.symlink(str(sibling_paths.root), str(selected_child))

    before_sibling = _l2r6b_snapshot(sibling_paths.root)
    conn = connect_db(sibling_paths)
    try:
        identity_before = tuple(
            conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchone()
        )
    finally:
        conn.close()

    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        index_inputs(media, index_root, selected_spec, make_image_embedder())

    assert _l2r6b_snapshot(sibling_paths.root) == before_sibling, (
        "the refused alias mutated the sibling generation"
    )
    conn = connect_db(sibling_paths)
    try:
        identity_after = tuple(
            conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchone()
        )
    finally:
        conn.close()
    assert identity_after == identity_before, "the sibling identity was adopted/rewritten"
    assert identity_after[1] == sibling_spec.generation_id
    assert selected_child.is_symlink(), "the alias symlink must not be unlinked"
    assert not stat.S_ISDIR(
        os.lstat(str(index_root / "generations" / selected_spec.generation_id)).st_mode
    ), "a symlinked alias must never become the selected generation directory"


def test_l2r6b_honest_real_generations_directory_still_initializes_and_resumes(
    index_root: Path, tmp_path: Path
):
    """CASE E: the REAL-directory control -- absent child initializes, then resumes."""
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()

    generations_dir = index_root / "generations"
    assert not os.path.lexists(str(generations_dir))

    first = index_inputs(media, index_root, spec, make_image_embedder())
    assert first.indexed == 1
    assert first.failed == 0
    assert generations_dir.is_dir() and not generations_dir.is_symlink()

    generation_root = generations_dir / spec.generation_id
    assert generation_root.is_dir() and not generation_root.is_symlink()

    # POSITIVE CONTROL: the honest existing real generation resumes.
    second = index_inputs(media, index_root, spec, make_image_embedder())
    assert second.skipped == 1
    assert second.failed == 0
    assert second.generation_id == spec.generation_id

    conn = connect_db(open_or_create_generation(index_root, spec))
    try:
        committed_rows, _ = read_committed_counts(conn)
    finally:
        conn.close()
    assert committed_rows == first.results[0].row_end


def test_l2r6b_refusal_does_not_consume_the_writer_lock(index_root: Path, tmp_path: Path):
    """A refused symlink escape must not hold or leave a stray lock behind."""
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    honest = make_spec()
    index_inputs(media, index_root, honest, make_image_embedder())

    external = tmp_path / "external"
    external.mkdir()
    escaped_spec = make_spec(model_identity="escaped-model")
    escaped_child = index_root / "generations" / escaped_spec.generation_id
    os.symlink(str(external), str(escaped_child))

    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        index_inputs(media, index_root, escaped_spec, make_image_embedder())
    assert not os.path.lexists(str(external / "writer.lock"))

    lock_path = index_root / "generations" / honest.generation_id / "writer.lock"
    with WriterLock(lock_path):
        pass


def test_fl2d1_refusal_does_not_consume_the_writer_lock(index_root: Path, tmp_path: Path):
    """A refused escaping call must not leave a held or stray lock behind.

    The earlier writer lock must be released and the legitimate generation must be
    immediately re-openable, which a leaked descriptor or an escape-created lock
    directory would prevent.
    """
    media = tmp_path / "media"
    synth_video(media / "a.mp4", colour="red", seconds=10.0)
    spec = make_spec()
    index_inputs(media, index_root, spec, make_image_embedder())

    lock_path = index_root / "generations" / spec.generation_id / "writer.lock"
    with pytest.raises(ValueError):
        index_inputs(
            media, index_root, _fl2d1_duck_spec(str(tmp_path / "PWNED")),
            make_image_embedder(),
        )
    assert not (tmp_path / "PWNED").exists()
    assert not os.path.exists(str(tmp_path / "PWNED" / "writer.lock"))

    # The legitimate generation's lock is immediately acquirable again.
    with WriterLock(lock_path):
        pass


# ==========================================================================
# FL2R6B-D1 (ROOT L): rule 3 at the ``index_inputs`` PRE-LOCK join
# ==========================================================================
#
# The FL2-D1 nodes above prove the pre-lock join refuses an ESCAPING
# ``generation_id``.  They do not cover the residual that L2-R6b's two rules left
# open: a REAL (non-symlink) ``generations/<valid-id>`` directory CONTAINING a
# pre-existing symlink at a fixed managed descendant name.  ``index_inputs``
# derives ``generation_paths(generation_root).lock`` and ``WriterLock`` follows
# ``<id>/writer.lock``, so the pre-lock path itself escaped: the chronological
# RED created ``external/escaped.lock`` before any storage-layer refusal could
# run (probes/probe_all.py case e11b).  A full honest index additionally wrote
# ``external/thumbs/0.jpg`` (case e11c).
#
# The SAME shared ``validate_confined_generation_root`` primitive now carries
# rule 3, so this node and the storage-layer nodes cannot drift apart.

#: Test-side mirror of the production descendant-name tuple.
_FL2R6BD1_DESCENDANT_NAMES = (
    "manifest.json",
    "index.sqlite",
    "vectors.f32",
    "writer.lock",
    "thumbs",
    "staging",
)


@pytest.mark.parametrize("name", _FL2R6BD1_DESCENDANT_NAMES)
def test_fl2r6bd1_index_inputs_prelock_refuses_symlinked_descendant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
):
    """RED pre-fix: the PRE-LOCK join wrote an artifact outside ``index_root``.

    The snapshot covers the whole sandbox, the tmp parent and a private CWD, so
    an artifact created by the pre-lock ``WriterLock`` cannot hide outside the
    snapshot boundary.  Nothing may be created ANYWHERE for a refused call.
    """
    sandbox = tmp_path / "sandbox"
    media = sandbox / "media"
    media.mkdir(parents=True)
    index_root = sandbox / "index"
    generations_dir = index_root / "generations"
    generations_dir.mkdir(parents=True)
    external = sandbox / "external"
    external.mkdir()
    private_cwd = tmp_path / "private-cwd"
    private_cwd.mkdir()
    monkeypatch.chdir(private_cwd)

    spec = make_spec()
    child = generations_dir / spec.generation_id
    child.mkdir()
    target = external / f"escaped-{name}"
    if name in ("thumbs", "staging"):
        target.mkdir()
    os.symlink(str(target), str(child / name))

    before_sandbox = _fl2d1_snapshot(sandbox)
    before_external = _fl2d1_snapshot(external)
    before_parent = _fl2d1_snapshot(tmp_path)
    before_cwd = _fl2d1_cwd_snapshot(Path.cwd())

    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ):
        index_inputs(media, index_root, spec, make_image_embedder())

    created = sorted(_fl2d1_snapshot(sandbox) - before_sandbox)
    assert created == [], (
        f"the pre-lock join escaped through the {name!r} symlink: {created}"
    )
    assert _fl2d1_snapshot(external) == before_external, "the external target changed"
    assert _fl2d1_snapshot(tmp_path) == before_parent, "artifact outside the sandbox"
    cwd_created = sorted(_fl2d1_cwd_snapshot(Path.cwd()) - before_cwd)
    assert cwd_created == [], f"artifact in the CWD: {cwd_created}"
    assert os.path.islink(str(child / name)), "the managed symlink was unlinked"
    assert os.readlink(str(child / name)) == str(target)


def test_fl2r6bd1_positive_control_honest_index_writes_thumbs_inside(
    index_root: Path, tmp_path: Path
):
    """POSITIVE CONTROL: an honest full index writes its thumbnails INSIDE.

    A synthetic 1 s video is indexed normally; the thumbnail tree and every other
    managed artifact must land inside the generation directory, and the
    surrounding tmp tree must gain NOTHING outside ``index_root``.
    """
    media = tmp_path / "media"
    synth_video(media / "clip.mp4", colour="red", seconds=1.0)
    spec = make_spec()
    prefix = index_root.name + "/"
    before_outside = {
        relative
        for relative in _fl2d1_snapshot(tmp_path)
        if relative != index_root.name and not relative.startswith(prefix)
    }

    summary = index_inputs(media, index_root, spec, make_image_embedder())

    generation = open_or_create_generation(index_root, spec)
    assert summary.indexed == 1
    assert generation.root.is_dir() and not generation.root.is_symlink()
    thumbnails = sorted(generation.thumbs.glob("*.jpg"))
    assert thumbnails, "the honest index wrote no thumbnail"
    conn = connect_db(generation)
    try:
        committed_rows, _ = read_committed_counts(conn)
    finally:
        conn.close()
    assert committed_rows > 0
    assert len(thumbnails) == committed_rows
    for thumbnail in thumbnails:
        assert not thumbnail.is_symlink()
        assert generation.root in thumbnail.parents

    after_outside = {
        relative
        for relative in _fl2d1_snapshot(tmp_path)
        if relative != index_root.name and not relative.startswith(prefix)
    }
    leaked = sorted(after_outside - before_outside)
    assert leaked == [], f"the honest index wrote outside index_root: {leaked}"

    # A fresh ABSENT honest 64-hex child still initializes normally.
    absent_root = tmp_path / "index-root-absent"
    absent_spec = make_spec(model_identity="absent-control-model")
    created = open_or_create_generation(absent_root, absent_spec)
    assert created.root.is_dir() and not created.root.is_symlink()
    assert created.manifest.is_file() and created.database.is_file()
    assert created.root.name == absent_spec.generation_id
    assert len(absent_spec.generation_id) == 64
