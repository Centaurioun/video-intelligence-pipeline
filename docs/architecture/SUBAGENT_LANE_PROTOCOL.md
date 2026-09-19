# Repository Subagent Lane Protocol

**Status:** repository process contract for substantial multi-agent work  
**Scope:** Codex and DeepSeek Harness main-agent orchestration only; this document does not authorize product implementation, real-archive execution, provider calls, or later gates.

## 1. Purpose

Subagents are used to increase independent review/implementation capacity without overflowing the main agent's context window or losing work when an agent finishes, a context is compacted, or a session is interrupted.

The main agent is the sole integrator. Each subagent works in an isolated writable lane, persists detailed work to git-backed files, and returns only a compact handoff envelope. The main agent reads persisted details on demand, records disposition, then explicitly closes the subagent.

Canonical local/remote synchronization of `main` is governed separately by `MAIN_AGENT_SYNC_PROTOCOL.md`. The main agent must complete that protocol's start gate before spawning lanes and its end gate after integrating/disposing lanes. Subagent lane branches remain local by default and are not individually pushed for synchronization.

## 2. Mandatory model policy

Every accepted child lane must expose a **VERIFIED EFFECTIVE** model and
reasoning level, using the executor-specific policy in `AGENTS.md`.

**Codex**
- Child model: `gpt-5.6-luna`.
- Child reasoning: `medium`.
- Unknown or alternate effective child model/reasoning is a blocker unless the
  owner explicitly overrides the repository policy.

**DeepSeek Harness**
- Parent/coordinator: `deepseek-flash` with reasoning `high`.
- Child `off`: only deterministic/mechanical collection or verification.
- Child `low`: default for bounded straightforward analysis, review, and
  implementation work.
- Child `high`: architecture, systematic debugging, security/adversarial work,
  evidence reconciliation, synthesis, certification, complex implementation,
  or any lane whose correctness materially depends on deeper judgment.
- Child `max`: prohibited by default; explicit owner authorization is required.

The parent declares the intended model/reasoning in every spawn contract and
verifies the effective values from supported runtime/config/metadata before
accepting the lane. If an `off` or `low` DeepSeek lane discovers that the
assigned work requires materially harder reasoning, it stops with
`ESCALATION_REQUIRED`. The parent may respawn that scope as a **fresh**
`high` lane; a running lane must not silently self-escalate. If effective
model/reasoning cannot be verified, stop/reject that lane and record the
blocker.

## 3. Run and lane identity

For every orchestrated multi-agent task, the main agent creates a durable `run_id`, for example:

`run-20260912-gate0-plan`

Each child receives a unique `lane_id`, for example:

`schema-review`, `temporal-review`, `security-review`, or `task-03-cli`.

The main agent owns:

`docs/agent-runs/<run_id>/ledger.md`

Each subagent owns exactly one lane memo path:

`docs/agent-runs/<run_id>/lanes/<lane_id>.md`

Subagents MUST NOT edit the shared run ledger.

## 4. Isolation and write authority

A subagent never works directly on `main`. Prefer a dedicated git worktree plus local branch:

`agent/<run_id>/<lane_id>`

The lane starts from the exact synchronized base SHA recorded by the main agent. Worktree creation follows the repository's applicable worktree skill/rules. If an in-repo worktree directory is used, it must already be safely gitignored; otherwise use a sibling/out-of-tree worktree path.

Every spawn contract declares one of two write modes:

- `REVIEW_ONLY`: canonical repository files are read-only; the lane may write only its unique lane memo and explicitly assigned supporting artifacts.
- `CANDIDATE_WRITE`: the lane may edit only an exclusive path set assigned by the main agent. Two active lanes may not own the same writable path. Shared/canonical integration remains main-agent-only.

If required work exceeds the assigned write scope, the child records a request/blocker instead of widening its own authority.

### 4.1 Mandatory child branch/worktree preflight

The main agent MUST create or assign the isolated lane from the recorded
synchronized base SHA and include the exact lane branch/worktree and unique
write paths in the child prompt. Before reading the task as substantive or
writing any file, the child MUST record this preflight tuple in its lane memo:

```text
repository_root=<absolute path>
worktree_path=<absolute path>
branch=<branch name or detached-state>
base_sha=<exact expected base SHA>
head_sha=<observed starting SHA>
write_mode=REVIEW_ONLY|CANDIDATE_WRITE
allowed_write_paths=<comma-separated exact paths>
```

