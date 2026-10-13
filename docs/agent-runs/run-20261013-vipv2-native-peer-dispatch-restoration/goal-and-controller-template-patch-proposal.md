# Goal and Controller correction proposal — fresh threads only

Proposal for separate owner review/adoption. This document is the requested exact insertion; no existing governing file was modified. The source Goal supplied to the Coordinator is a user-pasted attachment and has no checked-in path. Historical issue-specific Goal files remain historical and must not be rewritten. Previous diagnostic insertion that preferred `fork_thread` is superseded by this proposal.

## Exact replacement for the prior “Native Portfolio root dispatch” section

```text
### Native Portfolio dispatch: fresh thread required

Use the existing logical Portfolio `vip-v2-execution-portfolio-20261009-v1` and its adopted Atlas v0.4 DAG. Do not create a Portfolio or replay the historical Root.

FRESH_NATIVE_THREAD_REQUIRED: ordinary independent Portfolio roots/workers MUST be created as fresh native Codex App threads whose saved conversational history does not inherit the Controller transcript. Use the current Codex App `create_thread` tool and its actual exposed schema. A `fork_thread` copies conversation history and is allowed only for explicitly authorized historical-context branching; it MUST NOT be used as routine worker creation. An in-process `spawn_agent` is not a native thread. Never silently switch to forks, subagents, sequential execution, or preflight-only behavior when fresh creation fails.

Separate four launch capabilities: (1) create a fresh thread; (2) start/continue its turns; (3) while a Controller is running, monitor/collect/disposition and refill independent READY work; (4) autonomously schedule work after no Controller turn is active. Verify each independently. Fresh thread creation does not prove a scheduler. `thread/goal/set` changes a thread Goal only; it does not create or dispatch threads.

Before dispatch, bind current canonical/source SHAs, the H0/DAG node, dependencies, exact task grant, accepted consumed fingerprints, exclusive paths, exact project/CWD/worktree and branch, resource lease, and durable receipt path. Resolve a supported concrete Codex LUNA model and medium reasoning per repository policy; record requested and effective evidence separately. The App wrapper's project-local target may use the project's shared current checkout; do not assume it binds an arbitrary branch. Never grant writes unless the exact isolated worktree/base/path binding is verified.

For each READY node, construct a self-contained FIRST TURN packet containing Portfolio/DAG node, run/lane IDs, complete objective/context, absolute repo/worktree path, exact branch and base SHA, consumed contract fingerprints, grant, exclusive path ownership, permissible operations, prohibited operations, safe verification commands, lease, reviewer, stale-base and stop rules, and durable handoff path. No task may depend on Coordinator chat history. Use `create_thread` with the saved project ID returned by `list_projects` and supported environment value. Record returned native thread ID before dispatching the next task. Verify project/cwd, first turn ID, saved history separation, lifecycle and model evidence through fields the actual wrapper exposes; mark hidden fields NOT_OBSERVED.

Dispatch every independent authorized READY node without waiting for peers to finish. Monitor with `wait_threads` cursors; retrieve results independently with `read_thread`; verify Git-backed receipt, exact base/head, owned paths, fingerprints and checks before disposition. After each terminal disposition recompute DAG readiness and immediately refill a vacated slot with a genuinely READY authorized task when one exists. Do not manufacture work to fill slots. Maintain append-only peer/thread/turn/lease/branch/handoff state under the existing Portfolio after that state contract is approved.

On creation error, inspect current wrapper schema and live thread inventory before any retry; prevent duplicate run IDs. If fresh creation remains unavailable, stop BLOCKED. A separately authorized human may manually launch independent top-level Codex App tasks from complete packets; report this as MANUAL_TOP_LEVEL_DISPATCH, not automatic spawning. `spawn_agent` is never the fallback that satisfies this requirement. No automatic background continuation or cross-session scheduler may be claimed without direct evidence.

Independent review, bounded repair, one non-main integration owner and explicit terminal disposition remain required. Canonical-main integration requires separate authority. No thread completion alone accepts work.
```

## Exact proposed insertion for `AGENTS.md`

Insert after the existing item 4 that says fresh top-level Codex sessions / `PARALLEL_PORTFOLIO`:

```text
Fresh-thread invariant: ordinary independent Portfolio workers MUST use a newly created native Codex App thread with an independent first-turn packet and no inherited Coordinator transcript. Use the currently verified `create_thread` wrapper; do not use `fork_thread` except for explicitly authorized conversation-history branching. `spawn_agent` is not a peer-thread substitute. Bind project/CWD/worktree/base, grant, path ownership, consumed fingerprints, model evidence, lease and handoff before writes. Record thread/turn IDs. Validate only fields the active tool schema exposes and preserve NOT_OBSERVED for hidden sessionRoot/fork/instruction/model metadata. Fresh creation, turn lifecycle, live-Controller rolling refill, and persistent background scheduling are separate capabilities; prove each independently. A project-local target does not imply a requested branch/worktree. On error reconcile inventory then stop or use a separately authorized manual top-level launch; never silently downgrade dispatch mode.
```

## Exact proposed insertion for `.orchestration/remaining-work/CONTROLLER_START_HERE.md`

Add to Goal-start checks before the READY frontier is dispatched:

```text
FRESH_NATIVE_THREAD_REQUIRED preflight: inspect current Codex App tool schema, saved project ID and supported target environment. Create every ordinary Portfolio lane with native `create_thread`, not `fork_thread` or `spawn_agent`. The first user turn must carry a complete task packet; no Coordinator history is a dependency. Verify and persist thread ID, first turn ID, project/cwd, selected branch/worktree/base, requested model/reasoning and any effective evidence exposed. If the app starts in a shared project checkout or the requested worktree cannot be proven, keep the lane read-only or stop it before source writes. Reconcile ambiguous errors with `list_threads` before retry. Dispatch independent READY lanes concurrently, monitor using `wait_threads`, retrieve with `read_thread`, disposition durable Git receipts and refill each vacated slot while this Controller remains active. No background or cross-session scheduler is implied. Missing fresh-create capability is BLOCKED; no hidden fork/subagent/sequential fallback.
```

## Files/configuration to adopt later

- `AGENTS.md` — insertion above, requires governance approval.
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md` — preflight insertion above.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` — append App wrapper's tested schema, fresh-history evidence rule, four independent capability gates and lifecycle semantics.
- Add a versioned template at `docs/goals/vipv2-portfolio-controller-goal-template.md`.
- Add append-only active lane/thread state under `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/` only after Portfolio owner approves schema and location. Use fields specified in the restoration spec.
- A supported App Server transport would provide richer thread/session/instruction/model metadata but no connected interface is exposed here. Do not add/process-launch it without separate approval.
- Agents API persistent scheduler is a different future product/application, not a replacement for desktop threads.

## Acceptance test after adoption

With at least two genuinely independent authorized READY nodes (never fabricate a node): create distinct fresh Codex thread IDs with correct project and isolated worktrees; independently read each thread and prove no Coordinator turns were copied; capture each first turn, session root/instruction/model metadata when exposed, simultaneous in-flight status, and independent completion. Verify Git-backed handoffs and separate reviews. After disposition, launch a newly READY authorized node into a vacated slot and record the exact thread ID. Test a stale-base rejection and duplicate-dispatch recovery without producing duplicate work. Record automatic background scheduling as NOT_OBSERVED unless it is separately implemented and observed after Controller inactivity.
