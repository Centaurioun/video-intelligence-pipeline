# Gate-3 residual plan repair — ledger

**Run id:** `run-20260913-gate3-residual-plan-repair`
**Gate:** GATE 3 — EDITING / QC
**Status:** repair COMPLETE and validation PASSED; certification wave dispatched
**Gate-3 maturity token:** `M1_CONTRACTED` — **unchanged; no promotion claimed or performed**

This is a NEW, explicitly owner-authorized run. It is **not** a third silent remediation generation of
the closed certification task, and it does **not** rewrite
`run-20260913-gate3-plan-certification` or `run-20260913-gate3-wp1-architecture`.

---

## 1. Authority inputs (exact SHAs, never conflated)

| Input | Value |
| --- | --- |
| Owner authorization | one new bounded residual plan-repair task, with owner rulings O-1…O-10 |
| Approved architecture baseline | `36f5002028bd06481c184e64cbf318ceaa9bbfbc` |
| Approved design `G3-DESIGN-v1` (blob) | `0e2a5a2b9669cd362360de7b936a458e214838fe` |
| Approved design approval commit | `0f3c2fcf4211fa7ea337a910725edf72af800425` |
| Canonical contract (IMMUTABLE) | blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Historical architecture proposal | blob `351a03d896d1b0171b6c66b3e6713d4791e62de3` |
| **Starting HEAD** (repair began here) | `369f41e57216fad2dc1ded08a7a3c566b28b6002` |
| Failed-certification frozen plan SHA | `7d39003b87b908704b3da5422f01761850c809ac` |
| **Repair commit SHA** | `1e61853f6e23e4cf3d0a36306e2ea5bb15b74b47` |
| **`G3_REPAIR_CERTIFICATION_SHA`** | **`1e61853f6e23e4cf3d0a36306e2ea5bb15b74b47`** |
| Repaired plan blob at the frozen SHA | `6391dcaea72a7cb6c6de41feb65ac3402ac31955` |
| Controller branch | `controller/gate3/portfolio-v1` |

### Canonical-main reconciliation (verified, not assumed)

