# VIP-RCS-01 Provisional Implementation Plan (Waves A–G)

**Status:** **`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`**

> **For agentic workers:** REQUIRED SUB-SKILL: Per `AGENTS.md` Rule 5, use `dispatching-parallel-agents` across strictly disjoint wave packets, `test-driven-development` for behavior changes, `systematic-debugging` for failures, `verification-before-completion` before any completion claim, and `executing-plans` for single-session serial packets — **only after explicit Principal Architect approval and per-wave release authorization**. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver VIP Discovery RC02 by closing all P1/required safety, IPC/ownership, hashing-performance, and playback defects (`RCS-01`..`RCS-09`, `RCS-11`, `RCS-15`, `RCS-12`/`13` subset, `RCS-14` ad-hoc signing) and restoring the unified Figma/UI-04 native macOS product shell (`RCS-10`), while cleanly isolating Post-RC02 scale refactoring (`RCS-16`), Levels 0–6 ~400h qualification (`RCS-17`), and bilingual retrieval quality evaluation (`RCS-18`).

**Architecture:** One shared local `DeliveryService` + unified `BridgeServer` (explicit `personal_workspace` / `personal_preview_service` seam backing `CollectionStore`, `PersonalPreviewAdapter` `preview-cache`, `library_catalog`/`media_catalog`, `library_search` hit acceptance, and structured `error_code` allowlist, without constructing `DesktopWorkspace(object(), ...)`) serves both the unified 5-tab `DiscoveryView` SwiftUI app (`"VIP Discovery"`) and headless `personal-mcp` over a single sequence-framed, lock-verified `PersonalModelController` / `WorkerGuardian` / MPS `production_worker`. Every concurrent packet in Waves A–F owns a strictly disjoint file set.

**Tech Stack:** Python `3.13.18` (`arm64`, `pytest 8.3.3`, `numpy`, `pillow`, `sqlite3`, `mcp 2.3.0`), Apple Swift `6.4.4` (`/usr/bin/swift` / `xcrun swift`, SwiftPM `.macOS(.v14)` SwiftUI + `AVFoundation`/`AVKit` + `AppKit`), `/opt/homebrew/bin/{ffmpeg,ffprobe}` `9.0.2`.

**Governing Specification:** `docs/superpowers/specs/2026-12-19-vip-rcs01-design.md` (`Contracts C1–C5`).

---

## 0. Canonical Verification Environment & Disjoint Wave Schedule

### 0.1 Verified Local Invocation Contract (`M1` Reconciled)
- **Python Suite Command:**
  ```sh
  PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=src:.:experiments:scripts:tests/vip_fvs/integration:tests/vip_fvs/unit \
  TMPDIR=/tmp/vr \
  <PROJECT_VENV>/bin/python -m pytest --import-mode=importlib \
  -o cache_dir=/tmp/vip_rcs01_pytest_cache --ignore=tests/gate2/unit/test_verify.py -q <targets>
  ```
  *(Note: `TMPDIR=/tmp/vr` satisfies macOS's `104`-byte `AF_UNIX` `sun_path` limit; for `ordinary_v2_build_authority` tests rejecting `/private/tmp`'s `0o1777` mode, run with default macOS `/var/folders/...` `$TMPDIR` or a private `0o700` ancestor; for `tests/scripts/test_vip_runtime_build_release.py`, pass `GIT_CONFIG_GLOBAL=/dev/null`.)*
- **Swift Suite Command (Explicit `/usr/bin/swift` to avoid `~/.swiftly` `6.3.3` PATH hazard):**
  ```sh
  /usr/bin/swift test --package-path apps/macos/VIPDesktop \
  --scratch-path /tmp/vip_rcs01_swift_scratch --filter <TestClass>
  ```

### 0.2 Waves A–G Disjoint File-Ownership Matrix (Zero Concurrent Overlapping Writers)

| Wave | Packet ID | `RCS` / `UI` Mapping | Depends On | Exclusive File Ownership (Strictly Disjoint Within Wave) |
|---|---|---|---|---|
| **Wave A** *(4 parallel)* | `P-A1` | `RCS-02` | Freeze `C4` | `scripts/vip_runtime/launchers/vip-runtime.sh`, `scripts/vip_runtime/runtime_release.py` (`verify_release_startup`), `tests/scripts/test_vip_runtime_resolver.py` |
| **Wave A** | `P-A2` | `RCS-03` | Freeze `C1` | `src/vip_fvs/personal_model_guardian.py`, `src/vip_fvs/personal_model_controller.py` (atomic bind), `tests/vip_fvs/unit/test_personal_model_guardian.py`, `tests/vip_fvs/unit/test_personal_model_controller.py` |
| **Wave A** | `P-A3` | `RCS-01` core + `RCS-08` decode | Freeze `C1`,`C4` | `src/vip_fvs/personal_model_ipc.py`, `src/vip_fvs/personal_model_client.py`, `src/vip_fvs/personal_production.py`, `tests/vip_fvs/unit/test_personal_model_client.py`, `tests/vip_fvs/unit/test_personal_production.py` |
| **Wave A** | `P-A4` | `RCS-09` (`UI-P4`) | Freeze `C5` | `apps/macos/VIPDesktop/Sources/PlaybackController.swift` *(new)*, `PersonalLibraryManagement.swift` (`play(_:)` lines 134–168 only), `PersonalLocalDiscoveryModel.swift`, `PersonalLibraryManagementTests.swift`, `PersonalLocalDiscoveryTests.swift` |
| **Wave B** *(4 parallel)* | `P-B1` | `RCS-03` (`B012`) + `RCS-04` + `RCS-05` + `RCS-08` playback | `P-A2`, `P-A3` | `src/vip_fvs/personal_model_controller.py` (`HEALTH`, cancel), `src/vip_fvs/personal_model_guardian.py` (init stop, lock-free cancel abort), `src/vip_fvs/personal_delivery.py` (`ensure_owner`, `launch`, `resolve_playback`), `tests/vip_fvs/unit/test_personal_delivery_recovery.py` *(new)* |
| **Wave B** | `P-B2` | `RCS-06` | `P-A1` | `scripts/vip_runtime/runtime_release.py` (`activate`/`rollback`), `scripts/vip_runtime/launch.py`, `tests/scripts/test_vip_runtime_build_release.py` |
| **Wave B** | `P-B3` | `RCS-15` + `RCS-07` (`C001`,`A004`,`C007`) | `P-A3` | `src/vip_fvs/personal_library_inventory.py`, `src/vip_fvs/personal_library_generation.py`, `src/vip_fvs/personal_library_indexing.py`, `tests/vip_fvs/unit/test_personal_library_inventory.py`, `tests/vip_fvs/unit/test_personal_library_indexing.py` |
| **Wave B** | `P-B4` | `RCS-10` (`UI-P3`) | Freeze `C3`,`C5` | `apps/macos/VIPDesktop/Sources/BridgeContracts.swift` (`library_reconcile`, `library_catalog`), `BridgeTransport.swift`, `BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift` |
| **Wave C** *(3 parallel)* | `P-C1` | `RCS-11` (`B005`) | `P-B1` | `src/vip_fvs/personal_library_jobs.py`, `tests/vip_fvs/unit/test_personal_library_jobs.py` |
| **Wave C** | `P-C2` | `RCS-10` (`UI-P1`) + `RCS-01`/`07`/`12` | `P-A3`, `P-B3` | `src/vip_fvs/personal_library_publication.py`, `src/vip_fvs/personal_library_management.py`, `src/vip_fvs/bridge.py` (`87-105, 200-251, 280-350, 420-430, 633-771`), `tests/vip_fvs/unit/test_personal_library_management.py`, `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` *(new)* |
| **Wave C** | `P-C3` | `RCS-12` (MCP & Registry) | Freeze `C4` | `src/vip_fvs/mcp_server.py`, `src/vip_fvs/personal_library_registry.py`, `tests/vip_fvs/unit/test_personal_local_mcp_hardening.py` *(new)* |
| **Wave D** *(2 parallel)* | `P-D1` | `RCS-10` (`UI-P2`) + `RCS-11` wire | `P-B1`, `P-C1`, `P-C2` | `src/vip_fvs/personal_delivery.py`, `src/vip_fvs/personal_preview_adapter.py` *(new)*, `src/vip_fvs/personal_production.py` (preview retention hook), `tests/vip_fvs/integration/test_personal_library_generated.py` |
| **Wave D** | `P-D2` | `RCS-13` (`B013` concurrent) | `P-B1`, `P-C1` | `tests/vip_fvs/unit/test_personal_model_guardian_concurrent.py` *(new)* |
| **Wave E** *(1 Swift owner)* | `P-E1` | `RCS-10` (`UI-P5`) | `P-A4`, `P-B4`, `P-D1` | `apps/macos/VIPDesktop/Sources/{VIPDesktopApp,PersonalLibraryManagement,LibraryWorkspaceViews,PersonalLocalDiscoveryViews,WorkspacePresentation,MediaPresentationState,MediaPresentationViews}.swift`, `Tests/VIPDesktopTests/{MediaWorkspaceIntegrationTests,WorkspacePresentationTests}.swift` |
| **Wave F** *(2 sequenced/parallel)* | `P-F1` | `RCS-10`/`14` (`UI-P6`) | `P-E1`, `P-B2` | `apps/macos/VIPDesktop/Resources/Info.plist`, `apps/macos/VIPDesktop/build_app.sh`, `tests/scripts/test_vip_generated_release.py` |
| **Wave F** | `P-F2` | RC02 E2E Generated Qual | `P-F1`, `P-D1`, `P-D2` | `tests/vip_fvs/integration/test_rc02_end_to_end_generated.py` *(new)* |
| **Wave G** *(Held Post-RC02)* | `P-G1`..`P-G4` | `RCS-16`..`RCS-19` | RC02 Accepted + Separate Auth | Post-RC02 scale streaming (`RCS-16`), Levels 0–6 (`RCS-17`), EN/TR eval (`RCS-18`), optional CI hygiene (`RCS-19`) |

