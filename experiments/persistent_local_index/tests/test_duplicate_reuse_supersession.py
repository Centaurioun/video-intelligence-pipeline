"""Regression tests for superseding unreferenced objects during duplicate reuse."""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.indexer import (
    index_one_source,
    remove_source_location,
)
from persistent_local_index.media import sha256_file
from persistent_local_index.search import (
    query_generation,
    query_generation_with_locations,
)
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)
from vip_fvs.core_generation_evidence import (
    SourceGenerationExpectation,
    inspect_single_source_generation,
)
from vip_fvs.source_snapshot import SourceSnapshotStore

from conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_spec,
    requires_ffmpeg,
    synth_video,
)

pytestmark = requires_ffmpeg


@pytest.fixture()
def index_root(tmp_path: Path) -> Path:
    return tmp_path / "index-root"


def _obj_state(conn, sha: str) -> tuple[str, int]:
    row = conn.execute(
        "SELECT state, active FROM source_objects WHERE source_sha256=?", (sha,)
    ).fetchone()
    assert row is not None
    return str(row["state"]), int(row["active"])


def _loc_sha(conn, path: Path) -> str | None:
    row = conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(path),)
    ).fetchone()
    return str(row[0]) if row else None


def _sample_active_flags(conn, sha: str) -> list[int]:
    rows = conn.execute(
        "SELECT active FROM samples WHERE source_sha256=?", (sha,)
    ).fetchall()
    return [int(row[0]) for row in rows]


def _assert_hits_for_sha(results: dict, sha: str) -> None:
    for hits in results.values():
        assert hits
        assert {hit.source_sha256 for hit in hits} == {sha}


