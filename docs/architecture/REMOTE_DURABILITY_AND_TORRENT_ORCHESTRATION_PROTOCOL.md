# Remote Durability and Torrent-Style Orchestration Protocol

**Status:** OWNER_APPROVED — repository-wide execution policy  
**Approved:** 2026-09-21  
**Scope:** Codex and DeepSeek repository Goals.  
**Purpose:** maximize useful milestone progress per owner interaction while keeping all safe, relevant work remotely observable.

This protocol complements `MAIN_AGENT_SYNC_PROTOCOL.md` and `SUBAGENT_LANE_PROTOCOL.md`.
When they conflict on ordinary development orchestration, this owner-approved
protocol controls. It does not authorize protected/archive media, provider/cloud
activity, model downloads, destructive Git, production export, Gate promotion,
or silent canonical-main integration.

---

## 1. Goal = milestone, not task

A user-facing Goal should normally represent a meaningful product milestone.

Internal units such as adapters, fixtures, tests, reviews, debugging tasks,
dependency extraction, provenance checks, and integration work are scheduler
nodes inside that Goal.

The main orchestrator must not return merely because:
- one internal task completed;
- one child finished;
- one review finished;
- one integration batch landed;
- one ordinary bug was found.

Continue until the milestone terminal condition or a genuine hard stop.

---

## 2. Two-way remote durability at Goal boundaries

Every repo-working Goal performs synchronization at both boundaries.

### Start boundary

Before substantive work or child dispatch:

1. inspect the primary root, branch/worktree topology, dirty state, local HEADs,
   and relevant execution branch;
2. run `git fetch --prune origin`;
3. compare canonical `main` with `origin/main`;
4. compare the active execution branch with its remote counterpart;
5. reconcile only through non-destructive fast-forward/push-safe operations.

If the active local execution branch is ahead-only with known authorized commits,
run required secret/task checks and push it **before new substantive work** so
previous local progress becomes remotely inspectable.

If the remote execution branch is ahead-only and the local tree can safely
fast-forward, fast-forward it.

If local and remote diverged, do not reset, rebase, force-push, auto-stash, or
silently merge. Preserve both tips. A safe recovery/preservation branch may be
created and pushed when necessary to make local-only commits remotely durable,
but the divergence must then be explicitly reconciled.

### Dirty/uncommitted state

Do not blindly upload everything.

- Authorized source, test, fixture, plan, and ledger changes belonging to the
  active Goal should be classified, committed, and pushed when safe.
- Generated media, build outputs, caches, virtual environments, large temporary
  artifacts, and unrelated scratch are not promoted merely for remote symmetry.
- Credentials, secrets, API keys, private tokens, or sensitive artifacts are
  never pushed.
- Unknown dirty state is preserved until attributed.

The objective is remote durability of meaningful project work, not indiscriminate
backup of every filesystem byte.

---

## 3. During-Goal remote checkpoints

Remote durability is continuous, not only terminal.

After each coherent integration batch, the main orchestrator should:

1. integrate accepted child commits into the active execution branch;
2. run the batch-appropriate focused checks;
3. fetch origin again;
4. push the execution branch by normal fast-forward-safe push;
5. verify the remote branch now contains that checkpoint.

A Goal that later blocks should still leave every safe integrated batch remotely
durable.

**BLOCKED is not a reason to leave valuable implementation only on the local
machine.**

Do not push every child scratch branch by default. Child commits become remotely
visible through the integrated execution branch, keeping GitHub useful without
creating dozens of disposable remote branches.

---

## 4. End boundary

Before the main orchestrator begins its final user response:

1. retire or mark terminal every completed child;
2. integrate every accepted safe result;
3. persist the compact milestone/blocker ledger required by the Goal;
4. run task-specific verification plus secret checks;
5. fetch origin;
6. push the active execution branch;
7. fetch again and verify:
   `local_execution_HEAD == origin/execution_branch_HEAD`;
8. separately verify canonical `main` against `origin/main` and report whether
   it remained unchanged.

A successful Goal must not return with safe authorized implementation stranded
only locally.

A blocked Goal should also perform the same safe execution-branch push before
returning. If push itself is impossible or unsafe, report
`SYNC_BLOCKED_<reason>` and preserve all local work.

Canonical `main` is **not automatically merged** merely because the execution
branch is synchronized. Main integration remains a separately authorized
release/integration decision.

---

## 5. Torrent-style decomposition

The main orchestrator treats a milestone as a dependency DAG.

At the start of a substantial Goal:

1. decompose the milestone into many narrowly owned candidate shards;
2. identify dependency edges and shared-contract boundaries;
3. activate every genuinely ready, non-overlapping shard;
4. continuously refill the frontier as children finish.

For a broad milestone, first seek roughly **20–40 candidate shards** where the
work naturally supports that decomposition.

Active concurrency should be the highest safe level supported by the runtime,
machine, repository ownership boundaries, and dependency graph.

Typical broad-milestone target:
- 12–24 active useful children when available;
- 24–40 when the work truly contains that many independent ownership surfaces
  and the runtime can sustain them safely;
