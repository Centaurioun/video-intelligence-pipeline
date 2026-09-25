"""F1 falsification lane: adversarial attacks on the persistent semantic index lifecycle.

Lane:   F1 (falsification) of the K-owned persistent local semantic index
        (``experiments/persistent_local_index/``).
Base:   8ca80b9609463eaaceacb84075b4e0abcc005c5d

This module attacks six claims about ``source_revision_id`` (SQLite
``source_locations`` column -> ``indexer`` upserts -> ``_ROW_METADATA_SQL``
projection -> ``SampleMeta``/``SearchHit``) and the surrounding persistence,
determinism, stale-generation, and fail-closed contracts.

EXPECTED STATUS OF THIS FILE (reported honestly, nothing weakened to go green):

* **Previously-pinned defects, now repaired: asserted as ordinary mandatory
  tests, so a regression fails the suite instead of XPASSing:**
  - ``test_alias_that_was_never_embedded_...``            claim 2, MAJOR
  - ``test_alias_with_null_revision_...``                 claim 2, MAJOR
  - ``test_documented_top_k_validation_...``              claim 6, MINOR
  - ``test_query_refuses_a_generation_whose_sqlite_state_...`` claim 5, MINOR
  - ``test_boolean_top_k_is_not_silently_accepted``       claim 6, INFO
  - ``test_row_metadata_projection_reports_the_producing_locations_revision``
                                                          claim 2, MAJOR
* **xfail(strict=True) pins (documented defects still deliberately deferred;
  XPASS means the behaviour changed and the pin must be revisited):**
  - ``test_unmigrated_legacy_query_...``                  claim 3, MINOR
  - ``test_empty_string_query_text_is_refused``           claim 6, INFO
* **GREEN:** every other test below.

Adversarial properties worth noting:

* most attacks run against a *real persisted generation* written through the
  production storage contract (``append_source_segment`` + ``indexer`` location
  upsert) with NO media and NO ffmpeg, so they cannot silently skip; only the
  alias/RETRIEVAL attack that must exercise the real ``REUSED_DUPLICATE``
  discovery path uses a tiny synthetic video.
* determinism is checked across an actual child process (fresh interpreter,
  randomized/differing ``PYTHONHASHSEED``) that re-derives the generation spec
  from the persisted manifest.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
import pytest

import persistent_local_index
from persistent_local_index.indexer import _upsert_location, index_inputs
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import (
    build_generation_spec,
    generation_spec_from_manifest,
    load_manifest,
    write_manifest,
)
from persistent_local_index.search import (
    SampleMeta,
    exact_top_k,
    pts_instant,
    query_generation,
)
from persistent_local_index.storage import (
    PersistedSample,
    SCHEMA_SQL,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
)

# Shared deterministic fixtures (helpers only; no pytest fixtures are taken from
# the other lane's conftest so this module is self-contained at run time).
from persistent_local_index.tests.conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_semantic_space,
    make_spec,
    make_text_embedder,
    requires_ffmpeg,
    synth_video,
)

ROW_WIDTH = 768 * 4

#: The pre-migration schema: the shipped DDL with the added column removed.
#: Derived from the product constant so it cannot drift silently.
LEGACY_SCHEMA_SQL = SCHEMA_SQL.replace("    source_revision_id TEXT,\n", "")
assert "source_revision_id" not in LEGACY_SCHEMA_SQL, "legacy DDL derivation drifted"
assert "CREATE TABLE IF NOT EXISTS source_locations" in LEGACY_SCHEMA_SQL

_EXPERIMENTS_DIR = Path(persistent_local_index.__file__).resolve().parents[1]
_REPO_ROOT = _EXPERIMENTS_DIR.parent
_CHILD_PYTHONPATH = os.pathsep.join([str(_REPO_ROOT / "src"), str(_EXPERIMENTS_DIR)])

_CHILD_QUERY_SCRIPT = '''\
import json
import sys
from pathlib import Path

from persistent_local_index.model_space import (
    generation_spec_from_manifest,
    load_manifest,
)
from persistent_local_index.search import query_generation
from persistent_local_index.tests.conftest import make_text_embedder

index_root = Path(sys.argv[1])
generation_id = sys.argv[2]
top_k = int(sys.argv[3])
texts = sys.argv[4:]
manifest = load_manifest(index_root / "generations" / generation_id / "manifest.json")
spec = generation_spec_from_manifest(manifest)
results = query_generation(index_root, spec, texts, make_text_embedder(), top_k=top_k)
payload = {
    query: [
        [hit.rank, hit.score.hex(), hit.row_id, hit.source_sha256, hit.source_path,
         hit.source_revision_id, hit.pts, hit.timebase_num, hit.timebase_den]
        for hit in hits
    ]
    for query, hits in results.items()
}
print(json.dumps(payload, sort_keys=True))
'''


# --------------------------------------------------------------------------
# helpers: real persisted generations, mostly without media
# --------------------------------------------------------------------------


def _materialize(path: Path, payload: bytes) -> str:
    """Write ``payload`` at ``path`` and return its SHA-256 (byte identity)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def _vectors(seed: str, count: int) -> np.ndarray:
    return np.stack([deterministic_vector(f"{seed}-{i}") for i in range(count)]).astype(
        np.float32
    )


