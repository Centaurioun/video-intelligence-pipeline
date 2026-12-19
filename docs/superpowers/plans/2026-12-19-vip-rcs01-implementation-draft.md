# VIP-RCS-01 Provisional Implementation Plan (Waves A–G)

**Status:** **`PROPOSED — PRINCIPAL ARCHITECT APPROVAL PENDING`** *(Phase 0.5 Reconciled against Candidate 05 under `VIP-RUL-455`)*

> **For agentic workers:** REQUIRED SUB-SKILL: Per `AGENTS.md` Rule 5, use `dispatching-parallel-agents` across strictly disjoint wave packets, `test-driven-development` for behavior changes, `systematic-debugging` for failures, `verification-before-completion` before any completion claim, and `executing-plans` for single-session serial packets — **only after explicit Principal Architect approval, `P-00` baseline integration, `Contracts C1–C5` freeze, and per-wave release authorization**. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver VIP Discovery RC02 by integrating signed Candidate 05 (`2d4938e75a7395f9f771ceec457f5b8a61f4caa2` / tree `4d1e1e94f8efb5cedcd43506d67cb08c7ad1fe12`) as **`P-00`**, closing all P1/required safety, IPC/ownership, hashing-performance, and playback defects (`RCS-01`..`RCS-09`, `RCS-11`, `RCS-15`, `RCS-12`/`13` subset, `RCS-14` ad-hoc signing), unifying the Figma/UI-04 native macOS product shell (`RCS-10`) over Candidate 05's accepted layout/state primitives, and closing `UIR-R01`..`UIR-R06` (`UIR-R07`..`R09` and `UIR-DEV-001`..`002` preserved for `SWARM-Q5` / `RCS-17`), while cleanly isolating Post-RC02 scale refactoring (`RCS-16`), Levels 0–6 ~400h qualification (`RCS-17`), and bilingual retrieval quality evaluation (`RCS-18`).