- fewer when dependencies, shared files, CPU/disk pressure, or test resources
  make more concurrency counterproductive.

Do not manufacture duplicate agents, duplicate reviews, or overlapping writers
merely to reach a number.

---

## 6. Main-agent role

The main agent is primarily:

- scheduler;
- dispatcher;
- dependency/frontier manager;
- adjudicator;
- commit integrator;
- remote checkpoint owner;
- verifier.

Substantive coding, focused analysis, fixture creation, regression investigation,
adversarial checking, documentation extraction, and review should be delegated
whenever a clean ownership boundary exists.

If integration itself is complex, a dedicated **integration-validation child**
may assemble/test the proposed merge set in an isolated worktree and return a
commit/range plus evidence. The main agent remains the sole authority that
accepts and integrates that result into the active execution branch.

The main should not spend long stretches doing work that a child could own while
ready frontier slots sit unused.

---

## 7. Child ownership and memory

Every child receives:

- a narrow scope;
- exact base SHA;
- explicit model/reasoning;
- exclusive writable paths or a read-only question;
- compact report contract;
- no nested delegation unless separately authorized.

For Codex, main and children use GPT-5.6 Luna / Medium unless explicitly
overridden by the owner.

Children use clean context where supported.

Detailed child work remains file-backed. Code/tests live in commits. The parent
receives compact pointers rather than full reports/diffs/logs.

A terminal child:
- is verified;
- leaves the active frontier immediately;
- is closed if the runtime exposes `close_agent`;
- otherwise is marked `TERMINAL_INACTIVE` and never reused.

---

## 8. Rolling frontier

There are no artificial serial waves.

Whenever a child finishes:

1. verify its result;
2. integrate/adjudicate if ready;
3. update dependency state;
4. dispatch newly unblocked work immediately;
5. fill any remaining safe capacity with other ready shards.

Do not wait for all siblings in a wave if one completed dependency already
unlocks useful work.

When genuinely idle, use long event waits rather than short polling.

---

## 9. Review and remediation

Parallelism is for useful independent work, not endless review churn.

Ordinary development uses:
- TDD for behavior changes;
- systematic debugging for unexpected failures;
- focused code review;
- targeted adversarial/regression lanes;
- one broad milestone review.

Blocking classes:
- `BLOCKING_FUNCTIONAL`
- `BLOCKING_HARD_BOUNDARY`

Non-blocking classes:
- `DEFERRED_HARDENING`
- `NIT`

Non-blocking findings do not stop frontier progress.

Three root-cause-confirmed failed fixes in the same load-bearing area trigger
architecture reconsideration instead of a fourth guess.

---

## 10. Owner interruption policy

Return to the owner only when:

- the milestone terminal condition is reached;
- a protected/archive-media, provider/cloud, model-download, production-export,
  Gate-promotion, or other explicit authorization boundary is reached;
- an irreversible/destructive action is required;
- three failed root-cause-confirmed fixes reveal an architectural blocker;
- no dependency-safe path remains;
- remote durability itself is blocked and safe work cannot be pushed.

Do not ask the owner to continue after routine internal tasks.

## 10A. Bounded Autonomous Failure-Remediation Loop

An intermediate failure inside a milestone Goal is not, by itself, a
user-return boundary. Before any mutation, preserve the failure evidence and
route unexpected failures through the Superpowers systematic-debugging
workflow. Do not apply a fix before root-cause investigation. Any
behavior-changing fix uses test-driven development with a demonstrated RED
regression followed by focused GREEN verification.

Use independent child investigation and review where useful, while keeping
detailed reasoning, commands, evidence, and candidate decisions file-backed.
After a fix is independently verified, rerun the milestone inside the existing
authority; a new failure re-enters this loop. Return to the owner only at an
existing hard boundary or when bounded evidence-driven remediation is
exhausted.

Three root-cause-confirmed failed remediation generations in the same
load-bearing area trigger architecture reconsideration rather than a fourth
guess. Reconsideration may continue internally only when the solution remains
within the approved design and authority; otherwise return
`GOAL_NEEDS_ARCHITECTURE_REVIEW`.

A Goal may carry an explicit **STANDING REMEDIATION AUTHORIZATION** envelope.
Derived attempt-specific configuration and authorization artifacts inside that
envelope do not require repeated owner interaction, but each must be
independently digest-bound, durable, and attributable. The standing envelope
may never silently widen source, editorial authority, temporal authority,
provider/network/model scope, production/export scope, destructive authority,
or Gate promotion.

Six-Cycle review is not required for every individual fix attempt. Use a
compact Six-Cycle convergence check when repeated failures cause architecture
reconsideration or before a terminal repeated-failure BLOCKED verdict.

---

## 11. Executor neutrality

Codex and DeepSeek consume the same GitHub-backed task packets and repository
authority.

Executor-specific launchers may differ, but both follow:

```
start sync
-> dependency DAG
-> high safe parallelism
-> child commits + compact handoffs
-> rolling integration
-> remote checkpoint pushes
-> final verification
-> final remote sync
-> compact terminal envelope
```

This keeps executor switching from changing the project's working model.
