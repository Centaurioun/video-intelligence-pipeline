# lane-falsify-rule3 — independent adversarial falsification of RULE 3 (commit 9c49dd40)

**Lane**: `lane-falsify-rule3` (fresh, independent; did NOT author this fix)
**Base / head SHA**: `9c49dd401d7e99924f57f03db9cb88ad85458f1e` (verified with `git rev-parse HEAD` at lane start and finish; HEAD never moved)
**Verdict**: `DEFECT_FOUND` — rule 3's declared contract held on every attack, but the fixed name list it pins itself to is provably incomplete, and the author's disclosed U1/U3 hard-link residual is confirmed with a real external write.

Product files at HEAD (byte-identical to HEAD, never modified by this lane):

| file | sha256 |
|---|---|
| `model_space.py` | `62895ee4afa2457b878e0ec913549d07cb9473b341b3c76a21cd0150e50140b0` |
| `indexer.py` | `82e0bfc4ae528ce7806147a88d1ad9146f79cfca7c5dc676d13e7791972c1d97` |
| `storage.py` | `5ffa748448cd989a520d2f1308c02ac2bbfe81c3f57ef5ad353418da36727f16` |

`indexer.py`'s digest equals the value the prior lane recorded at `a5037739`, and `git diff --numstat a5037739..HEAD` touches only `model_space.py` + three test files — independently confirming the commit's claim that `indexer.py` and `storage.py` are byte-identical to the previous commit.

---

## 1. Headline: the fixed name list is NOT the real set of managed paths

Rule 3 iterates `model_space.GENERATION_DESCENDANT_ENTRY_NAMES`:

```
manifest.json, index.sqlite, vectors.f32, writer.lock, thumbs, staging
```

Those six are exactly `dataclasses.fields(generation_paths())` minus `root`. But the writer **causes three further names to exist** beneath `generations/<id>`:

| name | who creates it |
|---|---|
| `index.sqlite-wal` | SQLite, via `PRAGMA journal_mode=WAL` (`storage.py:473`) |
| `index.sqlite-shm` | SQLite, same path |
| `index.sqlite-journal` | SQLite rollback journal (delete journal mode) |

This is not my inference — it is the author's own docstring, `storage.py:372-374`:

> "reading a WAL-mode database makes SQLite create the sidecar `index.sqlite-wal`/`index.sqlite-shm` files. That is an unavoidable SQLite-internal artifact of reading a WAL database"

**The pinning test is self-referential.** `tests/test_model_space.py::test_fl2r6bd1_descendant_name_list_is_the_real_generation_layout` asserts

```python
actual = {getattr(layout, f.name).name for f in dataclasses.fields(layout) if f.name != "root"}
assert set(names) == actual
```

It binds the production list to the `GenerationPaths` **dataclass**, which omits the sidecars. So the guard cannot fail when the real created-path set grows. The commit's claim "PINNED to the real layout" is true only for a hand-maintained dataclass, not for the real set of paths the code writes.

### What actually happens at those three names

* **`index.sqlite-journal`, 0-byte live symlink → NOT REFUSED AT ALL.** Both sites return `outcome=OK`; the **full honest index runs to completion** (`root_delta` shows `index.sqlite`, `manifest.json`, `vectors.f32`, `thumbs/1.jpg` all changed) with `symlink_survived=True`. No external byte changed only because SQLite in WAL mode never opens the rollback journal.
* **`index.sqlite-wal` / `index.sqlite-shm` → refused, but by SQLite, not by rule 3.** Token is `OperationalError: unable to open database file` (not `GENERATION_ROOT_SYMLINK_INDIRECTION`).

I proved the attribution with a discriminator — identical content, regular file vs symlink:

| sidecar | identical content as a REGULAR file | same content as a SYMLINK |
|---|---|---|
| `-wal` (12392 bytes of `G`) | `OK` | `OperationalError: unable to open database file` |
| `-shm` (32768 bytes) | `OK` | refused |
| `-journal` (512 bytes) | `OK` | refused |

So containment at `-wal`/`-shm` rests on an **undocumented third-party guarantee** (SQLite 3.53.4 refuses symlinked WAL/SHM — source-level and unconditional here; `PRAGMA compile_options` lists no `*NOFOLLOW*` entry), not on the fix. **No escape was observed** in 78 sidecar configurations (11 sizes × 3 names × 2 sites, plus 7 names × 2 variants × 2 sites): zero external targets created or modified. Hence classification **latent coverage defect, not a demonstrated escape**.

**Recommended bounded action**: add the three sidecar names to `GENERATION_DESCENDANT_ENTRY_NAMES` (they are fixed names, so the `lexists`+`islink` refusal applies cleanly), *or* explicitly document + test the exclusion and name SQLite's refusal as the compensating control, and stop calling `generation_paths()` "the real layout".

---

## 2. Descendant coverage table (attack 1/2/4)

