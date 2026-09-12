# Issue 9 recovery — process-integrity lane

## Identity and preflight

```text
run_id=run-20260912-issue9-recovery
lane_id=process-integrity
task=Audit why T00/T01 candidate implementation and Issue #9 ledger were not integrated into canonical main; propose minimal process correction
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue10-recovery/process-integrity
branch=agent/run-20260912-issue9-recovery/process-integrity
base_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
head_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue9-recovery/lanes/process-integrity.md
```

The lane is isolated from canonical `main`; the observed starting SHA exactly
matches the assigned base. No source, schema, test, configuration, ledger, or
third-party file was edited by this lane.

## Evidence inspected

- `docs/audits/ISSUE9_RECOVERY_AND_T01_UNBLOCK_TASK.md` (recovery authority and
  the required main-agent-only integration/end-sync obligations).
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` (candidate disposition,
  durable memo, canonical integration, and acceptance/closure requirements).
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md` (canonical `main` is the
  synchronization target; lane branches are not the remote durability
  surface).
- The complete Issue #9 lane memos under
  `docs/agent-runs/run-20260912-issue9/lanes/`.
- The Issue #9 ledger on `codex/issue9-gate0` at commit `332532e`.
- Canonical `main`/`origin/main` history, refs, worktree list, and reflogs.

## Observed state

The candidate commits and ledger are recoverable locally, but they are not
ancestors of canonical `main`:

| Surface | Candidate/local evidence | Canonical `main` evidence |
|---|---|---|
| T00 implementation | `85fde9a` and fix `14f4e9e` on the Issue #9 lane history; equivalent candidate refs `agent/issue9-gate0-20260912/T00-config` | `git merge-base --is-ancestor 14f4e9e main` fails; no `config/gate0/`, `src/gate0/`, or `tests/gate0/` paths in `main` at `594fa19` |
| T01 implementation | `06776ef`, `fa1c7e2`, and `970a3ad` on `codex/issue9-gate0` | `git merge-base --is-ancestor 970a3ad main` fails; no T01 implementation surfaces in `main` |
| Issue #9 ledger | `docs/agent-runs/run-20260912-issue9/ledger.md` exists on `codex/issue9-gate0` at `332532e` | absent from canonical `main` at `594fa19` |
| Review evidence | `T00-rereview.md`, `T01-rereview.md`, and `T01-finalreview.md` are in `main` | Review memos were cherry-picked/committed on `main`, while production candidates were not |

The Issue #9 ledger's statements such as “T00 handoff: INTEGRATED” and “T01
fix candidate integrated” describe integration into the `codex/issue9-gate0`
task branch, not canonical `main`. The branch is six commits ahead and twenty
paths differ from `main` at the recovery base (`git rev-list --left-right
--count main...codex/issue9-gate0` reports `6 20`). Its history contains the
candidate implementation commits in sequence, but no merge or fast-forward
from that branch into canonical `main` occurred.

The main reflog shows the relevant boundary: canonical `main` received review
and adjudication documentation through `44dafe3`, then the recovery task and
goal-template commits (`f58b690`, `594fa19`). The candidate commits never
appear in the canonical main first-parent history. The current `main` and
`origin/main` are equal at `594fa19`; this is a synchronized absence, not
evidence that the implementation was integrated and later merely hidden.

## Root cause

The recovery is a process/integration-boundary failure, not a lost-object
failure. The Issue #9 execution lane used `codex/issue9-gate0` as the working
integration branch and recorded candidate commits as “integrated” there, but
the main-agent canonical integration step was never completed. Review memos
were separately committed to canonical `main`, which made review evidence
visible while leaving the reviewed implementation and the authoritative run
ledger on the task branch only.

This violated the repository contract in three coupled ways:

1. A candidate disposition was treated as acceptance without checking that the
   candidate head (and authorized paths) was an ancestor of canonical `main`.
2. The run ledger was allowed to remain only on the working task branch even
   though it is the durable canonical record owned by the main agent.
3. The end-of-turn sync/verification boundary did not include a path/ancestry
   assertion proving that the claimed T00/T01 production and test surfaces
   existed on canonical `main` before the success/continuation claim.

