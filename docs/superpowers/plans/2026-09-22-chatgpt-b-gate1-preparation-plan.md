# ChatGPT B — Gate 1 Preparation Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/gate1-prep-v1`.

**Goal:** Make Gate 1 as dependency-ready as possible without pretending the required validity-bearing Gate-0 terminal milestone exists.

**Architecture:** Reverify current Gate-1 synthetic readiness, model the exact upstream prerequisite, then prepare benchmark/evaluation artifacts, metric definitions, evidence templates and any safe portable tests that do not consume the missing prerequisite.

**Tech Stack:** GitHub, GPT-5.6 Sol/High, portable Python where useful.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/gate1-prep-v1` from the freshly verified canonical `main`, never from the planning branch.
- Read this plan and the approved design from the immutable planning ref supplied in the launch Goal.
- Record `PLANNING_REF` and `BASE_MAIN` in the run manifest.
- GitHub repository access and Project-file access required for this lane are allowed.
- Provider/model inference/API calls and unrelated external egress are not authorized.
- For portable execution, materialize an exact repository commit snapshot in the sandbox and record the acquisition method and SHA. If that cannot be done safely, mark runtime coverage `NOT_OBSERVED`.

## Candidate implementation authority

This lane may write candidate code/tests only when the behavior is already authorized by approved repository authority, or when adding diagnostic/test coverage for existing behavior.

Any new architecture, subsystem, interface, or authority expansion stops at a design proposal and requires owner approval before implementation planning.

Behavior-changing candidate fixes use TDD.

## Global Constraints

- Preserve provider neutrality.
- No winner/model/provider selection without measured evidence.
- No model download/provider execution.
- No real benchmark execution if the Gate-0 prerequisite is absent.
- No Gate promotion.

## Review Focus

1. Exact Gate-0 prerequisite identity and whether mainline FVS evidence satisfies it.
2. Metric definitions that could accidentally favor one representation/provider.
3. Synthetic-vs-real benchmark boundary.
4. Candidate taxonomy completeness without premature winner selection.
5. Reusability of prepared artifacts after the upstream dependency closes.

---

### Task 1: Verify current Gate-1 authority

**Files:**
- Read: `docs/gates/gate1/COORDINATOR_STATE.md`
- Read cited design/plan/readiness receipt.
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/current-state.md`

- [ ] Verify maturity and certified synthetic candidate.
- [ ] Verify exact parked-upstream dependency.
- [ ] Cross-check whether the integrated FVS milestone changes that prerequisite.
- [ ] Record current VERIFIED and NOT_OBSERVED states.

### Task 2: Audit benchmark design and metric surface

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/benchmark-readiness-audit.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/metric-contract.md`

- [ ] Inventory benchmark inputs/outputs and candidate representation roles.
- [ ] Check metrics for falsifiability, neutrality and leakage.
- [ ] Define what a valid real benchmark result must bind to.
- [ ] Separate quality evidence from timing/scale evidence.

### Task 3: Prepare dependency-safe benchmark artifacts

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/evidence-templates.md`
- Candidate schemas/tests only if authorized by existing synthetic scope.

- [ ] Prepare run/result/evidence templates that do not assert real measurements.
- [ ] Prepare candidate taxonomy and comparison matrix.
- [ ] Prepare negative-result representation.
- [ ] Do not populate winner fields with inference.

### Task 4: Portable verification

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/portable-verification.md`

- [ ] Run safe pure-Python/schema tests.
- [ ] Label results `CHATGPT_LINUX_SANDBOX`.
- [ ] Record missing runtime/model dependencies as NOT_OBSERVED rather than failures.

### Task 5: Residual dependency handoff

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/codex-residual.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/owner-decisions.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/summary.md`

- [ ] Identify exact event that un-parks real Gate-1 execution.
- [ ] List all prepared artifacts that become usable then.
- [ ] List Mac/model/provider execution still requiring Codex/owner authority.
- [ ] Commit/push branch and return compact summary.

## Execution Handoff

Fresh cold review is mandatory before lane B enters synthesis.

## Terminal Contract

Return only a compact summary:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`LANE_ID=B`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/gate1-prep-v1`
`HEAD=<sha>`
`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_NODES=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-b-gate1-v1/`
`CANONICAL_MAIN_CHANGED=NO`
