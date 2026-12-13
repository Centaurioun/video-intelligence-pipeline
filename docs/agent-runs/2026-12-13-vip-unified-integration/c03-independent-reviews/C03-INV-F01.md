# C03-INV-F01 — Configuration-bound exchange admission and concurrency

**Baseline:** `0b05a9447904116b407142be100eb3bec0abfb23` (tree `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5`)

**Disposition:** Finding supported by source. Static interleaving establishes a race in lifecycle admission. No runtime reproduction or tests were performed in this investigation.

## Finding

`PythonBridge.start(configuration:)` and `stop()` close exchange admission and wait for the active exchange to drain, but they do not hold lifecycle ownership until process mutation is complete and admission is reopened. Concurrent lifecycle calls can each pass their drain check. One call can then reopen admission after another call has closed it and already passed its check. An exchange admitted in that interval can be queued behind the second lifecycle call and run against the process configuration installed by that call.

The serial `queue` protects process state and request/response I/O from simultaneous access. It does not protect the lifecycle sequence spanning `closeAdmissionAndWait`, `queue.sync`, and `openAdmission`. `BridgeOperationOwnership` has no generation or owner token that would prevent a stale `openAdmission()` from undoing a later close.

## Concrete counterexample

Assume process `P0` is running under configuration `A`, with admission open and no active exchange:

1. Caller T1 requests configuration `B`. It closes admission, observes no exchange, and enters the serial queue. It terminates `P0`, launches `P1` under `B`, then leaves the queue.
2. Before T1 calls `openAdmission()`, caller T2 requests configuration `C`. It closes admission and observes no exchange, then queues its process replacement behind T1. T2 has now passed its drain check.
3. T1 calls `openAdmission()`, reopening the gate despite T2's later close. T1's caller proceeds to an exchange and claims the active-exchange token. Its I/O block is queued behind T2's already queued process replacement.
4. T2 replaces `P1` with `P2` under `C` without draining the exchange token; its earlier drain check happened before that token existed. The exchange then runs against `P2`.

Therefore an operation that just called `start(B)` is not guaranteed to exchange against `B` if a concurrent `start(C)` or `stop()` passed its own admission check. Depending on the configurations, this can cause a request to run in the wrong bridge context or fail during replacement. The code does not attach an expected configuration or lifecycle generation to an exchange.

## Evidence and falsification attempts

- `start(configuration:)` closes/drains at lines 628–632, performs the queue-serialized replacement at 633–672, and unconditionally reopens admission at line 673: [`VIPDesktopApp.swift`](../../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L628).
- `stop()` has the same split close/drain and queue mutation sequence, with no owner check on any later reopen: [`VIPDesktopApp.swift`](../../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L778).
- `exchangeWithRequestID` claims the token before it enters `queue.sync`; it verifies process liveness but does not compare the process configuration with the caller's expected configuration: [`VIPDesktopApp.swift`](../../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L810).
- `closeAdmissionAndWait` only flips a Boolean and waits for the current token; `openAdmission` only checks `unresolved`, so an older start may reopen the gate after a later close: [`BridgeOperationOwnership` implementation](../../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L883).
- Current tests exercise ownership transitions and sequential process reuse/restart. They do not interleave two lifecycle calls with a newly admitted exchange: [`BridgeEnvelopeTests.swift`](../../../../apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift#L367), [`testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`](../../../../apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift#L408).
- Personal Local calls `start(settings:)` and then exchanges from detached tasks, while the client captures a settings snapshot: [`VIPDesktopApp.swift`](../../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L409). The client captures a settings snapshot and calls start then exchange in a detached task, making that boundary asynchronous. No evidence in this review establishes that the race has occurred in a live UI session.

The serial queue rules out simultaneous mutation of `process`, pipes, or `responseBuffer`, but it does not refute this ordering counterexample: the problem is that the admission check and queue operation are not one lifecycle transaction. Presentation invalidation is separate and is not a drain barrier.

## Severity and uncertainty

**Severity: moderate (conditional configuration-scope impact).** The invariant violation is directly supported by source. Its practical impact depends on concurrent lifecycle calls occurring with differing bridge configurations. In that case, a query could be handled by the wrong child context or fail during replacement. In the same-configuration case, the race can still disturb stop/restart expectations, but the source alone does not establish a broader authority bypass or data disclosure. No live runtime reproduction, frequency estimate, or confirmed cross-configuration incident is available; those remain `NOT_OBSERVED`.

## Fix options and tradeoffs

1. **Serialize lifecycle transitions under one owner/lock.** Keep close, drain, process replacement, and reopen in one lifecycle critical section; exchanges must not enter between those steps. This directly protects the invariant, but lock ordering must avoid holding a lock while waiting for an exchange that needs it to finish.
2. **Use lifecycle generation/owner tokens.** Each close/reconfiguration receives a monotonically increasing generation. Only the current owner may reopen admission, and exchange admission carries/checks the generation it expects. This makes stale reopen attempts detectable, but adds state and explicit handling for superseded start/stop calls.
3. **Make start plus exchange a serialized operation.** Enqueue the required configuration and exchange together on one bridge actor/queue, reusing the child only when its configuration equals the request's expected configuration. This provides the clearest caller-to-process binding, at the cost of reshaping the bridge API and coordinating legacy operations.

## Minimal recommendation

Bind each exchange to its expected `BridgeLaunchConfiguration` (or lifecycle generation) and serialize configuration check, optional restart, and request/response as one bridge operation. Prevent a lifecycle call that passed an earlier drain check from reopening admission after a newer close. Preserve the existing serial request/response queue and fail closed when the expected configuration cannot be established.

## Regression scenarios

1. Use deterministic barriers around two concurrent starts with distinct configurations. Let the second start pass its drain check while the first is still in its transition, then attempt an exchange after the first reopen. Assert that the exchange is rejected or runs only after the second transition with its explicitly expected configuration; it must never silently run under the other configuration.
2. Repeat with `stop()` interleaved with `start()` and an exchange. Assert that no exchange can enter between a superseded drain check and process teardown/replacement.
3. Verify sequential same-configuration reuse and sequential changed-configuration restart still behave as before.
4. Verify that an active exchange drains before a single lifecycle transition and that timeout/unresolved state remains fail-closed.

No tests or application runtime commands were run for this investigation; these are proposed regression scenarios, not results.
