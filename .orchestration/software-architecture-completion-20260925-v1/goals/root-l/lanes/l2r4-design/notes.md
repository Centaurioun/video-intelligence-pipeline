# lane-l2r4-design — Superpowers brainstorming (READ-ONLY design lane)

Lane: `lane-l2r4-design` · Goal: `software-architecture-completion-20260925-v1` · Root: L · Base SHA: `491cf6c8e2d134447571754eb8bb1dd5b9054e79`

Classification: **bounded** (the flow already exists in this repo; the deliverable is a
design + adjudication, no product code written). No spec file is written; the design is
recorded here and in `report.json` for the parent to accept or reject.

Write mode respected: this lane created/modified **only**
`.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/l2r4-design/{report.json,notes.md}`.
Every probe artifact lives under `/tmp` against `/tmp` copies of the package. No product,
test, or schema file was edited; no commit; no git state mutation; no `conftest.py`.

---

## 1. Defect restated

`storage.open_or_create_generation` decides "am I the first generation in this index
root?" and then acts on that answer:

* `paths.manifest.is_file()` is probed (HEAD 491cf6c8: `storage.py:183`, function
  `open_or_create_generation`);
* when absent, `_reject_sibling_generation_with_other_space(generations_dir, spec)` scans
  `index_root/generations/*/manifest.json` (`storage.py:197`, `:217-250`);
* only then is the directory tree created (`storage.py:199-200`), `write_manifest` runs
  (`storage.py:202-203`), and `connect_db` creates `index.sqlite` + `generation_state`
  (`storage.py:208-213`).

Nothing between the scan and the manifest publication is mutually exclusive across
processes. The only accepted lock is per-generation
(`indexer.py:377` builds `generation_paths(index_root/'generations'/spec.generation_id).lock`;
`indexer.py:378` `with WriterLock(lock_path)`), so two writers using **different generation
ids** against **one index root** take *different* locks, both observe an empty sibling set,
and both publish. That violates the v1 one-generation-per-index-root rule and leaves two
resumable generations in one root. Reproduced by lane-falsify-def4 probe p3 T3.6 (2/2 runs,
`report.json` target 3 verdict `DEFECT`, `new_defects[0] id=D1-different-id-concurrent-generation-invariant`).

Required invariant:

> **AT MOST ONE GENERATION ID MAY WIN THE FIRST-PUBLICATION / ROOT-COMPATIBILITY DECISION
> FOR ONE INDEX ROOT.**

## 2. Files inspected (anchors as seen in this lane; see §10 on drift)

| file | anchors inspected |
| --- | --- |
| `experiments/persistent_local_index/storage.py` | `generation_paths` (`:143-153`), `open_or_create_generation` (`:156-214`, docstring `:157-177`), `_reject_sibling_generation_with_other_space` (`:217-250`), `_ensure_generation_state` (`:253-280`), `connect_db` (`:283-310`), `WriterLock` (`:318-342`), `append_source_segment` (`:437-535`), `_write_manifest_mirror_from_paths` (`:538-548`) |
| `experiments/persistent_local_index/indexer.py` | `index_inputs` (`:357-404`): lock path derivation `:377`, `with WriterLock`: `:378`, `open_or_create_generation`: `:379`, `WRITER_LOCK_PATH_MISMATCH` guard `:380-382`, long-lived generation lock across all of `index_one_source` `:389-395` |
| `experiments/persistent_local_index/model_space.py` | `_manifest_payload` (`:225-240`), `write_manifest` temp+`os.replace` atomicity (`:243-271`), `load_manifest` (`:282-295`), `validate_manifest_compatibility` (`:298-334`), `generation_spec_from_manifest` (`:337-359`) |
| `experiments/persistent_local_index/search.py` | `_raise_if_sibling_space_conflicts` (`:606-635`) — a second, query-side copy of the same sibling rule; `generations.iterdir()` at `:615` |
| `experiments/persistent_local_index/cli.py` | `_existing_generations` (`:125-134`): enumerates `generations/*/manifest.json` |
| `experiments/persistent_local_index/tests/test_indexer.py` | `test_lock_refused_writer_creates_no_generation_state` (`:345-385`), exact-tree assertion `:374-378`, current concurrency-adjacent tests |
| `experiments/persistent_local_index/tests/test_storage.py` | `test_sibling_space_refusal_leaves_no_orphan_generation_directory` (`:191-212`), `WriterLock` refusal test (`:193-202`) |
| `experiments/persistent_local_index/tests/test_model_space.py` | `test_legitimate_existing_generation_still_opens_and_indexes` (`:349-361`) |
| `tests/vip_fvs/adversarial/test_k_cli_falsify.py` | `_generation_dir` helper (`:157-160`), `:241`, `:747`, fail-closed `assert not (index_root/"generations").exists()` (`:587`, `:708`) |
| `src/gate2/rootc_observe.py` | read-only observer path layout (`:310`, `:374`) — explicit paths, no enumeration |
| `.orchestration/.../root-l/problems/register.json` | `PROB-L-DEF4-SINGLE-WRITER-INIT` required properties + K digest |
| `.orchestration/.../root-l/lanes/falsify-def4/{report.json,p3_lock_ordering.py,_common.py}` | D1/T3.6 evidence, probe harness conventions |
| `.orchestration/.../root-k/interface_digest.json` | `K_PUBLIC_INTERFACE_DIGEST = ddcf7ce4…4e18`; `storage` public surface = `GenerationPaths, SCHEMA_SQL, WriterLock, append_source_segment, connect_db, generation_paths`; `indexer` surface = `GenerationSpec, IndexSummary, SourceIndexResult, index_inputs, index_one_source` |

