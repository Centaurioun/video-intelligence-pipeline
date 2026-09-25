# lane-def4-repro — DEF-4 reproduction and repair-surface map

Base SHA (verified): `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
Lane: `lane-def4-repro` (Root L). READ-ONLY; only this lane directory was written.

## Verdict

**DEF-4 reproduces exactly as described.** Exit code 0 from the repro script.

Command:

```
cd /Users/yusuf/Repos/video-intelligence-pipeline && \
PYTHONPATH=src:experiments .venv/bin/python \
  .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/def4-repro/repro_def4.py
```

Exit code `0`, empty stderr, stdout capped by
`DEF4_REPRODUCED=True` / `SCENARIO_USED=FRESH_GENERATION`.

## 1. Exact current control flow (writer initialization)

`index_inputs` acquires the lock at `indexer.py:369`. Everything that materializes
generation state happens before it, inside `open_or_create_generation` (called at
`indexer.py:368`):

| # | site | action | phase |
|---|---|---|---|
| 1 | indexer.py:365 | `input_path = Path(input_path)` | PRE_LOCK |
| 2 | indexer.py:366-367 | source-revision / directory-input guard | PRE_LOCK |
| 3 | indexer.py:368 | `open_or_create_generation(index_root, spec)` | PRE_LOCK |
| 4 | storage.py:163-165 | resolve `index_root/generations/<generation_id>` | PRE_LOCK |
| 5 | storage.py:166 | `generation_paths(...)` (pure) | PRE_LOCK |
| 6 | storage.py:167-168 | **mkdir** generation root, `thumbs`, `staging` | PRE_LOCK |
| 7 | storage.py:170-174 | load + validate manifest if present | PRE_LOCK |
| 8 | storage.py:181 | sibling-space rejection (`_reject_sibling_generation_with_other_space`) | PRE_LOCK |
| 9 | storage.py:182 | **write_manifest** (`manifest.json`) | PRE_LOCK |
| 10 | storage.py:184 | `paths.vectors.touch()` → **vectors.f32** | PRE_LOCK |
| 11 | storage.py:185 | `paths.lock.touch()` → **writer.lock** | PRE_LOCK |
| 12 | storage.py:187 | `connect_db(paths)` | PRE_LOCK |
| 13 | storage.py:270 | `sqlite3.connect(...)` → **index.sqlite created** | PRE_LOCK |
| 14 | storage.py:273 | `PRAGMA journal_mode=WAL` | PRE_LOCK |
| 15 | storage.py:274 | `executescript(SCHEMA_SQL)` → **DDL executes** | PRE_LOCK |
| 16 | storage.py:275-279 | guarded `ALTER TABLE source_locations` | PRE_LOCK |
| 17 | storage.py:285-287 | guarded `ALTER TABLE samples` | PRE_LOCK |
| 18 | storage.py:288 | `conn.commit()` | PRE_LOCK |
| 19 | storage.py:189-190 | `_ensure_generation_state` → **generation_state row committed** | PRE_LOCK |
| 20 | storage.py:192-193 | close, `return paths` | PRE_LOCK |
| 21 | **indexer.py:369** | **`with WriterLock(generation.lock)`** | **AT_LOCK** |
| 22 | storage.py:305 | `__enter__`: mkdir lock parent | AT_LOCK |
| 23 | storage.py:306 | `os.open(..., O_CREAT)` | AT_LOCK |
| 24 | storage.py:308 | `fcntl.flock(LOCK_EX\|LOCK_NB)` → refusal at :311 | AT_LOCK |
| 25 | indexer.py:370-374 | `connect_db` + `reconcile_vector_tail` | POST_LOCK |
| 26 | indexer.py:376-382 | per-source `index_one_source` | POST_LOCK |
| 27 | indexer.py:384-391 | `IndexSummary` | POST_LOCK |

So: **directory tree, manifest, index.sqlite, schema DDL, migration ALTERs and the
committed `generation_state` row are all created before the lock is even opened.**

## 2. Reproduction — what was actually observed

`repro_def4.py` runs six scenarios. All output is captured verbatim in
`/tmp/def4-out.txt` (transient; the durable summary is in `report.json`).

### SCENARIO A — the defect, unambiguous attribution (this is the reproduction)

Fresh generation id `a9af2908…b995` that **no writer had ever opened**. The harness
derived the lock path with the pure `generation_paths()` constructor and took only
the lock. Baseline tree: `dirs=[] files=['writer.lock']`, `sqlite_tables=None`,
`generation_state=None`.

Then `index_inputs()` → `RuntimeError: CONCURRENT_WRITER`.

After the refusal the same tree contained:

```
dirs  = ['staging', 'thumbs']
files = ['index.sqlite', 'manifest.json', 'vectors.f32', 'writer.lock']
tables = ['generation_state', 'samples', 'source_locations', 'source_objects']
generation_state = {generation_id: <G>, space_id: <S>, committed_row_count: 0,
                    committed_vector_bytes: 0}