---

## Wave A — Foundation Safety, IPC Framing & Playback Core

### Packet `P-A1`: Runtime Launcher Env Isolation & Origin Probe (`RCS-02`)
- **Files:**
  - Modify: `scripts/vip_runtime/launchers/vip-runtime.sh:31-35`
  - Modify: `scripts/vip_runtime/runtime_release.py:355-412` (`verify_release_startup`)
  - Test: `tests/scripts/test_vip_runtime_resolver.py`
- **Dependencies & Frozen Contracts:** `Contract C4` (`RCS-02`).
- **Risk:** Low | **Rollback:** Revert `vip-runtime.sh` & `runtime_release.py` commit | **Required Auth:** Principal Architect Wave A release | **Non-Goals:** Changing `runtime_release.activate_release`/`rollback_release` (owned by `P-B2`), changing `vip04-mcp.lock`.

- [ ] **Step 1 (RED): Write failing env-poisoning and origin-root tests in `tests/scripts/test_vip_runtime_resolver.py`**
  ```python
  def test_launcher_ignores_poisoned_pythonpath_and_checks_bridge_mcp_origins(tmp_path):
      poison = tmp_path / "poison"
      poison.mkdir()
      (poison / "runtime_release.py").write_text("raise RuntimeError('POISONED')\n")
      env = dict(os.environ, PYTHONPATH=str(poison), VIP_WORKSPACE=str(generated_ws))
      proc = subprocess.run(
          [str(release_dir / "launchers/vip-runtime.sh"), "--generated-qualification", "info"],
          env=env, capture_output=True, text=True, timeout=20,
      )
      assert proc.returncode == 0, proc.stderr
      assert "POISONED" not in proc.stderr
  ```
  Run: `... pytest tests/scripts/test_vip_runtime_resolver.py -k poisoned -v` -> Expected: **FAIL** (`POISONED` / `RuntimeError` triggered via inherited `PYTHONPATH`).

- [ ] **Step 2 (GREEN): Sanitize Python env in `vip-runtime.sh` and harden `verify_release_startup()` in `runtime_release.py`**
  In `scripts/vip_runtime/launchers/vip-runtime.sh`:
  ```sh
  unset PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONSTARTUP PYTHONEXECUTABLE PYTHONINSPECT VIRTUAL_ENV CONDA_PREFIX || true
  export PYTHONDONTWRITEBYTECODE=1
  export PYTHONNOUSERSITE=1
  if [ -n "$vip_generated" ]; then
      exec "$vip_python" -E -s -B "$vip_launcher_dir/vip_runtime/launch.py" "$vip_generated" "$vip_surface" "$@"
  fi
  exec "$vip_python" -E -s -B "$vip_launcher_dir/vip_runtime/launch.py" "$vip_surface" "$@"
  ```
  In `scripts/vip_runtime/runtime_release.py` (`verify_release_startup`): switch `-s` to `-I`, pass `(str(application / "src"), str(application / "experiments"))` via `sys.argv[1:3]` inserting into `sys.path[:0]` inside `probe`, and add `"vip_fvs.bridge": application / "src" / "vip_fvs"` and `"vip_fvs.mcp_server": application / "src" / "vip_fvs"` to `required_roots`.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/scripts/test_vip_runtime_resolver.py -v` -> Expected: **PASS** (all existing + new poisoning/origin checks pass).
- **Acceptance Criteria:** Poisoned `PYTHONPATH`/`PYTHONSTARTUP` cannot hijack `vip-runtime.sh`; `verify_release_startup` executes under `-I` and asserts `vip_fvs.bridge` and `vip_fvs.mcp_server` origins.

---

### Packet `P-A2`: Guardian–Controller IPC Framing & Atomic Socket Bind (`RCS-03`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_guardian.py:236-456, 588-660`
  - Modify: `src/vip_fvs/personal_model_controller.py:230-260`
  - Test: `tests/vip_fvs/unit/test_personal_model_guardian.py`
  - Test: `tests/vip_fvs/unit/test_personal_model_controller.py`
- **Dependencies & Frozen Contracts:** `Contract C1` (`RCS-03`).
- **Risk:** Medium | **Rollback:** Revert `personal_model_guardian.py` / `personal_model_controller.py` commit | **Required Auth:** Wave A release | **Non-Goals:** `Operation.HEALTH` fast path & stale `owner.sock` unlink (`P-B1`).

