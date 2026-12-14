# EX-074 Process Qualification Harness Review

## Identity and disposition

- Run: `VIP-C03-EX074-HARNESS-REVIEW-001`.
- Candidate: `045fade9f517f0f969c880d1a676d48c0685a63d`, tree `a3d91c9477a099add3459c26c70b0968d6acafe3`.
- Base: `632cbbf1fc4029705a308b27d96f158ff4a9c5ab`, tree `60cbc4b6984c6379450817b00663b94c8f97a4c6`; candidate is a direct child and sole delta is `BridgeProcessQualificationTests.swift`.
- Disposition: **NEEDS WORK**.
- Evidence method: static source review of the candidate test file, `BridgeTransport.swift`, bridge exchange/shutdown code in `VIPDesktopApp.swift`, and the C03 startup custody receipt/closure plan. No tests, builds, child processes, app, media, model/provider, or GUI were run or launched.

## Findings

### P1 — H03 does not prove request identity on the typed transport error

At `BridgeProcessQualificationTests.swift:373-386`, the test checks only that a `BridgeError.transportUncertain` occurred, then separately establishes the submitted ID and child consumption. It never binds that ID to the thrown error or an error record. `BridgeError.transportUncertain` carries only a free-form detail string (`VIPDesktopApp.swift:1180,1197`), and `exchangeOnController` wraps read errors without attaching the current request ID (`VIPDesktopApp.swift:1033-1046`). Thus the test can pass when the typed failure cannot be attributed to the exact request whose consumption was observed. This misses the packet's exact-request-ID typed-error assertion.

### P1 — H03 does not establish a distinct PID for generation B

At `BridgeProcessQualificationTests.swift:468-471`, the restart case confirms two positive child PIDs but never compares them. Generation UUIDs are checked at lines 448-450, while two readiness records can still report the same PID without failing. The required distinct-generation/distinct-PID evidence is therefore incomplete.

## Requirement coverage and limits

- H01 statically records a startup-owned installation barrier, expects concurrent stop to return `.drainTimedOut` without interrupt/retire events, releases the barrier, and checks exact-generation cleanup before later `.stopped` confirmation (lines 298-331). This is a credible synthetic oracle; runtime scheduling behavior was not exercised here.
- H02's only explicit watchdog is `signal.alarm(18)` inside the child fixture (lines 211-213); the wrapper's physical interrupt calls are surfaced as bridge-controller events (lines 177-183). Static inspection found no independent test watchdog that calls physical interruption. Actual Darwin signaling behavior remains unverified.
- H03 directly records child-authored readiness/PID and consumed request IDs, records blocked-read entry/return-or-interruption and retirement, rejects wrong-generation cleanup while the child remains alive, and uses a weak reference to check model release (lines 334-434). The two P1 omissions above prevent full acceptance.
- H04 creates per-case temporary evidence directories with mode `0700` and files with mode `0600` (lines 15-35, 248-263), records unavailable observations as `NOT_OBSERVED`, and checks both the wrapper-local and shared launch budgets before `physical.start` (lines 131-140). The six cases encode seven intended launches and each checks its local attempt count. These are static findings only; permission semantics and launch counts were not executed.
- The six requested test names are present, and the file contains no retry loop for process starts. Cleanup polling is bounded to five seconds (`retireExitedChild`, lines 280-287); the child fixture alarm is bounded to 18 seconds.
- No claim is made about test stability, process behavior, Darwin `Process`/`FileHandle` semantics, or qualification success.