6 names × {live-file, live-dir, dangling} × {indexer PRE-LOCK, storage} = **36 cases, 36 REFUSED**, one rep-verified twice with byte-identical output.

| name | both sites | external delta | symlink |
|---|---|---|---|
| `manifest.json` | REFUSED | none (byte-identical) | preserved |
| `index.sqlite` | REFUSED | none | preserved |
| `vectors.f32` | REFUSED | none | preserved |
| `writer.lock` | REFUSED | none | preserved |
| `thumbs` | REFUSED | none | preserved |
| `staging` | REFUSED | none | preserved |

* Single token for all 36: `ValueError:GENERATION_ROOT_SYMLINK_INDIRECTION:MANAGED_GENERATION_DESCENDANT_IS_SYMLINK:<path>`
* `root_delta` empty for all 36 — **nothing at all is created**, not even by the PRE-LOCK `WriterLock`.
* `symlink_survived=True` for all 36 — refusal, not cleanup. No unlink, no "repair".
* Directory-vs-file type mismatches (dir where a file is expected and vice versa): 24/24 refused.
* Dangling descendant symlinks: 12/12 refused, absent target never created.

## 3. Disclosed residuals — plain confirmation/refutation

### U1/U3 — HARD LINK at a fixed descendant name → **CONFIRMED** (real external write)

I rebuilt the author's exact scenario: a **zero-row** real generation (`open_or_create_generation` only), then `os.link(external, generations/<id>/<name>)` so `os.path.islink` is `False` and rule 3 is structurally blind. Via `indexer.index_inputs`:

| name | external before | external after | verdict |
|---|---|---|---|
| `vectors.f32` | 21 bytes | **3072 bytes**, sha `235f825a9885c337` → `6e31b857e49d39bc`, nlink stayed 2 | **ESCAPE — exactly the author's 21→3072 claim** |
| `index.sqlite` | 40960 bytes | 40960 bytes, sha `b4f7a3cf95d55b29` → `a2c58cf0939996a0` | **ESCAPE (content changed)** |
| `manifest.json` | 941 bytes | 941 bytes, sha unchanged, **nlink 2 → 1** | no escape — `os.replace` severed the link |
| `writer.lock` | 0 bytes | 0 bytes | no byte delta (lock carries no content) |

Via `storage.open_or_create_generation` alone, no byte changed (a resume writes nothing before the row append). Deterministic across two reps; the only rep-to-rep difference is the manifest's `created_at` timestamp bytes.

This is a **static pre-existing state — not a check-then-use race and not a dirfd/openat redesign**, so it is *not* covered by the owner's two out-of-scope exclusions. It is the author's disclosed residual, so it is not a hidden defect. Hard links to *directories* are not permitted on this platform (`EPERM`), so only the four file-shaped names are reachable.

### U5 — symlink at the writer's random `staging/<sha16>-<uuid8>` child → **CONFIRMED** (gated by suffix prediction)

I froze `uuid.uuid4` to a fixed value so the 32-bit suffix became predictable, pre-created `generations/<id>/staging/<sha16>-<uuid8>` as a symlink to an external directory, then ran `indexer.index_inputs` with a second synthetic source:

```
outcome = OK        (no refusal)
external_before = {"kind":"dir","entries":[]}
external_after  = {"kind":"dir","entries":["frames","frames/s_000001.png","thumbs"]}
```

The escape is real and follows `staging.mkdir(parents=True, exist_ok=True)` into the external directory. `storage` alone produced no delta (it never reaches `index_one_source`). **Not refuted.** Reaching it in production requires predicting `uuid4().hex[:8]` = 32 bits; the `sha16` prefix is the source content hash and is fully known to an attacker who can read the source.

## 4. Non-findings (explicit)

