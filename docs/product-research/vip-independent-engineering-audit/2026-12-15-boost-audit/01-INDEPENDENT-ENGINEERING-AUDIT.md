# VIP-INDEPENDENT-ENGINEERING-AUDIT-01: Independent Engineering Investigation & Consolidated Audit Report

**Audit ID:** `VIP-INDEPENDENT-ENGINEERING-AUDIT-01`
**Date:** 2026-12-15
**Commissioned By:** Project Owner (Independent of prior Principal Architect, Codex Orchestrator, implementation workers, and prior reviewers)
**Repository:** `Centaurioun/video-intelligence-pipeline` (Private)
**Authorization Scope:** Read-only source/history/evidence investigation and documentation-only Draft Pull Request publication. Zero product code edits, zero builds/tests/executions, zero VM creation, zero branch/worktree mutations.

---

## 1. Executive Diagnosis

The Video Intelligence Pipeline (`VIP`) is **not** blocked from becoming a usable local-first macOS video-discovery application by an insurmountable technical flaw or a compromised development machine. It is blocked primarily by **two self-inflicted root causes**:

1. **Missing ordinary local-media startup path (`ISS-006`, `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`):** `src/vip_fvs/bridge.py:1332` calls `_build_server(args)` without a `media_presentation_authority`, which unconditionally raises `MEDIA_AUTHORITY_UNVERIFIED` at `bridge.py:1098-1099`. The only issuer in the entire codebase (`_issue_synthetic_fixture_authority_for_test` in `src/vip_fvs/media_presentation.py:70-163`) is a test-only process-local Python object sealed with `_AUTHORITY_SEAL = object()`, hard-coded to 1 synthetic source, 1 synthetic window, and a 300-second TTL. The Bridge literally cannot start ordinary local media presentation from the CLI or native app.
2. **Disproportionate governance and virtualization hold (`ISS-017`, `GOVERNANCE_OR_PROCESS_BLOCKER`):** Ordinary macOS AppKit window-restoration boilerplate (`NSPersistentUIManager`) logged during an invalid synthetic test launch (`RUL-059`) was escalated into a host-contamination hold and a blocked Parallels macOS 27 VM + external SSD provisioning project (`RUL-068`–`RUL-073`), freezing zero-conflict T6 code integration and independent T9 Python/Bridge work.

Beyond those two primary blockers, independent source-first inspection of the frozen T6 candidate (`59de7885`) and D6 integration branch (`dc758353`) establishes:

- **5 distinct confirmed software defects** (`ISS-001`–`ISS-005`) remain in the mounted SwiftUI `DiscoveryModel` (3 medium, 2 low), all fixable with small, localized edits.
- **4 confirmed architectural capability gaps** (`ISS-006`–`ISS-009`) and **1 confirmed integration/dead-code defect** (`ISS-010`) exist.
- **4 test/evidence gaps** (`ISS-011`–`ISS-014`), including a **historical test-count discrepancy** (`PROGRESS.md:296` reports 250 passing + 7 skipped, whereas static inspection finds **250 total** `func test` methods and **7 `XCTSkip`s** = **243 passing, 7 skipped**, with 0% exercising a real Bridge subprocess or mounted SwiftUI view).
- **2 environment/tooling blockers** (`ISS-015`–`ISS-016`) and **2 governance/process blockers** (`ISS-017`–`ISS-018`).
- **Total distinct open issues in audited scope:** **18** (`ISS-001`–`ISS-018`), plus **2 deferred product capabilities** (`ISS-019`–`ISS-020`), **1 unverified historical risk** (`ISS-021`), and **3 resolved historical issues** (`ISS-022`–`ISS-024`).

