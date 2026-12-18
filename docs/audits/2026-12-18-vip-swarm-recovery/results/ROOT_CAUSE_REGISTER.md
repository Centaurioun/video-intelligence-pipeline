# VIP — Root Cause Register

**Mission:** `VIP-SWARM-RECOVERY-2026-12-18` | **Status:** Static Audit (`VERIFIED_SOURCE` / `VERIFIED_RECEIPT_SCOPE` / `NOT_OBSERVED`)

---

## 1. Material Findings (Section 7 Schema)

### F-01: F23 Composition Omitted `mcp_server.py` and MCP Tests (P0)
- **Domain:** `integration` / `mcp`
- **Observed Facts vs Inference:** `50589cf5:src/vip_fvs/` contains `mcp_tools.py` (1117 lines) but **no `mcp_server.py`**, and `tests/vip_fvs/integration/` lacks `test_mcp_server.py` and `test_personal_local_mcp.py` (`VERIFIED_SOURCE` via `git ls-tree -r 50589cf5`). `78246b60:docs/agent-runs/2026-12-17-vip-fin-26/F23/COMPOSITION-MANIFEST.md:10-289` has zero rows for `E11`. `mcp_server.py` exists on `33cd0c27` (`codex/vipfin26-e11-20261217`).
- **Affected User Step:** Independent MCP discovery with GUI closed (`E21`).
- **Confidence & Root Cause:** High (`CONFIRMED` by verifier). Manual 155-path blob projection onto `main` (`4dda87bd`) skipped `E11`.
- **Minimum Remedy:** Cherry-pick/merge `E11` (`33cd0c27`) `mcp_server.py` + MCP tests into the convergence branch and pin `mcp`+`anyio` in the single `RUL-202` env.
- **Proposed Acceptance Check:** Run `pytest tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_personal_local_mcp.py` (non-skipped) and `test_desktop_shared_retrieval.py::test_d_t05_t06_three_interface_parity_desktop_cli_mcp`.
- **Effort / Approval:** Small / Engineering integration approval.

### F-02: Five Live-Blocking Desktop/Bridge Wiring Defects (P0)
- **Domain:** `desktop` / `bridge`
- **Observed Facts vs Inference:** At `50589cf5` (`VERIFIED_SOURCE`, `CONFIRMED` by verifier):
  - *Defect A:* `src/vip_fvs/bridge.py:1425` calls `_build_server(args)` with `media_presentation_authority=None`; passing `--media-presentation-config` (`VIPDesktopApp.swift:168-172`) raises `MEDIA_AUTHORITY_UNVERIFIED` (`bridge.py:1191-1192`, exit 2).
  - *Defect B:* `LibraryWorkspaceViews.swift:161,182` (`sourcePresentation`, `sourceSampleOverview`) have 0 callers across `Sources/`.
  - *Defect C:* 0 `AVPlayer.seek` or `CMTime` calls in `Sources/`; `BridgeContracts.swift:3-15` omits `collection_add_window`.
  - *Defect D:* `VIPDesktopApp.swift:1821-1841` (`startupSettings`) omits `realEG2*` fields → `:145-160` always passes `--fake-embedder`.
  - *Defect E:* `settingsForm` (`:4225`) is not persisted in `UserDefaults`; 0 `willTerminate`/`NSApplicationDelegateAdaptor` hooks in `Sources/` (relies on `deinit` `:4130`).
- **Affected User Step:** Desktop startup, real search, preview, source-native seek, save/reopen (`D23`, `D24`).
- **Confidence & Root Cause:** High. SwiftUI views/models were built against mock `BridgeChildController` doubles without end-to-end live Bridge wiring.
- **Minimum Remedy:** Wire `media_presentation_authority` in `bridge.py:main()`, connect `sourcePresentation` views, implement `AVPlayer.seek(to: CMTime)` + `collection_add_window`, expose `realEG2*` settings, persist workspace config, and add `willTerminateNotification`.
- **Proposed Acceptance Check:** Live `VIPDesktop` launch against real `python -m vip_fvs.bridge` executing `D24` (search, seek 2 hits, save, restart, reopen).
- **Effort / Approval:** Medium / Engineering approval.

### F-03: B12 Legacy Loader Pins, Zero Teardown Reserve, and Uncommitted Diagnostics (P0)
- **Domain:** `runtime` / `operations`
- **Observed Facts vs Inference:** `50589cf5:src/vip_fvs/eg2_candidate_identity.py:668-715,854-862` binds `EG2CandidatePrecallBinding` to legacy R221/R223/R234/R251 campaign schemas; `R233` (`0061c8c6:.../R233_LIVE_IDENTITY_PREFLIGHT.json:87`) marks it `FROZEN_LOADER_NOT_REUSABLE_FOR_CURRENT_OPERATIONAL_RELEASE`. `eg2_qualification.py:632,787,1184,1201` sets `ITIMER_REAL=60s` equal to `run_with_process_watchdog=60s` (`proc.kill()`, no `start_new_session`/`os.killpg`), leaving 0s teardown reserve. `codex/vip-fin-26-b12-mechanism` and `codex/vip-fin26-b12-rul273-diagnostics` have **0 commits** ahead of F23.
- **Affected User Step:** Real EG2 model qualification (`B12`) and all real-embedder search (`A22`, `B23`, `D24`).
- **Confidence & Root Cause:** High.
- **Minimum Remedy:** Add `start_new_session=True`, `os.killpg`, and a 15s teardown reserve; decouple local B12 technical-identity check from retired R221/R223 campaign pins; run 1-attempt Phase 0/1 diagnostic probe.
- **Proposed Acceptance Check:** Phase 0 (env/MPS import) + Phase 1 (bounded synthetic text + singleton image forward + explicit MPS teardown) with parent-written durable receipt.
- **Effort / Approval:** Small–Medium / Owner release `M`.

