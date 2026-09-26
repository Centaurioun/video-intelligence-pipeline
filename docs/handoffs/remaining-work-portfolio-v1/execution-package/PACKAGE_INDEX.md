# Remaining-Work Execution Package Index V1

Parent design:
`docs/superpowers/specs/2026-09-27-remaining-work-rolling-frontier-design.md`

Formal plan:
`docs/superpowers/plans/2026-09-27-remaining-work-rolling-frontier-execution-plan.md`

Common contract:
`docs/handoffs/remaining-work-portfolio-v1/execution-package/COMMON_GOAL_RUNTIME_CONTRACT_V1.md`

Six-Cycle matrix:
`docs/handoffs/remaining-work-portfolio-v1/execution-package/EPOCH_REFINEMENT_MATRIX_V1.md`

## Activation classes

- **RUNNABLE_AFTER_FRESH_PREFLIGHT:** concrete current Goal; may launch when pinned refs/authority still match.
- **DORMANT_CONDITIONAL:** prepared template; must not launch until entry predicates are verified and placeholders/current facts are bound.
- **PLANNING_ONLY:** may produce planning/report artifacts but cannot implement product behavior.

## Epoch 1 — RUNNABLE_AFTER_FRESH_PREFLIGHT

- `epoch1/GOAL_O_ROOT_O_RECERT001_COMPLETION_V1.md`
- `epoch1/GOAL_G0R_GATE0_V7_RECOVERY_CONTINUATION_V1.md`
- `epoch1/GOAL_C_CURRENT_CANDIDATE_CONVERGENCE_ANALYSIS_V1.md`

These three are intended to run concurrently, subject to heavy-resource serialization.

## Epoch 2 — DORMANT_CONDITIONAL / PLANNING_ONLY

- `epoch2/GOAL_E2_FRONTIER_RECOMPUTE_V1.md`
- `epoch2/GOAL_E2_ROOT_O_FRESH_RECERTIFICATION_TEMPLATE_V1.md`

## Epoch 3 — DORMANT_CONDITIONAL

- `epoch3/GOAL_E3_PARALLEL_CAPABILITY_WAVE_ACTIVATOR_V1.md`
- `epoch3/GOAL_S1_VIPFVS_PERSISTENT_INDEX_OPERATIONAL_INTEGRITY_TEMPLATE_V1.md`
- `epoch3/GOAL_S2_GENERATED_REAL_SOURCE_EDITORIAL_QC_E2E_TEMPLATE_V1.md`
- `epoch3/GOAL_GENERIC_READY_CAPABILITY_ROOT_TEMPLATE_V1.md`

## Epoch 4 — DORMANT_CONDITIONAL

- `epoch4/GOAL_E_CONVERGENCE_ANALYSIS_TEMPLATE_V1.md`
- `epoch4/GOAL_F_RESOLUTION_DESIGN_TEMPLATE_V1.md`
- `epoch4/GOAL_G_CHALLENGE_ADJUDICATION_TEMPLATE_V1.md`
- `epoch4/GOAL_H_REMEDIATION_EXECUTION_TEMPLATE_V1.md`
- `epoch4/GOAL_I_INTEGRATION_TEMPLATE_V1.md`

## Epoch 5 — DORMANT_CONDITIONAL / AUTHORIZATION-GATED

- `epoch5/GOAL_GATE0_DIAGNOSTIC_OUTCOME_TEMPLATE_V1.md`
- `epoch5/GOAL_GATE1_CAPABILITY_OUTCOME_TEMPLATE_V1.md`
- `epoch5/GOAL_GATE2_RELIABILITY_SCALE_OUTCOME_TEMPLATE_V1.md`
- `epoch5/GOAL_GATE3_PROTECTED_PRODUCTION_TEMPLATE_V1.md`

## Successor handoff

- `docs/handoffs/remaining-work-portfolio-v1/CHATGPT_SUCCESSOR_HANDOFF_V1.md`
- `docs/handoffs/remaining-work-portfolio-v1/HANDOFF_MANIFEST.json`

The successor ChatGPT must verify GitHub before using any current-state claim and may revise Epoch-2–5 dormant launchers when Epoch-1 evidence changes their assumptions.
