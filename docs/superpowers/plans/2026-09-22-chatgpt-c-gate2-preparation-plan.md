# ChatGPT C — Gate 2 Preparation Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/gate2-prep-v1`.

**Goal:** Prepare Gate-2 real reliability/scale outcome work as far as possible while preserving the possibility that no scale mechanism is justified.

**Architecture:** Reverify dependency locks, audit the synthetic measurement/fault-injection apparatus, preregister the future real workload protocol, and partition portable preparation from exact local workload execution.

**Tech Stack:** GitHub, GPT-5.6 Sol/High, portable Python simulations/tests.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/gate2-prep-v1` from the freshly verified canonical `main`, never from the planning branch.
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

- Do not adopt Redis/Kafka/vector services/durable schedulers speculatively.
- No real workload execution.
- No archive-scale claims.
- No Gate promotion.
- Preserve clean-negative outcome: mechanism justified may remain NONE.

## Review Focus

1. DEP-1/5/6/9 and related parked dependency exactness.
2. Whether new FVS mainline evidence changes any dependency.
3. Workload representativeness and preregistration.
4. Measurement that distinguishes reliability deficit from ordinary workload behavior.
5. Mechanism-selection logic that can validly choose NONE.

---

### Task 1: Verify current Gate-2 state

**Files:**
- Read: `docs/gates/gate2/COORDINATOR_STATE.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/current-state.md`

- [ ] Verify certified candidate and current maturity.
- [ ] Reconstruct all DEP statuses.
- [ ] Check each against current canonical main evidence.
- [ ] Record unresolved upstream dependencies.

### Task 2: Audit measurement and mechanism contracts

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/measurement-contract-audit.md`

- [ ] Inspect synthetic metrics/fault/recovery contracts.
- [ ] Identify which metrics transfer to real workload and which do not.
- [ ] Verify clean-negative handling.
- [ ] Record queued non-blocking hardening separately.

### Task 3: Draft real-workload preregistration package

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/real-workload-preregistration-candidate.md`

- [ ] Define workload identity inputs without selecting/authorizing real media.
- [ ] Define measured outcomes and stopping criteria.
- [ ] Define failure classification and restart/recovery evidence.
- [ ] Define mechanism-selection decision table including NONE.
- [ ] Mark all unexecuted fields NOT_OBSERVED.

### Task 4: Portable simulations/tests

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/portable-verification.md`

- [ ] Run safe synthetic measurement/recovery tests.
- [ ] Add candidate tests only if within existing synthetic scope.
- [ ] Label Linux execution explicitly.
- [ ] Do not claim real reliability.

### Task 5: Residual handoff

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/codex-residual.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/owner-decisions.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/summary.md`

- [ ] State exact prerequisites for first authorized real Gate-2 workload.
- [ ] Identify exact local measurements Codex must eventually run.
- [ ] Preserve no-infrastructure default until evidence changes it.
- [ ] Commit/push branch and return compact summary.

## Execution Handoff

Fresh cold review is mandatory before lane C enters synthesis.

## Terminal Contract

Return only a compact summary:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`LANE_ID=C`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/gate2-prep-v1`
`HEAD=<sha>`
`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_NODES=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/`
`CANONICAL_MAIN_CHANGED=NO`
