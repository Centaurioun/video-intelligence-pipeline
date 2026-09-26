# Remaining-Work Rolling-Frontier Execution Package Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Materialize the approved five-epoch rolling-frontier orchestration design into an immutable, reviewable launcher package with concrete Epoch-1 Goals and condition-gated Epoch-2–5 launchers/templates.

**Architecture:** Epoch 1 contains three immediately proposed top-level Goals on isolated surfaces: Root-O continuation, Gate-0 V7 continuation, and read-only convergence analysis. Epochs 2–5 are prepared now as dormant/conditional launchers whose entry predicates must be revalidated against fresh repository state before activation; no future SHA, authority, or Gate result is fabricated.

**Tech Stack:** Git/GitHub refs and worktrees; Markdown/JSON orchestration artifacts; Codex Goals with flat subagents; existing project Python/pytest/verification commands only when a Goal's frozen authority permits them.

**Spec:** `docs/superpowers/specs/2026-09-27-remaining-work-rolling-frontier-design.md`

## Global Constraints

- Canonical main is never mutated by these planning artifacts or by any Goal unless a later explicit owner decision authorizes integration.
- Current planning snapshot must be re-fetched before every Goal launch.
- Nested delegation is not required; flat root-to-subagent orchestration is the default.
- Heavy local/model/FFmpeg execution remains globally serialized at max one unless current accepted resource policy changes.
- Same-file edits across isolated root worktrees are allowed only when explicitly owned and later convergence is planned.
- Ordinary failures use evidence -> systematic debugging -> bounded repair -> verify -> RESOLVED or DEFERRED -> continue unaffected READY work.
- Default remediation budget is three evidence-supported attempts in one load-bearing root-cause family; bootstrap/environment/stale-input refusals do not consume that budget.
- Canonical pinned-file identity is the Git commit-tree blob obtained from `git rev-parse <commit>:<path>`, not a raw filesystem hash.
- No provider/cloud/model download, protected/archive media, production export, Gate promotion, destructive Git, force push, or authority widening is inferred.
- Exact temporal evidence remains source-native PTS/timebase; VFR frame positions are never inferred as seconds multiplied by nominal FPS.
- Evidence classes remain MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE; NOT_OBSERVED is a state marker.

## Review Focus

1. **Stale live refs** — every concrete Goal must refuse or re-adjudicate if its pinned live branch moved unexpectedly.
2. **Authority confusion** — technical residuals must not become writer authority without a governing packet or explicit owner direction.
3. **Fake parallelism** — successor templates must not launch until dependency predicates are true.
4. **Resource collision** — logically parallel Goals must not silently run heavy operations concurrently.
5. **False completion** — terminal success must require fresh verification and truthful deferred-Problem accounting.

---

### Task 1: Freeze the package authority surface

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/COMMON_GOAL_RUNTIME_CONTRACT_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/EPOCH_REFINEMENT_MATRIX_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/PACKAGE_INDEX.md`

**Interfaces:**
- Consumes: approved rolling-frontier design and survey synthesis at the parent planning SHA.
- Produces: common runtime/safety contract and activation rules consumed by every launcher.

- [ ] Write the common runtime contract with flat-subagent, failure/defer, Git, authority, resource, verification, and canonical-blob rules.
- [ ] Write per-epoch Six-Cycle refinement results and activation predicates.
- [ ] Write a package index marking Epoch-1 launchers RUNNABLE_AFTER_FRESH_PREFLIGHT and later launchers DORMANT_CONDITIONAL.
- [ ] Verify no product/test/schema/config path is changed.

### Task 2: Build Epoch-1 concrete Goal O

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch1/GOAL_O_ROOT_O_RECERT001_COMPLETION_V1.md`

**Interfaces:**
- Consumes: active Root-O execution head, admin V4 authority, launcher V3, corrected canonical-blob rule.
- Produces: one immutable remediation candidate plus evidence head, or a genuine hard blocker.

- [ ] Pin expected refs and require fresh fetch.
- [ ] Require migration of the stale intentional-RED V4 test under current authority API.
- [ ] Require corrected Gate-0 verification-axis separation.
- [ ] Require complete in-scope verification, fresh review, candidate freeze before evidence, evidence-only follow-up, and no same-executor recertification.
- [ ] Add six execution refinement cycles and exact terminal states.

### Task 3: Build Epoch-1 concrete Goal G0-R

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch1/GOAL_G0R_GATE0_V7_RECOVERY_CONTINUATION_V1.md`

**Interfaces:**
- Consumes: Gate-0 recovery branch, frozen V7 plan/spec/authority, accepted Tasks 1–2.
- Produces: truthful Task-3 reconciliation and continuation through the remaining currently authorized READY V7 frontier.

- [ ] Pin current branch/head and accepted Task-2 checkpoint.
- [ ] Require state/content reconciliation before edits.
- [ ] Reproduce/adjudicate Task-3 tests/review and preserve accepted prior work.
- [ ] Continue macro-execution across later authorized V7 tasks rather than returning after each ordinary task.
- [ ] Stop before unactivated Pilot/live/model/protected operations.
- [ ] Add six execution refinement cycles and truthful deferred-Problem semantics.

### Task 4: Build Epoch-1 concrete Goal C

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch1/GOAL_C_CURRENT_CANDIDATE_CONVERGENCE_ANALYSIS_V1.md`

**Interfaces:**
- Consumes: current noncanonical candidate branches, handoffs, Problems, contracts.
- Produces: durable read-only convergence map for Epoch-2 frontier recomputation.

- [ ] Use a flat multi-agent read-only survey with unique lane files.
- [ ] Distinguish historical evidence, live execution inputs, superseded work, and unresolved Problems.
- [ ] Produce semantic/path/contract overlap matrices without merging.
- [ ] Add a fresh challenge wave and six refinement cycles.
- [ ] Keep product/test/schema/config write count zero.