**Architecture:** One shared local `DeliveryService` + unified `BridgeServer` (explicit `personal_workspace` / `personal_preview_service` seam backing `CollectionStore`, `PersonalPreviewAdapter` 256 MiB `preview-cache`, `library_catalog`/`media_catalog`, 17-field `HitKey` `library_search` hit acceptance, and structured `error_code` allowlist, without constructing `DesktopWorkspace(object(), ...)`) serves both the unified 5-tab `DiscoveryView` SwiftUI app (`"VIP Discovery"`, reusing Candidate 05's `PersonalDiscoveryState`, `PersonalStatusObservation`, `personalLibraryErrorMessage`, `generatedQualificationFixture(in:)`, and `#if !DEBUG` fail-closed routing) and headless `personal-mcp` over a single sequence-framed, abort-pipe-capable, lock-verified `PersonalModelController` / `WorkerGuardian` / MPS `production_worker`. Every concurrent packet in Waves A–F owns a strictly disjoint file set, with zero duplicate Teamwork vs. Boost ownership.

**Tech Stack:** Python `3.13.18` (`arm64`, `pytest 8.3.3`, `numpy`, `pillow`, `sqlite3`, `mcp 2.3.0`), Apple Swift `6.4.4` (`/usr/bin/swift` / `xcrun swift`, SwiftPM `.macOS(.v14)` SwiftUI + `AVFoundation`/`AVKit` + `AppKit`), `/opt/homebrew/bin/{ffmpeg,ffprobe}` `9.0.2`.

**Governing Specifications:** `docs/superpowers/specs/2026-12-19-vip-rcs01-design.md` (Phase 0 + Phase 0.5 revised `Contracts C1–C5`) and `docs/agent-runs/2026-12-19-antigravity-vip-rcs01/CANDIDATE_05_RECONCILIATION.md`.
*(Phase 0 baseline note: Original Wave A–G draft prepared against `d63a8e726186c6ef757916504238bc42a481596e` is preserved and amended below via `P-00` and Phase 0.5 contract/task reconciliation; no Phase 0 historical decisions are discarded.)*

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

### 0.2 Step 0 (`P-00`) & Waves A–G Disjoint File-Ownership Matrix (Zero Concurrent Overlapping Writers)

| Wave | Packet ID | `RCS` / `UI` / `Boost` Mapping | Depends On | Exclusive File Ownership (Strictly Disjoint Within Wave) |
|---|---|---|---|---|
| **Step 0** *(Pre-Wave-A)* | **`P-00`** | Signed Candidate 05 Baseline Integration (`2d4938e` / `4d1e1e94`) | Principal Architect Approval | `apps/macos/VIPDesktop/Sources/{LibraryWorkspaceViews,PersonalDiscoveryHitView,PersonalDiscoveryState,PersonalLibraryManagement,VIPDesktopApp}.swift`, `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalDiscoveryStateTests.swift` |
| **Wave A** *(5 parallel)* | **`P-A1`** | `RCS-02` | `P-00`, Freeze `C4` | `scripts/vip_runtime/launchers/vip-runtime.sh`, `scripts/vip_runtime/runtime_release.py` (`verify_release_startup`), `tests/scripts/test_vip_runtime_resolver.py` |
| **Wave A** | **`P-A2`** *(BOOST-01)* | `RCS-03` (`seq` + atomic bind) | `P-00`, Freeze `C1` | `src/vip_fvs/personal_model_guardian.py`, `src/vip_fvs/personal_model_controller.py`, `tests/vip_fvs/unit/test_personal_model_guardian.py`, `tests/vip_fvs/unit/test_personal_model_controller.py` |
| **Wave A** | **`P-A3`** *(BOOST-02)* | `RCS-01` core + `RCS-08` `decode_windows` | `P-00`, Freeze `C1`, `C4` | `src/vip_fvs/personal_model_ipc.py`, `src/vip_fvs/personal_model_client.py`, `src/vip_fvs/personal_production.py`, `tests/vip_fvs/unit/test_personal_model_client.py`, `tests/vip_fvs/unit/test_personal_production.py` |
| **Wave A** | **`P-A4`** | `RCS-09` (`UI-P4`, `UIR-R04` playback) | `P-00`, Freeze `C5` | `apps/macos/VIPDesktop/Sources/PlaybackController.swift` *(new)*, `PersonalLibraryManagement.swift` (`play(_:)` lines 172–209 in `286`-line C05 file only), `PersonalLocalDiscoveryModel.swift`, `PersonalLibraryManagementTests.swift`, `PersonalLocalDiscoveryTests.swift` |
| **Wave A** | **`P-B4`** | `RCS-10` (`UI-P3` Swift transport/DTOs) | `P-00`, Freeze `C3`, `C5` | `apps/macos/VIPDesktop/Sources/BridgeContracts.swift` (`library_reconcile`, `library_catalog`), `BridgeTransport.swift`, `BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift` |
| **Wave B** *(3 parallel)* | **`P-B1`** *(BOOST-01 Cont.)* | `RCS-03` (`B012`) + `RCS-04` + `RCS-05` + `RCS-08` playback (`stage`) | `P-A2`, `P-A3` | `src/vip_fvs/personal_model_controller.py` (`HEALTH`, cancel), `src/vip_fvs/personal_model_guardian.py` (init stop, `_abort_recv`/`_abort_send`, `_active_meta_lock`, `abort_active`), `src/vip_fvs/personal_delivery.py` (`ensure_owner`, `launch`, `resolve_playback(..., stage=...)`), `tests/vip_fvs/unit/test_personal_delivery_recovery.py` *(new)* |
| **Wave B** | **`P-B2`** *(BOOST-04)* | `RCS-06` (`mps_lock_path` & `delivery_pins`) | `P-A1` | `scripts/vip_runtime/runtime_release.py` (`activate`/`rollback`), `scripts/vip_runtime/launch.py`, `tests/scripts/test_vip_runtime_activation.py` *(new, preserving `test_vip_runtime_resolver.py` & `test_vip_runtime_build_release.py` compatibility)* |
| **Wave B** | **`P-B3`** | `RCS-15` + `RCS-07` (`C001`, `A004`, `C007`) | `P-A3` | `src/vip_fvs/personal_library_inventory.py`, `src/vip_fvs/personal_library_generation.py`, `src/vip_fvs/personal_library_indexing.py`, `tests/vip_fvs/unit/test_personal_library_inventory.py`, `tests/vip_fvs/unit/test_personal_library_indexing.py` |
| **Wave C** *(3 parallel)* | **`P-C1`** | `RCS-11` (`B005` + `CANCELLING`->`CANCELLED`) | `P-B1` | `src/vip_fvs/personal_library_jobs.py`, `tests/vip_fvs/unit/test_personal_library_jobs.py` |
| **Wave C** | **`P-C2`** | `RCS-10` (`UI-P1`) + `RCS-01`/`07`/`12` (`UIR-R06`) | `P-A3`, `P-B3` | `src/vip_fvs/personal_library_publication.py`, `src/vip_fvs/personal_library_management.py`, `src/vip_fvs/bridge.py`, `tests/vip_fvs/unit/test_personal_library_management.py`, `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` *(new)* |
| **Wave C** | **`P-C3`** | `RCS-12` (MCP & Registry) | Freeze `C1`, `C4` | `src/vip_fvs/mcp_server.py`, `src/vip_fvs/personal_library_registry.py`, `tests/vip_fvs/unit/test_personal_local_mcp_hardening.py` *(new)* |
| **Wave D** *(2 parallel)* | **`P-D1`** | `RCS-10` (`UI-P2`) + `RCS-11` wire (`UIR-R01`, `UIR-R02`) | `P-B1`, `P-C1`, `P-C2` | `src/vip_fvs/personal_delivery.py`, `src/vip_fvs/personal_preview_adapter.py` *(new)*, `src/vip_fvs/personal_production.py` (preview retention hook), `tests/vip_fvs/integration/test_personal_library_generated.py` |
| **Wave D** | **`P-D2`** | `RCS-13` (`B013` concurrent + abort-pipe stress) | `P-B1`, `P-C1` | `tests/vip_fvs/unit/test_personal_model_guardian_concurrent.py` *(new)* |
| **Wave E** *(1 Swift owner)* | **`P-E1`** *(BOOST-03)* | `RCS-10` (`UI-P5`, `UIR-R01/02/03/06`) | `P-A4`, `P-B4`, `P-D1` | `apps/macos/VIPDesktop/Sources/{VIPDesktopApp,PersonalLibraryManagement,LibraryWorkspaceViews,PersonalDiscoveryState,PersonalDiscoveryHitView,PersonalLocalDiscoveryViews,WorkspacePresentation,MediaPresentationState,MediaPresentationViews}.swift`, `Tests/VIPDesktopTests/{MediaWorkspaceIntegrationTests,WorkspacePresentationTests,PersonalDiscoveryStateTests}.swift` |
| **Wave F** *(2 sequenced/parallel)* | **`P-F1`** | `RCS-10`/`14` (`UI-P6`, `UIR-R03` Release build) | `P-E1`, `P-B2` | `apps/macos/VIPDesktop/Resources/Info.plist`, `apps/macos/VIPDesktop/build_app.sh`, `tests/scripts/test_vip_generated_release.py` |
| **Wave F** | **`P-F2`** | RC02 E2E Generated Qual (incl. C05 `ACT-UI01–14`) | `P-F1`, `P-D1`, `P-D2` | `tests/vip_fvs/integration/test_rc02_end_to_end_generated.py` *(new)* |
| **Wave G** *(Held Post-RC02)* | **`P-G1`..`P-G4`** | `RCS-16`..`RCS-19` | RC02 Accepted + Separate Auth | Post-RC02 scale streaming (`RCS-16`), Levels 0–6 (`RCS-17`), EN/TR eval (`RCS-18`), optional CI hygiene (`RCS-19`) |

*(Zero-Overlap Rule for Boost vs. Teamwork: `BOOST-01` maps to `P-A2` + `P-B1`; `BOOST-02` maps strictly to `P-A3` in Wave A so `P-B1` owns `personal_delivery.py` exclusively in Wave B; `BOOST-03` maps to `P-E1` in Wave E; `BOOST-04` maps to `P-B2` in Wave B. `P-B4` runs concurrently in Wave A because its Swift files are strictly disjoint from `P-A1`..`P-A4`.)*

---

## Step 0 (Pre-Wave-A) — Signed Candidate 05 Baseline Integration

### Packet `P-00`: Integrate Signed Candidate 05 Implementation Tree (`2d4938e7` / `4d1e1e94`)
- **Files (6 exact Swift paths from implementation tree `4d1e1e94f8efb5cedcd43506d67cb08c7ad1fe12`):**
  - Modify: `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift`
  - Create: `apps/macos/VIPDesktop/Sources/PersonalDiscoveryHitView.swift`
  - Create: `apps/macos/VIPDesktop/Sources/PersonalDiscoveryState.swift`
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift`
  - Modify: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`
  - Create: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalDiscoveryStateTests.swift`
- **Source Provenance:** Signed local checkpoint `2d4938e75a7395f9f771ceec457f5b8a61f4caa2` on `codex/vip-ui-05-signed` (common operational ancestor `d63a8e726186c6ef757916504238bc42a481596e`; implementation tree `4d1e1e94f8efb5cedcd43506d67cb08c7ad1fe12`; signed executable SHA-256 `594877e616925b9d9a5238ac594877e61673f586c0fed601a8fdbda60715ac2c82`).
- **Dependencies:** Principal Architect approval of Option A and revised `Contracts C1–C5`.
- **Risk:** Low (0 Python/runtime/`BridgeContracts`/`BridgeTransport` overlaps) | **Rollback:** Single-step `git revert <P-00-sha>` cleanly restores `d63a8e726186c6ef757916504238bc42a481596e`. | **Required Auth:** Principal Architect `P-00` + Wave A release. | **Non-Goals:** Mutating `codex/vip-ui-05-signed`, `codex/vip-operational-delivery-20261219`, or `antigravity/vip-reliability-correctness-scale-20261219`; cherry-picking Candidate 05's 7 run-local doc files into the RC02 implementation commit.

- [ ] **Step 1 (BRANCH & APPLY):** From operational ancestor `d63a8e726186c6ef757916504238bc42a481596e`, create dedicated RC02 implementation branch `antigravity/vip-rc02-implementation-20261220`, verify `git verify-commit 2d4938e75a7395f9f771ceec457f5b8a61f4caa2`, and apply the 6 exact paths from `4d1e1e94f8efb5cedcd43506d67cb08c7ad1fe12` (`git checkout 4d1e1e94f8efb5cedcd43506d67cb08c7ad1fe12 -- apps/macos/VIPDesktop/...`) in a single signed commit citing `2d4938e7` / `4d1e1e94` and `594877e6...`.
- [ ] **Step 2 (VERIFY SWIFT BASELINE):** Run:
  ```sh
  /usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch
  /usr/bin/swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch -c release
  ```
  Expected: `355 passed, 7 skipped` (0 failures) and Release binary build succeeds.
- [ ] **Step 3 (FREEZE & UNLOCK WAVE A):** Record the `P-00` head SHA and frozen `Contracts C1–C5` digest in `CAMPAIGN_LEDGER.md`, then immediately dispatch all 5 Wave A packets (`P-A1`, `P-A2`, `P-A3`, `P-A4`, `P-B4`).

---

## Wave A — Foundation Safety, IPC Framing, Playback Core & Swift Transport

### Packet `P-A1`: Runtime Launcher Env Isolation & Origin Probe (`RCS-02`)
- **Files:**
  - Modify: `scripts/vip_runtime/launchers/vip-runtime.sh:31-35`
  - Modify: `scripts/vip_runtime/runtime_release.py:355-412` (`verify_release_startup`)
  - Test: `tests/scripts/test_vip_runtime_resolver.py`
- **Dependencies & Frozen Contracts:** `P-00`, Freeze `Contract C4` (`RCS-02`).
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

### Packet `P-A2`: Guardian–Controller IPC Framing & Atomic Socket Bind (`RCS-03` / `BOOST-01`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_guardian.py:236-456, 588-660`
  - Modify: `src/vip_fvs/personal_model_controller.py:230-260`
  - Test: `tests/vip_fvs/unit/test_personal_model_guardian.py`
  - Test: `tests/vip_fvs/unit/test_personal_model_controller.py`
- **Dependencies & Frozen Contracts:** `P-00`, Freeze `Contract C1` (`RCS-03`).
- **Risk:** Medium | **Rollback:** Revert `personal_model_guardian.py` / `personal_model_controller.py` commit | **Required Auth:** Wave A release | **Non-Goals:** `Operation.HEALTH` fast path, abort-pipe cancel propagation, & stale `owner.sock` unlink (`P-B1`).

- [ ] **Step 1 (RED): Add idle `worker_exited` desync, late post-timeout `seq` reply, & atomic bind tests**
  ```python
  def test_idle_worker_exit_and_late_timeout_reply_do_not_desync_restart_or_request(tmp_path):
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
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/unit/test_personal_model_guardian.py tests/vip_fvs/unit/test_personal_model_controller.py -v` -> Expected: **FAIL** (`restart()` receives stale `WORKER_UNAVAILABLE` or late `WORKER_REQUEST_TIMEOUT` from prior pipe frame).

- [ ] **Step 2 (GREEN): Add monotonic `seq` correlation, unsolicited `worker_exited` drain, & single-flight `restart()` in `WorkerGuardian`/`_guardian_main`/`FairRequestScheduler`, plus atomic temp-socket bind in `PersonalModelController`**
  - In `personal_model_guardian.py`: add `self._seq: int = 0` incremented under `self._operation_lock` for `"request"`, `"restart"`, and `"close"`. In `_guardian_main`, echo `"seq": command.get("seq")` on every command reply (`ready`, `result`, `stopped`, `error` — including late `WORKER_REQUEST_TIMEOUT` at `:434` and `WORKER_UNAVAILABLE` at `:399, :442`), and emit `"seq": None` for unsolicited `"worker_exited"` notices (`:341`) and startup progress.
  - In `WorkerGuardian._receive(timeout, *, expected_seq: int)`: loop against a single monotonic deadline; any frame with `seq is None` and `kind == "worker_exited"` updates `self._state = "FAILED_WORKER_UNAVAILABLE"` and keeps polling for the synchronous `seq == expected_seq` reply (EOF raises `GUARDIAN_UNAVAILABLE`); discard any stale frame where `isinstance(msg_seq, int) and msg_seq != expected_seq`; before sending `"restart"` (`:645`), non-blockingly drain `self._connection.poll(0)` to clear queued `worker_exited` or stale-`seq` frames.
  - In `FairRequestScheduler._run()` (`personal_model_controller.py:213-218`): catch `GuardianError` when `self._guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE"` (`WORKER_EXITED`, `WORKER_UNAVAILABLE`, `WORKER_REQUEST_TIMEOUT`, `GUARDIAN_RESPONSE_TIMEOUT`, `WORKER_RSS_THRESHOLD_EXCEEDED`, `WORKER_REQUEST_CANCELED`) and invoke at most **one** bounded `self._guardian.restart(timeout=...)` before admitting the next queued request—never replaying the failed request.
  - In `PersonalModelController.__init__` (`:236-249`): preserve pre-bind `if self.path.exists() or self.path.is_symlink(): raise FileExistsError("SOCKET_PATH_ALREADY_EXISTS")`, bind short sibling `tmp_sock = self.path.parent / f".o{uuid.uuid4().hex[:4]}"` (`6` chars < `len("owner.sock")`, verifying `len(os.fsencode(tmp_sock)) <= 103` and `len(os.fsencode(self.path)) <= 103`), `os.chmod(tmp_sock, 0o600)`, `self._server.listen(16)`, `self._endpoint = tmp_sock.lstat()`, and atomically `os.replace(tmp_sock, self.path)` (cleaning `tmp_sock` on failure).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_model_guardian.py tests/vip_fvs/unit/test_personal_model_controller.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Zero `seq` desynchronization after idle worker exit or late post-timeout IPC reply; `owner.sock` never appears on disk before `chmod(0o600)` and `listen(16)`.

---

### Packet `P-A3`: Query UTF-8 Client/Worker Resilience & Decode Boundary (`RCS-01` core + `RCS-08` `decode_windows` / `BOOST-02`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_ipc.py:26, 206-207`
  - Modify: `src/vip_fvs/personal_model_client.py:70-121`
  - Modify: `src/vip_fvs/personal_production.py:138-228` (`decode_windows` + shared fd-pinned/private-stage helper), `323-342` (`production_worker`)
  - Test: `tests/vip_fvs/unit/test_personal_model_client.py`
  - Test: `tests/vip_fvs/unit/test_personal_production.py`
- **Dependencies & Frozen Contracts:** `P-00`, Freeze `Contract C1` (`RCS-01`), `Contract C4` (`RCS-08`).
- **Risk:** Medium (Darwin `/dev/fd` + `sandbox-exec` probe inside generated test across MP4 faststart/tail-`moov`, MOV, MKV, WebM) | **Rollback:** Revert commit | **Required Auth:** Wave A release | **Non-Goals:** Changing `personal_library_publication.py` (`P-C2`) or touching `personal_delivery.py` (`P-B1` owns `resolve_playback` in Wave B so `BOOST-02` and `P-B1` never overlap).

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

- [ ] **Step 2 (GREEN): Implement typed client error mapping, non-fatal `production_worker` `ValueError` handling, and descriptor-pinned `decode_windows` + shared private-stage helper**
  - In `personal_model_ipc.py`: raise `ValueError("PERSONAL_MODEL_TEXT_TOO_LONG")` when `len(item.encode("utf-8", "strict")) > MAX_TEXT_BYTES`.
  - In `personal_model_client.py._exchange`: move `Request(...)` creation inside the `try:` block and map `ValueError` carrying `"PERSONAL_MODEL_TEXT_TOO_LONG"` to `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")`.
  - In `personal_production.py:333-340` (`production_worker`): catch `ValueError as exc` from `infer(model, request)` (before generic `Exception`), emit `connection.send({"kind": "error", "code": str(exc) or "PRODUCTION_INVALID_INPUT"})` and `continue` (keeping resident worker `READY`), while non-`ValueError` runtime/MPS errors remain fatal.
  - In `personal_production.py:138-228` (`decode_windows` + reusable fd-pinning helper for `P-B1` `resolve_playback`): open `entry` via `root_fd` (`O_RDONLY | O_DIRECTORY | O_NOFOLLOW` per component) -> leaf `O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, assert `S_ISREG` and capture `before = os.fstat(fd)` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` (**without** enforcing `st_nlink == 1` on user source videos per `VIP-AUD-A004`). Primary path resets `os.lseek(fd, 0, os.SEEK_SET)` and invokes `ffprobe`/`ffmpeg` with `pass_fds=(fd,)` on `/dev/fd/{fd}` + post-exit `os.fstat(fd) == before`. If Darwin `/dev/fd/{fd}` probing fails any supported container format (MP4 faststart/tail-`moov`, MOV, MKV, WebM) under `sandbox-exec`, stream-copy `fd` in 1 MiB chunks with simultaneous SHA-256 verification (`== entry.sha256`) and `os.fstat(fd) == before` check into a `0o700` `st_nlink == 1` private stage temp file inside `stage` (preserving source extension), probe/decode that private stage file, and unlink immediately in `finally:`. Confirm `TimeoutError("DECODE_TIMEOUT")` propagates cleanly.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_model_client.py tests/vip_fvs/unit/test_personal_production.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** 1200B Turkish query yields `PersonalModelExecutionError("PERSONAL_MODEL_TEXT_TOO_LONG")` cleanly; worker survives `ValueError("INVALID_TEXT")`; symlink swap during `decode_windows` fails closed (`SOURCE_REVISION_CHANGED`) while supporting generated MP4/MOV/MKV/WebM under `sandbox-exec`.

---

### Packet `P-A4`: Native AVKit Multi-Segment Playback, `.readyToPlay` Seek & Token Guard (`RCS-09` / `UI-P4` / `UIR-R04`)
- **Files:**
  - Create: `apps/macos/VIPDesktop/Sources/PlaybackController.swift`
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:172-209` *(line numbers in `286`-line `P-00`/Candidate 05 file; modifies **only** `play(_:)` to delegate to `PlaybackController` while preserving `presentationState.isCurrentPlayback(library:generation:hit:)` and `library` capture; `P-E1` integrates the remaining view in Wave E)*
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift:117-193`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift`
- **Dependencies & Frozen Contracts:** `P-00`, Freeze `Contract C5` (`RCS-09`, `UIR-R04`).
- **Risk:** Low-Medium | **Rollback:** Revert Swift playback commit | **Required Auth:** Wave A release | **Non-Goals:** Changing `VIPDesktopApp.swift` navigation shell or `PersonalDiscoveryState.swift` (`P-E1`).

- [ ] **Step 1 (RED): Add Swift tests for multi-segment `AVMutableComposition` MOV, `.readyToPlay` readiness, stale `playbackToken` cancellation, `PlaybackPresentationOwner` single-player invariant (`UIR-R04`), and `binding_eligible == false`**
  ```swift
  func testPlaybackTokenInvalidatedAcrossAsyncBoundaryPreventsPlayback() async { ... }
  func testMultiSegmentCompositionTargetTimeResolvesWithoutRejectingMultipleSegments() async throws { ... }
  func testPlaybackPresentationOwnerRetainsSingleActiveAVPlayerAcrossReTriggers() async throws { ... }
  ```
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "PersonalLibraryManagementTests|PersonalLocalDiscoveryTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN): Implement `PlaybackController.swift` (`PlaybackPresentationOwner`) and wire `PersonalLibraryManagement.swift:172-209` + `PersonalLocalDiscoveryModel.swift`**
  - In `PlaybackController.swift`: expose `PlaybackPresentationOwner` (owning the single active `AVPlayer?`, `activePlaybackToken: UInt64`, and `invalidate()`) so re-triggering playback on the same or different hit never leaves >1 active internal `AVPlayer` (`UIR-R04`). Resolve non-empty `AVAssetTrackSegment`s (`guard !segments.isEmpty`, replacing `guard segments.count == 1`), map `offset` into the matching segment `timeMapping.target` range (bounded by `segments.first!.timeMapping.target.start ..< CMTimeRangeGetEnd(segments.last!.timeMapping.target)`), create `AVPlayerItem(asset: asset)`, await `item.status == .readyToPlay` via KVO/async stream (failing on `.failed` or 10s timeout), verify monotonic `currentToken == capturedToken && !Task.isCancelled` both before and after `await next.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)`, and only then install `AVPlayer` and call `play()`.
  - In `PersonalLibraryManagement.swift:172-209`: preserve Candidate 05's captured `library` and `guard presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit)` checks, enforce `guard hit.binding_eligible`, and delegate playback preparation/token management to `PlaybackController`.
  - In `PersonalLocalDiscoveryModel.swift`: enforce `guard hit.binding_eligible` before playback, pause/clear existing `player` via `PlaybackController` before `await`, and check monotonic `playbackToken`.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "PersonalLibraryManagementTests|PersonalLocalDiscoveryTests"` -> Expected: **PASS**.
