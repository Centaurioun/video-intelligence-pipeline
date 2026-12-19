# Workstream B — Concurrency, Ownership and Recovery Audit

- **Audit ID:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`
- **Workstream:** `B` (Concurrency, Ownership and Recovery)
- **Audited Candidate Commit:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Audited Tree:** `7ed9a9a3f78b934727be5525735d56d38fac2ebb`
- **Author:** `conc-audit`
- **Method:** Static adversarial code & test inspection only. No application code, tests, scripts, installed app, or RC01 modified. No real media, model inference, or network commands executed.
- **Evidence Classification:** All findings below are derived from static code inspection (`NOT_OBSERVED` empirically in this audit unless explicitly citing prior repository records). All `/Users/...` paths are redacted as `<USER_HOME>`.

---

## Executive Summary

The concurrency and ownership architecture in `d63a8e726` is **generally fail-closed for safety**: global MPS exclusivity is enforced via a worker-held `flock` (`actual-pilot-mps.lock`), model construction is now gated behind a lock-bound nonce handshake with a positive in-budget native RSS sample before permission, `INTERRUPTED_UNCERTAIN` never corrupts or exposes partial generations, and unrelated processes are never signaled by guessed PID.

However, **6 P1 defects** and **7 P2 defects/limitations** create severe **availability dead-ends, IPC desynchronization, and cross-surface blocking**:

| Severity | Count | Finding IDs |
|---|---|---|
| `P0` | 0 | — |
| `P1` | 6 | `VIP-AUD-B001`, `VIP-AUD-B003`, `VIP-AUD-B004`, `VIP-AUD-B005`, `VIP-AUD-B007`, `VIP-AUD-B009` |
| `P2` | 7 | `VIP-AUD-B002`, `VIP-AUD-B006`, `VIP-AUD-B008`, `VIP-AUD-B010`, `VIP-AUD-B011`, `VIP-AUD-B012`, `VIP-AUD-B013` |
| `P3` | 0 | — |

### Safety Failures vs Availability Limitations

- **Safety status:** No P0 defect was found that allows dual model construction under the trusted lock, silent corruption of published generations, exposure of partial/unsealed index data, unauthorized cancellation without the 256-bit capability, or unsafe PID-based termination of unrelated processes.
- **Correctness/protocol defect (P1):** `VIP-AUD-B009` (IPC framing desynchronization between `WorkerGuardian` and `_guardian_main` after an idle worker crash).
- **Availability dead-ends / blocking defects (P1):**
  - `VIP-AUD-B001` (stale `owner.sock` permanently prevents `ensure_owner()` from respawning).
  - `VIP-AUD-B003` (orphan worker after Guardian `SIGKILL` has no parent-death watchdog during `infer()`).
  - `VIP-AUD-B004` (cancelling or disconnecting active inference does not interrupt the worker; single lane blocks up to 120s).
  - `VIP-AUD-B005` (`INTERRUPTED_UNCERTAIN` is terminal with no supported recovery workflow; `reconcile_interrupted_job()` is unused in `personal_delivery.py`).
  - `VIP-AUD-B007` (`Operation.HEALTH` queues behind active `EMBED_VIDEOS`, causing `ensure_owner()` startup timeout during indexing).

---

## Priority Files Inspected

- `src/vip_fvs/personal_model_controller.py` (311 lines)
- `src/vip_fvs/personal_model_guardian.py` (696 lines)
- `src/vip_fvs/personal_model_resources.py` (106 lines)
- `src/vip_fvs/personal_model_client.py` (260 lines)
- `src/vip_fvs/personal_model_ipc.py` (339 lines)
- `src/vip_fvs/personal_local_model_worker.py` (208 lines)
- `src/vip_fvs/personal_production.py` (417 lines)
- `src/vip_fvs/personal_library_jobs.py` (349 lines)
- `src/vip_fvs/personal_library_publication.py` (292 lines)
- `src/vip_fvs/personal_library_indexing.py` (350 lines)
- `src/vip_fvs/personal_library_management.py` (118 lines)
- `src/vip_fvs/personal_delivery.py` (352 lines)
- `scripts/vip_runtime/launch.py` (92 lines)
- `src/vip_fvs/actual_pilot_search_transport.py` (lines 55–110)
- `tests/vip_fvs/unit/test_personal_model_guardian.py` (420 lines)
- `tests/vip_fvs/unit/test_personal_model_resources.py` (65 lines)
- `tests/vip_fvs/unit/test_personal_model_controller.py` (620 lines)
- `docs/agent-runs/2026-12-19-operational-delivery/STATUS.md` (16 lines)

---

## Deep Dive 1: CP04-R06 — Guardian Loss and Orphan Ownership

**Associated findings:** `VIP-AUD-B001`, `VIP-AUD-B003`.

1. **Does it fail closed?**
   **YES.** The worker itself holds the exclusive `fcntl.flock(LOCK_EX | LOCK_NB)` on `actual-pilot-mps.lock` (`src/vip_fvs/personal_model_guardian.py:80-86`). If the Guardian dies while the worker is alive, the OS lock remains held until the worker closes `lock_fd` or exits. Any competing `WorkerGuardian` receives `WORKER_LOCK_BUSY` *before* constructing the model (`personal_model_guardian.py:87-89`).
2. **Is there false readiness?**
   **NO.** On Guardian loss, `WorkerGuardian._receive()` sets `self._failed = True` and `self._state = "FAILED_OWNER_UNAVAILABLE"` (`personal_model_guardian.py:593-596`). Subsequent `request()` and `HEALTH` return `GUARDIAN_UNAVAILABLE`.
3. **Is there indefinite unavailability?**
   **YES — on two separate paths:**
   - **Path A (orphan worker in native call, `VIP-AUD-B003`):** While idle, `production_worker` is blocked in `connection.recv()` (`personal_production.py:330`), so closing the Guardian pipe triggers `EOFError` and exits promptly. However, while executing `infer(model, request)` (`personal_production.py:334`), the worker does not monitor `connection` or `ppid`. If the Guardian is `SIGKILL`ed mid-inference, the orphan holds `actual-pilot-mps.lock` until `infer()` finishes — or indefinitely if the native PyTorch/MPS call hangs.
   - **Path B (stale `owner.sock`, `VIP-AUD-B001`):** Even after the orphan worker exits and releases `actual-pilot-mps.lock`, if the `owner` process died without running `PersonalModelController.close()`, `state/owner.sock` remains on disk. `ensure_owner()` (`personal_delivery.py:215-220`) skips `spawn()` whenever `os.path.lexists(state / "owner.sock")` is `True`, and `PersonalModelController.__init__()` (`personal_model_controller.py:236`) raises `FileExistsError("SOCKET_PATH_ALREADY_EXISTS")`. Both `personal-desktop` and `personal-mcp` remain permanently unable to start until manual socket removal.
4. **Is unrelated process safety preserved?**
   **YES.** Nowhere does the Guardian, Controller, or `personal_delivery.py` signal a PID read from disk or search process lists. `_stop_owned_worker()` only operates on the Guardian's direct `multiprocessing.Process` child handle (`personal_model_guardian.py:119-144`).
5. **Smallest supported macOS recovery (without unsafe PID-based termination):**
   - For the **orphan worker**: Wait for the worker to exit naturally (if blocked in a finite inference) and confirm `flock(LOCK_EX | LOCK_NB)` succeeds on `actual-pilot-mps.lock`. If a native MPS call is permanently wedged, require user-confirmed OS-level inspection of the verified process or macOS restart. Long-term prevention in code: attach a lightweight parent-death monitor using `kqueue(EVFILT_PROC, NOTE_EXIT)` on the Guardian's `ppid` (or poll the Guardian pipe in a daemon watchdog thread inside the worker) so idle/between-step exits are guaranteed, without unsafe PID guessing.
   - For **stale `owner.sock`**: Under `startup.lock`, before refusing an existing `owner.sock`, verify: (a) connecting fails with `ECONNREFUSED` (no listener), AND (b) `flock(LOCK_EX | LOCK_NB)` succeeds on `actual-pilot-mps.lock` (no worker holds the lock), AND (c) the path is a socket owned by `os.getuid()` with matching inode. Only then unlink the stale socket and proceed to spawn.
6. **User exposure:**
   If macOS kills the `owner`/Guardian (memory pressure, crash, force-quit), the user sees `SHARED_OWNER_UNAVAILABLE` / `OWNER_UNAVAILABLE` on every subsequent launch of both Desktop and MCP with no in-app recovery guidance.

---

## Deep Dive 2: CP05-R01 — Uncertain Execution Reconciliation

**Associated finding:** `VIP-AUD-B005`.

1. **Is uncertain execution quarantined?**
   **YES.** `JobStore.require_resolved(library_id)` (`src/vip_fvs/personal_library_jobs.py:149-154`) blocks `begin_preparation()`, `create_job()`, `publication_guard()`, `transition(..., "RUNNING")`, `library_relink`, `library_index`, `library_retry`, and `publish()` whenever any job for that `library_id` is in `('PREPARING','RUNNING','CANCELLING','INTERRUPTED_UNCERTAIN')`.
2. **Is there stale or partial visibility?**
   **NO.** Incomplete windows live in an unsealed revision directory under `index/`. The `current` pointer is only atomically replaced by `_switch()` inside `publish()` (`personal_library_publication.py:189-199`), which requires `job.state == "COMPLETE"`, `jobs.require_resolved()`, and a verified `seal_receipt`.
3. **Is the previous sealed generation still usable?**
   **YES.** `completed_generation()` (`personal_library_publication.py:150-159`) validates the `job_id` stored inside the previous sealed generation's immutable record, **not** `jobs.latest(library_id)`. Thus `library_search` and `library_playback` continue serving the previous complete sealed generation safely while a newer job is `INTERRUPTED_UNCERTAIN`.
4. **Is there a safe resolution workflow?**
   **NO.**
   - `_TRANSITIONS["INTERRUPTED_UNCERTAIN"] = frozenset()` (`personal_library_jobs.py:21`) makes the state permanently terminal.
   - `library_retry` (`personal_library_management.py:112-113`) only accepts `("FAILED", "CANCELLED")`.
   - Transitioning to `INTERRUPTED_UNCERTAIN` overwrites `execution_id = None` (`personal_library_jobs.py:274-276`), discarding the execution identity needed for subsequent owner reconciliation.
   - `reconcile_interrupted_job()` (`personal_library_jobs.py:333-349`) is **never called** in `personal_delivery.py` or `personal_library_management.py`, so a job left in `PREPARING`/`RUNNING`/`CANCELLING` after a hard crash is never even moved to `INTERRUPTED_UNCERTAIN`.
5. **Is it a permanent availability failure?**
   **YES** (for re-indexing, relinking, retrying, and publishing new generations of that `library_id`). The library becomes permanently read-only (or permanently unindexed if no prior generation existed) until direct SQLite database intervention or re-creating the library under a new `library_id`.

---

## Deep Dive 3: OP03-R01 — Rapid Restart and RSS Startup Ordering in `d63a8e726`

**Associated finding:** `VIP-AUD-B013`.

1. **Is lock-bound constructor authorization complete?**
   **YES for the single-worker Guardian handshake.**
   - `_worker_entry()` (`personal_model_guardian.py:79-99`) opens `lock_path` with `O_CREAT | O_RDWR | O_NOFOLLOW`, validates `S_ISREG` and `st_uid == os.getuid()`, acquires `fcntl.flock(lock_fd, LOCK_EX | LOCK_NB)`, generates a 128-bit random `nonce = os.urandom(16).hex()`, sends `{"kind": "lock_acquired", "nonce": nonce}`, and waits for exact `{"kind": "construct", "nonce": nonce}` while re-checking `stop_event.is_set()` and `time.monotonic() >= deadline` before invoking `worker_target(...)`.
   - `_guardian_main()` (`personal_model_guardian.py:273-288`) only creates `ProcessRSSMonitor` and calls `resource_failure()` *after* receiving `lock_acquired` with a 32-char hex nonce. `ProcessRSSMonitor.check()` (`personal_model_resources.py:98-100`) rejects `0`, negative, non-int, or `ResourceMonitorError` samples. Before sending `construct`, line 281–283 verifies `not stop_event.is_set()`, `time.monotonic() < deadline`, `worker_process.is_alive()`, `rss_monitor.latest is not None`, and `rss_monitor.latest.process_id == worker_process.pid`.
2. **Can model construction happen before authorization?**
   **NO** when launched through `WorkerGuardian` / `_worker_entry`: `worker_target` (`production_worker` → `open_encoder`) is invoked exclusively on line 99 *after* both lock acquisition and exact nonce permission receipt. (Note: `personal_local_model_worker.py` is a separate legacy module without Guardian lock handshake; it is not used by `personal_delivery.py`.)
3. **Can stop / timeout / Guardian loss / IPC failure bypass the guard?**
   **NO.** All four fail closed before line 99:
   - Stop: checked on both Guardian (line 281) and worker (line 97).
   - Timeout: `connection.poll(max(0.0, deadline - time.monotonic()))` returns `False` on line 93, or line 97 catches `time.monotonic() >= deadline`.
   - Guardian loss: `connection.recv()` raises `EOFError`/`OSError`, caught by `except BaseException` (line 100), closing `lock_fd` in `finally` (line 111–116).
   - IPC failure / wrong nonce: line 96 mismatch returns immediately without calling `worker_target`.
4. **Does RSS sampling continue after authorization?**
   **YES.**
   - Before returning `ready`, line 291 calls `resource_failure(force=True)` (so fast construction within one `rss_sample_interval` is still sampled).
   - In the main loop (line 344) and during every `request()` poll cycle (line 413), `resource_failure()` runs at `rss_sample_interval` (default `0.1s`).
5. **Do the regression tests actually exercise the production-relevant failure?**
   **PARTIALLY — with material gaps (`VIP-AUD-B013`).**
   - `test_constructor_requires_live_permission` (`test_personal_model_guardian.py:375-400`) unit-tests `_worker_entry` with an in-process mock `Channel` and `threading.Event`. Good for state-machine logic, not real spawn/IPC.
   - `test_no_construction_when_initial_rss_excessive` (`test_personal_model_guardian.py:403-407`) verifies pre-construction refusal with `max_rss_bytes=1` (good!).
   - `test_rss_threshold_during_construction_terminates_and_reaps_worker` (`test_personal_model_guardian.py:343-351`) uses a 192 MiB allocation against a 128 MiB cap to leave room for the spawned test interpreter.
   - `test_rapid_generated_handoffs` (`test_personal_model_guardian.py:410-420`) runs 20 **sequential** `WorkerGuardian.close()` → `WorkerGuardian(...)` cycles using `_echo_worker` and `256 MiB` cap. It does **not** test simultaneous/concurrent restarts, `PersonalModelController` + `owner.sock` handoff, `startup.lock` contention, or `production_worker`'s import footprint.
6. **Are historical rapid-restart failures actually explained?**
   **ONLY PARTIALLY.** As `STATUS.md:14` candidly notes, *"This corrects the reproduced ordering defect. The cause of every earlier failed restart remains unconfirmed."* The `proc_pidinfo` returning `rss=0` before `lock_acquired` defect is credibly fixed by moving `ProcessRSSMonitor` creation after `lock_acquired`. However, **concurrent** restart races (`VIP-AUD-B012`), stale socket lockouts (`VIP-AUD-B001`), and `HEALTH` starvation (`VIP-AUD-B007`) remain active in `d63a8e726`.

---

## Coverage Matrix

| Area | Status | Notes / Finding IDs |
|---|---|---|
| Exclusive global model ownership | PASS (safety) | Worker-held `flock` on `actual-pilot-mps.lock`; `WORKER_LOCK_BUSY` refuses second owner before construction |
| Lock acquire/release | PASS (safety) | `O_CREAT \| O_RDWR \| O_NOFOLLOW`, `S_ISREG`, `st_uid == getuid()`, unlocked/closed in `finally` |
| Native process identity | PASS (safety) | Direct `multiprocessing.Process` handles only; no PID-file signaling |
| Worker/Guardian/Controller death & combined failures | PARTIAL | Fail-closed safety, but `VIP-AUD-B001`, `VIP-AUD-B003`, `VIP-AUD-B009` |
| Endpoint lifecycle (`owner.sock`) | FAIL (availability) | `VIP-AUD-B001` (stale socket), `VIP-AUD-B012` (bind/listen race); `samestat` check on unlink is good (`personal_model_controller.py:254-259`) |
| Concurrent cold startup | PARTIAL | Serialized via `startup.lock` (`personal_delivery.py:216`), but `VIP-AUD-B012` (`bind`/`listen`) and `VIP-AUD-B007` (`HEALTH` timeout) |
| Idle shutdown | PASS | `attached()` shared lock + `close_if_idle()` exclusive lock under `startup.lock` (`personal_delivery.py:191-213`) |
| Queue fairness | PASS | Round-robin per-client FIFO in `FairRequestScheduler` (`personal_model_controller.py:181-187`) |
| Bounded ingress | PARTIAL | Per-client queue limit + global 4-request production cap + 4-connection cap, but `VIP-AUD-B006` |
| Request identity & duplicate rejection | PASS | UUID required; `(client_id, request_id)` checked in `self._requests` while active |
| Cancellation capability binding | PASS | 256-bit hex; SHA-256 digest stored, verified with `hmac.compare_digest` (`personal_model_controller.py:87, 100-103`) |
| Unauthorized cancellation | PASS | Cross-socket / wrong-capability / mismatched-release refused with `CANCEL_TARGET_NOT_FOUND` or `RELEASE_MISMATCH` |
| Disconnect & active inference cancellation | FAIL (availability) | `VIP-AUD-B004` (suppresses result only; worker blocks lane up to 120s) |
| Stale result suppression | PASS | `pending.canceled` checked under `_condition` before `reply()` (`personal_model_controller.py:219-225`) |
| Retry / replay | PASS (no silent replay) | Failed/timed-out requests are terminal and never replayed (`personal_model_guardian.py:446-448, 617-618`) |
| Emergency stop | PARTIAL | Polled every 50ms in `_guardian_main`, but `VIP-AUD-B002` (startup timeout doesn't assert stop token) |
| RSS / MPS accounting | LIMITATION | `VIP-AUD-B011` (documented design boundary) |
| Native operation deadlines | PARTIAL | Python-side timeouts exist, but native MPS/decode calls block cooperatively only |
| IPC failure handling | FAIL (correctness) | `VIP-AUD-B009` (stale `worker_exited` desyncs `request()`/`restart()`) |
| Deadlocks / races | PARTIAL | `VIP-AUD-B007` (`HEALTH` starvation), `VIP-AUD-B010` (unbounded join on Desktop exit), `VIP-AUD-B012` (`bind`/`listen`) |
| Cross-release ownership | PASS | `ReleaseIdentity` enforced on `Request`, `Response`, `CANCEL`, `search()`, and `execute_video_index_job()` |

---

## Detailed Findings

### `VIP-AUD-B001` — Stale `owner.sock` permanently prevents `ensure_owner()` from respawning after abnormal owner exit
- **Finding ID:** `VIP-AUD-B001`
- **Concise title:** Stale `owner.sock` permanently prevents `ensure_owner()` from respawning after abnormal owner exit (CP04-R06)
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:215-220`, `265-275`; `src/vip_fvs/personal_model_controller.py:236`
- **Affected component:** Shared owner startup and recovery (`ensure_owner`, `PersonalModelController.__init__`)
- **Violated invariant/expected behavior:** After an abnormal `owner` exit once the global MPS lock is confirmed free, relaunching `personal-desktop` or `personal-mcp` should recover safely without requiring manual filesystem deletion.
- **Actual implementation behavior:** `ensure_owner()` skips `spawn()` whenever `os.path.lexists(state / "owner.sock")` is `True`, then calls `healthy()` which fails with connection refused (`PersonalModelExecutionError("SHARED_OWNER_UNAVAILABLE")`), not even normalized to `OWNER_UNAVAILABLE`. `PersonalModelController.__init__()` also unconditionally raises `FileExistsError("SOCKET_PATH_ALREADY_EXISTS")` if the path exists.
- **Failure prerequisites:** Prior `owner` process terminates abnormally (e.g., `SIGKILL`, power loss, crash) before `PersonalModelController._remove_endpoint()` executes.
- **Reachability analysis:** Directly reachable in production on any abnormal exit of the detached `owner` process (`start_new_session=True`, `personal_delivery.py:269`).
- **Relevant safeguards:** Fails closed for safety (never spawns a second owner over a live socket, never replaces a symlink or foreign file).
- **Relevant tests:** `test_unix_endpoint_serves_independent_request_and_refuses_second_owner` (`test_personal_model_controller.py:201-218`) tests refusing a live socket, not recovering from a stale socket after owner death.
- **Minimal reproduction (if safe/available):** Create an AF_UNIX socket file with no listener at `state / "owner.sock"`, ensure `actual-pilot-mps.lock` is free, call `ensure_owner()`. `spawn()` is never invoked and `healthy()` raises connection refused.
- **Expected user/system impact:** Complete, persistent unavailability of both `personal-desktop` and `personal-mcp` until the user manually removes `<USER_HOME>/VIP-Workspace/personal/owner.sock`.
- **Smallest proposed remediation:** Inside `ensure_owner()` under `startup.lock`, if `owner.sock` exists and `healthy()` fails specifically with `ECONNREFUSED`, verify `owner.sock` is a socket owned by `os.getuid()` (no symlink) AND `flock(LOCK_EX | LOCK_NB)` succeeds on `actual-pilot-mps.lock` (releasing immediately); only then unlink by `samestat` and invoke `spawn()`.
- **Proposed regression test:** Unit test in `test_personal_model_controller.py` placing a dead AF_UNIX socket in `tmp_path` with a free lock and asserting `ensure_owner()` unlinks and respawns, while keeping refusal when the lock is busy or path is a regular file/symlink.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Whether macOS Launch Services or user instructions currently mention manual socket cleanup (`NOT_OBSERVED`).

