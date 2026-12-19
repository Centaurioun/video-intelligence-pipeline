# VIP-RCS-01 — Principal Architect Decision Packet (VIP Discovery RC02)

- **Status:** **`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`** *(Phase 0 Complete — `Gate 2` Re-Verified `APPROVED_FOR_ARCHITECT_DECISION_PACKET` @ `3020ce569c271f1a6c3f1d324d5c9bf74c2b2479`)*
- **Campaign:** `VIP-RCS-01` — Reliability, Correctness & Scale Readiness (Phase 0)
- **Operational Baseline Verified:** `d63a8e726186c6ef757916504238bc42a481596e` (Tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`, branch `codex/vip-operational-delivery-20261219`, PR #389)
- **Engineering / Audit / Main Anchors:** PR #388 (`ff7dd46a3f9b3ac080c76228833c0788ce188d94`) · PR #390 (`95597b96de23927f086d6d410ba7ad4bb33a44d8`) · `main` (`4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`)
- **Proposed Architecture Spec:** [`docs/superpowers/specs/2026-12-19-vip-rcs01-design.md`](../../superpowers/specs/2026-12-19-vip-rcs01-design.md)
- **Provisional Implementation Plan:** [`docs/superpowers/plans/2026-12-19-vip-rcs01-implementation-draft.md`](../../superpowers/plans/2026-12-19-vip-rcs01-implementation-draft.md)
- **Privacy & Redaction:** Local user paths, private workspaces, and private media identifiers are redacted (`<USER_HOME>`, `<VIP_WORKSPACE>`, `<MEDIA_ROOT>`, `<PRIVATE_CORPUS>`).

> **Decision Authority Notice:** This packet does **not** authorize product code changes, operational app replacement, real-media execution, live model inference, or Gate promotion. It packages the verified Phase 0 evidence, six-cycle refinements, unified Native UI design, shared contract freeze candidates, and Waves A–G schedule for Principal Architect decision.

---

## Executive Context & Verified Evidence Basis

1. **52-Finding Independent Audit Verification (`M1`):** All 52 PR #390 findings (`17 P1`, `27 P2`, `8 P3`) were checked directly against `d63a8e726`: **31 `VERIFIED_DEFECT`** (`12 P1`, `14 P2`, `5 P3`), **16 `VERIFIED_LIMITATION`** (`4 P1`, `9 P2`, `3 P3`), **5 `PARTIALLY_VERIFIED_WITH_QUALIFICATION`** (`1 P1`, `4 P2`), **0 `FALSE_POSITIVE`**. All `16` historical test exceptions (`HTE-01`..`HTE-16`) + `tests/gate2/unit/test_verify.py` were reconciled as missing historical Gate 1/2 prerequisites (0 product defects).
2. **Bounded Generated-Fixture Reproductions (`M1-Diag`, Zero Model Load):** `/tmp` probes empirically reproduced `VIP-AUD-C004` (`1200B` Turkish query failure), `VIP-AUD-D004` (Python `bridge.py:297-305` overwriting `LIBRARY_OFFLINE` with `BRIDGE_REQUEST_INVALID` + omitting `"result"`), `VIP-AUD-C006` (`.DS_Store` forcing `PARTIAL`), `VIP-AUD-B001` (stale `owner.sock` lockout), `VIP-AUD-B007` (`HEALTH` starvation), and `VIP-AUD-D002` (valid 2-segment MOV structure vs. `segments.count == 1` inspection).
3. **Material Baseline Nuances:**
   - `VIP-RUL-436` / `PERSONAL_LOCAL_OPERATIONAL_ACCEPTED` is cited by `ORIGINAL_REQUEST.md` and PR #390, whereas committed `STATUS.md` on `d63a8e726` ends at `RUL-434` and `RUL-435` (`"Installed activation and acceptance still pending"`).
   - Live real-media execution, live MPS memory dynamics, ~400h archive scaling, and English/Turkish retrieval accuracy (`RCS-18`) remain **`NOT_OBSERVED`** in Phase 0.

---

## Section 1 — Recommended Minimum Coherent RC02 Scope

Per `ORIGINAL_REQUEST.md` R2, `R164` completion-first priority, and Additive Clarification §4, the recommended **Minimum Coherent RC02 Scope** fixes every verified safety, IPC/ownership, hashing-performance, and playback defect **and** restores the unified Figma/UI-04 native macOS product experience over the single operational `DeliveryService` backend—while cleanly separating heavy streaming refactors (`RCS-16`), ~400h scale benchmarks (`RCS-17`), and human-judged retrieval quality studies (`RCS-18`) into Post-RC02 phases.

| Scope Tier | Included Packages (`RCS-*`) & Audit IDs | Justification & Finish-Line Boundary |
|---|---|---|
| **Core Required (`RC02_REQUIRED_CORRECTNESS`, `RC02_REQUIRED_SAFETY`, `RC02_REQUIRED_RELIABILITY`)** | **`RCS-01`** (`C004`), **`RCS-02`** (`A002`, `A015`, `D013`), **`RCS-03`** (`B009`, `B012`), **`RCS-04`** (`B001`, `B007`), **`RCS-05`** (`B004`, `B002`), **`RCS-06`** (`D003`, `A006`, `D010` pinned tools; excl. `A008`), **`RCS-07`** (`C001`, `C003`, `C005`, `C007`), **`RCS-08`** (`A001`), **`RCS-09`** (`D002`, `D001`, `D008`, `D012`), **`RCS-10`** *(Mandatory per Additive Clarification §4: `D004`, `D005`, `D007`, `D009`, `D014` + Figma/UI-04 unification)*, **`RCS-11`** (`B005` reconcile + bounded `B003` pipe guard) | Closes all verified P1 safety/TOCTOU/launcher, owner-lockout/IPC-framing, `1024B` Turkish query, `O(W×S)` / per-query / per-click hashing, AVKit multi-segment seek, release rollback pin-parity, and `INTERRUPTED_UNCERTAIN` lockout defects; replaces the minimal `VIPDiscoveryQualification` / `PersonalLibraryManagementView` bypass with the unified 5-tab `DiscoveryView` (`"VIP Discovery"`), `CollectionStore`, `<=40 KiB` visual previews, readable filenames/scores, and non-destructive structured errors—preserving a single `DeliveryService` and single MPS model owner. |
| **Recommended RC02 Polish (`RC02_RECOMMENDED_PRODUCT_IMPROVEMENT` + `RCS-14` Ad-Hoc)** | **`RCS-15`** (`C006` `.DS_Store` separation), **`RCS-13`** critical items (`B013` concurrent OP03-R01 tests, `D011` active UI/Python tests, `B006`, `B008`, `B010`), **`RCS-12`** high-leverage items (`A003`–`A005`, `A009`–`A014`, `C008` canonical tie-break & `1e-6` norm, `C009` `DECODE_TIMEOUT` surfacing in `P-D1`), **`RCS-14` minimum** (ad-hoc `codesign --force --sign -` + `codesign --verify --deep --strict` + `--workspace` assembly separation) | Low-risk inclusions that prevent macOS Finder folders from reporting permanent `PARTIAL` coverage (`C006`), prove concurrent restart safety (`B013`), eliminate transient UI error leaks (`A010`), and remove `VIPDiscoveryQualification` packaging confusion (`D006`). |
| **Explicitly Separated Post-RC02 / Non-Goals** | **`RCS-16`** (`C002`, `C009` double-Lanczos perf & MKV/WebM decode compat, `C010`; note `C009` AVKit is in `RCS-09` and `DECODE_TIMEOUT` surfacing is in `RCS-12`), **`RCS-17`** (`Levels 0–6` ~400h qualification), **`RCS-18`** (EN/TR semantic retrieval study), **`RCS-14` Notarization** (multi-Mac distribution), **`RCS-19`** (`HTE-01`..`16` + `test_verify.py` = `NO_IMPLEMENTATION_REQUIRED` / optional CI hygiene), `A008` lockfile merge (`NO_IMPLEMENTATION_REQUIRED`), `B003` `launchd` (`NO_IMPLEMENTATION_REQUIRED`), parked **Gate 3** (Reels/NLE/export) | Prevents schema v2 / sharded vector migrations (`RCS-16`) from destabilizing RC02 reliability fixes, preserves the anti-extrapolation rule (`RCS-17`), avoids blocking engineering on external evaluation media/judges (`RCS-18`), and honors `R164` & `2026-12-01` scope overrides. |

---

## Section 2 — Critical Implementation Path

The critical path runs through **Shared Model Owner IPC/Recovery**, **Unified Bridge/Publication Attribution**, **Unified `DeliveryService` Wiring**, and **Serialized Swift `DiscoveryView` Composition**:

```text
[Gate: Freeze Contracts C1–C5]
   │
   ├─► P-A2 (RCS-03: Guardian seq IPC + atomic owner.sock bind)
   │      └─► P-B1 (RCS-04/05/08: Stale socket probe, HEALTH fast path, cancel abort, playback fd-pin)
   │             └─► P-C1 (RCS-11: JobStore INTERRUPTED_UNCERTAIN reconcile)
   │                    └─┐
   ├─► P-A3 (RCS-01/08: Client/Worker 1024B UTF-8 + decode_windows fd-pin)
   │      └─► P-B3 (RCS-15/07: .DS_Store separation + O(S) indexing fstat)
   │             └─► P-C2 / UI-P1 (RCS-10/01/07/12: bridge.py error allowlist + publication cache + hit attribution)
   │                    ├─┴─► P-D1 / UI-P2 (RCS-10/11: DeliveryService + CollectionStore + PreviewCache + reconcile wire)
   │                    │        │
   ├─► P-A4 / UI-P4 (RCS-09: PlaybackController multi-seg + .readyToPlay + token) ──────┼─► P-E1 / UI-P5 (Unified DiscoveryView + Polling + Error Retention)
   │                                                                                     │        │
   └─► P-B4 / UI-P3 (RCS-10: BridgeContracts/Transport stderr ring + error_code) ────────┘        ▼
                                                                                          P-F1 / UI-P6 (VIP Discovery bundle + ad-hoc codesign)
                                                                                                  │
                                                                                                  ▼
                                                                                          P-F2 (RC02 E2E Generated Python↔Swift Qualification)
```

- **Parallel Off-Critical-Path Tracks:** `P-A1` (`RCS-02` launcher isolation) → `P-B2` (`RCS-06` release activation/rollback parity); `P-C3` (`RCS-12` MCP/registry hardening); `P-D2` (`RCS-13` `B013` concurrent regression soak).

---

## Section 3 — First Dependency-Safe Implementation Frontier (`Wave A` + Ready `C3`/`C5` Prep)

Immediately actionable once the Principal Architect approves the design and issues Wave A release (strictly **generated fixtures only**, zero real media/model load):

| Packet | Scope | Exclusive File Ownership | Prerequisite |
|---|---|---|---|
| **`P-A1`** | `RCS-02` (Launcher env sanitization + `-I` origin probe incl. `bridge` & `mcp_server`) | `scripts/vip_runtime/launchers/vip-runtime.sh`, `scripts/vip_runtime/runtime_release.py` (`verify_release_startup`), `tests/scripts/test_vip_runtime_resolver.py` | Freeze `C4` |
| **`P-A2`** | `RCS-03` (Guardian `seq` pipe correlation + async `worker_exited` drain + atomic socket bind) | `src/vip_fvs/personal_model_guardian.py`, `src/vip_fvs/personal_model_controller.py`, `tests/vip_fvs/unit/test_personal_model_{guardian,controller}.py` | Freeze `C1` |
| **`P-A3`** | `RCS-01` core + `RCS-08` `decode_windows` (`1024B` client error mapping, non-fatal worker `ValueError`, `O_NOFOLLOW` `fd` pinning) | `src/vip_fvs/personal_model_ipc.py`, `src/vip_fvs/personal_model_client.py`, `src/vip_fvs/personal_production.py`, `tests/vip_fvs/unit/test_personal_model_client.py`, `tests/vip_fvs/unit/test_personal_production.py` | Freeze `C1`, `C4` |
| **`P-A4` (`UI-P4`)** | `RCS-09` (Multi-segment `AVAssetTrackSegment`, `.readyToPlay` seek, `playbackToken` guard, `binding_eligible`) | `apps/macos/VIPDesktop/Sources/PlaybackController.swift` *(new)*, `PersonalLibraryManagement.swift` *(`play(_:)` lines 134–168 extraction only)*, `PersonalLocalDiscoveryModel.swift`, `PersonalLibraryManagementTests.swift`, `PersonalLocalDiscoveryTests.swift` | Freeze `C5` |
| **`P-B4` (`UI-P3`)** *(Optional early dispatch)* | `RCS-10` Swift transport (`library_reconcile` & `library_catalog` DTOs, 8 KiB redacted stderr ring, `TMPDIR` forwarding) | `apps/macos/VIPDesktop/Sources/BridgeContracts.swift`, `BridgeTransport.swift`, `BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift` | Freeze `C3`, `C5` *(no dependency on `P-A1`..`P-A4`)* |

---

## Section 4 — Execution Routing: Teamwork vs. Focused Boost vs. Independent Swarm

Per `ORCHESTRATION_AND_EXECUTION_PACKETS.md` §1 (verified read-only), **no `Boost` or `Swarm` CLI exists in the repo**, and Antigravity lacks Codex App `create_thread` primitives (`1 Orchestrator -> N flat subagents`, or separate user sessions coordinated via immutable Git SHAs & receipts):

| Execution Mode | Assigned Packages / Shards | Rationale |
|---|---|---|
| **Teamwork Orchestration (Rolling Frontier + Single Integrator)** | Waves A–F integration, `Contracts C1–C5` fingerprint management, `P-A1`, `P-B3`, `P-C1`, `P-C2` (`UI-P1`), `P-C3`, `P-D1` (`UI-P2`), `P-D2`, `P-F1` (`UI-P6`), `P-F2` | Multiple clean disjoint Python/Swift files can run concurrently in isolated worktrees under rolling-frontier verification without global wave barriers; single Integrator enforces `STALE_IN_FLIGHT` contract checks and signed checkpoints. |
| **Focused Boost Sessions (Deep Single-Seam TDD)** | **`BOOST-01`** (`P-A2` + `P-B1` owner IPC/stale-socket/cancel), **`BOOST-02`** (`RCS-08` Darwin `/dev/fd` + `sandbox-exec` + `resolve_playback` TOCTOU), **`BOOST-03`** (`P-E1` / `UI-P5` unified `DiscoveryView` Swift composition), **`BOOST-04`** (`P-B2` / `RCS-06` activation/rollback `delivery_pins` & lock guard) | Tightly coupled state machines or single-writer Swift view-model compositions where splitting across concurrent writers risks subtle race conditions or merge collisions. |
| **Independent Swarm Qualification (Post-Wave-F Verification)** | **`SWARM-Q1`** (Security/Env/TOCTOU), **`SWARM-Q2`** (20× IPC/Recovery Soak), **`SWARM-Q3`** (`O(S)`/Coverage/Playback/`bridge.py`), **`SWARM-Q4`** (Swift UI + `/tmp` `.app` AX Smoke), **`SWARM-Q5`** *(HELD)* (Live `Level 1` Personal Canary) | Independent non-authoring fault-injection and qualification shards running against the integrated `RC02_ENGINEERING_READY` candidate (`Q1`–`Q4` generated-only; `Q5` strictly held pending separate live authorization). |

---

## Section 5 — Shared Contracts to Freeze Before Implementation (`C1`–`C5`)

Defined in `docs/superpowers/specs/2026-12-19-vip-rcs01-design.md` §4; changing any of these mid-flight marks dependent branches `STALE_IN_FLIGHT`:

1. **`Contract C1` — Model-Owner IPC v2.1:** Monotonic `seq` tagging on `WorkerGuardian` ↔ `_guardian_main` commands/replies, `seq=None` unsolicited `worker_exited` draining, single-flight bounded `guardian.restart()`, pre-bind `self.path.exists() or self.path.is_symlink()` second-owner refusal + short `.o{4hex}` temp socket (`6` chars, `<= 103B` `sun_path`) + `chmod(0o600)` + `listen(16)` + `os.replace()` on `owner.sock`, `startup.lock` + `connect()` + non-blocking `actual-pilot-mps.lock` probe (`OWNER_ORPHAN_LOCK_BUSY` fail-closed), scheduler-bypass `Operation.HEALTH`, uniform `MAX_TEXT_BYTES = 1024` + non-fatal worker `ValueError` reply, startup-timeout `request_stop()`, and an **out-of-band lock-free cancel `multiprocessing.Event` / abort pipe** polled inside `_guardian_main` (avoiding `_operation_lock` deadlock on active `2.0s`-grace cancel).
2. **`Contract C2` — Job Lifecycle & `INTERRUPTED_UNCERTAIN` Reconciliation:** Retain `execution_id` (`LIVE_OWNERSHIP_UNCONFIRMED`) on entering `INTERRUPTED_UNCERTAIN`; keep automatic writes blocked; expose explicit desktop-only `library_reconcile` (`JobStore.reconcile_interrupted(..., lock_free_confirmed=True)`) transitioning `INTERRUPTED_UNCERTAIN -> FAILED` (`error_code = "RECONCILED_AFTER_INTERRUPTION"`) while preserving `job_checkpoints` for `library_retry`.
3. **`Contract C3` — Unified Bridge & Native Discovery DTOs:** Allowlist `DeliveryService` `[A-Z0-9_]{1,64}` error codes in `BridgeServer.handle_line()`, make Swift `ManagedLibraryEnvelope.result` optional + `error_code: String?` (`BridgeError.operationFailure`), enrich `library_search` hits with library-relative `relative_path`, `source_sha256`, `generation_id`, `revision_id`, `row_id`, `expected_ordinal`, `evidence_class="MATCHED"`, `binding_eligible`, add both `library_catalog` and `library_reconcile` to `BridgeContracts.swift` (`P-B4`), and assign full `src/vip_fvs/bridge.py` ownership (`87-105, 200-251, 280-350, 420-430, 633-771`) to `P-C2` to provide explicit `personal_workspace` (`CollectionStore` + `DeliveryWindowReferenceVerifier` + `library_catalog`/`media_catalog`) and `personal_preview_service` (`PersonalPreviewAdapter` `preview-cache`, `<=40 KiB`) seams on `BridgeServer` alongside `library_search` staging in `_accepted_media_hits` (never constructing `DesktopWorkspace(object(), ...)` or calling `set_media_presentation_service()`).
4. **`Contract C4` — Source Boundary, Hashing Cadence & Release Custody:** Descriptor-pinned `O_NOFOLLOW` `/dev/fd/{fd}` + pre/post `fstat` (or single-pass `fstat`-pinned private stage fallback) for `ffprobe`/`ffmpeg`; `O(S)` indexing hashing (`scan_inventory(source, previous=inventory)` stat+ctime cache in `process()`/`publish()`, uncached SHA-256 at admission & `finish_video_index_job()` pre-seal, and `O(1)` per-window `dirfd` + `fstat`); `1×` cached generation artifact verification keyed on `(library_id, digest)` + `fstat`; targeted single-entry `resolve_playback()`; `.DS_Store`/OS-sidecar `ignored_metadata` separation; `-E -s`/`-I` env sanitization in `vip-runtime.sh` + `verify_release_startup` (`bridge`/`mcp_server`); lock-gated `activate_release`/`rollback_release` with `runtime.json.bak` + `delivery_pins.manifest` sync + explicit tool paths.
5. **`Contract C5` — Native UI Identity, Playback & Lifecycle:** Explicit `WindowGroup("VIP Discovery")`, canonical `CFBundleName = "VIP Discovery"`, assembly-time `--workspace` & `--codesign-identity` in `build_app.sh`, multi-segment `AVAssetTrackSegment` range resolution + `.readyToPlay` KVO/status wait + monotonic `playbackToken`, separated `isPolling` vs `busy`, `NSApplicationDelegateAdaptor` `bridge.stop()`, and 8 KiB bounded redacted stderr ring buffer.

---

## Section 6 — Material Architectural Decisions & Retained Risk Dispositions Requiring Approval

### 6.1 Architectural Decisions (`M2` `D1`–`D4` + `M3` `UI Cycles 1–6`)

| Decision | Selected Architecture | Rejected Alternatives (Preserved w/ Reconsideration Triggers) | Approval Needed |
|---|---|---|---|
| **`D1` — RC02 Scope Boundary** | Coherent minimum RC02 remediation + mandatory `RCS-10` unified UI, separating `RCS-16`/`17`/`18` post-RC02 | *D1-A* (keep `PersonalLibraryManagementView` — violates Additive Clarification §4); *D1-C* (monolithic 400h + quality in RC02 — violates `R164`). | **Approve RC02 Boundary** |
| **`D2` — Owner IPC, Health, Cancel & Reconcile** | Seq-framed IPC (`C1`) + lock-verified `owner.sock` cleanup + scheduler-bypass `HEALTH` + `2.0s` cancel guard + explicit lock-free `library_reconcile` (`C2`) | *D2-A* (unsafe unlink/auto-clear — violates `VIP-RUL-400/401`); *D2-C* (`launchd` supervision — deferred per `VIP-RUL-400`; trigger: frequent `B003` field lockouts). | **Approve IPC & Reconcile Model** |
| **`D3` — Media Boundary, Launcher & Rollback** | `O_NOFOLLOW` `/dev/fd/{fd}` + `fstat` (w/ private stage fallback), `-E -s`/`-I` launcher, lock-gated `delivery_pins` sync; keep `vip04-mcp.lock` split (`A008` = no-op) | *D3-A* (raw paths + manual pins); *D3-C* (`pipe:0` — breaks tail-`moov` MP4/MOV seeking). | **Approve TOCTOU & Release Policy** |
| **`D4` — Hashing, `.DS_Store` & Scale Split** | `O(S)` pre/post-hash + `O(1)` `fstat` per window, generation `fstat` read cache, `.DS_Store` `ignored_metadata` (`COMPLETE`), defer streaming v2 (`RCS-16`) post-RC02 | *D4-A* (stat-only trust — violates `VIP-RUL-401`); *D4-C* (manifest v2 inside RC02 — high blast radius; trigger: Day-1 `>17m` clip mandate). | **Approve `O(S)` Cache & Scale Split** |
| **`UI-C1..C6` (`RCS-10`/`09`) — Unified Native UI** | Unify `DiscoveryView` onto single `DeliveryService` + `BridgeServer` (`CollectionStore`, separate `<=40 KiB` `preview-cache`, enriched `library_search`, `library_catalog`, `error_code` survival, non-destructive `detail`, `Raw`/`Grouped` ranks, `PlaybackController`, `"VIP Discovery"` identity) | Dual desktop apps, reverting blindly to `DiscoveryView` without `DeliveryService`, second model owner, on-hover FFmpeg decoding, or burying thumbnails in `vectors.f32`. | **Approve Unified Native UI Design** |

### 6.2 Retained Material Risk & Limitation Acceptance Register (`M2` §4)

| ID | Retained RC02 Limitation | Proposed Disposition | Acceptance Authority |
|---|---|---|---|
| **`VIP-AUD-B003`** (`RCS-11`) | `SIGKILL` of `WorkerGuardian` *mid-native MPS call* leaves orphan holding `actual-pilot-mps.lock` until native call returns; next launch fails closed (`OWNER_ORPHAN_LOCK_BUSY`). | `RETAIN_BOUNDED_LIMITATION` (add Python pipe-EOF watcher; no `launchd`). | Principal Architect + Owner |
| **`VIP-AUD-C002`/`C010`** (`RCS-16`) | 512-frame (`~17.07m` at 2s) / `1 GiB` staging / `4 MB` manifest / `8 MB` record / `1 GB` artifact caps remain until post-RC02 `RCS-16`. | `DEFER_TO_POST_RC02_SCALE` (surface `SAMPLE_LIMIT_EXCEEDED` cleanly). | Owner + Principal Architect |
| **`VIP-AUD-D006`** (`RCS-14`) | Local builds use ad-hoc `codesign --force --sign -` + strict verify; Apple Developer ID notarization deferred unless distributed externally. | `CONDITIONAL_ACCEPT_LOCAL_ADHOC` | Owner |
| **`VIP-AUD-B011`** (`RCS-13`) | Host RSS excludes Metal/MPS driver memory; `guard_mps()` remains synchronous around `infer()`. | `RETAIN_WITH_TELEMETRY_GATE` (measure driver peak in `RCS-17` L1–L2). | Principal Architect |
| **`VIP-AUD-C009`** (`RCS-12` / `RCS-09` / `RCS-16`) | `DECODE_TIMEOUT` error-allowlist surfacing moves to RC02 (`RCS-12`, `P-D1`); AVKit multi-segment seek moves to RC02 (`RCS-09`, `P-A4`); missing `duration_ts` MKV/WebM fail-closed behavior and double-Lanczos decode optimization defer to `RCS-16` (`Wave G`). | `DEFER_NONCRITICAL_PERF_KEEP_FAIL_CLOSED` (surface `DECODE_TIMEOUT` & fix AVKit in RC02; optimize/qualify MKV/WebM in `RCS-16`). | Principal Architect |
| **`VIP-AUD-A007`** (`RCS-12`) | `OFFLINE_PROFILE` restricts IP sockets; legacy non-personal `desktop`/`mcp` CLI paths remain distinct. | `RETAIN_BOUNDED_OR_TEST_CONDITIONAL` (avoid untested `sandbox-exec` regressions). | Principal Architect |
| **`RCS-18`** | Bilingual `EN`/`TR` semantic retrieval accuracy (`Recall@K`/`nDCG`) is `NOT_OBSERVED` in RC02. | `EXPLICIT_NON_CLAIM_IN_RC02` | Owner + Principal Architect |

---

## Section 7 — Immediately Actionable Packages Post-Approval (Generated-Only Engineering Frontier)

Upon Principal Architect approval of `2026-12-19-vip-rcs01-design.md` (`Contracts C1–C5`) and Wave release authorization (without waiting for real media, live EG2 model runs, or external Figma files):
- **Immediate Wave A (`P-A1`..`P-A4` + `P-B4`/`UI-P3`)** → **Rolling Waves B–F (`P-B1`..`P-F2`)** → **`SWARM-Q1`..`SWARM-Q4`** generated fault-injection & GUI AX smoke in `/tmp`, achieving **`RC02_ENGINEERING_READY`** → **`RC02_GENERATED_QUALIFIED`** → **`RC02_OPERATIONAL_CANDIDATE`**.

---

## Section 8 — Blocked / Held Packages Pending Evidence or Separate Authorization

| Held Package / Gate | Blocking Prerequisite / Required Separate Authorization |
|---|---|
| **`SWARM-Q5` (`Level 1` Operational Canary) & `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED`** | Separate operational activation authorization, consented local `<VIP_WORKSPACE>` canary media, live EG2/MPS execution, and Owner + Principal Architect sign-off on retained limitations. |
| **`RCS-16` + `RCS-17` (`Levels 2–6` toward ~400h Archive Scale)** | RC02 completion + separate Wave G authorization + schema v2 migration approval + consented archive media & multi-day compute grant. |
| **`RCS-18` (Independent Bilingual `EN`/`TR` Retrieval Quality Study)** | Consented, rights-cleared bilingual corpus (`>=10–20+` clips, disjoint splits) + non-authoring blind human judging protocol (`GOLD_ACCEPTED=false` until run). |
| **`RCS-14` Developer ID Notarization / `A007` `sandbox-exec` Expansion / `RCS-19` CI Hygiene (`HTE-01`–`06`,`16`)** | Multi-Mac external distribution decision (`RCS-14`), isolated Darwin `sandbox-exec` probe evidence (`A007`), or explicit CI Owner authorization (`RCS-19`). |

---

## Section 9 — Recommended Post-RC02 Work

1. **Wave G1 (`RCS-16`):** Streaming window-by-window decode → embed → unlink (`< 256 MiB` temp budget), removal of 512-frame (`~17m`) cap & double-Lanczos decode overhead, MKV/WebM container fallback verification, and manifest v2 / SQLite / `memmap` vector sharding.
2. **Wave G2 (`RCS-17` Levels 0–6):** Staged empirical throughput, MPS driver memory (`driver_allocated_memory()`), thermal, SQLite WAL, and fault-soak qualification up to ~400 hours (strictly prohibiting extrapolation from small fixtures).
3. **Wave G3 (`RCS-18` Bilingual Retrieval Quality):** Pre-committed ~60–100 `EN` + `TR` + French-ballet-alias queries, hard-negative abstention metrics (`Recall@K`, `Precision@K`, `nDCG@10`, `MRR`), Desktop/MCP score parity check, and independent human ground-truth judging.
4. **Deferred Research (Out of RC02/Scale Denominator):** Parked `Gate 3` (Reels/NLE/export), `SigLIP2` / `EG2` fine-tuning, `MediaPipe` pose reranking, and optional post-D5 visual extras.

---

## Gate 2 Reconciliation Status (`INDEPENDENT_ARCHITECTURE_REVIEW.md` & `gate2_challenge.md`)

All findings from the initial `Gate 2` review (`CHANGES_REQUIRED` on `1499b1a53`) and `gate2_challenge.md` were reconciled across `M1`, `M3`, `M4`, and `M5` and confirmed resolved on re-verification snapshot **`3020ce569c271f1a6c3f1d324d5c9bf74c2b2479`** (**`APPROVED_FOR_ARCHITECT_DECISION_PACKET`**, **0 remaining empirical discrepancies**, **0 intra-wave overlaps across Waves A–G**):

| Gate 2 / Challenge Finding | Affected Artifacts & Repair Applied | Re-Verified Status (`3020ce569`) |
|---|---|---|
| **`GATE2-B01`** (`BridgeServer` / `DesktopWorkspace` / `MediaPresentationService` wiring contradiction & `bridge.py` / `BridgeContracts.swift` gaps) | Updated `Contract C3` (`design.md`), `P-B4` / `P-C2` / `P-D1` (`implementation-draft.md`), `M3` §5.2/§8, and Packet §5 (`personal_workspace` + `personal_preview_service` seam, `_accepted_media_hits` `library_search` staging, full `bridge.py` ownership in `P-C2`, `library_catalog` + `library_reconcile` in `BridgeContracts.swift`). | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |
| **`GATE2-B02`** (`AGENTS.md` Rule 5 `subagent-driven-development` violation) | Replaced `implementation-draft.md:5` directive with `dispatching-parallel-agents`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, and `executing-plans`. | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |
| **`GATE2-S01`** (`WorkerGuardian._operation_lock` cancel deadlock hazard) | Updated `Contract C1` §4 (`design.md`), `P-B1` (`implementation-draft.md`), and Packet §5 to use an out-of-band lock-free cancel `multiprocessing.Event` / abort pipe polled inside `_guardian_main`. | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |
| **`GATE2-S02`** (`PersonalModelController` temp socket `+10B` `sun_path` hazard) | Updated `Contract C1` §2 (`design.md`), `P-A2` (`implementation-draft.md`), and Packet §5 to `.o{4hex}` (`6` chars, `<= 103B` check) while preserving pre-bind second-owner refusal. | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |
| **`GATE2-S03`** (Redundant `scan_inventory()` passes in `process()` / `publish()`) | Updated `Contract C4`, `P-B3`, `P-C2`, and `P-D1` to leverage `scan_inventory(source, previous=inventory)` `VIP-AUD-C007` stat+ctime cache inside `process()`/`publish()` while keeping uncached SHA-256 at admission and `finish_video_index_job()` pre-seal. | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |
| **`MINOR_CLARIFICATION #1–#3` & `gate2_challenge.md` Citations** | Clarified `P-A4` `play(_:)` (`134-168`) vs `P-E1` handoff; aligned `UI-P6` vs `P-F1` (`WindowGroup` in `P-E1`); corrected Probe 5 phrasing (`valid 2-segment MOV structure vs. segments.count == 1 inspection`); fixed `M3` line/path citations (`bridge.py:297-305, 768-771`, `Sources/VIPDesktopApp.swift`); harmonized `B012` on `P-B1`, `C009` (`RCS-12`/`09`/`16`), and `run_surface` `SHARED_OWNER_UNAVAILABLE` nuance. | **`APPROVED_FOR_ARCHITECT_DECISION_PACKET`** (`CONFIRMED_RESOLVED`) |

---

## Appendix — Additive Clarification Deliverables Traceability (`M3` §§1–10)

All 10 mandatory Additive Clarification deliverables reside in [`NATIVE_UI_PRESERVATION_AND_INTEGRATION.md`](./NATIVE_UI_PRESERVATION_AND_INTEGRATION.md) and are integrated into `M4` (`Contracts C3, C5` and `P-A4`, `P-B4`, `P-C2`, `P-D1`, `P-E1`, `P-F1`):
1. **Original UI Design Authority Register** → `M3` §1 (classifies Figma `v1.0`–`v1.4` parked Reels, `2026-12-01` scope override, `VIP-UI-RESEARCH-01D/01E`, `UI-02`, `UI-04 D5` approved, `D6`/`F23`/`RC01`, `VIP-FIN-26`, `CP05-G`, and `CP08` minimal harness).
2. **Native UI Architectural Lineage & `VIPDiscoveryQualification` Diagnosis** → `M3` §2 (traces `7eac95181` → `50589cf5b` → `5294050dc` → `ff7dd46a3` → `69a0c0ebf` `BridgeServer(object(), ...)` fork + external qualification bundle/`Info.plist` + untitled `WindowGroup`).
3. **Historical vs. Installed Feature-Parity Matrix** → `M3` §3 (14-row comparison across shell, components, library management, indexing, shared owner, search, visual previews, filenames, readable intervals, scores, playback, collections, errors, persistence).
4. **Existing Component Reuse Assessment** → `M3` §4 (reuses `DiscoveryView` + 11 Swift modules directly or via adapter; retires dead `PersonalLocalDiscoveryView` `136-208` and standalone `PersonalLibraryManagementView` bypass).
5. **Production Backend Integration Design** → `M3` §5 (`DeliveryService` + single `BridgeServer` + `CollectionStore` + separate `<=40 KiB` `preview-cache` + `library_catalog` + enriched `library_search` + `bridge.py` error allowlist, zero second model owner).
6. **Unified Navigation & Interaction Proposal (6-Cycle Refined)** → `M3` §6 (5-tab `DiscoveryView` + persistent active-library pill + `Raw`/`Grouped` ranks + human-readable time alongside native PTS + non-destructive errors + read-only custody `Settings`).
7. **RC02 Native UI Acceptance Criteria** → `M3` §7 (7 concrete criteria covering identity, error propagation, attribution/previews, responsive `Cancel`/`isPolling`, AVKit multi-segment/token playback, collections/quit hook, and `VIP_CP05_FIXTURE` guard).
8. **Dependency-Aware UI Task Packets** → `M3` §8 (`UI-P1`..`UI-P6` absorbed into `M4` `P-C2`, `P-D1`, `P-B4`, `P-A4`, `P-E1`, `P-F1`).
9. **Generated-Fixture & Operational GUI Qualification Strategy** → `M3` §9 (Stage A `VIPDesktopTests` + Python↔Swift subprocess, Stage B `/tmp` `.app` AX smoke, Stage C held live operational canary).
10. **Unavailable Design Evidence Register** → `M3` §10 (explicitly logs absent external Figma `.fig`/PNGs, absent `359c91a17`/`17e15b604`/`8d01d53de` git commits, uninspected `<VIP_WORKSPACE>/evidence/` screenshots, and untouched host `.app` bundle).
