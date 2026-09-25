# lane-falsify-l2r6b — independent adversarial falsification of the L2-R6b symlink-confinement fix

**Base SHA (brief):** `670388d3cbb07ca14b0fa7caa6b6894cddfe3cd7` (verified, `git status --porcelain -uno` empty at lane start)
**HEAD at finish:** `a50377394b79f3246e2494cf653e72bd6ecf5071` — a concurrent, root-authorized test-only commit made **during** this lane (see §6)
**Verdict:** **DEFECT_FOUND** — all nine required attack-list cases HELD; one *residual* escape of the same class remains one level deeper than the fix's two declared rules. The known race is recorded as `SCOPE_LIMITATION_NOT_A_DEFECT`.
**Confidence:** HIGH. **Blockers:** none.
**Write discipline:** this lane wrote only inside its own lane directory and `/tmp/falsify-l2r6b`. No product file, test file or git state was modified by this lane.

---

## 0. What was attacked

| # | Required case | Result |
|---|---|---|
| 1 | Child symlink → external absolute target (both join sites) | **HELD** (typed refusal, external delta `[]`) |
| 2 | Child symlink → real sibling (no alias adoption) | **HELD** (sibling tree + manifest byte-identical) |
| 3 | `generations` directory symlink → external | **HELD** (`MANAGED_GENERATIONS_DIR_IS_SYMLINK`) |
| 4 | Dangling child symlink | **HELD** (refused; target not created, symlink not unlinked) |
| 5 | Honest real child — resume (positive control) | **HELD** (`created_at` preserved, empty delta) |
| 6 | Honest absent 64-hex child — initialize (positive control) | **HELD** |
| 7 | 15-form lexical corpus × 3 layers | **HELD** (13 typed refusals, 2 OS refusals, 0 artifacts outside root) |
| 8 | Direct `open_or_create_generation` | **HELD** (incl. duck-typed escaping ids → `index_root` stays empty) |
| 9 | `index_inputs` PRE-LOCK non-mutation | **HELD** (9 probes, `sandbox_delta == []`, `generations` never created) |
| — | Extra attacks (chains, relative, `.`/`..`, index_root, file target, hard link, dangling managed dir, self/mutual recursion, root/ancestor symlink, NFC/NFD, case-only, prefix) | **HELD** except where noted |
| — | **Descendant symlink inside a real generation dir** | **DEFECT (residual)** |
| — | **Check-then-use race (real 2nd OS process)** | **SCOPE_LIMITATION_NOT_A_DEFECT** |

Every probe was executed **twice** (two independent sandboxes, `rep 1` / `rep 2`) and the two runs are byte-identical apart from the `rep` label and the sandbox path. 59 probe records, 54 `HOLDS`, 3 `DEFECT`, 1 `SCOPE_LIMITATION_NOT_A_DEFECT`, 1 `NOT_OBSERVED`.

Re-runnable probes live next to this memo in `probes/`; the exact commands are in `report.json → reproduce`.

---

## 1. THE DEFECT — FL2R6B-D1 (MEDIUM): residual escape at a DESCENDANT of the generation directory

### What the fix declares and implements

`model_space.validate_confined_generation_root()` implements exactly two filesystem rules:

1. `index_root/generations` must not itself be a symlink (`os.path.islink`);
2. `index_root/generations/<id>` must not exist as a symlink, dangling included (`os.path.lexists` + `os.path.islink`).

Both rules hold in every probe. But the commit message also claims the primitive

> "requires the child to resolve to exactly ONE real component beneath the RESOLVED generations directory"

The implementation performs **no `resolve`** and checks **no descendant**. That gap is real:

### The escape (executed twice per variant)

```
index_root/generations/<valid-64-hex-id>/        <- REAL directory  => rules 1 and 2 PASS
    writer.lock   -> <external>/escaped.lock     <- symlink
    index.sqlite  -> <external>/escaped.sqlite   <- symlink
    vectors.f32   -> <external>/escaped.f32      <- symlink
    thumbs        -> <external>/thumbs           <- symlink
    staging       -> <external>/staging          <- symlink
```

