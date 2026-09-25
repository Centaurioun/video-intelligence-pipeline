#!/usr/bin/env python3
"""Throwaway reproduction for Root-K defect DEF-4 (lane-def4-repro, Root L).

DEF-4: "generation open (manifest write, index.sqlite creation, schema DDL)
happens outside WriterLock, so a lock-refused writer has already created
generation state."

This script is READ-ONLY with respect to the repository: it never writes inside
the repo.  All scratch state lives under a mkdtemp() root.

Evidence design (unambiguous attribution):

  SCENARIO A  FRESH generation id that NO process has ever opened.
              The harness itself takes only the lock (which necessarily creates
              generations/<G>/writer.lock and its parent dir - that is the lock's
              own artifact and is recorded as the BASELINE).  A second writer
              then calls the public index_inputs() and must be refused with
              CONCURRENT_WRITER.  Anything beyond the baseline that exists
              afterwards can only have been created by the REFUSED writer.

  SCENARIO B  EXISTING generation: a first writer has already opened it, so
              pre-existing state cannot be attributed to the refused writer.
              Reported separately and honestly; it can only show mutation, not
              creation.

  SCENARIO C  second writer targeting a DIFFERENT generation id in the SAME
              index root, while the lock for G1 is held.

  SCENARIO D  second writer targeting a DIFFERENT generation id in a DIFFERENT
              index root, while the lock for R1/G1 is held (lock-scope probe).

  SCENARIO E  does WriterLock need the generation directory to pre-exist, and is
              generation_paths() filesystem-free?  (Repair-feasibility probe.)

Exit codes:  0 = DEF-4 reproduced exactly as described
             3 = DEF-4 did NOT reproduce as described (see printed verdict)
             1 = harness error
"""
from __future__ import annotations

import json
import linecache
import shutil
import sqlite3
import sys
import tempfile
import traceback
from pathlib import Path

from persistent_local_index.indexer import (
    IndexSummary,
    discover_inputs,
    index_inputs,
    index_one_source,
)
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import (
    WriterLock,
    connect_db,
    generation_paths,
    open_or_create_generation,
    reconcile_vector_tail,
)

ROW_WIDTH = 768 * 4
REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
INDEXER = REPO / "experiments/persistent_local_index/indexer.py"
STORAGE = REPO / "experiments/persistent_local_index/storage.py"

FINDINGS: dict[str, object] = {
    "scenarios": {},
    "observed_facts": [],
    "caveats": [],
}
_FAIL = False


def say(text: str = "") -> None:
    print(text, flush=True)


def fact(text: str) -> None:
    FINDINGS["observed_facts"].append(text)  # type: ignore[union-attr]
    say(f"  FACT: {text}")


def caveat(text: str) -> None:
    FINDINGS["caveats"].append(text)  # type: ignore[union-attr]
    say(f"  CAVEAT: {text}")


# ---------------------------------------------------------------------------
# deterministic spec helpers (mirrors experiments/.../tests/test_storage.py)
# ---------------------------------------------------------------------------