def _seed_source(
    generation,
    *,
    sha: str,
    ptss: Sequence[int],
    vectors: np.ndarray,
    timebase_den: int = 1000,
    source_location_path: str | None = None,
) -> tuple[int, int]:
    """Append one source's rows through the production storage contract.

    ``source_location_path`` records the location that produced the committed
    rows, exactly as ``indexer.index_one_source`` does.  When omitted the rows
    carry no producing location, which is the pre-migration shape.
    """
    samples = [
        PersistedSample(
            pts=pts,
            timebase_num=1,
            timebase_den=timebase_den,
            pts_time=(pts / timebase_den) if timebase_den else 0.0,
            timestamp_human=f"00:00:{pts:09d}",
            thumbnail_stage_path=generation.staging / f"{pts}.jpg",
        )
        for pts in ptss
    ]
    conn = connect_db(generation)
    try:
        return append_source_segment(
            generation,
            conn,
            source_sha256=sha,
            source_metadata={
                "source_revision": None,
                "size_bytes": 4096,
                "stream_index": 0,
                "codec": "synthetic",
                "width": 64,
                "height": 48,
                "timebase_num": 1,
                "timebase_den": timebase_den,
                "duration_seconds": 10.0,
            },
            samples=samples,
            normalized_vectors=np.asarray(vectors, dtype=np.float32),
            stream_index=0,
            source_location_path=source_location_path,
        )
    finally:
        conn.close()


def _locate(generation, path: Path, sha: str, revision: str | None) -> None:
    """Register a location through the production indexer upsert (file must exist)."""
    assert path.is_file(), f"location file must exist before upsert: {path}"
    conn = connect_db(generation)
    try:
        with conn:
            _upsert_location(conn, path, sha, revision)
    finally:
        conn.close()


