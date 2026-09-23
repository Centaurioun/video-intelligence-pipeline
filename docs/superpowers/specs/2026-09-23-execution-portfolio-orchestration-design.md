# Execution Portfolio Orchestration Design v1

**Status:** planning/design draft for owner review; no product implementation authority is created by this document  
**Branch:** planning/execution-portfolio-orchestration-v1  
**Base:** canonical main at 12e3b199591511f46c9e885008ad69237f462fb7  
**Purpose:** define the execution-first operating model for completing the remaining Video Intelligence Pipeline product work with multiple parallel Codex/DeepSeek roots, aggressive useful subagent delegation, bounded failure remediation, durable machine-readable execution memory, isolated Git worktrees, and final-only review/certification.

---

## 1. Intent

The project is entering an execution-first epoch.

The primary objective is to complete useful product code and working capabilities as quickly as safely possible. Review, certification, audit-document churn, and repeated planning cycles are not the normal development loop for this epoch. They are deferred until the remaining executable product work is substantially complete, unless the owner explicitly requests them earlier.

This design is intentionally optimized for:

- high wall-clock throughput;
- many genuinely useful concurrent agents;
- clean context windows for root orchestrators and area leads;
- strong Git isolation;
- durable recovery after agent closure or context compaction;
- bounded debugging rather than infinite remediation;
- explicit problem memory, including failed and successful solution attempts;
- minimal development-time documentation;
- controlled convergence of independently developed milestone branches;
- preservation of all existing source, temporal, evidence, and authorization boundaries.

This design does not itself authorize protected/archive-media execution, provider/cloud activity, model downloads, production export, Gate promotion, destructive Git operations, or any other previously restricted activity.

---

## 2. Development epoch policy

### 2.1 Code-completion first

The default allocation of agent capacity is:

1. BUILD — code, tests, fixtures, schemas/configuration genuinely required by the code;
2. ENABLE — interfaces, migrations, tooling, adapters, data paths, or prerequisites that unlock BUILD work;
3. REPAIR — systematic debugging and bounded fixes for failures encountered during execution.

The following are not normal intermediate lane types during this epoch:

- REVIEW;
- CERTIFY;
- RECERTIFY;
- AUDIT;
- documentation-only analysis waves.

Task review, batch review, certification, and recertification are deferred to a later owner-directed final phase.

### 2.2 Verification is not review

The following remain mandatory engineering work and are not classified as review/certification:

- test-driven development for behavior changes;
- focused unit tests;
- integration and regression tests;
- deterministic/static checks;
- reproducibility checks where relevant;
- verification-before-completion;
- systematic-debugging for unexpected failures;
- source-preservation checks;
- temporal/PTS correctness checks;
- secret checks and Git safety checks;
- runtime verification required to establish that the milestone actually works.

### 2.3 Final review is a later phase

A final project review/certification phase may be created only after the remaining major execution blocks have been completed and integrated, or earlier if the owner explicitly requests it.

Until then:

- no reviewer swarm;
- no certifier swarm;
- no repeated review/remediation/certification loop;
- no review memo generation as routine development output.

External owner-controlled ChatGPT inspection may occur between Goals, but it is not automatically an execution gate unless the owner says so.

---

## 3. Goal semantics

### 3.1 Goal means milestone

A Codex/DeepSeek Goal is a meaningful product milestone, not a micro-task.

A suitable Goal should normally:

- contain several independent or partially independent execution fronts;
- support sustained delegation to multiple workers;
- produce a materially new working capability;
- be large enough that a five-minute single-edit completion would normally indicate under-scoping;
- terminate on capability completion or a genuine hard blocker, not merely because one internal task finished.

Wall-clock duration is not itself a contract. The design goal is sustained useful work, not an artificial minimum runtime.

### 3.2 Internal units

Inside a Goal, the orchestrator may create many small scheduler nodes. A Goal can therefore contain dozens of implementation, enabling, repair, migration, test, or integration tasks without exposing those nodes to the owner as separate Goals.

### 3.3 Goal terminal states

Recommended execution-oriented terminal states:

- GOAL_COMPLETE;
- GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS;
- GOAL_BLOCKED_AUTHORIZATION;
- GOAL_BLOCKED_EXTERNAL_PREREQUISITE;
- GOAL_BLOCKED_TECHNICAL_EXHAUSTION;
- GOAL_BLOCKED_DESTRUCTIVE_OR_IRREVERSIBLE_ACTION;
- GOAL_BLOCKED_ARCHITECTURE_DECISION.