---

### `VIP-AUD-B002` — `WorkerGuardian.__init__` startup timeout does not assert `emergency_stop_token` before closing pipe and joining
- **Finding ID:** `VIP-AUD-B002`
- **Concise title:** Startup timeout in `WorkerGuardian.__init__` omits `emergency_stop_token.request_stop()`
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_guardian.py:542-547`, `574-586`
- **Affected component:** `WorkerGuardian` startup failure cleanup
- **Violated invariant/expected behavior:** When Controller-side startup times out, it should immediately signal the Guardian to abort worker construction and reap its child.
- **Actual implementation behavior:** `_reap_startup_failure()` closes `self._connection` and joins `self._process` for up to `startup_timeout + termination_grace + 0.5` seconds (121.5s in production) without calling `self._emergency_stop_token.request_stop()`. The Guardian only discovers disconnect when `start_worker()` finishes or attempts `send()`.
- **Failure prerequisites:** Controller-side startup deadline expires while Guardian is still inside `start_worker()` polling a slow worker.
- **Reachability analysis:** Reachable during slow model initialization or hung `lock_acquired` handshake.
- **Relevant safeguards:** Guardian's own `deadline` in `start_worker()` eventually expires and calls `stop_owned_worker()`.
- **Relevant tests:** `test_startup_timeout_closes_pipe_and_reaps_guardian_and_worker` (`test_personal_model_guardian.py:222-233`) uses `startup_timeout=0.1` so Guardian's own deadline fires quickly.
- **Minimal reproduction (if safe/available):** N/A (static inspection).
- **Expected user/system impact:** Delayed teardown and lock release on startup timeout (up to ~2× `startup_timeout` if Guardian deadline lags Controller deadline).
- **Smallest proposed remediation:** Call `self._emergency_stop_token.request_stop()` at the start of `_reap_startup_failure()` when startup fails or times out.
- **Proposed regression test:** Inject a worker that blocks during startup with mismatched Controller/Guardian deadlines and assert Guardian stops within `termination_grace + 1s`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

---

### `VIP-AUD-B003` — No parent-death detection inside `production_worker` during blocking `infer()` (CP04-R06)
- **Finding ID:** `VIP-AUD-B003`
- **Concise title:** Guardian `SIGKILL` during `infer()` leaves orphan worker holding `actual-pilot-mps.lock` with no parent-death watchdog (CP04-R06)
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_guardian.py:69-116`; `src/vip_fvs/personal_production.py:323-341`
- **Affected component:** Orphan worker lifecycle (`_worker_entry`, `production_worker`)
- **Violated invariant/expected behavior:** When the supervising Guardian dies abruptly, the worker should detect parent loss as promptly as possible without relying on external PID-based killing.
- **Actual implementation behavior:** While idle, `production_worker` exits promptly on `EOFError` from `connection.recv()` (line 330). While executing `infer(model, request)` (line 334), there is no watchdog thread, `ppid` check, or `kqueue(EVFILT_PROC, NOTE_EXIT)` monitor. The worker continues executing and retains `actual-pilot-mps.lock` until `infer()` returns — or indefinitely if the native PyTorch/MPS call hangs.
- **Failure prerequisites:** Guardian process is terminated with `SIGKILL` (or crashes) while the worker is inside `infer()`.
- **Reachability analysis:** Directly reachable on OS OOM kill, force-quit, or unhandled crash of the Guardian process during active indexing or query embedding.
- **Relevant safeguards:** Global `flock` keeps the system fail-closed (no second model owner can start). Unrelated processes are never signaled.
- **Relevant tests:** `test_guardian_loss_fails_closed_while_orphan_worker_holds_lock` (`test_personal_model_guardian.py:112-139`) and `test_guardian_loss_during_shared_request_fails_closed_until_orphan_releases_lock` (`test_personal_model_controller.py:261-333`) explicitly test fail-closed lock retention by using a cooperative `release_path` file to let the fixture exit.
- **Minimal reproduction (if safe/available):** Covered by the existing fixture tests above; real native MPS hang behavior is `NOT_OBSERVED`.
- **Expected user/system impact:** Model owner remains unavailable (`WORKER_LOCK_BUSY`) for the remainder of the inference call, or permanently if the native call stalls.
- **Smallest proposed remediation:** Add a lightweight daemon watchdog thread in `_worker_entry()` that polls the private Guardian pipe (or macOS `kqueue` `EVFILT_PROC` `NOTE_EXIT` on parent fd) only for EOF/exit and performs a controlled self-exit (`os._exit`) if the Guardian disappears while the worker is still holding the lock. (Never add PID-based external killing.)
- **Proposed regression test:** Spawn a worker blocked in a sleep (without polling `connection`) and `SIGKILL` only the test-owned Guardian; assert the worker self-exits and releases `flock` within 2s without touching any release file.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Whether a wedged Metal/MPS driver call would prevent `os._exit()` from cleaning up kernel GPU resources on macOS (`NOT_OBSERVED`).