* **NF-4 `thumbs/<row_id>.jpg` symlink is NOT an escape.** `_publish_thumbnails` uses `os.replace`, i.e. `rename(2)`, which **replaces the directory entry** rather than following it. External file stayed byte-identical (23 bytes, sha `c331f002b3100e18`); a real 677-byte JPEG landed inside the generation dir; the symlink was destroyed. Dynamic name — rule 3 could not enumerate it anyway.
* **NF-5 tmp names inert.** `index.sqlite.tmp` / `manifest.json.tmp` / `vectors.f32.tmp` / `writer.lock.tmp` are unrefused (not managed names) but no external target changed in 16 configurations. The writer's only temp artifact is `write_manifest`'s `tempfile.mkstemp('.manifest-*.tmp')` in the generation dir, which uses `O_CREAT|O_EXCL` and therefore cannot follow or adopt a pre-existing symlink.
* **NF-6 positive controls all pass.** PC1 real generation resumes (`SKIPPED_UNCHANGED`), `vectors.f32` and `thumbs/0.jpg` byte-preserved, nothing removed. PC2 absent honest 64-hex child initializes (all six entries). PC3 real *empty* child passes and initializes. PC4 a full honest 2 s index wrote both thumbnails **inside** `generations/<id>/thumbs/`; `index_root`'s only top-level entry is `generations/`; the only paths outside `index_root` are the pre-existing media input.
* **NF-7 rules 1 & 2 not regressed.** `generations` live/dangling symlink → `MANAGED_GENERATIONS_DIR_IS_SYMLINK`; `generations/<id>` live/dangling symlink → `SELECTED_GENERATION_IS_SYMLINK`. 8/8 refused at both sites, zero external/root delta.
* **NF-8 lexical corpus not regressed.** 13 illegal/escaping forms refused with unchanged `GENERATION_ID_*` tokens and create **nothing**. Lexically-confined-but-odd names (63/65 chars, uppercase hex, all-`z`, trailing dot/space/newline, 32 × `é`, `' '`) are accepted **by design** — `validate_generation_id` is a confinement guard, not a format check — and every path they create is lexically *inside* `index_root/generations/<one component>`. A 300-char name fails with `ENAMETOOLONG` after creating only `index_root/generations` (fail-closed, inside the root), matching the prior lane's observation. No path outside `index_root` was ever created.
* **NF-9 the new tests are non-vacuous.** Against a `/tmp` shadow copy carrying the **pre-fix** `model_space.py` (from `9c49dd40^`): **29 failed, 3 passed**, 200 deselected. Same selection on HEAD: **32 passed**, 200 deselected. Chronological RED independently reproduced.

## 5. Scope limitation (NOT a defect)

**S1 — check-then-use race.** `NOT_OBSERVED` by this lane: I deliberately built no concurrent-swap PoC because the owner rules races and any dirfd/openat redesign out of scope. Rule 3 remains `lexists`+`islink` at validation time; nothing in the diff narrows that window.

## 6. Regression (all green twice, exit 0)

| suite | result |
|---|---|
| `experiments/persistent_local_index/tests` (`--ignore test_embedding.py`) | **320 passed, 10 skipped** (18.22 s / 19.74 s) |
| `tests/gate2` | **231 passed** (12.43 s / 13.56 s) |
| `tests/vip_fvs` | **501 passed, 11 xfailed** (7.43 s / 8.79 s) |
| whole repo (canonical command) | **1299 passed, 10 skipped, 11 xfailed** (71.44 s / 75.02 s), EXIT=0 |

K public interface digest over three consecutive runs, all identical and matching the expected value:

```
ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18   MISSING_SYMBOLS=none
ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18   MISSING_SYMBOLS=none
ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18   MISSING_SYMBOLS=none
```

## 7. Test-weakening sweep `git diff a5037739..HEAD` — **NO_WEAKENING**

The range is exactly **one commit** (`9c49dd40`).

* Removed lines in the **entire** range: **1**, and it is docstring prose in `model_space.py` (`-      real component those rules proved.`). Not an assertion, not a test.
* The three test files are **purely additive**: `test_indexer.py` +139/−0, `test_model_space.py` +245/−0, `test_storage.py` +194/−0. `git diff ... -- tests/` contains **zero** `-` lines.
* Added `skip` / `xfail` / `skipif` markers: **0**. Added deselection filters (`-k`, `--ignore`, `desel`): **0**. Added `approx`/`abs=`/`rel=`/`tol` lines: **0**.
* All six added `pytest.raises` blocks belong to **new** nodes; no existing raises was widened.
* 64 added `assert` statements; the tests use whole-sandbox + tmp-parent + private-CWD snapshots and external byte-unchanged assertions — substantive, not tautological. The one weakness found is the pinning guard (§1).

## 8. Tree state

`git status --porcelain -uno` at finish (verbatim):

```
 M .orchestration/software-architecture-completion-20260925-v1/goals/root-l/handoff.json
```

This is a **concurrent root edit, not mine** (`1 file changed, 54 insertions(+), 4 deletions(-)`, mtime `Sep 25 23:23:10 2026`). I did **not** revert it. No file under `src/`, `experiments/` or `tests/` is modified; HEAD is unchanged at `9c49dd40`. Everything I wrote lives only in this lane directory and `/tmp/falsify-rule3/`.

## 9. Reproduction

```
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_fixed.py      # attacks 1,2,4  -> 36/36 refused
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_missed.py     # attack 3      -> 0 escapes, sidecar attribution
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_wal_sizes.py  # attack 3      -> 66 configs, 0 escapes
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_residuals.py  # U5 + thumbs child
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_hardlink.py   # U1/U3 -> 21 -> 3072 bytes
PYTHONPATH=src:experiments .venv/bin/python <lane>/probe_controls.py   # controls, rules 1&2, lexical
```

Every probe was executed at least twice; `fixed`, `missed` and `residuals` are byte-identical across reps, and `hardlink` differs only in the manifest's `created_at` timestamp bytes (the substantive deltas — outcomes, sizes, nlink transitions — are identical).