**Virtualization Verdict:** Parallels Desktop / a second macOS VM is **not technically necessary** for synthetic native qualification. The existing `BridgeStartupSettings.pythonPath` seam (`VIPDesktopApp.swift:138-209`, `BridgeTransport.swift:217-220`) combined with isolated `mktemp -d` `HOME`/`TMPDIR`/fixture/index/DB roots, `-ApplePersistenceIgnoreState YES`, and existing offline environment variables (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONNOUSERSITE=1`) provides clean, reproducible local-native synthetic qualification with **zero production code changes**, `< 50 MiB` estimated disk, and `< 500 MiB` estimated RAM.

---

## 2. Investigation Scope, Evidence Discipline & Verified Baselines

### 2.1. Evidence Discipline

This audit preserves VIP's canonical assertion-level media evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, with `NOT_OBSERVED` as an availability state) and supplements them with explicit engineering provenance labels:

- `VERIFIED_GIT_IDENTITY` — verified directly via `git` and `gh` against the repository and remote refs.
- `DIRECT_SOURCE_INSPECTION` — verified directly from immutable commit objects via `git show` / `git ls-tree` / `git rev-parse`.
- `HISTORICAL_EXECUTOR_RECEIPT` — claimed in prior orchestration logs/ledgers (`PROGRESS.md`, handoffs); never treated as independently verified runtime execution.
- `INDEPENDENT_REVIEW_FINDING` — established by independent challenge review.
- `DOCUMENTED_REQUIREMENT` — stated in Charter, `PRODUCT.md`, `AGENTS.md`, or frozen D6 plan.
- `INFERENCE` — logical deduction from verified facts, clearly labeled as such.
- `UNRESOLVED` — historical state where logs are absent and neither harm nor safety can be proven.

### 2.2. Mandatory Repository Identity & Baseline Verification (`VERIFIED_GIT_IDENTITY`)

| Artifact / Ref | Expected / Prompted | Independently Verified Value | Status / Notes |
|---|---|---|---|
| GitHub Repository | `Centaurioun/video-intelligence-pipeline` (private) | `Centaurioun/video-intelligence-pipeline`, `isPrivate: true`, `defaultBranchRef: main` | **VERIFIED** |
| Effective `remote.origin.fetch` | Restricted refspec noted | `+refs/heads/codex/vip07-evidence-first-discovery:refs/remotes/origin/codex/vip07-evidence-first-discovery` | **VERIFIED** (local remote-tracking refs stale for other branches; `git ls-remote` used) |
| Canonical `main` | `8b726fdb38835b808deddf6a654b22575abb3889` | `8b726fdb38835b808deddf6a654b22575abb3889` (tree `b3fc67c198965342993b29386118047158b7bcd8`) | **VERIFIED** |
| D6 Integration Branch | `codex/vip-ui-04-native-visual-media-20261215` at `dc758353...` | `dc7583533c5f258a9bf98bb52590a00da189ea43` (tree `b2956c68c05b7d36c56367c6157557e5ff64de2e`, sig `G`) | **VERIFIED** |
| Published T6 Candidate Branch | Prompted `codex/vip-ui04-d6-t6-native-visual-media-20261215` | Actual remote ref: `codex/vip-ui04-d6-t6-native-visual-20261215` (omits `-media`); HEAD `59de7885fadcdb4474267c8ed920289ad856c031` (tree `d633b8199c495b8692c83be8d50dc80bcacaab0a`, sig `G`) | **VERIFIED WITH REF-NAME DISCREPANCY** |
| Frozen D6 Plan Commit | `b2288d3190894082438e85f2d9122828a0ad1894` | `b2288d3190894082438e85f2d9122828a0ad1894` (blob `b42675e9e0b06d3aa6c09166fe8f810444e6159b`) | **VERIFIED** |
| RUL-058 Handoff Commit | `ab4da9e236e602448581d2cc21fb244d338b634a` | `ab4da9e236e602448581d2cc21fb244d338b634a` on `docs/vip-principal-architect-succession-ui04-rul058-20261215` | **VERIFIED** |
| `merge-base(D6, T6)` | — | `d9ba1a9f0e51c9d4836a36e35f02e310a529b18b` | **VERIFIED** |
| File overlap `D6` vs `T6` | — | T6 touches 10 Swift files in `apps/macos/VIPDesktop/`; D6 touches 10 Python/orchestration files (`src/vip_fvs/collections.py`, tests, `.orchestration/`). **0 overlapping files / 0 merge conflicts.** | **VERIFIED** |
| Local worktree count | — | **381** local worktrees; T6 worktree clean at `59de7885`; D6 integration worktree untouched. | **VERIFIED** |

---

## 3. Actual Product Intent & First-Principles Architecture Assessment

Reconstructed independently from the Owner's 2026-12-01 scope override (`PRODUCT.md`, `docs/project/00_PROJECT_CHARTER.md`, `AGENTS.md`) and 2026-12-08 completion-first directive (`R164`):

- **Core Product Objective:** A local-first macOS desktop application and independent MCP server that lets the Owner discover videos and moments in a personal media library using natural-language queries, inspect source-attributed visual previews with exact source-native PTS/timebase coordinates, organize retained moment/window collections, and play original source files without mutating them.
- **Explicitly Deferred / Parked:** All automated cutting, montage, rough-cut/Reels generation, timeline/NLE export, rendering, and output-QC work (`ISS-020`), plus post-UI-04 MCP parity (`ISS-019`).
- **Indispensable Technical Guarantees:**
  1. Immutable source media (read-only access, never delete/rewrite/canonicalize).
  2. Source-native PTS/timebase coordinate integrity (never fabricate sub-second timestamps or confuse display derivatives with source cuts).
  3. Assertion-level evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`).
  4. Offline-by-default local operation (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) with explicit separation of read/write and external disclosure authority.
  5. Safe filesystem identity validation (`O_NOFOLLOW` + `(st_dev, st_ino)` root pinning) and SHA-256 integrity checks for configuration and derivative artifacts.
