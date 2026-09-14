# Gate-3 system-executable plan repair — CERTIFICATION OUTCOME

**Run id:** `run-20260913-gate3-system-executable-plan-repair`
**Frozen plan SHA:** `b6524a6a3726d753bc82680543895e6c0250f858`
**Frozen plan blob:** `f48d73a08cc283baa7c75b3311f4fc541f5d797f`
**Wave:** one authorized three-lane independent read-only certification
**Gate-3 maturity:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

## PLAN_VERDICT = `G3_PLAN_NEEDS_WORK`

Per the owner's section 20/15: **3 VERIFIED BLOCKING** findings survive adjudication. This task therefore
performed **no further repair**, launched **no further wave**, did **not** bind `G3_PLAN_EXECUTION_SHA`,
and did **not** start implementation.

---

## 1. Lane verdicts

| Lane | Agent | Verdict | Blocking | Material |
| --- | --- | --- | --- | --- |
| A — system executability | `00c76576` | **CLEAN** | 0 | 4 |
| B — contract/evidence adversarial | `32db02e6` | **NEEDS_CORRECTION** | **3** | 11 |
| C — residual + regression closure | `951f805a` | **NEEDS_CORRECTION** | 0 | 4 |

All three confirmed the frozen SHA and plan blob, and all three worked read-only in disposable
`/tmp` trees. Lane A reproduced the rehearsal **twice** on two independent trees without reading the
controller's report.

## 2. The decisive change worked

**This is the first generation whose executability was demonstrated rather than asserted.** All three
lanes independently materialized the final plan and ran it:

- **38/38 test modules GREEN** (228 tests; 226 passed + 2 skipped before the runner)
- **M2 exit command rc=0** (29 modules, `Ran 177–179 tests ... OK`)
- **Authoritative runner rc=0**, `failures=[]`
- **Receipt rc=0**, `m3_would_be_claimable=true`, `evidence_errors=[]`
- **All declared durable artifacts PRESENT**
- **Fail-closed negatives correct in both directions**
- **0 malformed Markdown fences**; JSON 13/13; 0 stale signature call sites

All six previously-certified blockers were independently re-executed and confirmed **FIXED** by every
lane. The harness also reproduced the plan's prose-only semantics (Appendix A.13 test module, Task 28
catalog, the two prose test addenda).

---

## 3. VERIFIED BLOCKING findings (controller-confirmed)

### B1 — Stale-revision cross-binding: a refinement binds to bytes it never measured

- **Source:** lane B. **Controller:** CONFIRMED — nothing in the chain compares the refinement's declared
  `source_content_digest`/`source_revision_id` to the container the verifier actually measured.
- **Reproduction (lane B, executed, no forgery):** generate `cfr_4s_shape` = A (`e620e16b…`) and
  `revision_reencode` = B (`f5996bc3…`). Both share PTS `(0,13,25,38,50,63,75,88)` but differ in bytes.
  Refine against A (`source_revision_id="revA"`, digest `A_sha`), then
  `run_verification(subjects=[refA], container_path=B.path)` → `agreement=AGREE`,
  `named_input_digest = B_sha`. Then `build_receipt(container_measurement = B's measurement,
  subject_ref=refA.refinement_id)` → **`m3_would_be_claimable=True`, `evidence_errors=[]`**, while the
  receipt's own fields show `claimed_subject_ref` bound to revA and `container_source_sha256` = B.
- **Why it blocks:** M3 becomes claimable from a revision-mismatched pair produced entirely by plan code.
  Task 33's guard test `test_reuse_of_a_stale_refinement_against_new_bytes_is_blocked` is **tautological**
  — it only asserts `a["sha256"] != b["sha256"]` and exercises no runtime guard.
- **Smallest future repair surface:** in `refine`/`run_verification`, require the refinement's
  `source_content_digest` to equal the measured container's `source_bytes_sha256`, and make the receipt
  compare the claimed subject's recorded digest to the measurement.

### B2 — The verifier's own ownership check always FAILs, and the receipt ignores FAILs

- **Source:** lane B. **Controller:** CONFIRMED directly in the frozen text. `_check_gate_ownership`
  (Task 30, L4846–4849) still does a **substring** scan `if f in text` over all of `src/gate3/*.py`,
  **including its own source**, which contains those literals — so it always reports
  `{"check":"gate3_does_not_import_other_gates","result":"FAIL"}`. `verify_verifier_report` never
  references `report["checks"]`, so the receipt ignores it and still returns
  `m3_would_be_claimable=True` on those exact persisted files.
- **This is BLK-5's sibling, and the controller missed it:** BLK-5 fixed the *Task 29* substring guard
  with an AST check but left the *Task 30* substring guard in place. The ledger's claim "guard passes with
  `verify.py` present" is true only for Task 29's guard.
- **Why it blocks:** every literal-plan implementer ships an always-FAIL verifier check plus a consumer
  that ignores FAILs — the gate's own self-check is inert.
- **Smallest future repair surface:** give `_check_gate_ownership` the same AST treatment, and require the
  receipt to reject a persisted report containing any non-PASS check.

### B3 — The durable run manifest under-reports failures

- **Source:** lane B. **Controller:** CONFIRMED — `DURABLE_MANIFEST.write_text` (L6475) executes
  **before** the ceiling enforcement (L6477) and **before** phase C (L6486).
- **Reproduction (lane B, executed):** with one failing phase-C case, stdout reports
  `failures=[{"module":"test_suite_budget","phase":"C","kind":"FAILED"}]` and rc=1, while the persisted
  `docs/gate3/run-manifest.json` records `failures=[]`. The same holds for `DISK_EXCEEDED`,
  `WALL_CLOCK_EXCEEDED` and `CONCURRENCY_EXCEEDED`.
