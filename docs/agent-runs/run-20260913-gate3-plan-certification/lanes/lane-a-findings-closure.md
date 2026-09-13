# Lane A — certification of findings closure

**Lane id:** `58a23966-cb40-4126-86f8-48e43313c98a`
**Run:** `run-20260913-gate3-plan-certification`
**Frozen SHA:** `7d39003b87b908704b3da5422f01761850c809ac` — CONFIRMED (`git rev-parse HEAD` == frozen; worktree clean except pre-existing untracked `.agents/`)
**Artifact:** `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (6221 lines) — planning doc only, nothing executable in tree
**Read-only:** YES — no file created, modified or deleted; no repository script executed
**Verdict:** **NEEDS_CORRECTION**

The report below is reproduced verbatim as delivered by the lane.

---

LANE: A
FROZEN_SHA_CONFIRMED: 7d39003b87b908704b3da5422f01761850c809ac (git rev-parse HEAD == frozen; worktree clean except pre-existing untracked .agents/)
ARTIFACT: docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md (6221 lines) — planning doc only, nothing executable in tree

ITEMS:
  1. Task 27 fixturegen block / scratch_dir — CLOSED
     evidence: Task 27 impl block (md:3406-3602) parses with ast.parse (top-level funcs include scratch_dir); `def scratch_dir` occurs once in the block at :3427. The only other occurrence (:172) is the §2 interface *signature* line inside the interface-sketch block, not a module body. No duplicate definition.
  2. Task 28 (M2) import surface + M2 exit command — NEW_DEFECT_INTRODUCED
     evidence: :3630 `import unittest, json, pathlib` (no gate3 import at all); :3655 `self.assertIn(f["recipe"], RECIPES, f["id"])` — `RECIPES` is never imported/defined. Independent AST undeclared-name scan over all complete module blocks flags exactly two names: RECIPES (test_catalog) and tmp (Task 32). The gate3.container import is gone (old defect fixed) and the measured-oracle verification now lives in Task 31 (:4112-4131 `test_catalog_oracles_equal_the_measured_container_values`, plus :4145-4150 in test_container_timing). But Appendix D N-2 (:6192) claims Task 28 "imports only gate3.fixturegen" and Appendix C (:6017) claims M2 self-containment — neither is true.
     failing scenario: `PYTHONPATH=src python3 -m unittest tests.gate3.test_catalog -q` → NameError: name 'RECIPES' is not defined in test_every_entry_names_a_recipe_the_generator_declares. Task 29's normative M2 command (:3794-3806) includes tests.gate3.test_catalog, so M2 cannot certify green. (Separately, that same command lists 28 modules and omits tests.gate3.test_fixturegen — Task 27 — see NEW_MATERIAL_FINDINGS.)
  3. Task 32 setUp internal consistency — NOT_CLOSED
     evidence: :4299-4302 `self._scratch = scratch_dir("t32_setup")` / `d = self._scratch.__enter__()` / `generate_fixture("vfr_nonuniform", tmp.name, out_name="vfr.mp4")`. `tmp` is bound nowhere; `d` is bound and unused. Appendix D N-3 (:6193) claims "`tmp.name` → `d`" — the repaired text does not contain that fix.
     failing scenario: setUp raises NameError for all 4 tests in test_m3_discriminating_vfr.py; the mandatory M3 discriminating-VFR evidence cannot be produced.
  4. render_adapter hashlib — CLOSED
     evidence: :4561 `# src/gate3/render_adapter.py`, :4564 `import hashlib`, used at :4595; block parses.
  5. build_receipt verifier scalars — NOT_CLOSED (scalar path closed; defect class survives)
     evidence: signature :4915-4925 accepts only `verifier_attestation` (no verifier_agreement/verifier_independent/verifier_attestation_id/verifier_entry_point_id/named_input_digest); :4929 gates on `is_verifier_produced`; :4945-4949 DERIVES attestation_id/entry_point_id/named_input_digest/agreement/independent; negative test :4837-4839 asserts TypeError and m3_blocked_by=NO_VERIFIER_ATTESTATION.
     I executed the plan's own evidence.py (:2167-2232) and receipt.py (:4889-4971) in memory: `build_receipt(**BASE, verifier_agreement=..., verifier_independent=...)` → TypeError (confirmed). BUT a hand-written full-shape literal (Task 37's own VERIFIER_ATT at :4787-4804) yields `m3_would_be_claimable=True, m3_blocked_by=None` — i.e. a claim is still manufacturable from literals, and Task 37's positive test (:4851-4852) asserts exactly that. Additionally a record missing A.10-required `subject_assertion_refs`, `observed_result` or `NOT_OBSERVED` still passes `is_verifier_produced` and is claimable (VERIFIER_PROVENANCE_FIELDS at :2170-2180 omits them).
     failing scenario: `build_receipt(**BASE, verifier_attestation={...9 provenance keys + observations, agreement:"AGREE", independent_of_producer:True})` with no verifier ever run → m3_would_be_claimable True.
  6. A.10 observed_result / constructor completeness — CLOSED
     evidence: constructor `build_verifier_attestation_from_re_derivation` :3925-3967 emits `observed_result` (:3944). Executed against A.10 (:5678-5703): emitted keys = all 13 A.10 `required` keys; zero required keys unemitted; zero emitted keys outside A.10 `properties`.
  7. A.3 frame_ordinal_basis nullability — CLOSED
     evidence: :5507 `"frame_ordinal_basis": {"type":["object","null"], ...}`; refine() emits None for source_pts and an object for source_frame (:2043-2046). Executed refine() for both domains and validated against A.3 with a mini JSON-Schema validator: 0 violations for source_pts and source_frame.
  8. Synthetic-media writes under GATE3_ARTIFACT_ROOT (Tasks 27-37) — NOT_CLOSED
     evidence: routed via scratch_dir in Task 27 (:3333,3342,3350,3361,3368,3382,3391), 30 (:3834,3840,3846,3975,3986,3997), 31 (:4059-4150 all `_write(d,...)`/scratch_dir), 33 (:4385,4395), 34 (:4448,4456), 36 (:4669), 37 test (:4825) and script (:5035). Task 27's M-4 defect is closed. Task 32 is the exception: :4299 enters scratch_dir but :4302 writes to `tmp.name` (undefined) — the write does not land under the declared root.
     failing scenario: under Task 38's lease (GATE3_ARTIFACT_ROOT set) Task 32 produces no bytes there at all; the cumulative-disk observation is still partial, and the test errors before any measurement.
  9. A.1 vs CANONICAL_CONTRACTS §4 — CLOSED
     evidence: I read §4 (docs/architecture/CANONICAL_CONTRACTS.md:88-113). All 14 §4 elements (interval_id, source_revision_id, stream_index, time_domain, origin_description, start, end, endpoint_semantics, time_base_or_rate, mapping_artifact_ref, precision, evidence_assertion_refs, producer_attempt_id, refinement_eligibility) appear in A.1's required ∪ properties (:5422-5455). Conditionality matches §4 through the allOf at :5456-5462 (source_pts/source_frame → time_base_or_rate; proxy_time/timeline_time/rendered_output → mapping_artifact_ref); neither conditional field is required unconditionally, and no field §4 makes unconditional is optional-only. No §4 element absent.
  10. Appendix C producer→consumer lists — NOT_CLOSED
     exact recomputed referencing tasks (verified by grep + AST):
       classify_vfr = 6(def), 9, 32, 37-script  | App C (:6015) says 9, 32, 37-script → correct
       refine = 17(def), 30, 36, 37-script | App C says 22, 23, 30, 36, 37-script → FALSE POSITIVES: Tasks 22 and 23 contain no `refine` reference at all (only pinned_refinements / source_interval_ref)
       parse_iso_bmff_timing = 30(lazy, R-15), 31(def), 32, 33, 34, 36, 37-script | App C matches (Tasks 27/28 mention the name only in prose/docstring)
       scratch_dir = 27(def), 30, 31, 32, 33, 34, 36, 37 | App C "30–34, 36, 37" correct
       generate_fixture = 27(def), 30, 31, 32, 33, 34, 36, 37 | App C correct
       build_receipt = 37 test module (import :4782, calls :4810-4873) AND 37 script (import :5013, call :5047) | App C says "37-script only" → understates: the test module also imports and calls it
       is_verifier_produced = 18(def), 19, 24, 36, 37 | App C correct
       run_verification = 30(def :3947, tests :3981/:3989/:3998), 36 (:4661/:4692), 37-script (:5016/:5043) | App C OMITS it entirely (Tasks 18/24 mention it only inside entry-point-id string literals)
       tail_end = 7(def :901), 31 (:4050 import, :4121 call) | App C OMITS it entirely
  13. Test-count claims — one mismatch
     Task 28 :3708 claims `OK` (3 tests); the module :3634-3660 defines 4 `def test_` methods → claim is understated (claimed 3 < written 4). Appendix D counts row (:6210) claims "all per-task counts re-scanned so that claimed ≥ written holds for all 38 tasks" — false at Task 28. All other tasks match exactly, including Task 26's prose claim of 16 = the 16 `def test_` in Appendix A.13 (:5841-5950) — that prose claim is HONEST, and Task 30's prose "OK (7 tests: the three ... plus the four ...)" = 3 + 4 ✓.

