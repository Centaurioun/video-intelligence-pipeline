# 00 — Executive Summary & Handover

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01`  
**Terminal Status:** `VIP_UI_REGRESSION_AUDIT_COMPLETE_WITH_LIMITATIONS`  
**RC02 Baseline:** `c02f53297f5e1d4714932e3d21eeccaeb795659b`  
**Codex Candidate:** `~/.codex/vip-native-ui-figma-parity` (`codex/vip-native-ui-figma-parity`, HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`, dirty tree)  
**Authorization Notice:** This is a **read-only audit**. No app, production code, runtime pointer, preference, MCP config, operational data, source media, or Figma artifact was modified. No implementation (`P1`–`P5`) is authorized until Owner architectural review.

---

## 1. Executive Summary

The UI regression in the Codex candidate is **real, reproducible in source, and fully reversible without data loss**:

1. **Root-shell regression (`F-01`):** Codex commit `8af2150fb` deleted the `if discoveryWorkspace != nil` branch in `VIPDesktopApp.swift:5413-5420`, unconditionally mounting the historical `DiscoveryView` shell instead of RC02's working `PersonalLibraryManagementView` root.
2. **Startup / bridge path mismatch (`F-02`):** Non-DEBUG `BridgeLaunchConfiguration` in `VIPDesktopApp.swift:310-325` hardcodes `~/VIP-Workspace/runtime/current/launchers/vip-runtime.sh` and surface `"desktop"` instead of `~/VIP-Discovery` / `"personal-desktop"`. Because `~/VIP-Workspace/runtime/current` does not exist on this host, `/bin/sh` exits immediately → `processExited` → `transportUncertain("processExited")`.
3. **Uncommitted contract break (`F-03`):** The dirty Codex working tree changes `ManagedLibraryReply.Hit.source_revision_id` to non-optional `String`, breaking decoding against RC02 `library_search` replies that omit it.
4. **Operational RC02 & data are intact (`F-04`, `F-09`):** Signed `~/Applications/VIP Discovery.app` (`a1ecc1cc…`) and `~/VIP-Discovery/runtime/current -> releases/31695f19fe82-d34f7857bbe7` are intact. All SQLite stores in `~/VIP-Discovery` are healthy (`lib_777eab2f…` `COMPLETE` 411 units / 823 previews; `lib_39ab6231…` 2× `COMPLETE` 77 units / 3 previews; `job_units == job_checkpoints == 565`; `collections.sqlite3` intact). Rollback readiness is **READY** at the pointer/config layer. An unbound temporary Codex dev bundle (`/private/tmp/vip-native-ui-nui02.app`, PID `82497`) was still running at audit time.
5. **Qualification escaped (`F-05`):** Focused Swift unit tests and Python parity tests (`2767 passed / 99 failed`, 0-byte diff) passed because they never exercised the `VIPDesktopApp.body` root switch, live populated bridge IPC, or rendered GUI. `nuifig02` ended `INTERRUPTED_UNCERTAIN` and `nuifig03` exited early without stderr.

---

## 2. Report Index

| # | Report | Role |
|---|---|---|
| 01 | [01_ARTIFACT_PROVENANCE.md](01_ARTIFACT_PROVENANCE.md) | Installed app, running PID `82497`, runtime pointers, Codex worktree state |
| 02 | [02_STARTUP_BRIDGE_RCA.md](02_STARTUP_BRIDGE_RCA.md) | `VIPDesktopApp.body` & `BridgeLaunchConfiguration` startup failure trace |
| 03 | [03_RC02_CAPABILITY_MATRIX.md](03_RC02_CAPABILITY_MATRIX.md) | 13-capability RC02 source-level preservation matrix |
| 04 | [04_FIGMA_30_FRAME_MATRIX.md](04_FIGMA_30_FRAME_MATRIX.md) | 30-frame Figma traceability audit (local/repo records) |
| 05 | [05_FINDINGS_REGISTER.md](05_FINDINGS_REGISTER.md) | Consolidated, deduplicated findings register (`F-01`–`F-10`) |
| 06 | [06_DATA_PRESERVATION_AND_ROLLBACK.md](06_DATA_PRESERVATION_AND_ROLLBACK.md) | `~/VIP-Discovery` metadata/integrity check & rollback readiness |
| 07 | [07_QUALIFICATION_ESCAPE_ANALYSIS.md](07_QUALIFICATION_ESCAPE_ANALYSIS.md) | Why tests passed despite regression & 5-gate prevention strategy |
| 08 | [08_ARCHITECTURE_AND_INTEGRATION.md](08_ARCHITECTURE_AND_INTEGRATION.md) | Option A/B/C comparison & recommended Option C convergence |
| 09 | [09_REMEDIATION_PLAN.md](09_REMEDIATION_PLAN.md) | Dependency-ordered task packets `P0`–`P5`, tests & rollback criteria |
| 10 | [10_CHALLENGER_REVIEW.md](10_CHALLENGER_REVIEW.md) | Independent challenger review, dispositions & privacy check |

---

## 3. Unresolved Uncertainties & Limitations

Why terminal status is `VIP_UI_REGRESSION_AUDIT_COMPLETE_WITH_LIMITATIONS`:
- **No live Figma MCP connector:** Frame audit (`04`) used authorized local/repo records rather than live Figma reads.
- **0/30 rendered screenshot witnesses:** Native GUI rendering parity, light theme (`15:1303`), grouping semantics (`15:821`, `23:776`), and `900×620` resize (`21:1320`, `24:814`) remain `NOT_OBSERVED`.
- **Owner-viewed window:** Running PID `82497` (`/private/tmp/vip-native-ui-nui02.app`) is confirmed as the sole active VIP GUI process, but which window the Owner actually launched or viewed is `NOT_OBSERVED`.
- **Operational media privacy:** `~/VIP-Discovery/personal` and sealed generation manifests (e.g., 87-video filename list) were intentionally not opened.
- **Runtime vs. source:** `03_RC02_CAPABILITY_MATRIX.md` verifies source-level contracts (`runtime NOT_OBSERVED` for candidate GUI).

---

## 4. Recommended Next Implementation Sequence (Owner Review Required)

Strategy: **Option C — Thin Shell Convergence on RC02 Contracts** (see [08_ARCHITECTURE_AND_INTEGRATION.md](08_ARCHITECTURE_AND_INTEGRATION.md) and [09_REMEDIATION_PLAN.md](09_REMEDIATION_PLAN.md)):

- **P0:** Snapshot/preserve the dirty Codex diff before any cleanup (read-only).
- **P1:** Restore the RC02 `discoveryWorkspace != nil` root branch and fix production `BridgeLaunchConfiguration` to target `~/VIP-Discovery/runtime/current`.
- **P2:** Cherry-pick verified preview hardening (`PersonalPreviewImageResult`, `manifest_commitment_sha256` / `sampleID` / `derivativeID` checks, 10 MiB / 2 MiB decoded bounds) from `8af2150fb`.
- **P3:** Independently review and approve (or defer) the `library_samples` contract slice, keeping `source_revision_id` backward-compatible with RC02 `library_search`.
- **P4:** Incrementally bind `DiscoveryView` tabs (`Discover`, `Library`, `Collections`, `Index & System`, `Settings`) to RC02 `library_*` services; gate unsupported historical tabs.
- **P5:** Execute the 5-gate qualification strategy (`07`), verify Release `#if DEBUG` isolation of `VIP_NUI_GENERATED_WORKSPACE`, capture rendered screenshots for Owner sign-off.
