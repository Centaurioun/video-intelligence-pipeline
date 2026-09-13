# Four-Gate Portfolio Orchestration Design

**Status:** DRAFT FOR USER REVIEW — architectural design only; no local bootstrap or Gate execution authorization is created by this document.  
**Date:** 2026-09-13  
**Branch:** `design/four-gate-portfolio-orchestration-20260913`  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Design base:** canonical `main@7374ea9aff5b0109831f2df4c23bbf4eb68d53e1` at branch creation  
**Preserves:** current Gate-0 provider-probe diagnostic and all historical/preservation refs without modification.

---

## 1. Decision summary

The project should evolve from one long-lived Gate-0 coordination stream into four logically separate Gate coordination streams that can progress concurrently where dependencies allow.

The selected topology is:

- one Git repository and one remote;
- one existing canonical/admin worktree at `/Users/yusuf/Repos/video-intelligence-pipeline`;
- four sibling linked Git worktrees, one per Gate;
- four separate ChatGPT coordinator conversations inside the same ChatGPT Project;
- four separate Codex projects/controllers, each rooted at the corresponding Gate worktree;
- Gate-local rolling-frontier execution with isolated child lanes;
- immutable cross-Gate contract/dependency bindings;
- one temporary portfolio-reconciliation path at checkpoint time rather than a permanently active fifth controller;
- evidence-dependent hard barriers remain hard even while reversible preparatory work advances in parallel.

The intended local topology is:

```text
/Users/yusuf/Repos/
|
|-- video-intelligence-pipeline/          # canonical/admin/reconciliation worktree
|-- video-intelligence-pipeline-gate0/    # Gate 0 controller worktree
|-- video-intelligence-pipeline-gate1/    # Gate 1 controller worktree
|-- video-intelligence-pipeline-gate2/    # Gate 2 controller worktree
`-- video-intelligence-pipeline-gate3/    # Gate 3 controller worktree
```

These are not five repositories. They are linked worktrees of the same repository and share Git object history/remote while keeping branch/index/working-tree state isolated.

No manual file copying from GitHub between Gate folders is part of the design. A later bootstrap plan will create linked worktrees with Git and verify their branch/base identities.

---

## 2. Why this topology

The project charter already defines Gates as evidence boundaries rather than rigid serial phases. Reversible, separately authorized preparation may overlap; outcome-dependent promotion decisions remain hard gates.

The four-Gate topology therefore optimizes accepted milestone throughput without pretending that all Gate outcomes are independent.

It also solves the practical context problem:

- Gate 0 no longer carries Gate 1/2/3 coordination history;
- Gate 1/2/3 do not inherit long Gate-0 debugging history;
- Codex prompts can continue to use fresh sessions because durable memory resides in GitHub;
- each coordinator can recover from repository state rather than one long conversation.

The design deliberately rejects four controllers writing the same physical checkout. Separate linked worktrees are mandatory because simultaneous branch/index/working-tree mutation in one checkout is unsafe.

---

## 3. Logical architecture

```text
                         CURRENT PROJECT AUTHORITY
                   canonical main + governing contracts
                                  |
                    immutable portfolio authority ref
                                  |
              +-------------------+-------------------+
              |                   |                   |
              v                   v                   v
           GATE 0              GATE 1              GATE 2              GATE 3
        ChatGPT coord.       ChatGPT coord.       ChatGPT coord.       ChatGPT coord.
              |                   |                   |                   |
        Codex controller     Codex controller     Codex controller     Codex controller
              |                   |                   |                   |
        Gate-0 worktree      Gate-1 worktree      Gate-2 worktree      Gate-3 worktree
              |                   |                   |                   |
        rolling frontier     rolling frontier     rolling frontier     rolling frontier
              |                   |                   |                   |
       immutable milestone  immutable milestone  immutable milestone  immutable milestone
              +-------------------+---------+---------+------------------+
                                            |
                              temporary portfolio reconciliation
                                            |
                                  whole-state verification
                                            |
                                   explicit promotion path
                                            |
                                           main
