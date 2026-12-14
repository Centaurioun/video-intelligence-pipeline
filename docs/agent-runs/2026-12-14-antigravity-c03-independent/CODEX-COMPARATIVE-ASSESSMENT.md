# UNI-H3-C03 — Comparative Assessment: Antigravity vs Frozen Codex Candidate

- **Antigravity Candidate:** `antigravity/vip-c03-independent-implementation-20261214` (independent implementation from B02 `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`)
- **Frozen Codex Candidate:** PR #367 at `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0` (EX-077 diagnostic at `ec3e4725bb7e5cf49698b3f703c9df13bedf15f9`)
- **Code Reuse:** Zero source code was copied or cherry-picked from the Codex candidate. Both candidates target the same frozen B02 baseline, C02 convergence spec, and Python `vip_fvs.bridge` protocol v1.

## Evidence-Based Comparison Matrix

| Criterion | Frozen Codex Candidate (`b39f993c`) | Antigravity Candidate (`antigravity/vip-c03-independent-implementation-20261214`) | Evidence Basis |
|---|---|---|---|
| **Physical I/O & Prompt Read While Alive** | Uses `session.output.read(upToCount: maximumBridgeLineBytes + 1)` (`BridgeTransport.swift:200`). Blocks until EOF/child exit on Darwin pipes. | Uses POSIX `Darwin.poll([stdoutFd, wakeReadFd])` + single `Darwin.read()` + `F_SETNOSIGPIPE`. Returns in `< 1 ms` while child stays alive. | `MEASURED` (Launches #1–#2 probe + Case 6 `0.32 ms` vs Codex EX-077 `36.507 s` failure). |
| **Actual-Process Qualification (6 Cases)** | `NOT ACCEPTED / BLOCKED`: Cases 1–4 passed (Case 4 reservation-order deviation), Case 5 `PASS_WITH_LIMITATION` (readiness unobserved), Case 6 **FAILED** at `36.507 s`. | **6/6 PASS (`VERIFIED`)** in `50–104 ms` per case; Case 5 confirmed child-authored `ready` before `deinit`; Case 6 Gen B alive immediately after `0.32 ms` response; 9/11 launches total. | `MEASURED` (EX-077 report vs Antigravity qualification ledger). |
| **Lifecycle Ownership & Concurrency** | Value-type state machine + `BridgeLifecycle.swift` (460 lines) + `BridgeTransport.swift` (256 lines). | Pure `BridgeLifecycleStateMachine` + single `NSCondition` coordinator (`BridgeLifecycle.swift`, 951 lines) + `BridgeTransport.swift` (423 lines); zero lock held across I/O or waits. | `VERIFIED` (source inspection + unit/adversarial tests). |
| **Code Footprint in `VIPDesktopApp.swift`** | Net **+965 lines** (`+1096 / -131`) added to `VIPDesktopApp.swift`. | Net **-292 lines** (`+39 / -331`) removed from `VIPDesktopApp.swift` by cleanly extracting bridge concerns. | `VERIFIED` (`git diff --stat`). |
| **Typed Operation & Envelope Test Breadth** | **Stronger raw synthetic test volume:** `BridgeEnvelopeTests.swift` adds `+1,625` lines of exhaustive per-operation field tests. | Focused cross-language fixture suite (`wire_contract_fixtures.json` + Python + Swift), 88 Swift tests + 30 Python tests + 4 guard-falsification mutation checks. | `VERIFIED` (`git diff --stat` + test execution). |
| **Backward Compatibility & C04/C05 Readiness** | Preserves `PersonalLocalDiscoveryClient`, legacy playback, and N4 views; does not modify `Package.swift` or Python production source. | Preserves `PersonalLocalDiscoveryClient`, legacy vs aggregate exact-pair playback, `NO_MATCH`/`ABSTAIN`, and fixes B02 `localV2Selected` nesting; zero changes to C04 files, `Package.swift`, or Python production source. | `VERIFIED` (full Swift + Python suites). |
| **Additional Dependencies** | None. | None (Foundation + Darwin POSIX + CryptoKit already in macOS 14 SDK). | `VERIFIED` (`Package.swift` unchanged). |

## Balanced Summary for Principal Architect

- **Where Antigravity has stronger evidence:** Proven Darwin physical pipe I/O (`poll` + `Darwin.read` + `wakePipe`), 6/6 actual-process qualification PASS on first run (including confirmed readiness in Case 5 and sub-millisecond live-child replacement in Case 6), cleaner extraction out of `VIPDesktopApp.swift`, and 4/4 killed guard-falsification mutation checks.
- **Where Codex has stronger evidence:** Larger volume of synthetic per-field envelope unit tests in `BridgeEnvelopeTests.swift` (`+1,625` lines).
- **Unverified in both candidates:** Real `vip_fvs.bridge` archive/model execution, GUI interaction, C05 presentation integration, and production readiness remain `NOT_OBSERVED` in both lanes.
