# Luna Medium Task — Verify Post-Astra Refinement, Promote Safely, Draft Gate-0 Specification

This file is the durable governing task contract for the next local Codex session.

Work in:

`/Users/yusuf/Repos/video-intelligence-pipeline`

## SKILL GOVERNANCE — required minimum, not an exhaustive whitelist

The skill list below is a **minimum set**. Do not assume these are the only skills allowed or useful. Start by invoking `using-superpowers`, read the current installed skills, and invoke **any additional applicable skill** before the work it governs. User/task prohibitions and approved architecture remain higher authority than any skill.

Use the exact installed references below so Codex resolves the intended local skills rather than approximating their behavior:

```text
[$superpowers:using-superpowers](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/using-superpowers/SKILL.md)
[$superpowers:brainstorming](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/brainstorming/SKILL.md)
[$superpowers:dispatching-parallel-agents](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/dispatching-parallel-agents/SKILL.md)
[$superpowers:subagent-driven-development](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/subagent-driven-development/SKILL.md)
[$superpowers:verification-before-completion](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/verification-before-completion/SKILL.md)
[$test-automation](/Users/yusuf/.codex/skills/test-automation/SKILL.md)
```

Also invoke these **conditionally when their trigger occurs**:

```text
[$superpowers:using-git-worktrees](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/using-git-worktrees/SKILL.md)
[$superpowers:systematic-debugging](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/systematic-debugging/SKILL.md)
```

Do not invoke implementation-only skills merely because they exist. In particular, `writing-plans`, `test-driven-development`, `executing-plans`, and implementation-oriented branch-finishing workflows belong to a **later task after the Gate-0 specification has been reviewed/approved**, unless an earlier skill explicitly requires a narrow non-implementation use that does not violate this task's scope.

Read each referenced `SKILL.md` before relying on it. Follow the current skill text itself, not a remembered summary.

### Skill interaction rules for this task

1. **Using-superpowers first.** Before repository exploration, clarification, or action, use the meta-skill to determine what else applies. The list in this file is not a whitelist.
2. **Brainstorming before Phase-B specification work.** Classify the task and validate scope. The architecture already exists; do not reopen settled decisions merely to satisfy ceremony. If a material unresolved architecture choice is discovered, record the conflict and return `GATE0_SPEC_NEEDS_WORK` rather than inventing a new architecture.
3. **Parallel-agent review where genuinely independent.** Use `dispatching-parallel-agents` for independent review domains that do not share mutable state. The six specification review lanes below are deliberately separable. Agents should write durable findings; the lead integrates them.
4. **Subagent-driven-development only if its own applicability test passes.** This is planning/documentation, not production implementation. Read the skill, record the applicability ruling, and use its fresh-agent/reviewer/ledger discipline only where valid. Do not pretend that SDD authorizes production code.
5. **Explicit child model selection.** Pin model and reasoning for every subagent. Use Luna Medium for judgment/integration unless a cheaper available model is clearly adequate for a mechanical check. Do not silently inherit Astra/Terra or another expensive session model.
6. **Test automation is required for testability review.** Use `$test-automation` for verifier behavior, schema validation, deterministic fixtures, VFR/timebase cases, 2-FPS schedule checks, ranking/tie tests, failure-path tests, policy/identity invalidation, repeatability, secret/egress checks, and the future automated-test contract. Do not process real archive media or download models.
7. **Systematic debugging on failure.** If a verifier, test, script, or unexpected behavior fails, invoke systematic-debugging before proposing a fix. Root cause first; no symptom patching.
8. **Verification before every completion/promotion claim.** Invoke verification-before-completion before claiming Phase A passed, before promoting/pushing, before declaring the spec ready, and before the final verdict. Agent reports alone are not evidence.
9. **Workspace isolation.** If Codex is not already in an isolated worktree/branch context and isolation is needed, use using-git-worktrees. Do not create nested/duplicate worktrees if already isolated.
10. **Persist orchestration state.** Use the SDD ledger/workspace mechanism when applicable; otherwise maintain an equivalent durable task/review ledger. After compaction/interruption, recover from ledger + Git history, not conversational memory.
11. **No recursive agent trees.** Only the lead orchestrates subagents unless a current invoked skill explicitly permits otherwise.
12. **No implementation approval.** The user's approval covers verification and specification drafting only. Stop before production implementation even if the spec passes.

