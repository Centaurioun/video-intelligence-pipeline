# lane-falsify-l2-concurrency — Root-L independent adversarial falsification

Targets: **L2-R4** (cross-generation root serialization) and **L2-R5** (late refusal).
Base SHA: `bb764968763379effce65bf49019857e4c625a43` (verified `git rev-parse HEAD`).
Verdict: **REPAIRS_SURVIVED_ALL_ATTACKS** — 0 defects found.

I did **not** author these repairs and did not modify the repository. Every probe runs the
committed code unmodified with `PYTHONPATH=src:experiments .venv/bin/python`, writes only under
`/tmp/falsify-l2-concurrency`, and uses **fresh real OS processes** (`subprocess.Popen`) for every
concurrency item — never sequential mocks.

## Code actually read (anchored on function names, not line numbers)

* `storage.open_or_create_generation` — manifest-present branch validates then
  `_create_generation_tree`; manifest-absent branch acquires `_RootPublicationLock` and inside it runs
  `is_file()` re-check → `_reject_incompatible_persisted_identity` → `_reject_sibling_generation_with_other_space`
  → `_create_generation_tree` → `write_manifest`.
* `storage._RootPublicationLock` — `flock(LOCK_EX|LOCK_NB)` on `index_root/generations` **directory inode**,
  `O_RDONLY`, bounded retry every 10 ms up to `ROOT_LOCK_TIMEOUT_SECONDS = 10.0`, typed
  `RuntimeError("ROOT_LOCK_TIMEOUT")`, descriptor closed on every failure path.
* `storage.WriterLock` — per-generation `generations/<id>/writer.lock`, `O_RDWR|O_CREAT`,
  `flock(LOCK_EX|LOCK_NB)`, typed `RuntimeError("CONCURRENT_WRITER")`.
* `indexer.index_inputs` — `WriterLock` acquired **before** `open_or_create_generation`, so the only
  global order is generation → root; `reconcile_vector_tail` runs after open.
* `model_space.write_manifest` — temp file in the same directory + `os.replace` (atomic), so a racing
  writer can never read a truncated manifest.

## Race matrix (final evidence)

| configuration | races | exactly one manifest | timeouts |
|---|---|---|---|
| 2-writer different ids (same space) | 12 | 12 | 0 |
| 2-writer different semantic spaces | 12 | 12 | 0 |
| 4-writer different ids | 4 | 4 | 0 |
| 4-writer different spaces | 4 | 4 | 0 |
| forced window (1.5 s pause inside root-lock window) | 4 | 4 | 0 |
| prelock rendezvous (parked at the `flock` attempt) | 4 | 4 | 0 |
| same-id 2-writer (resume path) | 4 | 4 | 0 |
| relative-vs-absolute publish (`p8_relabs`) | 8 | 8 | 0 |
| **total** | **56** | **56** | **0** |

Refusal taxonomy over the 44 p2 races: `GENERATION_MISMATCH` ×24, `SEMANTIC_SPACE_MISMATCH` ×32
(some races have 3 losers), all `ValueError`, no untyped escape. The winning id varied run to run
(`gen-00`…`gen-03`, `space-00`…`space-03`) — the outcome is not fixed.
Every configuration was executed in **2 independent rounds** with identical results; two additional
full earlier rounds of the same probe also finished with 0 failures.
`two_manifest_runs = 0`: no race ever produced a second `manifest.json`.
Losers owned **no** identity-bearing artifact in any race (no manifest, no `index.sqlite`, no
`vectors.f32`, no `thumbs/`, no `staging/`, no `generation_state` row for the losing id).

## What each target showed

1. **Same generation / two writers.** Full lock discipline (`index_inputs` shape): exactly one
   proceeds, peers refuse typed `CONCURRENT_WRITER` (verified 2-writer and 4-writer). Deterministic
   fresh loser after a winner: recursive before/after tree snapshot diff is **exactly empty**
   (`{added:[],removed:[],changed:[]}`) and the loser does not create `index_root/generations`.
   Two *bare* `open_or_create_generation` calls for the same id both succeed — that is the documented
   idempotent resume of one immutable identity (one manifest, one state row), not a second publication.
2. **Different ids / same root.** 24 + 8 synchronized races, plus forced window and a rendezvous that
   parks both writers at the `flock` attempt: always exactly one publisher, typed refusal, no second
   usable generation. The unlocked pre-lock `is_file()` TOCTOU was closed by the in-lock re-check.
3. **Incompatible spaces.** Different `weights_sha256` → `SEMANTIC_SPACE_MISMATCH`; same space with a
   different sampling policy → `GENERATION_MISMATCH`. Never both published, sequentially or raced.
4. **No deadlock.** Real `WriterLock → root lock` ordering with a 1.0 s forced window: finished in
   2.1 s, one publisher, zero timeouts. A holder that **raises** inside the window and a holder that is
   **SIGKILLed** while demonstrably holding the lock both release it immediately (next writer 0.076–0.086 s).
   An external holder outliving the bound produced `ROOT_LOCK_TIMEOUT` at 10.09 s (declared 10.0 s).
5. **Loser unusable.** Every losing id was retried as a fresh process: refused with
   `GENERATION_MISMATCH:generation_id:expected='<loser>':existing='<winner>'`, directory containing only
   the caller-created `writer.lock`, and the id appears in **no** `generation_state` row. Control:
   deleting the sole published generation makes the previously refused id publishable again.
