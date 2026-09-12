# Controller Lifecycle and GitHub Mailbox Protocol

**Status:** planning-only process design.  
**Branch:** `planning/superpowers-orchestration-v2`

Purpose: define how concurrent top-level Codex controllers persist work, communicate status, and terminate without sharing writable coordination files.

---

## 1. Controller identity

Every controller receives:

```text
portfolio_run_id
controller_id
scope/gate
controller_issue_number
controller_branch
controller_worktree
frozen_base_sha
assigned_packet_ids
resource_leases
max_child_budget
```

Controller ID is immutable for the run.

Recommended branches:

```text
controller/gate0/<run_id>
controller/gate1-prep/<run_id>
controller/gate2-prep/<run_id>
controller/gate3-prep/<run_id>
controller/shared-contracts/<run_id>
```

---

## 2. Controller lifecycle

```text
PLANNED
  → PREFLIGHT
  → ACTIVE
  → MILESTONE_READY | BLOCKED | NEEDS_WORK
  → HANDED_OFF
  → PORTFOLIO_ACCEPTED | PORTFOLIO_REJECTED | PORTFOLIO_PARKED
  → CLOSED
```

A controller may publish multiple sequential milestones, but each milestone has its own immutable candidate SHA and receipt.

After a milestone handoff, the controller may continue only on packets that do not require Portfolio disposition of that milestone. Otherwise it waits/terminates cleanly.

---

## 3. Controller preflight

Before child spawn or substantive edits, record:

```text
repository_root
controller_worktree
controller_branch
frozen_base_sha
observed_head_sha
controller_issue
assigned_packet_ids
write_root_summary
resource_leases
effective_model
effective_reasoning
```

Block if:

- controller is on canonical `main`;
- controller worktree is the canonical worktree;
- observed starting SHA is not the assigned base;
- assigned packet authority cannot be resolved;
- controller would need write ownership outside assignment;
- resource leases collide with another active controller.

---

## 4. Controller-owned GitHub mailbox

Each controller owns one GitHub issue created before execution.

Issue body contains static contract:

- scope;
- branch/base SHA;
- packet list;
- maturity target;
- explicit authorization/outcome boundaries;
- resource allocation;
- expected terminal verdicts.

Controller may append issue comments for compact checkpoints/milestones. It must not edit another controller's issue or the Portfolio issue.

Suggested checkpoint shape:

```text
CONTROLLER_CHECKPOINT
controller_id=<id>
head_sha=<sha>
active_packets=<list>
completed_packets=<list>
blocked_packets=<list>
active_children=<n>
child_budget=<n>
integration_backlog=<n>
heavy_exec_slots_in_use=<n>/<n>
material_blocker=<none|text>
ledger=<path>
```

Do not post long logs or hidden reasoning into GitHub comments; link to durable receipts/memos.

---

## 5. Repository evidence ownership

Controller owns:

```text
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/ledger.md
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/packets/*.md
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/lanes/*.md
docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/contract-requests/*.md
```

Portfolio files are read-only to controllers:

```text
docs/portfolio-runs/<portfolio_run_id>/manifest.md
docs/portfolio-runs/<portfolio_run_id>/integration-ledger.md
docs/portfolio-runs/<portfolio_run_id>/shared-contract-registry.md
```

No controller updates a global mutable progress file.

---

## 6. Child lifecycle inside a controller

Existing repository lane rules apply, extended for rolling frontier.

Child states:

```text
PLANNED → ACTIVE → HANDOFF_READY
  → INTEGRATED | REJECTED | PARKED
  → CLOSED/COMPLETED_INACTIVE
```

Controller immediately persists/dispositions/closes completed children when possible and refills available useful slots from the ready frontier.

Every child has:

- exact base SHA;
- write mode;
- exclusive write paths;
- dependency paths;
- shared-contract bindings;
- resource lease subset;
- durable memo/report;
- compact handoff.

---

## 7. Controller rolling checkpoints