## 3. What I verified empirically (probes in `/tmp`, never in the repo)

Method: `/tmp/l2r4-base` = byte copy of the package at base SHA (`storage.py` sha256
`4932bbe8f78817dca70729925343e2b7c40989bacd7032fd0716a4e7bf632af4`). Probe
`/tmp/l2r4_probe.py` spawns **fresh real OS processes**, each waiting on a gate file, each
calling the real `open_or_create_generation` with its own spec (different
`processor_digest` ⇒ different `space_id` ⇒ different `generation_id`).

* **Natural timing, 2 children, 10 reps: `manifests=1` ×4, `manifests=2` ×6 → 6/10 violate
  the invariant.**
* **Natural timing, 4 children, 10 reps:** tallies `manifests=1` ×4, `=2` ×4, `=3` ×1,
  `=4` ×1 — one run published **four** generations in one root.
* **Amplified window** (child monkeypatches the sibling check with a 0.75 s sleep after the
  real scan — a faithful amplification of the existing check-then-act gap, not a new
  defect): `manifests=2` ×6/6.
* Patched variant (candidate a, implemented only in a `/tmp` copy) → `manifests=1` **6/6
  amplified, 10/10 natural-2, 10/10 natural-4**, loser in every run refused with
  `ValueError: SEMANTIC_SPACE_MISMATCH:processor_digest:…`, zero hangs.
* Patched variant, same-generation path through the public `index_inputs`: a second
  process while the parent holds the generation `WriterLock` still fails with
  `RuntimeError: CONCURRENT_WRITER` and the before/after tree diff is **exactly empty in
  both the base tree and the patched tree** — the accepted DEF-4 property is preserved
  bit-for-bit, and the root-lock artifact is not even created on that path (the generation
  lock is taken first and refuses before `open_or_create_generation` is entered).
* Stale/crash story: a holder killed with the root lock held did not block the root
  (`OPENED` in 0.002 s); a live-but-stuck holder failed closed with
  `RuntimeError:ROOT_LOCK_TIMEOUT` at 0.809 s against a 0.8 s bound; a leftover
  `.root.lock` file with no live holder acquires cleanly.