def _basic_index(tmp_path: Path, *, rows: int = 3, revision: str = "rev-a"):
    """A real persisted generation with ``rows`` committed rows and one location."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    path = tmp_path / "media" / "a.mp4"
    sha = _materialize(path, b"basic-source-payload")
    _seed_source(generation, sha=sha, ptss=list(range(rows)), vectors=_vectors("basic", rows))
    _locate(generation, path, sha, revision)
    return index_root, spec, generation, path, sha


def _committed_rows(index_root: Path, spec) -> int:
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        return read_committed_counts(conn)[0]
    finally:
        conn.close()


def _fingerprint(hits) -> tuple:
    return tuple(
        (
            hit.rank,
            hit.score.hex(),
            hit.row_id,
            hit.source_sha256,
            hit.source_path,
            hit.source_revision_id,
            hit.pts,
            hit.timebase_num,
            hit.timebase_den,
        )
        for hit in hits
    )


def _payload(results) -> dict:
    return {
        query: [
            [
                hit.rank,
                hit.score.hex(),
                hit.row_id,
                hit.source_sha256,
                hit.source_path,
                hit.source_revision_id,
                hit.pts,
                hit.timebase_num,
                hit.timebase_den,
            ]
            for hit in hits
        ]
        for query, hits in results.items()
    }


def _query(index_root: Path, spec, texts=("q",), top_k: int = 10):
    return query_generation(index_root, spec, list(texts), make_text_embedder(), top_k=top_k)


def _inspect(database: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(database))
    conn.row_factory = sqlite3.Row
    return conn


def _columns(database: Path, table: str) -> list[str]:
    conn = _inspect(database)
    try:
        return [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]
    finally:
        conn.close()


def _master_sql(database: Path, table: str) -> str:
    conn = _inspect(database)
    try:
        row = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()
        return str(row["sql"])
    finally:
        conn.close()


def _make_legacy_generation(
    tmp_path: Path, *, legacy_source_revision: str = "legacy-object-revision"
):
    """Write a genuine pre-migration generation (schema WITHOUT the column)."""
    spec = make_spec()
    index_root = tmp_path / "legacy-idx"
    root = index_root / "generations" / spec.generation_id
    (root / "thumbs").mkdir(parents=True, exist_ok=True)
    paths = generation_paths(root)

    vector = deterministic_vector("legacy-row").astype("<f4")
    paths.vectors.write_bytes(vector.tobytes())
    write_manifest(paths.manifest, spec, committed_rows=1)

    source_path = tmp_path / "legacy-media" / "old.mp4"
    payload = b"legacy-source-bytes"
    sha = _materialize(source_path, payload)

    raw = sqlite3.connect(str(paths.database))
    try:
        raw.executescript(LEGACY_SCHEMA_SQL)
        raw.execute(
            "INSERT INTO generation_state (singleton, generation_id, schema_version,"
            " space_id, sampling_policy_id, sampling_policy_version,"
            " sampling_interval_seconds, committed_row_count, committed_vector_bytes)"
            " VALUES (1,?,?,?,?,?,?,?,?)",
            (
                spec.generation_id,
                spec.schema_version,
                spec.space_id,
                spec.sampling_policy_id,
                spec.sampling_policy_version,
                spec.sampling_interval_seconds,
                1,
                ROW_WIDTH,
            ),
        )
        raw.execute(
            "INSERT INTO source_objects (source_sha256, source_revision, size_bytes,"
            " stream_index, codec, width, height, timebase_num, timebase_den,"
            " duration_seconds, state, row_start, row_end, indexed_at, active)"
            " VALUES (?,?,?,?,?,?,?,?,?,?, 'COMPLETE', 0, 1, ?, 1)",
            (
                sha,
                legacy_source_revision,
                len(payload),
                0,
                "h264",
                64,
                48,
                1,
                1000,
                10.0,
                "2026-01-01T00:00:00+00:00",
            ),
        )
        raw.execute(
            "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
            " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
            (str(source_path), sha, len(payload), 0, "2026-01-01T00:00:00+00:00"),
        )
        raw.execute(
            "INSERT INTO samples (row_id, source_sha256, stream_index, pts, timebase_num,"
            " timebase_den, pts_time, timestamp_human, thumbnail_relpath, active)"
            " VALUES (0,?,0,0,1,1000,0.0,'00:00:00.000','thumbs/0.jpg',1)",
            (sha,),
        )
        raw.commit()
    finally:
        raw.close()
    return index_root, spec, paths, sha, str(source_path)


# ==========================================================================
# CLAIM 1 — revision identity survives persist -> reopen -> query, per location
# ==========================================================================


def test_revision_survives_persist_reopen_and_query_per_location(tmp_path: Path):
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    sha_a = _materialize(media / "a.mp4", b"alpha-source-payload")
    sha_b = _materialize(media / "b.mp4", b"beta-source-payload")
    assert sha_a != sha_b

    _seed_source(generation, sha=sha_a, ptss=[0, 9000], vectors=_vectors("alpha", 2))
    _seed_source(generation, sha=sha_b, ptss=[4500], vectors=_vectors("beta", 1))
    _locate(generation, media / "a.mp4", sha_a, "rev-a")
    _locate(generation, media / "b.mp4", sha_b, "rev-b")
    expected = {
        str(media / "a.mp4"): (sha_a, "rev-a"),
        str(media / "b.mp4"): (sha_b, "rev-b"),
    }

    hits = _query(index_root, spec)["q"]
    assert len(hits) == 3, "every active committed row must be returned under top_k=10"
    for hit in hits:
        assert hit.source_path in expected, f"unexpected location {hit.source_path!r}"
        sha, revision = expected[hit.source_path]
        assert hit.source_sha256 == sha
        assert hit.source_revision_id == revision, (
            f"location {hit.source_path} reported revision {hit.source_revision_id!r} "
            f"instead of {revision!r}"
        )
        assert sha256_file(Path(hit.source_path)) == sha

    # "reopen": a second query re-opens the persisted generation from disk only.
    again = _query(index_root, spec)["q"]
    assert _fingerprint(again) == _fingerprint(hits)

    # The persisted manifest alone must reconstruct a compatible generation spec.
    assert generation_spec_from_manifest(load_manifest(generation.manifest)) == spec


# ==========================================================================
# CLAIM 2 — identity must not be silently attributed across aliases
# ==========================================================================


@requires_ffmpeg
def test_alias_that_was_never_embedded_must_not_rewrite_revision_attribution(
    tmp_path: Path,
):
    """RED (MAJOR): a REUSED_DUPLICATE alias silently rewrites existing provenance.

    ``0-alias.mp4`` is byte-identical to ``a.mp4`` and sorts first, so the
    ``ORDER BY path LIMIT 1`` subquery in ``_ROW_METADATA_SQL`` swaps the
    reported revision of rows that were embedded from ``a.mp4``.
    """
    media = tmp_path / "media"
    primary = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    index_root = tmp_path / "idx"
    spec = make_spec()
    embedder = make_image_embedder()

    first = index_inputs(
        primary, index_root, spec, embedder, source_revision_id="rev-primary"
    )
    assert first.indexed == 1
    before = _query(index_root, spec)["q"]
    assert before
    assert {hit.source_revision_id for hit in before} == {"rev-primary"}
    assert {hit.source_path for hit in before} == {str(primary)}
    rows_before = _committed_rows(index_root, spec)
    embeds_before = len(embedder.calls)

    alias = media / "0-alias.mp4"
    shutil.copy2(primary, alias)
    assert sha256_file(alias) == sha256_file(primary)
    second = index_inputs(alias, index_root, spec, embedder, source_revision_id="rev-alias")
    assert second.results[0].disposition == "REUSED_DUPLICATE", second.results
    assert _committed_rows(index_root, spec) == rows_before, "alias appended rows"
    assert len(embedder.calls) == embeds_before, "alias was re-embedded"

    after = _query(index_root, spec)["q"]
    before_revs = [hit.source_revision_id for hit in before]
    after_revs = [hit.source_revision_id for hit in after]
    assert after_revs == before_revs, (
        "indexing a byte-identical alias that was never embedded silently rewrote the "
        f"source_revision_id of already-committed rows: {before_revs} -> {after_revs} "
        f"(paths now {[hit.source_path for hit in after]})"
    )


def test_alias_with_null_revision_must_not_erase_the_indexed_revision(tmp_path: Path):
    """RED (MAJOR): a NULL-revision alias first in path order erases real identity."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    payload = b"identical bytes reachable from two locations"
    primary = media / "z-primary.mp4"
    sha = _materialize(primary, payload)

    # The vectors are produced from z-primary.mp4, which declares rev-real.
    _seed_source(generation, sha=sha, ptss=[0, 4500], vectors=_vectors("primary", 2))
    _locate(generation, primary, sha, "rev-real")
    baseline = _query(index_root, spec)["q"]
    assert {hit.source_revision_id for hit in baseline} == {"rev-real"}

    # A byte-identical alias that sorts first and declares no revision.
    alias = media / "0-alias.mp4"
    _materialize(alias, payload)
    _locate(generation, alias, sha, None)

    after = _query(index_root, spec)["q"]
    observed = sorted({(hit.source_path, hit.source_revision_id) for hit in after})
    assert {hit.source_revision_id for hit in after} == {"rev-real"}, (
        "a byte-identical alias that was never embedded and declares no revision silently "
        "erased the revision of the source that produced the indexed vectors: "
        f"observed {observed}"
    )


