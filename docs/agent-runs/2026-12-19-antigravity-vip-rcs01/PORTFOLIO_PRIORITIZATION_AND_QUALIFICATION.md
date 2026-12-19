# VIP-RCS-01 — Portfolio Prioritization, Traceability & Qualification Strategy

**Campaign:** `VIP-RCS-01` — Reliability, Correctness & Scale Readiness (Phase 0 Planning & Architecture)  
**Milestone:** `M2` — Architecture Refinement & Scale Lead  
**Operational Baseline Verified:** `d63a8e726186c6ef757916504238bc42a481596e` (Tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`, PR #389)  
**Audit Reference (Provisional Pending M1 Reconciliation):** `95597b96de23927f086d6d410ba7ad4bb33a44d8` (PR #390)  
**Status:** `PROPOSED — PHASE 0 ARCHITECTURAL PRIORITIZATION (PENDING M1/M4 RECONCILIATION, GATE 2 REVIEW & PRINCIPAL ARCHITECT APPROVAL)`

---

## 0. Evidence Tier & Phase 0 Verification Basis

- **Direct Code Inspection (`d63a8e726`) & Native UI Investigation:** Verified directly against repository files (`src/vip_fvs/*`, `scripts/vip_runtime/*`, `apps/macos/VIPDesktop/*`).
- **Bounded Generated-Fixture Diagnostics (Phase 0 `/tmp` Probes, Zero Model Inference / Zero Real Media):** Selected Python suites (`181 passed, 5 failed` under `TMPDIR=/tmp/vip_rcs01_tmp`, where all 5 failures were `/tmp` harness preconditions: `109B > 104B` macOS `AF_UNIX` `sun_path` limit resolved to `26/26 passed` under `TMPDIR=/tmp/vr`, and `ordinary_v2_build_authority.py:176-177` rejecting `/private/tmp`'s `0o1777` `st_mode & 0o022`) plus `5/5` Swift `PersonalLibraryManagementTests` pass; Probes 1–5 empirically reproduced `VIP-AUD-C004`, `D004`, `C006`, `B001`, `B007`, and `D002` multi-segment MOV structure.
- **Unobserved Real Operational Scale & Retrieval Quality (`NOT_OBSERVED`):** Live MPS inference, ~400h archive throughput, and EN/TR semantic search accuracy remain `NOT_OBSERVED` in Phase 0.

---

## 1. Complete Traceability Matrix (`RCS-01`..`RCS-19` <-> `REM-01`..`REM-13` <-> 52 Audit Findings)

Every one of the 52 PR #390 findings (`17 P1`, `27 P2`, `8 P3`), all `16 HTE-01`–`HTE-16` + `test_verify.py`, the Additive Clarification (`RCS-10`), and the two Future Qualification programs (`RCS-17`, `RCS-18`) is traced below. *(PR #390 severity/dispositions are provisional pending `M1` reconciliation in `M4`.)*

| Package | Title | `REM` | Traced Audit Findings (52/52 Covered) | Target Operational Surface |
|---|---|---|---|---|
| `RCS-01` | Query UTF-8 Ingress Alignment & Worker Crash Prevention | `REM-01` | `VIP-AUD-C004` (P1) | `personal_library_publication.py`, `personal_production.py`, `personal_model_ipc.py`, `personal_model_client.py`, `mcp_server.py` |
| `RCS-02` | Runtime Launcher Env Isolation & Module-Origin Hardening | `REM-02` | `VIP-AUD-A002` (P1), `VIP-AUD-A015` (P3), `VIP-AUD-D013` (P3) | `scripts/vip_runtime/launchers/vip-runtime.sh`, `runtime_release.py` |
| `RCS-03` | Guardian–Controller IPC Framing & `worker_exited` Separation | `REM-03` | `VIP-AUD-B009` (P1), `VIP-AUD-B012` (P2) | `personal_model_guardian.py`, `personal_model_controller.py`, `personal_delivery.py` |
| `RCS-04` | Stale `owner.sock` Cleanup & `Operation.HEALTH` Fast Path | `REM-04` | `VIP-AUD-B001` (P1), `VIP-AUD-B007` (P1) | `personal_delivery.py`, `personal_model_controller.py` |
| `RCS-05` | Active Request Cancellation, Disconnect Abort & Stop Propagation | `REM-05` | `VIP-AUD-B004` (P1), `VIP-AUD-B002` (P2) | `personal_model_controller.py`, `personal_model_guardian.py` |
| `RCS-06` | Release Activation/Rollback Pin Parity, Lock Guard & Compat Check | `REM-06` | `VIP-AUD-D003` (P1), `VIP-AUD-A006` (P2), `VIP-AUD-A008` (P2), `VIP-AUD-D010` (P2) | `scripts/vip_runtime/runtime_release.py`, `launch.py` |
| `RCS-07` | Single-Pass Digest Cache, Artifact Verify Cache & Targeted Playback Verify | `REM-07` | `VIP-AUD-C001` (P1), `VIP-AUD-C003` (P1), `VIP-AUD-C005` (P1), `VIP-AUD-C007` (P2) | `personal_delivery.py`, `personal_library_indexing.py`, `personal_library_publication.py`, `personal_library_generation.py`, `personal_library_inventory.py`, `personal_library_management.py` |
| `RCS-08` | Source-Media `ffprobe`/`ffmpeg` Boundary TOCTOU Closure | `REM-09` | `VIP-AUD-A001` (P1) | `personal_delivery.py`, `personal_production.py` |
| `RCS-09` | Native AVKit Multi-Segment Playback, `.readyToPlay` Seek & Lifecycle Token | `REM-08` (playback) | `VIP-AUD-D002` (P1), `VIP-AUD-D001` (P2), `VIP-AUD-D008` (P2), `VIP-AUD-D012` (P3) | `PersonalLibraryManagement.swift`, `PersonalLocalDiscoveryModel.swift` |
| `RCS-10` | Unified Native macOS UI Integration (Approved Figma/UI04 + Production Backend) | `REM-08` (UI) + Additive Clarif. | `VIP-AUD-D004` (P1), `VIP-AUD-D005` (P2), `VIP-AUD-D007` (P2), `VIP-AUD-D009` (P2), `VIP-AUD-D014` (P3) | `VIPDesktopApp.swift`, `PersonalLibraryManagement.swift`, `LibraryWorkspaceViews.swift`, `PersonalLocalDiscoveryViews.swift`, `BridgeTransport.swift`, `BridgeContracts.swift`, `Resources/Info.plist`, `personal_delivery.py`, `personal_library_publication.py`, `bridge.py` |
| `RCS-11` | `INTERRUPTED_UNCERTAIN` Manual Reconciliation & Parent-Pipe Guard | `REM-10` | `VIP-AUD-B005` (P1), `VIP-AUD-B003` (P1 limitation) | `personal_library_jobs.py`, `personal_library_management.py`, `personal_delivery.py`, `personal_production.py` |
| `RCS-12` | Noncritical Security/Integrity/Retrieval Hardening (`fsync`, `st_ctime_ns`, hard-links, SQLite, `OFFLINE_PROFILE`, `mcp_server`, canonical tie-break, `DECODE_TIMEOUT`) | `REM-12` (sec/ret) | `VIP-AUD-A003` (P2), `A004` (P2), `A005` (P2), `A007` (P2), `A009` (P2), `A010` (P2), `A011` (P3), `A012` (P3), `A013` (P3), `A014` (P3), `VIP-AUD-C008` (P2), `VIP-AUD-C009` *(sub-item: `DECODE_TIMEOUT` surfacing)* | `personal_delivery.py`, `personal_library_inventory.py`, `personal_library_jobs.py`, `personal_library_registry.py`, `launch.py`, `mcp_server.py`, `bridge.py`, `personal_library_publication.py`, `personal_model_controller.py`, `personal_local_library_search.py` |
| `RCS-13` | Concurrency, Resource Accounting & Test-Fidelity Hardening (`OP03-R01` concurrent tests, idle slots, shutdown join, MPS telemetry, UI tests) | `REM-12` (conc/tests) | `VIP-AUD-B006` (P2), `B008` (P2), `B010` (P2), `B011` (P2), `B013` (P2), `VIP-AUD-D011` (P2) | `personal_model_controller.py`, `personal_delivery.py`, `personal_model_resources.py`, `tests/vip_fvs/unit/test_personal_model_guardian.py`, `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift` |
| `RCS-14` | Signed/Notarized macOS App Bundle & General Distribution Hardening | `REM-12` (`D006`) | `VIP-AUD-D006` (P2) | `apps/macos/VIPDesktop/build_app.sh` |
| `RCS-15` | macOS Hidden/Sidecar (`.DS_Store`) Separation & Coverage Policy | `REM-11` (coverage) | `VIP-AUD-C006` (P1 limitation) | `personal_library_inventory.py`, `personal_library_publication.py`, `personal_library_generation.py` |
| `RCS-16` | Streaming Window Staging, Bounded Long-Video Decode & Scale Cap Removal | `REM-11` (scale) | `VIP-AUD-C002` (P1 limitation), `VIP-AUD-C009` (P2 — double-Lanczos perf & MKV/WebM compat; `DECODE_TIMEOUT` in `RCS-12`, AVKit in `RCS-09`), `VIP-AUD-C010` (P2) | `personal_production.py`, `personal_library_publication.py`, `personal_library_generation.py`, `personal_delivery.py` |
| `RCS-17` | Staged Performance & Scale Qualification Program (`Levels 0–6` toward ~400h Target) | PR #390 §F.2 | Future scale qualification (no defect ID) | Qualification harness & benchmark suite (new non-product bench/docs) |
| `RCS-18` | Independent Bilingual (EN/TR) Semantic Retrieval Quality Qualification (`Recall@K`/`Precision@K`/`nDCG`) | PR #390 §F.1 | Future quality qualification (no defect ID) | `docs/agent-runs/vip-retrieval-quality-01/` / evaluation protocol |
| `RCS-19` | Archived Gate 1/2/CI Historical Test Exception Quarantine & Optional CI Hygiene | `REM-13` | `HTE-01`–`HTE-16` + `test_verify.py` (0 product defects) | `tests/gate1/`, `tests/gate2/`, `tests/scripts/` |

**Coverage Accounting Check:**
- Workstream A: `A001` (`RCS-08`), `A002` (`RCS-02`), `A003`–`A005` (`RCS-12`), `A006` (`RCS-06`), `A007` (`RCS-12`), `A008` (`RCS-06`), `A009`–`A014` (`RCS-12`), `A015` (`RCS-02`) = **15/15**.
- Workstream B: `B001` (`RCS-04`), `B002` (`RCS-05`), `B003` (`RCS-11`), `B004` (`RCS-05`), `B005` (`RCS-11`), `B006` (`RCS-13`), `B007` (`RCS-04`), `B008` (`RCS-13`), `B009` (`RCS-03`), `B010`–`B011` (`RCS-13`), `B012` (`RCS-03`), `B013` (`RCS-13`) = **13/13**.
- Workstream C: `C001` (`RCS-07`), `C002` (`RCS-16`), `C003` (`RCS-07`), `C004` (`RCS-01`), `C005` (`RCS-07`), `C006` (`RCS-15`), `C007` (`RCS-07`), `C008` (`RCS-12`), `C009` (`RCS-16`), `C010` (`RCS-16`) = **10/10**.
- Workstream D: `D001`–`D002` (`RCS-09`), `D003` (`RCS-06`), `D004`–`D005` (`RCS-10`), `D006` (`RCS-14`), `D007` (`RCS-10`), `D008` (`RCS-09`), `D009` (`RCS-10`), `D010` (`RCS-06`), `D011` (`RCS-13`), `D012` (`RCS-09`), `D013` (`RCS-02`), `D014` (`RCS-10`) = **14/14**.
- **Total:** `15 + 13 + 10 + 14 = 52 / 52` findings traced.

---

## 2. Nine-Category RC02 Scope Prioritization & Deferral Justifications

Every package (`RCS-01`..`RCS-19`) and notable sub-item is classified across the **exact nine required categories**. Per Additive Clarification §4, **`RCS-10` is bindingly classified as mandatory `RC02_REQUIRED_CORRECTNESS`**.

| Category | Assigned Packages & Sub-Items | Rationale & Scope Rule |
|---|---|---|
| **1. `RC02_REQUIRED_CORRECTNESS`** | **`RCS-01`** (`C004`), **`RCS-09`** (`D002`, `D001`, `D008`, `D012`), **`RCS-10`** (`D004`, `D005`, `D007`, `D009`, `D014` + Additive Clarification) | Fixes live P1 query-crash bug affecting Turkish diacritics (`C004`), valid multi-segment AVKit playback failure & seek-before-ready (`D002`/`D001`), and mandatory native UI integration (`RCS-10`, restoring `DiscoveryView`, collections, frame previews, readable filenames/scores, structured `error_code`s, non-destructive errors, and canonical `VIPDiscovery` naming). |
| **2. `RC02_REQUIRED_SAFETY`** | **`RCS-02`** (`A002`, `A015`, `D013`), **`RCS-08`** (`A001`) | Closes P1 launcher Python env-injection vector (`A002`) and P1 pathname TOCTOU at the `ffprobe`/`ffmpeg` source-media boundary (`A001`). Neither may be deferred per `ORIGINAL_REQUEST.md` ("Do not defer a verified safety or correctness defect"). |
| **3. `RC02_REQUIRED_RELIABILITY`** | **`RCS-03`** (`B009`, `B012`), **`RCS-04`** (`B001`, `B007`), **`RCS-05`** (`B004`, `B002`), **`RCS-06`** (`D003`, `A006`, `D010` pinned tools), **`RCS-07`** (`C001`, `C003`, `C005`, `C007`), **`RCS-11`** (`B005`, bounded `B003` pipe guard) | Eliminates P1 owner-lockout/framing deadlocks (`B009`, `B001`, `B007`, `B004`, `B005`), makes release activation/rollback usable (`D003`), and removes `O(W × S)` / per-query / per-click hashing bottlenecks (`C001`, `C003`, `C005`) without weakening integrity guarantees. |
| **4. `RC02_RECOMMENDED_PRODUCT_IMPROVEMENT`** | **`RCS-12`** (`A003`–`A005`, `A009`–`A014`, `C008` canonical tie-break & norm tolerance, `C009` `DECODE_TIMEOUT` surfacing), **`RCS-13`** (`B006`, `B008`, `B010`, `B013` concurrent OP03-R01 tests, `D011` active UI/Python test fidelity), **`RCS-15`** (`C006` `.DS_Store` separation) | High-value reliability, macOS Finder usability (`C006`), deterministic ranking tie-breaking (`C008`), and concurrency regression fidelity (`B013`, `D011`). Recommended inside RC02 Target Scope; specifically `B013`/`D011`/`C006`/`C008`/`A003`/`A010` are low-risk high-leverage inclusions. |
| **5. `RC02_CONDITIONAL_ON_EVIDENCE`** | **`RCS-14`** (`D006` Developer ID signing & notarization; **ad-hoc `codesign` + verify recommended in RC02**), plus `RCS-12` sub-item `A007` (`OFFLINE_PROFILE` mDNS/non-personal sandbox), `RCS-13` sub-item `B011` (MPS driver memory accounting), and `RCS-16` sub-item `C009` (MKV/WebM container matrix) | Full Apple Developer ID notarization (`D006`) is conditional on external multi-Mac distribution (not required for single-owner local macOS build if ad-hoc signed); `A007` `sandbox-exec` edits are conditional on macOS `sandbox-exec` probe evidence (avoiding `R186` `SIGABRT` regressions); `B011` & `C009` codec matrix depend on empirical runtime probes. |
| **6. `POST_RC02_SCALE_QUALIFICATION`** | **`RCS-16`** (`C002`, `C009` double-Lanczos perf, `C010`), **`RCS-17`** (`Levels 0–6` toward ~400h target) | Streaming window staging (`>512` frames / `>17m` video), manifest/vector sharding (`>8 MB`/`4 MB`/`1 GB` caps), and staged ~400h qualification. Separated cleanly from minimum RC02 per `ORIGINAL_REQUEST.md` R2 & `R164` to avoid destabilizing persistence schemas during RC02 defect remediation. |
| **7. `POST_RC02_OPTIONAL_ENHANCEMENT`** | Optional post-D5 UI extras (e.g., hover-scrub sprite sheets, batch collection export) + optional `RCS-19` CI cleanup (`HTE-01`–`06` `.venv-gate0` -> `sys.executable`, `HTE-16` hash refresh) if authorized by CI Owner | Zero RC02 user-journey blocker; deferred per `R164` completion-first rule. |
| **8. `DEFERRED_RESEARCH`** | **`RCS-18`** (Independent Bilingual `EN`+`TR` Semantic Retrieval Quality Qualification), plus parked `Gate 3` (Reels/NLE/export), `SigLIP2` migration, `EG2` fine-tuning, `MediaPipe` pose reranking, and `5+5` AI review diagnostic | `RCS-18` requires zero product code changes and depends on rights-cleared consented media, frozen bilingual queries, and blind non-authoring human judging (`GOLD_ACCEPTED=false` until run). Gate 3 / model research remain parked per `2026-12-01` Owner scope override and `R164`. |
| **9. `NO_IMPLEMENTATION_REQUIRED`** | **`RCS-19`** (`HTE-01`–`HTE-16` + `test_verify.py` for RC02 product release), **`RCS-06` sub-item `VIP-AUD-A008`** (merging `vip04-mcp.lock` into EG2 lock), **`RCS-11` sub-item `VIP-AUD-B003`** (OS `launchd` supervision for native MPS-call SIGKILL) | `HTE-01`–`16` + `test_verify.py` are missing historical Gate 1/2 prerequisites (0 product defects), cleanly handled via `--import-mode=importlib --ignore=tests/gate2/unit/test_verify.py`. Merging `vip04-mcp.lock` transitive pins (`A008`) would break the qualified `vip-eg2-v2-mcp-py313` environment (`httpcore2`/`httpx2`/`idna` deliberate split documented in `runtime_release.py:316-345`). OS `launchd` supervision for `B003` was rejected under `VIP-RUL-400`. |

### Explicit Justification & Reconsideration Triggers for All Deferrals / `NO_IMPLEMENTATION_REQUIRED`
1. **`RCS-16` (`C002`/`C009` perf/`C010`) -> `POST_RC02_SCALE_QUALIFICATION`:** Requires redesigning `VideoBuildSpec` (streaming instead of up-front `expected_coverage` materialization), manifest v2 schema, and sharded/mmap vectors. Putting schema v2 inside RC02 risks migrating user libraries prematurely. **Reconsider for RC02:** only if Owner explicitly requires `>17`-minute single recordings in RC02 Day-1 release.
2. **`RCS-17` (`Levels 0–6`) -> `POST_RC02_SCALE_QUALIFICATION`:** Benchmarking 50h–400h cannot meaningfully run until `RCS-07` (`O(S)` hashing) and `RCS-16` (streaming/sharding) land. **Reconsider:** only after RC02 engineering stabilizes and explicit media/compute grant is issued.
3. **`RCS-18` (EN/TR Retrieval Quality) -> `DEFERRED_RESEARCH`:** Independent empirical study (zero code edits needed); blocked in Phase 0 by absence of rights-cleared evaluation clips and blind human judges. **Reconsider:** immediately post-RC02 when Owner grants a bounded consented corpus & judging protocol.
4. **`RCS-14` (`D006` Developer ID Notarization) -> `RC02_CONDITIONAL_ON_EVIDENCE`:** Single-owner local Mac builds run cleanly with ad-hoc `codesign --force --deep --sign -` + `codesign --verify`; Apple Developer ID notarization is needed only if distributing `.app` to external users. **Reconsider:** immediately if Owner authorizes multi-user distribution.
5. **`RCS-19` (`HTE-01`–`16`) & `A008` & `B003` (`launchd`) -> `NO_IMPLEMENTATION_REQUIRED`:** Zero product defect; mutating historical `F01`/`F02` provenance or `vip04-mcp.lock` transitive pins would corrupt verified baselines. **Reconsider:** `HTE-01`–`06`/`16` only if CI Owner opens a dedicated CI-hygiene PR; `B003` `launchd` only if field crashes during native MPS calls make `OWNER_ORPHAN_LOCK_BUSY` frequent.

---

## 3. Smallest Coherent RC02 Release Scope vs. Post-RC02 Separation

To satisfy `ORIGINAL_REQUEST.md` R2 & Additive Clarification §4 without scope creep:

1. **Minimum Coherent RC02 Scope (Required Core):**
   - **Backend Safety, IPC, Lifecycle & Scaling Defect Closure:** `RCS-01`, `RCS-02`, `RCS-03`, `RCS-04`, `RCS-05`, `RCS-06` (excl. `A008`), `RCS-07`, `RCS-08`, `RCS-11` (`B005` reconcile + bounded `B003` pipe guard).
   - **Native Product Playback & Unified UI Integration:** `RCS-09` + `RCS-10` (unified `DiscoveryView` + `DeliveryService` + `CollectionStore` + `<= 40 KiB` cached previews + structured `error_code` + canonical `VIP Discovery` bundle identity).
   - **High-Leverage RC02 Inclusion Boundary (Recommended Polish Bundle):** `RCS-15` (`.DS_Store` separation so Finder folders publish `COMPLETE`), `RCS-13` test-fidelity items (`B013`, `D011`) + shutdown/respawn (`B008`, `B010`), `RCS-12` low-risk items (`A003`, `A010`, `A014`, `C008`, `C009` `DECODE_TIMEOUT`), and ad-hoc `codesign` verification from `RCS-14`.
2. **Explicitly Excluded from Minimum RC02 (Distinct Follow-On Tracks):**
   - **Architectural Streaming & Manifest v2 Refactor (`RCS-16`)** — Post-RC02 Scale Prep.
   - **~400-Hour Performance & Scale Qualification (`RCS-17`)** — Post-RC02 Levels 0–6 Qualification.
   - **Bilingual EN/TR Semantic Retrieval Quality Study (`RCS-18`)** — Post-RC02 Empirical Evaluation.
   - **Parked Gate 3 / Reels / SigLIP2 / Fine-Tuning** — Out of active product denominator.

---

## 4. Retained Material Risk & Limitation Acceptance Authority Register

| ID / Package | Retained Risk or Limitation in RC02 | Residual Impact on Single-Owner Personal Use | Proposed Disposition | Acceptance Authority |
|---|---|---|---|---|
| `VIP-AUD-B003` (`RCS-11`) | If `WorkerGuardian` is `SIGKILL`ed *mid-native MPS call* (`open_encoder`/`infer`), the orphan worker holds `actual-pilot-mps.lock` until the native call returns or exits (cannot be signaled safely from Python without OS supervision). | Next launch detects busy lock via `RCS-04`, refuses competing model load (zero corruption), and shows actionable diagnostic (`OWNER_ORPHAN_LOCK_BUSY`). | **RETAIN_BOUNDED_LIMITATION** (document clearly; add non-native pipe guard). | **Principal Architect** (runtime topology) & **Owner** (availability tradeoff under `VIP-RUL-400`). |
| `VIP-AUD-C002` / `C010` (`RCS-16`) | Videos `>512` sampled frames (`~17.07 min` at 2s stride) fail cleanly with `SAMPLE_LIMIT_EXCEEDED`; single library capped at `1 GiB` staging, `4 MB` manifest, `8 MB` generation record, `1 GB` artifact (`~20k` files / small-medium personal library). | Blocks single long recordings (`>17m`) and full ~400h archive until `RCS-16` lands post-RC02; small/medium libraries work cleanly. | **DEFER_TO_POST_RC02_SCALE** (`RCS-16`/`RCS-17`). | **Owner** (confirms RC02 target library clip length <=17m) & **Principal Architect**. |
| `VIP-AUD-D006` (`RCS-14`) | Without Apple Developer ID notarization, `VIPDesktop.app` is ad-hoc signed locally (`codesign --force --sign -`) rather than notarized for arbitrary third-party Macs. | Works cleanly on Owner's local Mac; Gatekeeper blocks unverified internet downloads to external machines. | **CONDITIONAL_ACCEPT_LOCAL_ADHOC** for RC02; notarize only if distributed externally. | **Owner** (distribution scope). |
| `VIP-AUD-B011` (`RCS-13`) | `ProcessRSSMonitor` samples host process RSS (`proc_pidinfo`), which excludes kernel/Metal MPS driver allocations, and `guard_mps()` runs synchronously before/after `infer()`. | Theoretical Metal driver spike during a single 4-frame window is bounded only by `set_per_process_memory_fraction(6 GiB)` rather than async polling. | **RETAIN_WITH_TELEMETRY_GATE** (measure driver peak in `RCS-17` Level 1–2). | **Principal Architect**. |
| `VIP-AUD-C009` (`RCS-16`) | MKV/WebM streams lacking `duration_ts` fail closed (`UNSUPPORTED_STREAM_TIMING`), and `decode_windows` performs double Lanczos scaling (`ffmpeg` + `prepare_png`). | Affects uncommon VFR MKV/WebM rips missing container `duration_ts`; MP4/MOV camera clips unaffected. | **DEFER_NONCRITICAL_PERF_KEEP_FAIL_CLOSED** (surface `DECODE_TIMEOUT` in RC02; optimize in `RCS-16`). | **Principal Architect**. |
| `VIP-AUD-A007` (`RCS-12`) | `OFFLINE_PROFILE` blocks IP sockets (`(remote ip "*:*")`) rather than all non-local AF_UNIX/mDNS sockets, and legacy `desktop`/`mcp` CLI paths lack `personal-*` sandbox wrapper. | `personal-desktop`/`personal-mcp` remain IP-offline with `HF_HUB_OFFLINE=1`; legacy dev CLI paths remain explicitly separated. | **RETAIN_BOUNDED_OR_TEST_CONDITIONAL** (no unverified `sandbox-exec` changes without `R186`-safe probe). | **Principal Architect**. |
| `RCS-18` | Semantic retrieval quality (`Recall@K`, `Precision@K`, `nDCG@K`) for EN/TR queries remains `NOT_OBSERVED` in RC02. | RC02 guarantees deterministic, crash-free, source-attributed retrieval mechanics, not measured ranking accuracy. | **EXPLICIT_NON_CLAIM_IN_RC02** (tracked in `RCS-18` post-RC02). | **Owner** & **Principal Architect**. |

---

## 5. Staged Performance & Scale Qualification Strategy (`Levels 0–6` Toward ~400-Hour Target)

### Binding Anti-Extrapolation Rule
**Prohibition:** Small-fixture timings (e.g., 8 videos / ~103s reported in `STATUS.md`) **MUST NOT** be linearly extrapolated to estimate ~400-hour runtime, memory, SQLite lock contention, MPS fragmentation, or thermal throttling. Each stage below requires direct empirical measurement (`MEASURED`) and an explicit **Stop/Go Gate** before advancing.

| Level | Corpus Scale & Profile | Media / Runtime Mode | Mandatory Hardware & System Telemetry | Quantitative Gate & Stop/Go Criteria |
|---|---|---|---|---|
| **Level 0** *(RC02 Baseline)* | `<= 10` clips, `<= 15 min` total (`<= 450` windows) | Generated synthetic fixtures (`cfr_4s_shape`, `vfr_nonuniform`, fake encoder in `/tmp`) | Wall time, `hashlib.sha256` call counts (`O(S)`), IPC round-trip latency, `ProcessRSSMonitor` | **GO:** `O(S)` index hashing (`<= 3×`), `1×` artifact verify across 10 searches, `O(1)` playback verify, `HEALTH < 100 ms` during slow embed. **STOP:** Any `O(W×S)` regression or framing desync. |
| **Level 1** *(RC02 Personal Canary)* | `8–20` clips, `~0.5–2 hours` (`~1k–3.6k` windows) | Consented local real media + live EG2 MPS worker (requires explicit Owner/live grant) | Per-clip `decode_windows` ms, `torch.mps.current_allocated_memory()` & `driver_allocated_memory()`, `proc_pidinfo` RSS, `owner.log` | **GO:** Zero OOM/MPS budget breaches (`<= 6 GiB`), zero `UNVERIFIED_NATIVE_TIMING`, Desktop/MCP result parity, clean restart. **STOP:** MPS driver leak across clips or RSS `> 6 GiB`. |
| **Level 2** *(Medium Personal Library)* | `50–150` clips, `~10–25 hours` (`~18k–45k` windows, mix of `<17m` clips) | Consented real media (post-RC02 before `RCS-16` vs after `RCS-16` A/B) | Total indexing throughput (min/hr of video), thermal state / swap usage (`vm_stat`), SQLite WAL & checkpoint commit p95, cold/warm query latency | **GO:** Search p95 `< 250 ms` warm, zero SQLite `database is locked`, resumable interrupt/reconcile passes cleanly on 10k+ windows. **STOP:** Query latency `> 1s` or staging/disk bottleneck. |
| **Level 3** *(Long-Video & Manifest Stress — Requires `RCS-16`)* | `100+` clips including `60–180 min` single recordings, `~50–100 hours` (`~90k–180k` windows) | Synthetic + consented real (after `RCS-16` streaming staging & manifest v2 land) | Peak temp staging disk (`< 256 MiB`), `vectors.f32` `memmap` RSS, generation pointer publish time (`>8 MB` record cap lifted) | **GO:** 3-hour single clip indexes without `SAMPLE_LIMIT_EXCEEDED` under `< 256 MiB` temp staging; `180k` vectors query `< 300 ms`. **STOP:** Temp disk growth linear in video length or OOM during `_matrix()`. |
| **Level 4** *(Half-Archive Scale)* | `~5,000–10,000` clips, `~200 hours` (`~360k–720k` windows depending on stride) | Consented archive subset (post-`RCS-16` sharded vectors & SQLite index tables) | Multi-day sustained MPS stability, thermal throttling curve, incremental re-index (`1%` changed files) time, `CollectionStore` seek latency | **GO:** Incremental `1%` change re-indexes only delta clips in `< 5 min`; 24h continuous run has flat RSS/MPS baseline. **STOP:** Progressive MPS memory creep or incremental scan exceeding linear delta. |
| **Level 5** *(Full-Archive Target)* | `~10,000–25,000+` clips, **`~400 hours`** (`~720k–1.44M+` windows at 2s–1s) | Full authorized archive (`ARCHIVE_SCALE_QUALIFIED` candidate) | End-to-end build wall time, total index footprint on disk, warm/cold search p50/p95/p99, concurrent Desktop UI scroll + MCP load | **GO:** Full `400h` build completes/resumes cleanly, warm search p95 `< 500 ms`, `verify_generation_artifacts` streaming check bounded, zero data corruption. **STOP:** Any manifest/SQLite/vector limit failure or search p99 degradation. |
| **Level 6** *(Adversarial Scale Soak & Recovery)* | `~400 hours` under simulated faults | Full archive + injected disk full, `SIGKILL` mid-shard, offline volume detach/reattach, `.DS_Store` churn | Recovery time to `READY`, `INTERRUPTED_UNCERTAIN` -> `library_reconcile` -> resume fidelity, zero orphaned locks/corrupt pointers | **GO:** 100% last-good generation preservation, bounded recovery without full rebuild. **STOP:** Any partial pointer exposure or unrecoverable library lock. |

---

## 6. Independent Bilingual Semantic Retrieval Quality Qualification Proposal (`RCS-18`, EN + TR)

**Objective:** Measure authentic retrieval usefulness independently of transport/Desktop-MCP parity (`NOT_OBSERVED` in RC02). Zero private media names or private queries may be committed to Git.

1. **Bilingual Query Taxonomy (`EN` + `TR`, Target ~60–100 Pre-Committed Queries):**
   - **Q1 — English Descriptive Visual & Movement (`~25%`):** Open-vocabulary queries describing posture, formations, costumes, lighting, or stage action (without relying on exact label tags).
   - **Q2 — Canonical French Ballet Terms + Turkish Phonetic/Diacritic Aliases (`~25%`):** Paired queries testing canonical French (`plié`, `développé`, `pirouette`, `arabesque`, `relevé`, `tendu`, `dégagé`, `attitude`) against Turkish/phonetic variants (`pile`/`pliye`, `piruet`/`pirüet`, `röleve`, `tendo`, `degaje`, `atitüd`, `arabesk` ambiguity), verifying Unicode/diacritic handling and `1024`-byte UTF-8 ingress safety.
   - **Q3 — Turkish Natural-Language Descriptive Queries (`~20%`):** Pure Turkish descriptive phrasing testing cross-lingual EG2 retrieval vs English query-expansion rewrite (comparing direct local fallback vs AI-expanded multi-query mode).
   - **Q4 — Compound Constraints & Context/Non-Dance (`~15%`):** Lighting/setting/camera-framing/classroom/rehearsal vs stage performance and social/waiting footage.
   - **Q5 — Hard Negatives & Out-of-Vocabulary Abstention (`~15%`):** Visually similar decoy movements and absent concepts to measure false-positive rate and abstention discipline.
2. **Corpus Coverage & Leakage Controls:**
   - Consented, rights-cleared subset spanning distinct recordings, performers, camera angles, lighting conditions, and non-dance segments (`>= 10–20` diverse clips initially, expanding post-RC02).
   - **Strict Disjointness:** Occurrence, performer, and source-video splits between any tuning/alias-calibration set and the held-out evaluation query pool; zero test queries authored by inspecting model scores on the held-out set.
3. **Evaluation Metrics (Window-Level & Video-Level):**
   - **Primary:** `Recall@1`, `Recall@5`, `Recall@10`, `Precision@5`, `nDCG@10`, and `MRR` (reported separately for `EN`, `TR`, and `French-Alias` strata, and separately for **Video-level** vs **Moment-window-level** `IoU >= 0.3` / temporal overlap).
   - **Safety/Calibration:** Hard-negative false-positive rate, abstention rate, and exact Desktop vs MCP score/rank invariance (`score` tolerance `<= 1e-6`).
4. **Independent Non-Authoring Judging Protocol:**
   - Relevance judgments (`0 = Irrelevant`, `1 = Contextually Related / Weak`, `2 = Clear Target Moment`) created by **non-authoring human judges** (or Owner + independent reviewer blind to model rank/score) watching the candidate source-native time intervals.
   - Any AI-assisted screening (`5+5` or single-LLM) is strictly tagged `AI_CONSENSUS_PROVISIONAL` and **never** promoted to `GOLD_ACCEPTED` human ground truth.
5. **Privacy & Leakage Guardrails:**
   - Queries, media identifiers, and thumbnails stay in the private local workspace (`<VIP_WORKSPACE>`); only anonymized aggregate metrics (`Recall@K`, `nDCG@K`, `MRR`, strata counts) and non-private schema receipts may be committed to Git.

---

## 7. Concise Native macOS Product Maturity & Reuse Summary

Grounded in `orchestrator/messages/native_ui_investigation.md` (verified at `d63a8e726`) and expanded in full by Milestone `M3` (`NATIVE_UI_PRESERVATION_AND_INTEGRATION.md`):
- **Root Cause of Divergence:** `VIPDesktopApp.swift:5220-5228` branches on `Info.plist` key `VIPDiscoveryWorkspace` and renders the CP08 qualification view (`PersonalLibraryManagementView`) because `personal_delivery.py:288` instantiates `BridgeServer(object(), library_management=service)` with `collections_path=None`, `media_presentation_service=None`, and no catalog/search session. Meanwhile, external bundle assembly injected `VIPDiscoveryQualification` naming (`VIP-AUD-D004`, `D006`).
- **Asset Reuse Inventory:** The approved `VIP-UI-04 D5` top-horizontal 5-tab shell (`DiscoveryView`) and **11 SwiftUI/presentation/cache modules** (`WorkspacePresentation`, `AdaptiveWorkspaceViews`, `ResearchFocusPresentation`, `DiscoveryQueryPresentation`, `LibraryPageState`, `MediaPresentationContracts`, `MediaImageCache`, `PersonalLocalDiscoveryViews` panels, `SharedRetrievalViews`, `CollectionsWorkspaceView`, `LibraryWorkspaceView`) remain intact in `apps/macos/VIPDesktop/Sources/` and are **reusable** via clean backend adapters in `personal_delivery.py` + `bridge.py` (`CollectionStore`, enriched `library_search` metadata, inventory catalog projection, and `<= 40 KiB` bounded preview cache) without introducing a second model owner or dev-path fallback.
- **RC02 Mandate:** Per Additive Clarification §4, unifying `PersonalLibraryManagementView`'s CP05 folder/index lifecycle with `DiscoveryView` (`RCS-10`) + fixing AVKit multi-segment/seek/lifecycle bugs (`RCS-09`) is **mandatory in RC02** (`RC02_REQUIRED_CORRECTNESS`).
