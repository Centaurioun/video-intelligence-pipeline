# VIP-INDEPENDENT-ENGINEERING-AUDIT-01: Recovery Roadmap, Simplifications & Dependency DAG

**Audit ID:** `VIP-INDEPENDENT-ENGINEERING-AUDIT-01`
**Date:** 2026-12-15
**Status:** Recommendation only — **no product code modification, integration, or execution is authorized by this document.**

---

## 1. Immediate Priorities & Shortest Critical Path

The shortest technically defensible path from the frozen baselines (`D6=dc758353`, `T6=59de7885`) to a **first usable local-first macOS video-discovery application** requires **no Parallels VM, no hardware purchase, and no wholesale rewrite**:

1. **Step 0 — Owner Policy Decision (`ISS-017`, `ISS-015`):**
   - Cancel the Parallels 26→27 upgrade / macOS 27 VM / external SSD path.
   - Record RUL-059/060 (`ISS-021`) as a documented unresolved historical execution error (no further forensic search).
   - Authorize minimal local-native synthetic qualification (`ISS-009`), zero-conflict T6 code integration labeled `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING`, and parallel execution of Workstreams 1–4 below.
2. **Step 1 — Zero-Conflict T6 Code Integration (`59de7885` → `dc758353`):**
   - Merge T6 into the D6 execution branch (0 overlapping files, 0 merge conflicts) explicitly tagged `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING` (not claiming A17-W operational acceptance).
3. **Step 2 — Parallel Engineering Recovery (3 Independent Lanes):**
   - **Lane A (Swift Correctness & Tests):** Fix `ISS-001`, `ISS-002`, `ISS-003`, `ISS-004` in `VIPDesktopApp.swift` / `LibraryWorkspaceViews.swift` and close deterministic Swift test gaps (`ISS-012`, `ISS-014`).
   - **Lane B (Ordinary Local Media Startup — Primary Usability Unlock):** Implement ordinary local-library media startup in `src/vip_fvs/bridge.py` + `src/vip_fvs/media_presentation.py` (`ISS-006`, `ISS-018`) using `O_NOFOLLOW` + `(st_dev, st_ino)` root pinning, SHA-256 config/artifact digests, and read-only source guarantees—replacing the 300s test-only `_AUTHORITY_SEAL` gate on the ordinary CLI path.
   - **Lane C (T9 Bridge Wiring + Synthetic Launcher):** Wire T8 `CollectionStore` (`collection_add_window`, `collection_list_references`, `collection_remove_window`, `RETAINED_WINDOW`) and `media_status` into `src/vip_fvs/bridge.py` (`ISS-008`), and add the ~40-line external `pythonPath` child-local synthetic launcher (`ISS-009`).
4. **Step 3 — Minimal Local-Native Qualification (`ISS-011`):**
   - Run one isolated local-native A17-S + A17-W synthetic qualification pass via `BridgeStartupSettings.pythonPath` + `mktemp -d` `HOME`/`TMPDIR` + `-ApplePersistenceIgnoreState YES`.
   - Run one local-native A17-F pass against the new ordinary local media startup path (`ISS-006`).
5. **Step 4 — T10 Daily-Use Native Acceptance:**
   - Verify keyboard/VoiceOver navigation, 900×620 resize, collection save/reopen, and original-source playback on a local library.

---

## 2. Dependency DAG (True vs Artificial Dependencies)

