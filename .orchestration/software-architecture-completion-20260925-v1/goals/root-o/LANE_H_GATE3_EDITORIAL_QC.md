# LANE H — GATE-3 EDITORIAL / RENDER / QC — COLD FALSIFICATION

LANE_ID
LANE_H_GATE3_EDITORIAL_QC

SUBJECT_SHA
`458960a855800ff915a7ab26f7f511f6dcfbf557` (frozen software candidate; verified by `git rev-parse HEAD`
in worktree `.worktrees/software-architecture-completion-20260925-v1/root-o`, branch
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`).
Fresh context: Roots I–N not authored here; every claim below is independently re-derived or
reproduced. REVIEW-ONLY: no product/test/schema/config/doc path was modified; the only write is this
memo. No commit/push. No dependency installation. No provider/model/cloud call, no protected/archive
media, no production render/export. All executed media is locally generated synthetic ISO-BMFF
(`gate3.fixturegen.build_mp4`) written under `/tmp`.

REFS/BLOBS VERIFIED
| Artifact | Expected | Observed (`git rev-parse <ref>:<path>`) | OK |
|---|---|---|---|
| Worktree HEAD | `458960a8…` | `458960a855800ff915a7ab26f7f511f6dcfbf557` | YES |
| Root-O launcher | — | `ceae63b3…:…/ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` = `3ae9bdac33b3c632fb9fd8d96bc3d9b79b678f8f` (662 lines) | YES |
| Master design §9/§9.4/§9.5 | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git rev-parse bd82a8a878ff28771ff57f98ad617655869c1df7` = `bd82a8a878ff28771ff57f98ad617655869c1df7`; §9 Root M at `/tmp/design.md:623-700`, §9.4 protected surfaces `:654-672`, §9.5 hard exclusions `:673-682` | YES |
| Root-N `handoff.json` | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | `git ls-tree -r d9533a4f… -- …/root-n/` → `100644 blob e10effb716adb5b461cfccb492460fb7cc9ecdae` | YES |
| Root-N `VERIFICATION_LEDGER.json` | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | `100644 blob 9523a8c18c0230072f032b951d0f4da01c2bc9fe` | YES |
| Root-N `PROBLEMS.json` | `65c70ff2f0442359561d2eb38002b0fc56450739` | `100644 blob 65c70ff2f0442359561d2eb38002b0fc56450739` | YES |
| Root-N `REPAIR_EVIDENCE.json` | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | `100644 blob ec2e1b4d194654b7b06342a4b68c115f056cdc39` | YES |
| Root-N `CONTEXT.md` | `c7010b6c53ede953eae027625d89319e908bbb84` | `100644 blob c7010b6c53ede953eae027625d89319e908bbb84` | YES |
| Root-N `MERGE_CHECKPOINTS.json` | `d7e6cd0af98a456aa2867f07cb8107549e420fd7` | `100644 blob d7e6cd0af98a456aa2867f07cb8107549e420fd7` | YES |

Root-N §7 Lane-D ruling consumed verbatim from `CONTEXT.md:121-147`:
`GATE3_FUNCTIONAL_PROTOTYPE: ROOT_N_DISPOSITION = DIAGNOSTIC_ONLY_NONCLAIMABLE`,
`ROOT_N_AUTHORITY_WIRING = PROHIBITED`;
`A_PRIME_SEMANTICS: WEAKENING = PROHIBITED; ADVISORY_BYPASS = PROHIBITED;
NOMINAL_FPS_EQUIVALENCE = PROHIBITED; EVIDENCE_TAXONOMY_CHANGE = PROHIBITED`.

COMMANDS
```bash
WT=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python

# C1 identity + blob verification
cd $WT && git rev-parse HEAD
cd $WT && git rev-parse ceae63b3d14ff8b0e6204aa8ee1d8e228293b6b9:docs/handoffs/software-architecture-completion-20260925-v1/prompts/ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md
cd $WT && git rev-parse bd82a8a878ff28771ff57f98ad617655869c1df7
cd $WT && git ls-tree -r d9533a4f1998717984f5cb1e46e6259da54ec2ef -- .orchestration/software-architecture-completion-20260925-v1/goals/root-n/

# C2 independent adversarial probe (writes only under /tmp)
$PY /tmp/lane_h_probe.py      # findings F1/F2/F2b/F4 + boundary controls
$PY /tmp/lane_h_probe3.py     # finding F4 anchoring + revision-binding control

# C3 targeted test execution (never whole-tree; always -p no:cacheprovider)
cd $WT && PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. $PY -m pytest --import-mode=importlib \
  tests/gate3/test_receipt_authoritative_subject_binding.py \
  tests/gate3/test_receipt_honest_path_preservation.py \
  tests/gate3/test_gate3_qc_receipt_negative_controls.py \
  tests/gate3/test_qc_observed_evidence_ref_binding.py -q -p no:cacheprovider
cd $WT && PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. $PY -m pytest --import-mode=importlib \
  "tests/gate3/test_aprime_honest_path.py::test_run_chain_harness_stays_blocked_only_on_suite_completeness" -q -p no:cacheprovider
cd $WT && PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. $PY -m pytest --import-mode=importlib \
  tests/gate3/test_render_admission_safety.py tests/gate3/test_render_path_safety.py tests/gate3/test_aprime_honest_path.py \
  -q -p no:cacheprovider
```
Observed (exact tails):
- C1 → `458960a855800ff915a7ab26f7f511f6dcfbf557`; launcher blob `3ae9bdac33b3c632fb9fd8d96bc3d9b79b678f8f`; design blob `bd82a8a878ff28771ff57f98ad617655869c1df7`; six Root-N blobs byte-identical to the launcher §4 expectations (table above).
- C3a → `269 passed in 12.39s`.
- C3b → `6 passed in 0.89s`.
- C3c → `124 passed in 7.16s` (render-boundary safety + full `test_aprime_honest_path.py`).
- Post-run `git status --porcelain=v1` → only `?? .orchestration/software-architecture-completion-20260925-v1/goals/root-o/` (this lane's own evidence dir). No tracked file modified.

STATIC EVIDENCE
1. **Human editorial boundary.**
   - `src/gate3/editorial.py:12` — `if self.principal_kind not in ("human","SYNTHETIC_HUMAN"):raise ModelToolPrincipalError("model/tool principal cannot decide")`; `:27` `real_authority_eligible` requires `principal_kind=="human" AND fixture_scope is None AND principal_ref` not fixture-prefixed.
   - `src/gate3/plan.py:92` pinned decisions must be `EditorialDecision`; `:95` `if self.plan_scope=="REAL" and not d.real_authority_eligible:raise ValueError("real plan requires real human")`; `:96` fixture plan requires a `SYNTHETIC_HUMAN` decision with `fixture_scope=="SYNTHETIC_FIXTURE"`.
   - `src/vip_fvs/human_decision.py:94-95` `only a real human principal is admitted`; `:103-105` normalized fixture/model/tool prefixes refused; `:112-113` explicit rationale mandatory; `:116-118` ACCEPT must request `BUILD_REAL_PLAN`.
   - `src/vip_fvs/real_plan.py:118-120` only `ACCEPT`/`ACCEPTED_FOR_PLAN`/`BUILD_REAL_PLAN` may construct a REAL plan; `:129` pins `refinement_evidence_digest` to the bundle refinement digest; `:247-249` `PLAN_REVISION_MUST_MATCH_DECISION_REVISION`.
   - `src/vip_fvs/editorial_plan.py:149-159` a REAL request whose decision is not `real_authority_eligible` is DOWNGRADED to `SYNTHETIC_FIXTURE` (with a synthetic principal projection), never promoted.
2. **Plan version/digest binding.** `src/gate3/plan.py:69-70` `supersedes` must be a lowercase-hex digest and must equal `prior_revision.digest`; `:71-108` per-refinement `is_binding_eligible` (re-measures named bytes), key==`refinement_id`, `evidence_digest` presence + pin equality; `:85-89` REAL scope requires a non-empty `source_revision_id` that is listed in `source_revision_ids`; `:162-164` `digest`; `:110/138-160` `real_authority_eligible` vs `export_plan_structurally_valid` vs `export_eligible` are three distinct properties.
3. **A-prime subject authority.** `src/gate3/receipt.py:632-792` `_subject_authority_diagnosis` (12 named axes, canonical id rederivation at `:680-686`, declared-evidence identity at `:726-735`, byte authority at `:746-752`, exactly-one-observation + interval identity at `:754-777`, neutral primitive verdict at `:780-785`); `:793-830` `_subject_authority_verdict`; `:831-848` `authoritative_subject_errors`; `:904-910` wiring into `build_receipt`; `:916` gate tuple; `:929` `m3_would_be_claimable` local conjunct.
4. **Functional prototype diagnostic-only.** `src/gate3/functional_prototype.py:684-690` builds a refinement and *raises* unless `is_binding_eligible(rec)` — a valid authority record IS held; `:867-877` the one `build_receipt(...)` call passes **no** `authoritative_subject_record`; `:952-956` check `no_production_or_real_human_authority` asserts `not plan.export_eligible and not plan.real_authority_eligible and not decision.real_authority_eligible`; `:1015-1036` `main()` prints `receipt_claimable = receipt["m3_would_be_claimable"]`. `grep -rn "authoritative_subject_record" src/gate3/functional_prototype.py` → no match (see REPRODUCTION R5).
5. **Non-production boundary.** `src/gate3/render_adapter.py:344-347` the synthetic adapter allowlists `plan_scope` to the exact builtin `SYNTHETIC_FIXTURE` and refuses missing/unknown/production scope before any filesystem write; `:365-369` every artifact stamps `production_eligible=False`, `production_renderer_selected=False`; `:301-304` `verify_rendered_output` refuses a production-eligible artifact. `src/vip_fvs/local_preview.py:146` and `:270` refuse if `production_eligible`/`export_eligible` is set. `src/vip_fvs/real_preview_receipt.py:202-203` refuses a receipt whose `production_eligible`/`export_eligible` is not exactly `False`. `src/vip_fvs/cli.py:90-138` exposes only `run`, `prepare-real`, `resume-real`, `preview-real`, `multisource` — no export/render-production command.

FINDINGS

### F1 — A-prime advisory mode demotes every non-frozen axis; a non-MEASURED subject record becomes non-gating (residual against Root-N `ADVISORY_BYPASS = PROHIBITED`)
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO
AFFECTED_PATHS: `src/gate3/receipt.py:849` (`subject_authority_advisory=False` public keyword), `src/gate3/receipt.py:815-828` (advisory split), `src/gate3/receipt.py:916` (gate tuple), `src/gate3/receipt.py:929` (`m3_would_be_claimable`)
REPRODUCTION
```bash
PY=/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python
$PY /tmp/lane_h_probe.py   # section P1_advisory_bypass
```
Observed:
```json
"P1_advisory_bypass": {
  "default_(advisory=False)": ["SUBJECT_AUTHORITY_INVALID","SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"],
  "advisory=True": [],
  "verdict_default":  {"axes":["SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"],"gating":["SUBJECT_AUTHORITY_INVALID","SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"],"present_invalid":true},
  "verdict_advisory": {"axes":["SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"],"gating":[],"advisory":["SUBJECT_AUTHORITY_INVALID","SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"],"present_invalid":false}
}
```
So `build_receipt(..., authoritative_subject_record={"evidence_class":"MATCHED"}, subject_authority_advisory=True)`
yields `subject_authority_errors == []` and passes both subject-authority gates; only the two FROZEN
axes (`SUBJECT_AUTHORITY_NOT_BOUND`, `SUBJECT_AUTHORITY_INTERVAL_MISMATCH`) still gate. A MATCHED
record — which `receipt.py:656-662` refuses on purpose because "MATCHED carries no byte-bound
interval" — becomes non-gating. This is the same behaviour Root-M pre-recorded as OBS-TF3-01
(`.orchestration/.../goals/root-m/OPEN_PROBLEMS.md:330`), independently reproduced here.
NOT load-bearing because the shipped default is `subject_authority_advisory=False` and **no
production caller passes it**: `grep -rn "build_receipt\|authoritative_subject_record"
src/ experiments/ scripts/` returns only `src/vip_fvs/coordinator.py:614-623` and
`src/gate3/functional_prototype.py:867`, neither of which passes the flag; no CLI flag exposes it
(`grep -n advisory src/vip_fvs/cli.py` → no match). Residual: the owner-accepted prohibition
`ADVISORY_BYPASS = PROHIBITED` is enforced only by caller convention, not by construction.

### F2 — `EditPlanRevision.digest` is not sensitive to decision content or principal; a changed plan can keep its digest
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO
AFFECTED_PATHS: `src/gate3/plan.py:162-164` (`digest` preimage), `src/gate3/plan.py:68-70` (`supersedes`/`prior_revision` identity), `src/vip_fvs/real_plan.py:282` (`plan_digest = plan.digest`), `src/vip_fvs/real_plan.py:295/305` (seal/idempotence), `src/vip_fvs/local_preview.py:271` (preview `plan_digest` binding), `src/vip_fvs/real_preview_verifier.py:76`
REPRODUCTION
```bash
$PY /tmp/lane_h_probe.py   # sections P0_refinement, P2_plan_digest, P2b_supersede
```
Observed (one binding-eligible refinement `ref_f9759d672ba4c3a6`, `is_binding_eligible: true`):
```json
"P2_plan_digest": {
  "digest_ACCEPT": "695bd9709e041f73a9bb60b5dcf27e05d8501839181e35865951504483ed40c7",
  "digest_MODIFY_same_decision_id": "695bd9709e041f73a9bb60b5dcf27e05d8501839181e35865951504483ed40c7",
  "digest_different_principal_and_rationale": "695bd9709e041f73a9bb60b5dcf27e05d8501839181e35865951504483ed40c7",
  "MODIFY_equals_ACCEPT": true, "different_principal_equals_ACCEPT": true,
  "different_decision_id_equals_ACCEPT": false }
"P2b_supersede": {"rev2_supersedes":"695bd9709e041f73a9bb60b5dcf27e05d8501839181e35865951504483ed40c7","rev2_decision_class":"MODIFY","rev2_supersedes_equals_prior_digest":true}
```
The digest preimage (`plan.py:163`) projects each pinned decision to `getattr(v,"decision_id",v)`
and omits `decision_class`, `rationale`, `options_considered`, `decided_on_revision`,
`principal_kind`, `principal_ref`, `accepted_sub_interval_ref`, plus `policy_decision_ref` and
`derived_from_refs`. Two materially different plans therefore share one digest, and `new_revision`
accepts the second as a digest-verified successor of the first.
NOT load-bearing for the real chain: the preview receipt pins the *decision record* independently —
`src/vip_fvs/real_preview_receipt.py:376-378` stores `decision_digest = authorization.human_decision_digest`
and `:314-317` re-loads the sealed decision and requires `decision.record_digest == authorization.human_decision_digest`;
`human_decision._digest_record` (`human_decision.py:43-45`) covers the whole payload, so a changed
`rationale`/`principal_ref` changes `decision_digest` and is refused. Real-plan construction also
admits only `ACCEPT` (`real_plan.py:118-120`), so `decision_class` cannot vary there.

### F3 — `EditPlanRevision.source_revision_ids` entries carry no digest; the plan alone cannot bind a revision label to bytes
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO
AFFECTED_PATHS: `src/gate3/plan.py:53` (`source_revision_ids:list`), `src/gate3/plan.py:85-90` (REAL listing rule), `src/gate3/plan.py:75-89` (only cross-link is `refinement["source_revision_id"]` membership + `is_binding_eligible`)
REPRODUCTION
```bash
$PY /tmp/lane_h_probe3.py
```
Two refinements are built over DIFFERENT bytes (`A` and `B`) but with the SAME declared
`source_revision_id="rev-A"`; observed:
```
plan_with_recB_source_rev_A lists_rev_A_and_rev_B: CONSTRUCTED
plan_with_recB_source_rev_A lists_rev_A_only:       CONSTRUCTED
plan_with_recB_source_rev_A empty:                  refused: ValueError: refinement source revision must be listed in source_revision_ids
```
`source_revision_ids` is a list of opaque labels; the only byte identity in the plan travels through
`pinned_refinements[rid]["source_content_digest"]` / `evidence_digest` and the
`is_binding_eligible` re-measurement of the named container. A plan therefore cannot *itself* detect
that the label `rev-A` now denotes different bytes; that detection is delegated one layer down (and,
in the real chain, to `real_preview_receipt`'s `source_sha256_before`/`source_sha256_after`).
Falsification of "can a plan be applied to the wrong source revision?" therefore **FAILED for the
consuming chains** and succeeded only for the plan-local property. Falsification of "a changed plan
invalidates it" is F2.

### F4 — `QCReport` has no anchor external to the attestation it consumes when `source_content_digest` is omitted
SEVERITY: MATERIAL_NONBLOCKING
LOAD_BEARING = NO
AFFECTED_PATHS: `src/gate3/qc.py:84` (`source_content_digest:str|None=None` default), `src/gate3/qc.py:92-103` (`_consumed_digest`), `src/gate3/qc.py:104-175` (`status`), `src/gate3/qc.py:182` (`bare_pass_is_insufficient`)
REPRODUCTION
```bash
$PY /tmp/lane_h_probe3.py
```
Observed (honest verifier attestation over container `A`; container `B` differs in one sample delta):
```json
{ "QC_status_digest_None": "PASS",
  "QC_status_explicit_digest_matching_A": "PASS",
  "QC_status_explicit_digest_of_B_CONTROLS": "BLOCKED",
  "receipt_verify_A_digest": [],
  "receipt_verify_B_digest_CONTROL": ["NAMED_INPUT_DIGEST_MISMATCH","NAMED_BYTE_DIGEST_NOT_THE_DECLARED_INPUT_IDENTITY"] }
```
With the default `source_content_digest=None`, `_consumed_digest` returns the consumed attestation's
OWN `named_input_digest`, so the whole admission loop is anchored to the artefact under
examination. The receipt seam does not share that weakness: `verify_verifier_report`
(`receipt.py:356`, `:376-380`) re-measures the named bytes against the caller's independently
measured candidate digest and refuses. Consequence: **QC can PASS while the receipt refuses the same
pair on `NAMED_INPUT_DIGEST_MISMATCH`**, and a QC PASS alone is not external authority — which
`bare_pass_is_insufficient` (`qc.py:182`) and the absence of any QC-only consumer
(`grep -rn "QCReport\|technical_qc" src/` → `coordinator.py:517-524`, `functional_prototype.py:598-620`,
both of which pass an explicit digest) already assume. Residual risk is confined to a future caller
that omits the explicit digest.

### F5 — `receipt_status`/`local_slice_status` can read `PASS` while `gate3_claimability_status` reads `NOT_CLAIMABLE`
SEVERITY: DEFERRED_EMPIRICAL
LOAD_BEARING = NO
AFFECTED_PATHS: `src/vip_fvs/coordinator.py:645` (`local_slice_passed = m3_would_be_claimable or local_temporal_pass`), `src/vip_fvs/coordinator.py:646-654`
STATIC EVIDENCE `sed -n '645,654p' src/vip_fvs/coordinator.py`:
```
645:        local_slice_passed = bool(gate3_receipt["m3_would_be_claimable"] or local_temporal_pass)
646:        receipt = {"schema": "vip_fvs.receipt.v1", "receipt_status": "PASS" if local_slice_passed else "FAIL", ...
649:                   "export_eligible": False, "scope": "LOCAL_SYNTHETIC_ONLY",
650:                   "local_slice_status": "PASS" if local_slice_passed else "FAIL",
651:                   "gate3_claimability_status": "CLAIMABLE" if gate3_receipt["m3_would_be_claimable"] else "NOT_CLAIMABLE",
653:                   "NOT_OBSERVED": (["Gate-3 M3 promotion for VFR candidate"] if not gate3_receipt["m3_would_be_claimable"] else []),
```
For `scenario == "vfr_nonuniform"`, `local_temporal_pass` (`coordinator.py:642-644`) can be `True`
while `m3_would_be_claimable` is `False`, so one persisted record carries `receipt_status: "PASS"`
and `gate3_claimability_status: "NOT_CLAIMABLE"` together. `coordinator.py:624-629` documents this
as an intentional, preserved dual outcome, and the same record carries `export_eligible: False`,
`scope: "LOCAL_SYNTHETIC_ONLY"` and the `NOT_OBSERVED` marker. I could NOT verify any consumer that
keys on `receipt_status == "PASS"` alone; the over-read risk is therefore recorded as
DEFERRED_EMPIRICAL for Lane L (E2E) rather than asserted as a defect.

SEVERITY
Highest severity found in this lane: MATERIAL_NONBLOCKING. No CRITICAL and no GOAL_BLOCKING defect
was established; F5 is DEFERRED_EMPIRICAL. Lane-H disposition for the six mission claims: five
falsification attempts FAILED (the protections hold) and one succeeded only at the residual level
(F1), with F2–F4 recorded as non-load-bearing residual gaps.

LOAD_BEARING = NO
for F1, F2, F3, F4, F5. Rationale: each is either non-default, or neutralized by an independent
seam in every consuming chain (F1: default `False` + no caller/CLI; F2: `decision_digest` pin in
`real_preview_receipt.py:314-317`; F3: refinement byte-authority re-measurement + preview
`source_sha256_before/after`; F4: receipt-side `NAMED_INPUT_DIGEST_MISMATCH` + no QC-only consumer;
F5: sibling fields on the same record). No finding blocks software closure.

AFFECTED_PATHS
- `src/gate3/receipt.py` (F1)
- `src/gate3/plan.py`, `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_preview_receipt.py`, `src/vip_fvs/real_preview_verifier.py`, `src/vip_fvs/local_preview.py` (F2)
- `src/gate3/plan.py` (F3)
- `src/gate3/qc.py` (F4)
- `src/vip_fvs/coordinator.py` (F5)
Verified-clean surfaces (no finding): `src/gate3/editorial.py`, `src/gate3/evidence.py`,
`src/gate3/refinement.py`, `src/gate3/verify.py`, `src/gate3/render_adapter.py`,
`src/gate3/functional_prototype.py`, `src/vip_fvs/human_decision.py`, `src/vip_fvs/editorial_plan.py`.

REPRODUCTION
R1 (F1) `$PY /tmp/lane_h_probe.py` → `P1_advisory_bypass` block above; `grep -rn
"subject_authority_advisory" src/` shows only the definition (`receipt.py:849`) and no caller.
R2 (F2) `$PY /tmp/lane_h_probe.py` → `P2_plan_digest` / `P2b_supersede`; mitigation
`sed -n '314,317p' src/vip_fvs/real_preview_receipt.py`.
R3 (F3) `$PY /tmp/lane_h_probe3.py` → `plan_with_recB_source_rev_A …` lines.
R4 (F4) `$PY /tmp/lane_h_probe3.py` → QC/receipt matrix; `sed -n '92,103p' src/gate3/qc.py`.
R5 (prototype diagnostic-only, expected NEGATIVE — verified, not falsified)
```bash
grep -n "authoritative_subject_record" src/gate3/functional_prototype.py   # -> no match (exit 1)
cd $WT && PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. $PY -m pytest --import-mode=importlib \
  "tests/gate3/test_aprime_honest_path.py::test_run_chain_harness_stays_blocked_only_on_suite_completeness" -q -p no:cacheprovider
# -> 6 passed in 0.89s   (asserts m3_would_be_claimable is False, m3_blocked_by == "SUITE_COMPLETENESS_NOT_DERIVED",
#    subject_authority_errors == ["SUBJECT_AUTHORITY_NOT_BOUND"] for F1/F2/F3 x {real,recipe})
```
`tests/gate3/test_receipt_honest_path_preservation.py:288-308` additionally locks the omission by
static AST: the source must not contain the string `authoritative_subject_record` and no
`build_receipt` call may carry the keyword. Both passed. Confirmed: the harness holds a
`is_binding_eligible` record (`functional_prototype.py:684-690`) and deliberately does not consume it
as claimability authority; the omission is explicit in code (`:952-956`), in prose (`:826-833`) and
locked by tests.

REJECTED_FALSE_POSITIVES
1. **"export_eligible can be forced True"** — CONFIRMED reachable but NOT an export unlock.
   A subclass of `EditorialDecision` overriding `principal_authority_evidence` yields
   `EditPlanRevision.export_eligible == True` (probe: `subclass_is_EditorialDecision: True`,
   `export_eligible: True`, `structurally_valid: True`), which falsifies the literal docstring claim
   "UNREACHABLE by construction" (`plan.py:148-149`). Rejected as a finding because every consumer
   treats a truthy value as a REFUSAL, not a grant: `src/vip_fvs/local_preview.py:270`
   `raise _refuse("INVALID_SCOPE")`, `src/vip_fvs/real_preview_verifier.py:350`,
   `src/vip_fvs/real_preview_qc.py:46`, `src/vip_fvs/real_preview_receipt.py:202-203`
   (`if value["production_eligible"] is not False or value["export_eligible"] is not False: raise`).
   `grep -rn "export_eligible.*=\s*True\|production_eligible.*=\s*True" src/` → no match. Net effect
   of the reachable path is fail-closed. Wording imprecision only.
2. **"human principal is declaration-only"** — `principal_kind="human"` is a caller string and
   `real_authority_eligible` is a declaration, so a machine can mint a REAL-scoped plan
   (`plan.py:110`, `editorial.py:27`). Rejected: the authority-bearing projection is
   `export_eligible`, which requires `principal_authority_evidence`; `editorial.py:18-25` returns
   `None` unconditionally and documents the capability as NOT_OBSERVED, `plan.py:137-160` states the
   bare-principal path must fail closed, and no consumer grants anything on
   `real_authority_eligible` (`grep -rn real_authority_eligible src/` → only guards/downgrades and
   the harness's own `assert not` check at `functional_prototype.py:953-954`). Disclosed, fail-closed
   at the consuming seam.
3. **"synthetic render proceeds with no editorial decision"** — CONFIRMED
   (`P4_render_without_any_decision: {"rendered": true, "plan_contains_decision": false,
   "production_eligible": false}`) and rejected as a defect: the synthetic adapter refuses `REAL`,
   missing and case-variant scope (`P5_render_scope_REAL/None/real` all refused with the same
   `ValueError`), stamps `production_eligible=False`/`production_renderer_selected=False`
   (`render_adapter.py:365-369`), and `verify_rendered_output` refuses any production-eligible
   artifact (`:301-304`). Human-decision requirement is enforced on the REAL/production path
   (`human_decision.py:94-95`, `real_plan.py:118-120`), which is where the contract puts it.
4. **"verifier can pass where QC would reject / QC can pass where verifier refuses"** — both
   directions observed and both are by design, not incoherence. QC is STRICTER on the support-record
   axis (`qc.py:126-146`, FR-14) which `verify_verifier_report` does not evaluate at all; the
   receipt is STRICTER on the external anchor (F4). `269 passed` on the four receipt/QC/A-prime
   modules including `test_gate3_qc_receipt_negative_controls.py` and
   `test_qc_observed_evidence_ref_binding.py` supports the coherence claim for the honest shapes.
5. **"editorial QC could pass unobserved"** — `QCReport.status` returns `"BLOCKED"`
   unconditionally for `qc_scope == "editorial"` (`qc.py:106`); observed
   `P7_editorial_qc_status: "BLOCKED"`. No VISUALLY_OBSERVED/AUDIO_OBSERVED editorial quality claim
   is reachable (matches design §9.5).
6. **"nominal-FPS equivalence could be used"** — not falsified: no path derives a frame from
   `seconds × nominal FPS`. The evidence chain is PTS/timescale-based
   (`verify.py:30-73` re-derives endpoints from measured presentation PTS; `refinement.py:366-393`
   builds the canonical subject id from exact ticks/time_domain/source_content_digest). The harness
   check `nominal_fps_reasoning_is_inadequate` is bound to
   `disc.get("discriminating_vfr_verified")` (`functional_prototype.py:957`). No
   `ADVISORY_BYPASS`/`NOMINAL_FPS_EQUIVALENCE` construct found beyond F1.
7. **"evidence taxonomy changed"** — not falsified: `qc.py:89` and `editorial.py:114` enumerate
   exactly the five approved classes; `NOT_OBSERVED` appears only as a status/availability field
   (`verify.py:145`, `coordinator.py:653`).
8. **"production render/export reachable by default"** — not falsified: no CLI export command;
   no `production_eligible=True`/`export_eligible=True` assignment in `src/`; every preview/receipt
   consumer refuses truthy values (see 1).

DEFERRED_ITEMS
- F5 requires an E2E consumer verdict (does anything key on `receipt_status == "PASS"` alone?) —
  deferred to Lane L; not executable from static/unit evidence in a review-only lane.
- Whether `subject_authority_advisory` should be removed (F1) or `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED`
  promoted into `SUBJECT_AUTHORITY_FROZEN_AXES` is an owner/architecture decision, not a review
  action; Root-M's recorded constraint
  (`goals/root-m/OPEN_PROBLEMS.md:330`) already names the exact promotion.
- `EditPlanRevision.digest` (F2) and `source_revision_ids` (F3) hardening would change
  digest/semantics of a frozen contract surface and needs a versioned identity migration
  (`refinement.py:366-393` warns the same for the subject preimage); NOT attempted here.
- No full `run_chain` stdout (`receipt_claimable`) was captured directly: the harness prints it, but
  its own receipt is blocked first on `SUITE_COMPLETENESS_NOT_DERIVED`, which the executed
  parametrized test already asserts for all six `scenario × source_kind` shapes.

LANE_DISPOSITION
LANE_H = NO_GOAL_BLOCKING_DEFECT_FOUND; 5 findings recorded (4 × MATERIAL_NONBLOCKING,
1 × DEFERRED_EMPIRICAL), all `LOAD_BEARING = NO`.
Falsification attempts that FAILED (protections hold): explicit human editorial boundary;
edit-plan/version/digest binding at the consuming seams; A-prime subject authority under the shipped
default; receipt/QC/verifier coherence; functional prototype diagnostic-only/nonclaimable
(confirmed by static AST lock + 6 passing `run_chain` nodes); non-production/export-ineligible
boundary.
Falsification that SUCCEEDED (residual only): the `subject_authority_advisory` flag (F1) — a
non-default, caller-opt-in demotion of every non-frozen A-prime axis that leaves the owner-accepted
`ADVISORY_BYPASS = PROHIBITED` rule enforced by convention alone.
Recommended follow-up (owner decision, NOT performed in this review-only lane): either remove
`subject_authority_advisory` from `build_receipt` or move `SUBJECT_AUTHORITY_KIND_NOT_ADMITTED` into
`SUBJECT_AUTHORITY_FROZEN_AXES`; and add a decision-content/principal component to
`EditPlanRevision.digest` behind a versioned digest migration.