Controller ledger records state changes event-wise; it does not need to commit after every child poll.

Minimum durable checkpoint triggers:

- controller preflight complete;
- task frontier materially changes;
- packet completed/blocked;
- shared-contract change request emitted;
- controller milestone published;
- material failure/stop condition;
- controller terminal closeout.

Avoid excessive micro-commits that add Git overhead without improving recoverability.

---

## 8. Milestone publication

Before publishing a milestone:

1. all included packet receipts are durable;
2. all included child candidates have disposition;
3. all included children are closed/inactive;
4. controller focused/full required tests are freshly run;
5. scoped reviews/certification required by packets are complete;
6. `verification-before-completion` evidence exists;
7. controller branch is committed and pushed non-force;
8. candidate SHA is read back from remote branch/commit;
9. milestone receipt names exact candidate SHA.

Controller then posts a compact milestone comment in its issue.

---

## 9. Milestone comment contract

```text
CONTROLLER_MILESTONE
STATUS=READY|NEEDS_WORK|BLOCKED
CONTROLLER=<id>
BASE_FROZEN_SHA=<sha>
CONTROLLER_BRANCH=<branch>
CANDIDATE_SHA=<sha>
PACKETS=<ids>
MATURITY_REACHED=<state>
RECEIPT=<path>
TESTS=<short summary>
REVIEWS=<short summary>
SHARED_CONTRACT_BINDINGS=<summary>
BLOCKERS=<none|summary>
DETAILS_PERSISTED=YES
```

Portfolio Integrator acts only on the exact SHA.

---

## 10. Controller continuation after milestone

A controller may continue after milestone publication only when all are true:

- remaining packet does not consume a Portfolio decision on the submitted milestone;
- remaining packet does not require a shared-contract update currently under Portfolio review;
- resource lease remains valid;
- new work cannot alter the already submitted immutable SHA.

Otherwise controller terminates/parks and a fresh controller epoch begins after Portfolio disposition.

This avoids long-lived branches accumulating logically dependent unreviewed work.

---

## 11. Controller terminal verdicts

One exact terminal verdict:

```text
CONTROLLER_SCOPE_COMPLETE
CONTROLLER_SCOPE_NEEDS_WORK
CONTROLLER_BLOCKED_AUTHORIZATION
CONTROLLER_BLOCKED_OUTCOME_GATE
CONTROLLER_BLOCKED_SHARED_CONTRACT
CONTROLLER_BLOCKED_ENVIRONMENT
CONTROLLER_BLOCKED_SECURITY
CONTROLLER_BLOCKED_PLAN
```

Plus:

```text
REMOTE_BRANCH_SYNCED
```

or explicit branch sync blocker.

This is controller-branch synchronization, not canonical-main synchronization.

---

## 12. Cleanup

Do not delete controller branch/worktree at controller termination.

Cleanup occurs only after Portfolio disposition and preservation checks.

Before cleanup:

- branch milestone SHA remotely durable;
- controller issue links exact receipt;
- Portfolio integration ledger records ACCEPTED/REJECTED/PARKED;
- unresolved candidates preserved if needed;
- no unique uncommitted files remain.

Child worktrees may be cleaned sooner after durable controller integration/disposition.

---

## 13. Failure recovery

If a controller session dies/compacts:

1. read controller issue static contract/checkpoints;
2. fetch controller branch;
3. read controller ledger;
4. inspect latest packet receipts and child lane memos;
5. reconstruct active/terminal packet state;
6. do not ask completed children to reproduce their history;
7. resume from first packet without terminal receipt.

GitHub + Git commits are the durable memory surface.

---

## 14. No-controller-cross-talk rule

Controllers do not directly modify each other's branches or send instructions into each other's child pools.

Cross-controller need becomes either:

- a shared-contract change request;
- a Portfolio Integrator dependency/blocker;
- a new packet in a later epoch.

This keeps controller boundaries auditable and prevents hidden coordination state.
