"""Task-6 fault injection and recovery tests (test-only fault model).

Blueprint: ``.orchestration/.../goals/root-l/lanes/t6-faultpaths/report.json``
(``blueprint.nodes``).  Every fault operation below is TEST-ONLY: a monkeypatched
Root-C seam, a test-only SQLite trigger, or a constructed temporary DB/file
state.  No hook, telemetry, or write is added to Root-C product code, and
``tests/gate2/rootc_fixtures.py`` is reused without modification.

Two disciplines are pinned here and nowhere else:

* G1 -- a fault is only scoreable when the harness can PROVE its declared
  injection point executed.  An unconfirmed injection, a constructed state, and
  a harness failure are recorded as ``NOT_OBSERVED`` and are never scored as an
  observed fault (``gate2.faults``, ``gate2.recovery``).
* G2 -- the three-register fault-coverage contract: every declared class is in
  exactly one of HARNESSED / NOT_YET_HARNESSED / UNREACHABLE_TODAY, the registers
  are pairwise disjoint and exhaustive, every non-HARNESSED class carries a
  mandatory non-empty reason, and exercising a non-HARNESSED class RAISES.

Deliberately NOT re-added (blueprint ``do_not_add_duplicates``), each already
pinned by an existing Root-K oracle:

* ``test_vector_tail_and_lower_manifest_repair_on_writer_resume``
  -> ``experiments/persistent_local_index/tests/test_storage.py:306`` and ``:391``
* ``test_termination_after_in_progress_retries_without_duplicate_rows``
  -> ``tests/vip_fvs/adversarial/test_k_resume_determinism.py:257`` (asserts
  ``IN_PROGRESS`` at ``:311``)
* ``test_thumbnail_failure_preserves_complete_rows_and_reports_missing_thumbnail``
  -> ``tests/vip_fvs/adversarial/test_k_multisource_falsify.py:940`` (and ``:914``)
* ``test_failed_source_does_not_hide_later_source_and_retry_reopens``
  -> ``test_k_multisource_falsify.py:188``/``:823``,
  ``test_k_cli_falsify.py:310``,
  ``tests/vip_fvs/integration/test_multisource_operational_path.py:119``
* ``test_reader_tolerates_lower_manifest_without_mutation``
  -> ``experiments/persistent_local_index/tests/test_search.py:417``

The query-path manifest-ahead and short-file legs inside
``test_t6_query_path_unaligned_bytes_refused`` are explicit RE-PINS of
``tests/test_search.py:398`` and ``:440``; only the query-path ALIGNMENT leg is
net-new coverage there (``test_storage.py:348`` pins alignment on the writer
path only).  They are re-pinned through the same direct fail-closed seam on
purpose: mixing the reader's ``not_observed`` treatment with a fail-closed
refusal for one condition would silently convert a refusal into an availability
label (blueprint ``fixture_adaptations_required``).
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import re
import sys
import threading
from pathlib import Path

import pytest

from gate2 import faults, recovery, rootc_observe
from gate2.contracts import Availability, FaultEvent, FaultSpec
from persistent_local_index import indexer, search, storage
from persistent_local_index.model_space import load_manifest
from vip_fvs.retrieval_adapter import fake_image_embedder, fake_text_embedder

# The shared Task-5 fixture helper (tests/gate2/rootc_fixtures.py) is owned by
# another lane and is reused READ-ONLY.  It is normally registered by
# tests/gate2/conftest.py; this module registers it by absolute path when that
# wiring is absent, so the suite never depends on the sibling conftest's presence
# (it was being rewritten concurrently while this lane ran).
if "rootc_fixtures" not in sys.modules:
    _HELPER = Path(__file__).resolve().parents[1] / "rootc_fixtures.py"
    _HELPER_SPEC = importlib.util.spec_from_file_location("rootc_fixtures", _HELPER)
    if _HELPER_SPEC is None or _HELPER_SPEC.loader is None:  # pragma: no cover - defensive
        raise ImportError(f"cannot load the shared fixture helper from {_HELPER}")
    _HELPER_MODULE = importlib.util.module_from_spec(_HELPER_SPEC)
    sys.modules["rootc_fixtures"] = _HELPER_MODULE
    _HELPER_SPEC.loader.exec_module(_HELPER_MODULE)

from rootc_fixtures import digest_tree, install_media_seams, live_spec, write_sources  # noqa: E402


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Patch the three Root-C media seams with the shared deterministic fakes.

    A module-local definition (identical to the shared conftest wrapper) keeps
    this suite runnable whether or not tests/gate2/conftest.py is present.
    """
    return install_media_seams(monkeypatch)

ROW_WIDTH = storage.DEFAULT_ROW_WIDTH_BYTES
QUERY = "a synthetic query"
SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "fault_recovery.json"

PARTIAL_POINT = "storage.append_source_segment.vector_payload"
ABORT_POINT = "storage.append_source_segment.sqlite_transaction"
LOCK_POINT = "indexer.index_inputs.writer_lock"
SAMPLING_POINT = "indexer.sample_one_pass"
MIRROR_POINT = "storage._write_manifest_mirror_from_paths"


# --------------------------------------------------------------------------
# helpers -- construction and read-only inspection of the temporary subject
# --------------------------------------------------------------------------


def _fault_spec(fault_class: str, injection_point: str, **overrides) -> FaultSpec:
    values = {
        "fault_id": "fault-1",
        "fault_class": fault_class,
        "injection_point": injection_point,
        "schedule": "once",
        "restart_boundary": None,
        "repetitions": 1,
    }
    values.update(overrides)
    return FaultSpec(**values)


def _generation(index_root: Path, spec) -> storage.GenerationPaths:
    return storage.generation_paths(index_root / "generations" / spec.generation_id)


def _query(generation: storage.GenerationPaths, sql: str, params: tuple = ()):
    conn = storage.connect_db(generation)
    try:
        return tuple(conn.execute(sql, params).fetchall())
    finally:
        conn.close()


def _counts(generation: storage.GenerationPaths) -> tuple[int, int]:
    conn = storage.connect_db(generation)
    try:
        return storage.read_committed_counts(conn)
    finally:
        conn.close()


def _sample_count(generation: storage.GenerationPaths) -> int:
    return int(_query(generation, "SELECT COUNT(*) FROM samples")[0][0])


def _source_rows(generation: storage.GenerationPaths) -> tuple:
    return _query(
        generation,
        "SELECT state, row_start, row_end FROM source_objects ORDER BY source_sha256",
    )


def _mirror(generation: storage.GenerationPaths) -> int:
    return int(load_manifest(generation.manifest)["committed_rows"])


def _observe(index_root: Path, spec):
    return rootc_observe.observe_generation(index_root, spec, query_text=QUERY)


def _index_inputs(base: Path, index_root: Path, name: str, spec, *, revision: str):
    return indexer.index_inputs(
        base / f"{name}.mp4",
        index_root,
        spec,
        fake_image_embedder,
        source_revision_id=revision,
    )


def _committed_root(base: Path, *, suffixes=("a",)):
    """Index literal synthetic sources into ``base/index`` and return (root, generation)."""
    base.mkdir(parents=True, exist_ok=True)
    write_sources(base, tuple(suffixes))
    spec = live_spec()
    index_root = base / "index"
    for name in suffixes:
        summary = _index_inputs(base, index_root, name, spec, revision=f"rev-{name}")
        assert summary.indexed == 1, [result.error for result in summary.results]
    return index_root, _generation(index_root, spec)


