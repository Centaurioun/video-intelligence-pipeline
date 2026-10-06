# E03 Successor Fingerprint Authority Reconciliation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a minimal, versioned H3-E03 successor launch authority that rebinds only the two verified H3-E02-R successor fingerprints and then hand it to the existing E Main Controller as a NEW Goal.

**Architecture:** Keep the H3-E03 Frozen Core, canonical `main`, global contract registry, and historical overlay immutable. Build one additive authority package on the dedicated reconciliation branch, pin exact E01/E02 dependency identities, verify the two successor Git blobs, and require an independent E-side review/verification gate before the successor overlay becomes launch authority.

**Tech Stack:** Git/GitHub immutable SHAs and blobs, JSON launch overlays, Area-Controller v1, Peer Worker Lifecycle v2, Superpowers planning/review/verification workflow.

**Spec:** `docs/superpowers/specs/2026-10-06-e03-successor-fingerprint-authority-reconciliation-design.md`

## Global Constraints

- Canonical `main` remains `9f95b25f93cf6e5011b966209d882bc0fb2e60e6` unless fresh fetch proves otherwise before adoption.
- Area E's completed Goal remains terminal; do not steer it.
- Same E Main Controller instance receives a NEW Goal only after the authority candidate exists.
- H3-E03 Frozen Core and `overlay-successor-001.json` are immutable.
- Do not mutate the global contract registry in this reconciliation.
- Do not authorize protected/archive-media execution, provider/cloud calls, model downloads/changes, production render/export, Gate promotion, or canonical-main integration.
- Accepted H3-E01 source is `fe8bb575866522939d93a535ff1dab132bd25c4f` / tree `63688e31fb063509ad23c64551dee519e2997b14`.
- Accepted H3-E02-R product candidate is `e18984fb747b1afba81bbd9eedf6c934aa47d240` / tree `21804c960b27bd7a6e0102b0e965e4fa96bf6270`.
- Successor fingerprints are `vip_fvs_review_bundle=a9864ca780cf0fb1022a4af66dffdd05fb0fba67` and `vip_fvs_human_decision=ab57eede1c435d8d209f3a6160338876152199e0`.
- Independent review and exact verification remain mandatory before the overlay is treated as accepted launch authority.

## Review Focus

- Stale Area-E terminal head or replaced E02-R candidate must fail closed before adoption.
- A mismatch in either successor Git blob must leave E03 blocked.
- Any drift in the four unchanged H3-E03 consumed contracts must trigger reconciliation, not silent rebinding.
- Any mutation of the Frozen Core, old overlay, global registry, or canonical main invalidates this package.
- E03 may become launchable only; this reconciliation must not silently unlock E04/E05 without their hard dependency milestones.

---

### Task 1: Freeze the reconciliation authority snapshot

**Files:**
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/owner-authorization.json`
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/authority-map.json`

**Interfaces:**
- Consumes: approved design spec, Area E terminal receipt, E03 seam request, exact E01/E02 accepted identities.
- Produces: one machine-readable owner authorization and one exact authority map used by all later tasks.

- [ ] **Step 1:** Record current owner authorization as scoped to this spec, implementation plan, authority-candidate construction, and E Main NEW Goal execution.
- [ ] **Step 2:** Record exact canonical-main, Area-E terminal, E01, MAT1, E02-R, Frozen-Core blob, old-overlay blob, and six E03 consumed-contract fingerprints.
- [ ] **Step 3:** Fresh-fetch all mutable refs used in the authority map and fail closed on mismatch.
- [ ] **Step 4:** Commit the snapshot artifacts on the reconciliation branch.

### Task 2: Create the additive H3-E03 successor overlay candidate

**Files:**
- Create: `.orchestration/remaining-work/prompts/H3-E03/overlay-successor-002.json`

**Interfaces:**
- Consumes: Task 1 exact authority map.
- Produces: task-local launch authority candidate for H3-E03.

- [ ] **Step 1:** Create a new `remaining-work-launch-overlay.v1` document; do not edit the Frozen Core or old overlay.
- [ ] **Step 2:** Pin `dependency_heads.H3-E01=fe8bb575...` and `dependency_heads.H3-E02=e18984fb...`.
- [ ] **Step 3:** Add reconciled task-local contract deltas for the two accepted successor fingerprints with exact candidate/path evidence.
- [ ] **Step 4:** Preserve the four unchanged H3-E03 consumed-contract fingerprints as explicit guards.
- [ ] **Step 5:** Leave `branch=NOT_LAUNCHED` and model identity `NOT_OBSERVED`; this artifact does not dispatch product work.
- [ ] **Step 6:** Commit the overlay candidate.

