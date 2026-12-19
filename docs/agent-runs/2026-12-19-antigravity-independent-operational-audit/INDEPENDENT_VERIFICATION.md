# Independent Verification Ledger

**Campaign:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`  
**Role:** `verifier` (Independent Verifier)  
**Audited Candidate:** `d63a8e726186c6ef757916504238bc42a481596e` (tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`)  
**Status:** `COMPLETE`

## Verification Protocol

Every substantive P0 and P1 finding (and high-impact P2 finding) from Workstreams A (`sec-audit`), B (`conc-audit`), C (`ret-audit`), and D (`prod-audit`) is adversarially challenged against:
1. Exact implementation at `d63a8e726186c6ef757916504238bc42a481596e` (file & lines).
2. Relevant callers, callees, and shared contracts.
3. Existing safeguards that prevent, bound, or mitigate the claim.
4. Relevant positive and negative tests.
5. Reachability under supported execution paths.
6. Whether already corrected in `d63a8e726186c6ef757916504238bc42a481596e`.
7. Current defect vs. historical defect distinction.
8. Unsupported conclusions or severity inflation.
9. Permitted disposition: `VERIFIED_DEFECT`, `REPRODUCED_DEFECT`, `VERIFIED_LIMITATION`, `PLAUSIBLE_UNVERIFIED_RISK`, `ALREADY_MITIGATED`, `FALSE_POSITIVE`, `HISTORICAL_ONLY`, `NOT_OBSERVED`, `BLOCKED`.
10. Targeted offline generated-fixture unit test execution when safe (`TMPDIR=/tmp/vip_aud`; zero real media, zero model inference, zero network).

All `/Users/...` paths are redacted as `<USER_HOME>`. Code inspection and test runs are kept distinct from canonical empirical evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` marks absent evidence).

## Summary Disposition Counts

| Disposition | Count |
|---|---|
| `VERIFIED_DEFECT` | 14 |
| `REPRODUCED_DEFECT` | 0 |
| `VERIFIED_LIMITATION` | 4 |
| `PLAUSIBLE_UNVERIFIED_RISK` | 0 |
| `ALREADY_MITIGATED` | 0 |
| `FALSE_POSITIVE` | 0 |
| `HISTORICAL_ONLY` | 0 |
| `NOT_OBSERVED` | 0 |
| `BLOCKED` | 0 |
| **Total Adjudicated** | **18** |

## Adjudicated Findings

### Batch 1 — Workstream B (`conc-audit`) P1 Findings

#### `VIP-AUD-B001` — Stale `owner.sock` permanently blocks `ensure_owner()` respawn (CP04-R06)
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_delivery.py:215-220`: `ensure_owner()` checks `if not os.path.lexists(state / "owner.sock"): spawn()` and then calls `healthy()`. It never detects or removes a dead/stale socket left by an abnormal owner exit (e.g., SIGKILL).
  - `src/vip_fvs/personal_model_controller.py:236`: `PersonalModelController.__init__` raises `FileExistsError("SOCKET_PATH_ALREADY_EXISTS")` if `self.path.exists() or self.path.is_symlink()`.
- **Safeguards & Reachability:** `startup.lock` prevents concurrent spawn races during normal startup, and `_remove_endpoint()` runs on clean `close()`. Neither helps after SIGKILL or crash. Reachable on any abnormal owner termination.
- **Empirical Evidence Class:** `NOT_OBSERVED` (code inspection only; no live SIGKILL test executed).

#### `VIP-AUD-B003` — No parent-death detection inside `production_worker` during active native call (CP04-R06)
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_LIMITATION`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_model_guardian.py:69-116`: `_worker_entry` acquires `lock_fd` (`LOCK_EX | LOCK_NB`), completes handshake, invokes `worker_target(connection, *worker_args)`, and releases/closes `lock_fd` in `finally`.
  - `src/vip_fvs/personal_production.py:323-341`: `production_worker` has no parent-death watchdog or internal deadline around `open_encoder(config)`, `infer(model, request)`, or `torch.mps.synchronize()`.
