"""TDD Task 5: index-level integrity — contiguous rows, exact provenance, invariants.

These tests assert the properties that make the index trustworthy rather than
merely populated: half-open contiguous row ranges, one vector row per sample row,
vectors bound to their own samples, digest-addressable reuse, and no cross-source
row aliasing.
"""
from __future__ import annotations

import multiprocessing
import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.indexer as indexer_module
from persistent_local_index.indexer import (
    discover_inputs,
    index_inputs,
    index_one_source,
)
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import build_generation_spec, load_manifest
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


def test_1152_indexing_uses_profile_derived_row_geometry(
    index_root: Path, tmp_path: Path
):
    video = synth_video(tmp_path / "media" / "wide.mp4", seconds=5.0)
    spec = make_spec(embedding_dim=1152)

    def embedder(paths):
        row = np.full(1152, 1 / np.sqrt(1152), dtype=np.float32)
        return np.stack([row for _ in paths])

    generation = open_or_create_generation(index_root, spec)
    result = index_one_source(video, generation, spec, embedder)
    assert result.disposition == "INDEXED"
    conn = connect_db(generation)
    committed_rows, committed_bytes = read_committed_counts(conn)
    assert committed_rows == result.row_end
    assert committed_bytes == committed_rows * 1152 * 4
    assert generation.vectors.stat().st_size == committed_bytes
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


def test_staging_creation_failure_isolated_and_later_source_continues(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    media = tmp_path / "media"
    failed_source = synth_video(media / "a-fails-at-staging.mp4", seconds=5.0)
    later_source = synth_video(media / "b-indexes.mp4", colour="blue", seconds=5.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    original_mkdir = Path.mkdir
    injected = []

    def broken_failure_recorder(*_args, **_kwargs):
        raise RuntimeError("synthetic failure recorder failure")

    def fail_after_partial_staging_creation(
        path: Path, mode=0o777, parents=False, exist_ok=False
    ):
        path = Path(path)
        if (
            path.parent == generation.staging
            and path.name.startswith("source-")
            and not injected
        ):
            original_mkdir(path, mode=mode, parents=parents, exist_ok=exist_ok)
            injected.append(path)
            raise OSError("synthetic staging mkdir failure " + "x" * 600)
        return original_mkdir(path, mode=mode, parents=parents, exist_ok=exist_ok)

    monkeypatch.setattr(Path, "mkdir", fail_after_partial_staging_creation)
    monkeypatch.setattr(indexer_module, "_record_failure", broken_failure_recorder)

    summary = index_inputs(media, index_root, spec, make_image_embedder())

    assert [result.path for result in summary.results] == [
        str(failed_source), str(later_source)
    ]
    assert [result.disposition for result in summary.results] == ["FAILED", "INDEXED"]
    assert summary.failed == summary.indexed == 1
    assert len(summary.results[0].error or "") == 500
    assert (summary.results[0].error or "").startswith(
        "OSError:synthetic staging mkdir failure"
    )
    assert injected and not injected[0].exists()

    failed_digest = sha256_file(failed_source)
    later_digest = sha256_file(later_source)
    conn = connect_db(generation)
    try:
        assert conn.execute(
            "SELECT 1 FROM source_locations WHERE path=?", (str(failed_source),)
        ).fetchone() is None
        assert conn.execute(
            "SELECT 1 FROM source_locations WHERE path=?", (str(later_source),)
        ).fetchone() is not None
        assert conn.execute(
            "SELECT 1 FROM source_objects WHERE source_sha256=?", (failed_digest,)
        ).fetchone() is None
        assert conn.execute(
            "SELECT state FROM source_objects WHERE source_sha256=?", (later_digest,)
        ).fetchone()[0] == "COMPLETE"
        assert conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=?", (failed_digest,)
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM samples WHERE source_sha256=?", (later_digest,)
        ).fetchone()[0] > 0
    finally:
        conn.close()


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


def test_remove_nonlast_duplicate_location_keeps_object_and_samples_active(
    index_root: Path, tmp_path: Path
):
    media = tmp_path / "media"
    original = synth_video(media / "original.mp4", seconds=10.0)
    alias = media / "alias.mp4"
    shutil.copy2(original, alias)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    index_one_source(original, generation, spec, embedder)
    index_one_source(alias, generation, spec, embedder)

    result = indexer_module.remove_source_location(index_root, spec, alias)

    conn = connect_db(generation)
    obj = conn.execute(
        "SELECT state, active FROM source_objects WHERE source_sha256=?",
        (sha256_file(original),),
    ).fetchone()
    active_samples = conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1",
        (sha256_file(original),),
    ).fetchone()[0]
    locations = conn.execute(
        "SELECT path FROM source_locations WHERE source_sha256=?",
        (sha256_file(original),),
    ).fetchall()
    conn.close()

    assert result.removed is True
    assert result.object_superseded is False
    assert (obj["state"], obj["active"]) == ("COMPLETE", 1)
    assert active_samples > 0
    assert [row["path"] for row in locations] == [str(original)]