A nonblocking open problem does not prevent GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS.

---

## 4. Portfolio-level parallelism

### 4.1 Multiple root Codex sessions

The remaining product work should be decomposed into large execution blocks. When blocks are independent or only weakly coupled, multiple root Codex sessions may run simultaneously.

Illustrative topology:

- Root A — Milestone A;
- Root B — Milestone B;
- Root C — Milestone C;
- Root D — Milestone D.

The letters are placeholders, not permanent project identities.

Each root:

- receives one bounded milestone Goal;
- receives an exact frozen base SHA;
- receives an expected write/ownership domain;
- works on its own branch and linked worktree;
- does not merge to main;
- does not merge another root's branch;
- does not repair another root's branch;
- may use its own hierarchy of subagents;
- persists code and execution state independently.

### 4.2 Same repository, separate linked worktrees

Use one repository/object store with linked worktrees rather than multiple permanent clones.

Preferred local shape:

    /Users/yusuf/Repos/video-intelligence-pipeline/
      .git/
      .worktrees/
        milestone-a/
        milestone-b/
        milestone-c/
        milestone-d/
        integration-.../

The actual placement may differ if Git safety or the Codex App requires another linked-worktree location, but the conceptual rule is one repository with isolated worktrees.

The .worktrees path must be safely ignored before use if it lives inside the primary working tree.

### 4.3 No main mutation during portfolio execution

Parallel execution roots do not merge to main.

Main remains the stable authority/integration target until the owner explicitly authorizes a final integration step.

Execution branches may be pushed for remote durability when the governing Goal explicitly permits safe non-force branch pushes. Such pushes do not authorize main integration.

### 4.4 Frozen common base when practical

Parallel roots should preferably start from one common frozen base SHA.

Benefits:

- easier changed-path comparison;
- easier provenance;
- easier overlap detection;
- clearer ownership;
- simpler later convergence analysis.

When a true dependency requires one block to start from another completed block, that dependency should be represented explicitly rather than forcing a false common base.

---

## 5. Portfolio DAG and sharding

Before starting a multi-root execution wave, create an Execution Portfolio DAG.

For every proposed milestone block record:

- milestone identifier;
- product capability outcome;
- exact base SHA;
- PARALLEL_CLASS:
  - INDEPENDENT;
  - SOFT_DEPENDENCY;
  - HARD_DEPENDENCY;
- expected write domain;
- shared interfaces likely to be consumed;
- required upstream capabilities;
- prohibited scope;
- completion tests or observable capability;
- known problem dependencies.

Only blocks whose dependency relationship permits it should run simultaneously.

The planning goal is not to guarantee zero overlap. The planning goal is:

> predict and prevent obvious overlap; isolate writers; record unavoidable shared-surface changes; reconcile actual overlap later from real Git evidence.

---

## 6. Root-agent architecture

### 6.1 Tier 0 — Root Orchestrator

The root agent is primarily:

- authority interpreter;
- Goal decomposer;
- dependency-DAG owner;
- scheduler;
- worktree/branch coordinator;
- path-ownership allocator;
- integration owner inside its own milestone branch;
- incident adjudicator;
- remote-checkpoint owner when authorized;
- milestone verifier.

The root should avoid substantive coding whenever a clean delegation boundary exists.

The root context is the control plane, not the workbench.

### 6.2 Tier 1 — Area Leads

A broad Goal may create several Area Leads, for example:

- semantic/indexing;
- archive/source lifecycle;
- temporal/refinement;
- editorial/plan;
- render/QC;
- runtime/recovery;
- CLI/API;
- migration/shared contracts.

The actual areas are Goal-specific.

An Area Lead:

- receives a clean self-contained context;
- owns a coherent subsystem frontier;
- decomposes its scope into worker tasks;
- may spawn Tier-2 workers when the Goal explicitly authorizes nested delegation;
- tracks dependencies and path ownership inside its area;
- escalates only compact state to the root;
- does not merge to main.

### 6.3 Tier 2 — Ephemeral Workers

Workers perform the substantive work:

- implementation;
- tests;
- fixtures;
- bounded refactors;
- migrations;
- focused research needed to implement;
- debugging;
- measurements required by the Goal.

Workers are disposable.

When a worker finishes:

1. authorized code/tests/state are committed;
2. its compact execution state is persisted;
3. its parent verifies the result sufficiently for scheduling/integration;
4. the child is closed/terminated;
5. its slot is immediately reusable.

A finished child is never retained merely to preserve knowledge.

### 6.4 Maximum hierarchy depth

Default maximum hierarchy:

Root Orchestrator -> Area Lead -> Worker.

Workers should not spawn another generation by default.

If a worker discovers a need for additional specialization, it returns the need to its Area Lead, which may spawn another worker. This keeps delegation understandable and prevents uncontrolled recursive agent trees.

---

## 7. Model routing

### 7.1 Codex

Repository policy should become version-agnostic at the family level:

- requested family: LUNA;
- reasoning effort: medium.

Do not permanently hard-code gpt-5.6-luna as the conceptual policy.

At runtime the root must:

1. inspect the actual spawn/model allowlist exposed by the current Codex harness;
2. resolve the currently available Luna-family model identifier;
3. explicitly set both model and reasoning effort on every spawn;
4. verify the effective child model/reasoning through supported runtime metadata when possible;
5. record requested family, resolved model, effective model, and effective reasoning.

No silent fallback to a non-Luna family should be accepted when the Goal requires Luna Medium.

The root itself may be launched by the owner on the desired current Luna generation.

### 7.2 DeepSeek

The common orchestration architecture is executor-neutral.

DeepSeek continues to use the currently verified repository model/routing policy until the owner explicitly replaces it with a newer named DeepSeek policy. Do not invent or normalize an ambiguous model/preset name without verification.

The shared behavior across Codex and DeepSeek is:

- milestone Goal;
- hierarchical delegation;
- clean child contexts;
- rolling frontier;
- durable state;
- bounded remediation;
- isolated writers;
- no intermediate review/certification;
- convergence before final integration.

---

## 8. Context-window hygiene

### 8.1 Clean child contexts

Subagents should use isolated/clean context whenever the harness supports it. For Codex, prefer the equivalent of fork_turns=none for workers and Area Leads.

Do not copy the root's full conversation into each child.

### 8.2 Self-contained task packets

Each child receives only what it needs:

- Goal/run/lane identity;
- exact base SHA;
- expected head or parent state where relevant;
- exact task;
- authority/prohibitions;
- read paths;
- write paths or write domain;
- consumed interfaces;
- required tests;
- relevant problem IDs;
- artifact/state paths;
- model/reasoning requirement.

### 8.3 Compact handoffs

Do not return long prose, full diffs, long logs, or internal analysis to the parent.

A compact handoff should contain fields such as:

- STATUS;
- TASK/LANE;
- BASE_SHA;
- HEAD_SHA;
- CHANGED_PATHS;
- PUBLIC_INTERFACES_CHANGED;
- SHARED_SURFACES_TOUCHED;
- NEW_DEPENDENCIES;
- SCHEMA_OR_MIGRATION_CHANGES;
- TEST_ENTRYPOINTS;
- OPEN_PROBLEM_IDS;
- BLOCKER;
- STATE_PATH.

Detailed recoverable information belongs in Git/code/tests or machine-readable execution state.

### 8.4 Context Curator

A broad Goal may maintain a sibling Context Curator / State Curator.

The curator:

- is not a reviewer;
- does not judge code quality;
- does not certify;
- does not make canonical product decisions;
- reads machine state and compact worker results;
- deduplicates scheduling information;
- identifies READY/ACTIVE/BLOCKED/COMPLETE nodes;
- identifies free ownership surfaces;
- surfaces dependencies and problem IDs;
- produces a compact state summary for the root.

If the curator context becomes large, close it and create a fresh curator that reconstructs state from the repository.

---

## 9. Concurrency policy

### 9.1 No artificial fixed agent count

Do not set a mandatory number such as exactly 20 or exactly 40 children.

Instead:

> use as much useful concurrency as the current harness, dependency frontier, write ownership, and machine/runtime capacity safely allow.

A Goal should aggressively delegate whenever READY work exists.

If only five genuinely independent tasks are ready, use five.

If twenty are genuinely ready and the harness supports them, use twenty.

Do not keep slots idle while useful dependency-safe work exists.

Do not manufacture duplicate tasks merely to occupy slots.

### 9.2 Rolling frontier

Do not wait for artificial wave completion.

Operating loop:

