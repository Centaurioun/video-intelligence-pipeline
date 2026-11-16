# CodeScene Maintainability Campaign — Design and Decision

**Date:** 2026-11-16
**Status:** OWNER_AUTHORIZED_BOUNDED_CAMPAIGN / IN_PROGRESS
**Base:** `main@96e14fd69ce464f7fd621bea3d46556f0f09568b`
**Execution branch:** `codex/codescene-maintainability-campaign-20261116`

## Owner decision and scope

The current Owner prompt authorizes a one-time, bounded campaign for the 16-file CodeScene portfolio below. This is a scheduling exception for function-level, behavior-preserving maintainability work only. It does not revise the 2026-11-14 alpha freeze, authorize new product features, model/provider/media operations, Gate expansion or promotion, quality-threshold changes, or a merge to canonical `main`.

The audit record in PR #283 remains a separate, documentation-only historical record. It is not modified. This campaign records the later Owner authorization and independently rechecks live GitHub and local Git state.

## Selected design

Use one controller-owned campaign branch, with a small number of cohesive packages partitioned by behavioral contract. Each candidate keeps its source and essential regression tests together. The controller owns integration and final evidence. A change is accepted only when exact-base behavior is characterized, the smallest refactoring is reviewed, relevant tests pass, and the candidate is independently reviewed.

Rejected alternatives:

- **One monolithic refactor:** rejected because source provenance, CLI dispatch, launch controls, and Gate-0 evaluation have distinct contracts and failure modes. Reconsider only if the final diff remains small enough for one coherent review and every package has an explicit dependency edge.
- **One PR per hotspot:** rejected because source/test pairs would be split and 16 separate review surfaces would create unnecessary integration overhead. Reconsider only if an actual contract or ownership boundary requires independently releasable changes.

## Baseline and evidence quality

- Live repository: `Centaurioun/video-intelligence-pipeline`, private GitHub repository, default branch `main`.
- Start-of-goal fetch succeeded. `origin/main` was `96e14fd69ce464f7fd621bea3d46556f0f09568b`, matching the campaign base and the supplied baseline. Local `main` was safely fast-forwarded from `21fa1dc6d15ccfb0e7b4dad666be9e1cff21e4a7` to that same SHA.
- The original checkout is dirty on unrelated branch `integration/h3-a07-verified-adoption-20261005` (241 changed paths observed). It was left untouched. A managed isolated worktree was created at `/Users/yusuf/.codex/worktrees/codescene-campaign/video-intelligence-pipeline` and bound to the campaign branch.
- Fresh CodeScene full scan **8440649** is bound to exact `main@96e14fd…`, reported by the owner as analyzed 2026-11-16 04:19:39 UTC. Full scan and six official target identities were recorded in open draft PR #283. We did not initiate another scan.
- CodeScene scan values below are reported measurements from the owner-provided scan record, not a new independent scan. Per-file test coverage is `NOT_OBSERVED` unless a command result is explicitly listed.
- Baseline tests run on clean base using the existing project venv and `PYTHONPATH=src:experiments`:
  - `tests/vip_fvs/unit/test_source_snapshot.py`: **13 passed**.
  - `tests/vip_fvs/unit/test_real_source_temporal_authority.py`: **135 passed**.
  - Initial shell/Python attempts without the existing venv and source paths failed at command/import setup; these were environment failures, not behavioral test failures.

## Six refinement cycles

### Cycle 1 — Baseline and scope

- **Evidence:** live main and the scan SHA match; 16 paths and scores are recorded in §1; PRs #227 and #215 remain open drafts with overlapping campaign paths.
- **Assumption:** the six official CodeScene targets deserve priority, but a hotspot score alone does not prove a defect.
- **Challenge:** the scan was run on the exact baseline but not rerun by this controller; the dirty source checkout cannot be an implementation lane.
- **Decision:** use only the clean isolated campaign worktree and retain CodeScene values as scan-reported evidence.
- **Residual risk:** aggregate historical X-Ray measurements are not a substitute for fresh per-commit CodeScene results.

### Cycle 2 — Behavioral contracts