---

### `VIP-AUD-B004` — Cancelling or disconnecting an active inference request does not abort Guardian/worker execution
- **Finding ID:** `VIP-AUD-B004`
- **Concise title:** Active `CANCEL` and client disconnect suppress results only; single MPS lane stays blocked up to 120s
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_controller.py:95-140`, `207-214`; `src/vip_fvs/personal_production.py:323-341`
- **Affected component:** `FairRequestScheduler.cancel()`, `disconnect()`, `_run()`
- **Violated invariant/expected behavior:** Cancelling an active request (or closing the client socket) should free the shared model lane within a bounded grace period instead of continuing wasted MPS computation.
- **Actual implementation behavior:** For an already-dispatched request (`pending.dispatched == True`), `cancel()` marks `pending.canceled = True` and immediately responds `CANCELED`; `disconnect()` marks `self._active.canceled = True`. Neither sends any abort signal to the Guardian or worker. The single dispatcher thread (`_run`, line 213) stays blocked in `self._guardian.request(...)` until the inference finishes or hits its timeout (`120.0s` for `execute_video_index_job`, `personal_library_indexing.py:229`).
- **Failure prerequisites:** Client cancels or disconnects after the dispatcher has called `self._guardian.request()`.
- **Reachability analysis:** Directly reachable whenever a user cancels indexing or closes Desktop/MCP mid-query.
- **Relevant safeguards:** Suppressed result is never delivered or replayed (`personal_model_controller.py:221`). Queued (non-dispatched) requests are removed immediately.
- **Relevant tests:** `test_active_cancel_returns_terminal_response_and_suppresses_result_without_replay` (`test_personal_model_controller.py:134-151`) and `test_disconnect_suppresses_active_response` (`170-178`) verify suppression only, not lane release or worker preemption.
- **Minimal reproduction (if safe/available):** Submit a slow request via `PersonalModelController`, send valid `CANCEL`, and immediately submit a `HEALTH` or second request; the second request blocks until the first finishes.
- **Expected user/system impact:** Unresponsive search/indexing cancellation; a single cancelled or abandoned request blocks all other Desktop and MCP clients for up to 120 seconds.
- **Smallest proposed remediation:** Clearly document cooperative cancellation as an explicit limitation if preemption is deferred, OR allow Guardian-side bounded preemption (`stop_owned_worker()` + explicit restart eligibility) when the sole active request is cancelled and exceeds a short grace period.
- **Proposed regression test:** Submit a blocking request, send `CANCEL`, and measure elapsed time until a subsequent `HEALTH` request completes.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Real per-window MPS inference latency on target hardware is `NOT_OBSERVED` in this audit.

---

### `VIP-AUD-B005` — `INTERRUPTED_UNCERTAIN` is terminal with no supported recovery workflow and `reconcile_interrupted_job()` is unused (CP05-R01)
- **Finding ID:** `VIP-AUD-B005`
- **Concise title:** `INTERRUPTED_UNCERTAIN` permanently locks a library from indexing/relinking/publishing with no resolution path (CP05-R01)
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_library_jobs.py:16-25`, `149-154`, `274-276`, `333-349`; `src/vip_fvs/personal_library_management.py:109-115`; `src/vip_fvs/personal_delivery.py:130-162`
- **Affected component:** Job persistence and lifecycle reconciliation (`JobStore`, `DeliveryService`, `LibraryManagement`)
- **Violated invariant/expected behavior:** When an interrupted job's execution owner is later confirmed inactive and the global lock is free, the user must have a safe, auditable reconciliation path to resume or supersede the job and regain write/index availability for the library.
- **Actual implementation behavior:**
  1. `_TRANSITIONS["INTERRUPTED_UNCERTAIN"] = frozenset()` makes it permanently terminal.
  2. `require_resolved()` permanently blocks `PREPARING`, `RUNNING`, `CANCELLING`, and `INTERRUPTED_UNCERTAIN` from starting new preparations, creating jobs, relinking, retrying, or publishing.
  3. Transitioning to `INTERRUPTED_UNCERTAIN` erases `execution_id = None` (line 275).
  4. `reconcile_interrupted_job()` is never called in `personal_delivery.py` or `personal_library_management.py`, so crashes leaving a job in `PREPARING`/`RUNNING`/`CANCELLING` also lock the library permanently.