1. discover READY work;
2. allocate ownership;
3. spawn;
4. while children run, continue scheduler/integration work;
5. when a child completes, verify its state;
6. integrate/adjudicate inside the milestone branch;
7. close the child;
8. unlock dependent work;
9. refill the freed slot immediately.

This is continuous rolling-frontier scheduling.

### 9.3 Heavy resource constraints remain separate

Large logical agent counts do not create permission for unlimited heavy model, FFmpeg, GPU/MPS, media, or external-resource execution.

Resource leases remain governed by actual measured capacity and current authority.

---

## 10. Minimal durable execution state

### 10.1 No documentation treadmill

Normal execution should not generate:

- review memos;
- certification memos;
- recertification records;
- long audit narratives;
- per-agent Markdown essays;
- redundant status documents.

### 10.2 Machine-oriented state

Where execution state must survive agent closure or context compaction, prefer a compact machine-readable surface such as:

    .orchestration/
      runs/<goal-id>/
        state.jsonl
        areas/
        lanes/
        incidents/
        convergence/

The exact path and schema may be finalized in the later implementation plan.

These files are scheduler/execution memory, not product architecture documentation.

They may remain execution-branch-local unless a later integration decision determines that a subset should become durable project history.

### 10.3 Git remains the primary engineering memory

Code history belongs in commits.

Tests prove behavior.

Machine state tracks scheduler/problem state.

Long narrative reasoning is not required for routine execution.

---

## 11. Problem Catalog

### 11.1 Purpose

The project needs durable memory for failures without allowing debugging to consume an entire Goal indefinitely.

The Problem Catalog records:

- unresolved problems;
- resolved problems;
- failed remediation approaches;
- successful remediation approaches;
- evidence;
- approaches deliberately not attempted and why;
- recurrence signatures;
- dependencies and impact.

The catalog is a troubleshooting knowledge base and scheduling input, not a review document.

### 11.2 Problem dimensions

Use two independent dimensions.

Severity:

- LOW;
- MEDIUM;
- HIGH;
- CRITICAL.

Frontier impact:

- NON_BLOCKING;
- TASK_BLOCKER;
- AREA_BLOCKER;
- GOAL_BLOCKER.

Severity describes consequence.

Frontier impact describes scheduler effect.

A HIGH/NON_BLOCKING issue and a MEDIUM/GOAL_BLOCKER issue are both possible.

### 11.3 Recommended fields

Each problem record should contain enough structured data to answer:

- what failed;
- what was expected;
- what was observed;
- where it occurred;
- when it first/last occurred;
- current severity;
- current frontier impact;
- root-cause state;
- known root cause, if established;
- evidence refs;
- each remediation generation:
  - hypothesis;
  - action;
  - result;
  - tests;
  - commit/ref;
  - failure reason;
- plausible approaches not attempted;
- why each was not attempted;
- successful resolution, if any;
- proof of resolution;
- reusable solution notes;
- recurrence signature;
- blocked descendants/dependencies;
- next action.

### 11.4 Resolved problems are retained

Do not delete a resolved problem.

A resolved record captures reusable engineering knowledge:

- symptom;
- cause;
- failed attempts;
- working solution;
- proof;
- relevant commit/tests.

Future workers should search the catalog before repeating expensive debugging.

---

## 12. Bounded autonomous remediation

### 12.1 A failure is not automatically a Goal boundary

Unexpected failure enters Superpowers systematic-debugging.

Before behavior-changing mutation:

1. reproduce or characterize the failure;
2. preserve evidence;
3. form a root-cause hypothesis;
4. add or identify a RED regression when applicable;
5. apply the smallest justified fix;
6. verify focused GREEN behavior;
7. update the Problem Catalog.

### 12.2 Remediation generation

A remediation generation is not every command or experiment.

One generation means approximately:

root-cause hypothesis -> evidence -> concrete fix -> verification result.

Logs, source inspection, or multiple diagnostic commands supporting the same hypothesis are part of one generation.

### 12.3 Default budget

Default maximum:

three root-cause-confirmed failed remediation generations for the same load-bearing problem.

Do not guess a fourth fix merely because agents remain available.

After exhaustion:

- record the complete problem state;
- park only the affected task/area descendants;
- continue every other dependency-safe frontier;
- terminate the incident workers;
- surface the problem at Goal completion.

If the unresolved problem is a GOAL_BLOCKER and no useful READY work remains, terminate with the appropriate blocker.

### 12.4 Incident Cell

Simple failures may use one debugger.

