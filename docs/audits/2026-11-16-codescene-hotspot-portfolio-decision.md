# CodeScene hotspot portfolio — evidence and planning decision (2026-11-16)

> **Status:** EVIDENCE_RECORDED / IMPLEMENTATION_NOT_AUTHORIZED. This is a documentation-only, owner-requested reconciliation. It is **not** a CodeScene scan, an alpha acceptance, a test receipt, a quality waiver, a Goal assignment, a gate promotion, or a refactoring implementation grant.

## 1. Scope, provenance and freshness

- CodeScene project: [86915](https://codescene.io/projects/86915); full-repository analysis: [8439487](https://codescene.io/projects/86915/jobs/8439487/results).
- CodeScene [analysis scope](https://codescene.io/projects/86915/jobs/8439487/results/scope/analysis-data/analysis-scope): analyzed at **2026-11-16 02:00:36 UTC**; history since **2026-09-12 05:57:39 UTC**; scanned **main@21fa1dc6d15ccfb0e7b4dad666be9e1cff21e4a7**.
- GitHub live main independently read back at preparation: **96e14fd69ce464f7fd621bea3d46556f0f09568b**, the standard merge commit of [PR #282](https://github.com/Centaurioun/video-intelligence-pipeline/pull/282), whose accepted head was **a14a6903b045fcf692927672ff23c6827c93c954**. PR #282 is **MERGED**, not an open draft; PR #288 never existed. Package 2’s merge does not authorize Owner enrollment, real-source use, Package 3, or Gate promotion.
- **Staleness boundary:** analysis 8439487 describes the **pre-PR #282** tree only. The merge added native Source Authority components without directly editing the 16 tracked paths, but its effects on the integrated tree are **NOT_OBSERVED by this scan**. Rerun a full CodeScene analysis on the new exact main before using these numbers as a current baseline.
- The 16-file inventory, X-Ray rows, and six orange map-marker identities were reported through the Owner-provided Codex **Brave-browser inspection** of CodeScene, with source URLs below. They are **reported instrument measurements**, not independently reproduced by a new scan in this documentation task. Function complexity and change counts are CodeScene’s history-window measurements, not defects by themselves.
- Tests and coverage for this portfolio: **NOT_OBSERVED**. No model, provider, protected media or archive operation occurred. A separate dirty legacy worktree was reported by the Codex audit; it was not modified or treated as a safe write lane.

## 2. All 16 assessed files

A value pair reflects two displayed CodeScene values of unspecified interpretation; it must **not** be silently interpreted as a before/after trend. The six official recommendation scores below are from the system-map marker panel, whose rounding can differ from file-level values.

| Group | Repository path | Code Health shown | Notable X-Ray evidence | Disposition |
|---|---|---|---|---|
| Source / temporal | src/vip_fvs/source_snapshot.py | 1.29 | capture: 1 change / 154 LoC / CC 56; bind_temporal_authority_v2: 0 / 141 / 57; verify_snapshot_evidence: 0 / 77 / 56 | Safety-contract audit first; no auto-refactor |
| Source / temporal | src/vip_fvs/real_source_service.py | 5.21 / 3.46 | prepare_real_source: 11 / 254 / CC 103; _validate_prepare_authorization: 2 / 88 / 38 | High-maintenance hotspot; behavior-preserving design only |
| CLI / Gate | src/vip_fvs/cli.py | 7.27 / 3.52 | _preview_real: 4 / 88 / CC 26; _prepare_real: 3 / 82 / 25 | Defer; preserve CLI/authorization behavior |
| CLI / Gate | src/vip_fvs/coordinator.py | 6.01 / 4.63 | run_vertical_slice: 2 / 103 / CC 42; SyntheticVerticalSliceServices.run: 3 / 283 / 28 | Defer; synthetic/real isolation |
| CLI / Gate | src/gate0/execution.py | 3.56 | _stage_evaluate: 6 / 105 / CC 25; _load_human_gold_document: 2 / 106 / 28 | Gate-owned; no assumed alpha necessity |
| Verification | scripts/verify-remaining-work-atlas.py | 2.54 / 2.52 | verify_launch_pack: 7 / 285 / CC 102; verify_atlas: 5 / 326 / 109 | Later pilot candidate; control-plane safeguards |
| Verification | scripts/preflight-remaining-work-launch.py | 4.63 | packet_preflight: 6 / 390 / CC 124; workspace_preflight: 5 / 84 / 28 | Defer; preserve launch allow/deny rules |
| Verification | scripts/validate_canonical_history_manifest.py | 8.55 | _validate_run_identity: 4 / 7 / CC 4; pull_request_event_identity: 0 / 29 / 9 | No priority promotion |
| Test | tests/vip_fvs/unit/test_real_source_temporal_authority.py | 6.49 / 6.21 | _prepare: 4 / 90 / CC 8 | Preserve adversarial coverage |
| Test | tests/scripts/test_verify_remaining_work_atlas.py | 6.95 | Duplicated blocks and large scenarios; overlapping PR #227 path | Do not write before owner reconciliation |
| Test | tests/scripts/test_preflight_remaining_work_launch.py | 8.42 | make_packet_repo: 2 / 113 / CC 4 | Preserve fixture authority |
| Test | tests/vip_fvs/integration/test_real_source_prepare.py | 9.31 / 8.47 | test_prepare_real_source_seals_awaiting_editorial_bundle_without_synthetic_probe: 6 / 74 / CC 1; audio-first stream test: 1 / 173 / CC 4 | No high-complexity/high-churn intersection |
| Test | tests/scripts/test_render_remaining_work_launch_pack.py | 9.1 | _write_launch_bootstrap_v2: 4 / 20 / CC 1; duplicated tests at CC 1–2 | Not a priority for cleanup |
| Test | tests/vip_fvs/integration/test_product_index_query.py | 9.1 / 9.69 | CountingEngine.query: 0 / 4 / CC 2 | No isolated score-chasing |
| Test | tests/vip_fvs/unit/test_real_source_service.py | 9.69 | _auth: 2 / 41 / CC 1 | No isolated score-chasing |
| Healthy comparator | src/vip_fvs/bounded_admission.py | 10 | No Code Health finding; 198 LoC | **NO_CHANGE** |

For each file’s complete history-window function table, start at its [Hotspots/X-Ray page](https://codescene.io/projects/86915/jobs/8439487/results/code/biomarkers) and select the filename. **No significant internal temporal coupling / no structural recommendations** were reported for the three supplementary X-Rays (canonical history validator, real-source prepare test, render-launch test). The absence of an internal coupling recommendation does **not** prove that those files have no external dependencies.

## 3. Six official CodeScene refactoring targets — marker-panel evidence

These are the **six individually selected orange “Recommended refactoring target” markers** in [CodeScene Technical Debt system map](https://codescene.io/projects/86915/jobs/8439487/results/code/technical-debt/system-map#refactoring-target-type). Values are marker-panel Code Health, not arbitrary ranking scores.

| Official target | Map-panel health | Exact CodeScene evidence |
|---|---:|---|
| scripts/verify-remaining-work-atlas.py | 2.51 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fscripts%2Fverify-remaining-work-atlas.py) |
| tests/scripts/test_verify_remaining_work_atlas.py | 6.94 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Ftests%2Fscripts%2Ftest_verify_remaining_work_atlas.py) |
| src/vip_fvs/source_snapshot.py | 1.28 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Fsource_snapshot.py) |
| src/vip_fvs/real_source_service.py | 3.45 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Freal_source_service.py) |
| src/vip_fvs/cli.py | 3.52 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Fcli.py) |
| src/gate0/execution.py | 3.56 | [Report](https://codescene.io/projects/86915/jobs/8439487/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fgate0%2Fexecution.py) |

**Mapping caveat:** the map says “No architectural components defined”; its **local** refactoring opportunities are unavailable without defined components and a new scan. This does not invalidate the individually observed **global** target identities. No configuration or Goal was changed.

## 4. Historical debt and ownership reconciliation

The frozen [alpha backlog, D08](../project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md) preserves an **older 17-file / 23-finding** CodeScene exception accepted for [PR #266](https://github.com/Centaurioun/video-intelligence-pipeline/pull/266) only; the historic failed check must not be rewritten into a PASS.

Exactly **three of the 16 assessed file paths** overlap that historic 17-file list:

1. src/vip_fvs/cli.py
2. src/vip_fvs/real_source_service.py
3. scripts/verify-remaining-work-atlas.py

This is **filename overlap only**; finding identity, severity and resolution equivalence are **NOT_OBSERVED**. The remaining new scan observations are **SUGGESTED_NOT_APPROVED** unless independently mapped to an existing commitment or a proved alpha blocker. No hotspot is presently demonstrated to be MUST_FOR_ALPHA.

[Draft PR #227](https://github.com/Centaurioun/video-intelligence-pipeline/pull/227) was independently checked as open at **c47ee0713edf1da3e572bd1f9eb7af070b6c4594**, with changed path **tests/scripts/test_verify_remaining_work_atlas.py**; its body contains an older “latest head” statement. The actual GitHub head is authoritative. Do not assign another writer to that test path before explicit ownership reconciliation; do not delete, reset or retire that branch.

The previous audit reported a dirty legacy checkout with many changes. Its present state is **NOT_OBSERVED by this GitHub-only reconciliation**, and it must not be treated as a clean implementation worktree.

## 5. DMAIC, six refinement challenges and decision

- **DEFINE:** 15 potential maintenance targets plus one healthy control, while preserving the Owner’s single-video SigLIP2 Base alpha freeze and all Gate/authority restrictions.
- **MEASURE:** CodeScene full-scan SHA/date, 16 file values, 13 initially open plus 3 later opened X-Ray reports, and six verified official map markers. Coverage and portfolio test outcomes are **NOT_OBSERVED**.
- **ANALYZE:** Complex control flow concentrates in real-source authorization/PTS, snapshot capture/publication, atlas validation, and launch preflight. This could reflect real safety invariants. Code Health alone is not proof of a defect.
- **IMPROVE (future/conditional):** choose bounded source-plus-test packets, not a one-PR monolith or 16 automatic single-file PRs.
- **CONTROL:** fresh exact-SHA CodeScene, targeted and full relevant CI, pre/post refusal and serialized-artifact equivalence, adversarial test inventories, independent review, and new main readback. No quality suppression or threshold weakening.

Six refinements applied: (1) verified scanned versus current main identity; (2) challenged “lowest score first” against churn and alpha impact; (3) tested file-size explanations against function-level complexity; (4) mapped cross-file/security and active-PR ownership; (5) selected a **conditional** limited pilot; (6) rejected “Code Health improvement = behavioral correctness” as a completion claim.

**Risk controls:** authorization must precede media/model access; preserve source identity/digests and immutability; native integer PTS/timebase (never VFR time inferred from nominal FPS); typed evidence classes and fail-closed publication; canonical bytes/digests and exact SHA/ownership checks; test identity/negative assertions; no stale-base integration. A security-critical code label may be warranted without a known defect, but no CodeScene Goal is assigned by this record.

## 6. Conditional refactoring portfolio (NOT authorization)

| Candidate packet | Scope and sequence | Hard stop / dependency |
|---|---|---|
| **P1: atlas verifier pilot** | verify_launch_pack first, with tests/scripts/test_verify_remaining_work_atlas.py and, only if needed, test_render_remaining_work_launch_pack.py | **BLOCKED** on #227 ownership and alpha freeze; unchanged exit codes, diagnostics, manifest/digest/launch refusal contracts |
| **P2: snapshot/temporal** | source_snapshot capture/verification/binding plus source-snapshot and temporal-authority tests | Safety-contract mapping before any refactor; preserve no-follow, quota, immutability, measured PTS, atomic publication |
| **P3: real-source prepare** | prepare_real_source plus service/integration tests | After relevant P2 contract confirmation; maintain grant validation order and publication semantics |
| **P4: CLI flows** | authorization/prepare/preview and product routing plus focused CLI tests | Depends on P3 and current grant contract; preserve public CLI/refusal semantics |
| **P5: launch preflight** | packet_preflight then workspace_preflight plus tests | Depends on atlas contract if shared; unchanged readiness and ownership gates |
| **P6: independent remaining** | canonical-history validator, coordinator, Gate-0 execution as *separate* narrow proposals | Need their individual contract/owner and actual benefit; no new Gate work |
| **P7: tests** | no standalone cleanup campaign | Keep adversarial tests paired with owning product packet; no assertion reductions |

**Scheduling ruling:** The [Owner Alpha Feature Freeze](../project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md) and [alpha backlog](../project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md) govern. No broad CodeScene-driven maintenance before alpha without an explicit scope exception; a genuinely measured AC-01…AC-07 blocker needs a narrow, separately authorized minimum fix. Historical D08 commitments are preserved, not automatically promoted.

## 7. Fresh main-scoped CodeScene scan — 2026-11-16 supplement

> **Outcome: PARTIAL target reconciliation; full scan COMPLETE.** This addendum was supplied by the Owner from a bounded Codex Brave-browser inspection, not independently initiated/reproduced by the GitHub-only documentation writer. It supersedes the prior **scan pending** state without overwriting historical scan 8439487.

- New complete [CodeScene analysis 8440649](https://codescene.io/projects/86915/jobs/8440649/results?scope=month&aspect=#code-health) and [Analysis Scope](https://codescene.io/projects/86915/jobs/8440649/results/scope/analysis-data/analysis-scope) report scanned **main@96e14fd69ce464f7fd621bea3d46556f0f09568b**, matching GitHub main independently verified for this document update.
- Analyzed at **2026-11-16 04:19:39 UTC** (reported duration 27 seconds); same history start as 8439487 (**2026-09-12 05:57:39 UTC**).
- The new scan includes **Swift** in addition to Python and TypeScript; thus code volume and composition changed. A Code Health shift is not proof of technical-debt resolution.

| Metric | Historical 8439487, main@21fa1dc6… | Fresh 8440649, main@96e14fd6… | Reported change |
|---|---:|---:|---|
| Average Code Health | 7.4 | 7.5 | +0.1 |
| Hotspot Code Health | 5.4 | 5.4 | Unchanged |
| Prioritized refactoring files | 6 | 6 | Unchanged |
| Files declining in Code Health | 42 | 42 | Unchanged |
| Files improving in Code Health | 4 | 4 | Unchanged |
| Rising hotspots with declining Code Health | 26 | 24 | −2 |
| Analyzed lines of code | 114,612 | 115,812 | +1,200 |
| Analyzed languages | Python, TypeScript | Python, TypeScript, Swift | Added Swift |

### 7.1 Verified current official target membership and fresh Code Health (6 of 6)

The [fresh technical-debt system map](https://codescene.io/projects/86915/jobs/8440649/results/code/technical-debt/system-map#refactoring-target-type) and six selected Code Health panels identify the **same six official targets** as historical scan 8439487. All six current identities and two-decimal panel values are **VERIFIED by Owner-supplied Codex Brave inspection**; the six fresh file report tabs were also available for read-only inspection during this documentation amendment.

The UI label is **Code Health**. The panel renders two decimal places. Some views also expose a higher-precision *level indicator*, which must **not** be substituted for the displayed Code Health score or for a historical trend-chart value.

| Fresh official target path | Displayed Code Health (8440649) | Owner-reported higher-precision level indicator | Exact fresh CodeScene file report |
|---|---:|---:|---|
| `scripts/verify-remaining-work-atlas.py` | **2.51** | 2.516204595565796 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fscripts%2Fverify-remaining-work-atlas.py) |
| `tests/scripts/test_verify_remaining_work_atlas.py` | **6.94** | 6.947345733642578 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Ftests%2Fscripts%2Ftest_verify_remaining_work_atlas.py) |
| `src/vip_fvs/source_snapshot.py` | **1.28** | 1.286624789237976 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Fsource_snapshot.py) |
| `src/vip_fvs/real_source_service.py` | **3.45** | 3.457221031188965 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Freal_source_service.py) |
| `src/vip_fvs/cli.py` | **3.52** | 3.523598909378052 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fvip_fvs%2Fcli.py) |
| `src/gate0/execution.py` | **3.56** | 3.563415288925171 | [Report](https://codescene.io/projects/86915/jobs/8440649/results/code/hotspots/biomarkers?name=video-intelligence-pipeline%2Fsrc%2Fgate0%2Fexecution.py) |

**Target membership delta:** zero added, zero removed among the six officially recommended files. This observation is about *membership*, not about changes in individual scores, source defects or alpha acceptance.

### 7.2 Historical score comparison limitation

The earlier §3 historical CodeScene system-map selected panels for analysis **8439487** were recorded as:

| File | Historical reported panel (8439487) | Fresh directly selected panel (8440649) | Individually certified delta |
|---|---:|---:|---|
| `verify-remaining-work-atlas.py` | 2.51 | 2.51 | **NOT_OBSERVED** |
| `test_verify_remaining_work_atlas.py` | 6.94 | 6.94 | **NOT_OBSERVED** |
| `source_snapshot.py` | 1.28 | 1.28 | **NOT_OBSERVED** |
| `real_source_service.py` | 3.45 | 3.45 | **NOT_OBSERVED** |
| `cli.py` | 3.52 | 3.52 | **NOT_OBSERVED** |
| `execution.py` | 3.56 | 3.56 | **NOT_OBSERVED** |

The displayed **two-decimal values in the earlier recorded map panels happen to match the fresh recorded values**. This is a comparison of two previously recorded panel observations, **not** an independently recaptured, like-for-like historical file-level delta table. In this amendment, direct access to the old browser tabs failed its browser security pre-check; no bypass was attempted. Historical report trend-chart numbers such as **2.54/2.52** for the atlas script and **6.95/6.95** for its test are separate measurements and must not be mixed with two-decimal map-panel readings. Do not claim a certified per-file improvement, regression or unchanged trajectory based on rounded matching values alone.

### 7.3 Decision and remaining evidence

The fresh scan does **not** change P1–P7 scheduling, the 2026-11-14 Owner Alpha Feature Freeze, PR #227's still-open shared test-path ownership restriction, or the conclusion that **no hotspot refactor is presently proven MUST_FOR_ALPHA**. CodeScene Goals, profiles, suppressions and project configuration were not modified.

- **COMPLETE:** full current-main scan; analysis identity and aggregate metrics; exact **6/6 current official refactoring targets and fresh Code Health panel values**; official membership comparison (no additions/removals).
- **PARTIAL / NOT_OBSERVED:** independent like-for-like recapture of the six old 8439487 Code Health panels; portfolio test coverage and fresh behavioral execution evidence.
- **NOT AUTHORIZED:** code remediation, Gate promotion, source/media/model execution or CodeScene policy changes.

## 8. Next steps and evidence acceptance

1. **No further broad CodeScene investigation is required** for target membership or current scores. If a certified before/after file-level delta is genuinely needed later, perform a **bounded, read-only** inspection of six *historical* 8439487 Code Health panels, clearly distinguishing their panel label from chart or level-indicator values; avoid bypassing any browser security check.
2. Keep this audit as durable evidence, with both scan SHAs/IDs intact. **PR #283 remains draft**, subject to ordinary documentation review/merge authority; do not auto-merge.
3. Keep refactoring **DEFERRED** absent a demonstrated AC-01…AC-07 blocker or a separate Owner authorization after alpha. Before a future P1 pilot, reconcile PR #227 ownership and worktree exclusivity.
4. Follow the [State Maintenance Protocol](../project/STATE_MAINTENANCE_PROTOCOL.md) for any subsequent current-state/handoff edits.

**Explicit exclusions:** no code/refactoring, CI configuration changes, CodeScene Goal/profile/suppression changes, protected source/media or model operation, Owner key enrollment, Package 3 launch, Gate promotion, branch destruction, or merge-to-main authorization from this record.