CONTRADICTIONS:
  - §3's dependency diagram (:225-246) still uses the obsolete T1–T39 numbering: "T39 receipt" (:246), "T38 verifier", "T31 generator", "T30 lease/ceilings", "T15 schemas", "T24 editorial", "T29 attestation". Appendix B (:5961) states "Task count: exactly 38 ... There is no Task 39" and declares "The dependency diagram in §3 and this appendix are the single authoritative map; where §3's inline text disagreed with the headings it was corrected to the headings" — §3 was not corrected.
  - Appendix D N-3 (:6193) claims `tmp.name` → `d`; the text still reads `tmp.name` (:4302).
  - Appendix D N-2 (:6192) and Appendix C (:6017) claim Task 28 is M2-self-contained importing only gate3.fixturegen; it imports no gate3 module and references an unbound RECIPES (:3630, :3655).
  - Appendix D N-4/F18 and Appendix C M-6 claim "Tasks 28, 30–34, 36, 37 use scratch_dir instead of private temp dirs"; Task 32 (:4302) does not.
  - §6.2 M11 (:5355) simultaneously calls Task 38 a "real production deliverable (`scripts/run-gate3-suite.sh`)" and says "Task 38 remain[s] guard/budget task whose deliverable is a test module". Appendix D S-1 (:6201) says M11 "now distinguishes the two real deliverables (Tasks 31, 38) from the guard/budget tasks" — the cell still contains both claims.
  - Appendix C shared-files row (:6014) claims `src/gate3/temporal.py` is "appended by Tasks 5–7 and 9" — omits Task 8 (Files line :945 modifies temporal.py), and claims "Task 9 modifies `pts.py` (monotonic validation) — same-file pair (3, 9)" although Task 9's Files line (:1027) and commit (:1120) touch only temporal.py + its test; the monotonic validation lives in Task 3's pts.py (:497-499).
  - §6.2 M3 (:5347) still lists `contract_guard.py` among files "added", while Appendix D S-1/S-5 (:6201, :6205) claim it was removed from §1 and M11 as never created (§1 :60-88 has no contract_guard.py).
  - Task 18's comment (:2096-2099) calls its VERIFIER_ATT literal "The COMPLETE verifier-computed provenance shape (G3-DESIGN-v1 section 11 / Appendix A.10)"; the literal (:2100-2111) lacks A.10-required `subject_assertion_refs`, `observed_result` and `NOT_OBSERVED` (same for Task 24 :2894-2905 and Task 37 :4787-4804).
  - Task 32 Step 2 (:4343-4346) ends with a garbled remediation remnant: "...do not manufacture a failing production assertion. until the fixture's PTS shape is wired as above".
  - No "No production change/code" step contradicts its Files line (verified for Tasks 29 :3773, 32 :4350, 33 :4414, 34 :4477, 36 :4755 — all test-module-only Files lines).