- **Disproportionate Implementation Choices (Not Product Requirements):**
  1. Requiring a process-local Python `_AUTHORITY_SEAL = object()` weakref token (`media_presentation.py:25-27`) with a 300-second synthetic-only TTL to open a local visual library (`ISS-006`, `ISS-018`).
  2. Provisioning a Parallels macOS 27 virtual machine to run synthetic-only GUI qualification (`ISS-017`).
  3. Maintaining two unmounted SwiftUI presentation stacks alongside the mounted `DiscoveryModel` (`ISS-010`).

---

## 4. Independent Findings (Stage A — Source-First)

### 4.1. Workstream A — Native macOS Application (`59de7885`)

All inspection focused strictly on the **actually mounted** SwiftUI application (`VIPDesktopApp.swift`, `DiscoveryModel`, `LibraryWorkspaceViews.swift`, `PersonalLocalDiscoveryViews.swift`, `MediaImageCache.swift`, `BridgeTransport.swift`, `BridgeContracts.swift`).

- **Confirmed Software Defects (`DIRECT_SOURCE_INSPECTION`):**
  1. **`ISS-001` (Medium) — `selectPersonalLocalSample` PTS/image desynchronization & missing live-acceptance guard:** At `VIPDesktopApp.swift:1824-1830`, `selectPersonalLocalSample` checks `personalLocalAcceptance` instead of `livePersonalLocalMediaAcceptance`, allowing historical/unacknowledged hits to trigger `media_manifest`/`media_image` requests. Furthermore, line `1828` mutates `personalLocalMediaSelectionIndex[hit.id] = index` *before* the async fetch completes and never rolls back on failure/unavailability—leaving Sample `N`'s PTS metadata displayed over Sample `0`'s image. Additionally, `CARD` and `SELECTED` profiles write into the same `personalLocalMediaImages[hit.id]` dictionary slot (`lines 1411, 1905, 1921`, `PersonalLocalDiscoveryViews.swift:91`), causing profile overwrites.
  2. **`ISS-002` (Medium) — `selectSourceMediaSample` race condition & broken loading status prefix:** At `VIPDesktopApp.swift:2779-2790`, `selectSourceMediaSample` fails to increment `sourceMediaRequestGeneration` (unlike `selectLibrarySource` at `line 2765`), allowing rapid sample clicks to race and overwrite newer selections with stale responses. Line `2784` sets `sourceMediaStatus = "Loading source sample at PTS …"`, which breaks `LibraryWorkspaceViews.swift:86` checking `hasPrefix("Requesting")`.
  3. **`ISS-003` (Medium) — Unbounded `CGImage` retention in `sourceMediaImages` & incomplete `BridgeSource.id`:** `selectLibrarySource` (`VIPDesktopApp.swift:2770`) clears only `sourceMediaImages[source.id] = nil`, never evicting previously viewed sources from `sourceMediaImages` (`line 1415`), bypassing `MediaImageCache`'s 32 MiB budget (`MediaImageCache.swift:123, 247-252`). Separately, `BridgeSource.id` (`VIPDesktopApp.swift:725`) uses `occurrence_id ?? revision_id` without `stream_index`, causing multi-stream source collisions.
  4. **`ISS-004` (Low) — Empty-state `B->C->B` ABA status freeze (`T6-P3-EMPTY-ABA-STATUS`):** At `VIPDesktopApp.swift:286-288, 1620-1634`, returning to a prior query context after an empty result can leave stale status strings unrefreshed.
  5. **`ISS-005` (Low) — `O(N)` `media_catalog` scan per source click & dropped `geometry`:** `VIPDesktopApp.swift:2803-2821` scans `media_catalog` linearly on each source selection and discards decoded `geometry` metadata.
