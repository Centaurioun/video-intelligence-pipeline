# VIP-RCS-01 — Orchestration Capability Assessment, Cross-Session Protocol & Boost/Swarm Packets

**Campaign:** `VIP-RCS-01` — Phase 0 Planning & Architecture (Milestone `M4`)  
**Operational Baseline:** `d63a8e726186c6ef757916504238bc42a481596e`  
**Plan Reference:** `docs/superpowers/plans/2026-12-19-vip-rcs01-implementation-draft.md` (`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`)  
**Spec Reference:** `docs/superpowers/specs/2026-12-19-vip-rcs01-design.md` (`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`)  
**Activation State:** **`UNACTIVATED — PRINCIPAL ARCHITECT APPROVAL & PER-PACKET TASK GRANTS REQUIRED`**

---

## 1. Antigravity Environment Capability Assessment (Verified Read-Only)

Inspection of the local Antigravity runtime and repository state (`env_baseline.md` §5 and `.codex/config.toml` / `docs/architecture/*`) establishes the following exact orchestration boundary:

| Capability Dimension | Observed State in Current Antigravity Environment | Operational Implication |
|---|---|---|
| **In-Session Subagent Dispatch** | Supported via `invoke_subagent` (`TypeName: "self"`, `Workspace: "inherit" \| "branch" \| "share"`) and peer/parent `send_message`. | Effective for bounded single-session Teamwork campaigns (e.g., Phase 0 `M1`–`M5` and non-overlapping Wave shards when `branch`/`share` worktrees or disjoint files are enforced). |
| **Codex App Native Thread Primitives** | `create_thread`, `send_message_to_thread`, `wait_threads`, `read_thread`, `list_threads` exist **only** in Codex App protocols (`CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md`, `.codex/config.toml`) and are **not available** inside Antigravity. | Antigravity sessions cannot programmatically launch or supervise independent top-level Codex threads. |
| **Repository `Boost` or `Swarm` CLI/Tools** | **Absent.** Zero `Boost` or `Swarm` CLI scripts, binaries, or configuration manifests exist in the repository (`swarm` appears only as prose in `README.md` / `AGENTS.md`). | "Boost" and "Swarm" refer to **execution patterns** (focused high-depth single-seam remediation vs. multi-shard parallel verification/implementation), not built-in repository tools. |
| **Nested Subagent Delegation** | System prompt / Teamwork rules prohibit chaining subagents (`workers do not spawn another generation`). | Topology inside one Antigravity session is strictly `1 Orchestrator -> N Workers` (flat 1-level rolling frontier). |
| **Cross-Session Parallelism** | Separate top-level Antigravity or Codex user sessions do not share live `send_message` channels with this session. | Multi-session Boost/Swarm execution MUST coordinate through immutable Git commits, isolated worktrees, and durable file-backed handoff receipts. |

---

## 2. Cross-Session Orchestration & Integration Protocol (Rolling Frontier)

When Wave execution spans multiple Antigravity sessions, focused Boost sessions, or Codex sessions:

1. **Single Integrator Authority & Branch Discipline:**
   - One designated **Integration Orchestrator** owns the target execution branch (`antigravity/vip-rc02-implementation-...` branched from `d63a8e726186c6ef757916504238bc42a481596e`), commits/pushes signed checkpoints (`commit.gpgsign=true`, SSH), and updates `CAMPAIGN_LEDGER.md`.
   - Workers never write directly to canonical `main`, PR #388/#389/#390 branches, or another worker's worktree.
2. **Immutable Candidate & Worktree Binding:**
   - Before any write-capable turn, a session verifies: (a) exact `base_sha`, (b) isolated `git worktree` on its own `rcs01/<packet-id>` branch, (c) frozen contract digest (`2026-12-19-vip-rcs01-design.md` §4 `C1`–`C5`), and (d) exclusive file-ownership list from `2026-12-19-vip-rcs01-implementation-draft.md` §0.2.