### F-04: Dual Search Stacks (Stack A vs Stack B) With Incomplete Feature Parity (P0)
- **Domain:** `architecture` / `retrieval`
- **Observed Facts vs Inference:** `bridge.py:28-40` exposes 6 overlapping search ops. Stack A (`multi_source_index.py` / `discovery_service.py`) has terminology expansion (`multi_query.py`), no-match/abstain states, and `collection_add_candidate`, but `cli_multi_source.py:23-27` hard-refuses real embedders. Stack B (`video_persistence.py` / `personal_local_library_search.py`) supports real EG2 video windows, but re-reads all member artifacts **3× per query** (`:301,375,382`), embeds raw `(lease.query,)` with **no terminology wiring** (`:322`), has **no no-match threshold** (`video_retrieval.py:80-113`), and lacks Swift save-to-collection. `assisted_expander` (`multi_query.py:198`) has **0 callers** in `src/` or `apps/`.
- **Affected User Step:** Natural-language & multilingual ballet search, empty/no-match honesty, save/reopen.
- **Confidence & Root Cause:** High (`CONFIRMED` by verifier).
- **Minimum Remedy:** Designate **one canonical stack** for First Usable Slice (e.g., Stack B + terminology wiring + no-match threshold + single-read cache + `collection_add_window`, or unlock Stack A real embedder).
- **Proposed Acceptance Check:** `B23` smoke query + negative control (no-match) + multilingual ballet query.
- **Effort / Approval:** Medium / Engineering approval.

### F-05: Media Path & Memory Hazards on Real Video (P1)
- **Domain:** `media`
- **Observed Facts vs Inference:** `50589cf5:src/vip_fvs/real_source_probe.py:77,183,225,240` calls `path.read_bytes()` **3×** (OOM on multi-GB video) and bypasses `gate0/media/proc.py` (`run_bounded`). `discovery_service.py:528-533` synchronously SHA-256-hashes the entire source file on every seek/playback request. `preview_cache.py:148,156` calls `root.resolve(strict=True)` *before* `os.open(..., O_NOFOLLOW)`, defeating symlink refusal. `personal_local_video.py:1924` rejects `start_pts < 0`, contradicting `gate0/media/decode.py:626`.
- **Affected User Step:** Real-video admission, preview caching, and seek/playback (`A22`, `D24`).
- **Minimum Remedy:** Stream-hash or use `(dev, ino, size, mtime_ns)` metadata fast-path with bounded probe; fix `O_NOFOLLOW` order in `preview_cache.py`; allow valid negative PTS.
- **Effort / Approval:** Small–Medium / Engineering approval.

### F-06: Zero VIP-FIN-26 CI & False-Green Test Seams (P1)
- **Domain:** `evidence` / `test`
- **Observed Facts vs Inference:** `git diff 4dda87bd 50589cf5 -- .github/` is empty. All 6 workflows run on `ubuntu-latest` for legacy suites; 0 macOS Swift jobs and 0 `tests/vip_fvs/` runs. `test_desktop_shared_retrieval.py:281,357` skips when `mcp` is absent. 7/8 `BridgeProcessQualificationTests.swift` default-skip. `test_bridge_wire_contract_fixtures.py` never invokes `vip_fvs.bridge`.
- **Minimum Remedy:** Add a minimal macOS/Python local verification script (and CI job where supported) that fails on skipped MCP/Bridge tests.
- **Effort / Approval:** Small / Engineering approval.

### F-07: Branch/Worktree Sprawl & Manual Projection Overhead (P1)
- **Domain:** `delivery` / `process`
- **Observed Facts vs Inference:** 518 worktrees, 425 local branches, 242 remote branches; only 3/43 `VIP-FIN-26` branches pushed to `origin`. Manual 155-path projection in `F23` required 4 review rounds yet missed `mcp_server.py` and 4 D22 fixtures.
- **Minimum Remedy:** Merge `E11` into one pushed convergence branch, stop manual path projection, and archive/prune stale worktrees only after Owner authorization.
- **Effort / Approval:** Small / Owner + Integrator.

---

## 2. Incident Boundaries & Transferability

- **B12 Two Consumed Operations:** Exact outputs are `NOT_OBSERVED` in Git (`codex/vip-fin-26-b12-mechanism` == `dea597702`). Semantically, `exit 1` (any pre-load Python gate) is **not** a `SIGSEGV` (`-11`/`139`) recurrence. Uncommitted `RUL273` diagnostic failure is consistent with 0s teardown reserve + synchronous `os.fsync`/`rglob` stalls.
- **Historic Positive EG2 (`0061c8c6`):** `P1.3` (`b452acbc`), `Stage C` (`be7bcc28`), `R213` (`4c15282a`), and `R223 Attempt 007` (`6fcc75ec`) prove historical synthetic MPS feasibility, but are **NOT transferable** to `50589cf5` (different commits, `p13-v1` vs `direct-modality-v2`, retired `SYNTHETIC_ONLY` authority, `NOT_OBSERVED` host env).
- **F12 / D23 / D24:** `F12` is held; `D23` and `D24` are `CONTRADICTED` at `50589cf5` by Desktop Defects A–E regardless of `F12`.
