# Main-Agent Local/Remote Synchronization Protocol

**Status:** repository process contract for Codex main-agent turns  
**Scope:** canonical repository synchronization only; this document does not authorize product implementation, real-media execution, provider calls, or later gates.

## 1. Purpose and sync target

For every **repo-working main-agent turn**, the canonical local checkout and `origin/main` must be synchronized at both boundaries: **before substantive work begins** and **before the main agent ends the turn**.

The synchronization target is the canonical `main` worktree/branch. Subagent lane branches are governed by `SUBAGENT_LANE_PROTOCOL.md` and are local by default; they are not pushed merely to satisfy this protocol.

"Synchronize" means safe convergence with provenance preserved. It never means discarding, overwriting, force-pushing, auto-stashing, or silently merging unknown work.

## 2. Non-destructive rules

The main agent MUST NOT use synchronization as permission to:

- `git reset --hard`, `git clean`, force-push, or destructive checkout;
- auto-stash or drop user/pre-existing changes;
- auto-add untracked files;
- automatically merge or rebase a diverged `main`;
- delete subagent branches/worktrees before lane evidence/disposition is durable;
- push remote per-agent branches unless the user explicitly authorizes that policy.

Pre-existing untracked files are preserved. Tracked dirty state must be attributed before any operation that could conflict with it.

## 3. Start-of-turn synchronization gate

Before reading the task deeply, spawning children, editing canonical files, or making planning/implementation decisions, the main agent must:

1. identify the repository root, current branch, local `HEAD`, and working-tree state;
2. record pre-existing tracked/untracked changes without modifying them;
3. run `git fetch --prune origin`;
4. compare local `main` with `origin/main` using ancestry/ahead-behind information;
5. converge only when the operation is provably non-destructive.

A typical observation sequence is:

```bash
git rev-parse --show-toplevel
git branch --show-current
git status --short
git rev-parse HEAD
git fetch --prune origin
git rev-parse origin/main
git rev-list --left-right --count HEAD...origin/main
```

Required disposition:

- **equal:** proceed;
- **behind-only + compatible working tree:** fast-forward only (`git merge --ff-only origin/main` or equivalent);
- **ahead-only:** inspect the unpushed commits. Push only when they are known canonical main-agent commits, are within current authority, and required pre-push checks pass; otherwise stop and surface the unsynchronized state;
- **diverged:** do not auto-merge/rebase. Stop with `SYNC_BLOCKED_DIVERGED` and preserve both sides;
- **tracked dirty state that makes convergence unsafe:** do not stash/reset. Stop with `SYNC_BLOCKED_DIRTY` after identifying ownership as far as possible;
- **fetch/network/auth failure:** do not claim synchronization. Record `SYNC_BLOCKED_REMOTE_UNOBSERVED`.

No subagent may be spawned until the main agent has recorded the exact synchronized base SHA or an explicit synchronization blocker.

## 4. During-turn remote-race rule

A successful start sync does not guarantee the remote remains unchanged. Before any push, the main agent fetches again and checks that the intended push remains a fast-forward from the current `origin/main`.

If remote `main` advanced during the turn, do not overwrite it and do not force-push. Re-evaluate the new commits and reconcile only through a safe, explicit integration step. If that cannot be completed within current authority, persist current work and end with `SYNC_BLOCKED_REMOTE_ADVANCED`.

## 5. End-of-turn synchronization gate

Before the main agent sends its final response for any repo-working turn:

1. finish or explicitly park active subagent lanes; preserve lane memos and dispositions;
2. ensure the working tree contains only authorized current-turn changes plus preserved pre-existing user state;
3. run the repository's required pre-push verifier, secret audit, and task-specific checks;
4. commit only the authorized tracked changes with a scoped message;
5. `git fetch --prune origin` again;
6. confirm the push will be fast-forward and that no unknown remote advancement is being overwritten;
7. push canonical `main` without force;
8. fetch/compare again and require local `HEAD == origin/main`;
9. run the pushed-state verifier (including `bash scripts/verify-workspace.sh --require-pushed` when applicable);
10. report the final local/remote SHA equality or an explicit synchronization blocker.

A **read-only turn** still performs the end boundary fetch/compare. If local `main` is safely behind-only, fast-forward it before ending. If nothing changed and both SHAs are equal, no commit or push is created.

## 6. Completion semantics

A repo-working main-agent turn may end in one of two states:

- `SYNCED`: local canonical `main` and `origin/main` are observed equal after final verification; or
- `SYNC_BLOCKED_<reason>`: synchronization could not be completed safely. The agent preserves all work/evidence, reports local/remote SHAs when observable, and does not claim a clean completion.

The main agent must not say "pushed", "synced", "remote updated", or equivalent without fresh post-push/final-boundary evidence.

## 7. Relationship to subagent lanes and context durability

Subagents write durable lane evidence on isolated local branches/worktrees and return compact pointer handoffs. Their local branches do not need remote synchronization. The main agent integrates accepted work into canonical `main`; **that integration is what the start/end sync protocol makes durable on the remote**.

This keeps context-efficient agent work and remote durability separate:

`subagent local lane → durable memo/commit → compact handoff → main integration → verified canonical push → local/remote SHA equality`

## 8. Recovery after interruption or compaction

After a crash, fresh Codex instance, or context compaction, the next main-agent turn begins with the start-of-turn synchronization gate before trusting prior chat state. Recover task state from the repository, governing issue, run ledger/lane memos, and git SHAs.

If a previous turn ended with `SYNC_BLOCKED_*`, resolve that blocker before new canonical work unless the user's new instruction explicitly changes priorities.

## 9. Minimal evidence to retain

For substantial tasks, the run ledger or final task report should capture:

- start local SHA / observed remote SHA / start sync disposition;
- pre-existing dirty/untracked state relevant to safety;
- final commit SHA;
- post-push local SHA / remote SHA;
- final sync state (`SYNCED` or blocker);
- verifier/pushed-state result.

This protocol intentionally makes every main-agent repo turn begin and end from a known canonical state without turning synchronization into a destructive automation primitive.

---

## 10. Owner-approved execution-branch durability extension (2026-09-21)

For milestone Goals, synchronization applies to **both**:

1. canonical `main` / `origin/main`; and
2. the active execution branch / its origin counterpart.

Follow
`docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`.

Key extension:

- start by fetching and reconciling any safe local-only execution-branch commits
  so previous progress is remotely visible before new substantive work;
- checkpoint the active execution branch to origin after coherent integration
  batches;
- a blocked terminal state still pushes all safe integrated work before reply;
- before final response, require local execution HEAD == remote execution HEAD
  unless synchronization itself is the reported blocker;
- canonical `main` is verified separately and is not automatically merged.

This extension supersedes this document's earlier implication that remote
durability is satisfied only through canonical-main integration.

