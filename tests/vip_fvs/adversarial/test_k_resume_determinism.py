"""F5 adversarial lane: restart/resume determinism at the software-contract level.

Authority attacked: ``vip_fvs.coordinator.run_multi_source`` plus the persistent
generation it resumes (``persistent_local_index`` storage/indexer lifecycle).

Each test states the *safe* behaviour first.  Tests marked
``xfail(strict=True)`` are **confirmed product defects** pinned with an exact
reason: they are expected to fail today and will fail the suite (strict xpass)
the moment product code is fixed, forcing the pin to be revisited.  No assertion
below was weakened to reach green.

Everything here is tiny and synthetic: at most two short 64x48 synthetic clips
per test, a deterministic fake embedder, no network, no model, no archive media.
"""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer
from persistent_local_index.model_space import load_manifest
from persistent_local_index.storage import (
    WriterLock,
    connect_db,
    generation_paths,
    read_committed_counts,
)
from persistent_local_index.tests.conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_semantic_space,
    requires_ffmpeg,
    synth_video,
)
from vip_fvs.coordinator import MultiSourceRequest, run_multi_source
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime, fake_runtime
from vip_fvs.retrieval_adapter import (
    fake_image_embedder,
    fake_semantic_space,
    fake_text_embedder,
)
from vip_fvs.source_adapter import inventory_source

pytestmark = requires_ffmpeg

ROW_WIDTH = 768 * 4
#: Comfortably above the default 4.5 s sampling interval, so each source has
#: more than one sample row and duplicate-row regressions are visible.
CLIP_SECONDS = 6.0
CLIP_FPS = 5


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def _policy(revision: str, tag: str) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=f"policy_k_{tag}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


def _runtime(image_embedder, space=None) -> CheckedLocalSemanticRuntime:
    """A checked runtime over the caller's image embedder.  Same space by default."""
    return CheckedLocalSemanticRuntime(
        image_embedder=image_embedder,
        text_embedder=fake_text_embedder,
        semantic_space=space or fake_semantic_space(),
        fake=True,
        runtime_identity="k-falsification/1",
    )


def _binding(
    tmp_path: Path,
    name: str,
    revision: str,
    *,
    colour: str,
    tag: str,
    seconds: float = CLIP_SECONDS,
):
    """Inventory one tiny synthetic source under an ALLOW discovery policy."""
    path = synth_video(
        tmp_path / "media" / name, colour=colour, seconds=seconds, fps=CLIP_FPS
    )
    return inventory_source(
        path,
        tmp_path / f"inventory-{tag}",
        _policy(revision, tag),
        revision_id=revision,
    )


def _request(bindings, index_root: Path, ref: str, *, runtime=None, run_dir=None,
             top_k: int = 10) -> MultiSourceRequest:
    return MultiSourceRequest(
        sources=tuple(bindings),
        query="k resume query",
        index_root=Path(index_root),
        invocation_ref=ref,
        runtime=runtime or fake_runtime(),
        top_k=top_k,
        run_dir=run_dir,
    )


def _generation(index_root: Path, generation_id: str):
    return generation_paths(Path(index_root) / "generations" / generation_id)


def _assert_generation_consistent(generation) -> tuple[int, int]:
    """The persisted generation must agree with itself end to end."""
    conn = connect_db(generation)
    try:
        rows, byte_count = read_committed_counts(conn)
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert byte_count == rows * ROW_WIDTH, (byte_count, rows)
        assert generation.vectors.stat().st_size == byte_count
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == rows
        assert load_manifest(generation.manifest)["committed_rows"] == rows
    finally:
        conn.close()
    return rows, byte_count


def _object(conn, sha: str):
    row = conn.execute(
        "SELECT state, active, row_start, row_end FROM source_objects WHERE source_sha256=?",
        (sha,),
    ).fetchone()
    return None if row is None else tuple(row)


def _sample_rows(conn, sha: str) -> tuple[int, int]:
    """``(total, active)`` persisted sample rows for one content digest."""
    total = conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=?", (sha,)
    ).fetchone()[0]
    active = conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=? AND active=1", (sha,)
    ).fetchone()[0]
    return int(total), int(active)


def _snapshot(root: Path) -> set[Path]:
    root = Path(root)
    if not root.exists():
        return set()
    return {path.relative_to(root) for path in root.rglob("*")}


