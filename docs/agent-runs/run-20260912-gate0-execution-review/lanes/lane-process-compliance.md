# Issue #7 execution-review lane: process compliance

## Lane envelope

- Run/lane: `run-20260912-gate0-execution-review/lane-process-compliance`
- Governing task: GitHub issue #7, planning-only execution review of the Gate-0 plan
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Write mode: `REVIEW_ONLY`
- Assigned write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/lane-process-compliance.md` only
- Assigned base SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`

## Preflight evidence

The required preflight was run before substantive review:

```text
repository root: /Users/yusuf/.codex/worktrees/e7f3/video-intelligence-pipeline
worktree path:   /Users/yusuf/.codex/worktrees/e7f3/video-intelligence-pipeline
current branch:  (detached HEAD; no branch name)
HEAD/base SHA:   d99249c5e386b2c84014e1b7164b0e6661054648
allowed writes:  docs/agent-runs/run-20260912-gate0-execution-review/lanes/lane-process-compliance.md only
working tree:    clean at preflight (`## HEAD (no branch)`)
```

The checkout is an isolated worktree and is not on `main`; its HEAD equals the
assigned base exactly. Therefore the explicit stop conditions in the spawn
contract were not met. The detached state is nevertheless a process finding:
the repository protocol prefers a named lane branch (`SUBAGENT_LANE_PROTOCOL.md`
§4), while this harness supplied a detached lane. No canonical file was
modified and no write path was widened.

## Read scope and evidence

Read in the requested order where available:

- `AGENTS.md` and `docs/INDEX.md`.
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`.
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.
- `docs/implementation-spec-v1.1.md`.
- `docs/plans/2026-09-12-gate0-implementation.md`.
- `docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md`.
- `docs/agent-runs/run-20260912-gate0-plan/ledger.md`.
- Prior planning lane memos, with emphasis on `final-red-team-4.md`,
  `final-red-team-5.md`, and `cli-verifier.md`.
- The current installed `writing-plans` skill at
  `/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/writing-plans/SKILL.md`.
- The general orchestrator skill at `/Users/yusuf/.agents/skills/orchestrate/SKILL.md`.

Issue #7 was read with `gh issue view 7 --json number,title,body,state,comments`.
The issue requires review-only work, exact current-skill discovery, lane
isolation hardening, Issue #6 receipt reconciliation, one normative plan, and
fresh end verification. The requested repository-local
`.agents/skills/video-intel-orchestrator/SKILL.md` was not present in this
isolated checkout (`sed` returned `No such file or directory`); the issue's
required coordinator therefore remains `NOT_OBSERVED`/unavailable here. The
current installed `writing-plans` file was available and read completely.

No network, media, provider, model, implementation, test, fixture, schema, or
runtime command was run. `gh issue view` was used only to read the governing
issue. Runtime enforcement and real-archive behavior remain `NOT_OBSERVED`.

## Findings

### PC-01 — HIGH — Lane preflight is described but not made a mandatory recorded gate

Evidence:

- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md:38-51` requires isolated lanes,
  an exact base SHA, and declared write modes, but does not require a child to
  record repository root, worktree path, current branch, base SHA, and allowed
  write paths before substantive work.
- `AGENTS.md:106-114` states the same isolation/write-scope principles but has
  no child-side preflight receipt or stop/close procedure.
- `final-red-team-4.md` records the actual exception: that lane wrote its memo
  on canonical `main`. The exception was contained, but the current contract
  allowed the main-agent ledger to accept a lane after the fact.

Risk: a child can begin reading/writing under an incorrect checkout, and the
main agent may receive a plausible memo without evidence that the lane started
from the assigned base or respected its write boundary. This is exactly the
failure mode Issue #7 asks to close.

Minimum disposition: harden one canonical document, preferably
`SUBAGENT_LANE_PROTOCOL.md`, with a mandatory preflight receipt. Before any
substantive read beyond setup or any write, the child records the five fields
below in its lane memo (or an assigned preflight artifact): repository root,
worktree path, branch, HEAD/base SHA, and allowed write paths. The child must
compare HEAD to the assigned base and verify the current branch is not
`main`/`master`; a mismatch is `BLOCKED`, with no canonical or memo write
unless the contract provides a safe, already-assigned blocker memo path.

### PC-02 — HIGH — Main-agent verification is not an explicit spawn/handoff acceptance gate

Evidence:

- `SUBAGENT_LANE_PROTOCOL.md:96-102` says the main agent verifies a memo/commit
  before trusting a handoff, but does not enumerate verification of the
  preflight receipt, worktree/branch, base SHA, or write-scope compliance.
- `SUBAGENT_LANE_PROTOCOL.md:116-127` defines close checks after work but not
  the earlier decision to terminate a bad lane immediately.

Risk: a later memo commit can be valid while the lane itself was invalid. A
post-hoc memo check cannot prove that canonical files were not touched during
the lane.

Minimum disposition: add a main-agent acceptance checklist requiring the
spawn receipt to be verified before trusting any child output. If branch is
`main`/`master`, worktree is not the assigned lane, base differs, or changed
paths exceed the declared write set, the main agent must mark the lane
`BLOCKED`/`REJECTED`, prevent integration, and invoke the harness close/
terminate operation immediately. The lane must be respawned from the recorded
base; it must not be repaired in place or reused.

### PC-03 — MEDIUM — Review-only and candidate-write boundaries need a machine-checkable changed-path rule

Evidence:

- `SUBAGENT_LANE_PROTOCOL.md:46-51` declares `REVIEW_ONLY` and
  `CANDIDATE_WRITE`, but only in prose.
- `SUBAGENT_LANE_PROTOCOL.md:57-70` requires a changed-path list in the memo,
  but does not state the exact comparison against the assigned path set.
- Issue #7 specifically requires review lanes to write only their memo and
  candidate lanes only their exclusive assigned paths.

Risk: a lane can report the right mode while accidentally changing another
tracked path, especially when worktree isolation is supplied as a detached
checkout or when a supporting artifact is created outside the declared set.

Minimum disposition: define the acceptance check as the union of `git diff
--name-only <base>...HEAD` and untracked-path observation, excluding only
explicitly preserved pre-existing state recorded before spawn. For
`REVIEW_ONLY`, the allowed set is the unique lane memo plus explicitly named
supporting paths. For `CANDIDATE_WRITE`, every changed path must be in the
exclusive assigned set. Any unknown path is a hard blocker and must never be
silently staged or deleted.

### PC-04 — MEDIUM — Closure is specified, but bad-preflight closure and ledger evidence are not coupled

Evidence:

- `SUBAGENT_LANE_PROTOCOL.md:108-127` correctly defines lifecycle states and
  requires close/terminate or `COMPLETED_INACTIVE` fallback.
- It does not state that a failed preflight is terminal for that child, that
  the child must never be reused, or which lane ledger fields capture the
  preflight failure and termination result.
- `AGENTS.md:98-100` has the same close/reuse rule but no preflight linkage.

Minimum disposition: add a `PREFLIGHT_BLOCKED` terminal outcome and require the
main ledger to preserve: assigned base, observed root/worktree/branch/HEAD,
allowed paths, mismatch reason, close/terminate result, and respawn lane ID
when applicable. Preserve the blocked memo/evidence before worktree cleanup.
This prevents a UI-visible historical child from being mistaken for an active
or reusable lane.

### PC-05 — MEDIUM — Issue #6 synchronization receipt needs explicit boundary-versus-bookkeeping semantics

Evidence:

- `docs/agent-runs/run-20260912-gate0-plan/ledger.md:47-50` records the
  completed-boundary post-push SHA as `ba4f199...` and `origin/main` equal to
  that SHA.
- The current canonical repository is at
  `d99249c5e386b2c84014e1b7164b0e6661054648` on both local `HEAD` and
  `origin/main`, with commits `docs: record Gate-0 planning sync evidence`
  followed by `docs: finalize planning ledger SHA`.
- The ledger opening statement says the planning run's final sync is pending
  (`ledger.md:32-36`), while its later receipt says the completed boundary was
  synced (`ledger.md:47-50`).

Assessment: this is not a contradiction requiring history rewrite. The
`ba4f199` receipt is a valid completed-task boundary; `d99249c` is a later
bookkeeping/final-ledger synchronization commit. The ledger should say this
literally and distinguish `completed_task_boundary_sha` from
`later_bookkeeping_final_sha`/`current_canonical_sha`. It should also update
the stale “End sync is pending” sentence or scope it explicitly to the state
before the boundary receipt.

Minimum disposition: in the Issue #7 execution-review record (or the planning
ledger if the main agent elects a narrowly scoped bookkeeping correction),
preserve both SHAs and state:

```text
completed task boundary: ba4f199c4bd08627eb2b8846012b6c220edbf892
later bookkeeping/final canonical SHA: d99249c5e386b2c84014e1b7164b0e6661054648
current local == origin/main: YES at d99249c5e386b2c84014e1b7164b0e6661054648
```

Do not relabel `ba4f199` as the final current SHA and do not rewrite history.

### PC-06 — MEDIUM — Exact-one-plan rule is not explicit in the current plan/process contract

Evidence:

- `docs/plans/2026-09-12-gate0-implementation.md:1-3` identifies the plan and
  its review-only status, and line 17 establishes authority precedence over
  older specification wording.
- The plan does not say that
  `docs/plans/2026-09-12-gate0-implementation.md` is the sole normative plan,
  that no second competing plan may be created, or what a redirect/supersession
  marker must contain if migration is later required.
- The current `writing-plans` skill requires a default
  `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md` location unless the
  user's repository preference overrides it, and Issue #7 asks for the
  repository-local location override to be determined explicitly.

Risk: a later execution agent may create a second plan under the Superpowers
default path and follow different task/command text, undermining the plan's
authority and exact-one-plan requirement.

Minimum disposition: add a short plan authority block to the canonical plan or
the one canonical process document stating that the repository-local path is
the intentional location override and sole normative plan; any future
migration must leave a redirect/supersession marker at the old path and name
the replacement. A plan-conformance check should fail if two active normative
plans exist for Gate 0. Do not create a duplicate plan in this review.

### PC-07 — LOW — End-of-turn verifier/sync requirements are present but the issue-specific evidence surface is underspecified

Evidence:

- `MAIN_AGENT_SYNC_PROTOCOL.md:66-90` is strong: it requires pre-push verifier,
  secret audit, fetch/race check, non-force push, post-push equality, and
  pushed-state verification.
- `AGENTS.md:125-140` repeats the end-state requirements.
- Issue #7 additionally requires fresh repository verifier, secret/
  documentation checks, plan-conformance checks, lane/ledger integrity checks,
  and pushed-state verification before readiness. The current planning ledger
  records the workspace verifier, but does not list each Issue #7 review check
  as a separate observed result.

Minimum disposition: the execution-review record should contain a compact
check table with command, observed result, and evidence state for each required
check. If a check is unavailable, record `NOT_OBSERVED` or
`SYNC_BLOCKED_<reason>` rather than inferring pass from a related command.
The main agent should end with exactly one plan verdict and exactly one
repository state as required by Issue #7.

## Recommended minimum canonical hardening

The smallest coherent process change is one focused revision to
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md` (plus a corresponding reference
in `AGENTS.md` only if needed; avoid duplicated rules):

