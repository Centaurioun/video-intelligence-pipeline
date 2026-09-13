# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Latest reconciliation:** `docs/audits/2026-09-13-deepseek-harness-four-gate-executor-reconciliation.md`

---

## 1. Current Preferred Orchestration

The active orchestration remains **Hierarchical Continuous Parallelism** under one repository/remote, one admin worktree, and four isolated Gate worktrees/controller branches.

Approved four-Gate design authority:

`design/four-gate-portfolio-orchestration-20260913@e69832477313c65e5ddd78e611d2eed4f5d78746`

Bootstrap evidence branch:

`portfolio/bootstrap-v1@369e8a6b141b36c81b947e406b00676987553aa4`

Executor amendment:

`docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`

Preferred active Gate executor:

`DEEPSEEK_HARNESS`

Governance is executor-agnostic: repository authority, exact Gate/dependency SHAs, evidence classes, resource leases, and Gate scope control behavior. Codex is retained for bounded admin synchronization, fallback/recovery, and separately authorized verification, but must not be a simultaneous writer with Harness on the same Gate branch.

---

## 2. Stable Local Topology

```text
/Users/yusuf/Repos/video-intelligence-pipeline          # admin/canonical/reconciliation
/Users/yusuf/Repos/video-intelligence-pipeline-gate0    # Gate 0
/Users/yusuf/Repos/video-intelligence-pipeline-gate1    # Gate 1
/Users/yusuf/Repos/video-intelligence-pipeline-gate2    # Gate 2
/Users/yusuf/Repos/video-intelligence-pipeline-gate3    # Gate 3
```

No executor transition creates additional permanent worktrees. Temporary child writer worktrees are permitted only when a Gate controller needs filesystem isolation, and must be removed safely after integration and remote durability verification.

---

## 3. DeepSeek Harness Controller Pattern

Canonical controller profile:

`docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`

Resource policy:

`docs/portfolio/portfolio-v1/resource-policy-v2.yaml`

Activation plan:

`docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md`

The root Harness agent is primarily:

`CONTROLLER -> SCHEDULER -> INTEGRATOR -> VERIFIER`

It should keep its live context deliberately bounded and use durable repository evidence as project memory. Substantial independent work should be delegated to separate-context children when capability preflight passes and delegation is useful.

Child prompts must be self-contained and bind exact authority/dependency SHAs. One-shot children are preferred for bounded tasks; continuable children are reserved for genuine ordered follow-up. Read-only children may share a Gate worktree. Writer children require exclusive path ownership or isolated temporary child worktrees. The parent Gate controller owns integration.

---

## 4. Durable Goal Semantics

Each Gate root Harness session uses at most one active durable Goal.

The Goal is NOT “finish the Gate at any cost.” It means:

> Advance this Gate to the highest scientifically defensible, currently authorized, dependency-safe maturity state; execute genuine READY work; stop cleanly when the current frontier is exhausted or remaining work is gated.

Allowed frontier outcomes:

- `GOAL_COMPLETE_CURRENT_FRONTIER`
- `GOAL_PARKED_UPSTREAM_DEPENDENCY`
- `GOAL_BLOCKED_AUTHORIZATION`
- `GOAL_BLOCKED_TECHNICAL`
- `GOAL_NEEDS_ARCHITECTURE_REVIEW`

A parked/blocked state is valid. Do not invent speculative work to keep an autonomous Goal active.

A Goal records durable objective/completion state; it does not itself guarantee repeated scheduling. The controller must verify automatic goal-round continuation capability separately before claiming autonomous continuation. Subagent capability must likewise be positively observed before relying on child delegation.

---

## 5. Controller Ownership / Current Refs

Current Gate controller refs:

- Gate 0: `controller/gate0/portfolio-v1@8afddd32702ccc2ac510e7c393872704651a5425`
- Gate 1: `controller/gate1/portfolio-v1@4aae6351fc837d1fd44c03a3776ac2259d6e085b`
- Gate 2: `controller/gate2/portfolio-v1@89ae0cf5c1feaaecc7b59434860d7f6f6e11f460`
- Gate 3: `controller/gate3/portfolio-v1@1d3a89bb21d9a3785458c80e10667e8e46e647cb`

Each `COORDINATOR_STATE.md` now declares DeepSeek Harness the preferred active executor and Codex the non-co-writer admin/fallback executor.

One Gate branch has exactly one active writer-controller identity at a time.

---

## 6. Gate States / Parallel Maturity Ceilings

### Gate 0 — Diagnostic Retrieval

Maturity: `M3_SYNTHETIC_READY`.

Execution base: `865c55c30147eb5320a80b70344f6201f98332f8`.

Current state: `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

Immediate frontier: architecture/evidence-semantics review before any further Stage-B remediation.

### Gate 1 — Representation / Capability Benchmark

Maturity: `M1_CONTRACTED`.

No benchmark/model/provider winner has been observed. Reversible benchmark contracts/adapters/synthetic fixtures/metrics/registry/reporting work may be planned when separately authorized. Winner selection remains evidence-gated.

### Gate 2 — Reliability / Scale

Maturity: `M1_CONTRACTED`.

No measured reliability/scale deficit has justified infrastructure adoption. Reversible failure-injection/recovery/idempotency/capacity-measurement preparation may be planned; do not preselect Redis/Kafka/vector-service/durable-scheduler mechanisms.

### Gate 3 — Editing / QC

Maturity: `M1_CONTRACTED`.

Synthetic source-native PTS refinement, edit-decision/edit-plan schema, render/QC/versioning preparation may be planned when separately authorized. Protected-media editing/export remains prohibited.

---

## 7. Portfolio-v1 Resource / Scheduling Policy

Changing executor does not widen resources.

Current policy:

- four logical Gate controllers;
- max simultaneous candidate-writer Gate controllers: `2`;
- heavy model/FFmpeg/local-runtime execution: max `1` without new accepted measurement;
- canonical integration budget: `1`;
- Git worktree administration serialized;
- one active writer controller per Gate branch;
- shared-contract refs immutable during the current epoch;
- cross-Gate dependencies bind exact milestone/receipt SHAs;
- writer expansion follows measured ramp `2 -> 3 -> 4` only if accepted milestone throughput improves without unacceptable contention/rework.

Research/review subagents may scale adaptively where work is genuinely independent and resource-light. Logical child count never expands heavy-execution authority.

---

## 8. Gate-0 Stage-B Next Decision

Do not begin another broad Stage-B remediation.

The next Gate-0 coordinator task remains a narrow architecture/evidence-semantics review answering:

> What exact security property is the provider-shaped probe required to prove, and what evidence class is sufficient without silently weakening the approved no-egress boundary?

Any PASS-contract change requires explicit architecture approval before implementation.

---

## 9. Activation Sequence

1. Run one bounded admin Codex synchronization task against `/Users/yusuf/Repos/video-intelligence-pipeline`.
2. Fetch and non-destructively synchronize the admin worktree plus Gate0–3 controller worktrees to their exact remote heads.
3. Verify the DeepSeek amendment/profile/resource-policy/activation-plan files from canonical `origin/main`.
4. Start no Gate implementation in the sync task.
5. Open four fresh ChatGPT coordinator conversations, one per Gate.
6. Each ChatGPT coordinator verifies current authority and outputs a self-contained DeepSeek Harness root-controller prompt including the Gate durable Goal, subagent policy, authority/dependency SHA rules, terminal frontier states, and capability preflight.
7. DeepSeek Harness becomes the preferred active writer controller for that Gate only after capability preflight succeeds.

No new permanent worktrees are required.

---

## 10. Preservation / Prohibited Scope

Preservation refs and scientific invariants remain unchanged.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference or provider transport; model download/change; Linux preservation mutation; Network Extension/system filtering; entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