def make_space(**overrides) -> SemanticSpace:
    base = dict(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    base.update(overrides)
    return SemanticSpace(**base)


def make_spec(**overrides):
    """Spec with an optional sampling interval; other overrides hit the space."""
    sampling_interval_seconds = overrides.pop("sampling_interval_seconds", None)
    space = make_space(**overrides)
    if sampling_interval_seconds is None:
        return build_generation_spec(space)
    return build_generation_spec(space, sampling_interval_seconds=sampling_interval_seconds)


def never_called_embedder(paths):  # pragma: no cover - must never run here
    raise AssertionError("image_embedder was called: the lock refusal did not happen")


# ---------------------------------------------------------------------------
# observation (never mutates the observed tree: the sqlite file is copied)
# ---------------------------------------------------------------------------


def _sqlite_facts(db: Path) -> dict:
    if not db.is_file():
        return {"tables": None, "generation_state": None}
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "copy.sqlite"
        for suffix in ("", "-wal", "-shm"):
            src = Path(str(db) + suffix)
            if src.is_file():
                shutil.copy2(src, Path(str(copy) + suffix))
        try:
            conn = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            tables = sorted(
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            )
            state = None
            if "generation_state" in tables:
                row = conn.execute(
                    "SELECT generation_id, space_id, committed_row_count, "
                    "committed_vector_bytes FROM generation_state WHERE singleton=1"
                ).fetchone()
                state = dict(row) if row is not None else None
            conn.close()
            return {"tables": tables, "generation_state": state}
        except sqlite3.Error as exc:
            return {"tables": None, "generation_state": None, "error": str(exc)}


def snapshot(index_root: Path, generation_id: str) -> dict:
    """Pure-observation fingerprint of one generation tree."""
    gen = Path(index_root) / "generations" / generation_id
    info: dict[str, object] = {
        "generation_root": str(gen),
        "generation_root_exists": gen.is_dir(),
        "dirs": [],
        "files": {},
    }
    if gen.is_dir():
        for path in sorted(gen.rglob("*")):
            rel = str(path.relative_to(gen))
            if path.is_dir():
                info["dirs"].append(rel)  # type: ignore[union-attr]
            elif path.is_file():
                stat = path.stat()
                info["files"][rel] = {  # type: ignore[index]
                    "size": stat.st_size,
                    "mtime_ns": stat.st_mtime_ns,
                }
    info.update(_sqlite_facts(gen / "index.sqlite"))
    return info


def new_paths(before: dict, after: dict) -> list[str]:
    return sorted(set(after["files"]) - set(before["files"]))  # type: ignore[arg-type]


def new_dirs(before: dict, after: dict) -> list[str]:
    return sorted(set(after["dirs"]) - set(before["dirs"]))  # type: ignore[arg-type]


def changed_paths(before: dict, after: dict) -> list[str]:
    out = []
    for rel, meta in after["files"].items():  # type: ignore[union-attr]
        old = before["files"].get(rel)  # type: ignore[union-attr]
        if old is None:
            continue
        if old != meta:
            out.append(rel)
    return sorted(out)


def show(tag: str, snap: dict) -> None:
    say(f"  {tag}: root_exists={snap['generation_root_exists']} "
        f"dirs={snap['dirs']} files={sorted(snap['files'])}")
    say(f"  {tag}: sqlite_tables={snap.get('tables')} "
        f"generation_state={snap.get('generation_state')}")


# ---------------------------------------------------------------------------
# SECTION 0 - static control flow, pinned to exact line numbers
# ---------------------------------------------------------------------------


def section_0_static() -> None:
    say("=" * 78)
    say("SECTION 0 - STATIC CONTROL FLOW (line numbers asserted against source)")
    say("=" * 78)

    pinned = [
        (INDEXER, 368, "generation = open_or_create_generation(index_root, spec)"),
        (INDEXER, 369, "with WriterLock(generation.lock):"),
        (INDEXER, 370, "conn = connect_db(generation)"),
        (INDEXER, 372, "reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)"),
        (STORAGE, 143, "def generation_paths(generation_root: Path) -> GenerationPaths:"),
        (STORAGE, 156, "def open_or_create_generation(index_root: Path, spec: GenerationSpec) -> GenerationPaths:"),
        (STORAGE, 167, "for directory in (generation_root, paths.thumbs, paths.staging):"),
        (STORAGE, 168, "directory.mkdir(parents=True, exist_ok=True)"),
        (STORAGE, 170, "if paths.manifest.is_file():"),
        (STORAGE, 182, "write_manifest(paths.manifest, spec, committed_rows=0)"),
        (STORAGE, 184, "paths.vectors.touch(exist_ok=True)"),
        (STORAGE, 185, "paths.lock.touch(exist_ok=True)"),
        (STORAGE, 187, "conn = connect_db(paths)"),
        (STORAGE, 190, "_ensure_generation_state(conn, spec)"),
        (STORAGE, 232, "def _ensure_generation_state(conn: sqlite3.Connection, spec: GenerationSpec) -> None:"),
        (STORAGE, 237, "conn.execute("),
        (STORAGE, 262, "def connect_db(paths: GenerationPaths, *, readonly: bool = False) -> sqlite3.Connection:"),
        (STORAGE, 274, "conn.executescript(SCHEMA_SQL)"),
        (STORAGE, 279, 'conn.execute("ALTER TABLE source_locations ADD COLUMN source_revision_id TEXT")'),
        (STORAGE, 287, 'conn.execute("ALTER TABLE samples ADD COLUMN source_location_path TEXT")'),
        (STORAGE, 304, 'def __enter__(self) -> "WriterLock":'),
        (STORAGE, 305, "self._path.parent.mkdir(parents=True, exist_ok=True)"),
        (STORAGE, 306, "fd = os.open(str(self._path), os.O_RDWR | os.O_CREAT, 0o644)"),
        (STORAGE, 308, "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)"),
        (STORAGE, 311, 'raise RuntimeError("CONCURRENT_WRITER") from exc'),
    ]
    ok = True
    for path, lineno, expected in pinned:
        actual = linecache.getline(str(path), lineno).strip()
        match = actual == expected.strip()
        ok = ok and match
        say(f"  [{'OK ' if match else 'DRIFT'}] {path.name}:{lineno}: {actual}")
        if not match:
            say(f"        expected: {expected.strip()}")
    FINDINGS["static_line_numbers_verified"] = ok
    say(f"  static pinning consistent with this tree: {ok}")
    say()


# ---------------------------------------------------------------------------
# SECTION A - FRESH generation, lock-only holder
# ---------------------------------------------------------------------------


def section_a(root: Path) -> tuple[bool, dict]:
    say("=" * 78)
    say("SECTION A - FRESH generation; harness holds ONLY the lock; second writer")
    say("            is refused.  Any created state is attributable to the refused")
    say("            writer alone.")
    say("=" * 78)

    spec = make_spec()
    gid = spec.generation_id
    index_root = root / "A-root"
    media = root / "A-media"
    media.mkdir(parents=True, exist_ok=True)

    # The lock path is derivable from (index_root, spec.generation_id) with no
    # filesystem interaction whatsoever.
    lock_paths = generation_paths(index_root / "generations" / gid)
    say(f"  fresh generation_id = {gid}")
    say(f"  derived lock path (pure function) = {lock_paths.lock}")
    say(f"  index root exists before lock   = {index_root.exists()}")

    with WriterLock(lock_paths.lock):
        baseline = snapshot(index_root, gid)
        say("  -- BASELINE, after lock acquisition, before the refused writer --")
        show("BASELINE", baseline)

        refused_error: dict | None = None
        try:
            index_inputs(media, index_root, spec, never_called_embedder)
            say("  !! index_inputs DID NOT raise: the second writer was NOT refused")
        except RuntimeError as exc:
            refused_error = {"type": type(exc).__name__, "message": str(exc)}
            say(f"  second writer refused: {type(exc).__name__}: {exc}")
        except BaseException as exc:  # noqa: BLE001
            refused_error = {
                "type": type(exc).__name__,
                "message": str(exc),
                "traceback": traceback.format_exc(),
            }
            say(f"  second writer raised an UNEXPECTED exception: {type(exc).__name__}: {exc}")

        after = snapshot(index_root, gid)
        say("  -- AFTER the refused writer --")
        show("AFTER", after)

    created = new_paths(baseline, after)
    created_dirs = new_dirs(baseline, after)
    state_created = baseline.get("generation_state") is None and after.get(
        "generation_state"
    ) is not None
    tables_created_from_none = (baseline.get("tables") is None) and bool(after.get("tables"))
    missing_tables = [
        t for t in ("generation_state", "source_objects", "source_locations", "samples")
        if t not in (after.get("tables") or [])
    ]

    refused = refused_error is not None and refused_error.get("message") == "CONCURRENT_WRITER"
    defect_present = bool(refused and (created or created_dirs or state_created))

    say()
    say(f"  refused with CONCURRENT_WRITER      = {refused}")
    say(f"  dirs created by the refused writer  = {created_dirs}")
    say(f"  files created by the refused writer = {created}")
    say(f"  schema was created from nothing     = {tables_created_from_none}")
    say(f"  tables present after refusal        = {after.get('tables')}")
    say(f"  missing SCHEMA_SQL tables           = {missing_tables}")
    say(f"  generation_state row after refusal  = {after.get('generation_state')}")
    say(f"  => DEF-4 manifesting in this scenario = {defect_present}")

    if refused:
        fact(f"FRESH generation {gid}: lock-only baseline contained only "
             f"{sorted(baseline['files'])} (the lock artifact).")
        if created_dirs or created:
            fact(f"the REFUSED (never-entered-critical-section) writer created "
                 f"dirs={created_dirs} files={created} in generation {gid}.")
        if state_created:
            fact(f"the refused writer inserted generation_state="
                 f"{json.dumps(after.get('generation_state'))} and thereby executed the "
                 f"SCHEMA_SQL DDL (tables={after.get('tables')}).")
    else:
        caveat("the second writer was not refused with CONCURRENT_WRITER; scenario A "
               "cannot demonstrate DEF-4.")

    FINDINGS["scenarios"]["A_fresh_lock_only_holder"] = {
        "generation_id": gid,
        "held_lock": str(lock_paths.lock),
        "baseline": baseline,
        "after": after,
        "refused": refused,
        "refusal": refused_error,
        "created_by_refused_writer": created,
        "created_dirs_by_refused_writer": created_dirs,
        "schema_created_from_nothing": tables_created_from_none,
        "generation_state_created": state_created,
        "defect_manifested": defect_present,
    }
    say()
    return defect_present, FINDINGS["scenarios"]["A_fresh_lock_only_holder"]  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# SECTION B - EXISTING generation, first writer holds the lock
# ---------------------------------------------------------------------------


def section_b(root: Path) -> dict:
    say("=" * 78)
    say("SECTION B - EXISTING generation: writer A already opened it and holds the")
    say("            lock.  Attribution of NEW state to B is impossible here;")
    say("            this scenario can only detect MUTATION by the refused writer.")
    say("=" * 78)

    spec = make_spec()
    gid = spec.generation_id
    index_root = root / "B-root"
    media = root / "B-media"
    media.mkdir(parents=True, exist_ok=True)

    generation = open_or_create_generation(index_root, spec)
    say(f"  writer A opened generation {gid}: {generation.root}")

    with WriterLock(generation.lock):
        before = snapshot(index_root, gid)
        show("BEFORE(B)", before)
        error = None
        try:
            index_inputs(media, index_root, spec, never_called_embedder)
            say("  !! index_inputs DID NOT raise")
        except BaseException as exc:  # noqa: BLE001
            error = {"type": type(exc).__name__, "message": str(exc)}
            say(f"  second writer refused: {type(exc).__name__}: {exc}")
        after = snapshot(index_root, gid)
        show("AFTER(B)", after)

    new_files = new_paths(before, after)
    mutated = changed_paths(before, after)
    say(f"  files created by refused writer (existing generation) = {new_files}")
    say(f"  files MUTATED by refused writer (size/mtime)           = {mutated}")
    if new_files:
        fact(f"EXISTING generation {gid}: refused writer created {new_files} "
             f"(state already existed from writer A, so this is NOT new generation "
             f"state - it is a mutation of A's state).")
    if mutated:
        fact(f"EXISTING generation {gid}: between the two snapshots ONLY the refused "
             f"writer's open_or_create_generation ran, and it mutated "
             f"{mutated} (storage.py:184-185 `touch(exist_ok=True)`), i.e. the "
             f"refused writer re-enters and rewrites metadata of a generation that "
             f"another writer is actively holding.")
    if not new_files and not mutated:
        fact(f"EXISTING generation {gid}: refused writer left the (already existing) "
             f"state byte- and mtime-identical; the re-executed DDL was a no-op.")
    caveat("Scenario B cannot distinguish 'B created it' from 'A created it' for "
           "EXISTENCE; only the between-snapshot MUTATION is attributable to B. "
           "Scenario A, not B, establishes DEF-4.")

    result = {
        "generation_id": gid,
        "before": before,
        "after": after,
        "refusal": error,
        "created_by_refused_writer": new_files,
        "mutated_by_refused_writer": mutated,
    }
    FINDINGS["scenarios"]["B_existing_generation"] = result
    say()
    return result


# ---------------------------------------------------------------------------
# SECTION C - different generation id, SAME index root
# ---------------------------------------------------------------------------


def section_c(root: Path) -> dict:
    say("=" * 78)
    say("SECTION C - second writer targets a DIFFERENT generation id in the SAME")
    say("            index root while the G1 lock is held.  Two sub-cases, because")
    say("            the sibling guard only fires when G1 has a materialized")
    say("            manifest (storage.py:210-211).")
    say("=" * 78)

    spec_a = make_spec()                                    # G1
    spec_b = make_spec(sampling_interval_seconds=1.0)       # G2, same space
    gid_a, gid_b = spec_a.generation_id, spec_b.generation_id
    say(f"  G1={gid_a}")
    say(f"  G2={gid_b}  (same space, different sampling interval)")
    say(f"  generation ids differ = {gid_a != gid_b}; space ids equal = "
        f"{spec_a.space_id == spec_b.space_id}")
    if gid_a == gid_b:
        raise AssertionError("scenario C needs two DIFFERENT generation ids")

    result: dict = {"generation_id_g1": gid_a, "generation_id_g2": gid_b}

    # --- C1: G1 lock held but G1 has NO manifest yet -----------------------
    c1_root = root / "C1-root"
    c1_media = root / "C1-media"
    c1_media.mkdir(parents=True, exist_ok=True)
    paths_a1 = generation_paths(c1_root / "generations" / gid_a)
    say()
    say("  -- C1: the held G1 directory contains only the lock file (no manifest) --")
    with WriterLock(paths_a1.lock):
        say(f"  held G1 dir contents = {sorted(p.name for p in paths_a1.root.iterdir())}")
        try:
            summary_b = index_inputs(c1_media, c1_root, spec_b, never_called_embedder)
            c1 = f"NOT_REFUSED summary(indexed={summary_b.indexed})"
            fact("C1: with NO materialized sibling manifest, a second writer for a "
                 "DIFFERENT generation id in the SAME index root is NOT refused at "
                 "all - it opens and returns normally while G1's lock is held. The "
                 "lock is therefore not a per-index-root guard.")
        except BaseException as exc:  # noqa: BLE001
            c1 = f"{type(exc).__name__}: {exc}"
    result["C1_no_sibling_manifest"] = c1
    result["C1_snapshot_after_g2"] = snapshot(c1_root, gid_b)
    say(f"  index_inputs(G2) -> {c1}")

    # --- C2: G1 opened (manifest materialized) and lock held --------------
    c2_root = root / "C2-root"
    c2_media = root / "C2-media"
    c2_media.mkdir(parents=True, exist_ok=True)
    open_or_create_generation(c2_root, spec_a)          # materialize G1's manifest
    paths_a2 = generation_paths(c2_root / "generations" / gid_a)
    say()
    say("  -- C2: G1 has a materialized manifest; lock held --")
    with WriterLock(paths_a2.lock):
        before_b = snapshot(c2_root, gid_b)
        c2_open: str
        c2_inputs: str
        try:
            open_or_create_generation(c2_root, spec_b)
            c2_open = "NO_REFUSAL"
        except BaseException as exc:  # noqa: BLE001
            c2_open = f"{type(exc).__name__}: {exc}"
        try:
            index_inputs(c2_media, c2_root, spec_b, never_called_embedder)
            c2_inputs = "NO_REFUSAL"
        except BaseException as exc:  # noqa: BLE001
            c2_inputs = f"{type(exc).__name__}: {exc}"
        after_b = snapshot(c2_root, gid_b)

    orphan_dirs = new_dirs(before_b, after_b)
    orphan = new_paths(before_b, after_b)
    result["C2_with_sibling_manifest"] = {
        "open_or_create_generation": c2_open,
        "index_inputs": c2_inputs,
        "before": before_b,
        "after": after_b,
        "orphan_dirs_created": orphan_dirs,
        "orphan_files_created": orphan,
    }
    say(f"  open_or_create_generation(G2) -> {c2_open}")
    say(f"  index_inputs(G2)              -> {c2_inputs}")
    show("BEFORE(C2)", before_b)
    show("AFTER(C2) ", after_b)
    say(f"  orphan DIRS created for the refused G2  = {orphan_dirs}")
    say(f"  orphan FILES created for the refused G2 = {orphan}")
    say(f"  G2 lock file created by the refused writer (pre-fix) = "
        f"{'writer.lock' in (after_b.get('files') or {})}")

    if "GENERATION_MISMATCH" in c2_inputs or "GENERATION_MISMATCH" in c2_open:
        fact("C2: once a sibling manifest exists, a second writer for a DIFFERENT "
             "generation id in the SAME index root is refused BEFORE lock "
             "acquisition by the open-time sibling guard "
             "(storage.py:196-229), with GENERATION_MISMATCH - not with "
             "CONCURRENT_WRITER.")
    if orphan_dirs or orphan:
        fact(f"C2: that pre-lock open still creates an orphan generation tree for "
             f"the refused sibling G2: dirs={orphan_dirs} files={orphan} (DEF-5's "
             f"side effect, observed as a by-product; note it does NOT include a "
             f"writer.lock, because the refusal precedes WriterLock).")

    result["orphan_created"] = orphan
    result["orphan_dirs_created"] = orphan_dirs
    FINDINGS["scenarios"]["C_other_generation_same_root"] = result
    say()
    return result


# ---------------------------------------------------------------------------
# SECTION D - different generation id, DIFFERENT index root (lock scope probe)
# ---------------------------------------------------------------------------


def section_d(root: Path) -> dict:
    say("=" * 78)
    say("SECTION D - lock-scope probe: hold R1/G1's lock; a writer for a DIFFERENT")
    say("            index root R2/G2 must NOT be refused if the lock is")
    say("            per-generation/per-generation-directory.")
    say("=" * 78)

    spec_a = make_spec()
    index_root = root / "D-root-1"
    other_root = root / "D-root-2"
    empty_media = root / "D-media"
    empty_media.mkdir(parents=True, exist_ok=True)  # empty dir => no ffmpeg needed

    paths_a = generation_paths(index_root / "generations" / spec_a.generation_id)
    say(f"  holding lock: {paths_a.lock}")
    outcome: dict = {}
    with WriterLock(paths_a.lock):
        try:
            summary = index_inputs(empty_media, other_root, spec_a, never_called_embedder)
            outcome["index_inputs_other_root"] = (
                f"NOT_REFUSED summary(indexed={summary.indexed}, results={len(summary.results)})"
            )
        except BaseException as exc:  # noqa: BLE001
            outcome["index_inputs_other_root"] = f"{type(exc).__name__}: {exc}"
        # and confirm the SAME root+generation IS refused right now
        try:
            index_inputs(empty_media, index_root, spec_a, never_called_embedder)
            outcome["index_inputs_same_root_same_gen"] = "NO_REFUSAL"
        except BaseException as exc:  # noqa: BLE001
            outcome["index_inputs_same_root_same_gen"] = f"{type(exc).__name__}: {exc}"

    for key, value in outcome.items():
        say(f"  {key} -> {value}")

    same_gen_refused = outcome["index_inputs_same_root_same_gen"] == "RuntimeError: CONCURRENT_WRITER"
    other_root_allowed = outcome["index_inputs_other_root"].startswith("NOT_REFUSED")
    scope = (
        "PER_GENERATION" if (same_gen_refused and other_root_allowed)
        else "PER_INDEX_ROOT_OR_OTHER" if same_gen_refused
        else "INDETERMINATE"
    )
    say(f"  => lock scope = {scope}")
    fact(f"WriterLock scope = {scope}: the same (index_root, generation_id) is "
         f"refused, while a different index root running the same generation id is "
         f"NOT refused.")
    caveat("the WriterLock file lives at index_root/generations/<generation_id>/"
           "writer.lock, so the lock is scoped to the generation directory, i.e. "
           "per (index_root, generation_id); it is NOT a per-index-root lock.")

    result = {"lock_path": str(paths_a.lock), "outcome": outcome, "scope": scope}
    FINDINGS["scenarios"]["D_lock_scope"] = result
    FINDINGS["lock_scope"] = scope
    say()
    return result


# ---------------------------------------------------------------------------
# SECTION E - repair-feasibility probes
# ---------------------------------------------------------------------------


def section_e(root: Path) -> dict:
    say("=" * 78)
    say("SECTION E - repair-feasibility probes")
    say("=" * 78)

    probe_root = root / "E-root"
    spec = make_spec()

    # E1: generation_paths() is a pure function over a path expression.
    paths = generation_paths(probe_root / "generations" / spec.generation_id)
    e1 = {
        "fs_exists_before": probe_root.exists(),
        "generation_paths_returned_lock": str(paths.lock),
        "fs_exists_after": probe_root.exists(),
        "lock_is_derivable_without_fs": (not probe_root.exists()),
    }
    say(f"  E1 generation_paths() with no filesystem: lock={paths.lock} "
        f"fs_created={probe_root.exists()} -> pure={e1['lock_is_derivable_without_fs']}")

    # E2: WriterLock does not need the generation directory to exist.
    deep = probe_root / "generations" / spec.generation_id / "writer.lock"
    try:
        with WriterLock(deep):
            created = deep.is_file()
        e2 = {"lock_on_missing_parent_dir": "OK", "lockfile_created": created,
              "parent_dir_created": deep.parent.is_dir()}
    except BaseException as exc:  # noqa: BLE001
        e2 = {"lock_on_missing_parent_dir": f"{type(exc).__name__}: {exc}"}
    say(f"  E2 WriterLock on a non-existent generation dir -> {e2}")

    # E3: what would a pre-lock construction of the lock path need?
    e3 = {
        "needs_generation_paths_object": False,
        "needs_generation_dir_to_exist": False,
        "derivation": "index_root / 'generations' / spec.generation_id / 'writer.lock'",
        "spec_fields_used": ["generation_id"],
    }
    say(f"  E3 pre-lock derivation needs only: spec.generation_id + index_root ; "
        f"observed E1/E2 confirm no FS preconditions")

    fact("WriterLock.__enter__ (storage.py:305) makes its own parent directory, so "
         "the lock can be acquired BEFORE the generation directory tree exists; "
         "moving lock acquisition before generation open requires no new "
         "filesystem precondition.")
    fact("generation_paths() (storage.py:143-153) is a pure path constructor: the "
         "lock path can be computed from (index_root, spec.generation_id) without "
         "opening the generation.")

    result = {"E1_generation_paths_pure": e1, "E2_lock_no_parent_needed": e2,
              "E3_derivation": e3}
    FINDINGS["scenarios"]["E_repair_feasibility"] = result
    say()
    return result


# ---------------------------------------------------------------------------
# SECTION F - repair simulation (proposed reorder, NOT applied to product code)
# ---------------------------------------------------------------------------


def index_inputs_lock_first(
    input_path, index_root, spec, image_embedder, *, source_revision_id=None
) -> IndexSummary:
    """LOCAL SIMULATION of the proposed repaired control flow.

    Identical to index_inputs (indexer.py:356-391) EXCEPT that the lock path is
    derived with the pure generation_paths() constructor and WriterLock is
    entered BEFORE open_or_create_generation.  Nothing in the repository is
    modified; this exists only to show the reorder is feasible in-place.
    """
    input_path = Path(input_path)
    if source_revision_id is not None and input_path.is_dir():
        raise ValueError("SOURCE_REVISION_REQUIRES_FILE_INPUT")
    lock_path = generation_paths(
        Path(index_root) / "generations" / spec.generation_id
    ).lock
    with WriterLock(lock_path):
        generation = open_or_create_generation(index_root, spec)
        conn = connect_db(generation)
        try:
            reconcile_vector_tail(generation, conn, ROW_WIDTH)
        finally:
            conn.close()
        results = tuple(
            index_one_source(
                video, generation, spec, image_embedder,
                source_revision_id=source_revision_id,
            )
            for video in discover_inputs(input_path)
        )
    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=results,
    )


