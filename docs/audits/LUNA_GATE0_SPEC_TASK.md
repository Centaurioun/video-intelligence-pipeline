# Luna Medium Task — Verify Post-Astra Refinement, Promote Safely, Draft Gate-0 Specification

This file is the durable governing task contract for the next local Codex session.

Work in:

`/Users/yusuf/Repos/video-intelligence-pipeline`

## REQUIRED SKILLS — invoke before doing the relevant work

Use the exact installed skill references below so Codex resolves the intended local skills rather than approximating their behavior:

```text
[$superpowers:brainstorming](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/brainstorming/SKILL.md)
[$superpowers:subagent-driven-development](/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/subagent-driven-development/SKILL.md)
[$test-automation](/Users/yusuf/.codex/skills/test-automation/SKILL.md)
```

Read each referenced `SKILL.md` before relying on it. Follow the skill text itself, not a remembered summary.

The Superpowers version in use is 6.3.0. Its brainstorming workflow requires classification before creative/design work and preserves a hard approval gate before implementation. Its subagent-driven-development workflow emphasizes fresh task agents, explicit review, a durable ledger, conflict rulings, isolated context, and explicit model selection for child agents. This task is **planning/documentation only** and therefore must never use those skills as a pretext to start production implementation.

### Skill interaction rules for this task

1. **Brainstorming first.** Classify the work before Phase B. The approved architecture already exists, so the expected classification is a bounded specification/documentation task unless inspection reveals a genuinely new architectural decision. Do not reopen settled architecture merely to satisfy ceremony. If the brainstorming skill discovers a material unresolved architecture choice that the approved Astra contracts do not answer, record the exact conflict and return `GATE0_SPEC_NEEDS_WORK` rather than inventing a new architecture or starting code.
2. **No implementation approval is granted here.** The user's approval is for verification and specification drafting only. The brainstorming hard gate still forbids production implementation. Even if the specification becomes excellent, stop before coding.
3. **Subagent-driven-development is an execution discipline, not scope expansion.** Use its fresh-agent + reviewer + ledger pattern for independent verification/specification tasks where its own applicability check permits. Treat this task file as the plan authority and the approved architecture documents as the specification authority. If the skill determines it is not applicable to a documentation-only subtask, record that ruling and continue with the same fresh-agent/reviewer discipline without pretending the skill authorized code.
4. **Explicit model selection.** Do not let child agents silently inherit a more expensive model. Use Luna Medium for judgment/integration reviews unless a cheaper available model is clearly sufficient for a mechanical check. State the selected child model/reasoning effort in each dispatch. Do not escalate to Astra/Terra merely because they exist.
5. **Test automation is required for testability review.** Invoke `$test-automation` when reviewing verifier behavior, synthetic-fixture design, deterministic test matrices, schema validation, failure-path tests, and the specification's future automated-test contract. Do not use it to process real archive media, download models, or create production Gate-0 implementation.
6. **Persist orchestration state.** Use the SDD ledger/workspace mechanism if the skill exposes it. Do not rely only on conversational memory. After compaction or interruption, recover from the ledger and Git history rather than redispatching completed work.
7. **Subagents must not recursively spawn subagents** unless the invoked skill explicitly permits it. The lead remains the only orchestrator.

## Governing authority order

For conflicts, use this order:

1. explicit user/task prohibitions in this file and GitHub issue #4;
2. approved architecture contracts on the verified branch/main;
3. repository `AGENTS.md`;
4. invoked skill instructions;
5. implementation/specification convenience.

A skill must never be used to override a project safety or scope prohibition.

---

# Phase A — verify and promote the post-Astra refinement

Do **not** assume the local repository, remote `main`, or refinement branch is unchanged.

1. Invoke/read the required skills above before acting; for Phase A, use brainstorming only to classify the task and `$test-automation` for verification discipline where applicable.
2. Fetch current remotes and inspect local status, worktrees, current branch, HEAD, and remote refs before changing anything.
3. Read `docs/audits/POST_ASTRA_REFINEMENT_HANDOFF.md` from branch `audit/post-astra-six-cycle-refinement`.
4. Read `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md` and the complete diff from the architecture-audit baseline to the refinement branch.
5. Verify that the refinement branch is a clean descendant of the actual current `main`; do not rely on stale SHAs if `main` advanced safely.
6. Inspect the refinement diff specifically for:
   - DeepSeek/Gemini current-capability claims and provenance;
   - Gate-0 2 FPS arithmetic (`0.0, 0.5, 1.0, ...`, not 0.25-second steps);
   - five-class assertion evidence taxonomy including `AUDIO_OBSERVED`;
   - `NOT_OBSERVED` remaining a state/availability marker rather than evidence class;
   - D28 threshold lifecycle: reversible across protocol versions, frozen within a run;
   - metadata baseline being only a transparent floor, not a manual-editor workflow surrogate;
   - README/AGENTS/spec lifecycle consistency;
   - mixed Astra/Terra provenance disclosure;
   - verifier correctness and absence of false-positive/false-negative checks.
