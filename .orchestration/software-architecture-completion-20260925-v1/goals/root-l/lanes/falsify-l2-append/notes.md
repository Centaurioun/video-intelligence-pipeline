# Falsification lane `lane-falsify-l2-append` — L2-R2 (short vector append) and L2-R3 (post-commit mirror)

**Base SHA (verified):** `bb764968763379effce65bf49019857e4c625a43`
(`git rev-parse HEAD` == expected; `git status --porcelain -uno` empty at start and at finish)

**Role:** independent adversarial falsification. I did not author these fixes. No product file,
test file, schema or git state was created or modified. All artifacts live in this lane dir and
`/tmp/falsify-l2-append/`.

**Verdict:** `DEFECT_FOUND` — 2 defects recorded, both non-load-bearing for integration:
one **LOW** (defense-in-depth, outside the declared envelope) and one **INFO** (error typing only).
**Every one of the eleven required target behaviours HELD on both runs.**

---

## 1. Method (no FFmpeg, no model runtime, no network)

Two standalone, re-runnable probe suites that deliberately do **not** reuse the authors' helpers
(`tests/test_storage.py::_install_short_write`, `tests/gate2/...::_partial_append_seam`), so a
shared blind spot cannot hide a defect:

| file | covers |
|---|---|
| `probe_common.py` | independent harness: generation builder, fault-injecting `Path.open` shim, in-process media-seam injection (`probe_stream`/`sample_one_pass`/`make_thumbnail`), check collector |
| `probe_l2r2.py` | targets 1–6 (storage/append) |
| `probe_l2r3.py` | targets 7–11 (indexer/mirror) |
| `build_report.py` | regenerates `report.json` from the recorded probe evidence |

Re-run everything:

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-append/probe_l2r2.py   # exit 1 (only the 6c DEFECT)
PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-append/probe_l2r3.py   # exit 0
# any single probe, e.g.:
PYTHONPATH=src:experiments .venv/bin/python .orchestration/.../falsify-l2-append/probe_l2r2.py probe_1_short_write
```

Every probe was executed **twice** as a single-probe invocation (clean per-probe exit codes) *and*
twice as a whole suite. Outputs are byte-identical across runs after normalising the throwaway
temp-directory names. Raw evidence: `/tmp/falsify-l2-append/r2_run{1,2}.json`,
`r3_run{1,2}.json`, `one_*_{1,2}.json`.

Determinism proof:

```bash
diff <(sed 's/falsify-l2-[a-z0-9]*-[A-Za-z0-9_]*/TMP/g' /tmp/falsify-l2-append/r2_run1.json) \
     <(sed 's/falsify-l2-[a-z0-9]*-[A-Za-z0-9_]*/TMP/g' /tmp/falsify-l2-append/r2_run2.json)   # identical