STALE_REFERENCES:
  - §1 "Other new files" (:98-101) lists only scripts/verify-gate3.py and docs/gate3/implementation-receipt.md; it omits `scripts/make-gate3-receipt.py` (Task 37 Files :4774) and `scripts/run-gate3-suite.sh` (Task 38 Files :5101).
  - §6.2 M3 (:5347) names `contract_guard.py` (never created anywhere in the plan).
  - Task 37 prose (:4974-4975) tells the implementer that `test_m3_claimable_only_with_verifier_linked_evidence` and `test_fabricated_attestation_dict_cannot_make_m3_claimable` "already cover the negative matrix in-module"; neither method exists — the real names are `test_a_fabricated_or_partial_attestation_cannot_make_m3_claimable` (:4841) and `test_m3_claimable_only_from_a_verifier_produced_attestation` (:4851).
  - Appendix B (:5971) locates "the explicit per-module command in §3"; it actually lives in Task 29's section (:3794-3806), not §3.
  - §5 item 3 (:5282-5285) says PtsTable "(T3) used in T4, T6–T9, T17, T32"; it is also used in Tasks 10, 30, 31, 36, 37.
  - §3's diagram nodes (see CONTRADICTIONS) reference task numbers that do not exist as headings.
  - NOT stale (verified): all `from gate3.* import ...` targets resolve to a same-or-earlier task except the single documented lazy R-15 case (Task 30 → gate3.container, Task 31) — checked exhaustively; `covering_tick` (Task 3 :516), HOP_TIMELINE_TO_RENDERED/validate_hop/MappingArtifact (Task 12), TimelineDomain/TimelineInterval (11), directory_mib/Lease (25), ModelToolPrincipalError (20), bare_pass_is_insufficient (24), build_presentation_manifest (21) all exist. Task 29's two asserted blob hashes are REAL: `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` = c0b665d70b311dd98b7ff9f4f564b2d5750ed17b and `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md` = 351a03d896d1b0171b6c66b3e6713d4791e62de3, and both paths exist.

