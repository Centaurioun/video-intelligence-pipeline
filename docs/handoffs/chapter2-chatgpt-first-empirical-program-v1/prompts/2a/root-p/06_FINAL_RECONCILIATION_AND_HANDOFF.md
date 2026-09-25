@superpowers

# CHAPTER 2A — ROOT P — STAGE 06
## Final Root-P reconciliation and terminal handoff

YOU ARE CONTINUING CHAPTER-2 ROOT P: Gate-0 Diagnostic Evaluation Architecture.

This is one bounded execution slice under an already approved architecture and orchestration plan. It is NOT permission to execute the whole Root-P program in one session.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Assigned branch:
`planning/chapter2-empirical-program-20260925-v1/root-p-gate0-diagnostic-protocol`

Frozen 2A anchor:
`e292e4ea966526a2ceec974454e26c40435f6f1f`

Read-only planning branch:
`planning/chapter2-chatgpt-first-empirical-program-v1`

Binding design blob:
`bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`

Binding orchestration-plan blob:
`50fda6c9870591238fd9131deb7bef1f8e3753fa`

Binding prompt-decomposition blob:
`5a4f6a0e664d50c7d5808c5f33654fd026f10e73`

The assigned remote branch MUST descend from the frozen anchor `e292e4ea966526a2ceec974454e26c40435f6f1f`. Before work, verify the prior stage receipt exists at `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/05-falsification-interface-independence.json` with `status=COMPLETE`. If the prior receipt is absent/incomplete, return `STAGE_BLOCKED_PREREQUISITE` and stop. Do not guess or reconstruct prior-stage conclusions from chat memory.

## 1. SUPERPOWERS ROUTING

Use `@superpowers` as trigger-based methodology.

This stage executes an approved slice; do NOT reopen the master architecture merely because brainstorming exists.

Use:
- `using-superpowers` to select applicable skills;
- `brainstorming` only if this stage exposes a genuinely new slice-local scientific/design choice not already settled by the master design/plan;
- `systematic-debugging` if repository state, prior artifacts, or requirements contradict each other unexpectedly;
- `verification-before-completion` before any completion claim.

Do not mechanically invoke every skill.
Do not use TDD for pure Markdown/JSON scientific design unless you introduce executable validation/code, which this 2A stage normally should not do.

## 2. AUTHORITY

The owner's launcher for THIS prompt authorizes only Stage 06 work on Root P.

Writable root family:

- `docs/chapter2/2a/gate0/**`

Writable stage/orchestration state:
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/**`

Everything else is READ-ONLY.

Especially prohibited:
- `src/**`;
- Chapter-1 product `schemas/**` and `tests/**`;
- sibling P/Q/R/S/T branches;
- the 2A convergence branch;
- canonical main;
- provider/model calls;
- model/checkpoint downloads;
- protected/archive media;
- scored empirical execution;
- production render/export;
- Gate promotion.

Do not rebase this root onto newer `main`. 2A is intentionally frozen to its immutable anchor.

## 3. STAGE MISSION

Re-read Root P as one scientific protocol, eliminate internal contradictions, and produce its immutable 2A terminal handoff for coordinator convergence.

The purpose of this slice is to make one coherent durable advance, not to finish later stages early.

## 4. REQUIRED WORK

1. Read all five prior stage receipts and all Root-P artifacts from the assigned branch; do not rely on chat summaries.
2. Check terminology, estimands, denominator, missingness, exclusions, leakage controls, decision states, and JSON/Markdown equivalence end to end.
3. Search for unresolved placeholder markers and interface-specific frozen-core leakage.
4. Produce a compact open-conflict list specifically for 2A convergence, without editing T or sibling roots.
5. Write final handoff with base anchor, terminal artifact paths/blob IDs, verification results, convergence conflicts, deferred interface bindings, and explicit no-empirical-activity statements.

## 5. REQUIRED OUTPUTS THIS STAGE

- `docs/chapter2/2a/gate0/GATE0_DIAGNOSTIC_PROTOCOL.md`
- `docs/chapter2/2a/gate0/GATE0_PREREGISTRATION_CONTRACT.json`
- `docs/chapter2/2a/gate0/GATE0_FALSIFICATION_MATRIX.md`
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/handoff.json`

Also create/update the stage receipt:

`.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/06-final-reconciliation-handoff.json`

The receipt MUST contain at least:

```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-p",
  "stage": "06",
  "stage_slug": "final-reconciliation-handoff",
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

Do not attempt to place the SHA of the receipt's own commit inside the receipt.

## 6. DESIGN-STATE DISCIPLINE

Every material protocol decision introduced or modified in this stage must be classifiable as exactly one of:

- `FROZEN_SCIENTIFIC_CORE`
- `DEFERRED_INTERFACE_BINDING`
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`

Do not freeze final Python symbols, CLI commands, class names, schema paths, or current I/J/K/L/M implementation details as scientific requirements.

If a current implementation detail is useful background, label it explicitly non-binding.

## 7. ADVERSARIAL SELF-CHECK

1. Can the coordinator consume this handoff without reading the chat transcript?
2. Does Root P claim any diagnostic outcome? It must not.
3. Is every remaining cross-gate question explicit rather than silently resolved?

Additionally scan this stage's changed files for:
- unresolved placeholder markers;
- claims of real observation;
- provider/model activity;
- protected-media activity;
- exact API bindings that belong in 2B.

Resolve or explicitly record every finding before claiming the stage complete.

## 8. DURABILITY / VERIFICATION

Before terminal response:

1. fetch the assigned remote root branch;
2. verify the branch still descends from `e292e4ea966526a2ceec974454e26c40435f6f1f`;
3. inspect `git diff --check` or equivalent repository diff validity;
4. verify changed paths are only inside Root-P's authorized families;
5. verify every required Stage-06 output exists and is non-empty;
6. verify the stage receipt says `status=COMPLETE`;
7. use normal non-force push only;
8. fetch/read back and prove local/working candidate equals remote Root-P branch head;
9. separately observe that this stage did not mutate canonical main;
10. invoke `verification-before-completion`.

If this exact stage receipt already exists as COMPLETE when the prompt starts, verify its artifacts and remote durability. If valid, return `STAGE_ALREADY_COMPLETE` rather than duplicating work.

## 9. OWNER-RETURN BOUNDARY

Do NOT return merely for:
- a wording defect;
- an internal protocol inconsistency that can be resolved from binding authority;
- a missing section in a root-owned document;
- a non-blocking open scientific question that can be explicitly classified.

Return early only for:
- anchor/branch authority mismatch;
- a genuine unresolved architecture choice above this root's authority;
- a required write outside Root-P's domain;
- a need for provider/model/protected-media/scored execution;
- irreconcilable conflict in binding repository authority.

## 10. TERMINAL RESPONSE

Return compactly:

```
STATUS=<STAGE_COMPLETE | STAGE_ALREADY_COMPLETE | blocker status>
PROGRAM_ID=chapter2-empirical-program-20260925-v1
ROOT_ID=root-p
STAGE=06
STAGE_SLUG=final-reconciliation-handoff

REMOTE_BRANCH=planning/chapter2-empirical-program-20260925-v1/root-p-gate0-diagnostic-protocol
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

STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/06-final-reconciliation-handoff.json
NEXT_SAFE_ACTION=OWNER_COORDINATOR_REVIEW_ROOT_P_TERMINAL; DO_NOT_RUN_CONVERGENCE
```

This is the terminal Root-P 2A slice. After stage verification, reconcile the full root artifact set, write the canonical root handoff at `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/handoff.json`, and stop. Do not perform 2A convergence; that is coordinator-owned.
