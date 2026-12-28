# VIP Post-#665 Implementation Work Packages (`d80949e19`)

> **PLANNING ONLY — DO NOT EXECUTE WITHOUT SEPARATE OWNER AUTHORIZATION.**  
> Every finding in [`findings.json`](findings.json) (`28` total, `28 CONFIRMED`) is mapped below to a bounded Work Package, existing PR disposition, defer trigger, or no-action rationale. Parallel packages within the same wave have **strictly disjoint write boundaries**.

## 1. Complete Finding-to-Package Disposition Matrix (28/28)

| Finding ID | Pri | Disposition | Target WP / Existing PR | Notes |
| --- | --- | --- | --- | --- |
| `TP-001` | P1 | `WORK_PACKAGE` | `WP-01` (Wave 1) | Add `st_ctime_ns` check to unbounded `_read_stable`; coordinate with PR `#674`. |
| `DB-001` | P1 | `WORK_PACKAGE` | `WP-02` (Wave 1) | Guard `DiscoveryModel.select(_:)` with context/settings/operation token & cancellation. |
| `RM-01` | P1 | `WORK_PACKAGE` | `WP-03` (Wave 1) | Add bounded per-source grouping/diversity option before `top_k` truncation. |
| `CC-001` | P1 | `WORK_PACKAGE` | `WP-04` (Wave 2) | Add explicit `timeout=` to the 15 unbounded `subprocess.*` calls across 9 files. |
| `RM-03` | P1 | `EXISTING_PR` | PR `#673` (`c087f98cd`) | Adopt only with coordinated `personal_local_search_session` SHA-256 update. |
| `QG-001` | P1 | `EXISTING_PR` | PR `#634` | Align Gate-1 L2 norm tolerance; keep single writer with `CC-003`. |
| `IR-01` | P1 | `NO_ACTION` | Constraint for `WP-06` | Protect `producer_source_tree_sha256` allowlist before moving persistent-index helpers. |
| `CC-002` | P1 | `DEFER` | Reconsider after Wave 1 | High-churn coupling `mcp_server.py` <-> `personal_delivery.py`. |
| `QG-003` | P1 | `NO_ACTION` | Parked Gate-3 boundary | Clean except 5 lazy CLI imports; Gate 3 remains deferred/preserved. |
| `MH-001` | P1 | `NO_ACTION` | Baseline documentation | Denominator/calibration documented in `REPORT.md`. |
| `MH-002` | P1 | `DEFER` | Monitor critical-rule `>= 9.0` | Revisit the 10 active files only on next functional touch. |
| `MH-003` | P1 | `WORK_PACKAGE` | `WP-05` (Wave 2, admin) | Triage/close 30 already-landed stacked PRs separately under Owner review. |
| `TP-002` | P2 | `EXISTING_PR` | PR `#675` (`801139e98`) | Resolve `CodeScene main FAILURE` before merging `ordinary_v2_build.py`. |
| `TP-003` | P2 | `EXISTING_PR` | PR `#604` | Local registry transaction decomposition; verify against `d80949e19`. |
| `IR-02` | P2 | `NO_ACTION` | Verified fix (`1bd5974cd`) | Bounded `SQLITE_CANTOPEN` retry already covered by tests. |
| `IR-03` | P2 | `WORK_PACKAGE` | `WP-06` (Wave 2) | Add `os.O_NOFOLLOW` to `WriterLock.__enter__` respecting `IR-01` provenance. |
| `IR-04` | P2 | `DEFER` | Trigger: next functional edit | `video_persistence.py` hotspot decomposition gated on `IR-01`. |
| `DB-002` | P2 | `WORK_PACKAGE` | `WP-02` (Wave 1) | Add `O_NOFOLLOW`/size-cap on load and `0600` creation mode on save. |
| `DB-003` | P2 | `WORK_PACKAGE` | `WP-02` (Wave 1) | Attach `.onChange(of: workspace)` reload to `MCPAccessPanel`. |
| `RM-02` | P2 | `DEFER` | Trigger: profile shows hot path | Duplicate O(N×D) L2 norm validation in `video_retrieval.py`. |
| `RM-04` | P2 | `NO_ACTION` | Invariant confirmed | Native integer PTS and timebase preserved verbatim in synthetic checks. |
| `RM-05` | P2 | `EXISTING_PR` | PR `#612` | Gate `relative_path` emission behind `include_relative_path`. |
| `CC-003` | P2 | `DEFER` | Coordinate with PR `#634` | Document 3 L2 norm tolerance tiers (`1e-12`, `1e-9`, `1e-6`). |
| `CC-004` | P2 | `DEFER` | Trigger: functional touch | Consolidate duplicate helpers only when allowlists allow. |
| `CC-005` | P2 | `DEFER` | Trigger: measured bottleneck | Unbounded reads / caching guided by micro-benchmark (`6.708 ms` -> `<0.001 ms`). |
| `MH-004` | P2 | `NO_ACTION` | Historical metric note | Stacked-branch merge churn accounted for in `REPORT.md`. |
| `QG-002` | P2 | `DEFER` | Overlaps `#601`, `#623` | Remove unused `policy_path` and duplicate `candidate` checks in `src/gate2/verify.py`. |
| `QG-004` | P2 | `DEFER` | Trigger: next test failure | Split mega-tests (>1,000 LOC) only when adding new cases. |

