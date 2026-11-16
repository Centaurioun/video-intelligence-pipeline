# CodeScene Maintainability Campaign Report

**Outcome: PARTIAL**  
**Recommendation: `PARTIAL_READY_WITH_BLOCKED_PACKETS`**

This bounded campaign covered all 16 inventory files. It produced two small, behavior-preserving responsibility extractions in isolated packages, verified them together, and preserved the paths owned by open PRs. The candidate does not include changes to canonical `main`; owner integration review is still required.

## Baseline and ownership

- Initial canonical `main` and CodeScene baseline: `96e14fd69ce464f7fd621bea3d46556f0f09568b`.
- Initial CodeScene scan: `8440649`, reported for the exact baseline by the existing PR #283 audit record. No additional full scan was started.
- Source candidate commit: `4c19d65bd9f5a21b28aea2ee0e10cb64c3dc2422` on `codex/codescene-maintainability-campaign-20261116`.
- PR #227 was open/draft and owned `tests/scripts/test_verify_remaining_work_atlas.py`; the atlas source/test packet stayed blocked.
- PR #215 was open/draft and owned `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`, and `tests/vip_fvs/integration/test_product_index_query.py`; those paths stayed blocked.
- PR #283 remained untouched as a documentation/evidence record. PR #282 was merged; #288 was absent at the initial live check.
- The original checkout remained untouched despite 241 pre-existing dirty paths. All implementation work used isolated campaign/lane worktrees.
- Campaign PR: [#285](https://github.com/Centaurioun/video-intelligence-pipeline/pull/285), draft. Verified source candidate head: `4c19d65bd9f5a21b28aea2ee0e10cb64c3dc2422`. The report and ledger commits after that source candidate are documentation-only.
- Latest CodeScene PR delta observed: scan `8441309` on report predecessor head `fc25053f483848fe56177b437f3384c6a783c4d3` passed all six quality gates and reported improvements in both changed files. It agrees with source head delta `8441241`. These are PR delta results, not a new full-repository scan.
- GitHub Actions on report predecessor head `fc25053f483848fe56177b437f3384c6a783c4d3`: all eight Python 3.11/3.14 jobs passed (synthetic smoke, Gate-0 targeted, Gate-0 broad, Gate-2 report/receipt); canonical-history regression was skipped.

## Six refinement cycles

| Cycle | Evidence → assumption → challenge → decision → residual risk |
|---|---|
| 1. Baseline and scope | Live main matched scan 8440649; 16 files and active PR ownership were inventoried. A hotspot is not itself a defect. The existing scan was exact-baseline evidence, not a fresh campaign scan. Work proceeded only in an isolated branch. Residual: CodeScene’s current per-file metrics are unknown. |
| 2. Behavioral contracts | Snapshot copy, quota, digest, identity and publication checks are ordered; real-source preparation has authorization-before-probe, snapshot/probe binding, source-mutation checks, retrieval refusals, and temporal evidence contracts. Extraction was assumed safe only if these remained in order. Challenge: moving checks can weaken safety while preserving green happy paths. Decision: retain caller order and existing refusal/evidence behavior; no public API or artifact changes. Residual: tests use synthetic fixtures, not protected media. |
| 3. Partitioning and ownership | Packages B and C were independent only after B’s contract was accepted. #227 and #215 owned overlapping test/application paths. Proposed package labels did not override live ownership. Decision: block only those overlaps; keep preflight, validator and Gate-0 analysis separate; do not change the healthy 10/10 control. Residual: PR ownership may change and must be rechecked before another write. |
| 4. TDD implementation | Snapshot’s six suites passed 247 before and after; real-source’s five suites passed 186 before and after. Both changes were structural extractions with no legitimate failing behavior test. Decision: record chronological RED as `NOT_OBSERVED`, and use exact-base characterization/equivalence tests rather than fabricate RED. Residual: these checks do not prove behavior on real/protected media. |
| 5. Integration and adversarial challenge | Both lane commits were verified against exact bases, independently reviewed with no blocking findings, and integrated by fast-forward. The union of snapshot and real-source suites passed 298; launch preflight and render-pack suites passed 48. Decision: accept the two source extractions; retain blocked packets and untouched no-change paths. Residual: no hosted CI or CodeScene PR delta was available at report time. |
| 6. Certification and handoff | Campaign branch contains the integrated source candidate at `8dab956…`; tests, reviews, path dispositions and remaining owner decisions are recorded here and in the run ledger. Decision: stop at a reviewable partial candidate, with no canonical-main merge. Residual: PR ownership reconciliation, hosted CI/CodeScene results and owner integration decision remain outstanding. |

## All 16 file dispositions

Code Health values below are reported by scan 8440649. Current CodeScene outcomes are `NOT_OBSERVED` for every path because no candidate scan or PR delta result was available.

| # | File | Initial health | Change or reason | Tests/contracts observed | Current CodeScene | Disposition |
|---:|---|---:|---|---|---|---|
| 1 | `src/vip_fvs/source_snapshot.py` | 1.28 | Extracted verified copy and then split quotas, byte loop, identity check, and digest check into small helpers after CodeScene flagged the first helper. Publication/cleanup remain in `capture`. | Six snapshot/temporal suites: 247 baseline and 247 candidate; final integrated union passed. Two independent reviews accepted; no blocking findings. | Improved `1.29→1.30` in PR delta 8441241 | `IMPROVED_AND_VERIFIED` |
| 2 | `src/vip_fvs/real_source_service.py` | 3.45 | Extracted retrieval work into `_retrieve_real_source_hits` and moved semantic-space/generation validation into `_validate_real_source_retrieval`. Authorization, probe/snapshot binding, source pre/post checks, refinement and publication remain in the caller. | Five focused suites: 186 baseline and 186 candidate; final integrated union passed. First review found and blocked an unresolved annotation; a RED/GREEN regression test fixed it. Final independent review accepted. | Improved `3.46→3.57` in PR delta 8441241 | `IMPROVED_AND_VERIFIED` |
| 3 | `src/vip_fvs/cli.py` | 3.52 | No edit: exact path owned by open draft PR #215. | No campaign tests run on this conflicted path. | NOT_OBSERVED | `BLOCKED` |
| 4 | `src/vip_fvs/coordinator.py` | 4.63 | No edit: exact path owned by open draft PR #215. | No campaign tests run on this conflicted path. | NOT_OBSERVED | `BLOCKED` |
| 5 | `src/gate0/execution.py` | 3.56 | Read-only analysis found `_stage_evaluate` boundaries crossing ordered fail-closed checks; extracting would relocate orchestration without demonstrated complexity reduction. | Owning tests identified: `test_reviewer_query_window_membership.py`, `test_reviewer_input_binding_d1.py`, `test_review_isolation.py`, `test_synthetic_end_to_end.py`. Not run in analysis lane. | NOT_OBSERVED | `NO_CHANGE_JUSTIFIED` |
| 6 | `scripts/verify-remaining-work-atlas.py` | 2.51 | Atlas verifier/test packet held because its paired test path is owned by open draft PR #227; no exclusive writer assigned. | Atlas test not run by this campaign. | NOT_OBSERVED | `BLOCKED` |
| 7 | `scripts/preflight-remaining-work-launch.py` | 4.63 | No edit: `packet_preflight` composes distinct fail-closed authorization, history and immutable-base checks; no defect or safe complexity reduction was demonstrated. | `test_preflight_remaining_work_launch.py`: 35 passed at baseline; preflight + launch-pack integrated run: 48 passed. | NOT_OBSERVED | `NO_CHANGE_JUSTIFIED` |
| 8 | `scripts/validate_canonical_history_manifest.py` | 8.55 | No edit: the file already separates manifest/receipt responsibilities into many focused validators. No specific safe responsibility extraction was demonstrated; score alone did not justify changing integrity checks. | No direct matching test module was found under `tests/`; no dedicated test was run. Preflight regression suite passed but is not claimed as direct coverage. | NOT_OBSERVED | `NO_CHANGE_JUSTIFIED` |
| 9 | `tests/vip_fvs/unit/test_real_source_temporal_authority.py` | 6.49 | No test edit; existing adversarial temporal assertions were retained. | 135 passed at baseline; included in snapshot 247 and real-source 186 sets; integrated union passed. PTS/timebase, evidence and refusal checks retained. | Not separately reported by PR delta | `NO_CHANGE_JUSTIFIED` |
| 10 | `tests/scripts/test_verify_remaining_work_atlas.py` | 6.94 | No edit: owned by open draft PR #227. | Not run by this campaign; existing PR ownership preserved. | NOT_OBSERVED | `BLOCKED` |
| 11 | `tests/scripts/test_preflight_remaining_work_launch.py` | 8.42 | No test edit; existing fail-closed characterization remains sufficient for the unchanged preflight implementation. | 35 passed in baseline; included in integrated preflight/render run (48 total). | Not separately reported by PR delta | `NO_CHANGE_JUSTIFIED` |
| 12 | `tests/vip_fvs/integration/test_real_source_prepare.py` | 9.31 | No test edit; current integration behavior remains the characterization surface for Package C. | Included in 186 baseline/candidate and final integrated union. | Not separately reported by PR delta | `NO_CHANGE_JUSTIFIED` |
| 13 | `tests/scripts/test_render_remaining_work_launch_pack.py` | 9.10 | No edit: no justified source change required it, and it is not the blocked atlas ownership path. | Included in integrated preflight/render run; 48 passed across both suites. | Not separately reported by PR delta | `NO_CHANGE_JUSTIFIED` |
| 14 | `tests/vip_fvs/integration/test_product_index_query.py` | 9.10 | No edit: exact path owned by open draft PR #215. | No campaign tests run on this conflicted path. | NOT_OBSERVED | `BLOCKED` |
| 15 | `tests/vip_fvs/unit/test_real_source_service.py` | 9.69 | Added one annotation-resolution regression test after independent review found the undefined forward reference. | New test failed with `NameError` before the annotation fix; then 188 passed in the repeated focused command (the direct test was included twice); final integrated union passed. Existing authorization, refusal and mutation assertions remained. | Not separately reported by PR delta | `IMPROVED_AND_VERIFIED` |
| 16 | `src/vip_fvs/bounded_admission.py` | 10.00 | No edit; retained as the healthy control. | No change required or tested separately. | Not separately reported by PR delta | `NO_CHANGE_JUSTIFIED` |

## Packages and exact evidence

| Package | Branch / commit | Work and disposition |
|---|---|---|
| B — Snapshot and temporal evidence | Campaign branch: `747442bde` original extraction; `2e199dc71` CodeScene-driven helper split | Original candidate tree `5b88ace4ec76ea62e2e604772d8db0308f322301`; 247 baseline and candidate passes. Initial review `01a1e2cc-0d8d-7a13-afdb-33d4e0b33b87` and repair review `01a1e2db-7f60-7c10-a188-0dcd75464d8b` accepted. |
| C — Real-source preparation | Campaign branch: `8dab95680` original extraction; `35cba15b6` validation split; `4c19d65bd` annotation correction/test | 186 baseline and candidate passes; final 347-test integrated union passed. Initial extraction review `01a1e2d0-ae99-7523-b9e0-64b4b518b767` accepted; split review `01a1e2de-5a6a-7032-afd7-44768421d105` blocked on the annotation; follow-up review `01a1e2e0-4afd-7cb3-a22f-339810a07563` accepted. |
| A — Atlas/launch verification | Campaign branch | Atlas pair blocked by PR #227; preflight and canonical validator had no justified source change. Preflight/render tests passed 48 integrated. |
| D — CLI and coordination | Campaign branch | Blocked by PR #215 ownership on all three listed paths. |
| E — Gate-0 execution | `codex/codescene-gate0-analysis-20261116` / read-only analysis | `NO_CHANGE_JUSTIFIED`; no implementation or Gate promotion. |

The current source candidate SHA is `4c19d65bd9f5a21b28aea2ee0e10cb64c3dc2422` (PR #285 head when CodeScene delta 8441241 was produced). The final integrated regression union passed **347 tests** across six snapshot/temporal, four real-source, and two launch/preflight files. Before adding the annotation regression test, the corresponding union passed 346. Lane-level RED was honestly recorded as `NOT_OBSERVED` for both pure extractions; the later annotation defect had a legitimate failing `get_type_hints` test and passed after correction.

### Safety and quality evidence

- Source snapshot equivalence: exact before/after six-suite pass counts (247/247); extraction retains no-follow/source identity, byte quotas, digest, final fstat, refusal codes, and original atomic publication/cleanup flow.
- Real-source equivalence: exact before/after five-suite pass counts (186/186); extraction retains authorization-before-probe, snapshot/probe binding, before/after source mutation checks, retrieval identity/refusals, and downstream refinement/publication order.
- Integrated source+test union: 347 passed across six snapshot/temporal, four real-source, and two preflight/render-pack files.
- `git diff --check` passed on all candidates. CodeScene deltas 8441241, 8441278 and 8441309 passed all six quality gates; independent reviews accepted the final snapshot and real-source candidates with no blocking findings.
- No real/protected media, authentic model, provider, weights, Gate promotion, or canonical-main integration was used.
- `scripts/verify-workspace.sh --feature-worktree --expected-head 353bd39a09a05b97ee4a0d9444c7f458edc28fda` passed. It reported one skipped/`NOT_OBSERVED` check because external reference sources are unavailable in the isolated worktree. Its development source-authorization control was explicitly `DISABLED_BY_OWNER`, not a failure.
- Gitleaks scanned 12 campaign commits from initial main `96e14fd…` through report head `353bd39…`; it reported no leaks. The original dirty checkout and `.env.local` were not scanned or changed.
- CodeScene delta 8441170 initially failed on both extracted helpers (complexity, plus excessive arguments on `_copy_verified_source`). After splitting snapshot checks, delta 8441201 still failed only on `_retrieve_real_source_hits`. The next repair split result validation into its own helper; delta 8441241 then passed all six quality gates and reported Code Health improvements in both source files. No thresholds or suppressions changed.

## Before/after assessment

Two internal responsibilities are now easier to inspect in isolation: verified snapshot copying and real-source retrieval validation. Their callers retain security/evidence sequencing and publication ownership. Both changes preserve public contracts and existing refusal behavior under the tested synthetic characterization suites. CodeScene delta 8441241 reports snapshot `1.29→1.30` and real-source `3.46→3.57` on its PR comparison; these are delta values, distinct from the fresh full-scan baseline health in the inventory. Five files across two PRs remain ownership-blocked; the rest were either sufficiently decomposed, unchanged paired evidence, a healthy control, or lacked a demonstrated safe extraction.

## Consolidated owner decisions

1. Reconcile ownership of the atlas test path with PR #227 and the CLI/coordinator/product-query paths with PR #215 before work resumes on those files.
2. Review the campaign PR and decide whether to authorize integration to canonical `main`. No merge is authorized by this report.

## Final recommendation

`PARTIAL_READY_WITH_BLOCKED_PACKETS` — review the verified source candidate after CI and available CodeScene PR checks complete; resolve the two active PR ownership conflicts before finishing the blocked packets. Do not interpret the baseline Code Health scores as post-change evidence.