```

---

## 2. Results by target (per-probe exit codes, two runs)

| # | target | probe | run1 / run2 exit | checks | verdict |
|---|---|---|---|---|---|
| 1 | short physical write < intended, no exception | `1_short_physical_write_no_exception` | 0 / 0 | 14/14 | HOLDS |
| 2 | partial write then exception | `2_partial_write_then_exception` | 0 / 0 | 9/9 | HOLDS |
| 3 | correct full write (positive control) | `3_correct_full_write_still_commits` | 0 / 0 | 8/8 | HOLDS |
| 4 | DB failure after a full physical append | `4_db_failure_after_full_physical_append`, `4b_..._end_to_end` | 0 / 0, 0 / 0 | 11/11, 11/11 | HOLDS |
| 5 | reopen after a refused short append | `5_reopen_after_refusal` | 0 / 0 | 4/4 | HOLDS |
| 6 | defeat attempts (lying return value / over-write / concurrent truncation / missing file / pre-short file / zero-length / non-row payload) | `6_attempts_to_defeat_the_guard` | 0 / 0 | 35/35 | HOLDS |
| 6 | **sparse / same-size zero-filled write** | `6c_sparse_same_size` | **1 / 1** | 6/6 | **DEFECT (LOW)** |
| 7 | post-commit mirror failure → INDEXED + detail | `7_post_commit_mirror...`, `7b_..._sqlite_typed...` | 0 / 0, 0 / 0 | 13/13, 3/3 | HOLDS |
| 8 | pre-commit same-type failure stays FAILED | `8_pre_commit_same_type_stays_failed`, `8d_gate_is_row_only` | 0 / 0, 0 / 0 | 14/14, 4/4 | HOLDS |
| 9 | stale-lower mirror restart repair | `9_stale_lower_mirror_repair`, `9b_deleted_manifest_recovers` | 0 / 0, 0 / 0 | 9/9, 5/5 | HOLDS |
| 10 | thumbnail-failure semantics unchanged | `10_thumbnail_semantics` | 0 / 0 | 10/10 | HOLDS |
| 11 | mirror failure must not hide later integrity failure | `11_mirror_does_not_mask` | 0 / 0 | 16/16 | HOLDS |

---

## 3. DEFECTS

### D1 — `L2R2-SPARSE-SAMESIZE-CONTENT-UNVERIFIED` — severity **LOW**

**Surface:** `experiments/persistent_local_index/storage.py` → `append_source_segment`
(achieved-size check) + `_restore_prior_committed_boundary`.

**Exact evidence** (`probe_6c_sparse_same_size`, exit 1 on both runs):

```
outcome: COMMITTED range=(1,3) committed=(3, 9216) file_size=9216 intended=9216
committed tail row norms: [0.0, 0.0]; all-zero=True
reader_exposes_zero_rows: ok
reconcile_does_not_repair: ok   (reconcile returned (3,9216); file size unchanged)
```

The guard verifies **length only**. A layer beneath `Path.open('ab')` that makes `vectors.f32`
exactly `prior_committed_bytes + len(payload)` bytes long out of zeros (equivalently: a
`truncate`/seek-past-end sparse extension) satisfies the achieved-size invariant, so:

* `append_source_segment` returns normally — **no** `VECTOR_APPEND_SHORT_WRITE`;
* SQLite authority advances to `(3, 9216)`, provenance + `samples` rows + the manifest mirror all
  advance over content that was never written;
* the two new committed rows decode to all-zero float32 (norms exactly `0.0`);
* `memmap_committed_prefix` exposes those zero rows to the reader/search path;
* `reconcile_vector_tail` neither detects nor repairs it (length and rows/bytes all agree).

**Reachability / why this is LOW, not HIGH:** the product writes only via
`Path.open('ab')` (`O_APPEND`, which per POSIX ignores the file offset) and no product path ever
extends `vectors.f32` upward — both `_restore_prior_committed_boundary` and
`reconcile_vector_tail` only shrink. Producing this state needs a faulty/hostile layer *below* the
buffered file object (e.g. a device or firmware that acknowledges a full write with zero-filled
pages, or a remount of an unflushed region after power loss). `storage.py` claims **no** power-loss
durability, so the exposure sits outside the declared envelope. It is therefore a
defense-in-depth gap, not a violation of the stated length invariant.

**Optional hardening (not required by the invariant):** compare the appended bytes back (or
re-derive from the in-memory array) before advancing authority.

### D2 — `L2R2-RESTORE-MASKS-ORIGINAL-EXCEPTION-TYPE` — severity **INFO**

**Surface:** `storage.py::_restore_prior_committed_boundary` (unconditional
`paths.vectors.stat()` with no `exists()` guard), reached from the `except BaseException` arm of
`append_source_segment`.

**Exact evidence** (`probe_6_defeat_attempts`, check `6j`, exit 0 both runs):

```
6j original PermissionError replaced by FileNotFoundError: [Errno 2] No such file or directory: '.../vectors.f32'
6j_no_authority_change: ok   (counts stayed (0,0))
```

In a **contrived double fault** (mocked `PermissionError` from the append-open *and* an absent
`vectors.f32` *and* zero committed bytes) the restore helper's own `stat()` replaces the original
typed exception. No bytes, authority or state are affected — the operation is still fail-closed
(exception raised, nothing committed). Not reachable without a mocked open failure; when the
*parent directory* is missing both `open('ab')` and `stat()` raise the same type, so no masking
occurs.

---

## 4. NON-FINDINGS (attacks that FAILED, and why that is correct)

Full text with per-check detail is in `report.json → non_findings` (13 entries). Summary:

1. **Lying `write()` return value** — irrelevant: authority derives from `stat()` after
   `write+flush+fsync`. Refused, boundary restored (probes 1, 6a).
2. **Write persisting MORE than intended** — caught by the `!=` (not `<`) comparison; excess
   truncated back to the committed boundary; no provenance row (6b). Refusing is the fail-closed
   choice under the single-writer contract.
3. **Concurrent truncation between write and stat** — in-process (6d) *and* by a **real second OS
   process** (6i, child `rc=0`): refused, authority unadvanced, and the helper deliberately does
   **not** zero-extend; the next writer fails closed loudly with
   `VECTOR_FILE_SHORTER_THAN_COMMITTED`.
4. **Ragged / zero-length / non-whole-row payload** — structurally unreachable: `row_width` is
   always `768*4` because `_validate_vectors` enforces `ndim==2`, `shape[1]==768`,
   `dtype==float32`, `shape[0]==len(samples)` before any byte exists. `NO_SAMPLES`,
   `VECTOR_SHAPE`, `VECTOR_DTYPE` all refuse (6g, 6h).
5. **Missing `vectors.f32`** — with `committed>0`: refused and **not** recreated; with
   `committed==0`: legitimately created at exactly `len(payload)` (6e, 6e2).
6. **File already shorter than committed** — refused before the append; shortage not masked (6f).
7. **Laundering a pre-commit same-type failure into INDEXED** — the read-back gate needs
   `state=='COMPLETE'`, `row_end-row_start==len(samples)`, `committed_row_count>=row_end`. In a
   conforming generation a COMPLETE row can only come from the preflight early-return or from the
   append's own committed transaction (`_mark_in_progress` preserves COMPLETE only if it already
   is). 8a/8b/8c all stay FAILED with no mirror detail (probe 8).
8. **Forged authoritative store** — the gate is row-only, but `reconcile_vector_tail` runs at
   indexer lines 175 and 221 and refuses a row/byte-inconsistent store
   (`COMMITTED_ROWS_BYTES_DISAGREE`) before the gate is consulted; a COMPLETE row forged *before*
   the call triggers the duplicate early-return instead. Certifying a forged store as INDEXED
   required an **out-of-contract concurrent mutation between the preflight and the append**
   (demonstrated via a patched `_mark_in_progress`): `INDEXED rows=(1,3)` while
   `committed=(3,3072)`, file 3072 B, only 1 sample row. Unreachable in a conforming
   single-writer generation (probe 8d).
9. **Deleted manifest** — refused loudly (`MANIFEST_MISSING`); the supported restart path
   recreates the mirror at 0 and reconcile repairs it to SQLite's count with rows/bytes intact
   (9b).
10. **`THUMBNAIL_PUBLICATION_FAILED` regression** — exact shape preserved; mirror + thumbnail
    defects are joined `"; "` with the mirror detail first; a pre-commit staging thumbnail failure
    stays FAILED (probe 10).
11. **Mirror detail displacing a genuine integrity failure** — post-append
    `sqlite3.IntegrityError` → FAILED, integrity text owns the report, mirror detail absent, rows
    durable; a later source's genuine short write in the same invocation → FAILED with
    `VECTOR_APPEND_SHORT_WRITE` and accounting `(indexed,failed)==(1,1)` (11a, 11b). Row/byte
    disagreement and a short vector file after a mirror defect are both refused loudly (11c, 11d).
12. **Corrected path losing work / aborting runs** — the old abort skipped the post-append
    location upsert; the corrected path performs it, so a resume now reports `SKIPPED_UNCHANGED`
    (pre-fix `REUSED_DUPLICATE`) and adds no rows. Documented as an intentional observable change,
    pinned by the updated gate2 node (probes 7, 9).
13. **Over-eager guard** — positive controls all green: normal full write, full write through an
    instrumented handle, lying-but-full write, normal writer-resume, unchanged re-index, and a real
    SQLite transaction abort after a full write (recoverable tail preserved).

---

## 5. Independent pin review (are the authors' new nodes non-tautological?)

Method: copied `experiments/persistent_local_index` to `/tmp/falsify-l2-append/preL2`, overlaid the
**pre-L2** (`HEAD~1`) `storage.py` and `indexer.py`, removed the copied tests, and ran the *current*
nodes with `PYTHONPATH=/tmp/falsify-l2-append/preL2/experiments:src:experiments` (verified with
`inspect.getfile`). No git worktree / no git-state mutation.

```
PYTHONPATH=/tmp/falsify-l2-append/preL2/experiments:src:experiments .venv/bin/python -m pytest \
  experiments/persistent_local_index/tests/test_storage.py \
  experiments/persistent_local_index/tests/test_indexer.py \
  -k "short_append_must_not or generation_reopens_and_reconciles_after or \
      partial_write_then_exception or failed_db_commit_after_verified or \
      full_length_write_through or authority_follows_stat or normal_writer_resume or \
      mirror_failure or stale_lower_mirror_is_repaired or pre_commit_failure_is_still"
