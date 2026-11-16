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

- [ ] Confirm clean task branch at the exact base and record current file ownership.
- [ ] Record the baseline suite outputs already observed: `test_source_snapshot.py` (13 passed) and `test_real_source_temporal_authority.py` (135 passed); run the remaining named suites before editing.
- [ ] Choose a responsibility extraction only if it reduces `capture`’s mixed validation/copy/publication work without moving complexity into an equally large helper.
- [ ] For structural-only work, record why a behavioral RED is not legitimate; preserve the exact existing characterization and adversarial tests.
- [ ] Implement the smallest extraction; do not alter ordering, refusal text, bytes, quotas, cleanup, locking, or publication.
- [ ] Run all six named test files, then `git diff --check` and exact source/diff review.
- [ ] Hand off exact base/head/tree, paths, commands/results, and open issues for parent adjudication.

### Task 2: Real-source preparation

**Files:**
- Modify only if justified: `src/vip_fvs/real_source_service.py`
- Test evidence: `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/unit/test_real_source_temporal_authority.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, `tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py`, `tests/vip_fvs/integration/test_real_preview_cli.py`

**Interfaces:** Keep `RealSourceRequest`, `prepare_real_source`, result/refusal types, artifact schema, and callers unchanged.

- [ ] Start only after Task 1 confirms no snapshot contract delta; otherwise mark the candidate stale and reconcile before proceeding.
- [ ] Record baseline results for the five named suites before editing.
- [ ] Identify one cohesive responsibility boundary inside `prepare_real_source` or its validation helpers; do not move authorization past source/model access.
- [ ] Add or strengthen a discriminating test before any behavior change. For pure extraction, document why RED is inapplicable and use existing negative-path assertions as characterization.
- [ ] Implement the smallest behavior-preserving extraction.
- [ ] Run all five named suites, then `git diff --check` and inspect refusal order and serialized outputs.
- [ ] Hand off exact commit/tree and evidence for parent review and integration.

### Task 3: Atlas and launch verification

**Files:** `scripts/verify-remaining-work-atlas.py`, `scripts/preflight-remaining-work-launch.py`, `scripts/validate_canonical_history_manifest.py`, `tests/scripts/test_verify_remaining_work_atlas.py`, `tests/scripts/test_preflight_remaining_work_launch.py`, `tests/scripts/test_render_remaining_work_launch_pack.py`.

**Interfaces:** Preserve verifier exit codes, findings, manifest/digest rules, launch/refusal behavior, and event identity semantics.

- [ ] Keep the atlas verifier and `tests/scripts/test_verify_remaining_work_atlas.py` read-only while PR #227 is open on the test path.
- [ ] Analyze `packet_preflight` and `workspace_preflight`; record whether complexity reflects distinct safety checks or separable responsibility.
- [ ] Implement preflight changes only if a small responsibility split is justified and all tests are exclusively owned.
- [ ] Treat `validate_canonical_history_manifest.py` as no change unless a specific maintenance benefit is demonstrated.
- [ ] Run all available, non-conflicted test suites at exact candidate SHA; retain blocked findings for PR #227 paths.

### Task 4: CLI and coordination

**Files:** `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, `tests/vip_fvs/integration/test_product_index_query.py`.

- [ ] Do not edit, stage, or transplant these overlapping paths while PR #215 is open.
- [ ] Record `BLOCKED` unless an explicit ownership reconciliation changes the exact live PR/path state.

### Task 5: Gate-0 execution

**Files:** `src/gate0/execution.py` and the focused existing tests discovered for `_stage_evaluate`.

**Interfaces:** Keep Gate-0 stage inputs, return values, refusal behavior, human-gold evidence, and Gate policy unchanged.

- [ ] Discover the exact owning tests and establish their clean baseline.
- [ ] Determine whether `_stage_evaluate` contains a cohesive extraction that improves responsibility boundaries.
- [ ] Make no change if the benefit is merely a score or would alter Gate/evidence policy.
- [ ] If a pure structural change is justified, preserve characterization/negative tests, run the owning suite and related Gate-0 regressions, and record the absence of a behavioral RED honestly.

### Task 6: Integrated candidate and handoff

- [ ] Integrate only accepted package commits into the campaign branch after base, path ownership, contract deltas, tests, and review are independently verified.
- [ ] Run the union of relevant package regression suites on the exact integrated SHA.
- [ ] Run repository diff hygiene and applicable secret checks; observe available CI and CodeScene PR-delta outcomes without threshold changes or duplicate paid scans.
- [ ] Produce the required consolidated report with all 16 file dispositions, six DMAIC cycles, evidence/limitations, packages/SHAs, unresolved blockers, and one integration recommendation.
- [ ] Fetch and compare execution branch and `origin/main`; preserve the campaign branch and do not merge canonical `main`.
