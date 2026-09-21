# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-21  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Latest reconciliation:** `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`  
**Prior reconciliation:** `docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md`

---

## 0. 2026-09-21 Orchestration / Next-Plan Override

This section supersedes older routine orchestration/topology instructions below where they conflict; those sections remain as historical context.

### Current orchestration

The current preferred working model is **one active project root + milestone-sized rolling-frontier execution**:

`/Users/yusuf/Repos/video-intelligence-pipeline`

Governing execution protocols:

- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`

Codex and DeepSeek consume the same GitHub task packets. A main agent is primarily scheduler / dispatcher / dependency manager / integrator / verifier. Broad milestones should be decomposed into many non-overlapping candidate shards and executed with the highest useful dependency-safe concurrency. Child detail remains file-backed and terminal handoffs are compact.

Every repo-working Goal synchronizes both canonical `main` and its active execution branch at the start and end; coherent integration batches are checkpoint-pushed during long Goals. Canonical main is not automatically merged from execution branches.

Routine certification/recertification is not the default development loop.

### Current executable product state

Functional vertical slice:

`integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

Local semantic implementation readiness:

`integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`

Exact real-media pilot evidence:

`experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`

Reconciled status:

`LOCAL_SEMANTIC_REAL_PILOT_PASS`

See:

`docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`

The bounded one-file pilot demonstrated real local SigLIP indexing/query plus source-native deterministic refinement while preserving source bytes and semantic/non-binding separation. It does not imply Gate promotion or archive-wide quality.

Pilot-discovered real-source fixes live on the experiment branch at `0a1c1a0218643b05d6c3652d1d08ac6d201d7094`; future implementation must include those fixes rather than restarting from the pre-pilot implementation tip alone.

### Next recommended product milestone

Design **Real-Source FVS Integration**.

Target outcome:

`authorized developer-local media -> real local embedding/search -> ranked candidates -> measured source-native refinement -> explicit editorial decision -> versioned edit plan -> non-production render/QC -> digest-bound receipt`

The first design should minimize new architecture: reuse the proven persistent-index real embedding seam, the tested pilot refinement path, and the existing FVS editorial/render-QC/receipt components. The main missing capability is a concrete real-source FVS service/CLI path that composes those already-proven pieces without treating the synthetic service as real authority.

Hard boundaries remain:

- protected/archive media requires separate explicit current authorization;
- production render/export requires separate explicit current authorization;
- provider/cloud/model download remains outside scope unless separately authorized;
- Gate-1 winner selection is not implied;
- Gate-2 promotion is not implied;
- OS-level egress denial remains NOT_OBSERVED.

Do not begin the next implementation from `ca3e1785...` alone if doing so would drop the pilot-discovered parser/model-root fixes; either base on `b1784038...` or integrate `0a1c1a0...` explicitly.

### 2026-09-22 real-source FVS integration disposition

The next-plan frontier has advanced to a bounded local-real, non-production
preview milestone represented on main by the accepted FVS implementation,
source-native measured refinement, explicit editorial/plan boundaries,
authorization-gated preview, independent verifier/QC, digest-bound receipt,
and the autonomous-remediation policy. The current disposition is
`REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS`.

This does not authorize production render/export, protected/archive expansion,
Gate promotion, provider/cloud/model activity, or archive-scale quality claims.
The v4 receipt and diagnostic/failure lineage remain linked in the run records;
technical preview success does not imply visual/audio observation or an
editorial decision.

  
**Ref snapshot:** dated 2026-09-15; re-fetch the Gate controller refs before treating any SHA below as current.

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

Milestone Goals use the bounded autonomous failure-remediation loop defined in
the repository-wide remote-durability protocol. Intermediate failures remain
internal scheduler events: preserve evidence, perform systematic root-cause
investigation, add RED coverage before behavior changes, review and verify the
smallest fix, then retry under a fresh digest-bound attempt authorization.
Standing remediation authority cannot widen source, timing, provider/model,
production/export, destructive, or Gate-promotion scope. Three confirmed
failed generations in one load-bearing area trigger architecture
reconsideration; otherwise the controller continues to the existing hard
boundary or terminal milestone state.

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

Current Gate controller refs (2026-09-15 reconciliation snapshot; Gate-0/1/2 unchanged from 2026-09-13):

- Gate 0: `controller/gate0/portfolio-v1@0ed4ae84fce07aa86d094d4f1e02775e095e93be`
- Gate 1: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`
- Gate 2: `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Gate 3: `controller/gate3/portfolio-v1@af60ab8d42c481dbbd2ecb141f3d130ab16accc1`

Each `COORDINATOR_STATE.md` now declares DeepSeek Harness the preferred active executor and Codex the non-co-writer admin/fallback executor.

One Gate branch has exactly one active writer-controller identity at a time.

---

## 6. Gate States / Parallel Maturity Ceilings

### Gate 0 — Diagnostic Retrieval

Maturity: `M3_SYNTHETIC_READY`.

Execution base: `865c55c30147eb5320a80b70344f6201f98332f8`.

