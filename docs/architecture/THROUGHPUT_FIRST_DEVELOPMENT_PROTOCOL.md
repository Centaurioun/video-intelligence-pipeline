# Throughput-First Development Protocol

**Status:** OWNER_APPROVED — active project process amendment  
**Approved:** 2026-09-20  
**Scope:** Video Intelligence Pipeline development until explicitly rescinded or a hard checkpoint below is reached.  
**Authority:** explicit owner authorization > this protocol > ordinary repository process defaults.  
**Non-goals:** this document does not authorize protected/archive media, provider/cloud/network activity, destructive Git, model downloads, real-media edit/export, Gate promotion, or production claims.

---

## 1. Purpose

The project is switching from assurance-heavy intermediate certification to **throughput-first functional completion**.

The default measure of progress is now:

> executable, integrated user-workflow capability

not:
- number of reviewed documents;
- number of certified intermediate artifacts;
- number of reconciliation records;
- number of audit waves.

The project should continue to use tests, reproducible evidence, source immutability, exact PTS/timebase discipline, and explicit hard authorization boundaries. It should stop treating ordinary development artifacts as release candidates that require repeated formal certification.

---

## 2. Formal certification moratorium

During ordinary development:

`FORMAL_CERTIFICATION_DEFAULT = OFF`

Routine spec/plan/code work MUST NOT trigger a multi-lane certification/recertification wave merely because:
- wording is imperfect;
- a historical cross-reference is stale;
- a non-executable record-honesty issue exists;
- documentation can be made cleaner;
- a reviewer finds a non-load-bearing inconsistency.

Formal certification/hardening resumes only when one of these hard triggers occurs:

1. first protected/archive-media execution;
2. first provider/cloud/network-enabled execution;
3. first destructive/irreversible source mutation path;
4. first real-media edit/export result that will be operationally relied upon;
5. Gate promotion or production-ready claim;
6. owner-requested canonical release/hardening checkpoint;
7. three root-cause-confirmed failed fixes in the same load-bearing subsystem;
8. an end-to-end test cannot be made truthful without contradicting a higher-authority invariant.

This protocol does not weaken those hard boundaries.

---

## 3. Day-to-day quality loop

Ordinary development uses:

1. a concrete failing test or reproducible failure when behavior changes;
2. minimal implementation;
3. targeted regression;
4. milestone-level synthetic/dev-local end-to-end smoke;
5. one task-scoped code review for load-bearing implementation work;
6. one broad whole-milestone review before integration/release.

A finding blocks forward progress only when classified as:

- `BLOCKING_FUNCTIONAL` — executable correctness or dependency failure;
- `BLOCKING_HARD_BOUNDARY` — safety/authorization/source-integrity/irreversible-action issue.

The following normally do **not** stop development:

- `DEFERRED_HARDENING` — real but not required for current functional completion;
- `NIT` — documentation/style/metadata hygiene.

Record deferred findings; do not repeatedly recertify them.

---

## 4. Documentation budget

Per Goal, default durable outputs are limited to:

- one immutable task packet;
- code/tests/artifacts required by the Goal;
- Git commits;
- one compact progress/decision ledger;
- deferred-hardening entries when needed.

Do not create by default:

- one long memo per reviewer;
- repeated certification closeouts;
- recertification closeouts;
- state-reconciliation documents after every small task;
- duplicate prose containing rules already governed by `AGENTS.md` or repository protocols.

Additional documentation needs a concrete reason.

Historical audit/design records remain preserved; this protocol does not rewrite them.

---

## 5. Integrated product milestones

Development should optimize for one usable vertical slice:

```
local dev/synthetic source
  -> inventory/source identity
  -> local semantic retrieval
  -> ranked useful-moment candidates
  -> source-native temporal refinement
  -> measured PTS/timebase evidence
  -> human/editorial selection
  -> versioned edit plan
  -> local render
  -> technical/editorial QC
```

Gate promotion is not required for reversible development-only integration.

Existing Gate-1, Gate-2, Gate-3 and persistent-index code may be reused provisionally when interfaces and evidence are honest. Such reuse does not imply:
- representation winner;
- Gate PASS;
- production readiness;
- protected-media validation;
- scale readiness.

---

## 6. Progress metrics

Track three separate dimensions:

### Functional component readiness
Required capabilities that exist somewhere in verified code.

### Integrated user-workflow readiness
Required capabilities connected into one runnable development workflow.

### Release/hardening readiness
Real workload, production, promotion, protected-media and release assurance.

Owner-facing progress should prioritize **integrated user-workflow readiness**.

Documentation volume is not a progress metric.

---

## 7. GitHub task packets: shared Codex/DeepSeek transport

Codex and DeepSeek use the same durable task-packet model.

A Goal launcher should point to one immutable packet rather than repeat repository boilerplate.

Task packet minimum:

- packet ID;
- executor;
- exact base SHA;
- governing spec/plan/decision identities;
- objective and non-objectives;
- `READ_FIRST`;
- `READ_ON_DEMAND`;
- task-specific Superpowers routing;
- task-specific allowed writes;
- task-specific hard stops;
- acceptance conditions;
- terminal verdicts;
- compact return envelope.

Generic rules are referenced, not duplicated:
- `AGENTS.md`;
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`;
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.

Packets should be concise enough that the executor reads detail on demand instead of ingesting the whole project history.

---

## 8. Codex operating mode

For Codex project Goals:

### Main agent
- model/reasoning: **GPT-5.6 Luna / Medium**;
- role: orchestrator, dispatcher, adjudicator, integrator, verifier;
- avoid substantive implementation/analysis in the main context when it can be delegated.

### Children
- model/reasoning: **GPT-5.6 Luna / Medium**;
- use clean/isolated context;
- receive only task-relevant packet/source/spec slices;
- persist detailed output to files/commits;
- return compact handoffs.

The main context should remain as clean as practical.

Use existing Superpowers plugin skills directly. Do not create a project-specific Superpowers skill merely to store repository rules.

Task-triggered routing examples:

Planning/debugging:
- brainstorming when architecture/process behavior changes;
- systematic-debugging for failures;
- writing-plans where an approved design actually needs a detailed implementation plan;
- dispatching-parallel-agents for genuinely independent analysis;
- verification-before-completion for success claims.

Implementation:
- subagent-driven-development;
- test-driven-development;
- systematic-debugging on unexpected failures;
- requesting-code-review;
- receiving-code-review;
- verification-before-completion.

---

## 9. DeepSeek operating mode

DeepSeek uses the **same task packets** and same GitHub indirection.

Do not paste unchanged boilerplate into every DeepSeek prompt.

Executor/model policy remains the DeepSeek policy in `AGENTS.md` unless the owner explicitly overrides it.

The task packet should remain executor-neutral wherever possible; only the launcher and executor-specific model/runtime metadata differ.

---

## 10. Main/root workspace principle

The project should converge toward **one active execution root** rather than requiring the owner to remember which Gate-specific local folder is current.

However, existing Gate worktrees/branches MUST NOT be deleted or retired until:

- their local dirty state is known;
- unique commits are identified;
- remote durability is confirmed;
- needed implementation assets have an explicit integration/reuse path.

A dedicated workspace-consolidation audit decides:
- which local checkout becomes the sole active root;
- which Gate worktrees remain read-only references temporarily;
- which can later become archive/removal candidates.

No destructive cleanup is authorized by this protocol.

---

## 11. Relationship to current AGENTS.md review defaults

For this owner-approved project phase, this protocol supersedes ordinary process defaults that would automatically require routine certification/recertification of intermediate development artifacts.

In particular, `AGENTS.md` rules about parallel review/certification remain useful **tools**, but certification waves are not the default day-to-day terminal gate while this protocol is active.

All of these remain in force:
- model policy;
- source/media invariants;
- exact time-domain discipline;
- authorization boundaries;
- worktree/branch isolation;
- non-destructive Git;
- sync verification;
- TDD/debugging/verification requirements where applicable.

---

## 12. Reconsideration triggers

Reconsider throughput-first mode if:

- source corruption or provenance loss repeats;
- three root-cause-confirmed fixes fail in the same load-bearing subsystem;
- branch integration proves governing interfaces truly incompatible;
- a hard trigger in §2 is reached;
- ordinary tests cannot protect a required invariant;
- the owner explicitly asks to return to high-assurance certification.

Do not reconsider merely because of prose/documentation hygiene.

---

## 13. Immediate transition

The next work should:

1. audit the owner's five local project folders/worktrees non-destructively;
2. select one future active execution root;
3. preserve/archive Gate-specific worktrees only after remote/unique-work verification;
4. plan the remaining project around integrated product milestones rather than Gate-by-Gate certification;
5. execute through short Codex/DeepSeek launchers pointing to GitHub task packets.

## 14. Subagent memory, reporting, and lifecycle

The owner-approved default is:

> subagents think in files, report in pointers, code in commits, and leave the active schedule when terminal.

### 14.1 Main-context budget

The main orchestrator should normally retain only:

- the Goal/task packet;
- current milestone/global constraints;
- compact child handoff envelopes;
- the minimum evidence needed for adjudication.

Do not stream full child analyses, full diffs, full logs, or full source files into the main context unless specifically needed to resolve a blocker.

### 14.2 Three-layer child memory

**Scratch evidence**
- detailed analysis/logs/intermediate notes;
- local file-backed storage is preferred;
- does not need a remote commit by default.

**Candidate implementation evidence**
- real code/tests belong in the child's isolated branch/worktree and commit history;
- main receives commit/report pointers, not the entire diff in chat.

**Durable project record**
- only milestone decisions, blockers, accepted changes and deferred-hardening items are promoted by the main integrator into remote Git history.

This avoids replacing certification churn with memo/commit churn.

### 14.3 Compact child handoff

A terminal child handoff should normally contain only:

```
STATUS=
TASK=
HEAD=
REPORT=
CHANGED_PATHS=
TESTS=
BLOCKERS=
DEFERRED=
```

The main reads detailed child files on demand.

### 14.4 Child lifecycle

When a child reaches terminal status:

1. verify its compact handoff and required commit/test evidence;
2. remove it from the active scheduling set immediately;
3. if the current Codex multi-agent runtime exposes `close_agent`, close it;
4. if `close_agent` is unavailable, mark it `TERMINAL_INACTIVE` and never reuse it;
5. allow the runtime to auto-evict inactive children when supported.

Historical UI visibility does not mean a child is active or consuming an execution slot.

### 14.5 Token rule

Writing a long child memo still costs child-generation tokens. The purpose of file-backed reporting is therefore **not** to make long reasoning free.

Its purpose is to prevent detailed child output from permanently contaminating/rebilling the main orchestrator context.

Prefer concise reports and targeted evidence even in files.

## 15. Milestone Goals and rolling-frontier execution

External user Goals are **milestone-sized**, not task-sized.

A task, implementation unit, review, fixture, adapter, or bugfix inside a plan is an internal scheduling unit. Completing one internal unit is not a reason to return to the owner.

The main orchestrator should continue autonomously until the milestone's terminal condition is reached or a genuine hard-stop condition applies.

### 15.1 Rolling frontier

The main maintains a dependency graph and continuously schedules every useful ready node.

When a child completes:
1. verify its compact handoff;
2. integrate or adjudicate the result;
3. mark newly unblocked nodes ready;
4. dispatch new useful children immediately;
5. retire the completed child from the active set.

Do not wait for an entire wave when one completed dependency can unlock useful work.

### 15.2 Concurrency

Use as much dependency-safe concurrency as the task genuinely supports.

Typical target:
- 6–16 useful concurrent lanes for a broad integration milestone;
- more only when there are truly independent ownership boundaries.

The harness may support dozens of children, but unused capacity is not a reason to manufacture duplicate work or overlapping implementers.

Parallel lanes should have exclusive file/contract ownership whenever possible. Shared-contract changes are integrated by the main in a controlled sequence.

### 15.3 Owner interruption policy

Do not return to the owner after ordinary:
- task completion;
- child completion;
- review completion;
- non-load-bearing deferred finding;
- routine bugfix.

Return only when:
- the milestone terminal condition is reached;
- an explicit hard authorization boundary is reached;
- destructive/irreversible action is required;
- three root-cause-confirmed fixes expose an architectural blocker;
- no dependency-safe path forward remains.

### 15.4 Milestone duration

No fixed wall-clock duration is promised. The scheduling objective is to maximize useful work per owner interaction, not to artificially consume time.

A good Goal may run many internal tasks, child lifecycles, reviews, test/fix loops and integration steps before it returns.