- **Acceptance Criteria:** 2-segment `AVMutableComposition` MOV plays and seeks after `.readyToPlay`; `onDisappear` and re-trigger `playbackToken` invalidation prevents zombie playback and enforces single active `AVPlayer` (`UIR-R04`); Candidate 05's `isCurrentPlayback` guard stays green.

---

### Packet `P-B4` *(Moved to Wave A)*: Swift Bridge Error Envelope, Stderr Ring & Env Forwarding (`RCS-10` / `UI-P3`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Sources/BridgeContracts.swift:3-148` (add `.library_reconcile`, `.library_catalog`, and optional `error_code` / `BridgeResponseContract` alignment)
  - Modify: `apps/macos/VIPDesktop/Sources/BridgeTransport.swift:249-260`
  - Modify / Create: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`, `BridgeProcessQualificationTests.swift`
- **Dependencies & Frozen Contracts:** `P-00`, Freeze `Contracts C3, C5`. *(Zero file overlap with `P-A1`..`P-A4`, enabling 5-way Wave A parallelism.)*
- **Risk:** Low | **Rollback:** Revert Swift transport/contracts commit | **Required Auth:** Wave A release | **Non-Goals:** Changing 65,536-byte NDJSON cap or modifying `PersonalLibraryManagement.swift` (`P-E1`).

- [ ] **Step 1 (RED): Add Swift tests for `library_reconcile`/`library_catalog` contract validation, `BridgeResponseContract` top-level `error_code` + inner `result` alignment, `>64 KiB` child stderr tail capture (last 8 KiB retained), and clean `TMPDIR` forwarding**
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "BridgeEnvelopeTests|BridgeProcessQualificationTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `BridgeContracts.swift`: add `case library_reconcile` (`allowedArguments` & `requiredArguments`: `["library_id", "job_id"]`, `successPayloadGroups`: `[["job_id": .string, "state": .string]]`) AND `case library_catalog` (`allowedArguments`: `["library_id", "filter", "limit", "offset"]`, `requiredArguments`: `["library_id"]`, `successPayloadGroups`: `[["items": .array, "declared_count": .integer, "coverage_state": .string, "filtered_count": .integer, "limit": .integer, "offset": .integer, "next_offset": .nullableInteger]]`), plus `BridgeResponseContract.validate` support for both `BridgeServer._error` (`result == nil`, top-level `error_code`) and inner `{"status": "ERROR", "error_code": ...}` envelopes.
  - `BridgeTransport.swift`: capture bounded 8 KiB redacted stderr tail ring buffer inside `ProcessBridgeChildController` (`recentStderrSummary()` exposed on `BridgeChildSession`), and forward validated user-owned short `TMPDIR` in launch environment (`VIP-AUD-D007`, `D009`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "BridgeEnvelopeTests|BridgeProcessQualificationTests"` -> Expected: **PASS**.