def _setup_two_indexed_sources(index_root: Path, tmp_path: Path, *, with_alias: bool):
    media = tmp_path / "media"
    path_a = synth_video(media / "a.mp4", colour="red", seconds=5.0)
    alias_a = media / "a-alias.mp4" if with_alias else None
    if alias_a is not None:
        shutil.copy2(path_a, alias_a)
    path_b = synth_video(media / "b.mp4", colour="blue", seconds=5.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    first_a = index_one_source(path_a, generation, spec, embedder)
    if alias_a is not None:
        index_one_source(alias_a, generation, spec, embedder)
    first_b = index_one_source(path_b, generation, spec, embedder)
    return spec, generation, embedder, path_a, alias_a, path_b, first_a, first_b


def test_overwrite_sole_path_with_complete_digest_supersedes_replaced_object(
    index_root: Path, tmp_path: Path
):
    spec, generation, embedder, path_a, _, path_b, first_a, first_b = (
        _setup_two_indexed_sources(index_root, tmp_path, with_alias=False)
    )
    sha_a, sha_b = sha256_file(path_a), sha256_file(path_b)
    assert sha_a != sha_b
    assert (first_a.disposition, first_b.disposition) == ("INDEXED", "INDEXED")
    assert len(embedder.calls) == 2

    shutil.copyfile(path_b, path_a)
    reused = index_one_source(path_a, generation, spec, embedder)
    assert reused.disposition == "REUSED_DUPLICATE"
    assert reused.source_sha256 == sha_b
    assert (reused.row_start, reused.row_end) == (first_b.row_start, first_b.row_end)
    assert len(embedder.calls) == 2, "duplicate reuse must not re-embed"

    conn = connect_db(generation)
    try:
        assert _loc_sha(conn, path_a) == sha_b
        assert _loc_sha(conn, path_b) == sha_b
        assert _obj_state(conn, sha_a) == ("SUPERSEDED", 0)
        assert set(_sample_active_flags(conn, sha_a)) == {0}
        assert _obj_state(conn, sha_b) == ("COMPLETE", 1)
        assert set(_sample_active_flags(conn, sha_b)) == {1}
        assert read_committed_counts(conn)[0] == first_b.row_end
    finally:
        conn.close()


def test_overwrite_path_with_complete_digest_keeps_multi_location_object_active(
    index_root: Path, tmp_path: Path
):
    spec, generation, embedder, path_a, alias_a, path_b, _, _ = (
        _setup_two_indexed_sources(index_root, tmp_path, with_alias=True)
    )
    assert alias_a is not None
    sha_a, sha_b = sha256_file(path_a), sha256_file(path_b)
    assert len(embedder.calls) == 2

    shutil.copyfile(path_b, path_a)
    reused = index_one_source(path_a, generation, spec, embedder)
    assert reused.disposition == "REUSED_DUPLICATE"
    assert reused.source_sha256 == sha_b
    assert len(embedder.calls) == 2

    conn = connect_db(generation)
    try:
        assert _loc_sha(conn, path_a) == sha_b
        assert _loc_sha(conn, alias_a) == sha_a
        assert _obj_state(conn, sha_a) == ("COMPLETE", 1)
        assert set(_sample_active_flags(conn, sha_a)) == {1}
    finally:
        conn.close()


def _index_and_overwrite_with_snapshot_duplicate(index_root: Path, tmp_path: Path):
    media = tmp_path / "media"
    path_a = synth_video(media / "a.mp4", colour="red", seconds=5.0)
    raw_b = synth_video(media / "b.mp4", colour="blue", seconds=5.0)
    sha_b = sha256_file(raw_b)
    store = SourceSnapshotStore(
        tmp_path / "snapshots",
        max_source_bytes=10 * 1024 * 1024,
        max_store_bytes=20 * 1024 * 1024,
    )
    snapshot_b = store.capture(
        raw_b,
        expected_sha256=sha_b,
        authorization_id="fixture-grant-01",
        source_revision_id="rev-b",
    )
    path_b = snapshot_b.snapshot_path

    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    embedder = make_image_embedder()
    first_a = index_one_source(path_a, generation, spec, embedder)
    first_b = index_one_source(path_b, generation, spec, embedder)
    queries = np.vstack([
        deterministic_vector(embedder.digests[0][0]).reshape(1, 768),
        deterministic_vector(embedder.digests[1][0]).reshape(1, 768),
    ])

    shutil.copyfile(path_b, path_a)
    reused = index_one_source(path_a, generation, spec, embedder)
    assert reused.disposition == "REUSED_DUPLICATE"
    assert len(embedder.calls) == 2
    return spec, generation, path_a, path_b, sha_b, snapshot_b, first_a, first_b, queries


def _build_single_source_expectation(spec, generation, path_b: Path, snapshot_b):
    sha_b = sha256_file(path_b)
    conn = connect_db(generation)
    try:
        row_b = conn.execute(
            "SELECT size_bytes, stream_index, timebase_num, timebase_den"
            " FROM source_objects WHERE source_sha256=?",
            (sha_b,),
        ).fetchone()
    finally:
        conn.close()
    return SourceGenerationExpectation(
        generation_id=spec.generation_id,
        semantic_space_id=spec.space_id,
        source_locator=str(path_b),
        source_revision_id="rev-b",
        source_sha256=sha_b,
        source_byte_count=int(row_b["size_bytes"]),
        selected_stream_index=int(row_b["stream_index"]),
        timebase_num=int(row_b["timebase_num"]),
        timebase_den=int(row_b["timebase_den"]),
        snapshot_evidence=snapshot_b.as_evidence(),
    )


def test_duplicate_reuse_overwrite_search_and_single_source_evidence(
    index_root: Path, tmp_path: Path
):
    spec, generation, path_a, path_b, sha_b, snapshot_b, first_a, first_b, queries = (
        _index_and_overwrite_with_snapshot_duplicate(index_root, tmp_path)
    )

    guarded = query_generation_with_locations(
        index_root, spec, ["a-vec", "b-vec"], lambda _: queries, top_k=first_b.row_end
    )
    _assert_hits_for_sha(guarded, sha_b)
    expected_locs = {str(path_a), str(path_b)}
    assert {frozenset(hit.registered_locations) for hit in guarded["a-vec"]} == {
        frozenset(expected_locs)
    }

    removal = remove_source_location(index_root, spec, path_a)
    assert removal.removed is True and removal.object_superseded is False

    standard = query_generation(
        index_root, spec, ["a-vec", "b-vec"], lambda _: queries, top_k=first_b.row_end
    )
    _assert_hits_for_sha(standard, sha_b)
    assert {hit.source_path for hit in standard["a-vec"]} == {str(path_b)}

    expected = _build_single_source_expectation(spec, generation, path_b, snapshot_b)
    evidence = inspect_single_source_generation(
        generation.database, generation.manifest, expected=expected
    )
    assert evidence.eligibility_state == "SINGLE_SOURCE_VERIFIED"
    assert evidence.source_sample_count == first_b.row_end - first_b.row_start
    assert first_a.row_end < first_b.row_end
