# Gate-3 system-executable plan repair — EXECUTION LEDGER

**Run id:** `run-20260913-gate3-system-executable-plan-repair`
**Gate:** GATE 3 — EDITING / QC
**Status:** repair COMPLETE · system rehearsal GREEN · acceptance gates PASSED · awaiting certification
**Gate-3 maturity:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

The initial handoff is preserved unmodified in `WORK_ORDER.md`. This file records execution.

---

## 1. Resumed state (verified, not assumed)

| Check | Result |
| --- | --- |
| Starting HEAD | `1dac641871ea05cac3cfbd5f98dbe64c1421c78d` (== remote) |
| Worktree / branch | `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` @ `controller/gate3/portfolio-v1` |
| `32c3f0b4…`, `1e61853f…` | both confirmed ancestors |
| Plan blob at start | `6391dcaea72a7cb6c6de41feb65ac3402ac31955` (the failed frozen blob — no prior repair existed) |
| `origin/main` | `d7ad5a66dec14524de330384fba981b90d62e069` |
| Canonical contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Design / proposal blobs | `0e2a5a2b…` / `351a03d896d1b0171b6c66b3e6713d4791e62de3` |
| `src/gate3`, `tests/gate3`, `schemas/gate3` | all absent |
| Concurrent writer / lease lock | none |

---

## 2. Method change — rehearsal before claims

Both prior generations failed identically: **the plan was validated as TEXT, not as a SYSTEM.**
This run built a real rehearsal harness first, **validated it against the known-broken plan**, and
only then repaired.

**Harness validation (the key control).** Assembling the *unrepaired* plan reproduced the certified
defect set exactly: 38 modules discovered, 33 green, and RED =
`test_mapping(4)`, `test_schemas(17)`, `test_m3_revision(2)`, plus the environment-dependent
`test_contract_compat`. Every one of the six certified blockers was reproduced by **execution**
before any edit was made:

| Certified blocker | Reproduced failure on the unrepaired plan |
| --- | --- |
| BLK-1 / NB-2 | `test_mapping`: `ValueError: a mapping artifact requires a producer_attempt_id` ×4 |
| BLK-2 / NB-3 | `test_schemas`: `AssertionError: ['report_id', …] != {'qc_scope', …}` (list vs set) |
| BLK-3 / NB-4 | `test_schemas`: `TypeError: MappingArtifact.__init__() missing 4 required positional arguments` |
| BLK-4 / NB-6 | `test_m3_revision`: `FileNotFoundError: …/v1.mp4` |
| BLK-5 / BLK-A4 | `test_contract_compat`: `AssertionError: 'import gate0' unexpectedly found in …` |
| BLK-6 / NB-1 | receipt script: `TypeError` on the removed `verifier_attestation=` kwarg |

The harness also discovered a **materialization semantic the plan states only in prose**: Task 26's
normative test module lives in **Appendix A.13**, and Task 28's catalog lives in a `json` block whose
path is given in prose. A naive "one final block per filename" extractor silently omits both — and
an omitted module would have made the rehearsal falsely green. The harness now materializes them.

---

## 3. Repairs applied — all verified from persisted bytes

Every edit went through a harness that applies all replacements to an in-memory candidate, asserts
each anchor matches exactly once, **validates markdown fence structure plus JSON/AST**, writes, then
**re-reads the file from disk** and confirms each replacement is present. A failed assertion writes
nothing. Console output was never treated as evidence.

### 3.1 The six verified blockers