### Task 3: Verify the authority candidate and create a gate packet

**Files:**
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/candidate-verification.json`
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/review-packet.md`

**Interfaces:**
- Consumes: Task 2 overlay candidate plus exact GitHub evidence.
- Produces: mechanical verification evidence and an independent-review packet for E Main.

- [ ] **Step 1:** Re-fetch `src/vip_fvs/review_bundle.py` at E02-R candidate and require Git blob `a9864ca...`.
- [ ] **Step 2:** Re-fetch `src/vip_fvs/human_decision.py` at E02-R candidate and require Git blob `ab57eede...`.
- [ ] **Step 3:** Re-fetch Frozen Core and old overlay and require blobs `1d8e0234...` and `7a737e23...`.
- [ ] **Step 4:** Parse the new overlay JSON and check exact dependency heads, empty unresolved-delta set, explicit unchanged-contract guards, and prohibited-scope firewall.
- [ ] **Step 5:** Mark this local/orchestrator verification as `MECHANICAL_PRECHECK_PASS` only; do not call it independent review or final acceptance.
- [ ] **Step 6:** Create an independent-review packet requiring a fresh Luna/Medium peer to return `APPROVE` or blocking findings and a second exact verifier to return `VERIFIED_PASS` or failure.

### Task 4: Create the E Main NEW Goal handoff

**Files:**
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/e-main-new-goal-handoff.md`

**Interfaces:**
- Consumes: Tasks 1-3.
- Produces: exact prompt/authority path for the same E Main Controller instance.

- [ ] **Step 1:** Require E Main to fresh-fetch canonical main, its own coordination ref, reconciliation branch, E01, MAT1, and E02-R before changing operational state.
- [ ] **Step 2:** Require E Main to dispatch independent review and exact verification of the authority candidate before adoption.
- [ ] **Step 3:** If both gates pass, require an immutable RESPONSE to `REQ-20261006-E-SEAM-0001`, adopt the successor overlay for H3-E03, and start H3-E03 under a NEW Goal.
- [ ] **Step 4:** Require TDD for H3-E03 product changes, systematic debugging on unexpected failures, independent review, and verification-before-completion.
- [ ] **Step 5:** Continue the dependency-safe E frontier automatically: H3-E04 only after accepted E03; H3-E05 only after accepted E04.
- [ ] **Step 6:** Commit the handoff.

### Task 5: Final reconciliation-package verification

**Files:**
- Create: `docs/agent-runs/run-20261006-e03-successor-fingerprint-authority-reconciliation/reconciliation-receipt.json`

**Interfaces:**
- Consumes: all prior tasks.
- Produces: durable package status and exact handoff SHA.

- [ ] **Step 1:** Compare the reconciliation branch to its base and require only intended spec/plan/authority/handoff artifacts.
- [ ] **Step 2:** Re-read the spec and plan requirement-by-requirement and record coverage.
- [ ] **Step 3:** Confirm canonical `main`, Area E, Frozen Core, old overlay, and global registry were not mutated by this branch.
- [ ] **Step 4:** Record `READY_FOR_E_MAIN_INDEPENDENT_GATES`, not `E03_AUTHORITY_ACCEPTED`, because the independent gates run inside the NEW Goal.
- [ ] **Step 5:** Record the exact branch HEAD and provide it to E Main.

## Six-Cycle Plan Refinement

1. **Authority cycle:** confirmed this plan changes only additive reconciliation artifacts; frozen core, old overlay, global registry, canonical main, and Area-E terminal history remain immutable.
2. **Identity cycle:** pinned exact E01, MAT1, E02-R, core, old-overlay, and successor Git identities; no predicted successor identity remains.
3. **Dependency cycle:** made E03 the only newly targeted task; E04/E05 stay hard-dependent on accepted predecessors.
4. **Failure cycle:** every mutable-ref or blob mismatch fails closed and preserves E03 BLOCKED.
5. **Review cycle:** separated orchestrator mechanical precheck from mandatory independent Luna/Medium review and exact verification inside the NEW Goal.
6. **Handoff cycle:** completion state is intentionally `READY_FOR_E_MAIN_INDEPENDENT_GATES`, not an E03 acceptance claim; the same E Main Controller receives a NEW Goal only.

## Plan Self-Review

- Spec coverage: all design sections map to Tasks 1–5.
- Step granularity: each step produces one checkable artifact or gate result.
- Type/identity consistency: all exact SHAs/blobs match the approved design and fresh GitHub evidence available at plan authoring.
- Review focus: the five highest-cost failure modes are explicitly gated in Task 3/Task 5.
- Proportion: the plan delegates implementation details to the existing overlay/runtime contracts and does not duplicate product code.