- **Nuance / Safeguards:** If Guardian dies while the worker is **idle** in `connection.recv()`, pipe EOF causes `EOFError`, exiting the loop and releasing `lock_fd` cleanly. If Guardian is SIGKILL'd during an **active** native call (`open_encoder`/`infer`/`torch.mps.synchronize`), the orphan holds `actual-pilot-mps.lock` until the call returns (or indefinitely if hung). Because MPS/native calls cannot be safely interrupted from Python within the same thread, this is a confirmed CP04-R06 operational limitation rather than a bypassed safety check.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-B004` — Active request cancellation/disconnect does not abort Guardian/worker inference
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_model_controller.py:95-119`: `cancel()` marks `pending.canceled = True` and replies `REFUSED/CANCELED` promptly; if `pending.dispatched` is True, no abort message is sent to Guardian/worker.
  - `src/vip_fvs/personal_model_controller.py:121-140`: `disconnect()` likewise only marks `self._active.canceled = True`.
  - `src/vip_fvs/personal_model_controller.py:208-213,221-222`: The single `_run` dispatcher thread stays blocked in `self._guardian.request(..., timeout=timeout)` (up to `timeout=120.0` for `embed_videos` in `src/vip_fvs/personal_library_indexing.py:229`). Result delivery is properly suppressed (`deliver = not pending.canceled`), preserving safety while blocking lane availability.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-B005` — `INTERRUPTED_UNCERTAIN` is terminal with no operational reconciliation workflow (CP05-R01)
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_LIMITATION`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_library_jobs.py:21`: `"INTERRUPTED_UNCERTAIN": frozenset()` (no outgoing transitions).
  - `src/vip_fvs/personal_library_jobs.py:149-154`: `require_resolved()` rejects `('PREPARING','RUNNING','CANCELLING','INTERRUPTED_UNCERTAIN')` with `JOB_EXECUTION_UNRESOLVED`.
  - `src/vip_fvs/personal_library_jobs.py:274-276`: Transitioning to `INTERRUPTED_UNCERTAIN` clears `execution_id = None` and sets `error_code = "LIVE_OWNERSHIP_UNCONFIRMED"`.
  - `reconcile_interrupted_job()` (`personal_library_jobs.py:333-349`) is never imported or called from `src/vip_fvs/personal_delivery.py`.
  - Previous sealed generation remains readable via `completed_generation()` (`src/vip_fvs/personal_library_publication.py:150-159`), which checks the published generation's own `job_id`, not subsequent uncertain jobs.
- **Assessment:** Fail-closed data safety holds; operational recovery for a library stuck in `INTERRUPTED_UNCERTAIN` is absent.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-B007` — `Operation.HEALTH` serialized behind active `EMBED_VIDEOS` exceeds `timeout=5`
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_model_controller.py:201-214`: `Operation.HEALTH` is processed on the same single `_run` dispatcher thread as `EMBED_VIDEOS`/`EMBED_TEXTS`.
  - `src/vip_fvs/personal_delivery.py:284`: `run_surface()` calls `ensure_owner(state, launch, lambda: client._exchange(Operation.HEALTH, (), timeout=5))`.
