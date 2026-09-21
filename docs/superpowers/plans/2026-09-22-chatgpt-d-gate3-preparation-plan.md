# ChatGPT D — Gate 3 Preparation Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/gate3-prep-v1`.

**Goal:** Reconcile the historical accepted Gate-3 functional prototype with the newer mainline real-source FVS preview evidence and define the exact remaining Gate-3 evidence gaps without promoting the Gate.

**Architecture:** Build an assertion-level crosswalk from mainline FVS evidence into Gate-3 requirements, reassess only overlapping residuals, preserve T1–T11 invariants, and separate ChatGPT-static closure from future owner/Codex real/protected-media work.

**Tech Stack:** GitHub, GPT-5.6 Sol/High, portable tests where relevant.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/gate3-prep-v1` from the freshly verified canonical `main`, never from the planning branch.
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

- No Gate-3 maturity promotion.
- No protected/archive-media editing/export.
- No production.
- Preserve exact source-native PTS/timebase rules and T1–T11.
- Mainline FVS evidence may inform Gate 3 but does not automatically satisfy Gate-3 contracts.

## Review Focus

1. Functional-prototype evidence vs mainline FVS evidence overlap.
2. Whether residual F-1…F-5/F-7 are closed, partially informed or unaffected.
3. Receipt/QC/verifier semantics after the mainline remediation work.
4. Exact missing human/editorial and protected-media evidence.
5. Any hidden promotion claim.

---

### Task 1: Verify current Gate-3 authority

**Files:**
- Read: `docs/gates/gate3/COORDINATOR_STATE.md`
- Read current mainline FVS reconciliation/evidence docs.
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/current-state.md`

- [ ] Verify Gate-3 current maturity/promotion state.
- [ ] Verify accepted functional lineage.
- [ ] Verify mainline FVS milestone identity.
- [ ] Preserve distinction between functional evidence and Gate promotion.

### Task 2: Build Gate-3/FVS evidence crosswalk

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/fvs-gate3-crosswalk.md`

- [ ] Map each relevant FVS artifact/claim to Gate-3 requirement.
- [ ] Classify SATISFIES / PARTIALLY_INFORMS / DOES_NOT_SATISFY / NOT_APPLICABLE.
- [ ] Preserve evidence class on every assertion.
- [ ] Record why no automatic promotion follows.

### Task 3: Reassess overlapping residuals

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/residual-reassessment.md`

- [ ] Inspect F-1…F-5/F-7.
- [ ] Reassess only where mainline implementation/evidence overlaps the residual.
- [ ] Do not reopen unrelated deferred work.
- [ ] Propose candidate static/test closures where justified.

### Task 4: Portable/static verification

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/portable-verification.md`

- [ ] Run relevant portable Gate-3/verifier/QC tests.
- [ ] Label environment.
- [ ] Do not infer protected-media behavior.

### Task 5: Remaining-gap handoff

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/codex-residual.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/owner-decisions.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/summary.md`

- [ ] Identify exact next Gate-3 evidence target(s).
- [ ] Separate owner editorial/real-media authorization from Codex runtime work.
- [ ] Keep promotion decision outside lane authority.
- [ ] Commit/push branch and return compact summary.

## Execution Handoff

Fresh cold review is mandatory before lane D enters synthesis.

## Terminal Contract

Return only a compact summary:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`LANE_ID=D`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/gate3-prep-v1`
`HEAD=<sha>`
`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_NODES=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/`
`CANONICAL_MAIN_CHANGED=NO`
