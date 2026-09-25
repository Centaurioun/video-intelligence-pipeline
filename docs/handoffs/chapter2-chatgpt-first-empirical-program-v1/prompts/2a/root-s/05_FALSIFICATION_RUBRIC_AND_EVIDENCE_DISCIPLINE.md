@superpowers

# CHAPTER 2A — ROOT S — STAGE 05
## Adversarial falsification, rubric integrity, and evidence discipline

YOU ARE CONTINUING CHAPTER-2 ROOT S: Gate-3 Editorial/QC Validation Architecture. Execute ONLY this bounded slice.

Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
Assigned branch: `planning/chapter2-empirical-program-20260925-v1/root-s-gate3-validation-protocol`
Frozen 2A anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`
Read-only planning branch: `planning/chapter2-chatgpt-first-empirical-program-v1`
Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

Verify ancestry from `e292e4ea966526a2ceec974454e26c40435f6f1f` and prior receipt `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/04-visual-audio-interrater-blinding.json` with `status=COMPLETE`; otherwise return `STAGE_BLOCKED_PREREQUISITE`.

## SUPERPOWERS
Use `@superpowers` trigger-based. Use brainstorming only for new slice-local design choices not settled by authority, systematic-debugging for contradictions, and verification-before-completion before completion claims. Do not reopen the master architecture or mechanically invoke every skill.

## AUTHORITY
Writable:
- `docs/chapter2/2a/gate3/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/**`

Everything else is read-only. No `src/**`, Chapter-1 product schema/test writes, sibling/convergence writes, main mutation, provider/model calls, downloads, protected/archive media, scored execution, production render/export, or Gate promotion. Do not rebase to newer main.

## STAGE MISSION
Attack Gate-3 protocol paths that could fabricate observation, attribution, or exact temporal authority.

## REQUIRED WORK
1. Build falsification matrix covering semantic timestamp substitution, self-certified QC, source/render aliasing, wrong stream identity, stale decision/revision, reviewer identity leakage, forced judgment, evidence-class upgrade, generated-media overclaim, and outcome-selected review criteria.
2. Attack whether visual/audio observation can be claimed without human provenance.
3. Attack whether technical QC can be satisfied by producer assertions rather than attributable evidence.
4. Audit frozen-core sections for current implementation/API/ffmpeg command dependencies.
5. Repair root-owned defects and record cross-gate statistical/inter-rater conflicts for convergence.

## REQUIRED OUTPUTS
- `docs/chapter2/2a/gate3/GATE3_FALSIFICATION_MATRIX.md`
- `docs/chapter2/2a/gate3/GATE3_EDITORIAL_QC_PROTOCOL.md`
- `docs/chapter2/2a/gate3/GATE3_REVIEW_RUBRIC.json`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/05-falsification-rubric-evidence.json`

Receipt minimum:
```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-s",
  "stage": "05",
  "stage_slug": "falsification-rubric-evidence",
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
Every material decision is exactly one of `FROZEN_SCIENTIFIC_CORE`, `DEFERRED_INTERFACE_BINDING`, `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`. Current implementation symbols are not scientific truth.

## ADVERSARIAL CHECK
1. Can a forged/internal-consistent receipt replace independent evidence in the scientific protocol?
2. Could an exact timing claim survive without source-native presentation evidence?
3. Could a reviewer criterion change after seeing candidate quality without versioning?
Also scan changed files for placeholders, fabricated visual/audio observations, protected-media assumptions, semantic-to-exact timestamp upgrades, and exact API bindings that belong in 2B.

## VERIFICATION / DURABILITY
Before completion: fetch remote; prove anchor ancestry; validate changed-path authority; verify required outputs and COMPLETE receipt; non-force push; fetch/readback local==remote; confirm main unchanged by this stage; invoke verification-before-completion. If the receipt is already COMPLETE, verify and return `STAGE_ALREADY_COMPLETE`.

## TERMINAL RESPONSE
```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-s
STAGE=05
STAGE_SLUG=falsification-rubric-evidence
REMOTE_BRANCH=planning/chapter2-empirical-program-20260925-v1/root-s-gate3-validation-protocol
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
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/05-falsification-rubric-evidence.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_06
```

STOP. DO NOT execute Stage 06 or later until the owner sends the next launcher.
