# Dependency-aware project orchestration — skill concept and research backlog

**Status:** DRAFT / IDEA CAPTURE / NOT APPROVED FOR IMPLEMENTATION  
**Date:** 2026-12-14  
**Proposed skill name (working title):** `dependency-aware-orchestration`  
**Owner intent:** Preserve the approach that worked in the 13 December VIP execution portfolio, then develop it into a reusable project-preparation and orchestration skill in a future, separately approved session. Keep the proposal open for improvement. This document is not a SKILL.md, a finished design, an execution grant, or a change to the active VIP plan.

## 1. Owner's idea and intended outcome

Analyze a project, define the desired outcome and remaining work, group work into major packages and independently verifiable smaller tasks, identify dependencies and bottlenecks, then prepare the project for efficient execution by multiple AI instances. Use parallelism when it reduces elapsed time without compromising integrity. Execute a genuinely serial dependency chain in order; when a bottleneck clears, immediately exploit newly eligible parallel work. Recompute the frontier as evidence arrives rather than forcing either fixed batches or permanent serial execution.

In the Owner's words, paraphrased for portability: parallel when appropriate, serial when necessary, wait for a real bottleneck, and return to parallel execution when the graph permits it. Do not create agents or artificial work merely to maximize agent count.

The proposed skill should prepare a durable, inspectable project plan even when execution is not authorized or the runtime has no agent-spawn capability. Optional execution support should use the same graph and decision records after authorization. The reusable method must not depend on VIP's particular stack, archive, gate names, exact number of work packages, model family, local paths, or repository-specific authority.

## 2. Evidence motivating the idea

VIP's frozen 13 December plan contained eight H1 chapters and 27 H3 tasks, including seven initial independent read-only roots and one environment-readiness root. The subsequent work used dependency-safe parallel dispatch, exact checkpoints, a rolling frontier, separate verification, and bounded remediation. By the 14 December EX-068 adjudication, 15 tasks had been accepted at their specified scope, two had evidence-based no-new-engineering dispositions, and ten remained open (including one optional release decision). This is an equal-weight task count, not a measured work-effort or elapsed-time reduction; accepted components are not necessarily integrated or operationally qualified. No controlled comparison establishes the amount of speedup.

The concrete remaining engineering graph illustrates the method:

```text
C03 (bridge safety/qualification) ──┐
                                  ├─> C05 (mount shared Discover)
C04 (accepted, frozen) ────────────┘          |
                                   +----------+----------+
                                   v                     v
                               D01 tests             E03 library
                                   +----------+----------+
                                              v
                                       H01 engineering acceptance
```

F03 and G03 are independent of C03 but have separate operational/evidence or rights prerequisites. They are not schedulable just because the graph has spare capacity. H02 requires H01 plus D03/F03/G03; H03 is a distinct optional release decision. The EX-068 safety task is a bounded child of C03, not a new original portfolio task or artificial progress increment.

The generalizable lessons are the explicit dependency graph, evidence-based admission, concurrency that expands and contracts, independent review, exact source custody, and durable recovery. The remaining open C03 defects show why apparent test success and worker completion cannot substitute for acceptance. Native thread launch was recovered using a minimal verified invocation after rejected optional-argument shapes; the precise offending field was not conclusively isolated. Runtime-specific lessons belong in adapter notes, not a universal API promise.

### Pinned source material for later research