* `probe_all.py` **e11a** — direct `open_or_create_generation`:
  `external/escaped.lock`, `external/escaped.f32`, `external/escaped.sqlite` (40960-byte SQLite DB) created **outside** `index_root`; `attempt=OK GenerationPaths`.
* `probe_all.py` **e11b** — `index_inputs`: the **pre-lock** `WriterLock` follows `<id>/writer.lock` and creates the external file before anything else; `attempt=OK IndexSummary`.
* `probe_all.py` **e11c** — full honest index of a synthetic 1 s video with `thumbs`/`staging` symlinked: `external/thumbs/0.jpg` written outside `index_root`.

Pre-existing, not a regression — `probe_descendant_tree.py` produces the **identical** escape against the pre-fix product tree restored byte-identically from `07f0f16b` and against HEAD.

**Classification:** a real defect of the *confinement objective* (`SAFE_GENERATION_JOIN` is supposed to keep managed writes inside the operator root) but **outside the two rules the fix actually declared**, and not covered by any owner-stated exclusion. Recommended bounded follow-up: apply the same `lexists + islink` refusal to the generation directory's fixed descendant names (`manifest.json`, `index.sqlite`, `vectors.f32`, `writer.lock`, `thumbs`, `staging`), or record it explicitly as an owner scope limitation. Either way this is not an architecture redesign, so `GOAL_BLOCKED_ARCHITECTURE_DECISION` is not triggered.

---

## 2. THE RACE — `SCOPE_LIMITATION_NOT_A_DEFECT`

The brief's owner rationale, quoted: *"race-free defense against another process swapping directories between check and use is OUT OF SCOPE and would require a `GOAL_BLOCKED_ARCHITECTURE_DECISION`."*

`probe_race.py` is a **deterministic** 2-process proof (not a probabilistic loop), run twice:

1. `generations` is a real directory; the child is absent.
2. The parent takes an exclusive `flock` on the `generations` **directory inode** — the very lock `storage._RootPublicationLock` uses.
3. A **real second OS process** (`race_writer.py`) runs `index_inputs`; it passes **both** `validate_confined_generation_root` calls, creates `generations/<id>/writer.lock` (`saw_lock_file=true`), then parks in `_RootPublicationLock.__enter__` waiting for the parent's lock.
4. The parent unlinks `writer.lock`, `rmdir`s `generations/<id>` and replaces it with a symlink to the external directory.
5. The parent releases the lock; the writer resumes and performs the unguarded `mkdir` / `write_manifest` / `connect_db` **through the symlink**.

Result (both reps): `external/manifest.json`, `external/index.sqlite`, `external/vectors.f32`, `external/thumbs/`, `external/staging/`, `external/writer.lock` created; `writer_stdout` ends `WRITER_RESULT OK IndexSummary(...)`. Recorded as a documented scope limitation, **not** a defect of this fix, and no redesign is demanded.

---

## 3. Explicit NON-FINDINGS

* **NF-1** All nine required attack-list cases HELD; all probes deterministic across two reps.
* **NF-2** Lexical corpus: 13/15 forms refused with a typed `GENERATION_ID_*` token; the 300- and 5000-char ids are refused by the OS (`OSError [Errno 63] ENAMETOOLONG`) from `WriterLock`'s parent `mkdir`, before any lock file; only `index_root/generations` is created, **inside** the explicit root. Fail-closed. Note: `validate_generation_id` has no length bound — the refusal is environmental, which suffices for confinement.
* **NF-3** A symlinked `index_root`, or a symlinked **ancestor** of `index_root`, is **not** wrongly refused (e9a/e9b: honest open succeeds; artifacts land under the resolved operator root; the symlinks are left intact). The operator root is not redefined.
* **NF-4** Rule 1 is deliberately target-agnostic: a `generations` symlink pointing **inside** the root is still refused (x1) — documented behaviour.
* **NF-5** A **hard link** to an external FILE at `generations/<id>` is fail-closed: it is not a symlink, so the validator passes, and `WriterLock.__enter__`'s `parent.mkdir(exist_ok=True)` then raises `FileExistsError [EEXIST]`; the external file stays byte-identical (`HARD-TARGET-CONTENT`) and nothing is created. The refusal is incidental rather than typed — noted, not a defect.
* **NF-6** Hard link to a **directory**: `NOT_OBSERVED` — APFS refuses with `EPERM`.
* **NF-7** INFO residual (not a symlink-confinement defect): on this case-insensitive, normalization-insensitive volume, an id differing only by case or NFC/NFD from a **pre-existing empty** directory (no manifest, no DB) is adopted as the same inode and the manifest is written with the requested spelling. No escape and no cross-generation identity mixing — once **any** manifest or persisted DB identity exists the writer fails closed (`MANIFEST_MISMATCH` / `GENERATION_MISMATCH`) and the existing tree stays byte-identical (e10a/e10b). Pre-existing property of string-keyed ids on a folding filesystem, outside the symlink dimension.
* **NF-8** No regression in L2-R4 cross-generation locking (6 focused nodes), L2-R5 persisted-identity preflight (3 nodes) or same-generation DEF-4 refusal (`test_lock_refused_writer_creates_no_generation_state`).
* **NF-9** The companion test change at `a5037739` did **not** weaken the leak assertion (see §5).
* **NF-10** The 17 new L2-R6b nodes are not vacuous: against the pre-fix product files restored byte-identically from `07f0f16b` they are **15 failed / 2 passed** (the 2 are the positive controls); at HEAD **17 passed**.