def _staging_leftovers(generation) -> list[Path]:
    return [path for path in generation.staging.rglob("*") if path.is_file()]


# ==========================================================================
# Claim 1 -- interrupted-run resume
# ==========================================================================


def test_interrupted_midrun_resume_creates_no_duplicate_rows(tmp_path: Path):
    """A hard interruption between sources must not corrupt or duplicate the index.

    The abort is raised as ``KeyboardInterrupt`` on the second embedder call, so
    it is a process/operation abort (``indexer`` catches ``Exception`` per
    source, not ``BaseException``) rather than the ordinary per-source failure
    already covered by ``test_source_lifecycle.py``.
    """
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    b = _binding(tmp_path, "b.mp4", "rev-b", colour="blue", tag="b")
    index_root = tmp_path / "index"
    base = make_image_embedder()
    calls = {"n": 0}

    def aborting(paths):
        calls["n"] += 1
        if calls["n"] == 2:
            raise KeyboardInterrupt("interrupted while embedding the second source")
        return base(paths)

    with pytest.raises(KeyboardInterrupt):
        run_multi_source(_request((a, b), index_root, "run-1/attempt-1",
                                  runtime=_runtime(aborting)))

    generation = _generation(index_root, _spec_generation_id())
    # the first source was committed before the abort; the second never committed
    assert len(base.calls) == 1, "only the first source may have been embedded"
    rows, _ = _assert_generation_consistent(generation)
    assert rows > 0
    conn = connect_db(generation)
    try:
        assert _object(conn, a.source_sha256)[0] == "COMPLETE"
        assert _object(conn, b.source_sha256) is None, "aborted source left a row"
        assert _sample_rows(conn, b.source_sha256) == (0, 0)
    finally:
        conn.close()
    assert _staging_leftovers(generation) == [], "aborted run left staging behind"

    resumed = run_multi_source(_request((a, b), index_root, "run-1/attempt-2",
                                        runtime=_runtime(base)))
    assert resumed.complete is True
    assert [(s.revision_id, s.disposition) for s in resumed.sources] == [
        ("rev-a", "SKIPPED_UNCHANGED"),
        ("rev-b", "INDEXED"),
    ]
    assert [s.error for s in resumed.sources] == [None, None]
    assert len(base.calls) == 2, "resume re-embedded the unchanged source"

    rows, _ = _assert_generation_consistent(generation)
    conn = connect_db(generation)
    try:
        spans = {}
        for binding in (a, b):
            state, active, row_start, row_end = _object(conn, binding.source_sha256)
            assert (state, active) == ("COMPLETE", 1)
            assert row_end > row_start
            assert _sample_rows(conn, binding.source_sha256) == (row_end - row_start,
                                                                 row_end - row_start)
            spans[binding.revision_id] = (row_start, row_end)
        # the two resumed sources partition the committed rows exactly:
        # no duplicated, overlapping, or missing sample rows
        assert spans["rev-a"] == (0, spans["rev-a"][1])
        assert spans["rev-b"][0] == spans["rev-a"][1]
        assert spans["rev-b"][1] == rows
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == rows
    finally:
        conn.close()
    assert {hit.source_revision_id for hit in resumed.hits} == {"rev-a", "rev-b"}


def _spec_generation_id() -> str:
    from persistent_local_index.model_space import build_generation_spec

    return build_generation_spec(fake_semantic_space()).generation_id


