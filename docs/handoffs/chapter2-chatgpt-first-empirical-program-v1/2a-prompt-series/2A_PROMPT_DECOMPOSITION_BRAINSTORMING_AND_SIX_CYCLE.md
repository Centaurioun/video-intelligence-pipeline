# Chapter 2A Prompt Decomposition — Brainstorming + Improved Six-Cycle

**Program:** `chapter2-empirical-program-20260925-v1`  
**Phase:** `2A_NOW_CHATGPT`  
**Approved architecture:** Model 4R-C  
**Approved orchestration plan:** `docs/superpowers/plans/2026-09-25-chapter2-chatgpt-first-empirical-program-orchestration-plan.md`  
**Purpose:** split P/Q/R/S/T into bounded sequential prompt slices that reduce ChatGPT timeout risk without creating micro-task handoff churn.

## Shared understanding

The owner will run five separate ChatGPT instances, one each for P/Q/R/S/T. Each instance stays on its assigned root branch and receives a sequence of GitHub-hosted prompts. The owner sends only a short launcher that activates `@superpowers`, points to one exact GitHub prompt file, and tells the instance to execute that file.

The root must stop after each slice. The next slice is sent only after the previous one has durably committed/pushed its milestone.

The goal is **not** to minimize prompt count. The goal is to make each slice large enough to perform a coherent body of scientific/design work while small enough that long GitHub/repository interaction does not accumulate into one fragile mega-run.

## Candidate decompositions considered

### Option A — 3 prompts/root
Rejected: each prompt would still combine multiple scientifically distinct decisions and recreate the long-session timeout problem.

### Option B — 5 prompts/root
Viable, but the final falsification/reconciliation work would be crowded into the same slice or one substantive protocol slice would become too broad.

### Option C — 6 prompts/root
**Selected.** Gives every root:
1. bootstrap/scope;
2. substantive block A;
3. substantive block B;
4. substantive block C / machine-readable contract;
5. adversarial falsification/interface-independence review;
6. final reconciliation/terminal handoff.

### Option D — 8–10 prompts/root
Rejected as default: too much operator handoff friction, branch churn, and repeated repository bootstrap overhead for 2A documentation work.

## Selected count

```
P = 6 prompts
Q = 6 prompts
R = 6 prompts
S = 6 prompts
T = 6 prompts
TOTAL = 30 execution prompts
```

Each root also receives one README/index containing the sequence and short launchers.

---

# Six-Cycle refinement

## Cycle 1 — Scope / authority

**Builder:** mapped the approved 2A root deliverables from the orchestration plan.

**Critic:** checked whether any prompt slice could accidentally bind to unstable Chapter-1 APIs or authorize empirical execution.

**Refinement:**
- all slices remain documentation/protocol-only;
- no `src/**`, Chapter-1 product schema, provider/model/protected-media/scored execution authority;
- every prompt repeats exact root write-domain and stop boundary;
- later slices consume previous root artifacts but never sibling mutable state.

## Cycle 2 — Granularity

**Builder:** compared 3/5/6/8–10 slice options.

**Critic:** attacked both extremes: mega-prompts risk timeout/context accumulation; micro-prompts create repeated bootstrap cost and owner friction.

**Refinement:** selected six slices/root with one meaningful milestone per slice.

## Cycle 3 — Dependency ordering

**Builder:** ordered each root from scope → core decisions → machine-readable contract → falsification → terminal.

**Critic:** tested whether later prompts require unknown future SHAs.

**Refinement:**
- prompts do not hardcode future stage SHAs;
- each later prompt verifies the assigned remote branch and prior stage receipt/artifact from GitHub;
- each stage writes a new durable stage receipt under the root's own orchestration path;
- final prompt writes the canonical root `handoff.json`.

## Cycle 4 — Cross-root collision

**Builder:** kept all five roots on separate branches with disjoint paths.

**Critic:** tested whether T could mutate P/Q/R/S decisions or vice versa.

**Refinement:**
- T writes only `docs/chapter2/2a/common/**`;
- P/Q/R/S write only their Gate family;
- conflicts are recorded for later 2A convergence, not solved by sibling writes;
- no prompt asks a root to fetch/merge a sibling root.

## Cycle 5 — Superpowers / execution behavior

**Builder:** embedded `@superpowers` and trigger-based skill routing in every prompt.

**Critic:** rejected invoking every skill mechanically or restarting master brainstorming on every slice.

**Refinement:**
- `@superpowers` is explicit at prompt top;
- approved master design/plan are not reopened;
- slice-local new design choices may trigger brainstorming;
- unexpected repository contradictions trigger systematic-debugging;
- verification-before-completion is mandatory at the end of every slice;
- no TDD is required for pure Markdown/JSON scientific documents unless a later executable validator/code surface is introduced.

## Cycle 6 — Terminal behavior / timeout containment

**Builder:** defined stage receipts and hard STOPs.

**Critic:** tested whether one ChatGPT instance might continue into the next prompt on its own.

**Refinement:**
- every prompt says `DO NOT EXECUTE THE NEXT STAGE`;
- each slice has a compact terminal response;
- each stage must non-force push and read back its branch before completion claim;
- branch state, not chat context, is the recovery source;
- if interrupted, rerunning the same prompt must inspect stage receipt and continue only unfinished work rather than duplicate completed artifacts.

