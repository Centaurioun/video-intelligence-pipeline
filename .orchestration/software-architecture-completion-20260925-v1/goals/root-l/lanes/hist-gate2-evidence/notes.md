# lane-hist-gate2-evidence — notes

**Lane:** `lane-hist-gate2-evidence` · **Base SHA:** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` (verified)
**Historical ref:** `origin/controller/gate2/portfolio-v1` @ `2ff37268d032af7287fc1f685e0e76f5b7654d2d`
**Historical design blob:** `0fee9ae94c1640e665edd98ac11305838fd099ec` (verified)
**Binding current:** `063de407` plan + design (design blob `90fe697995f141f25f783fa8a972c11961df9f8d`)
**Write mode:** read-only except this lane's `report.json` + `notes.md`. No checkout, no commit, no product/test/schema edit, no code ported.

---

## 1. Headline

The historical Gate-2 branch is a **complete, owner-approved, self-consistent synthetic reliability apparatus** — but it is built on the **Gate-0 staged job model** (jobs → stages → manifest → attempts[] → projection), and **it never actually injected a fault**. `faults.inject()` is a pure payload→verdict classifier; the two live-injection classes were `NOT_YET_HARNESSED` and the concurrent-writer class was declared out of envelope. Its `verify.py` is a 55-line maturity-criteria→evidence-key mapper, not an independent bundle verifier.

So the historical branch is **rich in design discipline and poor in exactly the two things Root-L Tasks 6 and 9 must build**: confirmed injection and independent verification.

The single most valuable adoptable semantic is the **three-register fault-coverage contract**: `HARNESSED` / `NOT_YET_HARNESSED` / `UNREACHABLE_TODAY`, pairwise disjoint and exhaustive, every non-HARNESSED class carrying a mandatory structural reason, and `inject()` **raising `InjectionError` rather than scoring a pass** — pinned by tests. It is the machine-checkable form of "no unexercised fault may be silently dropped or counted as evidence."

## 2. Counts

| Quantity | Value |
|---|---|
| Historical `src/gate2` modules | **17** (brief said 20 — exact count is 17; brief's own SOURCES list is also 17) |
| `FaultClass` members | **13** — `a`…`m` |
| HARNESSED | **8** — a, e, f, h, i, j, k, m |
| NOT_YET_HARNESSED | **2** — b (`B_DURING_ATTEMPT`), c (`C_PARTIAL_ARTIFACT`) |
| UNREACHABLE_TODAY | **3** — d (`D_RETRY_FAILED_JOB`), g (`G_PROJECTION_REBUILD`), l (`L_CONCURRENT_WRITER`) |
| Unharnessed exception | `gate2.faults.InjectionError(RuntimeError)`, two distinct messages |
| `REPRESENTATIVE_PAYLOADS` | yes — but in `branch_closure.py`, not `faults.py`; `faults.py` has only `_BUILDERS` |
| Historical dispositions | **9** (`BR-1`…`BR-9`) vs current **8** |
| Module classification | **12** DESIGN_SEMANTICS_WORTH_ADOPTING · **5** OBSOLETE_PER_F_DESIGN_SECTION_3 (`__init__`, `cli`, `maturity`, `model`, `runner`) · 0 NOT_APPLICABLE — authoritative per-module rows in `report.json.module_classification.modules` |

## 3. Inheritance rule — verified verbatim

F design §3 (lines 36 and 38) is quoted **exactly** in `report.json.inheritance_rule_quote`. I confirmed the historical design's numbering really is the cited set: §1 (decision tested), §4 (deterministic failures), §§5–8 (measurements / workload dimensions / recovery proof / MEASURED-vs-inference), §9.1–9.8 (preregistration condition, I1–I10, P1–P8, S0–S9, BR-1..BR-9, meta-guard, C1–C7, no-invented-threshold), §10/§10.1 (mechanisms + T1–T9 falsification experiments), §13 (approaches / rejected alternatives / reconsideration triggers). **Not** inherited: §§2–3, §11 (M2/M3 exit criteria), §12, §§14–21.

## 4. Fault taxonomy (deliverable 1)

See `report.json.fault_taxonomy.classes` for the 13-row table (name, value, harnessed, meaning, `inject()` behaviour) and `.coverage_test_contract` for the pinned contract. The contract is explicit and strong:

- `len(FAULT_CLASSES) == 13`, first `A`, last `M`.
- The three registers are **pairwise disjoint** and their union **equals** `set(FAULT_CLASSES)`.
- `branch_closure_register()` has exactly 13 rows covering every class value exactly once.
- Every HARNESSED class **has** a representative payload; **no** unharnessed class has one.
- Every HARNESSED class is **byte-repeatable** (`inject` twice → identical `to_dict()`).
- No HARNESSED class reports `false_success` for its representative payload.
- Every row whose register ≠ HARNESSED carries a **nonempty reason**.
- `set(_BUILDERS) == set(HARNESSED)` asserted at module level **and** re-asserted from a test (to survive `python -O`).
- Negative direction is pinned: a non-adversarial payload must **not** be reported as `detected`.
- `H_INTERRUPTED_RECOVERY` with `recovery_swallowed=True` **is** the documented false-success oracle (`false_success=True`, `detected=False`).

### Fault mapping (deliverable 1b)

`report.json.fault_mapping.mapping` maps all 13 historical classes to the current F §8 families F1–F8 with COVERED / PARTIALLY_COVERED / NOT_IN_CURRENT_SCOPE verdicts. The two findings that should change Root-L behaviour:

1. **`L_CONCURRENT_WRITER` inverts from UNREACHABLE to COVERED (F8).** The historical branch declared it out of envelope *and forbade using it as evidence for writer arbitration*. Root-C **has** an advisory writer lock, so F8 is in scope. Do **not** port (l)'s unreachable verdict or its prohibition.
2. **`C_PARTIAL_ARTIFACT` is the class that binds Root-G's residual to Root-L's charter.** See §5.

## 5. `C_PARTIAL_ARTIFACT` ↔ Root-G residual

Historical `FaultClass.C_PARTIAL_ARTIFACT` = `"c"`, `NOT_YET_HARNESSED` ("live injection needs the same shim; only offline state synthesis exists"). Design §4 row (c): failure between the two `os.replace` calls of the **paired publish**; the inconsistency must be **detected, not silently accepted**.

Root-G's authoritative record (`origin/handoff/chatgpt-continuation-20260925-v2:…/ROOT_G_FINAL_TECHNICAL_REVIEW_SCOPE_RATIFICATION_REQUIRED.md` §6, blob `59b6c628…`) records `REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT=ACCEPTED_RELIABILITY_RESIDUAL`, `ROOT_G_BLOCKER=NO`, `ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY`.

**Same failure family, three differences:** (1) substrate (Gate-0 manifest/ledger pair → refinement-artifact + ReviewBundle → Root-C vector-file/SQLite/manifest-mirror triple); (2) disposition (historical required *detection*; Root-G *accepts* the residue provided it is fail-closed and non-authoritative); (3) authority (Root-G routed it to exactly the restart/recovery/idempotency work Root-L Tasks 6–10 build). Root-L should therefore state explicitly that it demonstrates the **fail-closed behaviour** of a partially-published Root-C state and does **not** claim the Root-G residual is repaired.

## 6. Injection-confirmation semantics (deliverable 2)

**The historical code has no "injection confirmed" concept, and `inject()` never injects anything.**

`InjectionResult` fields: `fault_class`, `disposition` (free-form `str`), `detected`, `mutated`, `false_success`, `inconsistent_pair_detected`, `divergent_attempt_ids`, `markers`, `payload_digest`. `detected` means "the signature was detected by the notional checker", **not** "the harness caused it". The design distinguishes *live-injection* from *offline-synthesis* in **prose only**; no record field carries it. `NOT_OBSERVED` does not exist in `faults.py` at all (only in `measure.py`/`decision.py`).

**Adopt:** refuse-to-score instead of fabricating; `false_success` as a first-class oracle; keep "was it injected" separate from "was it surfaced as a failure"; explicit negative-direction tests; `inconsistent_pair_detected` for the manifest/vector pair; a register row with a reason for every unexercisable class.
**Reject:** a payload→verdict `inject()` as the meaning of injection; the free-form `disposition: str`; (l)'s unreachable verdict.

F Task 6 requires `event.injection_confirmed is True` and `observed_fault_point == fault_spec.point`, and F §9 makes confirmed injection a **protocol-validity** requirement. There is **no historical implementation to reuse** — sibling `lane-t6-faultpaths` has already probed the real seams (`WriterLock` `storage.py:297`; `storage.reconcile_vector_tail` `storage.py:366-369`; `storage._write_manifest_mirror_from_paths` `storage.py:390`; `Path.open("ab")` monkeypatch).

## 7. Decision reducer (deliverable 3)

Historical: **9** dispositions `BR-1`…`BR-9`, precedence implemented as the literal order of guard clauses in `decision.decide()`:

`PRECONDITION_UNMET` → `RUN_INVALID_POLICY_OR_IDENTITY` → `PROTOCOL_INVALID` → (no crossing: carrier missing ? `INSUFFICIENT_OBSERVABILITY` : `NO_DEFICIT_OBSERVED`) → `DEFICIT_NOT_REPRODUCED` → `CLASSIFICATION_AMBIGUOUS` → (`C7` ? `INSUFFICIENT_OBSERVABILITY`) → `NO_MECHANISM_MAPPED` → `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION`.

Eligibility = valid protocol + **at most one** distinct deficit class + a `MECHANISM_BY_CLASS` entry + `crossing_reproduced`. `C1` and `C7` map to `()` deliberately. **All nine mechanism rows always emitted with `adoption: False`**, at most one `eligible_for_later_evaluation: True` (asserted by M3-5).

Current F **wins on all vocabulary**. Eleven mismatches recorded in `report.json.decision_reducer.mismatches_vs_current`; the three that are genuine **coverage gaps for Root-L**, not mere renames:

- **G4** — no label for a crossing observed **once but not reproduced**. Historical `BR-4` existed precisely so it is *neither* the clean negative *nor* a deficit. F must name it (defensibly `INSUFFICIENT_EVIDENCE`) and assert it.
- **G5** — no rule that an **observability/carrier-absence** insufficiency is categorically **non-eligible**. Historical §9.7 `C7`/`BR-7`: "`NOT_OBSERVED` = the fact is unavailable; observability deficit = the contract cannot carry it even when available", and `C7` "never justifies a mechanism". Note the historical *code* folded "measurement missing" and "`NOT_OBSERVED`" into one `carrier_missing` flag — the **design text**, not the code, is authoritative here.
- **G7** — F carries only `eligible_candidate_id`; historical emitted **every** candidate with `adoption=False`, making "eligibility ≠ adoption" machine-checkable.

Plus **G6** (anti-iterated-repreregistration, §9.8) and **G9** (seal-time refusal of a vacuous negative / preselected mechanism) in the gap report.

Also note F is **stricter** than history on reproduction: historical took `crossing_reproduced: bool` from the caller; F requires ≥3 independent valid attempts with fresh process identities and the same preregistered direction, and forbids a failure-rate claim.

## 8. Evidence / artifact / verifier (deliverable 4)

**There is no historical bundle and no independent verifier.**

- **Naming:** flat repo-relative files + a 17-entry *evidence-key* set (`M2-1`…`M3-8`), not a file set. No manifest, no bundle root, no relative-path normalization.
- **Digesting (reusable):** `sha256_file`; `gate0_surface_digest` which **skips `__pycache__`/`.pyc`/`.pyo`** "so it can be reproduced on a clean checkout"; `digest_json`; and **detached self-digests** — `document["X_digest"] = digest_json(document)` computed *before* inserting the digest key. This is the ancestor of F's "`bundle.json` … has no self-digest".
- **Closure (reusable):** `_scan` returns **False on an empty scope**; every evidence key wrapped in `try/except → False` ("Nothing here is hard-coded to True"); `egress_attestation_matches_scope` requires `set(declared) == set(actual audited)`; branch-closure register completeness; `bounds_numeric_non_placeholder` with a scope label.
- **Verifier independence: NOT ACHIEVED.** `verify.py` imports `gate2.maturity` and its entire body is two static dicts plus `evaluate_bundle()`, which reads booleans out of a caller-supplied `EvidenceBundle`. It recomputes nothing. Historical "independence" was a **markdown substring signoff** (`METAGUARD_CONFIRMATION_PATH`, `all(phrase in text for phrase in ("BR-1","NO_DEFICIT_OBSERVED","independent"))`). The only fail-closed verifier assertion is M2-5: an **empty** bundle must degrade to `M1_CONTRACTED` with `m2_passed`/`m3_passed` false.

**Adopt:** fail-closed derived evidence; empty-scope/empty-bundle failure; declared-scope == audited-scope equality; **identity-surface vs runtime-observation separation** (`IDENTITY_SURFACES` vs `NON_IDENTITY_OBSERVATIONS` — this is gap **G3**); detached self-digests; placeholder-first schema rejection (`placeholder` checked *before* `pattern`, so a placeholder is rejected *as a placeholder*); set/count exactness assertions; optionally bounded forbidden-claim / mechanism-dependency scans (**G8**, and the historical mechanism regex matches `sqlite`, so narrow it before reuse).

**Reject:** `verify.py` itself as an independence model; the M2/M3 taxonomy and `M1/M2/M3/M4` ladder; `EvidenceBundle(present: Mapping[str,bool])`; markdown-substring signoff; all Gate-0 surface-digest and blob bindings; the historical schema paths/`$id`/`gate2.v1` pin and the `BR-1..BR-9` enum; `scripts/verify-gate2.sh` and `docs/gates/gate2/receipts/*` as carriers; `measure.summarize`'s **median** (F allows `n/min/max/arithmetic mean` for `n>=2` only).

**Validator caveat (cross-referenced, not re-derived):** `src/gate2/schema.py` supports type/required/`additionalProperties:false`/enum/pattern/minimum but **not** `$ref`/`$defs`/`oneOf`. Root-F's accepted `schemas/gate2/measurement.json` **is** a `oneOf` discriminated union. Sibling `lane-schema-oracle` reports `jsonschema` absent from both venvs and `src/gate3/schema_subset.py` silently ignoring `$ref`/`oneOf`/`anyOf`/`pattern`/`patternProperties`/`uniqueItems`/`maxItems`/`maximum`/`else`. Prefer a dependency-free **structural closedness test** over claimed instance validation.

## 9. Module classification (deliverable 5)

All **17** modules classified in `report.json.module_classification.modules` with a grounded one-line reason and an extracted semantic each.

**OBSOLETE_PER_F_DESIGN_SECTION_3 (5):** `__init__.py` (Gate-0 blob/SHA binding set + `FROZEN_SURFACE_TREES` + old resource cap), `cli.py` (Gate-0 staged CLI; F: "There is no Gate-2 CLI"), `maturity.py` (the M2/M3/M4 certification ladder), `model.py` (Gate-0 `LogicalJob`/`Attempt`/`JobLedger`, retention state machine, `rebuild_projection`, R-1..R-6), `runner.py` (S0–S9 Gate-0 runner + `BINDINGS`).

**DESIGN_SEMANTICS_WORTH_ADOPTING (12):** `faults.py`, `branch_closure.py`, `decision.py`, `discrimination.py`, `evidence.py`, `experiments.py`, `measure.py`, `metaguard.py`, `protocol.py`, `schema.py`, `verify.py` (negative control only), `workload.py`.

Two notable narrow extractions: `runner.py` yields exactly one load-bearing idea (`IDENTITY_SURFACES` vs `NON_IDENTITY_OBSERVATIONS`); `verify.py` yields exactly one (empty bundle must fail closed). `model.py` yields two (conserved attempt ledger; recovery predicates as a small *named* set).

### `config/gate2/` — **not needed by Root L** (`needed_by_root_l: false`)

F plan line 55: *"There is no config/gate2 file: bounded parameters and resource caps belong in each sealed preregistration, not a second mutable configuration authority."* Confirmed true for `063de407` (no `config/gate2`) and for the current tree.

- `default.json` — Gate-0 blob/SHA bindings, `runtime`, `resource_ceiling`, `experiment_bounds`+`bound_scope`, `policy.permitted_artifact_types`. This is the **old resource-policy binding** plus a **second mutable configuration authority** F rejects. Salvageable semantics (numeric non-placeholder bounds with an explicit scope label; per-artifact-type permission) already live inside F's sealed preregistration.
- `egress-attestation.json` — four zero counters + `scanned_artifact_scope` list, whose `basis` note explains that adding an artifact without extending the list fails M2-7 closed. It is the carrier for the obsolete M2-7/M2-8 criteria and for `scripts/verify-gate2.sh` / `docs/gates/gate2/receipts` paths that do not exist in F. Salvageable semantics: declared-scope == audited-scope **equality**, carried by the sealed preregistration.

## 10. Gaps and blockers (deliverable 7)

Eleven gap rows in `report.json.gap_report`. **Root-L must fill:** G1 (confirmed injection), G2 (fault-coverage register completeness), G3 (identity vs runtime-observation separation), G4 (non-reproduced-crossing label), G5 (observability insufficiency non-eligible), G6 (anti-iterated-repreregistration), G7 (emit all candidates with `adoption=false`), G9 (seal-time vacuous-negative / preselection refusal), and **G11 (path authorization — see below)**. Not required: G8 (forbidden-claim/dependency scans — optional, and narrow the `sqlite` token), G10 (harness-failed row — F already covers it).

### BL-L1 (HIGH, authorization — independently confirmed)

Tasks 6–10 create five new `src/gate2/*.py` files: `faults.py`, `recovery.py`, `decision.py`, `artifacts.py`, `verify.py`. I independently confirmed from the **bootstrap authority record** (`execution/execution-portfolio-20260924-v1/bootstrap:.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`, key `historical_source_presence.post_baseline_authority_sources[2].observed_src_paths_beyond_baseline`) that the authorized post-baseline `src/gate2` set is **exact-path and contains only six entries**:

```
src/gate2/__init__.py  src/gate2/contracts.py  src/gate2/measurement.py
src/gate2/preregistration.py  src/gate2/rootc_observe.py  src/gate2/workload.py
```

`scripts/verify-workspace.sh` enumerates `src/` and classifies anything outside the frozen baseline plus that exact list as `UNAUTHORIZED`, emitting `unauthorized-count` and **exiting 1**. The historical `src/gate2/**` domain string is a **filter over observed paths, not a subtree grant**. Corroborated empirically by sibling `lane-schema-oracle` (BL-1), which also reports the current execution branch is not a registered `root_slot` (`current-write-root=NONE`).

**Routes (root/owner decision, not Root-L's):** *primary, no owner action* — confine new Gate-2 product code to the six admitted modules, adding the fault/recovery/decision/artifact/verifier surfaces as classes/functions **inside** them (the route Root K used); *owner-only* — register the Root-L branch as a `root_slot` with matching `root_branch`, a packet covering `src/gate2/**`, and a positive owner witness. **Do not** gitignore `src/gate2` or edit `scripts/verify-workspace.sh` / the portfolio manifest (outside Root-L authority).

**Good news:** `schemas/gate2/**` and `tests/gate2/**` are **outside** the enumeration boundary, so the T6–T10 schemas and tests can land as planned. Only the five new `.py` files are affected.

### BL-L2 (INFO)

F Tasks 6 and 9 are **net-new**, not reinventions — the historical branch has no confirmed-injection harness and no independent verifier. "Matches the historical design" is not evidence of correctness for T6/T9.

## 11. Provenance

All historical files read via `git show <ref>:<path>` into `/tmp/hist` (48 files); no checkout of `origin/controller/gate2/portfolio-v1` occurred. `063de407` plan/design extracted to `/tmp/f-plan.md` and `/tmp/f-design.md`; Root-G §6 to `/tmp/rootg.md`. `git ls-tree -r --long` used for the historical tree listing. No repository file besides this lane's two artifacts was created or modified.
