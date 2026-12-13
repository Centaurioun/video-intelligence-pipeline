# Remaining Work Controller — Start Here

> **Unified VIP Goal routing — 2026-12-13:** If the current Goal is the unified integration, the controlling source is the verified PR #348 governance head: [Owner delegation / conflict reconciliation](../../docs/project/OWNER_DELEGATION_AND_EXECUTION_CONTINUITY.md), [unified handoff](../../docs/project/handoffs/2026-12-13-unified-integration/UNIFIED_PROJECT_HANDOFF.md) and its WORK_ATLAS/plan. The historical controller-state and manifest below are not the current Goal's task inventory; do not rebuild them or activate historical tasks. Bind the current governance commit independently of source base. Reuse these dispatch mechanics where compatible.

This file is the durable entrypoint for fresh ChatGPT/Codex controllers working on the Remaining Work Execution Atlas.

## Read first

1. `AGENTS.md` current override.
2. `.orchestration/remaining-work/controller-state.json`.
3. The design and implementation plan referenced by that state.
4. `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`.
5. The Atlas and current Launch Pack only when their refs are non-null.
6. For the VIP V2 execution Portfolio, first read its manifest and follow the Goal template's **Atlas source rehydration and status binding** procedure. Its frozen DAG and writing-plans register live at the recorded source commit, not necessarily on canonical `main`; verify both Git blob IDs and preserve the DAG's recorded review status. Do not copy them into canonical paths.

Before native worker creation, coordinator communication, identity reconciliation, or worktree binding, read the [Codex Native Thread Operations Runbook](../../docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md). It adds no authority and does not override the live tool schema.

Do not replay historical planning by default. Read older Gate/run evidence only for a concrete Atlas node, contract, Problem, or provenance question.

## Resume rule

Repository state is the memory. Do not infer progress from chat history. Consume compact Codex receipts and follow their durable handoff refs.

If `stage=ATLAS_NOT_INSTANTIATED`, the next work is the Table-of-Contents/Atlas construction chunk; do not invent H3 prompts yet.

Once the Atlas exists, dispatch only nodes that are actually `READY` under the DAG, ownership, authority, and resource leases.

## Partial prompt-library resume rule

If `prompt_library_state` begins with `PARTIAL_`, read `.orchestration/remaining-work/prompts/index.json` before generating any prompt core. Frozen chapters listed there are already versioned and hash-bound; do not regenerate them unless a real consumed-contract delta makes them DIRTY.

Current chapter progression is recorded in `controller-state.json`; continue with `next_chunk` only.

## Launch Delta Reconciliation

Between Launch Packs:

1. consume prior receipts and exact candidate SHAs;
2. update BUILD / VERIFY / REPAIR state;
3. record Problems and consumed-contract deltas;
4. mark only affected packets `DIRTY_BY_CONTRACT_DELTA`, `PARKED`, or `STALE_IN_FLIGHT`;
5. refresh launch overlays for newly READY work;
6. render the next maximum useful Launch Pack.

Do not regenerate Frozen Cores merely because this is a fresh ChatGPT context. Change a Frozen Core only for a real task-contract change and version/hash that change.

## Execution behavior

- **Required first:** Apply `NATIVE_PARALLEL_DISPATCH_REQUIRED` in `AGENTS.md` and the **Native Codex Parallel Dispatch** procedure in the throughput-first protocol. Resolve native tools and independent READY roots before choosing the scheduler; do not default to sequential subagents.
- New H3 work defaults to a fresh native top-level Codex thread (`create_thread`) with a self-contained first turn. For write-capable Portfolio workers, require a verified project-bound isolated worktree on the exact assigned branch/base before dispatch. `fork_thread` intentionally copies history and is not the ordinary worker path; `spawn_agent` is an in-process subagent and does not satisfy the fresh-root requirement. See the [VIP V2 Portfolio Controller Goal template](../../docs/goals/vipv2-portfolio-controller-goal-template.md) and the versioned [Portfolio manifest](../portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json).
- Native thread creation/start, controller-driven monitoring/refill and autonomous scheduling are separate capabilities. The current wrapper supports `create_thread`, `wait_threads`, `read_thread`, and `send_message_to_thread`; no background DAG scheduler is implied. If exact worktree/base binding or effective model evidence is unavailable, record the capability as `NOT_OBSERVED` and hold the write lane.
- Keep exactly one logical H0 Portfolio. Read its manifest and prior durable Root state; never recreate accepted historical Tasks 1–5 or the historical Root. The manifest's `ready_authorized_nodes` is empty until live DAG, task grants, dependencies, resource leases and exact identities all reconcile.
- Dispatch every genuinely READY and authorized independent node with a unique run/lane, native thread/turn IDs, exact branch/worktree/base, exclusive paths, consumed fingerprints, grant, reviewer and adaptive resource lease. Create threads before waiting on peers. Reconcile uncertain creates from thread inventory before retrying to avoid duplicates.
- Independent H4 shards run concurrently when ownership/resources permit.
- BUILD, VERIFY, and REPAIR continue in parallel.
- H3 feature-level review runs on VERIFY before convergence/current-main integration; it does not globally block independent BUILD.
- A stale in-flight descendant is non-integrable until reconciled against current contract fingerprints.
- Heavy-resource concurrency follows v5 lease classes; lightweight work is not globally serialized because one heavy class falls back.
- On terminal completion, independently read the result, verify its Git handoff/base/path/fingerprint/grant, record disposition and terminal inactivity, then immediately refill a newly READY authorized slot while this Controller is still active. Never claim persistence after the Controller turn ends; no autonomous scheduler is configured here.

## Owner escalation

For unified VIP, return ordinary technical questions and material instruction/architecture conflicts to Architect through Orchestrator, not Owner. Apply explicit supersessions immediately; Architect may amend or issue scoped disregard for an obsolete clause under Owner delegation §1A. Record the ruling and continue independent READY work. Only an actual nondelegable rights/host/integrity/scope decision that agents cannot resolve becomes a sticky Owner action. Destructive/canonical/production/Gate actions retain applicable authority. Confirmed Architect conversation limit triggers the separate safe pause.
