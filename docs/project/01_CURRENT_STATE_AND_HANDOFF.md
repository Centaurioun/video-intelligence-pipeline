# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/DeepSeek Harness/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`  
**Latest reconciliation:** `docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md`  
**Prior reconciliation:** `docs/audits/2026-09-13-deepseek-harness-four-gate-executor-reconciliation.md`  
**Reconciliation snapshot (remote Gate refs, 2026-09-13):**

- Gate 0: `controller/gate0/portfolio-v1@0ed4ae84fce07aa86d094d4f1e02775e095e93be`
- Gate 1: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`
- Gate 2: `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Gate 3: `controller/gate3/portfolio-v1@369f41e57216fad2dc1ded08a7a3c566b28b6002`

**Four-Gate bootstrap branch:** `portfolio/bootstrap-v1@369e8a6b141b36c81b947e406b00676987553aa4`  
**DeepSeek executor amendment:** `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 1. Current Global State

**Material event reconciled by this refresh:** Gate 2 transitioned `M1_CONTRACTED` → `M3_SYNTHETIC_READY` at its certified synthetic frontier. Gate 1's already-material `M3_SYNTHETIC_READY` transition was also recovered here from durable Gate-local evidence after the handoff had remained at stale `M1`.

Gate-0 synthetic implementation: `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`.

Gate-0 maturity: `M3_SYNTHETIC_READY`.

Primary platform: `NATIVE_APPLE_SILICON_MACOS`.

Linux/bwrap: `FROZEN_DORMANT_BACKEND`.

Stage A: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`.

Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.

Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.

Stage B: `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`.

Stage-B Gate-0 evidence state: `STAGE_B_C2_IMPLEMENTATION_PLAN_REVISION_AWAITING_OWNER_APPROVAL`. No Stage-B `CERTIFIED_CANDIDATE_SHA` exists.

Provider-probe diagnostic: `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

Gate-0 execution base: `865c55c30147eb5320a80b70344f6201f98332f8` (see the Gate-1 caveat in §4: this base is never acceptable as a real Gate-1 prerequisite).

Issue #17: `INACTIVE`.

No Gate promotion has occurred.

---

## 2. Four-Gate Portfolio Topology

Portfolio state: `FOUR_GATE_PORTFOLIO_TOPOLOGY_ACTIVE_BOOTSTRAP_CERTIFIED`.

Persistent local topology remains exactly:

- `/Users/yusuf/Repos/video-intelligence-pipeline` — admin/canonical/reconciliation only;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate1`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`.

Seven temporary bootstrap/certification worktrees were reported safely removed after evidence durability checks. GitHub cannot directly observe the local filesystem; the durable remote refs/evidence remain preserved.

Bootstrap evidence:

- branch: `portfolio/bootstrap-v1@369e8a6b141b36c81b947e406b00676987553aa4`;
- certified candidate: `6ee94b394a7975ea75aad50d2763318ede43eb40`;
- recorded closeout head: `21c131b7459bb0ad28a483abd9a39cf4a706712f`;
- `REMOTE_DURABILITY=PASS`.

---

## 3. Active Executor Architecture

Portfolio governance is executor-agnostic. The preferred active Gate controller is:

`DEEPSEEK_HARNESS`

Codex remains permitted for admin synchronization, fallback/recovery, or separately authorized verification. Codex and DeepSeek Harness must never be simultaneous writers on the same Gate controller branch/worktree.

Current executor authority:

- spec: `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`;
- controller profile: `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`;
- resource policy: `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`;
- activation plan: `docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md`.

Harness capability assumptions must be positively verified per Gate session. A durable Goal is one completion objective, not a scheduler by itself; autonomous repeated rounds require the goal-round continuation capability. Subagent delegation must also be observed as available before it is relied upon.

The root Harness agent is primarily controller/scheduler/integrator/verifier. Independent bounded work should be delegated to separate-context children when useful. Child prompts must be self-contained. Writer children require exclusive path ownership or isolated temporary child worktrees; the parent/controller owns integration.

Durable Goal semantics are current-frontier, not unconditional Gate completion. Allowed frontier outcomes:

- `GOAL_COMPLETE_CURRENT_FRONTIER`
- `GOAL_PARKED_UPSTREAM_DEPENDENCY`
- `GOAL_BLOCKED_AUTHORIZATION`
- `GOAL_BLOCKED_TECHNICAL`
- `GOAL_NEEDS_ARCHITECTURE_REVIEW`

---

## 4. Gate Controller Refs / States

Refs below are the dated reconciliation snapshot from the header unless a Gate is explicitly labelled
`MOVING`. Each ref is the freshly re-fetched remote head, not a locally cached tracking ref.

### Gate 0 — Diagnostic Retrieval

Controller:

`controller/gate0/portfolio-v1@0ed4ae84fce07aa86d094d4f1e02775e095e93be`

Maturity remains `M3_SYNTHETIC_READY`. Stage-B disposition remains
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no Stage-B certified
candidate exists.

Current substantive frontier: owner review/approval of the revised (revision 2) C² implementation plan
before Implementation Phase A. Phase A (Tasks 1–8) is unauthorized pending that approval; Task 9's live
signed App-Sandbox hostname probe requires separate explicit owner authorization. No plan task has been
executed. A plan revision is not implementation completion.

### Gate 1 — Representation / Capability Benchmark

Controller:

`controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`

Maturity: `M3_SYNTHETIC_READY` (recovered here from durable Gate-local evidence; the previous
`M1_CONTRACTED` entry was stale).

Certified synthetic candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`.