- **Confirmed Integration / Dead-Code Defect (`DIRECT_SOURCE_INSPECTION`):**
  6. **`ISS-010` (Low) — Two unmounted SwiftUI presentation stacks:** Static `grep` across `apps/macos/VIPDesktop/Sources/` proves that `MediaPresentationState`/`MediaPresentationViews` and `PersonalLocalDiscoveryView`/`PersonalLocalDiscoveryModel` (except one static URL helper `validatedPlaybackURL` at `VIPDesktopApp.swift:2017`) are never mounted in the running app.

### 4.2. Workstream B — Python Bridge, Authority & Media Lifecycle (`dc758353`)

- **What Works:** Serialized stdio JSON-RPC (`run_stdio`), `media_accept_snapshot`, `media_catalog`, `media_manifest`, `media_image` (`src/vip_fvs/bridge.py:55, 588-604`), T8 SQLite v2 `CollectionStore` with `window_references` (`src/vip_fvs/collections.py:17, 109-154`), and T7 cached overview.
- **What Is Blocked & Why (`ISS-006`, High):** `bridge.main()` (`src/vip_fvs/bridge.py:1332`) invokes `_build_server(args)` without `media_presentation_authority`. `_load_media_presentation_startup` (`lines 1098-1099`) unconditionally raises `ValueError("MEDIA_AUTHORITY_UNVERIFIED")`. The sole authority issuer in the repository (`_issue_synthetic_fixture_authority_for_test`, `src/vip_fvs/media_presentation.py:70-163`) requires `qualification_mode == "SYNTHETIC"`, 1 inventory entry, 1 window, 1 catalog entry, `evidence_domain == "SYNTHETIC_FIXTURE"`, and enforces a 300-second expiry (`lines 125-129`).
- **Architectural & Security Critique (`ISS-018`):** `_AUTHORITY_SEAL = object()` (`media_presentation.py:25`) and `_ISSUED_AUTHORITIES` (`line 27`) are **process-local Python objects**. They provide **zero operating-system security boundary** against trusted code executing in the same Python process. Conflating a process-local Python sentinel with OS access control prevents ordinary local app startup without adding real threat reduction beyond `O_NOFOLLOW`/inode root pinning, SHA-256 digest verification, and offline environment controls.
- **Remaining Capability Gaps:** T7 lacks live frame-preparation/admission authority (`ISS-007`, deferrable for first usable version); T9 Bridge RPC methods (`media_status`, `media_prepare`, `collection_add_window`, `collection_list_references`, `collection_remove_window`, `RETAINED_WINDOW`) are not yet wired into `bridge.py` (`ISS-008`).

### 4.3. Workstream C — Test Quality & Acceptance Evidence