def test_interrupted_append_tail_is_reconciled_on_resume(tmp_path: Path):
    """Crash between vector fsync and the SQLite commit must not corrupt rows.

    The interruption writes the uncommitted vector tail exactly as the real
    append path does (fsync'd bytes, no transaction), then aborts.  Resume must
    truncate the tail, append the source once, and leave counts aligned.
    """
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    generation_id = _spec_generation_id()
    generation = _generation(index_root, generation_id)
    real_append = indexer.append_source_segment
    state = {"armed": True}

    def crash_after_fsync(paths, conn, **kwargs):
        if state["armed"]:
            state["armed"] = False
            tail = b"\x00" * (len(kwargs["samples"]) * ROW_WIDTH)
            with paths.vectors.open("ab") as handle:
                handle.write(tail)
                handle.flush()
                os.fsync(handle.fileno())
            raise KeyboardInterrupt("interrupted between vector fsync and commit")
        return real_append(paths, conn, **kwargs)

    indexer.append_source_segment = crash_after_fsync
    try:
        with pytest.raises(KeyboardInterrupt):
            run_multi_source(_request((a,), index_root, "run-1/attempt-1"))
    finally:
        indexer.append_source_segment = real_append

    # The crash artifact: fsync'd bytes beyond the committed length.
    assert generation.vectors.stat().st_size > 0
    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn) == (0, 0)
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
        assert _object(conn, a.source_sha256)[0] == "IN_PROGRESS"
    finally:
        conn.close()

    resumed = run_multi_source(_request((a,), index_root, "run-1/attempt-2"))
    assert resumed.complete is True
    assert resumed.sources[0].disposition == "INDEXED"

    rows, byte_count = _assert_generation_consistent(generation)
    assert byte_count == rows * ROW_WIDTH, "uncommitted tail survived resume"
    conn = connect_db(generation)
    try:
        state_, active, row_start, row_end = _object(conn, a.source_sha256)
        assert (state_, active) == ("COMPLETE", 1)
        assert row_start == 0 and row_end == rows
    finally:
        conn.close()
    assert {hit.source_sha256 for hit in resumed.hits} == {a.source_sha256}