- [ ] **Step 1 (RED): Add idle `worker_exited` desync + atomic bind tests**
  ```python
  def test_idle_worker_exit_does_not_desync_subsequent_restart_or_request(tmp_path):
      guardian = WorkerGuardian(str(tmp_path / "mps.lock"), _echo_worker_that_can_exit, ())
      try:
          assert guardian.request({"op": "ping"}, timeout=5)["kind"] == "result"
          guardian._connection.send({"kind": "force_worker_exit"})  # or kill worker child in test fixture
          time.sleep(0.2)
          with pytest.raises(GuardianError, match="WORKER_EXITED|WORKER_UNAVAILABLE"):
              guardian.request({"op": "ping"}, timeout=2)
          guardian.restart(timeout=5)
          assert guardian.request({"op": "ping"}, timeout=5)["kind"] == "result"
      finally:
          guardian.close()
  ```
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/unit/test_personal_model_guardian.py tests/vip_fvs/unit/test_personal_model_controller.py -v` -> Expected: **FAIL** (`restart()` receives stale `WORKER_UNAVAILABLE` from prior pipe frame).

- [ ] **Step 2 (GREEN): Add monotonic `seq` correlation & unsolicited `worker_exited` drain in `WorkerGuardian` / `_guardian_main`, plus atomic temp-socket bind in `PersonalModelController`**
  - In `personal_model_guardian.py`: add `self._seq = 0`; attach `"seq": seq` to `"request"`, `"restart"`, and `"close"` commands. In `_guardian_main`, echo `seq = command.get("seq")` on every command response, emit `{"kind": "worker_exited", "seq": None, "exitcode": exitcode}` for async exits, and in `WorkerGuardian._receive(timeout, *, expected_seq)`: loop over buffered pipe messages until `deadline`, converting any `"kind" == "worker_exited"` (where `seq is None`) into `self._state = "FAILED_WORKER_UNAVAILABLE"` (if `expected_seq` is active for a `"request"`, raise `GuardianError("WORKER_EXITED")` only if no synchronous reply follows, or drain stale `worker_exited` notices before sending `"request"`/`"restart"` and discard mismatched stale `seq < current_seq` responses).
  - In `PersonalModelController.__init__`: preserve the pre-bind `if self.path.exists() or self.path.is_symlink(): raise FileExistsError("SOCKET_PATH_ALREADY_EXISTS")` second-owner refusal, bind a short sibling temp socket `tmp_sock = self.path.parent / f".o{uuid.uuid4().hex[:4]}"` (`6` chars, `4` bytes shorter than `owner.sock`, verifying `len(str(tmp_sock).encode("utf-8")) <= 103`), `os.chmod(tmp_sock, 0o600)`, `self._server.listen(16)`, `self._endpoint = tmp_sock.lstat()`, and atomically `os.replace(tmp_sock, self.path)`.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_model_guardian.py tests/vip_fvs/unit/test_personal_model_controller.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Zero `seq` desynchronization after idle worker exit; `owner.sock` never appears on disk before `chmod(0o600)` and `listen(16)`.

---

### Packet `P-A3`: Query UTF-8 Client/Worker Resilience & Decode Boundary (`RCS-01` core + `RCS-08` `decode_windows`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_ipc.py:26, 206-207`
  - Modify: `src/vip_fvs/personal_model_client.py:70-121`
  - Modify: `src/vip_fvs/personal_production.py:138-228` (`decode_windows`), `323-342` (`production_worker`)
  - Test: `tests/vip_fvs/unit/test_personal_model_client.py`
  - Test: `tests/vip_fvs/unit/test_personal_production.py`
- **Dependencies & Frozen Contracts:** `Contract C1` (`RCS-01`), `Contract C4` (`RCS-08`).
- **Risk:** Medium (Darwin `/dev/fd` + `sandbox-exec` probe inside generated test) | **Rollback:** Revert commit | **Required Auth:** Wave A release | **Non-Goals:** Changing `personal_library_publication.py` (`P-C2`) or `resolve_playback` (`P-B1`).

- [ ] **Step 1 (RED): Write tests for >1024B UTF-8 Turkish client/worker errors & symlink-swap TOCTOU during `decode_windows`**
  ```python
  def test_client_maps_oversized_turkish_query_and_worker_survives_invalid_text(tmp_path):
      turkish = "ğ" * 600  # 1200 UTF-8 bytes > 1024
      with pytest.raises(PersonalModelExecutionError, match="PERSONAL_MODEL_TEXT_TOO_LONG"):
          client.embed_texts([turkish], timeout=2.0)

  def test_decode_windows_pins_opened_fd_against_symlink_swap(tmp_path, monkeypatch):
      # Replace source path with symlink to decoy file right after scan_inventory; assert SOURCE_REVISION_CHANGED
      ...
  ```
  Run: `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_model_client.py tests/vip_fvs/unit/test_personal_production.py -v` -> Expected: **FAIL** (unmapped `ValueError`, worker exits on `INVALID_TEXT`, raw `str(path)` reads swapped target).

- [ ] **Step 2 (GREEN): Implement typed client error mapping, non-fatal `production_worker` `ValueError` handling, and descriptor-pinned `decode_windows`**
  - In `personal_model_ipc.py`: raise `ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")` when `len(item.encode("utf-8", "strict")) > MAX_TEXT_BYTES`.
  - In `personal_model_client.py._exchange`: move `Request(...)` creation inside the `try:` block and map `ValueError` carrying `"PERSONAL_MODEL_TEXT_TOO_LONG"` to `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")`.
  - In `personal_production.py:333-340` (`production_worker`): catch `ValueError as exc` from `infer(model, request)` (before generic `Exception`), emit `connection.send({"kind": "error", "code": str(exc) or "PRODUCTION_INVALID_INPUT"})` and `continue` (keeping resident worker `READY`), while non-`ValueError` runtime/MPS errors remain fatal.
  - In `personal_production.py:138-228` (`decode_windows`): open `entry` via descriptor-relative `O_RDONLY | O_DIRECTORY | O_NOFOLLOW` traversal + `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, assert `S_ISREG` + `st_nlink`/`fstat` match `entry.sha256` (single-pass read+hash into private `0o700` temp file inside `stage` if `/dev/fd/{fd}` fails container probing under `sandbox-exec`, OR `pass_fds=(fd,)` `/dev/fd/{fd}` with `os.lseek(fd, 0, os.SEEK_SET)` and pre/post `os.fstat(fd)` stability check), then verify `fstat` matches `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` after `ffmpeg`. Also confirm `TimeoutError("DECODE_TIMEOUT")` propagates cleanly.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_model_client.py tests/vip_fvs/unit/test_personal_production.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** 1200B Turkish query yields `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")` cleanly; worker survives `ValueError("INVALID_TEXT")`; symlink swap during `decode_windows` fails closed (`SOURCE_REVISION_CHANGED`).

---