- **Failure prerequisites:** Any crash, `SIGKILL`, `PersonalModelExecutionError` other than `QUEUE_FULL`/`RELEASE_MISMATCH` (`personal_library_indexing.py:237-240`), or owner exit during `execute_video_index_job()`.
- **Reachability analysis:** Directly reachable on any transient owner error, timeout, RSS kill, or app crash during indexing.
- **Relevant safeguards:** **Safety is intact**: previous sealed generations remain readable/searchable via `completed_generation()`, and partial outputs are never published.
- **Relevant tests:** No test verifies recovery from `INTERRUPTED_UNCERTAIN` back to indexable state.
- **Minimal reproduction (if safe/available):** Transition a job in `JobStore` to `INTERRUPTED_UNCERTAIN` (or `RUNNING` with no live owner), then call `library_index`, `library_retry`, or `library_relink`; all fail with `JOB_EXECUTION_UNRESOLVED`.
- **Expected user/system impact:** Permanent loss of indexing, retry, and relinking capability for the affected library until manual SQLite modification or library re-creation.
- **Smallest proposed remediation:** Preserve `execution_id` (or store it in `error_code`/audit column) on `INTERRUPTED_UNCERTAIN`, add an explicit `resolve_interrupted_job()` transition (`INTERRUPTED_UNCERTAIN -> FAILED` with reason `RECONCILED_OWNER_ABSENT`) that requires confirmed free `actual-pilot-mps.lock` and inactive owner observation, and invoke `reconcile_interrupted_job()` on `DeliveryService` startup under `preparation.lock`.
- **Proposed regression test:** Crash/interrupt a generated indexing job into `INTERRUPTED_UNCERTAIN`, confirm lock free, call explicit reconciliation, verify prior sealed generation stayed intact, and confirm a fresh index job succeeds.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None on code reachability.

