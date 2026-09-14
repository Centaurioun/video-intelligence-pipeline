# Lane A -- executability and declared-path completeness

- **Frozen SHA:** `d80e8734b1ab364eb5f900ccfcf0c530443b2948` (branch `controller/gate3/portfolio-v1`; verified with `git rev-parse HEAD`; working tree at this SHA, no checkout/stash/reset/commit/push performed by this lane).
- **Effective model/reasoning:** `deepseek-v4-flash` (harness-stated effective model for this child). Reasoning effort `high` is **declared** by the human turn's override of AGENTS.md §21, not independently introspectable from inside this lane. **This lane does NOT claim gpt-5.6-luna compliance**, and the §21 "Luna Medium" policy was explicitly overridden by the human turn for this certification wave.
- **Verdict:** `PASS_WITH_COMMENTS`
- **Artifact under test:** `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (8,682 lines; blob read-only; **not modified**).

---

## Method

1. Read the reference convention only to learn it: `/tmp/g3ev/rehearse.py` (`build()`, `run()`) and `/tmp/g3ev/full_rehearsal.py`. I then **wrote my own materializer** at `/tmp/certA2/materialize.py` (independent classification of every fence, explicit UNRESOLVED reporting, declared-vs-produced diff, multi-writer report). **No previous generation's tree was reused**: `/tmp/certA2/tree`, `/tmp/certA2/final`, `/tmp/certA2/nogi`, `/tmp/certA2/noinit`, `/tmp/certA2/order30`, `/tmp/certA2/rcptonly`, `/tmp/certA2/fault`, `/tmp/certA2/litappend` were all built fresh this session.
2. Materialized all producer blocks in **R-15 execution order** (`1..29, 31, 30, 32..38`) into a disposable tree under `/tmp/certA2/`.
3. Carried into the disposable tree only files that already exist in the frozen repo and that the plan's own code reads (`docs/architecture/CANONICAL_CONTRACTS.md`, `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`, `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`, the plan itself for Task 38's digest, and the repo's pre-existing root `.gitignore`).
4. Ran the plan's own commands verbatim: `bash scripts/run-gate3-suite.sh`, `PYTHONPATH=src python3 scripts/verify-gate3.py ...`, `PYTHONPATH=src python3 scripts/make-gate3-receipt.py --candidate-sha UNBOUND --passed 41`.
5. Single consolidated transcript: `/tmp/certA2/final.transcript` (exit 0). Per-check transcripts under `/tmp/certA2/`.

Fence census of the plan (opener counts): `python` 78, `json` 13, `bash` 40, plain 139.

---

## 1. Target paths specified vs produced; silently skipped blocks

**Command:** `python3 /tmp/certA2/materialize.py /tmp/certA2/final`

Observed:
```
blocks written: 96 | bash examples skipped: 39
UNRESOLVED non-bash blocks: 0
DECLARED distinct literal paths: 75        <- Files: lines only
UNION of (Files: lines + git add paths + §1 map + Appendix A headings): 91 specified
files on disk after materialization: 87
```

- **Distinct target paths the plan specifies: 91. Produced by materialization: 87; the remaining 4 are runtime-produced by the plan's own commands (§1 map, 38 test modules, 12 schemas, scripts, docs).** After executing the plan's own runtime commands: **91/91 exist.**
- **Producer blocks:** 77 `python` blocks (76 in Task sections + Appendix A.13 normative test module) + 1 `json` catalog + 12 Appendix-A schema bodies + 1 `bash` runner = 91 producer blocks. Plus 5 package/scaffold files.
- **Blocks silently skipped: ZERO non-bash blocks.** Every `python`/`json` fence resolved to a target. 39 `bash` fences are illustrative shell commands (not file producers) and were deliberately not written; 1 `bash` fence is the runner. 1 `python` fence in §2 is the interface-contract signature listing (not a producer). Appendices B/C/D contain no fenced blocks. Nothing producing a file was dropped.
- **One block was NOT resolvable by rule and required interpretation:** Task 6's delta fragment (see finding M-C). With a strict rule it is the only unresolved block.

**Multi-writer / append paths (all resolved):** `src/gate3/temporal.py` created T4 then appended T5,T6,T7,T8,T9 (plan:726/804/900/1049/1150/1278); `tests/gate3/test_temporal_vfr.py` created T6 and extended by T6's fragment; `src/gate3/__init__.py` + `tests/gate3/__init__.py` (T1); `tests/gate3/fixtures/__init__.py` (T28).

---

## 2. Compile / import

**Command:** compileall-style parse of every `*.py`, then `importlib.import_module` of every `src/gate3` module.

Observed:
```
py files: 72 | SyntaxError: 0 []
src modules: 28 | import failures: 0 []
```
No `SyntaxError`, no `ImportError`, no `NameError` (all 28 source modules import; the full suite exercises every one of them).

---

## 3. Authoritative suite runner

**Command:** `GATE3_ARTIFACT_ROOT=/tmp/certA2/final_artifacts bash scripts/run-gate3-suite.sh; echo $?`

Observed (reproduced identically on ≥5 fresh runs):
```
RUNNER EXIT CODE = 0
{
  "complete_suite_wall_clock_seconds": 1.913,
  "observed_wall_clock_seconds": 1.8184088339912705,
  "observed_peak_disk_mib": 0.09527015686035156,
  "observed_max_heavy_children": 1,
  "configured_concurrency": 1,
  "resource_failure": null,
  "modules_executed": 38,
  "modules_expected": 38,
  "failures": []
}
```
Independent per-module matrix (not the runner): **`modules GREEN 38/38 | total tests 249 | skipped-in-modules [] | wall 1.78s`**.

**Plan's claim `38/38` and `failures=[]`: CONFIRMED.** Phase A = `test_lease` (7 tests), phase B = 36 modules, phase C = `test_suite_budget` (4 tests, 0 skips after evidence exists).

**Not vacuous:** a deliberate fault injection (`tests/gate3/test_zz_faultinjection.py` with `assertEqual(1, 2)` in a copy) produced `RUNNER_RC=1` and `run-manifest.json` `failures: [{"kind":"FAILED","module":"test_zz_faultinjection","phase":"B"}]`.

**R-15 is load-bearing and correct:** simulating heading order (Task 30 before Task 31, `src/gate3/container.py` absent) gives `Ran 5 tests ... FAILED (errors=2)` with `ModuleNotFoundError: No module named 'gate3.container'` in `tests/gate3/test_verify.py:60`. The override is recorded in the task body (plan:5137), Appendix C and R-15 (plan:8511-8518).

---

## 4. M-1 -- `scripts/verify-gate3.py`

- **Producing block EXISTS**: plan:5453-5492 (`# scripts/verify-gate3.py`, fence at plan:5453); declared at plan:5130; staged at plan:5510.
- **Materialized**: `/tmp/certA2/final/scripts/verify-gate3.py` (1,643 B).
- **Actually runs and is NOT an always-0 stub:**
  - negative: `PYTHONPATH=src python3 scripts/verify-gate3.py --evidence-dir /tmp/certA2/final_neg --container <fixture.mp4>` → `"mandatory_checks_passed": false`, `"mandatory_check_failures": ["MISSING_MANDATORY_CHECK: independent_re_derivation", "MISSING_MANDATORY_CHECK: source_stream_and_tail_identity"]`, **EXIT = 1**.
  - positive (genuine re-derivable subject): `... --subjects-json /tmp/certA2/final_subject.json` → `"agreement": "AGREE"`, `"mandatory_checks_passed": true`, `"mandatory_check_failures": []`, **EXIT = 0**.
