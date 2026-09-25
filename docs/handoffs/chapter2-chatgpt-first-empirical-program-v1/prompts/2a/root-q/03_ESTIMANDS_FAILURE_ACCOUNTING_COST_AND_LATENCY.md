@superpowers

# CHAPTER 2A — ROOT Q — STAGE 03
## Quality estimands, failure accounting, cost, and latency

YOU ARE CONTINUING CHAPTER-2 ROOT Q: Gate-1 Representation/Capability Benchmark Architecture.

Execute ONLY this bounded slice.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned branch:
`planning/chapter2-empirical-program-20260925-v1/root-q-gate1-benchmark-protocol`

Frozen 2A anchor:
`e292e4ea966526a2ceec974454e26c40435f6f1f`

Read-only planning branch:
`planning/chapter2-chatgpt-first-empirical-program-v1`

Binding design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`
Binding plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`
Binding prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

Verify the assigned branch descends from `e292e4ea966526a2ceec974454e26c40435f6f1f` and prior receipt `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/stages/02-treatment-capability-population.json` exists with `status=COMPLETE`. Otherwise return `STAGE_BLOCKED_PREREQUISITE`.

## SUPERPOWERS

Use `@superpowers` trigger-based.
- use `brainstorming` only for a genuinely new slice-local design choice not settled by binding authority;
- use `systematic-debugging` for unexpected repository/authority contradictions;
- use `verification-before-completion` before completion claims.
Do not mechanically invoke every skill. Do not reopen the approved master architecture.

## AUTHORITY

Writable:
- `docs/chapter2/2a/gate1/**`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/**`

Everything else is READ-ONLY.

No `src/**` writes.
No Chapter-1 product schema/test writes.
No sibling root/convergence writes.
No main mutation.
No provider/model calls.
No downloads.
No protected/archive media.
No scored empirical execution.
No production render/export.
No Gate promotion.
Do not rebase to newer main.

## STAGE MISSION

Define the benchmark's outcome dimensions and failure accounting without survivor bias.

## REQUIRED WORK

1. Define one or more clearly labeled primary scientific quality estimands plus secondary metrics; distinguish retrieval/usefulness quality from timing-boundary accuracy claims.
2. Define frozen denominator/accounting for failures, missing outputs, invalid protocol, unavailable arms, and partial outputs.
3. Define latency/resource/cost measurement concepts separately from quality and prevent a composite score from being invented after seeing results.
4. Define uncertainty/resampling at the correct unit and paired-comparison logic where applicable.
5. Define valid outcome states including no eligible winner, insufficient evidence, invalid protocol, and descriptive-only result.
6. Define how treatment-arm failures remain visible in result packages rather than being excluded from successful-output summaries.

## REQUIRED OUTPUTS

- `docs/chapter2/2a/gate1/GATE1_BENCHMARK_PROTOCOL.md`
- stage receipt: `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/stages/03-estimands-failure-cost-latency.json`

Receipt minimum:

```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-q",
  "stage": "03",
  "stage_slug": "estimands-failure-cost-latency",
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

Do not put the receipt commit's own SHA inside the receipt.

## DECISION-STATE DISCIPLINE

Every material decision must be:
- `FROZEN_SCIENTIFIC_CORE`
- `DEFERRED_INTERFACE_BINDING`
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`

Do not freeze current implementation symbols or provider/model availability as scientific fact.

## ADVERSARIAL CHECK

1. Can an unreliable arm look better by failing on difficult units and shrinking its denominator?
2. Could cost/latency be compared across arms using inconsistent accounting boundaries?
3. Does any metric imply exact edit-boundary authority from semantic/model timestamps?

Also scan changed files for placeholders, real-observation claims, provider/model commitments, protected-media assumptions, and exact API bindings that belong in 2B.

## VERIFICATION / DURABILITY

Before completion:
1. fetch remote root branch;
2. prove ancestry from `e292e4ea966526a2ceec974454e26c40435f6f1f`;
3. validate changed paths are Root-Q-owned only;
4. verify required outputs are non-empty and internally consistent;
5. verify receipt `status=COMPLETE`;
6. normal non-force push only;
7. fetch/read back and prove remote branch head matches accepted local/working candidate;
8. observe main separately and confirm this stage did not mutate it;
9. run `verification-before-completion`.

If this receipt is already COMPLETE at start, verify artifacts/durability and return `STAGE_ALREADY_COMPLETE` instead of duplicating work.

## TERMINAL RESPONSE

```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-q
STAGE=03
STAGE_SLUG=estimands-failure-cost-latency
REMOTE_BRANCH=planning/chapter2-empirical-program-20260925-v1/root-q-gate1-benchmark-protocol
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
STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-q/stages/03-estimands-failure-cost-latency.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_04
```

STOP after this stage. DO NOT execute Stage 04 or later work until the owner sends the next launcher.
