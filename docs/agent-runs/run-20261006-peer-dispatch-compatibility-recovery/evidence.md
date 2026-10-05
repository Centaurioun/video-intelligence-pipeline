# Peer Dispatch Compatibility Recovery Evidence

**Date:** 2026-10-06
**Status:** VERIFIED_RUNTIME_PATTERN

## Failure pattern

Area E recorded five project/worktree `mcp__codex_app__create_thread` attempts returning exactly:

`create_thread received invalid arguments.`

No thread/clientThreadId/operationId was returned.

## Working comparison

B-AUX durable evidence shows the same project-bound failure class and a successful recovery:

- `.orchestration/area-control/B-AUX/ledger/tasks/B-AUX-MANIFEST-V2-T4-20261005.json`
  - `project_bound_create_thread_attempts = REJECTED_INVALID_ARGUMENTS`
  - recovery = projectless top-level thread with explicit isolated local project worktree/task packet.
- `.orchestration/area-control/B-AUX/ledger/tasks/B-AUX-F4R-REVIEW-20261006.json`
- `.orchestration/area-control/B-AUX/ledger/tasks/B-AUX-F4R-VERIFY-20261006.json`
  - successful real thread IDs;
  - `initial_create_thread_model_override = OMITTED`;
  - corrective follow-up requested `gpt-6-luna`;
  - corrective follow-up reasoning `medium`;
  - effective routing remained separately `NOT_OBSERVED`.

## Root-cause classification

The evidence supports a wrapper/invocation compatibility problem, not absence of peer-thread capability.

Specifically, project-bound creation and/or creation-time explicit routing arguments are rejected by this wrapper path, while projectless top-level creation followed by corrective routing has succeeded in the same repository/runtime family.

## Safety rule

The initial projectless thread must be bootstrap-only and perform no substantial work before corrective Luna Medium routing is sent.

If corrective routing cannot be sent, keep the peer inert and fail closed.