```

There is no permanently active fifth controller in the initial architecture. Portfolio reconciliation is opened when a cross-Gate contract change, checkpoint integration, or whole-state certification is actually required.

---

## 4. Admin/canonical worktree contract

The existing path:

`/Users/yusuf/Repos/video-intelligence-pipeline`

becomes the canonical/admin/reconciliation worktree.

Normal Gate implementation work must not use it as a writable Gate workspace.

Its responsibilities are limited to activities such as:

- canonical `main` synchronization and verification;
- worktree administration/bootstrap;
- independent reconciliation after terminal Gate tasks;
- portfolio integration/checkpoint work when separately authorized;
- current-state/handoff maintenance under `STATE_MAINTENANCE_PROTOCOL.md`;
- read-only inspection of Gate branches and milestones.

Gate controllers may read repository authority from this Git repository/remote but may not treat the admin worktree as their scratch space.

The existing `MAIN_AGENT_SYNC_PROTOCOL` remains authoritative for actual canonical-main work. Gate controller branches are not permitted to self-promote to `main`.

---

## 5. Gate worktree and Codex-project contract

The desired mapping is:

```text
ChatGPT Gate 0 coordinator
  -> Codex project: Video Intelligence Pipeline — Gate 0
  -> /Users/yusuf/Repos/video-intelligence-pipeline-gate0

ChatGPT Gate 1 coordinator
  -> Codex project: Video Intelligence Pipeline — Gate 1
  -> /Users/yusuf/Repos/video-intelligence-pipeline-gate1

ChatGPT Gate 2 coordinator
  -> Codex project: Video Intelligence Pipeline — Gate 2
  -> /Users/yusuf/Repos/video-intelligence-pipeline-gate2

ChatGPT Gate 3 coordinator
  -> Codex project: Video Intelligence Pipeline — Gate 3
  -> /Users/yusuf/Repos/video-intelligence-pipeline-gate3