- **Test-Count Discrepancy (`ISS-013`, Low):** `PROGRESS.md:296` records `"250 passed, 7 skipped, 0 failed"`. Static inspection of `apps/macos/VIPDesktop/Tests/` at `59de7885` counts **250 total** `func test...()` methods (0 `@Test`) and **7 `XCTSkip`s**—meaning at most **243 passed, 7 skipped**.
- **Mock-Only Passing Suite (`ISS-012`, Medium):** All 7 `XCTSkip`s are the real-subprocess qualification tests in `BridgeProcessQualificationTests.swift` (`lines 446, 483, 525, 575, 601, 632, 701`), gated by `PhysicalFixtureAdmission.isAdmitted(...)`. Consequently, **0%** of passing Swift tests spawn a real Python Bridge process or mount SwiftUI views.
- **Specific Blind Spots (`ISS-012`, `ISS-014`):**
  - `AcknowledgementBarrierChild` (`MediaWorkspaceIntegrationTests.swift:168, 182`) returns only 1 sample (`sample-1`), never both `CARD` and `SELECTED`, and `geometry: NSNull()`.
  - Zero tests call `selectPersonalLocalSample` or `selectSourceMediaSample`, explaining why `ISS-001` and `ISS-002` escaped.
  - `testSourceImageWithDifferentManifestCommitmentIsNotAdmitted` (`MediaWorkspaceIntegrationTests.swift:580-600`) polls only until `media_image` enters `writeRequest` (`line 593`), before async decode/rejection completes—making `XCTAssertNil(model.sourceMediaImages[source.id])` (`line 598`) susceptible to vacuous passes.
  - Manifest page identity checks test `offset` mismatch (`line 553`) but omit `limit` mismatch (`ISS-014`).
- **A01–A18 Traceability (`ISS-011`, High):** A17-S was reported on an earlier build predating RUL-061/063/065 without durable screenshot/binary provenance; A17-W has zero compliant runs; A17-F is structurally blocked by `ISS-006`.

---

## 5. Historical Reconciliation (Stage B)

| Prior Claim / Ruling | Source | Independent Finding | Reconciliation Verdict |
|---|---|---|---|
| RUL-061 (`A15` source geometry `1920x1080` / `3840x2160` / `null` vs 1M-pixel derivative cap) | `PROGRESS.md`, `BridgeContracts.swift` | Verified fixed in `59de7885` | **CONFIRMED RESOLVED (`ISS-022`)** |
| RUL-063 (P2 stale ACK / search context invalidation) | `PROGRESS.md`, `VIPDesktopApp.swift:1610-1618` | Verified fixed for `selectPersonalLocalHit` in `59de7885` | **CONFIRMED RESOLVED (`ISS-023`)** |
| RUL-065 (live-eligibility separation + manifest-to-image commitment) | `PROGRESS.md`, `VIPDesktopApp.swift:1722, 1748-1749, 1934-1965` | Verified fixed for hit selection, **but missed adjacent `selectPersonalLocalSample` (`ISS-001`) and `selectSourceMediaSample` (`ISS-002`)** | **PARTIALLY RESOLVED (`ISS-024`, new defects `ISS-001`/`ISS-002`)** |
| "250 passed, 7 skipped, 0 failed" in T6 | `PROGRESS.md:296` | Total tests = 250; 7 skipped ⇒ **243 passed, 7 skipped** | **CONTRADICTED (`ISS-013`)** |
| RUL-059 `NSPersistentUIManager` indicates VIP state persistence / host contamination | `PROGRESS.md:196-205, 309` | Zero persistence APIs (`UserDefaults`, `@AppStorage`, `@SceneStorage`, `NSPersistent*`, `FileManager`) in `VIPDesktop/Sources/` | **CONTRADICTED (AppKit boilerplate; residual unknowns documented in `ISS-021`)** |
| Parallels macOS 27 VM + external SSD required for A17-W synthetic qualification | `PROGRESS.md:364-375` (`RUL-068`–`RUL-073`) | Local-native `pythonPath` wrapper + isolated `HOME`/`TMPDIR` + `-ApplePersistenceIgnoreState YES` achieves full isolation without VM | **CONTRADICTED (`ISS-009`, `ISS-017`)** |

---

## 6. Actual Incident Assessment (Workstream D — RUL-059 / RUL-060)