```mermaid
flowchart TD
    O0["Owner Decision: Cancel VM, Approve Local-Native Qual & Parallel Lanes (ISS-017)"]

    T6Merge["Integrate T6 (59de7885) into D6 (dc758353) as Code-Only Candidate"]
    LaneA["Lane A: Fix ISS-001..ISS-004 + Deterministic Swift Tests (ISS-012, ISS-014)"]
    LaneB["Lane B: Ordinary Local Media Startup in bridge.py (ISS-006, ISS-018)"]
    LaneC1["Lane C1: Wire T8 Collections & media_status in bridge.py (ISS-008)"]
    LaneC2["Lane C2: External pythonPath Synthetic Launcher (ISS-009)"]

    QualSW["Minimal Local-Native Qualification: A17-S + A17-W (ISS-011)"]
    QualF["Local-Native Full Startup Qualification: A17-F (ISS-011)"]
    Cleanup["Optional Cleanup: Remove Dead Swift Stacks (ISS-010) & ISS-005"]
    T10["T10 Daily-Use Native UI Acceptance (First Usable App)"]

    O0 --> T6Merge
    O0 --> LaneB
    O0 --> LaneC1
    O0 --> LaneC2

    T6Merge --> LaneA
    LaneA --> QualSW
    LaneC2 --> QualSW

    LaneA --> QualF
    LaneB --> QualF

    QualSW --> T10
    QualF --> T10
    LaneC1 --> T10
    LaneA -. "non-blocking" .-> Cleanup
```

### Dependency Classification Audit (T6 – T10)

| Relationship | Historical Treatment | Actual Technical Dependency |
|---|---|---|
| T6 code merge → A17-W screenshots | Blocked T6 merge | **Artificial orchestration dependency.** 0 overlapping files; code integration can be labeled `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING`. |
| T9 Python Bridge wiring (`ISS-008`) → T6 GUI screenshots | Serialized behind T6 | **Artificial orchestration dependency.** T8 `CollectionStore` is already merged on `dc758353`. |
| Ordinary local media startup (`ISS-006`) → T6 GUI screenshots | Deferred / stalled | **Independent.** Pure Python Bridge / config validation work. |
| A17-W runtime pass → `ISS-001`/`ISS-002` + `ISS-009` | Blocked on Parallels VM | **True interface/correctness dependency** on `ISS-009` (launcher) and `ISS-001`/`ISS-002` (sample selection), **not** on a VM. |
| T10 daily-use UI acceptance → A17-S/W/F + T9 | Sequential | **True release dependency.** |

---

## 3. Minimal Local-Native Qualification Plan (`ISS-009`, `ISS-011`)

### Architecture (Zero Production Code Changes)

1. **Isolation Root:** Create a unique temporary directory `QUAL_ROOT=$(mktemp -d /tmp/vip-qual-XXXXXX)` containing `home/`, `tmp/`, `fixture/`, `index/`, `collections.sqlite`, and `receipts/`.
2. **Environment Isolation:** Launch `VIPDesktop` with:
   - `HOME="$QUAL_ROOT/home"`
   - `TMPDIR="$QUAL_ROOT/tmp"`
   - `XDG_CONFIG_HOME="$QUAL_ROOT/home/.config"`
   - `XDG_CACHE_HOME="$QUAL_ROOT/home/.cache"`
   - `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONNOUSERSITE=1`
   - macOS argument `-ApplePersistenceIgnoreState YES` (suppresses AppKit `NSPersistentUIManager` writes).
   - *(Optional strongest local upgrade: run under a dedicated nonprivileged macOS test account for OS UID boundary isolation.)*
3. **Child-Local Synthetic Launcher via `BridgeStartupSettings.pythonPath`:**
   - Pass a test-only executable Python wrapper via `BridgeStartupSettings.pythonPath` (`VIPDesktopApp.swift:138-209`, `BridgeTransport.swift:217-220`).
   - Inside the actual spawned Bridge child process, the wrapper parses `sys.argv`, calls `_issue_synthetic_fixture_authority_for_test(...)`, invokes real `_build_server(args, media_presentation_authority=authority)`, and runs `run_stdio(server)`.
4. **Decisive Evidence Captured in `$QUAL_ROOT/receipts/`:**
   - Process tree / PID lineage (`VIPDesktop` → Bridge child).
   - Structured JSON-RPC request/response log (search, `media_accept_snapshot`, `media_catalog`, `media_manifest`, `media_image`).
   - Verified `manifest_commitment_sha256` and fixture SHA-256 digests.
   - Durable screenshots of mounted Library (`A17-S`) and Discover (`A17-W`) views.
