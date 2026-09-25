"""L2-R2 adversarial probes: short / partial / over / sparse vector append.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_l2r2.py
Exit code 0 => every probe held; 1 => at least one probe FAILED.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_common import (  # noqa: E402
    ROW_WIDTH,
    ConcurrentTruncate,
    ConcurrentTruncateRealProcess,
    OverWrite,
    Probe,
    ShortWrite,
    ShortWriteRaise,
    ZeroFill,
    counts,
    db_scalar,
    emit,
    expect_raises,
    fake_embedder,
    fake_media,
    fresh_generation,
    instrument_append,
    meta,
    mirror_rows,
    persisted_samples,
    plain_source,
    unit_vectors,
    workspace,
)
from persistent_local_index import indexer, storage  # noqa: E402


def _seed(paths, n: int, sha: str = "a" * 64):
    conn = storage.connect_db(paths)
    try:
        return storage.append_source_segment(
            paths, conn, source_sha256=sha, source_metadata=meta(),
            samples=persisted_samples(n), normalized_vectors=unit_vectors(n, sha),
        )
    finally:
        conn.close()


def _append(paths, n: int, sha: str, seed: str):
    conn = storage.connect_db(paths)
    try:
        return storage.append_source_segment(
            paths, conn, source_sha256=sha, source_metadata=meta(),
            samples=persisted_samples(n), normalized_vectors=unit_vectors(n, seed),
        )
    finally:
        conn.close()


def _samples_rows(paths, sha: str) -> int:
    return db_scalar(paths, "SELECT COUNT(*) FROM samples WHERE source_sha256=?", (sha,))


# ---------------------------------------------------------------------------
# 1. SHORT PHYSICAL WRITE, no exception
# ---------------------------------------------------------------------------


def probe_1_short_write(root: Path) -> dict:
    p = Probe("1_short_physical_write_no_exception")
    with workspace("p1") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)  # 2 committed rows
        prior_counts = counts(paths)
        prior_size = paths.vectors.stat().st_size
        prefix = paths.vectors.read_bytes()
        assert prior_counts == (2, 2 * ROW_WIDTH)

        # intended 3 rows, only 1.5 rows reach the disk, write() still claims success
        with instrument_append(paths.vectors, lambda h: ShortWrite(h, ROW_WIDTH + ROW_WIDTH // 2)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE") as box:
                _append(paths, 3, "b" * 64, "b")
        p.check("typed_refusal", box.get("type") == "ValueError", box.get("str"))
        p.check(
            "token_shape",
            f"achieved={prior_size + ROW_WIDTH + ROW_WIDTH // 2}:"
            f"expected={prior_size + 3 * ROW_WIDTH}:committed={prior_size}" == _tail(box.get("str", "")),
            box.get("str"),
        )
        p.check("authority_rows_unchanged", counts(paths)[0] == prior_counts[0], str(counts(paths)))
        p.check("authority_bytes_unchanged", counts(paths)[1] == prior_counts[1], str(counts(paths)))
        p.check("file_exactly_at_committed_boundary", paths.vectors.stat().st_size == prior_size,
                f"{paths.vectors.stat().st_size} vs {prior_size}")
        p.check("committed_prefix_bytes_identical", paths.vectors.read_bytes() == prefix)
        p.check("no_provenance_row", db_scalar(paths, "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("b" * 64,)) == 0)
        p.check("no_sample_rows", _samples_rows(paths, "b" * 64) == 0)
        p.check("prior_samples_intact", _samples_rows(paths, "a" * 64) == 2)
        p.check("source_a_still_complete", db_scalar(paths, "SELECT state FROM source_objects WHERE source_sha256=?", ("a" * 64,)) == "COMPLETE")

        # even shorter: 1 byte
        with instrument_append(paths.vectors, lambda h: ShortWrite(h, 1)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE"):
                _append(paths, 2, "c" * 64, "c")
        p.check("1byte_short_still_refused", counts(paths) == prior_counts, str(counts(paths)))
        p.check("1byte_short_restored", paths.vectors.stat().st_size == prior_size, str(paths.vectors.stat().st_size))

        # zero bytes persisted, full length reported
        with instrument_append(paths.vectors, lambda h: ShortWrite(h, 0)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE"):
                _append(paths, 2, "d" * 64, "d")
        p.check("zerobyte_short_still_refused", counts(paths) == prior_counts, str(counts(paths)))
        p.check("zerobyte_short_restored", paths.vectors.stat().st_size == prior_size, str(paths.vectors.stat().st_size))
    return p.as_dict()


def _tail(text: str) -> str:
    # last three colon-delimited fields of the typed refusal
    parts = text.split(":")
    return ":".join(parts[-3:]) if len(parts) >= 3 else text


# ---------------------------------------------------------------------------
# 2. PARTIAL WRITE THEN EXCEPTION
# ---------------------------------------------------------------------------


def probe_2_partial_then_exception(root: Path) -> dict:
    p = Probe("2_partial_write_then_exception")
    with workspace("p2") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)
        prior_counts = counts(paths)
        prior_size = paths.vectors.stat().st_size
        prefix = paths.vectors.read_bytes()

        # (a) exception raised from write() after a persisted+fsynced prefix
        with instrument_append(paths.vectors, lambda h: ShortWriteRaise(h, ROW_WIDTH)):
            with expect_raises(OSError, "PROBE_PARTIAL_WRITE_THEN_EXCEPTION") as box:
                _append(paths, 3, "b" * 64, "b")
        p.check("write_side_exception_propagates", box.get("type") == "OSError", box.get("str"))
        p.check("write_side_counts_unchanged", counts(paths) == prior_counts, str(counts(paths)))
        p.check("write_side_file_restored", paths.vectors.stat().st_size == prior_size,
                f"{paths.vectors.stat().st_size} vs {prior_size}")
        p.check("write_side_prefix_identical", paths.vectors.read_bytes() == prefix)

        # (b) exception raised from __exit__ after a persisted+fsynced prefix
        with instrument_append(paths.vectors, lambda h: ShortWriteRaise(h, ROW_WIDTH // 2, raise_from_exit=True)):
            with expect_raises(OSError, "PROBE_PARTIAL_WRITE_ON_EXIT") as box2:
                _append(paths, 2, "c" * 64, "c")
        p.check("exit_side_exception_propagates", box2.get("type") == "OSError", box2.get("str"))
        p.check("exit_side_counts_unchanged", counts(paths) == prior_counts, str(counts(paths)))
        p.check("exit_side_file_restored", paths.vectors.stat().st_size == prior_size,
                f"{paths.vectors.stat().st_size} vs {prior_size}")
        p.check("exit_side_prefix_identical", paths.vectors.read_bytes() == prefix)
        p.check("no_failed_source_provenance", _samples_rows(paths, "b" * 64) == 0 and _samples_rows(paths, "c" * 64) == 0)
    return p.as_dict()


# ---------------------------------------------------------------------------
# 3. CORRECT FULL WRITE -- positive control
# ---------------------------------------------------------------------------


def probe_3_full_write_positive_control(root: Path) -> dict:
    p = Probe("3_correct_full_write_still_commits")
    with workspace("p3") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        start, end = _seed(paths, 2, "a" * 64)
        p.check("first_append_range", (start, end) == (0, 2), f"{start},{end}")
        p.check("first_append_counts", counts(paths) == (2, 2 * ROW_WIDTH), str(counts(paths)))

        # through a full-writing proxy: the guard must not over-trigger
        with instrument_append(paths.vectors, lambda h: ShortWrite(h, 10 ** 9)):
            start2, end2 = _append(paths, 3, "b" * 64, "b")
        p.check("proxied_append_range", (start2, end2) == (2, 5), f"{start2},{end2}")
        p.check("proxied_counts", counts(paths) == (5, 5 * ROW_WIDTH), str(counts(paths)))
        p.check("proxied_file_size", paths.vectors.stat().st_size == 5 * ROW_WIDTH)
        p.check("proxied_state_complete", db_scalar(paths, "SELECT state FROM source_objects WHERE source_sha256=?", ("b" * 64,)) == "COMPLETE")
        p.check("mirror_tracks_sqlite", mirror_rows(paths) == 5, str(mirror_rows(paths)))

        decoded = np.frombuffer(paths.vectors.read_bytes(), dtype="<f4").reshape(5, 768)
        expected = np.concatenate([unit_vectors(2, "a" * 64), unit_vectors(3, "b")])
        p.check("disk_bytes_are_the_real_payload", bool(np.array_equal(decoded, expected)))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 4. DB FAILURE AFTER A FULL PHYSICAL APPEND
# ---------------------------------------------------------------------------


def probe_4_db_failure_after_full_append(root: Path) -> dict:
    p = Probe("4_db_failure_after_full_physical_append")
    with workspace("p4") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)
        prior_counts = counts(paths)
        prior_size = paths.vectors.stat().st_size
        prefix = paths.vectors.read_bytes()

        # a REAL sqlite3 failure (unbindable parameter) raised inside the
        # transaction, AFTER the payload was written+fsynced in full
        bad = meta()
        bad["duration_seconds"] = object()
        conn = storage.connect_db(paths)
        try:
            with expect_raises(sqlite3.Error) as box:
                storage.append_source_segment(
                    paths, conn, source_sha256="b" * 64, source_metadata=bad,
                    samples=persisted_samples(3), normalized_vectors=unit_vectors(3, "b"),
                )
        finally:
            conn.close()
        p.check(
            "db_failure_is_sqlite3_error",
            isinstance(box.get("exc"), sqlite3.Error),
            f"{box.get('type')}: {box.get('str')}",
        )
        p.check("authority_unadvanced", counts(paths) == prior_counts, str(counts(paths)))
        p.check("no_provenance_row", db_scalar(paths, "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("b" * 64,)) == 0)
        excess = paths.vectors.stat().st_size
        p.check("excess_tail_REMAINS", excess == prior_size + 3 * ROW_WIDTH,
                f"{excess} vs {prior_size + 3 * ROW_WIDTH}")

        # the next writer repairs it with reconcile_vector_tail
        conn = storage.connect_db(paths)
        try:
            repaired = storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("reconcile_returns_committed", repaired == prior_counts, str(repaired))
        p.check("tail_truncated", paths.vectors.stat().st_size == prior_size, str(paths.vectors.stat().st_size))
        p.check("committed_rows_preserved", paths.vectors.read_bytes() == prefix)
        p.check("committed_sample_rows_preserved", _samples_rows(paths, "a" * 64) == 2)
        p.check("mirror_repaired", mirror_rows(paths) == prior_counts[0], str(mirror_rows(paths)))

        # and a later append still lands contiguously
        start, end = _append(paths, 1, "c" * 64, "c")
        p.check("later_append_contiguous", (start, end) == (prior_counts[0], prior_counts[0] + 1), f"{start},{end}")
        p.check("later_append_counts", counts(paths) == (3, 3 * ROW_WIDTH), str(counts(paths)))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 5. REOPENING AFTER A REFUSED SHORT APPEND
# ---------------------------------------------------------------------------


def probe_5_reopen_after_refusal(root: Path) -> dict:
    p = Probe("5_reopen_and_reconcile_after_refused_short_append")
    with workspace("p5") as tmp:
        index_root = tmp / "index"
        spec, paths = fresh_generation(index_root)
        _seed(paths, 2, "a" * 64)
        prior_counts = counts(paths)
        prefix = paths.vectors.read_bytes()

        with instrument_append(paths.vectors, lambda h: ShortWrite(h, ROW_WIDTH + 7)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE"):
                _append(paths, 2, "b" * 64, "b")

        # the generation reopens (same identity, no rewrite)
        reopened = storage.open_or_create_generation(index_root, spec)
        conn = storage.connect_db(reopened)
        try:
            result = storage.reconcile_vector_tail(reopened, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("reopen_reconcile_ok", result == prior_counts, str(result))
        p.check("reopen_bytes_intact", reopened.vectors.read_bytes() == prefix)

        # a later writer indexes normally
        start, end = _append(reopened, 3, "c" * 64, "c")
        p.check("later_writer_contiguous", (start, end) == (2, 5), f"{start},{end}")
        p.check("later_writer_counts", counts(reopened) == (5, 5 * ROW_WIDTH), str(counts(reopened)))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 6. DEFEAT ATTEMPTS
# ---------------------------------------------------------------------------


def probe_6_defeat_attempts(root: Path) -> dict:
    p = Probe("6_attempts_to_defeat_the_guard")

    # 6a -- report full length, persist less (a write() return-value liar)
    with workspace("p6a") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 1, "a" * 64)
        prior = counts(paths)
        with instrument_append(paths.vectors, lambda h: ShortWrite(h, ROW_WIDTH // 4)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE") as box:
                _append(paths, 2, "b" * 64, "b")
        p.check("6a_lying_return_value_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6a_authority_unadvanced", counts(paths) == prior, str(counts(paths)))
        p.check("6a_file_restored", paths.vectors.stat().st_size == ROW_WIDTH, str(paths.vectors.stat().st_size))

    # 6b -- persist MORE than intended
    with workspace("p6b") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 1, "a" * 64)
        prior = counts(paths)
        with instrument_append(paths.vectors, lambda h: OverWrite(h, 8192)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE") as box:
                _append(paths, 2, "b" * 64, "b")
        p.check("6b_overwrite_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6b_authority_unadvanced", counts(paths) == prior, str(counts(paths)))
        p.check("6b_file_restored_to_boundary", paths.vectors.stat().st_size == ROW_WIDTH,
                f"{paths.vectors.stat().st_size} vs {ROW_WIDTH}")
        p.check("6b_no_provenance", db_scalar(paths, "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("b" * 64,)) == 0)

    # 6c -- sparse / same-size-but-wrong-content is covered by its own probe
    p.note("6c (sparse/same-size) is reported separately as probe_6c_sparse_same_size")

    # 6i -- a REAL second process truncates between the write and the stat
    with workspace("p6i") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)
        prior = counts(paths)
        children_ref: list = []

        def factory(h):
            inst = ConcurrentTruncateRealProcess(h, ROW_WIDTH)
            children_ref.append(inst)
            return inst

        with instrument_append(paths.vectors, factory):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE") as box:
                _append(paths, 2, "b" * 64, "b")
        children = children_ref[0].children if children_ref else []
        p.check("6i_real_child_process_ran", children == [0], str(children))
        p.check("6i_cross_process_truncation_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6i_authority_unadvanced", counts(paths) == prior, str(counts(paths)))
        p.check("6i_not_zero_extended", paths.vectors.stat().st_size == ROW_WIDTH,
                f"{paths.vectors.stat().st_size} (a concurrent truncator, not the product, removed the bytes)")
        conn = storage.connect_db(paths)
        try:
            with expect_raises(ValueError, "VECTOR_FILE_SHORTER_THAN_COMMITTED"):
                storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("6i_next_writer_fails_closed_loudly", True, "no silent authority advance")

    # 6j -- doubled failure: the restore helper's own stat can mask the original
    with workspace("p6j") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        p.check("6j_fresh_committed_zero", counts(paths) == (0, 0), str(counts(paths)))
        paths.vectors.unlink()  # so the restore helper's stat() also fails
        real_open = Path.open

        def only_permission_open(self, *args, **kwargs):
            mode = str(args[0]) if args else str(kwargs.get("mode", ""))
            if Path(self) == paths.vectors and "a" in mode:
                raise PermissionError("PROBE_EACCES_ON_VECTOR_APPEND")
            return real_open(self, *args, **kwargs)

        Path.open = only_permission_open
        try:
            with expect_raises(BaseException) as box:
                _append(paths, 1, "b" * 64, "b")
        finally:
            Path.open = real_open
        p.note(
            f"6j original PermissionError replaced by {box.get('type')}: {box.get('str')}"
        )
        p.check(
            "6j_error_type_masking_observed",
            box.get("type") == "FileNotFoundError",
            "the restore helper's stat() masks the original PermissionError when the "
            "vectors file is absent and committed bytes are zero",
        )
        p.check("6j_no_authority_change", counts(paths) == (0, 0), str(counts(paths)))

    # 6d -- concurrent truncation between the write and the product stat
    with workspace("p6d") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)
        prior = counts(paths)
        with instrument_append(paths.vectors, lambda h: ConcurrentTruncate(h, ROW_WIDTH // 2)):
            with expect_raises(ValueError, "VECTOR_APPEND_SHORT_WRITE") as box:
                _append(paths, 2, "b" * 64, "b")
        p.check("6d_concurrent_truncate_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6d_authority_unadvanced", counts(paths) == prior, str(counts(paths)))
        p.check("6d_shortage_not_zero_extended", paths.vectors.stat().st_size == ROW_WIDTH // 2,
                f"{paths.vectors.stat().st_size} (must NOT be extended back to {ROW_WIDTH})")
        conn = storage.connect_db(paths)
        try:
            with expect_raises(ValueError, "VECTOR_FILE_SHORTER_THAN_COMMITTED"):
                storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("6d_next_writer_fails_closed_loudly", True, "reconcile refused the shortage")

    # 6e -- vector file missing entirely, (i) committed>0 and (ii) committed==0
    with workspace("p6e") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 2, "a" * 64)
        prior = counts(paths)
        paths.vectors.unlink()
        with expect_raises(ValueError, "VECTOR_FILE_SHORTER_THAN_COMMITTED") as box:
            _append(paths, 1, "b" * 64, "b")
        p.check("6e_missing_file_committed_gt0_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6e_missing_file_not_fabricated", not paths.vectors.exists(), "the file must stay absent (no zero-extension)")
        p.check("6e_authority_unadvanced", counts(paths) == prior, str(counts(paths)))

    with workspace("p6e2") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        p.check("6e2_fresh_generation_starts_empty", counts(paths) == (0, 0), str(counts(paths)))
        paths.vectors.unlink()
        start, end = _append(paths, 2, "b" * 64, "b")
        p.check("6e2_missing_file_committed0_succeeds", (start, end) == (0, 2), f"{start},{end}")
        p.check("6e2_file_created_exact", paths.vectors.stat().st_size == 2 * ROW_WIDTH,
                str(paths.vectors.stat().st_size))

    # 6f -- file ALREADY shorter than committed before the append
    with workspace("p6f") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 3, "a" * 64)
        prior = counts(paths)
        with paths.vectors.open("r+b") as fh:
            fh.truncate(prior[1] - 100)
            fh.flush()
        short = paths.vectors.stat().st_size
        with expect_raises(ValueError, "VECTOR_FILE_SHORTER_THAN_COMMITTED") as box:
            _append(paths, 2, "b" * 64, "b")
        p.check("6f_pre_short_refused", box.get("type") == "ValueError", box.get("str"))
        p.check("6f_pre_short_not_extended", paths.vectors.stat().st_size == short,
                f"{paths.vectors.stat().st_size} vs {short}")
        p.check("6f_authority_unadvanced", counts(paths) == prior, str(counts(paths)))

    # 6g -- zero-length payload
    with workspace("p6g") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        conn = storage.connect_db(paths)
        try:
            with expect_raises(ValueError, "NO_SAMPLES") as box:
                storage.append_source_segment(
                    paths, conn, source_sha256="z" * 64, source_metadata=meta(),
                    samples=[], normalized_vectors=np.zeros((0, 768), dtype=np.float32),
                )
            p.check("6g_empty_samples_refused", box.get("type") == "ValueError", box.get("str"))
            with expect_raises(ValueError, "VECTOR_SHAPE") as box2:
                storage.append_source_segment(
                    paths, conn, source_sha256="z" * 64, source_metadata=meta(),
                    samples=persisted_samples(1),
                    normalized_vectors=np.zeros((0, 768), dtype=np.float32),
                )
            p.check("6g_zero_row_payload_refused", box2.get("type") == "ValueError", box2.get("str"))
        finally:
            conn.close()
        p.check("6g_no_commit_on_zero_payload", counts(paths) == (0, 0), str(counts(paths)))

    # 6h -- payload whose byte length is not a whole row width
    with workspace("p6h") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        conn = storage.connect_db(paths)
        try:
            with expect_raises(ValueError, "VECTOR_SHAPE") as b1:
                storage.append_source_segment(
                    paths, conn, source_sha256="z" * 64, source_metadata=meta(),
                    samples=persisted_samples(2), normalized_vectors=unit_vectors(1, "z"),
                )
            p.check("6h_row_count_mismatch_refused", b1.get("type") == "ValueError", b1.get("str"))
            with expect_raises(ValueError, "VECTOR_SHAPE") as b2:
                storage.append_source_segment(
                    paths, conn, source_sha256="z" * 64, source_metadata=meta(),
                    samples=persisted_samples(2),
                    normalized_vectors=np.zeros((2, 769), dtype=np.float32),
                )
            p.check("6h_ragged_width_refused", b2.get("type") == "ValueError", b2.get("str"))
            with expect_raises(ValueError, "VECTOR_DTYPE") as b3:
                storage.append_source_segment(
                    paths, conn, source_sha256="z" * 64, source_metadata=meta(),
                    samples=persisted_samples(2),
                    normalized_vectors=np.zeros((2, 768), dtype=np.float64),
                )
            p.check("6h_non_float32_refused", b3.get("type") == "ValueError", b3.get("str"))
        finally:
            conn.close()
        p.check("6h_no_partial_row_can_reach_disk", counts(paths) == (0, 0), str(counts(paths)))
    return p.as_dict()


# ---------------------------------------------------------------------------
# 6c. SPARSE / SAME-SIZE-BUT-WRONG-CONTENT
# ---------------------------------------------------------------------------


def probe_6c_sparse_same_size(root: Path) -> dict:
    """Does the measured-size guard catch a sparse file of the INTENDED size?

    Injection: the layer below ``Path.open('ab')`` persists exactly the intended
    number of bytes but they are file-extension zeros (``truncate`` -> sparse /
    seek-past-end equivalent).  ``stat`` therefore reports the intended size and
    the size-only guard cannot distinguish it from a real full write.
    """
    p = Probe("6c_sparse_same_size_write_defeats_size_only_guard")
    with workspace("p6c") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        _seed(paths, 1, "a" * 64)
        intended = 3 * ROW_WIDTH  # 1 committed + 2 intended rows
        with instrument_append(paths.vectors, lambda h: ZeroFill(h, intended)):
            start, end = _append(paths, 2, "b" * 64, "b")
        committed = counts(paths)
        size = paths.vectors.stat().st_size
        raw = paths.vectors.read_bytes()
        tail = np.frombuffer(raw[ROW_WIDTH:], dtype="<f4").reshape(2, 768)
        norms = np.linalg.norm(tail, axis=1)
        p.note(
            f"outcome: COMMITTED range=({start},{end}) committed={committed} "
            f"file_size={size} intended={intended}"
        )
        p.note(f"committed tail row norms: {norms.tolist()}; all-zero={bool(np.all(tail == 0))}")
        p.check("authority_advanced_to_the_right_SIZE", committed == (3, intended), str(committed))
        p.check("file_size_equals_intended", size == intended, f"{size} vs {intended}")
        p.check("committed_content_is_zeros", bool(np.all(tail == 0)), "the guard verified length only")
        p.check(
            "source_reported_success",
            True,
            f"append returned row range ({start},{end}) with no refusal",
        )
        # the product reader exposes the garbage, and reconcile does not repair it
        conn = storage.connect_db(paths)
        try:
            array, close = storage.memmap_committed_prefix(paths, conn, ROW_WIDTH)
            exposed = bool(np.all(np.asarray(array[1:]) == 0))
            close()
            repaired = storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("reader_exposes_zero_rows", exposed)
        p.check("reconcile_does_not_repair", repaired == committed and paths.vectors.stat().st_size == intended,
                f"reconcile={repaired} size={paths.vectors.stat().st_size}")
        p.forced_verdict = "DEFECT"
        p.note(
            "REACHABILITY: the product writes only through Path.open('ab') (O_APPEND), "
            "which cannot create a right-sized hole; no product path truncates upward. "
            "Requires a faulty/hostile layer below the buffered file object (e.g. a "
            "device/firmware that acknowledges a full write with zero-filled pages, or "
            "a post-power-loss remount of an unflushed region).  Out of the declared "
            "envelope (no power-loss durability is claimed by this module)."
        )
    return p.as_dict()


# ---------------------------------------------------------------------------
# 4b. DB failure after a full append, END-TO-END through the indexer
# ---------------------------------------------------------------------------


def probe_4b_db_failure_through_indexer(root: Path) -> dict:
    p = Probe("4b_db_failure_after_full_append_end_to_end")
    with workspace("p4b") as tmp:
        spec, paths = fresh_generation(tmp / "index")
        media = tmp / "media"
        a = plain_source(media, "a.mp4", b"source-a")
        b = plain_source(media, "b.mp4", b"source-b")

        with fake_media(2):
            first = indexer.index_one_source(a, paths, spec, fake_embedder())
        p.check("seed_indexed", first.disposition == "INDEXED", str(first))
        prior = counts(paths)
        prefix = paths.vectors.read_bytes()

        # full physical write happens, then a genuine sqlite3 failure in the tx.
        # ``_source_metadata`` is called once by ``_mark_in_progress`` and once as
        # the append argument, so poison only the second call: the physical
        # append is then already written+fsynced when the tx fails.
        call_log: list[int] = []

        def poisoned_meta(video, stream):
            call_log.append(1)
            m = meta()
            if len(call_log) >= 2:
                m["duration_seconds"] = object()
            return m

        with fake_media(3):
            from probe_common import patch

            with patch(indexer, "_source_metadata", poisoned_meta):
                result = indexer.index_one_source(b, paths, spec, fake_embedder())
        p.check("metadata_poison_hit_append_only", len(call_log) >= 2, f"calls={len(call_log)}")
        p.check("sqlite_failure_reported_FAILED", result.disposition == "FAILED", str(result))
        p.check(
            "sqlite_failure_NOT_laundered_as_mirror",
            "MANIFEST_MIRROR_REFRESH_FAILED" not in (result.error or ""),
            result.error,
        )
        p.check("authority_unadvanced", counts(paths) == prior, str(counts(paths)))
        p.check("excess_tail_remains", paths.vectors.stat().st_size == prior[1] + 3 * ROW_WIDTH,
                f"{paths.vectors.stat().st_size}")
        conn = storage.connect_db(paths)
        try:
            repaired = storage.reconcile_vector_tail(paths, conn, ROW_WIDTH)
        finally:
            conn.close()
        p.check("next_writer_reconciles", repaired == prior, str(repaired))
        p.check("committed_prefix_preserved", paths.vectors.read_bytes() == prefix)

        with fake_media(3):
            second = indexer.index_one_source(b, paths, spec, fake_embedder())
        p.check("later_writer_indexes_normally", second.disposition == "INDEXED", str(second))
        p.check("counts_advanced_correctly", counts(paths) == (prior[0] + 3, (prior[0] + 3) * ROW_WIDTH),
                str(counts(paths)))
        p.check("no_duplicate_rows", db_scalar(paths, "SELECT COUNT(*) FROM samples") == prior[0] + 3,
                str(db_scalar(paths, "SELECT COUNT(*) FROM samples")))
    return p.as_dict()


ALL = (
    probe_1_short_write,
    probe_2_partial_then_exception,
    probe_3_full_write_positive_control,
    probe_4_db_failure_after_full_append,
    probe_4b_db_failure_through_indexer,
    probe_5_reopen_after_refusal,
    probe_6_defeat_attempts,
    probe_6c_sparse_same_size,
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