- **Observed / Reported Facts (`HISTORICAL_EXECUTOR_RECEIPT`):** On 2026-12-15 (`PROGRESS.md:196-205, 309`), an invalid RUL-059 launch (`PID 56066`) passed external synthetic config/session files from `/private/tmp/vip-ui04-a17w-rul059-run1-20261215` rather than issuing authority inside the consuming Bridge child. A follow-up CUA inspection launched the bundle with no arguments (`PID 56730`). Both PIDs were terminated. No task-owned Bridge child, search, ACK, result, or WINDOW operation was observed. CoreSpotlight returned `CSIndexErrorDomain Code=-1000`. AppKit logged `NSPersistentUIManager flushAllChanges` / `writing records`.
- **Source-Supported Proof (`DIRECT_SOURCE_INSPECTION`):** `apps/macos/VIPDesktop/Sources/` has **zero** references to `UserDefaults`, `@AppStorage`, `@SceneStorage`, `NSPersistent*`, or `FileManager`. The AppKit log is standard macOS window-restoration machinery (`~/Library/Saved Application State/`), not VIP state persistence.
- **Evidence of Actual Harm:**
  - Protected archive access: **None observed.**
  - Real-model execution: **None observed.**
  - Unauthorized reservation / authority consumption: **None observed** (Bridge startup rejected external files without in-process authority).
  - VIP database mutation: **None observed.**
  - External network communication / credential exposure: **None observed.**
  - Continuing unsafe processes: **None observed** (PIDs terminated).
- **Disposition (`ISS-021`, `UNVERIFIED_RISK_OR_HYPOTHESIS`):** Because absent logs cannot prove a negative, RUL-059/060 should remain **documented as an unresolved historical execution error**—without further forensic searches and without blocking prospectively isolated local-native testing.

---

## 7. Governance, Overengineering & Virtualization Assessment (Workstreams E & F)

### 7.1. Why Governance & Orchestration Are Obstructing Delivery (`ISS-017`, `ISS-018`)

1. **Conflation of synthetic UI testing with protected real-media security boundaries:** Applying production-grade isolation (Parallels VM) to 1-source synthetic fixture tests produces massive latency with zero real threat reduction.
2. **Conflation of reversible code integration with full operational acceptance:** T6 (`59de7885`) and D6 (`dc758353`) have **zero file overlap**. Blocking T6 merge into the execution branch until GUI screenshots exist prevents clean integration and forces repeated rebases/worktrees (381 local worktrees accumulated, `ISS-016`).
3. **Artificial serialization of T9 behind T6 GUI observation:** Pure Python/Bridge T9 work (`media_status`, T8 `collection_*_window` RPC wiring) has zero technical dependency on macOS GUI screenshots.
4. **Narrow 2-file remediation loops (`RUL-061`, `RUL-063`, `RUL-065`):** Repeatedly patching one reported symptom without auditing adjacent methods in the same file (`VIPDesktopApp.swift`) allowed `ISS-001` and `ISS-002` to persist next door to the patched lines.

### 7.2. Virtualization Necessity Assessment (`ISS-015`, `ISS-017`)

The host machine (`macOS 27.0.1`, 24 GiB RAM, 39 GiB free SSD, Parallels Desktop `26.4.0`, no external SSD — `PROGRESS.md:364-375`) cannot create a macOS 27 VM without purchasing/upgrading Parallels and acquiring external storage for a ~60 GB virtual disk.

**Comparison of Qualification Arrangements:**

| Arrangement | Isolates Synthetic Fixture & DB? | Suppresses AppKit State? | Exercises Real Bridge Construction? | Production Code Edits? | Estimated Footprint | Verdict |
|---|---|---|---|---|---|---|
| 1. Unisolated host launch | No | No | Blocked (`ISS-006`) | N/A | Minimal | Rejected (contaminates user `HOME`) |
| 2. **Isolated temp `HOME`/`TMPDIR` + `-ApplePersistenceIgnoreState YES` + `pythonPath` wrapper** | **Yes** | **Yes** | **Yes** | **Zero** | **< 50 MiB disk, < 500 MiB RAM** *(estimate)* | **RECOMMENDED MINIMUM** |
| 3. Dedicated nonprivileged macOS test account + `pythonPath` wrapper | Yes (OS UID boundary) | Yes | Yes | Zero | < 100 MiB disk, < 500 MiB RAM *(estimate)* | **STRONGEST LOCAL OPTIONAL UPGRADE** |
| 4. Parallels macOS 27 VM + external SSD | Yes (hypervisor) | Yes | Still needs `pythonPath` wrapper (`ISS-006`) | Zero | ~60 GB disk, 8+ GiB RAM, paid upgrade + hardware | **REJECTED (Disproportionate; fallback only if OS-level kernel/SIP isolation is ever required)** |