1. Add a mandatory child preflight receipt and hard stop before substantive
   work; require root, worktree, branch, base SHA, and allowed write paths.
2. Require the main agent to verify that receipt before trusting a handoff and
   to immediately close/terminate and respawn any lane on `main`, wrong
   worktree, base mismatch, or write-scope mismatch.
3. Define exact changed-path enforcement for `REVIEW_ONLY` and
   `CANDIDATE_WRITE`, including untracked-path handling and preserved-state
   attribution.
4. Add `PREFLIGHT_BLOCKED`/`COMPLETED_INACTIVE` evidence fields to the ledger
   and prohibit reuse of failed lanes.

Keep the Issue #6 SHA reconciliation, exact-one-plan authority statement, and
the issue-specific verifier table in the Issue #7 execution-review record (or
the planning ledger's narrowly scoped bookkeeping section), not as duplicated
rules in multiple process documents. No architecture or production-plan task
changes are needed for this lane's findings.

## NOT_OBSERVED / blockers

- The repository-local `.agents/skills/video-intel-orchestrator/SKILL.md` was
  unavailable in this isolated checkout; exact coordinator invocation is
  `NOT_OBSERVED`.
- No explicit child terminate/close API was available to this shell lane; the
  harness-level closure result is `NOT_OBSERVED` for this child. The main agent
  must apply the available Codex close operation if one exists.
- Detached branch naming was supplied by the harness; a named lane branch was
  not observed. This is a process-contract observation, not a base mismatch.
- No runtime, media, provider, model, or network enforcement evidence was
  produced.

## Commands and observed results

```text
pwd; git rev-parse --show-toplevel; git branch --show-current;
git rev-parse HEAD; git status --short --branch
  -> isolated worktree; detached HEAD; HEAD d99249c; clean

gh issue view 7 --json number,title,body,state,comments
  -> issue #7 body and no comments; read-only metadata retrieval

git log --oneline --decorate --graph -12
  -> d99249c (HEAD, origin/main, main), ba4f199, 3e66a7a, 5ccc377, ...

git rev-parse origin/main; git rev-list --left-right --count HEAD...origin/main
  -> origin/main d99249c; 0 0

rg scans over protocols, plan, ledgers, and prior memos
  -> confirmed no mandatory preflight receipt or exact-one-plan process text;
     confirmed Issue #6 boundary/bookkeeping SHA distinction is not explicit
```

## Verdict

`NEEDS_CANONICAL_PROCESS_HARDENING` — the plan's scientific/implementation
content is outside this lane. Before execution approval, the repository
process must make child preflight and main-agent acceptance enforceable, and
the Issue #6 receipt/one-plan/verifier evidence must be made explicit in the
Issue #7 execution-review record. The minimum canonical change is a focused
`SUBAGENT_LANE_PROTOCOL.md` hardening; no production implementation is
authorized.

## Final handoff fields (to be completed after commit)

- Candidate files changed: this memo only.
- Candidate head SHA: `005aa51c8f91c61e68074b0f89170f7dba95b2c2` before this
  metadata amendment; final memo commit is reported in the compact handoff.
- Memo commit SHA: final amended commit reported in the compact handoff.