## 2. Ordered Waves & Disjoint Write Boundaries

### Wave 1 — Immediate P1/P2 Correctness, Custody & UI Safety (Parallel, Disjoint)

| WP | Findings | Mode | Exclusive Write Boundaries | Dependencies | Effort |
| --- | --- | --- | --- | --- | --- |
| `WP-01` | `TP-001` | Focused PR | `src/vip_fvs/ordinary_v2_output_evidence.py`, `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py` | None (reconcile with PR `#674`) | S (1–2h) |
| `WP-02` | `DB-001`, `DB-002`, `DB-003` | Focused PR | `apps/macos/VIPDesktop/Sources/DiscoverySearch.swift`, `apps/macos/VIPDesktop/Sources/DesktopSettingsStore.swift`, `apps/macos/VIPDesktop/Sources/MCPAccess.swift`, `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift` | None | M (0.5–1d) |
| `WP-03` | `RM-01` | Focused PR | `src/vip_fvs/video_retrieval.py`, `tests/vip_fvs/unit/test_video_retrieval.py` | None | S–M (2–4h) |

- **Acceptance criteria & rollback:**
  - `WP-01`: Add `st_ctime_ns` to `_read_stable` so post-open `replace` raises `OrdinaryV2OutputInspectionDenied: OUTPUT_FILE_CHANGED_DURING_READ` in both bounded and unbounded modes. Verify with `PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py`. Rollback: revert single commit.
  - `WP-02`: Capture `startupContextID`, `startupSettings`, and operation token in `DiscoveryModel.select(_:)`; check `Task.isCancelled` before mutating UI state. Add `O_NOFOLLOW`/size cap in `DesktopSettingsStore.load` and atomic `0600` creation mode in `save`. Attach `.onChange(of: workspace)` in `MCPAccessPanel`. Verify via `swift test` (when authorized on macOS). Rollback: revert single commit.
  - `WP-03`: Preserve deterministic ordering and native PTS/timebase while offering per-source grouping before `top_k` truncation so repeated hits from a single video do not crowd out other sources. Verify with `PYTHONPATH=src:experiments:scripts python -m pytest -q tests/vip_fvs/unit/test_video_retrieval.py`. Rollback: revert single commit.

### Wave 2 — Reliability Hardening & PR Hygiene (After Wave 1)

| WP | Findings | Mode | Exclusive Write Boundaries | Dependencies | Effort |
| --- | --- | --- | --- | --- | --- |
| `WP-04` | `CC-001` | Teamwork (multi-file) | `src/vip_fvs/cli_multi_source.py`, `experiments/persistent_local_index/generation_provenance.py`, `experiments/persistent_local_index/media.py`, `src/gate2/runner.py`, `src/vip_fvs/eg2_qualification.py`, `src/vip_fvs/coordinator.py`, `src/vip_fvs/local_v2_authority.py`, `src/gate0/stages/preflight.py`, `src/gate0/feasibility/macos_stage_b_evidence_constants.py` | After `WP-01` | M (0.5–1d) |
| `WP-05` | `MH-003` | Focused admin review | GitHub PR metadata only (no code edits) | None | S (1–2h) |
| `WP-06` | `IR-03` (guarded by `IR-01`) | Focused PR | `experiments/persistent_local_index/storage.py`, `experiments/persistent_local_index/tests/test_storage.py` | After `WP-04` (`generation_provenance.py` single writer) | S (1–2h) |

## 3. Proposed First-Wave Prompt (DO NOT START)

```text
PROPOSED FIRST-WAVE PROMPT ONLY — DO NOT START WITHOUT SEPARATE OWNER AUTHORIZATION

Base: d80949e19277580417ff2f52105d217fe2743fc7
Execute Wave 1 from docs/audits/vip-swarm-d80949e19/implementation.md in three
disjoint isolated worktrees (no overlapping writers, TDD first):
1. WP-01 (TP-001): add st_ctime_ns verification to _read_stable in
   src/vip_fvs/ordinary_v2_output_evidence.py with a post-open replace regression test.
2. WP-02 (DB-001, DB-002, DB-003): guard DiscoveryModel.select(_:) against stale
   context/settings/cancellation, harden DesktopSettingsStore load/save permissions,
   and add .onChange(of: workspace) reload to MCPAccessPanel.
3. WP-03 (RM-01): add per-source grouping before top_k truncation in
   src/vip_fvs/video_retrieval.py while preserving native integer PTS/timebase.
Run targeted tests, git diff --check, and secret audit. Open separate draft PRs
against main. Do not merge or touch parked Gate 3 code.
```
