# Common Goal Runtime Contract V1

This contract is consumed by all Remaining-Work Rolling-Frontier launchers.

## Execution model

- Each top-level Goal is finite and owns one declared outcome.
- Use Superpowers as trigger-based workflows. Always begin with `using-superpowers`; use `systematic-debugging` before fixes, TDD for behavior changes, `requesting-code-review` before integration/freeze, `receiving-code-review` before applying review findings, and `verification-before-completion` before success claims.
- Nested delegation is NOT required. Use a flat ROOT -> many SUBAGENTS model.
- The ROOT is scheduler/control plane; do not make it personally perform every independent investigation.
- Dispatch only genuinely independent lanes. Give each child a precise scope, evidence expectations, and unique write ownership.
- Close/recycle terminal child agents when the runtime permits it. A missing explicit close primitive is not a blocker.

## Repository truth and stale-state handling

Before any current-state claim or write:
1. fetch relevant remote refs;
2. verify the exact governing authority/spec/plan;
3. compare expected and observed heads;
4. classify any difference before proceeding.

Do not treat an agent report as repository truth.

For a pinned commit/path, canonical content identity is the Git commit-tree object:
`git rev-parse '<COMMIT>:<PATH>'`
cross-checked with `git ls-tree` if useful.

A raw filesystem SHA-1/SHA-256 never overrides the commit-tree blob identity.

Unexpected remote movement on a writer branch is a real stale/divergence condition. Local filesystem hashing differences alone are not.

## Git/worktree ownership

- Every top-level writer Goal uses an isolated worktree/branch or the exact pre-existing owned branch named by its launcher.
- Never write into another Goal's worktree.
- One writer owns each path within a Goal at a time.
- Same-file changes across isolated top-level Goals are allowed only if the capability split is intentional and later convergence is recorded.
- No hard reset, git clean, force push, reflog expiry, branch/worktree destruction, or recovery-object pruning.
- Canonical main is never mutated unless a later explicit owner integration decision says so.

## Failure and Problem model

Ordinary failure does NOT automatically terminate a Goal.

Flow:
failure -> preserve evidence -> systematic debugging -> root-cause hypothesis -> bounded repair -> RED/fix/GREEN where applicable -> independent review -> RESOLVED or DEFERRED -> continue unaffected READY frontier.

Default same-root-cause repair budget: three evidence-supported remediation generations.

Do not count as remediation generations:
- bootstrap/collection/environment failure before the intended behavior executes;
- stale-input refusal;
- harness/tool failure unrelated to product behavior.

A Problem may be DEFERRED only with:
- exact evidence;
- affected scope;
- severity/blocking classification;
- dependent nodes parked;
- reconsideration trigger.

`GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS` is truthful only if the declared capability works and no unresolved GOAL_BLOCKER or critical source/evidence/security/integrity defect is hidden.

## Resource policy

Logical concurrency does not expand heavy-resource concurrency.

Treat heavy local/model/FFmpeg execution as max one unless current accepted policy proves otherwise.

When a heavy step is needed:
- verify the current resource/lease policy;
- if exclusive use cannot be established, continue non-heavy READY work;
- park the heavy node truthfully rather than silently running concurrently.

Serialize shared worktree/ref administration, shared environment mutation, and canonical integration.

## Authority and safety

Never infer permission for:
- protected/archive media;
- provider/cloud calls;
- model downloads;
- network egress;
- production render/export;
- Gate promotion;
- canonical-main integration.

Source media remains immutable absent explicit approved policy.

No new dependency installation or environment mutation unless the Goal's current authority explicitly permits it.

## Evidence and time semantics

Canonical evidence classes:
- MEASURED
- MATCHED
- VISUALLY_OBSERVED
- AUDIO_OBSERVED
- EDITORIAL_INFERENCE

`NOT_OBSERVED` is a state/availability marker, not an evidence class.

Do not silently upgrade evidence strength.

Exact temporal work uses source-native PTS/timebase evidence.
Never infer VFR frame positions as seconds multiplied by nominal FPS.
Semantic/provider/model timestamps remain candidate evidence until deterministic refinement.

## Review and verification

- Every behavior-changing task requires TDD unless the governing frozen plan explicitly documents an equivalent approved test sequence.
- Fresh task review follows each materially independent task when practical.
- Fresh whole-candidate review precedes freeze.
- Review findings are hypotheses until reproduced/verified.
- No success/completion claim without fresh verification evidence.

## Terminal response

Return a compact handoff:
- terminal state;
- branch/head;
- important candidate/evidence SHAs;
- tests/verification summary;
- unresolved Problem IDs;
- contract deltas;
- exact next dependency/entry condition.

Do not paste full ledgers into chat when durable artifacts exist.