- **Reachability:** Launching `personal-mcp` or restarting Desktop while an indexing job is inside an `EMBED_VIDEOS` call taking >5s times out and fails startup.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-B009` — Unsolicited `worker_exited` causes IPC framing desync between `request()` and `restart()`
- **Workstream:** B (`conc-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_model_guardian.py:331-342`: When the worker exits while idle, Guardian reaps it, clears `worker_process`/`worker_connection`, and sends unsolicited `{"kind": "worker_exited", "exitcode": exitcode}` on `controller_connection`.
  - `src/vip_fvs/personal_model_guardian.py:611-614,632-634`: `WorkerGuardian.request()` sends `{"kind": "request", ...}` and calls `self._receive(...)` once, popping the stale `worker_exited` and raising `WORKER_EXITED`.
  - `src/vip_fvs/personal_model_guardian.py:398-401`: Guardian handles the queued `{"kind": "request", ...}` by sending `{"kind": "error", "code": worker_failure_code or "WORKER_UNAVAILABLE"}` into the pipe, which stays unread.
  - `src/vip_fvs/personal_model_guardian.py:645-656`: Next `WorkerGuardian.restart()` sends `{"kind": "restart"}` and reads that stale `{"kind": "error", "code": "WORKER_UNAVAILABLE"}`, raising `GuardianError("WORKER_UNAVAILABLE")` while Guardian executes `start_worker()` (lines 380-382) and writes `{"kind": "ready"}` back into the pipe.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

### Batch 2 — Workstream A (`sec-audit`) & Workstream C (`ret-audit`) P1 Findings

#### `VIP-AUD-A001` — Pathname TOCTOU between `verify_source_revision()` and raw `str(path)` `ffprobe`/`ffmpeg` calls
- **Workstream:** A (`sec-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_delivery.py:165-185`: `resolve_playback()` calls `scan_inventory(root)`, passes raw `str(path)` to `ffprobe` (line 177), then calls `verify_source_revision(root, entry)` (line 183).
  - `src/vip_fvs/personal_production.py:155-223`: `decode_windows()` calls `verify_source_revision(root, entry)` (line 155), passes raw `str(path)` to `ffprobe` (line 165) and `ffmpeg` (line 179), then calls `verify_source_revision(root, entry)` (line 223).
- **Safeguards & Reachability:** `-protocol_whitelist file -format_whitelist mov,matroska,webm,avi,mpeg,mpegts` and the post-check catch persistent swaps, but a concurrent local writer can race the window between verification and `open()` inside `ffprobe`/`ffmpeg` (including transient A->B->A swaps).
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-A002` — Launcher does not sanitize Python environment variables or pass `-I`/`-E`/`-s`
- **Workstream:** A (`sec-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `scripts/vip_runtime/launchers/vip-runtime.sh:31-35`: Exports only `PYTHONDONTWRITEBYTECODE=1` and runs `exec "$vip_python" "$vip_launcher_dir/vip_runtime/launch.py" ...` without unsetting `PYTHONPATH`, `PYTHONHOME`, `PYTHONSTARTUP`, or `PYTHONUSERBASE`, and without `-I`/`-E`/`-s`.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C001` — O(W×S) full-file SHA-256 re-hashing during indexing
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_delivery.py:116,121`: `scan_inventory(source)` called twice.
  - `src/vip_fvs/personal_production.py:155,223`: `verify_source_revision` before and after `decode_windows`.
  - `src/vip_fvs/personal_library_indexing.py:180,204,222,249,269,306,312`: `verify_source_revision` called repeatedly per binding/window/batch/commit/finalization (5× per window with `batch_size=1` plus 2× at seal).
  - `src/vip_fvs/personal_library_publication.py:184`: `scan_inventory(root, previous=inventory)` in `publish()`.
  - Confirmed arithmetic for a single 10-min/75-window video (`batch_size=1`): `2 + 2 + 5*75 + 2 + 1 = 382` full-file SHA-256 hashes.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C002` — Hard 512-frame (~17 min) cap per video and 1 GiB global staging dir
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_LIMITATION`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_production.py:111-122,170-172,206`: `remaining = (1 << 30) - sum(...)`, `limit = min(512, remaining // FRAME_LIMIT - 2)`, rejects `> 512` frames (`SAMPLE_LIMIT_EXCEEDED`) or staging overflow (`STAGING_EXHAUSTED`). At 2s sampling, 512 frames is ~1024s (~17 min). All frames are staged under the single temp dir (`personal_delivery.py:113,120`) before encoding begins.
- **Assessment:** Intentional safety cap that materially limits long videos and large-library throughput.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C003` — Redundant full-artifact SHA-256 verification on every search and status poll
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_library_publication.py:93-98,121`: `_generation()` reads and SHA-256 hashes all 5 artifacts, then calls `verify_generation_artifacts()` (`personal_library_generation.py:244-293`), which re-reads and re-hashes all 5 artifacts a 2nd time.
  - `src/vip_fvs/personal_library_publication.py:246,254`: `search()` calls `completed_generation()` (2× all 5 artifacts) then `_matrix()` (reads and hashes `vectors` a 3rd time).
  - `src/vip_fvs/personal_library_management.py:91`: `library_status` calls `completed_generation()` (2× all 5 artifacts per poll).
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C004` — Query UTF-8 limit mismatch (4096 vs 1024 bytes) kills `production_worker`
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_library_publication.py:243`: `search()` permits `len(query.encode()) <= 4096`.
  - `src/vip_fvs/personal_production.py:289`: `infer()` requires `len(t.encode()) <= 1024`, raising `ValueError("INVALID_TEXT")`.
  - `src/vip_fvs/personal_production.py:337-339`: Any exception inside `infer()` sends `PRODUCTION_INFERENCE_FAILED` and returns from `production_worker`, terminating the worker process.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C005` — `resolve_playback()` performs full-library `scan_inventory(root)` on every playback click
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_delivery.py:165-185`: Line 169 calls `scan_inventory(root)` (re-hashing every video in the library), line 174 runs `ffprobe`, line 183 calls `verify_source_revision(root, entry)`.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-C006` — Hidden/unsupported files force `PARTIAL`; any unavailable source blocks entire library publication
- **Workstream:** C (`ret-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_LIMITATION`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `src/vip_fvs/personal_library_inventory.py:157-159,178-179`: Emits `HIDDEN_SKIPPED` (including `.DS_Store`) and `UNSUPPORTED_FORMAT` as `InventoryIssue` items.
  - `src/vip_fvs/personal_library_publication.py:110-118`: Any `InventoryIssue` creates an exclusion and sets `coverage_state="PARTIAL"`.
  - `src/vip_fvs/personal_library_generation.py:161-163`: Any issue in `{"DIRECTORY_UNAVAILABLE", "SOURCE_UNAVAILABLE", "SOURCE_REVISION_CHANGED"}` raises `ValueError("LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")`, blocking publication of the entire library.
- **Assessment:** Intentional strict verification invariant with significant operational friction on ordinary macOS folders.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

### Batch 3 — Workstream D (`prod-audit`) P1 Findings

#### `VIP-AUD-D001` — `play(_:)` lacks lifecycle/generation token check across `await` (downgraded P1 → P2)
- **Workstream:** D (`prod-audit`)
- **Specialist Severity / Final Severity:** P1 / **P2** (see `REJECTED_FINDINGS.md`)
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:134-168`: `play(_:)` does not capture `selection`, `generation`, or a request token before `await model.manageLibrary(...)`, and unconditionally executes `player = next; next.play()` on resume.
  - **Existing Safeguard:** `PersonalLibraryManagement.swift:128` applies `.disabled(busy || model.isWorking)` to the `VStack` containing the library `Picker` and `Find moments` button while `busy` is `true` (set on line 138). This prevents normal UI click-switching of libraries or starting a new search during playback resolution.
  - **Remaining Reachability:** `onDisappear` (line 130) can clear `player = nil` while `manageLibrary(...)` is in-flight; when the `Task` resumes, it assigns `player = next` and starts playback after the view has disappeared.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-D002` — `play(_:)` rejects multi-segment video tracks and seeks before `.readyToPlay`
- **Workstream:** D (`prod-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:153-154`: `guard segments.count == 1 else { throw BridgeError.invalidPayload }` rejects valid multi-segment MOV/MP4 media.
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:158-161`: Creates a brand-new `AVPlayer(playerItem: AVPlayerItem(asset: asset))` and immediately calls `await next.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)` without waiting for item readiness (`status == .readyToPlay`).
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-D003` — `activate_release` / `rollback_release` ignore running owner, `delivery_pins`, and rollback dep checks
- **Workstream:** D (`prod-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `scripts/vip_runtime/runtime_release.py:430-479`: Neither `activate_release()` nor `rollback_release()` checks for an active owner process / MPS lock, neither backs up or updates `config/runtime.json` `delivery_pins`, and `rollback_release()` skips Python/dependency compatibility validation before calling `_replace_current(root, target)`.
  - `scripts/vip_runtime/launch.py:26-33`: `verify_delivery()` fails launch whenever `pins.get("manifest") != manifest_digest(release)`.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

#### `VIP-AUD-D004` — Installed `personal-desktop` renders minimal view and discards bridge `error_code` and `detail`
- **Workstream:** D (`prod-audit`)
- **Specialist Severity / Final Severity:** P1 / P1
- **Disposition:** `VERIFIED_DEFECT`
- **Candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Evidence (Code Inspection):**
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:5220-5228`: When `discoveryWorkspace != nil`, renders only `PersonalLibraryManagementView` instead of the full `DiscoveryView` (omitting saved collections, ordered frame samples, filenames/source SHA/scores, disclaimer, and diagnostics).
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:2665-2683`: `manageLibrary()` discards any bridge `error_code` into `BridgeError.invalidPayload` (line 2681).
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:214-216`: `request()` clears `detail = nil` on any error and shows a generic message.
- **Empirical Evidence Class:** `NOT_OBSERVED`.

## Verification Notes on Runtime Execution

An offline unit-test spot check (`TMPDIR=/tmp/vip_aud python3 -m pytest tests/vip_fvs/unit/test_personal_library_jobs.py -q`) exited because the system Python (`/opt/homebrew/opt/python@3.14/bin/python3.14`) does not have `pytest` installed. Per read-only audit scope, no dependencies were installed and no production/external environments were probed. All 18 adjudications above are established via direct source-code inspection at `d63a8e726186c6ef757916504238bc42a481596e`; empirical runtime evidence class is `NOT_OBSERVED`.