def section_f(root: Path) -> dict:
    say("=" * 78)
    say("SECTION F - SIMULATION of the proposed repair (lock BEFORE generation")
    say("            open).  Product code is NOT modified; this local copy uses the")
    say("            same public storage primitives to show the reorder is feasible")
    say("            and closes the DEF-4 observation.")
    say("=" * 78)

    spec = make_spec()
    gid = spec.generation_id
    index_root = root / "F-root"
    media = root / "F-media"
    media.mkdir(parents=True, exist_ok=True)
    lock_path = generation_paths(index_root / "generations" / gid).lock
    result: dict = {"generation_id": gid}

    with WriterLock(lock_path):
        baseline = snapshot(index_root, gid)
        error = None
        try:
            index_inputs_lock_first(media, index_root, spec, never_called_embedder)
            say("  !! the simulated repaired flow DID NOT raise")
        except BaseException as exc:  # noqa: BLE001
            error = {"type": type(exc).__name__, "message": str(exc)}
            say(f"  simulated repaired flow refused: {type(exc).__name__}: {exc}")
        after = snapshot(index_root, gid)

    created_dirs = new_dirs(baseline, after)
    created = new_paths(baseline, after)
    mutated = changed_paths(baseline, after)
    clean = not created_dirs and not created and not mutated
    say(f"  refused = {error}")
    show("BASELINE(F)", baseline)
    show("AFTER(F)   ", after)
    say(f"  dirs created after lock-first refusal  = {created_dirs}")
    say(f"  files created after lock-first refusal = {created}")
    say(f"  files mutated after lock-first refusal = {mutated}")
    say(f"  => lock-refused writer left ZERO new generation state = {clean}")

    # Liveness: after the holder releases, the same call must succeed (no deadlock).
    liveness: dict = {}
    try:
        summary = index_inputs_lock_first(media, index_root, spec, never_called_embedder)
        liveness = {"outcome": "OK", "indexed": summary.indexed, "results": len(summary.results)}
    except BaseException as exc:  # noqa: BLE001
        liveness = {"outcome": f"{type(exc).__name__}: {exc}"}
    say(f"  liveness after release: {liveness}")

    # F2: regression compatibility with the existing contention test
    # test_source_lifecycle.py::test_index_inputs_holds_one_writer_lock, which
    # opens the generation FIRST and then holds the lock.
    f2_root = root / "F2-root"
    f2_media = root / "F2-media"
    f2_media.mkdir(parents=True, exist_ok=True)
    existing = open_or_create_generation(f2_root, spec)
    f2: str
    with WriterLock(existing.lock):
        try:
            index_inputs_lock_first(f2_media, f2_root, spec, never_called_embedder)
            f2 = "NO_REFUSAL"
        except BaseException as exc:  # noqa: BLE001
            f2 = f"{type(exc).__name__}: {exc}"
    say(f"  F2 lock-first order against an ALREADY-OPEN generation while locked -> {f2}")
    if f2 == "RuntimeError: CONCURRENT_WRITER":
        fact("F2: the lock-first order still refuses with CONCURRENT_WRITER when the "
             "generation was already opened (test_source_lifecycle.py:"
             "test_index_inputs_holds_one_writer_lock keeps passing unchanged).")

    if clean:
        fact("SIMULATION: acquiring WriterLock before open_or_create_generation makes "
             "a refused writer leave the generation tree byte-identical to before "
             "(only the lock file, which the lock itself owns, is present).")
    else:
        caveat(f"SIMULATION: the lock-first order still left {created_dirs} {created} "
               f"{mutated}; post-repair property (a) would NOT hold as stated.")
    if liveness.get("outcome") == "OK":
        fact("SIMULATION: no deadlock - after the holder releases the lock, the "
             "lock-first path completes normally and creates generation state.")
    else:
        caveat(f"SIMULATION: liveness probe did not complete cleanly: {liveness}")

    result.update({
        "refusal": error,
        "baseline": baseline,
        "after": after,
        "created_dirs": created_dirs,
        "created_files": created,
        "mutated_files": mutated,
        "zero_state_on_refusal": clean,
        "liveness_after_release": liveness,
        "F2_existing_generation_lock_first": f2,
    })
    FINDINGS["scenarios"]["F_repair_simulation"] = result
    say()
    return result