3. **Stale-Base & Contract-Delta Invalidation (`STALE_IN_FLIGHT`):**
   - Whenever an upstream packet modifies a shared contract (`C1`–`C5`), the Integrator bumps the contract fingerprint in `CAMPAIGN_LEDGER.md`. Any running descendant packet built against the old contract becomes `STALE_IN_FLIGHT` and must rebase/reconcile before integration.
4. **Rolling-Frontier Scheduling (No Artificial Global Wave Barriers):**
   - As soon as a prerequisite packet (`e.g., P-A2`) passes verification and integrates cleanly, dependent downstream packets (`e.g., P-B1`) unlock immediately without waiting for unrelated Wave A packets (`P-A1`, `P-A4`).
5. **Durable Git-Backed Handoff & Review Receipt Schema:**
   - Every completed packet commits its code/tests + a compact YAML/Markdown receipt (never relying on chat memory alone) containing:
     - `packet_id`, `base_sha`, `head_sha`, `contract_fingerprint`
     - `modified_paths` (verified subset of exclusive ownership)
     - `test_commands` & exact observed counts (`PYTHONPATH=... --import-mode=importlib`, `/usr/bin/swift test --scratch-path ...`)
     - `open_problems` / `residual_risks`
   - An **independent non-authoring reviewer** inspects each `BUILD_GREEN` packet against the Principal Architect rubric and records `REVIEW_PASS` / `REVIEW_CHANGES_REQUIRED` before integration.

---

## 3. Ready-to-Use Unactivated Boost Task Packets (`UNACTIVATED`)

**Status:** `UNACTIVATED — PRINCIPAL ARCHITECT APPROVAL REQUIRED`  
*(Each Boost packet targets a tightly coupled defect cluster requiring deep single-session reasoning, RED/GREEN/REFACTOR TDD, and zero distractions.)*

### `BOOST-01` — Shared Model Owner IPC Framing, Stale `owner.sock`, `HEALTH` Fast Path & Cancel (`P-A2` + `P-B1` Core)
- **Activation Gate:** Frozen `Contract C1` + Wave A/B release.
- **Scope (`RCS-03`, `RCS-04`, `RCS-05`):**
  - `src/vip_fvs/personal_model_guardian.py`, `src/vip_fvs/personal_model_controller.py`, `src/vip_fvs/personal_delivery.py` (`ensure_owner`, `launch`), `tests/vip_fvs/unit/test_personal_model_{guardian,controller}.py`, `tests/vip_fvs/unit/test_personal_delivery_recovery.py`.
- **Objective:** Sequence-tag Guardian pipe IPC separating async `worker_exited`; bind `owner.sock` atomically via temp path + `chmod(0o600)` + `listen(16)` + `os.replace`; probe `connect()` + `actual-pilot-mps.lock` (`LOCK_EX | LOCK_NB`) inside `ensure_owner()` under `startup.lock`; answer `Operation.HEALTH` off the inference FIFO; propagate startup timeout `request_stop()` and bounded active `EMBED_VIDEOS` cancellation.
- **Verification Precondition:** Run pytest with `TMPDIR=/tmp/vr` (`sun_path <= 104B`).
- **Non-Goals:** Touching `JobStore` (`P-C1`), `CollectionStore` (`P-D1`), or real EG2 weights.

### `BOOST-02` — Source-Boundary `ffprobe`/`ffmpeg` Descriptor TOCTOU Closure (`P-A3` / `RCS-08`)
- **Activation Gate:** Frozen `Contract C4` + `P-00` integrated + Wave A release.
- **Scope (`RCS-08`, `P-A3` only):** `src/vip_fvs/personal_production.py` (`decode_windows`), `tests/vip_fvs/unit/test_personal_production.py`. *(Note: `personal_delivery.py` `resolve_playback` is exclusively owned by `P-B1` / `BOOST-01` in Wave B — zero Teamwork/Boost overlap.)*
- **Objective:** Eliminate pathname TOCTOU between descriptor-relative verification and `ffprobe`/`ffmpeg` execution using `O_NOFOLLOW` `fd` + `pass_fds` `/dev/fd/{fd}` (with `os.lseek(0)` + pre/post `os.fstat(fd)` stability, dropping `st_nlink == 1` on user source media) and verify Darwin `fdescfs` + `OFFLINE_PROFILE` `sandbox-exec` behavior across generated MP4 (faststart & tail-`moov`), MOV, MKV, and WebM (falling back to single-pass `fstat`-pinned `0o700` private stage copy if any container fails `/dev/fd`).
- **Non-Goals:** Touching `decode_windows` 512-frame limit (`RCS-16`) or `personal_delivery.py` (`P-B1`).