- Also verified the CLI's mandatory check set is real: with the real `CANONICAL_CONTRACTS.md` present the `canonical_contract_blob_unchanged` check PASSes (git blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, matches plan:22).

**M-1 result: FIXED and verified.**

---

## 5. M-2 -- `docs/gate3/implementation-receipt.md`

- **Producing operation EXISTS**: Task 37 script renders it from the observed receipt -- plan:7208-7240 (`render_receipt_markdown` + `receipt_md.write_text(...)`); declared at plan:6661; staged at plan:7283 and plan:7619.
- **File is actually written** by `PYTHONPATH=src python3 scripts/make-gate3-receipt.py --candidate-sha UNBOUND --passed 41` → `docs/gate3/implementation-receipt.md`, 1,501 B (1,518 B in the no-lease-evidence branch).
- **Declared sections present (checked programmatically):** `## Scope and boundary` True, `## Observed checks` True, `## Reproducibility` True, `## NOT_OBSERVED` True, maturity `M1_CONTRACTED` True, "Promotion was **not** performed" True.

**M-2 result: FIXED and verified.**

---

## 6. Declared-path and staged-path completeness

**Command:** extract every `git add` token from the plan and `test -e` each in the fully executed tree.

Observed:
```
TOTAL staged paths: 78 | DISTINCT: 72
STAGED-BUT-NONEXISTENT: []
SPECIFIED-BUT-NOT-PRODUCED (after full execution): []
```
`git add` of a nonexistent path is reproducible as a failure (demonstrated in-repo):
```
$ git add docs/gate3/nonexistent-path.json
fatal: pathspec 'docs/gate3/nonexistent-path.json' did not match any files   # rc=128
```
- **Declared-but-unproduced: NONE** after the plan's own runtime commands. Two declared paths (`docs/gate3/implementation-receipt.md`, `docs/gate3/run-manifest.json`) and `docs/gate3/evidence/verification-report.json` are produced by *running* the plan, not by any fenced block -- both producing operations exist and were executed.
- **Staged-but-nonexistent: NONE.**
- **Two `git add` targets are directories** (`schemas/gate3`, `tests/gate3/fixtures`); both exist and are non-empty, so the adds succeed.
- One declared + produced path is **never staged** (finding M-B).

