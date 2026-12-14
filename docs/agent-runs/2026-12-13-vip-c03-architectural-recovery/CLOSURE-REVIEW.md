# VIP-C03 Independent Closure Review

## Review identity and scope

- Reviewed candidate: `d90b29402f76776346df4c682e51d8356dd825f4`.
- Candidate tree: `10d8e07ccd05919782cfbdb3f73a41dd3369afec`.
- Branch: `codex/vip-c03-architectural-closure-20261214`.
- Closure implementation commit reviewed: `d440e5817e2df0688488f6a224979bb18578a547`; the candidate adds a docs-only receipt update after that commit.
- Scope: independent source, fixture, receipt and synthetic-test review against Architect findings A01–A10 / AR-01–AR-06.
- Disposition: **NEEDS WORK** for the stated closure target. This is suitable for continued Architect adjudication of residuals, not evidence of closure or production readiness.

## Findings

### P1 — Transport uncertainty and physical child custody remain incomplete (A05; AR-03, AR-04)

`PythonBridge.isBridgeCorruption` explicitly treats `BridgeError.notRunning` as non-corrupt (`VIPDesktopApp.swift`). After a request write begins, a child exit can surface as `notRunning` from a later controller operation; the ordinary exchange path then finishes non-terminally and may leave lifecycle admission usable. The uncertainty distinction must depend on whether request I/O began and the exact generation, not only on the error enum. Generic write/read failures are terminal, but this special case is not.

`BridgeChildSession` is a meaningful improvement: it records an exit latch and in-flight I/O and delays handle retirement until both exit and I/O unwind. Residual issues remain: `BridgeChildController.interruptAndWait` and `cleanupAfterExit` still accept optional generations, and `interruptAndWait` returns success for a nil or no-longer-current generation without proving exit or resource retirement. `PythonBridge.deinit` still calls synchronous `stop()`, which can wait for configured drain/exit timeouts. Close failure remains a reported-but-unrecovered retirement state. The synthetic tests do not establish Darwin `Process`/`FileHandle` behavior, asynchronous deinit, or close-failure custody.

### P1 — Generic response checking is stricter but does not provide operation schemas (A03; AR-02, AR-03)

`BridgeResponseContract.validate` now requires an object result with string inner status and rejects coded errors paired with object results. This closes the missing/non-string status and coded-error/object cases. However, the accepted inner statuses are broad envelope-level sets; the exchange path still performs operation-specific decoding only for `search_personal_local_library` and `source_identity_playback`. Other operations can still carry an unrelated or incomplete result object with an allowed status and pass the common boundary. The six shared closure fixtures exercise envelope shapes only and do not validate each registered operation's success payload or coded error/result shape.

### P1 — Source-native semantic and legacy playback requirements remain open (A04; AR-02, AR-05)

The final verification receipt itself says semantic evidence/timebase validation and full operation schemas remain incomplete, and that legacy occurrence-only playback permits missing source revision and `NOT_ESTABLISHED` continuity. The reviewed change therefore does not close the source PTS/timebase, interval/rank/identity/evidence, request variant, or legacy playback contract concerns. These are correctly disclosed as open, but they remain load-bearing for A04.

### P1 — Lifecycle transition state can diverge on timeout and child installation (A02; AR-01, AR-05)

`beginTransition` closes admission before waiting for existing work; if the wait times out it returns without restoring admission or recording a transition token. `installChild` updates the active child generation independently of transition ownership. This leaves lifecycle state spread across coordinator and controller and does not establish one authoritative transition table for preflight, stop/start, timeout and stale dispositions. Sticky stop and recovery tokens improve admission fencing, but the requested aligned lifecycle dispositions are not fully evidenced.

### P2 — Recovery fencing has no explicit stale-owner recovery path (A01; AR-01)

Recovery completion is now token- and generation-checked, and `reconcileChildExit(generation:)` rejects stale exits. That directly addresses the demonstrated stale-exit case. A remaining edge is that `finishRecovery` rejects completion if a different active generation has appeared, while leaving the old `recoveryOwner` installed; that owner then blocks exchanges and transitions. `installChild` itself is not fenced by transition/recovery ownership. This is not the original unfenced replacement mutation, but the state can become stuck under that interleaving.

### P2 — Test fake and cross-language fixtures remain lossy and narrow (A09; AR-06)

The test child rewrites the request ID by replacing a marker in response bytes and contains a special case that strips spaces to keep the replacement within a line limit. This is not a byte-preserving seam for arbitrary payloads and can change fixture content. The Swift closure fixture test hard-codes six records; the Python consumer checks those records' broad envelope shape but does not run a production Python bridge contract against them. The new cases cover envelope status and result-shape issues but not the planned range of typed operation, temporal/evidence, identity, interleaving and framing cases. The reported successful tests therefore do not establish the broader A09 target.

### P2 — Final verification is not bound to the reviewed candidate; actual-process evidence is historical (A10; AR-06)

`CLOSURE-VERIFICATION.md` binds its fresh Swift suite to implementation commit `d440e581…`, not the reviewed final candidate `d90b2940…` and tree `10d8e07c…`. The change after `d440e581` appears docs-only, but the receipt does not state or verify that exact final candidate binding. `SharedRetrievalTests.swift` discrepancy is noted, and the actual-process invocation remains skipped/held with its historical exact candidate SHA marked `NOT_OBSERVED`; those limitations are appropriately disclosed but do not establish current process behavior.

### Closed or appropriately bounded dispositions

- **A06 / AR-03:** aggregate buffered bytes are checked before append, and the added recovery test verifies an oversized append does not corrupt already-buffered valid data. The total limit remains the protocol line limit; this addresses the identified pre-retention growth defect.
- **A07 / AR-05:** success and failure callbacks use submission ID, retrieval mode, startup context and settings checks. The synthetic presentation tests include stale failure after mode change/return; I found no remaining instance of the cited capability mutation in this path.
- **A08 / AR-06:** the closure records historical chronological RED as `NOT_ESTABLISHED` and does not rewrite prior evidence. This is the correct disposition for unavailable historical proof.

## Commands and observed results

- `git rev-parse HEAD` → `d90b29402f76776346df4c682e51d8356dd825f4`.
- `git rev-parse HEAD^{tree}` → `10d8e07ccd05919782cfbdb3f73a41dd3369afec`.
- `git diff --name-status df0c5ce906b107e3419a2f65b4b8f7f5e6270f84 d90b29402f76776346df4c682e51d8356dd825f4` → implementation/test/fixture/receipt paths listed by the closure plan; no Python production source or dependency manifest changed.
- `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-review-build --skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` → 127 tests passed, 0 failures. Compile emitted Swift concurrency warnings in `BridgeEnvelopeTests.swift`. The process-launch/restart case was explicitly skipped; no actual process was launched by this review.
- `python3 -m unittest tests.vip_fvs.unit.test_bridge_wire_contract_fixtures -v` → 4 tests passed.

## Limitations

Review was source-, fixture-, receipt- and synthetic-test-based. I did not launch a child process, GUI, media, model or provider, and did not run the workspace verifier or secret audit. The tests do not validate real Darwin process termination delivery, blocked physical I/O unwind, handle close failure, or deinit latency. No production-readiness or merge conclusion follows.
