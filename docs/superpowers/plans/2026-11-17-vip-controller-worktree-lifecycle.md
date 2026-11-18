# VIP Rolling Controller and Managed Worktree Lifecycle — Implementation Plan

> **For agentic workers:** REQUIRED reading: `docs/superpowers/specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md`, `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, and resource-policy v5. Use Superpowers skills by trigger. This is a PROPOSED PLAN, not permission to modify source, delete any worktree or merge canonical main.

**Goal:** run one resumable Codex H0 orchestration Goal with genuine dependency-safe native parallelism, Git-backed outcomes, evidence-preserving thread closure and safe reclamation of newly managed temporary worktrees, while completing the single-video SigLIP2 Base alpha critical path.

**Architecture:** re-use the existing Portfolio/remaining-work Atlas, native dispatch/runbooks and resource leases; no duplicate scheduler database/daemon. H0 is code-free except the assigned controller ledger. H3 owns source/test edits in isolated worktrees. One serialized Worktree Admin administers topology and future disposable canary retirement. Brave decision bridge is an independent pilot described in the companion plan.

**Tech stack:** Git, GitHub draft PRs/checks, Codex native thread tools if actually exposed, Python standard library for optional lifecycle script, existing tests and workflow verification.

**Spec:** `docs/superpowers/specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md`

## Global constraints

- Source of truth is verified current GitHub state and governing repo contracts, not historical UI transcripts.
- No forced/pruned/destructive Git recovery, unverified branch history deletion, protected media, cloud/provider calls, model downloads, production export or automatic Gate promotion.
- H0 never performs production code implementation; owns scheduler and evidence only. Each source writer owns unique paths/contracts and a verified native thread/worktree.
- One prior explicit Owner grant may cover multiple precisely bounded routine tasks, non-force PR publication and **managed disposable worktree** canary removal when the specific proof conditions are met. This plan itself does not grant those rights.
- Canonical main integration still requires an explicit Owner decision over exact candidate; do not treat a live worker or ChatGPT advice as that decision.
- No promise of an unattended scheduler after an app/session stops. Restartability is distinct from continuous background execution.

## Review focus

1. Two workers each claim the same API despite different Git branches: do not admit both writers.
2. Native create returns a pending key that cannot be resolved to a real thread: do not re-create a possibly living worker.
3. Worker finishes with untracked or unique unpushed files: close/release only safely; preserve the worktree.
4. A concurrently advancing PR changes consumed contract: park stale descendants, do not merge on name only.
5. A model/FFmpeg-heavy task saturates disk/RAM: lower that resource lease class only and keep independent lightweight work running.

## Task 0 — Read-only baseline and inventory

**Files:** no source modifications; proposed run evidence `docs/agent-runs/<run-id>/baseline.md`.

- [ ] Verify latest main, PR #291/#292/#293 and all open alpha-related PRs, current A00–A06 acceptance requirements, Atlas predicates, unresolved Problems, writer ownership and active execution grants.
- [ ] Run bounded local worktree inventory: `git worktree list --porcelain` and per-worktree `git status --porcelain=v1 --untracked-files=all`; inspect canonical paths, ref reachability and active processes, but do not scan or change protected media.
- [ ] Measure bounded sizes separately for managed worktrees, project environments, caches and known model-asset root (metadata/size only; no model opening). Publish aggregated sanitized totals, not user-home file inventories.
- [ ] Record `READ_ONLY_BASELINE_VERIFIED` or exact blocker. Use evidence-specific NOT_OBSERVED, not assumed READY.

## Task 1 — H0 ledger and admission contract

**Proposed files (scope must be frozen before implementation):**
- `scripts/vip_controller/scheduler_state.py`: pure state transitions and predicate checks; no native tool calls.
- `tests/vip_controller/test_scheduler_state.py`: RED/GREEN tests.
- Reuse existing `.orchestration/remaining-work/` and Portfolio event schema whenever compatible, otherwise publish an addendum rather than rewriting existing records.

**Proposed pure functions:**
- `eligible_nodes(atlas, grants, contracts, leases, active_writers) -> list[Node]`: only independently READY, non-conflicting nodes.
- `record_transition(state, event) -> state`: idempotent by event_id and refuses invalid path/authority transitions.
- `recover_from_git(main_sha, remote_refs, ledger, native_inventory) -> RecoveredState`: preserves ambiguous pending/dirty state and never guesses completion.
- `release_after_verified_handoff(node, receipts) -> Disposition`: requires remote-reachable evidence and exact owned refs before releasing path/resource lease.

- [ ] RED: missing grant, stale contract, same-path double writer, invalid transition, duplicate event and unresolved pending native ID refuse.
- [ ] GREEN: minimal pure validators; do not manufacture new task states or overwrite historical ledger semantics.
- [ ] Test independent A/B READY nodes can be admitted while a HARD-dependent C waits; BUILD/VERIFY/REPAIR state is explicit.
- [ ] Review ledger ownership against one control-branch writer; no multiagent simultaneous edits to the same append-only file.

## Task 2 — Two-root native parallel and restart pilot

**Owner-scoped work:** two genuinely independent, bounded read-only or synthetic source-analysis tasks from verified current READY nodes; no protected operations.

- [ ] Discover current `list_projects`, `create_thread`, `list_threads`, `send_message_to_thread`, `wait_threads`, `read_thread` tool schemas; do not assume old model IDs, project IDs or parameter names.
- [ ] Create both eligible fresh native H3 workers before waiting. Resolve pending client IDs only through an actual supported resolver.
- [ ] Verify each exact project, CWD/worktree, branch, HEAD/base tree, grant, exclusive write ownership and lease before any writer turn.
- [ ] Capture observed concurrent start/end overlap, not merely two thread IDs. Each child returns compact SHA-bound handoff; H0 verifies evidence and marks terminal.
- [ ] Refuse artificial slot fillers. Prove a new READY node may be launched after terminal closure without replaying earlier work.
- [ ] Interrupt/restart H0 context in a controlled exercise; reconstruct from Git and ledger, prove no duplicate child creation. If host cannot demonstrate this, report pilot incomplete rather than claiming persistence.

## Task 3 — Bounded, non-destructive lifecycle manager

**Proposed files:**
- Create `scripts/vip_controller/worktree_retirement.py`: `inventory` and `assess` default read-only; `apply` available only under a future exact managed-canary cleanup grant.
- Create `tests/vip_controller/test_worktree_retirement.py`: fake Git/process/lease fixtures plus optionally one operator-approved ephemeral canary under an isolated managed root.

**Proposed interfaces:**
- `assess_removal(candidate_path, expected_head, managed_root, refs, active_leases, evidence) -> EligibilityReport` (pure/inspection, never deletes).
- `remove_eligible(report, current_git_state, authorization) -> RemovalReceipt` (revalidate immediately; non-force `git worktree remove` only).

- [ ] RED: refuses dirty/untracked, unknown canonical path, symlink escape, currently active worker, non-managed historical path, in-use branch, missing remote commit, unresolved unique history, mismatched HEAD and recovery evidence.
- [ ] GREEN: may mark clean, inactive, exact-head, remote-preserved, future managed canary as eligible; refusal must not mutate bytes.
- [ ] Test TOCTOU recheck, serialized admin ownership and no concurrent release. No force removal, `git clean`, hard reset, branch destruction, reflog pruning or recovery-object deletion.
- [ ] Record worktree bytes before/after a separately authorized real canary removal; if not authorized, deliver dry-run and preservation only. Do not claim reclaimed GB without measurement.
- [ ] Thread closure (where host supports it), lease release, worktree removal and branch retirement are separate state changes.

## Task 4 — Continuous product frontier and integration ordering

**Evidence:** current PR and alpha facts; H0 updates the durable state, NOT product source.

- [ ] Classify A02/AC06 current code and evidence including PR #293; do not redo accepted design simply because it exists on different PRs.
- [ ] Determine exactly which A03–A06 tasks can proceed read-only or synthetic without additional model/media grants; admit only those with clean dependency surfaces.
- [ ] Dispatch useful independent roots immediately. Long-running verification does not block unrelated BUILD unless HARD_VERIFY.
- [ ] When a child delivers, independently check source tree, tests, consumed contracts, changed paths, reviewer evidence, and current base before integration.
- [ ] Use one assigned non-main integration branch. Never merge root branches or canonical main autonomously beyond exact current grants.
- [ ] Continue the Goal through routine build/fix/publish milestones; only boundary decisions, real restricted operations, exhaustion or product milestone completion trigger Owner return.
- [ ] Refresh current accepted product work and prepare a separately approvable single-video authentic alpha run; do not execute it merely because synthetic preflight passed.

## Task 5 — Verification, measured acceptance and release

- [ ] Run pure scheduler and lifecycle tests after actual implementation; independent code review on exact candidate; workspace verifier and secret scan.
- [ ] Check GitHub head/branch/PR, full changed-file inventory and actual CI statuses, separately from local test claims.
- [ ] Record `NATIVE_THREAD_IDS`, `VERIFIED_WORKTREE_BINDINGS`, `READY_INDEPENDENT_TASK_COUNT`, `ACTUAL_OVERLAP_EVIDENCE`, `REFILL_EVENT`, `RESTART_RECONCILIATION`, `DISK_BYTES_RECLAIMED` or NOT_OBSERVED.
- [ ] Verify Brave bridge status from companion plan; no hidden dependency on it for independently READY work.
- [ ] Produce a single sanitized GitHub handoff identifying accepted product milestone, unresolved blockers, alpha status, exact commits and next genuinely required Owner decision.
- [ ] End at milestone, not one worker completion; no promise of indefinite background execution.

## Dependency-safe rollout

Tasks 0, bridge Task 1 and independent alpha evidence reconciliation can overlap read-only. Tasks 1 → 2 → bounded Task 3 apply; Task 4 admits only real READY work independently of browser consultation unless a decision is required. Do not launch product implementation from this plan alone. Request one consolidated Owner implementation grant with exact paths and run-specific disposable cleanup policy, rather than an approval after every micro-step.