5. **Resource Footprint & Measurement Method:**
   - *Estimated (unmeasured):* `< 50 MiB` disk, `< 500 MiB` RAM, zero VM/upgrade/external drive.
   - *Minimal measurement:* `du -sh "$QUAL_ROOT"` and `ps -o pid,rss,vsz,comm -p <app_pid>,<bridge_pid>` during the qualification run.

---

## 4. Proposed Architectural Simplifications

| Subsystem | Current Complexity | Proposed Simplification | Preserved Guarantees |
|---|---|---|---|
| **Local Media Startup Authority (`ISS-006`, `ISS-018`)** | Process-local `_AUTHORITY_SEAL = object()` + `_ISSUED_AUTHORITIES` weakref + 300s 1-source synthetic-only issuer | Explicit local-library config file validated via `O_NOFOLLOW` + `(st_dev, st_ino)` root pinning + SHA-256 digest; reserve synthetic issuer strictly for synthetic tests | Read-only immutable sources, symlink/traversal defense, artifact integrity, offline default |
| **SwiftUI Image & View Ownership (`ISS-003`, `ISS-010`)** | 3 presentation stacks (2 unmounted dead stacks) + unbounded `sourceMediaImages` dict outside `MediaImageCache` | Delete the 2 unmounted stacks (extract `validatedPlaybackURL`); route selected source image through `MediaImageCache` or single active-image slot | 32 MiB memory budget, clearer code ownership, honest test counts |
| **Qualification & Integration Workflow (`ISS-017`)** | Parallels VM mandate; blocking code merges on GUI screenshots; 2-file narrow patch loops | Local-native isolated `HOME`/`TMPDIR` + `pythonPath` wrapper; label code merges `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING`; fix sibling methods together | Clean separation between code integration and operational acceptance; zero protected real-media risk |

---

## 5. Ranked Remediation Backlog & Workflow Comparison

### Ranked Backlog

| Priority | Task | Issues Resolved | Affected Files | Effort | Parallelizable? |
|---:|---|---|---|---|---|
| **P0** | Owner decision: cancel VM, approve local-native qual & parallel lanes | `ISS-017`, `ISS-015`, `ISS-021` | Governance record | Immediate | Gate |
| **P1** | Merge T6 (`59de7885`) into D6 (`dc758353`) as code-only candidate | — | 10 Swift files (0 conflicts) | Trivial | After P0 |
| **P2** | Fix `ISS-001`–`ISS-004` + deterministic Swift tests (`ISS-012`, `ISS-014`) | `ISS-001`–`ISS-004`, `ISS-012`, `ISS-014` | `VIPDesktopApp.swift`, `LibraryWorkspaceViews.swift`, `MediaWorkspaceIntegrationTests.swift` | Small | Parallel with P3, P4, P5 |
| **P3** | Implement ordinary local media startup in `bridge.py` / `media_presentation.py` | `ISS-006`, `ISS-018` | `src/vip_fvs/bridge.py`, `src/vip_fvs/media_presentation.py`, unit tests | Medium | Parallel with P2, P4, P5 |
| **P4** | Wire T8 `collection_*_window` & `media_status` RPCs in `bridge.py` | `ISS-008` | `src/vip_fvs/bridge.py` (+ inspect `desktop_workspace.py`), unit tests | Small-Medium | Parallel with P2, P3, P5 |
| **P5** | Build external `pythonPath` synthetic qualification wrapper | `ISS-009` | Test harness script | Small | Parallel with P2, P3, P4 |
| **P6** | Execute local-native A17-S, A17-W, and A17-F qualification | `ISS-011` | Qualification receipts | Small | After P2+P5 (S/W), P3 (F) |
| **P7** | Cleanup: remove unmounted Swift stacks (`ISS-010`), cache `media_catalog` (`ISS-005`), prune worktrees (`ISS-016`) | `ISS-005`, `ISS-010`, `ISS-016` | Swift dead files, local git config | Small | Non-blocking |