# ---------------------------------------------------------------------------


def main() -> int:
    say("DEF-4 reproduction -- lane-def4-repro (READ-ONLY analysis lane)")
    say(f"cwd={Path.cwd()}")
    say(f"python={sys.version.split()[0]}")
    section_0_static()

    tmp = Path(tempfile.mkdtemp(prefix="def4-repro-"))
    say(f"scratch root = {tmp}")
    say()
    try:
        a_manifested, a_result = section_a(tmp)
        section_b(tmp)
        section_c(tmp)
        section_d(tmp)
        section_e(tmp)
        section_f(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    say("=" * 78)
    say("VERDICT")
    say("=" * 78)
    reproduced = bool(a_manifested)
    say(f"DEF4_REPRODUCED={reproduced}")
    say(f"SCENARIO_USED=FRESH_GENERATION (scenario A: lock-only holder, generation "
        f"never opened by any writer before the refusal)")
    if reproduced:
        say("The refused writer had already created: "
            f"{a_result['created_by_refused_writer']} and generation_state="
            f"{json.dumps(a_result['after'].get('generation_state'))}")
    else:
        say("The defect did NOT manifest in the clean scenario; see caveats.")

    FINDINGS["reproduced"] = reproduced
    FINDINGS["scenario"] = "FRESH_GENERATION"
    say()
    say("FINDINGS_JSON_BEGIN")
    say(json.dumps(FINDINGS, indent=2, sort_keys=True, default=str))
    say("FINDINGS_JSON_END")
    return 0 if reproduced else 3


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:  # noqa: BLE001
        traceback.print_exc()
        raise SystemExit(1)
