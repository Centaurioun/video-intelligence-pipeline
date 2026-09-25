@superpowers

# CHAPTER 2A — ROOT S — STAGE 03
## Temporal and technical QC with source-native PTS rules

YOU ARE CONTINUING CHAPTER-2 ROOT S: Gate-3 Editorial/QC Validation Architecture. Execute ONLY this bounded slice.

Repository: `https://github.com/Centaurioun/video-intelligence-pipeline`
Assigned branch: `planning/chapter2-empirical-program-20260925-v1/root-s-gate3-validation-protocol`
Frozen 2A anchor: `e292e4ea966526a2ceec974454e26c40435f6f1f`
Read-only planning branch: `planning/chapter2-chatgpt-first-empirical-program-v1`
Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

Verify ancestry from `e292e4ea966526a2ceec974454e26c40435f6f1f` and prior receipt `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/02-editorial-attribution-reviewer.json` with `status=COMPLETE`; otherwise return `STAGE_BLOCKED_PREREQUISITE`.

## SUPERPOWERS
Use `@superpowers` trigger-based. Use brainstorming only for new slice-local design choices not settled by authority, systematic-debugging for contradictions, and verification-before-completion before completion claims. Do not reopen the master architecture or mechanically invoke every skill.

## AUTHORITY
Writable:
- `docs/chapter2/2a/gate3/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/**`

Everything else is read-only. No `src/**`, Chapter-1 product schema/test writes, sibling/convergence writes, main mutation, provider/model calls, downloads, protected/archive media, scored execution, production render/export, or Gate promotion. Do not rebase to newer main.

## STAGE MISSION
Freeze exact temporal and technical QC principles while preserving source-native evidence authority.

## REQUIRED WORK
1. Define exact boundary checks only in source-native PTS/timebase terms; semantic/provider seconds remain non-binding candidate evidence.
2. Define source-versus-render identity/provenance checks, stream identity checks, duration/PTS continuity concepts, and technical QC categories.
3. Define unacceptable technical artifacts conceptually: truncation, wrong stream, missing frames/audio where applicable, timing drift, decode/render failure, provenance mismatch.
4. Define when a technical measurement is MEASURED versus when a human judgment is VISUALLY_OBSERVED/AUDIO_OBSERVED/EDITORIAL_INFERENCE.
5. Extend the rubric JSON with temporal/technical sections and evidence requirements.
6. Do not prescribe final ffmpeg command lines or current receipt/verifier APIs; those are 2B bindings.

## REQUIRED OUTPUTS
- `docs/chapter2/2a/gate3/GATE3_EDITORIAL_QC_PROTOCOL.md`
- `docs/chapter2/2a/gate3/GATE3_REVIEW_RUBRIC.json`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/03-temporal-technical-qc.json`

Receipt minimum:
```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-s",
  "stage": "03",
  "stage_slug": "temporal-technical-qc",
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
1. Could exact boundaries be derived by seconds × nominal FPS? Explicitly prohibit it.
2. Could a self-declared receipt/QC flag substitute for byte-bound measurement?
3. Could decode-order or packet timestamps be silently treated as presentation PTS?
Also scan changed files for placeholders, fabricated visual/audio observations, protected-media assumptions, semantic-to-exact timestamp upgrades, and exact API bindings that belong in 2B.

## VERIFICATION / DURABILITY
Before completion: fetch remote; prove anchor ancestry; validate changed-path authority; verify required outputs and COMPLETE receipt; non-force push; fetch/readback local==remote; confirm main unchanged by this stage; invoke verification-before-completion. If the receipt is already COMPLETE, verify and return `STAGE_ALREADY_COMPLETE`.

## TERMINAL RESPONSE
```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-s
STAGE=03
STAGE_SLUG=temporal-technical-qc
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
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-s/stages/03-temporal-technical-qc.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_04
```

STOP. DO NOT execute Stage 04 or later until the owner sends the next launcher.
