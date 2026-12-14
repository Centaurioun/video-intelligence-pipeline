# UNI-C03 Process Qualification Preparation Packet

**Status:** PREPARED — execution held for separate Architect authorization
**Authority:** VIP-EX-072 and VIP-EX-073
**Candidate under qualification:** `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0`
**Candidate disposition:** `ACCEPTED_SYNTHETIC — OPERATIONAL_QUALIFICATION_PENDING`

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
- No harness source has yet been added by this packet. Actual process execution remains held pending independent review and exact-candidate binding.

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

After the isolated harness exists and has been independently reviewed, run each of the six test methods individually using this command template, substituting exactly one test name per invocation:

```sh
xcrun swift test \
  --package-path apps/macos/VIPDesktop \
  --scratch-path /tmp/vip-c03-process-qualification-build \
  --filter BridgeProcessQualificationTests/<ONE_EXACT_TEST_NAME>
```

Invoke each exact test name sequentially and stop at the first failure, timeout, unexpected launch, or unresolved retirement. Do not invoke a class-wide suite that could continue after failure. These entrypoints are not currently runnable because the harness file does not yet exist. Process tests require independent review, exact-candidate binding, and a separate Architect operational release.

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

The harness source task is released by VIP-EX-073 on its own exact branch and one-file write ceiling. Compile-only `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-process-qualification-build --build-tests` is authorized; local SwiftPM help confirmed that `--build-tests` builds source and test targets. No XCTest or child launch is permitted in harness preparation. Actual process qualification remains held pending independent exact-candidate harness review and a separate Architect operational release.
