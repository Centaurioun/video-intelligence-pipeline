# Verified repository state at controlled quiescence

Observation time: final remote identity and PR checks are recorded in Draft PR #520; the detailed post-publication receipt remains in the local campaign handoff. Repository root: `/Users/yusuf/Repos/video-intelligence-pipeline`, remote `origin` is the project repository. Local Git object store is shared by its worktrees. These observations were read-only except for the non-destructive `git fetch --prune origin` used for synchronization.

## Canonical and execution refs

| Surface | Ref | Commit | Tree | State |
|---|---|---|---|---|
| Canonical local main | `main` | `61fcf01cdbd24bb9c0d05c9448c9f3eb3b4031e8` | `55aeab58a72c016ac3e5b789b825cb8f1528c56e` | Equal to `origin/main` after fetch; observed advancement from prior `3eed6239...` via merged PR #496; not modified by this campaign |
| Remote canonical main | `origin/main` | `61fcf01cdbd24bb9c0d05c9448c9f3eb3b4031e8` | `55aeab58a72c016ac3e5b789b825cb8f1528c56e` | Observed |
| Active execution branch | `codex/vip07-evidence-first-discovery` | `7c94502fd168e903217728c5e89d5d772d238172` | `a1903b8d9583bc5cca3a1395cfdff9da0dbee2bc` | Equal to its origin ref; root checkout is dirty and preserved |
| Pinned RC03 contribution baseline | commit `24a2211ccfd5e75fc782b35914f704fd3ca90d47` | tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c` | Exact pinned source commit used by these packets; a current moving RC03 branch tip was not separately established |

The primary Owner checkout had pre-existing tracked and untracked dirt. It was not modified, staged, committed or cleaned by this handoff. No files from that dirty checkout were included in the succession branch.

## Campaign worktrees

All listed campaign worktrees were observed clean at their recorded commits. None is removed by this handoff.

| Worktree | Branch / state | HEAD | Tree | Disposition |
|---|---|---|---|---|
| `.../worktrees/comp-i02a` | `codex/comp-i02a-personal-library-identity-registry` | `e1f41b043b684b537605b9bd81bc954fb0f5770e` | `127ee1de38380e1df00bdf8be6facebf020bf49f` | I02A candidate, qualified bounded scope |
| `.../worktrees/comp-i02b1-r01` | `codex/comp-i02b1-r01` | `6aaf7820802f4a2702795a3d8620455f5148736d` | `cd2967652b8f47d9d973a7c3d736f9f2a2cf649c` | corrected I02B1 candidate, qualified bounded scope |
| `.../worktrees/comp-i02b2` | `codex/comp-i02b2-generation-validation` | `d2f6325fd2c5f3ee973df50303998fc4d138fe7b` | `6b1aaabc3eb4c879f50817f356859f95aec7e15b` | latest accepted cumulative foundation; qualified bounded scope |
| `.../worktrees/comp-i02b3-jobs-lifecycle` | `codex/comp-i02b3-jobs-lifecycle` | `fb3f55c32053d8daaaaea2c660c313f120386aa8` | `a0182afabaa8a06108e5625f244f073e14ace941` | committed unqualified candidate; preserve separately |
| `.../worktrees/q06-rc03-24a2211` | detached | `24a2211ccfd5e75fc782b35914f704fd3ca90d47` | `3f1c7ba818cb37867ff4d153a2f0643fa822a26c` | pinned read-only source baseline, historical Q06 lineage |

Current cumulative accepted candidate remains `d2f6325...`, not the I02B3 child. The B3 local commit is not part of the accepted cumulative foundation. The I02A/B1/B2 branches and commit objects are local unless separately verified reachable through a remote; the new succession branch is the planned preservation path for their accepted ancestry. The B3 candidate needs its own safe preservation branch because it is not an ancestor of d2.

## Ownership and running operations

No test or subprocess remains running from I02B3; attempt 0001 terminated with exit 2 and its artifacts are preserved. No campaign code writer is active. The I02A lease was released after commit to independent review. The I02B2 lease file still says `ACTIVE_EXCLUSIVE`, although RUL-019 accepted and qualified its candidate; successor should reconcile this stale lease record before claiming it active. No separate initial B3 lease file was written; the committed B3 worktree is now idle and should be recorded as no active writer. The Q06 worktree is read-only and preserved. During handoff, preserve all these worktrees.

The source-closure review completed read-only. No full worktree inventory outside the campaign-specific paths was needed. Agent review messages are summarized in the portable evidence record; they did not create code commits or writer leases.

## Remote durability state

Remote durability is verified by the branch heads, trees, manifest and direct document retrieval. Draft PR #520 is the remote review surface; the detailed post-publication receipt remains local.
