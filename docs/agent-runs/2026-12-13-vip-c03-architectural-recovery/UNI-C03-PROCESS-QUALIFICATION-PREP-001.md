# UNI-C03 Process Qualification Preparation Packet

**Status:** EX-076 EXECUTION STOPPED AT CASE 6 — operational qualification not accepted
**Authority:** VIP-EX-072 through VIP-EX-076
**Candidate under qualification:** `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0`
**Candidate disposition:** `ACCEPTED_SYNTHETIC — OPERATIONAL_QUALIFICATION_PENDING`

**Harness candidate:** `2ba8454acb433821e5f4c6feb8038aab9631024f` (tree `480d95b6dbfbe00baff256deffa87b73b5724973`), branch `codex/vip-c03-process-qualification-harness-20261214`, Draft PR [#369](https://github.com/Centaurioun/video-intelligence-pipeline/pull/369). EX-075 final review accepted this exact candidate; EX-076 released six actual-process cases under a seven-launch maximum. Earlier harness commits and reviews remain historical evidence.

## Purpose and boundaries

Prepare a bounded macOS process qualification for the frozen C03 startup/custody candidate. This packet authorizes planning and evidence preparation only. It does not authorize launching the app or a child process, running the process-launch test, changing the frozen candidate, or claiming operational qualification.

The current synthetic evidence remains separate: the executor reported 154 passing tests with the existing process-launch/restart test excluded. The independent final review was static-only. Actual Darwin process behavior remains `NOT_OBSERVED`.

## Exact candidate and environment predicates

Before any later authorized execution, record and require:

- Repository: `Centaurioun/video-intelligence-pipeline`.
- Candidate branch and commit: `codex/vip-c03-unified-startup-custody-20261214` at `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0`.
- Candidate tree: `3acfc6112d6a82794cf420efadfbcaaced4029c8`.
- Candidate PR: [#367, draft](https://github.com/Centaurioun/video-intelligence-pipeline/pull/367).
- Working tree clean and exact-candidate verification successful in a dedicated isolated worktree. Do not checkout or write in the frozen candidate worktree.
- macOS host and Xcode/Swift versions captured in the run receipt. The previously observed toolchain is Swift 6.3.3, Xcode 27.2 (27B52), macOS SDK 27.2; reconfirm at execution time.
- No media, model, provider, archive, network service, or production application dependency is part of this qualification.

If the branch, candidate, tree, or checkout differs, stop before launching any process and report the exact discrepancy.

## Existing harness and released preparation scope

The historical process test `BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` in `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` is unsuitable and must not be run under the qualification budget. Independent inspection found its Python response omits the currently required `candidates` array and the test has no explicit final bridge shutdown. This is a fixture limitation, not a demonstrated production-source defect. Do not include it in the future qualification command or launch budget.

The six cases need focused process fixtures/assertions. VIP-EX-073 releases the following isolated test-only write ceiling for harness preparation:

- Add exactly `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift` on a separate branch/worktree based on the accepted candidate.
- Keep Python fixture programs inline in that Swift test file; do not add package resources or modify `Package.swift`.
- No product source, existing candidate path, frozen candidate ref, PR #367, PR #364, or PR #365 may be changed.
- A test-only forwarding controller may synchronize or record calls but must forward physical interruption, cleanup, and retirement through production `ProcessBridgeChildController`; it may not replace physical retirement.
- This packet adds no harness source; the separate harness candidate is now present and independently reviewed at the exact identity recorded above. Actual process execution remains held.

## Qualification cases

Run each case as an individually named test and retain a case-level receipt. The fixture should write only to a unique temporary directory created for that test, use a per-run marker/event log with restrictive local permissions, and return request IDs and generation IDs needed for assertions.

1. **Startup/stop overlap.** Use a deterministic forwarding-controller barrier after production `ProcessBridgeChildController` has created the real child but before its `start` call returns to lifecycle installation. Race stop intent against installation; prove stop fences activation and no replacement is admitted. Delaying only the Python response is insufficient.
2. **Blocked I/O interruption and unwind.** Have one child accept a request and deliberately withhold the response. Interrupt the exact generation; prove the blocked read unwinds, caller and I/O-worker cleanup finish within the timeout, pipes retire, and unresolved custody prevents restart.
3. **Child exit after request submission.** Have the fixture record the submitted request ID and exit with a known status before sending a response. Prove the caller receives the defined failure outcome, the exact process exit is observed, and no response from that generation is misattributed to a later request.
4. **Exact-generation process and pipe retirement.** Submit a wrong/stale generation to cleanup and prove it cannot retire the live process. Then retire the matching generation and distinguish direct process-exit and I/O-unwind observations from controller-confirmed process/pipe retirement and lifecycle custody release.
5. **Shutdown/deinitialization.** Exercise actual `DiscoveryModel.deinit` while one generation owns process and pipe resources. Prove deinit shutdown waits for retirement and no deinitialized object leaves an unowned live child. An explicit `bridge.stop()` alone does not satisfy this case.
6. **Restart after confirmed retirement.** Start generation A, terminate and confirm A’s process and pipes retired, then start generation B. Prove B starts only after A’s retirement event, carries a distinct generation/PID, and accepts no stale A response.

## Commands for the separately authorized execution

Do not run the historical `BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` test: its fixture omits the current response-contract field and it does not guarantee explicit final bridge shutdown.

If a separate operational release is issued, run each of the six test methods individually using this command template, substituting exactly one test name per invocation:

```sh
xcrun swift test \
  --package-path apps/macos/VIPDesktop \
  --scratch-path /tmp/vip-c03-process-qualification-build \
  --filter BridgeProcessQualificationTests/<ONE_EXACT_TEST_NAME>
```

Invoke each exact test name sequentially and stop at the first failure, timeout, unexpected launch, or unresolved retirement. Do not invoke a class-wide suite that could continue after failure. These entrypoints now exist at the exact candidate recorded above, but actual process tests still require a separate Architect operational release.

The harness is now present, compiled, and statically accepted at exact commit `632cbbf1fc4029705a308b27d96f158ff4a9c5ab`. Its exact test names are:

- `testStartupStopOverlapBetweenPhysicalChildCreationAndLifecycleInstallation`
- `testBlockedChildIOIsInterruptedAndSearchCallerUnwinds`
- `testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned`
- `testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild`
- `testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild`
- `testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch`

No one of these test methods has been executed. The historical process test remains excluded.

## Provisional ceilings and timeouts approved by VIP-EX-073 for a later operational release

- Maximum concurrent C03 fixture children: **1**.
- Planned total child-process launches across the six cases: **7 exactly** — one each for cases 1–5 and two for case 6.
- Additional retry launches: **0** without a separate Architect directive.
- Per-case wall-clock limit: **30 seconds**; per-wait/barrier limit: **5 seconds**; complete sequential qualification limit: **5 minutes**.
- No automatic retry, rerun, stress loop, repeated test invocation, or parallel test execution.
- No launch of `VIPDesktop.app`, no GUI session, and no unrelated process inspection or termination.

Use only the fixture-owned `Process` handle and exact generation for cleanup. Request normal termination through the controller and allow up to five seconds for observed exit and resource retirement. If the exact process does not retire by the deadline, mark the case BLOCKED, preserve custody, launch no replacement, and stop the suite. Do not use `pkill`, broad PID matching, or an unverified force-kill fallback. Record the exact PID and generation only in the private run evidence; do not include unrelated process details in the report.

## Evidence collection

For each authorized run, capture:

- Exact candidate commit/tree, branch, worktree path, clean status, and verification command/result.
- Host OS, architecture, Xcode, Swift, SDK, and test target identities.
- Exact command, start/end times, exit status, case names, and test result bundle location.
- Per-case generation IDs; fixture event order; process PID and observed exit status; request IDs; timeout or cancellation result; pipe/I/O retirement result; and whether any replacement launch occurred.
- Sanitized stdout/stderr and fixture event logs stored beneath a unique `/tmp/vip-c03-process-qualification-<run-id>/` directory with mode 0700. Do not capture environment secrets or unrelated process state.
- A terminal disposition per case: `PASS`, `FAIL`, `BLOCKED`, or `NOT_OBSERVED`. A suite pass is not inferred if a case is skipped, timed out, or failed to produce its required event evidence.

## Acceptance criteria

All six cases must pass on the exact frozen candidate, within the approved ceilings, with event evidence showing:

- No admission after stop/shutdown fences activation.
- Startup overlap is synchronized at the actual child-created / lifecycle-installation boundary, not inferred from a delayed Python response.
- The blocked I/O path unwinds and its owned resources retire before custody clears.
- Exit-after-submit is surfaced for the exact request/generation, with no cross-generation response acceptance.
- Wrong-generation cleanup cannot retire another generation; matching-generation cleanup confirms both process and pipe retirement.
- Shutdown does not complete while process/pipe ownership is unresolved.
- Actual `DiscoveryModel.deinit` drives the shutdown path.
- Generation B is not launched until generation A’s process and pipes are confirmed retired.
- Direct process-exit and I/O-unwind observations are distinguished from controller-confirmed retirement and lifecycle custody-release semantics.
- No child remains live or unowned at test termination, and all fixture resources are closed.

Any unmet predicate, missing event, timeout, unexpected launch, or harness deviation is a failure/blocker, not a partial pass. Preserve evidence and stop; do not change production behavior as part of qualification.

## Open authorization boundary

The harness source task is complete at the exact commit above. Actual-process qualification was released by VIP-EX-076. Apply the exact six-case, sequential, seven-launch maximum and stop conditions above. This packet does not authorize product-source changes, app/GUI launch, merge, PR readiness promotion, or additional qualification retries.

## VIP-EX-073 implementation and review receipt

The isolated harness is remotely published in Draft PR #369 at `632cbbf1fc4029705a308b27d96f158ff4a9c5ab` (tree `60cbc4b6984c6379450817b00663b94c8f97a4c6`). It changes only the designated test file. Independent static review returned ACCEPT with no findings in memo commit `54c157549f78922d8c638017d397bf14d672bdbf`; compile-only Swift test-target build passed. No XCTest body or child process has been run. The review does not directly observe private pipe closure; retirement evidence relies on production controller semantics. Actual operational qualification remains held until the Principal Architect issues a separate release for this exact harness candidate and scope.

## VIP-EX-074 correction release

The Architect withheld harness acceptance after identifying H01–H04 in the submitted harness. These are harness-oracle/evidence findings, not a demonstrated C03 production defect. One bounded successor correction is released on a separate branch from exact harness commit `632cbbf1fc4029705a308b27d96f158ff4a9c5ab`; the sole write path remains `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift`. Product-source edits and actual child-process/test execution are prohibited. Preserve the original harness and its static review unchanged as historical evidence.

The successor must fix the startup stop oracle so stop returns `.drainTimedOut` while installation is blocked and only the startup owner retires the rejected exact generation; remove any watchdog path that calls physical interruption outside exclusive lifecycle ownership; strengthen direct child/request/read-path oracles, including wrong-generation rejection while the matching process remains live, exact request-ID typed exit errors, a weak reference for `DiscoveryModel.deinit`, and a successful generation-B exchange with distinct generation/PID evidence; and persist restricted per-case records while enforcing the seven-launch ceiling before every `physical.start()` attempt. Facts that cannot be observed directly must say `NOT_OBSERVED`, including private pipe closure or OS exit details unavailable to the test.

The six case identities, seven planned launches, one concurrent child, zero retries, and existing timeout ceilings remain unchanged. The successor requires compile-only verification and a new independent exact-candidate static review. Actual process execution remains held; no XCTest method or child process is authorized by EX-074.

## VIP-EX-074 candidate and independent review receipt

The single EX-074 successor candidate was prepared on an isolated safety branch from the exact released base: commit `045fade9f517f0f969c880d1a676d48c0685a63d`, tree `a3d91c9477a099add3459c26c70b0968d6acafe3`, parent `632cbbf1fc4029705a308b27d96f158ff4a9c5ab`. Its only changed path is `BridgeProcessQualificationTests.swift`. Compile-only `xcodebuild ... build-for-testing` succeeded after the final source edits; no XCTest body or process was launched. Gitleaks reported no findings and the workspace verifier passed with one external reference-pack check `SKIPPED/NOT_OBSERVED`.

Independent static review returned **NEEDS WORK** in memo commit `29f678391afab56f43eeabddcf56ce6f0cd96dd3` (tree `6cd7330febe6da2c6f77f5dc5f8ada9f830a4370`). It identified two remaining H03 gaps: the typed `transportUncertain` error is not tied to the exact submitted request ID, and restart evidence checks both PIDs are positive but does not assert they differ. The memo found no other blocking issues in H01, H02, or H04, but it performed no runtime execution. The EX-074 one-candidate correction allowance is exhausted; no further harness correction or actual process execution is authorized absent a new Architect directive.

## VIP-EX-075 final harness acceptance

VIP-EX-075 accepted the final test-only harness candidate `2ba8454acb433821e5f4c6feb8038aab9631024f` (tree `480d95b6dbfbe00baff256deffa87b73b5724973`). It supersedes the EX-074 candidate for qualification and is limited to `BridgeProcessQualificationTests.swift`. Compile-only test-target build and independent static review passed; no actual-process test body was run before EX-076.

## VIP-EX-076 operational release

VIP-EX-076 authorizes exactly the six listed methods, individually and sequentially, on the accepted harness commit above. Maximum launches are seven cumulative across the entire qualification: one each for cases 1–5 and two for case 6. There are no retries. Run each case with a 30-second wall-clock ceiling, each individual wait with a 5-second ceiling, and the full sequence within five minutes. Stop on the first failure, timeout, missing mandatory evidence, unexpected launch, or unresolved retirement. Preserve restricted case evidence and raw execution receipts before proceeding to the next case. Do not kill a runner or process whose exact child retirement has not been established.

## VIP-EX-076 actual-process result

Execution used the exact harness `2ba8454acb433821e5f4c6feb8038aab9631024f` / tree `480d95b6dbfbe00baff256deffa87b73b5724973`, isolated worktree `/Users/yusuf/.codex/worktrees/2630-1157/video-intelligence-pipeline`, branch `codex/vip-c03-process-qualification-harness-20261214`, clean at launch. Production source candidate `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0` is an ancestor. Host: macOS 27.0.1 arm64; Xcode 27.2 (27B52), Swift 6.3.3, macOS SDK 27.2. `xcodebuild build-for-testing` succeeded from `apps/macos/VIPDesktop`; no app GUI was launched.

The six exact XCTest methods were invoked individually and sequentially. Case dispositions:

| Case | Test | Result | Fixture launches | Evidence / limit |
| --- | --- | --- | ---: | --- |
| 1 | `testStartupStopOverlapBetweenPhysicalChildCreationAndLifecycleInstallation` | PASS | 1 | 1 child readiness and controller-confirmed retirement; 1.016s. OS exit status `NOT_OBSERVED`. |
| 2 | `testBlockedChildIOIsInterruptedAndSearchCallerUnwinds` | PASS | 1 | Child consumed submitted request; blocked read returned after interrupt; controller interrupt and retirement returned true; 0.170s. Private pipe closure remains `NOT_OBSERVED` directly. |
| 3 | `testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned` | PASS | 1 | Request ID was joined to the same invocation and typed `transportUncertain`; controller confirmed cleanup; 0.049s. OS exit status `NOT_OBSERVED`. |
| 4 | `testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild` | PASS | 1 | Wrong-generation cleanup returned false; matching-generation cleanup returned true; 1.074s. OS exit status `NOT_OBSERVED`. |
| 5 | `testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild` | PASS WITH EVIDENCE LIMITATION | 1 | Weak model release, deinit interruption, and controller retirement assertions passed; 0.003s. Controller recorded child creation, but fixture readiness/child-authored record was `NOT_OBSERVED`. |
| 6 | `testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch` | FAIL — STOP | 2 | Failed at line 542: `XCTAssertTrue(controller.isRunning)` after generation B's response. Test duration 36.507s exceeded the 30s case limit. Both child-ready/request-consumed records were present, both launches were allowed, PID inequality was observed, and controller retirement was reported true for both generations after teardown. No retry. |

Case 4's controller receipt reservation entry was appended after the invocation rather than before it: the immediately preceding evidence-validation shell continued after its Python assertion failed. Case 4 was explicitly one-launch-authorized, consumed one launch, and total launches remained within 7; this is recorded as an orchestration-control deviation, not a budget overrun. No additional launch or retry resulted.

Actual fixture launches totaled seven of seven; retries zero. Case 6 was the first failing case and no subsequent test was started. The first Xcode invocation began at 06:27:22.975 UTC and final Xcode operation ended at 06:32:26.502 UTC: 303.527 seconds, exceeding the five-minute overall ceiling by 3.527 seconds. Case 6 test body ended at 06:32:14.307 UTC. No force-kill or broad process termination was used. Controller-confirmed retirement was recorded for the generations; OS-level exit status and direct private pipe closure remain `NOT_OBSERVED`.

The case 6 assertion establishes an observed harness/runtime failure at the `isRunning` predicate after the successful second exchange. This qualification does not determine whether the cause is a production defect, an interaction in the test/controller harness, or another runtime condition. Do not remediate or rerun without a new Architect directive. Overall C03 operational qualification is **NOT ACCEPTED / BLOCKED** pending Architect adjudication; C03 source remains frozen and C05 remains held.

Preflight command notes: `swift test --build-tests` was rejected as an unknown option; an `xcodebuild` invocation from the repository root reported no project/package; a SwiftPM `--list-tests` attempt hit an Xcode SwiftPM toolchain incompatibility (`-target-arch-variant` and `CryptoKit` diagnostics) and ran no tests. The qualified path was Xcode `build-for-testing` from the Swift package directory, followed by Xcode `test-without-building` with one `-only-testing` selector per case. These preflight failures did not launch fixture children.

Restricted raw evidence is retained under `/tmp/vip-ex076-run-20261214-01/` (root/case directories mode 0700; logs and JSONL receipts mode 0600), including six `.xcresult` bundles, per-case Xcode logs, fixture JSONL copies and `controller-receipt.jsonl`. Receipt SHA-256: `75bde64ce9e9db422f52c5fd3a390cda831ba7e65431ede648d274f8e413d3cd`. The result bundles and private PIDs/request IDs are not added to Git.
