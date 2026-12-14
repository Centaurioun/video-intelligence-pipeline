# EX-078 Instrumented Test Static Review

**Disposition: NEEDS_WORK**  
**Candidate:** `bbcf1d4281a30c1adbd2b82baf003074afa831fd`  
**Scope:** Static review of `BridgeProcessQualificationTests.swift`; no tests, builds, fixtures, or processes were run.

## Finding

- **High — alarm observation is not a control-flow gate.** At lines 695–697, `XCTAssertTrue` records a failure if the child-owned 18-second alarm is not observed, but XCTest assertions are nonfatal. Execution then proceeds into lines 700–709, where `interruptAndWait` is attempted when retirement has not already succeeded. If the first exchange returns an error and the process can be retired, lines 716–727 can then launch the second generation without a verified first-generation `alarm_fired` event. That contradicts the stated ordering at lines 691 and 705 and weakens the diagnostic’s central claim that interruption/restart follows the fixture alarm. Make alarm observation a hard branch condition before any interruption or replacement launch; retain failure evidence and bound the failure path.

## Reviewed behavior

- EX-078 uses a separate fixture with its own 18-second alarm and monotonic child timestamps; the older fixture remains intact (lines 313–347).
- The first generation has a 30-second diagnostic budget, and the five-second response check is labeled diagnostic-only (lines 654–697).
- A second launch is otherwise conditioned on exact first-generation retirement and a failed first exchange; the controller caps launch attempts at two (lines 645–647, 701–727, 780–785).
- Child events carry the bridge-assigned generation; request and response observations are matched by generation and request ID, and ordering is checked for readiness, consumption, and alarm timestamps (lines 318–324, 677–697, 740–797).
- The second control generation is retired through `bridge.stop()` after its search returns, or through the bounded controller interruption path if it does not (lines 762–776). The bridge implementation requires generation-specific retirement before replacement (`VIPDesktopApp.swift:981–1003`).

No runtime behavior or execution result is qualified by this review.