---

## 7. Durable outputs, manifest digests, media containment

**Command:** re-hash every `output_artifact_digests` entry; scan the tree for media.

Observed:
```
manifest artifact digests: 79 | mismatches: []
manifest failures: []
resource_evidence_ref: docs/gate3/evidence/lease-evidence.json exists: True
profile_config_digests match schema digests: True
dual run-manifest copies identical: True      (docs/gate3/run-manifest.json == docs/gate3/evidence/run-manifest.json)
generated-media files inside the tree: []
```
Durable outputs present after the full sequence: `docs/gate3/evidence/{verification-report,container-measurement,lease-evidence,receipt,discriminating-vfr-report,run-manifest}.json`, `docs/gate3/run-manifest.json`, `docs/gate3/implementation-receipt.md`. `git ls-files media` is empty; no `.mp4/.mov/.mkv/.bin/.wav` exists anywhere in the tree (all generated bytes stayed under the declared `GATE3_ARTIFACT_ROOT`).

---

## 8. Resource ceilings

```
complete suite wall clock: 1.913 s   (< 300 s)          PASS
generated media footprint: 0.0953 MiB (< 256 MiB)       PASS
observed_max_heavy_children: 1 ; configured_concurrency: 1 (== 1)   PASS
resource_failure: null
```
Lease accounting is honest: `directory_mib()` sums `st_size`; independently recomputed 101,356 B = 0.0967 MiB at run end (`du` shows 392 K only because of 4 K directory blocks). Repeat runs reuse deterministic scratch directory names and overwrite, so the footprint does **not** accumulate (0.1015 MiB constant across 3 consecutive runs).

---

## 9. Receipt

**Command:** `PYTHONPATH=src python3 scripts/make-gate3-receipt.py --candidate-sha UNBOUND --passed 41` (run after the authoritative suite).

Observed (full sequence):
```
RECEIPT EXIT = 0
m3_would_be_claimable: True | m3_blocked_by: None | evidence_errors: []
agreement AGREE | independent_of_producer True | discriminating_vfr_verified True
```
Negative branch (receipt run with **no** runner-persisted lease evidence):
```
RECEIPT EXIT = 1
m3_would_be_claimable: False | m3_blocked_by: NO_RESOURCE_EVIDENCE
evidence_errors: ['RESOURCE_EVIDENCE_FILE_ABSENT']
```
So `m3_would_be_claimable` is a real gate, not a literal: the receipt takes paths to persisted evidence, opens them, and the resource verdict comes from the runner-persisted `lease-evidence.json` (the Task-37 script never writes that file).

---

## 10. Claimed `OK (N tests)` vs really-defined test methods