def _set_committed(generation: storage.GenerationPaths, *, rows: int, byte_count: int) -> None:
    conn = storage.connect_db(generation)
    try:
        with conn:
            conn.execute(
                "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=?"
                " WHERE singleton=1",
                (rows, byte_count),
            )
    finally:
        conn.close()


def _set_mirror(generation: storage.GenerationPaths, rows: int) -> None:
    raw = json.loads(generation.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = rows
    generation.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")


def _confirm(fault: FaultSpec, *, event_id: str, evidence: str, point: str | None = None):
    """Build a CONFIRMED injection outcome for a HARNESSED class."""
    return faults.inject_declared_fault(
        fault,
        event_id=event_id,
        run_id="run-1",
        attempt_id="attempt-1",
        injection_point=point or fault.injection_point,
        evidence=evidence,
    )


def _partial_append_seam(
    monkeypatch: pytest.MonkeyPatch, generation, *, fail_on_exit: bool = False
):
    """Arm a partial append at the REAL vector write site (storage.append_source_segment).

    The wrapper filters on the exact ``generation.vectors`` path in append-binary
    mode and writes only the first half of every payload, so the fault is injected
    at the product write site rather than synthesised by a whole-seam replacement.

    Two injection shapes are kept distinct, because they hit two different product
    guards:

    * ``fail_on_exit=False`` (default) -- a genuine SHORT WRITE that does NOT
      raise.  ``append_source_segment`` must detect the achieved-size shortfall
      itself, refuse with ``VECTOR_APPEND_SHORT_WRITE`` and restore the prior
      committed boundary.
    * ``fail_on_exit=True`` -- the raised-write variant: the confirmed prefix is
      flushed and fsynced and then ``OSError`` is raised from ``__exit__``, which
      exercises the ``except BaseException`` restore path.

    ``state["persisted_short_prefix"]`` records the physical file size measured
    immediately after the injected flush+fsync, i.e. before the product can
    restore anything: that is the injection proof that a real short prefix
    reached the filesystem.
    """
    state = {"armed": True, "interceptions": 0, "persisted_short_prefix": []}
    real_open = pathlib.Path.open

    class _PartialAppend:
        def __init__(self, handle):
            self._handle = handle

        def __enter__(self):
            self._handle.__enter__()
            return self

        def __exit__(self, *exc_info):
            self._handle.flush()
            os.fsync(self._handle.fileno())
            state["persisted_short_prefix"].append(
                os.fstat(self._handle.fileno()).st_size
            )
            self._handle.__exit__(*exc_info)
            state["interceptions"] += 1
            if fail_on_exit:
                raise OSError("TEST_PARTIAL_VECTOR_APPEND")

        def write(self, data):
            return self._handle.write(data[: len(data) // 2])

        def __getattr__(self, name):
            return getattr(self._handle, name)

    def opener(self, mode="r", *args, **kwargs):
        handle = real_open(self, mode, *args, **kwargs)
        if state["armed"] and Path(self) == generation.vectors and "a" in mode and "b" in mode:
            return _PartialAppend(handle)
        return handle

    monkeypatch.setattr(pathlib.Path, "open", opener)
    return state


def _create_abort_trigger(generation: storage.GenerationPaths) -> None:
    """Construct a test-only DB trigger that aborts every samples INSERT."""
    conn = storage.connect_db(generation)
    try:
        with conn:
            conn.execute(
                "CREATE TRIGGER test_abort_samples BEFORE INSERT ON samples"
                " BEGIN SELECT RAISE(ABORT,'TEST_SQLITE_ABORT'); END"
            )
    finally:
        conn.close()


def _drop_abort_trigger(generation: storage.GenerationPaths) -> None:
    conn = storage.connect_db(generation)
    try:
        with conn:
            conn.execute("DROP TRIGGER test_abort_samples")
    finally:
        conn.close()


# ==========================================================================
# 1. writer-lock contention (K-DEF4 landed: the lock is held BEFORE the
#    generation is opened, so a refused writer leaves no generation state)
# ==========================================================================


def test_t6_lock_paused_first_writer_refuses_second(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """A real paused first writer owns the lock; a second invocation fails closed."""
    write_sources(tmp_path, ("a", "b"))
    spec = live_spec()
    index_root = tmp_path / "index"

    entered = threading.Event()
    release = threading.Event()
    real_sample = indexer.sample_one_pass

    def paused_sample(video, every_seconds, staging_dir):
        entered.set()
        assert release.wait(timeout=30), "the paused writer was never released"
        return real_sample(video, every_seconds, staging_dir)

    monkeypatch.setattr(indexer, "sample_one_pass", paused_sample)
    outcomes: list = []

    def first_writer():
        try:
            outcomes.append(
                _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
            )
        except BaseException as exc:  # noqa: BLE001 - reported through the assertion
            outcomes.append(exc)

    writer = threading.Thread(target=first_writer, name="t6-first-writer", daemon=True)
    writer.start()
    try:
        assert entered.wait(timeout=30), "the first writer never reached the sampling seam"
        generation = _generation(index_root, spec)
        # positive control: the paused writer really owns the lock and has not
        # marked any source IN_PROGRESS yet (sampling precedes _mark_in_progress).
        assert _counts(generation) == (0, 0)
        assert _source_rows(generation) == ()
        before = digest_tree(index_root)

        with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
            _index_inputs(tmp_path, index_root, "b", spec, revision="rev-b")

        # the refusal is non-destructive and advances no state
        assert digest_tree(index_root) == before
        assert _counts(generation) == (0, 0)
        assert _source_rows(generation) == ()
    finally:
        release.set()
        writer.join(timeout=30)

    assert not writer.is_alive()
    assert len(outcomes) == 1 and not isinstance(outcomes[0], BaseException), outcomes
    assert outcomes[0].indexed == 1, [result.error for result in outcomes[0].results]

    # second leg, fresh root: a writer refused by the lock must not have created
    # generation state (K-DEF4: WriterLock is acquired before
    # open_or_create_generation).
    fresh_root = tmp_path / "fresh-index"
    fresh_generation = _generation(fresh_root, spec)
    fresh_generation.root.mkdir(parents=True, exist_ok=True)
    fresh_generation.lock.touch()
    with storage.WriterLock(fresh_generation.lock):
        with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
            _index_inputs(tmp_path, fresh_root, "a", spec, revision="rev-a")
        assert fresh_generation.manifest.is_file() is False
        assert fresh_generation.database.is_file() is False
        assert {path.name for path in fresh_generation.root.iterdir()} <= {"writer.lock"}


# ==========================================================================
# 2. short vector append at the real write site (L2-R2 converged pin)
# ==========================================================================


def test_t6_partial_vector_append_real_write_seam(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """A confirmed SHORT physical append is REFUSED and its prefix is removed.

    L2-R2 convergence.  ``append_source_segment`` now measures the ACHIEVED file
    size after write+flush+fsync and BEFORE the provenance/counts transaction; a
    shortfall is refused with the typed
    ``VECTOR_APPEND_SHORT_WRITE:achieved=..:expected=..:committed=..`` token and
    the file is restored to the prior committed-byte boundary.  The obsolete pin
    asserted that a confirmed partial append *left* an uncommitted tail "for
    resume to repair"; that tail no longer exists, so the same injection is now
    asserted as a fail-closed refusal that leaves NO uncommitted prefix.

    Non-tautological: the node names four independently falsifiable properties
    (typed refusal, exact restoration to the committed boundary, unadvanced
    authority, and recoverability).  It fails if the measured-size guard is
    removed (the commit advances on a short file) and if the restore is removed
    (the short prefix survives physically).
    """
    write_sources(tmp_path, ("a", "b"))
    spec = live_spec()
    index_root = tmp_path / "index"
    first = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert first.indexed == 1
    generation = _generation(index_root, spec)
    assert _counts(generation) == (1, ROW_WIDTH)
    before = _observe(index_root, spec)
    assert before.committed_rows == 1
    committed_prefix_before = generation.vectors.read_bytes()
    assert len(committed_prefix_before) == ROW_WIDTH

    state = _partial_append_seam(monkeypatch, generation)
    second = _index_inputs(tmp_path, index_root, "b", spec, revision="rev-b")

    # positive control: the seam really fired at the declared write site, and the
    # SHORT prefix really reached the filesystem (flush+fsync) before the product
    # refused it -- the product never raises this prefix itself.
    assert state["interceptions"] == 1
    assert state["persisted_short_prefix"] == [ROW_WIDTH + ROW_WIDTH // 2], (
        "the injected short write must be physically persisted before the refusal"
    )

    # the append FAILED CLOSED with the typed short-write refusal
    assert second.failed == 1
    assert second.indexed == 0
    result = second.results[0]
    assert result.disposition == "FAILED"
    assert result.row_start is None and result.row_end is None
    assert re.search(
        rf"VECTOR_APPEND_SHORT_WRITE:achieved={ROW_WIDTH + ROW_WIDTH // 2}:"
        rf"expected={2 * ROW_WIDTH}:committed={ROW_WIDTH}",
        result.error or "",
    ), result.error

    # the refusal RESTORES the prior committed boundary: the physical size is
    # EXACTLY the prior committed byte count and NO uncommitted prefix remains
    assert generation.vectors.stat().st_size == ROW_WIDTH
    assert generation.vectors.stat().st_size == _counts(generation)[1]
    assert generation.vectors.read_bytes() == committed_prefix_before

    # the authoritative committed rows/bytes did NOT advance (no overcommit) and
    # the source was NOT reported INDEXED
    assert _counts(generation) == (1, ROW_WIDTH)
    assert _sample_count(generation) == 1
    assert sorted(row[0] for row in _source_rows(generation)) == ["COMPLETE", "FAILED"]

    # the generation still REOPENS and reconciles successfully: the permanent
    # wedge the uncommitted tail used to leave is gone
    conn = storage.connect_db(generation)
    try:
        assert storage.reconcile_vector_tail(generation, conn, ROW_WIDTH) == (1, ROW_WIDTH)
    finally:
        conn.close()

    # a subsequent writer indexes normally
    state["armed"] = False
    resumed = _index_inputs(tmp_path, index_root, "b", spec, revision="rev-b")
    assert resumed.indexed == 1
    assert generation.vectors.stat().st_size == 2 * ROW_WIDTH
    assert _counts(generation) == (2, 2 * ROW_WIDTH)
    assert _sample_count(generation) == 2, "the resumed append must not duplicate rows"
    assert [row[0] for row in _source_rows(generation)] == ["COMPLETE", "COMPLETE"]

    after = _observe(index_root, spec)
    assert after.committed_rows == 2
    assert after.query_result is not None and not after.not_observed

    # an INJECTED record requires proof the declared point executed
    fault = _fault_spec(faults.FaultClass.PARTIAL_VECTOR_APPEND.value, PARTIAL_POINT)
    outcome = _confirm(
        fault,
        event_id="event-partial-append",
        evidence=(
            f"pathlib.Path.open intercepted {state['interceptions']} time(s) for"
            f" {generation.vectors.name} in append-binary mode; the wrapper persisted a"
            f" confirmed {ROW_WIDTH // 2}-byte short prefix (flush+fsync) at"
            f" {state['persisted_short_prefix'][0]} bytes, append_source_segment refused it"
            f" with VECTOR_APPEND_SHORT_WRITE and restored the file to the"
            f" {ROW_WIDTH}-byte committed boundary"
        ),
    )
    assert outcome.event.confirmed is True
    assert outcome.record.kind is faults.InjectionKind.INJECTED


# ==========================================================================
# 3. row/byte disagreement on writer reconciliation (PROBE1; new coverage)
# ==========================================================================


def test_t6_row_byte_disagreement_writer_reconciliation(tmp_path: Path, synthetic_media):
    """Writer reconciliation refuses a row/byte disagreement before mutating."""
    index_root, generation = _committed_root(tmp_path)
    spec = live_spec()
    physical_before = generation.vectors.stat().st_size
    assert _counts(generation) == (1, ROW_WIDTH)

    # positive control: the SAME call is a clean no-op on the healthy committed
    # state, so the refusal below is caused by the disagreement itself.
    conn = storage.connect_db(generation)
    try:
        assert storage.reconcile_vector_tail(generation, conn, ROW_WIDTH) == (1, ROW_WIDTH)
    finally:
        conn.close()

    # PROBE1 shape: committed_row_count * row_width != committed_vector_bytes
    _set_committed(generation, rows=0, byte_count=ROW_WIDTH)
    _set_mirror(generation, 0)

    conn = storage.connect_db(generation)
    try:
        with pytest.raises(ValueError, match="COMMITTED_ROWS_BYTES_DISAGREE"):
            storage.reconcile_vector_tail(generation, conn, ROW_WIDTH)
    finally:
        conn.close()

    # fail closed BEFORE any mutation
    assert _counts(generation) == (0, ROW_WIDTH)
    assert _mirror(generation) == 0
    assert generation.vectors.stat().st_size == physical_before

    # layer ownership: the QUERY opener performs no row/byte agreement check, so
    # the same state opens read-only instead of refusing (the writer refuses).
    paths, matrix, active_mask, close = search.open_generation_for_query(index_root, spec)
    try:
        assert paths.vectors == generation.vectors
        assert matrix.shape == (0, spec.space.embedding_dim)
        assert not active_mask.any()
    finally:
        close()
    results = search.query_generation(index_root, spec, [QUERY], fake_text_embedder, top_k=3)
    assert results[QUERY] == ()


# ==========================================================================
# 4. query-path fail-closed refusal, driven through the reader seam directly
# ==========================================================================


def test_t6_query_path_unaligned_bytes_refused(tmp_path: Path, synthetic_media):
    """The query opener refuses unaligned committed bytes (net-new) and re-pins the
    manifest-ahead and short-file refusals through the same direct reader seam.

    NOTE (blueprint trap): ``gate2.rootc_observe.observe_generation`` classifies
    MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE, VECTOR_FILE_SHORTER_THAN_COMMITTED and
    COMMITTED_BYTES_NOT_ROW_ALIGNED as *availability* reasons and returns a
    reasoned ``not_observed`` entry instead of raising.  This node asserts the
    FAIL-CLOSED REFUSAL only, by calling the reader directly; the two treatments
    are never mixed for one condition.
    """
    spec = live_spec()

    # positive control: the same direct seam opens a healthy committed generation,
    # so the refusals below cannot be an opener that always raises.
    healthy_root, healthy_generation = _committed_root(tmp_path / "healthy")
    paths, matrix, active_mask, close = search.open_generation_for_query(healthy_root, spec)
    try:
        assert paths.vectors == healthy_generation.vectors
        assert matrix.shape == (1, spec.space.embedding_dim)
        assert active_mask.any()
    finally:
        close()

    # leg 1 (net-new): query-path alignment; test_storage.py:348 pins alignment on
    # the WRITER path only.
    root, generation = _committed_root(tmp_path / "unaligned")
    _set_committed(generation, rows=1, byte_count=ROW_WIDTH - 1)
    with pytest.raises(ValueError, match="COMMITTED_BYTES_NOT_ROW_ALIGNED"):
        search.open_generation_for_query(root, spec)

    # leg 2 (RE-PIN of tests/test_search.py:398)
    root, generation = _committed_root(tmp_path / "mirror-ahead")
    _set_mirror(generation, 5)
    with pytest.raises(ValueError, match="MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE"):
        search.open_generation_for_query(root, spec)

    # leg 3 (RE-PIN of tests/test_search.py:440)
    root, generation = _committed_root(tmp_path / "short-file")
    assert generation.vectors.stat().st_size == ROW_WIDTH
    with generation.vectors.open("r+b") as handle:
        handle.truncate(ROW_WIDTH // 2)
    with pytest.raises(ValueError, match="VECTOR_FILE_SHORTER_THAN_COMMITTED"):
        search.open_generation_for_query(root, spec)


# ==========================================================================
# 5. manifest-mirror failure strictly after the SQLite commit
# ==========================================================================


def test_t6_manifest_mirror_post_commit_failure_durable_rows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """A failure of ONLY the post-commit informational mirror is non-fatal.

    L2-R3 convergence.  Once the rows, vectors and SQLite authority are durably
    committed and PROVEN by read-back from the authoritative store, a manifest
    mirror-refresh failure yields an ``INDEXED`` source carrying the
    deterministic non-fatal detail
    ``MANIFEST_MIRROR_REFRESH_FAILED:<Type>:<msg>`` (mirroring the accepted
    ``THUMBNAIL_PUBLICATION_FAILED`` treatment).  The obsolete pin asserted the
    BLOCK-2 defect itself -- a FAILED disposition over durably COMPLETE rows.

    The relaxation is pinned together with its two boundaries so it can never be
    satisfied vacuously:

    * NEGATIVE CONTROL -- an exception of the SAME type (``OSError``) raised
      BEFORE the commit, with no durable read-back proof, still reports ``FAILED``
      and carries no mirror detail;
    * a mirror defect does not mask a subsequent genuine data-integrity failure.

    Non-tautological: it fails if the read-back proof is removed (a pre-commit
    failure would be downgraded to a non-fatal detail, breaking the negative
    control) and if the durable gate is widened (same), and it fails if the
    recovery path is removed (the disposition would be FAILED again).
    """
    write_sources(tmp_path, ("a",))
    spec = live_spec()
    index_root = tmp_path / "index"
    state = {"armed": True, "calls": 0}
    real_mirror = storage._write_manifest_mirror_from_paths

    def failing_mirror(paths, conn, committed_rows):
        state["calls"] += 1
        if state["armed"]:
            raise OSError("TEST_MANIFEST_MIRROR_FAILURE")
        return real_mirror(paths, conn, committed_rows)

    monkeypatch.setattr(storage, "_write_manifest_mirror_from_paths", failing_mirror)
    first = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert state["calls"] == 1, "the wrapper must intercept the post-commit mirror write"
    assert first.indexed == 1 and first.failed == 0, [r.error for r in first.results]
    assert first.indexed + first.failed == 1, "the source is accounted for exactly once"

    # disposition is INDEXED, not FAILED, and the non-fatal detail is present
    # with the pinned deterministic ``<prefix>:<Type>:<msg>`` shape
    result = first.results[0]
    assert result.disposition == "INDEXED"
    assert result.row_start == 0 and result.row_end == 1
    assert re.fullmatch(
        r"MANIFEST_MIRROR_REFRESH_FAILED:OSError:TEST_MANIFEST_MIRROR_FAILURE",
        result.error or "",
    ), result.error

    generation = _generation(index_root, spec)
    # durable oracle: rows and provenance survived the post-commit failure
    assert _counts(generation) == (1, ROW_WIDTH)
    assert _sample_count(generation) == 1
    assert [row[0] for row in _source_rows(generation)] == ["COMPLETE"]
    assert _mirror(generation) == 0, "the mirror stayed stale-lower, never ahead"

    # the STALE-LOWER mirror is still repaired by the existing restart/reconcile
    # rule.  The source is now SKIPPED_UNCHANGED because the corrected invocation
    # did reach the post-append location upsert -- the invocation is no longer
    # aborted before it.
    state["armed"] = False
    resumed = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert resumed.skipped == 1
    assert resumed.indexed == 0 and resumed.failed == 0 and resumed.reused == 0
    assert resumed.indexed + resumed.skipped + resumed.reused == 1
    assert state["calls"] == 2, "the resume reconcile must refresh the stale mirror"
    assert _mirror(generation) == 1
    assert _counts(generation) == (1, ROW_WIDTH)
    assert _sample_count(generation) == 1, "repair must not re-index the source"

    # NEGATIVE CONTROL: the SAME exception type raised BEFORE the commit (source
    # only IN_PROGRESS, so the SQLite read-back proves nothing) must still be a
    # real FAILED, never the non-fatal mirror detail.
    control_root = tmp_path / "precommit-control"
    control_root.mkdir(parents=True, exist_ok=True)
    write_sources(control_root, ("a", "b"))
    control_index = control_root / "index"
    seeded = _index_inputs(control_root, control_index, "a", spec, revision="rev-a")
    assert seeded.indexed == 1
    control_generation = _generation(control_index, spec)
    control_state = _partial_append_seam(monkeypatch, control_generation, fail_on_exit=True)
    control = _index_inputs(control_root, control_index, "b", spec, revision="rev-b")
    assert control_state["interceptions"] == 1
    assert control.failed == 1 and control.indexed == 0
    control_result = control.results[0]
    assert control_result.disposition == "FAILED"
    assert "TEST_PARTIAL_VECTOR_APPEND" in (control_result.error or "")
    assert "MANIFEST_MIRROR_REFRESH_FAILED" not in (control_result.error or ""), (
        "an unproven (pre-commit) failure must not be downgraded to a non-fatal detail"
    )
    assert _counts(control_generation) == (1, ROW_WIDTH), "authority must not advance"

    # a mirror defect must NOT mask a subsequent genuine data-integrity failure:
    # the same generation, now carrying a real row/byte disagreement, is still
    # refused fail-closed by the next writer.
    _set_committed(generation, rows=0, byte_count=ROW_WIDTH)
    _set_mirror(generation, 0)
    with pytest.raises(ValueError, match="COMMITTED_ROWS_BYTES_DISAGREE"):
        _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")


# ==========================================================================
# 6. SQLite transaction abort (test-only trigger), tail repaired on resume
# ==========================================================================


def test_t6_sqlite_abort_tail_repaired_on_resume(tmp_path: Path, synthetic_media):
    """A real transaction abort leaves the fsynced tail with authority unadvanced.

    Requirement-7 PRESERVED semantics (contrast with node 2): the short-write
    refusal above removes its prefix, but a DB-COMMIT failure after a verified
    FULL physical write must leave the excess tail in place, because only the
    writer-resume ``reconcile_vector_tail`` repair is authorized to truncate it.

    The state is FAILED, not IN_PROGRESS (indexer._record_failure preserves only
    COMPLETE).  No hard-kill atomicity or power-loss durability is claimed.
    """
    write_sources(tmp_path, ("a",))
    spec = live_spec()
    index_root = tmp_path / "index"
    generation = storage.open_or_create_generation(index_root, spec)
    _create_abort_trigger(generation)

    first = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert first.failed == 1
    assert "TEST_SQLITE_ABORT" in (first.results[0].error or ""), "the trigger must have fired"
    assert _counts(generation) == (0, 0), "authority must not advance"
    assert _sample_count(generation) == 0
    assert generation.vectors.stat().st_size == ROW_WIDTH, "the fsynced tail must remain"
    assert [row[0] for row in _source_rows(generation)] == ["FAILED"]

    _drop_abort_trigger(generation)
    resumed = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert resumed.indexed == 1
    assert _counts(generation) == (1, ROW_WIDTH)
    assert generation.vectors.stat().st_size == ROW_WIDTH
    assert _sample_count(generation) == 1
    assert [row[0] for row in _source_rows(generation)] == ["COMPLETE"]


# ==========================================================================
# 7. a harness-CONSTRUCTED tail is never an observed crash
# ==========================================================================


def test_t6_constructed_tail_labeled_not_observed_crash(tmp_path: Path, synthetic_media):
    """A directly constructed tail is labelled CONSTRUCTED_STATE / NOT_OBSERVED."""
    write_sources(tmp_path, ("a",))
    spec = live_spec()
    index_root = tmp_path / "index"
    first = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert first.indexed == 1
    generation = _generation(index_root, spec)
    before = _observe(index_root, spec)

    # CONSTRUCTED STATE: the harness appends an excess tail itself.  No product
    # injection point executes, so nothing here is an observed crash.
    with generation.vectors.open("ab") as handle:
        handle.write(b"\x00" * ROW_WIDTH)
        handle.flush()
    after = _observe(index_root, spec)
    assert after.committed_rows == 1, "the committed prefix is unchanged"
    assert after.query_result is not None and not after.not_observed

    fault = _fault_spec(faults.FaultClass.PARTIAL_VECTOR_APPEND.value, PARTIAL_POINT)
    outcome = faults.record_constructed_state(
        fault,
        event_id="event-constructed-tail",
        run_id="run-1",
        attempt_id="attempt-1",
        injection_point=PARTIAL_POINT,
        reason=(
            "CONSTRUCTED_STATE: the harness appended the excess tail directly with"
            " pathlib; no Root-C injection point executed"
        ),
    )
    assert outcome.event.confirmed is False
    assert outcome.record.kind is faults.InjectionKind.CONSTRUCTED_STATE

    assessment = recovery.evaluate_recovery(
        fault, outcome.event, before, after, injection=outcome.record
    )
    assert assessment.availability is Availability.NOT_OBSERVED
    assert assessment.availability is not Availability.OBSERVED
    assert assessment.injection_confirmed is False
    assert assessment.observed_fault_point is None
    assert assessment.harness_failed is False
    assert assessment.predicate_results == (), "an unconfirmed state is never scored"
    assert assessment.invariant_preserved is False
    assert assessment.reason and "CONSTRUCTED_STATE" in assessment.reason


# ==========================================================================
# 8. interruption BEFORE _mark_in_progress records observable residue only
# ==========================================================================


def test_t6_pre_in_progress_abort_residue_only(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """Only the residue that is observable is asserted; no crash/durability claim."""
    write_sources(tmp_path, ("a",))
    spec = live_spec()
    index_root = tmp_path / "index"

    def aborting_sample(video, every_seconds, staging_dir):
        raise KeyboardInterrupt("TEST_PRE_IN_PROGRESS_ABORT")

    monkeypatch.setattr(indexer, "sample_one_pass", aborting_sample)
    with pytest.raises(KeyboardInterrupt, match="TEST_PRE_IN_PROGRESS_ABORT"):
        _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")

    generation = _generation(index_root, spec)
    # observable residue: generation scaffolding exists, no source work was recorded
    assert generation.manifest.is_file() and generation.database.is_file()
    assert _counts(generation) == (0, 0)
    assert _sample_count(generation) == 0
    assert _source_rows(generation) == ()
    assert list(generation.staging.rglob("*")) == [], "in-process abort cleans staging"

    fault = _fault_spec(faults.FaultClass.PRE_IN_PROGRESS_INTERRUPTION.value, SAMPLING_POINT)
    outcome = _confirm(
        fault,
        event_id="event-pre-in-progress",
        evidence=(
            "indexer.sample_one_pass was replaced with a KeyboardInterrupt raiser; the"
            " invocation raised before _mark_in_progress and source_objects stayed empty"
        ),
    )
    assert outcome.event.confirmed is True

    # hard-kill staging residue cannot be pinned at a boundary: the class is
    # UNREACHABLE_TODAY and exercising it refuses rather than scoring a pass.
    with pytest.raises(faults.FaultClassNotHarnessed):
        faults.declare_fault(
            _fault_spec(faults.FaultClass.HARD_KILL_STAGING_RESIDUE.value, SAMPLING_POINT)
        )


# ==========================================================================
# 9. every record proves its injection and conforms to the closed schema
# ==========================================================================


def test_t6_fault_records_require_confirmed_injection_and_closed_schema(synthetic_media):
    """Records are one of the four closed kinds, and a claimed injection needs proof."""
    assert SCHEMA_PATH.is_file(), "the fault/recovery schema must exist"
    documents = _valid_fault_documents()
    assert {document["record_kind"] for document in documents} == set(faults.RECORD_KINDS)
    for document in documents:
        assert faults.validate_fault_document(document) == ()
        faults.require_valid_fault_document(document)

    # mutation matrix: the document is strict-closed
    spec_document = next(d for d in documents if d["record_kind"] == "FAULT_SPEC")
    extra = json.loads(json.dumps(spec_document))
    extra["unexpected"] = 1
    assert faults.validate_fault_document(extra)
    with pytest.raises(faults.FaultDocumentError):
        faults.require_valid_fault_document(extra)

    missing = json.loads(json.dumps(spec_document))
    del missing["injection_point"]
    assert faults.validate_fault_document(missing)

    bad_enum = json.loads(json.dumps(spec_document))
    bad_enum["injection_point"] = "not.a.declared.point"
    assert faults.validate_fault_document(bad_enum)

    unknown_class = json.loads(json.dumps(spec_document))
    unknown_class["fault_class"] = "NOT_A_DECLARED_CLASS"
    assert faults.validate_fault_document(unknown_class)

    # a claimed injection without proof is rejected by the validator AND by the
    # typed record: injection_confirmed may only be true when the harness can
    # prove its declared injection point executed.
    injection_document = next(d for d in documents if d["record_kind"] == "INJECTION_RECORD")
    unproven = json.loads(json.dumps(injection_document))
    unproven["evidence"] = ""
    assert faults.validate_fault_document(unproven)
    with pytest.raises(ValueError):
        faults.InjectionRecord(
            record_id="injection-1",
            event_id="event-1",
            fault_id="fault-1",
            fault_class=faults.FaultClass.PARTIAL_VECTOR_APPEND.value,
            injection_point=PARTIAL_POINT,
            kind=faults.InjectionKind.INJECTED,
            confirmed=True,
            evidence="",
            reason=None,
        )
    with pytest.raises(ValueError):
        faults.InjectionRecord(
            record_id="injection-2",
            event_id="event-2",
            fault_id="fault-1",
            fault_class=faults.FaultClass.PARTIAL_VECTOR_APPEND.value,
            injection_point=PARTIAL_POINT,
            kind=faults.InjectionKind.CONSTRUCTED_STATE,
            confirmed=True,
            evidence="claimed",
            reason="CONSTRUCTED_STATE",
        )
    with pytest.raises(ValueError):
        faults.InjectionRecord(
            record_id="injection-3",
            event_id="event-3",
            fault_id="fault-1",
            fault_class=faults.FaultClass.PARTIAL_VECTOR_APPEND.value,
            injection_point=PARTIAL_POINT,
            kind=faults.InjectionKind.CONSTRUCTED_STATE,
            confirmed=False,
            evidence="constructed",
            reason=None,
        )

    # attempts to exercise a non-HARNESSED class refuse at the model layer
    with pytest.raises(faults.FaultClassNotHarnessed):
        _confirm(
            _fault_spec(faults.FaultClass.THUMBNAIL_PUBLICATION_FAILURE.value, "indexer._publish_thumbnails"),
            event_id="event-thumbnail",
            evidence="would-be proof",
        )
    with pytest.raises(faults.FaultClassNotRegistered):
        _confirm(
            _fault_spec("NOT_A_DECLARED_CLASS", SAMPLING_POINT),
            event_id="event-unknown",
            evidence="would-be proof",
        )


def _valid_fault_documents() -> list[dict]:
    """One schema-valid wire document per record kind, built from the module API."""
    spec = _fault_spec(faults.FaultClass.PARTIAL_VECTOR_APPEND.value, PARTIAL_POINT)
    outcome = _confirm(spec, event_id="event-document", evidence="proven at the declared point")
    before = _observed_state(committed_rows=1, committed_bytes=ROW_WIDTH)
    after = _observed_state(committed_rows=2, committed_bytes=2 * ROW_WIDTH)
    assessment = recovery.evaluate_recovery(
        spec, outcome.event, before, after, injection=outcome.record
    )
    assessment_row = recovery.recovery_assessment_document(assessment)
    # ``gate2.recovery`` is a frozen producer outside this lane's write authority
    # and its standalone wire form does not yet attach the pinned row identity, so
    # the identity is attached explicitly from the single derivation authority.
    # ``gate2.artifacts.recovery_document`` (the schema-bound bundle producer)
    # already emits exactly this ``opaque_id("recovery", ...)`` value.
    assessment_row = {**assessment_row, "record_id": faults.fault_record_id(assessment_row)}
    return [
        faults.fault_spec_document(spec),
        faults.fault_event_document(outcome.event),
        faults.injection_record_document(outcome.record),
        faults.fault_coverage_register().document(),
        assessment_row,
    ]


def test_t6_fault_rows_require_the_pinned_record_id_and_refuse_duplicates():
    """GAP 2: every fault/recovery row carries the derived, unique ``record_id``.

    ``gate0.canonical_json.canonical_jsonl`` requires each row to be a Mapping
    with a unique ascending string ``record_id``; the schema and this validator
    close the same contract, so a Task-9 verifier can dispatch produced rows.
    """
    documents = _valid_fault_documents()
    by_kind = {document["record_kind"]: document for document in documents}
    assert set(by_kind) == set(faults.RECORD_KINDS)

    # positive control: every produced document validates and derives its own id
    for document in documents:
        assert faults.validate_fault_document(document) == ()
        assert faults.fault_record_id(document) == document["record_id"]

    # a row WITHOUT record_id is refused, for every variant
    for kind, document in by_kind.items():
        without = {key: value for key, value in document.items() if key != "record_id"}
        assert faults.validate_fault_document(without), kind

    # a WRONG record_id is refused rather than trusted.  ``INJECTION_RECORD`` is
    # intentionally excluded: its identity is carried state on the typed record,
    # not a derived value, so it is not re-derived (no duplicated state).
    for kind, document in by_kind.items():
        if kind == "INJECTION_RECORD":
            continue
        wrong = {**document, "record_id": document["record_id"] + "x"}
        assert faults.validate_fault_document(wrong) == ()
        with pytest.raises(faults.FaultDocumentError, match="FAULT_RECORD_ID_MISMATCH"):
            faults.validate_fault_rows([wrong])

    # a record_id outside the closed id vocabulary is refused by the schema
    for kind, document in by_kind.items():
        assert faults.validate_fault_document({**document, "record_id": "Bad Record Id"}), kind

    # a duplicate record_id is refused over the population, and the population is
    # required to be strictly ascending exactly as canonical_jsonl requires
    event_row = by_kind["FAULT_EVENT"]
    assert faults.validate_fault_rows([event_row]) == (event_row,)
    with pytest.raises(faults.FaultDocumentError, match="DUPLICATE_RECORD_ID"):
        faults.validate_fault_rows([event_row, {**event_row}])
    second_event = {
        **event_row, "event_id": "event-aaa",
        "record_id": faults.fault_record_id({**event_row, "event_id": "event-aaa"}),
    }
    descending = sorted([event_row, second_event], key=lambda row: row["record_id"], reverse=True)
    with pytest.raises(faults.FaultDocumentError, match="FAULT_ROWS_NOT_ASCENDING"):
        faults.validate_fault_rows(descending)
    assert len(faults.validate_fault_rows(list(reversed(descending)))) == 2


def test_t6_recovery_assessment_wire_form_carries_the_pinned_row_identity():
    """The standalone wire form carries its DERIVED ``record_id`` and validates as-is.

    This node previously pinned the opposite: the producer used to omit
    ``record_id``, so the standalone wire form could not be dispatched to
    ``schemas/gate2/fault_recovery.json``.  That gap is now closed, so the pin is
    inverted into a mandatory assertion.
    """
    spec = _fault_spec(faults.FaultClass.PARTIAL_VECTOR_APPEND.value, PARTIAL_POINT)
    outcome = _confirm(spec, event_id="event-recovery-id", evidence="proven at the declared point")
    before = _observed_state(committed_rows=1, committed_bytes=ROW_WIDTH)
    after = _observed_state(committed_rows=2, committed_bytes=2 * ROW_WIDTH)
    assessment = recovery.evaluate_recovery(
        spec, outcome.event, before, after, injection=outcome.record
    )
    raw = recovery.recovery_assessment_document(assessment)
    assert "record_id" in raw, "the wire form must carry its canonical row identity"
    pinned = faults.fault_record_id(raw)
    assert raw["record_id"] == pinned
    assert faults.validate_fault_document(raw) == ()


def _observed_state(*, committed_rows: int, committed_bytes: int):
    """A typed read-only Root-C observation carrying genuinely observed counts."""
    return rootc_observe.RootCObservation(
        generation_id="generation-1",
        committed_rows=committed_rows,
        committed_bytes=committed_bytes,
        query_result={QUERY: ()},
        hits=(),
        scope="SYNTHETIC_LOCAL",
        not_observed={},
    )


# ==========================================================================
# 10. positive control: a confirmed, correctly pointed fault IS scored
# ==========================================================================


def test_t6_confirmed_fault_scores_observed_recovery_positive_control(
    tmp_path: Path, synthetic_media
):
    """An always-refusing harness cannot be green: a real confirmed fault scores OBSERVED."""
    write_sources(tmp_path, ("a",))
    spec = live_spec()
    index_root = tmp_path / "index"
    generation = storage.open_or_create_generation(index_root, spec)
    before = _observe(index_root, spec)
    assert before.committed_rows == 0 and before.query_result is not None

    _create_abort_trigger(generation)
    aborted = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert aborted.failed == 1
    assert _counts(generation) == (0, 0)
    _drop_abort_trigger(generation)
    resumed = _index_inputs(tmp_path, index_root, "a", spec, revision="rev-a")
    assert resumed.indexed == 1
    after = _observe(index_root, spec)
    assert after.committed_rows == 1 and not after.not_observed

    fault = _fault_spec(faults.FaultClass.SQLITE_TRANSACTION_ABORT.value, ABORT_POINT)
    outcome = _confirm(
        fault,
        event_id="event-positive-control",
        evidence=(
            "test-only trigger 'test_abort_samples' aborted the real samples INSERT"
            " (IntegrityError:TEST_SQLITE_ABORT); committed authority stayed (0,0) with a"
            f" {ROW_WIDTH}-byte fsynced tail while the trigger existed"
        ),
    )
    assessment = recovery.evaluate_recovery(
        fault, outcome.event, before, after, injection=outcome.record
    )
    assert assessment.availability is Availability.OBSERVED
    assert assessment.injection_confirmed is True
    assert assessment.harness_failed is False
    assert assessment.observed_fault_point == ABORT_POINT
    assert assessment.reason is None
    assert assessment.predicate_results, "an observed assessment must carry predicates"
    assert {name for name, _ in assessment.predicate_results} == set(recovery.RECOVERY_PREDICATES)
    assert set(recovery.recovery_oracle()) == set(recovery.RECOVERY_PREDICATES)
    assert all(ok for _, ok in assessment.predicate_results), assessment.predicate_results
    assert assessment.invariant_preserved is True

    # negative control: the oracle is not vacuously green.  The same confirmed
    # event against an observation that lost its query path does not preserve the
    # invariant (availability stays OBSERVED: the fault WAS observed).
    regressed = rootc_observe.RootCObservation(
        generation_id=spec.generation_id,
        committed_rows=None,
        committed_bytes=None,
        query_result=None,
        hits=(),
        scope="SYNTHETIC_LOCAL",
        not_observed={"query_result": "VECTOR_FILE_SHORTER_THAN_COMMITTED:0<3072"},
    )
    failed = recovery.evaluate_recovery(
        fault, outcome.event, before, regressed, injection=outcome.record
    )
    assert failed.availability is Availability.OBSERVED
    assert failed.invariant_preserved is False
    assert any(not ok for _, ok in failed.predicate_results)


# ==========================================================================
# 11. confirmed vs unconfirmed vs wrong point vs harness failure
# ==========================================================================


def test_t6_unconfirmed_wrong_point_and_harness_failure_are_distinguished(
    tmp_path: Path, synthetic_media
):
    """The SAME fault scores differently for each non-observation condition."""
    index_root, generation = _committed_root(tmp_path, suffixes=("a", "b"))
    spec = live_spec()
    assert _counts(generation) == (2, 2 * ROW_WIDTH)
    before = _observed_state(committed_rows=1, committed_bytes=ROW_WIDTH)
    after = _observe(index_root, spec)
    fault = _fault_spec(faults.FaultClass.PARTIAL_VECTOR_APPEND.value, PARTIAL_POINT)

    confirmed = _confirm(
        fault, event_id="event-confirmed", evidence="wrapper intercepted the vector append once"
    )
    observed = recovery.evaluate_recovery(
        fault, confirmed.event, before, after, injection=confirmed.record
    )
    assert observed.availability is Availability.OBSERVED
    assert observed.injection_confirmed is True
    assert observed.invariant_preserved is True

    # unconfirmed: availability NOT_OBSERVED, never observed, never a deficit
    unconfirmed_event = FaultEvent(
        "event-unconfirmed", fault.fault_id, "run-1", "attempt-1", PARTIAL_POINT, False
    )
    unconfirmed = recovery.evaluate_recovery(fault, unconfirmed_event, before, after)
    assert unconfirmed.availability is Availability.NOT_OBSERVED
    assert unconfirmed.injection_confirmed is False
    assert unconfirmed.harness_failed is False
    assert unconfirmed.observed_fault_point is None
    assert unconfirmed.predicate_results == ()
    assert unconfirmed.invariant_preserved is False
    assert unconfirmed.reason and "INJECTION_NOT_CONFIRMED" in unconfirmed.reason

    # wrong fault point: the fault was confirmed, but not where it was declared
    wrong_event = FaultEvent(
        "event-wrong-point", fault.fault_id, "run-1", "attempt-1", SAMPLING_POINT, True
    )
    wrong = recovery.evaluate_recovery(fault, wrong_event, before, after)
    assert wrong.availability is Availability.NOT_OBSERVED
    assert wrong.injection_confirmed is True
    assert wrong.harness_failed is False
    assert wrong.observed_fault_point == SAMPLING_POINT
    assert wrong.predicate_results == ()
    assert wrong.reason and wrong.reason.startswith("WRONG_FAULT_POINT")

    # harness failure is protocol invalidity, not evidence about the substrate
    harness = faults.record_harness_failure(
        fault,
        event_id="event-harness-failure",
        run_id="run-1",
        attempt_id="attempt-1",
        reason="the append wrapper was never invoked, so the declared point is unproven",
    )
    assert harness.event.confirmed is False
    assert harness.record.kind is faults.InjectionKind.HARNESS_FAILED
    failed = recovery.evaluate_recovery(
        fault, harness.event, before, after, injection=harness.record
    )
    assert failed.harness_failed is True
    assert failed.availability is Availability.NOT_OBSERVED
    assert failed.injection_confirmed is False
    assert failed.predicate_results == ()
    assert failed.reason and "HARNESS_FAILED" in failed.reason

    # the typed record cannot contradict its event
    with pytest.raises(ValueError):
        recovery.evaluate_recovery(fault, unconfirmed_event, before, after, injection=confirmed.record)


# ==========================================================================
# 12. the three-register coverage contract (G2)
# ==========================================================================


def test_t6_fault_coverage_register_is_disjoint_exhaustive_and_refuses_unharnessed():
    """Registers partition the declared classes; non-HARNESSED classes refuse to score."""
    coverage = faults.fault_coverage_register()
    registers = coverage.registers
    assert set(registers) == set(faults.FAULT_REGISTERS)
    for name, members in registers.items():
        assert isinstance(members, tuple)
        assert set(members) <= set(faults.FAULT_CLASSES), name
        assert len(set(members)) == len(members), name

    class_sets = [set(members) for members in registers.values()]
    for index, left in enumerate(class_sets):
        for right in class_sets[index + 1:]:
            assert left & right == set(), "registers must be pairwise disjoint"
    assert set().union(*class_sets) == set(faults.FAULT_CLASSES), "registers must be exhaustive"

    for name, members in registers.items():
        for fault_class in members:
            entry = coverage.entry(fault_class)
            assert entry.register == name
            if name == faults.HARNESSED:
                assert entry.reason is None
                assert entry.injection_points
                assert entry.harnessed_by
            else:
                assert entry.reason and entry.reason.strip(), fault_class
                assert entry.harnessed_by == ()

    # exercising a non-HARNESSED class RAISES instead of returning a scoreable result
    for name in (faults.NOT_YET_HARNESSED, faults.UNREACHABLE_TODAY):
        fault_class = registers[name][0]
        declared = faults.fault_coverage_register().entry(fault_class).injection_points
        point = declared[0] if declared else SAMPLING_POINT
        with pytest.raises(faults.FaultClassNotHarnessed):
            faults.declare_fault(_fault_spec(fault_class, point))

    with pytest.raises(faults.FaultClassNotRegistered):
        faults.declare_fault(_fault_spec("NOT_A_DECLARED_CLASS", SAMPLING_POINT))

    # a declared class with an undeclared injection point is refused
    with pytest.raises(faults.FaultInjectionPointNotDeclared):
        faults.declare_fault(
            _fault_spec(faults.FaultClass.ROW_BYTE_DISAGREEMENT.value, SAMPLING_POINT)
        )

    # positive control: a declared HARNESSED class at its declared point is accepted
    declared = faults.declare_fault(
        _fault_spec(faults.FaultClass.ROW_BYTE_DISAGREEMENT.value, "storage.reconcile_vector_tail")
    )
    assert declared.register == faults.HARNESSED
    assert declared.spec.fault_class == faults.FaultClass.ROW_BYTE_DISAGREEMENT.value


# ==========================================================================
# 13. the validator's declared structure EQUALS the schema document
# ==========================================================================


def test_t6_schema_and_validator_agree_on_closed_vocabularies():
    """The dependency-free validator and the schema document cannot drift apart."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    definitions = schema["$defs"]

    def resolve(node):
        if "$ref" in node:
            return definitions[node["$ref"].rsplit("/", 1)[-1]]
        return node

    variants = [resolve(variant) for variant in schema["oneOf"]]
    kinds = {variant["properties"]["record_kind"]["const"] for variant in variants}
    assert kinds == set(faults.RECORD_KINDS)

    fields = {
        "FAULT_SPEC": faults.FAULT_SPEC_FIELDS,
        "FAULT_EVENT": faults.FAULT_EVENT_FIELDS,
        "INJECTION_RECORD": faults.INJECTION_RECORD_FIELDS,
        "RECOVERY_ASSESSMENT": faults.RECOVERY_ASSESSMENT_FIELDS,
    }
    for variant in variants:
        kind = variant["properties"]["record_kind"]["const"]
        if kind == "FAULT_COVERAGE_REGISTER":
            continue
        assert variant["additionalProperties"] is False
        assert set(variant["required"]) == set(variant["properties"])
        assert set(variant["properties"]) - {"record_kind"} == set(fields[kind])

    register_variant = next(
        resolve(variant)
        for variant in schema["oneOf"]
        if resolve(variant)["properties"]["record_kind"]["const"] == "FAULT_COVERAGE_REGISTER"
    )
    assert register_variant["additionalProperties"] is False
    assert set(register_variant["required"]) == set(register_variant["properties"])
    assert set(register_variant["properties"]) - {"record_kind"} == set(faults.COVERAGE_REGISTER_FIELDS)

    # closed vocabularies, exactly as the module declares them
    assert set(definitions["faultClass"]["enum"]) == set(faults.FAULT_CLASSES)
    assert set(definitions["injectionKind"]["enum"]) == set(faults.INJECTION_KINDS)
    assert set(definitions["injectionPoint"]["enum"]) == set(faults.INJECTION_POINTS)
    assert set(definitions["availability"]["enum"]) == set(faults.AVAILABILITY_VALUES)
    assert faults.HARNESS_FAILED_INJECTION_POINT in set(definitions["injectionPoint"]["enum"])

    # each coverage array carries its own closed register enum, and their union is
    # exactly the declared register vocabulary (pairwise disjoint by construction).
    entry_registers = {
        "harnessed": (faults.HARNESSED, definitions["harnessedEntry"]),
        "not_yet_harnessed": (faults.NOT_YET_HARNESSED, definitions["notYetHarnessedEntry"]),
        "unreachable_today": (faults.UNREACHABLE_TODAY, definitions["unreachableTodayEntry"]),
    }
    collected = set()
    for name, (register, definition) in entry_registers.items():
        assert definition["additionalProperties"] is False
        assert set(definition["required"]) == set(definition["properties"])
        assert definition["properties"]["register"] == {"enum": [register]}
        collected.add(register)
    assert collected == set(faults.FAULT_REGISTERS)

    # strict-closed walk: every object node is closed and required at every level.
    # The object-node set is asserted non-vacuous first, so an empty or broken walk
    # cannot make this pass by seeing nothing.
    object_nodes = {
        path for path, node in _walk_schema(schema) if node.get("type") == "object"
    }
    assert {
        f"$.$defs.{name}"
        for name in (
            "faultSpec", "faultEvent", "injectionRecord", "recoveryAssessment",
            "faultCoverageRegister", "predicateResult", "harnessedEntry",
            "notYetHarnessedEntry", "unreachableTodayEntry",
        )
    } <= object_nodes

    strictness: list[str] = []
    for path, node in _walk_schema(schema):
        if node.get("type") == "object" and node.get("additionalProperties") is not False:
            strictness.append(f"{path}: object subschema is not strict-closed")
        if node.get("type") == "object" and set(node.get("required", ())) != set(node.get("properties", {})):
            strictness.append(f"{path}: required does not cover every property")
        if "patternProperties" in node:
            strictness.append(f"{path}: patternProperties weakens strict closure")
        unsupported = set(node) - _SUPPORTED_SCHEMA_KEYWORDS
        if unsupported:
            strictness.append(f"{path}: unsupported keywords {sorted(unsupported)}")
    assert strictness == []


_SUPPORTED_SCHEMA_KEYWORDS = {
    "$schema", "$id", "$comment", "$defs", "$ref", "title", "description",
    "oneOf", "anyOf", "type", "const", "enum", "required", "properties",
    "additionalProperties", "items", "minItems", "minLength", "minimum", "pattern",
}


def _walk_schema(node, path="$"):
    if isinstance(node, dict):
        yield path, node
        for key, value in node.items():
            if key in {"properties", "$defs"} and isinstance(value, dict):
                for name, sub in value.items():
                    yield from _walk_schema(sub, f"{path}.{key}.{name}")
            elif isinstance(value, dict):
                yield from _walk_schema(value, f"{path}.{key}")
            elif isinstance(value, list):
                for index, sub in enumerate(value):
                    yield from _walk_schema(sub, f"{path}.{key}[{index}]")
    elif isinstance(node, list):
        for index, sub in enumerate(node):
            yield from _walk_schema(sub, f"{path}[{index}]")