def test_row_metadata_projection_reports_the_producing_locations_revision(
    tmp_path: Path,
):
    """The projection resolves the revision of the row's producing location.

    ``samples.source_location_path`` records which location produced each
    committed row, so the reported ``source_revision_id`` is exactly that
    location's own ``source_locations.source_revision_id`` -- never a
    lexicographic winner among byte-identical aliases.  A row written before
    that column existed carries no producing location; for those the honest
    answer is NULL unless every location for the digest agrees on exactly one
    revision.  An arbitrary winner would let an alias that was never decoded
    silently rewrite, or erase, another source's revision.
    """
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    payload = b"same-bytes-two-locations"
    sha = _materialize(media / "b-late.mp4", payload)
    _seed_source(
        generation,
        sha=sha,
        ptss=[0],
        vectors=_vectors("dup", 1),
        source_location_path=str(media / "b-late.mp4"),
    )
    _locate(generation, media / "b-late.mp4", sha, "rev-late")
    early = media / "a-early.mp4"
    _materialize(early, payload)
    _locate(generation, early, sha, "rev-early")

    # (a) The row recorded its producing location, so it keeps ITS OWN revision
    # even though the byte-identical alias sorts earlier with another revision.
    hits = _query(index_root, spec)["q"]
    assert len(hits) == 1
    assert {hit.source_revision_id for hit in hits} == {"rev-late"}, (
        "a byte-identical alias that sorts earlier rewrote the revision reported for "
        "the location that produced the committed row: "
        f"observed {[hit.source_revision_id for hit in hits]}"
    )
    assert {hit.source_sha256 for hit in hits} == {sha}
    # Path and revision must describe the SAME location: the recorded producing
    # location, not the byte-identical alias that sorts earlier.
    assert {hit.source_path for hit in hits} == {str(media / "b-late.mp4")}, (
        "the reported location is not the location that produced the committed row: "
        f"observed {[hit.source_path for hit in hits]}"
    )

    # (b) A row with NO recorded producing location must not fall back to an
    # arbitrary lexicographic winner: two disagreeing revisions are NULL.
    unrecorded_root = tmp_path / "idx-unrecorded"
    unrecorded_spec = make_spec()
    unrecorded = open_or_create_generation(unrecorded_root, unrecorded_spec)
    unrecorded_payload = b"digest-with-no-recorded-producing-location"
    unrecorded_sha = _materialize(media / "d-late.mp4", unrecorded_payload)
    _seed_source(
        unrecorded, sha=unrecorded_sha, ptss=[0], vectors=_vectors("dup-unrecorded", 1)
    )
    _locate(unrecorded, media / "d-late.mp4", unrecorded_sha, "rev-d-late")
    _materialize(media / "c-early.mp4", unrecorded_payload)
    _locate(unrecorded, media / "c-early.mp4", unrecorded_sha, "rev-c-early")

    unrecorded_hits = _query(unrecorded_root, unrecorded_spec)["q"]
    assert len(unrecorded_hits) == 1
    assert {hit.source_sha256 for hit in unrecorded_hits} == {unrecorded_sha}
    assert {hit.source_revision_id for hit in unrecorded_hits} == {None}, (
        "a row with no recorded producing location fell back to a lexicographic "
        f"winner instead of reporting NULL: observed "
        f"{[hit.source_revision_id for hit in unrecorded_hits]}"
    )
    # With no recorded producing location the path is the stable ordered winner,
    # but no revision may be invented from it.
    assert {hit.source_path for hit in unrecorded_hits} == {str(media / "c-early.mp4")}


