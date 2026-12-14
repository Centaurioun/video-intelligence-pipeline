# UNI-C03 Process Qualification Preparation Packet

**Status:** PREPARED — execution held for separate Architect authorization
**Authority:** VIP-EX-072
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

## Existing harness and proposed preparation scope

The existing executable process test is `BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` in `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`. It uses a minimal inline Python stdin/stdout responder, checks PID reuse for unchanged configuration, and checks a new PID after configuration change. It does not cover all six qualification cases below.

The six cases need focused process fixtures/assertions beyond that existing single test. Proposed isolated test-only write ceiling for a later harness-preparation assignment:

- Add exactly `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift` on a separate branch/worktree based on the accepted candidate.
- Keep Python fixture programs inline in that Swift test file; do not add package resources or modify `Package.swift`.
- No product source, existing candidate path, frozen candidate ref, PR #367, PR #364, or PR #365 may be changed.
- No fixture or harness code has been added by this packet. Any later implementation must receive its own exact assignment and candidate review.

## Qualification cases

Run each case as an individually named test and retain a case-level receipt. The fixture should write only to a unique temporary directory created for that test, use a per-run marker/event log with restrictive local permissions, and return request IDs and generation IDs needed for assertions.

1. **Startup/stop overlap.** Start one child, hold startup at a deterministic fixture barrier, race stop intent against startup completion, and prove that stop fences activation, admission remains closed until disposition is resolved, and no replacement child is admitted.
2. **Blocked I/O interruption and unwind.** Have one child accept a request and deliberately withhold the response. Interrupt the exact generation; prove the blocked read unwinds, caller and I/O-worker cleanup finish within the timeout, pipes retire, and unresolved custody prevents restart.
3. **Child exit after request submission.** Have the fixture record the submitted request ID and exit with a known status before sending a response. Prove the caller receives the defined failure outcome, the exact process exit is observed, and no response from that generation is misattributed to a later request.
4. **Exact-generation process and pipe retirement.** Submit a wrong/stale generation to cleanup and prove it cannot retire the live process. Then retire the matching generation and prove process exit plus all owned pipe/I/O resources are complete before custody clears.
5. **Shutdown/deinitialization.** Request shutdown while one generation owns process and pipe resources. Prove admission closes, shutdown waits for the owner’s retirement disposition, no deinitialized object leaves an unowned live child, and completion is reported only after retirement.
6. **Restart after confirmed retirement.** Start generation A, terminate and confirm A’s process and pipes retired, then start generation B. Prove B starts only after A’s retirement event, carries a distinct generation/PID, and accepts no stale A response.

## Commands for the separately authorized execution

Current baseline test command (launches a real Python child and therefore **must not be run under this preparation authorization**):

```sh
xcrun swift test \
  --package-path apps/macos/VIPDesktop \
  --scratch-path /tmp/vip-c03-process-qualification-build \
  --filter BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange
```

After a separately approved isolated test harness exists, the six-case command is:

```sh
xcrun swift test \
  --package-path apps/macos/VIPDesktop \
  --scratch-path /tmp/vip-c03-process-qualification-build \
  --filter BridgeProcessQualificationTests
```

Do not run either command until the Architect separately authorizes process-launch qualification and the harness/candidate identities are verified. The second command is a proposed entrypoint, not currently runnable because the proposed test file does not yet exist.

## Proposed ceilings and timeouts for Architect approval

These are conservative proposed limits, not granted execution authority:

- Maximum concurrent C03 child processes: **1**.
- Maximum total child-process launches across the six cases: **8** (seven planned launches across the cases, plus one reserved launch only if a failure is diagnosed and the Architect explicitly authorizes a retry).
- Per-case wall-clock limit: **30 seconds**; per-wait/barrier limit: **5 seconds**; complete suite limit: **5 minutes**.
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
- The blocked I/O path unwinds and its owned resources retire before custody clears.
- Exit-after-submit is surfaced for the exact request/generation, with no cross-generation response acceptance.
- Wrong-generation cleanup cannot retire another generation; matching-generation cleanup confirms both process and pipe retirement.
- Shutdown does not complete while process/pipe ownership is unresolved.
- Generation B is not launched until generation A’s process and pipes are confirmed retired.
- No child remains live or unowned at test termination, and all fixture resources are closed.

Any unmet predicate, missing event, timeout, unexpected launch, or harness deviation is a failure/blocker, not a partial pass. Preserve evidence and stop; do not change production behavior as part of qualification.

## Open authorization boundary

Await a separate Principal Architect directive that approves the harness preparation scope (if needed) and actual process-launch qualification limits. Until that directive arrives: no process test, build, app launch, child process, GUI, media, provider, model, archive, or product-source operation is authorized by this packet.
