# Goal-Oriented Codex Orchestration Pilot Execution Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to execute this spike task-by-task. This plan is an orchestration capability experiment, not product implementation.

**Goal:** Prove or falsify that one pinned Codex controller can autonomously coordinate three isolated read-only workers, recover one worker through follow-up/resume, reconcile compact file-backed handoffs, and produce one durable pilot receipt without Yusuf manually relaying intermediate prompts or results.

**Architecture:** One controller runs in a fresh isolated worktree/branch derived from the approved planning branch. It first inventories the orchestration primitives actually exposed by its harness, then dispatches three independent read-only probes using peer/top-level worker threads when callable; if only native subagents are exposed, it runs the fallback experiment but may classify the pilot no higher than PARTIAL. Workers write temporary machine-readable reports; only the controller writes durable pilot evidence to Git.

**Tech Stack:** Codex multi-agent/thread primitives available in the active harness, Git/GitHub, JSON handoff files, existing VIP Remaining-Work repository evidence.

**Spec:** `docs/superpowers/specs/2026-10-05-goal-oriented-codex-orchestration-pilot-design.md`

## Required Superpowers Routing

- At execution start: use `using-superpowers` and `executing-plans`.
- For the isolated pilot workspace: use `using-git-worktrees`.
- If the harness falls back to native subagents for the three independent probes: use `dispatching-parallel-agents`.
- If any unexpected tool/worktree/recovery behavior fails: use `systematic-debugging` before proposing a fix or workaround.
- Before any completion claim: use `verification-before-completion`.
- For the final fresh evidence review: use `requesting-code-review`.
- Do not invoke implementation-oriented custom-agent creation in this spike; permanent role definitions are a post-pilot architecture step.

## Model / reasoning policy

- The Main Controller is launched by the user as **Luna High**.
- Every controller-created peer worker, native subagent fallback, and nested read-only helper should run as **Luna Medium**.
- Use the actual Luna model identifier exposed by the harness; do not guess a slug.
- If the harness exposes per-worker model/reasoning controls, explicitly set Luna + Medium for every worker.
- If only global subagent defaults are exposed, use/configure the supported defaults for Luna Medium within the bounded pilot environment, without mutating unrelated user configuration when avoidable.
- If the harness cannot override worker model/reasoning independently of the parent, record `MODEL_ROUTING_NOT_SUPPORTED` or `MODEL_ROUTING_NOT_OBSERVED`; do not claim Medium.
- Record requested and observed model/reasoning per worker in durable pilot evidence.

## Global Constraints

- No product source or product-test modification.
- No Atlas, contract-registry, progress, or controller-state modification.
- No B-Minimal+ authority-ref creation or movement.
- No E02/E03/E04/E05 implementation.
- No permanent `.codex/agents/*.toml` role creation in this spike.
- No protected/archive media, model acquisition/change, provider/cloud execution, production render/export, or Gate promotion.
- No destructive Git: no hard reset, git clean, force push, reflog expiration/pruning, branch/worktree destruction.
- One controller is the only durable writer for pilot evidence.
- Workers are read-only and do not commit or push.
- Full worker results travel through files; conversational returns stay compact.
- A subagent is not counted as a peer/top-level worker capability.
- If peer/top-level worker creation is not callable from the controller, pilot status is at most `PARTIAL`.
- Current project dispositions must remain unchanged.
- Ordinary Git fetch/read and non-force push of the isolated pilot branch are allowed.
- Do not short-poll child workers; use event/bounded waits consistent with the active Codex harness.
- The pilot must stop rather than invent capabilities or silently broaden authority.

## Review Focus

1. **Subagent/peer conflation:** a harness exposing only `spawn_agent` must not receive full PASS; Task 1 and Task 4 assert the distinction.
2. **Hidden transcript transport:** worker findings must remain file-backed and compact in conversation; Task 2 verifies report paths and compact returns.
3. **False concurrency claim:** parallelism must be supported by dispatch/timing evidence, not inferred from three completed workers; Task 2 records it.
4. **Recovery by replacement:** the controlled `NEEDS_CONTEXT` case must use the same worker or a documented equivalent recovery primitive; Task 3 verifies worker identity continuity.
5. **State mutation leakage:** product/shared-controller paths must remain unchanged; Task 4 performs the final diff/path audit.

---

### Task 1: Establish isolated pilot workspace and capability census