def test_remove_last_location_supersedes_object_and_deactivates_samples(
    index_root: Path, tmp_path: Path
):
    source = synth_video(tmp_path / "media" / "only.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(source, generation, spec, make_image_embedder())

    result = indexer_module.remove_source_location(index_root, spec, source)

    conn = connect_db(generation)
    obj = conn.execute(
        "SELECT state, active FROM source_objects WHERE source_sha256=?",
        (sha256_file(source),),
    ).fetchone()
    active_samples = conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1",
        (sha256_file(source),),
    ).fetchone()[0]
    conn.close()
    assert result.removed is True
    assert result.object_superseded is True
    assert (obj["state"], obj["active"]) == ("SUPERSEDED", 0)
    assert active_samples == 0


def test_remove_unknown_location_is_idempotent_and_preserves_counts(
    index_root: Path, tmp_path: Path
):
    source = synth_video(tmp_path / "media" / "indexed.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(source, generation, spec, make_image_embedder())
    vectors_before = generation.vectors.read_bytes()
    manifest_before = load_manifest(generation.manifest)
    conn = connect_db(generation)
    counts_before = read_committed_counts(conn)
    conn.close()

    missing = tmp_path / "media" / "never-indexed.mp4"
    result = indexer_module.remove_source_location(index_root, spec, missing)
    repeated = indexer_module.remove_source_location(index_root, spec, missing)

    conn = connect_db(generation)
    counts_after = read_committed_counts(conn)
    active_before_after = conn.execute(
        "SELECT source_sha256, active FROM source_objects ORDER BY source_sha256"
    ).fetchall()
    conn.close()
    assert result.removed is repeated.removed is False
    assert result.source_sha256 is repeated.source_sha256 is None
    assert result.object_superseded is repeated.object_superseded is False
    assert counts_after == counts_before
    assert [(r["source_sha256"], r["active"]) for r in active_before_after] == [
        (sha256_file(source), 1)
    ]
    assert generation.vectors.read_bytes() == vectors_before
    assert load_manifest(generation.manifest)["generation_id"] == manifest_before["generation_id"]


def test_remove_location_does_not_decode_embed_or_mutate_vector_prefix(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    source = synth_video(tmp_path / "media" / "indexed.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(source, generation, spec, make_image_embedder())
    vectors_before = generation.vectors.read_bytes()

    def forbidden(*args, **kwargs):
        raise AssertionError("source processing must not run during location removal")

    monkeypatch.setattr(indexer_module, "probe_stream", forbidden)
    monkeypatch.setattr(indexer_module, "sample_one_pass", forbidden)
    monkeypatch.setattr(indexer_module, "make_thumbnail", forbidden)
    result = indexer_module.remove_source_location(index_root, spec, source)

    assert result.removed is True
    assert generation.vectors.read_bytes() == vectors_before


def test_remove_location_uses_existing_writer_lock(index_root: Path, tmp_path: Path):
    source = synth_video(tmp_path / "media" / "indexed.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    index_one_source(source, generation, spec, make_image_embedder())

    with WriterLock(generation.lock):
        with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
            indexer_module.remove_source_location(index_root, spec, source)


def test_authentic_v2_rejects_unissued_encoder_before_index_root_mutation(tmp_path: Path):
    base = make_spec()
    v2 = build_generation_spec(
        base.space, sampling_interval_seconds=base.sampling_interval_seconds,
        schema_version=2, provenance_contract_version=1,
    )
    root = tmp_path / "not-created"
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        index_inputs(tmp_path / "no-media", root, v2, make_image_embedder())
    assert not root.exists()


def test_synthetic_test_session_cannot_finalize_authentic_receipt(tmp_path: Path):
    from persistent_local_index.generation_provenance import finalize_generation_receipt
    base = make_spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    root = tmp_path / "not-created"
    paths = open_or_create_generation(tmp_path / "fixture", base)
    before = list(paths.root.rglob("*"))
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        finalize_generation_receipt(
            paths, v2, make_image_embedder(), revision=1, execution_authorization_ref="test-only"
        )
    assert list(paths.root.rglob("*")) == before
    assert not root.exists()


def test_review_attestation_writer_requires_existing_verified_receipt(tmp_path: Path):
    import persistent_local_index.generation_provenance as provenance
    from persistent_local_index.storage import _V2_WRITE_PERMIT

    writer = getattr(provenance, "write_generation_review_attestation", None)
    assert callable(writer), "review attestation issuance interface is missing"

    base = make_spec()
    spec = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    root = tmp_path / "index"
    paths = open_or_create_generation(root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (root / "generations" / ".creation.lock").touch()
    attestations = paths.root / "provenance" / "attestations"

    with pytest.raises(ValueError, match="RECEIPT_NOT_FOUND_OR_INVALID"):
        writer(
            paths,
            "0" * 64,
            reviewer_identity="test-reviewer",
            finding="synthetic test must not mint an authentic attestation",
        )

    assert not attestations.exists()


def test_spoofed_loader_flag_cannot_authorize_v2_vectors(tmp_path: Path):
    base = make_spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)

    class SpoofedSession:
        is_loader_issued = True
        embed_images = staticmethod(make_image_embedder())

    root = tmp_path / "spoof-target"
    with pytest.raises(ValueError, match="AUTHENTIC_SESSION_NOT_LOADER_ISSUED"):
        index_inputs(tmp_path / "no-media", root, v2, SpoofedSession())
    assert not root.exists()


def test_v2_cross_space_preflight_refuses_without_creating_lock_or_generation(tmp_path: Path):
    root = tmp_path / "existing-index"
    base = make_spec()
    open_or_create_generation(root, base)
    incompatible = build_generation_spec(
        replace(base.space, embedding_dim=512), schema_version=2,
        provenance_contract_version=1,
    )
    before = sorted(str(path.relative_to(root)) for path in root.rglob("*"))
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH"):
        with indexer_module._index_generation_lock(
            root, incompatible, session=None, base_attestation_sha256=None,
        ):
            pass
    after = sorted(str(path.relative_to(root)) for path in root.rglob("*"))
    assert after == before
    assert not (root / "generations" / ".creation.lock").exists()


def test_v2_source_removal_refuses_without_provenance_gate(tmp_path: Path):
    base = make_spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    root = tmp_path / "no-v2-removal"
    with pytest.raises(ValueError, match="V2_SOURCE_REMOVAL_REQUIRES_ATTESTED_APPEND"):
        indexer_module.remove_source_location(root, v2, tmp_path / "media.mp4")
    assert not root.exists()


def _hold_v2_generation_lock(root, spec, ready, release, queue):
    with indexer_module._index_generation_lock(
        Path(root), spec, session=None, base_attestation_sha256=None,
    ) as _generation:
        ready.set()
        release.wait(timeout=5)
        queue.put("first-writer-released")


def _attempt_v2_same_target(root, spec, queue):
    try:
        with indexer_module._index_generation_lock(
            Path(root), spec, session=None, base_attestation_sha256=None,
        ) as _generation:
            queue.put("UNEXPECTED_OPEN")
    except ValueError as exc:
        queue.put(str(exc))


def _create_generation_after_preflight_barrier(root, spec, barrier, queue):
    from persistent_local_index import storage as storage_module

    original_preflight = storage_module._reject_sibling_generation_with_other_space
    first_preflight = True

    def synchronized_preflight(generations_dir, candidate_spec):
        nonlocal first_preflight
        original_preflight(generations_dir, candidate_spec)
        if first_preflight:
            first_preflight = False
            barrier.wait(timeout=5)

    storage_module._reject_sibling_generation_with_other_space = synchronized_preflight
    try:
        with indexer_module._index_generation_lock(
            Path(root), spec, session=None, base_attestation_sha256=None,
        ) as (generation, _prior_attestation):
            queue.put((spec.schema_version, "CREATED", generation.root.name))
    except ValueError as exc:
        queue.put((spec.schema_version, "REFUSED", str(exc)))


def test_two_process_distinct_v1_v2_creation_serializes_same_space_pair(tmp_path: Path):
    context = multiprocessing.get_context("spawn")
    v1 = make_spec()
    v2 = build_generation_spec(
        v1.space, sampling_interval_seconds=v1.sampling_interval_seconds,
        schema_version=2, provenance_contract_version=1,
    )
    assert v1.generation_id != v2.generation_id

    root = tmp_path / "racing-v1-v2"
    barrier = context.Barrier(2)
    queue = context.Queue()
    first = context.Process(
        target=_create_generation_after_preflight_barrier, args=(root, v1, barrier, queue)
    )
    second = context.Process(
        target=_create_generation_after_preflight_barrier, args=(root, v2, barrier, queue)
    )
    first.start()
    second.start()
    results = [queue.get(timeout=8), queue.get(timeout=8)]
    first.join(timeout=5)
    second.join(timeout=5)

    assert first.exitcode == 0
    assert second.exitcode == 0
    assert sorted((version, status) for version, status, _ in results) == [
        (1, "CREATED"), (2, "CREATED"),
    ]
    assert {generation_id for _, _, generation_id in results} == {
        v1.generation_id, v2.generation_id,
    }
    assert (root / "generations" / v1.generation_id / "manifest.json").is_file()
    assert (root / "generations" / v2.generation_id / "manifest.json").is_file()


def test_two_process_cross_space_creation_rechecks_after_root_lock(tmp_path: Path):
    context = multiprocessing.get_context("spawn")
    first_spec = make_spec()
    second_spec = make_spec(model_identity="google/other-model")
    root = tmp_path / "racing-cross-space"
    barrier = context.Barrier(2)
    queue = context.Queue()
    first = context.Process(
        target=_create_generation_after_preflight_barrier,
        args=(root, first_spec, barrier, queue),
    )
    second = context.Process(
        target=_create_generation_after_preflight_barrier,
        args=(root, second_spec, barrier, queue),
    )
    first.start()
    second.start()
    results = [queue.get(timeout=8), queue.get(timeout=8)]
    first.join(timeout=5)
    second.join(timeout=5)

    assert first.exitcode == 0
    assert second.exitcode == 0
    assert sorted((version, status) for version, status, _ in results) == [
        (1, "CREATED"), (1, "REFUSED"),
    ]
    assert any("SEMANTIC_SPACE_MISMATCH" in detail
               for _, status, detail in results if status == "REFUSED")
    generation_dirs = [
        path for path in (root / "generations").iterdir()
        if path.is_dir()
    ]
    assert len(generation_dirs) == 1
    assert (generation_dirs[0] / "manifest.json").is_file()


def test_two_process_v2_same_target_waiter_refuses_provisional_generation(tmp_path: Path):
    context = multiprocessing.get_context("spawn")
    base = make_spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    root = tmp_path / "racing-v2"
    ready = context.Event()
    release = context.Event()
    queue = context.Queue()
    first = context.Process(target=_hold_v2_generation_lock, args=(root, v2, ready, release, queue))
    first.start()
    assert ready.wait(timeout=5)
    generation = root / "generations" / v2.generation_id
    before = sorted((path.relative_to(generation).as_posix(), path.stat().st_size)
                    for path in generation.rglob("*") if path.is_file())
    second = context.Process(target=_attempt_v2_same_target, args=(root, v2, queue))
    second.start()
    second.join(timeout=5)
    assert second.exitcode == 0
    assert queue.get(timeout=2) == "BASE_ATTESTATION_REQUIRED"
    after = sorted((path.relative_to(generation).as_posix(), path.stat().st_size)
                   for path in generation.rglob("*") if path.is_file())
    assert after == before
    release.set()
    first.join(timeout=5)
    assert first.exitcode == 0
    assert queue.get(timeout=2) == "first-writer-released"


def test_index_one_source_cannot_bypass_v2_session_gate(tmp_path: Path):
    base = make_spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    paths = generation_paths(tmp_path / "unopened-v2")
    with pytest.raises(ValueError, match="V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE"):
        indexer_module.index_one_source(
            tmp_path / "not-opened.mp4", paths, v2, make_image_embedder()
        )
    assert not paths.root.exists()


def test_index_one_source_probes_once_and_does_not_call_pillow_make_thumbnail(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    from PIL import Image
    import persistent_local_index.media as media_module

    video = synth_video(tmp_path / "media" / "land.mp4", size="320x180", seconds=6.0)
    small_video = synth_video(tmp_path / "media" / "small.mp4", size="80x40", seconds=6.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)

    probe_calls: list[Path] = []
    real_probe = media_module.probe_stream

    def spy_probe(path: Path, *, stream_index: int | None = None):
        probe_calls.append(Path(path))
        return real_probe(path, stream_index=stream_index)

    def forbidden_make_thumbnail(*_args, **_kwargs):
        raise AssertionError("Pillow make_thumbnail must not be invoked during standard indexing")

    monkeypatch.setattr(media_module, "probe_stream", spy_probe)
    monkeypatch.setattr(indexer_module, "probe_stream", spy_probe)
    monkeypatch.setattr(media_module, "make_thumbnail", forbidden_make_thumbnail)
    monkeypatch.setattr(indexer_module, "make_thumbnail", forbidden_make_thumbnail)

    land_res = index_one_source(video, generation, spec, make_image_embedder())
    assert land_res.disposition == "INDEXED"
    assert len(probe_calls) == 1

    small_res = index_one_source(small_video, generation, spec, make_image_embedder())
    assert small_res.disposition == "INDEXED"
    assert len(probe_calls) == 2

    conn = connect_db(generation)
    rows = conn.execute(
        "SELECT row_id, thumbnail_relpath FROM samples ORDER BY row_id"
    ).fetchall()
    conn.close()
    assert rows
    for row in rows:
        thumb_path = generation.root / row["thumbnail_relpath"]
        assert thumb_path.is_file()
        with Image.open(thumb_path) as im:
            assert im.format == "JPEG"
            assert im.mode == "RGB"
            if row["row_id"] < land_res.row_end:
                assert im.size == (160, 90)
            else:
                assert im.size == (80, 40)


def test_index_inputs_forwards_batch_size_and_sync_per_batch_and_validates(
    index_root: Path, tmp_path: Path,
):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", seconds=6.0)
    spec = make_spec()
    recorded: list[tuple[int, int, bool]] = []

    def batch_aware_embedder(paths, *, batch_size: int = 8, sync_per_batch: bool = False):
        recorded.append((len(paths), batch_size, sync_per_batch))
        return make_image_embedder()(paths)

    summary = index_inputs(
        media, index_root, spec, batch_aware_embedder,
        batch_size=16, sync_per_batch=True,
    )
    assert summary.indexed == 1
    assert len(recorded) == 1
    assert recorded[0][1:] == (16, True)

    with pytest.raises(ValueError, match="INVALID_BATCH_SIZE"):
        index_inputs(media, tmp_path / "bad-bs", spec, batch_aware_embedder, batch_size=0)
    assert not (tmp_path / "bad-bs").exists()

    with pytest.raises(ValueError, match="INVALID_BATCH_SIZE"):
        index_inputs(media, tmp_path / "bool-bs", spec, batch_aware_embedder, batch_size=True)
    assert not (tmp_path / "bool-bs").exists()

    with pytest.raises(ValueError, match="INVALID_SYNC_PER_BATCH"):
        index_inputs(
            media, tmp_path / "bad-sync", spec, batch_aware_embedder,
            sync_per_batch="yes",  # type: ignore[arg-type]
        )
    assert not (tmp_path / "bad-sync").exists()


def test_v2_authentic_session_embed_images_passes_indexer_gate_with_batch_options(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    from persistent_local_index import siglip2_native
    from persistent_local_index.model_profile import (
        PROFILE_PROCESSOR_ASSETS,
        ModelProfile,
    )
    from persistent_local_index.model_space import SemanticSpace
    from persistent_local_index.storage import _V2_WRITE_PERMIT

    assets = tuple(
        (name, "a" * 64)
        for name in sorted(PROFILE_PROCESSOR_ASSETS["vip-v2-siglip2-base-224"])
    )
    import hashlib
    import json
    payload = json.dumps(
        {"identity_mapping": "vip-processor-assets-v1", "assets": [{"name": n, "sha256": d} for n, d in assets]},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="1" * 40,
        weights_sha256="b" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(payload.encode()).hexdigest(),
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    v2_space = SemanticSpace(
        model_identity=profile.model_id,
        frozen_revision=profile.frozen_revision,
        weights_sha256=profile.weights_sha256,
        processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.image_preprocessing_digest,
        text_preprocessing_contract=profile.text_preprocessing_contract,
        embedding_dim=profile.embedding_dim,
        dtype=profile.output_dtype,
        normalization=profile.normalization,
    )
    v2_spec = build_generation_spec(
        v2_space,
        sampling_interval_seconds=2.0,
        schema_version=2,
        provenance_contract_version=1,
    )

    batch_sizes_seen: list[int] = []
    sync_calls: list[str] = []

    class _FakeTensor:
        def __init__(self, rows: int):
            self._rows = rows

        def detach(self):
            return self

        def to(self, _device):
            return self

        def float(self):
            return self

        def numpy(self):
            return np.ones((self._rows, 768), dtype=np.float32)

    class _FakeModel:
        def get_image_features(self, **kwargs):
            batch_sizes_seen.append(len(kwargs["images"]))
            return _FakeTensor(len(kwargs["images"]))

    class _FakeProcessor:
        def __call__(self, images=None, **_kwargs):
            return {"images": images}

    monkeypatch.setattr(siglip2_native, "_synchronize", lambda dev: sync_calls.append(dev))
    monkeypatch.setattr(siglip2_native, "_to_device", lambda inputs, _dev: dict(inputs))

    session = siglip2_native.AuthenticSiglip2Session(
        profile=profile,
        runtime_identity="test-authentic-v2",
        model=_FakeModel(),
        processor=_FakeProcessor(),
        device="mps",
        model_root=tmp_path,
        dimension=768,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )

    video = synth_video(tmp_path / "media" / "v2.mp4", seconds=6.0)
    generation = open_or_create_generation(
        index_root, v2_spec, _v2_write_permit=_V2_WRITE_PERMIT
    )
    result = index_one_source(
        video,
        generation,
        v2_spec,
        session.embed_images,
        batch_size=2,
        sync_per_batch=False,
        _v2_write_permit=_V2_WRITE_PERMIT,
    )
    assert result.disposition == "INDEXED"
    assert batch_sizes_seen and max(batch_sizes_seen) <= 2
    assert sync_calls == ["mps"]