Current state: `STAGE_B_C2_IMPLEMENTATION_PLAN_REVISION_AWAITING_OWNER_APPROVAL` (Stage-B disposition
remains `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no Stage-B
certified candidate exists).

Immediate frontier: owner review/approval of the revised (revision 2) C² implementation plan before
Implementation Phase A. Phase A (Tasks 1–8) is unauthorized pending that approval; Task 9's live signed
App-Sandbox hostname probe requires separate explicit owner authorization. No plan task has been executed.

### Gate 1 — Representation / Capability Benchmark

Maturity: `M3_SYNTHETIC_READY`.

Certified synthetic candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`.

Real benchmark/model/provider winner: `NOT_OBSERVED`. Reversible benchmark preparation may be planned only
when separately authorized; winner selection remains evidence-gated.

Frontier: `PARKED_UPSTREAM_DEPENDENCY` pending an exact validity-bearing Gate-0 terminal milestone/receipt
SHA. The Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8` is never acceptable as that
prerequisite.

### Gate 2 — Reliability / Scale

Maturity: `M3_SYNTHETIC_READY`.

Certified candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5`.
Gate-local M3 closeout / state reconciliation: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`.

Reliability/scale deficit: `NOT_OBSERVED`. Mechanism justified: `NONE`. `M4`: `NOT AUTHORIZED / NOT READY`.
Execution authorization for the synthetic implementation is `EXECUTED AND EXHAUSTED`.

Frontier: `PARKED_UPSTREAM_DEPENDENCY` on `DEP-1`, `DEP-5`, `DEP-6`, `DEP-9` (plus the parked Gate-0
remediation dependencies and the real-outcome bound recorded in Gate-local state). Do not preselect
Redis/Kafka/vector-service/durable-scheduler mechanisms. Queued hardening `C-1`…`C-10` is non-blocking and
unexecuted, and is not authorized by the current reconciliation.

### Gate 3 — Editing / QC

Maturity: `M1_CONTRACTED` (`M3_SYNTHETIC_READY` = `EVIDENCE_SUPPORTED`; `M3_PROMOTION = OWNER_RULING_PENDING`).

A Gate-3 local synthetic functional prototype now exists and is independently accepted: accepted functional
code SHA `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`, accepted evidence head
`dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`, functional disposition
`GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`. Historical static-security status remains
`AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`; deferred hardening remains
`DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`.

Protected-media editing/export, real-media validation and production QC remain `NOT_OBSERVED` and
unauthorized.

Frontier: `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`
(`STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`). The earlier plan-remediation frontier after the
`G3_PLAN_NEEDS_WORK` plan certification (frozen SHA `7d39003b87b908704b3da5422f01761850c809ac`, plan blob
`c2f9d937a2cdbd7375871f02c88b3cb3c8e52608`) is historical. Do not start another Gate-3 audit/repair
campaign, do not promote `M3`, and do not execute against protected/real media; continuation requires new
explicit owner direction. A plan verdict is not a Gate promotion.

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

The narrow Stage-B architecture/evidence-semantics review is **complete**: the owner approved the `C²`
direction (`C² — staged hostname / provider-shaped denial with route-class composition`), closing the
architecture-choice gate and ruling `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`. Do not reopen architecture
discovery.

Do not begin broad Stage-B remediation. The current Gate-0 decision is owner review/approval of the revised
(revision 2) C² implementation plan before Implementation Phase A. Phase A (Tasks 1–8) is unauthorized until
that approval; Task 9's live signed App-Sandbox hostname probe requires a separate explicit owner
authorization afterwards. Any further PASS-contract change still requires explicit architecture approval
before implementation.

---

## 9. Current Execution Sequencing / Next Plan

Each Gate frontier is independent. There is no single serial portfolio workflow: Gate 1 and Gate 2 are
parked at `M3_SYNTHETIC_READY` before real outcome work, Gate 0 is at a plan-approval frontier before
Phase A, and Gate 3 is `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` under
`M1_CONTRACTED` (local synthetic functional prototype independently accepted; `M3` promotion
owner-ruling-pending).

Current per-Gate next action:

| Gate | Maturity | Current frontier | Next enabling event | Not authorized now |
| --- | --- | --- | --- | --- |
| Gate 0 | `M3_SYNTHETIC_READY` | Owner review/approval of revised C² implementation plan | Owner approval of the plan; later, separate authorization for Task 9 live signed probe | Implementation Phase A, broad Stage-B remediation, PASS-contract change |
| Gate 1 | `M3_SYNTHETIC_READY` | `PARKED_UPSTREAM_DEPENDENCY` before real benchmark outcome | Exact validity-bearing Gate-0 terminal milestone/receipt SHA, then new authorization | Real benchmark execution, winner selection |
| Gate 2 | `M3_SYNTHETIC_READY` | `PARKED_UPSTREAM_DEPENDENCY` before real reliability/scale outcome | `DEP-1`, `DEP-5`, `DEP-6`, `DEP-9` closure, then new authorization | Real workload measurement, infrastructure adoption, `C-1`…`C-10` hardening |
| Gate 3 | `M1_CONTRACTED` | `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` | New explicit owner direction (portfolio) | Gate-3 functional expansion, further audit/repair, `M3`/Gate promotion, protected/real media |

Historical note (completed, not current work): the one bounded admin Codex synchronization task, the
verification of the DeepSeek amendment/profile/resource-policy/activation-plan files from canonical
`origin/main`, and the opening of the four ChatGPT Gate-coordinator conversations were all part of the
executor-activation sequence and are **not** current next actions.

No new permanent worktrees are required.

---

## 10. Preservation / Prohibited Scope

Preservation refs and scientific invariants remain unchanged.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference or provider transport; real-media Gate-3 validation; further Gate-3 audit/repair or functional-scope expansion; model download/change; Linux preservation mutation; Network Extension/system filtering; entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
