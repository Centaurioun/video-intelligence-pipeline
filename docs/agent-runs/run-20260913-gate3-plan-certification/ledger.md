# Gate-3 plan certification — ledger

**Run id:** `run-20260913-gate3-plan-certification`
**Gate:** GATE 3 — EDITING / QC
**Subject:** the implementation plan `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`
**Frozen certification SHA:** `7d39003b87b908704b3da5422f01761850c809ac`
**Plan blob at frozen SHA:** `c2f9d937a2cdbd7375871f02c88b3cb3c8e52608`
**Status:** CLOSED — **`G3_PLAN_NEEDS_WORK`**
**Gate-3 maturity token:** `M1_CONTRACTED` (unchanged; no promotion claimed or performed)

This is a NEW run. The historical architecture run
(`docs/agent-runs/run-20260913-gate3-wp1-architecture/`) is **not** repurposed, appended to, or rewritten.
**No implementation run ledger was created, because the FAIL branch was taken.**

---

## 1. Authority inputs (exact SHAs, never conflated)

| Input | Value |
| --- | --- |
| Approved architecture baseline | `36f5002028bd06481c184e64cbf318ceaa9bbfbc` |
| Approved design `G3-DESIGN-v1` (blob) | `0e2a5a2b9669cd362360de7b936a458e214838fe` |
| Approved design (approval commit) | `0f3c2fcf4211fa7ea337a910725edf72af800425` |
| Canonical `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| Canonical contract (IMMUTABLE) | blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Historical architecture proposal (untouched) | blob `351a03d896d1b0171b6c66b3e6713d4791e62de3` |
| **`G3_PLAN_EXECUTION_SHA`** | **NOT BOUND** (FAIL branch) |
| Controller branch | `controller/gate3/portfolio-v1` |

Preserved planning SHAs: `HANDOFF_HEAD_SHA` = `e1b65612823bea30539c7c47b6e6d37cdebf4c6a`;
`ORIGINAL_PLAN_SHA` = `d621100e527bec929c5afe4af16076a71097e370`;
`PLAN_REMEDIATION_SHA` = `477db2f48e264a4d606ed2489fe80dcaa1682060`.

---

## 2. Certification wave

Three independent, fresh-context, strictly read-only lanes were dispatched against the **same** frozen SHA
with disjoint scopes, per `AGENTS.md` item 40. All three were instructed to edit nothing and to report
`NOT_OBSERVED` rather than guess.

| Lane | Agent id | Scope | Read-only | Frozen SHA confirmed | Verdict |
| --- | --- | --- | --- | --- | --- |
| A | `58a23966-cb40-4126-86f8-48e43313c98a` | Closure of the previously enumerated blocking/material findings | YES — no file created/modified/deleted; no repository script executed | YES | **NEEDS_CORRECTION** |
| B | `040c1f9a-5d93-4e00-bd27-8a5e3181eeba` | Executability, ordering, RED/GREEN reachability, milestone gates, ceilings, files map, schema↔task agreement | YES — no file created/modified/deleted | YES | **NEEDS_CORRECTION** |
| C | `cf324847-5b45-4453-832d-6163ad35a6bb` | Contract fidelity, vocabulary discipline, T1/T7 semantics, scope/prohibitions, maturity/non-claims, immutability, ceilings | YES — no files written; HEAD unchanged | YES | **NEEDS_CORRECTION** |

**Model/reasoning policy (`AGENTS.md` item 21).** This harness exposes no per-spawn model selector on the
subagent surface, and no repository-local default or inheritance metadata was discoverable for it.
Effective child model/reasoning was therefore **NOT VERIFIED** for any lane. This is recorded as a policy
limitation, **not** as compliance. Mitigation actually applied: three lanes with disjoint mandates, plus
controller re-derivation of every load-bearing finding, so no single lane's judgement is trusted alone.

**No lane stalled.** Unlike the earlier session pattern, all three returned substantive terminal results.

**Verbatim lane memos** (repository protocol, `AGENTS.md` item 24) — each lane's report is persisted
unabridged, so every residual finding in §3 can be traced to its primary source:

- `lanes/lane-a-findings-closure.md` — lane A, `58a23966-cb40-4126-86f8-48e43313c98a`
- `lanes/lane-b-executability-ordering.md` — lane B, `040c1f9a-5d93-4e00-bd27-8a5e3181eeba`
- `lanes/lane-c-contract-fidelity.md` — lane C, `cf324847-5b45-4453-832d-6163ad35a6bb`

---

## 3. Controller adjudication of the union

Every proposed BLOCKING or MATERIAL finding was independently re-verified by the controller against
`7d39003` before classification. No finding was accepted on a lane's word alone.

### 3.1 VERIFIED BLOCKING (7)

| # | Finding | Lanes | Controller verification | Affected | Why it blocks execution | Smallest likely future repair surface |
| --- | --- | --- | --- | --- | --- | --- |
| **BLK-1** | Task 28's `tests/gate3/test_catalog.py` calls `RECIPES` but imports nothing from `gate3` | A, B, C | CONFIRMED. Module imports are `unittest, json, pathlib` only; `RECIPES` is used by `test_every_entry_names_a_recipe_the_generator_declares`. `NameError`; the claimed `OK (3 tests)` is unreachable. Also understated: the module defines **4** tests, not 3 | Task 28 (M2); Task 29's M2 exit list includes it | **M2 can never certify.** Appendix D N-2 and Appendix C both claim the fix is present; it is not | One import line: `from gate3.fixturegen import RECIPES` (a backward reference to Task 27 — M2-safe) |
| **BLK-2** | Task 32's `setUp` calls `generate_fixture("vfr_nonuniform", tmp.name, …)` while the bound name is `d` | A, B, C | CONFIRMED. Line 4302 is the only `tmp.name` occurrence; Step 1 binds `d`. `NameError` in `setUp` → all 4 tests ERROR | Task 32 (M3) | Task 32 Step 4 unreachable; the mandatory M3 discriminating-VFR evidence cannot be produced. Appendix D N-3 claims "**FIXED** — `tmp.name` → `d`"; **the frozen text still contains `tmp.name`** | One token: `tmp.name` → `d` |
| **BLK-3** | Task 31's `parse_iso_bmff_timing` reads the `elst` **segment_duration**, not `media_time` | B | CONFIRMED byte-exactly. The writer emits `_full` header, `entry_count`, then `>IiHH` = `segment_duration(0), media_time(125), rate(1,0)`, so `elst[0]+8` is `segment_duration` and `media_time` is at `elst[0]+12`. Controller reconstruction: offset `+8` → `0`; offset `+12` → `125` | Task 31 (M3); Task 34 depends on it | Task 31 Step 4 fails 2 of 9 tests; under R-15 this halts execution at Task 31 | One offset: `elst[0] + 8` → `elst[0] + 12` |
| **BLK-4** | Task 7's first test passes a positional argument to a keyword-only signature | C | CONFIRMED. `def tail_end(table, *, container_facts=None, …)`; the test calls `tail_end(self.t, Rational(1, 25))` → `TypeError: tail_end() takes 1 positional argument but 2 were given`; Step 4 claims `OK (4 tests)` | Task 7 (M2) | Task 7 Step 4 unreachable; Task 7 is M2, so M2 cannot certify | One call: pass the rate as a keyword, or drop the argument if covered by Task 6 |
| **BLK-5** | Task 29's normative M2 exit command omits `tests.gate3.test_fixturegen` | A, B | CONFIRMED by direct parse: the list names **28** modules; Tasks 1–29 create **29**; the missing one is `test_fixturegen` (Task 27) | Task 29 (M2 exit gate) | The declared M2 exit criterion is unsatisfiable as written — a created module is silently excluded from the gate | One line in the M2 exit command |
| **BLK-6** | A.1 ↔ Task 15 contradiction: A.1 conditionally requires `time_base_or_rate` for `source_pts`, but Task 15's admitted `source_pts` record never carries it; and the record carries `method`, which A.1 does not admit under `additionalProperties: false` | B | CONFIRMED. `time_base_or_rate`/`mapping_artifact_ref` occur **0** times in Task 15's `BASE`; `"method"` is **not** an A.1 property; the ADMITTED test uses `source_pts` | Task 15 (M2), Appendix A.1, A.13 | The plan's own ADMITTED test record cannot validate against the normative schema it cites; schema and runtime disagree in both directions | Either admit `method` and require the conditional fields in A.1, or narrow A.1's conditional and stop emitting `method`. This is a **design decision**, not a typo |
| **BLK-7** | Task 23's placement record is not A.7-admissible: A.7 requires `timeline_domain`, the runtime field is `domain` | B | CONFIRMED. A.7 declares `"timeline_domain"`; Task 23 constructs `domain=DOMAIN` and the dataclass field is `domain: TimelineDomain`; no serializer renames it | Task 23 (M2), Appendix A.7 | Normative schema and runtime type disagree; an implementer cannot satisfy both | One rename applied consistently — but which name wins touches the normative schema, so it needs an explicit decision |

### 3.2 VERIFIED MATERIAL (20)

| # | Finding | Lanes | Controller verification |
| --- | --- | --- | --- |
| **MAT-1** | `tail_end` ignores `duration_consistency`, so a **MISMATCH** `duration_ts` still yields a binding-eligible measured tail boundary, although Task 31's own text says such facts are "not usable as T1 container facts" | B, C | CONFIRMED: `duration_consistency` occurs 0 times inside `tail_end`; the MISMATCH fixture (7 samples, last PTS 75, declared duration 999) yields `DERIVED_NOT_OBSERVED`, binding-eligible, `end_ticks = 999` |
| **MAT-2** | The T1 tail path is orphaned: `refine()` never calls `tail_end` and never emits `end_is_stream_tail`; because both endpoints must be PTS members a tail end can never be refined, so no persisted C2 record can carry the T1 tail marker. Appendix D's "`end_is_stream_tail` wiring" claim describes one standalone test, not wiring | B, C | CONFIRMED: `refine()` emits no `end_is_stream_tail` and makes no tail call |
| **MAT-3** | The T7 deviation is never persisted on any normative record; A.3 has no VFR field and the sole production call site discards it | C | CONFIRMED: `_vfr, _period, vfr_basis, _deviation = classify_vfr(...)` in `scripts/make-gate3-receipt.py` discards it; A.3 has no vfr/basis/deviation property |
| **MAT-4** | A verifier PASS is not **subject-bound**: `subject_assertion_refs` is written once and read nowhere, so an attestation about one refinement can establish a pass for an unrelated record | C | CONFIRMED: the identifier appears only at its construction site and in the A.10/A.13 declarations; no consumer reads it. Lane C demonstrated the bypass by re-implementing `may_consume_for_pass` exactly. **Not covered** by the disclosed §11 structural-independence limit |
| **MAT-5** | `is_verifier_produced` is shape-only and weaker than A.10: it checks only the 9 provenance fields, so a fabricated full-shape literal yields `m3_would_be_claimable=True`, and records missing A.10-required `subject_assertion_refs`, `observed_result` and `NOT_OBSERVED` are still accepted | A, B | CONFIRMED. Lane A executed the plan's own `evidence.py`/`receipt.py` in memory: the scalar hole is closed (`TypeError`), but a hand-written full-shape literal still makes an M3 claim, and Task 37's own positive test asserts exactly that |
| **MAT-6** | Canonical class/producer vocabularies are not enforced in runtime ingress/`refine`, although the schemas are exact | C | CONFIRMED by reading the predicates: `evidence_class` is only compared to `"NOT_OBSERVED"`; `producer_kind` is truthiness-checked; `refine()` validates neither `time_domain` nor `precision`. Nothing validates runtime output against A.1–A.12 |
| **MAT-7** | `concurrency == 1` is a constant echoed into lease evidence, not a measurement, and the authoritative runner acquires no lease; the "COMPLETE serial suite" ceilings are measured only over the non-excluded subset | B | CONFIRMED: `evidence()` emits `MAX_CONCURRENCY`; `scripts/run-gate3-suite.sh` acquires no lease and performs no measurement |
| **MAT-8** | `scripts/run-gate3-suite.sh` excludes `test_lease` without ever running it (step A lives only inside `test_suite_budget`), so the receipt's recorded suite command omits `test_lease` entirely | B | CONFIRMED |
| **MAT-9** | A.12 `run_manifest` has **no producer**: no task creates or emits a `run_manifest` runtime record | B | CONFIRMED: the identifier appears only in the file map, the schema section and the schema tests |
| **MAT-10** | A.8 `producer_attempt_id` is optional at runtime while A.8 requires a minLength-1 string, and the plan's own `m1`–`m4` instances omit it | B | CONFIRMED |
| **MAT-11** | A.3 admits only `source_pts`/`source_frame`, but Task 17's tests emit `proxy_time`/`rendered-output` refinements | B | CONFIRMED |
| **MAT-12** | `plan.py` nests `plan_scope` validation (and every per-decision check) inside the `pinned_refinements` loop, so an empty `pinned_refinements` skips plan-scope validation entirely | C | CONFIRMED: the `plan_scope` guard sits inside `for ref_id, interval in self.pinned_refinements.items():` |
| **MAT-13** | The T9 discontinuity detector treats only non-conforming deltas **larger** than `p` as gaps, so a shorter non-conforming delta (dropped/retimed frame) is not a detected discontinuity and `refine()` may span it | C | CONFIRMED by reading the predicate. The spec freezes no detector, so this is a fidelity risk rather than a direct contradiction |
| **MAT-14** | A.2 admits only a `PENDING` pre-revision record; `resolve_prerevision`'s output (`revision_resolution="RESOLVED"`, interval-bearing) is not admitted by A.2 and no schema covers it | B | CONFIRMED |
| **MAT-15** | Several Step-2 REDs are unreachable as stated (Tasks 29, 32, 33, 34, 36, 38), including `FileNotFoundError` claims for files the same task's Step 1 just wrote | B | CONFIRMED |
| **MAT-16** | Task 30's Step-4 count (7) exceeds its **runnable** test count (6): the "relevant cases" block re-uses an existing method name, and a duplicate class attribute overwrites | B (A initially dissented) | CONFIRMED — see §3.4 |
| **MAT-17** | §1's file map omits `scripts/make-gate3-receipt.py`, `scripts/run-gate3-suite.sh`, `docs/gate3/evidence/`, and its "one test per source module" rule does not describe the actual test module set | A, B | CONFIRMED |
| **MAT-18** | Appendix C's shared-files row omits Task 8's `temporal.py` append and asserts a phantom `pts.py` pair (3, 9), although Task 9's `Files:` line touches only `temporal.py` | A, B | CONFIRMED: Task 8's `Files:` line modifies `temporal.py`; Task 9's does the same and never touches `pts.py` |
| **MAT-19** | Appendix C's recomputed producer→consumer lists are still wrong: `refine` → 22, 23 is a **false positive** (neither task references `refine`); `build_receipt` "37-script only" **understates** (the Task 37 test module also imports and calls it); `run_verification` and `tail_end` are **omitted entirely** | A | CONFIRMED by AST/grep |
| **MAT-20** | §3's dependency diagram still uses the obsolete `T1`–`T39` numbering (including `T39`), contradicting Appendix B's "exactly 38 tasks … There is no Task 39" and its claim that §3 was corrected to the headings | A | CONFIRMED: the diagram contains `T30`–`T39` node labels |
| **MAT-21** | §6.2 M3 still names `contract_guard.py` among files "added"; Appendix D S-5 claims it was removed, but only §1 was corrected | A | CONFIRMED: `contract_guard` survives at the M3 row |
| **MAT-22** | §6.2 M11 contradicts itself about Task 38 in a single cell (both "real production deliverable" and "guard/budget task whose deliverable is a test module"), while Appendix D S-1 claims M11 was corrected | A | CONFIRMED |
| **MAT-23** | Task 18/24/37 verifier-attestation literals are described as "the COMPLETE verifier-computed provenance shape … Appendix A.10" but lack three A.10-required keys (`subject_assertion_refs`, `observed_result`, `NOT_OBSERVED`) | A | CONFIRMED |
| **MAT-24** | Task 37's prose cites two test method names that do not exist (`test_m3_claimable_only_with_verifier_linked_evidence`, `test_fabricated_attestation_dict_cannot_make_m3_claimable`); the real names come from the M-1 rewrite | A | CONFIRMED — **regression introduced by the Generation-3 remediation** |
| **MAT-25** | Task 32's Step 2 ends with a truncated editing remnant ("…do not manufacture a failing production assertion. until the fixture's PTS shape is wired as above") | A | CONFIRMED — **regression introduced by the Generation-3 remediation** |
| **MAT-26** | Appendix B locates "the explicit per-module command in §3"; it actually lives in Task 29's section. §5 item 3's `PtsTable` consumer list is also incomplete | A | CONFIRMED |

### 3.3 NON-BLOCKING (recorded; no repair required for the verdict)

- Unnamespaced `status: "NOT_OBSERVED"` outside a canonical namespace in `render_adapter.py` and `verify.py`.
- A.13 files `refinement_eligibility` values under "Canonical vocabularies from the IMMUTABLE contract"
  although `CANONICAL_CONTRACTS.md` names the field without freezing values.
- `placement.py` validates `playback_speed` but not `transition`, while A.7 pins `const HARD_CUT`.
- The Tech Stack/§0.1 claim `ffmpeg`/`ffprobe` are used behind the synthetic adapter, but no task invokes
  either.
- No task validates any runtime record against any of the twelve schemas.
- The N10 `media/` hygiene guard now sits in Task 29's module.

### 3.4 Disagreements between certifiers (preserved, not smoothed over)

1. **Task 30 test count.** Lane A reported the count as correct (3 + 4 = 7); Lane B reported a duplicate
   method name. Controller re-derivation: the Task 30 section contains **7 `def test_` lines** but only
   **6 distinct names** — `test_verifier_reports_not_observed_rather_than_guessing` is defined twice, and the
   second definition overwrites the first. **Lane B is correct; 6 tests run.** Recorded as MAT-16.
2. **A.1 completeness.** Lane B flagged an A.1↔Task 15 contradiction; Lane A checked A.1 against
   `CANONICAL_CONTRACTS.md` §4 and found all 14 envelope elements present. These are **different questions
   and both findings stand**: A.1 is §4-complete (Lane A), and simultaneously inconsistent with the runtime
   record Task 15 admits (Lane B, BLK-6).
3. **Task 28 defect class.** Lane A called it `NEW_DEFECT_INTRODUCED`; Lanes B and C called it a
   `GREEN_REACHABILITY`/`NEW_BLOCKING` defect. Controller adjudication: the earlier `gate3.container`
   forward reference **was** removed (N-2's core is fixed), but the replacement test introduced an unbound
   `RECIPES`. The precise characterisation is: **partially fixed, with a new blocking defect introduced.**
   Recorded as BLK-1.

### 3.5 FALSE POSITIVE / NOT SUPPORTED

**None.** No finding proposed by any lane was rejected. Two lane-B claims that initially looked like
over-reach were checked and **upheld**: the `elst` offset defect (confirmed byte-exactly) and the missing
`test_fixturegen` module (confirmed by parsing the M2 list).

---

## 4. Aggregate verdict

The union contains **7 VERIFIED BLOCKING** and **26 VERIFIED MATERIAL** defects at the frozen SHA.

Two blocking defects (BLK-1, BLK-2) are present in the plan's own text **and** are falsely recorded as fixed
in Appendix D's Generation-3 table. Two material findings (MAT-24, MAT-25) are regressions introduced by the
Generation-3 remediation itself.

**PLAN_VERDICT = `G3_PLAN_NEEDS_WORK`**

Per the owner's directive: SDD was **not** started, `G3_PLAN_EXECUTION_SHA` was **not** bound, **no** third
remediation generation was performed, **no** finding was waived, and **no** further certification wave was
launched. The repository convergence limit is reached.

### What the certification did confirm as healthy

All three lanes independently confirmed: the twelve schema bodies are **exact** (no canonical vocabulary
extended, `NOT_OBSERVED` never used as a class or as `edit_qc_status`); scope and prohibitions are
**respected** (no path outside `src/gate3/`, `tests/gate3/`, `schemas/gate3/`, `scripts/`, `docs/gate3/`; no
Gate-0/1/2 path touched; no network/provider/model call; no production renderer or production OTIO); the
ceiling constants are exact (`300` / `256` / `1`); immutability evidence is exact (both asserted blobs
verified); maturity is honestly held at `M1_CONTRACTED` with Gate-0's suite recorded `NOT_OBSERVED`; the T7
measured-span-primary ordering is correctly implemented; and the A.1 envelope is complete against
`CANONICAL_CONTRACTS.md` §4. The defects are **executability, wiring and schema↔runtime-agreement** defects
inside an otherwise compliant envelope.

---

## 5. Integrity disclosure — the false "FIXED" claims

Appendix D's Generation-3 table asserts that N-2, N-3 and N-4/F18 were fixed. **N-2 is partial and N-3 is
absent from the text.** The root cause is disclosed in full:

A single remediation script performed two exact-string replacements, printed `ok` for each, then hit a
failed assertion on a third replacement and called `sys.exit(1)` **before** its final `P.write_text(src)`.
Both already-"applied" edits were therefore silently discarded, while the operator had already observed
`ok` output and subsequently wrote a commit message and an Appendix D table asserting both fixes as applied.
A second script then ran against the unmodified file and applied its own unrelated edits successfully,
which masked the earlier loss.

The class of failure is: **acting on a success signal that the persistence step had not yet reached**, then
recording the claim in a durable artifact.

Two lessons recorded for the future implementation run:

1. A remediation script must write only after **all** assertions pass, or must write **incrementally per
   edit** — never batch a whole-file write behind later assertions.
2. A claim of "fixed" must be verified by **re-reading the frozen artifact**, never inferred from tool
   output. Every Appendix D "FIXED" cell should carry the observing command.

---

## 6. Carried-forward clarifications (recorded, NOT applied to the frozen plan)

These two gaps were identified after the freeze. Per the owner's directive the certified plan was **not**
modified for them, because that would create a SHA the three lanes did not review. They are recorded here
for the run that eventually repairs the residuals above.

**CLARIFICATION C-1.** All plan commands execute from the repository root unless an individual task
explicitly says otherwise. (The plan states this only at the end of Task 38, not in §0.1.)

**CLARIFICATION C-2.** The Goal sentence "reaches `M2_SCAFFOLDED` and then `M3_SYNTHETIC_READY`" means
"implements and gathers evidence sufficient to form an M2/M3 **certified candidate**." It does **not** itself
change the authoritative Gate-3 maturity token. Gate-3 remains **`M1_CONTRACTED`** until explicit human owner
promotion.

---

## 7. NOT_OBSERVED

- **No task or test was executed against a real tree.** No Gate-3 implementation exists at the frozen
  revision (`src/gate3/`, `tests/gate3/`, `schemas/gate3/` are all absent). Lane A additionally executed the
  plan's own extracted `evidence.py`/`receipt.py` **in memory** and validated A.3/A.10 with a mini
  validator — those results are in-memory re-implementations, not repository runs.
- **Effective child model/reasoning identity was not verifiable** for any lane (§2).
- **Runtime-vs-schema conformance is untestable** at this revision, because no task validates runtime output
  against the schemas.
- The plan's cited Generation-3 review outcome cannot be re-observed from the repository (no reviewer
  transcript is persisted) and targeted plan blob `ac3980b0` / revision `2f2200a8`, not the frozen blob.
- The approved design specification's internal requirements were assessed as cited by the plan, not
  exhaustively re-derived.

## 8. Non-claims

This record does **not** claim the plan is unusable, and does **not** claim any authority or envelope
violation. It records that the plan is **not yet executable**, that two defects it declares fixed are not
fixed, and that the convergence limit for autogenous remediation has been reached. Gate-3 maturity remains
`M1_CONTRACTED`; nothing here is a promotion, and nothing here is a rejection of the approved design.

## 9. Cross-reference

- Historical architecture run (not repurposed):
  `docs/agent-runs/run-20260913-gate3-wp1-architecture/ledger.md`
- Implementation run ledger: **not created** (FAIL branch).
