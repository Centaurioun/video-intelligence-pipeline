# ChatGPT F — Portfolio Synthesis Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/portfolio-synthesis-v1` only after A–E terminal heads and cold reviews are durable.

**Goal:** Convert A–E into one evidence-preserving remaining-work dependency DAG, assign every node to the correct executor class, and produce the exact residual Codex/owner queue without silently merging branches or upgrading evidence.

**Architecture:** F is a fresh downstream synthesizer. It reads A–E raw outputs plus cold reviews, resolves contradictions explicitly, builds cross-Gate dependency ordering, identifies ChatGPT-complete nodes, and proposes an integration package for owner review.

**Tech Stack:** GitHub repository APIs, GPT-5.6 Sol/High.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/portfolio-synthesis-v1` from the freshly verified canonical `main`.
- Read this plan/design from the immutable planning ref supplied in the launch Goal.
- Do not start until frozen A–E lane heads and frozen R1/R2 review heads are supplied.
- Record all input refs in `input-manifest.md`.
- F may read every lane/review branch but writes only its own branch.
- GitHub repository access required for synthesis is allowed; no provider/model inference/API execution is authorized.

## Global Constraints

- F does not rerun A–E merely because it disagrees.
- F does not automatically merge lane branches.
- F does not upgrade Linux evidence to Mac evidence.
- F does not infer Gate promotion.
- F preserves rejected alternatives and raw contradictions.
- No new real-media/provider/model/production execution.

## Review Focus

1. Cross-Gate dependency cycles or hidden prerequisites.
2. Duplicate work across A–E.
3. Contradictions between Gate-controller branches and canonical main.
4. Executor misclassification.
5. Owner decisions that block multiple downstream nodes.

---

### Task 1: Freeze inputs

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/input-manifest.md`

- [ ] Record exact A–E branch heads.
- [ ] Record exact cold-review commit/paths.
- [ ] Record current canonical main.
- [ ] Record current Gate controller refs as observed at synthesis start.
- [ ] Refuse synthesis if any required lane/review input is missing.

### Task 2: Build contradiction ledger

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/contradictions.md`

- [ ] Union all lane/reviewer disagreements.
- [ ] Distinguish factual contradiction from different scope.
- [ ] Adjudicate only with repository evidence.
- [ ] Keep unresolved items explicit.

### Task 3: Build remaining-work DAG

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/remaining-work-dag.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/node-register.json`

- [ ] Define each remaining node with stable ID.
- [ ] Record dependencies/preconditions.
- [ ] Assign executor class.
- [ ] Record authority requirement.
- [ ] Record expected evidence output.
- [ ] Record stop/reconsideration condition.
- [ ] Mark ChatGPT-complete nodes separately from candidate-only nodes.

### Task 4: Build integration proposal

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/accepted-content-map.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/parked-rejected-map.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/proposed-integration-order.md`

- [ ] Identify lane artifacts/code recommended for later integration.
- [ ] Preserve provenance to exact branch/head/path.
- [ ] Identify rejected and parked candidates.
- [ ] Do not issue merge commands.

### Task 5: Build owner and Codex queues

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/owner-decision-queue.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/codex-residual-goal-queue.md`

- [ ] Group owner decisions by dependency leverage.
- [ ] Group Codex nodes into milestone-sized Goals.
- [ ] Avoid micro-prompts.
- [ ] Require autonomous bounded remediation for each Codex Goal.
- [ ] Keep real-media/provider/model/production authority explicit.

### Task 6: Six-Cycle synthesis review

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/six-cycle-review.md`

- [ ] Check factual currency.
- [ ] Check cross-evidence consistency.
- [ ] Check contract integrity.
- [ ] Check experimental/falsification quality.
- [ ] Check provenance/safety.
- [ ] Check fresh-session readiness.
- [ ] Record meaningful deltas only.

### Task 7: Final owner package

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/owner-summary.md`

- [ ] Summarize what ChatGPT completed.
- [ ] Summarize what still requires Codex.
- [ ] Summarize what still requires owner action.
- [ ] Identify recommended next milestone ordering.
- [ ] Commit/push F branch and return compact summary.

## Execution Handoff

F itself requires a fresh Sol/High cold review before any residual Codex Goal is authored or any lane branch is integrated.

## Terminal Contract

Return only:

`SYNTHESIS_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/portfolio-synthesis-v1`
`HEAD=<sha>`
`A_HEAD=<sha>`
`B_HEAD=<sha>`
`C_HEAD=<sha>`
`D_HEAD=<sha>`
`E_HEAD=<sha>`
`R1_REVIEW_HEAD=<sha>`
`R2_REVIEW_HEAD=<sha>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_GOALS=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/`
`CANONICAL_MAIN_CHANGED=NO`