### 7.3. Recommended Minimum Local-Native Qualification Architecture (`ISS-009`)

`VIPDesktopApp.swift:138-209` and `BridgeTransport.swift:217-220` already expose `BridgeStartupSettings.pythonPath`, spawning `child.executableURL = URL(fileURLWithPath: settings.pythonPath)` with `arguments = ["-m", "vip_fvs.bridge", ...]` and offline env (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONNOUSERSITE=1`).

An external test-only launcher script passed via `BridgeStartupSettings.pythonPath` executes **inside the actual spawned Bridge child**, parses the CLI arguments, calls `_issue_synthetic_fixture_authority_for_test(...)` in-process, invokes the real `_build_server(args, media_presentation_authority=authority)` and `run_stdio(server)`, and writes structured receipts (PID lineage, request IDs, manifest commitments, SHA-256 digests, screenshots) into a unique `mktemp -d /tmp/vip-qual-XXXXXX` directory—with **zero modifications to production code**.

---

## 8. Direct Answers to All 17 Critical Questions

1. **What genuinely prevents the application from becoming usable today?** Two blockers: `ISS-006` (ordinary Bridge CLI cannot start media presentation—only a 300s 1-source/1-window synthetic test issuer exists) and `ISS-017` (governance hold requiring a Parallels macOS 27 VM before integrating zero-conflict T6 code or starting T9).
2. **How many distinct confirmed software defects remain?** **5** (`ISS-001`–`ISS-005`).
3. **How many other open problems are missing capabilities, missing evidence, environmental prerequisites, or governance restrictions?** **13** (4 architectural capability gaps, 1 integration/dead-code defect, 4 test/evidence gaps, 2 environment/tooling blockers, 2 governance/process blockers), for **18 total distinct open issues** in the audited scope.
4. **Which current architecture decisions are demonstrably necessary?** Immutable sources, source-native PTS/timebase integrity, assertion-level evidence classes, serialized Bridge stdio transport, `O_NOFOLLOW` + `(st_dev, st_ino)` root pinning, SHA-256 config/artifact verification, offline environment defaults, and live-vs-historical snapshot eligibility separation.
5. **Which decisions appear overengineered or disproportionately restrictive?** Process-local Python `_AUTHORITY_SEAL` blocking ordinary CLI startup (`ISS-006`/`ISS-018`); 300s 1-source/1-window-only issuer; Parallels macOS 27 VM for synthetic UI testing (`ISS-017`); holding zero-conflict T6 integration and Python T9 work behind GUI screenshots; retaining two unmounted SwiftUI stacks (`ISS-010`) and 381 worktrees (`ISS-016`).
6. **Is Parallels or another virtual machine actually necessary for the intended synthetic native qualification?** **No.**
7. **What is the minimum adequate local macOS testing arrangement?** Native macOS launch with a unique `mktemp -d` root for `HOME`/`TMPDIR`/fixture/index/DB (or a dedicated nonprivileged macOS test account), `-ApplePersistenceIgnoreState YES`, `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1`, and an external `BridgeStartupSettings.pythonPath` child-local synthetic launcher.
8. **Can the previous incident remain documented as unresolved while future synthetic qualification proceeds safely under a separately approved arrangement?** **Yes.** Zero evidence of real-media, model, DB, credential, or network harm exists; `NSPersistentUIManager` was standard AppKit window-restoration boilerplate.
9. **Is the current authority model appropriate for a local-first application operating primarily within a trusted user environment?** **No.** It conflates process-local Python objects with OS security boundaries and prevents ordinary local startup.
10. **Which authority guarantees are essential, and which could be simplified?** *Essential:* explicit user-configured roots, `O_NOFOLLOW`/inode root verification, SHA-256 config/artifact integrity, read-only source immutability, offline default. *Simplifiable:* process-local `_AUTHORITY_SEAL` / `_ISSUED_AUTHORITIES` weakref gate and 300s synthetic-only TTL for ordinary local operation.
11. **Does the T6 candidate contain remaining material correctness defects?** **Yes** — 3 medium defects (`ISS-001`, `ISS-002`, `ISS-003`) and 2 low defects (`ISS-004`, `ISS-005`).
12. **Can any code-level integration proceed before complete operational qualification without falsely promoting acceptance?** **Yes.** T6 (`59de7885`) has zero file overlap with D6 (`dc758353`) and can be merged on the execution branch explicitly tagged `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING`.
13. **Which T9 tasks are genuinely dependent on T6 runtime qualification?** Only final mounted daily-use UI acceptance (keyboard/VoiceOver/900×620 resize and end-to-end visual verification in T10).
14. **Which tasks could proceed independently?** (a) Fixing `ISS-001`–`ISS-004` and strengthening Swift tests (`ISS-012`); (b) Implementing ordinary local media startup (`ISS-006`); (c) Wiring T8 `collection_*_window` and `media_status` in `bridge.py` (`ISS-008`); (d) Creating the external `pythonPath` synthetic qualification wrapper (`ISS-009`).
15. **What should be done first?** Owner decision to cancel the Parallels VM/upgrade path, authorize the minimal local-native synthetic qualification arrangement, and authorize integrating T6 into D6 plus fixing `ISS-001`–`ISS-003` and `ISS-006`.
16. **What should be stopped, removed, simplified, deferred, or explicitly retained?** *Stop:* Parallels 26→27 VM/SSD provisioning and narrow 2-file review loops. *Remove:* unmounted `MediaPresentationState`/`MediaPresentationViews` and `PersonalLocalDiscoveryView` (`ISS-010`), plus stale worktrees after custody check (`ISS-016`). *Simplify:* local media startup authority (`ISS-006`/`ISS-018`). *Defer:* T7 live frame-extraction authority (`ISS-007`), post-UI-04 MCP parity (`ISS-019`), parked Reels/export (`ISS-020`). *Retain:* source immutability, PTS/timebase integrity, offline defaults, manifest-to-image commitment correlation, and T8 SQLite v2 store.
17. **What is the shortest technically sound route to a first useful native application?** Lift VM hold → integrate T6 into D6 → fix `ISS-001`–`ISS-004` and implement ordinary local media startup (`ISS-006`) → wire T8 collections & `media_status` in `bridge.py` (`ISS-008`) → execute one local-native synthetic A17-S + A17-W qualification pass via `pythonPath` wrapper → proceed to T10 acceptance.

---

## 9. Final Conclusions & Scope Limitations

- **Read-Only Audit Boundary:** Because building, running `swift test`/`pytest`, and launching `VIPDesktop` were prohibited under this authorization, all defect confirmations (`ISS-001`–`ISS-005`) and the `pythonPath` wrapper design (`ISS-009`) are established via `DIRECT_SOURCE_INSPECTION` rather than runtime observation.
- **Not an Exhaustive Repository-Wide Count:** The 18 open issues represent all distinct, independently substantiated open issues within the audited D6/T6 native UI, Bridge, media presentation, collections, test, incident, and governance scope. Modules outside this boundary (`media_source_overview.py`, `desktop_workspace.py`, `personal_local_library_search.py`) were not audited line-by-line and should be inspected before T9 implementation.
- **Cross-References:**
  - Complete issue register with commit-pinned URLs and blob SHAs: `02-ISSUE-REGISTER-AND-EVIDENCE.md`
  - Shortest-path recovery roadmap, Mermaid DAG, and Owner decisions: `03-RECOVERY-ROADMAP-AND-DEPENDENCIES.md`
  - Six-Cycle Refinement record, Brainstorming matrices, and Challenge Review: `04-SIX-CYCLE-REFINEMENT-AND-INDEPENDENT-REVIEW.md`