The existing lane and main-agent protocols already state the intended rule;
the missing control was a deterministic acceptance check at the point where
the ledger used the word `INTEGRATED`.

## Minimal process correction

Add one mandatory canonical-integration receipt gate to the Issue #9 recovery
ledger and future Gate-0 implementation ledgers:

1. After each candidate disposition, record the candidate commit, canonical
   `main` head before integration, resulting canonical `main` head, and the
   exact authorized changed-path list.
2. Do not write `INTEGRATED` until all of these checks pass on canonical `main`:

   ```bash
   git merge-base --is-ancestor <candidate_head> main
   git diff --name-only <canonical_base> main
   test -e docs/agent-runs/<run_id>/ledger.md
   # plus task-specific required production/config/schema/test paths
   ```

3. Commit the candidate acceptance and the run-ledger update on canonical
   `main` in one main-agent-owned checkpoint (or in an explicitly linked
   checkpoint pair), then run the normal fetch, non-force push, and
   `bash scripts/verify-workspace.sh --require-pushed` end gate.
4. Use `CANDIDATE_LOCAL`/`PARKED` while a candidate exists only on a lane or
   task branch. Reserve `INTEGRATED` for the verified canonical state. The
   main agent must explicitly disposition a child as `INTEGRATED`, `REJECTED`,
   or `PARKED` before closing it.
5. Add a final issue-specific assertion that the canonical required surface
   exists and is tracked (`git ls-tree -r --name-only main`), so a synchronized
   but incomplete remote cannot satisfy the task's completion claim.

This is intentionally a process check, not a new product/runtime feature. It
does not require modifying third-party code, widening Gate 0, or changing the
T01 contract. It prevents a future “review memos on main, implementation on a
side branch” split and makes recovery decisions auditable from the ledger and
canonical commit history alone.

## Findings and disposition recommendation

- **P0 / load-bearing:** Issue #9's “INTEGRATED” terminology was not tied to
  canonical `main` ancestry. Correct by replaying candidate recovery through
  main-agent-only canonical integration and recording explicit ancestry/path
  receipts.
- **P1:** The ledger and implementation were separate durability surfaces.
  Restore the ledger on canonical `main` before accepting any recovered
  candidate; keep the full candidate ledger on the recovery branch as
  provenance.
- **P1:** T00 was marked complete despite a parked pytest environment gap,
  and T01 was correctly marked `NEEDS_WORK` by the final review. No T02
  continuation should be inferred from either branch. The environment gate and
  fresh pytest evidence remain independent acceptance conditions.
- **NOT_OBSERVED:** This lane did not inspect remote hosting audit logs or
  GitHub Issue #9 UI activity; local refs, reflogs, commit ancestry, and trees
  are sufficient to establish the canonical absence and the recoverable local
  candidates.

## Commands and observed results

- `git status --short --branch`, `git rev-parse HEAD`: clean lane at expected
  branch/base (`594fa19`).
- `git worktree list`: dedicated recovery worktrees exist; this lane is the
  assigned isolated path.
- `git log --first-parent codex/issue9-gate0`: candidate implementation and
  ledger commits are present in the task branch history.
- `git merge-base --is-ancestor <candidate> main`: false for `85fde9a`,
  `14f4e9e`, `06776ef`, and `970a3ad`.
- `git ls-tree -r --name-only main`: no `src/gate0/`, `schemas/gate0/`,
  `config/gate0/`, `tests/gate0/`, requirements lock, or Issue #9 ledger.
- `git rev-list --left-right --count main...codex/issue9-gate0`: `6 20`.
- `git rev-list --left-right --count main...origin/main`: `0 0`.
- `git stash list`: empty; no stash evidence is needed for this finding.

## Verdict

`COMPLETE — PROCESS_INTEGRITY_RECOVERY_REQUIRED`: candidate objects and the
Issue #9 ledger are recoverable locally; the failure was omission of
main-agent-only canonical integration and its ancestry/path acceptance gate.
The minimal correction is to make canonical ancestry, required-path presence,
ledger presence, and pushed-state evidence prerequisites for the `INTEGRATED`
label and for downstream task resumption.