| # | Repair | Executable evidence |
| --- | --- | --- |
| **BLK-1** | `producer_attempt_id` supplied at all four Task-12 constructors (A.8 **not** weakened) | `test_mapping` 4/4 green |
| **BLK-2** | A.13's required-key comparison made set-to-set | `test_schemas` green |
| **BLK-3** | A.13 conformance fixture given every required argument; `to_record()` now emits `validated_sample` as a **list** (A.8 declares array) | `test_schemas` 17/17 green |
| **BLK-4** | Task 33 parses container timing **inside** the scratch lifetime | `test_m3_revision` green **standalone**, without `GATE3_ARTIFACT_ROOT` |
| **BLK-5** | Gate-ownership guard replaced with an **AST import-semantic** check (`ast.Import`/`ast.ImportFrom`); source strings that merely describe forbidden imports are no longer violations and the literals were **not** obfuscated | guard passes **with `verify.py` present** |
| **BLK-6** | The **real production call site** rewritten to the current `build_receipt` contract; §2 interface, Task 37 implementation, tests, script and the Task 38 invocation all aligned | receipt script rc=0; see §5 |

Also repaired: the **two glued markdown fences** in Task 15. The new fence validator *refused to
write* while they existed, so they had to be fixed first — the tooling caught the previous
generation's fingerprint.

### 3.2 Material residuals

| Residual | Repair |
| --- | --- |
| M1 (constant 4 vs 3) | §2 now declares `DISCONTINUITY_GAP_MULTIPLE = 3` with the fixture calibration recorded |
| M2 (C2 precision) | `refine()` enforces the domain/precision **pair** against A.3 (`PRECISION_NOT_ADMITTED_FOR_DOMAIN`); a record can no longer be binding-eligible while A.3 rejects it |
| M3 (A.1 envelope) | ingress now rejects records missing `origin_description`, `stream_index`, `producer_attempt_id`, or a non-list `evidence_assertion_refs` |
| M4 (A.1 projection) | `ResolvedInterval.to_candidate_fields()` emits **only** A.1-admissible keys; the supersession link rides on `evidence_assertion_refs`. No thirteenth schema |
| M5 (unopened refs) | `build_receipt` takes **paths** and OPENS them via `load_persisted_json`; absent/corrupt/mismatched/wrong-subject evidence fails closed |
| M6 (fabricated tail) | `_tail_is_validated` now requires the recorded derivation **and** a `container_source_digest` matching the refinement's measured source bytes — a shape-only dict can no longer bind |
| M7 / §14 (resource evidence) | the runner **owns** the budget: it holds the lease, exports the root, enforces one cumulative deadline, observes peak disk and peak heavy-child concurrency, persists `lease-evidence.json`, and fails on breach. The receipt reads that file instead of a hard-coded `resource_failure: None` |
| Lane C (declared artifacts) | `docs/gate3/run-manifest.json`, `docs/gate3/evidence/` and the receipt are written to **durable repo-relative paths** on the real path |
| MAT-A1 | the six impossible `FileNotFoundError` REDs replaced with honest wording (Step 1 already writes the module) |
| MAT-A2/A3/A7 | §1 lists `schema_subset.py` + `runmanifest.py`; "39 modules" → **38**; A.13 footer 16 → **17** |
| MAT-A4/A5 | Appendix C shared-files row recomputed (Task 8 included; phantom `pts.py` (3,9) pair removed); `classify_vfr` unpack count 10 → **11** |
| Lane C | §6.2 M11 now lists all three production deliverables; §2 `PtsTable` declares `covering_tick`/`ordinal_of`; §5 item 3 no longer claims Task 8 uses `PtsTable` |
| Owner §6 | `is_verifier_produced` treated as shape/provenance validation **separate** from authoritative run linkage; the receipt consumes the persisted path; `provenance_scope` records **structural-content-addressed, NOT cryptographic non-forgeability** |

---

## 4. System rehearsal — Tasks 1–38 materialized and RUN

Disposable workspace **outside** the controller repository. `src/gate3/`, `tests/gate3/` and
`schemas/gate3/` remain **absent** from the real repository.

- Module discovery: **38** test modules materialized (37 task modules + the Appendix-A.13 normative module).
- Task semantics honoured: CREATE / APPEND for shared files (`src/gate3/temporal.py` created by Task 4
  and appended by Tasks 5–9), the **R-15 Task-31-before-Task-30** override, scripts, and schemas.
- Git-backed guard tests made genuinely runnable by materializing the two authority documents into the
  disposable tree and initializing a repository there.

