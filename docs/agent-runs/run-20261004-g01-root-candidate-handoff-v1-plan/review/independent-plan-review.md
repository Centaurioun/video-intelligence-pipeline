# G01 Root Candidate Handoff v1 Implementation Plan — Independent Review

**Run:** `G01-ROOT-CANDIDATE-HANDOFF-V1-OWNER-APPROVAL-AND-IMPLEMENTATION-PLAN`
**Design baseline:** `de3b14b7a960595900216f35f309b6670b88e848`
**Final reviewed plan commit:** `cb818bf80107f45f1fd89f2f392aa9bf9d7de853`
**Final reviewed plan SHA-256:** `6df582ffe8fc4bcc972783103250ca93197d875831fed5e95fc6772114bc07fb`
**Review mode:** independent, read-only, isolated worktree
**Reviewer model/reasoning requested:** `gpt-6-luna` / `medium`

## Review round 1 — `G01-PLAN-REVIEW-001`

**Disposition:** `NEEDS_CHANGES`

Findings:

1. **Moderate — publication race/crash recovery underspecified.** The initial draft did not name the serialization primitive or define recovery when a handoff commit exists but its controller checkpoint does not. Required correction: specify lock/CAS boundaries and a fail-closed exact-tuple recovery path.
2. **Moderate — missing-root wording ambiguous.** The initial draft described roots without closure as “absent from any valid six-root selection,” which could imply partial selection. Required correction: state that no valid six-root selection/matrix exists until all six exact closures exist and prohibit omission/placeholders.

## Parent correction

The plan now specifies an atomic per-root lock under the Git common directory, a non-force fast-forward compare-and-swap boundary across clones, and recovery only when exactly one published handoff is provably bound to the pending idempotency tuple and prior checkpoint. Ambiguous recovery fails closed. The migration section now explicitly blocks every selection/matrix until all six closures exist and forbids omission, placeholder, synthetic-empty, or partial accepted selection.

## Review round 2 — `G01-PLAN-REVIEW-002`

**Reviewed head:** `cb818bf80107f45f1fd89f2f392aa9bf9d7de853`
**Disposition:** `APPROVE`

The reviewer confirmed the corrected race/crash and missing-root cases and rechecked rollback/branch replacement, ordinal reuse, same-SHA idempotency/reclosure, Problem/delta substitution, stale-base substitution/movement, six-root ambiguity, matrix-v1 and Task8/G02 compatibility, nonexistent-root migration, and authorization/write-domain boundaries. No residual failure case was found against the approved proposal.

## Parent disposition

Accept the review. Both findings were corrected before this disposition. The current plan digest above is the artifact the review approved. This plan remains planning-only; each implementation milestone still requires separate authorization.

## Review round 3 — `G01-PLAN-REVIEW-003`

**Reviewed head:** `da19a5e514141ef0fbf6e2d5809fe4c29a23d645`
**Reviewed plan SHA-256:** `f8ccda1cf0264ed4ed3c7f32e1fc0f60eeec5f82f6c4b3e0b72c5c056a7b313e`
**Disposition:** `APPROVE`

The reviewer confirmed the Task 10 command wording matches the workspace verifier. It noted the high-confidence secret scan uses `git grep --cached`, so its evidence covers the Git index rather than unstaged/untracked worktree content. For the required pre-push check, the task-owned files are staged before running the workspace verifier; no unrelated files are staged.

**Final parent disposition:** Accept. The final plan digest above is the reviewed artifact. Review remains read-only and does not authorize any implementation milestone.