- **Why it blocks:** the durable A.12 evidence contradicts the run's own exit status — negative evidence
  is not persisted, which is precisely what the resource-evidence requirement exists to prevent.
- **Smallest future repair surface:** write the manifest once, after all ceiling checks and phase C.

---

## 4. VERIFIED MATERIAL findings

**Introduced by this repair (regressions):**

| # | Finding | Verification |
| --- | --- | --- |
| R1 | **Appendix D's F1–F19 table is broken.** The "Generation 4 (current)" paragraph inserted at L7480–L7483 orphans rows L7484/L7485/L7486 (**F17/F18/F19**) out of every table. A structural table-state parse shows table runs `7462-7479` and `7484-7486` where there was one 19-row table before | **CONFIRMED** by controller, structurally — same class as the glued fences, invisible to a fence-only validator |
| R2 / M-2 | Task 37 Step 4 documents ``OK` (10 tests)``; the module defines **12** distinct tests (the ledger itself says 12) | **CONFIRMED** |
| F2 | The ledger's §6 claim that forgery "is defeated at the receipt boundary because the receipt accepts paths, not objects" is **FALSIFIED**: lane C forged three attacker-authored evidence files and got `m3_would_be_claimable=true, evidence_errors=[]`. Path indirection does not defeat forgery; the only cross-check compares two attacker-controlled files. **The PLAN is honest here** (§2 and `provenance_scope` record structural-not-cryptographic scope); only the ledger's causal justification is wrong | **CONFIRMED** |

**Pre-existing, newly reported:**

| # | Finding | Verification |
| --- | --- | --- |
| F1 | Appendix C's "Shared interfaces" row (L7404) is marked **PASS** and "recomputed" yet contradicts the task bodies on six counts (`SnapResult`, `Interval`, `classify_vfr`, `MappingArtifact`, `refine`, `PtsTable`). The plan's own M-6 record claims it was "recomputed and restated" | **CONFIRMED** |
| M-1 | Task 38 Step 2 claims a GREEN first execution is "CORRECT and EXPECTED", but at that declared point it is `rc=1` because the runner script is created by **Step 3** | **CONFIRMED** |
| M3 | `refine()` never validates `stream_index` or `tool_identity`: `stream_index=-1` and `tool_identity=None` are emitted with `is_binding_eligible()==True` while A.3 rejects them. Falsifies the ledger's M2 claim | CONFIRMED (lane B, executed) |
| M4 | Tail binding still accepts a caller-manufactured dict whose `container_source_digest` is a caller-owned string; fabricated `container_facts` bind. Falsifies the ledger's M6 claim (bounded: the real verifier DISAGREEs) | CONFIRMED (lane B, executed) |
| M6 | `NO_DISCRIMINATING_VFR` is a constant for any ≥2-tick table: the script computes `vfr_basis == "measured_span"` on its own CFR control fixture, and `measured_span` is the basis for every ≥2-tick sequence | CONFIRMED |
| M7 | The A.12 manifest's `output_artifact_digests` are module **labels**, and run/attempt/idempotency/input-revision/config-digest fields are hard-coded literals | CONFIRMED |
| M8 | Ingress ADMITTED records can be A.1-invalid: extra upstream keys pass through verbatim | CONFIRMED (lane B, executed) |
| M9 | A.2/A.4/A.6 have no runtime producer projection; A.13 binds only 5/12 schemas | CONFIRMED |
| M10 | A.8/A.9 producers do not enforce their schemas' enum/type vocabularies | CONFIRMED (lane B, executed) |
| M11 | The runner creates a repo-root `.gate3-artifacts/` outside the authorized path set, not gitignored; the hygiene guard covers only `media/` | CONFIRMED — lane B observed the directory |
| M-3 | Task 9 quotes `cannot import name 'detect_discontinuity'`; Python names `DISCONTINUITY_GAP_MULTIPLE` first | CONFIRMED |
| M-4 | `modules_executed` reports 37 while 38 modules execute (phase C not appended) | CONFIRMED |
| M5 | The T9 detector uses the **global mean** period, not the "local" norm its comment claims, so a 500-tick gap is undetected on short sequences such as `(0,40,80,120,620)` | CONFIRMED (lane B, recomputed) |

---

## 5. What this generation achieved, stated fairly

The largest prior failure mode is **closed**: for the first time the plan was executed end to end, and all
three lanes independently reproduced green modules, M2, the runner and the receipt. All six previously
certified blockers are genuinely fixed. The remaining defects are a different, smaller class — the
verifier's own inert self-check, a stale-revision binding hole, a manifest written before its verdicts,
and documentation/structure accuracy problems.

Three of the four regressions (R1, R2, M-1/M-3/M-4) are in text I added this session, including one that
the fence validator could not see (the orphaned table) — the same blind spot, one level up.

## 6. NOT_OBSERVED

- No implementation exists in the real repository; every run was in a disposable tree.
- `docs/gate3/implementation-receipt.md` has no producer, so its content cannot be verified.
- Gate-0's suite cannot run here (no pytest); non-regression is structural only.
- Effective child model/reasoning identity is unverifiable on this harness's subagent surface.
- Lane A observed one unreproducible stale-lease-lock transient; the `Lease` `O_EXCL` lock has no
  stale-lock recovery path. Reported as an environmental robustness property, not a plan defect.

## 7. Non-claims

Gate-3 maturity remains **`M1_CONTRACTED`**. `G3_PLAN_EXECUTION_SHA` is **NOT BOUND**. No implementation
run ledger exists. A further human turn is required to authorize repair of B1, B2, B3 and the material set.