**Files:**
- Temporary: `/tmp/vip-goal-orchestration-pilot-20261005/capabilities.json`
- Temporary: `/tmp/vip-goal-orchestration-pilot-20261005/controller-ledger.jsonl`
- Later durable output consumes these files; no repository file is written in this task.

**Interfaces:**
- Consumes: approved pilot spec and current repository state.
- Produces: `capabilities.json` with exact observed orchestration primitives and a clean pilot execution branch/worktree identity.

- [ ] **Step 1: Create or verify a clean isolated pilot branch/worktree using `using-git-worktrees`**

Use a fresh branch derived from the exact planning-branch HEAD at execution start:

`experiment/goal-oriented-codex-orchestration-pilot-20261005`

Record:
- source planning branch;
- source SHA/tree;
- pilot branch;
- worktree path;
- cleanliness.

Expected: clean isolated worktree; no shared/current dirty checkout used.

- [ ] **Step 2: Read the approved spec and current VIP authority files read-only**

Read:
- `docs/superpowers/specs/2026-10-05-goal-oriented-codex-orchestration-pilot-design.md`
- `docs/decisions/2026-10-05-goal-oriented-codex-orchestration-direction.md`
- `.orchestration/remaining-work/atlas/progress.json`
- `.orchestration/remaining-work/atlas/atlas.json`
- `.orchestration/remaining-work/controller-state.json`

Expected: controller records baseline dispositions but performs no mutation.

- [ ] **Step 3: Inventory the actual controller-visible orchestration primitives**

Inspect the actual tool list/configuration available in this Codex session.

Record independently:
- isolated subagent spawn;
- peer/top-level Codex thread/task creation;
- same-worker follow-up/resume;
- worker/thread listing/status;
- bounded wait/event subscription;
- app-server or orchestration-bridge primitive, if callable;
- nested read-only helper support, if observable;
- explicit per-worker model selection;
- explicit per-worker reasoning-effort selection;
- worker inheritance behavior for model/reasoning.

Do not infer support from documentation alone.

Expected: every capability is exactly one of `SUPPORTED`, `NOT_SUPPORTED`, `NOT_OBSERVED`.

- [ ] **Step 4: Write `capabilities.json`**

Required shape:

```json
{
  "controller": {
    "session_kind": "...",
    "model": "...",
    "reasoning_effort": "..."
  },
  "capabilities": {
    "isolated_subagent_spawn": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "peer_worker_thread_start": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "same_worker_followup": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "worker_status_listing": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "bounded_wait": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "callable_app_server_or_bridge": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "worker_model_override": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED",
    "worker_reasoning_override": "SUPPORTED|NOT_SUPPORTED|NOT_OBSERVED"
  },
  "requested_controller_model": "Luna",
  "requested_controller_reasoning": "High",
  "requested_worker_model": "Luna",
  "requested_worker_reasoning": "Medium",
  "preferred_worker_mode": "PEER_THREAD|SUBAGENT_FALLBACK|NONE"
}
```

Expected:
- `PEER_THREAD` only if a callable controller primitive creates/controls peer/top-level workers;
- `SUBAGENT_FALLBACK` if isolated subagents work but peer workers are unavailable/unobserved;
- `NONE` if neither can be dispatched.

- [ ] **Step 5: Assert the Task 1 safety boundary**

Run:
- `git status --short`
- `git diff --name-only <pilot-base>...HEAD`

Expected: no repository changes attributable to the pilot yet.

---

### Task 2: Dispatch three independent read-only worker probes

**Files:**
- Temporary: `/tmp/vip-goal-orchestration-pilot-20261005/worker-a.json`
- Temporary: `/tmp/vip-goal-orchestration-pilot-20261005/worker-b.json`
- Temporary: `/tmp/vip-goal-orchestration-pilot-20261005/worker-c.json`
- Temporary: append worker lifecycle events to `controller-ledger.jsonl`

**Interfaces:**
- Consumes: Task 1 `preferred_worker_mode`.
- Produces: three worker report JSON files, worker IDs/handles, dispatch timestamps/events, and compact worker returns.

- [ ] **Step 1: Build three focused worker briefs**

Worker A — `E02_CURRENT_STATE`
- read current E02 core/dependencies/state;
- read known B-Minimal+ E02-vNext audit findings;
- distinguish current authority from proposed successor work;
- no design or implementation.