TEST_COUNT_MISMATCHES:
  - Task 28: claims `OK` (3 tests) at :3708; writes 4 `def test_` methods (:3634-3660) — understated; contradicts Appendix D counts row :6210.
  - (No task overstates its count. Task 26's prose "16" = 16 written in A.13 — honest. Task 30's prose claim 3+4 = 7 written.)

JSON_BLOCKS: 13/13 valid
PYTHON_BLOCKS: 72/75 parsed
  failures, all classified intentional-excerpt (none is a module implementation body):
   - :106-217 (§2 "Interface contracts" sketch; `def __add__/__sub__/...` pseudo-signatures) — interface sketch
   - :814-826 (preceded by "The Task 6 test gains the deviation case ..."; two indented `def test_` fragment) — relevant-cases fragment; its 2 tests + Task 6's 5 = the claimed 7
   - :3973-3999 (explicitly labelled `# tests/gate3/test_verify.py  (relevant cases)`) — relevant-cases fragment
  (4 other fenced blocks are unlabelled shell/ASCII: :43, :225-246, :3794-3805, :5259.)

NEW_BLOCKING_FINDINGS:
  1. Task 28 `test_catalog.py:3655` uses unbound `RECIPES` → NameError; Task 29's normative M2 exit command (:3794-3806) includes this module, so M2 cannot certify. Fix requires importing RECIPES from gate3.fixturegen (Task 27, an earlier task).
  2. Task 32 `test_m3_discriminating_vfr.py:4302` uses unbound `tmp` in setUp → NameError for all 4 tests; the mandatory M3 discriminating-VFR evidence cannot be produced. Appendix D N-3 claims this was fixed.

NEW_MATERIAL_FINDINGS:
  1. `is_verifier_produced` (:2167-2198) is a shape-only gate: a fabricated full-record literal makes `m3_would_be_claimable` True (verified by in-memory execution), and records missing A.10-required `subject_assertion_refs`/`observed_result`/`NOT_OBSERVED` are accepted. Residual of the F16/M-1 defect class.
  2. The normative M2 exit command (:3794-3806) lists 28 modules and omits `tests.gate3.test_fixturegen` (Task 27), although Appendix B requires all of Tasks 1–29 green.
  3. §3's dependency diagram (:225-246) contradicts Appendix B's "exactly 38 tasks / no Task 39" and its claim that §3 was corrected to the headings.
  4. §1's "Other new files" omits the two scripts created by Tasks 37 and 38.
  5. §6.2 M3 (:5347) still names `contract_guard.py`; §6.2 M11 (:5355) contradicts itself about Task 38.
  6. Appendix C's recomputed rows remain wrong: refine → 22, 23 (no reference); build_receipt "37-script only" (test module also uses it); run_verification and tail_end omitted entirely; shared-files row omits Task 8 and asserts a phantom pts.py pair (3, 9).
  7. Task 37 prose (:4974-4975) cites two non-existent test method names.
  8. Task 18/24/37 verifier-attestation literals are described as A.10-complete but lack 3 A.10-required keys.
  9. Task 32 Step 2 contains a truncated editing remnant (:4346).

NOT_OBSERVED:
  - No task's tests were executed against a real tree: no implementation exists at this revision, per the lane brief. All runtime claims above come from extracting the plan's own fenced code and executing it in memory (evidence.py + receipt.py; refinement.py against stubbed pts/temporal; verify.py against a stubbed container parser) — not from the repository.
  - Per-task test counts were established textually/AST-wise; `unittest` was never run.
  - I did not re-derive §3's diagram chronology beyond its textual inconsistency with the headings and Appendix B.

LANE_VERDICT: NEEDS_CORRECTION
  Group 1: item 1 CLOSED, item 4 CLOSED; items 2 and 3 are not fixed (2 introduced a new unbound name; 3's claimed fix is absent).
  Group 2: items 6, 7, 9 CLOSED; items 5, 8, 10 NOT_CLOSED.
  Two blocking NameErrors would stop execution at M2 (Task 28) and M3 (Task 32).

---

## Controller note

Lane A's item 13 says "Task 30's prose 'OK (7 tests...)' = 3 + 4 ✓". The controller re-derived this and
**disagrees**: the Task 30 section contains 7 `def test_` lines but only **6 distinct names** — the name
`test_verifier_reports_not_observed_rather_than_guessing` is defined twice, and in Python the second
definition overwrites the first, so only 6 tests run. **Lane B is correct here**; recorded as MAT-16. Lane
A's other findings were independently confirmed.