---

### `VIP-AUD-B006` — Production 4-connection cap with 150s read timeout and pre-auth PNG parsing enables local socket exhaustion
- **Finding ID:** `VIP-AUD-B006`
- **Concise title:** Idle production sockets hold the 4-slot cap for 150s and parse PNG payloads before release/queue checks
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_LIMITATION` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_controller.py:267-273`, `282-289`; `src/vip_fvs/personal_model_ipc.py:228-230`
- **Affected component:** `PersonalModelController._accept()`, `_client()`, `Request.from_wire()`
- **Violated invariant/expected behavior:** Local IPC connections from Desktop/MCP should not starve each other via idle socket retention or waste CPU decoding large payloads for unauthorized/mismatched/full-queue requests.
- **Actual implementation behavior:** In production mode, `_accept()` drops new connections when `len(self._connections) >= 4`. Each accepted thread sits in `read_frame(..., timeout=150)`. `Request.from_wire()` runs full base64 + `PIL.Image` decode (`parse_png`) before `FairRequestScheduler.submit()` checks `request.release != self._release` or `QUEUE_FULL`.
- **Failure prerequisites:** Local same-UID process holds 4 open AF_UNIX connections or sends malformed/mismatched release frames with PNG payloads.
- **Reachability analysis:** Restricted to same-UID local processes (socket mode `0o600`, dir `0o700`). Still affects accidental stuck client sockets.
- **Relevant safeguards:** Same-UID Unix permission boundary; payload size limits (`6 MiB` body, `512x512` RGB8 PNG).
- **Relevant tests:** `test_production_queue_pressure_across_clients_and_cancel` (`test_personal_model_controller.py:602-620`) checks scheduler queue cap, not socket-slot exhaustion or pre-check PNG parsing.
- **Minimal reproduction (if safe/available):** Open 4 idle AF_UNIX connections to `owner.sock` in production mode; a 5th connection is immediately closed by `_accept()`.
- **Expected user/system impact:** Temporary denial of service for Desktop/MCP until idle sockets time out (150s) or close.
- **Smallest proposed remediation:** Lower idle read timeout between frames (or enforce a short initial frame timeout, e.g. 10s), and check `release` / `QUEUE_FULL` before running `parse_png()`.
- **Proposed regression test:** Open 4 idle connections and verify timeout or per-client slot fairness prevents starving a legitimate request.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None significant.

