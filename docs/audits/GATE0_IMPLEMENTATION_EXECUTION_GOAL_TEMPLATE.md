# Goal template — Gate-0 T00–T11 local/synthetic implementation

Use Luna Medium.

Work in `/Users/yusuf/Repos/video-intelligence-pipeline` and execute GitHub Issue #9 in `Centaurioun/video-intelligence-pipeline` as the governing task.

Read and obey:

- `.agents/skills/video-intel-orchestrator/SKILL.md`
- `AGENTS.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/audits/GATE0_IMPLEMENTATION_EXECUTION_AUTHORIZATION.md`
- `docs/audits/GATE0_IMPLEMENTATION_EXECUTION_TASK.md`
- `docs/implementation-spec-v1.1.md`
- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`

Use the installed Superpowers skills for their actual domains, including `using-superpowers`, `test-driven-development`, `dispatching-parallel-agents`, `using-git-worktrees`, `subagent-driven-development`, `systematic-debugging`, `requesting-code-review`, and `verification-before-completion`, plus the local `test-automation` skill when applicable.

This Goal authorizes only T00–T11 local/synthetic implementation execution. It allows the production code, tests, synthetic fixtures, schemas, configuration/lockfile, verifier wiring, and implementation receipt required by the approved plan. It does not authorize real-archive execution, model downloads, provider/cloud calls, external network egress, or Gate 1–3.

Run the full start-of-turn synchronization gate first. Update only stale lifecycle wording needed to reflect this explicit execution authorization before writing implementation code.

Use the native subagent mechanism proven in Issue #8. Combine `subagent-driven-development` discipline with `dispatching-parallel-agents`: derive the actual dependency DAG and exclusive write sets from the canonical plan, then execute all currently runnable non-conflicting T-cards in parallel waves from one frozen SHA. Do not serialize independent tasks.

For every behavior-changing task, TDD is mandatory: run and observe the intended failing test before production behavior, then minimal GREEN, then REFACTOR/regression. Every implementation lane must be a verified effective `gpt-5.6-luna` / `medium` child in an isolated worktree, persist a durable memo, commit candidate work, return only a compact handoff, and be closed promptly after verified disposition. The main agent is the sole canonical integrator.

After each implementation wave, integrate in dependency-safe order, run focused and wave-level tests, then dispatch fresh task-review lanes for the wave concurrently. Use `systematic-debugging` for unexpected failures rather than speculative fixes.

Do not use the user's real archive. Do not download or contact a model/provider. Exercise model/runtime boundaries only through the plan-authorized synthetic/fake seams. Do not weaken the no-egress or source-preservation contracts.

After T00–T11 are integrated and the full synthetic suite is green, run the required parallel whole-branch certification, bounded remediation if justified, final repository/security/verifier checks, implementation receipt, and the full end-of-turn synchronization gate. Push safely without force and require local `main == origin/main`.

Finish only with:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

or

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK`

and:

`SYNCED`

or an explicit `SYNC_BLOCKED_<reason>`.
