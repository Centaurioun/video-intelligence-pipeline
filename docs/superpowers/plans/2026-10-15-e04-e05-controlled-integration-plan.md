# Controlled Integration Plan: H3-E04 Administrative Re-Attestation and H3-E05 Reconciliation

**Plan ID:** `PLAN-2026-10-15-E04-E05-CONTROLLED-INTEGRATION`  
**Date:** 2026-10-15  
**Governing Issue:** Owner Goal — Conditional E04 Administrative Re-Attestation and E05 Lineage Reconciliation  
**Target Reference Base:** `caa72046a6a725c5b730a55bd5d3d178708d78eb`  
**Target Integration Branch:** Isolated branch `candidate/h3-e04-admin-reattestation-e05-reconciliation-20261015`  

---

## 1. Context & Objectives

This implementation plan specifies the exact sequential steps, verification gates, and authority boundaries required to integrate the approved H3-E04 administrative re-attestation and forward-only prompt index successor `index-successor-20261015-001.json` into the repository's control plane.

### Key Objectives
1. Bind H3-E04 v1.0.2 to verified candidate `85dff1cd` using the new administrative acceptance receipt `.orchestration/worker-receipts/E/H3-E04-ADMIN-RE-ATTESTATION-v1.0.2-20261015/receipt.json`.
2. Advance controller state `prompt_index_ref` to `.orchestration/remaining-work/prompts/index-successor-20261015-001.json`.
3. Reconcile H3-E05 prompt-index historical state (`VERIFIED`) and current dependency eligibility without enabling live build dispatch.
4. Maintain fail-closed boundaries: keep H3-E04 in `DIRTY_BY_CONTRACT_DELTA` until independent review certification is recorded.

---

## 2. Integration Actors & Authority Matrix

| Role | Permitted Actions | Prohibited Actions | Current Actor |
|---|---|---|---|
| **Owner** | Authorizes re-attestation, approves plan | Direct file edits in repo | User |
| **Independent Reviewer Subagent** | Inspects git objects, computes digests, validates governance, signs review receipt | Editing code, mutating atlas, issuing leases | Subagent |
| **Exclusive Controller Writer** | Edits `atlas.json`, `progress.json`, `controller-state.json`, integrates verified packets | Mutating canonical main, altering historical receipts | Controller Root |
| **Workers / Audit Agents** | Read-only verification, synthetic test runs | Direct control-plane mutation, product edits | Read-only lanes |

---

## 3. Step-by-Step Execution Sequence

### Phase 1: Artifact Staging & Administrative Preparation (COMPLETED)
- [x] Create forward-only index successor `.orchestration/remaining-work/prompts/index-successor-20261015-001.json`.
- [x] Create dedicated administrative acceptance receipt `.orchestration/worker-receipts/E/H3-E04-ADMIN-RE-ATTESTATION-v1.0.2-20261015/receipt.json`.
- [x] Create decision & evidence record `docs/decisions/2026-10-15-h3-e04-v1-0-2-administrative-reattestation.md`.
- [x] Create synthetic reproduction script `synthetic_verification_reproduction.py`.

### Phase 2: Independent Review & Verification Gate (CURRENT)
- [ ] Dispatch independent review subagent.
- [ ] Verify that the diff between `v1.0.1` and `v1.0.2` is non-semantic.
- [ ] Verify candidate `85dff1cd` ancestry to E05 `e52b91d3`.
- [ ] Verify consumed contracts match accepted E03 candidate `50065fd0`.
- [ ] Verify fail-closed preflight behavior.
- [ ] Produce `independent-review.md` and `independent-review-receipt.json` with disposition `APPROVE`.

### Phase 3: Controlled Control-Plane Update (CONTROLLER WRITER ONLY)
*Note: Under Task A and Task C instructions, Atlas status is NOT mutated in this review turn. The steps below are executed only upon authorized controller integration.*
1. **Controller State Transition:**
   - Update `.orchestration/remaining-work/controller-state.json`:
     ```json
     "prompt_index_ref": ".orchestration/remaining-work/prompts/index-successor-20261015-001.json"
     ```
2. **Atlas Node Mutation for H3-E04:**
   - In `.orchestration/remaining-work/atlas/atlas.json`:
     - Set node `H3-E04` candidate generation `"prompt_core_version": "h3-e04-core-v1.0.2"`.
     - Set `"verification_ref": ".orchestration/worker-receipts/E/H3-E04-ADMIN-RE-ATTESTATION-v1.0.2-20261015/receipt.json"`.
     - Set `"state": "VERIFIED"`.
3. **Progress Summary Update:**
   - In `.orchestration/remaining-work/atlas/progress.json`:
     - Add 3.0 weight to `verified_weight` and `build_green_weight`.
     - Subtract 3.0 weight from `planned_or_blocked_weight`.
4. **Consistency Verification:**
   - Run `python3 scripts/verify-remaining-work-atlas.py`.
   - Run `pytest tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py`.

### Phase 4: Remote Publication
- [ ] Stage and commit reviewed artifacts on isolated branch `candidate/h3-e04-admin-reattestation-e05-reconciliation-20261015`.
- [ ] Run secret audit and whitespace check.
- [ ] Push to `origin/candidate/h3-e04-admin-reattestation-e05-reconciliation-20261015` with signed commit and safe non-force push.
- [ ] Verify remote commit SHA and tree match local HEAD.

---

## 4. Failure Modes & Rollback Strategy

1. **Reviewer Rejection:** If independent review finds an unpermitted contract delta or governance violation, mark receipt `REJECTED`, preserve open problem record, and stop without modifying controller state or Atlas.
2. **Preflight Failure:** If preflight fails on the successor index, do not advance `prompt_index_ref`.
3. **Immutability Guarantee:** If any command attempts to modify `src/` or historical receipts, abort immediately.