def test_source_becoming_unreadable_midrun_fails_closed_then_resumes(tmp_path: Path):
    """A source that vanishes mid-run must abort visibly and resume cleanly."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    b = _binding(tmp_path, "b.mp4", "rev-b", colour="blue", tag="b")
    index_root = tmp_path / "index"
    saved = b.source_path.read_bytes()
    base = make_image_embedder()
    fired = {"n": 0}

    def vanish_second_source(paths):
        if fired["n"] == 0:
            fired["n"] = 1
            b.source_path.unlink()
        return base(paths)

    with pytest.raises(ValueError, match="SOURCE_UNREADABLE_AFTER_INDEX"):
        run_multi_source(_request((a, b), index_root, "run-1/attempt-1",
                                  runtime=_runtime(vanish_second_source)))
    assert fired["n"] == 1

    # The readable source was committed before the abort and must stay intact.
    generation = _generation(index_root, _spec_generation_id())
    rows, _ = _assert_generation_consistent(generation)
    assert rows > 0
    conn = connect_db(generation)
    try:
        assert _object(conn, a.source_sha256)[0] == "COMPLETE"
        assert _sample_rows(conn, b.source_sha256) == (0, 0)
    finally:
        conn.close()

    b.source_path.write_bytes(saved)
    resumed = run_multi_source(_request((a, b), index_root, "run-1/attempt-2",
                                        runtime=_runtime(make_image_embedder())))
    assert resumed.complete is True
    assert [s.disposition for s in resumed.sources] == ["SKIPPED_UNCHANGED", "INDEXED"]
    rows, _ = _assert_generation_consistent(generation)
    conn = connect_db(generation)
    try:
        assert _sample_rows(conn, a.source_sha256)[1] == _object(conn, a.source_sha256)[3]
        assert _sample_rows(conn, b.source_sha256)[1] > 0
    finally:
        conn.close()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "indexer.py:162-169 (COMPLETE-resume branch) never calls "
        "_supersede_unreferenced_objects, so a crash after append_source_segment "
        "commits a new digest for a path -- but before the location+supersede "
        "transaction -- permanently leaves the previous digest COMPLETE/active "
        "with no source_locations reference.  The next run moves the location "
        "(reporting the misleading disposition REUSED_DUPLICATE for a same-path "
        "content change) and run_multi_source then aborts with "
        "UNKNOWN_PERSISTED_SOURCE_PROVENANCE (coordinator.py:244) because the "
        "orphan rows have no location-derived revision."
    ),
)
def test_crash_after_commit_does_not_orphan_the_previous_digest(tmp_path: Path):
    """Resume after a post-commit crash must not leave unreferenced active rows."""
    path = tmp_path / "media" / "a.mp4"
    red = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a1")
    first = run_multi_source(_request((red,), tmp_path / "index", "run-1/attempt-1"))
    assert first.complete is True
    old_sha = red.source_sha256

    synth_video(path, colour="green", seconds=CLIP_SECONDS, fps=CLIP_FPS)
    green = inventory_source(
        path, tmp_path / "inventory-a2", _policy("rev-a", "a2"), revision_id="rev-a"
    )
    assert green.source_sha256 != old_sha

    real_append = indexer.append_source_segment

    def crash_after_commit(paths, conn, **kwargs):
        outcome = real_append(paths, conn, **kwargs)
        raise KeyboardInterrupt("crash after commit, before location/supersede")

    indexer.append_source_segment = crash_after_commit
    try:
        with pytest.raises(KeyboardInterrupt):
            run_multi_source(_request((green,), tmp_path / "index", "run-2/attempt-1"))
    finally:
        indexer.append_source_segment = real_append

    generation = _generation(tmp_path / "index", first.generation_id)
    _assert_generation_consistent(generation)

    # Safe behaviour: the second run over the same sources reports a result and
    # the orphaned previous digest is superseded / inactive.
    second = run_multi_source(_request((green,), tmp_path / "index", "run-3/attempt-1"))
    conn = connect_db(generation)
    try:
        assert _object(conn, old_sha)[:2] == ("SUPERSEDED", 0)
        assert _sample_rows(conn, old_sha)[1] == 0
    finally:
        conn.close()
    assert {hit.source_sha256 for hit in second.hits} == {green.source_sha256}


@pytest.mark.xfail(
    strict=True,
    reason=(
        "indexer.py:24-26 documents a post-commit thumbnail failure as 'a "
        "regenerable cache defect', but the COMPLETE-resume branch "
        "(indexer.py:162-169) returns before any thumbnail work, so a crash "
        "during _publish_thumbnails is never repaired: samples.thumbnail_relpath "
        "stays permanently unpublished and every later query reports "
        "thumbnail_status=MISSING.  The state is permanent, not regenerable."
    ),
)
def test_post_commit_thumbnail_interruption_is_repaired_on_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A post-commit thumbnail loss must be repaired by a later run."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    real_publish = indexer._publish_thumbnails
    state = {"armed": True}

    def crash_before_publish(generation, row_start, staged):
        if state["armed"]:
            state["armed"] = False
            raise KeyboardInterrupt("interrupted during thumbnail publication")
        return real_publish(generation, row_start, staged)

    monkeypatch.setattr(indexer, "_publish_thumbnails", crash_before_publish)
    with pytest.raises(KeyboardInterrupt):
        run_multi_source(_request((a,), index_root, "run-1/attempt-1"))

    generation = _generation(index_root, _spec_generation_id())
    conn = connect_db(generation)
    try:
        assert _object(conn, a.source_sha256)[0] == "COMPLETE"
        relpaths = [
            row[0]
            for row in conn.execute(
                "SELECT thumbnail_relpath FROM samples WHERE source_sha256=?",
                (a.source_sha256,),
            )
        ]
    finally:
        conn.close()
    assert relpaths
    assert [rel for rel in relpaths if (generation.root / rel).is_file()] == []

    resumed = run_multi_source(_request((a,), index_root, "run-1/attempt-2"))
    assert resumed.complete is True
    assert resumed.sources[0].disposition == "SKIPPED_UNCHANGED"

    # Safe behaviour: every committed sample row has its published thumbnail.
    missing = [rel for rel in relpaths if not (generation.root / rel).is_file()]
    assert missing == [], f"unpublished thumbnails after resume: {missing}"


# ==========================================================================
# Claim 2 -- writer-lock serialization
# ==========================================================================


def test_second_concurrent_writer_is_refused_without_corrupting_state(tmp_path: Path):
    """A concurrent writer attempt is refused, bounded, and non-destructive."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    first = run_multi_source(_request((a,), index_root, "run-1/attempt-1"))
    assert first.complete is True
    generation = _generation(index_root, first.generation_id)

    conn = connect_db(generation)
    try:
        before = read_committed_counts(conn)
        samples_before = conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0]
    finally:
        conn.close()

    started = time.monotonic()
    with WriterLock(generation.lock):
        refused = run_multi_source(_request((a,), index_root, "run-2/attempt-1"))
    elapsed = time.monotonic() - started

    assert elapsed < 20.0, "second writer must fail closed, not block indefinitely"
    assert refused.complete is False
    assert all(source.disposition == "FAILED" for source in refused.sources)
    assert all("CONCURRENT_WRITER" in (source.error or "") for source in refused.sources), [
        source.error for source in refused.sources
    ]

    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn) == before
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == samples_before
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        conn.close()
    _assert_generation_consistent(generation)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "index_inputs (indexer.py:355) calls open_or_create_generation BEFORE "
        "acquiring WriterLock (indexer.py:356).  open_or_create_generation writes "
        "manifest.json, creates index.sqlite, runs schema DDL and commits "
        "generation_state (storage.py:166-192) with no lock held, so a refused "
        "second writer still creates/mutates generation state before it fails.  "
        "The documented 'exactly one writer for the whole indexing invocation' "
        "boundary does not cover generation open."
    ),
)
def test_refused_second_writer_leaves_the_generation_untouched(tmp_path: Path):
    """A writer refused by the lock must not have created generation state."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    generation = _generation(index_root, _spec_generation_id())
    generation.root.mkdir(parents=True, exist_ok=True)
    generation.lock.touch()

    with WriterLock(generation.lock):
        refused = run_multi_source(_request((a,), index_root, "run-1/attempt-1"))
        assert refused.complete is False
        assert "CONCURRENT_WRITER" in (refused.sources[0].error or "")

        # Safe behaviour: the refused writer created no generation artifacts.
        assert generation.manifest.is_file() is False
        assert generation.database.is_file() is False


# ==========================================================================
# Claim 3 -- partial-source failure accounting across a restart
# ==========================================================================


def test_source_failed_on_run_one_is_indexed_and_row_aligned_on_run_two(tmp_path: Path):
    """A source failing at the embedder on run 1 is honestly re-indexed on run 2."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    b = _binding(tmp_path, "b.mp4", "rev-b", colour="blue", tag="b")
    index_root = tmp_path / "index"
    base = make_image_embedder()
    b_prefix = b.source_sha256[:16]
    fail = {"b": True}

    def embedder(paths):
        if fail["b"] and any(b_prefix in str(path) for path in paths):
            raise RuntimeError("synthetic embedder unavailable for rev-b")
        return base(paths)

    first = run_multi_source(_request((b, a), index_root, "run-1/attempt-1",
                                      runtime=_runtime(embedder)))
    assert first.complete is False
    assert [(s.revision_id, s.disposition) for s in first.sources] == [
        ("rev-a", "INDEXED"),
        ("rev-b", "FAILED"),
    ]
    assert "synthetic embedder unavailable for rev-b" in (first.sources[1].error or "")

    generation = _generation(index_root, first.generation_id)
    conn = connect_db(generation)
    try:
        assert _object(conn, b.source_sha256)[0] == "FAILED"
        assert _object(conn, b.source_sha256)[1] == 0
        assert _sample_rows(conn, b.source_sha256) == (0, 0)
    finally:
        conn.close()

    fail["b"] = False
    second = run_multi_source(_request((b, a), index_root, "run-1/attempt-2",
                                       runtime=_runtime(embedder)))
    assert second.complete is True
    assert [(s.revision_id, s.disposition) for s in second.sources] == [
        ("rev-a", "SKIPPED_UNCHANGED"),
        ("rev-b", "INDEXED"),
    ]
    assert [s.error for s in second.sources] == [None, None]
    assert len(base.calls) == 2, "a skipped source must not be re-embedded"

    rows, _ = _assert_generation_consistent(generation)
    conn = connect_db(generation)
    try:
        state, active, row_start, row_end = _object(conn, b.source_sha256)
        assert (state, active) == ("COMPLETE", 1)
        assert _sample_rows(conn, b.source_sha256) == (row_end - row_start, row_end - row_start)
        assert _sample_rows(conn, a.source_sha256)[1] == _object(conn, a.source_sha256)[3]
    finally:
        conn.close()

    # persisted rows for the retried source are the embeddings of its own frames
    vectors = np.frombuffer(generation.vectors.read_bytes(), dtype="<f4").reshape(rows, 768)
    expected = np.stack([deterministic_vector(d) for d in base.digests[-1]])
    assert np.allclose(vectors[row_start:row_end], expected, atol=1e-6)
    assert {hit.source_revision_id for hit in second.hits} == {"rev-a", "rev-b"}