# -> 10 failed, 5 passed
```

**RED on pre-L2 (discriminating):** `test_short_append_must_not_advance_commit_authority`,
`test_generation_reopens_and_reconciles_after_refused_short_append`,
`test_partial_write_then_exception_does_not_advance_authority`,
`test_mirror_failure_after_commit_reports_indexed`,
`test_mirror_failure_does_not_roll_back_or_rewrite_committed_rows`,
`test_mirror_failure_reports_indexed_in_invocation_summary`,
`test_mirror_failure_leaves_later_sources_and_counts_intact`,
`test_mirror_failure_does_not_mask_a_subsequent_integrity_failure`,
`test_mirror_failure_without_durable_proof_is_failed`,
`test_stale_lower_mirror_is_repaired_on_restart`,
plus gate2 `test_t6_partial_vector_append_real_write_seam` and
`test_t6_manifest_mirror_post_commit_failure_durable_rows` (2 failed).

**GREEN on pre-L2 and on HEAD (correct positive/preserved-semantics controls):**
`test_failed_db_commit_after_verified_write_leaves_recoverable_excess_tail`,
`test_full_length_write_through_instrumented_handle_still_commits`,
`test_append_authority_follows_stat_not_write_return_value`,
`test_normal_writer_resume_path_is_unaffected`, `test_pre_commit_failure_is_still_failed`,
gate2 `test_t6_sqlite_abort_tail_repaired_on_resume`.

Note: `test_append_authority_follows_stat_not_write_return_value` is GREEN pre-L2 by construction —
the pre-fix code also ignored `write()`'s return value, so that node discriminates against the
*naive repair*, exactly as its docstring states. Good pin, not a defect.

**On HEAD**, the same selected nodes plus gate2 pass:

```
experiments/persistent_local_index/tests/{test_storage,test_indexer}.py -k "..."  -> 30 passed
tests/gate2/integration/test_fault_recovery.py -k "partial_vector or manifest_mirror or sqlite_abort" -> 3 passed
experiments/persistent_local_index/tests tests/gate2                                  -> 463 passed, 10 skipped, 5 failed
```

The only 5 failures are `test_embedding.py` nodes raising `ModuleNotFoundError: No module named
'torch'` — a pre-existing environment gap, unrelated to L2.

---

## 6. NOT_OBSERVED / limitations of this lane

* **Power-loss / hard-kill durability** — not observable in-process; `storage.py` claims none, and
  the gate2 test itself says "No hard-kill atomicity or power-loss durability is claimed".
  `NOT_OBSERVED`.
* **A real device-level short write or EIO** — the failure is injected at the real product write
  site by wrapping the genuine buffered append handle, so the product's guard path is genuinely
  executed, but the *device/hardware* failure mode is simulated, not observed. `NOT_OBSERVED` for
  the hardware behaviour itself.
* **A genuinely sparse append produced by the product** — impossible by POSIX under `O_APPEND`
  (the offset is ignored); the 6c injection reaches the same observable state via `truncate` rather
  than by a seek. `NOT_OBSERVED` for an in-product sparse append.
* **The commit message's repo-wide verification claims** (`tests/` 1197 passed; `tests/vip_fvs`
  501 passed; K public-interface digest unchanged) — outside this lane's read/write scope and not
  re-verified here. `NOT_OBSERVED`.
* **`torch`-dependent embedding nodes** — cannot run in this venv. `NOT_OBSERVED` (environment).

## 7. Write-scope / tree state

Created only:
`.orchestration/.../goals/root-l/lanes/falsify-l2-append/{probe_common.py,probe_l2r2.py,probe_l2r3.py,build_report.py,report.json,notes.md}`
and scratch under `/tmp/falsify-l2-append/`. No product file, no test file, no schema, no commit,
no git-state mutation. `git status --porcelain -uno` is **empty**.
