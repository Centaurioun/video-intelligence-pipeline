# Gate-0 T00–T11 implementation execution task

## Authorization boundary

The user has explicitly authorized only Gate-0 T00–T11 local/synthetic implementation execution against:

- `docs/implementation-spec-v1.1.md`
- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/GATE0_IMPLEMENTATION_EXECUTION_AUTHORIZATION.md`

Allowed: the production code, tests, synthetic fixtures, schemas, configuration/lockfile, verifier wiring, and bounded implementation receipt required by T00–T11.

Still prohibited: real-archive execution, model downloads, provider/cloud calls, external network egress, real media from the archive, Gate 1–3 work, UI/editor/render/QC work, Drive/archive-scale indexing, or unrelated architecture changes.

## Execution topology

Use the repository parallel-first policy and the current native Codex subagent mechanism. Combine the discipline of `superpowers:subagent-driven-development` with `superpowers:dispatching-parallel-agents`: execute the plan as dependency waves, spawning all currently runnable non-conflicting task lanes concurrently from one frozen SHA. Do not serialize independent T-cards merely because the SDD reference process is written sequentially.

Each implementation lane must be a verified effective Luna Medium child in an isolated branch/worktree, use TDD (RED observed before production code, then GREEN, then REFACTOR), own an exclusive write set, persist a durable memo, commit its candidate work, and return only the compact handoff envelope. The main agent is the sole canonical integrator.

After each implementation wave, integrate compatible candidate commits in dependency order, run the relevant tests/static checks, then dispatch fresh task-review lanes for the wave in parallel. Reviewers must inspect spec compliance and code quality; remediation is bounded and must not widen scope.

Before the next implementation wave, freeze a new canonical SHA. Recompute the ready set from the plan DAG and actual integrated state. Use the highest safe concurrency supported by the harness, up to the configured repository limit, but never allow overlapping candidate-write ownership.

## Required first actions

1. Run the full start-of-turn synchronization gate; the authorization-record commit may place `origin/main` ahead of the previous local SHA.
2. Read the authorization record and update stale lifecycle wording in `AGENTS.md`, the canonical plan header/status, and only directly related lifecycle text so they reflect T00–T11 implementation execution approval. Do not rewrite historical audit records.
3. Read the current Superpowers skills actually installed in the environment before execution: `using-superpowers`, `test-driven-development`, `dispatching-parallel-agents`, `using-git-worktrees`, `subagent-driven-development`, `systematic-debugging`, `requesting-code-review`, and `verification-before-completion`; also use the local `test-automation` skill when applicable.
4. Recover the exact T00–T11 dependency graph, file ownership, literal RED/GREEN commands, interfaces, fixture/oracle paths, and commit checkpoints from the canonical plan. The plan/spec are authoritative; do not invent replacements.
5. Create a durable implementation run ledger under `docs/agent-runs/` before spawning implementation lanes.

## Implementation rules

- TDD is mandatory for every behavior-changing task. No production behavior may be written before its failing test has been run and observed failing for the intended reason.
- Synthetic-only execution is allowed. Checked-in tiny synthetic fixtures and the plan-authorized generated/media-backed synthetic smoke fixture may be created locally. Do not use the user's real archive.
- No model download. If production adapter code requires a local-model boundary, implement the approved interface and exercise it through synthetic/fake seams. Real model feasibility/inference remains `NOT_OBSERVED` unless a compliant already-local fixture specifically authorized by the plan can be used without network/model acquisition.
- No external network egress. Tests must actively verify the no-egress contract. Do not contact providers, package registries, remote model hosts, Drive, or cloud services during runtime tests.
- Do not weaken or bypass the bwrap/no-network contract merely because the development host cannot exercise Linux bwrap. Host-incompatible enforcement remains `NOT_OBSERVED`/appropriately skipped only where the plan explicitly permits; synthetic/static oracles still must be implemented.
- Preserve exactly 13 runtime result artifacts; test fixtures, schemas, logs, temp files, and implementation receipts are not runtime artifacts.
- Keep source media immutable and preserve all evidence/status/PTS/determinism/policy contracts.
- Use `systematic-debugging` for unexpected failures; do not stack guesses.
- Persist details to lane memos/files, not the main chat context. Close children immediately after verified handoff/disposition.

## Parallel execution strategy

The main agent should derive the actual maximal antichain(s) from the plan rather than hardcoding a false parallel schedule. Foundation tasks with real dependency or shared-file edges remain sequential. As soon as a dependency is satisfied, all independent ready tasks should be dispatched together.

For each wave:

1. freeze base SHA and ready-task set;
2. assign exclusive path ownership;
3. dispatch all ready implementers concurrently;
4. verify their durable handoffs and candidate commits;
5. integrate in dependency-safe order;
6. run focused + wave-level tests;
7. dispatch fresh review lanes for all integrated tasks concurrently;
8. integrate justified bounded fixes;
9. run regression/static/security checks;
10. close all children and freeze the next SHA.

Do not use `reviewer → patch → reviewer → patch` indefinitely. Per task, follow the current SDD breaker/ruling rules and repository bounded-convergence rules.

## Final certification

After T00–T11 are integrated and the complete synthetic suite is green, run parallel whole-branch certification from one frozen SHA with at least three distinct Luna Medium lanes:

- specification/plan/13-artifact/interface compliance;
- TDD/test quality, determinism, temporal/VFR/repeatability, and verifier coverage;
- policy/security/no-egress/provenance/retention/rollback/source-preservation and scope boundary.

Also run the plan's full synthetic acceptance and repository verifiers. Union justified blockers once; allow at most one bounded whole-branch remediation/certification generation unless an actual destructive/security stop condition requires user input.

## Required completion evidence

Before any completion claim:

- every T00–T11 task has durable RED/GREEN/REFACTOR and commit evidence;
- all implementation/review lanes have terminal dispositions and are closed/inactive;
- focused unit/integration tests pass;
- full synthetic Gate-0 acceptance passes;
- `python scripts/verify-gate0.py` passes for all plan-authorized static/synthetic checks;
- `git diff --check` passes;
- secret audit passes;
- `bash scripts/verify-workspace.sh` passes;
- `bash scripts/verify-workspace.sh --require-pushed` passes after safe push;
- no forbidden network/provider/model/archive activity occurred;
- local `main == origin/main` after the final fetch/compare.

Create/update `docs/gate0/implementation-receipt.md` with actual implementation evidence and keep unavailable real-runtime facts as `NOT_OBSERVED`.

## Final verdict

End with exactly one implementation verdict:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

or

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

and exactly one repository state:

`SYNCED`

or

`SYNC_BLOCKED_<reason>`.

A COMPLETE verdict still does not authorize real-archive execution, model downloads, provider/cloud calls, external egress, or Gate 1–3.