@pytest.mark.xfail(
    strict=True,
    reason=(
        "F5-07 WAS FIXED by repair R5: a source whose bytes changed and whose "
        "re-index FAILED is now reported with the documented per-source FAILED "
        "disposition, and the run RETURNS instead of aborting with "
        "UNKNOWN_PERSISTED_SOURCE_PROVENANCE.  This pin still XFAILs for a "
        "DIFFERENT and deliberately deferred reason: post-repair the coordinator "
        "WITHHOLDS the retained previous digest's hits, counting them in "
        "MultiSourceResult.excluded_unattributed_hits, rather than returning "
        "them -- so this body's assertion that the old digest's rows are still "
        "returned does not hold.  Withholding is the conservative choice, because "
        "the request binding names the NEW digest and did not produce those rows. "
        "Whether a retained previous digest should instead be attributed to the "
        "same logical source is an open design question recorded as DEF-12, not a "
        "restored defect."
    ),
)
def test_changed_source_that_fails_on_run_two_is_reported_not_aborted(tmp_path: Path):
    """A changed-then-failed source must report FAILED while old rows stay live."""
    path = tmp_path / "media" / "a.mp4"
    first_binding = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a1")
    index_root = tmp_path / "index"
    first = run_multi_source(_request((first_binding,), index_root, "run-1/attempt-1"))
    assert first.complete is True
    old_sha = first_binding.source_sha256
    generation = _generation(index_root, first.generation_id)

    synth_video(path, colour="green", seconds=CLIP_SECONDS, fps=CLIP_FPS)
    changed = inventory_source(
        path, tmp_path / "inventory-a2", _policy("rev-a", "a2"), revision_id="rev-a"
    )
    assert changed.source_sha256 != old_sha

    def dead(paths):
        raise RuntimeError("synthetic embedder unavailable")

    second = run_multi_source(_request((changed,), index_root, "run-2/attempt-1",
                                       runtime=_runtime(dead)))
    assert second.complete is False
    assert second.sources[0].disposition == "FAILED"
    assert "synthetic embedder unavailable" in (second.sources[0].error or "")
    # the still-active previous revision remains searchable and correctly attributed
    assert {hit.source_sha256 for hit in second.hits} == {old_sha}

    conn = connect_db(generation)
    try:
        assert _object(conn, old_sha)[:2] == ("COMPLETE", 1)
        assert _sample_rows(conn, old_sha)[1] > 0
        assert _object(conn, changed.source_sha256)[:2] == ("FAILED", 0)
        assert _sample_rows(conn, changed.source_sha256) == (0, 0)
    finally:
        conn.close()