---

# Root prompt maps

## P — Gate-0 Diagnostic Evaluation Architecture

1. `01_BOOTSTRAP_SCOPE_AND_DIAGNOSTIC_QUESTION.md`
2. `02_POPULATION_BASELINE_QUERIES_AND_LABELS.md`
3. `03_ESTIMANDS_DENOMINATORS_MISSINGNESS_AND_UNCERTAINTY.md`
4. `04_PREREGISTRATION_CONTRACT_AND_DECISION_STATES.md`
5. `05_FALSIFICATION_AND_INTERFACE_INDEPENDENCE.md`
6. `06_FINAL_RECONCILIATION_AND_HANDOFF.md`

## Q — Gate-1 Representation/Capability Benchmark Architecture

1. `01_BOOTSTRAP_SCOPE_AND_BENCHMARK_QUESTION.md`
2. `02_TREATMENT_CAPABILITY_AND_POPULATION_MODEL.md`
3. `03_ESTIMANDS_FAILURE_ACCOUNTING_COST_AND_LATENCY.md`
4. `04_TREATMENT_MATRIX_AVAILABILITY_AND_NONCLAIMS.md`
5. `05_FALSIFICATION_LEAKAGE_AND_PROVIDER_NEUTRALITY.md`
6. `06_FINAL_RECONCILIATION_AND_HANDOFF.md`

## R — Gate-2 Reliability/Scale Empirical Architecture

1. `01_BOOTSTRAP_SCOPE_AND_SCALE_QUESTION.md`
2. `02_WORKLOAD_TIERS_AND_RESOURCE_METRICS.md`
3. `03_RESTART_RECOVERY_CONTENTION_AND_IDEMPOTENCY.md`
4. `04_MECHANISM_ELIGIBILITY_AND_DECISION_RULES.md`
5. `05_FALSIFICATION_AND_NO_PREMATURE_INFRASTRUCTURE.md`
6. `06_FINAL_RECONCILIATION_AND_HANDOFF.md`

## S — Gate-3 Editorial/QC Validation Architecture

1. `01_BOOTSTRAP_SCOPE_AND_VALIDATION_QUESTION.md`
2. `02_EDITORIAL_USEFULNESS_ATTRIBUTION_AND_REVIEWER_PROTOCOL.md`
3. `03_TEMPORAL_TECHNICAL_QC_AND_PTS_RULES.md`
4. `04_VISUAL_AUDIO_INTER_RATER_AND_BLINDING.md`
5. `05_FALSIFICATION_RUBRIC_AND_EVIDENCE_DISCIPLINE.md`
6. `06_FINAL_RECONCILIATION_AND_HANDOFF.md`

## T — Cross-Gate Statistics/Evidence/Preregistration

1. `01_BOOTSTRAP_SCOPE_AND_CROSS_GATE_QUESTION.md`
2. `02_EXPERIMENT_RUN_ATTEMPT_IDENTITY_AND_LINEAGE.md`
3. `03_PREREGISTRATION_FREEZE_MISSINGNESS_AND_EXCLUSIONS.md`
4. `04_STATISTICS_UNCERTAINTY_MULTIPLICITY_AND_DEFAULTS.md`
5. `05_EVIDENCE_CLASSES_ANALYSIS_VERSIONING_AND_FALSIFICATION.md`
6. `06_FINAL_RECONCILIATION_AND_HANDOFF.md`

## Stage-receipt convention

Each root uses:

`.orchestration/chapter2-empirical-program-20260925-v1/goals/root-<id>/stages/<NN>-<slug>.json`

A stage receipt records:

```json
{
  "program_id": "chapter2-empirical-program-20260925-v1",
  "root_id": "root-p",
  "stage": "01",
  "status": "COMPLETE",
  "consumed_artifacts": [],
  "produced_artifacts": [],
  "open_findings": [],
  "chapter1_interface_dependency": "NONE_FOR_FROZEN_CORE",
  "provider_activity": "NONE",
  "model_download": "NONE",
  "protected_media_activity": "NONE",
  "scored_execution": "NONE",
  "main_mutated": false
}
```

The receipt does not attempt to contain the SHA of its own commit. The terminal response reports the final remote branch head after push/readback.

## Launcher convention

The root README supplies one short launcher per stage:

```
@superpowers

Continue Chapter 2A Root <P/Q/R/S/T> on its assigned branch.

Read and execute exactly the instructions at:
<GitHub prompt link>

Do not execute any later stage.
Do not merge main.
```

The GitHub prompt file contains the full authority, stage prerequisites, work instructions, verification, and stop condition.

## Final disposition

```
PROMPT_DECOMPOSITION=ACCEPTED
PROMPTS_PER_ROOT=6
TOTAL_PROMPTS=30
ROOT_BRANCH_ISOLATION=MANDATORY
STAGE_RECEIPTS=MANDATORY
SUPERPOWERS_TAG=MANDATORY
NEXT_STAGE_AUTO_EXECUTION=PROHIBITED
```
