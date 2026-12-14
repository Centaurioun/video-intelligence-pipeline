# UNI-H3-C03 — Actual-Process Qualification Record

- **Evidence Class:** `MEASURED` (synthetic, model-free local Python fixtures under explicit Section 11 authority; distinct from synthetic in-memory unit tests and from production/real-media qualification).
- **Toolchain:** macOS 27.0.1 (Build 26A434, `arm64`), Xcode 27.2 (Build 27B52), Apple Swift 6.4.2 (`xcrun swift`), Python 3.14.9 (`/usr/bin/python3`).
- **Authorized Fixture Launch Budget:** 11 maximum across the entire assignment.
- **Actual Cumulative Fixture Launches Used:** **10 / 11** (2 early transport probe + 7 initial six-case qualification on `2ff3a7d6` + 1 targeted post-remediation Case 3 re-verification on `814bc77c`; **1 reserve launch remaining unused**; 0 retries).

## 1. Early Darwin Transport Read Investigation (Launches #1–#2 of 11)

Before writing production transport code, a minimal 2-launch experiment compared `FileHandle.read(upToCount: 65_537)` against POSIX `Darwin.read(fd, &buf, 65_537)` against an identical Python fixture (`signal.alarm(18)`, flushes a 107-byte NDJSON response immediately, then sleeps 2.0s before exiting cleanly):

| Launch | Read API | Child Flush (`ms`) | Read Return (`ms`) | Child Alive Immediately After Read | Termination Status / Reason | Classification |
|---:|---|---:|---:|---|---|---|
| 1 | `FileHandle.read(upToCount: 65_537)` | `0.12` | `2026.67` | Race before reaper; child already printed `CHILD_EXIT_NORMAL` at `2002.08 ms` | `0` / `exit` | **Hypothesis B VERIFIED** — blocked until EOF / child termination despite prompt flush. |
| 2 | POSIX `Darwin.read(fd, &buf, 65_537)` | `0.04` | `40.73` | `true` (never reached `CHILD_EXIT_NORMAL`) | `15` (`SIGTERM`) / `uncaughtSignal` | **Hypothesis A VERIFIED** — returned promptly while child remained alive. |

**Conclusion:** `FileHandle.read(upToCount: N)` on Darwin loops until `N` bytes or EOF, directly explaining the 36.5s (2 × 18s alarm) failure in Codex EX-077 Case 6. Our `ProcessBridgeSession` therefore uses POSIX `Darwin.poll([stdoutFd, wakeReadFd])` + single `Darwin.read()` + `F_SETNOSIGPIPE` on write descriptors.

## 2. Six-Case Operational Qualification on `2ff3a7d6` (Launches #3–#9 of 11)

Executed sequentially against initial signed implementation commit `2ff3a7d6e6c4560211925b3f68bc42a1c86c89c2` with fail-closed pre-launch reservation ledger, explicit opt-in (`VIP_C03_QUALIFICATION_CASE`), 18s child `signal.alarm(18)`, 5s coordination waits, 30s per-case deadline, stop-on-first-failure, and zero retries. All 6 tests fail-closed skipped when invoked without `VIP_C03_QUALIFICATION_CASE`.

| Case | Test Method | Launches | Measured Test Duration (`ms`) | Child-Authored Events Observed | Disposition |
|---:|---|---:|---:|---|---|
| 1 | `testCase1_InitialStartupStopOverlapAfterChildCreationBeforeInstall` | 1 (3/11) | `94.76` | `ready`, `sigterm_received` | **PASS** (`VERIFIED` on `2ff3a7d6`) |
| 2 | `testCase2_BlockedChildIOInterruptionAndCallerUnwind` | 1 (4/11) | `65.51` | `ready`, `request_consumed`, `sigterm_received` | **PASS** (`VERIFIED` on `2ff3a7d6`) |
| 3 | `testCase3_ChildExitAfterRequestSubmissionTypedUncertaintyAndRetirement` | 1 (5/11) | `51.40` | `ready`, `request_consumed`, `exiting_without_response` | **PASS** (`VERIFIED` on `2ff3a7d6`; re-verified on `814bc77c` below) |
| 4 | `testCase4_WrongGenerationCleanupRejectionThenExactGenerationRetirement` | 1 (6/11) | `53.24` | `ready`, 2×(`request_consumed`, `response_flushed`), `sigterm_received` | **PASS** (`VERIFIED` on `2ff3a7d6`) |
| 5 | `testCase5_DiscoveryModelDeinitAfterConfirmedFixtureReadiness` | 1 (7/11) | `50.66` | `ready` (confirmed before deinit), `sigterm_received` | **PASS** (`VERIFIED` on `2ff3a7d6`) |
| 6 | `testCase6_ReplacementStartsAfterRetirementAndGenBRespondsPromptlyWhileAlive` | 2 (9/11) | `103.68` (`genA_resp=0.52 ms`, `genB_resp=0.32 ms`) | Gen A & Gen B each: `ready`, `request_consumed`, `response_flushed`, `sigterm_received`; distinct PIDs; Gen B confirmed `isRunning == true` immediately after decode | **PASS** (`VERIFIED` on `2ff3a7d6`) |

Post-run OS liveness check (`kill(pid, 0)`) confirmed **0 live orphan fixture processes** across all 7 qualification PIDs.

## 3. Post-Remediation Targeted Verification on `814bc77c` (Launch #10 of 11)

Following post-review remediation commit `814bc77c99b90f05df340066548012dfcdf03d9e` (which removed `interruptIO()` from child-exit paths so buffered stdout drains cleanly and EOF maps to `BridgeError.processExited`, plus exclusive stderr drainer ownership and `POLLNVAL` handling), a targeted single-launch re-verification of Case 3 was executed against `814bc77c`:

| Case | Test Method | Launches | Commit Tested | Disposition |
|---:|---|---:|---|---|
| 3 | `testCase3_ChildExitAfterRequestSubmissionTypedUncertaintyAndRetirement` | 1 (10/11) | `814bc77c99b90f05df340066548012dfcdf03d9e` | **PASS** (`VERIFIED`; 0 live orphans) |

**Commit-Coverage Scope Note:** Cases 1, 2, 4, 5, and 6 were measured physically on `2ff3a7d6` and were **not** re-run physically on `814bc77c` (preserving 1 unused launch in the 11-launch budget); Case 3 was re-verified physically on `814bc77c`. All post-remediation lifecycle, transport, and wire-codec changes on `814bc77c` are additionally covered by the 100-test (94 passed, 6 skipped) model-free Swift test suite including 6 new regression tests.

## 4. Evidence Limitations

- All 10 launches used synthetic, model-free local Python fixtures (`-u -c ...`), NOT real `vip_fvs.bridge` with real archives, real media, real EG2/Local V2 models, or GUI activation.
- Cases 1, 2, 4, 5, and 6 physical fixture runs were executed on `2ff3a7d6` (prior to remediation commit `814bc77c`); only Case 3 was re-executed physically on `814bc77c`.
- Direct kernel-level private pipe-closure timing is `NOT_OBSERVED` independently of controller retirement (`terminationHandler` + `wait` + `closeHandlesAfterUnwind`) and post-run `kill(pid, 0)` non-existence check.
- Real-archive, real-model, GUI, and production readiness remain `NOT_OBSERVED` and outside C03 scope.