7. Use `$test-automation` to review the verification surface. At minimum run or validate as locally applicable:
   - `bash -n scripts/verify-workspace.sh`;
   - JSON/YAML parsing checks;
   - reference-pack integrity checks;
   - authoritative-report hash validation;
   - secret scan;
   - no production source under `src/`;
   - expected branch ancestry / fast-forward eligibility;
   - lifecycle/evidence/sampling consistency checks encoded in the verifier.
8. Fix defects only on `audit/post-astra-six-cycle-refinement`. Do not introduce production code.
9. Before promotion, perform a focused independent review of the final refinement diff. If subagent execution is available, use fresh reviewer agents rather than asking the same agent to approve its own changes.
10. Promote only if `main` can advance by fast-forward. Never force-push or rewrite history.
11. Push `main`, then require:

```bash
bash scripts/verify-workspace.sh --require-pushed
```

12. Require local and remote `main` to resolve to the same SHA and the full verifier to pass before Phase B.

If Phase A fails, preserve diagnostics/ledger state, do not partially promote unsafe work, and stop with an explicit blocker report.

---

# Phase B — draft the Gate-0 implementation specification

Only after Phase A passes, replace the lifecycle stub in `docs/implementation-spec-v1.1.md` with a **Gate-0 implementation specification draft for review**.

This remains planning only. Do not implement it.

Before drafting:

1. Invoke `$superpowers:brainstorming` and classify the task based on the already-approved architecture. Use it to surface ambiguity, scope creep, missing success criteria, or hidden architecture re-decisions. Do not generate a new architecture when the current contracts already decide the question.
2. Read the governing architecture inputs in this exact order:
   1. `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
   2. `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
   3. `docs/architecture/ASTRA_DECISION_REGISTER.md`
   4. `docs/architecture/CANONICAL_CONTRACTS.md`
   5. `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
   6. `AGENTS.md`
3. Use Phase-0/0.5 research only for a concrete unresolved implementation question. Do not re-open broad architecture decisions.
4. Establish a durable task ledger. If `$superpowers:subagent-driven-development` applies, use its plan workspace/ledger, conflict scan, task briefs, fresh subagents, per-task review, and final broad review. If it declares itself not applicable because this is documentation-only, record that ruling and still use independent fresh reviewers for the six lanes below.

## Recommended independent drafting/review lanes

Use the lead to integrate; do not let subagents independently redefine the whole specification. Dispatch fresh agents with narrow file-based briefs for:

1. **Architecture/scope fidelity** — Gate boundaries, non-goals, prohibited dependencies, lifecycle/state consistency.
2. **Schemas/interfaces** — artifact schemas, IDs, provenance joins, status/evidence fields, CLI/stage contracts.
3. **Temporal/VFR/determinism** — 4-second windows, 2 FPS target schedule, PTS/time-base rules, frame selection, tie-breaking, repeatability.
4. **Experiment validity** — split leakage, query/gold/judgment flow, blinding, metrics, provisional thresholds, invalidation rules.
5. **Security/provenance/failure** — discovery authorization, local-only policy, retention, tombstones, secret handling, rollback, failure semantics.
6. **Test automation/implementability** — synthetic fixtures, schema validation, static checks, deterministic tests, CLI acceptance tests, failure-path coverage, verifier extensions, minimal implementation handoff.

Each lane must write its findings to a file or ledger entry, not only return prose to chat. The lead must reconcile contradictions explicitly.

## Required specification content

At minimum define:

- scope, target question, success interpretation, and hard non-goals;
- Gate-0-only repository/module layout;
- command/CLI surface and exact stage ordering;
- configuration/versioning/digest strategy;
- concrete schemas for every required Gate-0 artifact;
- occurrence/revision/content identity behavior;
- discovery authorization and local-only policy behavior;
- hashing/ffprobe inventory behavior;
- development/evaluation split creation and leakage rules;
- query/gold/judgment authoring, sealing, review, and blinding workflow;
- fixed 4-second half-open windows;
- deterministic 2 FPS target schedule `0.0, 0.5, 1.0, ...` relative to each window start;
- VFR-safe first-decoded-frame-at-or-after-target selection;
- PTS/time-base/stream capture and unsupported-timeline behavior;
- transparent metadata-floor baseline contract and deterministic tie order;
- one local sampled-visual semantic-arm interface;
- model-feasibility preflight that does not freeze an untested model winner;
- immutable vector-space/representation identity requirements;
- local vector artifact format boundary and exact cosine scoring contract;
- deterministic ranking/tie semantics;
- primary/secondary metrics and provisional Gate-0 criteria;
- repeatability protocol and nondeterminism handling;
- failure, coverage, invalid-protocol, retry, and quarantine semantics;
- runtime/RAM/disk/latency/resource measurements;
- retention, rollback, cleanup, provenance, and tombstones;
- synthetic fixtures and automated-test matrix;
- schema/manifest validation and test-data boundaries;
- security/secret rules;
- acceptance checklist and execution prerequisites;
- explicit prohibited Gate-1/2/3 dependencies.

The specification must be precise enough that a later implementation task can build Gate 0 without re-deciding architecture, while preserving genuinely reversible implementation choices and clearly distinguishing `NOT_OBSERVED` execution prerequisites.

## Test-automation requirements

Invoke `$test-automation` while drafting and reviewing the test section. The spec must define at least these future automated-test categories without implementing production Gate-0 code in this session:

- schema validation for each manifest/artifact type;
- content-digest/provenance consistency tests;
- duplicate/split leakage fixture tests;
- constant-frame, short-tail, and VFR/synthetic timestamp fixtures;
- 2 FPS target-generation arithmetic tests;
- first-frame-at-or-after-target selection tests;
- deterministic Jaccard baseline/tokenization/tie tests;
- vector normalization/non-finite/zero-vector failure tests;
- exact cosine ranking and deterministic tie tests;
- missing-window/coverage failure tests;
- invalid-protocol policy/identity mutation tests;
- repeatability tests across two identical frozen runs;
- secret/egress/local-only policy tests;
- verifier regression checks ensuring prohibited dependencies/source files do not appear.

If the local `$test-automation` skill defines stronger or more specific requirements, follow it unless they conflict with the hard scope prohibitions here.

## Scope prohibition

Do not create or modify production implementation under `src/` in this task. Do not process real archive media, download model weights, make provider calls, execute VDF, add Qdrant/LanceDB, add Drive materialization, build a UI, add OTIO/Premiere/rendering/QC, add durable orchestration, add MCP runtime behavior, rent GPUs, or expand to the 400-hour archive.

---

# Six-cycle specification refinement

After the first complete specification draft, perform **all six cumulative Builder–Critic cycles**. Use fresh reviewers where practical and persist findings/corrections in a new audit ledger. Do not claim independent review if the same lead performed it.

Stable cycle emphases:

1. **Requirement/architecture fidelity** — every spec decision maps to approved architecture; no hidden Gate-1/2/3 dependency.
2. **Schema/interface completeness** — artifacts, IDs, evidence/status fields, stage boundaries, CLI/config contracts, and rebuildability are internally coherent.
3. **Temporal/VFR/determinism correctness** — sampling arithmetic, PTS/time-base, half-open intervals, VFR safety, ranking/ties, repeatability.
4. **Experiment validity** — source-disjoint development/evaluation handling, label leakage, query/gold sealing, metrics, denominators, thresholds, repeatability and pass authority.
5. **Security/provenance/failure/rollback** — local-only policy, secrets, artifact retention, immutable provenance, invalid protocol, retry, quarantine, cleanup.
6. **Implementability/minimalism/testability/handoff** — `$test-automation` review, synthetic fixtures, automated-test matrix, YAGNI, no premature infrastructure, and sufficient precision for a later coding plan.

For each cycle:

- identify concrete defects, risks, or ambiguity;
- apply justified corrections;
- record any ruling and cost-of-being-wrong;
- rerun the relevant regression/static checks;
- record unresolved items/evidence states;
- explicitly state when no justified change remains instead of manufacturing edits.

After Cycle 6, perform one broad whole-spec review independent of the primary drafter if subagents are available.

---

# Finish

After the spec refinement:

- run the workspace verifier again;
- run the checks required by `$test-automation` that are safe for this documentation-only phase;
- verify no production code appeared;
- verify authoritative-report integrity and secret checks;
- verify the spec does not freeze an untested model/provider/vector DB;
- update `docs/INDEX.md` and README only where lifecycle clarity requires it;
- commit logically and push `main` without force;
- verify local/remote `main` SHA equality;
- preserve the SDD/test ledger/artifacts needed for auditability;
- report actual child agents/models used rather than an intended count.

Final report must include:

- Phase-A refinement verification/promote result;
- Superpowers/test-automation skills actually invoked and any applicability rulings;
- spec status;
- six-cycle ledger status;
- independent review status;
- files changed;
- verifier/test-automation results;
- final SHA and local/remote match;
- remaining execution prerequisites;
- one explicit verdict: `GATE0_SPEC_READY_FOR_IMPLEMENTATION_REVIEW` or `GATE0_SPEC_NEEDS_WORK`.

Do **not** start implementation even if the specification passes. A later human-approved task must perform planning/implementation under the relevant Superpowers workflow.