## Governing authority order

For conflicts, use this order:

1. explicit user/task prohibitions in this file and GitHub issue #4;
2. approved architecture contracts on the verified branch/main;
3. repository `AGENTS.md`;
4. invoked skill instructions;
5. specification convenience.

---

# Phase A — verify and promote the post-Astra refinement

Do **not** assume local repository state, remote `main`, or the refinement branch is unchanged.

1. Invoke/read the required skills above before acting and record which skills are applicable.
2. Fetch current remotes and inspect local status, worktrees, branch, HEAD, and remote refs before changes.
3. Read `docs/audits/POST_ASTRA_REFINEMENT_HANDOFF.md` from `audit/post-astra-six-cycle-refinement`.
4. Read `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md` and inspect the complete diff from the architecture-audit baseline to the refinement branch.
5. Verify that the refinement branch is a clean descendant of actual current `main`; never rely blindly on stale SHAs.
6. Inspect specifically for:
   - DeepSeek/Gemini current-capability claims and provenance;
   - Gate-0 2 FPS arithmetic (`0.0, 0.5, 1.0, ...`);
   - five assertion evidence classes including `AUDIO_OBSERVED`;
   - `NOT_OBSERVED` as state/availability, not an evidence class;
   - D28: reversible across protocol versions, frozen within a run;
   - metadata baseline as a transparent floor, not a manual-editor surrogate;
   - README/AGENTS/spec lifecycle consistency;
   - mixed Astra/Terra provenance disclosure;
   - verifier correctness, including false-positive/false-negative risk.
7. Use `$test-automation` for the safe verification surface. At minimum run/validate where locally applicable:
   - `bash -n scripts/verify-workspace.sh`;
   - JSON/YAML parsing;
   - reference-pack integrity;
   - authoritative-report SHA-256;
   - tracked-secret scan;
   - no production source under `src/`;
   - branch ancestry and fast-forward eligibility;
   - lifecycle/evidence/sampling consistency checks encoded in the verifier.
8. If any check fails or behavior is unexpected, invoke systematic-debugging before fixing.
9. Fix defects only on `audit/post-astra-six-cycle-refinement`. No production code.
10. Before promotion, obtain a focused fresh review of the final refinement diff. Use parallel independent reviewers only for non-overlapping domains.
11. Invoke verification-before-completion and run fresh proof commands. Promote only by fast-forward if safe. Never force-push or rewrite history.
12. Push `main`, then require:

```bash
bash scripts/verify-workspace.sh --require-pushed
```

13. Confirm local and remote `main` SHA equality. Phase B is forbidden until all Phase-A gates pass.

If Phase A fails, preserve diagnostics, report the blocker, and stop.

---

# Phase B — draft the Gate-0 implementation specification

Only after Phase A passes, replace the lifecycle stub in `docs/implementation-spec-v1.1.md` with a **Gate-0 specification draft for review**. This is still planning; do not implement it.

Before drafting, invoke brainstorming and explicitly classify the work. The expected outcome is a bounded specification task because approved architecture already exists. If inspection reveals a genuinely new architectural choice, stop that line of invention and return `GATE0_SPEC_NEEDS_WORK` with the unresolved decision.

Governing architecture inputs, in order:

1. `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
2. `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
3. `docs/architecture/ASTRA_DECISION_REGISTER.md`
4. `docs/architecture/CANONICAL_CONTRACTS.md`
5. `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
6. `AGENTS.md`

Use Phase-0/0.5 research only for a concrete unresolved implementation-specification question. Do not redo broad discovery.

## Independent specification-review lanes

Use fresh agents in parallel where supported and non-conflicting. Each lane writes findings to a durable review artifact; reviewers do not edit the shared final spec concurrently. Suggested lanes:

1. **Architecture fidelity/minimalism** — decision register, forbidden later-gate leakage, scope.
2. **Schemas/interfaces/identity** — artifacts, IDs, statuses, evidence envelopes, configuration.
3. **Temporal/VFR/determinism** — half-open windows, timebase, PTS, 2-FPS target schedule, frame selection, repeatability.
4. **Experiment validity** — splits, leakage, query/gold/blinding, metrics, provisional thresholds, repeatability.
5. **Security/provenance/failure** — policy, retention, egress, secrets, rollback/tombstones, invalid protocol semantics.
6. **Test automation/implementability** — synthetic fixtures, schema tests, CLI/stage test seams, deterministic oracle behavior, verifier regression matrix.

The lead synthesizes and adjudicates. Do not falsely label a lead self-review as independent.

## Required specification content

At minimum define:

- scope, target question, and hard non-goals;
- Gate-0-only repository/module layout;
- command/CLI surface and exact stage ordering;
- configuration/versioning strategy;
- concrete schemas for every required Gate-0 artifact;
- occurrence/revision/content identity behavior;
- discovery authorization and local-only policy handling;
- ffprobe/hash inventory behavior;
- development/evaluation split inputs;
- query/gold/judgment workflow and blinding controls;
- fixed 4-second half-open windows and deterministic 2 FPS target schedule (`0.0, 0.5, 1.0, ...` relative to window start);
- PTS/time-base capture and VFR-safe frame selection rules;
- metadata-floor baseline contract;
- one local sampled-visual semantic arm interface;
- model-feasibility preflight without freezing an untested model winner;
- representation/vector format and exact local cosine scoring;
- deterministic tie-breaking;
- metrics and provisional Gate-0 criteria;
- repeatability protocol;
- failure/coverage/invalid-protocol semantics;
- runtime/RAM/disk/latency measurement contract;
- retention, rollback, cleanup, provenance/tombstones;
- synthetic fixtures and automated-test matrix;
- security/secret rules;
- acceptance checklist and execution prerequisites;
- explicit prohibited later-gate dependencies.

The specification must let a later coding task implement Gate 0 without re-deciding architecture while preserving genuinely reversible choices and clearly marking runtime prerequisites.

## Scope prohibition

Do not create or modify production implementation under `src/`. Do not process real archive media, download model weights, make cloud/provider calls, execute VDF, add Qdrant/LanceDB, add Drive materialization, build a UI, add OTIO/Premiere/rendering/QC, add durable orchestration, or expand to the 400-hour archive.

---

# Six-cycle specification refinement

After a complete first draft, perform six cumulative Builder–Critic cycles with a stable rubric and persist a new ledger. Use distinct emphases:

1. requirement and architecture fidelity;
2. schema/interface completeness and internal consistency;
3. temporal/VFR/determinism correctness;
4. experimental validity, leakage, metrics, and repeatability;
5. security/provenance/failure/rollback behavior;
6. implementability, minimalism, testability, and handoff quality.

Use fresh reviewers where independence materially helps. Apply justified fixes, rerun relevant checks, and record unresolved items. Do not manufacture edits if none are warranted.

Before the final verdict, invoke verification-before-completion and run fresh evidence commands. A previous green run or subagent report is insufficient.

---

# Finish

After refinement:

- run the full workspace verifier again;
- run the relevant `$test-automation` checks for the documentation/test contract;
- verify no production code appeared;
- verify authoritative report integrity and tracked-secret checks;
- update `docs/INDEX.md`/README only where lifecycle clarity requires it;
- commit logically and push `main` without force;
- verify local/remote `main` SHA equality;
- report skills actually invoked and applicability rulings;
- report subagents/models/reasoning actually used;
- report final SHA, files changed, verifier/test results, and unresolved execution prerequisites;
- give exactly one final verdict:
  - `GATE0_SPEC_READY_FOR_IMPLEMENTATION_REVIEW`, or
  - `GATE0_SPEC_NEEDS_WORK`.

Do not invoke `writing-plans` or start implementation in this task. If the Gate-0 specification later receives explicit user approval, the **next** task should normally invoke `writing-plans`, followed by an execution skill selected according to the resulting plan.
