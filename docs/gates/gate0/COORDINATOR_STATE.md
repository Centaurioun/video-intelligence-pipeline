# Gate 0 Coordinator State

I AM THE GATE-0 COORDINATOR.
I MAY COORDINATE ONLY GATE 0 — DIAGNOSTIC RETRIEVAL.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 0, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.

- Original portfolio authority anchor: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- DeepSeek executor-amendment authority observed at activation planning: `3711aec7c31c69513d564dc5a0e50bb8332591b3`
- GATE_EXECUTION_BASE_SHA: `865c55c30147eb5320a80b70344f6201f98332f8`
- Controller branch: `controller/gate0/portfolio-v1`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- Maturity: `M3_SYNTHETIC_READY`
- Evidence state: `STAGE_B_C2_PHASE_A_IMPLEMENTATION_COMPLETE_PENDING_CERTIFICATION` (Stage-B disposition remains `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no Stage-B `CERTIFIED_CANDIDATE_SHA` exists)
- C² implementation plan: `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` — revision 2, owner-approved at `0ed4ae84` (blob `45dd8ce3…`).
- Implementation authorization is phased: **Phase A** = Tasks 1–8 (code/schema/verifier/tests/fixtures, no live signed probe execution) — executed; **Task 9** = live signed App-Sandbox hostname probe, requiring a **separate explicit owner authorization**.
- Current substantive frontier: owner review of the Phase-A implementation and the explicit decision whether to authorize Task 9. **Task 9 has NOT been executed**; no live signed hostname probe has occurred; `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`; no `CERTIFIED_CANDIDATE_SHA`.
- Phase-A implementation frontier: `controller/gate0/portfolio-v1` at `6d5512bc60f13365e8c3b227b5a1e3b7d5e0cf5b`; plan-execution base `0ed4ae84fce07aa86d094d4f1e02775e095e93be`. All 17 commits from the base are green (`tests/gate0`: 736 passed). Phase-A evidence, per-task RED/GREEN/review dispositions, and the three recorded conformance deviations (I4 transport-stage recordability, I6 missing `environment_sanitation_state`/`run_config_digest` producers, I7 terminal generic-probe assembly) are recorded in `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md`.
- Phase-A invariants verified: plan unmodified since approval; shared contracts, spec v1.1/v1.1.1, `registry.json`, entitlement renderer and signing/Swift surfaces have empty diffs versus the approved base; protected `DENIAL_ERRNOS`/`_is_sandbox_denial` AST pin and the historical v1 freeze manifest pass.
- Preferred active executor: `DEEPSEEK_HARNESS`
- Codex role: admin synchronization / fallback / separately authorized verification; never a simultaneous writer with Harness on this branch.
- Harness controller profile: canonical `origin/main:docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
- Resource policy: canonical `origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
- Durable Goal semantics: advance Gate 0 only to the highest currently authorized dependency-safe frontier; stop as current-frontier complete, parked, blocked, or architecture-review-required rather than inventing work.
- C² architecture direction: owner-approved (`C² — staged hostname / provider-shaped denial with route-class composition`); the architecture-choice gate is closed.
- Written C² specification: `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — **revision 3, OWNER_APPROVED** (owner approved revision 2 subject only to the pre-authorized §8.4 consistency correction; correction commit `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`, spec blob `b2d282dd12b032d39f3da1cba9b569e57cfa9738`). §8.4 now narrows C12 satisfaction to a `RESOLVER_SUPPORT` satisfying stage; no other architecture semantics altered.
- Plan execution: owner-approved plan revision 2 was executed as Implementation Phase A (Tasks 1–8); the per-task RED/GREEN and review record is in the run ledger.
- Architecture review (completed): `docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md`; shared-contract ruling `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.
- Diagnostic pointer: canonical `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`.
- Shared contract binding: `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Parent Harness agent role: controller/scheduler/integrator/verifier; delegate independent bounded work to self-contained subagents when capability preflight passes.
- Writer-child rule: exclusive path ownership or isolated temporary child worktree; parent/controller alone integrates accepted work.
- Active authorization remains bounded by canonical project handoff; executor transition itself does not authorize protected/scored work or Stage-B remediation.
- Forbidden: protected/archive media, scored/held-out execution, provider/cloud inference or transport, model changes/downloads, MPS/CUDA, Issue #17, promotion, preservation mutation, destructive Git operations, and direct writes to canonical main.