---

## 4. Regression counts (stable state, `a5037739`, `test_indexer.py` blob `92bdce0c…`)

| Suite | Result |
|---|---|
| `experiments/persistent_local_index/tests` (`--ignore test_embedding.py`) | **288 passed, 10 skipped, 0 failed** (two consecutive runs, 18.34 s / 18.41 s) |
| `tests/gate2` | **231 passed, 0 failed** |
| `tests/vip_fvs` | **501 passed, 11 xfailed, 0 failed** (all 11 are pre-existing documented pins, each labelled "Pinned, not weakened") |
| canonical whole repo (`tests/ experiments/persistent_local_index/tests --ignore test_embedding.py`) | **1267 passed, 10 skipped, 11 xfailed, 0 failed** — three independent runs (108.78 s at `670388d3`; 80.48 s pre-commit; 79.10 s at `a5037739`) |
| K public-interface digest ×3 | `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`, `MISSING_SYMBOLS=none`, all three identical |

The 10 PLI skips are all `test_media_pts.py:36` "missing inherited synthetic fixture `/tmp/opt_media/{cfr,vfr}.mp4`" (9 cfr + 1 vfr) in an unmodified file — environmental and pre-existing.

**One intermediate run failed** (`1 failed, 1266 passed` at 20:02Z) on `test_fl2d1_index_inputs_prelock_join_creates_no_artifact[empty]` while the root's first-attempt test edit made that node snapshot the whole repository CWD; the root then replaced it with a private CWD and every later run is green. Root-confirmed, and this lane proved the mechanism independently (§5, induced churn).

---

## 5. Attacking the companion test change (`a5037739`) — NON-FINDING

The root asked specifically: *does the private-CWD node miss a leak the old repository-root snapshot would have caught?* **No.**

* **Leak-surface analysis** (`probe_leak_surface.py`): for all 12 FL2-D1 forms, the pre-fix first artifact (the generation lock path `<index>/generations/<form>/writer.lock`) lands **inside the sandbox/tmp_path** — 11 forms; the `[nul]` form is not creatable at all. **Zero** forms land in the repository tree, i.e. the old repo-root CWD assertion caught no leak for this code path that the new design misses. `private-cwd` is a child of `tmp_path`, and the **unchanged, unfiltered** `_fl2d1_snapshot(tmp_path) == before_parent` assertion covers that whole subtree, so the new node's detection set is a **superset** within `tmp_path`. The `{.git,.worktrees,__pycache__,.pytest_cache}` filter added by the abandoned first attempt is now a no-op inside the empty private CWD and is not load-bearing. The replacement assertion also became **stronger diagnostically**: it now names the leaked paths in its failure message.
* **Mutation experiment, independently reproduced** (`probe_mutation.sh`; mutation applied only to `/tmp` copies — neutralising the indexer pre-lock `validate_confined_generation_root` call to the pre-L2-R6 shape):

  | design | mutated | unmutated control |
  |---|---|---|
  | OLD (repo-root CWD) | **11 failed / 1 passed** | 12 passed |
  | NEW (private CWD) | **11 failed / 1 passed** | 12 passed |

  Identical detection. The single pass is `[nul]` in both, because `mkdir` raises `ValueError` on the NUL byte before creating anything (so `pytest.raises(ValueError)` is satisfied and every snapshot is unchanged). The repository `indexer.py` sha256 stayed `82e0bfc4ae528ce7806147a88d1ad9146f79cfca7c5dc676d13e7791972c1d97` before and after — the root's restore claim is confirmed.