# ==========================================================================
# CLAIM 3 — pre-migration schema upgrade and idempotent reopen
# ==========================================================================


def test_legacy_schema_is_upgraded_and_existing_rows_get_null(tmp_path: Path):
    index_root, spec, paths, sha, source_path = _make_legacy_generation(tmp_path)
    assert "source_revision_id" not in _columns(paths.database, "source_locations")

    conn = connect_db(paths)
    try:
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(source_locations)")]
        assert columns.count("source_revision_id") == 1
        info = [
            dict(row)
            for row in conn.execute("PRAGMA table_info(source_locations)")
            if row["name"] == "source_revision_id"
        ][0]
        assert str(info["type"]).upper() == "TEXT"
        assert int(info["notnull"]) == 0, "migrated column must be nullable"

        row = conn.execute(
            "SELECT path, source_sha256, source_revision_id, last_observed_size"
            " FROM source_locations"
        ).fetchone()
        assert row["source_revision_id"] is None, "migration invented a revision value"
        assert row["path"] == source_path
        assert row["source_sha256"] == sha
        assert int(row["last_observed_size"]) == len(b"legacy-source-bytes")
        assert read_committed_counts(conn) == (1, ROW_WIDTH)
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 1
    finally:
        conn.close()

    assert _master_sql(paths.database, "source_locations").count("source_revision_id") == 1

    # Re-opening is idempotent: no duplicate column, no data loss, still NULL.
    for _ in range(3):
        conn = connect_db(paths)
        try:
            columns = [
                row["name"] for row in conn.execute("PRAGMA table_info(source_locations)")
            ]
            assert columns.count("source_revision_id") == 1
            assert (
                conn.execute("SELECT source_revision_id FROM source_locations").fetchone()[0]
                is None
            )
            assert read_committed_counts(conn) == (1, ROW_WIDTH)
            assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 1
        finally:
            conn.close()

    # The upgraded generation is queryable and reports NULL, not a fabricated value.
    hits = _query(index_root, spec, top_k=1)["q"]
    assert len(hits) == 1
    assert hits[0].source_revision_id is None
    assert hits[0].source_path == source_path