Per-task audit (AST count of `def test_*` in the materialized module, compared with each task's `Expected: PASS` line):

```
claim 249 total  ==  actual 249 total ; MISMATCHES: []
```
Every one of the 38 tasks matches exactly: T1 1, T2 4, T3 7, T4 3, T5 3, T6 7, T7 6, T8 3, T9 7, T10 4, T11 3, T12 7, T13 5, T14 3, T15 18, T16 3, T17 15, T18 11, T19 5, T20 5, T21 4, T22 8, T23 8, T24 9, T25 7, T26 18, T27 7, T28 4, T29 9, T30 5, T31 16, T32 6, T33 2, T34 2, T35 4, T36 4, T37 12, T38 4. The normative M2 command (plan:5101-5110) runs 29 modules / 194 tests and is green (`M2_RC=0`), matching the sum of the T1-T29 claims.

Note: T6's claimed 7 depends entirely on materializing the unlabeled fragment (finding M-C). A literal EOF append leaves 5 tests and the suite still reports green.

---

## Declared/staged path coverage

| measure | count |
| --- | --- |
| Distinct target paths specified by the plan (union of `Files:` lines, `git add` tokens, §1 map, Appendix A headings) | **91** |
| Produced by fenced-block materialization | 87 |
| Produced only by executing the plan's own commands (`implementation-receipt.md`, `run-manifest.json`, `evidence/verification-report.json`) | 3 (+1 dir) |
| Present after full execution | **91 / 91** |
| `Files:`-line literal paths (75 distinct) missing after full execution | **0** |
| `git add` tokens / distinct | 78 / 72 |
| Staged paths that do not exist | **0** |
| Declared + produced but never staged | **1** (`docs/gate3/run-manifest.json`) |
| Non-bash producer blocks silently skipped | **0** |

---

## M-1 result / M-2 result

- **M-1 (producing block for `scripts/verify-gate3.py`):** VERIFIED FIXED. Block exists at plan:5453; file materializes; runs with exit 0 on PASS and exit 1 on mandatory-check failure. Not an always-0 stub.
- **M-2 (producing operation for `docs/gate3/implementation-receipt.md`):** VERIFIED FIXED. Task 37's script renders the markdown from the observed receipt; the file is written with all four declared sections and states `M1_CONTRACTED` with promotion not performed.

---

## Blockers

**VERIFIED BLOCKING: none.** The plan, executed from the repository root at the frozen SHA, materializes end to end and produces a reproducible GREEN (`38/38`, `failures: []`, receipt `m3_would_be_claimable: true`). No defect was found that prevents end-to-end execution or falsifies the claimed GREEN in-repo.

**VERIFIED MATERIAL (real, reproducible, plan-byte-attributable; bounded repairs; do not falsify the in-repo GREEN):**

1. **M-A -- the GREEN silently depends on an undeclared pre-existing `.gitignore` rule.**
   `tests/gate3/test_contract_compat.py` (Task 29, plan:4957-4958) asserts `git check-ignore -q media/probe.bin == 0`. The plan contains **no instruction to create or modify any `.gitignore`** — `grep -in "gitignore"` over the plan matches only the string literal `"media/ must be gitignored"` inside that test (plan:4958); no `Files:` line, fenced block, or `git add` names `.gitignore`.
   Evidence: materializing into a bare tree and deleting the pre-existing `.gitignore` yields `RUNNER_RC=1`, `failures: [{"module":"test_contract_compat","phase":"B","kind":"FAILED"}]`, `AssertionError: 1 != 0 : media/ must be gitignored` (`/tmp/certA2/nogi.out`). The frozen repo happens to satisfy it — `.gitignore:26 media/`, `git check-ignore -q media/probe.bin; echo $?` → `0` — which is why the in-repo GREEN holds.
   Impact: the claimed GREEN is not self-contained in the plan's bytes; it depends on an unrecorded repo precondition. Repair: state the precondition in §0.1 (or declare the ignore rule).

2. **M-B -- `docs/gate3/run-manifest.json` is declared and produced but never `git add`ed, so the plan's own commit leaves a declared durable artifact untracked.**
   Declared at plan:125 and in Task 38's `Files:` line (plan:7292); written by the runner at plan:7314/7424/7537-7538. Task 38 Step 5's commit (plan:7619) stages `tests/gate3/test_suite_budget.py scripts/run-gate3-suite.sh docs/gate3/implementation-receipt.md docs/gate3/evidence` -- no run-manifest.
   Evidence (after executing the runner + receipt and applying exactly that `git add`): `git status --porcelain` → `?? docs/gate3/run-manifest.json` (only residual path). The `docs/gate3/evidence/run-manifest.json` duplicate **is** staged; the two files are byte-identical, so the A.12 manifest content is durable only via the duplicate while the §1-declared path stays untracked.
   Impact: durable-evidence bookkeeping gap; the declared artifact is not committed by the plan's own steps. Repair: add `docs/gate3/run-manifest.json` to the Task 38 `git add`.

3. **M-C -- Task 6's delta test block has no target marker; a literal append silently drops 2 of the claimed 7 tests while staying green.**
   Task 6 Step 1 writes `tests/gate3/test_temporal_vfr.py` as a complete 5-test module ending in `unittest.main()` (plan:842-891). Step 3's implementation is explicitly annotated `(append to \`src/gate3/temporal.py\`)` (plan:898). The third block (plan:952-966) is introduced only by prose -- "The Task 6 test gains the deviation case, and every existing unpack is updated to the 4-tuple:" (plan:950) -- with **no path and no placement instruction**, and Step 4 claims `OK` (7 tests) (plan:971).
   Evidence: concatenating that fragment at EOF (the only textual reading of "append") compiles but places the two `def test_*` inside the `if __name__ == "__main__":` block *after* `unittest.main()`, so they never register:
   ```
   methods textually present: 7
   LITERAL-APPEND run rc=0 ... Ran 5 tests in 0.000s ... OK
   ```
   The suite therefore reports green while Task 6's declared count and the T7 deviation assertions do not execute. (I materialized it by inserting the methods into the `TestVfr` class, which yields the claimed 7/7.)
   Impact: silent coverage loss in exactly the T7 normative area this plan exists to fix. Repair: label the block with its target file and say "insert into `TestVfr` before the `__main__` guard".

---

## Non-blocking observations

- **§1 file map is incomplete:** it list 26 source modules but `src/gate3/gate_guard.py` (Task 29, plan:4901) and `src/gate3/discriminating.py` (Task 32, plan:5879) are absent from the map even though both are declared by their tasks and produced. The §1 test-module list is exactly the 38 declared modules and matches every `Files:` line.
- **`--passed 41` placeholder:** plan:7267 (and the Task 37 unit test's `passed=41`) is not any observed count; the authoritative suite runs **249** tests. The rendered receipt records `tests_passed: 41`. Task 38 (plan:7616-7618) explicitly says to regenerate with `--passed <observed>`, so the placeholder must not be the committed value — but the literal Task-37 acceptance run writes a receipt whose `tests_passed` is wrong.
- **`tests/__init__.py` is not declared by the plan** and is not needed: removing it still lets `tests.gate3.*` import (namespace packages), and the only failure in that experiment was the `.gitignore` one (M-A).
- **ffmpeg/ffprobe are never invoked.** §0.1 (plan:39) says they "are used only behind the narrow synthetic adapter", but `grep -rl "ffmpeg\|ffprobe" src/gate3 tests/gate3 scripts` returns nothing; `render_adapter.py` is pure-Python ISO-BMFF. The suite passes without any external tool --- a stronger position than the plan claims, but the claim is inaccurate.
- **Artifact footprint is stable, not cumulative:** deterministic scratch dir names overwrite across runs; 3 consecutive suite runs left the root at 0.1015 MiB.
- **`run-manifest.json` is written twice** (`out_dir=EVIDENCE` and `DURABLE_MANIFEST`); the two copies were byte-identical.
- **The runner's dynamic discovery** adapts to whatever is in `tests/gate3` (`modules_expected` became 39 under fault injection), so "38" is a property of the materialized file set, not a hard-coded constant.

---

## NOT_OBSERVED

- **Reasoning-effort value for this lane:** no introspection surface exposes it; `high` is recorded as the human-declared policy value, not as an observed runtime fact. Effective model name `deepseek-v4-flash` is harness-stated; its exact revision string beyond that is NOT_OBSERVED.
- **Gate-0 non-regression by execution:** consistent with the plan's own §0.1, Gate-0's pytest-style suite cannot run here (pytest absent, no `.venv-gate0`); this lane did not execute it. Gate-0 non-regression is asserted structurally only (no Gate-0 path is created/modified by this plan, per §1 and `test_contract_compat`).
- **Real/protected media, providers, models, network:** not exercised by this lane, by design (no network, no downloads, no real-media editing).
- **The runner's ceiling-enforcement branches for `DISK_EXCEEDED` / `CONCURRENCY_EXCEEDED`:** the code paths at plan:7495-7499 were read but not triggered by injection; only `WALL_CLOCK_EXCEEDED`/`FAILED` bookkeeping and the happy path were observed. The unit contract assert (plan:7343-7354) covers the persisted-evidence side and passes.