def test_changed_source_recovers_on_the_next_successful_run(tmp_path: Path):
    """A failed retry is reported, not aborted; the next working run supersedes."""
    path = tmp_path / "media" / "a.mp4"
    first_binding = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a1")
    index_root = tmp_path / "index"
    first = run_multi_source(_request((first_binding,), index_root, "run-1/attempt-1"))
    assert first.complete is True
    old_sha = first_binding.source_sha256
    generation = _generation(index_root, first.generation_id)

    synth_video(path, colour="green", seconds=CLIP_SECONDS, fps=CLIP_FPS)
    changed = inventory_source(
        path, tmp_path / "inventory-a2", _policy("rev-a", "a2"), revision_id="rev-a"
    )
    assert changed.source_sha256 != old_sha
    assert first.hits, "the first run must return the hits it indexed"
    assert {hit.source_revision_id for hit in first.hits} == {"rev-a"}

    def dead(paths):
        raise RuntimeError("synthetic embedder unavailable")

    conn = connect_db(generation)
    try:
        old_rows = _object(conn, old_sha)[3]
    finally:
        conn.close()
    assert old_rows > 0

    # A failed re-index is an ordinary per-source failure: run_multi_source must
    # RETURN with the source accounted FAILED instead of aborting the invocation.
    failed = run_multi_source(_request((changed,), index_root, "run-2/attempt-1",
                                       runtime=_runtime(dead)))
    assert failed.complete is False
    assert failed.sources[0].disposition == "FAILED"
    assert "synthetic embedder unavailable" in (failed.sources[0].error or "")
    # The previous digest's rows are still live in storage, but they must never be
    # mis-attributed to the changed source: they are withheld and counted.
    assert failed.hits == (), (
        "a hit from the superseded digest was attributed to the failed source: "
        f"{[(hit.source_sha256, hit.source_revision_id) for hit in failed.hits]}"
    )
    assert failed.excluded_unattributed_hits == old_rows, (
        "the previous digest's live rows must be withheld and counted, not returned: "
        f"excluded={failed.excluded_unattributed_hits} old_rows={old_rows}"
    )

    # the failed retry is an ordinary lifecycle state: the previous digest is
    # still COMPLETE/active at the location and the new digest is FAILED/inactive
    conn = connect_db(generation)
    try:
        assert _object(conn, old_sha)[:2] == ("COMPLETE", 1)
        assert _sample_rows(conn, old_sha)[1] > 0
        assert _object(conn, changed.source_sha256)[:2] == ("FAILED", 0)
        assert _sample_rows(conn, changed.source_sha256) == (0, 0)
        assert conn.execute(
            "SELECT source_sha256 FROM source_locations WHERE path=?", (str(path),)
        ).fetchone()[0] == old_sha
    finally:
        conn.close()

    recovered = run_multi_source(_request((changed,), index_root, "run-3/attempt-1",
                                          runtime=_runtime(make_image_embedder())))
    assert recovered.complete is True
    assert recovered.sources[0].disposition == "INDEXED"
    assert recovered.excluded_unattributed_hits == 0, (
        "the superseded digest was still returned after the new content committed"
    )

    rows, _ = _assert_generation_consistent(generation)
    conn = connect_db(generation)
    try:
        new_state, new_active, row_start, row_end = _object(conn, changed.source_sha256)
        assert (new_state, new_active) == ("COMPLETE", 1)
        assert row_start == old_rows, "new content must append after the old rows"
        assert row_end == rows
        assert _object(conn, old_sha)[:2] == ("SUPERSEDED", 0)
        assert _sample_rows(conn, old_sha)[1] == 0
        assert _sample_rows(conn, changed.source_sha256)[1] == row_end - row_start
    finally:
        conn.close()
    assert {hit.source_sha256 for hit in recovered.hits} == {changed.source_sha256}
    assert {hit.source_revision_id for hit in recovered.hits} == {"rev-a"}