* Existing suite on the patched copy: 124/127 passed. The 3 failures were: 1 pre-existing
  (identical on the unpatched copy — `NameError: read_manifest_committed_rows` in
  `test_indexer.py`, a concurrent sibling lane's in-flight edit) and 2 caused solely by new
  `.root.lock` **enumeration** expectations (§9).

These probes are design validation, not the required concurrency test; §8 specifies the
test to commit.

## 4. Candidate mechanisms and their adjudication

Common ground truth used throughout:

* The mechanism only has to make **one** decision atomic: *"no compatible sibling exists
  yet, therefore I am the first generation of this root"* → then publish. It does not have
  to cover indexing.
* `indexer.index_inputs` already takes the generation-specific `WriterLock`
  (`indexer.py:377-378`) and holds it across the whole invocation. Any new guard is
  therefore an **inner** lock: `WriterLock(generation) → root guard`, one global order,
  no cycle.
* "Generation state" = anything a later reader/writer treats as generation identity or
  generation authority: `<gen>/manifest.json`, `<gen>/index.sqlite` (+ WAL/SHM), the
  `generation_state` row, `vectors.f32` content, `thumbs/`, `staging/`. A synchronization
  artifact (an empty lock/claim file created by the guard itself, containing no identity)
  is not generation state. The accepted baseline already concedes exactly this: lane
  falsify-def4 recorded that a lock-refused writer legitimately creates
  `generations/<id>/` + `writer.lock` and called that "the documented baseline".

### (a) Index-root-scoped `flock` held across sibling-check → first-manifest-publication

*Mechanism.* `generations/.root.lock` (dot-prefixed, empty, no identity) is `flock`ed
`LOCK_EX` for the check-plus-publish window only. Candidate design acquires it **inside**
`open_or_create_generation`, in the `manifest_absent` branch, with a bounded non-blocking
retry loop (`LOCK_NB` + short sleep + deadline). `WriterLock` is not modified; the same
primitive is reused at the `fcntl.flock` level.

*Order.* `WriterLock(generations/<G>/writer.lock)` first (`indexer.py:378`), then
`.root.lock`, held across `_reject_sibling_generation_with_other_space` → `mkdir` →
`write_manifest`, released immediately after the manifest is published. Still held (inner)
while the outer generation lock stays held for the rest of the invocation; the root lock is
never held while waiting for any other lock.

*Loser path.* `CONCURRENT_WRITER` (generation lock) → unchanged. Same-root
different-generation loser: blocks on the root lock for at most the winner's
millisecond-scale window, then enters the guarded section, re-probes, finds the winner's
`manifest.json`, and is refused by the **existing** `_reject_sibling_generation_with_other_space`
(`SEMANTIC_SPACE_MISMATCH:<field>` or `GENERATION_MISMATCH:generation_id`).

*Artifacts before refusal.* Generation state: **none** — the sibling check runs before the
`mkdir` loop, so no generation directory, no manifest, no DB, no WAL/SHM, no
`generation_state` row is created by the refusal. The only new artifact ever produced is
`generations/.root.lock` (an empty mechanism-owned file), and only when the writer got far
enough to contend for it.

*DEF-4 compatibility.* Preserved exactly. Same-generation second writer is refused by the
generation-specific `WriterLock` **before** `open_or_create_generation` is entered, so it
never creates even the root-lock file (probe: empty tree diff, §3).

*Stale recovery.* No stale state exists to recover: the kernel drops an `flock` when the
holding process dies or closes the fd, so a crashed holder cannot block the root (measured:
`OPENED` in 0.002 s after `SIGKILL`). The `.root.lock` file may persist at rest, which is
inert: any process acquires it if no live holder exists. A *live* pathologically-held lock
fails closed at the deadline (`ROOT_LOCK_TIMEOUT`) instead of hanging.

*Winner guarantee.* Only a writer that, **while holding the root lock**, saw no incompatible
sibling and then wrote the manifest can reach `write_manifest` for a *new* generation.
`write_manifest` (`model_space.py:243-271`) is already atomic (temp + `fsync` +
`os.replace`), so publication is a single atomic event inside the guarded section. No other
generation id can be inside that section concurrently, so no second id can reach
`write_manifest` at all.

*Existing guard.* Kept verbatim, unchanged signature and behaviour, now called under mutual
exclusion.

*Verdict.* **RECOMMENDED.**

### (b) Atomic `O_CREAT|O_EXCL` claim file naming the winning generation id

*Mechanism.* `generations/.root.claim` is created with `open(..., O_CREAT|O_EXCL)` and
contains the winner's `generation_id`. Failure means another id already claimed the root.

*Order.* Generation lock → claim attempt; the claim is the exclusion primitive, so it must
be taken before the sibling scan and held (as a durable file) through publication.

*Loser path.* Reads the claim, refuses with a new error naming the recorded winner.

*Artifacts before refusal.* Generation state: none. Artifact: `.root.claim`, which is
created only by a writer that won the claim — so the *losing* writer creates nothing except
the generation-lock directory. This is the strongest "no artifact on the loser path"
property of the four candidates.

*DEF-4 compatibility.* Satisfied for the generation-lock refusal (that path never reaches
the claim).

*Stale recovery.* This is the disqualifier. A durable claim has no owner liveness in it, so
a crashed winner leaves the root permanently claimed. Recovery needs a documented rule
(record a pid + start time and probe liveness; or compare claim mtime against a threshold;
or store the winner's manifest digest and treat "claim present, no manifest" as
reclaimable). Every one of those rules is a heuristic with a real false-negative (pid reuse,
a very slow legitimate first index, an operator copying a tree) or a real false-positive
(reclaiming while the original winner is still alive → the defect reopens). The protocol
also invites an operator to *read* the claim file and infer an owner, which is exactly the
"silently switch the architecture to a durable multi-generation registry" direction the
constraints forbid.

*Verdict.* **REJECTED** — reintroduces a stale-state failure mode that a kernel-released
advisory lock does not have, and needs a new recovery protocol to be safe.

### (c) Publish-then-verify (write manifest atomically, then re-scan, back off / roll back)

*Mechanism.* No new lock. After `write_manifest`, re-scan siblings; if a different id has
also published, deterministically pick a winner (e.g. lexicographically smallest id) and
have the loser delete its own generation tree and refuse.

*Order.* Unchanged; there is no exclusion window at all — the decision is made *after* the
irreversible act.

*Loser path.* The loser must remove a generation tree it has already published (manifest
exists) and may already have indexed into (`index.sqlite`, `vectors.f32`, published
thumbnails, `generation_state`). Refusal-after-publication is observable: between the two
publications a concurrent reader or a `search.query_generation` call can legally observe two
generations and pick either.

*Artifacts before refusal.* The loser creates **full** generation state (manifest, DB,
schema, `generation_state` row, vectors file, thumbs, staging) and then tries to delete it.
That is precisely the DEF-4 family of defect — "state created before the guard that can
refuse the writer" — reintroduced at a larger scale.

*Constraint check.* "A losing new-generation writer must not leave a second USABLE
generation identity behind" is unsatisfiable in general here: the loser's identity was
usable from the moment it published, and rollback cannot un-observe it; and if the loser is
killed between publishing and rolling back, the second identity survives permanently with
no recovery authority. It also cannot be done in `storage.py` alone — the rollback has to
reason about already-committed source rows.

*Verdict.* **REJECTED** — trades a check-then-act window for a publish-then-unpublish
window, violates the DEF-4 property by construction, and cannot guarantee the
"no second usable generation identity" requirement.

### (d) Widen the generation-specific lock to the index root

*Mechanism.* One `gen-root`-scoped lock file for the whole root (e.g.
`generations/writer.lock`), acquired for the entire `index_inputs` invocation instead of the
per-generation file; the sibling check then runs inside it.

*Order.* Single lock, trivially ordered; no deadlock. But it replaces the accepted
`WriterLock` semantics rather than adding a guard.

*Loser path.* A same-generation second writer is now refused by the **root** lock, not by
its generation lock. The refusal reason changes from "someone is writing this generation" to
"someone is writing this root", which is a semantic regression for the accepted property
and changes the meaning of the existing lock path contract.

*Constraint check.* `indexer.py:380-382` (`WRITER_LOCK_PATH_MISMATCH`) exists precisely to
assert that the held lock protects *exactly the generation that was opened*; a root-scoped
lock breaks that invariant, so `indexer.py` must change too — the mechanism is not
implementable in `storage.py` alone. It also serializes unrelated indexing work for the
whole run, because the generation lock is deliberately held across every
decode/embed/commit. It additionally leaves a `generations/writer.lock` residue that
existing lock-path equivalence probes (`x_lock_equiv.py`) and the `generations/*/writer.lock`
layout assumptions would need to be renegotiated.

*Verdict.* **REJECTED** — changes the accepted generation-lock contract and forces
`indexer.py` changes to a passing, already-falsified-and-accepted surface.

### (e) Atomic `mkdir` claim on a root-scoped candidate directory (added; found while enumerating)

*Mechanism.* `generations/<id>.claim` created with `os.mkdir()` (`exist_ok=False`) as the
atomic claim; or the generation directory itself created with `exist_ok=False` as the claim.

*Why rejected.* It makes "I am the first generation" atomic without a lock, but the claim is
a durable directory with no liveness, so it inherits candidate (b)'s stale-state problem —
and it is worse in one respect: for a **same-generation** second writer it changes the
failure mode from `RuntimeError: CONCURRENT_WRITER` to `FileExistsError`, breaking
"same-generation concurrent writers still fail closed exactly as today".

### (f) Lock the `generations/` directory fd itself (`flock` on a directory)

*Mechanism.* `flock(LOCK_EX)` on an `O_RDONLY` fd of `index_root/generations`, no new file at
all.

*Why rejected (recorded as an honest sixth candidate).* It genuinely creates no artifact, but
it makes the lock identity depend on a user-visible directory that an operator or another
tool can replace (`rm -rf generations`) mid-run, and locks-on-directories are a less tested,
platform-variant primitive than locking a regular file. The accepted, already-falsified
`WriterLock` pattern is a file, and consistency with the accepted primitive is worth more
here than removing one inert dotfile.

## 5. Recommendation

**Candidate (a)** — an index-root-scoped `flock` on `index_root/generations/.root.lock`,
acquired as an *inner* lock inside `open_or_create_generation` and held exactly across the
sibling-compatibility check and the first manifest publication, with a bounded non-blocking
acquisition (`ROOT_LOCK_TIMEOUT`).

*Single most important reason.* It is the only candidate that makes the check-and-publish
decision atomic using a primitive whose release is **owned by the kernel**, so there is no
stale-state recovery protocol to get wrong, while creating **zero** generation-state
artifacts on the losing path — the losing writer is refused by the pre-existing check, before
the `mkdir` loop, and the only thing it can ever leave behind is an empty, identity-free
lock file owned by the synchronization mechanism, which the accepted DEF-4 baseline already
sanctions.

*Main residual risk.* Every enumeration of the `generations/` directory must tolerate the
new dot-prefixed entry: `sorted(generations.iterdir())` currently feeds generation selection
in `tests/vip_fvs/adversarial/test_k_cli_falsify.py` (`:157-160`, `:241`, `:747`) and two
in-package tests (`test_storage.py:212`, `test_model_space.py:360-361`), while the production
scans (`storage.py:230`, `search.py:615`, `cli.py:130`) already skip entries without
`manifest.json` and are unaffected. If those assertions are not migrated to filter
dot-prefixed entries, the repair will look like a regression. Secondary residuals: the
bounded-wait loop must pick a bound short enough to never look like a hang and long enough
to never fire under a healthy holder; and a pathologically held root lock now refuses with
`ROOT_LOCK_TIMEOUT` instead of hanging (a deliberate fail-closed liveness bound).

*Files required.* `experiments/persistent_local_index/storage.py` only, plus tests.
**`indexer.py` is NOT needed**: `index_inputs` already takes `WriterLock(generations/<G>/writer.lock)`
before calling `open_or_create_generation` (`indexer.py:377-379`), which is exactly the
inner-lock ordering the design relies on, and `WRITER_LOCK_PATH_MISMATCH`
(`indexer.py:380-382`) stays true because the generation lock path is unchanged.

*Implementation sketch (storage.py only).*

1. Constants: `ROOT_LOCK_FILENAME = ".root.lock"`, `ROOT_LOCK_TIMEOUT_SECONDS = 30.0`,
   `_ROOT_LOCK_POLL_SECONDS = 0.01`.
2. Private bounded-acquisition helper next to `WriterLock` (or reuse `WriterLock` with an
   optional bounded-retry deadline — `WriterLock.__init__`'s signature is *not* part of the
   frozen public surface, but keeping `WriterLock` untouched is the smaller diff): acquire
   `fcntl.flock(fd, LOCK_EX|LOCK_NB)` on `generations/.root.lock`, retrying with
   `time.sleep(poll)` until the deadline, then `raise RuntimeError("ROOT_LOCK_TIMEOUT")`;
   release with `LOCK_UN` + `close` in a `finally`, and **never** leave the fd open.
3. Restructure the `else` branch of `open_or_create_generation` into:
   pre-probe → if manifest present, resume-validate; else take the root lock → re-probe
   (if a manifest appeared, take the resume path and refuse rather than overwrite) → sibling
   check → `mkdir` → `write_manifest` → release the root lock. Keep the trailing idempotent
   `mkdir` loop and the `paths.vectors.touch` / `paths.lock.touch` / `connect_db` sequence
   unchanged so resume ordering is untouched.
4. Do not touch `_reject_sibling_generation_with_other_space` (kept verbatim), `write_manifest`,
   or any signature. `open_or_create_generation` and `index_inputs` signatures are unchanged,
   so `K_PUBLIC_INTERFACE_DIGEST` stays `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`
   (verified from `root-k/interface_digest.json`: neither `open_or_create_generation` nor any
   new module-level constant is in the digested public surface; `storage`'s digested names are
   `GenerationPaths, SCHEMA_SQL, WriterLock, append_source_segment, connect_db, generation_paths`).

## 6. Why the frozen constraints are all satisfied (checklist for candidate a)

| constraint | how (a) satisfies it |
| --- | --- |
| local-only, no service/lease/new dependency | `fcntl.flock` + `os`, already imported in `storage.py` |
| deterministic acquisition order | `WriterLock(generation)` → `.root.lock`; the root lock is never held while acquiring anything else |
| no deadlock with the accepted `WriterLock` | the only order is generation-then-root; a writer that loses the generation lock never reaches the root lock; a single root lock means no multi-root cycle |
| DEF-4 preserved (lock-refused writer creates no generation state) | refused at `indexer.py:378` before `open_or_create_generation`; measured tree diff exactly empty |
| no silent switch to multi-generation-per-root | the sequence-decision is still "exactly one generation per root"; the sibling check remains the authority and still refuses |
| same-generation concurrent writers fail closed exactly as today | generation `WriterLock` unchanged, same `RuntimeError: CONCURRENT_WRITER`, same artifact footprint |
| different-generation concurrent writers cannot both publish | only one id can be inside check+publish; measured 0/26 violating runs after the patch vs 17/26 before |
| losing new-generation writer leaves no second usable generation identity | refusal happens before `mkdir`/manifest; the loser's tree contains no manifest, DB, vectors or `generation_state` |
| public signatures unchanged / K digest stable | no signature, dataclass field or public name changes; `GenerationPaths` untouched |

## 7. Adjacent surfaces deliberately NOT changed

* `search._raise_if_sibling_space_conflicts` (`search.py:606-635`) is the read-side copy of
  the same rule. It is not a publication decision and needs no lock; a reader racing a
  first publication can still observe "no generation" or "one generation", both of which are
  consistent. Changing it would exceed the lane's authority and is not required for the
  invariant.
* `src/vip_fvs/coordinator.py`, `src/gate2/rootc_observe.py` and the `vip_fvs` adapters use
  explicit `<root>/generations/<id>/…` paths, so the new dotfile cannot affect them.
* The concurrent sibling lanes' in-flight edits (`_restore_prior_committed_boundary`,
  achieved-size short-write check in `append_source_segment`; `validate_generation_id` +
  `GenerationSpec.__post_init__` in `model_space.py`) touch different regions of
  `storage.py`/`model_space.py` than this design; no overlap was found. Note that
  `validate_generation_id` forbids `.`/`..`/separators, so a generation id can never collide
  with `.root.lock`.

