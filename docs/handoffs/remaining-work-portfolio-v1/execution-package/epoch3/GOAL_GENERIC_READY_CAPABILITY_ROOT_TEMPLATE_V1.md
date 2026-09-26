# Epoch 3 Template — Generic READY Capability Root V1

**Activation:** DORMANT_CONDITIONAL

This template may be instantiated only by an owner-approved Epoch-3 wave activator.

## Required bindings

Bind and verify:
- `GOAL_ID`
- `CAPABILITY_OUTCOME`
- `BASE_SHA`
- `EXECUTION_BRANCH`
- `AUTHORITY_REF`
- exact `WRITE_PATHS`
- `PARALLEL_CLASS`
- prerequisites;
- shared contracts;
- heavy-resource class;
- acceptance evidence;
- terminal states.

Unbound template tokens are a hard refusal:

`GENERIC_ROOT_BLOCKED_UNBOUND_TEMPLATE`

## Runtime behavior

Read the common Goal runtime contract.

Use flat subagents for genuinely independent work.
Use TDD/systematic debugging/review/verification.
Ordinary failures are remediated or durably deferred; unrelated READY work continues.

Do not widen authority.
Do not mutate another Goal's worktree.
Do not auto-integrate to main.

## Required six-cycle refinement

1. freshness/base;
2. coverage/outcome;
3. dependency/overlap;
4. authority/shared contracts;
5. throughput/resources;
6. adversarial completion review.

## Completion

Use the bound Goal's exact terminal vocabulary.
Always return candidate/evidence heads, Problems, contract deltas, verification, and convergence implications.
