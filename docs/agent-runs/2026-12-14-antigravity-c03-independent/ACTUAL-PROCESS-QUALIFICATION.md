# UNI-H3-C03 — Actual-Process Qualification Record

- **Evidence Class:** `MEASURED` (synthetic, model-free local Python fixtures under explicit Section 11 authority; distinct from synthetic in-memory unit tests and from production/real-media qualification).
- **Toolchain:** macOS 27.0.1 (Build 26A434, `arm64`), Xcode 27.2 (Build 27B52), Apple Swift 6.4.2 (`xcrun swift`), Python 3.14.9 (`/usr/bin/python3`).
- **Authorized Fixture Launch Budget:** 11 maximum across the entire assignment.
- **Actual Cumulative Fixture Launches Used:** **9 / 11** (2 early transport probe + 7 six-case qualification; 2 reserve unused; 0 retries).

## 1. Early Darwin Transport Read Investigation (Launches #1–#2 of 11)

Before writing production transport code, a minimal 2-launch experiment compared `FileHandle.read(upToCount: 65_537)` against POSIX `Darwin.read(fd, &buf, 65_537)` against an identical Python fixture (`signal.alarm(18)`, flushes a 107-byte NDJSON response immediately, then sleeps 2.0s before exiting cleanly):

| Launch | Read API | Child Flush (`ms`) | Read Return (`ms`) | Child Alive Immediately After Read | Termination Status / Reason | Classification |
|---:|---|---:|---:|---|---|---|
| 1 | `FileHandle.read(upToCount: 65_537)` | `0.12` | `2026.67` | Race before reaper; child already printed `CHILD_EXIT_NORMAL` at `2002.08 ms` | `0` / `exit` | **Hypothesis B VERIFIED** — blocked until EOF / child termination despite prompt flush. |
| 2 | POSIX `Darwin.read(fd, &buf, 65_537)` | `0.04` | `40.73` | `true` (never reached `CHILD_EXIT_NORMAL`) | `15` (`SIGTERM`) / `uncaughtSignal` | **Hypothesis A VERIFIED** — returned promptly while child remained alive. |

**Conclusion:** `FileHandle.read(upToCount: N)` on Darwin loops until `N` bytes or EOF, directly explaining the 36.5s (2 × 18s alarm) failure in Codex EX-077 Case 6. Our `ProcessBridgeSession` therefore uses POSIX `Darwin.poll([stdoutFd, wakeReadFd])` + single `Darwin.read()` + `F_SETNOSIGPIPE` on write descriptors.

## 2. Six-Case Operational Qualification (Launches #3–#9 of 11)

Executed sequentially with fail-closed pre-launch reservation ledger, explicit opt-in (`VIP_C03_QUALIFICATION_CASE`), 18s child `signal.alarm(18)`, 5s coordination waits, 30s per-case deadline, stop-on-first-failure, and zero retries. All 6 tests fail-closed skipped when invoked without `VIP_C03_QUALIFICATION_CASE`.

| Case | Test Method | Launches | Measured Test Duration (`ms`) | Child-Authored Events Observed | Disposition |
|---:|---|---:|---:|---|---|
| 1 | `testCase1_InitialStartupStopOverlapAfterChildCreationBeforeInstall` | 1 (3/11) | `94.76` | `ready`, `sigterm_received` | **PASS** (`VERIFIED`) |
| 2 | `testCase2_BlockedChildIOInterruptionAndCallerUnwind` | 1 (4/11) | `65.51` | `ready`, `request_consumed`, `sigterm_received` | **PASS** (`VERIFIED`) |
| 3 | `testCase3_ChildExitAfterRequestSubmissionTypedUncertaintyAndRetirement` | 1 (5/11) | `51.40` | `ready`, `request_consumed`, `exiting_without_response` | **PASS** (`VERIFIED`) |
| 4 | `testCase4_WrongGenerationCleanupRejectionThenExactGenerationRetirement` | 1 (6/11) | `53.24` | `ready`, 2×(`request_consumed`, `response_flushed`), `sigterm_received` | **PASS** (`VERIFIED`) |
| 5 | `testCase5_DiscoveryModelDeinitAfterConfirmedFixtureReadiness` | 1 (7/11) | `50.66` | `ready` (confirmed before deinit), `sigterm_received` | **PASS** (`VERIFIED`) |
| 6 | `testCase6_ReplacementStartsAfterRetirementAndGenBRespondsPromptlyWhileAlive` | 2 (9/11) | `103.68` (`genA_resp=0.52 ms`, `genB_resp=0.32 ms`) | Gen A & Gen B each: `ready`, `request_consumed`, `response_flushed`, `sigterm_received`; distinct PIDs; Gen B confirmed `isRunning == true` immediately after decode | **PASS** (`VERIFIED`) |

Post-run OS liveness check (`kill(pid, 0)`) confirmed **0 live orphan fixture processes** across all 7 qualification PIDs.

## 3. Evidence Limitations

- All 9 launches used synthetic, model-free local Python fixtures (`-u -c ...`), NOT real `vip_fvs.bridge` with real archives, real media, real EG2/Local V2 models, or GUI activation.
- Direct kernel-level private pipe-closure timing is `NOT_OBSERVED` independently of controller retirement (`terminationHandler` + `wait` + `closeHandlesAfterUnwind`) and post-run `kill(pid, 0)` non-existence check.
- Real-archive, real-model, GUI, and production readiness remain `NOT_OBSERVED` and outside C03 scope.