## 8. Concurrency test design (fresh real processes, not sequential mocks)

**Shape.** A new standalone test module (suggested
`experiments/persistent_local_index/tests/test_concurrent_root_publication.py`) that spawns
**fresh real OS processes** via `multiprocessing.get_context("spawn")` (each child is a
genuine interpreter with its own module state) or `subprocess.run([sys.executable, "-c", …])`.
No mocks, no threads, no `fork` inheritance. Two writer kinds: `spec_a` and `spec_b` differing
only in a `SemanticSpace` field (`processor_digest`) so their `generation_id`s differ and
their spaces are genuinely incompatible.

**Race window.**

1. Parent creates a fresh `index_root` under `tmp_path` and a gate path.
2. Each child is started and spins on `os.path.exists(gate)` (no sleep-before-work, no
   `sleep` racing), then calls the real `index_inputs(media_dir, index_root, spec_kind, embedder)`
   with a **shared spawn `Barrier(n)`** so all writers are released from the barrier
   simultaneously.
3. `media_dir` is an **empty directory** for the invariant test (all writers reach the
   sibling check in microseconds and short-circuit; independent of any model or ffmpeg), and
   a **tiny synthetic ffmpeg video** for the deeper `@requires_ffmpeg` "loser does no index
   work" test.
4. **Forced overlap amplifier (the deterministic discriminator), guarded by an explicit test
   seam:** in a designated "forced-window" variant, each child monkeypatches
   `persistent_local_index.storage._reject_sibling_generation_with_other_space` to
   `real(...)` followed by a ~0.75 s pause **before** returning. Pre-fix this guarantees both
   writers are inside the scan window and produces two manifests (measured 6/6); post-fix the
   root lock serializes them, one child is blocked at root-lock acquisition, the first
   publishes, and the second then fails the sibling check — the same fixture therefore proves
   detection power and repair on the same code path. Keep this variant as a separate test id
   (e.g. `test_l2r4_forced_window_invariant`) so a fast CI run can deselect it.

