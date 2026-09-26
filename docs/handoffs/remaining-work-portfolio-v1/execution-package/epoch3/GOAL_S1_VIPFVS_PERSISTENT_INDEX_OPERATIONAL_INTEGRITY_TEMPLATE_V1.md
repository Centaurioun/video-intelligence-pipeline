# Epoch 3 Template — S1 VIP-FVS / Persistent-Index Operational Integrity V1

**Activation:** DORMANT_CONDITIONAL

## Required activation bindings

The invocation must supply and Git must verify:
- `BASE_SHA`
- `EXECUTION_BRANCH`
- `AUTHORITY_REF`
- exact `WRITE_PATHS` / allowed globs
- terminal Root-O candidate/recertification disposition required by the current frontier

If any binding is absent, stale, or not authority-backed:

`S1_BLOCKED_ACTIVATION_BINDING`

## Mission

Close the owner-approved operational/persistence residuals on the frozen post-Root-O authority contract without reopening Root-O authorization semantics unless a newly reproduced Problem and explicit authority require it.

Candidate topics, only if still live at activation:
- manifest-relative source identity/path binding;
- DEF-8 negative-control weakness;
- strict-xfail persistent-index defects;
- short-vector append;
- mirror-failure asymmetry;
- sibling-guard TOCTOU;
- late-refusal/generation recovery;
- non-hermetic generated-media integration test behavior.

Do not assume every historical item remains open.

## Execution

Use flat subagents for independent:
- Problem/status revalidation;
- path/identity;
- persistence transaction/recovery;
- negative-control/xfail;
- hermeticity;
- adversarial review.

One writer owns overlapping persistence/CLI surfaces.

Use TDD and systematic debugging.

Preserve the frozen Root-O authority behavior as a regression contract.

No model/provider/protected/archive workload is implied.

## Problem behavior

Up to three evidence-supported repair generations per load-bearing root-cause family.
Defer only non-goal-blocking residuals with triggers; continue unrelated READY work.

## Six cycles

1. fresh Problem/ref status;
2. exact authority/write ownership;
3. persistence/recovery falsification;
4. Root-O regression/nonweakening;
5. broad verification/resource discipline;
6. candidate durability + convergence-delta review.

## Success

`S1_OPERATIONAL_INTEGRITY_CANDIDATE_READY`

Return exact candidate/evidence heads, resolved/deferred Problems, contract deltas, and convergence requirements.