---

### `VIP-AUD-B007` — `Operation.HEALTH` is serialized behind active `EMBED_VIDEOS` requests, causing `ensure_owner()` timeout during indexing
- **Finding ID:** `VIP-AUD-B007`
- **Concise title:** `Operation.HEALTH` queues behind active inference on the single dispatcher thread, breaking `ensure_owner()` startup during indexing
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_controller.py:46`, `175-214`; `src/vip_fvs/personal_delivery.py:284`
- **Affected component:** `FairRequestScheduler._run()` and `ensure_owner()`
- **Violated invariant/expected behavior:** Lightweight owner liveness probes (`HEALTH`) must respond promptly even while the worker is executing a long-running `EMBED_VIDEOS` or `EMBED_TEXTS` request.
- **Actual implementation behavior:** `FairRequestScheduler.submit()` enqueues `Operation.HEALTH` into the exact same round-robin queue as `EMBED_VIDEOS`. The single dispatcher thread (`_run`) blocks inside `self._guardian.request(worker_request, timeout=120)` while indexing a window. Meanwhile, `run_surface()` calls `ensure_owner(..., lambda: client._exchange(Operation.HEALTH, (), timeout=5))`. If any active video window takes longer than 5s (or if queued requests ahead of `HEALTH` total >5s), `HEALTH` times out and the new surface fails to start.
- **Failure prerequisites:** One surface (`personal-desktop`) is actively running `embed_videos` (or slow `embed_texts`) taking >5s while a second surface (`personal-mcp` or restarted `personal-desktop`) runs `ensure_owner()`.
- **Reachability analysis:** Directly reachable during normal concurrent Desktop + MCP use while indexing a library.
- **Relevant safeguards:** None prevent `HEALTH` from blocking behind `_guardian.request()`.
- **Relevant tests:** `test_release_mismatch_refuses_and_health_is_correlated` (`test_personal_model_controller.py:154-167`) sends `HEALTH` only when the scheduler is completely idle.
- **Minimal reproduction (if safe/available):** Submit a `block` request on client `a` with `FakeGuardian`, then submit `HEALTH` on client `b` with a 0.2s timeout; `HEALTH` times out without returning.
- **Expected user/system impact:** `personal-mcp` fails to attach/start whenever `personal-desktop` is actively indexing a >5s window or queue.
- **Smallest proposed remediation:** Short-circuit `Operation.HEALTH` directly inside `FairRequestScheduler.submit()` (after `release` validation) by inspecting `self._guardian.guardian_alive` and `self._guardian.lifecycle` without enqueueing behind `_active`.
- **Proposed regression test:** Hold `FakeGuardian.request()` blocked in client `a`, submit `Operation.HEALTH` from client `b` with `timeout=0.5`, and assert `OK`/`READY` returns immediately without waiting for `guardian.release`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact per-window MPS latency on user hardware is `NOT_OBSERVED`.

---

### `VIP-AUD-B008` — No owner reconnect or relaunch in `DeliveryService` after mid-session owner exit
- **Finding ID:** `VIP-AUD-B008`
- **Concise title:** `DeliveryService` never re-attaches or respawns if the shared `owner` exits mid-session
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_LIMITATION` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:276-315`
- **Affected component:** `run_surface()` lifecycle management
- **Violated invariant/expected behavior:** If the shared owner exits due to a transient failure/RSS limit while a surface remains open, the user should be able to recover without necessarily restarting the host app.
- **Actual implementation behavior:** `ensure_owner()` is called exactly once at surface startup (line 284). The `client` holds a static `socket_path` and never re-invokes `ensure_owner()` or `guardian.restart()`.
- **Failure prerequisites:** `owner` terminates while `personal-desktop` or `personal-mcp` stays open.
- **Reachability analysis:** Directly reachable after any worker RSS limit kill or owner crash.
- **Relevant safeguards:** Fail-closed (`SHARED_OWNER_UNAVAILABLE`). No silent retry/replay of failed requests.
- **Relevant tests:** None.
- **Minimal reproduction (if safe/available):** N/A (static inspection).
- **Expected user/system impact:** User must quit and relaunch both Desktop and MCP (which also hits `VIP-AUD-B001` if `owner.sock` was left behind).
- **Smallest proposed remediation:** Provide explicit user-triggered retry/relaunch guidance in UI diagnostics; avoid silent automatic replay of in-flight requests.
- **Proposed regression test:** N/A (availability design boundary).
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None.

---

### `VIP-AUD-B009` — Unread asynchronous `worker_exited` causes `WorkerGuardian` IPC framing desynchronization across `request()` → `restart()`
- **Finding ID:** `VIP-AUD-B009`
- **Concise title:** Stale asynchronous `worker_exited` message desynchronizes `WorkerGuardian` ↔ `_guardian_main` request/response framing
- **Workstream:** `B`
- **Severity:** `P1`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_guardian.py:331-342`, `398-401`, `603-660`
- **Affected component:** `WorkerGuardian.request()`, `WorkerGuardian.restart()`, `_guardian_main()`
- **Violated invariant/expected behavior:** Every `request()` and `restart()` on `WorkerGuardian` must read the response corresponding to *that* command, never a stale unsolicited event left in the pipe.
- **Actual implementation behavior:**
  1. When a worker crashes while idle, `_guardian_main` (line 341) sends `{"kind": "worker_exited", "exitcode": ...}` unsolicited onto `controller_connection`.
  2. When the Controller next calls `request()` (line 611), it sends `{"kind": "request", ...}` and calls `_receive()` (line 614), which pops the **stale** `worker_exited`, sets `FAILED_WORKER_UNAVAILABLE`, and raises `GUARDIAN_ERROR("WORKER_EXITED")`.
  3. Meanwhile, `_guardian_main` (line 357) processes the `{"kind": "request", ...}`, sees `worker_process is None`, and sends `{"kind": "error", "code": "WORKER_UNAVAILABLE"}` (line 399), which remains **unread in the pipe**.
  4. When the caller then calls `restart()` (line 645), it sends `{"kind": "restart"}` and `_receive()` (line 648) pops the **stale** `{"kind": "error", "code": "WORKER_UNAVAILABLE"}` and raises `GuardianError("WORKER_UNAVAILABLE")` — while `_guardian_main` simultaneously spawns a new worker and writes `{"kind": "ready"}` unread into the pipe!