**Repetitions.** 12 iterations × 2 writers by default for the natural variant, plus 4
iterations × 4 writers for the multi-way variant, plus 4 iterations for the forced-window
variant; scale up with `VIP_L2R4_RACE_REPS` (the exploratory probe reached 0/26 violating
runs post-patch and 17/26 pre-patch, so 12 is comfortably above the detection floor).

**Assertions (per iteration).**

1. **Exactly one winner:** exactly one child reports `OPENED` and exactly one distinct
   `generation_id` appears in the set of opened ids.
2. **The loser refuses:** every other child exits non-zero with a typed refusal —
   `RuntimeError: CONCURRENT_WRITER` or `ValueError` whose message starts with
   `SEMANTIC_SPACE_MISMATCH:` or `GENERATION_MISMATCH:` (never a bare traceback-only
   non-zero, and never a *successful* second open).
3. **Exactly one manifest:** `len(list(index_root/"generations"/"*/manifest.json")) == 1`.
4. **No second usable identity:** for every directory under `generations/`, only the winner's
   contains `manifest.json`; no loser directory contains `index.sqlite`, `vectors.f32`,
   `thumbs/`, `staging/`, and no non-winner DB contains a `generation_state` row (assert with
   the existing `_generation_state_row_count` idiom).
5. **The invariant holds across the tree:** the union of `generation_state.generation_id`
   values across all `generations/*/index.sqlite` is exactly the single winner's id.
