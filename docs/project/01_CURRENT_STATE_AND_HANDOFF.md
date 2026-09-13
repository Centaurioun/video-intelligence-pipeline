# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/DeepSeek Harness/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@55e3910b0dea920914823ccbd0174e6b5e8924f1`  
**Latest reconciliation:** `docs/audits/2026-09-13-deepseek-harness-four-gate-executor-reconciliation.md`  
**Four-Gate bootstrap branch:** `portfolio/bootstrap-v1@369e8a6b141b36c81b947e406b00676987553aa4`  
**DeepSeek executor amendment:** `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 1. Current Global State

Gate-0 synthetic implementation: `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`.

Gate-0 maturity: `M3_SYNTHETIC_READY`.

Primary platform: `NATIVE_APPLE_SILICON_MACOS`.

Linux/bwrap: `FROZEN_DORMANT_BACKEND`.

Stage A: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`.

Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.

Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.

Stage B: `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`.

Provider-probe diagnostic: `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

Accepted Gate-0 continuation base: `865c55c30147eb5320a80b70344f6201f98332f8`.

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

Portfolio governance is executor-agnostic. The preferred active Gate controller is now:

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

Gate 0 controller branch now carries the DeepSeek profile at:

`controller/gate0/portfolio-v1@8afddd32702ccc2ac510e7c393872704651a5425`

Maturity remains `M3_SYNTHETIC_READY`. Immediate substantive frontier remains the narrow Stage-B architecture/evidence-semantics review. Do not start broad remediation first.

Gate 1 controller:

`controller/gate1/portfolio-v1@4aae6351fc837d1fd44c03a3776ac2259d6e085b`

Maturity remains `M1_CONTRACTED`; benchmark/winner outcome remains `NOT_OBSERVED`. Reversible benchmark preparation may be separately planned; no winner selection without evidence.

Gate 2 controller:

`controller/gate2/portfolio-v1@89ae0cf5c1feaaecc7b59434860d7f6f6e11f460`

Maturity remains `M1_CONTRACTED`; reliability/scale deficit remains `NOT_OBSERVED`. Measurement/recovery/failure-injection preparation may be separately planned; do not adopt infrastructure without measured need.

Gate 3 controller:

`controller/gate3/portfolio-v1@1d3a89bb21d9a3785458c80e10667e8e46e647cb`

Maturity remains `M1_CONTRACTED`; protected-media editing/export remains `NOT_OBSERVED` and unauthorized. Synthetic temporal/edit/QC preparation may be separately planned.

Each Gate-local `COORDINATOR_STATE.md` declares `DEEPSEEK_HARNESS` as preferred active executor and Codex as admin/fallback/non-co-writer.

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
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- direct Gate-controller writes to canonical `main`.

The executor transition itself authorizes none of those actions.

---

## 8. Exact Immediate Next Action

Run one bounded admin Codex synchronization task from `/Users/yusuf/Repos/video-intelligence-pipeline` to:

1. fetch current remote state;
2. fast-forward the admin worktree non-destructively to current `origin/main` when safe;
3. fast-forward each existing Gate worktree/controller branch to the exact remote heads listed above;
4. verify the five-worktree topology remains intact;
5. verify the new executor amendment/profile/policy/activation plan are visible;
6. start no Gate implementation.

After synchronization, open four fresh ChatGPT Gate-coordinator conversations. Each coordinator must verify current authority and then produce a Gate-specific DeepSeek Harness durable Goal/root-controller prompt. Harness capability preflight must pass before Goal/subagent operation is claimed active.

---

## 9. Fresh-Session Rule

Repository evidence wins over chat memory and uploaded project copies. Fresh agents must read canonical project authority, the DeepSeek executor amendment/profile/policy, and their exact Gate-local `COORDINATOR_STATE.md`, then verify mutable SHAs before acting.
