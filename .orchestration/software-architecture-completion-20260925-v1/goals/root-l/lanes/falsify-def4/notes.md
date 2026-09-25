# lane-falsify-def4 — adversarial falsification of the Root-K DEF-4 repair

Independent adversarial lane for **Root L**. Task: BREAK the committed Root-K
DEF-4 / DEF-5 repair, not confirm it.

| item | value |
|---|---|
| lane | `lane-falsify-def4` |
| instructed BASE SHA | `93a2379b2a3064d5b0a7233e67c83f3604c832a4` |
| repair commit | `e90e8659672c45146c84fc1865f2f9840138979b` |
| **true pre-repair reference** | `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` = `e90e8659^` |
| python | `PYTHONPATH=src:experiments .venv/bin/python` |
| top verdict | **DEFECT_FOUND** — but **0 defects introduced by the repair**; the DEF-4/DEF-5 repair survived all 7 targets. |

## 0. SHA correction (important for the parent)

`git log` shows `93a2379` is the **child** of the repair commit:

```
93a2379 feat(gate2): salvage historical Root-F accepted Tasks 1-5 ...   <-- instructed "BASE"
e90e8659 fix(k-lock): acquire the writer lock before opening the generation (DEF-4)
0c76c8fc docs(root-k): terminal handoff for the Root-L dependency contract
```

So `93a2379` **already contains** the repair, and a naive "base vs repair" diff
would be empty. The true pre-repair tree for any control comparison is
`e90e8659^ = 0c76c8fc`. All controls below were re-run against `0c76c8fc`
(materialized read-only with `git show 0c76c8fc:<path> > /tmp/.../base-pkg/...`;
no repository or git state was mutated). This is the same base the sibling
`def4-repro` lane recorded.

## 1. What was attacked

`indexer.index_inputs` now derives the lock path purely and takes `WriterLock`
**before** `open_or_create_generation`, with a defensive
`WRITER_LOCK_PATH_MISMATCH` guard after it. `storage.open_or_create_generation`
validates manifest/sibling-space compatibility **before** its `mkdir` loop.

## 2. Probe inventory (all self-contained, re-runnable)

`run_all.sh` re-runs every probe twice (that is how every number below was
produced: two independent runs, identical results).