# ==========================================================================
# Claim 4 -- ordering determinism
# ==========================================================================


def test_source_ordering_is_byte_identical_across_input_permutations(tmp_path: Path):
    """``result.sources`` byte order is canonical, not input/enumeration order."""
    bindings = {
        revision: _binding(tmp_path, f"{revision}.mp4", revision, colour=colour,
                           tag=revision, seconds=1.0)
        for revision, colour in (("rev-c", "red"), ("rev-a", "blue"), ("rev-b", "green"))
    }
    media = tmp_path / "media"
    enumerated = tuple(bindings[name[: -len(".mp4")]] for name in os.listdir(media))
    shuffled = list(enumerated)
    random.Random(20260925).shuffle(shuffled)
    permutations = [
        enumerated,
        tuple(reversed(enumerated)),
        tuple(shuffled),
    ]

    dumps: list[str] = []
    for index, permutation in enumerate(permutations):
        # identical invocation_ref/query/top_k: only the input tuple order varies
        result = run_multi_source(
            _request(permutation, tmp_path / f"index-{index}", "run-canonical/attempt-1")
        )
        assert result.complete is True
        assert [source.revision_id for source in result.sources] == ["rev-a", "rev-b", "rev-c"]
        dumps.append(json.dumps([source.to_dict() for source in result.sources],
                                sort_keys=True))
    assert len(set(dumps)) == 1, "result.sources ordering depends on input order"
    assert len({json.loads(dump)[0]["generation_id"] for dump in dumps}) == 1


# ==========================================================================
# Claim 5 -- generation identity
# ==========================================================================


