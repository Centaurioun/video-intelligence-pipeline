# Remaining Work Controller — Start Here

This file is the durable entrypoint for fresh ChatGPT/Codex controllers working on the Remaining Work Execution Atlas.

## Read first

1. `AGENTS.md` current override.
2. `.orchestration/remaining-work/controller-state.json`.
3. The design and implementation plan referenced by that state.
4. `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`.
5. The Atlas and current Launch Pack only when their refs are non-null.

Do not replay historical planning by default. Read older Gate/run evidence only for a concrete Atlas node, contract, Problem, or provenance question.

## Resume rule

Repository state is the memory. Do not infer progress from chat history. Consume compact Codex receipts and follow their durable handoff refs.

If `stage=ATLAS_NOT_INSTANTIATED`, the next work is the Table-of-Contents/Atlas construction chunk; do not invent H3 prompts yet.

Once the Atlas exists, dispatch only nodes that are actually `READY` under the DAG, ownership, authority, and resource leases.

## Controller wake and handoff rule

Use `docs/architecture/EVENT_DRIVEN_PORTFOLIO_ORCHESTRATION_PROTOCOL.md`.

**Messages wake; Git proves.**

- Do not create recurring five-minute or cron-like Git-ref watchers as the normal dependency mechanism.
- Portfolio should directly resume/spawn the responsible controller when a durable handoff makes work executable and the runtime supports addressable controller messaging.
- The receiving controller fresh-fetches the authority/handoff before mutation.
- `WAITING_EXTERNAL_DEPENDENCY` keeps the Goal logically open without requiring a polling scheduler.
- Stale `watch_automation_id` / `watch_interval` metadata is historical unless a current runtime watcher is independently observed.
- Return to the owner for a runtime-addressability limitation only when no direct controller wake path exists; do not silently substitute polling.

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

- New H3 work defaults to a fresh top-level Codex.
- Independent H4 shards run concurrently when ownership/resources permit.
- BUILD, VERIFY, and REPAIR continue in parallel.
- H3 feature-level review runs on VERIFY before convergence/current-main integration; it does not globally block independent BUILD.
- A stale in-flight descendant is non-integrable until reconciled against current contract fingerprints.
- Heavy-resource concurrency follows v5 lease classes; lightweight work is not globally serialized because one heavy class falls back.

## Owner escalation

Return to the owner only for a genuine authorization boundary, destructive/irreversible action, security-sensitive external side effect, or a plan/architecture contradiction that leaves no bounded path forward. Ordinary bugs, test failures, contract deltas, and bounded repair stay inside the execution system.
