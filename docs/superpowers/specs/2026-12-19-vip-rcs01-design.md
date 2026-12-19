# VIP-RCS-01 — Proposed Architecture Specification (RC02 Reliability, Correctness, Scale Readiness & Unified Native UI)

**Status:** **`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`**  
**Campaign:** `VIP-RCS-01` — Phase 0 Planning & Architecture (Documentation-Only)  
**Operational Baseline Verified:** `d63a8e726186c6ef757916504238bc42a481596e` (Tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`, branch `codex/vip-operational-delivery-20261219`, PR #389)  
**Engineering Reference:** `ff7dd46a3f9b3ac080c76228833c0788ce188d94` (PR #388)  
**Independent Audit Reference:** `95597b96de23927f086d6d410ba7ad4bb33a44d8` (PR #390)  
**Canonical Main Anchor:** `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` (unmodified ancestor; does not contain delivered product)  
**Governing Authorities:** `PRODUCT.md`, `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`, `docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md` (`R164`), `docs/superpowers/specs/2026-12-17-vip-discovery-finish-design.md`, and Additive Principal Architect Clarification (`VIP-RCS-01`, 2026-12-19T20:55:06Z).  
**Companion Phase 0 Records:** `AUDIT_TRACEABILITY_AND_TEST_MATRIX.md` (M1), `SIX_CYCLE_REFINEMENT_AND_ARCHITECTURE.md` (M2), `PORTFOLIO_PRIORITIZATION_AND_QUALIFICATION.md` (M2), `NATIVE_UI_PRESERVATION_AND_INTEGRATION.md` (M3), `2026-12-19-vip-rcs01-implementation-draft.md` (M4), `ORCHESTRATION_AND_EXECUTION_PACKETS.md` (M4).

> **Authorization Boundary:** This specification is a **Phase 0 design proposal** pending Principal Architect approval. It authorizes **zero** production code changes, runtime activations, real-media indexing, model inference, dependency installations, or Gate promotions. Local user paths and private identifiers are redacted (`<USER_HOME>`, `<VIP_WORKSPACE>`, `<MEDIA_ROOT>`).

---

## 1. Reconciled Baseline, M1 Verification Deltas & Evidence Tiers

Before freezing RC02 contracts, `M4` reconciled all Wave 1 findings (`M1`, `M2`, `M3`) against `d63a8e726186c6ef757916504238bc42a481596e`:

1. **Git Ancestry & Governance Honesty:**
   - Linear ancestry verified: `4dda87bdc` (`main`) ≺ `ff7dd46a3` (PR #388) ≺ `d63a8e726` (PR #389) ≺ `95597b96d` (PR #390).
   - `VIP-RUL-436` / `PERSONAL_LOCAL_OPERATIONAL_ACCEPTED` is cited by `ORIGINAL_REQUEST.md` and PR #390, whereas committed `docs/agent-runs/2026-12-19-operational-delivery/STATUS.md` on `d63a8e726` records only through `RUL-434` and `RUL-435` (`"Installed activation and acceptance still pending"`). Both facts are recorded without overwriting history.
2. **M1 Delta 1 — `VIP-AUD-C004` Client-Side vs. Worker-Side Query Bound:**
   - PR #390 claimed a `1025–4096B` UTF-8 query reaches and crashes `production_worker`.
   - **M1 Reconciled Mechanism (`PARTIALLY_VERIFIED_WITH_QUALIFICATION`):** `personal_library_publication.search()` (`:243`) admits `<= 4096B`, while `PersonalModelExecutionClient.embed_texts()` → `_exchange()` (`personal_model_client.py:75`) constructs `Request(...)` (`personal_model_ipc.py:26,207`, `MAX_TEXT_BYTES = 1024`) **client-side before IPC send**, raising an unmapped `ValueError("text is invalid")` outside `_exchange`'s `try` block (`bridge.py` → `BRIDGE_INTERNAL_ERROR`; `mcp_server.py` → `DISCOVERY_FAILED`). Simultaneously, `personal_production.infer()` (`:289`) enforces `<= 1024B` (reproduced in Probe 1 with 1200B Turkish `"ğ" * 600`) and `production_worker()` (`:337-339`) exits on any `Exception`.
   - **Contract Impact (`RCS-01`):** Fix **all three layers**: (a) align `personal_library_publication.search()` + `mcp_server._valid_arguments()` to `MAX_TEXT_BYTES = 1024` returning `LIBRARY_QUERY_TOO_LONG` / `LIBRARY_QUERY_INVALID`; (b) map `ValueError` in `PersonalModelExecutionClient._exchange()` to `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")`; (c) catch deterministic input `ValueError` in `production_worker()` returning `{"kind": "error", "code": code}` without crashing the resident worker.
3. **M1 Delta 2 — `VIP-AUD-D004` Dual Error-Swallowing Root Cause:**
   - **M1 + Probe 2 Discovery:** `BridgeServer.handle_line()` (`src/vip_fvs/bridge.py:297-305`) overwrites unallowlisted `ValueError` codes from `DeliveryService.desktop` (e.g., `LIBRARY_OFFLINE`) with `"BRIDGE_REQUEST_INVALID"` and omits `"result"` **before** Swift's `ManagedLibraryEnvelope` fails `JSONDecoder.decode` (`DecodingError.keyNotFound`) and `DiscoveryModel.manageLibrary` throws `BridgeError.invalidPayload`.
   - **Contract Impact (`RCS-10`):** `RCS-10` (`UI-P1`) **explicitly owns `src/vip_fvs/bridge.py`** alongside `personal_delivery.py`, `personal_library_publication.py`, `personal_library_management.py`, and Swift UI files.
4. **M1 Delta 3 — `VIP-AUD-A008`/`D010` Exact 3 Lockfile Package Deltas:**
   - `M1` verified the exact three packages differing between `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` and `requirements/vip04-mcp.lock`: `httpcore2` (`2.18.1` vs `2.17.0`), `httpx2` (`2.18.1` vs `2.17.0`), and `idna` (`3.21` vs `3.20`).
   - **Contract Impact (`RCS-06`):** Do **not** merge `vip04-mcp.lock` transitive pins over the qualified EG2 runtime lock (`NO_IMPLEMENTATION_REQUIRED` for `A008`); resolve `ffmpeg`/`ffprobe` from pinned `config/runtime.json` tool paths before `PATH` fallback (`D010`).
5. **M1 Delta 4 — Reproducible Test & Toolchain Preconditions:**
   - Python tests require `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.:experiments:scripts:tests/vip_fvs/integration:tests/vip_fvs/unit` + `--import-mode=importlib --ignore=tests/gate2/unit/test_verify.py` (`5,693` collected cleanly).
   - macOS `AF_UNIX` `sun_path` caps socket paths at `104` bytes (use short `TMPDIR=/tmp/vr` for socket tests), whereas `ordinary_v2_build_authority.py:176-177` rejects `/private/tmp`'s `0o1777` `st_mode & 0o022` (run reopen-authority tests under non-`0o1777` `0o700` temp roots or macOS `/var/folders/...`).
   - `tests/scripts/test_vip_runtime_build_release.py` requires `GIT_CONFIG_GLOBAL=/dev/null` when host SSH signing is enabled.
   - Always invoke `/usr/bin/swift` (`xcrun swift`, `Apple Swift 6.4.4`) with `--scratch-path /tmp/...` (never `<USER_HOME>/.swiftly/bin/swift` `6.3.3`).
6. **Evidence Tier Discipline:** Code inspection (`Tier A`), bounded `/tmp` generated diagnostics (`Tier B`: Probes 1–5 + `181+5` / `26/26` / `5/5` / `6/6` tests), historical operational reports (`Tier C`), and unobserved operational runtime / 400h scale / EN-TR retrieval quality (`Tier D/E/F`: `NOT_OBSERVED`) remain strictly separated.

---

## 2. Binding Architectural Invariants (Retained Unchanged)

1. **Source Media Immutability & Identity Separation:** Source bytes are read-only; `library_id`, `occurrence_id`, `content_id`, and `source_revision_id` stay distinct (`CP05-F02`). Duplicate content shares embeddings without deleting or collapsing occurrences.
2. **Source-Native Integer PTS & Rational Timebase:** All temporal claims retain exact `stream_index`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`. Human-readable `MM:SS.mmm` intervals in UI are strictly display projections and never govern seek coordinates.
3. **Exclusive Single Model Owner & Worker-Held MPS Lock:** Desktop and MCP share one `PersonalModelController` (`owner.sock`) -> `WorkerGuardian` -> single MPS `production_worker` holding `fcntl.flock(LOCK_EX | LOCK_NB)` on `actual-pilot-mps.lock` for its full lifetime (`OP03-R01` RSS-gated construction preserved). Zero second model owner or dev-path fallback.
4. **Fail-Closed Recovery & Non-Destructive Interrupted State:** `INTERRUPTED_UNCERTAIN` blocks new indexing/relinking/publishing until explicit lock-free operator reconciliation; the last sealed `current` generation remains intact and searchable. Never signal guessed PIDs.
5. **Authenticated Sealed Generation & Desktop/MCP Parity:** Both `personal-desktop` and `personal-mcp` query the same `DeliveryService` + sealed `current` pointer.
6. **Offline Containment:** `personal-desktop` and `personal-mcp` run under `OFFLINE_PROFILE` (`/usr/bin/sandbox-exec`), `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`, and no cumulative entitlements (`VIP-RUL-386`).
7. **Parked Gate 3:** Automated cutting, montage, Reels, timelines, NLE, render, export, and output QC remain parked and excluded from RC02.

---

## 3. Target System Architecture (RC02 Unified Backend & Native Desktop)

```text
┌───────────────────────────────────────────────────────────────────────────────┐
│ VIPDesktop.app ("VIP Discovery", WindowGroup min 900x620, macOS SwiftUI)      │
│  ├─ DiscoveryView (5 tabs: Library | Discover | Collections | Index | Settings)│
│  ├─ DiscoveryModel + PlaybackPresentationOwner + MediaImageCache (64 MiB LRU) │
│  └─ ProcessBridgeChildController (NDJSON stdin/stdout + 8 KiB stderr ring)    │
└───────────────────────────────┬───────────────────────────────────────────────┘
                                │ vip-runtime.sh personal-desktop (-I/-E -s)
                                ▼  └─ sandbox-exec (OFFLINE_PROFILE)
┌───────────────────────────────────────────────────────────────────────────────┐
│ vip_fvs.personal_delivery (DeliveryService + Unified BridgeServer)            │
│  ├─ Registry (registry.sqlite3) & JobStore (jobs.sqlite3)                     │
│  ├─ Sealed Index Store (index/<lib_id>/current + fstat-verified read cache)   │
│  ├─ CollectionStore (personal/collections.sqlite3 + DeliveryWindowVerifier)   │
│  ├─ PreviewCache (personal/preview-cache/<lib_id>/, <=40 KiB, MediaPresSvc)   │
│  └─ Descriptor-Pinned Media Boundary (O_NOFOLLOW + /dev/fd or private stage)  │
└──────────────┬───────────────────────────────────────────▲────────────────────┘
               │ PersonalModelExecutionClient (1024B guard)│ (same registry/index)
               ▼                                           │
┌──────────────────────────────────────────┐   ┌───────────┴────────────────────┐
│ owner.sock (AF_UNIX, 0600, atomic bind)  │◄──┤ vip-runtime.sh personal-mcp    │
│  PersonalModelController                 │   │  mcp_server.py (read-only MCP) │
│   ├─ Fast-path HEALTH (bypasses FIFO)    │   └────────────────────────────────┘
│   ├─ FairRequestScheduler (cancel/abort) │
│   └─ WorkerGuardian (seq-framed pipe)    │
│       └─ production_worker (flock MPS)   │
└──────────────────────────────────────────┘
```

### Key Architectural Changes in RC02 (Over `d63a8e726`)
1. **Unified Native Product Shell (`RCS-10` + `RCS-09`):** `VIPDesktopApp.swift` removes the `PersonalLibraryManagementView`-only branch (`5220-5228`) and routes `discoveryWorkspace != nil` into unified `DiscoveryView` with explicit `WindowGroup("VIP Discovery")`. `DeliveryService` binds `CollectionStore`, `MediaPresentationService` (`<=40 KiB` separate `preview-cache`), `library_catalog`, and enriched `library_search` metadata onto the single `BridgeServer`—eliminating `VIPDiscoveryQualification` naming and restoring visual cards, ordered frame previews, scores, filenames, collections, and non-destructive structured error recovery.
2. **Resilient Shared Model Owner (`RCS-03`, `RCS-04`, `RCS-05`, `RCS-11`):** Guardian–Controller IPC eliminates `worker_exited` desynchronization; atomic temp-bind + `os.replace` + connect readiness eliminates startup races; `ensure_owner()` probes `connect()` + `actual-pilot-mps.lock` under `startup.lock` to clean dead sockets while failing closed on live orphans; `Operation.HEALTH` bypasses the inference FIFO; active cancel/init-timeout propagate cleanly; `library_reconcile` unlocks `INTERRUPTED_UNCERTAIN` safely once `actual-pilot-mps.lock` is proven free.
3. **Closed TOCTOU & Hardened Runtime Lifecycle (`RCS-02`, `RCS-06`, `RCS-08`):** `vip-runtime.sh` sanitizes Python env vars; `verify_release_startup` checks `bridge` and `mcp_server` under `-I`; `activate_release`/`rollback_release` gate on owner/MPS lock absence and atomically sync `delivery_pins` + `config/runtime.json` backup; `ffprobe`/`ffmpeg` read via pinned `O_NOFOLLOW` descriptor (`/dev/fd/{fd}` + `fstat` stability, or verified private stage copy fallback).
4. **Linear `O(S)` Hashing & Mac-Friendly Coverage (`RCS-01`, `RCS-07`, `RCS-15`):** `1024B` UTF-8 query bound + non-fatal worker input error handling; indexing drops from `O(W × S)` to `O(S)` with `O(1)` per-window `fstat`; generation artifacts verify `1×` per generation open/change; `resolve_playback()` verifies only the target file via `dirfd`; `.DS_Store` / OS sidecars separate cleanly from media coverage exclusions.

---

## 4. Shared Contracts to Freeze Before Implementation

Implementation Waves A–F MUST treat the following five contracts as **frozen shared interfaces** (`Contract Freeze` gate before Wave A code dispatch):

### Contract C1 — Model-Owner IPC v2.1 (`personal_model_ipc.py`, `personal_model_guardian.py`, `personal_model_controller.py`, `personal_model_client.py`)
1. **Guardian ↔ `_guardian_main` Pipe Framing (`RCS-03`):**
   - Every command sent on `WorkerGuardian._connection` includes `"seq": int` (monotonically increasing per Guardian instance), and every synchronous command reply (`ready`, `result`, `stopped`, `error`) echoes `"seq": int`.
   - Unsolicited `"kind": "worker_exited"` events carry `"seq": None` (or are non-seq notifications) and are drained/processed immediately inside `_receive(expected_seq=...)` or before sending the next command, never misattributed to a subsequent `request()` or `restart()`.
   - `FairRequestScheduler._run()` treats `WORKER_EXITED` / `FAILED_WORKER_UNAVAILABLE` cleanly: it fails the interrupted in-flight request (never replaying it) and invokes at most one bounded `guardian.restart()` before admitting the next queued request.
2. **Atomic Socket Binding & `HEALTH` Fast Path (`RCS-03`, `RCS-04`):**
   - `PersonalModelController` preserves pre-bind `self.path.exists() or self.path.is_symlink()` second-owner refusal, binds a short sibling temporary socket path `.o{uuid.uuid4().hex[:4]}` (`6` chars, `4` bytes shorter than `owner.sock`, verifying `len(str(tmp_sock).encode("utf-8")) <= 103` to honor macOS's `104`-byte `AF_UNIX` `sun_path` cap), sets `chmod(0o600)`, calls `listen(16)`, and atomically `os.replace(tmp_sock, self.path)`.
   - `Operation.HEALTH` is answered directly in `PersonalModelController._client()` / scheduler fast-path without entering `_order` FIFO, returning `READY` only when `not self._closed.is_set() and guardian.guardian_alive and guardian.lifecycle == "READY"`, else `REFUSED`/`ERROR` (`OWNER_UNAVAILABLE` / `WORKER_UNAVAILABLE`).
3. **Lock-Verified Stale Socket Cleanup (`RCS-04`):**
   - Inside `ensure_owner()` under `WriterLock.blocking_exclusive(state / "startup.lock")`: if `owner.sock` is a symlink → fail closed (`OWNER_SOCKET_INVALID`); if `owner.sock` exists, perform non-blocking `connect()` test. Only when `connect()` raises `ConnectionRefusedError` (`ECONNREFUSED`), probe `actual-pilot-mps.lock` non-blockingly (`LOCK_EX | LOCK_NB`). If lock acquisition fails (`BlockingIOError`), fail closed immediately with `RuntimeError("OWNER_ORPHAN_LOCK_BUSY")` (do NOT unlink or spawn); if lock is free, release test lock, `unlink(owner.sock)`, and `spawn()` + connect-poll `HEALTH`.
4. **Cancellation & UTF-8 Text Bound (`RCS-01`, `RCS-05`):**
   - `MAX_TEXT_BYTES = 1024` enforced uniformly across `personal_library_publication.search()`, `mcp_server._valid_arguments()`, `personal_model_ipc.Request`, and `personal_production.infer()`. `PersonalModelExecutionClient._exchange()` maps `Request` validation `ValueError` to `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")`. `production_worker()` catches input `ValueError` from `infer()` and sends `{"kind": "error", "seq": seq, "code": code}` while remaining alive (`READY`).
   - `WorkerGuardian.__init__` calls `self._emergency_stop_token.request_stop()` prior to `_reap_startup_failure()`. Active `EMBED_VIDEOS` cancel/disconnect sets `pending.canceled = True`, signals `JobStore` (`CANCELLING`), and triggers an **out-of-band lock-free cancel `multiprocessing.Event` / abort pipe** (distinct from `stop_event` so Guardian itself stays alive) polled inside `_guardian_main`'s 50ms `while time.monotonic() < deadline:` loop (`personal_model_guardian.py:405-425`)—never acquiring `WorkerGuardian._operation_lock` from `cancel()`/`disconnect()`. After bounded grace (default `2.0s`), `_guardian_main` stops/reaps the worker, replies cleanly to the waiting `guardian.request()`, releases `_operation_lock`, and lets `_run()` perform single-flight `guardian.restart()`, preserving result suppression.

### Contract C2 — Job Lifecycle & `INTERRUPTED_UNCERTAIN` Reconciliation (`personal_library_jobs.py`, `personal_library_management.py`, `personal_delivery.py`)
1. **Execution ID Retention (`RCS-11`):** `JobStore.transition(..., "INTERRUPTED_UNCERTAIN")` preserves the prior `execution_id` (and records `error_code = "LIVE_OWNERSHIP_UNCONFIRMED"`) instead of clearing `execution_id = None`.
2. **Explicit Reconciliation Transition:** Add `INTERRUPTED_UNCERTAIN -> {"FAILED"}` via a dedicated `JobStore.reconcile_interrupted(job_id, owner=..., lock_free_confirmed=bool)` path (never via automatic `begin_preparation`). `lock_free_confirmed=True` requires probing `actual-pilot-mps.lock` (`LOCK_EX | LOCK_NB`) and verifying `reconcile_interrupted_job()` sees no live execution owner; upon confirmation, transitions to `FAILED` with `error_code = "RECONCILED_AFTER_INTERRUPTION"`, retaining all `job_checkpoints` so `library_retry` resumes cleanly from verified units.
3. **Wire Operation:** Expose `library_reconcile` (`required/allowed: {"library_id", "job_id"}`) in `LibraryManagement` (desktop-only, never MCP) and `BridgeOperation.library_reconcile` in Swift `BridgeContracts.swift`.

### Contract C3 — Unified Bridge & Native Discovery DTOs (`bridge.py`, `BridgeContracts.swift`, `personal_library_publication.py`, `personal_delivery.py`)
1. **Error Envelope & Allowlist (`RCS-10` / `VIP-AUD-D004`):**
   - `BridgeServer.handle_line()` preserves `[A-Z0-9_]{1,64}` domain codes raised by `DeliveryService` (`LIBRARY_OFFLINE`, `LIBRARY_SCOPE_DENIED`, `LIBRARY_QUERY_INVALID`, `LIBRARY_QUERY_TOO_LONG`, `LIBRARY_JOB_PENDING`, `LIBRARY_INDEX_UNAVAILABLE`, `LIBRARY_RETRY_DENIED`, `LIBRARY_RECONCILE_DENIED`, `OWNER_ORPHAN_LOCK_BUSY`, `OWNER_UNAVAILABLE`, `STALE_PLAYBACK_GENERATION`, `STALE_PLAYBACK_SOURCE`, `PLAYBACK_NOT_FOUND`, `PLAYBACK_TIMING_MISMATCH`, `INVALID_PLAYBACK_ARGUMENTS`, `DECODE_TIMEOUT`).
   - Swift `ManagedLibraryEnvelope` uses `let result: ManagedLibraryReply?` and `let error_code: String?`; `DiscoveryModel.manageLibrary` throws `BridgeError.operationFailure(code)` on any non-OK envelope.
2. **Enriched `library_search` Hit Payload (`RCS-10`):**
   - Each hit object retains existing fields (`occurrence_id`, `source_revision_id`, `window_fingerprint`, `score`, `stream_index`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`) **plus** additive fields: `relative_path` (library-relative only, never host absolute path), `source_sha256`, `generation_id`, `revision_id`, `row_id`, `expected_ordinal`, `evidence_class` (`"MATCHED"`), `binding_eligible` (`bool`).
3. **Unified Personal-Delivery `BridgeServer` Seam (`RCS-10`, Keeping Legacy `DesktopWorkspace` / `MediaPresentationService` Paths Intact):**
   - When `library_management` (`DeliveryService`) is active on `BridgeServer`, `BridgeServer` **MUST NOT** instantiate `DesktopWorkspace(object(), ...)` (which crashes dereferencing `context.manifest`) and **MUST NOT** pass a non-`MediaPresentationService` adapter to `set_media_presentation_service()` (which enforces `type(service) is MediaPresentationService` + `SYNTHETIC_FIXTURE`).
   - Instead, `BridgeServer.__init__` accepts explicit optional personal-delivery provider seams (`personal_workspace` / `personal_preview_service` or `DeliveryService` hooks defined in `bridge.py` under `P-C2`):
     - **Collections (`CollectionStore`):** `BridgeServer` routes `collection_list`, `collection_detail`, `collection_create`, `collection_rename`, `collection_add_window`, `collection_list_references`, `collection_remove_window`, `collection_remove_selection`, and `collection_seek_request` through `personal_workspace` backed by `state / "collections.sqlite3"` and `DeliveryWindowReferenceVerifier` (enforcing `library_id`, `occurrence_id`, `source_revision_id`, `window_fingerprint`, and online root verification on `collection_seek_request`), while leaving legacy `DesktopWorkspace` synthetic test paths untouched when `library_management is None`.
     - **Catalog (`library_catalog` & `media_catalog`):** `BridgeContracts.swift` defines both `library_catalog` and `library_reconcile` (`P-B4`), and `BridgeServer` routes both `library_catalog` and `media_catalog` (with `CURRENT_MANIFEST` / active `library_id` scope) to `DeliveryService.library_catalog()` so `LibraryWorkspaceView` works cleanly without `context.manifest`.
     - **Visual Previews (`PersonalPreviewAdapter`):** Separate preview store at `state / "preview-cache"` (`<= 40 KiB` encoded frames, `<= 1M` decoded pixels) is routed cleanly via `personal_preview_service` for `media_status`, `media_manifest`, and `media_image` without `SYNTHETIC_FIXTURE` authority; missing previews return `UNAVAILABLE` without blocking search or playback.
     - **Hit Acceptance & `library_search` Staging:** `BridgeServer.operations` exposes `media_accept_snapshot` (and `media_*` / `collection_*`) when `personal_workspace` / `personal_preview_service` is attached, and `BridgeServer.handle_line()` stages `library_search` responses into `self._accepted_media_hits` (matching `search_personal_local_library` / `search_actual_pilot_video`) so `collection_add_window` and `WINDOW`-scoped `media_manifest`/`media_image` succeed cleanly on `library_search` hits.

### Contract C4 — Source Boundary, Hashing Cadence & Runtime Release Custody (`personal_delivery.py`, `personal_production.py`, `personal_library_inventory.py`, `personal_library_publication.py`, `runtime_release.py`, `vip-runtime.sh`)
1. **Descriptor-Pinned Media Read (`RCS-08`):** Open target source via `root_fd` + `O_DIRECTORY | O_NOFOLLOW` traversal → leaf `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, check `S_ISREG` and pre/post `os.fstat(fd)` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)`. Pass `pass_fds=(fd,)` with `/dev/fd/{fd}` to `ffprobe`/`ffmpeg` (resetting offset via `os.lseek(fd, 0, os.SEEK_SET)`), or if Darwin `/dev/fd` container probing fails any format in bounded test, stream-copy from the pinned `fd` with simultaneous SHA-256 verification into `0o700` private `stage` (`decode_windows`) / header-bounded check (`resolve_playback`).
2. **`O(S)` Hashing, Cached Sealed Open & `.DS_Store` Separation (`RCS-07`, `RCS-15`):**
   - Indexing hashes each source file once at inventory/prepare and once before seal (`finish_video_index_job`), using `O(1)` `dirfd` + `fstat` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` inside `execute_video_index_job` per-window loops.
   - `personal_library_publication` caches validated `(manifest, identity, job_id)` + read-only `vectors` view keyed on `(library_id, current_digest)` with `fstat` validation across all 5 sealed artifacts (falling back to full SHA-256 verify on any miss/stat change).
   - `resolve_playback()` verifies only the single target `InventoryEntry` via `verify_source_revision()`.
   - Benign OS metadata (`.DS_Store`, `._*`, `.AppleDouble`, `.Spotlight-V100`, `.Trashes`, `Thumbs.db`) emits `ignored_metadata` notices rather than `excluded_occurrences`, keeping 100%-indexed media libraries `coverage_state="COMPLETE"`.
3. **Launcher & Release Parity (`RCS-02`, `RCS-06`):**
   - `vip-runtime.sh` unsets `PYTHONPATH`, `PYTHONHOME`, `PYTHONUSERBASE`, `PYTHONSTARTUP`, `PYTHONEXECUTABLE`, `PYTHONINSPECT`, `VIRTUAL_ENV`, `CONDA_PREFIX` and invokes Python with `-E -s -B` (or `-I -B` with verified explicit `vip_runtime` import path); `verify_release_startup` uses `-I` (passing roots via `sys.argv`) and asserts `vip_fvs.bridge` and `vip_fvs.mcp_server` origins.
   - `activate_release()` and `rollback_release()` acquire `startup.lock` (refusing if `owner.sock` alive or `actual-pilot-mps.lock` busy), run `_validate_python` + `verify_release_startup` on rollback too, atomically backup `config/runtime.json` (`runtime.json.bak`), and update `delivery_pins.manifest` (with `fsync`). `resolve_current()` prefers explicit `config/runtime.json` `ffmpeg_path`/`ffprobe_path` before `PATH` lookup.

### Contract C5 — Native UI Identity, Playback & Lifecycle (`VIPDesktopApp.swift`, `PersonalLibraryManagement.swift`, `Info.plist`, `build_app.sh`)
1. **Product Identity (`RCS-10`, `RCS-14`):** Explicit `WindowGroup("VIP Discovery")`, `Resources/Info.plist` `CFBundleName = "VIP Discovery"`, `build_app.sh` flags `--workspace <path>` (injecting `VIPDiscoveryWorkspace` at assembly time only) and `--codesign-identity <id>` (defaulting to ad-hoc `-` + `codesign --verify --deep --strict`).
2. **Playback & Polling (`RCS-09`, `RCS-10`):** Multi-segment `AVAssetTrackSegment` range resolution (`segments.count >= 1`), `AVPlayerItem.Status.readyToPlay` wait before zero-tolerance seek, monotonic `playbackToken` checked across `await` and `onDisappear`, separated `isPolling` vs `busy` so Cancel remains responsive, `NSApplicationDelegateAdaptor` `bridge.stop()` on quit, and 8 KiB bounded redacted stderr ring buffer in `BridgeTransport.swift`.

---

## 5. Material Architectural Decisions & Scope Summary

- **Six-Cycle Decision Summary:** Detailed six-cycle analyses, rejected alternatives, and reconsideration triggers reside in `SIX_CYCLE_REFINEMENT_AND_ARCHITECTURE.md` (`D1`–`D4`) and `NATIVE_UI_PRESERVATION_AND_INTEGRATION.md` (`UI Cycles 1–6`).
- **Scope Summary (`RCS-01`..`RCS-19` across 9 Categories):**
  - **Minimum Coherent RC02 (`RC02_REQUIRED_*`):** `RCS-01`, `RCS-02`, `RCS-03`, `RCS-04`, `RCS-05`, `RCS-06` (excl. `A008`), `RCS-07`, `RCS-08`, `RCS-09`, `RCS-10` *(binding per Additive Clarification §4)*, `RCS-11` (`B005` reconcile + bounded `B003` pipe guard).
  - **Recommended RC02 Polish (`RC02_RECOMMENDED_PRODUCT_IMPROVEMENT`):** `RCS-15` (`.DS_Store` coverage fix), `RCS-12` (`A003`–`A005`, `A009`–`A014`, `C008` canonical tie-break & `1e-6` norm, `C009` `DECODE_TIMEOUT` surfacing in `P-D1`), `RCS-13` (`B006`, `B008`, `B010`, `B013`, `D011` regression fidelity).
  - **Evidence-Conditional (`RC02_CONDITIONAL_ON_EVIDENCE`):** `RCS-14` (ad-hoc `codesign` in RC02; Developer ID notarization conditional on external distribution), `A007` (`sandbox-exec` expansion), `B011` (MPS driver telemetry), `C009` (MKV/WebM codec compatibility matrix).
  - **Post-RC02 Scale (`POST_RC02_SCALE_QUALIFICATION`):** `RCS-16` (streaming window staging, double-Lanczos elimination & MKV/WebM decode compat in `C009`, and manifest v2 sharding for `>17m` clips & ~400h), `RCS-17` (Staged Levels 0–6 scale qualification without extrapolating small fixtures).
  - **Post-RC02 Quality / Optional / No-Impl:** `RCS-18` (`DEFERRED_RESEARCH` — EN/TR semantic retrieval study with blind human judging), `POST_RC02_OPTIONAL_ENHANCEMENT` (optional post-D5 UI extras + optional `HTE-01`–`06`/`16` CI cleanup), `NO_IMPLEMENTATION_REQUIRED` (`RCS-19` archived `HTE-01`–`16` + `test_verify.py`, `A008` lock split, `B003` `launchd` supervision).