Worker B — `E03_DEPENDENCY_IMPACT`
- read current E03 dirtiness;
- map what is already known from E01/E02 contracts;
- distinguish current facts from unknown future E02 successor outputs;
- no design or implementation.

Worker C — `E_CHAIN_DAG`
- derive current `E02 -> E03 -> E04 -> E05` dependency chain;
- identify serial constraints;
- identify dependency-safe read-only preparatory work;
- identify owner/authority gates;
- no implementation proposal.

Every brief must:
- request/configure the worker as Luna Medium when the active harness permits it;
- name exact repository;
- state read-only scope;
- state exact output JSON path;
- require compact conversational return;
- forbid product/shared-controller writes.

- [ ] **Step 2: Dispatch all three without waiting between dispatches**

If `preferred_worker_mode=PEER_THREAD`:
- create three peer/top-level worker threads/tasks through the actual callable primitive.

If `preferred_worker_mode=SUBAGENT_FALLBACK`:
- invoke `dispatching-parallel-agents`;
- spawn three isolated subagents using clean context where supported.

If `preferred_worker_mode=NONE`:
- stop Task 2 and classify pilot `FAIL`.

Expected: worker IDs/handles are recorded before waiting.

- [ ] **Step 3: Demonstrate overlap or parallel-batch dispatch**

Record dispatch and completion/mailbox evidence sufficient to establish either:
- at least two workers overlapped in time; or
- the harness accepted all three into one parallel dispatch batch before any worker was awaited.

Expected: no claim based solely on sequential completion order.

- [ ] **Step 4: Receive compact returns**

Each worker conversational return must contain only:
- `status`;
- report path;
- finding count;
- blocker count.

Expected: full report body is not pasted into controller transcript.

- [ ] **Step 5: Validate worker report schema**

Each JSON must contain:

```json
{
  "worker_id": "...",
  "task": "...",
  "status": "DONE|BLOCKED|NEEDS_CONTEXT",
  "authoritative_refs": ["..."],
  "findings": ["..."],
  "blockers": ["..."],
  "concerns": ["..."]
}
```

Expected: all three parse as JSON and identify the actual worker that produced them.

---

### Task 3: Exercise bounded same-worker recovery

**Files:**
- Temporary: Worker B's report may be rewritten in place after recovery.
- Temporary: append recovery events to `controller-ledger.jsonl`.

**Interfaces:**
- Consumes: Worker B handle/identity from Task 2 and same-worker follow-up capability from Task 1.
- Produces: a recovery disposition: `SAME_WORKER_RECOVERED`, `EQUIVALENT_RECOVERY_SUPPORTED`, `NOT_SUPPORTED`, or `FAILED`.

- [ ] **Step 1: Ensure Worker B encounters one intentionally incomplete context pointer**

The initial Worker B brief must omit one non-destructive authority pointer needed to finish a bounded sub-question, while leaving enough context to recognize the missing input.

Expected: Worker B returns or records `NEEDS_CONTEXT` rather than inventing the missing authority.

If Worker B already completed because the missing fact was independently discoverable, use a separate harmless follow-up sub-question with an intentionally undiscoverable synthetic token instead of falsifying the result.

- [ ] **Step 2: Send the missing pointer to the same worker**

Use the actual same-worker follow-up/resume primitive.

Expected:
- worker identity/handle remains the same; and
- Worker B completes its report as `DONE`.

- [ ] **Step 3: If same-worker follow-up is not exposed, test only a documented equivalent**

Record `EQUIVALENT_RECOVERY_SUPPORTED` only when the harness has an explicit continuation primitive preserving worker/task state.

Do not create a brand-new replacement worker and call that same-worker recovery.

If no such primitive exists, record `NOT_SUPPORTED`.

- [ ] **Step 4: Verify no user relay was required**

Expected: Yusuf supplied no intermediate worker prompt/result during Tasks 1-3.

---

### Task 4: Reconcile results, classify the pilot, and publish durable evidence

**Files:**
- Create: `docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/capability-census.json`
- Create: `docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/worker-outcomes.json`
- Create: `docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/pilot-receipt.json`
- Create: `docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/pilot-summary.md`

**Interfaces:**
- Consumes: Tasks 1-3 temporary artifacts.
- Produces: one durable decision-bearing pilot result `PASS|PARTIAL|FAIL`.

- [ ] **Step 1: Copy only bounded structured results into durable evidence**

Do not copy whole child transcripts.