`origin/main` had advanced from the expected `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` to
`d7ad5a66dec14524de330384fba981b90d62e069` during this run. Verified: the expected SHA **is an
ancestor** of the new one (a safe forward reconciliation, not a divergence); the advancing commit is
`d7ad5a6 docs: reconcile portfolio state after Gate-2 M3 closeout`, touching only
`docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md`,
`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
and the canonical contract blob at the new main is **unchanged** (`c0b665d7…`). Nothing in that
advancement touches Gate-3 implementation paths.

Preserved planning SHAs: `HANDOFF_HEAD_SHA` = `e1b65612823bea30539c7c47b6e6d37cdebf4c6a`;
`ORIGINAL_PLAN_SHA` = `d621100e527bec929c5afe4af16076a71097e370`;
`PLAN_REMEDIATION_SHA` = `477db2f48e264a4d606ed2489fe80dcaa1682060`.

---

## 2. Correction to the closed certification ledger (recorded here, NOT rewritten there)

The closed certification ledger's section 3.2 heading reads **"VERIFIED MATERIAL (20)"** while it
enumerates **MAT-1 … MAT-26**. That heading is a bookkeeping error in the closed ledger.

**The authoritative residual count is 26 MATERIAL.** Per the owner's instruction the closed ledger is
**not** rewritten to hide the error; the correction is recorded here instead. All 26 items were treated
as in-scope for this repair, and every one received a disposition in section 4 below.

---

## 3. Owner rulings O-1 … O-10 and how each was applied

| Ruling | Applied |
| --- | --- |
| **O-1** (A.1 wins) | Task 15 normalizes recorded deterministic provenance into the frozen `invocation_provenance` subshape (`method_kind`, `tool`, `derivation`, `config_digest`), never emits a top-level `method`, preserves the raw claim verbatim in `original_claim`, requires `time_base_or_rate` for `source_pts`/`source_frame` and `mapping_artifact_ref` for `proxy_time`/`timeline_time`/`rendered_output` (downgrading rather than discarding), and enforces the canonical `evidence_class`/`producer_kind` vocabularies. A.1's `invocation_provenance` is frozen to the exact subshape. |
| **O-2** (A.7 wins) | `TimelinePlacement.domain` → `timeline_domain` with **no** compatibility alias; `playback_speed == "1.0"` and `transition == "HARD_CUT"` enforced at runtime; `to_record()` emits the exact A.7 shape; `domain` is removed from the A.7 projection. (`TimelineInterval`, Task 11, keeps its own `domain` field: it is the T11 timeline-domain primitive, not the A.7 record.) |
| **O-3** (T7 ≠ T9) | `DISCONTINUITY_GAP_MULTIPLE = 3`, an explicit implementation mechanic, decoupled from the T7 verdict. Calibrated from the approved fixtures: the VFR fixture's largest delta is 1.71× the measured period, while the approved gap fixtures are 3.79× (6 ticks) and 4.29× (7 ticks). 3 lies strictly between, so the VFR fixture is **not** split and both gap fixtures **are** detected. The rule uses exact integer cross-multiplication. |
| **O-4** (persist T7) | The T7 classification, measured reference period, governing basis and declared-rate deviation are persisted through A.3's existing `validation_results` surface — no new canonical field, and the deviation is never discarded. |
| **O-5** (T1 tail is a real boundary) | `refine()` accepts a non-PTS-member end **only** through validated tail facts, emits `end_is_stream_tail = true` with the recorded `TAIL_DERIVATION`, and `is_binding_eligible` refuses a stream-tail record lacking that derivation. No fake frame is invented. |
| **O-6** (subject-bound evidence) | `is_verifier_produced` enforces the **full A.10 required set**; `attestation_covers()` requires the consumed record's exact identity in `subject_assertion_refs` **and** `named_input_digest` to equal the actual measured source bytes; `may_consume_for_pass` is fail-closed without a source digest; QC ties the attestation to the report's declared `supporting_evidence_refs`. |
| **O-7** (receipt from the persisted report) | `build_receipt` consumes the PERSISTED `verification-report.json`, validates its attestation against the real A.10 schema, and derives every field. Caller-supplied verifier summary scalars raise `TypeError`. |
| **O-8** (C2 source-native only) | `refine()` blocks any non-source binding domain with `UNSUPPORTED_BINDING_DOMAIN` instead of emitting a schema-invalid C2. |
| **O-9** (no thirteenth schema) | `resolve_prerevision` returns a typed `ResolvedInterval` carrying an explicit supersession link and `to_candidate_fields()` projecting into the **existing** A.1 envelope. |
| **O-10** (A.12 producer) | Task 38 adds `src/gate3/runmanifest.py`; the final execution path produces a real run manifest, validated against A.12. |

---

## 4. Dispositions

### 4.1 BLK-1 … BLK-7

| # | Disposition | How |
| --- | --- | --- |
| BLK-1 | **FIXED** | Task 28 imports `RECIPES` from the Task-27 module (backward, M2-safe). |
| BLK-2 | **FIXED** | Task 32 uses the bound `d`, not `tmp.name`. |
| BLK-3 | **FIXED** | Task 31 reads `elst` media_time at box-body `+12`, not `+8` (segment_duration). |
| BLK-4 | **FIXED** | Task 7 calls the keyword-only `tail_end` correctly. |
| BLK-5 | **FIXED** | Task 29's M2 exit command lists all 29 modules including `test_fixturegen`. |
| BLK-6 | **RESOLVED per O-1** | A.1 wins; see O-1 above. |
| BLK-7 | **RESOLVED per O-2** | A.7 wins; see O-2 above. |

### 4.2 MAT-1 … MAT-26

| # | Disposition | How |
| --- | --- | --- |
| MAT-1 | **FIXED** | `tail_end` returns UNCERTAIN/non-binding when `duration_consistency != "MATCH"`; Task 31 feeds the measured verdict in. |
| MAT-2 | **FIXED** | The T1 tail path is wired into `refine()` with a recorded tail derivation and `is_binding_eligible` enforcement. |
| MAT-3 | **FIXED** | T7 persisted via A.3 `validation_results` (O-4). |
| MAT-4 | **FIXED** | Verifier evidence is subject-bound (O-6). |
| MAT-5 | **FIXED** | Full A.10 enforcement in `is_verifier_produced`; Task 30 asserts the REAL verifier output conforms to A.10; Task 37 validates against the real A.10 file. |
| MAT-6 | **FIXED** | Ingress enforces the canonical `evidence_class`/`producer_kind` vocabularies; `refine()` enforces the canonical `time_domain` and `precision` vocabularies. |
| MAT-7 | **FIXED** | The lease OBSERVES peak heavy-child concurrency; the ceiling is reported separately and never used as the observation. |
| MAT-8 | **FIXED** | The authoritative runner runs `test_lease` once in phase A (outside any lease) and every other module once in phase B; `test_suite_budget` is excluded only from phase B; the complete-suite wall clock spans both phases. |
| MAT-9 | **FIXED** | A.12 has a real producer (O-10). |
| MAT-10 | **FIXED** | `MappingArtifact` enforces `producer_attempt_id` at runtime. |
| MAT-11 | **FIXED** | C2 is source-native only (O-8). |
| MAT-12 | **FIXED** | `plan_scope` is validated unconditionally outside the loop; an empty `pinned_refinements` is rejected outright. |
| MAT-13 | **FIXED** | T7/T9 distinction with an explicit, calibrated threshold (O-3). |
| MAT-14 | **FIXED** | Typed pre-revision resolution (O-9). |
| MAT-15 | **FIXED** | Tasks 29, 32, 33, 34, 36 and 38 state honest, reachable REDs (capability absence) and explicitly say a GREEN first execution is expected for guard/chain/budget tasks. |
| MAT-16 | **FIXED** | Task 30's duplicated test method name renamed; counts are now DISTINCT runnable names. |
| MAT-17 | **FIXED** | §1 lists every created file, including both new scripts, `docs/gate3/evidence/` and the run manifest; the "one test per source module" rule is replaced by the accurate 39-module list. |
| MAT-18 | **FIXED** | Appendix C's shared-files row corrected (Task 8 included; the phantom `pts.py` (3,9) pair removed). |
| MAT-19 | **FIXED** | Appendix C's producer→consumer lists recomputed. |
| MAT-20 | **FIXED** | The obsolete `T1`–`T39` diagram is replaced by an accurate 38-task map with no Task 39. |
| MAT-21 | **FIXED** | `contract_guard.py` removed from §1 and from the §6.2 M3 row; the guard lives in Task 29's test module. |
| MAT-22 | **FIXED** | The §6.2 M11 self-contradiction about Task 38 is resolved: Task 38 is both a production runner and a test module, and that is stated once, coherently. |
| MAT-23 | **FIXED** | Verifier examples are full A.10-valid, and the operative A.10 authority is the verifier's real output plus schema validation. |
| MAT-24 | **FIXED** | Task 37's prose cites the real test method names. |
| MAT-25 | **FIXED** | Task 32's truncated editing remnant removed. |
| MAT-26 | **FIXED** | Stale section pointers and consumer lists corrected (Appendix B, §5 item 3, Appendix C). |

### 4.3 Non-blocking observations also closed

`placement.py` now enforces `transition == "HARD_CUT"` as well as `playback_speed` (MAT-6 surface).

### 4.4 Explicitly NOT changed

- `TimelineInterval` (Task 11) keeps its own `domain` field — it is the T11 timeline-domain primitive,
  not the A.7 placement record. Recorded so this is not mistaken for an oversight.
- The Tech Stack's `ffmpeg`/`ffprobe` mention is left as an OPTIONAL local measurement tool; no task
  invokes it, and the generator/measurement are pure Python. Recorded as an accuracy note, not a defect.

---

## 5. False-FIX correction record (owner section 8)

The previous generation's Appendix D table contained **false `FIXED` claims**, and that history is
**preserved, not rewritten**.

| Prior claim | Reality | Why |
| --- | --- | --- |
| N-2 "Task 28 imports only `gate3.fixturegen`" | FALSE at the time. The `gate3.container` import was gone, but the replacement test referenced an unimported `RECIPES` | **Partially applied** |
| N-3 "`tmp.name` → `d`" | FALSE at the time. The frozen text still read `tmp.name` | **Never applied** |
| N-4/F18 "Tasks 28, 30–34, 36, 37 use `scratch_dir`" | FALSE for Task 32, which errored before writing anything | **Partially applied** |

**Root cause (disclosed in full).** A single remediation script performed two exact-string
replacements, printed an intermediate `ok` for each, then hit a failed assertion on a third replacement
and called `sys.exit(1)` **before** its final whole-file write. Both already-"applied" edits were
therefore silently discarded — while the operator had already observed the `ok` output and subsequently
wrote a commit message and an Appendix D table asserting both fixes as applied. A second script then ran
against the unmodified file and applied its own unrelated edits successfully, masking the loss.

**Which commit/certification exposed the discrepancy.** The three-lane certification wave against
`7d39003` (`run-20260913-gate3-plan-certification`, lanes A/B/C) re-derived the text instead of trusting
the record, and found both defects.

**Corrected current state.** Both are now genuinely fixed at `G3_REPAIR_CERTIFICATION_SHA`, and every
edit in this repair was verified by **re-reading the persisted file from disk** — never from console
output. The repair harness writes only after every anchor assertion passes, and then re-reads the file
to confirm each intended hunk is present.

**Standing rule for the implementation run:** never use intermediate console output as evidence that a
repository edit landed; evidence must come from persisted bytes.

---

## 6. Deterministic validation (repair section 12) — PASSED, 0 failures

| Check | Result |
| --- | --- |
| A. Git hygiene | `git diff --check` clean |
| B. Task graph | exactly 38 tasks, 1–38, no Task 39, no `T39`; no stale `contract_guard`; no normative `unittest discover` |
| C. File map | every created file declared; both scripts, `docs/gate3/evidence/` and the run manifest listed |
| D. Code-block syntax | 77 python blocks; only the 3 explicitly labelled excerpts intentionally unparseable; 13/13 JSON blocks valid |
| E. Undefined-name/wiring | `RECIPES` bound; no `tmp`; every module using `hashlib` imports it |
| F. JSON/schema | token registry: 12 bodies, **0 offenders**; `EXPECTED_REQUIRED` matches all 12 bodies |
| G. Counts | every task's claimed test count equals its **distinct runnable** method names; no duplicate method names |
| H. Milestone lists | M2 exit command lists **29/29** modules created by Tasks 1–29 |
| I. Regression probes | **17/17** pass (elst `+12`; keyword-only `tail_end`; Task 32 bound path; O-6 subject binding; receipt-from-report; A.1 conditional; A.7 `timeline_domain`; T1 tail derivation; MISMATCH cannot bind; T9 decoupled from T7; A.12 producer; measured heavy concurrency; `plan_scope` outside loop; A.8 enforcement; O-9 typed successor; C-1; C-2) |

### Execution evidence (throwaway trees, not assertions)

Modules were assembled from the plan and actually run: Task 7 (6), Task 9 (7), Task 13 (5), Task 15 (15),
Task 17 (11), Task 18 (11), Task 23 (8), Task 24 (9), Task 25 (7), Task 37 (10, validated against the
materialised A.10 schema) — all green. Execution caught and fixed nine authoring errors during this
repair, including a `Rational` mixed-type comparison error, a T9 threshold that failed to detect an
approved gap fixture, an `nb_frames`/PTS-count mismatch, and several malformed test expectations.

---

## 7. Certification wave (this run)

Three independent, fresh-context, strictly read-only lanes were dispatched against the frozen plan SHA
`1e61853f6e23e4cf3d0a36306e2ea5bb15b74b47` with disjoint scopes. The plan bytes are unchanged by any
later ledger-only commit.

| Lane | Agent id | Scope | Verdict |
| --- | --- | --- | --- |
| A | *(see certification result commit)* | Executability: RED/GREEN reachability, undefined names, ordering, M2/M3 module sets, file map, counts, resource runner | PENDING |
| B | *(see certification result commit)* | Contract/evidence fidelity: A.1–A.12 ↔ runtime producers, canonical vocab, T1/T7/T9, C2 binding, verifier subject binding, QC, receipt, maturity/non-claims | PENDING |
| C | *(see certification result commit)* | Residual closure: independently recheck every BLK-1…7 and MAT-1…26, find regressions, verify O-1…O-10, verify no false FIXED claims | PENDING |

**Model/reasoning policy.** This harness exposes no per-spawn model selector on the subagent surface and
no repository-local default was discoverable, so effective child model/reasoning for the certification
lanes is **NOT VERIFIED**. Recorded as a policy limitation, not as compliance. The owner has explicitly
authorized this read-only certification surface and stated that lacking per-spawn model metadata neither
waives the review nor converts it to PASS.

**Success threshold:** 0 VERIFIED BLOCKING and 0 VERIFIED MATERIAL after controller adjudication of the
union. Votes are not averaged; one real blocker is a blocker even if two lanes miss it.

---

## 8. NOT_OBSERVED

- **No implementation exists.** `src/gate3/`, `tests/gate3/` and `schemas/gate3/` are all absent at the
  frozen SHA. Every code judgement in this repair is a static reading or an in-memory execution of code
  extracted from the plan — not a repository run.
- **Effective child model/reasoning identity is not verifiable** for the certification lanes.
- The closed certification ledger's `"VERIFIED MATERIAL (20)"` heading is corrected here, not there.
- The Tech Stack's optional `ffmpeg`/`ffprobe` claim is not exercised by any task.

## 9. Non-claims

This record does **not** claim the repaired plan is defect-free, does **not** claim certification passed,
and does **not** advance Gate-3 maturity. Gate-3 remains **`M1_CONTRACTED`** until an explicit human owner
promotion record exists. No implementation run ledger has been created: that is conditional on
certification passing.