Readiness receipt: `docs/gates/gate1/synthetic-readiness-receipt.md`.

Real benchmark, model, provider and winner evidence: `NOT_OBSERVED`. The recorded synthetic fixture result
(Arm A `Hit@1 = 0.5`, Arm B `Hit@1 = 1.0`) is test-fixture evidence only.

Frontier: `PARKED_UPSTREAM_DEPENDENCY` — real Gate-1 execution awaits an exact validity-bearing Gate-0
terminal milestone/receipt SHA. The Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8`
is never acceptable as that prerequisite. No model/provider winner may be selected without measured
evidence. No real benchmark is authorized by this refresh.

### Gate 2 — Reliability / Scale

Controller:

`controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`

Maturity: `M3_SYNTHETIC_READY`.

Certified candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5` — the revision that produced the verified
M2/M3 evidence and that the receipts cite.

Gate-local M3 closeout / state reconciliation: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`
(documentation-only; the pre-reconciliation closeout head was `ffe06da2cc1b26ea9f77125b108ed88312d352f4`).
No verification is claimed to have run at any SHA after the certified candidate; the certification remains
valid for later heads only because every post-candidate commit is documentation-only.

Verified at the certified candidate (Gate-local `MEASURED`, `MATCHED` by the independent reconciliation):

- M2 criteria 9/9 and M3 criteria 8/8 derive true;
- 233 Gate-2 tests pass and `scripts/verify-gate2.sh` exits `0`;
- the `M4` request is refused with exit `2`.

Reliability/scale deficit: `NOT_OBSERVED`.

Mechanism justified: `NONE` (nine mechanism rows, zero adoption).

M4: `NOT AUTHORIZED / NOT READY`.

Execution authorization: `EXECUTED AND EXHAUSTED` at the certified `M3` frontier; it authorizes no further
Gate-2 implementation. Any further Gate-2 implementation requires new explicit owner authorization at an
exact candidate identity.

Frontier: `PARKED_UPSTREAM_DEPENDENCY`.

Primary blockers for real Gate-2 outcome work:

- `DEP-1` — `PARKED_UPSTREAM_GATE0`: an executable honest Gate-0 serial baseline with its own accepted receipt;
- `DEP-5` — exact authorized real Gate-2 workload;
- `DEP-6` — frozen real upstream dependency set;
- `DEP-9` — accepted real runtime/sandbox identity;

together with the existing Gate-0 remediation dependencies `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10`
(`PARKED_GATE0_REMEDIATION`) and the real-outcome bound `DEP-7` (`PARKED_FOR_REAL_OUTCOME_PROTOCOL`), all
parked as recorded in Gate-local state. `DEP-8` remains `RESOLVED` only for the synthetic Gate-2 artifact
surface.

`M3_SYNTHETIC_READY` does **not** mean real pipeline reliability, archive-scale readiness, production
readiness, a measured reliability/scale deficit, justification of any infrastructure mechanism, or `M4`
readiness.

Queued Gate-2 hardening `C-1`…`C-10` remains `QUEUED_NON_BLOCKING_HARDENING`: non-blocking, unexecuted, and
**not** authorized merely by this reconciliation. Acting on it now would stale the certified candidate and
require a newly authorized recertification cycle, which does not exist.

### Gate 3 — Editing / QC

Controller:

`controller/gate3/portfolio-v1@369f41e57216fad2dc1ded08a7a3c566b28b6002`

Maturity remains `M1_CONTRACTED`. Protected-media editing/export and production QC remain `NOT_OBSERVED`
and unauthorized. No Gate-3 implementation exists.

Current substantive frontier: implementation-plan remediation after a plan certification. The plan
`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` was certified at frozen SHA
`7d39003b87b908704b3da5422f01761850c809ac` (plan blob `c2f9d937a2cdbd7375871f02c88b3cb3c8e52608`) and
returned `G3_PLAN_NEEDS_WORK` (7 verified blocking + 26 verified material defects).
`G3_PLAN_EXECUTION_SHA` is deliberately `NOT BOUND` and no implementation run ledger exists. A plan verdict
is not a Gate promotion and is not treated as one.

### Common Gate-local invariants

Each Gate-local `COORDINATOR_STATE.md` declares `DEEPSEEK_HARNESS` as preferred active executor and Codex as
admin/fallback/non-co-writer. Each binds `docs/architecture/CANONICAL_CONTRACTS.md` blob
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and states that the branch may not widen its Gate, alter shared
contracts unilaterally, promote another Gate, or merge directly to canonical `main`.

---

## 5. Portfolio-v1 Resource / Dependency Rules

Current resource policy: `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`.

- four logical Gate controllers;
- at most two simultaneous candidate-writer Gate controllers;
- at most one heavy local model/FFmpeg/runtime execution lease without new accepted measurement;
- canonical integration budget = one;
- Git worktree administration serialized;
- one active writer controller per Gate branch;
- shared-contract bindings immutable during the current epoch unless separately reconciled;
- cross-Gate dependencies bind exact milestone/receipt SHAs, never symbolic `latest` state.

Reasoning/research subagents may scale adaptively when genuinely independent and resource-light. Subagent count does not expand heavy local execution authority.

---

## 6. Gate-0 Stage-B Evidence That Remains Valid

Measured positive evidence remains reusable:

- Apple Development signing/App Sandbox identity;
- inherited Python child boundary;
- CPython `3.14.7` arm64 runtime/model/tool identity;
- filesystem allow/deny evidence;
- lifecycle completion/no-orphan evidence;
- remote TCP App Sandbox denial / zero bytes;
- loopback TCP App Sandbox denial / zero bytes;
- DNS/UDP App Sandbox denial / zero bytes;
- proxy-shaped App Sandbox denial / zero bytes;
- provider-shaped zero application bytes, while direct per-probe denial remains `NOT_OBSERVED`.

The provider-probe diagnostic concluded that name-resolution/support-path failure masks a provider-specific transport result and that an explicit architecture/evidence-semantics decision is required before changing the PASS contract.

The diagnostic scope incident—one accidental provider TCP connection with no application payload or credentials—remains part of the durable record and grants no future provider-transport authority.

---

## 7. Preserved Authority / Prohibited Scope

Preserved refs include:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- historical Stage-A/Stage-B attempts and diagnostics already recorded in prior reconciliation documents.

Still prohibited without separate explicit authority:

- protected/archive media;
- held-out/scored Gate-0 execution;
- Issue #17 activation;
- Gate promotion;
- MPS/CUDA;
- provider/cloud inference or provider transport beyond separately authorized harmless diagnostics;
- model download/change;
- Linux preservation mutation;
- Network Extension/system filtering;
- broad entitlement widening merely to force PASS;
- Gate-2 hardening `C-1`…`C-10`;
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- direct Gate-controller writes to canonical `main`.

The executor transition itself authorizes none of those actions.

---

## 8. Exact Immediate Next Action — Per-Gate Frontiers

Each Gate's frontier is independent. Do not run a single serial portfolio workflow.

- **Gate 0:** owner review/approval decision on the revised C² implementation plan before Implementation
  Phase A. Separately, a later explicit authorization would be required for Task 9's live signed probe. Do
  not start Phase A.
- **Gate 1:** remain `PARKED_UPSTREAM_DEPENDENCY`. The next enabling event is an exact validity-bearing
  Gate-0 terminal milestone/receipt SHA; then new authorization for real benchmark execution. Do not run a
  real benchmark and do not select a winner.
- **Gate 2:** remain `PARKED_UPSTREAM_DEPENDENCY` at `M3_SYNTHETIC_READY`. Enabling events are `DEP-1`,
  `DEP-5`, `DEP-6` and `DEP-9` above; then new authorization for an exact real workload. Do not measure
  real reliability/scale, adopt infrastructure, or implement `C-1`…`C-10`.
- **Gate 3:** remediate the implementation plan against the 7 blocking and 26 material findings from
  `G3_PLAN_NEEDS_WORK`, or hold at `M1_CONTRACTED` pending owner direction. Do not execute the plan, write
  implementation, or touch protected media.

No Gate implementation was started by this reconciliation.

---

## 9. Fresh-Session Rule

Repository evidence wins over chat memory and uploaded project copies. Fresh agents must read canonical project authority, the DeepSeek executor amendment/profile/policy, and their exact Gate-local `COORDINATOR_STATE.md`, then re-verify mutable SHAs before acting. The refs in §4 are a dated reconciliation snapshot; re-fetch before treating any of them as current.
