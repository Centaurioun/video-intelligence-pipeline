"""L2-R3 adversarial probes: post-commit manifest-mirror failure semantics.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_l2r3.py
Exit code 0 => every probe held; 1 => at least one probe FAILED.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from probe_common import (  # noqa: E402
    ROW_WIDTH,
    Probe,
    ShortWrite,
    counts,
    db_one,
    db_scalar,
    emit,
    expect_raises,
    fake_embedder,
    fake_media,
    fresh_generation,
    instrument_append,
    meta,
    mirror_rows,
    patch,
    persisted_samples,
    plain_source,
    unit_vectors,
    workspace,
)
from persistent_local_index import indexer, storage  # noqa: E402
from persistent_local_index.media import sha256_file  # noqa: E402


class MirrorWriteFailure(OSError):
    """Same TYPE family as a real mirror-device failure (OSError subclass)."""


def _seed(paths, n: int = 1, sha: str = "s" * 64):
    conn = storage.connect_db(paths)
    try:
        storage.append_source_segment(
            paths, conn, source_sha256=sha, source_metadata=meta(),
            samples=persisted_samples(n), normalized_vectors=unit_vectors(n, sha),
        )
    finally:
        conn.close()


class _FailFirstManifestWrite:
    """Patch storage.write_manifest so the Nth call raises; count all calls."""

    def __init__(self, exc: BaseException, *, nth: int = 1):
        self.exc = exc
        self.nth = nth
        self.calls: list[Path] = []

    def __call__(self, path, spec, committed_rows):
        self.calls.append(Path(path))
        if len(self.calls) == self.nth:
            raise self.exc
        return storage_write_manifest(path, spec, committed_rows)


storage_write_manifest = storage.write_manifest


# ---------------------------------------------------------------------------
# 7. post-commit mirror failure -> INDEXED + non-fatal detail
# ---------------------------------------------------------------------------


def probe_7_post_commit_mirror(root: Path) -> dict:
    p = Probe("7_post_commit_mirror_failure_is_non_fatal_INDEXED")
    with workspace("p7") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        before_counts = counts(paths)
        before_prefix = paths.vectors.read_bytes()

        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))
        with fake_media(2):
            with patch(storage, "write_manifest", fail):
                result = indexer.index_one_source(a, paths, spec, fake_embedder())

        p.check("injection_hit_mirror_refresh", fail.calls == [paths.manifest], str(fail.calls))
        p.check("disposition_INDEXED", result.disposition == "INDEXED", str(result))
        p.check(
            "detail_exact_shape",
            result.error == "MANIFEST_MIRROR_REFRESH_FAILED:MirrorWriteFailure:mirror device unavailable",
            repr(result.error),
        )
        rows, byte_count = counts(paths)
        p.check("authority_advanced", (rows, byte_count) == (3, 3 * ROW_WIDTH), f"{rows},{byte_count}")
        p.check("rows_are_searchable_range", (result.row_start, result.row_end) == (1, 3),
                f"{result.row_start},{result.row_end}")
        p.check("sample_rows_durable", db_scalar(paths, "SELECT COUNT(*) FROM samples") == 3,
                str(db_scalar(paths, "SELECT COUNT(*) FROM samples")))
        p.check("source_state_COMPLETE",
                db_scalar(paths, "SELECT state FROM source_objects WHERE source_sha256=?",
                          (db_scalar(paths, "SELECT source_sha256 FROM source_locations WHERE path=?", (str(a),)),)) == "COMPLETE")
        p.check("no_rollback_of_prior_bytes", paths.vectors.read_bytes()[:len(before_prefix)] == before_prefix)
        p.check("vector_size_matches_authority", paths.vectors.stat().st_size == 3 * ROW_WIDTH,
                str(paths.vectors.stat().st_size))
        p.check("mirror_stale_LOWER_never_ahead", mirror_rows(paths) == before_counts[0],
                f"mirror={mirror_rows(paths)} sqlite={rows}")
        p.check("mirror_never_ahead", mirror_rows(paths) <= rows)
        # the committed prefix is readable through the public reader
        conn = storage.connect_db(paths)
        try:
            array, close = storage.memmap_committed_prefix(paths, conn, ROW_WIDTH)
            p.check("reader_exposes_committed_rows", array.shape == (3, 768), str(array.shape))
            close()
        finally:
            conn.close()
        # no location-rollback: the corrected path DID reach the location upsert
        p.check("location_recorded", db_scalar(paths, "SELECT COUNT(*) FROM source_locations WHERE path=?", (str(a),)) == 1)
    return p.as_dict()


def probe_7b_post_commit_sqlite_typed_failure(root: Path) -> dict:
    """A post-commit mirror failure of a sqlite3.Error TYPE stays FAILED (carve-out)."""
    import sqlite3

    p = Probe("7b_post_commit_sqlite_typed_mirror_failure_stays_FAILED")
    with workspace("p7b") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(sqlite3.OperationalError("disk I/O error"))
        with fake_media(2):
            with patch(storage, "write_manifest", fail):
                result = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.note(f"outcome: {result.disposition} error={result.error!r}")
        p.check("sqlite_typed_post_commit_not_laundered", result.disposition == "FAILED", str(result))
        p.check("no_mirror_detail_on_sqlite_error", "MANIFEST_MIRROR_REFRESH_FAILED" not in (result.error or ""), result.error)
        rows, byte_count = counts(paths)
        p.check("authority_nevertheless_advanced", (rows, byte_count) == (3, 3 * ROW_WIDTH), f"{rows},{byte_count}")
    return p.as_dict()


# ---------------------------------------------------------------------------
# 8. PRE-commit failure of the same exception type stays FAILED
# ---------------------------------------------------------------------------


def probe_8_pre_commit_same_type_stays_failed(root: Path) -> dict:
    p = Probe("8_pre_commit_same_type_failure_stays_FAILED")
    with workspace("p8") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        b = plain_source(media, "b.mp4", b"source-b")
        before = counts(paths)

        # 8a -- OSError before any commit (media probe)
        def boom_probe(video):
            raise MirrorWriteFailure("pre-commit media failure")

        with patch(indexer, "probe_stream", boom_probe):
            r8a = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("8a_FAILED", r8a.disposition == "FAILED", str(r8a))
        p.check("8a_no_mirror_detail", "MANIFEST_MIRROR_REFRESH_FAILED" not in (r8a.error or ""), r8a.error)
        p.check("8a_row_range_none", r8a.row_start is None and r8a.row_end is None, str(r8a))

        # 8b -- OSError at the physical vector append open (same type as the mirror)
        real_open = Path.open

        def failing_open(self, *args, **kwargs):
            mode = str(args[0]) if args else str(kwargs.get("mode", ""))
            if Path(self) == paths.vectors and "a" in mode:
                raise MirrorWriteFailure("pre-commit vector open failure")
            return real_open(self, *args, **kwargs)

        Path.open = failing_open
        try:
            with fake_media(2):
                r8b = indexer.index_one_source(b, paths, spec, fake_embedder())
        finally:
            Path.open = real_open
        p.check("8b_FAILED", r8b.disposition == "FAILED", str(r8b))
        p.check("8b_same_type_text", "MirrorWriteFailure" in (r8b.error or ""), r8b.error)
        p.check("8b_no_mirror_detail", "MANIFEST_MIRROR_REFRESH_FAILED" not in (r8b.error or ""), r8b.error)
        p.check("8b_row_range_none", r8b.row_start is None and r8b.row_end is None, str(r8b))
        p.check("8b_authority_unadvanced", counts(paths) == before, str(counts(paths)))
        p.check("8b_source_not_complete",
                db_one(paths, "SELECT state FROM source_objects WHERE source_sha256=?",
                       (db_one(paths, "SELECT source_sha256 FROM source_locations WHERE path=?", (str(b),)),)) in (None, "IN_PROGRESS", "FAILED"))

        # 8c -- genuine SHORT WRITE (data-integrity failure), same post-commit handler
        c = plain_source(media, "c.mp4", b"source-c")
        with fake_media(2):
            with instrument_append(paths.vectors, lambda h: ShortWrite(h, ROW_WIDTH)):
                r8c = indexer.index_one_source(c, paths, spec, fake_embedder())
        p.check("8c_FAILED", r8c.disposition == "FAILED", str(r8c))
        p.check("8c_typed_short_write", "VECTOR_APPEND_SHORT_WRITE" in (r8c.error or ""), r8c.error)
        p.check("8c_no_mirror_detail", "MANIFEST_MIRROR_REFRESH_FAILED" not in (r8c.error or ""), r8c.error)
        p.check("8c_authority_unadvanced", counts(paths) == before, str(counts(paths)))
        p.check("8c_file_at_committed_boundary", paths.vectors.stat().st_size == before[1],
                f"{paths.vectors.stat().st_size} vs {before[1]}")
    return p.as_dict()


def probe_8d_gate_is_row_only(root: Path) -> dict:
    """FORGED-AUTHORITY attempt: can a row-only read-back certify uncommitted bytes?

    Constructs a store where ``source_objects`` is COMPLETE with a valid span and
    ``committed_row_count`` covers it, but ``committed_vector_bytes`` and the
    physical file do NOT.  Characterises (a) the upstream refusal, (b) the
    row-only property of the gate itself, and (c) the out-of-contract mutation
    that would be required to reach it.
    """
    p = Probe("8d_durable_gate_is_row_only_forged_authority")
    with workspace("p8d") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        a_sha = sha256_file(a)

        # (i) forge the store BEFORE the call: the COMPLETE-row early return wins,
        # so the mirror-downgrade path is never even entered.
        conn = storage.connect_db(paths)
        try:
            with conn:
                conn.execute(
                    "INSERT INTO source_objects (source_sha256, size_bytes, stream_index, codec,"
                    " width, height, timebase_num, timebase_den, state, row_start, row_end, active)"
                    " VALUES (?,?,?,?,?,?,?,?, 'COMPLETE', 1, 3, 1)",
                    (a_sha, 10, 0, "h264", 64, 48, 1, 90000),
                )
                conn.execute("UPDATE generation_state SET committed_row_count=3 WHERE singleton=1")
            with expect_raises(ValueError, "COMMITTED_ROWS_BYTES_DISAGREE") as box:
                storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
            p.check("upstream_reconcile_refuses_forged_state", box.get("type") == "ValueError", box.get("str"))
            gate = indexer._committed_row_range(conn, a_sha, 2)
            p.note(f"row-only gate on the forged state returned: {gate!r}")
            p.check("row_only_gate_certifies_forged_state", gate == (1, 3), repr(gate))
        finally:
            conn.close()
        with fake_media(2):
            with expect_raises(ValueError, "COMMITTED_ROWS_BYTES_DISAGREE") as box2:
                indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check(
            "forged_before_call_is_refused_loudly_NOT_laundered",
            box2.get("type") == "ValueError",
            f"{box2.get('type')}:{box2.get('str')} (mirror downgrade path never entered)",
        )

        # (ii) OUT-OF-CONTRACT: a foreign writer mutates the authoritative store
        # between the preflight read and the append (writer lock not honoured).
        # Fresh generation: part (i)'s forged COMPLETE row must not leak in.
        real_mark = indexer._mark_in_progress

        def forging_mark(conn, video, sha, stream):
            real_mark(conn, video, sha, stream)
            with conn:
                conn.execute(
                    "INSERT OR REPLACE INTO source_objects (source_sha256, size_bytes, stream_index,"
                    " codec, width, height, timebase_num, timebase_den, state, row_start, row_end, active)"
                    " VALUES (?,?,?,?,?,?,?,?, 'COMPLETE', 1, 3, 1)",
                    (sha, 10, 0, "h264", 64, 48, 1, 90000),
                )
                conn.execute("UPDATE generation_state SET committed_row_count=3 WHERE singleton=1")

        def skip_reconcile(*args, **kwargs):
            return (0, 0)

        def raising_append(*args, **kwargs):
            raise MirrorWriteFailure("post-commit-shaped failure")

        with workspace("p8d2") as tmp2:
            index_root2 = tmp2 / "index"
            spec2, paths2 = fresh_generation(index_root2)
            _seed(paths2, 1)
            a2 = plain_source(tmp2 / "media", "a.mp4", b"source-a")
            with fake_media(2):
                with patch(indexer, "reconcile_vector_tail", skip_reconcile), patch(
                    indexer, "_mark_in_progress", forging_mark
                ), patch(indexer, "append_source_segment", raising_append):
                    r = indexer.index_one_source(a2, paths2, spec2, fake_embedder())
            p.note(
                "OUT-OF-CONTRACT forged-state certification: disposition="
                f"{r.disposition} rows=({r.row_start},{r.row_end}) error={r.error!r} "
                f"committed={counts(paths2)} file={paths2.vectors.stat().st_size} "
                f"samples={db_one(paths2, 'SELECT COUNT(*) FROM samples')}"
            )
            p.check(
                "forged_mid_flight_certifies_INDEXED",
                r.disposition == "INDEXED",
                "documented gate property (row-only proof); requires an out-of-contract "
                "concurrent mutation of the authoritative store",
            )
        p.note(
            "REACHABILITY: not reachable through index_one_source in a conforming "
            "single-writer generation: (a) a COMPLETE source row at the preflight causes "
            "an early return and (b) reconcile_vector_tail runs at lines 175 and 221 and "
            "refuses a row/byte-inconsistent store before the gate is consulted."
        )
    return p.as_dict()


# ---------------------------------------------------------------------------
# 9. stale-lower mirror restart repair
# ---------------------------------------------------------------------------


def probe_9_stale_lower_mirror_repair(root: Path) -> dict:
    p = Probe("9_stale_lower_mirror_restart_repair")
    with workspace("p9") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))
        with fake_media(2):
            with patch(storage, "write_manifest", fail):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("mirror_stale_lower_after_defect", mirror_rows(paths) < r.row_end,
                f"mirror={mirror_rows(paths)} row_end={r.row_end}")

        # restart: reopen + reconcile as the next writer does
        reopened = storage.open_or_create_generation(index_root, spec)
        conn = storage.connect_db(reopened)
        try:
            repaired = storage.reconcile_vector_tail(reopened, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("restart_reconcile_rows", repaired[0] == r.row_end, str(repaired))
        p.check("mirror_repaired_up", mirror_rows(reopened) == r.row_end, str(mirror_rows(reopened)))
        p.check("counts_preserved", counts(reopened) == (r.row_end, r.row_end * ROW_WIDTH), str(counts(reopened)))
        p.check("no_reindex_needed", db_scalar(reopened, "SELECT COUNT(*) FROM samples") == r.row_end)

        # a second source indexes on the repaired generation
        b = plain_source(media, "b.mp4", b"source-b")
        with fake_media(2):
            r2 = indexer.index_one_source(b, reopened, spec, fake_embedder())
        p.check("later_source_indexes", r2.disposition == "INDEXED" and r2.error is None, str(r2))
        p.check("mirror_tracks_after_later_source", mirror_rows(reopened) == counts(reopened)[0],
                f"{mirror_rows(reopened)} vs {counts(reopened)}")

        # OBSERVABLE BEHAVIOUR CHANGE from L2-R3: the corrected invocation reaches the
        # post-append location upsert, so a resume of the SAME source now reports
        # SKIPPED_UNCHANGED instead of the pre-fix REUSED_DUPLICATE.
        with fake_media(2):
            r_resume = indexer.index_one_source(a, reopened, spec, fake_embedder())
        p.note(
            "resume of the mirror-defected source now reports"
            f" {r_resume.disposition} (pre-L2-R3 the aborted invocation skipped the"
            " location upsert and it reported REUSED_DUPLICATE)"
        )
        p.check(
            "resume_is_SKIPPED_UNCHANGED_not_REUSED_DUPLICATE",
            r_resume.disposition == "SKIPPED_UNCHANGED" and r_resume.error is None,
            str(r_resume),
        )
        p.check("resume_adds_no_rows", counts(reopened)[0] == r2.row_end, str(counts(reopened)))
    return p.as_dict()


def probe_9b_deleted_manifest_recovers(root: Path) -> dict:
    p = Probe("9b_deleted_manifest_reopens_and_reconciles")
    with workspace("p9b") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 2)
        before = counts(paths)
        prefix = paths.vectors.read_bytes()

        paths.manifest.unlink()
        # observable behaviour 1: a raw index_one_source refuses loudly (fail-closed)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        with expect_raises(ValueError, "MANIFEST_MISSING") as box:
            indexer.index_one_source(a, paths, spec, fake_embedder())
        p.note(f"raw index_one_source with a deleted manifest: {box.get('type')}:{box.get('str')}")

        # observable behaviour 2: the documented restart path recreates + reconciles
        reopened = storage.open_or_create_generation(index_root, spec)
        conn = storage.connect_db(reopened)
        try:
            repaired = storage.reconcile_vector_tail(reopened, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("reopened_generation_preserves_rows", repaired == before, f"{repaired} vs {before}")
        p.check("mirror_recreated_and_reconciled", mirror_rows(reopened) == repaired[0],
                f"mirror={mirror_rows(reopened)} rows={repaired[0]}")
        p.check("bytes_preserved", reopened.vectors.read_bytes() == prefix)
        p.check("no_row_loss", db_one(reopened, "SELECT COUNT(*) FROM samples") == repaired[0])
        with fake_media(1):
            r = indexer.index_one_source(a, reopened, spec, fake_embedder())
        p.check("later_writer_indexes_normally", r.disposition == "INDEXED", str(r))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 10. thumbnail-failure semantics unchanged
# ---------------------------------------------------------------------------


class ThumbPublicationFailure(RuntimeError):
    pass


def probe_10_thumbnail_semantics(root: Path) -> dict:
    p = Probe("10_thumbnail_failure_semantics_unchanged")
    with workspace("p10a") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")

        def boom(*args, **kwargs):
            raise ThumbPublicationFailure("thumbnail publication broken")

        with fake_media(2):
            with patch(indexer, "_publish_thumbnails", boom):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("10a_INDEXED", r.disposition == "INDEXED", str(r))
        p.check(
            "10a_detail_unchanged_shape",
            r.error == "THUMBNAIL_PUBLICATION_FAILED:ThumbPublicationFailure:thumbnail publication broken",
            repr(r.error),
        )
        p.check("10a_rows_durable", db_scalar(paths, "SELECT COUNT(*) FROM samples") == 3,
                str(db_scalar(paths, "SELECT COUNT(*) FROM samples")))

    # 10b -- mirror defect AND thumbnail defect together
    with workspace("p10b") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))

        def boom(*args, **kwargs):
            raise ThumbPublicationFailure("thumbnail publication broken")

        with fake_media(2):
            with patch(storage, "write_manifest", fail), patch(
                indexer, "_publish_thumbnails", boom
            ):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("10b_INDEXED", r.disposition == "INDEXED", str(r))
        p.check(
            "10b_both_details_joined",
            r.error
            == "MANIFEST_MIRROR_REFRESH_FAILED:MirrorWriteFailure:mirror device unavailable"
            "; THUMBNAIL_PUBLICATION_FAILED:ThumbPublicationFailure:thumbnail publication broken",
            repr(r.error),
        )
        p.check("10b_rows_durable", db_scalar(paths, "SELECT COUNT(*) FROM samples") == 3,
                str(db_scalar(paths, "SELECT COUNT(*) FROM samples")))
        p.check("10b_counts_advanced", counts(paths) == (3, 3 * ROW_WIDTH), str(counts(paths)))

    # 10c -- pre-commit thumbnail failure (staging) is still FAILED
    with workspace("p10c") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        before = counts(paths)
        with fake_media(2, thumbnail_error=ThumbPublicationFailure("staging thumbnail broken")):
            r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("10c_pre_commit_thumbnail_FAILED", r.disposition == "FAILED", str(r))
        p.check("10c_no_thumb_detail_on_failed", "THUMBNAIL_PUBLICATION_FAILED" not in (r.error or ""), r.error)
        p.check("10c_authority_unadvanced", counts(paths) == before, str(counts(paths)))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 11. a mirror failure must not hide a subsequent genuine integrity failure
# ---------------------------------------------------------------------------


def probe_11_mirror_does_not_mask(root: Path) -> dict:
    p = Probe("11_mirror_failure_does_not_hide_later_integrity_failure")

    # 11a -- same invocation: A mirror failure (INDEXED), B genuine short write (FAILED)
    with workspace("p11a") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        plain_source(media, "a.mp4", b"source-a")
        plain_source(media, "b.mp4", b"source-b")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))
        # arm the SHORT WRITE for the SECOND physical append only (source B), so
        # source A's own append commits normally
        armed = {"n": 0}

        def short_second(handle):
            armed["n"] += 1
            if armed["n"] == 2:
                return ShortWrite(handle, ROW_WIDTH)
            return handle

        with fake_media(2):
            with patch(storage, "write_manifest", fail), instrument_append(
                paths.vectors, short_second
            ):
                summary = indexer.index_inputs(media, index_root, spec, fake_embedder())
        p.check("11a_short_write_armed_on_second_append", armed["n"] == 2, str(armed))
        p.check("11a_two_results", len(summary.results) == 2, str([r.disposition for r in summary.results]))
        a_res, b_res = summary.results
        p.check("11a_A_indexed_with_mirror_detail",
                a_res.disposition == "INDEXED" and (a_res.error or "").startswith("MANIFEST_MIRROR_REFRESH_FAILED"),
                str(a_res))
        p.check("11a_B_failed_short_write",
                b_res.disposition == "FAILED" and "VECTOR_APPEND_SHORT_WRITE" in (b_res.error or ""),
                str(b_res))
        p.check("11a_B_not_laundered", "MANIFEST_MIRROR_REFRESH_FAILED" not in (b_res.error or ""), b_res.error)
        p.check("11a_accounting", (summary.indexed, summary.failed) == (1, 1), f"{summary.indexed},{summary.failed}")
        rows, byte_count = counts(paths)
        p.check("11a_only_A_committed", (rows, byte_count) == (3, 3 * ROW_WIDTH), f"{rows},{byte_count}")
        p.check("11a_file_at_committed_boundary", paths.vectors.stat().st_size == 3 * ROW_WIDTH,
                str(paths.vectors.stat().st_size))

    # 11b -- mirror failure + a post-append integrity failure: failure owns the report
    with workspace("p11b") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))

        def broken_supersede(conn, sha):
            import sqlite3

            raise sqlite3.IntegrityError("SUPERSEDE_INTEGRITY_BROKEN")

        with fake_media(2):
            with patch(storage, "write_manifest", fail), patch(
                indexer, "_supersede_unreferenced_objects", broken_supersede
            ):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("11b_FAILED", r.disposition == "FAILED", str(r))
        p.check("11b_integrity_owns_report", "SUPERSEDE_INTEGRITY_BROKEN" in (r.error or ""), r.error)
        p.check("11b_mirror_detail_not_substituted", "MANIFEST_MIRROR_REFRESH_FAILED" not in (r.error or ""), r.error)
        rows, byte_count = counts(paths)
        p.check("11b_rows_still_durable", (rows, byte_count) == (3, 3 * ROW_WIDTH), f"{rows},{byte_count}")

    # 11c -- mirror failure + a LATER row/byte disagreement: next writer refuses loudly
    with workspace("p11c") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))
        with fake_media(2):
            with patch(storage, "write_manifest", fail):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("11c_first_indexed", r.disposition == "INDEXED", str(r))
        conn = storage.connect_db(paths)
        try:
            with conn:
                conn.execute("UPDATE generation_state SET committed_row_count=0 WHERE singleton=1")
        finally:
            conn.close()
        with expect_raises(ValueError, "COMMITTED_ROWS_BYTES_DISAGREE") as box:
            indexer.index_inputs(a, index_root, spec, fake_embedder())
        p.check("11c_loud_refusal", box.get("type") == "ValueError", box.get("str"))

    # 11d -- mirror failure + a subsequent SHORT VECTOR FILE: loud refusal, not silence
    with workspace("p11d") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 1)
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        fail = _FailFirstManifestWrite(MirrorWriteFailure("mirror device unavailable"))
        with fake_media(2):
            with patch(storage, "write_manifest", fail):
                r = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("11d_first_indexed", r.disposition == "INDEXED", str(r))
        with paths.vectors.open("r+b") as fh:
            fh.truncate(ROW_WIDTH // 2)
            fh.flush()
        with expect_raises(ValueError, "VECTOR_FILE_SHORTER_THAN_COMMITTED") as box:
            indexer.index_inputs(a, index_root, spec, fake_embedder())
        p.check("11d_loud_refusal", box.get("type") == "ValueError", box.get("str"))
    return p.as_dict()


ALL = (
    probe_7_post_commit_mirror,
    probe_7b_post_commit_sqlite_typed_failure,
    probe_8_pre_commit_same_type_stays_failed,
    probe_8d_gate_is_row_only,
    probe_9_stale_lower_mirror_repair,
    probe_9b_deleted_manifest_recovers,
    probe_10_thumbnail_semantics,
    probe_11_mirror_does_not_mask,
)


def main(argv: list[str]) -> int:
    want = set(argv[1:])
    results = []
    for fn in ALL:
        if want and not any(w in fn.__name__ for w in want):
            continue
        try:
            results.append(fn(Path(".")))
        except BaseException as exc:  # noqa: BLE001
            import traceback

            results.append(
                {
                    "probe": fn.__name__,
                    "verdict": "FAILED",
                    "failures": [f"HARNESS_ERROR {type(exc).__name__}: {exc}"],
                    "traceback": traceback.format_exc(),
                }
            )
    return emit(results)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
