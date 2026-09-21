# ChatGPT E — Cross-Cutting Portable Verification Plan

> **For agentic workers:** Execute in a fresh GPT-5.6 Sol/High session on branch `chatgpt/cross-cutting-portable-v1`.

**Goal:** Maximize portable/static verification and reusable candidate test work in the ChatGPT Linux environment so Codex is used only where exact Mac/local behavior is load-bearing.

**Architecture:** Establish the actual Linux environment, inventory portable test surfaces, use uploaded FFmpeg assets with exact version labeling, execute cross-cutting tests, and define the sanitized Mac evidence bundle Codex will later produce.

**Tech Stack:** Linux x86_64 sandbox, Python, GitHub, FFmpeg system 7.1.5, uploaded FFmpeg source 9.0.1, uploaded Linux GPL binary reporting n9.0.2-3-ga5923073bf-20260921.

**Spec:** `docs/superpowers/specs/2026-09-22-chatgpt-first-remaining-work-orchestration-design.md`

## Launch / branch contract

- Create `chatgpt/cross-cutting-portable-v1` from the freshly verified canonical `main`, never from the planning branch.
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

- Never claim Linux PASS proves macOS PASS.
- Do not commit large FFmpeg archives/binaries.
- No real/private media.
- No model downloads.
- No secrets/credentials.
- Do not install broad dependencies merely to maximize pass counts.

## Review Focus

1. Exact tool version/build identity.
2. Portable-vs-Mac-sensitive test classification.
3. Tests that currently false-GREEN by mocking away production seams.
4. Reusable generated-media fixtures and deterministic behavior.
5. Minimal safe content of the future ChatGPT verification bundle.

---

### Task 1: Record portable environment

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/environment.md`

- [ ] Record OS/arch/Python/system FFmpeg.
- [ ] Record uploaded source archive hash.
- [ ] Record uploaded Linux binary archive hash and actual binary-reported version.
- [ ] Record codec/build capabilities relevant to repository tests.
- [ ] Explicitly label non-equivalence to Mac/Homebrew 9.0.1.

### Task 2: Portable test-surface inventory

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/test-surface-map.md`

- [ ] Classify repository tests as portable, Mac-sensitive, model-sensitive, real-media-sensitive or environment-unknown.
- [ ] Identify high-value portable tests currently left to Codex.
- [ ] Identify false-GREEN seams where mocks bypass production adapters.

### Task 3: Execute high-value portable tests

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/test-results.md`

- [ ] Run pure-Python/schema/parser/verifier suites that can execute without unauthorized dependencies.
- [ ] Run generated-media tests using available FFmpeg binaries where useful.
- [ ] Compare system FFmpeg 7.1.5 vs uploaded n9.0.2 Linux behavior only where informative.
- [ ] Attempt exact 9.0.1 source build only if toolchain/dependencies already available and the result has information value.
- [ ] Preserve failures and environment gaps.

### Task 4: Candidate cross-cutting improvements

**Files:**
- Candidate tests/scripts only when bounded by existing repository behavior and plan authority.
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/candidate-improvements.md`

- [ ] Propose candidate tests that improve portable coverage.
- [ ] Keep candidate changes isolated on lane branch.
- [ ] Verify RED/GREEN when behavior-changing fixes are proposed.
- [ ] Do not claim Mac closure.

### Task 5: Finalize Mac verification bundle contract

**Files:**
- Read: `docs/agent-runs/run-20260922-chatgpt-first-remaining-work-design-v1/chatgpt-verification-bundle-spec.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/mac-verification-bundle-v1.md`

- [ ] Define exact commands Codex should run on Mac.
- [ ] Define exact files to include.
- [ ] Define sanitization/exclusion rules.
- [ ] Define hashes/manifests.
- [ ] Define how ChatGPT will consume the bundle without upgrading evidence.

### Task 6: Residual handoff

**Files:**
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/codex-residual.md`
- Create: `docs/agent-runs/run-20260922-chatgpt-e-portable-v1/summary.md`

- [ ] List what portable verification is complete.
- [ ] List exact Mac-local tests still required.
- [ ] List any assets the user would need to upload later.
- [ ] Commit/push branch and return compact summary.

## Execution Handoff

Fresh cold review is mandatory before lane E enters synthesis.

## Terminal Contract

Return only a compact summary:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`
`LANE_ID=E`
`PLANNING_REF=<sha>`
`BASE_MAIN=<sha>`
`BRANCH=chatgpt/cross-cutting-portable-v1`
`HEAD=<sha>`
`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`
`CHATGPT_COMPLETE_NODES=<short ids>`
`CODEX_RESIDUAL_NODES=<short ids>`
`OWNER_REQUIRED_NODES=<short ids>`
`DURABLE_RUN_PATH=docs/agent-runs/run-20260922-chatgpt-e-portable-v1/`
`CANONICAL_MAIN_CHANGED=NO`
