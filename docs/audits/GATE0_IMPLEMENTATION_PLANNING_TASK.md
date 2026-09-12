# Gate-0 Implementation Planning Task Contract

**Authorization:** explicit user approval for implementation planning only.  
**No execution authority:** production implementation, real-archive processing,
model downloads, provider requests, cloud egress, VDF, editing/export/rendering,
and later gates remain prohibited.

## Governing order

1. `.agents/skills/video-intel-orchestrator/SKILL.md`
2. `AGENTS.md`
3. `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
4. `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
5. `docs/implementation-spec-v1.1.md`
6. `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
7. `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
8. `docs/architecture/CANONICAL_CONTRACTS.md`
9. `docs/architecture/ASTRA_DECISION_REGISTER.md`
10. `docs/INDEX.md`

## Required method

Invoke `superpowers:writing-plans` and follow its current skill file. This task
produces an implementation plan only. Do not write production code or tests.

Use the repository-local `$video-intel-orchestrator` as coordinator. All spawned
children MUST be explicitly pinned to Luna Medium and follow the repository
subagent lane protocol: isolated worktree/branch, durable lane memo, compact
pointer handoff, main-agent-only integration, explicit disposition, and closure.

Before substantive work or any child spawn, execute the start-of-turn gate in
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`: inspect status, preserve
pre-existing user state, fetch/prune, safely converge canonical `main` with
`origin/main`, and record the exact base SHA. If safe convergence is blocked,
do not spawn children or proceed from a stale/ambiguous base.

Create a run ledger before spawning children:

`docs/agent-runs/<run_id>/ledger.md`

Each child writes only:

`docs/agent-runs/<run_id>/lanes/<lane_id>.md`

plus any explicitly assigned lane artifact. Review lanes do not edit canonical
planning files. Candidate-write lanes require exclusive path ownership.

## Planning output

The primary plan should follow the naming/location convention required by the
current `writing-plans` skill (normally `docs/plans/YYYY-MM-DD-<feature>.md`).
It must be executable by a later implementation session without reopening
architecture.

The plan must include:

- exact module/file paths and ownership boundaries;
- exact test/fixture/schema paths;
- task dependencies and a safe execution order;
- test-first/TDD sequence for every behavior-changing implementation task;
- commands to establish RED, implement GREEN, and run regression verification;
- exact Gate-0 CLI/artifact/schema responsibilities;
- identity/provenance/policy/egress/retention obligations;
- rational 2-FPS/VFR-safe sampling and deterministic ranking obligations;
- synthetic fixture and oracle requirements;
- no-network/no-provider and secret-scan verification;
- rollback/failure/retry/repeatability checks;
- explicit stop conditions and acceptance criteria;
- bounded task sizes suitable for fresh implementation agents;
- integration/checkpoint strategy and final verifier expectations.

Do not invent new architecture or widen Gate 0. If the approved specification
cannot be implemented without a new architecture decision, stop and record
`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` rather than guessing.

## Independent planning review lanes

Use independent Luna Medium lanes where useful, for example:

1. module/task decomposition and dependency graph;
2. schema/artifact/identity implementation mapping;
3. FFmpeg/PTS/VFR/sampling and deterministic ranking plan;
4. test/fixture/TDD and failure-injection plan;
5. policy/security/retention/rollback/zero-egress plan;
6. CLI/integration/repeatability/verifier plan.

Children persist detailed findings to lane memos and return only compact pointer
handoffs. The main agent reads details on demand, integrates the canonical plan,
records disposition, then closes each child and cleans up its worktree according
to the lane protocol.

## Six-cycle plan refinement

After the first complete implementation plan, run all six cumulative cycles:

1. architecture/spec fidelity and scope;
2. completeness, dependency ordering, and task granularity;
3. TDD/test/fixture/schema/verifier completeness;
4. temporal/VFR/determinism/repeatability correctness;
5. security/policy/provenance/failure/rollback correctness;
6. implementability, context efficiency, integration, and final polish.

Early PASS never terminates the six-cycle process. If a cycle finds no justified
edit, record a verification pass. Persist a concise plan-review ledger under
`docs/audits/`.

After integration, use a fresh Luna Medium red-team lane on the final plan. Its
central question is: **Could two competent implementation agents follow this
plan and produce materially incompatible Gate-0 systems?** Resolve justified
ambiguity before readiness.

## Completion

Before any readiness claim, invoke `verification-before-completion` and run the
current workspace verifier, documentation integrity checks, secret checks, and
lane/ledger integrity checks. Then execute the end-of-turn synchronization gate:
finish/park and close child lanes, verify authorized changes, commit them, fetch
again for remote-race detection, push `main` only as a safe fast-forward without
force, fetch/compare again, require local `HEAD == origin/main`, and run the
pushed-state verifier (`bash scripts/verify-workspace.sh --require-pushed` when
applicable).

If synchronization cannot complete safely, preserve all work and report an
explicit `SYNC_BLOCKED_<reason>` state rather than claiming a clean completion.

Report the final plan path, run ledger, child lanes/model settings, six-cycle
record, red-team result, files changed, final SHA, start/final sync evidence,
remaining prerequisites, and exactly one plan verdict:

`GATE0_IMPLEMENTATION_PLAN_READY_FOR_EXECUTION_REVIEW`

or

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`

Also report the repository turn state as `SYNCED` or `SYNC_BLOCKED_<reason>`.

Even the first plan verdict does not authorize implementation. A separate explicit
user approval is required before code/test implementation begins.