### 4.1 Results

| Gate | Result |
| --- | --- |
| **Per-module** | **38 / 38 GREEN** |
| **M2 exit command** (exact, from the plan) | **rc = 0** — 29 modules, `OK` |
| **Authoritative runner** `scripts/run-gate3-suite.sh` | **rc = 0**; `modules_executed: 37`, `modules_expected: 38`, `failures: []` |
| **Receipt production command** `scripts/make-gate3-receipt.py` | **rc = 0**, `m3_would_be_claimable: true`, `evidence_errors: []` |
| **Complete-suite wall clock** | 1.5 s (ceiling 300 s) |
| **Observed peak disk** | 0.038 MiB (ceiling 256 MiB) |
| **Observed max heavy children** | 1 (ceiling 1) — **measured**, not copied from the constant |
| **Persistent artifacts** | `verification-report.json`, `container-measurement.json`, `lease-evidence.json`, `receipt.json`, `run-manifest.json` all **PRESENT** at their declared durable paths |

`modules_expected: 38` vs `modules_executed: 37` is correct and intended: `test_suite_budget` runs
in **phase C** as the contract over the persisted evidence, and is counted separately.

### 4.2 Evidence chain, end to end

generated source bytes → measured source-native timing → deterministic refinement →
`run_verification` → **persisted** report → subject + source-digest validation → QC/receipt →
persisted resource evidence → durable run manifest. The receipt's `verifier_report_digest`,
`container_measurement_digest` and `resource_evidence_digest` are all non-null, i.e. the bytes were
actually read.

### 4.3 Fail-closed negatives (end-to-end, executed)

| Case | Result |
| --- | --- |
| baseline, all evidence present | **rc = 0** (claimable) |
| resource evidence **deleted** | **rc = 1 → FAIL-CLOSED** |
| resource evidence **restored** | **rc = 0** (recovers) |
| resource evidence records a **failure** | **rc = 1 → FAIL-CLOSED** |

Absent / corrupt / wrong-subject / digest-mismatch cases are additionally covered by Task 37's
**12 executed unit tests**, which write their own evidence and therefore cannot be regenerated
underneath the assertion.

---

## 5. Structural and closure validation

| Check | Result |
| --- | --- |
| Markdown fence structure (state parser, not grep) | **0 malformed fences**; 268 fence markers, balanced |
| JSON blocks | all parse |
| Python blocks | parse, except the explicitly labelled excerpts |
| `verifier_attestation=` stale call sites | **0** in normative text (only a negative test proving rejection, `QCReport`'s own field, and historical Appendix D text) |
| `DISCONTINUITY_GAP_MULTIPLE = 4` | **0** |
| hard-coded `lease_evidence={"resource_failure": None}` | **0** |
| `to_candidate_fields` emitting `supersedes` | **0** |
| Authority blobs | contract `c0b665d7…`, proposal `351a03d8…`, design `0e2a5a2b…` — all **unchanged** |

---

## 6. NOT_OBSERVED / limitations, stated honestly

- **Provenance is structural and content-addressed, NOT cryptographically non-forgeable.** A party able
  to write arbitrary bytes into the evidence directory could forge a report. The lane-C forgery attempt
  still passes the *structural* validator; it is defeated at the receipt boundary because the receipt
  accepts paths, not objects. This limitation is recorded in the receipt's `provenance_scope`.
- The rehearsal ran in a disposable tree with generated synthetic media only. No real media, provider,
  cloud, model or external process was involved.
- Effective child model/reasoning identity remains unverifiable on this harness's subagent surface.
- The rehearsal used a git-backed disposable tree so the guard tests could run; those tests assert the
  authority blobs and `media/` ignore rule, which are properties of the real repository and were
  independently confirmed there as well.

## 7. Non-claims

No implementation of Gate-3 exists in the real repository. Gate-3 maturity remains
**`M1_CONTRACTED`**. `G3_PLAN_EXECUTION_SHA` is **NOT BOUND**. Nothing here is a maturity promotion.