- **Evidence:** `SourceSnapshotStore.capture` has many callers and tightly ordered no-follow identity, quota, byte-digest, atomic publication, verification, and cleanup behavior. The two focused baseline suites pass.
- **Assumption:** internal extraction can improve responsibility boundaries without changing a public interface.
- **Challenge:** source snapshot and temporal-authority behavior form a security/evidence contract; a broad rewrite could weaken refusal ordering or publication cleanup.
- **Decision:** preserve signatures, output bytes, refusal codes, and ordering. Use characterization/equivalence verification for pure structural changes; do not invent a behavioral defect to obtain a RED test.
- **Residual risk:** dynamic filesystem behavior beyond the existing synthetic adversarial fixtures is not covered by these two suites.

### Cycle 3 — Partitioning and ownership

- **Evidence:** PR #227 is open/draft and changes `tests/scripts/test_verify_remaining_work_atlas.py`; PR #215 is open/draft and changes `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, and `tests/vip_fvs/integration/test_product_index_query.py`. The exact live PR metadata was checked through GitHub.
- **Assumption:** no new writer can be assigned to a path held by those PRs without reconciliation.
- **Challenge:** package names suggested in the brief do not override live path ownership.
- **Decision:** block only the overlapping atlas-test and CLI/coordinator/product-query paths. Continue with independent source and Gate-0 paths. Keep `bounded_admission.py` untouched as the 10/10 healthy control.
- **Residual risk:** PR ownership may change during this campaign; recheck before integrating any affected path.

### Cycle 4 — TDD implementation

- **Evidence:** source-snapshot and temporal characterization baselines are green.
- **Assumption:** eligible code changes can be limited to pure responsibility extraction.
- **Challenge:** such extraction has no honest expected-failure test; the contract explicitly allows characterization and equivalence evidence for pure structural work.
- **Decision:** begin with snapshot internals, preserve all existing adversarial tests, and run an exact before/after test set. No behavior changes are in scope.
- **Residual risk:** test coverage is synthetic and does not establish runtime behavior with protected media.

### Cycle 5 — Integration and adversarial challenge

- **Evidence:** not yet observed; no implementation candidate exists at this point.
- **Assumption:** exact-base tests and an independent review can establish a safe candidate.
- **Challenge:** clean isolated-branch results do not prove a combined candidate.
- **Decision:** require exact candidate SHA, focused and relevant regression suites, diff/secret checks, independent review, and available hosted CI/CodeScene results before disposition.
- **Residual risk:** no new paid/full CodeScene scan will be started; fresh exact-SHA CodeScene evidence may remain unavailable unless existing PR delta checks provide it.

### Cycle 6 — Certification and handoff

- **Evidence:** not yet observed; campaign is in progress.
- **Assumption:** any accepted work can be integrated on the campaign branch and reported without main integration.
- **Challenge:** child completion or test success is not acceptance or a merge authorization.
- **Decision:** final report will distinguish `IMPROVED_AND_VERIFIED`, `NO_CHANGE_JUSTIFIED`, `BLOCKED`, `PARTIAL`, and `REGRESSION_REJECTED` per file, and will recommend owner integration review without merging to main.
- **Residual risk:** CI and CodeScene status may remain not observed at the terminal candidate.

## 1. Six official CodeScene targets and all 16 portfolio paths

Fresh scan 8440649 reports these six official targets:

| # | File | Code Health | Current disposition |
|---:|---|---:|---|
| 1 | `src/vip_fvs/source_snapshot.py` | 1.28 | READY for bounded structural review; baseline tests pass |
| 2 | `scripts/verify-remaining-work-atlas.py` | 2.51 | BLOCKED pending #227 test-path ownership reconciliation |
| 3 | `src/vip_fvs/real_source_service.py` | 3.45 | READY after snapshot contract remains unchanged |
| 4 | `src/vip_fvs/cli.py` | 3.52 | BLOCKED by open draft PR #215 path ownership |
| 5 | `src/gate0/execution.py` | 3.56 | NO_CHANGE_JUSTIFIED after read-only analysis; no Gate expansion/promotion |
| 6 | `tests/scripts/test_verify_remaining_work_atlas.py` | 6.94 | BLOCKED by open draft PR #227 path ownership |

The complete portfolio inventory is:

| # | File | Code Health | Initial outcome |
|---:|---|---:|---|
| 1 | `src/vip_fvs/source_snapshot.py` | 1.28 | READY |
| 2 | `src/vip_fvs/real_source_service.py` | 3.45 | READY, dependency on #1 |
| 3 | `src/vip_fvs/cli.py` | 3.52 | BLOCKED by #215 |
| 4 | `src/vip_fvs/coordinator.py` | 4.63 | BLOCKED by #215 |
| 5 | `src/gate0/execution.py` | 3.56 | READ_ONLY analysis eligible |
| 6 | `scripts/verify-remaining-work-atlas.py` | 2.51 | BLOCKED as a source/test packet by #227 |
| 7 | `scripts/preflight-remaining-work-launch.py` | 4.63 | ANALYZE before change |
| 8 | `scripts/validate_canonical_history_manifest.py` | 8.55 | NO_CHANGE candidate; no strong benefit observed |
| 9 | `tests/vip_fvs/unit/test_real_source_temporal_authority.py` | 6.49 | Paired regression evidence; do not edit unless required |
| 10 | `tests/scripts/test_verify_remaining_work_atlas.py` | 6.94 | BLOCKED by #227 |
| 11 | `tests/scripts/test_preflight_remaining_work_launch.py` | 8.42 | Paired evidence for #7 |
| 12 | `tests/vip_fvs/integration/test_real_source_prepare.py` | 9.31 | Paired evidence for #2 |
| 13 | `tests/scripts/test_render_remaining_work_launch_pack.py` | 9.10 | No change unless it is the only safe test surface for #6 |
| 14 | `tests/vip_fvs/integration/test_product_index_query.py` | 9.10 | BLOCKED by #215 |
| 15 | `tests/vip_fvs/unit/test_real_source_service.py` | 9.69 | Paired evidence for #2 |
| 16 | `src/vip_fvs/bounded_admission.py` | 10.00 | `NO_CHANGE_JUSTIFIED` healthy control |

Other values and X-Ray rows are source-reported by PR #283; they are not treated as proof of defects. The reported X-Ray candidates include `SourceSnapshotStore.capture`, `bind_temporal_authority_v2`, `verify_snapshot_evidence`, `prepare_real_source`, `verify_launch_pack`, `verify_atlas`, `packet_preflight`, CLI dispatch, and Gate-0 `_stage_evaluate`.

## Package DAG and ownership

| Package | Paths | Dependency | State / disposition rule |
|---|---|---|---|
| A — Atlas and launch verification | atlas verifier, launch preflight, canonical validator, their listed tests | None initially; preflight may consume atlas contract | Atlas pair blocked by #227. Preflight may proceed only if analysis shows a bounded behavior-preserving improvement and no shared-contract dependency. Validator defaults to no change. |
| B — Snapshot and temporal evidence | `source_snapshot.py`, its owning snapshot tests, temporal-authority tests | None | READY. Preserve identity, digests, no-follow/path safety, source immutability, PTS/timebase and atomic publication. |
| C — Real-source preparation | `real_source_service.py`, service and integration tests | B contract confirmation | READY after B is verified. Preserve grant validation order, refusal codes, source mutation checks, PTS/timebase and publication semantics. |
| D — CLI and coordination | CLI, coordinator, product-query integration test | B/C contracts | BLOCKED on PR #215 overlapping paths; do not write or transplant. |
| E — Gate-0 execution | `src/gate0/execution.py` and actual focused owning tests | Independent | `NO_CHANGE_JUSTIFIED`: `_stage_evaluate` has plausible sub-boundaries, but they cross ordered fail-closed checks; no extraction was shown to reduce complexity rather than relocate it. |

Parallel work is limited to genuinely independent, exclusive writers. B may run alongside E analysis or A preflight analysis. C cannot start until B’s contract boundary is verified. No writer may own an overlapping path.

## Safety invariants and test gates

Every accepted change must preserve source immutability, authorization-before-access ordering, pinned source identity/digests, source-native integer PTS/rational timebase, VFR semantics, canonical evidence classes, deterministic artifacts, manifest integrity, existing refusal codes and fail-closed behavior, public CLI contracts, adversarial assertions, and synthetic/real boundaries. No provider grant boundary or source-index resolver behavior is changed; preflight remains bound to the locally enforced source policy.

Use the existing project venv with `PYTHONPATH=src:experiments` for Python tests. Run the target file’s relevant focused tests before and after each change, then the related regression suites. Pure structural work may use exact-tree diff/equivalence plus characterization tests rather than a fabricated RED. Do not install dependencies unless the v5 recovery ladder requires it.

## Owner decisions still needed

None to begin the authorized bounded work. Any proposed change to public interfaces, security/evidence contracts, Gate policy, active PR ownership, or operations outside this scope stops only the affected package and is consolidated for the Owner.