### Strategic Workflow Comparison

| Option | Description | Pros | Cons | Verdict |
|---|---|---|---|---|
| **A. Current Continuation Workflow** | Upgrade Parallels 26→27, buy/attach external SSD, provision 60 GB macOS 27 VM, keep T6/T9 serialized | Preserves every prior ruling unchanged | Blocked by hardware/license/disk; still cannot start ordinary local media (`ISS-006`) | **REJECTED** |
| **B. Minimal Local-Native Recovery (Recommended)** | Cancel VM, use `pythonPath` + isolated `HOME`/`TMPDIR`, merge T6, fix `ISS-001`–`ISS-004`, implement `ISS-006` & `ISS-008` in parallel | Shortest path to first usable app; retains all core safety guarantees; reversible | Requires Owner to rescind VM hold and simplify local startup authority | **RECOMMENDED** |
| **C. Broader Architectural Simplification** | Rewrite `DiscoveryModel` and `media_presentation.py` from scratch | Cleaner long-term code | High risk, delays first usable app, unnecessary given small localized defects | **REJECTED** |
| **D. Narrower Read-Only Discovery v0.9** | Same as B, but also defer `ISS-008` (collections) until after v0.9 | Slightly faster first launch | Collections (`T8`) are already built in SQLite; wiring RPCs is only Small-Medium effort | **FALLBACK** if Owner wants read-only v0.9 first |

---

## 6. Authority Boundaries, Owner Decisions & Stop Conditions

### Decisions Genuinely Requiring Owner Authorization
1. Rescind the Parallels VM / external SSD requirement (`ISS-015`, `ISS-017`) and approve isolated local-native synthetic qualification (`ISS-009`).
2. Accept `ISS-021` (RUL-059/060) as a documented unresolved historical execution error rather than a host-contamination blocker.
3. Authorize replacing the process-local `_AUTHORITY_SEAL` gate with validated local configuration (`O_NOFOLLOW` + inode pinning + SHA-256) for ordinary local library startup (`ISS-006`, `ISS-018`).
4. Authorize integrating T6 (`59de7885`) into D6 (`dc758353`) as `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING` and starting parallel Lanes A–C.
5. Confirm deferring on-demand in-app FFmpeg `media_prepare` (`ISS-007`) to post-v1 (relying on offline index preparation for v1).

### Decisions Architect / Orchestrator Can Make Independently (Once Lanes Are Authorized)
- Exact internal key structure for `personalLocalMediaImages` (`ISS-001`) and `MediaImageCache` wiring (`ISS-003`).
- Exact Swift test fixture structure for `AcknowledgementBarrierChild` (`ISS-012`, `ISS-014`).
- Cleanup timing for dead Swift stacks (`ISS-010`) and `media_catalog` lookup caching (`ISS-005`).

### Deferred / Rejected Work & Reconsideration Triggers
- **Parallels VM (`REJECTED`):** Reconsider *only* if a future phase requires testing macOS TCC/SIP/kernel-extension behavior or untrusted third-party binaries that cannot be isolated via a nonprivileged macOS account.
- **On-demand `media_prepare` (`ISS-007`, `DEFERRED`):** Reconsider if real-library testing shows offline indexing is too slow or misses newly added videos frequently.
- **Post-UI-04 MCP parity (`ISS-019`, `DEFERRED`) & Reels/cutting/export (`ISS-020`, `PARKED`):** Remain deferred per `R164` and 2026-12-01 Owner scope override unless explicitly re-scoped by Owner.

### Explicit Stop Conditions During Recovery
- Stop and escalate if local-native qualification writes outside `$QUAL_ROOT`, accesses any non-synthetic path, or attempts any network egress.
- Stop and escalate if `ISS-006` local startup reveals any conflict with protected real-media admission rules.
- Never promote D6 to canonical `main` or claim operational acceptance without durable A17-S/W/F receipts.