### Packet `P-A4`: Native AVKit Multi-Segment Playback, `.readyToPlay` Seek & Token Guard (`RCS-09` / `UI-P4`)
- **Files:**
  - Create: `apps/macos/VIPDesktop/Sources/PlaybackController.swift`
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:134-168` (modifies **only** `play(_:)` to delegate to `PlaybackController`; `P-E1` integrates the remaining view in Wave E)
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift:117-193`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift`
- **Dependencies & Frozen Contracts:** `Contract C5` (`RCS-09`).
- **Risk:** Low-Medium | **Rollback:** Revert Swift playback commit | **Required Auth:** Wave A release | **Non-Goals:** Changing `VIPDesktopApp.swift` navigation shell (`P-E1`).

- [ ] **Step 1 (RED): Add Swift tests for multi-segment `AVMutableComposition` MOV, `.readyToPlay` readiness, stale `playbackToken` cancellation, and `binding_eligible == false`**
  ```swift
  func testPlaybackTokenInvalidatedAcrossAsyncBoundaryPreventsPlayback() async { ... }
  func testMultiSegmentCompositionTargetTimeResolvesWithoutRejectingMultipleSegments() async throws { ... }
  ```
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "PersonalLibraryManagementTests|PersonalLocalDiscoveryTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN): Implement `PlaybackController.swift` and update `PersonalLocalDiscoveryModel.swift`**
  - In `PlaybackController.swift`: resolve non-empty `AVAssetTrackSegment`s (`guard !segments.isEmpty`), map `offset` into the matching segment `timeMapping.target` range (or total composition `CMTimeRange` bounded by `segments.first!.timeMapping.target.start` .. `segments.last!.timeMapping.target.end`), create `AVPlayerItem(asset: asset)`, await `item.status == .readyToPlay` via KVO/async stream (failing on `.failed` or 10s timeout), verify `currentToken == capturedToken && !Task.isCancelled` both before and after `await next.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)`, and only then install `AVPlayer` and call `play()`.
  - In `PersonalLocalDiscoveryModel.swift`: enforce `guard hit.binding_eligible` before playback, pause/clear existing `player` before `await`, and check monotonic token.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "PersonalLibraryManagementTests|PersonalLocalDiscoveryTests"` -> Expected: **PASS**.
- **Acceptance Criteria:** 2-segment `AVMutableComposition` MOV plays and seeks after `.readyToPlay`; `onDisappear` token invalidation prevents zombie playback.

---

## Wave B — Owner Lifecycle Recovery, Release Parity, Inventory/Hashing & Swift Transport

### Packet `P-B1`: Launch Readiness (`RCS-03`/`B012`), Stale `owner.sock` Cleanup, `HEALTH` Fast Path, Lock-Free Cancel & `resolve_playback` TOCTOU (`RCS-03`, `RCS-04`, `RCS-05`, `RCS-08`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_controller.py:54-141, 175-226, 275-290` (`HEALTH` fast path, lock-free cancel abort trigger)
  - Modify: `src/vip_fvs/personal_model_guardian.py:405-425, 493-505, 542-547` (`request_stop` on init timeout, dedicated out-of-band lock-free `cancel_event` polling inside `_guardian_main`)
  - Modify: `src/vip_fvs/personal_delivery.py:165-185, 215-220, 265-275` (`ensure_owner`, `launch`, `resolve_playback`)
  - Create: `tests/vip_fvs/unit/test_personal_delivery_recovery.py`
- **Dependencies:** `P-A2`, `P-A3`. Frozen Contracts: `C1`, `C4`.
- **Risk:** Medium | **Rollback:** Revert Wave B `P-B1` commit | **Required Auth:** Wave B release | **Non-Goals:** `INTERRUPTED_UNCERTAIN` job state transitions (`P-C1`), `CollectionStore` / `MediaPresentationService` wiring (`P-D1`).