| probe | target | what it does |
|---|---|---|
| `p1_lock_refused.py` | 1 | harness holds ONLY the lock on a brand-new id; a separate **OS process** calls `index_inputs`; full recursive snapshot (size+mtime_ns+sha256) before/after |
| `p1c_second_writer_window.py` | 1 | holder is a real writer that signals `READY` and sleeps 1.0 s **inside** `index_inputs` (after the lock, before `open_or_create`); loser runs only inside that frozen window; loser also records every mutating `os.open`/`os.mkdir` it attempts |
| `p1b_race.py` | 1 | 2 amplified + 5 natural simultaneous multi-process races per run (8 processes released by a gate file) |
| `p2_side_effects.py` | 2 (+8) | S1 lock-refused, S2 sibling-different-space, S3 sibling-same-space-other-id, S4 foreign manifest same id, S5 pre-flight refusal, S6 attacked residual path; inventories hidden files, `*.tmp`, `*-wal`/`*-shm`, sqlite schema + `generation_state` rows |
| `p3_lock_ordering.py` | 3 | other-process refusal, reentrancy, exception-in-body, real open failure, forced guard, different-id-same-root simultaneous race, sequential different-id |
| `p4_retry_reopen.py` | 4 | 3 sequential refusal→success cycles on the SAME generation, with a real committed source |
| `p5_vector_tail.py` | 5 | 7 tail/short/alignment scenarios incl. exact-row tail, tail+low mirror, tail+ahead mirror |
| `p6_manifest.py` | 6 | stale-low mirror, ahead mirror, missing manifest, mirror-never-ahead, rows surviving a failed writer |
| `p7_committed_preservation.py` | 7 | baseline with 2 real committed sources; 7 fault scenarios on copies; committed row/byte/prefix/row-digest/integrity preservation |
| `x_fd_leak.py` | also-check | 4×50 iterations of refusal/exception/success, `/dev/fd` + `lsof` counts |
| `x_lock_equiv.py` | **highest-value** | 17 generation-id texts × (derived lock vs lock actually passed to `WriterLock` vs `open_or_create`'s lock), textual + realpath; escape detection; shifty-spec guard-reachability probe |
| `x_path_norm.py` | also-check | 7 `index_root` forms (Path, str, trailing sep, `./..` segments, symlink, relative, `.`) |
| `x_base_compare.py` + `x_sibling_orphan.py` | control | same attacks against `0c76c8fc` vs the repaired tree; **positive control that the probes have detection power** |

Media: tiny synthetic ffmpeg `lavfi color` clips only; fake deterministic
embedders; no network, no model weights, no real media.

## 3. Results per target (2/2 runs identical unless stated)

### Target 1 — second writer before lock: **REPAIR_HOLDS**
* Method A (harness holds only the lock, fresh id, child process):
  child → `RuntimeError: CONCURRENT_WRITER`; before/after snapshot diff
  **exactly empty** (`{"added":{},"removed":[],"changed":{}}`); tree afterwards =
  `generations/`, `generations/<id>/`, `generations/<id>/writer.lock` **only**;
  no `manifest.json`, no `index.sqlite`, no `vectors.f32`, no `thumbs/`, no
  `staging/`, no `-wal`/`-shm`, no sqlite file at all.
* Method A2 (window frozen inside the holder's critical section) + syscall
  capture: loser diff empty; the ONLY mutating calls the refused writer ever
  attempted were
  `os.mkdir(.../generations/<id>)` (exist_ok) and
  `os.open(.../generations/<id>/writer.lock, 514 = O_RDWR|O_CREAT)`.
  Attribution no longer depends on timing at all.
* Method B (2 amplified + 5 natural races × 2 runs): exactly **1 winner** per
  round, 0 overlapping winner attempts, every loser
  `CONCURRENT_WRITER`, winner produced the complete state and exactly **1**
  `generation_state` row.
* **Positive control (probe power)**: the same Method-A probe against
  `0c76c8fc` (pre-repair) shows the refused writer adding
  `index.sqlite, manifest.json, staging, thumbs, vectors.f32`, all 4 schema
  tables and `generation_state_rows = 1`. So the probe *does* detect DEF-4; the
  repair genuinely removed it.

### Target 2 — generation-state side effects before refusal: **REPAIR_HOLDS**
* S1 lock-refused: nothing but `writer.lock`; no sqlite, no tmp, no WAL/SHM.
* S2 sibling-refused (different space): only
  `generations/<rejected-id>/` + `writer.lock` (created by the lock mechanism).
  No manifest, no sqlite, no thumbs/staging.
* S3 sibling-refused (same space, other id text): same — only the lock
  artifact dir + lock file.
* S4 foreign manifest same id: **zero** filesystem change.
* S5 pre-flight refusal (`SOURCE_REVISION_REQUIRES_FILE_INPUT`): **zero** files
  at all (it precedes the lock).
* Honest nuance: via `index_inputs` a sibling-refused writer *does* leave
  `generations/<rejected-id>/` **containing only `writer.lock`**. The repair's
  commit message says "no orphan generation directory tree"; strictly the
  directory exists, created by `WriterLock.__enter__`. It is empty apart from
  the lock file, is ignored by `_reject_sibling_generation_with_other_space`
  (which skips candidates without `manifest.json`), and the repair improved
  this from the pre-repair state, which left `staging/` and `thumbs/`:
  `x_sibling_orphan.py` → base entries
  `[<id>/staging, <id>/thumbs]`, repair entries `[]` (dir not created at all
  when `open_or_create_generation` is called directly). **DEF-5 improvement
  confirmed.**
* The attacked path that leaves MORE than the lock artifacts is **S6**, reported
  separately as target 8 below.

### Target 3 — lock ordering: **DEFECT** (deadlock/release all hold; the
different-generation-in-one-root invariant does **not**)
* T3.1 second writer, other OS process → `CONCURRENT_WRITER` (2/2).
* T3.2 reentrant/nested acquisition in the same process → `CONCURRENT_WRITER`;
  the **outer** lock survives the failed nested attempt (a fresh process is
  still refused). `WriterLock` is deliberately not reentrant.
* T3.3 exception inside the `with` body → a fresh process **ACQUIRES** the lock
  (released on every exception path).
* T3.4 real failure inside `open_or_create_generation`
  (`SEMANTIC_SPACE_MISMATCH`) → the rejected id's lock is **ACQUIRED** by a
  fresh process, and a later legitimate writer for the original generation
  `INDEXED` normally.
* T3.5 forced `WRITER_LOCK_PATH_MISMATCH` guard → raises and the lock it did
  take is **released** (fresh process ACQUIRES); no wrong lock file created.
* T3.6 **two writers on DIFFERENT generation ids in the SAME index root,
  simultaneous, 2/2 runs: BOTH `INDEXED`** — 2 manifests, 2 live generations
  in one index root, both resumable afterwards; no hang (elapsed 0.014 s), so
  no deadlock, but the documented v1 invariant "never mixes generations in one
  index root" that `_reject_sibling_generation_with_other_space` exists to
  enforce is a **TOCTOU check-then-act with no index-root-level lock**.
  Control: pre-repair `0c76c8fc` also both-succeeded 13/15 (run 1) and 15/15
  (run 2); repair 15/15 and 15/15 → **pre-existing, unchanged by the repair**
  (a per-generation lock never gave mutual exclusion across ids, before or
  after).
* T3.7 sequential different ids, same root → correctly refused
  (`SEMANTIC_SPACE_MISMATCH`) — the guard works when not raced.

### Target 4 — retry/reopen: **REPAIR_HOLDS**
3 refusal→success cycles on the same generation with real committed sources:
every refusal = `CONCURRENT_WRITER`, and the refused writer's before/after
snapshot on the **existing** generation is empty every cycle (it does not even
mutate existing state). `committed_rows` progression `[1, 2, 3]`,
`samples == distinct row_ids == committed_rows`, `max(row_id)+1 == rows`,
`vectors.f32 size == committed_bytes`, manifest mirror `== committed_rows`,
`PRAGMA integrity_check = ok`, `reused=1 then 2` (no duplicate rows).

### Target 5 — vector-tail reconciliation: **REPAIR_HOLDS** (7/7 scenarios)
* 12345 B tail: 15417 → 3072 bytes; committed prefix sha256 **unchanged**.
* exact-two-row tail: 9216 → 3072.
* tail + stale-low mirror: both repaired (mirror → committed rows).
* tail + **ahead** mirror: fails closed
  (`MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:10>1`) and the tail is **not**
  truncated — fail-closed before mutation, as documented.
* short file (3071 < 3072): `VECTOR_FILE_SHORTER_THAN_COMMITTED:3071<3072`,
  nothing mutated, committed rows survive.
* tampered non-row-aligned bytes: `COMMITTED_BYTES_NOT_ROW_ALIGNED:3073:3072`.
* tampered rows/bytes disagreement: `COMMITTED_ROWS_BYTES_DISAGREE:rows=4:bytes=3072`.
* No case found where a repairable tail is left unrepaired, and no case where
  repair lost committed bytes. `index_one_source`/`append_source_segment` also
  truncate an excess tail.

### Target 6 — manifest recovery: **REPAIR_HOLDS**
* stale-low mirror (0 vs 3): tolerated and repaired to 3; rows/bytes and vector
  prefix untouched.
* ahead mirror (+5): fails closed; **manifest bytes, vector size and vector
  prefix are all byte-identical before/after** (no partial mutation); restoring
  the mirror makes the next writer succeed.
* missing manifest on a committed generation: recreated from the spec and the
  mirror repaired to the SQLite commit (3) — committed rows never erased.
* after every manifest write the mirror `== committed_rows` (never ahead).
* committed rows survive an intervening failed writer.

### Target 7 — committed-row preservation: **REPAIR_HOLDS** (7/7)
Baseline = 2 real committed sources (3 rows / 9216 B). Under lock refusal,
sibling refusal, excess tail, ahead mirror, missing manifest, short vector file,
and tail+low-mirror+new-source: committed rows preserved, committed vector
prefix byte-identical, pre-existing `samples` rows unchanged, `integrity_check
= ok` in every scenario; the growing scenario went 3 → 6 rows with the original
prefix byte-identical.

### Target 8 — attacked residual: state written before a refusal (NEW, pre-existing) — **DEFECT**
See §4 defect #2. A writer that is refused by
`_ensure_generation_state` (SQLite-level identity check) has **already
rewritten `manifest.json`** (identity `g1` → `g1/`, `committed_rows` mirror
1 → 0) and reopened/checkpointed the DB (the `-wal`/`-shm` pair was consumed).
After the refusal the generation is **permanently unusable by either id**
(`MANIFEST_MISMATCH` for `g1`, `GENERATION_MISMATCH` for `g1/`). The repair's
docstring claim "Compatibility is validated BEFORE any directory is created or
any state is written" is therefore over-broad: manifest/sibling compatibility is
validated early, SQLite compatibility is still validated after the manifest
write. Control: pre-repair behaves **identically** → pre-existing.

## 4. New defects (all pre-existing; none introduced by the repair)

**D1 — concurrent different generation ids break one-generation-per-index-root
(severity MEDIUM, pre-existing).**
`indexer.index_inputs:376-379` + `storage._reject_sibling_generation_with_other_space:206-239`.
Evidence: `p3_lock_ordering.py` T3.6, 2/2 runs — both processes `INDEXED`,
2 manifests, both generations resumable; natural race, no instrumentation.
Control: `x_base_compare.py` — pre-repair 13/15 and 15/15 rounds violated,
repair 15/15 and 15/15. Impact: the index root permanently holds two
semantically incompatible generations (queries pick by space, so no silent
corruption, but the documented v1 invariant and the guard's purpose are
defeated). Fix direction: one advisory lock on `index_root` (or on
`generations/`) held across the sibling check + manifest write.

**D2 — manifest identity rewritten / mirror zeroed before the SQLite identity
refusal (severity MEDIUM, pre-existing).**
`storage.open_or_create_generation:188-203` (mkdir → `write_manifest` →
`connect_db`/DDL → `_ensure_generation_state`).
Evidence: `p2_side_effects.py` S6, 2/2 runs; control identical on pre-repair.
Preconditions: `manifest.json` absent (loss/corruption/operator deletion) **and**
two generation-id texts that resolve to the same directory (`"g1"` vs `"g1/"`,
`"g1//"`, `"g1/."`, `"."`, `""`, `"./g1"` all collide). Consequences: generation
identity record rewritten, `committed_rows` mirror destroyed, generation bricked
for both ids. Fix direction: validate the SQLite `generation_state` row *before*
`write_manifest`.

**D3 — `generation_id` is never validated; absolute/`..` ids escape
`generations/` (severity LOW for the CLI, MEDIUM if the Python API sees
untrusted ids; pre-existing).**
`storage.py:169` and `indexer.py:377` both use `Path(...)/spec.generation_id`
verbatim. Evidence: `x_lock_equiv.py` escape checks — `"../../escape-target2"`
created state at `<root>/escape-target2` (outside `index_root`), and
`"/tmp/falsify-def4/escape-absolute"` created state at that absolute path;
`""` and `"."` make the `generations/` directory itself the generation root
(its `manifest.json` is invisible to the sibling scan). The CLI always derives a
64-hex id via `build_generation_spec`, so this is not CLI-reachable.

## 5. "ALSO CHECK" results

* **Lock-path equivalence (highest-value attack): ATTACKED, NO MISMATCH —
  always equal.** 17 id texts (derived hex, `g1`, `g1/`, `g1//`, `./g1`, `g1/.`,
  `a/b`, `sub/../g1`, `..`, `../escape-target`, `../../escape-target2`,
  `.hidden`, spaces, unicode, 200 chars, `""`, `"."`) × 2 runs: the lock path
  derived by `index_inputs`, the path actually passed to `WriterLock`, and
  `open_or_create_generation().lock` are textually **and** by `realpath`
  identical in every case; `WRITER_LOCK_PATH_MISMATCH` fired 0 times. This is
  structural: both sites compute `index_root/"generations"/spec.generation_id`
  from the **same** normalized `Path` object, and `GenerationSpec` is a frozen
  dataclass. **Conclusion: the guard is unreachable defensive dead code in
  production, and a writer can never proceed holding the wrong lock.** The only
  reachability is a duck-typed spec object that returns a different
  `generation_id` on the first and later reads; that was constructed and the
  guard then fired, released the lock (fresh process ACQUIRED) and refused the
  writer — but state for the *second* id had already been created (bounded,
  requires violating the `GenerationSpec` type contract).
* **fd leak: NO LEAK.** 4 loops × 50 iterations (direct refusal, product-path
  refusal, exception-in-body, normal acquire/release): `/dev/fd` delta 0 for
  all four; `lsof -p` 45 → 45; all 50 product-path refusals exactly
  `CONCURRENT_WRITER`. `WriterLock.__enter__` closes its fd before raising and
  `__exit__` closes it in a `finally`.
* **Path normalization: CONSISTENT.** `pathlib.Path`, `str`, trailing
  separator, `./..` segments, symlinked root, relative root, `"."` root — all
  `INDEXED`, exactly one generation dir, lock file present, lock `realpath`
  equal to the derived path, lock taken equal to the generation's own lock. The
  new `index_root = Path(index_root)` is what makes a `str` index_root work with
  the pure path join (before the repair `index_inputs` never did `/` on
  `index_root`, so it happened to work; now it is explicit).

## 6. Honest non-findings (attacks that failed / are not defects)

1. A sibling-refused writer leaves `generations/<rejected-id>/writer.lock` and
   its empty parent dir. That is the **lock mechanism's own artifact**, is
   documented as the baseline, and is strictly better than pre-repair
   (`staging/` + `thumbs/`). Not a defect.
2. The failed `reconcile_vector_tail` path (ahead mirror / short file) leaves
   the excess tail in place — correct fail-closed ordering ("fail closed before
   any mutation"), not a missing repair.
3. `VECTOR_FILE_SHORTER_THAN_COMMITTED` / `COMMITTED_BYTES_NOT_ROW_ALIGNED` /
   `COMMITTED_ROWS_BYTES_DISAGREE` are fail-closed refusals of *tampered*
   SQLite state. Correct.
4. `WriterLock` is not reentrant (nested acquisition in the same process is
   refused). That is flock semantics and is fail-closed; the outer lock is
   unaffected. Not a defect.
5. No deadlock or lock inversion exists: every writer takes exactly one
   `LOCK_NB` advisory lock and never waits (T3.6 elapsed 0.014 s, no hang).
6. `index_inputs` is the only product writer entry point
   (`grep -rn "open_or_create_generation(" --include=*.py` outside
   `tests/`/`.worktrees/` finds only `indexer.py:379`); `search.py` imports it
   but never calls it, so DEF-4 has no second unrepaired writer surface.
7. An invocation that fails at `discover_inputs` (`INPUT_NOT_FOUND`) has already
   truncated an uncommitted tail / refreshed a stale mirror. That is the
   documented writer-path repair of **uncommitted** bytes, not data loss; the
   committed prefix is untouched.

## 7. Write-mode compliance

* This lane wrote **only** under `/tmp/falsify-def4/` and
  `.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-def4/`
  (probes, evidence, report.json, notes.md). No product file, test file, schema,
  doc, commit or git state was created or modified by this lane.
* `git status --porcelain -uno` at the END of the lane shows 4 tracked
  modifications, **none from this lane**:
  ` M .../goals/root-l/state.json`, ` M .../survey/contract_decisions.json`,
  ` D tests/gate2/conftest.py`, ` M tests/gate2/integration/test_rootc_observe.py`.
  `contract_decisions.json` was already modified at lane start (mtime 19:06:26,
  observed in the first command of this lane). `test_rootc_observe.py` (mtime
  19:14:42) and `tests/gate2/` (19:14:45) changed **during** this lane while the
  sibling lane `.../lanes/falsify-wave1/` was actively writing (its dir mtime
  19:16). Zero of the changed paths is under `experiments/persistent_local_index`
  (`git status --porcelain -uno | grep -c persistent_local_index` → 0). So the
  honest answer to "is the tracked tree unmodified" is **false — but not by this
  lane**.
* All probe scratch state lives in `mkdtemp()` roots under `/tmp`.

## 8. Reproduction

```bash
cd /tmp/falsify-def4          # or the lane dir with the probes
python3 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python x_base_compare.py  # materializes base-pkg first
./run_all.sh                  # 2 runs of every probe + base control; see run_all.log
```

`run_all.log` (copied into the lane) records `rc=0` for all 13 probes × 2 runs.
Probes that are investigative (`p2`, `p3`) always exit 0; their DEFECT verdicts
are derived from the printed data, not from the exit code.

## 9. Final workspace observation (added after the last probe run)

`git status --porcelain -uno` became progressively less clean while this lane
ran, entirely from concurrent sibling activity:

| time (UTC) | path | change | attributed to |
|---|---|---|---|
| 19:06:26 | `.../goals/root-l/survey/contract_decisions.json` | M | pre-existing before lane start |
| 19:14:42 | `tests/gate2/integration/test_rootc_observe.py` | M | sibling lane (FVS/root-c work) |
| 19:14:45 | `tests/gate2/conftest.py` | D | sibling lane |
| 19:16 | `.../lanes/falsify-wave1/**`, `.../survey/adjudications.json`, `.../survey/salvage_provenance.json`, `.../root-l/state.json` | A/M | sibling lane `falsify-wave1` |
| later | `schemas/gate2/decision.json`, `src/gate2/decision.py`, `tests/gate2/unit/test_decision.py` | A | sibling lane |
| later | 61 files staged (`git add`) incl. this lane's 25 files | index write | sibling lane |

This lane issued **no git write command** (only `log`, `show`, `status`, `diff`,
`rev-parse`) and wrote only under `/tmp/falsify-def4/` and
`.../lanes/falsify-def4/`. `git status --porcelain -uno | grep -c
persistent_local_index` → **0**: nothing in the repaired product surface was
touched. The staged index was left exactly as the sibling lane left it (no
unstage, no commit, no checkout).

Consequently the report's `tracked_tree_unmodified` is **false** with
`tracked_tree_unmodified_by_this_lane = true`.