```

Each Gate worktree has one long-lived controller branch for the active portfolio epoch. The first planned naming convention is:

```text
controller/gate0/portfolio-v1
controller/gate1/portfolio-v1
controller/gate2/portfolio-v1
controller/gate3/portfolio-v1
```

The branch name is mutable bookkeeping; accepted handoffs always bind to immutable milestone SHAs.

A Gate Codex controller may create isolated child branches/worktrees for its own lanes under the repository's existing subagent lane protocol. It may not create child worktrees that edit another Gate's controller-owned paths or another controller branch.

---

## 6. Two-base model: portfolio authority vs Gate execution base

One shared base SHA is insufficient because current accepted implementation work may live on Gate-specific certified/closeout branches rather than canonical `main`.

Every Gate activation therefore binds two immutable references:

### 6.1 `PORTFOLIO_AUTHORITY_SHA`

The verified canonical-main SHA that defines current project-wide authority, handoff, constraints, shared contract versions, and portfolio epoch.

### 6.2 `GATE_EXECUTION_BASE_SHA`

The exact accepted substantive/closeout lineage from which that Gate must continue implementation.

For a new Gate with no prior implementation lineage, `GATE_EXECUTION_BASE_SHA` may equal `PORTFOLIO_AUTHORITY_SHA`.

For Gate 0, it may instead point to the latest independently accepted Gate-0 lineage after the currently running provider-probe diagnostic is terminally reconciled.

No controller may guess either SHA.

The bootstrap task must resolve both from current verified repository state immediately before worktree creation.

This avoids forcing unfinished/branch-local Gate implementation into canonical `main` merely to create parallel worktrees.

---

## 7. Current Gate-0 continuity rule

The provider-shaped Stage-B diagnostic already in progress is not interrupted, rebased, or subsumed by this design.

Gate-0 portfolio bootstrap must wait until:

1. the current diagnostic returns a terminal disposition;
2. an independent reconciliation verifies it against GitHub;
3. the latest Gate-0 accepted execution base is recorded;
4. the four-Gate bootstrap plan resolves the resulting Gate-0 `GATE_EXECUTION_BASE_SHA`.

The future Gate-0 coordinator takes over from that reconciled state. It does not restart Gate 0 from `main` or replay completed Stage-A/Stage-B work without evidence-based reason.

---

## 8. Gate coordinator scopes

### 8.1 Gate 0 — Diagnostic Retrieval

Question:

> Can one bounded local semantic visual-retrieval arm materially improve useful-moment discovery over a transparent metadata baseline?

Gate-0 coordinator owns only Gate-0 planning/execution, including the current native-macOS execution-boundary closure and later Gate-0 diagnostic retrieval work when authorized.

It may not turn Gate 0 into Gate-1 benchmarking, Gate-2 scale infrastructure, or Gate-3 editing/product work.

Current maturity remains repository-defined; at this design base it is `M3_SYNTHETIC_READY` with Stage A certified and Stage B still evidence-blocked.

### 8.2 Gate 1 — Representation / Capability Benchmark

Question:

> Which representation, modality, model, provider, or retrieval capability deserves broader study?

Preparatory parallel work may include:

- benchmark/preregistration contracts;
- representation/capability adapter interfaces;
- provider-neutral fake seams;
- synthetic fixtures;
- metric/reporting harnesses;
- model/capability registry structures;
- deterministic comparison/test infrastructure.

Actual benchmark execution, winner selection, or provider/model promotion remains outcome- and authorization-gated.

### 8.3 Gate 2 — Reliability / Scale

Question:

> What restart, recovery, indexing, queueing, caching, persistence, or scheduling mechanisms are actually justified by measured workload/failure evidence?

Preparatory parallel work may include:

- failure-injection harnesses;
- restart/resume/idempotency contracts;
- capacity measurement instrumentation;
- recovery evidence schemas;
- synthetic queue/cache/persistence seam tests;
- evidence-to-mechanism decision rules.

It must not pre-commit the architecture to Redis, Kafka, a durable queue, vector service, distributed scheduler, cache hierarchy, or other infrastructure before measured deficit evidence justifies it.

### 8.4 Gate 3 — Editing / QC

Question:

> Can eligible candidates be deterministically refined into attributable edit decisions, edit plans, renders, and QC evidence?

Synthetic preparatory work may include:

- source-native PTS/timebase refinement contracts;
- VFR fixtures;
- candidate-to-refinement interfaces;
- edit-decision and edit-plan schemas;
- synthetic OTIO/export adapters;
- technical QC checks;
- synthetic render/revision fixtures;
- evidence-preserving editorial handoff contracts.

Protected-media editing/export, production promotion, or editorial automation remains separately authorized.

---

## 9. Gate maturity ceilings and dependency gates

Use the existing maturity model:

```text
M0_NOT_STARTED
M1_CONTRACTED
M2_SCAFFOLDED
M3_SYNTHETIC_READY
M4_OUTCOME_GATED_READY
M5_GATE_EVIDENCE_COMPLETE
```

The portfolio objective is not to give every Gate an arbitrary percentage. It is to advance every authorized reversible surface until its next real evidence dependency.

Initial policy:

- Gate 0 continues from its current measured maturity and may advance only under its existing authorization boundaries;
- Gate 1 may advance preparatory work toward M3/M4 but cannot select a winner from unexecuted evidence;
- Gate 2 may advance measurement/fault/recovery scaffolding toward M3/M4 but cannot adopt scale mechanisms without measured deficits;
- Gate 3 may advance synthetic temporal/edit/QC preparation toward M3/M4 but cannot make real protected-media editorial claims.

A controller encountering an unmet outcome dependency does not stop the whole Gate if unrelated READY preparatory work remains. It parks the blocked dependency cone and continues useful authorized work.

---

## 10. ChatGPT coordinator contract

Each ChatGPT Gate conversation is a control-plane coordinator, not the default implementation writer.

Every fresh Gate conversation must begin by establishing:

```text
I AM THE GATE-N COORDINATOR.
I MAY COORDINATE ONLY GATE N.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN MY GATE, ALTER SHARED CONTRACTS UNILATERALLY,
PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.
```

Before issuing a Codex task it must:

1. verify current canonical GitHub state;
2. read the required fresh-session repository documents;
3. read its Gate-local ledger/current milestone;
4. verify `PORTFOLIO_AUTHORITY_SHA` and its `GATE_EXECUTION_BASE_SHA` or accepted successor milestone;
5. verify cross-Gate dependency bindings;
6. classify the requested work as Gate-local, shared-contract, cross-Gate dependent, or unauthorized;
7. issue work only inside its Gate authority;
8. preserve explicit stop conditions and prohibited actions.

After Codex returns a terminal report, the coordinator independently verifies repository evidence before deciding the next Gate-local task.

A Gate coordinator does not update another Gate's ledger.

---

## 11. Codex controller contract

Each Gate Codex project is rooted at exactly one Gate worktree.

A Gate controller:

- works only on its controller branch and isolated child lanes;
- follows `AGENTS.md`, `SUBAGENT_LANE_PROTOCOL.md`, and applicable Superpowers routing;
- uses Luna Medium for repository subagents unless explicitly overridden by later user authority;
- maximizes useful dependency-safe subagent parallelism;
- preserves exclusive writer ownership;
- publishes immutable candidate/milestone SHAs and durable receipts;
- may read other Gate branches/receipts when needed for dependency validation;
- may not write another Gate's branch/worktree;
- may not modify shared contracts unilaterally;
- may not write canonical `main`;
- may not use the admin worktree as a writable execution surface;
- must stop or park work when authority/dependency/resource limits are unresolved.

The controller branch is the durable Gate-level execution surface. Child branches remain scoped implementation/review lanes under existing repository policy.

---

## 12. Shared contracts

Path separation alone is not semantic isolation.

A file such as a candidate schema, evidence schema, temporal-coordinate contract, representation interface, or artifact identity contract can affect several Gates even when only one file is modified.

The initial portfolio epoch therefore uses an immutable `SHARED_CONTRACT_SET`.

Each shared contract binding records at minimum:

```text
contract_id
owner
exact_sha_or_blob
consuming_gates
required_maturity_or_disposition
```

During one portfolio epoch, a Gate controller may not silently change a shared contract.

If a change is required:

```text
Gate controller
  -> durable shared-contract change request
  -> park affected dependency cone
  -> temporary portfolio reconciliation
  -> explicit disposition / new approved contract ref
  -> affected consumers revalidate or rebase in a new portfolio epoch