- **Acceptance Criteria:** Bounded 8 KiB stderr tail preserved across >64 KiB bursts; `library_reconcile` and `library_catalog` contracts validated cleanly; both top-level and nested error envelopes pass contract validation.

---

## Wave B — Owner Lifecycle Recovery, Release Parity & Inventory/Hashing

### Packet `P-B1` *(BOOST-01 Cont.)*: Launch Readiness (`RCS-03`/`B012`), Stale `owner.sock` Cleanup, `HEALTH` Fast Path, Out-of-Band Abort Pipe & `resolve_playback` TOCTOU (`RCS-03`, `RCS-04`, `RCS-05`, `RCS-08`)
- **Files:**
  - Modify: `src/vip_fvs/personal_model_controller.py:54-141, 175-226, 275-290` (`HEALTH` fast path preserving `RELEASE_MISMATCH` / `CONTROLLER_DRAINING` + active/queued `client_id` snapshot; `cancel()`/`disconnect()` invoking `guardian.abort_active`)
  - Modify: `src/vip_fvs/personal_model_guardian.py:405-425, 493-505, 542-547` (`_emergency_stop_token.request_stop()` on init timeout; lock-free `_active_meta_lock` + out-of-band `_abort_recv`/`_abort_send` pipe + `abort_active(request_id)` coordinated with `P-A2`'s `seq`)
  - Modify: `src/vip_fvs/personal_delivery.py:165-185, 215-220, 265-275` (`ensure_owner`, `launch`, `resolve_playback(..., stage=...)` consuming `P-A3`'s fd-pinning/private-stage helper)
  - Create: `tests/vip_fvs/unit/test_personal_delivery_recovery.py`
- **Dependencies:** `P-A2`, `P-A3`. Frozen Contracts: `C1`, `C4`.
- **Risk:** Medium | **Rollback:** Revert Wave B `P-B1` commit | **Required Auth:** Wave B release | **Non-Goals:** `INTERRUPTED_UNCERTAIN` job state transitions (`P-C1`), `CollectionStore` / `PersonalPreviewAdapter` wiring (`P-D1`).

- [ ] **Step 1 (RED): Write tests for stale `owner.sock` cleanup vs orphan busy refusal (including clean `FileNotFoundError` handling when `actual-pilot-mps.lock` does not yet exist), `HEALTH < 100ms` under blocked inference (preserving `RELEASE_MISMATCH`/`CONTROLLER_DRAINING` + `client_id` snapshot), active cancel abort emitting `WORKER_REQUEST_CANCELED` only after confirmed worker exit, and `resolve_playback(..., stage=...)` symlink-swap refusal & hardlinked media allowance**
  ```python
  def test_ensure_owner_cleans_dead_sock_when_mps_lock_free_or_absent_and_refuses_when_lock_held(tmp_path): ...
  def test_health_bypasses_blocked_inference_queue_and_preserves_release_and_draining_guards(): ...
  def test_abort_active_emits_worker_request_canceled_only_after_worker_exit(): ...
  def test_resolve_playback_pins_fd_and_supports_stage_fallback_without_rejecting_hardlinks(tmp_path): ...
  ```
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/unit/test_personal_delivery_recovery.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `PersonalModelController._client()` (`:275-290`): handle `Operation.HEALTH` directly without entering `scheduler._order` FIFO, **preserving** `request.release != self._release` (`ResponseStatus.REFUSED, "RELEASE_MISMATCH"`) and `self._closed.is_set()` (`ResponseStatus.REFUSED, "CONTROLLER_DRAINING"`) from `FairRequestScheduler.submit():51-68` before checking `guardian.guardian_alive and guardian.lifecycle == "READY"`, and returning active/queued `client_id` snapshot in `HEALTH` result for `C2` reconciliation.
  - `WorkerGuardian` + `FairRequestScheduler`: **never acquire `WorkerGuardian._operation_lock`** inside `cancel()`/`disconnect()`. Instead, `WorkerGuardian` tracks `(active_seq, active_request_id)` under a dedicated metadata lock (`_active_meta_lock`), owns a one-way **out-of-band abort pipe** (`_abort_recv, _abort_send = context.Pipe(duplex=False)`) guarded by `_abort_send_lock`, and exposes `abort_active(request_id: str) -> bool` (looking up `active_seq` when `active_request_id == request_id` and sending `{"seq": active_seq}`). `FairRequestScheduler.cancel()`/`disconnect()` marks `pending.canceled = True` (suppressing result delivery, returning prompt `REFUSED, "CANCELED"` ack) and calls `self._guardian.abort_active(pending.request.request_id)` on active `EMBED_VIDEOS`. `_guardian_main` drains stale `_abort_recv` frames at request start, polls `_abort_recv` inside its 50ms loop (`:405-425`) matching active `seq`, grants bounded grace (`2.0s` or remaining timeout), calls `stop_owned_worker()` (`close` -> `SIGTERM` -> `SIGKILL` -> `waitpid`), and emits `{"kind": "error", "seq": seq, "code": "WORKER_REQUEST_CANCELED"}` **only after `not process.is_alive()`** (otherwise `"WORKER_REAP_UNCONFIRMED"` + `retain_owner_until_worker_exit()`). Add `"WORKER_REQUEST_CANCELED"` to `WorkerGuardian.request()`'s `FAILED_WORKER_UNAVAILABLE` set (`:625-629`) so `FairRequestScheduler._run()` triggers single-flight `guardian.restart()`. In `WorkerGuardian.__init__` timeout (`:542-547`), call `self._emergency_stop_token.request_stop()` before `_reap_startup_failure()`.
  - `ensure_owner()` (`personal_delivery.py:215-220`): under `WriterLock.blocking_exclusive(state / "startup.lock")`, reject symlink `owner.sock` (`OWNER_SOCKET_INVALID`); assert `S_ISSOCK` and `st_uid == os.getuid()`; probe `connect()`. On `ConnectionRefusedError`, probe `actual-pilot-mps.lock` via `O_RDONLY | O_NOFOLLOW` + `fcntl.flock(LOCK_EX | LOCK_NB)`: handle **`FileNotFoundError`** cleanly as unlocked (failing closed on `ELOOP`/non-regular/`st_uid != os.getuid()`); on `BlockingIOError`, raise `RuntimeError("OWNER_ORPHAN_LOCK_BUSY")` without unlinking; if acquired, release & close fd, unlink stale `owner.sock`, and call `spawn()`. In `launch()`, wait until `process.poll() is not None` OR `connect()` succeeds (never `.exists()`).
  - `resolve_playback(root, occurrence, revision, window, *, stage: Path | None = None)` (`personal_delivery.py:165-185`): remove `scan_inventory(root)` (`C005`); delegate fd-pinning and optional `stage` copy fallback (`0o700`, `st_nlink == 1` only on private stage file, NOT user media) to `P-A3`'s `personal_production` helper for `ffprobe`, assert pre/post `os.fstat(fd)` stability, and run `verify_source_revision(root, entry)` only on that single entry (`RCS-07` + `RCS-08`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_delivery_recovery.py tests/vip_fvs/unit/test_personal_model_controller.py tests/vip_fvs/unit/test_personal_model_guardian.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Stale `owner.sock` auto-recovers when MPS lock is free or absent and fails closed when orphan holds lock; `HEALTH` replies `< 100ms` during blocked `EMBED_VIDEOS` while preserving release/drain checks; `abort_active` confirms worker exit before `WORKER_REQUEST_CANCELED`; `resolve_playback(..., stage=...)` performs `O(1 file)` descriptor-pinned verification.

---

### Packet `P-B2` *(BOOST-04)*: Release Activation/Rollback Lock Guard, `delivery_pins` Sync & Tool Pinning (`RCS-06`)
- **Files:**
  - Modify: `scripts/vip_runtime/runtime_release.py:103-167, 259, 285-286, 414-479`
  - Modify: `scripts/vip_runtime/launch.py:26-34`
  - Create: `tests/scripts/test_vip_runtime_activation.py` *(new, isolating `mps_lock_path` & `delivery_pins` activation/rollback checks while preserving `tests/scripts/test_vip_runtime_resolver.py` & `tests/scripts/test_vip_runtime_build_release.py` compatibility)*
- **Dependencies:** `P-A1`. Frozen Contract: `C4`.
- **Risk:** Low-Medium | **Rollback:** Revert `runtime_release.py`/`launch.py` commit | **Required Auth:** Wave B release | **Non-Goals:** Merging `vip04-mcp.lock` transitive pins (`A008` = `NO_IMPLEMENTATION_REQUIRED`) or breaking existing `activate_release(tmp_path, ...)` / 2-arg `rollback_release(tmp_path, "r1")` callers in `test_vip_runtime_resolver.py`.

- [ ] **Step 1 (RED): Add release lock-refusal, `mps_lock_path` isolation, `delivery_pins` parity, and crash-consistent rollback tests in `tests/scripts/test_vip_runtime_activation.py`**
  Run with `GIT_CONFIG_GLOBAL=/dev/null`: `... pytest tests/scripts/test_vip_runtime_activation.py tests/scripts/test_vip_runtime_resolver.py tests/scripts/test_vip_runtime_build_release.py -v` -> Expected: **FAIL** (`rollback_release` fails `verify_delivery()` due to stale `delivery_pins.manifest`, lacks `mps_lock_path` / `owner.sock` lock gate).

- [ ] **Step 2 (GREEN):**
  - Preserve `activate_release(tmp_path, ...)` and 2-arg `rollback_release(tmp_path, "r1")` compatibility in `test_vip_runtime_resolver.py` (no host-home lock leaks when `personal/` and `delivery_pins` are absent): add optional keyword `mps_lock_path: Path | None = None` to `activate_release` and `rollback_release`; probe `mps_lock_path` (defaulting to `resolve_trusted_global_mps_lock_path()` **only** when `mps_lock_path is not None` or `(not generated and (root / "personal").is_dir())`, handling `FileNotFoundError` cleanly as unlocked while failing closed on `ELOOP`/non-regular/`st_uid != getuid()`), acquire workspace lock (`root / "personal" / "startup.lock"` if `personal/` exists else `root / "runtime" / ".activation.lock"`), and refuse live `owner.sock` or busy MPS lock (`RuntimeResolutionError("ACTIVE_OWNER_OR_LOCK_BUSY")`).
  - Inside `rollback_release()` (preserving its 2-arg signature), read `python_executable` from `config/runtime.json` to run `_validate_python()` and `verify_release_startup()`.
  - Atomically write `config/runtime.json.bak` (`fsync` + `os.replace` + dir `fsync`), execute `_replace_current(root, target)` (with dir `fsync`), and—**when `"delivery_pins"` is a `dict` in `config/runtime.json`**—atomically update `delivery_pins["manifest"]` (`fsync` + `os.replace` + dir `fsync`) so mid-update crashes fail closed at `launch.verify_delivery()` and recover idempotently via re-running `rollback_release()`.
  - Fix `_validate_release()` (`A006`): enforce `st_uid == os.getuid()`, `mode & 0o022 == 0`, `st_nlink == 1`, reject nested `release-manifest.json` (`path != release_path / "release-manifest.json"`), and update `resolve_current()` to prefer explicit `config/runtime.json` `ffmpeg_path`/`ffprobe_path` before `PATH` (`D010`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `GIT_CONFIG_GLOBAL=/dev/null ... pytest tests/scripts/test_vip_runtime_activation.py tests/scripts/test_vip_runtime_build_release.py tests/scripts/test_vip_runtime_resolver.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `activate_release` and `rollback_release` refuse active owner/MPS lock, preserve `test_vip_runtime_resolver.py` compatibility, sync `delivery_pins.manifest` atomically when present, and pass `launch.verify_delivery()` immediately after rollback.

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

- [ ] **Step 1 (RED): Write tests asserting `.DS_Store` yields `coverage_state="COMPLETE"`, `asdict(inventory)` strictly emits 3 keys (`{"library_id", "entries", "issues"}`), hard-linked user videos are accepted (no `st_nlink == 1` on user source media), and `execute_video_index_job` performs `O(1)` `fstat` per window (`verify_source_revision` not re-reading full file `5×W` times)**
  Run: `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_library_inventory.py tests/vip_fvs/unit/test_personal_library_indexing.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `personal_library_inventory.py`: keep `InventoryEntry` and `InventorySnapshot` serialized dataclass fields **unchanged** (`asdict(inventory)` in `publish():177` MUST strictly emit `{"library_id", "entries", "issues"}` matching `reopen():134`). Store `_stat_by_path: dict[str, tuple[int, int, int, int, int]]` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` **outside** dataclass fields via `object.__setattr__(snapshot, "_stat_by_path", stat_map)` (read via `getattr(previous, "_stat_by_path", {})`). Do **not** enforce `st_nlink == 1` on user source media (`VIP-AUD-A004`). Include `st_ctime_ns` in `_stable_file_digest` `identity` (`A004`), and reuse `(sha256, source_revision_id)` inside `scan_inventory(root, previous=...)` **only** when `previous` is supplied in-memory and `getattr(previous, "_stat_by_path", {}).get(relative) == current_stat` (keeping full uncached SHA-256 when `previous is None`). Classify `.DS_Store`, `.AppleDouble`, `._*`, `.Spotlight-V100`, `.Trashes`, `Thumbs.db` as `ignored_metadata` (excluded from `issues` / `excluded_occurrences`), while symlinks, unreadable files, and non-video media remain `InventoryIssue`s. Add fast `verify_source_stat(root, entry, expected_stat=...)` (`O_DIRECTORY | O_NOFOLLOW` traversal + leaf `fstat` `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` in `O(1)`).
  - `personal_library_indexing.py`: inside `execute_video_index_job` per-window loops (`180, 204, 222, 249, 269`), call `verify_source_stat(inventory_root, ...)` in `O(1)`, keeping full uncached SHA-256 `verify_source_revision()` in `decode_windows()` and `finish_video_index_job()` pre-seal (`O(S)` total I/O). Preserve `:236`'s `if job_store.get(job_id).state == "RUNNING":` guard so `CANCELLING` lets `PersonalModelExecutionError("WORKER_REQUEST_CANCELED")` propagate cleanly to `P-D1`'s `personal_delivery.py:138-147`.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/unit/test_personal_library_inventory.py tests/vip_fvs/unit/test_personal_library_indexing.py tests/vip_fvs/unit/test_personal_library_generation.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `.DS_Store` folder indexes as `COMPLETE`; `asdict(inventory)` schema remains strictly 3 keys; hard-linked user videos index cleanly; multi-window job performs `O(S)` source hashing while catching mid-job stat/inode/ctime swaps immediately.

---

## Wave C — Job Reconciliation, Publication Cache, Enriched Bridge & MCP Hardening

### Packet `P-C1`: `INTERRUPTED_UNCERTAIN` Reconciliation State Machine & Cancellation Completion (`RCS-11`)
- **Files:**
  - Modify: `src/vip_fvs/personal_library_jobs.py:16-25, 274-281, 333-349`
  - Test: `tests/vip_fvs/unit/test_personal_library_jobs.py`
- **Dependencies:** `P-B1`. Frozen Contract: `C2`.
- **Risk:** Medium | **Rollback:** Revert `personal_library_jobs.py` commit | **Required Auth:** Wave C release | **Non-Goals:** Auto-clearing `INTERRUPTED_UNCERTAIN` on startup.

- [ ] **Step 1 (RED): Write tests asserting `INTERRUPTED_UNCERTAIN` retains `execution_id` (`LIVE_OWNERSHIP_UNCONFIRMED`), blocks `begin_preparation`/`publication_guard`, refuses reconciliation when `lock_free_confirmed=False` or `preparation_lock_free=False`, transitions `INTERRUPTED_UNCERTAIN -> FAILED` (`RECONCILED_AFTER_INTERRUPTION`) preserving `execution_id` and `job_checkpoints` after `PRAGMA quick_check` + `foreign_key_check`, and transitions `CANCELLING -> CANCELLED` via `complete_cancellation` on `WORKER_REQUEST_CANCELED`**
  Run: `... pytest tests/vip_fvs/unit/test_personal_library_jobs.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - Preserve `execution_id = previous_execution` and record `error_code = "LIVE_OWNERSHIP_UNCONFIRMED"` on `"INTERRUPTED_UNCERTAIN"` (`personal_library_jobs.py:274-276`), keeping `"INTERRUPTED_UNCERTAIN": frozenset()` in `_TRANSITIONS`.
  - Add `JobStore.reconcile_interrupted(self, job_id: str, owner: ExecutionOwner | None, *, lock_free_confirmed: bool, preparation_lock_free: bool = True) -> JobRecord`: support both live-healthy-owner verification (from `DeliveryService`, where `run_owner` holds `actual-pilot-mps.lock` and `HEALTH READY` + `preparation.lock` + controller active/queued client snapshot prove non-execution -> `lock_free_confirmed=True`) and offline `flock` verification (when `owner.sock` is absent/`ECONNREFUSED`). Inside `JobStore._transaction()` (`BEGIN IMMEDIATE`): verify `job.state == "INTERRUPTED_UNCERTAIN"`, `lock_free_confirmed is True`, `preparation_lock_free is True`, `reconcile_interrupted_job()` does not show `running=True`, run `PRAGMA quick_check` & `foreign_key_check` + `job_units` integrity check, and update `state='FAILED', error_code='RECONCILED_AFTER_INTERRUPTION'` while retaining `execution_id` and all `job_checkpoints` rows.
  - Ensure `complete_cancellation(key, Terminal())` cleanly transitions `CANCELLING -> CANCELLED` when `owner.inspect()` confirms `running=False` (covering both `IndexingCancelled` at batch boundary and `PersonalModelExecutionError("WORKER_REQUEST_CANCELED")` after confirmed worker reap).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_library_jobs.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `INTERRUPTED_UNCERTAIN` never unblocks automatically; live-owner and offline lock-free reconciliation paths preserve `execution_id` and checkpoints for `library_retry`; `CANCELLING` reaches `CANCELLED` only after confirmed termination.

---

### Packet `P-C2`: Publication Cache, 17-Field `HitKey` Search Attribution, `1024B` Query & Personal-Delivery `BridgeServer` Seam (`RCS-10` `UI-P1` + `RCS-01`/`07`/`12` + `UIR-R06`)
- **Files:**
  - Modify: `src/vip_fvs/personal_library_publication.py:90-292`
  - Modify: `src/vip_fvs/personal_library_management.py:10-118`
  - Modify: `src/vip_fvs/bridge.py:87-105, 200-251, 280-350, 420-430, 633-771`
  - Test: `tests/vip_fvs/unit/test_personal_library_management.py`
  - Create: `tests/vip_fvs/unit/test_personal_library_publication_rcs.py`
- **Dependencies:** `P-A3`, `P-B3`. Frozen Contracts: `C1`, `C2`, `C3`, `C4`.
- **Risk:** Medium | **Rollback:** Revert publication/management/bridge commit | **Required Auth:** Wave C release | **Non-Goals:** Changing `vectors.f32` binary layout (`RCS-16`).

- [ ] **Step 1 (RED): Write tests for: `search()` rejecting `1025B` Turkish query (`LIBRARY_QUERY_TOO_LONG`), `_GENERATION_CACHE` `1×` SHA-256 verification + read-only `_matrix()` cache across 10 searches (failing closed on artifact `fstat` drift), `search()` emitting top-level generation/query metadata + full 17-field `HitKey` attribution (`relative_path`/`source_sha256`/`evidence_class`/`binding_eligible` + exact raw `float` score for `UIR-R06`), `C008` canonical tie-break + `1e-6` norm tolerance, `library_catalog`, `library_reconcile`, `BridgeServer` personal-delivery seam (`personal_workspace` + `personal_preview_service` routing `collection_*`, `media_catalog`/`library_catalog`, `media_status`, `media_manifest`, `media_image`, and staging `library_search` into `_accepted_media_hits` without instantiating `DesktopWorkspace(object(), ...)`), and `BridgeServer._error` allowlist preserving `LIBRARY_OFFLINE` & collection/playback/reconcile codes verbatim**
  Run: `... pytest tests/vip_fvs/unit/test_personal_library_management.py tests/vip_fvs/unit/test_personal_library_publication_rcs.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - `personal_library_publication.py`:
    - Enforce `len(query.encode("utf-8")) <= 1024` (`LIBRARY_QUERY_TOO_LONG`).
    - Add process-local `_GENERATION_CACHE` guarded by `threading.RLock()`, keyed on `(str(index.resolve()), library_id, digest)`, storing `(manifest, identity, job_id, vectors_ro_array, file_stats)`. On miss or digest change, `_generation()` reads and SHA-256 hashes all 5 artifacts **1×** (deduplicating the redundant `verify_generation_artifacts()` pass at `:121`), caches a read-only `np.ndarray` (`write=False`) for `_matrix()`, and records `(st_dev, st_ino, st_size, st_mtime_ns, st_ctime_ns)` on `current`, generation record, and all 5 artifacts. On cache hit, `_load()` and `_matrix()` validate those `fstat` tuples in `O(1)` without re-reading/re-hashing `vectors.f32` (failing closed into full SHA-256 re-verify on any drift), while still validating `jobs.get(job_id)` on every `completed_generation()` call.
    - In `publish()`, call `scan_inventory(root, previous=inventory)` leveraging `P-B3`'s `VIP-AUD-C007` non-dataclass `_stat_by_path` cache (after `finish_video_index_job()`'s uncached SHA-256 pre-seal). Normalize `relocation_candidate_for=None` in `reuse_current()`.
    - Enforce `atol=1e-6` (`C008`) and canonical tie-breaking; emit top-level `query_id`, `query_sha256`, `snapshot_sha256`, `compatibility_sha256`, `generation_id`, `revision_id`, `generation`, `coverage`, `excluded`, and `hits`, where every hit carries `rank` + all remaining `HitKey` fields (`row_id`, `expected_ordinal`, `window_fingerprint`, `occurrence_id`, `source_revision_id`, `source_sha256`, `stream_index`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`) + `relative_path`, exact raw `float` `score` (`UIR-R06`), `evidence_class="MATCHED"`, `binding_eligible=(len(window["occurrence_bindings"]) == 1)`.
  - `personal_library_management.py`: add `library_catalog` (filter/limit/offset over `InventorySnapshot` + `completed_generation`) and desktop-only `library_reconcile` (`reconcile_fn` callback injected by `DeliveryService`).
  - `bridge.py`:
    1. Add optional `personal_workspace=None` and `personal_preview_service=None` parameters to `BridgeServer.__init__` so when `library_management` (`DeliveryService`) is active, `BridgeServer` skips `DesktopWorkspace(object(), ...)` and skips `set_media_presentation_service()`'s `SYNTHETIC_FIXTURE` check (keeping legacy `DesktopWorkspace` / `MediaPresentationService` synthetic paths untouched when `library_management is None`).
    2. Include `media_accept_snapshot`, `collection_*`, `media_status`, `media_catalog`, `media_manifest`, `media_image` in `BridgeServer.operations` when `personal_workspace`/`personal_preview_service` is attached, routing `collection_*` and `media_catalog` (`library_catalog`) to `personal_workspace`, `media_status`/`media_manifest`/`media_image` to `personal_preview_service`, and staging `library_search` responses in `self._accepted_media_hits` inside `handle_line()` (matching `HitKey`'s 17 keys + `rank`/`score`/`evidence_class`).
    3. Update `BridgeServer._error` / `handle_line()` allowlist to preserve all `DeliveryService` domain codes (`LIBRARY_OFFLINE`, `LIBRARY_SCOPE_DENIED`, `LIBRARY_QUERY_INVALID`, `LIBRARY_QUERY_TOO_LONG`, `LIBRARY_JOB_PENDING`, `LIBRARY_INDEX_UNAVAILABLE`, `LIBRARY_RETRY_DENIED`, `LIBRARY_RECONCILE_DENIED`, `OWNER_ORPHAN_LOCK_BUSY`, `OWNER_UNAVAILABLE`, `STALE_PLAYBACK_GENERATION`, `STALE_PLAYBACK_SOURCE`, `STALE_COLLECTION_SOURCE_REVISION`, `COLLECTION_SOURCE_MISSING`, `PLAYBACK_NOT_FOUND`, `PLAYBACK_TIMING_MISMATCH`, `INVALID_PLAYBACK_ARGUMENTS`, `DECODE_TIMEOUT`) and enforce `[A-Z0-9_]{1,64}` (`A010`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_library_management.py tests/vip_fvs/unit/test_personal_library_publication_rcs.py tests/vip_fvs/integration/test_personal_local_bridge.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** `C004`, `D004` (`bridge.py`), and `UIR-R06` raw `float` score parity pass cleanly; 10 consecutive queries hash artifacts once and share cached read-only `_matrix()`.

---

### Packet `P-C3`: MCP Config Validation, Arg Caps & SQLite `lstat` Hardening (`RCS-12`)
- **Files:**
  - Modify: `src/vip_fvs/mcp_server.py:103-140, 191-198, 289-380`
  - Modify: `src/vip_fvs/personal_library_registry.py:54-65`
  - Create: `tests/vip_fvs/unit/test_personal_local_mcp_hardening.py`
- **Dependencies:** Freeze Contracts `C1`, `C4`. *(Zero file overlap with Wave A/B/C peers; eligible for rolling-frontier dispatch immediately upon `C1, C4` freeze.)*
- **Risk:** Low | **Rollback:** Revert `mcp_server.py`/`personal_library_registry.py` commit | **Required Auth:** Wave C (or `C1, C4` freeze) release | **Non-Goals:** Adding MCP write tools.

- [ ] **Step 1 (RED): Write tests for oversized MCP `query` (`>1024B`), symlinked `video_cfg_path`/`hybrid_config_json` rejection, and symlinked `registry` DB rejection**
  Run: `... pytest tests/vip_fvs/unit/test_personal_local_mcp_hardening.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):** Add `_validate_cli_input_file_nofollow` for `video_cfg_path`, `hybrid_config_json`, `visual_rag_config_json`, `image_reference_config_json` (`A009`), enforce `len(value.encode("utf-8")) <= 1024` for `query` (`<= 256` for IDs) in `_valid_arguments()`, log `commit_session_history()` failures (`A013`), and add `lstat` `S_ISREG`/non-symlink/`st_uid`/`mode & 0o077 == 0` checks on `PersonalLibraryRegistry` (`A005`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `... pytest tests/vip_fvs/unit/test_personal_local_mcp_hardening.py -v` -> Expected: **PASS**.

---

## Wave D — Unified `DeliveryService` Wiring & Concurrent Recovery Regressions

### Packet `P-D1`: Unified `DeliveryService` + `CollectionStore` + `PersonalPreviewAdapter` (256 MiB LRU) + `library_reconcile` + `live.cancel_request` (`RCS-10` `UI-P2` + `RCS-11`/`12` + `UIR-R01`/`UIR-R02`)
- **Files:**
  - Modify: `src/vip_fvs/personal_delivery.py:50-163, 265-315`
  - Create: `src/vip_fvs/personal_preview_adapter.py`
  - Modify: `src/vip_fvs/personal_production.py` (`prepare_library` optional `preview_sink` callback retaining bounded `<=40 KiB` frames)
  - Test: `tests/vip_fvs/integration/test_personal_library_generated.py`
- **Dependencies:** `P-B1`, `P-C1`, `P-C2`. Frozen Contracts: `C2`, `C3`, `C4`.
- **Risk:** Medium | **Rollback:** Revert `personal_delivery.py` / `personal_preview_adapter.py` commit | **Required Auth:** Wave D release | **Non-Goals:** Mutating sealed `vectors.f32`, mutating `CollectionStore` v2 schema / `HitKey` 17 keys, or serving images over MCP.

- [ ] **Step 1 (RED): Write generated-fixture integration tests verifying `personal_delivery` desktop bridge executes `library_create` -> `library_index` -> `library_search` (with filenames & `<=40 KiB` previews via `media_manifest`/`media_image` + 256 MiB LRU eviction + revision invalidation) -> `collection_create`/`collection_add_window`/`collection_seek_request` (resolving `library_id` across libraries, succeeding with `AUTHORIZED_AT_RESOLUTION_TIME` across unchanged-source generation replacement and failing closed with `STALE_COLLECTION_SOURCE_REVISION` / `COLLECTION_SOURCE_MISSING` / `LIBRARY_OFFLINE`) -> `library_cancel` (`live.cancel_request` -> `WORKER_REQUEST_CANCELED` -> `CANCELLED`) -> `library_reconcile` (both live healthy owner and offline `flock`) after simulated `INTERRUPTED_UNCERTAIN`, while sharing one `owner.sock` with `mcp` mode**
  Run with `TMPDIR=/tmp/vr`: `... pytest tests/vip_fvs/integration/test_personal_library_generated.py -v` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - Implement `personal_preview_adapter.py` (`UIR-R01`): store bounded derivatives (`<= 40,960` bytes JPEG/PNG, `CARD <= 320 px` long edge, `SELECTED <= 960 px` long edge, `<= 1,000,000` decoded px) under `state / "preview-cache" / library_id` (strictly separate from sealed `index/`) keyed by `derivative_id = sha256(canonical_bytes({library_id, generation_id, source_revision_id, source_sha256, stream_index, window_fingerprint, sample_id, pts, timebase_num, timebase_den, profile, render_sha256}))`. Bind lookups to active `(library_id, current_generation_digest, source_revision_id, source_sha256, window_fingerprint)` from `completed_generation()` so revision/generation drift never serves stale thumbnails (`MISSING`/`UNAVAILABLE` until regenerated). Enforce **`PREVIEW_CACHE_MAX_BYTES = 256 << 20`** (`256 MiB`) workspace cap: prune unreferenced older-generation derivatives on generation publish first, then LRU-evict oldest `SELECTED` derivatives, then `CARD` derivatives (`media_state = "EVICTED"` / `"UNAVAILABLE"` cleanly without blocking search or playback).
  - In `personal_delivery.py`:
    - Track active `LiveIndexExecution` by `job_id` (popped in `finally:`) so `library_cancel` (`personal_library_management.py:104-108`) transitions `RUNNING -> CANCELLING` and calls `live.cancel_request(live.client.active_request_id)` when an RPC is in flight. In `personal_delivery.py:138-147`, catch both `IndexingCancelled` and `PersonalModelExecutionError` with `exc.code == "WORKER_REQUEST_CANCELED"` while `jobs.get(key).state == "CANCELLING"`, invoking `jobs.complete_cancellation(key, Terminal())` -> **`CANCELLED`** cleanly before `live_index_execution.__exit__`.
    - Pass `previous=inventory` to `scan_inventory(source, previous=inventory)` at line `121` (`GATE2-S03`, keeping uncached full SHA-256 at line `116` admission and `finish_video_index_job()` pre-seal), and pass `stage=self.state / "stage"` into `resolve_playback(..., stage=...)`.
    - Instantiate `CollectionStore(state / "collections.sqlite3")` (`UIR-R02`) with `DeliveryWindowReferenceVerifier` wrapped in `PersonalCollectionWorkspace`, resolving the owning `library_id` across `registry.libraries()` by scanning each library's persisted `current` sealed generation under `state / "index" / lib.library_id` for `(occurrence_id, source_revision_id, source_sha256, stream_index)` / `generation_id` (preserving `CollectionStore` v2 schema and `HitKey` 17 keys): return `AUTHORIZED_AT_RESOLUTION_TIME` via targeted `resolve_playback(..., stage=...)` when source & window match (even across generation replacement), or fail closed (`STALE_COLLECTION_SOURCE_REVISION`, `COLLECTION_SOURCE_MISSING`, `LIBRARY_OFFLINE`). Pass `personal_workspace` + `personal_preview_service` into `BridgeServer(object(), library_management=service, personal_workspace=..., personal_preview_service=...)`.
    - Implement `reconcile_fn` handling both **Live Healthy Owner** (`HEALTH == READY` + non-blocking `WriterLock(state / "preparation.lock")` + no active `LiveIndexExecution` + `"index-" + execution_id` absent from `HEALTH` active/queued client snapshot -> `lock_free_confirmed=True`) and **Unreachable / Offline Owner** (`preparation.lock` + no active `LiveIndexExecution` + `flock(LOCK_EX | LOCK_NB)` on `actual-pilot-mps.lock` handling `FileNotFoundError` cleanly as unlocked while failing closed on `ELOOP`/non-regular/`st_uid`), calling `jobs.reconcile_interrupted(...)`.
    - Fix `A003` (`self._roots` commit order + `fsync` + `try/finally` temp cleanup), `A014` (`O_NOFOLLOW` `owner.log`), `B010` (bounded shutdown thread join + mark active jobs `CANCELLING`), and surface `DECODE_TIMEOUT` (`VIP-AUD-C009`).

- [ ] **Step 3 (REFACTOR & VERIFY):** Run `TMPDIR=/tmp/vr ... pytest tests/vip_fvs/integration/test_personal_library_generated.py -v` -> Expected: **PASS**.
- **Acceptance Criteria:** Single `DeliveryService` + `BridgeServer` powers search, 256 MiB bounded previews (`UIR-R01`), cross-generation `CollectionStore` continuity (`UIR-R02`), confirmed cancel, and authenticated reconciliation; `personal-mcp` queries identical generation concurrently.

---

### Packet `P-D2`: Concurrent `OP03-R01` Restart, Abort-Pipe & Crash-Recovery Regressions (`RCS-13`)
- **Files:**
  - Create: `tests/vip_fvs/unit/test_personal_model_guardian_concurrent.py`
- **Dependencies:** `P-B1`, `P-C1`.
- **Risk:** Low | **Rollback:** Revert test file | **Required Auth:** Wave D release | **Non-Goals:** Real model loading (`torch`/`SentenceTransformer`).

- [ ] **Step 1 (RED/GREEN): Author and run concurrent `startup.lock` contention (`Barrier(4)`), simultaneous `PersonalModelController` spawn, idle `worker_exited` + `request` + `restart` stress (20 cycles), active `abort_active` cancel + single-flight `restart` stress, and `SIGKILL` stale-socket recovery vs busy-lock refusal regressions under `TMPDIR=/tmp/vr`**.
- **Acceptance Criteria:** 100% pass across 20 concurrent/recovery handoff iterations (`VIP-AUD-B013` closed).

---

## Wave E — Unified Native macOS UI Composition (`DiscoveryView` over Candidate 05)

### Packet `P-E1` *(BOOST-03)*: Unified `DiscoveryView` Integration, Candidate 05 Reuse, Error Retention, Release XCTest Seam & Raw Score Parity (`RCS-10` / `UI-P5` / `UIR-R01`..`R03`, `UIR-R06`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`VIPDesktopApp` `WindowGroup("VIP Discovery")` + `NSApplicationDelegateAdaptor`, remove standalone `PersonalLibraryManagementView` bypass, unify `DiscoveryModel` + `DiscoveryView`, preserve C05 `#if !DEBUG` fail-closed launch routing + add internal `@testable` / `XCTestConfigurationFilePath` workspace-provider seam for `UIR-R03`)
  - Modify: `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift` (fix `ManagedLibraryEnvelope` optional `result: ManagedLibraryReply?` + `error_code: String?`, fix `:281` `request()` `catch` `detail = nil` wipe, keep `isPolling` non-blocking via `PersonalStatusObservation`, reuse `PersonalDiscoveryState` / `generatedQualificationFixture(in:)`)
  - Modify: `apps/macos/VIPDesktop/Sources/{LibraryWorkspaceViews,PersonalDiscoveryState,PersonalDiscoveryHitView,PersonalLocalDiscoveryViews,WorkspacePresentation,MediaPresentationState,MediaPresentationViews}.swift`
  - Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/{MediaWorkspaceIntegrationTests,WorkspacePresentationTests,PersonalDiscoveryStateTests}.swift`
- **Dependencies:** `P-A4`, `P-B4`, `P-D1`. Frozen Contracts: `C3`, `C5`.
- **Risk:** Medium (serialized single Swift composition owner over `P-00`) | **Rollback:** Revert `P-E1` commit | **Required Auth:** Wave E release | **Non-Goals:** Replacing Candidate 05's `PersonalDiscoveryState` / `PersonalStatusObservation` / `#if !DEBUG` guard or changing `MediaImageCache` 64 MiB/40 KiB limits or adding Reels/export UI.

- [ ] **Step 1 (RED): Write SwiftUI/ViewModel integration tests asserting `discoveryWorkspace != nil` launches 5-tab `DiscoveryView` (`Library`, `Discover`, `Collections`, `Index & System`, `Settings`) with `"VIP Discovery"`, C05 layout switching preserves single in-flight submission & `PersonalDiscoveryState`, `Raw`/`Grouped` preserves ranks, `Cancel` stays enabled during `PersonalStatusObservation` polling, transient errors retain `detail` & `hits` (`:281` fix) + decode top-level `BridgeServer._error` (`result == nil`, `error_code` present) via `personalLibraryErrorMessage`, authentic `<=40 KiB` previews (`UIR-R01`), `Collections` persists `VIDEO_WINDOW` across reload (`UIR-R02`), `ManagedLibraryReply.Hit` exposes exact raw `Double` score matching MCP `1e-6` (`UIR-R06`), `generatedQualificationFixture(in:)` remains `#if DEBUG`-gated, `NSApplicationDelegate` calls `bridge.stop()`, and `swift test -c release` passes cleanly (`UIR-R03`)**
  Run: `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch --filter "MediaWorkspaceIntegrationTests|WorkspacePresentationTests|PersonalDiscoveryStateTests"` -> Expected: **FAIL**.

- [ ] **Step 2 (GREEN):**
  - Directly reuse Candidate 05's `PersonalDiscoveryState` (layout switching without duplicate queries, stale search token invalidation, empty-state messaging), `PersonalStatusObservation` (UUID-token non-blocking status poll), `personalLibraryErrorMessage`, `generatedQualificationFixture(in:)` (`#if DEBUG`), `#if !DEBUG` fail-closed routing, and `PersonalDiscoveryStateTests` (7 tests) as the personal-mode sub-state inside `DiscoveryModel`.
  - Update `ManagedLibraryEnvelope` (`let result: ManagedLibraryReply?`, `let error_code: String?`) and `decodeManagedLibraryReply` so both `BridgeServer._error` (`result == nil`, `envelope.error_code` present) and inner `result?.error_code` decode to `BridgeError.operationFailure(code)` without throwing `DecodingError`. Fix `:281` `request()` `catch` block so transient errors retain `detail` and `hits`.
  - Remove the top-level `if discoveryWorkspace != nil { PersonalLibraryManagementView(...) }` bypass in `VIPDesktopApp.body`, enforce `WindowGroup("VIP Discovery")`, persist `lastSelectedLibraryID`, and wire `@NSApplicationDelegateAdaptor` `applicationWillTerminate` -> `bridge.stop()`.
  - Unify 5-tab `DiscoveryView`: `Library` (selector pill + `Add/Relink` + `LibraryWorkspaceView` via `library_catalog`/`media_catalog`), `Discover` (Gallery/Discovery/Research via `PersonalDiscoveryHitView` + `WorkspacePresentationControls` + `AdaptiveWorkspaceSplit` + `PersonalLocalHitDetailPanel` showing filename, `source_sha256`, `MM:SS.mmm` + native PTS/timebase, caution, raw `Double` score parity `UIR-R06` formatted cleanly 3–4 decimals, `<=40 KiB` authentic previews `UIR-R01` via `MediaImageCache`, `Raw`/`Grouped` via `MediaPresentationState`), `Collections` (`CollectionsWorkspaceView` + `CollectionStore` `UIR-R02`), `Index & System` (live job progress, responsive `Cancel`, `library_reconcile`, 8 KiB stderr tail), and read-only custody `Settings`. Retire dead `PersonalLocalDiscoveryView`.
  - Resolve `UIR-R03`: add an internal `@testable` / `XCTestConfigurationFilePath`-scoped workspace provider (and `#if DEBUG` gating on legacy synthetic-only launch tests in `VIPDesktopTests`) so `swift test -c release` runs cleanly **without** weakening `#if !DEBUG` fail-closed routing in the shipped `.app`.

- [ ] **Step 3 (REFACTOR & VERIFY):** Run both Debug and Release Swift suites:
  ```sh
  /usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch
  /usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip_rcs01_swift_scratch -c release
  ```
  Expected: **PASS** (100% of Debug and Release Swift unit/integration tests green; `UIR-R03` closed).

---

## Wave F — Product Bundle Identity & End-to-End Generated Qualification

### Packet `P-F1`: Product Bundle Identity, `Info.plist`, Release Isolation & Ad-Hoc Signing (`RCS-10` `UI-P6` + `RCS-14` + `UIR-R03`)
- **Files:**
  - Modify: `apps/macos/VIPDesktop/Resources/Info.plist` (`CFBundleName = "VIP Discovery"`, keep `VIPDiscoveryWorkspace` absent from repo default)
  - Modify: `apps/macos/VIPDesktop/build_app.sh` (add `--workspace <path>` & `--codesign-identity <id>` defaulting to `-` ad-hoc + `codesign --verify --deep --strict`)
  - Modify: `tests/scripts/test_vip_generated_release.py`
- **Dependencies:** `P-E1`, `P-B2`. Frozen Contract: `C5`.
- **Risk:** Low | **Rollback:** Revert `Info.plist` / `build_app.sh` | **Required Auth:** Wave F release | **Non-Goals:** Apple Developer ID notarization (conditional on multi-Mac distribution).

- [ ] **Step 1 (RED/GREEN): Add bundle & Release build verification assertions confirming `CFBundleName == "VIP Discovery"`, zero `VIPDiscoveryQualification` strings, explicit `--workspace` injection only at assembly time, `#if !DEBUG` Release launch fails closed when workspace is absent while `swift build -c release` + `swift test -c release` (`UIR-R03`) pass cleanly, and `codesign --verify --deep --strict` succeeds**.

---

### Packet `P-F2`: End-to-End Generated Python↔Swift Subprocess & Fault-Injection Qualification (incl. C05 `ACT-UI01–14`)
- **Files:**
  - Create: `tests/vip_fvs/integration/test_rc02_end_to_end_generated.py`
- **Dependencies:** `P-F1`, `P-D1`, `P-D2`.
- **Risk:** Low | **Rollback:** Revert test file | **Required Auth:** Wave F release | **Non-Goals:** Real media, live EG2 model weights, or `<VIP_WORKSPACE>` mutation.

- [ ] **Step 1 (RED/GREEN): Run full generated-fixture `H0` loop + C05 `ACT-UI01–14` invariants (`Add` `/tmp` folder with `.DS_Store` + multi-segment `ffmpeg` MOV -> `Index` -> `HEALTH` concurrent `mcp` probe -> job layout switch + responsive `Cancel` during polling -> `Search` EN + `1200B` TR failure resilience -> zero-result state -> in-flight layout switch emitting 1 text request + persisted `WorkspacePreferenceStore` -> `UIR-R06` Desktop-vs-MCP raw float `1e-6` score parity -> `media_manifest`/`media_image` `<=40 KiB` preview check `UIR-R01` -> `collection_add_window` `UIR-R02` -> restart -> `collection_seek_request` -> `SIGKILL` owner -> auto-respawn -> `INTERRUPTED_UNCERTAIN` reconcile -> `retry` -> `rollback_release` -> `#if !DEBUG` fail-closed launch check)**.

---

## Wave G — Post-RC02 Scale Engineering, Staged Qualification & Optional Hygiene (Held Pending Separate Authorization)

- **`P-G1` (`RCS-16` — `POST_RC02_SCALE_QUALIFICATION`):** Streaming window-by-window decode -> embed -> unlink (`< 256 MiB` temp budget), remove 512-frame (`~17m`) cap, remove double Lanczos resize, migrate `generation` pointer & manifest to v2 SQLite/sharded `memmap` vectors. *(Depends on RC02 acceptance + separate Wave G authorization.)*
- **`P-G2` (`RCS-17` — `POST_RC02_SCALE_QUALIFICATION`):** Execute Staged Levels 0–6 qualification (`PORTFOLIO_PRIORITIZATION_AND_QUALIFICATION.md` §5, including `UIR-R07`–`R09` telemetry) with strict anti-extrapolation and hardware telemetry gates.
- **`P-G3` (`RCS-18` — `DEFERRED_RESEARCH`):** Execute Independent Bilingual `EN`+`TR` Semantic Retrieval Quality Qualification (`Recall@K`, `Precision@K`, `nDCG@K`, blind non-authoring human judging).
- **`P-G4` (`RCS-19` — `NO_IMPLEMENTATION_REQUIRED` for RC02 / `POST_RC02_OPTIONAL_ENHANCEMENT`):** Optional CI hygiene for `HTE-01`–`06` (`sys.executable`) and `HTE-16` under explicit CI Owner grant; never forge `F01`/`F02` commits.

---

## RC02 Exit Criteria (All 5 Mandatory State Definitions & `UIR-R01`..`R09` Disposition)

| Exit State | Required Evidence & Hard Gates | Excludes / Cannot Claim |
|---|---|---|
| **1. `RC02_ENGINEERING_READY`** | `P-00` + Waves A–F (`P-A1`..`P-F1`) committed with signed SSH commits; 100% unit/contract TDD tests pass (`PYTHONPATH=... --import-mode=importlib`, `GIT_CONFIG_GLOBAL=/dev/null`, `/usr/bin/swift test` Debug & Release `UIR-R03`); `./scripts/verify-workspace.sh` clean; independent code review complete (`UIR-R05`); zero overlapping-writer/stale-base defects. | Does NOT claim integrated E2E runtime, installed bundle parity, ~400h scale, or retrieval accuracy. |
| **2. `RC02_GENERATED_QUALIFIED`** | `P-F2` end-to-end generated-fixture Python↔Swift subprocess matrix (incl. C05 `ACT-UI01–14` invariants) + `SWARM-Q1..Q4` generated fault-injection shards pass in isolated `/tmp` (stale `owner.sock`, `HEALTH < 100ms`, `worker_exited`, abort-pipe cancel, `1200B` TR error, `.DS_Store` `COMPLETE`, 2-segment MOV `.readyToPlay` seek, single `AVPlayer` owner `UIR-R04`, `INTERRUPTED_UNCERTAIN` reconcile, `O(S)` hashing, rollback `delivery_pins`, `<=40 KiB` authentic previews `UIR-R01`, `CollectionStore` continuity `UIR-R02`, Desktop-vs-MCP raw float `1e-6` score parity `UIR-R06`, `VIP Discovery` window title & AX check). | Does NOT claim real EG2/MPS model behavior, real media codec coverage, or >17m clip scale. |
| **3. `RC02_OPERATIONAL_CANDIDATE`** | Versioned runtime release built via `build_release.py`, `VIPDesktop.app` assembled cleanly via `build_app.sh` (`CFBundleName="VIP Discovery"`, `codesign --verify --deep --strict` pass), `activate_release` + `rollback_release` verified against `delivery_pins`, and separate operational canary grant issued. | Does NOT claim live Owner acceptance or ~400h coverage. |
| **4. `RC02_PERSONAL_LOCAL_OPERATIONAL_ACCEPTED`** | Witnessed single-owner personal local canary (`SWARM-Q5` `Level 1` on authorized local `<VIP_WORKSPACE>` media with real EG2 MPS under `UIR-DEV-001`/`UIR-DEV-002` harness rules): full `H0` Desktop journey + concurrent `personal-mcp` parity + `UIR-R07`–`R09` operational measurements, clean restart (`Cmd+Q` zero orphans), documented retained limitations (`B003` native SIGKILL edge, `C002`/`C010` 512-frame/1 GiB cap, ad-hoc signing, `RCS-18` quality `NOT_OBSERVED`), and explicit Principal Architect + Owner sign-off. | Does NOT claim ~400h archive scale or measured EN/TR retrieval quality (`RCS-18`). |
| **5. `ARCHIVE_SCALE_QUALIFIED`** | Post-RC02 `RCS-16` streaming/manifest-v2 landed AND `RCS-17` Levels 3–6 empirically `MEASURED` through ~400 hours (zero extrapolation from small fixtures) with all memory, MPS, disk, SQLite, warm-query p95, and adversarial recovery gates green. | Separate post-RC02 milestone; never conflated with RC02 acceptance. |