def test_migration_does_not_backfill_revision_from_source_objects(tmp_path: Path):
    """A wrong value is worse than NULL: no cross-column guess may be backfilled."""
    _index_root, _spec, paths, sha, source_path = _make_legacy_generation(
        tmp_path, legacy_source_revision="legacy-object-revision"
    )
    conn = connect_db(paths)
    try:
        assert (
            conn.execute(
                "SELECT source_revision FROM source_objects WHERE source_sha256=?", (sha,)
            ).fetchone()[0]
            == "legacy-object-revision"
        )
        assert (
            conn.execute(
                "SELECT source_revision_id FROM source_locations WHERE path=?",
                (source_path,),
            ).fetchone()[0]
            is None
        ), "migration guessed a location revision from source_objects.source_revision"
    finally:
        conn.close()


def test_readonly_open_of_a_legacy_generation_does_not_migrate(tmp_path: Path):
    _index_root, _spec, paths, _sha, _path = _make_legacy_generation(tmp_path)
    before = paths.database.read_bytes()
    conn = connect_db(paths, readonly=True)
    try:
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(source_locations)")]
    finally:
        conn.close()
    assert "source_revision_id" not in columns, "a read-only open mutated the schema"
    assert paths.database.read_bytes() == before, "a read-only open rewrote the database file"


def test_unmigrated_legacy_generation_never_fabricates_a_revision_on_query(tmp_path: Path):
    """The read-only query path must not invent a revision for a legacy database."""
    index_root, spec, paths, _sha, _path = _make_legacy_generation(tmp_path)
    try:
        hits = _query(index_root, spec, top_k=1)["q"]
    except sqlite3.OperationalError as exc:
        assert "source_revision_id" in str(exc)
    else:
        assert hits
        assert all(hit.source_revision_id is None for hit in hits)
    assert "source_revision_id" not in _columns(paths.database, "source_locations"), (
        "the read-only query path migrated the schema"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "MINOR: querying a pre-migration generation raises a bare "
        "sqlite3.OperationalError('no such column: source_revision_id') instead of a "
        "module-owned fail-closed ValueError code"
    ),
)
def test_unmigrated_legacy_query_fails_with_a_named_module_error(tmp_path: Path):
    index_root, spec, _paths, _sha, _path = _make_legacy_generation(tmp_path)
    with pytest.raises(ValueError):
        _query(index_root, spec, top_k=1)


# ==========================================================================
# CLAIM 4 — retrieval determinism within a process and across restart
# ==========================================================================


def _tie_index(tmp_path: Path):
    """2 rows exactly matching the query vector + 6 rows in one exact tie group."""
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    query_vector = deterministic_vector("q")
    tie_vector = deterministic_vector("tie")

    hi = media / "hi.mp4"
    sha_hi = _materialize(hi, b"high-score-source")
    _seed_source(
        generation, sha=sha_hi, ptss=[0, 4500], vectors=np.stack([query_vector] * 2)
    )
    _locate(generation, hi, sha_hi, "rev-hi")

    for name, seed in (("t1.mp4", "t1"), ("t2.mp4", "t2")):
        path = media / name
        sha = _materialize(path, f"tie-source-{seed}".encode())
        _seed_source(generation, sha=sha, ptss=[0, 1000, 2000], vectors=np.stack([tie_vector] * 3))
        _locate(generation, path, sha, f"rev-{seed}")
    return index_root, spec


