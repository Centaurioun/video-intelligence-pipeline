# Permanent V2 multi-instance dispatch restoration specification

Status: proposal only. This file records a minimum operational correction; it does not install app settings or amend existing governing contracts. Logical Portfolio remains `vip-v2-execution-portfolio-20261009-v1`. The 28-node Atlas v0.4 DAG and its adopted/approved status remain authoritative; no duplicate Portfolio or historical Root replay is permitted.

## Exact gaps

1. **Configuration/routing:** current policy requests fresh top-level Codex roots and parallel portfolio work but lacks a concrete Codex App dispatch recipe and a hard guard against silently substituting `spawn_agent`.
2. **Durable lifecycle state:** no current Portfolio peer registry was observed binding Portfolio/DAG node, Goal/lane, thread/turn ID, dispatch mechanism, model-resolution evidence, exact branch/base, ownership, lease, state cursor and receipt path.
3. **Scheduler:** no persistent dispatch daemon, cross-session wake or automatic rolling refill was observed. A live Controller must perform dispatch and monitor/refill using app tools. Automation remains a separate, unproven application capability.
4. **Lifecycle proof:** native `fork_thread` worked; project-bound `create_thread` argument shape failed; effective model attestation, task-specific worktree creation, B terminal state and rolling refill remain unobserved.
5. **Authority:** synthetic Task 1–5 acceptance and adopted Task 4/5 governance are not implementation grants. Each lane must pass exact grant, interface and source-base checks before dispatch.

## Files and settings requiring an approved change

- `AGENTS.md`: add the normative native-root dispatch and no-silent-fallback invariant. Proposal text appears in the patch proposal document; not applied here.
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`: add mandatory launch checks and native peer lifecycle steps. Proposal text appears in the patch proposal document; not applied here.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`: add native Codex adapter contract, durable peer-state schema, dispatch error handling and scheduling-vs-manual-continuation distinction. Requires contract-change authorization.
- New checked-in V2 Goal template under `docs/goals/` plus a versioned Portfolio launch packet under `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/`: exact insertion text is proposed below; no such adopted native dispatch template/manifest was observed. Creation/adoption requires owner approval. Do not overwrite historical Goal packets.
- Codex app/harness: verify/fix `create_thread` argument schema if that route is desired; expose or document effective model evidence and any supported project/worktree binding. Current `fork_thread` is the observed working creation path. No configuration screen or external dispatcher was changed or confirmed in this diagnostic.

## Proposed Portfolio peer-state record

Version the manifest and append event records rather than overwriting history. For each lane record: `portfolio_id`, `atlas_version`, `dag_node_id`, `goal_id`, `lane_id`, `run_id`, `dispatch_tool`, `thread_id`, `turn_id`, `source_thread_id`, `project_id`, `created_at`, `started_at`, `model_requested`, `model_effective_evidence`, `reasoning_requested`, `branch`, `worktree`, `base_sha`, `owned_paths`, `permitted_operations`, `consumed_fingerprints`, `resource_class`, `lease_id`, `last_cursor`, `state`, `terminal_disposition`, `handoff_path`, `head_sha`, `changed_paths`, `test_entrypoints`, `open_problem_ids`, `stale_reason`, and `review_disposition`.

The peer’s first instruction must include an absolute repository/worktree path, exact base, exclusive paths, mode, safe commands, forbidden operations and durable state path. Never assume a newly created thread inherits useful repository cwd, project binding, permissions, Goal instructions or model settings.

## Reusable dispatch and lifecycle contract

1. Resolve the existing Portfolio and authoritative Atlas/DAG. Read current repository and resource/authority contracts. Bind fresh `origin/main`, execution/source ref, source-base SHA, task receipts and consumed interface fingerprints; preserve dirty shared state.
2. Compute READY from DAG dependencies, exact grants, accepted fingerprints and stale-base rules. Record BLOCKED and PENDING separately from READY. Dispatch all independent READY work allowed by exclusive ownership and resource leases; do not create filler work.
3. For each peer, preallocate unique lane/run identity, exclusive path ownership, task-specific branch/worktree from the exact base, base verifier, safe test list, resource lease and durable state path. Do not grant source writes until authority checks pass.
4. Select a verified native app mechanism. Current evidence supports native `fork_thread` followed by `send_message_to_thread`; project-bound `create_thread` must not be relied on until its argument contract is fixed and verified. Pass complete launch packet in the first actionable message. If tool permits model/reasoning override, specify resolved Luna/medium and capture effective evidence when exposed. Otherwise stop for a supported resolution path; never silently change family.
5. Start all dependency-safe peers without awaiting another peer’s completion. Save each returned thread ID and turn ID immediately in Portfolio state. Verify distinct live IDs/turns and overlap. A failed/ambiguous dispatch is reconciled by inventory before retry to avoid duplicates.
6. Monitor with asynchronous `wait_threads` using cursors, not repeated transcript polling. On progress or terminal state, independently `read_thread` and verify the durable lane receipt/commit. Thread completion alone is not acceptance.
7. On terminal result, check exact branch/base, owned paths, contract fingerprints, tests, open Problems and handoff path; mark explicit `ACCEPTED`, `REPAIR`, `STALE_IN_FLIGHT`, `BLOCKED`, or `REJECTED`. Preserve receipts. Close only when supported; otherwise mark terminal/inactive and do not reuse.
8. Recompute READY after each disposition; allocate released lease and refill immediately when useful work is authorized. Do not claim refill unless a newly READY node is actually launched into a vacated slot. If the controller ends, no automatic background scheduler is implied.
9. Route accepted candidates through one non-main integration owner/branch. Independent review can run asynchronously when authorized. Recheck source/main freshness before integration; stale descendants require exact rebind. Main integration remains separate authority.
10. Report every observed peer/turn ID, dispatch result, overlap interval, lifecycle state, durable handoff, model evidence, refill state, blockers and remote branch/SHA. Explicitly mark unobserved capabilities.

## Native dispatch unavailable or failed

First reconcile live app inventory and tool response to determine whether a thread may already have been created. If native peer creation remains unavailable, report `BLOCKED`; do not replace a peer with `spawn_agent` while claiming native support. The bounded fallback, only when independently authorized and supported by the harness, is an owner/controller manually launching separate top-level Codex tasks from complete, identical-format launch packets and recording their returned thread IDs. This is independent manual dispatch, not autonomous spawning or automatic scheduling. If no such app flow is exposed, wait for the user to launch instances and provide their IDs; no API or permission bypass is allowed.

## Work status

- **Executable now:** read-only diagnosis and documentation on the authorized isolated branch; two native read-only peers were actually verified in overlap.
- **Blocked future chapters:** native Base Task 4 source/tests, Task 5 source/tests, model/device/media/runtime work, Task 0/Gate B, Gate promotion and canonical integration remain governed by their own grants/dependencies. Dispatch capability does not unlock them.
- **Automatic operation:** no persistent scheduler or cross-session start is evidenced. Current operation is controller-driven. Fully automatic rolling dispatch requires a supported persistent scheduler/harness, explicit owner authorization, durable project-bound state and an observed end-to-end acceptance run.