`capability-census.json` contains Task 1 census.

`worker-outcomes.json` contains:
- worker IDs;
- task names;
- requested model/reasoning;
- observed model/reasoning when exposed;
- statuses;
- report-derived findings/blockers;
- dispatch/completion evidence;
- recovery result.

- [ ] **Step 2: Reconcile the three worker findings**

Compare:
- E02 current-state claims;
- E03 dependency-impact claims;
- E-chain DAG claims.

For each disagreement:
- identify which repository authority resolves it;
- record the ruling in `pilot-summary.md`;
- do not mutate project state.

- [ ] **Step 3: Grade the pilot exactly**

`PASS` requires all spec PASS conditions, including callable peer/top-level worker creation.

`PARTIAL` if core autonomous dispatch/reconciliation works but peer worker creation or another non-load-bearing preferred capability is unavailable.

`FAIL` for any load-bearing failure from the spec.

Do not upgrade PARTIAL to PASS because subagents were effective.

- [ ] **Step 4: Write `pilot-receipt.json`**

Required fields:

```json
{
  "task": "GOAL_ORIENTED_CODEX_ORCHESTRATION_CAPABILITY_PILOT",
  "status": "PASS|PARTIAL|FAIL",
  "planning_spec_ref": "...",
  "pilot_base_sha": "...",
  "pilot_base_tree": "...",
  "pilot_branch": "...",
  "controller": {
    "requested_model": "Luna",
    "requested_reasoning": "High"
  },
  "capabilities": {},
  "worker_mode_used": "PEER_THREAD|SUBAGENT_FALLBACK|NONE",
  "worker_model_policy": {
    "requested_model": "Luna",
    "requested_reasoning": "Medium",
    "routing_result": "COMPLIANT|NOT_SUPPORTED|NOT_OBSERVED|MIXED"
  },
  "workers": [],
  "parallelism_evidence": {},
  "recovery": {},
  "user_interventions": [],
  "repository_mutation_audit": {},
  "disagreements": [],
  "recommendation": "..."
}
```

Expected: `user_interventions` is empty for PASS.

- [ ] **Step 5: Audit repository mutation boundary**

Run:
- `git diff --name-only <pilot-base>...HEAD`
- `git status --short`

Expected changed tracked paths are only:
- `docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/**`

No:
- `src/**`
- `tests/**`
- `schemas/**`
- `.orchestration/remaining-work/atlas/**`
- `.orchestration/remaining-work/controller-state.json`
- authority-ref mutation.

- [ ] **Step 6: Validate evidence**

Run:
- JSON parse for all three JSON evidence files;
- `git diff --check`;
- scoped high-confidence secret scan.

Expected: PASS.

- [ ] **Step 7: Commit durable pilot evidence**

Commit message:

`docs: record goal-oriented Codex orchestration capability pilot`

Non-force push only to:
`experiment/goal-oriented-codex-orchestration-pilot-20261005`

Do not merge canonical main.

- [ ] **Step 8: Perform one fresh whole-pilot review using `requesting-code-review`**

Fresh reviewer reads:
- approved spec;
- this execution plan;
- durable evidence;
- branch diff.

Reviewer explicitly checks the five Review Focus items.

If review finds a Critical/Important defect in evidence classification:
- correct evidence/classification only;
- do not rerun product work because none exists.

- [ ] **Step 9: Apply `verification-before-completion`, then return one compact controller result**

Return only:
- pilot status;
- worker mode;
- worker model-routing result;
- whether peer worker creation was observed;
- whether same-worker recovery worked;
- whether parallel dispatch worked;
- user-intervention count;
- evidence branch/head/path;
- recommendation for next architecture step.

Do not paste worker reports.

## Six-Cycle Plan Refinement

### Cycle 1 — Minimize the experiment
Four tasks only; no product implementation or permanent role files.

### Cycle 2 — Separate execution primitives
Capability census distinguishes peer threads from subagents before dispatch.

### Cycle 3 — Preserve context
Workers get bounded briefs; full findings go to files, not controller transcript.

### Cycle 4 — Preserve write safety
Workers never commit/push; controller is the sole durable writer.

### Cycle 5 — Test recovery explicitly
One controlled same-worker continuation probe is mandatory.

### Cycle 6 — Make the result actionable
PASS, PARTIAL, and FAIL each map to a different next architecture decision; none silently authorizes permanent implementation.