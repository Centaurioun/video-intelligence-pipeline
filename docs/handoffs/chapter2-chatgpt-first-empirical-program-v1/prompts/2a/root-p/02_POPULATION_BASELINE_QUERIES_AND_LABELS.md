@superpowers

# CHAPTER 2A — ROOT P — STAGE 02
## Population, baseline, queries, and relevance labels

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

The assigned remote branch MUST descend from the frozen anchor `e292e4ea966526a2ceec974454e26c40435f6f1f`. Before work, verify the prior stage receipt exists at `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/01-bootstrap-scope-question.json` with `status=COMPLETE`. If the prior receipt is absent/incomplete, return `STAGE_BLOCKED_PREREQUISITE` and stop. Do not guess or reconstruct prior-stage conclusions from chat memory.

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

The owner's launcher for THIS prompt authorizes only Stage 02 work on Root P.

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

Freeze the scientific population/evaluation-unit model and fairness rules for metadata-baseline versus semantic retrieval comparison.

The purpose of this slice is to make one coherent durable advance, not to finish later stages early.

## 4. REQUIRED WORK

1. Define the conceptual sampling frame and evaluation unit without choosing current repository API objects. Distinguish source/video, query, candidate/result, and human judgment units.
2. Define the transparent metadata baseline semantically: what information may be used, what information is forbidden, and how baseline coverage/failure is represented.
3. Define the semantic arm semantically without selecting a model/provider or final representation implementation.
4. Define a query taxonomy broad enough to represent useful-moment discovery in dance/ballet/music/performing-arts footage, including query-family stratification and rules preventing outcome-driven query selection.
5. Define human relevance/usefulness labeling: reviewer question, allowed label states, ambiguity handling, reviewer provenance, and blinding/leakage rules.
6. Define split/held-out principles and anti-leakage boundaries. Do not invent exact corpus files or protected-media samples.

## 5. REQUIRED OUTPUTS THIS STAGE

- `docs/chapter2/2a/gate0/GATE0_DIAGNOSTIC_PROTOCOL.md`

Also create/update the stage receipt:

`.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/02-population-baseline-queries-labels.json`

The receipt MUST contain at least:

```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-p",
  "stage": "02",
  "stage_slug": "population-baseline-queries-labels",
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

1. Is the baseline unfairly deprived of metadata it would legitimately have in the real archive?
2. Could query selection be changed after seeing retrieval results without being detected? Add version/freeze rules.
3. Could reviewer labels leak model identity or candidate ordering in a way that biases judgments? Add controls.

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
5. verify every required Stage-02 output exists and is non-empty;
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
STAGE=02
STAGE_SLUG=population-baseline-queries-labels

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

STAGE_RECEIPT=.orchestration/chapter2-empirical-program-20260925-v1/goals/root-p/stages/02-population-baseline-queries-labels.json
NEXT_SAFE_ACTION=WAIT_FOR_OWNER_TO_SEND_STAGE_03
```

After this stage is durable, STOP. Do not execute Stage 03 or any later stage until the owner sends the next launcher.
