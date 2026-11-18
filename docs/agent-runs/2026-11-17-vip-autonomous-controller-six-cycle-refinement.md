# VIP Autonomous Controller — Six-Cycle Iterative Refinement

**Status:** DESIGN REFINEMENT RECORD / NOT EXECUTION OR ACCEPTANCE AUTHORITY.
**Design:** [Brave-linked H0 controller](../superpowers/specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md)
**Evidence:** repository main at `c40a9336b86b70330fcda317155daa8f6b94dc4a`, native operations/nested-coordinator runbooks, resource-policy v5, Owner alpha freeze. This six-cycle record is critical examination of a proposed architecture, NOT six empirical trials. Browser UI writes, disk size and new worker lifecycles have not been measured.

## Approaches

| Alternative | Speed | Restart and evidence | Failure mode | Disposition |
|---|---|---|---|---|
| A: one enormous Codex chat with subagents | Low operational setup | Context dependence and uncertain isolation | One long context stalls progress | Limited to small Goals |
| B: one logical H0, native independent workers, Git-backed state, conditional Brave bridge | Good dependency-safe parallelism | Durable auditable handoffs and restart | Needs lease discipline and a bridge pilot | **Selected for design** |
| C: always-on scheduler daemon and bespoke browser service | Potential unattended operation | Additional service and failure recovery | Expands surface before alpha has value | DEFER |
| D: independent four-Gate controller fleet by default | May parallelize independent domains | More state/worktrees and contract ownership | Permanent idle processes and disk growth | Reject as default |

## Cycle 1 — Mission, authorization and scope

**Initial hypothesis:** one all-powerful Codex H0 should start every task and make every decision.

**Adversarial finding:** a noncoding H0 that is allowed to expand scope, merge canonical main, or treat model/media access as routine would overrun the actual repository authority. More parallel workers cannot turn Gate B `NO_GO_BLOCKED` into an approved outcome.

**Revision:** H0 schedules and verifies only. It inherits explicit current grants and frozen contracts, never grants itself new permissions. Human Owner return is limited to genuine boundaries. Alpha A00–A06 remain critical path; other Gates are only scheduled if individually READY and permitted.

**Falsification check:** a purported READY real-media task without explicit source grant must be BLOCKED while an independent synthetic or read-only task may still run.

## Cycle 2 — Brave and ChatGPT communication

**Initial hypothesis:** opening the supplied conversation URL in Brave means Codex can type and receive trusted answers.

**Adversarial finding:** this Chat session's connected Browser exposes read-only tab tools. A visible tab does not establish Codex-side click/type permissions, correct authenticated identity, message correlation or persistent connectivity. Multiple retries could send duplicate requests; a human message could be misinterpreted as an assistant decision.

**Revision:** first-party Brave desktop integration is preferred but subjected to a read-only capability preflight and ONE harmless tagged round-trip. A VIP-CONTROL/1 envelope provides request ID, run ID, sequence, SHA evidence, response limits and exact acknowledgement. One outstanding request at a time, no silent re-send, no credential extraction. Browser failure parks only dependent decision work; GitHub holds sanitized request/response state.

**Falsification check:** timeout, wrong-conversation tab, duplicate reply, login/website permission dialog or missing write tool must produce a truthful UNAVAILABLE/BLOCKED result with no unauthorized browser action.

## Cycle 3 — Parallelism, writer ownership and resource budget

**Initial hypothesis:** maximize simultaneous worker threads to reduce calendar time.

**Adversarial finding:** two workers may touch the same source contract in separate worktrees; multiple heavy jobs compete for RAM, MPS, disk and CPU. Native threads are not evidence of actual overlap. A failed native create may leave an unresolved pending ID.

**Revision:** schedule the rolling BUILD/VERIFY/REPAIR frontier by actual DAG readiness, one writable path/contract owner, independent worker branches, exact bases and resource leases. Calibrate heavy-resource classes from resource-policy v5; do not spawn to fill quota. Resolve native ID before worker writes; no duplicate retries on ambiguous thread creation. Single non-main integration lane serializes convergence.

**Falsification check:** a two-task genuinely disjoint pilot shows overlapping worker execution and correct no-overlap for conflicts; unresolved pending native ID does NOT cause a second worker launch.

## Cycle 4 — Disk usage and safe retirement

**Initial hypothesis:** once a worker finishes, delete its worktree and branch immediately.

**Adversarial finding:** an agent's completion message does not prove Git durability. Dirty/untracked files, active locks or unknown historical refs may hold the only copy of work. Bulk deletion and force removal could destroy unrecoverable evidence. A 50–60GB report is not a measured category breakdown.

**Revision:** release terminal thread/lease first, then consider only **future explicitly managed disposable worktrees** after exact remote reachability and a non-destructive recovery check. Quarantine unknown state; never delete historical branches as part of routine cleanup. Add disk accounting for worktrees, environments, caches and model assets; set empirical quotas only after measurement.

**Falsification check:** clean/fully published canary worktree is removable under a specific grant; dirty/untracked, active, unpushed and historically held cases are preserved. Record bytes actually reclaimed.

## Cycle 5 — Interruptions, GitHub durability and bounded repairs

**Initial hypothesis:** H0's chat transcript and workers' outputs are enough for recovery.

**Adversarial finding:** UI session expiry, partial GitHub publication, interrupted two-phase artifact creation, stale base or context compaction can silently lose state. A constant flow of re-reviews can consume more time than implementation.

**Revision:** Git-backed append-only scheduler events plus compact milestone receipts, exact SHA/contract checks, one writer per ledger, idempotent task/decision IDs, replay and state reconciliation. Systematic-debugging only on observed failures, bounded remediation; asynchronous feature review before integration, not a ritual for every microtask. Failed nodes block only their descendants while others progress.

**Falsification check:** interrupt controller after handoff but before finalization, reconstruct from ledger/Git and show no duplicate create/commit; stale candidate does not integrate.

## Cycle 6 — Product delivery, real evidence and authority

**Initial hypothesis:** once bridge, native threads and cleanup work, the project is effectively complete.

**Adversarial finding:** an elegant orchestrator can become an endless internal project. Passing synthetic tests does not prove authentic SigLIP2 index persistence, retrieval quality, human-visible moments or source-native PTS. A ChatGPT response does not constitute the Owner's permission.

**Revision:** gate controller development to a compact pilot; then shift capacity to acceptance-bearing alpha A02–A06. Use progress metrics of *accepted product milestones*, READY queue delay, measured concurrent work, verified remote durability, reclaimed disk bytes, and unnecessary Owner interruptions. No enhancement is promoted merely for novelty. Explicitly separate authoritative GitHub evidence, user-reported local results and NOT_OBSERVED real-media/model claims.

**Falsification check:** controller pilot can pass while product alpha remains NOT_ACCEPTED; auto-promotion to a Gate or real-media execution is blocked without separate authorization.

## Converged recommendation

Select B + lightweight H4 tasks, one recoverable logical H0 and a capability-probed Brave bridge. GitHub is durable state, not a magical agent-to-agent message bus. Worktrees are expendable only after validated remote preservation and specific disposable classification. No full generic signing/daemon framework until the existing alpha requires it.

**Implementation readiness:** SPECIFICATION_READY_FOR_OWNER_REVIEW. No browser two-way test, worker-spawn test, source implementation, cleanup, PR merge or Gate promotion has occurred in this refinement record. A separate approved executable plan and current-scope grant are prerequisites for production execution.
