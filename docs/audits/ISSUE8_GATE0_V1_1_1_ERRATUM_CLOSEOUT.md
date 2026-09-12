# Issue #8 — Gate-0 v1.1.1 erratum and plan closeout

## Scope and authority

This record covers only GitHub Issue #8 in `Centaurioun/video-intelligence-pipeline`:
the narrow discovery-authorization/policy erratum and the five residual Issue
#7 plan blockers. It authorizes no implementation execution, production code,
tests, fixtures, schemas, real media, model downloads, provider requests,
cloud egress, or later gates. Issue #7 remains historical evidence.

Start synchronization completed with a non-destructive fetch and fast-forward:

- pre-fetch local SHA: `e8994ba5c28f492e93d3762267940a6e553ccd50`
- fetched `origin/main`: `018bf7f4fbeb450dc8d49e0366eeb56c0bddc56c`
- synchronized base: `018bf7f4fbeb450dc8d49e0366eeb56c0bddc56c`
- pre-existing untracked paths preserved: `.agents/`, `video-intelligence-pipeline-prompt.md`
- run-ledger checkpoint: `585b635084a624d278444d87f37466ac46512e95`

## Canonical remediation

Added `docs/implementation-spec-v1.1.1-erratum.md` as the narrow normative
overlay and updated `docs/INDEX.md` and
`docs/plans/2026-09-12-gate0-implementation.md`. The remediation closes the
five Issue #7 blockers by making the following single-valued:

1. `policy_decisions.jsonl` is the sole serialized owner of every
   `PolicyDecision`; discovery authorization rows contain only scalar IDs.
2. One T02 discovery decision covers the complete ordered multi-revision
   inventory scope; both discovery envelopes and every authorization row use
   that ID, with cross-file FK validation before atomic publication.
3. `PolicyUseContext` carries a closed purpose and uses the identity
   operation-to-purpose map; discovery cannot authorize processing, cache, or
   projection reads.
4. T08 has an exact `evaluate --review-input <path>` invocation and denial/error
   behavior; repeat has exact mode, predecessor, and frozen-digest bindings.
5. T08 owns `metrics.json`; its `report` substage alone publishes
   `gate_decision.md` under the named Gate-0 study-owner authority.

The remediation is documentation-only and does not add a stage, capability,
artifact, runtime dependency, or implementation file.

## Parallel review/certification evidence

The dispatch correction was verified with one native `collaboration.spawn_agent`
canary before the review wave. The canary used an isolated worktree, wrote and
committed `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/canary.md`,
and reported effective `gpt-5.6-luna` / `medium` settings. The prior Codex App
`create_thread` failure is retained as historical diagnosis only; it is not the
current dispatch path.

All twelve Issue #8 review lanes then ran concurrently from frozen SHA
`13204e2b1bbca8e284dc148d344bb98f3fc5d3fe` through the native mechanism. Their
durable memos are preserved under
`docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/` and the run ledger
records each disposition. The union found one P0/P1 plan contradiction and
several directly dependent authority/CLI/purpose gaps; those are addressed in
the single documentation remediation below. No production/runtime/test work
was started.

## Static verification boundary

The repository currently contains no Gate-0 implementation verifier or runtime
test tree; those are explicitly prohibited in this task. Static checks for this
closeout include the tracked-file/scope review, exact artifact-count and
owner-language searches, stale embedded-decision/reference searches, CLI and
purpose-contract searches, secret audit, and `bash scripts/verify-workspace.sh`.
The first certification wave found two documentation-only blockers: T02's
atomic publication set did not name the sole policy owner, and the plan called
the policy file T04-owned. Both were corrected in the bounded follow-up pass;
the closeout audit and index were also refreshed against the native-dispatch
ledger.
Runtime policy enforcement, schema execution, fixture execution, media,
network isolation, and model feasibility remain `NOT_OBSERVED`.

## Disposition

The documentation remediation and bounded follow-up are present. The native
dispatch canary and twelve-lane discovery wave are evidenced, and the first
certification wave produced two actionable documentation blockers that were
integrated once. The final three-lane certification wave then passed the
interfaces and policy surfaces; the process lane's stale-snapshot observations
were corrected in this audit and the index. Runtime enforcement remains
`NOT_OBSERVED` by authorization.

## Verdict

`GATE0_V1_1_1_ERRATUM_AND_PLAN_READY_FOR_USER_EXECUTION_APPROVAL`

Repository synchronization state is reported separately after the end-of-turn
fetch/push gate. The final local/remote SHA equality and pushed-state verifier
result are recorded in the Issue #8 run ledger after that gate.