def test_repeated_in_process_queries_are_bit_identical_across_ties(tmp_path: Path):
    index_root, spec = _tie_index(tmp_path)
    first = _query(index_root, spec, top_k=4)["q"]
    assert len(first) == 4
    for _ in range(4):
        repeat = _query(index_root, spec, top_k=4)["q"]
        assert _fingerprint(repeat) == _fingerprint(first)

    full = _query(index_root, spec, top_k=20)["q"]
    assert len(full) == 8
    assert _fingerprint(full[:4]) == _fingerprint(first), (
        "a Top-K cut inside an exact tie group is not a stable prefix"
    )


def test_process_restart_returns_bit_identical_hits(tmp_path: Path):
    index_root, spec = _tie_index(tmp_path)
    texts = ["q", "tie-query"]
    top_k = 5
    in_process = json.loads(
        json.dumps(
            _payload(query_generation(index_root, spec, texts, make_text_embedder(), top_k=top_k))
        )
    )

    script = tmp_path / "child_query.py"
    script.write_text(_CHILD_QUERY_SCRIPT, encoding="utf-8")

    for hash_seed in ("1", "424242"):
        env = dict(os.environ)
        env["PYTHONPATH"] = _CHILD_PYTHONPATH
        env["PYTHONHASHSEED"] = hash_seed
        proc = subprocess.run(
            [
                sys.executable,
                str(script),
                str(index_root),
                spec.generation_id,
                str(top_k),
                *texts,
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(_REPO_ROOT),
        )
        assert proc.returncode == 0, f"child query failed (PYTHONHASHSEED={hash_seed}): {proc.stderr}"
        assert json.loads(proc.stdout) == in_process, (
            f"child process (PYTHONHASHSEED={hash_seed}) disagreed with the in-process query"
        )


# ==========================================================================
# CLAIM 5 — stale generation handling
# ==========================================================================


def test_query_with_a_different_semantic_space_is_refused_before_embedding(tmp_path: Path):
    index_root, _spec, _generation, _path, _sha = _basic_index(tmp_path)
    other = build_generation_spec(make_semantic_space(processor_digest="other-processor"))
    calls: list[object] = []

    def exploding(texts):
        calls.append(list(texts))
        raise AssertionError("text embedding must not run for an incompatible generation")

    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH:processor_digest"):
        query_generation(index_root, other, ["q"], exploding, top_k=1)
    assert calls == []


def test_query_with_a_different_sampling_policy_is_refused(tmp_path: Path):
    index_root, _spec, _generation, _path, _sha = _basic_index(tmp_path)
    other_policy = build_generation_spec(
        make_semantic_space(), sampling_interval_seconds=9.0
    )
    with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
        query_generation(index_root, other_policy, ["q"], make_text_embedder(), top_k=1)


def test_tampered_manifest_space_is_refused(tmp_path: Path):
    index_root, spec, generation, _path, _sha = _basic_index(tmp_path)
    raw = json.loads(generation.manifest.read_text(encoding="utf-8"))
    raw["space"]["processor_digest"] = "tampered-processor"
    generation.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="MANIFEST_MISMATCH:processor_digest"):
        _query(index_root, spec, top_k=1)


def test_query_refuses_a_generation_whose_sqlite_state_pins_another_space(tmp_path: Path):
    index_root, spec, generation, _path, _sha = _basic_index(tmp_path)
    other = make_spec(processor_digest="other-space")

    conn = connect_db(generation)
    try:
        with conn:
            conn.execute(
                "UPDATE generation_state SET space_id=?, generation_id=? WHERE singleton=1",
                (other.space_id, other.generation_id),
            )
    finally:
        conn.close()

    # The writer path already refuses exactly this state ...
    with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
        open_or_create_generation(index_root, spec)

    # ... so the query path must refuse it too rather than silently serving hits.
    with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
        _query(index_root, spec, top_k=1)


