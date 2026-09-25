@superpowers

# CHAPTER 2A — ROOT T — STAGE 05
## Evidence classes, analysis versioning, and adversarial methods audit

YOU ARE CONTINUING CHAPTER-2 ROOT T: Cross-Gate Statistics, Evidence, and Preregistration. Execute ONLY this bounded slice.

Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
Assigned branch: `planning/chapter2-empirical-program-20260925-v1/root-t-cross-gate-methods`
Frozen 2A anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`
Read-only planning branch: `planning/chapter2-chatgpt-first-empirical-program-v1`
Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

Verify ancestry from `e292e4ea966526a2ceec974454e26c40435f6f1f` and prior receipt `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/stages/04-statistics-uncertainty-multiplicity.json` with `status=COMPLETE`; otherwise return `STAGE_BLOCKED_PREREQUISITE`.

## SUPERPOWERS
Use `@superpowers` trigger-based. Use brainstorming only for a genuinely new slice-local methodological choice not settled by authority, systematic-debugging for contradictions, and verification-before-completion before completion claims. Do not reopen the master architecture or mechanically invoke every skill.

## AUTHORITY
Writable:
- `docs/chapter2/2a/common/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/**`

Everything else is read-only. T does not own P/Q/R/S files and may not rewrite their Gate-specific primary estimands. No `src/**`, Chapter-1 product schema/test writes, sibling/convergence writes, main mutation, provider/model calls, downloads, protected/archive media, scored execution, production render/export, or Gate promotion. Do not rebase to newer main.

## STAGE MISSION
Freeze evidence taxonomy enforcement and post-outcome analysis-version rules, then attack the common methods contract.

## REQUIRED WORK
1. Reassert exactly the canonical evidence classes and NOT_OBSERVED state semantics; prohibit silent upgrades.
2. Define how metric/statistics code identity, protocol identity, run-manifest identity, and expected-result schema are frozen before scored execution.
3. Define post-outcome code/analysis changes as versioned secondary/exploratory analysis unless a formal new preregistration/run is created.
4. Build falsification matrix covering ID reuse, lineage rewrite, hidden exclusions, denominator drift, outcome-selected analysis, evidence-class upgrade, synthetic-to-real upgrade, and cross-gate override without provenance.
5. Repair T-owned common-method defects and record Gate-specific conflicts for coordinator convergence rather than rewriting P/Q/R/S.

## REQUIRED OUTPUTS
- `docs/chapter2/2a/common/CROSS_GATE_FALSIFICATION_MATRIX.md`
- `docs/chapter2/2a/common/CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`
- `docs/chapter2/2a/common/STATISTICAL_CONVENTIONS.md`
- `docs/chapter2/2a/common/EXPERIMENT_ID_AND_LINEAGE_CONTRACT.json`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/stages/05-evidence-analysis-versioning.json`

Receipt minimum:
```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-t",
  "stage": "05",
  "stage_slug": "evidence-analysis-versioning",
  "status": "COMPLETE",
  "consumed_artifacts": [],
  "produced_artifacts": [],
  "open_findings": [],
  "decision_states_used": [],
  "chapter1_interface_dependency": "NONE_FOR_FROZEN_CORE",
  "provider_activity": "NONE",
  "model_download": "NONE",
  "protected_media_activity": "NONE",
  "scored_execution": "NONE",
  "main_mutated": false
}
```
Do not include the receipt commit's own SHA inside the receipt.

## DECISION STATES
Every material decision is exactly one of `FROZEN_SCIENTIFIC_CORE`, `DEFERRED_INTERFACE_BINDING`, `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`. Cross-gate defaults must include an explicit override/conflict procedure rather than silently dictating Gate-specific science.

## ADVERSARIAL CHECK
1. Could an analysis script change after outcomes and still be labeled the preregistered primary analysis?
2. Could NOT_OBSERVED be converted into negative evidence?
3. Could a synthetic/generated observation be promoted to VISUALLY_OBSERVED/AUDIO_OBSERVED without human provenance?
Also scan changed files for placeholders, outcome-visible analysis drift, hidden exclusions, evidence-class upgrades, and implementation/API bindings that belong in 2B.

## VERIFICATION / DURABILITY
Before completion: fetch remote; prove anchor ancestry; validate changed-path authority; verify required outputs and COMPLETE receipt; non-force push; fetch/readback local==remote; confirm main unchanged by this stage; invoke verification-before-completion. If the receipt is already COMPLETE, verify and return `STAGE_ALREADY_COMPLETE`.

## TERMINAL RESPONSE
```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-t
STAGE=05
STAGE_SLUG=evidence-analysis-versioning
REMOTE_BRANCH=planning/chapter2-empirical-program-20260925-v1/root-t-cross-gate-methods
REMOTE_HEAD=
CHANGED_PATHS=
PRODUCED_ARTIFACTS=
OPEN_FINDINGS=
DECISION_STATE_SUMMARY=
CHAPTER1_INTERFACE_DEPENDENCY=NONE_FOR_FROZEN_CORE
PROVIDER_ACTIVITY=NONE
MODEL_DOWNLOAD=NONE
PROTECTED_MEDIA_ACTIVITY=NONE
SCORED_EXECUTION=NONE
MAIN_MUTATED=NO
FORCE_PUSH_USED=NO
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/stages/05-evidence-analysis-versioning.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_06
```

STOP. DO NOT execute Stage 06 or later until the owner sends the next launcher.