Hard failures may spawn a focused incident cell such as:

- reproducer;
- code-path investigator;
- environment/state investigator;
- Git/history/problem-catalog investigator.

These are repair agents, not reviewers.

After evidence converges, use a fresh repair worker for the actual behavior-changing fix when useful.

### 12.5 Problem Resolution Goals

Do not open a cleanup Goal on a fixed cadence such as after every Goal or every third Goal.

Open a dedicated Problem Resolution Goal when evidence shows it is worthwhile, for example:

- an unresolved problem becomes a prerequisite for the next milestone;
- the same problem recurs across Goals;
- several problems share one root-cause family;
- HIGH blockers accumulate enough to reduce useful frontier throughput;
- no further product work is READY without resolving the cataloged blockers.

This keeps maintenance event-driven rather than bureaucratic.

---

## 13. Unplanned overlap during parallel roots

### 13.1 Expected ownership is guidance plus isolation

Each parallel root gets an expected write domain.

However, real implementation may reveal a necessary shared surface that planning did not predict.

The root should not automatically stop merely because it must touch a shared interface.

Instead it records an explicit unplanned shared-surface event, including:

- path/interface;
- reason;
- exact change;
- affected assumptions;
- dependent milestone if known.

A suitable machine field is UNPLANNED_SHARED_SURFACE.

### 13.2 Roots remain isolated

Even when two roots modify the same path:

- each modification occurs only in that root's own worktree/branch;
- neither root reads or mutates the other's working tree as a coordination mechanism;
- neither root attempts cross-branch repair;
- no premature merge is performed merely to make the branches agree.

Actual reconciliation is deferred to portfolio convergence after the execution blocks complete.

---

## 14. Portfolio convergence after parallel blocks

### 14.1 Do not merge immediately

After parallel milestone roots complete, the next step is not automatic merge.

Default convergence phases are:

1. ANALYZE ACTUAL OVERLAPS;
2. DESIGN RESOLUTIONS;
3. EXECUTE REMEDIATIONS;
4. INTEGRATE.

These correspond conceptually to the owner's illustrative E/F/G/H model, but the labels are not fixed identities.

### 14.2 Phase 1 — Convergence Analysis

Use a fresh root Codex when the portfolio is large enough to benefit from a clean context.

This root receives the exact completed branch heads.

Its job is read-mostly analysis, not merge.

It may use many subagents to inspect:

- per-branch changed paths;
- same-file overlap;
- public API/interface changes;
- schema/config changes;
- dependency changes;
- assumptions made by one branch about another subsystem;
- semantic conflicts that Git would not report;
- test/fixture contract interactions;
- problem-catalog interactions;
- migration/order constraints;
- likely integration ordering.

It records the findings on its own convergence branch/state surface.

It does not merge A/B/C/D merely because analysis is complete.

### 14.3 Phase 2 — Resolution Design

For substantial overlap, prefer a fresh root context.

It consumes the actual convergence findings and determines:

- which branch semantics should dominate;
- whether both changes can coexist;
- whether a shared interface needs a reconciled form;
- exact remediation tasks;
- dependency order;
- which fixes can run in parallel;
- which areas must remain serialized.

For trivial convergence findings, Phase 1 and Phase 2 may be combined. Do not force an extra root when there is no context or reasoning benefit.

### 14.4 Phase 3 — Remediation Execution

A fresh execution root may implement the agreed convergence fixes in an isolated reconciliation worktree/branch.

Use the same execution-first rules:

- many useful subagents;
- TDD;
- rolling frontier;
- bounded debugging;
- Problem Catalog;
- no reviewer/certifier swarm.

### 14.5 Phase 4 — Integration

Only after actual overlaps and required remediations are understood should an integration root combine the milestone branches in dependency-safe order.

The integration root:

- works on a separate integration branch/worktree;
- does not merge to canonical main;
- performs the actual branch integration;
- resolves remaining mechanical conflicts;
- runs integration/regression tests;
- verifies the combined capability;
- leaves main unchanged.

Final main integration remains a later explicit owner decision.

### 14.6 Phase boundaries are adaptive

Do not rigidly create four roots for every convergence.

Large/complex convergence:
- separate fresh roots are preferred for context cleanliness.

Small/trivial convergence:
- phases may collapse safely.

The default principle is fresh context when analysis, solution design, remediation, and integration are each substantial enough to contaminate or overload the previous context.

---

## 15. Root-to-root communication