- **Failure prerequisites:** Worker exits unexpectedly while idle (no active `request()` in flight), followed by `request()` and then `restart()`.
- **Reachability analysis:** Directly reachable on worker crash/OOM between queries or indexing windows.
- **Relevant safeguards:** `restart()` handles `worker_exited` in its loop (line 649), showing the author anticipated unsolicited `worker_exited`, but forgot to drain it in `request()` and forgot the 1-message offset caused by returning early on `worker_exited` after sending `request`.
- **Relevant tests:** `test_worker_crash_is_confirmed_before_explicit_restart_and_lock_handoff` (`test_personal_model_guardian.py:142-155`) crashes the worker *during* an active command, so `worker_exited` is never emitted while idle.
- **Minimal reproduction (if safe/available):** Start `WorkerGuardian` with a short-lived worker (`_short_lived_worker`, `lifetime=0.2`), sleep 0.5s so `_guardian_main` sends `worker_exited` while idle, call `guardian.request(...)` (raises `WORKER_EXITED`), then call `guardian.restart()` (reads stale `WORKER_UNAVAILABLE` and fails while worker spawns).
- **Expected user/system impact:** Explicit `restart()` after an idle worker crash fails spuriously and permanently desynchronizes the Guardian IPC pipe, requiring full owner teardown.
- **Smallest proposed remediation:** In `WorkerGuardian.request()`, loop on `_receive()` to discard unsolicited `worker_exited` messages (recording `_state = "FAILED_WORKER_UNAVAILABLE"` and draining until the correlated response to the sent `request` arrives) — or even better, add a monotonic command sequence number to every Controller↔Guardian command and reply and reject/drain mismatched unsolicited events.
- **Proposed regression test:** Add a test in `test_personal_model_guardian.py` using `_short_lived_worker(lifetime=0.2)`: wait for exit while idle, assert `request()` fails with `WORKER_UNAVAILABLE` / `WORKER_EXITED`, then assert `restart()` succeeds cleanly and serves the next request.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None; exact line-by-line control flow is deterministic.

---

### `VIP-AUD-B010` — `PersonalModelController.close()` skips joining client threads and `DeliveryService` joins indexing threads indefinitely on Desktop exit
- **Finding ID:** `VIP-AUD-B010`
- **Concise title:** Unbounded `thread.join()` on Desktop shutdown hangs exit during active indexing
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_LIMITATION` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:293-294`; `src/vip_fvs/personal_model_controller.py:299-311`
- **Affected component:** `run_surface()` Desktop shutdown path
- **Violated invariant/expected behavior:** Closing `personal-desktop` should transition active indexing safely and terminate within a bounded grace period (or signal cooperative cancellation before waiting).
- **Actual implementation behavior:** On `run_stdio()` exit, `personal_delivery.py:293-294` calls `for thread in service.threads: thread.join()` with no timeout and without marking active jobs `CANCELLING`.
- **Failure prerequisites:** User quits Desktop while an indexing thread is running `decode_windows()` or `embed_videos()`.
- **Reachability analysis:** Directly reachable during normal app quit while indexing.
- **Relevant safeguards:** `live_index_execution`'s `finally` (`personal_library_indexing.py:344-350`) transitions interrupted jobs to `INTERRUPTED_UNCERTAIN` if the thread eventually finishes.
- **Relevant tests:** None.
- **Minimal reproduction (if safe/available):** N/A (static inspection).
- **Expected user/system impact:** Desktop process appears hung on quit for minutes until the current video decode/embed batch finishes.
- **Smallest proposed remediation:** Request cancellation on active library jobs before joining, and/or use a bounded join timeout with explicit exit logging.
- **Proposed regression test:** Start a stubbed indexing thread, trigger Desktop bridge EOF, and assert shutdown completes within bounded timeout.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None.

---