6. **No deadlock / bounded liveness:** every child terminates inside a hard per-child
   `timeout` (suggested 30 s; exploratory runs finished in < 1 s) and the iteration total is
   bounded; any `TimeoutExpired` fails the test after killing the children.
7. **DEF-4 regression guard (in the same module):** the parent holds
   `WriterLock(generation_paths(index_root/"generations"/spec_a.generation_id).lock)`, spawns
   one child with `spec_a`, and asserts (i) `RuntimeError: CONCURRENT_WRITER`, (ii) the
   before/after recursive tree snapshot is **identical**, and (iii) the expected tree is
   exactly `generations/`, `generations/<id>/`, `generations/<id>/writer.lock` — i.e. the new
   root artifact is *not* created on the generation-lock refusal path.
8. **Deterministic loser identity is NOT asserted** (which id wins depends on scheduling) —
   only "exactly one" plus "the refusal is a sibling refusal". This is what keeps the test
   deterministic rather than flaky.

**Determinism strategy.** A spawn `Barrier` gives a reproducible release point; the
forced-window variant makes the pre-fix defect deterministic (its pre-fix failure is
`len(manifests) == 2`, measured 6/6); assertions are scheduling-order-independent invariants;
no assertion encodes timings; media is either an empty directory or a saved tiny fixture
(never ffmpeg timing); the child entry point is a module-level function so `spawn` can pickle
it; child stdout/stderr is captured and parsed as JSON so a crash is a loud failure rather
than a false pass.

