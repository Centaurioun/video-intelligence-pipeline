# CodeScene Maintainability Campaign Implementation Plan

> **For agentic workers:** Use repository-native portfolio lanes for independent package work; use the repository’s TDD/equivalence and verification rules. Do not use stock per-subtask review cycles.

**Goal:** Complete a bounded, behavior-preserving campaign across the 16-file CodeScene portfolio, improving eligible hotspots and delivering one reviewable candidate without merging canonical `main`.

**Architecture:** One controller-owned campaign integration branch starts at `main@96e14fd…`. Source and regression tests stay together in small behavioral packages; independent packages may build in isolated worktrees and integrate only after exact-base, ownership, and contract checks.

**Tech Stack:** Python 3.14, pytest from the existing project virtual environment, repository-native Git worktrees, Trail for code navigation, and existing GitHub/CodeScene checks.

**Spec:** `docs/audits/2026-11-16-codescene-maintainability-campaign-design.md`

## Global Constraints

- Base all campaign work on `96e14fd69ce464f7fd621bea3d46556f0f09568b` unless a recorded owner-approved rebase is required.
- Preserve the 2026-11-14 Alpha Feature Freeze except for this named maintenance portfolio.
- Do not access real/protected media, run authentic models, download weights, make provider/cloud calls, render/export media, or promote a Gate.
- Preserve public interfaces, refusal codes, authorization ordering, source immutability, source identity/digests, PTS/timebase/VFR semantics, evidence classes, atomic publication, and adversarial assertions.
- Do not change CodeScene thresholds, goals, profiles, or suppressions; do not initiate another paid/full-repository scan.
- Do not merge canonical `main`, rewrite PR #283, or modify paths owned by open PRs #227 or #215 before reconciliation.
- Keep `src/vip_fvs/bounded_admission.py` unchanged as the 10/10 healthy control.

## Review Focus

- Source snapshot symlink, inode, digest, quota, and failure-cleanup paths retain the same refusal codes and publish no unverifiable artifact.
- Temporal binding retains source-native integer PTS and rational timebase, including VFR and stream selection.
- Real-source authorization still occurs before probe/runtime access, and source mutation between probe and refinement still refuses.
- Atlas/preflight readiness and launch ownership checks remain fail-closed; PR #227 owns the atlas test path pending reconciliation.
- Gate-0 evaluation preserves human-gold provenance and all synthetic/real input and promotion boundaries.

---

### Task 1: Snapshot and temporal evidence

**Files:**
- Modify only if justified: `src/vip_fvs/source_snapshot.py`
- Test evidence: `tests/vip_fvs/unit/test_source_snapshot.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, `tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py`, `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py`, `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py`, `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`

**Interfaces:** Keep `SourceSnapshotStore.capture`, temporal binding, and evidence verification signatures and serialized artifacts unchanged.

- [x] Confirm clean task branch at the exact base and record current file ownership.
- [x] Record baseline and candidate results for all six suites (247 passed each).
- [x] Extract only the verified copy/check sequence; publication stayed in `capture`.
- [x] Record chronological RED as `NOT_OBSERVED` for this pure structural change.
- [x] Preserve ordering, refusal text, bytes, quotas, cleanup, locking, and publication.
- [x] Run all six named test files, `git diff --check`, and independent exact-diff review.
- [x] Parent verified and integrated exact commit `747442bdebb9256f7b2e53d1c444cc28f2aad89f`.

### Task 2: Real-source preparation

**Files:**
- Modify only if justified: `src/vip_fvs/real_source_service.py`
- Test evidence: `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/integration/test_real_preview_cli.py`

**Interfaces:** Keep `RealSourceRequest`, `prepare_real_source`, result/refusal types, artifact schema, and callers unchanged.

- [x] Start after Task 1 confirmed no snapshot contract delta; lane base included Task 1.
- [x] Record exact-base baseline for the five suites (186 passed).
- [x] Extract retrieval-specific checks while leaving authorization, probe/snapshot binding, pre-check, refinement and publication in the caller.
- [x] Record chronological RED as `NOT_OBSERVED`; existing negative-path tests characterize this pure extraction.
- [x] Run all five named suites on baseline and candidate (186 passed each), `git diff --check`, and inspect refusal/evidence ordering.
- [x] Independent review accepted; parent verified and integrated exact commit `8dab95680dcf64a59f35279457e8458effc89b1b`.

### Task 3: Atlas and launch verification

**Files:** `scripts/verify-remaining-work-atlas.py`, `scripts/preflight-remaining-work-launch.py`, `scripts/validate_canonical_history_manifest.py`, `tests/scripts/test_verify_remaining_work_atlas.py`, `tests/scripts/test_preflight_remaining_work_launch.py`, `tests/scripts/test_render_remaining_work_launch_pack.py`.

**Interfaces:** Preserve verifier exit codes, findings, manifest/digest rules, launch/refusal behavior, and event identity semantics.

- [x] Keep the atlas verifier and paired test read-only while PR #227 owns the test path; both are `BLOCKED`.
- [x] Analyze `packet_preflight` and `workspace_preflight`; no safe reduction was demonstrated.
- [x] Make no preflight change; 35 focused baseline tests and 48 integrated preflight/render-pack tests passed.
- [x] Retain `validate_canonical_history_manifest.py` as `NO_CHANGE_JUSTIFIED`; no specific safe benefit was demonstrated.
- [x] Run available non-conflicted preflight/render tests; retain the exact ownership blocker for the atlas pair.

### Task 4: CLI and coordination

**Files:** `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, `tests/vip_fvs/integration/test_product_index_query.py`.

- [x] Do not edit, stage, or transplant these overlapping paths while PR #215 is open.
- [x] Record all three paths `BLOCKED` pending ownership reconciliation.

### Task 5: Gate-0 execution

**Files:** `src/gate0/execution.py` and the focused existing tests discovered for `_stage_evaluate`.

**Interfaces:** Keep Gate-0 stage inputs, return values, refusal behavior, human-gold evidence, and Gate policy unchanged.

- [x] Discover the focused owning unit/integration tests (not run in the read-only analysis lane).
- [x] Determine `_stage_evaluate`'s plausible splits cross ordered fail-closed checks without a demonstrated complexity reduction.
- [x] Make no Gate-0 change; record `NO_CHANGE_JUSTIFIED` and no Gate promotion.
- [ ] If a pure structural change is justified, preserve characterization/negative tests, run the owning suite and related Gate-0 regressions, and record the absence of a behavioral RED honestly.

### Task 6: Integrated candidate and handoff

- [x] Integrate accepted source commits after exact-base, ownership, contract, test and review checks.
- [x] Run integrated source/test union: 298 passed; preflight/render union: 48 passed.
- [x] Run workspace verifier, `gitleaks`, and diff hygiene on source head `4c19d65bd9f5a21b28aea2ee0e10cb64c3dc2422`.
- [x] Observe PR #285 at that exact source head: eight Python-version CI jobs passed; canonical-history regression was skipped; CodeScene delta 8441241 passed all six gates. No full scan or threshold change.
- [x] Recheck report-only PR head `353bd39a09a05b97ee4a0d9444c7f458edc28fda`: eight Python-version CI jobs passed, canonical-history was skipped, and CodeScene passed all six gates.
- [x] Produce this consolidated report with all 16 dispositions, six cycles, evidence, package SHAs, blockers and recommendation.
- [ ] Fetch and compare execution branch and `origin/main`; preserve the campaign branch and do not merge canonical `main`.