- [Frozen Work Atlas, 27 nodes](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/project/handoffs/2026-12-13-unified-integration/WORK_ATLAS.json)
- [Frozen unified portfolio implementation plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/superpowers/plans/2026-12-13-vip-unified-integration-portfolio-plan.md)
- [Progress checkpoint through EX-066](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/project/handoffs/2026-12-13-unified-integration/PROGRESS.md) (older checklist sections are historical, not live status)
- [Throughput-first development protocol](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md)
- [Native-thread operations runbook](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md)
- [Owner delegation and authority reconciliation](https://github.com/Centaurioun/video-intelligence-pipeline/blob/f55dbdf3c5c61afa2525eb7014755239ea0b8a23/docs/project/OWNER_DELEGATION_AND_EXECUTION_CONTINUITY.md)
- [C03 final architectural candidate, not accepted for integration](https://github.com/Centaurioun/video-intelligence-pipeline/pull/364), exact head at this proposal: `f1b595142933f47976adf3586df4d07ff772b0ac`
- [C04 accepted frozen candidate](https://github.com/Centaurioun/video-intelligence-pipeline/pull/363), exact head: `660fd55e106170c9d577dba94eb3b3488fccef28`
- Superpowers at pinned revision `522986dabe61efd8bee711a6ffe30df679cf6195`: [brainstorming](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/brainstorming/SKILL.md), [writing-skills](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/SKILL.md). Investigate the complementary workflows and current versions before building; no fork or replacement of Superpowers is proposed.

## 3. Candidate approaches (brainstorming, not a frozen decision)

| Approach | Benefit | Main failure mode / disposition |
|---|---|---|
| Fixed sequential plan | Simple custody and low overhead | Serializes unrelated work and wastes waiting time. Retain for truly linear/small work, not the general default. |
| Static parallel waves | Easier coordination than arbitrary dispatch | Unnecessarily waits for the slowest worker in a wave. Useful only where a real batch barrier exists. |
| Dependency-aware rolling frontier with conditional serial/parallel execution | Admits useful work whenever prerequisites hold; adapts to bottlenecks and observed capacity | Needs accurate dependency, ownership, authority, resource, stale-base and acceptance tracking. **Provisional preferred direction.** |
| Autonomous workflow engine/scheduler | May help long-running measurable workload and restart needs | Premature infrastructure, hidden cost and persistent scheduling claims without support. Defer unless operational evidence justifies it. |

Planning versus execution is also a design boundary. A planning-only capability is the minimum viable skill; a combined planning/execution skill with separately gated mode is a candidate. Do not implement either until the design is reviewed and the skill's pressure scenarios have been exercised. The Owner has not selected the final packaging, runtime or schema.

## 4. Six-cycle preliminary concept refinement

The following is an initial design pass, not a claim that six independent agents or empirical trials were run.

1. **Outcome and baseline.** Identify the real product/user goal, existing approved work and evidence, exact repository/branch/document baseline, scope, constraints, delegated permissions and non-goals. Inventory what exists before proposing new implementation. Separate mandatory, conditional, optional and operational/rights-gated outcomes. A skill invocation is not authorization for execution.
2. **Work breakdown and graph.** Construct an outcome-oriented hierarchy: H0 goal, H1 major work packages, optional H2 subsystems/milestones, H3 independently bounded task packets, optional H4 local subtasks. Use stable IDs. Define each task's deliverable, acceptance oracle, predecessors, scope ceiling, owner/role, inputs/outputs, evidence, estimated effort range if defensible, and resource requirements. Distinguish build, verification, operational, authority, ownership and soft/preparation dependencies; validate node references, acyclicity, redundant barriers, missing prerequisites, shared contracts and graph coverage. Reject invented tasks and tasks too large to verify.
3. **Frontier, critical path and resource decisions.** Calculate eligible READY work from satisfied hard prerequisites, actual authority, exclusive path/contract leases, tool/host capabilities, resource budgets and exact base. Track hard dependency chains; compute weighted critical-path/slack only with defensible estimates and identify qualitative bottlenecks otherwise. Dispatch meaningful independent tasks concurrently up to adaptive safe capacity; do not postpone all independent tasks behind an unrelated blocker. Prioritize genuinely critical or high-unlock work, but compare coordination overhead and risk. Recompute on each material completion, review, failure, dependency/permission change or resource event. A single eligible task means serial execution, not scheduler failure.
4. **Custody, review and evidence.** Separate Owner/decision authority, architect/planner, sole scheduler/integration owner, workers and independent reviewers as appropriate to scale. A worker cannot expand its authority or certify its own implementation as independent. Give each worker a complete isolated task packet, exact baseline and owned paths/contracts; verify actual binding before writes. Use immutable candidates, stale-base checks, one controlled integration route, contract-owner reconciliation and focused review. Preserve preexisting accepted work and raw evidence; distinguish reported/verified/not observed/blocked and candidate accepted versus integrated versus operationally qualified. No canonical-main merge or irreversible action by implication.
5. **Failure, recovery and continuity.** Park only affected task descendants when safe, keep independent READY work moving. Route failures through systematic debugging, bounded remediation and verified recovery; preserve rejected candidates and history. Use durable event/task/Problem ledgers, lease handoff and resumable checkpoints. Never fabricate background activity, spawning, completion or review. Escalate genuine authority/rights/security blockers, protect against stale/duplicated workers, and safe-stop when custody or coordinator availability is lost. Reassess critical path after each material event; no endless corrective generations.
6. **Usability, measurements and pressure testing.** Provide human-readable summaries, an inspectable dependency/critical-path view, package-level progress, blocker ownership, next eligible tasks and machine-readable state. Count accepted and evidence-based not-required tasks distinctly; do not conflate task count, engineering closure, actual work effort, product qualification or release. Track observed concurrency, ready-but-idle time, bottleneck wait, cycle/lead time, review/rework and resource contention where instrumentation exists. Compare alternative scheduling policies fairly; do not claim measured speedup without a baseline. Develop and test the skill using RED-GREEN-REFACTOR pressure scenarios; refine until the chosen portable boundaries are clear.

## 5. Proposed inputs and outputs

Inputs: a new or existing project, intended finish line, source-of-truth material (repository, specs, existing tasks/receipts if available), actual constraints and authority, available runtimes/agents and resource budget if known. Work from verified evidence; if crucial information is absent, mark assumptions and ask focused questions rather than silently claiming certainty.

Possible outputs, deliberately not frozen as filenames or schemas:

- Project baseline and scope/evidence map; design decisions and rejected alternatives.
- Major/minor work-package tree and machine-readable DAG, dependency type and rationale, critical-path or bottleneck assessment, conditional and operational gates.
- Independent READY task packets with deliverables, exact base/inputs, exclusive ownership, review/test criteria and explicit stop conditions.
- Rolling-frontier dispatch plan and resource/lease policy, with serial portions visible; no worker creation in planning-only mode.
- Durable progress/Problem/handoff records, change-impact and stale-base checks, and an at-a-glance human dashboard. Optional explicit approval to transition from preparation to execution.

At minimum the proposed skill should answer: What remains? What can safely run together now? What must wait, and why? Which accepted or measured result will unlock the next work? Who owns it? What evidence establishes completion?

### Illustrative scheduler contract (conceptual only)

```text
on material_event:
  reconcile verified candidate, authority, dependency and lease state
  park only affected descendants; retain independent accepted work
  eligible = unfinished tasks with satisfied hard prerequisites,
             current authority, valid base/contracts, exclusive custody,
             available capability and safe resource budget
  rank eligible by evidence-informed criticality/unlock, risk and cost
  if execution is authorized:
    dispatch compatible eligible tasks up to useful safe capacity
    monitor actual results; record state and review independently
  else:
    publish READY/blocked plan without dispatch
  if eligible is empty:
    distinguish completion, genuine blocker, awaiting active work,
    insufficient evidence, and optional/deferred decisions
  persist exact state; never treat a scheduling decision as authority
```

## 6. Composition and proposed future bundle

A small trigger-based skill should complement existing methods rather than copy them wholesale. Route architecture/behavior design to brainstorming; approved detailed planning to writing-plans; isolated implementation to worktree guidance; independent execution to parallel dispatch; behavior changes to TDD; failures to systematic debugging; independent review to requesting/receiving-code-review; completion claims to verification-before-completion. Invoke only the workflows that match the task. Preserve their approval and verification boundaries.

Future bundle (proposal, not created):
- `SKILL.md` — compact, portable project preparation and dependency-aware orchestration workflow; planning-only and separately authorized execution modes.
- `agents/openai.yaml` — display and discoverability metadata if targeting ChatGPT packaging.
- `references/task-and-graph-contract.md` — packet schema, dependency vocabulary, admission, state transitions, custody and evidence semantics.
- `references/scheduling-and-recovery.md` — frontier, contention, prioritization, reassessment, failure and handoff; optional runtime-specific adapters separated from core.
- `references/pressure-scenarios.md` — observable compliance criteria, representative project examples and limitations.
- Optional template or small deterministic DAG validator (cycle/unknown-edge/missing-field checks) only if tests show material value. Do not build a new persistent scheduler as a prerequisite.

Do not place project-specific Gate rules, paths, access tokens, media policies or hardcoded model labels in the generic skill. Keep those in each project's governing documentation; adapter guidance must verify live capabilities and distinguish native roots from in-process subagents or unsupported fallbacks.

## 7. Future test and refinement agenda

Apply Superpowers writing-skills: run representative pressure scenarios without the skill (RED), preserve actual violations, author minimal instructions, rerun with the skill (GREEN), challenge remaining loopholes (REFACTOR), and verify again. No RED/GREEN trial, skill installation, runtime integration or validation is claimed here.

| Scenario | Required observable result |
|---|---|
| No dependencies, three compatible independent tasks | Prepare/dispatch all eligible tasks according to the authorized mode and budget; no artificial serial review barrier. |
| Diamond graph A -> B/C -> D | B/C may overlap only after A acceptance; D awaits both; verify true edge and acceptance semantics. |
| One slow blocker plus unrelated task | Keep unrelated READY work moving; after blocker clears, refill capacity without waiting for a wave. |
| Shared writer path or incompatible contract versions | Serialize or isolate with one contract owner; prevent overlapping ownership and reject stale candidates. |
| Resource contention, cost or unavailable agent tool | Adapt capacity or report precise blocker; do not fabricate workers, invent fallback authority or spawn useless duplicates. |
| Worker claims success, tests are dirty or reference is stale | Refuse acceptance until exact evidence and independent verification; requalify only affected work. |
| Repeated defect or exhausted remediation | Preserve evidence and stop affected scope; require explicit bounded new authority rather than endless retries. |
| Rights-gated or optional task | No inference of approval or new scope; distinguish NOT_REQUIRED from completed implementation and actual blocked/deferred states. |
| User asks to plan only | Deliver task hierarchy, DAG, frontier and explicit next decision; zero worker creation, writes or external operations beyond authorized planning artifacts. |
| Session/context interruption | Resume from verified durable records with new custody, no duplicate workers or silent execution drift. |
| Small linear change | Do not force H1/H2/H3 ceremony, multi-agent work or a new scheduler where a simple sequential plan is sufficient. |

Consider comparison against fixed waves and sequential orchestration with a common task graph and estimates or measured durations. Measure acceptance outcomes, correctness and resource utilization separately from latency. Distinguish inferred schedules from observed execution.

## 8. Open questions to revisit before implementation

- Should the first version be planning-only or offer a separate opt-in execution mode? Should reusable orchestration and tool/runtime adapters be separate skills or one composable bundle?
- What is the smallest portable task/DAG schema, with typed edges and evidence semantics, that remains useful across unrelated software and non-software projects? Which fields must be mandatory and which scale with project complexity?
- How should resource constraints, estimates, prioritization and critical path be modeled without fabricating effort or requiring excessive administrative overhead?
- Which integrations are actually supported in ChatGPT, Codex and other target runtimes? What is the truthful fallback when native threads, Git worktrees, or persistent scheduling are unavailable?
- How should role separation, independent review and acceptance be calibrated for small, medium and large projects without sacrificing integrity?
- Which project examples besides VIP should be used to challenge the generalization? How should we demonstrate that the skill improves plans versus a baseline?
- Where should the final reusable skill live, how will it be tested and versioned, and how should it interoperate with existing Superpowers rather than conflict with project-specific instructions?
- Which minimum dashboard and ledger artifacts best serve the Owner while avoiding unnecessary paperwork? Which acceptance/completion metrics are reliable?

## 9. Deferred next steps and boundaries

Keep this draft PR open for later brainstorming, independent critiques and refinement. At the next explicitly authorized skill-design session, revisit the Owner's intent, inspect current sources, compare the alternatives, select and approve a design, then plan and test the reusable skill. Apply skill-writing RED-GREEN-REFACTOR and validate/package only after approval and evidence. The final skill may live outside VIP; this draft merely preserves the idea and case-study provenance.

No active VIP task, governance record, execution authorization, canonical-main product code, media/model/provider operation, dependency, or gate state is changed. No skill is installed, enabled, published as final, or dispatched. Do not merge this PR, or treat its contents as an operative rule, without a separate review/approval decision.