index.sqlite = 40960 bytes, manifest.json = 941 bytes
```

Because nothing else ever touched that generation id, all of it — the manifest, the
SQLite file, the full schema and the committed `generation_state` row — was written
by the writer that never entered the critical section. **DEF-4 confirmed.**

### SCENARIO B — existing generation (honest limitation)

If writer A already opened the generation, B's refusal creates no *new* files but
*does* mutate state: between the two snapshots only B's `open_or_create_generation`
ran, and it re-stamped `vectors.f32` and `writer.lock` via the `touch(exist_ok=True)`
calls at storage.py:184-185. Existence cannot be attributed to B here — this
scenario is reported for completeness and is **not** used to establish DEF-4.

### SCENARIO C — different generation id in the same index root

* **C1** (no sibling manifest yet): a second writer for a *different* generation id
  in the same root is **not refused at all** while G1's lock is held.
* **C2** (sibling manifest materialized): refused *before* lock acquisition by the
  sibling guard (storage.py:196-229) with `ValueError: GENERATION_MISMATCH:…` —
  never `CONCURRENT_WRITER`. It leaves an orphan `dirs=['staging','thumbs']` tree
  (that is **DEF-5**, seen as a by-product).

### SCENARIO D — lock scope

**PER_GENERATION.** Lock file = `index_root/generations/<generation_id>/writer.lock`.
Holding R1/G's lock, `index_inputs` on a *different* index root with the *same*
generation id is **not** refused; the same `(index_root, generation_id)` **is**
refused.

### SCENARIO E — repair feasibility

* `generation_paths()` is pure: returns a full lock path without creating anything.
* `WriterLock` needs **no** pre-existing generation directory — `__enter__`
  (storage.py:305) mkdirs the parent itself.

### SCENARIO F — simulation of the proposed reorder (product code untouched)

With `WriterLock` entered *before* `open_or_create_generation`, the refused writer
left `dirs=[] files=['writer.lock'] mutated=[]` — **zero new generation state** —
still refusing with `CONCURRENT_WRITER`, and after release the same call completed
normally (no deadlock). F2 confirms the exact shape of the existing test
`test_source_lifecycle.py::test_index_inputs_holds_one_writer_lock` still passes.

### Honest caveats

1. Scenario B cannot attribute *existence* to B; only A can, and A does.
2. "No generation state" can never mean *zero* filesystem objects: the lock file and
   its parent directory must exist for `flock` to be attempted. Property (a) is
   therefore stated as *no manifest / no index.sqlite / no schema / no
   generation_state / no vectors.f32 / no thumbs / no staging beyond the lock
   artifact*.
3. C2's orphan `staging`/`thumbs` is DEF-5, and the lock-first reorder does **not**
   remove it (the lock still mkdirs the generation dir).
4. Scenario F is a lane-local simulation, not a product edit.

## 3. Repair surface

**Minimal, and it fits inside the authorized amendment set — with only ONE product file.**

`experiments/persistent_local_index/indexer.py`:

* lines 47-55 — add `generation_paths` to the existing storage import (additive).
* lines 368-369 — derive the lock path and lock *first*:

```python
lock_path = generation_paths(
    Path(index_root) / "generations" / spec.generation_id
).lock
with WriterLock(lock_path):
    generation = open_or_create_generation(index_root, spec)
    ...            # lines 370-391 unchanged
```

No other product change is required. `index_inputs` does not need a
`GenerationPaths` object to build the lock path (E1), and `WriterLock` does not need
the generation directory to exist (E2), so there is **no blocking dependency**.

Optional/adjacent (DEF-5, also inside the set, not needed for DEF-4): move
`_reject_sibling_generation_with_other_space` above the mkdir loop in `storage.py`
(167-168 vs 181).

Tests to add: `test_indexer.py` (lock refusal leaves no generation state — property
a) and `test_storage.py` (pure-lock-path / no-parent-dir liveness — properties a, c;
plus the DEF-5 orphan assertion if taken).

**Digest-neutral:** `interface_digest.py` hashes signatures, dataclass fields and
`SCHEMA_SQL` text, not function bodies, so the reorder cannot move the digest.
Constraint: do not change `generation_paths()`'s signature, `GenerationPaths`'s
fields, `WriterLock`'s public methods or `SCHEMA_SQL`.

### Secondary surface worth recording

`index_one_source` (indexer.py:139-240) is itself unlocked and independently runs
`connect_db` → `executescript(SCHEMA_SQL)` at lines 155, 200 and 328. `index_inputs`
is its only lock-holding caller. Closing the single-writer guarantee for *direct*
`index_one_source` users is the same root-cause family but outside DEF-4's minimal
surface.

## 4. Existing coverage (collected: 194 tests in this suite)

**Contention:**

* `test_storage.py::test_second_writer_lock_fails_closed`
* `test_storage.py::test_writer_lock_released_after_exit`
* `test_source_lifecycle.py::test_index_inputs_holds_one_writer_lock` — the only test
  coupling the lock to `index_inputs`; it asserts **only** the refusal and never
  inspects whether the refused call created manifest/sqlite/schema/generation_state.
  That is precisely the DEF-4 blind spot.

**Resume/recovery** (26 ids, listed in `report.json` under
`existing_resume_and_recovery_tests`) — notably
`test_storage.py::test_vector_tail_beyond_sqlite_commit_is_truncated_on_writer_resume`,
`test_storage.py::test_stale_lower_manifest_mirror_is_repairable_by_next_writer`,
`test_source_lifecycle.py::test_stale_in_progress_source_is_redone_with_no_partial_rows`,
`test_source_lifecycle.py::test_resume_after_failure_indexes_the_source_successfully`,
`test_cli_e2e.py::test_crash_tail_recovered_on_next_index`.

## 5. Interface digest

```
K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
MISSING_SYMBOLS=none
```

exit 0 — **matches the expected value**, at lane start and at lane end.

## 6. Read-only compliance

`git status --porcelain --untracked-files=no` → empty. `src/**`, `experiments/**`,
`tests/**`, `schemas/**` are byte-identical to the base SHA. No commit, no git-state
mutation. The reproduction uses an empty media directory, so it needs neither
ffmpeg, PIL decoding nor torch — only numpy and the stdlib.