def test_same_space_resumes_one_generation_and_other_space_never_reuses_rows(
    tmp_path: Path,
):
    """Same space -> same generation_id; other space -> different identity, no reuse."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    first = run_multi_source(_request((a,), index_root, "run-1/attempt-1",
                                      runtime=fake_runtime()))
    assert first.complete is True
    generation = _generation(index_root, first.generation_id)
    rows, _ = _assert_generation_consistent(generation)

    repeated = run_multi_source(_request((a,), index_root, "run-2/attempt-1",
                                         runtime=fake_runtime()))
    assert repeated.generation_id == first.generation_id
    assert repeated.space_id == first.space_id
    assert repeated.sources[0].disposition == "SKIPPED_UNCHANGED"
    rows_again, _ = _assert_generation_consistent(generation)
    assert rows_again == rows, "same-space re-run created rows"

    other_space = make_semantic_space(
        model_identity="other/local-model", frozen_revision="other-revision"
    )
    other = run_multi_source(_request((a,), index_root, "run-3/attempt-1",
                                      runtime=_runtime(fake_image_embedder, other_space)))
    assert other.generation_id != first.generation_id
    assert other.space_id != first.space_id
    assert other.complete is False
    assert other.hits == (), "rows from the old generation were reused"
    assert all(source.disposition == "FAILED" for source in other.sources)
    assert all("SEMANTIC_SPACE_MISMATCH" in (source.error or "")
               for source in other.sources), [source.error for source in other.sources]
    assert all(source.generation_id == other.generation_id for source in other.sources)

    # the old generation is untouched by the refused different-space run
    rows_after, _ = _assert_generation_consistent(generation)
    assert rows_after == rows
    conn = connect_db(generation)
    try:
        assert _object(conn, a.source_sha256)[:2] == ("COMPLETE", 1)
    finally:
        conn.close()


@pytest.mark.xfail(
    strict=True,
    reason=(
        "open_or_create_generation creates the generation directory tree "
        "(storage.py:166-167) before _reject_sibling_generation_with_other_space "
        "raises (storage.py:180), so a refused different-space run leaves an "
        "orphan generations/<other_id>/{thumbs,staging} tree under the index root."
    ),
)
def test_refused_different_space_run_leaves_no_generation_directory(tmp_path: Path):
    """A fail-closed space mismatch must not litter the index root."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")
    index_root = tmp_path / "index"
    first = run_multi_source(_request((a,), index_root, "run-1/attempt-1"))
    assert first.complete is True

    other_space = make_semantic_space(
        model_identity="other/local-model", frozen_revision="other-revision"
    )
    other = run_multi_source(_request((a,), index_root, "run-2/attempt-1",
                                      runtime=_runtime(fake_image_embedder, other_space)))
    assert other.generation_id != first.generation_id
    assert (index_root / "generations" / other.generation_id).exists() is False


# ==========================================================================
# Claim 6 -- optional invocation receipt
# ==========================================================================


def test_receipt_is_written_only_when_run_dir_is_set(tmp_path: Path):
    """run_dir adds a receipt; run_dir=None adds no second index or truth store."""
    a = _binding(tmp_path, "a.mp4", "rev-a", colour="red", tag="a")

    silent_root = tmp_path / "index-silent"
    silent = run_multi_source(_request((a,), silent_root, "run-1/attempt-1"))
    assert silent.complete is True
    assert silent.manifest_path is None
    added_silent = _snapshot(silent_root)
    added_silent = {p for p in added_silent if not p.name.endswith(("-wal", "-shm"))}
    assert added_silent, "the generation itself must exist"
    assert all(part.parts[0] == "generations" for part in added_silent)
    assert not [
        path for path in silent_root.rglob("*")
        if path.name in {"multisource-result.json", "receipt.json", "run-manifest.json"}
    ]
    assert (silent_root / "generations" / silent.generation_id / "manifest.json").is_file()

    run_dir = tmp_path / "run-receipt"
    receipt_root = tmp_path / "index-receipt"
    recorded = run_multi_source(_request((a,), receipt_root, "run-1/attempt-1",
                                         run_dir=run_dir))
    assert recorded.manifest_path == str(run_dir / "multisource-result.json")
    receipt = run_dir / "multisource-result.json"
    assert receipt.is_file()
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    assert payload["schema"] == "vip_fvs.multisource_result.v1"
    assert payload["generation_id"] == recorded.generation_id
    assert [item["revision_id"] for item in payload["sources"]] == ["rev-a"]
    assert sorted(
        path.relative_to(run_dir) for path in run_dir.rglob("*") if path.is_file()
    ) == [Path("multisource-result.json")]

    added_receipt = _snapshot(receipt_root)
    added_receipt = {p for p in added_receipt if not p.name.endswith(("-wal", "-shm"))}
    assert added_receipt == added_silent, (
        "a receipt run must add nothing under index_root beyond the generation"
    )
    assert not [
        path for path in receipt_root.rglob("*")
        if path.name in {"multisource-result.json", "receipt.json", "run-manifest.json"}
    ]