### Task 5: Prepare Epoch-2 conditional launchers

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch2/GOAL_E2_FRONTIER_RECOMPUTE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch2/GOAL_E2_ROOT_O_FRESH_RECERTIFICATION_TEMPLATE_V1.md`

**Interfaces:**
- Consumes: Epoch-1 terminal handoffs plus fresh refs.
- Produces: next READY frontier; separately, independent Root-O recertification when candidate/evidence SHAs exist.

- [ ] Refuse frontier promotion from stale/missing milestone evidence.
- [ ] Reclassify READY/SOFT_WAIT/HARD_WAIT/PARKED/SUPERSEDED.
- [ ] Keep fresh Root-O recertification review-only and independent from remediation executor.
- [ ] Require candidate/evidence SHA placeholders or equivalent verified handoff data before recertification.

### Task 6: Prepare Epoch-3 parallel-wave launchers/templates

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch3/GOAL_E3_PARALLEL_CAPABILITY_WAVE_ACTIVATOR_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch3/GOAL_S1_VIPFVS_PERSISTENT_INDEX_OPERATIONAL_INTEGRITY_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch3/GOAL_S2_GENERATED_REAL_SOURCE_EDITORIAL_QC_E2E_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch3/GOAL_GENERIC_READY_CAPABILITY_ROOT_TEMPLATE_V1.md`

**Interfaces:**
- Consumes: Epoch-2 approved/frozen frontier.
- Produces: exact runnable wave launchers only for predicates that are true.

- [ ] Make activator planning-only: it materializes launchers, it does not execute product work.
- [ ] Preserve overlap-vs-hard-dependency distinction and isolated worktree ownership.
- [ ] Mark S1/S2/generic templates DORMANT until exact base/authority/write domains are frozen.
- [ ] Require flat subagent swarms and bounded repair behavior.

### Task 7: Prepare Epoch-4 adaptive convergence suite

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch4/GOAL_E_CONVERGENCE_ANALYSIS_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch4/GOAL_F_RESOLUTION_DESIGN_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch4/GOAL_G_CHALLENGE_ADJUDICATION_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch4/GOAL_H_REMEDIATION_EXECUTION_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch4/GOAL_I_INTEGRATION_TEMPLATE_V1.md`

**Interfaces:**
- Consumes: terminal candidate SHAs and convergence evidence.
- Produces: approved reconciliation design, remediated convergence candidate, isolated integration candidate.

- [ ] E and G are read-only analysis/challenge.
- [ ] F creates design only and stops for owner approval where architecture changes.
- [ ] H requires an approved resolution and exact write packet; uses TDD.
- [ ] I integrates only onto an isolated integration branch; never canonical main.
- [ ] Allow E+F or H+I collapse only when later current evidence explicitly justifies it.

### Task 8: Prepare Epoch-5 empirical evidence-program launchers

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch5/GOAL_GATE0_DIAGNOSTIC_OUTCOME_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch5/GOAL_GATE1_CAPABILITY_OUTCOME_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch5/GOAL_GATE2_RELIABILITY_SCALE_OUTCOME_TEMPLATE_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/execution-package/epoch5/GOAL_GATE3_PROTECTED_PRODUCTION_TEMPLATE_V1.md`

**Interfaces:**
- Consumes: frozen software/integration baselines plus explicit protocol/data/model/provider/media authority.
- Produces: empirical evidence only within exact Gate question; never inferred promotion.

- [ ] Gate-0 requires frozen corpus/baseline/protocol/model authority.
- [ ] Gate-1 requires validity-bearing Gate-0 evidence plus frozen comparison authority.
- [ ] Gate-2 requires accepted workflow, workload/targets/fault matrix, and measurement authority before mechanism adoption.
- [ ] Gate-3 template must fail closed absent explicit current protected/production authorization.
- [ ] Preserve exact evidence and temporal semantics.

### Task 9: Write successor ChatGPT handoff

**Files:**
- Create: `docs/handoffs/remaining-work-portfolio-v1/CHATGPT_SUCCESSOR_HANDOFF_V1.md`
- Create: `docs/handoffs/remaining-work-portfolio-v1/HANDOFF_MANIFEST.json`

**Interfaces:**
- Consumes: surveys, synthesis, design, execution package.
- Produces: fresh-session bootstrap that tells the successor how to adjudicate Epoch-1 results and revise dormant future launchers.

- [ ] Include exact evidence hierarchy and current known refs.
- [ ] Explain why ChatGPT survey and Codex survey were complementary.
- [ ] Explain current O/G0-R/C frontier and future epochs.
- [ ] Require fresh GitHub verification before any current-state claim.
- [ ] Tell successor to revise Epoch-2–5 launchers when Epoch-1 output changes assumptions.
- [ ] Prohibit blind trust in Codex terminal messages.

### Task 10: Verify and freeze execution package

**Files:**
- Verify all package paths above.

**Interfaces:**
- Consumes: Tasks 1–9.
- Produces: immutable package head suitable for short launch wrappers.

- [ ] Parse all JSON artifacts.
- [ ] Scan Markdown for unresolved `TBD`/`TODO` except explicit template tokens that are fail-closed entry placeholders.
- [ ] Verify branch diff contains planning/handoff/spec artifacts only.
- [ ] Re-fetch live main/admin/Root-O/Gate-0 refs and report any movement.
- [ ] Verify all Epoch-1 launchers reference the common runtime contract and include six-cycle execution refinement.
- [ ] Verify all Epoch-2–5 launchers are marked conditional/dormant where future facts are required.
- [ ] Freeze and report the exact package head.
