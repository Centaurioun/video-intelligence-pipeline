# Native parallel Codex dispatch handoff

Scope: the active successor Goal's read-only native dispatch evidence and reusable operating procedure. This does not grant a task write lease or change Atlas readiness.

## Verified tools and project

`list_projects` currently returns Video Intelligence Pipeline as project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, a local Git repository. Use the current Codex App `mcp__codex_app__create_thread` schema, with `list_threads`, `send_message_to_thread`, `wait_threads`, `read_thread`, and `get_worktree_creation_status` for lifecycle as applicable. Native fresh roots are Codex App threads; `spawn_agent` is an in-process subagent and is not counted as a native root.

Observed creation shape:

```json
{
  "prompt": "Self-contained first-turn packet; strictly read-only until binding is verified",
  "target": {
    "type": "project",
    "projectId": "1c15c3b9-5df2-46fb-9d3b-285b8c2189ee",
    "environment": {
      "type": "worktree",
      "startingState": {
        "type": "branch",
        "branchName": "codex/unique-non-main-lane"
      }
    }
  },
  "model": "gpt-6-luna",
  "thinking": "medium",
  "title": "Short task-specific title"
}
```

Only schema-supported fields are used. The first turn starts during creation, so its packet must prohibit writes and require it to verify the project, CWD, worktree/gitdir, branch or detached state, HEAD/tree, cleanliness, base, contracts, lease and exclusive ownership before reporting findings. If creation returns `clientThreadId`, resolve it through `list_threads`; do not pass the client key to thread APIs. If a worktree setup operation returns an operation ID, inspect `get_worktree_creation_status` until it resolves. Reconcile ambiguous creation against `list_threads` before any retry.

## Parallel launch, admission and collection

1. Choose distinct, dependency-safe tasks and exact non-main base refs. Assign exclusive path/resource domains and use the repository's frozen model/reasoning policy.
2. Create all eligible native roots before waiting. Calls may be issued together; do not create one, await completion, then create its independent peer.
3. Keep the first turn read-only. Check actual returned worktree metadata and verify Git identity locally. The requested branch is not proof that the returned worktree checked it out.
4. If the worktree is detached or otherwise mismatched, keep it read-only. Only use the repository-authorized serialized branch-binding procedure when write authority and ownership have been verified; then recheck exact base and cleanliness before a separate bounded write turn via `send_message_to_thread`.
5. Observe active overlap with `wait_threads` across the roots, then independently retrieve completed evidence using `read_thread`. Verify handoff commits, tests, reviews, ownership, and stale-base conditions before integration. Refill only with newly READY work.
6. Store aggregate overlap evidence in the Goal/milestone handoff. Do not treat a thread count, matching blobs, or a read-only overlap as parallel BUILD evidence. Preserve `NOT_OBSERVED` for fields the wrapper does not expose.

## Live measured example

On 2026-10-14 the Coordinator issued two `create_thread` calls concurrently with `Promise.allSettled`, both against base `2bd4e228c88426f485303d876eb5fe7c8ff7f7e2` / tree `84c08273d5a9a47c7114c6083d5e276049efaeac`:

| Task | Native thread | Turn | Worktree | Result |
|---|---|---|---|---|
| H3-A05 admission evidence audit | `01a139d5-19a8-7821-9f91-fc7d5b82b0a6` | `01a139d5-38ed-7e72-b4d1-b3c85d955673` | `/Users/yusuf/.codex/worktrees/04f5/video-intelligence-pipeline` | Read-only; current admission not established |
| H3-B05 exact lineage reconciliation | `01a139d5-19a8-7821-9f91-fc6cac3de62e` | `01a139d5-3840-79e3-a855-ce5fefdeabde` | `/Users/yusuf/.codex/worktrees/68bb/video-intelligence-pipeline` | Read-only; current candidate remains inadmissible |

Both turns started at `1791971637` and were observed `inProgress`. A05 completed at `1791971708`; B05 at `1791971757`: 71 seconds of measured overlap. Both returned distinct worktrees, distinct gitdirs, expected clean exact base/tree, but were **detached**, although their requested branch refs existed. No write authorization followed. H4 subagents created: none; there was no independent subtask needing one. This proves concurrent native read-only execution for these two roots, not concurrent BUILD.

The prior coordinator's read-only knowledge-transfer response is thread `01a132db-804e-7e32-b430-8c2756c7c425`, turn `01a139a8-fa9f-73a1-9d8e-ebaffb8117a2`. Earlier four-root overlap and limitations are recorded at `docs/agent-runs/run-20261014-vipv2-atlas-autonomous-parallel-engineering/native-parallel-orchestration-handoff-20261014.md` and in the successor ledger. Wrapper-hidden session/effective-model metadata remains `NOT_OBSERVED`.

## Current frontier consequence

The A05 audit found no current overlay, accepted A04 dependency, verifier-profile review, valid A05 task lease, or ownership/resume handoff; its preserved dirty worktree was untouched. The B05 audit confirmed the operative Atlas/core and overlay are v1.0.1 / `overlay-successor-002`; v1.0.5 commit `840378aeaa54f01b9548d7ffe8abc55a3e39ad87` is not adopted. The reviewed `0e3f1763ed6973bfb867934635f56dec6b555342` descends from pinned B04 but does not descend from v1.0.5 core. Satisfying that exact ancestry would import a 109-commit history segment containing unrelated history; no authorized exception is evidenced. Neither audit changed readiness; there are no write-authorized native roots from this dispatch.