```

The first portfolio activation keeps shared contracts immutable. Live mutable contract epochs are deferred until measured evidence shows that immutable contracts are the dominant bottleneck.

---

## 13. Cross-Gate dependency bindings

Dependencies must bind to immutable evidence, not symbolic phrases such as "latest Gate 1".

A consuming task binds dependencies in a form conceptually equivalent to:

```text
Gate-1 milestone @ exact candidate SHA
Gate-1 receipt @ exact blob/commit SHA
Shared contract @ exact SHA
Required disposition = PASS / accepted state
```

If an upstream Gate later advances, an already activated consumer does not silently inherit the newer result.

It continues against its frozen dependency or explicitly enters stale/revalidation disposition.

This preserves reproducibility and prevents cross-Gate race conditions.

---

## 14. Ownership model

Ownership is semantic and path-based together.

Three categories exist:

### Gate-local owner

May modify Gate-local implementation/docs/tests assigned to that Gate.

### Shared-contract owner

May prepare a proposed shared-contract change only through the portfolio change process; no consumer may self-promote it.

### Consumer

Read-only with respect to the shared contract and bound to an exact approved version.

No design assumes `src/gate0`, `src/gate1`, etc. are sufficient isolation. Existing shared/core paths must be classified by contract/ownership semantics before simultaneous writers are activated.

---

## 15. Gate-local durable memory

Conversation memory is never the only state carrier.

The later bootstrap plan must create Gate-local durable state surfaces owned only by the corresponding controller. The exact paths will be frozen in the implementation plan, but they must provide:

- Gate coordinator identity/scope;
- current portfolio authority binding;
- Gate execution-base/milestone binding;
- current maturity;
- READY/BLOCKED/PARKED work summaries;
- dependency bindings;
- active authorization refs;
- latest run/receipt pointers;
- current blockers;
- next Gate-local action.

Detailed run/lane evidence continues to live under the repository's existing `docs/agent-runs/` conventions.

The shared canonical `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` remains independent-reconciliation-owned and is not turned into a four-writer hot spot.

---

## 16. Portfolio reconciliation

Portfolio reconciliation is a temporary activity, not a permanent fifth ChatGPT/Codex pair during initial rollout.

It is opened only when needed for:

- shared-contract change disposition;
- cross-Gate dependency conflict;
- portfolio checkpoint/integration;
- current-main drift reconciliation;
- whole-state certification;
- promotion decision preparation.

It runs from the admin/reconciliation worktree or a dedicated temporary integration worktree/branch under separate authority.

Gate controllers submit immutable milestones; they do not merge themselves into canonical `main`.

A checkpoint may combine zero, one, or several Gate milestones. There is no requirement to wait for all four Gates if the checkpoint objective does not depend on all four.

---

## 17. Resource/concurrency model

Four logical Gate controllers do not imply four unrestricted heavy local execution streams or ninety-six useful child agents.

The initial architecture separates:

```text
logical_controller_count = 4
active_candidate_writer_budget = measured / ramped
reasoning_subagent_budget = adaptive
heavy_local_exec_budget = tightly bounded
ffmpeg/model/runtime budget = independently bounded
canonical_integration_budget = 1
```

Initial activation uses a ramp:

1. provision all four logical Gate controllers/worktrees;
2. allow all four to perform read/review/planning/lightweight independent work;
3. start with at most two simultaneous candidate-writer controllers until host/rework evidence supports more;
4. expand to three and then four simultaneous writers only if accepted-milestone makespan improves without unacceptable contention/rework;
5. keep heavy local model/FFmpeg/resource-intensive execution separately serialized or bounded until a global host-resource lease mechanism is operational and measured.

The objective is certified portfolio throughput, not visible agent count.

Existing repository parallel-first policy remains in force inside each Gate, subject to these portfolio-level resource limits.

---

## 18. Static first-epoch resource policy

The first four-Gate epoch uses static conservative resource allocations rather than dynamic borrowing.

The later bootstrap/implementation plan must record per-controller limits and an aggregate host safety envelope before simultaneous heavy execution.

Dynamic borrowing between Gate controllers is deferred until contention measurements justify it.

No controller may infer that unused capacity in another Gate authorizes resource-heavy work outside its assigned envelope.

---

## 19. Git administrative safety

Git worktree administration is a shared repository operation even when working files are isolated.

During bootstrap and active portfolio operation:

- worktree add/remove/lock/prune operations are admin/reconciliation-owned;
- Gate controllers may create only their explicitly allowed child worktrees under existing lane policy;
- one Gate controller may not prune/remove another Gate's worktree;
- no `git clean`, hard reset, force push, reflog destruction, aggressive GC, or recovery-object pruning is implied;
- canonical-main synchronization remains serialized;
- branch movement is non-force unless separately and explicitly authorized.

---

## 20. Recovery model

Recovery is classified by failure type.

### Chat/session context loss

Required: recover from GitHub/current handoff, Gate-local ledger, run receipts, and immutable milestone SHAs.

### Gate controller process/session loss

Required: recover from remotely durable controller branch plus Gate-local ledger/receipts.

### Host/storage loss

Initial policy: controller branches and accepted milestones must be remotely durable; in-flight child work follows existing repository durability policy. The first implementation plan must explicitly state whether any additional remote child checkpointing is warranted.

Do not claim universal host-loss recovery merely because local worktrees exist.

---

## 21. Gate startup sequence

The four-Gate topology is not activated from the currently moving Gate-0 diagnostic state.

Required sequence:

1. allow the current Gate-0 provider-probe diagnostic to finish;
2. independently reconcile its terminal evidence;
3. verify canonical `main` and current governing docs;
4. approve this written design;
5. create an executable bootstrap/activation plan with `writing-plans`;
6. freeze the initial portfolio authority/base references and Gate execution bases;
7. verify recovery/remote durability prerequisites;
8. create the four Gate controller branches and linked worktrees;
9. initialize Gate-local coordinator/controller ledgers;
10. bind each Codex project to its Gate worktree;
11. bootstrap the four ChatGPT coordinator conversations from repository authority;
12. activate work according to maturity ceilings, dependencies, and resource ramp.

No step authorizes protected archive access, Gate promotion, cloud/provider inference, destructive cleanup, or other separately controlled effects.

---

## 22. What the later local bootstrap Codex should do

A later, separately generated executable bootstrap plan will be designed so that the user can give the admin-root Codex a short instruction equivalent to:

> Read the authoritative portfolio-bootstrap plan in GitHub and execute it exactly.

That plan will contain the commands/checks required to:

- verify the admin repository and canonical remote state;
- verify no conflicting worktrees/branches exist;
- preserve the existing admin path unchanged as the admin/reconciliation worktree;
- create the four controller branches from their explicitly resolved execution bases;
- create four sibling linked worktree folders;
- validate each folder's branch/HEAD/remote identity;
- initialize only the authorized Gate-local control surfaces;
- verify isolation and recovery metadata;
- stop before actual Gate implementation unless the activation plan separately authorizes it.

The worktrees will be materialized by Git, not by manually copying repository files among directories.

This executable bootstrap file is intentionally not created by this design document. Under Superpowers methodology it follows written-spec approval and `writing-plans`.

---

## 23. Rejected or deferred alternatives

### Four controllers in one physical checkout

**Rejected.** Concurrent branch/index/working-tree state is unsafe and creates avoidable interference.

### Four independent clones/repositories

**Deferred/rejected as default.** They duplicate object storage and complicate cross-Gate history/integration. Reconsider only if linked-worktree Git contention or isolation failure is measured.

### Four controllers that can all merge to `main`

**Rejected.** Canonical integration remains serialized and independently reconciled.

### Path-only Gate isolation

**Rejected.** Shared semantic contracts can cross paths/Gates.

### Mutable shared contracts during first epoch

**Deferred.** First epoch freezes shared-contract refs.

### Permanent fifth Portfolio Integrator

**Deferred.** Use temporary reconciliation/checkpoint sessions until measured cross-Gate dependency traffic justifies a live integrator.

### Fixed 4 x 24 subagent target

**Rejected.** Concurrency follows useful READY work and host/controller evidence.

### Gate-specific Superpowers skills

**Rejected.** Gate authority remains in repository specs/plans/contracts; skills remain reusable process methods.

### Gate 2 speculative production infrastructure

**Rejected.** Reliability mechanisms require measured deficit evidence.

### Gate 1 winner selection before valid benchmark evidence

**Rejected.** Preparatory benchmark infrastructure may advance; outcome selection remains gated.

---

## 24. Success criteria for this orchestration architecture

The architecture is successful if it enables:

- four independently recoverable Gate coordination streams;
- no working-tree/index interference between Gate controllers;
- useful reversible work to proceed without unnecessary global barriers;
- exact cross-Gate dependency provenance;
- no unilateral shared-contract drift;
- clear maturity/evidence ceilings;
- bounded host/resource contention;
- immutable Gate milestone handoffs;
- one controlled path for portfolio integration and canonical promotion;
- fresh ChatGPT/Codex sessions to recover state from GitHub without depending on old chat context.

It is not considered successful merely because four Codex windows are busy.

---

## 25. Approval boundary

This document records the architectural design requested by the user.

It does **not** yet authorize:

- creation/removal of local worktrees;
- creation of controller branches for execution;
- activation of Gate 1/2/3 implementation;
- alteration of the currently running Gate-0 diagnostic;
- protected/archive media access;
- provider/cloud inference;
- Gate promotion;
- destructive Git operations.

After user review/approval of this written spec, the next Superpowers step is `writing-plans` to create one executable portfolio-bootstrap/activation plan. That plan will be the future single GitHub file the admin-root Codex is instructed to read and execute.