Parallel milestone roots do not coordinate by chatting with one another.

Cross-root communication occurs through:

- Git commits;
- exact SHAs;
- machine-readable execution state;
- Problem Catalog entries;
- explicit interface/shared-surface metadata.

This prevents hidden context coupling and makes later reconciliation reproducible.

---

## 16. Remote/local bootstrap before execution

Before the first major execution portfolio begins, run a dedicated repository convergence Goal.

Its purpose is to make the local execution environment and remote repository state mutually understood without destructive synchronization.

Required behavior:

- inventory repository root, worktrees, branches, tags/refs, dirty state;
- fetch remote refs non-destructively;
- identify local-only commits;
- identify remote-only commits;
- fast-forward only when safe;
- safely push authorized ahead-only execution/planning branches when the Goal permits;
- preserve divergence rather than reset/rebase/force;
- preserve unknown dirty/untracked state until attributed;
- do not upload secrets, caches, media, build outputs, virtual environments, or unrelated scratch;
- verify canonical main/local main relationship;
- ensure required historical objects/branches for upcoming execution are locally available;
- finish with explicit local/remote state.

Prohibited during this bootstrap unless separately authorized:

- hard reset;
- git clean;
- force push;
- destructive branch/worktree deletion;
- reflog expiration/pruning;
- silent merge/rebase of divergence.

This bootstrap is Goal 0 conceptually, but the exact Goal text will be created later.

---

## 17. Superpowers routing for the execution epoch

Use Superpowers by trigger, not as a checklist.

### Portfolio/orchestration design
- brainstorming;
- writing-plans only after the design/spec is owner-approved.

### Isolated implementation
- using-git-worktrees.

### Independent READY work
- dispatching-parallel-agents.

### Behavior changes
- test-driven-development.

### Unexpected failures
- systematic-debugging.

### Completion assertions
- verification-before-completion.

### Explicitly deferred during ordinary execution
- requesting-code-review;
- receiving-code-review;
- review/certification workflows.

The existing subagent-driven-development skill contains review behavior that conflicts with the owner-directed final-only review policy. Therefore do not invoke it as the governing end-to-end execution workflow during this epoch unless a later owner-approved adaptation removes the intermediate review requirement. Its useful delegation concepts may be reflected by the repository's own hierarchical rolling-frontier policy without importing the review loop.

---

## 18. Expected remaining execution blocks

Do not assign fake percentages to project completion.

Current repository evidence supports capability-oriented blocks instead.

Provisional blocks for later portfolio planning include:

### Block A — Gate-0 Revision-18 V7 mechanical implementation
Implement the already approved Revision-18 V7 code scope, adapting terminal workflow to the current owner direction that intermediate review/certification is deferred.

### Block B — Semantic core productization
Move the persistent local semantic-index capability from experiment-shaped coupling toward stable product-owned source interfaces and lifecycle behavior.

### Block C — Multi-source/archive operational path
Generalize bounded one-file proof toward authorized multi-source inventory/index/incremental update/resume-recovery behavior without assuming protected/archive execution authority.

### Block D — Retrieval capability completion
Complete product-facing natural-language/text retrieval and appropriate seams for later image-reference/video-reference retrieval while preserving semantic timestamps as non-binding candidate evidence.

### Block E — Editorial/edit pipeline completion
Generalize candidate -> measured refinement -> human decision -> versioned plan -> safe non-production render/QC integration for real product use.

### Block F — Reliability/scale/restart
Add only reliability mechanisms justified by measured workload/failure evidence: restart, checkpoint, caching/index lifecycle, recovery, performance work, and other mechanisms as proven necessary.

### Block G — Production boundary
Production export/render, protected/archive expansion, provider/cloud/model activity, deployment, and Gate promotion remain separately authorized future boundaries, not automatically included in execution Goals.

These names and groupings are provisional. The later portfolio plan must inspect actual code dependencies and may split, combine, or reorder them.

---

## 19. Main integration policy

Canonical main is not a rolling development branch for this execution epoch.

Rules:

- no milestone root merges to main;
- no convergence analyst merges to main;
- no resolution designer merges to main;
- no remediation root merges to main;
- no integration root merges to main automatically;
- main integration occurs only after the owner has inspected the integrated execution state and explicitly authorizes it.

Repository-wide process-policy updates may still be placed on main only through a separately explicit owner-approved process.

---

## 20. Owner interaction model

