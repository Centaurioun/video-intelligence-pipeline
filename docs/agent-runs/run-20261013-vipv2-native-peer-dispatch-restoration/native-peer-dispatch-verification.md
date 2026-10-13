# Native peer and fresh-thread verification (updated)

Scope: read-only diagnostics for the existing VIP V2 Portfolio; no Task 4/5 implementation, tests, protected assets, model/device/provider use, environment mutation or canonical-main change. Previous native fork test remains valid only for concurrency.

## Historical fork-based concurrency test

The prior diagnostic created two separate native Codex threads with `fork_thread`, assigned them with `send_message_to_thread`, and observed distinct active turns with the same start timestamp. Peer A `01a13316-a3a4-7320-a484-b776ba21fbd3` completed; Peer B `01a13316-a7cc-74a0-bbcd-0e4cb19463b7` also completed and is now independently confirmed idle from its final turn. Both used `/Users/yusuf/Repos/video-intelligence-pipeline`; Peer B observed branch `integration/h3-a07-verified-adoption-20261005` and HEAD `98ce26c71cb0776027a3431d18df27bedcb3ffff`. These are branches of Coordinator context: session-root identity/history isolation were not proven. Keep `NATIVE_PEER_CONCURRENCY=VERIFIED`; do not treat the fork result as fresh worker evidence.

## Fresh creation attempt

The Codex App tool inventory exposed `mcp__codex_app__create_thread` with this schema: required `prompt` and `target`; project target requires `type:"project"`, `projectId`, and `environment` (local or worktree); optional `model`, `thinking`, and `title`. Its docs say project targets require `list_projects` first; local repo project ID is `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`. The request below used the smallest project-bound target shape and the repository-required model/reasoning settings; no unlisted args were passed:

```json
{
  "prompt": "[self-contained read-only diagnostic: report own observed context; read five named docs if available; no edits/tests/ref changes; do not create threads/agents/goals]",
  "target": {
    "type": "project",
    "projectId": "1c15c3b9-5df2-46fb-9d3b-285b8c2189ee",
    "environment": {"type": "local"}
  },
  "model": "gpt-6-luna",
  "thinking": "medium",
  "title": "VIP V2 Fresh Thread Context Diagnostic"
}
```

`create_thread` returned thread ID `01a13335-5344-70d2-b06b-6a0df6af6be9`, host `local`. `list_threads` showed kind `codex`, status active, project ID above, cwd `/Users/yusuf/Repos/video-intelligence-pipeline`, and the requested title. Its first turn was `01a13335-5606-7752-815a-0df2ab394478`, started at `1791860495`, completed at `1791860505` (9,584 ms); `wait_threads` observed completed/idle and `read_thread` independently retrieved the final report.

The child observed branch `integration/h3-a07-verified-adoption-20261005`, HEAD `98ce26c71cb0776027a3431d18df27bedcb3ffff`, existing dirty state and root `AGENTS.md`. It found the five documents absent because the app wrapper bound the saved project’s local checkout, not the separate diagnostic branch/worktree. It made no changes. Its own history contains only the initial diagnostic request and its own turn; no Coordinator transcript appears. This verifies no inherited conversational turns in the exposed thread history. It does not verify App Server session metadata or full serialized context outside saved turns.

| Capture | Result |
|---|---|
| Actual fresh thread | `01a13335-5344-70d2-b06b-6a0df6af6be9` |
| Session-root ID | `NOT_OBSERVED`; wrapper response omits `thread.sessionId`. |
| `forkedFromId` | `NOT_OBSERVED`; wrapper response omits this App Server field. Creation was via `create_thread`, not fork. |
| Project/cwd | **VERIFIED**; VIP saved project ID and expected repository path shown in live inventory. |
| Exact assigned diagnostic branch/worktree | **NOT_OBSERVED / not bound**; the thread started in the project’s current shared local checkout and lacked the docs on the named branch. |
| Loaded `instructionSources` | **NOT_OBSERVED**; not exposed by wrapper. Child directly reported observing root `AGENTS.md`. |
| Requested model/reasoning | `gpt-6-luna` / `medium`, sent in request. |
| Effective model/reasoning | **NOT_OBSERVED**; app metadata and thread read do not attest to effective settings. |
| First turn | `01a13335-5606-7752-815a-0df2ab394478`; complete, independently retrieved. |
| History inheritance | **NONE_VERIFIED for saved conversational turns**; only child prompt and child turn appear in its own read record. Session-root metadata unavailable. |

## Acceptance status

| Criterion | Status |
|---|---|
| `NATIVE_PEER_CONCURRENCY` | **VERIFIED_PREVIOUSLY** via two concurrent native forks only. |
| `FRESH_THREAD_CREATION` | **VERIFIED** via current `create_thread` wrapper. |
| `NO_HISTORY_INHERITANCE` | **VERIFIED_FOR_EXPOSED_SAVED_TURNS**; the wrapper-visible thread history contains only this thread's task/turn and no Coordinator turns. Exact session ID and context outside exposed saved history are **NOT_OBSERVED**. |
| `PROJECT_CWD_BINDING` | **VERIFIED** for project and repository cwd; named branch/worktree assignment was not verified. |
| `EFFECTIVE_MODEL_EVIDENCE` | **NOT_OBSERVED**; only requested model/reasoning captured. |
| `FRESH_THREAD_LIFECYCLE` | **VERIFIED** for create → first turn → complete/idle → independent `read_thread`. |
| `DURABLE_PEER_REGISTRY` | **NOT_IMPLEMENTED**; proposed schema only. |
| `CONTROLLER_DRIVEN_REFILL` | **NOT_OBSERVED**; no newly READY third node was launched. |
| `PERSISTENT_AUTONOMOUS_SCHEDULER` | **NOT_OBSERVED**; `wait_threads` is a Controller-driven wait. |
| `PERMANENT_TEMPLATE_REVIEW` | **ACCEPT** for immutable candidate `d614847e034b8d57e7d10ebf03cfeaa869be4185`. Independent read-only `Code Reviewer` lane `fresh_thread_doc_review2` approved the five-file candidate after verifying the history label is scoped to wrapper-exposed saved turns and all capability distinctions remain accurate. The earlier candidate `7cda7234f8e22582ada7e1dba34fe0b084f079f3` received **REVISE** for the contradictory `NONE_VERIFIED` label; corrected here. |

No second fresh-thread diagnostic task was created. No App Server process/RPC was attempted; current exposed tools contain no App Server transport interface. No Agents API session or webhook was created.
