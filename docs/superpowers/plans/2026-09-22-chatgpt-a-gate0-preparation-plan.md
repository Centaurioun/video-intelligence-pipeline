# ChatGPT A — Gate 0 Preparation Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/gate0-prep-v1`. This is repository/static/portable preparation only; no live Stage-B probe or Mac App-Sandbox execution.

**Goal:** Produce a clean, current, evidence-preserving Gate-0 preparation package and exhaust every ChatGPT-native/portable step that can be completed before Mac-specific/runtime authorization is needed.

**Architecture:** Reconstruct authority from canonical main plus the Gate-0 controller branch, separate historical annotations from current state, audit the reproducibility-recovery lineage, then partition the frontier into ChatGPT-complete, Codex-local and owner-decision nodes.

**Tech Stack:** GitHub repository APIs, GPT-5.6 Sol/High, portable Python/Linux execution where relevant.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/gate0-prep-v1` from the freshly verified canonical `main`, never from the planning branch.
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

- No live signed hostname/provider-shaped probe.
- No model download/change.
- No provider/cloud/network execution.
- No protected/real-media execution.
- No Gate promotion.
- Do not rewrite frozen historical plans/specs to clean stale wording.
- Current facts must be traced to current repository evidence, not old chat.

## Review Focus

1. Stale Gate-0 state annotations masquerading as current authority.
2. Whether all OD-1…OD-9 decisions remain open or later evidence changed any.
3. Reproducibility-recovery certification lineage and exact current status.
4. Which Stage-B prerequisites are truly Mac/App-Sandbox local.
5. Whether any portable tests/design work can close gaps without widening authority.

---

### Task 1: Verify Gate-0 authority and chronology

**Files:**
- Read: `docs/gates/gate0/COORDINATOR_STATE.md`
- Read relevant Gate-0 specs/plans/audits/ledgers cited there.
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/current-state.md`

- [ ] Fetch canonical main and Gate-0 controller branch.
- [ ] Build a chronology of superseded/current Gate-0 statements.
- [ ] Mark each load-bearing claim VERIFIED / PENDING / NOT_OBSERVED / BLOCKED.
- [ ] Record exact refs/blobs supporting current status.

### Task 2: Reconstruct reproducibility-recovery state

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/reproducibility-recovery-audit.md`

- [ ] Read the current recovery design and all cited certification/remediation ledgers.
- [ ] Verify whether the current design is certified, recertification-ready, or blocked.
- [ ] Verify owner-decision status OD-1…OD-9 individually.
- [ ] Record contradictions/stale prose without rewriting history.

### Task 3: Capability partition Gate-0 work

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/capability-map.md`

- [ ] Enumerate remaining Gate-0 work nodes.
- [ ] Classify each as CHATGPT_NATIVE / CHATGPT_PORTABLE_EXECUTABLE / CODEX_MAC_LOCAL_REQUIRED / OWNER_REQUIRED.
- [ ] Explain why each Mac-local node truly requires macOS/codesign/App-Sandbox/local-model evidence.
- [ ] Identify portable work that can be completed now without owner-gated execution.

### Task 4: Execute portable Gate-0 checks where safe

**Files:**
- Candidate tests only on this branch if current approved authority already permits test-only/static work.
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/portable-verification.md`

- [ ] Run relevant pure-Python/schema/verifier tests available in the ChatGPT environment.
- [ ] Do not install missing model/runtime dependencies.
- [ ] Label all results `CHATGPT_LINUX_SANDBOX`.
- [ ] Record environment limitations.

### Task 5: Produce Gate-0 residual handoff

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/codex-residual.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/owner-decisions.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/summary.md`

- [ ] List all ChatGPT-complete work.
- [ ] List exact Mac-local residuals.
- [ ] List exact owner decisions still required.
- [ ] Recommend no Gate-0 execution beyond evidence supported by current authority.
- [ ] Commit/push the lane branch and return a compact summary.

## Execution Handoff

Fresh cold review is mandatory before lane A is accepted into portfolio synthesis.

## Terminal Contract

Return only a compact summary:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`LANE_ID=A`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/gate0-prep-v1`
`HEAD=<sha>`
`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_NODES=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-a-gate0-v1/`
`CANONICAL_MAIN_CHANGED=NO`