6. **Lock-defeat attempts.** External plain `os.open(generations/, O_RDONLY)+flock` genuinely **blocks**
   an open (3.0 s hold → the open waits 3.05 s then succeeds; 30 s hold → `ROOT_LOCK_TIMEOUT`) — a FILE
   lock could not have blocked a directory open. Two different roots with the same id do not conflict.
   A symlinked root blocks on the resolved inode and lands its generation under the real root.
   Relative vs absolute spelling of one physical root: `os.stat` proves identical `dev`/`ino`, direct
   `flock` probes show no contention, and 8/8 publish races produced one manifest.
7. **Late refusal, matching DB.** Open succeeds, manifest restored with the right identity,
   committed rows/bytes, `vectors.f32` and thumbs unchanged (no clobber).
8. **Late refusal, incompatible DB.** Refusal raised from inside the root-lock window
   (`frames`: `open_or_create_generation → _reject_incompatible_persisted_identity`) **before** the tree
   and the first `write_manifest`; manifest stays absent; the full byte-level authority projection
   (every file + sha256, DB byte sha256, DB logical digest, `generation_state` row, committed counts,
   vectors sha256) is **identical** before and after; `sidecar_delta = []`.
9. **Normalization / text collision.** The L2-R6 lexical layer refuses 12/14 hostile forms with typed
   errors; `_assert_confined_generation_root` independently refuses escaping joins when validation is
   bypassed. On this case-insensitive/normalization-insensitive APFS, NFC-vs-NFD and upper-vs-lower ids
   collapse to one directory — and the second writer is **refused typed**, never merged or clobbered.
10. **Reopen after refusal.** The original valid spec reopens through the real `indexer.index_inputs` in
    a fresh process: `ok=True`, manifest restored with `committed_rows=3`, committed rows and
    `vectors.f32` (9216 B) preserved.
11. **No pre-refusal identity rewrite.** Authority digests identical in every refused case. The only
    filesystem side effect is SQLite's own `-wal`/`-shm` sidecar (already present from the seeding write
    path; in the compatible-reopen case a `-shm` disappeared after clean close) — excluded from the
    authority projection and not an identity transition.

## Non-findings (explicit)

* Bare same-id double open returns success twice → idempotent resume of one identity, not a defect.
* Loser "creates `generations/`" when that directory was deleted first → the genuine generation was
  deleted with it, so the open is a legitimate first publish.
* Manifest-present fast path skips the root lock → it writes no identity-bearing content, re-validates
  what it finds, and `write_manifest` is atomic; p6f showed one publisher and one typed refusal.
* Bare open restores a manifest mirror with `committed_rows=0` while SQLite commits 3 → SQLite is
  authoritative by contract, `reconcile_vector_tail` rewrites the mirror (storage.py:641-642), and a
  stale-LOWER mirror is explicitly tolerated by the read path (search.py:495-497, 544-545).
  Verified: the next `index_inputs` restored `committed_rows=3` without touching rows or vectors.
* `generations/<id>/writer.lock` left by a refused writer → created by the caller's `WriterLock`
  before this layer, carries no identity, and manifest-less siblings are skipped by the sibling scan.
* `-wal`/`-shm` sidecars → SQLite-internal, DB/vector bytes byte-identical across refusals.

## Probe defects found in my own harness (recorded so the evidence is not over-read)

1. `p1 variant A` was first read as "exactly one proceeds" failing; it is the documented resume path.
2. `p2 prelock` was inert for two runs (worker arg/`pause_at` not forwarded; a `Path.is_file` gate that
   never matched; parent release written before the wait). The final rendezvous version
   (`prelock_engaged=True` on all 4) is the one cited. The earlier rounds still ran 44 real races with
   0 failures, so the invariant evidence is independent of the bug.
3. `p4 t6d` reports `rel_blocked=False`; this is a probe artifact — both writers used the **same**
   generation id, so the second took the pre-lock resume path and never contended. Direct inode/`flock`
   probes and `p8_relabs` (8/8) correct it. The sub-probe result is retained unedited in the evidence.
4. `p6 t8_generation_id` requires an out-of-band spec mutation (directory name vs row `generation_id`)
   that the public API cannot reach; in that synthetic state the open wrote a manifest for the
   directory's real identity with `db_byte_identical=True`. Labelled NOT_OBSERVED.

## Limitations / NOT_OBSERVED

* **NFS / unsupported-FS flock semantics**: no network or foreign filesystem available, and no network
  access is permitted. `flock` on some NFS/SMB mounts can degrade to a no-op or per-client locking;
  the bounded retry and typed refusal would still be observable, but this host cannot exhibit it.
* Case-insensitive-filesystem behaviour was observed on APFS only.

## Reproduce

```bash
bash .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-concurrency/run_all.sh
```

Probes: `p1_samegen.py`, `p2_race.py`, `p3_space.py`, `p4_nodeadlock.py`, `p5_loser.py`,
`p6_late.py`, `p7_norm.py`, `p8_relabs.py`; harness `_common.py`, `_worker.py`, `_indexer_worker.py`.
Raw JSON evidence: `/tmp/falsify-l2-concurrency/*.evidence.json`.

`git status --porcelain -uno` is empty at hand-off; only this lane directory is new (untracked,
excluded by `-uno`), and no product/test/schema file or git state was touched.
