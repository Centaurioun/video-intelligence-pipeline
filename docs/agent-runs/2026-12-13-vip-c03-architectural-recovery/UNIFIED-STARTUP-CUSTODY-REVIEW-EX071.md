# VIP-EX-071 Independent Exact-Candidate Review

## Review identity and disposition

- Reviewer thread: `01a2724b-f7bf-71d0-b6d4-7582005437a1`.
- Review branch: `codex/vip-c03-unified-startup-custody-review-final-20261214`.
- Candidate: `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0`, tree `3acfc6112d6a82794cf420efadfbcaaced4029c8`.
- Compared against exact base `5481836a64f690f7dd2be519e94c984805a6cab7`, tree `5d0e39cc986e46dc46628c6f4f804d950667784f`.
- Scope: the complete five-path candidate delta: `BridgeLifecycle.swift`, `VIPDesktopApp.swift`, `BridgeEnvelopeTests.swift`, `BridgeRecoveryTests.swift`, and `UNIFIED-STARTUP-CUSTODY-RECEIPT.md`.
- Disposition: **ACCEPTED — no blocking static findings.** This disposition covers the stated startup/retirement custody correction only; it is not product, runtime, or release qualification.

## Candidate and path checks

- Admission after parent release verified this isolated worktree, branch, clean tree, exact candidate HEAD/tree, base ancestry, and the reviewer memo path grant. The original review branch and `REVIEW.md` were left untouched.
- `git diff --name-status 5481836a64f690f7dd2be519e94c984805a6cab7...HEAD` showed exactly the five assigned paths.
- Implementation commit `406ff5482d5a3f429c0beb392c91aac055bdf2a2`, receipt commit `cbf24e79cca242ec87174e279bafcc0d4d0cfb35`, and candidate receipt commit `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0` all passed `git verify-commit` with the repository's configured signing key.
- `git diff --check 5481836a64f690f7dd2be519e94c984805a6cab7...HEAD` passed.

## Static ownership review

No blocking race was found in the reviewed correction:

- Pending-start reconciliation now requires both the exact generation and the currently held matching `RecoveryToken`; transition-owned uninstalled cleanup requires the exact transition token (`BridgeLifecycle.swift:93-109,134-145`). Active exit reconciliation likewise requires either the matching recovery token or the currently active transition, and rejects a recovery owner in the transition path (`BridgeLifecycle.swift:422-456`).
- Recovery admission excludes an active stop transition, prevents recovery from taking a pending generation while its startup transition is active, and refuses a second recovery owner (`BridgeLifecycle.swift:272-283`). The lifecycle condition is released before controller effects run; the controller interrupt, cleanup, and process I/O calls are made after the lifecycle methods return (`VIPDesktopApp.swift:868-906,982-1025,1078-1129`).
- A rejected child installation now flows through one exact-generation cleanup path in `launchOrReuseChild`; the duplicated interrupt/cleanup block is gone. Failed cleanup retains pending custody and marks the transition unresolved (`VIPDesktopApp.swift:1006-1024`).
- Replacement retains A's active custody while B is pending, retires A under the owning transition, and installs B only after exact retirement; the lifecycle guards reject stale generations and incompatible recovery/stop ownership (`BridgeLifecycle.swift:35-80,272-283`; `VIPDesktopApp.swift:982-1025`).
- Stop, startup cleanup, recovery, and quarantine each use lifecycle ownership before effects. Static inspection found no path where two of those owners can concurrently pass the lifecycle gate for the same retirement. Waits are bounded by the configured deadlines and `NSCondition.wait` releases the condition lock while waiting, so the reviewed ownership changes introduce no static lock-hold deadlock.
- The candidate adds focused production-owner race tests for concurrent stops against pending startup, startup cleanup versus concurrent recovery, active quarantine versus concurrent stop, and stop timeout recovery; prior exact-base tests for initial startup cancellation and A-to-B replacement remain present. Recovery-token falsification coverage also checks that a fabricated token cannot clear pending custody (`BridgeEnvelopeTests.swift`, `BridgeRecoveryTests.swift`).

## Findings

None. The receipt and code agree on the bounded correction, and no in-scope incompatible overlap or unowned retirement effect was identified by static inspection.

## Evidence boundaries and durability

- I did **not** run tests. The receipt reports a focused 21-test pass, a 154-test synthetic suite pass with the named actual-process test excluded, and a Swift build pass; those are implementation-reported results, not independently reproduced here.
- This is static source review plus commit/path/signature checks. No app or real process was launched. Darwin process/pipe behavior, GUI behavior, production-owner integration, archive/media/model/provider behavior, product acceptance, and release qualification remain unobserved.
- The candidate branch's remote ref was observed at `b39f993c46872c3c2cc1d89ce5f10e5da8e69ac0` via `git ls-remote`. The reviewer branch has no remote ref or upstream configured; this memo is committed locally only and is not published remotely.