### `VIP-AUD-B011` — `sample_process_rss_bytes()` does not measure MPS driver memory and `guard_mps()` cannot catch mid-inference spikes
- **Finding ID:** `VIP-AUD-B011`
- **Concise title:** RSS monitor excludes MPS driver allocation and `guard_mps()` runs only synchronously before/after inference
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_LIMITATION` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_model_resources.py:1-5`, `37-60`; `src/vip_fvs/personal_production.py:231-242`, `325-336`
- **Affected component:** Memory accounting (`ProcessRSSMonitor`, `guard_mps`)
- **Violated invariant/expected behavior:** Documentation and operators should treat RSS limits as host resident-memory observations only, not hard MPS VRAM ceilings.
- **Actual implementation behavior:** `sample_process_rss_bytes()` reads `PROC_PIDTASKINFO.pti_resident_size` on Darwin (explicitly documented as not MPS driver allocation or a hard ceiling). `guard_mps()` calls `torch.mps.set_per_process_memory_fraction(...)` once at startup and checks `current_allocated_memory()` before/after `infer()`.
- **Failure prerequisites:** Native MPS allocation spike during a single `encode_query` or `encode` call.
- **Reachability analysis:** Structural property of the current design.
- **Relevant safeguards:** Explicitly documented in module docstring; `set_per_process_memory_fraction` provides best-effort driver cap.
- **Relevant tests:** `test_monitor_reports_sample_and_threshold_as_distinct_rss_values` (`test_personal_model_resources.py:11-20`) verifies RSS is kept distinct from MPS telemetry.
- **Minimal reproduction (if safe/available):** N/A (documented limitation).
- **Expected user/system impact:** An MPS allocation spike during a single inference call may fail via Metal OOM rather than cleanly triggering `WORKER_RSS_THRESHOLD_EXCEEDED`.
- **Smallest proposed remediation:** Retain accurate documentation; no architectural change recommended under completion-first policy unless OOM is empirically reproduced.
- **Proposed regression test:** N/A (existing boundary test covers schema separation).
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Real peak MPS memory usage on target hardware is `NOT_OBSERVED`.

---

### `VIP-AUD-B012` — `launch()` polls `owner.sock.exists()` before `PersonalModelController` finishes `chmod()` and `listen(16)`
- **Finding ID:** `VIP-AUD-B012`
- **Concise title:** Startup race between `PersonalModelController.bind()` and `listen(16)` vs `launch()` polling `owner.sock.exists()`
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_DEFECT` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `src/vip_fvs/personal_delivery.py:270-274`; `src/vip_fvs/personal_model_controller.py:241-244`
- **Affected component:** Owner cold-start readiness synchronization
- **Violated invariant/expected behavior:** `launch()` must not return until the owner socket is actually listening and accepting connections.
- **Actual implementation behavior:** `PersonalModelController.__init__()` calls `bind()` (creating `owner.sock` on disk), then `lstat()`, then `chmod(0o600)`, then `listen(16)`. `launch()` returns as soon as `(state / "owner.sock").exists()` is `True`, racing straight into `client._exchange(Operation.HEALTH, ...)` which can hit `ECONNREFUSED`.
- **Failure prerequisites:** `launch()`'s 50ms poll observes `owner.sock` during the window between `bind()` and `listen(16)`.
- **Reachability analysis:** Timing-dependent race on every cold owner start or rapid restart.
- **Relevant safeguards:** `startup.lock` prevents two simultaneous launchers from racing each other, but does not synchronize `launch()` with the spawned `owner` process's `listen(16)`.
- **Relevant tests:** None.
- **Minimal reproduction (if safe/available):** Pause between `bind()` and `listen(16)` via monkeypatch; `launch()` returns early and `ensure_owner()` fails with `SHARED_OWNER_UNAVAILABLE`.
- **Expected user/system impact:** Intermittent cold-start or rapid-restart failure requiring manual relaunch (and if combined with `VIP-AUD-B001`, may appear sticky if owner also fails).
- **Smallest proposed remediation:** Bind a temporary socket path in `state`, call `chmod(0o600)` and `listen(16)`, then atomically `os.replace()` (or rename) to `owner.sock` — or probe `connect()` inside `launch()` before returning.
- **Proposed regression test:** Monkeypatch a brief delay between `bind()` and `listen(16)` in `PersonalModelController` and verify `launch()` waits until `listen(16)` completes.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact probability on macOS scheduler without artificial delay (`NOT_OBSERVED`).

---

### `VIP-AUD-B013` — `test_rapid_generated_handoffs` and OP03-R01 regression tests do not exercise concurrent restart or `production_worker` startup
- **Finding ID:** `VIP-AUD-B013`
- **Concise title:** OP03-R01 regression tests cover sequential toy handoffs only, not concurrent restarts or `owner.sock` / `production_worker` startup
- **Workstream:** `B`
- **Severity:** `P2`
- **Confidence:** `HIGH`
- **Verification disposition:** `VERIFIED_LIMITATION` (initial proposal; final set by verifier)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `tests/vip_fvs/unit/test_personal_model_guardian.py:343-351`, `375-420`; `docs/agent-runs/2026-12-19-operational-delivery/STATUS.md:6`, `12-16`
- **Affected component:** OP03-R01 regression coverage
- **Violated invariant/expected behavior:** Regression tests claiming rapid-restart coverage should match the failure mode described in `STATUS.md` ("rapid simultaneous restart").
- **Actual implementation behavior:** `test_rapid_generated_handoffs` runs 20 *sequential* `WorkerGuardian.close()` → `WorkerGuardian(...)` cycles using `_echo_worker` (tiny script, no `torch`/model imports, no `PersonalModelController`, no `owner.sock`, no `startup.lock`). `test_constructor_requires_live_permission` uses a mock in-process `Channel`.
- **Failure prerequisites:** N/A (coverage gap).
- **Reachability analysis:** Leaves concurrent restart races, stale socket lockouts (`VIP-AUD-B001`), `bind`/`listen` race (`VIP-AUD-B012`), and idle `worker_exited` desync (`VIP-AUD-B009`) untested.
- **Relevant safeguards:** `test_no_construction_when_initial_rss_excessive` and `test_rss_threshold_during_construction_terminates_and_reaps_worker` do meaningfully verify the new lock-bound RSS gate.
- **Relevant tests:** Lines cited above.
- **Minimal reproduction (if safe/available):** N/A (test review).
- **Expected user/system impact:** Overconfidence in rapid-restart reliability before installed acceptance.
- **Smallest proposed remediation:** Add two targeted offline generated-fixture tests: (1) overlapping concurrent `WorkerGuardian` startup attempts on the same lock (asserting exactly one constructs and the loser fails cleanly with `WORKER_LOCK_BUSY`), and (2) rapid sequential `WorkerGuardian + PersonalModelController` restart verifying clean `owner.sock` handoff and `HEALTH` response.
- **Proposed regression test:** Described in remediation above.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Root cause of earlier real-hardware failed rapid restarts remains unconfirmed (`STATUS.md:14`).