**Timeout bound.** Per-child 30 s; whole module goal ≤ 180 s at default repetitions (each
iteration's children finish in < 1.5 s in the exploratory probes).

## 9. Test-surface migrations implied by the recommendation

These are consequences, not opinions; they must ship with the repair or it will look like a
regression (measured on the patched `/tmp` copy: 124/127 passed; the 2 real failures are
exactly these two enumerations, plus 1 pre-existing unrelated `NameError`):

* `experiments/persistent_local_index/tests/test_storage.py:212` —
  `sorted(entry.name for entry in generations_dir.iterdir()) == [first.generation_id]` must
  tolerate the dot-prefixed root-lock entry (filter `entry.name.startswith(".")` or
  `entry.is_dir()`), with `after == before` at `:210` still asserting that the *refused*
  writer added nothing.
* `experiments/persistent_local_index/tests/test_model_space.py:360-361` — same enumeration,
  same filter.
* `tests/vip_fvs/adversarial/test_k_cli_falsify.py:157-160` (`_generation_dir` helper, used at
  `:220`, `:653`, `:809`), `:241`, `:747` — `len(...) == 1` must filter dot-prefixed entries.
  The fail-closed assertions at `:587` and `:708` (`assert not (index_root/"generations").exists()`)
  still hold: a CLI validation refusal happens before any lock is taken.
* `test_indexer.py:345-385` (the accepted DEF-4 test) needs **no** change — verified passing
  unchanged on the patched copy.

## 10. Note on line drift (explicit)

Every line number in this note and in `report.json` was read from
**`storage.py` as this lane first inspected it at base SHA `491cf6c8`
(22149 bytes, sha256 `4932bbe8…32af4`)** for `open_or_create_generation`
(`:156-214`), `_reject_sibling_generation_with_other_space` (`:217-250`), `WriterLock`
(`:318-342`), and from the `indexer.py`/`model_space.py` present at that moment. While this
lane ran, sibling writer lanes concurrently edited `storage.py`, `indexer.py`,
`model_space.py` and their tests; the working tree now has `storage.py` at 644 lines with
`open_or_create_generation` at `:163`, `_reject_sibling_generation_with_other_space` at
`:224`, `WriterLock` at `:325`, and `indexer.py` at 490 lines with the lock path at `:463`
and `open_or_create_generation` call at `:465`. **All line numbers in this lane's artifacts
may be stale by the time they are read; anchor on function names, not line numbers, and
re-derive before editing.** The empirical probe snapshot in §3 was taken from the base-SHA
bytes of `storage.py` and is reported against that hash, not against the current working
tree.

## 11. Open questions and blockers

Open questions (for the parent/integrator, not blockers):

1. Should the bounded-wait bound be a module constant (proposed) or a value derived from the
   caller's own liveness expectations? A constant keeps signatures frozen; an argument would
   change `open_or_create_generation`'s signature and is therefore out of bounds.
2. Is the new refusal string `ROOT_LOCK_TIMEOUT` acceptable vocabulary, or must all
   root-guard refusals be reported as `CONCURRENT_WRITER` so that callers have exactly one
   refusal token? (Either is safe for the invariant; the probes used `ROOT_LOCK_TIMEOUT`.)
3. Should the repair also add the same root-scoped serialization to the *read-side*
   `search._raise_if_sibling_space_conflicts`? This lane recommends no (a reader has no
   publication decision), but the parent should record the decision explicitly since
   `search.py` is a sibling lane's surface.
4. Ownership: `tests/vip_fvs/adversarial/test_k_cli_falsify.py` is outside the DEF-4 repair's
   authorized file set (`indexer.py`, `storage.py`, `test_indexer.py`, `test_storage.py`).
   If the K digest must include a test-surface migration there, that is an authority
   question for the owner, not for this lane.
5. Localization risk: on a future shared-read-only index root the root-lock file must be
   creatable (`generations/` must be writable) — already true, since the generation directory
   itself is created there.

Blockers: **none.** All probes and the design validation ran read-only against `/tmp`
copies; no product/test/schema file in the repository was modified by this lane.