- [ ] **Step 1 (RED): Write tests for stale `owner.sock` cleanup vs orphan busy refusal, `HEALTH < 100ms` under blocked inference, active cancel abort, and `resolve_playback` symlink-swap refusal**
  ```python
  def test_ensure_owner_cleans_dead_sock_when_mps_lock_free_and_refuses_when_lock_held(tmp_path): ...
  def test_health_bypasses_blocked_inference_queue(): ...
  def test_resolve_playback_pins_fd_before_ffprobe(tmp_path): ...
  ```
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/unit/test_personal_delivery_recovery.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `PersonalModelController._client()`: intercept `Operation.HEALTH` directly before `scheduler.submit()`, reading `not self._closed.is_set()` and `guardian.guardian_alive and guardian.lifecycle == "READY"` to reply immediately in `< 10 ms`.
  - `FairRequestScheduler.cancel()` / `disconnect()` & `WorkerGuardian`: **do NOT acquire `WorkerGuardian._operation_lock`** (which is held by `_run()` for the active 120s `guardian.request()` call). Instead, allocate a dedicated **out-of-band lock-free cancel `multiprocessing.Event` / abort pipe** on `WorkerGuardian` (distinct from `stop_event` so Guardian itself stays alive). On active `EMBED_VIDEOS` cancel/disconnect, `cancel()`/`disconnect()` sets `pending.canceled = True`, signals `JobStore` (`CANCELLING`), and sets the lock-free `cancel_event`; `_guardian_main` polls `cancel_event.is_set()` in its 50ms `while time.monotonic() < deadline:` loop (`personal_model_guardian.py:405-425`), stops/reaps the worker after bounded `2.0s` grace if native call hasn't returned, replies `{"kind": "error", "seq": seq, "code": "WORKER_REQUEST_CANCELED"}` to the waiting `request()` (releasing `_operation_lock`), and lets `_run()` perform single-flight `guardian.restart()`, preserving result suppression. In `WorkerGuardian.__init__` timeout (`542-547`), call `self._emergency_stop_token.request_stop()` before `_reap_startup_failure()`.
  - `ensure_owner()` (`personal_delivery.py:215-220`): under `startup.lock`, reject symlink `owner.sock` (`OWNER_SOCKET_INVALID`); if `owner.sock` exists, test `connect()`. On `ConnectionRefusedError`, probe `actual-pilot-mps.lock` with `fcntl.flock(LOCK_EX | LOCK_NB)`: if `BlockingIOError`, raise `RuntimeError("OWNER_ORPHAN_LOCK_BUSY")` without unlinking; if acquired, release & close lock fd, unlink stale `owner.sock`, and call `spawn()`. In `launch()`, wait until `connect()` succeeds (not merely `.exists()`).
  - `resolve_playback()` (`personal_delivery.py:165-185`): remove `scan_inventory(root)` (`C005`); traverse `root.path / entry.relative_path` with `O_DIRECTORY | O_NOFOLLOW` + `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, pass `/dev/fd/{fd}` via `pass_fds=(fd,)` (or bounded `fstat`-pinned fallback) to `ffprobe`, assert pre/post `os.fstat(fd)` matches `entry` metadata, and run `verify_source_revision(root, entry)` only on that single entry (`RCS-07` + `RCS-08`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_delivery_recovery.py tests/vip_fvs/unit/test_personal_model_controller.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Stale `owner.sock` auto-recovers when lock free and fails closed when orphan holds lock; `HEALTH` replies `< 100ms` during blocked `EMBED_VIDEOS`; `resolve_playback()` performs `O(1 file)` descriptor-pinned verification.

---

### Packet `P-B2`: Release Activation/Rollback Lock Guard, `delivery_pins` Sync & Tool Pinning (`RCS-06`)
- **Files:**
  - Modify: `scripts/vip_runtime/runtime_release.py:103-167, 259, 285-286, 414-479`
  - Modify: `scripts/vip_runtime/launch.py:26-34`
  - Test: `tests/scripts/test_vip_runtime_build_release.py`
- **Dependencies:** `P-A1`. Frozen Contract: `C4`.
- **Risk:** Low-Medium | **Rollback:** Revert `runtime_release.py`/`launch.py` commit | **Required Auth:** Wave B release | **Non-Goals:** Merging `vip04-mcp.lock` transitive pins (`A008` = `NO_IMPLEMENTATION_REQUIRED`).

- [ ] **Step 1 (RED): Add release lock-refusal, `delivery_pins` parity, and rollback compatibility tests in `tests/scripts/test_vip_runtime_build_release.py`**
  Run with `GIT_CONFIG_GLOBAL=/dev/null`: `... pytest tests/scripts/test_vip_runtime_build_release.py -v` -> Expected: **FAIL** (rollback fails `verify_delivery()` due to stale `delivery_pins.manifest`).

- [ ] **Step 2 (GREEN):**
  - Gate `activate_release()` and `rollback_release()` on `startup.lock` + confirming `owner.sock` does not accept connections and `actual-pilot-mps.lock` is unlocked (`RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY")` otherwise).
  - Run `_validate_python()` and `verify_release_startup()` inside `rollback_release()` too.
  - Atomically backup `config/runtime.json` -> `config/runtime.json.bak` and update `delivery_pins["manifest"]` to `sha256(target / "release-manifest.json")` with `fsync` on temp file + parent dir alongside `_replace_current()`.
  - Fix `_validate_release()` (`A006`): enforce `st_uid == os.getuid()`, `mode & 0o022 == 0`, `st_nlink == 1`, reject nested `release-manifest.json` (`path != release_path / "release-manifest.json"`), `fsync` `_replace_current()`, and prefer explicit `config/runtime.json` `ffmpeg_path`/`ffprobe_path` before `PATH` (`D010`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `GIT_CONFIG_GLOBAL=/dev/null ... pytest tests/scripts/test_vip_runtime_build_release.py tests/scripts/test_vip_runtime_resolver.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `activate_release` and `rollback_release` refuse active owner/MPS lock, sync `delivery_pins.manifest` atomically, and pass `launch.verify_delivery()` immediately after rollback.

---

### Packet `P-B3`: `.DS_Store` Sidecar Separation & `O(S)` Indexing Verification (`RCS-15` + `RCS-07` Inventory/Indexing)
- **Files:**
  - Modify: `src/vip_fvs/personal_library_inventory.py:53-76, 100-104, 157-160`
  - Modify: `src/vip_fvs/personal_library_generation.py:161-205`
  - Modify: `src/vip_fvs/personal_library_indexing.py:175-275`
  - Test: `tests/vip_fvs/unit/test_personal_library_inventory.py`
  - Test: `tests/vip_fvs/unit/test_personal_library_indexing.py`
- **Dependencies:** `P-A3`. Frozen Contract: `C4`.
- **Risk:** Medium | **Rollback:** Revert inventory/generation/indexing commit | **Required Auth:** Wave B release | **Non-Goals:** Changing 512-frame cap (`RCS-16`) or `personal_library_publication.py` (`P-C2`).

- [ ] **Step 1 (RED): Write tests asserting `.DS_Store` yields `coverage_state="COMPLETE"` and `execute_video_index_job` performs `O(1)` `fstat` per window (`verify_source_revision` not re-reading full file `5×W` times)**
  Run: `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_library_inventory.py tests/vip_fvs/unit/test_personal_library_indexing.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `personal_library_inventory.py`: include `st_ctime_ns` in `_stable_file_digest` `identity` (`A004`), and add `VIP-AUD-C007` stat-and-ctime `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` digest reuse inside `scan_inventory(root, previous=...)` **when `previous` is supplied** (while keeping full uncached SHA-256 verification when `previous is None`). Classify `.DS_Store`, `.AppleDouble`, `._*`, `.Spotlight-V100`, `.Trashes`, `Thumbs.db` as `ignored_metadata` (excluded from `issues` / `excluded_occurrences`), while symlinks, unreadable files, and non-video media remain `InventoryIssue`s. Add fast `verify_source_stat(root, entry)` checking `dirfd` traversal + `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` in `O(1)`.
  - `personal_library_indexing.py`: inside `execute_video_index_job` per-window loops (`180, 204, 222, 249, 269`), call `verify_source_stat(inventory_root, ...)` in `O(1)`, keeping full SHA-256 `verify_source_revision()` at `scan_inventory()` / `prepare_library()` and `finish_video_index_job()` pre-seal (`O(S)` total I/O).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_library_inventory.py tests/vip_fvs/unit/test_personal_library_indexing.py tests/vip_fvs/unit/test_personal_library_generation.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `.DS_Store` folder indexes as `COMPLETE`; multi-window job performs `O(S)` source hashing while catching mid-job stat/inode swaps immediately.

---

### Packet `P-B4`: Swift Bridge Error Envelope, Stderr Ring & Env Forwarding (`RCS-10` / `UI-P3`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Sources/BridgeContracts.swift:3-148` (add `.library_reconcile` + optional `error_code` support)
  - Modify: `apps/macos/VIPDesktop/Sources/BridgeTransport.swift:249-260`
  - Modify / Create: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift`
- **Dependencies:** Frozen Contracts `C3`, `C5`.
- **Risk:** Low | **Rollback:** Revert Swift transport/contracts commit | **Required Auth:** Wave B release | **Non-Goals:** Changing 65,536-byte NDJSON cap.

- [ ] **Step 1 (RED): Add Swift tests for `library_reconcile` contract validation, `>64 KiB` child stderr tail capture (last 8 KiB retained), and clean `TMPDIR` forwarding**
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "BridgeEnvelopeTests|BridgeProcessQualificationTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `BridgeContracts.swift`: add `case library_reconcile` (`allowedArguments` & `requiredArguments`: `["library_id", "job_id"]`, `successPayloadGroups`: `[["job_id": .string, "state": .string]]`) AND `case library_catalog` (`allowedArguments`: `["library_id", "filter", "limit", "offset"]`, `requiredArguments`: `["library_id"]`, `successPayloadGroups`: `[["items": .array, "declared_count": .integer, "coverage_state": .string, "filtered_count": .integer, "limit": .integer, "offset": .integer, "next_offset": .nullableInteger]]`).
  - `BridgeTransport.swift`: capture bounded 8 KiB redacted stderr tail ring buffer inside `ProcessBridgeChildController` (`recentStderrSummary()` exposed on `BridgeChildSession`), and forward validated user-owned short `TMPDIR` in launch environment (`VIP-AUD-D007`, `D009`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "BridgeEnvelopeTests|BridgeProcessQualificationTests"` -> Expected: **PASS**.
- **Acceptance Criteria:** Bounded 8 KiB stderr tail preserved across >64 KiB bursts; `library_reconcile` contract validated cleanly.

---

## Wave C — Job Reconciliation, Publication Cache, Enriched Bridge & MCP Hardening

### Packet `P-C1`: `INTERRUPTED_UNCERTAIN` Reconciliation State Machine (`RCS-11`)
- **Files:**
  - Modify: `src/vip_fvs/personal_library_jobs.py:16-25, 274-281, 333-349`
  - Test: `tests/vip_fvs/unit/test_personal_library_jobs.py`
- **Dependencies:** `P-B1`. Frozen Contract: `C2`.
- **Risk:** Medium | **Rollback:** Revert `personal_library_jobs.py` commit | **Required Auth:** Wave C release | **Non-Goals:** Auto-clearing `INTERRUPTED_UNCERTAIN` on startup.

- [ ] **Step 1 (RED): Write tests asserting `INTERRUPTED_UNCERTAIN` retains `execution_id`, blocks `begin_preparation`/`publication_guard`, refuses reconciliation when `lock_free_confirmed=False`, and transitions to `FAILED` (`RECONCILED_AFTER_INTERRUPTION`) preserving checkpoints when `lock_free_confirmed=True`**
  Run: `... pytest tests/vip_fvs/unit/test_personal_library_jobs.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):** Preserve `execution_id = previous_execution` on `"INTERRUPTED_UNCERTAIN"` (`personal_library_jobs.py:274-276`), keep `"INTERRUPTED_UNCERTAIN": frozenset()` in `_TRANSITIONS`, and add `JobStore.reconcile_interrupted(self, job_id: str, owner: ExecutionOwner | None, *, lock_free_confirmed: bool) -> JobRecord` which verifies `lock_free_confirmed is True`, checks `reconcile_interrupted_job()` does not show `running=True`, and updates `state='FAILED', error_code='RECONCILED_AFTER_INTERRUPTION'` inside `_transaction()`, retaining all `job_checkpoints` rows.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_library_jobs.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `INTERRUPTED_UNCERTAIN` never unblocks automatically; explicit lock-free reconciliation preserves checkpoints for `library_retry`.

---

### Packet `P-C2`: Publication Cache, Search Hit Attribution, `1024B` Query & Personal-Delivery `BridgeServer` Seam (`RCS-10` `UI-P1` + `RCS-01`/`07`/`12`)
- **Files:**
  - Modify: `src/vip_fvs/personal_library_publication.py:90-292`
  - Modify: `src/vip_fvs/personal_library_management.py:10-118`
  - Modify: `src/vip_fvs/bridge.py:87-105, 200-251, 280-350, 420-430, 633-771`
  - Test: `tests/vip_fvs/unit/test_personal_library_management.py`
  - Create: `tests/vip_fvs/unit/test_personal_library_publication_rcs.py`
- **Dependencies:** `P-A3`, `P-B3`. Frozen Contracts: `C1`, `C2`, `C3`, `C4`.
- **Risk:** Medium | **Rollback:** Revert publication/management/bridge commit | **Required Auth:** Wave C release | **Non-Goals:** Changing `vectors.f32` binary layout (`RCS-16`).

- [ ] **Step 1 (RED): Write tests for: `search()` rejecting `1025B` Turkish query (`LIBRARY_QUERY_TOO_LONG`), `1×` SHA-256 verification across 10 searches, `search()` emitting `relative_path`/`source_sha256`/`evidence_class`/`binding_eligible`, `C008` canonical tie-break + `1e-6` norm tolerance, `library_catalog`, `library_reconcile`, `BridgeServer` personal-delivery seam (`personal_workspace` + `personal_preview_service` routing `collection_*`, `media_catalog`/`library_catalog`, `media_status`, `media_manifest`, `media_image`, and `library_search` hit acceptance without instantiating `DesktopWorkspace(object(), ...)`), and `BridgeServer.handle_line()` preserving `LIBRARY_OFFLINE` verbatim**
  Run: `... pytest tests/vip_fvs/unit/test_personal_library_management.py tests/vip_fvs/unit/test_personal_library_publication_rcs.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `personal_library_publication.py`: enforce `len(query.encode()) <= 1024` (`LIBRARY_QUERY_TOO_LONG`); add process-scoped read-through generation cache keyed on `(str(index), library_id, digest)` verifying all 5 artifact SHA-256s **once** on miss/digest change and validating `fstat` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` on cached hits; in `publish()`, call `scan_inventory(root, previous=inventory)` leveraging `P-B3`'s `VIP-AUD-C007` stat+ctime cache (after `finish_video_index_job()`'s uncached SHA-256 pre-seal); normalize `relocation_candidate_for=None` in `reuse_current()`; enforce `atol=1e-6` (`C008`) and canonical tie-breaking; join `InventorySnapshot.entries` in `search()` to emit `relative_path`, `source_sha256`, `generation_id`, `revision_id`, `row_id`, `expected_ordinal`, `evidence_class="MATCHED"`, `binding_eligible=(len(window["occurrence_bindings"]) == 1)`.
  - `personal_library_management.py`: add `library_catalog` (filter/limit/offset over `InventorySnapshot` + `completed_generation`) and desktop-only `library_reconcile` (`reconcile_fn` callback injected by `DeliveryService`).
  - `bridge.py`: (1) add optional `personal_workspace=None` and `personal_preview_service=None` parameters to `BridgeServer.__init__` so when `library_management` (`DeliveryService`) is active, `BridgeServer` skips constructing `DesktopWorkspace(object(), ...)` and skips `set_media_presentation_service()`'s `SYNTHETIC_FIXTURE` check (keeping legacy `DesktopWorkspace` / `MediaPresentationService` synthetic paths untouched when `library_management is None`); (2) include `media_accept_snapshot`, `collection_*`, `media_status`, `media_catalog`, `media_manifest`, `media_image` in `BridgeServer.operations` when `personal_workspace`/`personal_preview_service` is attached, routing `collection_*` and `media_catalog` (`library_catalog`) to `personal_workspace`, `media_status`/`media_manifest`/`media_image` to `personal_preview_service`, and staging `library_search` responses in `self._accepted_media_hits` inside `handle_line()`; (3) allowlist `DeliveryService` domain error codes (`LIBRARY_OFFLINE`, `LIBRARY_SCOPE_DENIED`, `LIBRARY_QUERY_INVALID`, `LIBRARY_QUERY_TOO_LONG`, `LIBRARY_JOB_PENDING`, `LIBRARY_INDEX_UNAVAILABLE`, `LIBRARY_RETRY_DENIED`, `LIBRARY_RECONCILE_DENIED`, `OWNER_ORPHAN_LOCK_BUSY`, `OWNER_UNAVAILABLE`, `STALE_PLAYBACK_GENERATION`, `STALE_PLAYBACK_SOURCE`, `PLAYBACK_NOT_FOUND`, `PLAYBACK_TIMING_MISMATCH`, `INVALID_PLAYBACK_ARGUMENTS`, `DECODE_TIMEOUT`) and enforce `[A-Z0-9_]{1,64}` regex (`A010`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_library_management.py tests/vip_fvs/unit/test_personal_library_publication_rcs.py tests/vip_fvs/integration/test_personal_local_bridge.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Probe 1 (`C004`) and Probe 2 (`D004` `bridge.py`) cases pass cleanly; 10 consecutive queries hash artifacts once.

---

### Packet `P-C3`: MCP Config Validation, Arg Caps & SQLite `lstat` Hardening (`RCS-12`)
- **Files:**
  - Modify: `src/vip_fvs/mcp_server.py:103-140, 191-198, 289-380`
  - Modify: `src/vip_fvs/personal_library_registry.py:54-65`
  - Create: `tests/vip_fvs/unit/test_personal_local_mcp_hardening.py`
- **Dependencies:** Frozen Contract `C4`.
- **Risk:** Low | **Rollback:** Revert `mcp_server.py`/`personal_library_registry.py` commit | **Required Auth:** Wave C release | **Non-Goals:** Adding MCP write tools.

- [ ] **Step 1 (RED): Write tests for oversized MCP `query` (`>1024B`), symlinked `video_cfg_path`/`hybrid_config_json` rejection, and symlinked `registry` DB rejection**
  Run: `... pytest tests/vip_fvs/unit/test_personal_local_mcp_hardening.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):** Add `_validate_cli_input_file_nofollow` for `video_cfg_path`, `hybrid_config_json`, `visual_rag_config_json`, `image_reference_config_json` (`A009`), enforce `len(value.encode("utf-8")) <= 1024` for `query` (`<= 256` for IDs) in `_valid_arguments()`, log `commit_session_history()` failures (`A013`), and add `lstat` `S_ISREG`/non-symlink/`st_uid`/`mode & 0o077 == 0` checks on `PersonalLibraryRegistry` (`A005`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_local_mcp_hardening.py -v` -> Expected: **PASS**.

---

## Wave D — Unified `DeliveryService` Wiring & Concurrent Recovery Regressions

### Packet `P-D1`: Unified `DeliveryService` + `CollectionStore` + `PreviewCache` + `library_reconcile` (`RCS-10` `UI-P2` + `RCS-11`/`12`)
- **Files:**
  - Modify: `src/vip_fvs/personal_delivery.py:50-163, 265-315`
  - Create: `src/vip_fvs/personal_preview_adapter.py`
  - Modify: `src/vip_fvs/personal_production.py` (`prepare_library` optional `preview_sink` callback retaining bounded `<=40 KiB` frames)
  - Test: `tests/vip_fvs/integration/test_personal_library_generated.py`
- **Dependencies:** `P-B1`, `P-C1`, `P-C2`. Frozen Contracts: `C2`, `C3`, `C4`.
- **Risk:** Medium | **Rollback:** Revert `personal_delivery.py` / `personal_preview_adapter.py` commit | **Required Auth:** Wave D release | **Non-Goals:** Mutating sealed `vectors.f32` or serving images over MCP.

- [ ] **Step 1 (RED): Write generated-fixture integration test verifying `personal_delivery` desktop bridge executes `library_create` -> `library_index` -> `library_search` (with filenames & `<=40 KiB` previews via `media_manifest`/`media_image`) -> `collection_create`/`collection_add_window`/`collection_seek_request` -> `library_reconcile` after simulated `INTERRUPTED_UNCERTAIN`, while sharing one `owner.sock` with `mcp` mode**
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/integration/test_personal_library_generated.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - Implement `personal_preview_adapter.py`: stores bounded `<= 40 KiB` JPEG/PNG frames under `state / "preview-cache" / library_id` (separate from sealed index) during `prepare_library()`, implementing `P-C2`'s `personal_preview_service` protocol (`media_status`, `media_manifest`, `media_image`) without requiring `SYNTHETIC_FIXTURE` `MediaPresentationService` authority (degrading cleanly to `UNAVAILABLE` if absent).
  - In `personal_delivery.py`: pass `previous=inventory` to `scan_inventory(source, previous=inventory)` at line `121` (`GATE2-S03`, keeping uncached full SHA-256 at line `116` admission and `finish_video_index_job()` pre-seal); instantiate `CollectionStore(state / "collections.sqlite3")` with a `DeliveryWindowReferenceVerifier` wrapped in `PersonalCollectionWorkspace` and pass `personal_workspace` + `personal_preview_service` into `BridgeServer(object(), library_management=service, personal_workspace=..., personal_preview_service=...)` (defined by `P-C2`, never touching `bridge.py` in Wave D); implement `reconcile_fn` probing `actual-pilot-mps.lock` (`LOCK_EX | LOCK_NB`) and calling `jobs.reconcile_interrupted(...)`; fix `A003` (`self._roots` commit order + `fsync` + `try/finally` temp cleanup), `A014` (`O_NOFOLLOW` `owner.log`), `B010` (bounded shutdown thread join + mark active jobs `CANCELLING`), and surface `DECODE_TIMEOUT` (`VIP-AUD-C009` error-surfacing sub-item in `RCS-12`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/integration/test_personal_library_generated.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Single `DeliveryService` + `BridgeServer` powers search, previews, collections, catalog, and reconciliation; `personal-mcp` queries identical generation concurrently.

---

### Packet `P-D2`: Concurrent `OP03-R01` Restart & Crash-Recovery Regressions (`RCS-13`)
- **Files:**
  - Create: `tests/vip_fvs/unit/test_personal_model_guardian_concurrent.py`
- **Dependencies:** `P-B1`, `P-C1`.
- **Risk:** Low | **Rollback:** Revert test file | **Required Auth:** Wave D release | **Non-Goals:** Real model loading (`torch`/`SentenceTransformer`).

- [ ] **Step 1 (RED/GREEN): Author and run concurrent `startup.lock` contention (`Barrier(4)`), simultaneous `PersonalModelController` spawn, idle `worker_exited` + `request` + `restart` stress (20 cycles), and `SIGKILL` stale-socket recovery vs busy-lock refusal regressions under `TMPDIR=/tmp/vr`**.
- **Acceptance Criteria:** 100% pass across 20 concurrent/recovery handoff iterations (`VIP-AUD-B013` closed).

---

## Wave E — Unified Native macOS UI Composition (`DiscoveryView`)

### Packet `P-E1`: Unified `DiscoveryView` Integration, Error Retention & Non-Blocking Polling (`RCS-10` / `UI-P5`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`VIPDesktopApp` `WindowGroup("VIP Discovery")` + `NSApplicationDelegateAdaptor`, remove standalone `PersonalLibraryManagementView` bypass at `5220-5228`, unify `DiscoveryModel` + `DiscoveryView`)
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift` (extract reusable library/job controller state, fix `D004` optional `result` + `error_code` + non-destructive errors, fix `D005` `isPolling` vs `busy`, fix `D014` `developmentRuntimeOverride` gate)
  - Modify: `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift`, `PersonalLocalDiscoveryViews.swift`, `WorkspacePresentation.swift`, `MediaPresentationState.swift`, `MediaPresentationViews.swift`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift`, `WorkspacePresentationTests.swift`
- **Dependencies:** `P-A4`, `P-B4`, `P-D1`. Frozen Contracts: `C3`, `C5`.
- **Risk:** Medium (serialized single Swift composition owner) | **Rollback:** Revert `P-E1` commit | **Required Auth:** Wave E release | **Non-Goals:** Changing `MediaImageCache` 64 MiB/40 KiB limits or adding Reels/export UI.

- [ ] **Step 1 (RED): Write SwiftUI/ViewModel integration tests asserting `discoveryWorkspace != nil` launches `DiscoveryView` with `"VIP Discovery"`, `Raw`/`Grouped` preserves ranks, `Cancel` stays enabled during `isPolling`, transient errors retain `detail` & `hits` + show `error_code`, `Collections` persists `VIDEO_WINDOW` across reload, `NSOpenPanel` ignores `VIP_CP05_FIXTURE` unless `developmentRuntimeOverride`, and `NSApplicationDelegate` calls `bridge.stop()`**
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "MediaWorkspaceIntegrationTests|WorkspacePresentationTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - Update `ManagedLibraryEnvelope` (`result: ManagedLibraryReply?`, `error_code: String?`) and `DiscoveryModel.manageLibrary` to throw `BridgeError.operationFailure(code)`.
  - Remove the `if discoveryWorkspace != nil { PersonalLibraryManagementView(...) }` fork in `VIPDesktopApp.swift:5220-5228`, add `WindowGroup("VIP Discovery")`, and wire `@NSApplicationDelegateAdaptor` `applicationWillTerminate` -> `bridge.stop()`.
  - Integrate personal library selector pill + `Add/Relink` + `LibraryWorkspaceView` (wiring `DiscoveryModel.loadLibraryCatalog` cleanly via `library_catalog` / `media_catalog` per `P-B4`/`P-C2`), `PersonalLocalHitPresentation` + `PersonalLocalHitDetailPanel` (filename, formatted score, `MM:SS.mmm` + native PTS/timebase, approximate-navigation notice, `<=40 KiB` previews, `Raw`/`Grouped` via `MediaPresentationState`), `CollectionsWorkspaceView` (`CollectionStore`), `IndexManagerWorkspaceView` (live job progress, responsive `Cancel`, `library_reconcile`, stderr tail), and read-only custody `Settings`. Retire dead `PersonalLocalDiscoveryView` (`136-208`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch` -> Expected: **PASS** (100% of Swift unit/integration suite green).

---

## Wave F — Product Bundle Identity & End-to-End Generated Qualification

### Packet `P-F1`: Product Bundle Identity, `Info.plist` & Ad-Hoc Signing (`RCS-10` `UI-P6` + `RCS-14`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Resources/Info.plist` (`CFBundleName = "VIP Discovery"`, keep `VIPDiscoveryWorkspace` absent from repo default)
  - Modify: `apps/macos/VIPDesktop/build_app.sh` (add `--workspace <path>` & `--codesign-identity <id>` defaulting to `-` ad-hoc + `codesign --verify --deep --strict`)
  - Modify: `tests/scripts/test_vip_generated_release.py`
- **Dependencies:** `P-E1`, `P-B2`. Frozen Contract: `C5`.
- **Risk:** Low | **Rollback:** Revert `Info.plist` / `build_app.sh` | **Required Auth:** Wave F release | **Non-Goals:** Apple Developer ID notarization (conditional on multi-Mac distribution).

- [ ] **Step 1 (RED/GREEN): Add bundle verification test asserting `CFBundleName == "VIP Discovery"`, zero `VIPDiscoveryQualification` strings, explicit `--workspace` injection only at assembly time, and passing `codesign --verify --deep --strict`**.

---

### Packet `P-F2`: End-to-End Generated Python↔Swift Subprocess & Fault-Injection Qualification
- **Files:**
  - Create: `tests/vip_fvs/integration/test_rc02_end_to_end_generated.py`
- **Dependencies:** `P-F1`, `P-D1`, `P-D2`.
- **Risk:** Low | **Rollback:** Revert test file | **Required Auth:** Wave F release | **Non-Goals:** Real media, live EG2 model weights, or `<VIP_WORKSPACE>` mutation.

- [ ] **Step 1 (RED/GREEN): Run full generated-fixture `H0` loop (`Add` `/tmp` folder with `.DS_Store` + multi-segment `ffmpeg` MOV -> `Index` -> `HEALTH` concurrent `mcp` probe -> `Search` EN + `1200B` TR failure resilience -> `media_manifest`/`media_image` preview check -> `collection_add_window` -> restart -> `collection_seek_request` -> `SIGKILL` owner -> auto-respawn -> `INTERRUPTED_UNCERTAIN` reconcile -> `retry` -> `rollback_release`)**.

---

## Wave G — Post-RC02 Scale Engineering, Staged Qualification & Optional Hygiene (Held Pending Separate Authorization)

- **`P-G1` (`RCS-16` — `POST_RC02_SCALE_QUALIFICATION`):** Streaming window-by-window decode -> embed -> unlink (`< 256 MiB` temp budget), remove 512-frame (`~17m`) cap, remove double Lanczos resize, migrate `generation` pointer & manifest to v2 SQLite/sharded `memmap` vectors. *(Depends on RC02 acceptance + separate Wave G authorization.)*
- **`P-G2` (`RCS-17` — `POST_RC02_SCALE_QUALIFICATION`):** Execute Staged Levels 0–6 qualification (`PORTFOLIO_PRIORITIZATION_AND_QUALIFICATION.md` §5) with strict anti-extrapolation and hardware telemetry gates.
- **`P-G3` (`RCS-18` — `DEFERRED_RESEARCH`):** Execute Independent Bilingual `EN`+`TR` Semantic Retrieval Quality Qualification (`Recall@K`, `Precision@K`, `nDCG@K`, blind non-authoring human judging).
- **`P-G4` (`RCS-19` — `NO_IMPLEMENTATION_REQUIRED` for RC02 / `POST_RC02_OPTIONAL_ENHANCEMENT`):** Optional CI hygiene for `HTE-01`–`06` (`sys.executable`) and `HTE-16` under explicit CI Owner grant; never forge `F01`/`F02` commits.

---

## RC02 Exit Criteria (All 5 Mandatory State Definitions)

| Exit State | Required Evidence & Hard Gates | Excludes / Cannot Claim |
|---|---|---|
| **1. `RC02_ENGINEERING_READY`** | All Waves A–F (`P-A1`..`P-F1`) committed with signed SSH commits; 100% unit/contract TDD tests pass (`PYTHONPATH=... --import-mode=importlib`, `GIT_CONFIG_GLOBAL=/dev/null`, `/usr/bin/swift test`); `./scripts/verify-workspace.sh` clean; independent code review complete; zero overlapping-writer/stale-base defects. | Does NOT claim integrated E2E runtime, installed bundle parity, ~400h scale, or retrieval accuracy. |
| **2. `RC02_GENERATED_QUALIFIED`** | `P-F2` end-to-end generated-fixture Python↔Swift subprocess matrix + `SWARM-Q1..Q4` generated fault-injection shards pass in isolated `/tmp` (stale `owner.sock`, `HEALTH < 100ms`, `worker_exited`, `1200B` TR error, `.DS_Store` `COMPLETE`, 2-segment MOV `.readyToPlay` seek, `INTERRUPTED_UNCERTAIN` reconcile, `O(S)` hashing, rollback `delivery_pins`, `VIP Discovery` window title & AX check). | Does NOT claim real EG2/MPS model behavior, real media codec coverage, or >17m clip scale. |
| **3. `RC02_OPERATIONAL_CANDIDATE`** | Versioned runtime release built via `build_release.py`, `VIPDesktop.app` assembled cleanly via `build_app.sh` (`CFBundleName="VIP Discovery"`, `codesign --verify --deep --strict` pass), `activate_release` + `rollback_release` verified against `delivery_pins`, and separate operational canary grant issued. | Does NOT claim live Owner acceptance or ~400h coverage. |
| **4. `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED`** | Witnessed single-owner personal local canary (`Level 1` on authorized local `<VIP_WORKSPACE>` media with real EG2 MPS): full `H0` Desktop journey + concurrent `personal-mcp` parity, clean restart (`Cmd+Q` zero orphans), documented retained limitations (`B003` native SIGKILL edge, `C002`/`C010` 512-frame/1 GiB cap, ad-hoc signing, `RCS-18` quality `NOT_OBSERVED`), and explicit Principal Architect + Owner sign-off. | Does NOT claim ~400h archive scale or measured EN/TR retrieval quality (`RCS-18`). |
| **5. `ARCHIVE_SCALE_QUALIFIED`** | Post-RC02 `RCS-16` streaming/manifest-v2 landed AND `RCS-17` Levels 3–6 empirically `MEASURED` through ~400 hours (zero extrapolation from small fixtures) with all memory, MPS, disk, SQLite, warm-query p95, and adversarial recovery gates green. | Separate post-RC02 milestone; never conflated with RC02 acceptance. |
