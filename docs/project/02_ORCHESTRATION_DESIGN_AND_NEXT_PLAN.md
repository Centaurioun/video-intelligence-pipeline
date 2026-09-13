# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document; current explicit user authorization controls  
**Latest reconciliation:** `docs/audits/2026-09-13-post-four-gate-bootstrap-cleanup-reconciliation.md`

---

## 1. Current Preferred Orchestration

The active orchestration is **Hierarchical Continuous Parallelism** implemented as a four-Gate portfolio under one repository/remote.

Approved four-Gate design authority:

`design/four-gate-portfolio-orchestration-20260913@e69832477313c65e5ddd78e611d2eed4f5d78746`

Bootstrap evidence branch:

`portfolio/bootstrap-v1@369e8a6b141b36c81b947e406b00676987553aa4`

Portfolio bootstrap state:

`FOUR_GATE_PORTFOLIO_TOPOLOGY_ACTIVE_BOOTSTRAP_CERTIFIED`

The steady-state topology is:

```text
/Users/yusuf/Repos/video-intelligence-pipeline          # admin/canonical/reconciliation
/Users/yusuf/Repos/video-intelligence-pipeline-gate0    # Gate 0
/Users/yusuf/Repos/video-intelligence-pipeline-gate1    # Gate 1
/Users/yusuf/Repos/video-intelligence-pipeline-gate2    # Gate 2
/Users/yusuf/Repos/video-intelligence-pipeline-gate3    # Gate 3
```

The seven temporary bootstrap/certification worktrees created during certification were reported safely removed after evidence durability checks; their branches/evidence remain preserved remotely.

---

## 2. Controller Ownership

Controller branches:

- `controller/gate0/portfolio-v1@e01fee92b7cdaf573f95c722908c505e5d5a0f07`
- `controller/gate1/portfolio-v1@7ceb68e792e549f8aa46889350a64d927278e3f4`
- `controller/gate2/portfolio-v1@bb4a6112a67008fa9ba9a0b042d876246db2efd6`
- `controller/gate3/portfolio-v1@7c56208dd633ea012242cb78f0a6918fe51126b7`

Each controller may read all project authority but may coordinate/write only its Gate-local scope. Gate controllers must not:

- alter shared contracts unilaterally;
- widen their Gate's authority;
- promote another Gate;
- merge directly to canonical `main`.

Shared-contract changes or cross-Gate dependency rebinding require a temporary portfolio reconciliation step.

---

## 3. Gate States / Parallel Maturity Ceilings

### Gate 0 — Diagnostic Retrieval

Maturity: `M3_SYNTHETIC_READY`.

Execution base: `865c55c30147eb5320a80b70344f6201f98332f8`.

Current state: `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

Next action: architecture/evidence-semantics review before any further Stage-B remediation.

### Gate 1 — Representation / Capability Benchmark

Maturity: `M1_CONTRACTED`.

No benchmark/model/provider winner has been observed or selected.

Permissible next surface after separate authorization: reversible benchmark contracts, adapters, synthetic fixtures, metrics, candidate registry/reporting scaffolding. Outcome-dependent winner selection remains gated by evidence.

### Gate 2 — Reliability / Scale

Maturity: `M1_CONTRACTED`.

No measured reliability/scale deficit has yet justified infrastructure adoption.

Permissible next surface after separate authorization: failure-injection, restart/recovery, idempotency, capacity-measurement and persistence/cache interfaces. Do not preselect Redis/Kafka/vector-service/durable-scheduler mechanisms without measured need.

### Gate 3 — Editing / QC

Maturity: `M1_CONTRACTED`.

Permissible next surface after separate authorization: synthetic source-native PTS refinement, edit-decision/edit-plan schemas, synthetic render/QC/versioning fixtures. Protected-media editing/export remains prohibited.

---

## 4. Portfolio-v1 Resource / Scheduling Policy

Four logical controllers exist, but heavy execution is not unrestricted four-way parallelism.

Initial policy:

- max simultaneous candidate-writer controllers: `2`;
- heavy model/FFmpeg/local-runtime execution: max `1` without new accepted measurement;
- canonical integration budget: `1`;
- Git worktree administration serialized;
- shared-contract refs immutable during portfolio-v1;
- cross-Gate dependencies use exact milestone/receipt SHAs;
- writer expansion follows measured ramp `2 -> 3 -> 4` only if accepted milestone throughput improves without unacceptable contention/rework.

Rolling-frontier scheduling remains preferred. Do not manufacture duplicate work merely to occupy agent slots.

---

## 5. Current Gate-0 Platform Architecture

The approved execution direction remains native Apple-Silicon macOS.

Governing native-macOS design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A; CERTIFIED PASS
        |
        +-- macos_app_sandbox_v1
        |      Stage B; NEEDS_WORK on provider-probe evidence semantics
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

Stage-A certified candidate remains:

`8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`

Stage-A certification closeout remains:

`95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`

---

## 6. Gate-0 Stage-B Next Decision

Do not begin another broad Stage-B remediation.

The next Gate-0 coordinator task is a narrow architecture/evidence-semantics review answering:

> What exact security property is the provider-shaped probe required to prove, and what evidence class is sufficient without silently weakening the approved no-egress boundary?

The review may compare literal hostname-specific denial with the already measured direct DNS denial, direct generic remote-TCP denial, zero application bytes, absence of provider credentials/fallback and attributable App Sandbox logs. It must distinguish direct observation from inference.

Any contract change requires explicit architecture approval before implementation.

---

## 7. Gate-Coordinator Activation Sequence

Create four fresh ChatGPT coordinator conversations, one per Gate, inside the same ChatGPT Project.

Bind four Codex projects to the existing worktree roots:

```text
Video Intelligence Pipeline — Gate 0
/Users/yusuf/Repos/video-intelligence-pipeline-gate0

Video Intelligence Pipeline — Gate 1
/Users/yusuf/Repos/video-intelligence-pipeline-gate1

Video Intelligence Pipeline — Gate 2
/Users/yusuf/Repos/video-intelligence-pipeline-gate2

Video Intelligence Pipeline — Gate 3
/Users/yusuf/Repos/video-intelligence-pipeline-gate3
```

Each Gate coordinator must begin by reading current canonical project authority plus its own `docs/gates/gateN/COORDINATOR_STATE.md`, then verify mutable repository state before planning.

Activation is coordination/planning only until the user separately authorizes each Gate's substantive work packet.

---

## 8. Preservation / Prohibited Scope

Preservation refs remain unchanged:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`.

Still prohibited without separate explicit authority: protected/archive media; held-out/scored Gate-0; Issue #17; Gate promotion; MPS/CUDA; provider/cloud inference or provider transport; model download/change; Linux preservation mutation; Network Extension/system filtering; entitlement widening merely to force PASS; destructive cleanup; force push; hard reset; `git clean`; reflog destruction; private-key export or Apple-account/certificate mutation.

For exact current SHAs and state, read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
