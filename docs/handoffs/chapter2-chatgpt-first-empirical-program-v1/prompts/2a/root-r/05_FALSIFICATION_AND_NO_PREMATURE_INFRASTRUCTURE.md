@superpowers

# CHAPTER 2A — ROOT R — STAGE 05
## Adversarial falsification and no-premature-infrastructure audit

YOU ARE CONTINUING CHAPTER-2 ROOT R: Gate-2 Reliability/Scale Empirical Architecture. Execute ONLY this bounded slice.

Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
Assigned branch: `planning/chapter2-empirical-program-20260925-v1/root-r-gate2-scale-protocol`
Frozen 2A anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`
Read-only planning branch: `planning/chapter2-chatgpt-first-empirical-program-v1`
Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

Verify ancestry from `e292e4ea966526a2ceec974454e26c40435f6f1f` and prior receipt `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/stages/04-mechanism-eligibility-decision-rules.json` with `status=COMPLETE`; otherwise return `STAGE_BLOCKED_PREREQUISITE`.

## SUPERPOWERS
Use `@superpowers` trigger-based. Use brainstorming only for a new slice-local choice not settled by authority, systematic-debugging for unexpected contradictions, and verification-before-completion at the end. Do not reopen the master architecture or mechanically invoke every skill.

## AUTHORITY
Writable:
- `docs/chapter2/2a/gate2/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/**`

Everything else is read-only. No `src/**`, Chapter-1 product schema/test writes, sibling/convergence writes, main mutation, provider/model calls, downloads, protected/archive media, scored execution, production render/export, or Gate promotion. Do not rebase to newer main.

## STAGE MISSION
Attack survivor bias, recovery claims, workload selection, and mechanism-adoption leakage.

## REQUIRED WORK
1. Build falsification matrix covering survivor-only throughput, hidden failed attempts, retry masking, inconsistent warm/cold boundaries, invalid fault construction, recovery false positives, contention ambiguity, scale-tier outcome selection, and premature mechanism adoption.
2. Audit for named infrastructure appearing as frozen recommendation rather than future evidence-gated option.
3. Attack whether workload/result accounting can preserve all attempts and failures.
4. Repair Root-R-owned design defects; route common statistical conflicts to convergence.
5. Classify residuals as ROOT_R_CLOSED, CROSS_GATE_CONVERGENCE_REQUIRED, DEFERRED_INTERFACE_BINDING, or CONDITIONAL_ON_PRIOR_GATE_EVIDENCE.

## REQUIRED OUTPUTS
- `docs/chapter2/2a/gate2/GATE2_FALSIFICATION_MATRIX.md`
- `docs/chapter2/2a/gate2/GATE2_SCALE_RELIABILITY_PROTOCOL.md`
- `docs/chapter2/2a/gate2/GATE2_WORKLOAD_MATRIX.json`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/stages/05-falsification-no-premature-infra.json`

Receipt minimum:
```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-r",
  "stage": "05",
  "stage_slug": "falsification-no-premature-infra",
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
Every material decision is exactly one of `FROZEN_SCIENTIFIC_CORE`, `DEFERRED_INTERFACE_BINDING`, `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`. Current implementation symbols and infrastructure choices are not frozen science.

## ADVERSARIAL CHECK
1. Could one failed source/attempt hide later accounting?
2. Could eligibility be misread as adoption?
3. Could a workload matrix encode current archive facts that were never measured/authorized?
Also scan changed files for placeholders, real-observation claims, provider/model commitments, protected-media assumptions, and exact API bindings that belong in 2B.

## VERIFICATION / DURABILITY
Before completion: fetch remote; prove anchor ancestry; validate changed-path authority; verify required outputs and COMPLETE receipt; non-force push; fetch/readback local==remote; confirm main unchanged by this stage; invoke verification-before-completion. If the receipt is already COMPLETE, verify and return `STAGE_ALREADY_COMPLETE`.

## TERMINAL RESPONSE
```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-r
STAGE=05
STAGE_SLUG=falsification-no-premature-infra
REMOTE_BRANCH=planning/chapter2-empirical-program-20260925-v1/root-r-gate2-scale-protocol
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
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/stages/05-falsification-no-premature-infra.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_06
```

STOP. DO NOT execute Stage 06 or later until the owner sends the next launcher.