### `BOOST-03` — Unified Native `DiscoveryView` Swift Composition & Error/Polling Resilience (`P-E1` / `RCS-10`)
- **Activation Gate:** `P-A4`, `P-B4`, `P-D1` integrated + Frozen `Contracts C3, C5`.
- **Scope (`RCS-10` / `UI-P5`):** `apps/macos/VIPDesktop/Sources/{VIPDesktopApp,PersonalLibraryManagement,LibraryWorkspaceViews,PersonalLocalDiscoveryViews,WorkspacePresentation,MediaPresentationState,MediaPresentationViews}.swift`, `Tests/VIPDesktopTests/{MediaWorkspaceIntegrationTests,WorkspacePresentationTests}.swift`.
- **Objective:** Remove `PersonalLibraryManagementView` top-level bypass (`VIPDesktopApp.swift:5220-5228`), enforce `WindowGroup("VIP Discovery")` + `NSApplicationDelegateAdaptor` `bridge.stop()`, preserve `detail`/`hits` on transient errors, decode `error_code` via `BridgeError.operationFailure`, decouple `isPolling` from `busy` so `Cancel` stays responsive, unify `DiscoveryView` across `Library`/`Discover`/`Collections`/`Index & System`/`Settings`, and retire dead `PersonalLocalDiscoveryView`.
- **Verification Precondition:** Always invoke `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch`.

### `BOOST-04` — Release Activation/Rollback Lock Guard & `delivery_pins` Atomic Sync (`P-B2` / `RCS-06`)
- **Activation Gate:** `P-A1` integrated + Frozen `Contract C4`.
- **Scope (`RCS-06`):** `scripts/vip_runtime/runtime_release.py`, `scripts/vip_runtime/launch.py`, `tests/scripts/test_vip_runtime_build_release.py`.
- **Objective:** Gate `activate_release` and `rollback_release` on owner-exit & free `actual-pilot-mps.lock`; re-run `_validate_python` + `verify_release_startup` during rollback; atomically backup `config/runtime.json` and sync `delivery_pins.manifest`; prefer explicit `config/runtime.json` `ffmpeg`/`ffprobe` pins before `PATH`; preserve `vip-eg2-mps-py313-darwin-arm64-v2.lock` exactness without merging `vip04-mcp.lock`.
- **Verification Precondition:** Run pytest with `GIT_CONFIG_GLOBAL=/dev/null`.

---

## 4. Independent Swarm Qualification Plan (`UNACTIVATED`)

**Status:** `UNACTIVATED — RUNS ONLY AFTER WAVE F BUILD_GREEN + PRINCIPAL ARCHITECT QUALIFICATION GRANT`

Post-implementation verification executes across **4 generated-only disjoint Swarm shards (`SWARM-Q1`..`SWARM-Q4`)** plus **1 gated operational shard (`SWARM-Q5`, separate Owner/Architect live authorization)**:

| Shard ID | Mode & Preconditions | Scope & Fault-Injection Matrix | Pass Gate |
|---|---|---|---|
| **`SWARM-Q1`** — Security, Env & TOCTOU Verification | Generated-only (`/tmp`, zero model, zero real media) | Poisoned `PYTHONPATH`/`PYTHONHOME` launch (`A002`), `vip_fvs.bridge`/`mcp_server` origin tests (`A015`/`D013`), symlink-swap during `decode_windows`/`resolve_playback` (`A001`), symlink `owner.log`/`registry` (`A014`/`A005`), MCP config nofollow + `1024B` caps (`A009`/`A013`), rollback pin parity (`D003` with `GIT_CONFIG_GLOBAL=/dev/null`). | 100% pass; zero unpinned path opens. |
| **`SWARM-Q2`** — IPC, Concurrency & Crash-Recovery Soak | Generated-only (`TMPDIR=/tmp/vr`, `sun_path <= 104B`, dummy worker) | 20× concurrent `startup.lock` + `PersonalModelController` races (`B013`), idle `worker_exited` + `restart` (`B009`), stale `owner.sock` recovery vs `OWNER_ORPHAN_LOCK_BUSY` refusal (`B001`/`B003`), `HEALTH < 100ms` under 5s blocked `EMBED_VIDEOS` (`B007`), active cancel (`B004`), `INTERRUPTED_UNCERTAIN` -> `library_reconcile` -> `library_retry` (`B005`). | 100% pass across 20 cycles; zero orphan dummy processes in `/tmp`. |
| **`SWARM-Q3`** — Indexing I/O, Coverage & Playback Correctness | Generated-only (`ffmpeg`-synthesized MP4 + 2-seg MOV + `.DS_Store`) | `1200B` Turkish UTF-8 `LIBRARY_QUERY_TOO_LONG` (`C004`) + worker survival, `O(S)` hash-count spy (`C001`), `1×` artifact SHA-256 across 10 searches (`C003`), `O(1)` playback verify (`C005`), `.DS_Store` `COMPLETE` (`C006`), `C008` canonical tie-break, `BridgeServer` `LIBRARY_OFFLINE` code survival (`D004`), raw Desktop-vs-MCP `Double` score parity `<=1e-6` (`UIR-R06`), preview-cache `<=40 KiB` + `256 MiB` LRU eviction (`UIR-R01`), and `collection_seek_request` across benign generation replacement & revision drift (`UIR-R02`). | 100% pass; verified linear `O(S)` I/O. |
| **`SWARM-Q4`** — Swift UI & Generated Bundle AX Qualification | Generated-only (`/usr/bin/swift test` + `/tmp` `.app` bundle, never `<VIP_WORKSPACE>`) | Full `VIPDesktopTests` suite (`swift test` + `swift test -c release` for `UIR-R03`) + `/tmp` signed `VIPDesktop.app` (`codesign --verify --deep --strict`) launch checking window title `"VIP Discovery"`, all 5 tabs, visual cards + `<=40 KiB` previews (`UIR-R01`), `Cancel` during `isPolling`, non-destructive error banner, multi-segment MOV `.readyToPlay` seek, single `PlaybackPresentationOwner` (`UIR-R04`), full 10/10 row AX check (`UIR-R07`), layout-transition continuity (`UIR-R08`), `CollectionStore` persistence across `Cmd+Q` (`UIR-R02`), C05 `ACT-UI01–14` invariants, zero leaked child processes. | 100% pass; zero `VIPDiscoveryQualification` branding. |
| **`SWARM-Q5`** *(HELD — Separate Live Authorization)* — Operational Canary (`Level 1`) | Authorized `<VIP_WORKSPACE>` + live EG2 MPS (8–20 local clips) | Witnessed `H0` Desktop journey + concurrent `personal-mcp` parity (enforcing `UIR-DEV-001` fresh MCP preflight & `UIR-DEV-002` raw SDK envelope capture), `Level 1` MPS/RSS telemetry (`<= 6 GiB`), `UIR-R07`–`R09` operational checks, clean restart, `rollback_release` drill, and `OWNER`/`ARCHITECT` sign-off on retained limits (`B003`, `C002`/`C010` 512-frame cap, ad-hoc signing, `RCS-18` `NOT_OBSERVED`). | Required exclusively for `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED`. |