The desired owner workflow is low-frequency and milestone-oriented.

Do not return merely because:

- one worker completed;
- one test failed;
- one ordinary bug was found;
- one child needs replacement;
- one internal dependency opened;
- one repair attempt failed.

Continue autonomously while useful authorized READY work remains.

Return to the owner for:

- milestone completion;
- authorization boundary;
- irreversible/destructive requirement;
- external credential/user interaction requirement;
- technical exhaustion that leaves no useful independent frontier;
- genuine architecture/product decision that cannot be resolved without changing higher authority.

---

## 21. Six-Cycle iterative refinement applied to this design

### Cycle 1 — Authority and purpose

Gap considered:
parallelism could accidentally widen execution authority or recreate the old review/certification treadmill.

Refinement:
separated code-completion work from review/certification; preserved all existing protected/provider/production/destructive boundaries; made final review a later owner-directed phase.

### Cycle 2 — Throughput and decomposition

Gap considered:
one long-lived root with many children still creates a single context and scheduling bottleneck.

Refinement:
added portfolio-level parallel roots plus child-level rolling-frontier concurrency. Large independent milestone blocks may execute simultaneously in isolated worktrees.

### Cycle 3 — Context-window pressure

Gap considered:
many worker results and debugging histories could refill root contexts despite subagent delegation.

Refinement:
clean child contexts, self-contained task packets, compact handoffs, Context Curator, machine-readable execution state, aggressive child closure, and fresh-root convergence phases.

### Cycle 4 — Failure and learning

Gap considered:
automatic debugging can become infinite; simply abandoning failures loses engineering knowledge.

Refinement:
introduced the Problem Catalog, independent severity/frontier-impact dimensions, retained resolved solutions, explicit not-attempted approaches, incident cells, and a three-generation remediation ceiling.

### Cycle 5 — Parallel branch convergence

Gap considered:
planning cannot predict every file/interface overlap, and Git textual conflicts do not capture semantic conflicts.

Refinement:
allowed isolated unplanned shared-surface changes with explicit recording; prohibited cross-root repair; introduced analysis-before-merge convergence and optional fresh roots for analysis, resolution design, remediation, and integration.

### Cycle 6 — Complexity/YAGNI

Gap considered:
the orchestration system itself could become another project and reintroduce documentation overhead.

Refinement:
limited hierarchy to three tiers, avoided fixed agent quotas, preferred simple JSON/JSONL execution state, deferred exact schema implementation, prohibited routine Markdown review/audit output, and made convergence phases collapsible when trivial.

---

## 22. Design invariants

The following should be treated as load-bearing for the later implementation plan:

1. execution-first until major remaining code is complete;
2. no intermediate reviewer/certifier swarms;
3. milestone-sized Goals;
4. multiple parallel root Codex sessions when blocks are dependency-safe;
5. one isolated branch/worktree per root;
6. no root merges to main;
7. hierarchical Root -> Area Lead -> Worker delegation;
8. maximum useful concurrency, no artificial agent quota;
9. clean child contexts and compact handoffs;
10. finished children close and slots recycle;
11. rolling-frontier scheduling;
12. machine-readable execution memory, not documentation churn;
13. durable Problem Catalog with failed/successful/not-attempted solution history;
14. maximum three root-cause-confirmed failed remediation generations per load-bearing problem by default;
15. park only affected DAG descendants and continue independent work;
16. record unavoidable unplanned shared surfaces;
17. analyze actual branch overlap before integration;
18. separate convergence analysis/resolution/remediation/integration when context or complexity justifies it;
19. later integration occurs on an isolated branch, not main;
20. main integration is an explicit owner decision;
21. Codex child policy is version-agnostic Luna family + medium reasoning resolved against the actual runtime allowlist;
22. final review/certification is a later separate epoch.

---

## 23. Next design step

This document is intentionally a design/specification, not the executable portfolio plan.

After owner review and iterative refinement, the next planning stage should:

1. verify the then-current repository state;
2. define Goal 0 repository convergence in exact operational terms;
3. inventory remaining executable capability gaps;
4. produce the Execution Portfolio DAG;
5. identify the first set of truly parallel milestone roots;
6. assign exact expected ownership domains;
7. identify hard/soft dependencies;
8. define completion tests/capability outcomes;
9. prepare the owner-facing Codex Goal packets;
10. leave convergence-phase Goal details adaptive until real branch heads exist.

No Codex execution should be started from this document alone.
