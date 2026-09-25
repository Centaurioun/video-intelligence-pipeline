@superpowers

# CHAPTER 2A — ROOT R — STAGE 01
## Bootstrap, scope, and scale/reliability question

YOU ARE CONTINUING CHAPTER-2 ROOT R: Gate-2 Reliability/Scale Empirical Architecture. Execute ONLY this bounded slice.

Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
Assigned branch: `planning/chapter2-empirical-program-20260925-v1/root-r-gate2-scale-protocol`
Frozen 2A anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`
Read-only planning branch: `planning/chapter2-chatgpt-first-empirical-program-v1`
Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

The assigned branch must equal frozen anchor `e292e4ea966526a2ceec974454e26c40435f6f1f` before first write; otherwise return `STAGE_BLOCKED_ANCHOR_MISMATCH`.

## SUPERPOWERS
Use `@superpowers` trigger-based. Use brainstorming only for a new slice-local choice not settled by authority, systematic-debugging for unexpected contradictions, and verification-before-completion at the end. Do not reopen the master architecture or mechanically invoke every skill.

## AUTHORITY
Writable:
- `docs/chapter2/2a/gate2/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/**`

Everything else is read-only. No `src/**`, Chapter-1 product schema/test writes, sibling/convergence writes, main mutation, provider/model calls, downloads, protected/archive media, scored execution, production render/export, or Gate promotion. Do not rebase to newer main.

## STAGE MISSION
Establish the Gate-2 empirical question and protocol skeleton without assuming a scale mechanism is needed.

## REQUIRED WORK
1. Read binding master docs and current Gate-2 objectives as conceptual background only.
2. Create sections for workload dimensions, workload tiers, cold/warm states, restart/interruption, contention, idempotency, resource metrics, recovery metrics, failure accounting, mechanism eligibility, uncertainty, deferred bindings, and outcome states.
3. Frame the question as what reliability/scale mechanisms are justified by measured workload/failure evidence, not which infrastructure to adopt.
4. Make NO_MECHANISM_JUSTIFIED and INSUFFICIENT_EVIDENCE legitimate future outcomes.
5. Create decision-state table and leave later-stage details bounded but not placeholder-marked.

## REQUIRED OUTPUTS
- `docs/chapter2/2a/gate2/GATE2_SCALE_RELIABILITY_PROTOCOL.md`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/stages/01-bootstrap-scope-scale-question.json`

Receipt minimum:
```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-r",
  "stage": "01",
  "stage_slug": "bootstrap-scope-scale-question",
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
1. Does the protocol assume Redis/Kafka/vector DB/distributed scheduler before evidence? Remove it.
2. Can a small/no-deficit result be a valid outcome?
3. Does any wording convert synthetic fault construction into observed production failure?
Also scan changed files for placeholders, real-observation claims, provider/model commitments, protected-media assumptions, and exact API bindings that belong in 2B.

## VERIFICATION / DURABILITY
Before completion: fetch remote; prove anchor ancestry; validate changed-path authority; verify required outputs and COMPLETE receipt; non-force push; fetch/readback local==remote; confirm main unchanged by this stage; invoke verification-before-completion. If the receipt is already COMPLETE, verify and return `STAGE_ALREADY_COMPLETE`.

## TERMINAL RESPONSE
```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-r
STAGE=01
STAGE_SLUG=bootstrap-scope-scale-question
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
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-r/stages/01-bootstrap-scope-scale-question.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_02
```

STOP. DO NOT execute Stage 02 or later until the owner sends the next launcher.