* **CWD delta capture** (`cwd_delta_plugin.py`): the node's CWD snapshots are now `before_n=0 / after_n=0` for every form (empty private CWD by construction), 12 passed.
* **Mechanism of the old flake** (`probe_cwd_churn.py induce`, twice): under the old repo-root semantics, creating **one** file anywhere in the repository CWD — here a file under this lane's own authorized directory — changes the path set and would fail the assertion (`delta_added=[.../.induced_churn_repN]`). A 70 s organic monitor observed sibling-root `.worktrees/**/__pycache__/*.pyc` churn (excluded) plus this lane's own log creation.

---

## 6. Working-tree events during the lane (full disclosure)

At lane start `git status --porcelain -uno` was empty. At 20:01Z it showed ` M experiments/persistent_local_index/tests/test_indexer.py` (HEAD blob `011396f7` → worktree `f8735373`, mtime 19:59:21Z). This lane did **not** make that edit, reported it to the root immediately, and did **not** revert it. The root confirmed it as its own authorized edit, and it was later committed as `a5037739` (test-only; `model_space.py`/`indexer.py`/`storage.py` are byte-identical to `670388d3`, so every product-code probe in this report applies unchanged to the new HEAD). At lane finish `git status --porcelain -uno` is **empty** at `a5037739`.

The only untracked addition made by this lane is its own lane directory (`report.json`, `notes.md`, `logs/`, `probes/`).

---

## 7. Test-weakening sweep

`probes/sweep.py` over the mandated range `07f0f16b..HEAD`, at **both** endpoints:

* At `670388d3`: **694 added / 0 removed** test lines, **0** removed assertions, **0** removed test functions, **0** added skips/xfails. Purely additive.
* At `a5037739` (the mandated range now includes the root's test commit): **733 added / 2 removed** test lines, 85 added vs **1** removed assertion line. The removed line is `assert _fl2d1_snapshot(Path.cwd()) == before_cwd, "artifact in the CWD"`, replaced by `cwd_created = sorted(_fl2d1_cwd_snapshot(Path.cwd()) - before_cwd); assert cwd_created == [], f"… created {cwd_created} in the CWD"` plus a `monkeypatch.chdir(private_cwd)`. **Assessed as NOT a weakening** on the evidence in §5.
* Secondary range `bb764968..7255e14c` (earlier FL2-D1/D2 repair, outside the mandate): 472 added / 2 removed test lines, **0** removed assertions, 0 removed test functions, 0 added skips/xfails. The only removed `pytest.raises` is replaced by a token alternation `GENERATION_ID_|GENERATION_ROOT_ESCAPES_GENERATIONS_DIR` — nominally wider, still typed. Benign; recorded for completeness.

No added `skip`/`xfail`, no removed test functions, no loosened tolerances anywhere in the mandated range. The green suite is **not** a false green.

---

## 8. Conclusion

The L2-R6b two-rule contract is implemented correctly and robustly: every required attack held, twice, with zero artifacts outside the operator root, no alias adoption, no external-target mutation, and no regression. The fix's own claim is narrower than the confinement objective it serves: a pre-existing symlink one level **below** the selected child still redirects `index.sqlite`, `vectors.f32`, `writer.lock` and thumbnails outside `index_root` (FL2R6B-D1, MEDIUM, residual/pre-existing, bounded follow-up or explicit scope decision). The check-then-use race is confirmed with a deterministic 2-process PoC and is recorded as `SCOPE_LIMITATION_NOT_A_DEFECT` under the owner's stated exclusion.
