# VIP-EX-075 Static Review

## Review identity

- Candidate: `2ba8454acb433821e5f4c6feb8038aab9631024f` (tree `480d95b6dbfbe00baff256deffa87b73b5724973`).
- Base: `045fade9f517f0f969c880d1a676d48c0685a63d`.
- Review branch: `codex/vip-c03-ex075-static-review-20261214`.
- Candidate delta: only `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift`.
- Disposition: **ACCEPT** for the requested static review scope.

## Method and findings

Inspected the exact candidate diff, the six qualification cases and their evidence helpers, plus the relevant `PythonBridge` exchange/lifecycle and `ProcessBridgeChildController` contracts. No tests, builds, applications, process fixtures, or child launches were run. Runtime behavior remains **NOT_OBSERVED**.

- **Error outcome:** the case starts one synchronous `search` call, captures its typed `BridgeError.transportUncertain`, and requires one controller-submitted request ID plus exactly one child-authored consumption record matching that ID and generation. It then writes one durable join tying invocation, generation, request ID, and error type to the captured same-call error. The test owns this join explicitly; `BridgeError` itself is not represented as carrying a request ID. The request submission count is asserted to equal one.
- **Restart:** the restart case requires two distinct bridge generations and associates each child PID observation with the generation echoed in the child's arguments. Unequal positive PIDs are asserted. Equal PIDs are recorded as `NOT_ESTABLISHED`; there is no retry or production-failure assertion based on PID equality.
- **Blocked I/O:** before calling `stop`, the case observes child-authored consumption for the submitted request and a controller `read_entered` event. The controller's later interruption/cleanup evidence is separate from the child's consumption evidence.
- **Launch limits:** `ForwardingProcessController.start` checks its configured per-case budget before calling `physical.start`. Five cases allow one start each; the restart case allows two. The six cases therefore retain the planned seven starts. The code and comment correctly leave the cumulative seven-start ceiling to the external controller; there is no shared counter claimed across independent XCTest invocations.
- **EX-074 carry-forward:** startup holds the lifecycle-install barrier while stop returns `.drainTimedOut`; assertions prohibit interruption or retirement before the barrier owner resumes, and cleanup follows that owner. The blocked-I/O case establishes both prerequisites before stop. Wrong-generation cleanup is rejected while the matching process is still running, followed by matching-generation retirement. Deferred barrier release and bridge stop provide bounded cleanup on assertion/early-exit paths.
- **Evidence and case scope:** evidence uses a unique directory with mode `0700` and JSONL files with mode `0600`, and assertion helpers check those modes. Fields not directly observed remain `NOT_OBSERVED`, including OS-level exit notification and pipe closure. All six qualification case identities remain present. No product source path or additional candidate path changed.

No blocking static issue was found in the requested claims. This disposition does not establish that the tests pass or that runtime/process behavior is qualified.
