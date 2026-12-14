# VIP-EX-077 — EX-076 failure diagnosis

**Scope:** evidence-only, read-only diagnosis of the preserved EX-076 qualification. No test, build, fixture, process, source change, or harness change was initiated for EX-077. No private PID, request ID, generation UUID, or raw private record is reproduced here.

## Evidence inventory and method

- **VERIFIED:** Raw receipt: `/tmp/vip-ex076-run-20261214-01/controller-receipt.jsonl`, 11 JSONL events; SHA-256 `75bde64ce9e9db422f52c5fd3a390cda831ba7e65431ede648d274f8e413d3cd`. The parent directory is mode `0700`; receipt is `0600`. Six `.xcresult` bundles exist under `case-01` through `case-06/results/`; fixture evidence is held under case directories, with the case-06 evidence directory `0700` and its JSONL files `0600`. Raw materials remain in `/tmp`; none was copied into Git.
- **VERIFIED:** Case receipt event counts: 5 `case_launch_budget_reserved` and 6 `case_completed` events (case 4's reservation is absent from its pre-launch position); cumulative actual launches 7/7, zero retries. Xcode logs show individual XCTest results for all six cases. The case-06 bundle and corresponding child/controller records are the basis for the timeline below.
- **VERIFIED:** Frozen source was read with `git show` at production revision `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0` (`apps/macos/VIPDesktop/Sources/BridgeTransport.swift`) and test/harness revision `2ba8454acb433821e5f4c6feb8038aab9631024f` (`apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift`). The existing qualification packet and execution ledger were consulted for the test disposition and run boundaries.
- **VERIFIED:** The fixture/controller JSONL records encode sequence and typed observations, but no per-event timestamps. Therefore exact event times and durations within either generation are **NOT_OBSERVED**. UTC timestamps below are receipt/XCTest command or case boundaries only.

**Per-case preserved-record inventory:** Each bundle is `/tmp/vip-ex076-run-20261214-01/case-NN/results/CaseNN.xcresult`; JSONL paths use `/tmp/vip-ex076-run-20261214-01/case-NN/evidence/fixture-01/`. Counts are records by event type, not inferred process events.

| Case | Child JSONL | Controller JSONL |
|---|---|---|
| 1 | `ready` 1 | launch guard 1; child created 1; lifecycle barrier entered/released 1 each; interrupt requested/returned 1 each; cleanup requested/reported-retired 1 each |
| 2 | `ready` 1; request consumed 1 | launch guard, child created, request submitted, read entered/returned, interrupt requested/returned, cleanup requested/reported-retired: 1 each |
| 3 | `ready` 1; request consumed 1 | launch guard, child created, invocation started, request submitted, read entered/returned, interrupt requested/returned, invocation error outcome: 1 each; cleanup requested/reported-retired: 2 each |
| 4 | `ready` 1 | launch guard, child created, interrupt requested/returned: 1 each; cleanup requested/reported-retired: 3 each |
| 5 | `child.jsonl` absent | launch guard, child created, interrupt requested/returned, cleanup requested/reported-retired: 1 each |
| 6 | `ready` 2; request consumed 2 | launch guard, child created, request submitted, read entered/returned, interrupt requested/returned, cleanup requested/reported-retired: 2 each; generation/PID comparison 1 |

Case 2 also contains a `fixture-02` evidence copy. The receipt says its pre-run glob included case 1 because it compared against the initial baseline; it assigns case 2 to the `fixture-01` request-consumed record and notes that the baseline was refreshed afterward. The duplicate copy was not treated as an additional case-2 launch.

## Case 6: observed sequence and missing timing

The controller receipt records the case-6 reservation at `2026-12-14T03:31:36.803074Z` and completion at `2026-12-14T03:33:36.788237Z`. The XCTest log reports case start `06:31:37.800` and failure/end `06:32:14.307` local time, with body runtime 36.507 seconds. It failed at `BridgeProcessQualificationTests.swift:542`, the assertion that the controller still reported `isRunning` after generation B's successful exchange.

**Generation A (first launch):**

1. **VERIFIED, event order only:** launch guard allowed → physical child created → request submitted → forwarding read entered → read returned data. Child-authored evidence contains `ready` then `request_consumed` for this generation.
2. **VERIFIED, event order only:** interruption requested → interruption returned `true` → cleanup requested → cleanup reported retired `true`.
3. **NOT_OBSERVED:** Per-event times, elapsed time from A launch to retirement, OS exit notification/status, and direct pipe-close observations. The controller's retirement result is its reported outcome, not direct evidence that the OS emitted an exit status or that each pipe closure was observed independently.

**Generation B (second launch):**

1. **VERIFIED, event order only:** its launch guard was allowed after A's controller-reported retirement; child created → request submitted → forwarding read entered → read returned data. Child-authored evidence contains `ready` then `request_consumed` for B. The test recorded a successful non-empty response and distinct process identities for the two generations; private values are intentionally omitted.
2. The next recorded test assertion failed because `controller.isRunning` was false. The receipt and raw controller records then show teardown interruption and cleanup reported retired `true` for B.
3. **NOT_OBSERVED:** B's exact launch, response, assertion, exit, and teardown timestamps; whether B exited before the `isRunning` read, the cause/time of any exit, an alarm firing, OS exit status, and direct pipe closure. The “after response” relation comes from the test's source order and failure location, not timestamped event records.

The child-authored case-06 file contains exactly two readiness records and two request-consumed records. The controller file contains two allowed launch checks, two child-created events, two request submissions, two read-entered and two read-returned-with-data observations, one generation/PID comparison, and two each of interruption-requested/returned-true and cleanup-requested/reported-retired-true. These counts establish successful exchanges and teardown-reported retirements, but do not time them.

## Alarm/read hypothesis assessment

The frozen harness installs `signal.alarm(18)` at fixture startup. Its comment describes this as a child-owned bound; the Python fixture contains no alarm handler or code to append an alarm-fired marker. It records readiness, request consumption, and a flushed response only. The raw child/controller records and receipt contain **no alarm-fired event**. Thus an alarm firing is **NOT_OBSERVED**. A configured 18-second alarm and a 36.507-second XCTest duration do not establish that either child lived for 18 seconds: the case contains two separately started children, and their individual lifetimes are unrecorded.

Production `ProcessBridgeChildController.readChunk` calls `FileHandle.read(upToCount: maximumBridgeLineBytes + 1)` and keeps an in-flight I/O count until that call returns. Retirement waits until cleanup was requested, process exit was observed, and in-flight I/O reached zero before closing handles. This makes a blocked read / delayed retirement a plausible mechanism worth distinguishing. But the case-06 wrapper explicitly recorded both read calls returning data; it did not record a read interruption. The test then completed B's exchange and failed a later `isRunning` assertion. These facts weaken a claim that the observed failure was simply a read that never returned for either exchange. They do not exclude a later blocking read, an alarm-driven child exit after response, an interaction with process-state timing, or another runtime/harness condition. The fixture alarm can end a silent process and produce EOF for another read, but no record ties EOF or an alarm to this failure.

**Disposition:** the Architect's read-until-EOF/alarm theory is plausible but unresolved. Existing evidence neither demonstrates it nor rules it out; no source defect is established. The observed failure category is an XCTest assertion/runtime observation after a successful second exchange, not a compile failure or a directly observed source-code defect.

## Case 5 readiness limitation

**VERIFIED:** The case-05 child evidence file is absent; the controller evidence records allowed launch, child creation, deinit-triggered interruption, interruption returned `true`, and cleanup reported retired `true`. The receipt states the fixture retired before its child record file was created. The test source waits for deinit interruption and checks `isRunning == false` and reported cleanup; it does not assert child-authored readiness. The XCTest passed, with the explicit `PASS_WITH_LIMITATION` disposition.

This ordering is consistent with the missing readiness record: controller-side `Process.run()`/child-created observation can precede the Python fixture's first `record("ready", ...)`, and deinit immediately requests interruption. It establishes controller-observed creation and retirement reporting, not that the child reached its readiness write. Whether Python started, how far it ran, or why the record was not created is **NOT_OBSERVED**. Treat readiness as incomplete evidence, not as proof the child failed to start or as a fully evidenced ready-child pass.

## Case 4 reservation-control deviation

The receipt states the case-4 reservation append did not run before its invocation because the preceding evidence-validation shell continued after a Python assertion failure; the reservation was recorded retrospectively. Case 4 was part of the explicitly named one-launch sequence, the fixture/controller evidence and XCTest show one launch and PASS, and cumulative actual launches remained within the seven-launch limit. This was a fail-open control-order deviation, not evidence of an excess launch.

**Control-flow reconstruction:** the Python evidence assertion returned non-zero, but shell execution continued to a later receipt-append/launch step. In a non-interactive shell, a failed simple command does not by itself stop subsequent commands; without effective `errexit`/explicit failure propagation, newline or `;` sequencing continues. A conditional chain using `&&` from the assertion through reservation and invocation would have stopped at the failure. The durable raw receipt and repository packet identify the failure and sequence, but do not preserve the exact shell command text or separator, so that literal command string is **NOT_OBSERVED**; the non-fail-fast continuation and post-launch reservation are **VERIFIED** from the receipt and documented run evidence.

**Fail-closed admission protocol (proposal):** validate all prior evidence first and require exit status zero; compute and check the remaining launch budget; append and fsync a uniquely identified reservation and verify the append succeeded; only then invoke the single authorized test command. Any validation, reservation, write, or budget failure must exit before launch. Capture the invocation's exit status and elapsed time without masking it, then validate the resulting evidence; append completion only after post-run validation succeeds, otherwise append a failure/unknown disposition that cannot authorize another launch. Use explicit `if ! command; then exit 1; fi` gates or a carefully scoped `set -Eeuo pipefail`, with no later launch path reachable after an error. This is a protocol recommendation, not a change made here.

## Triage, follow-up, and disposition

Consistent with macOS XCTest triage, classify case 6 as a focused runtime assertion failure in the selected test, with timing/process-state behavior as a possible factor; it is not a build failure, and current evidence is insufficient to label it a product regression or a flake. Preserve the earlier reported results: cases 1–4 passed in their selected XCTest invocations (with the separate case-4 receipt-order deviation); case 5 passed with readiness evidence incomplete; case 6 failed and remains unresolved. The qualification packet's stop-on-first-failure and no-retry outcome is retained. Overall process qualification remains NOT ACCEPTED / BLOCKED; do not promote source readiness based on these observations.

The smallest useful follow-up, **suggestion only and not authorized by EX-077**, is one separately authorized, bounded case-6 reproduction with a child alarm handler that writes a minimal `alarm_fired` marker, plus monotonic timestamps for child start/readiness/request/response/alarm and controller read-entry/read-return/interruption and `isRunning` sampling. It would distinguish an alarm-triggered child exit from an unexplained process-state loss, and show whether a read remained in flight until alarm/EOF or returned before the process-state failure. No such run, instrumentation, or harness change was performed or requested here.

## Evidence labels

- **VERIFIED:** direct file/hash/permission/revision observation or raw recorded event/result stated as such above.
- **REPORTED:** disposition or timing carried by the preserved receipt/qualification packet, without independently re-running the test.
- **INFERRED:** causal interpretation drawn from ordered observations or shell semantics; labeled explicitly above.
- **NOT_OBSERVED:** absent from preserved evidence or not directly observable through the harness, as specified above.
