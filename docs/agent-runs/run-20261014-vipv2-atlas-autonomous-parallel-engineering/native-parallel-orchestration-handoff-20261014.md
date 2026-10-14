# Native Codex Parallel Orchestration Handoff — 2026-10-14

## Verified environment and thread creation

- `list_projects` currently resolves **Video Intelligence Pipeline** to project ID `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, path `/Users/yusuf/Repos/video-intelligence-pipeline`, local Git project.
- The successfully executed native creation calls in this Goal used `mcp__codex_app__create_thread` with project target `{type:"project", projectId:"1c15c3b9-5df2-46fb-9d3b-285b8c2189ee", environment:{type:"worktree"}}`, self-contained `prompt`, and requested `model:"gpt-6-luna", thinking:"medium"`. Do not omit `target.type`; three such attempts in the current continuation returned `create_thread received invalid arguments` and did not create reported threads.
- The verified calls created fresh H3-A02 `01a1399d-c087-7341-a364-252c6d2a655b` and H3-B04 `01a1399d-cda7-77c1-aa3c-b26cd976475d` roots. Their native worktrees were `/Users/yusuf/.codex/worktrees/f8a2/video-intelligence-pipeline` and `/Users/yusuf/.codex/worktrees/d6a3/video-intelligence-pipeline`; both ran read-only preflight at `49da45ed22eaa9e033b28a1882f3bf111a4576e0` / tree `b81f7cc71188fa8979eca5dd6c3aa651f38ae710`.
- The app may return `clientThreadId` while setup is pending. Resolve it to a real thread ID with `list_threads`; never pass a client key to `send_message_to_thread`, `wait_threads`, or `read_thread`. A prior target with `startingState` was observed to produce a detached worktree, so verify actual branch/HEAD/tree/cleanliness; bind a unique branch inside the isolated worktree only after the base and ownership checks pass.

## Two-phase admission and concurrent launch

1. Resolve current project identity with `list_projects`. Check current Atlas/dependency/authorization/path ownership and prepare one self-contained first-turn packet per independent root.
2. Create the native project worktree roots independently, with exact base and branch specified when supported. Issue all independent `create_thread` calls before waiting on any root. Record the returned native IDs or pending client keys.
3. Use `list_threads` to resolve pending setup and inspect status/CWD. Use `read_thread` to verify each root's first-turn preflight: project, actual worktree, Git common dir, branch, HEAD/tree/parents, clean state, task grant, owned paths, and resource lease.
4. Keep phase 1 read-only. Send a distinct phase-2 `send_message_to_thread` write packet only after that root passes exact admission. A stale/detached/mismatched root remains read-only; do not infer write eligibility from a requested branch or historical READY label.
5. Start eligible independent phase-2 turns before waiting. Monitor known native IDs with one bounded `wait_threads` call over multiple targets; use `read_thread` for details. Refill only when a real dependency becomes READY and its exclusive path/resource lease is free.
6. Verify reported commits and changed paths directly in the owning worktree/repository; confirm tests and review are bound to the exact candidate. Persist a compact receipt before treating work as durable. Close/archive only after handoff and disposition; whether automatic close was available for the historical lanes is `NOT_OBSERVED`.

## Actual overlap evidence and limits

- In this Goal, A02 started at `1791968003` and completed at `1791968029`; B04 started at `1791968007` and completed at `1791968044`. The measured overlap was 22 seconds. Both turns were read-only preflights; this proves simultaneous native execution, not implementation.
- The prior Coordinator independently reported A05 active while B05 performed independent review and test verification. This supports useful overlap across two distinct lanes, not four simultaneous implementation workers. Historical details are in the previous Coordinator reply, turn `01a139a8-fa9f-73a1-9d8e-ebaffb8117a2`; B05/A03 receipts are `.orchestration/remaining-work/runs/H3-B05/reviews/materialized-candidate-review-20261014-001.json` and `.orchestration/remaining-work/runs/H3-A03/reviews/exact-candidate-materialization-review-20261014.json` in their candidate lineage.
- A03/A05/B05/E02/F01/F03 reconciliation in the current Goal left no generally admitted H3 root at that checkpoint. The separately owner-authorized bounded E02 concurrency/fork-race repair is being continued on its own exact-base lane; it does not authorize human authority-evidence implementation or provider activation.
- No H4 subagents are counted in native-root concurrency here. No automatic scheduler, guaranteed named-branch creation, effective model observation for every root, or automatic thread closure is claimed. Review effective model only when positive tool evidence exists.
- The previous Coordinator could not recover its own original `create_thread` call transcripts; those exact historical arguments remain `NOT_OBSERVED`. The current argument shape above is confirmed from this Goal's actual tool-call record and successful executions.

## Failure recovery

- On `Unknown projectId` or generic argument rejection, re-read current project inventory and the current tool schema; check that `target.type:"project"` is present. Do not retry blindly with alternate identities.
- For a pending/ambiguous create result, inspect inventory before retrying. Do not create a duplicate while the first outcome is unresolved.
- For detached or unexpected worktree state, stop writes, record the exact path/HEAD/tree/branch, verify branch uniqueness and clean state, then rebind only if the same base and exclusive ownership still hold.
- When admission fails, report the specific dependency, grant, base, ownership, or lease blocker and keep other independent READY lanes running. Do not manufacture tasks to fill slots.