The child MUST stop with `BLOCKED` and write no task evidence if
`branch=main`, the worktree is the canonical main worktree, the worktree path
does not match the assigned lane, or `head_sha` does not equal the expected
base SHA. The main agent MUST verify this tuple before trusting the handoff.
For review-only lanes the only permitted substantive write is the unique lane
memo and explicitly assigned supporting evidence. A child that discovers an
isolation mismatch MUST be terminated/closed and respawned with a corrected
lane; it may not repair the mismatch in place or continue on main. This
preflight is a gate, not a documentation suggestion, and a handoff without it
is invalid.

The main-agent acceptance check compares both
`git diff --name-only <base_sha>...<head_sha>` and the lane's untracked-path
listing against the declared allowed write set, while excluding only
pre-existing state recorded before spawn. Any unknown tracked or untracked path
is a hard `PREFLIGHT_BLOCKED`/`REJECTED` condition; it must not be silently
staged, deleted, or widened. A blocked child is terminal, is never reused, and
the run ledger preserves its assigned base, observed preflight tuple, mismatch,
close/terminate result, and any respawn lane ID. If the harness has no explicit
close operation, record `COMPLETED_INACTIVE` and never reuse the child.

## 5. Durable lane output

Detailed reasoning, findings, evidence, commands, failed approaches, candidate decisions, and references live in the lane memo or lane-owned files, not in the child-to-main chat response.

A lane memo MUST record at least:

- run/lane/task identity and model/reasoning;
- base SHA and lane branch;
- assigned read/write scope;
- files inspected and evidence used;
- findings and severity/disposition recommendations;
- commands/checks run and observed results;
- candidate files changed, if any;
- unresolved blockers/`NOT_OBSERVED` items;
- candidate head SHA and evidence/memo commit SHA after commit;
- a short final verdict.

Before handoff, the child commits all lane-owned durable evidence. Candidate changes and lane evidence should be separable where practical so the main agent can preserve the memo even when rejecting the candidate patch.

Do not put secrets, credentials, model weights, large media, caches, raw hidden reasoning, or unnecessary transcript dumps into lane artifacts.

## 6. Compact handoff envelope

The child response to the main agent is intentionally small. It contains only:

```text
STATUS: COMPLETE | BLOCKED | FAILED
RUN/LANE: <run_id>/<lane_id>
BRANCH: <branch>
BASE_SHA: <sha>
HEAD_SHA: <sha>
MEMO: <repo-relative path>
MEMO_COMMIT: <sha>
CHANGED_PATHS: <short list or NONE>
VERDICT: <one sentence>
BLOCKERS: <short list or NONE>
DETAILS_PERSISTED: YES
```

Do not paste the full memo, full diff, long command logs, or the lane's complete analysis into the main context. The main agent retrieves them from git/files only when needed.

## 7. Main-agent integration

The main agent maintains `ledger.md` and records each lane state and disposition. It verifies the referenced memo/commit before trusting the handoff.

For review lanes, the main agent reads the memo and integrates justified findings into the canonical work itself.

For candidate-write lanes, the main agent may cherry-pick, manually integrate, or reject candidate commits. Evidence preservation and candidate-code acceptance are separate decisions.

The main agent must never infer that a subagent change is accepted merely because the child completed successfully.

The main agent should preserve each completed lane memo in the canonical task history before deleting the lane branch. This lets later Codex sessions, the repository-local orchestrator, and external reviewers recover detail without relying on old chat context.

Remote agent branches are not required and should not be pushed by default. Main/canonical integration is the durable remote surface unless the user explicitly authorizes another branch policy. After integration/disposition, the main agent's end-of-turn canonical synchronization is what makes accepted lane work durable on `origin/main`.

## 8. Lane lifecycle and closure

Canonical lane states are:

`PLANNED → ACTIVE → HANDOFF_READY → INTEGRATED | REJECTED | PARKED → CLOSED`

`BLOCKED` and `FAILED` are terminal work outcomes but still require evidence preservation and closure handling.

Before closing a child, the main agent verifies:

1. the lane memo exists and is committed;
2. candidate changes, if any, have an explicit disposition;
3. the run ledger records the lane's branch, SHAs, verdict, and disposition;
4. any evidence that must survive branch deletion has been integrated/preserved.

Then the main agent MUST invoke the harness's explicit close/terminate operation when one exists. If the harness exposes no close operation, mark the lane `COMPLETED_INACTIVE`/`CLOSED` in the ledger and never reuse that child for new work.