# ==========================================================================
# CLAIM 6 — invalid inputs fail closed
# ==========================================================================


def test_empty_query_sequence_is_refused_before_any_io(tmp_path: Path):
    spec = make_spec()
    calls: list[object] = []

    def embedder(texts):
        calls.append(list(texts))
        return np.zeros((0, 768), dtype=np.float32)

    with pytest.raises(ValueError, match="NO_QUERIES"):
        query_generation(tmp_path / "no-such-index", spec, [], embedder, top_k=3)
    assert calls == []


@pytest.mark.parametrize("top_k", [0, -1])
def test_documented_top_k_validation_precedes_scoring_and_embedding(tmp_path: Path, top_k: int):
    """RED (MINOR): ``top_k < 1`` is not validated by the production query path.

    ``_select_candidate_rows`` is reached first and raises a bare numpy
    ``kth(=N) out of bounds`` error, after the text embedder has already run.
    """
    index_root, spec, _generation, _path, _sha = _basic_index(tmp_path)
    calls: list[object] = []

    def embedder(texts):
        calls.append(list(texts))
        return np.stack([deterministic_vector(t) for t in texts]).astype(np.float32)

    with pytest.raises(ValueError) as excinfo:
        query_generation(index_root, spec, ["q"], embedder, top_k=top_k)

    assert "INVALID_TOP_K" in str(excinfo.value) and calls == [], (
        f"top_k={top_k} must fail closed with the documented INVALID_TOP_K before the text "
        f"embedder runs; observed error={str(excinfo.value)!r}, "
        f"embedder_calls={len(calls)}"
    )


def test_reference_exact_top_k_rejects_invalid_top_k():
    vectors = np.stack([deterministic_vector("row")]).astype(np.float32)
    meta = SampleMeta(
        row_id=0,
        source_sha256="a" * 64,
        source_path="/media/a.mp4",
        pts=0,
        timebase_num=1,
        timebase_den=1000,
        timestamp_human="00:00:00.000",
        thumbnail_path=None,
        active=True,
    )
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        exact_top_k(vectors, deterministic_vector("row"), {0: meta}, 0)
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        exact_top_k(vectors, deterministic_vector("row"), {0: meta}, -3)


def test_boolean_top_k_is_not_silently_accepted(tmp_path: Path):
    index_root, spec, _generation, _path, _sha = _basic_index(tmp_path)
    with pytest.raises((TypeError, ValueError)):
        query_generation(index_root, spec, ["q"], make_text_embedder(), top_k=True)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "INFO: an empty-string query text is embedded and searched (returns hits under the "
        "key '') instead of being refused"
    ),
)
def test_empty_string_query_text_is_refused(tmp_path: Path):
    index_root, spec, _generation, _path, _sha = _basic_index(tmp_path)
    with pytest.raises(ValueError):
        query_generation(index_root, spec, [""], make_text_embedder(), top_k=1)


def test_zero_timebase_denominator_fails_closed_in_persistence_and_ordering(tmp_path: Path):
    with pytest.raises(ValueError, match="ZERO_TIMEBASE_DENOMINATOR"):
        pts_instant(1, 1, 0)

    meta = SampleMeta(
        row_id=0,
        source_sha256="b" * 64,
        source_path="/media/b.mp4",
        pts=0,
        timebase_num=1,
        timebase_den=0,
        timestamp_human="00:00:00.000",
        thumbnail_path=None,
        active=True,
    )
    with pytest.raises(ValueError, match="ZERO_TIMEBASE_DENOMINATOR"):
        exact_top_k(
            np.stack([deterministic_vector("row")]).astype(np.float32),
            deterministic_vector("row"),
            {0: meta},
            1,
        )

    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    media = tmp_path / "media"
    sha = _materialize(media / "z.mp4", b"zero-timebase-source")
    _seed_source(
        generation, sha=sha, ptss=[0], vectors=_vectors("zero", 1), timebase_den=0
    )
    _locate(generation, media / "z.mp4", sha, "rev-zero")
    with pytest.raises(ValueError, match="ZERO_TIMEBASE_DENOMINATOR"):
        _query(index_root, spec, top_k=5)