A UI may continue showing historical/inactive agents after closure; visual presence in history is not evidence that the child is still running.

After closure, remove the worktree. Delete the local lane branch only after durable evidence and disposition are preserved. Keep unresolved lanes as `PARKED` rather than deleting them.

## 9. Context-compaction and recovery rule

The repository is the durable memory surface; chat is not.

Before the main context becomes constrained, it must checkpoint the current run ledger and completed lane memos. After compaction or a fresh instance, reconstruct state from `AGENTS.md`, this protocol, the run ledger, lane memos, git SHAs, and the governing issue/specification rather than asking completed agents to repeat their work.

Never solve context pressure by requesting every child to paste its full work back into the main conversation.

## 10. Parallel-first concurrency rules

Parallel execution is the default whenever work can be decomposed without write conflicts or true data dependencies. The main agent MUST first identify the task's independent review/research/implementation surfaces, freeze one shared base SHA for the wave, assign distinct scopes, and spawn all useful lanes together rather than serializing them one-by-one.

For broad review/research/planning tasks, target roughly **8–16 useful concurrent executor-policy-compliant lanes** and use up to **24** when the harness supports it and at least that many non-overlapping questions genuinely exist. Narrow tasks may use fewer. Concurrency is not a quota: do not create redundant reviewers that ask the same question merely to reach a number.

Review lanes may inspect overlapping canonical files, but each must own a distinct question, evidence surface, failure mode, or subsystem boundary. Candidate-write lanes must additionally have non-overlapping write sets. Children do not spawn grandchildren unless the governing task explicitly allows nested delegation and the same lane/model/persistence rules can be enforced.

### 10.1 Preferred convergence topology

The normal topology is:

```text
frozen base SHA
  ├─ parallel discovery/review lane A
  ├─ parallel discovery/review lane B
  ├─ parallel discovery/review lane C
  ├─ ...
  └─ parallel discovery/review lane N
          ↓
main-agent deduplication + union of justified findings
          ↓
one canonical remediation/integration pass
          ↓
deterministic/static checks
          ↓
parallel certification lanes from one new frozen SHA
          ↓
main-agent final disposition and closeout
```

Do **not** default to `reviewer → patch → reviewer → patch → reviewer`. That serial loop is reserved only when a later review logically depends on observing the previous review's correction and the dependency cannot be represented as one batch.

### 10.2 Deterministic checks before another reviewer wave

Before spending another certification wave, the main agent must run available local/static checks for mechanically detectable defects: undefined symbols/types, duplicate canonical owners, missing referenced paths, schema/artifact-count mismatches, placeholder/TODO text, task-to-test or task-to-interface matrix inconsistencies, invalid foreign-key declarations, duplicate writable ownership, and stale references. Fix justified mechanical defects in the single remediation pass before spawning certifiers.

### 10.3 Certification wave

After remediation, default to **3 independent executor-policy-compliant certification lanes in parallel** from the exact same frozen SHA. Certifiers must review the integrated state, not each other's work. The main agent unions justified blockers once.

If all certifiers pass or retain only non-blocking comments, the task may proceed to verification/closeout. If material blockers remain, perform at most one additional remediation plus certification generation by default. A user may explicitly authorize a different budget.

### 10.4 Bounded convergence

The repository default maximum is **two remediation generations after the initial discovery wave**. Once that budget is exhausted, stop with the governing task's `*_NEEDS_WORK` verdict and preserve the remaining blocker set. Do not continue an unbounded perfection loop.

A later narrowly scoped task may resolve the residual blockers directly; it should not repeat already completed broad discovery work unless the underlying authority changed.

## 11. Completion rule

A multi-agent phase is not complete until:

- all required lanes have a terminal disposition;
- durable memos are preserved;
- accepted work is integrated by the main agent;
- rejected/parked work is recorded;
- child agents are closed or marked inactive when explicit close is unavailable;
- obsolete worktrees are cleaned up safely;
- fresh repository verification required by the governing task passes;
- the main agent completes its canonical end-of-turn synchronization or reports an explicit `SYNC_BLOCKED_*` state.

The main agent should close each child immediately after its durable handoff has been verified and dispositioned; completed children must not remain active while unrelated integration continues.

This protocol reduces context amplification without discarding evidence: children persist detail to git, the main agent exchanges compact pointers, canonical integration remains single-writer controlled, and only the canonical main surface is synchronized remotely by default. It also makes parallelism the throughput default while bounding review convergence so tasks do not stall in serial red-team loops.
