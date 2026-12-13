# VIP C03 Architectural Recovery — Lifecycle Ownership

## Provenance and disposition

- Task: `UNI-C03-ARCHITECTURAL-RECOVERY-001`
- Authority: VIP-EX-050; publication authority: VIP-EX-052
- Investigator: existing independent F03 native Codex thread `01a2709e-dddd-7d41-96f2-e4a165ca1f76`, Luna Medium
- Native turn: `01a270fb-0336-79b3-9a41-d967941cb5a9` (completed)
- Investigator's preserved review branch: `docs/vip-uni-c03-review-f03-20261213`
- Candidate under review: `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`
- Disposition: Architect accepted the investigation with qualifications under VIP-EX-052. This report preserves the investigator's findings separately from the Architect's adjudication and the one citation correction below.
- Research was source-only. No product source/tests, PR #352 or PR #354 were modified; no tests/builds, app/process/media/provider/model operations were run. No Antigravity Boost report was inspected.

## Investigator's original findings

### Summary

No blocking configuration-routing defect remains in candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`. One **medium lifecycle defect remains**: overlapping timeout-recovery callers can let a delayed recovery for an old child generation clear the bridge's state for a replacement generation.

This is a static, source-backed counterexample, **not a runtime incident**. The candidate's improved configuration binding, exchange ownership and generation-checked controller cleanup are meaningful repairs, but do not make bridge-level recovery mutations generation-safe.

### Verified revisions and scope

Identities and ancestry were checked from local Git objects without switching revisions or changing refs:

| Revision | Tree | Relation |
|---|---|---|
| Original C03 base `0b05a9447904116b407142be100eb3bec0abfb23` | `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5` | Parent of generation 1 |
| Generation 1 `4e3a21543f158d992fc753a06d672075444eaab7` | `295895653962af22527fe6f81a8be7bb29984661` | Parent of predecessor |
| Predecessor `46c43274a01526a862cd77721b0e4daae13135e2` | `c0d0c640ac5d4852234ca62a6857830fdab74b3d` | Parent of candidate |
| Rejected candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` | `40926d236c09ec751d6f327bc38078c7ce319cb1` | Delta from predecessor |
| Accepted portfolio baseline `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca` | Ancestor of C03 base |
| F03 review branch `30b9894a9f30bbf8ce956d8ebd385f26f75273e1` | `af545de4d36a3ea8f89c881f8e55671565cbd95b` | Preserved, clean investigator branch |

The candidate delta is limited to `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`.

### Remaining finding: delayed recovery for A can reconcile B as stopped

The candidate's controller cleanup is generation-checked, but the higher-level recovery path is not.

- `recoverAfterDrainTimeout()` snapshots a generation, awaits child interruption/exit, then calls `clearActiveConfiguration()` and `reconcileChildExit()` without verifying that the snapshotted generation remains current (`VIPDesktopApp.swift:1037–1047`).
- `clearActiveConfiguration()` clears the active configuration, child generation, response-buffer generation and buffer unconditionally (`:1104–1109`).
- `reconcileChildExit()` clears admission/configuration and sets `childRunning = false` without a generation argument (`:1371–1383`).
- Multiple callers can enter recovery: transition timeout recovery at `beginTransition()` and the `stop()` path (see citation correction below).
- `ProcessBridgeChildController.interruptAndWait()` snapshots the child and assigns `child.terminationHandler` on each call (`:81–95`). A later waiter can replace the earlier waiter's handler. Each controller cleanup checks its expected generation (`:97–104`); that guard does not protect the separate bridge-level clear and reconcile calls.

#### Counterexample schedule

1. An exchange against child A remains active long enough for two callers, such as a configuration-bound operation and a competing transition, to time out and both call `recoverAfterDrainTimeout()` for A.
2. Both callers snapshot A and wait for A's exit. Recovery ownership is not serialized.
3. One waiter observes A's exit, cleans A and reconciles. After the physical exchange unwinds, a transition starts replacement child B and records B as active.
4. The delayed waiter for A resumes. Controller cleanup correctly leaves B alone, but its recovery caller unconditionally clears bridge configuration/buffer state and reconciles as if the current child exited.
5. B may remain alive in the controller while `PythonBridge` reports it stopped, clears B's generation and closes admission. A B exchange can fail generation/buffer validation; later requests can be denied until a fresh transition rebinds controller state.

The source supports stale state reconciliation and potential service interruption, not proven cross-configuration response delivery or authority bypass. Whether normal UI scheduling reaches this interleaving is `NOT_OBSERVED`; the exact schedule has not been runtime-tested.

**Minimal repair proposed by F03:** assign a unique recovery-owner token and captured child generation. Serialize recovery attempts. Before clearing bridge state or reconciling ownership, atomically confirm both that the recovery token is current and that the active generation is the one whose exit was confirmed. Make configuration and response-buffer cleanup conditional on that same generation. A stale recovery must be a no-op for newer state.

### Configuration binding and operation ownership

For inspected production call sites, the R1 concern is repaired:

- Legacy operations use `run(settings:operation:arguments:)`, which builds caller configuration and performs transition, binding and exchange through `withConfigurationBoundExchange` (`VIPDesktopApp.swift:810–812`, `:955–1002`).
- Aggregate search and source-identity playback use settings-bound bridge entry points (`:892–905`); the Personal Local client calls them (`:538–555`).
- Remaining UI legacy calls use `bridge.run(settings:...)` (`:1848–2282`). No production `bridge.start(settings:)` followed by a separate legacy request was found.
- Binding occurs while the transition owns admission. `bindTransition` records the exact configuration; `beginTransitionExchange` requires the same transition/configuration before issuing the token (`:972–975`; ownership methods `:1300–1315`).
- `ControlledBridgeChild` tests exercise caller binding, legacy/aggregate configuration retention, and concurrent configuration-bound requests (`BridgeEnvelopeTests.swift:556–568`, `:625–688`). These cover production `PythonBridge` control flow through a fake transport.

The old split `start` and unbound operation methods remain in the class, but no production call site for that split path was found in the candidate.

### Drain, physical completion, exit and result publication

The candidate materially improves the earlier lifecycle:

- Transitions close admission and wait for active transition/exchange tokens. Exchanges bind to presentation generation, and both legacy and aggregate paths check `finishExchange` before returning data (`VIPDesktopApp.swift:940–953`, `:963–1002`; ownership `:1251–1354`). This repairs the earlier ignored-completion result path.
- On drain timeout, recovery interrupts the child and waits for exit. Confirmed child exit alone does not release an active physical exchange: `reconcileChildExit()` records `terminalChildExited` while operations remain outstanding; token completion clears that state only after the operation unwinds (`:1332–1354`, `:1371–1383`). This distinguishes bounded drain observation from an inference deadline. No search deadline is inferred; replacement waits for physical exchange ownership to release.
- Controller process generations and cleanup are generation-aware (`:18–105`). Response-buffer reads check the expected generation before and after transport reads (`:1116–1137`).
- If child exit is unconfirmed, lifecycle state remains unresolved and normal admission/replacement is blocked.
- Late callbacks are rejected through operation-token and presentation-generation checks before exchange success is returned. Aggregate validation binds search response identity and playback occurrence/revision identity (`:1017–1034`, decoders `:429–506`). A terminal observation does not authorize replay; a later request must pass normal admission and configuration binding.

The remaining finding is at the coordinator boundary: controller cleanup and reads are generation-aware, but bridge-level recovery state mutations are not.

### History across generations

- **Accepted baseline `a25fca9…`:** bridge serializes process I/O on a dispatch queue, but `stop()` synchronously queues behind I/O (`VIPDesktopApp.swift:434–447`, `:449–493`). This prevents simultaneous pipe use but a hung exchange can prevent shutdown cleanup.
- **Original C03 base `0b05a944…`:** includes the earlier bridge and Personal Local flow; it does not yet provide the candidate's cohesive caller-settings-bound legacy path. An earlier F03 observation about the Python serving supervisor is separate from this Swift review and remains a backlog candidate only.
- **Generation 1 `4e3a215…`:** adds transition/exchange ownership and presentation generations. Its `reconcileChildExit()` immediately clears active exchange/transition state (`VIPDesktopApp.swift:1274–1286`), potentially treating process exit as physical operation completion. Later token logic repairs this.
- **Predecessor `46c4327…`:** adds the child-controller abstraction, generation-specific controller cleanup and timeout recovery. Its bridge-level recovery sequence still clears configuration and reconciles unconditionally (`VIPDesktopApp.swift:1000–1010`), leaving stale recovery possible.
- **Candidate `5efbfef…`:** binds production legacy operations to caller settings, checks completion before publishing results, and strengthens aggregate validation/lifecycle regressions. It preserves the predecessor's unguarded recovery commit.

Focused candidate tests cover route binding, hung exchanges, late-result rejection, child exit versus physical exchange unwind, unresolved child exit, and direct stale controller cleanup. The stale-cleanup test checks only the controller generation guard (`BridgeEnvelopeTests.swift:570–578`); it does not exercise competing `PythonBridge.recoverAfterDrainTimeout()` calls or conditional bridge-state reconciliation. Lifecycle cases mostly use `ControlledBridgeChild`; the real-child test covers ordinary reuse/restart, not concurrent timeout recovery.

B01/B03 are included only as corroboration: aggregate Personal Local playback checks the exact occurrence/revision pair (`VIPDesktopApp.swift:477–506`); aggregate decoders reject contradictory outer error-code/success combinations (`:429–475`), while generic legacy envelope handling checks protocol version, request ID and status but not outer `error_code` (`:1017–1021`). No separate compatibility/protocol review was performed.

### Architecture options and recommendation

F03 recommends retaining the candidate's process-controller abstraction and token-based physical exchange ownership, then adding one serialized, generation-bound recovery owner. Make cleanup conditional on the recovery epoch and child generation observed. This is the smallest change that directly closes the demonstrated race.

A single authoritative lifecycle state machine is a stronger structural invariant: one serialized owner controls admission, active configuration, child generation, physical exchange token, buffer generation, shutdown disposition and recovery ownership. State is currently split among `ProcessBridgeChildController`, `PythonBridge` fields under `stateLock`, and `BridgeOperationOwnership`.

An actor-based coordinator is viable only if blocking pipe I/O is isolated; `availableData` must not stall lifecycle decisions on the actor executor. Keep process supervision, transport framing and operation-specific response validation behind distinct interfaces. Wholesale reconstruction from the accepted baseline is not justified because it would discard useful operation tokens and caller-settings binding and restore the risk of shutdown waiting behind blocking I/O.

Reconsider a broader redesign if generation-conditional recovery cannot be made atomic across lifecycle and buffer ownership, multiple waiters cannot observe exit safely, or state duplication continues to produce defects.

### Proposed lifecycle model

| State | Admission | Ownership / transition |
|---|---|---|
| `STOPPED` | Closed | No current child or exchange |
| `STARTING(epoch, config)` | Closed | One transition owner may install a child |
| `RUNNING(gen, config)` | Open | No active transition or exchange |
| `EXCHANGING(gen, config, opToken)` | Closed to other operations | One token owns write, read, validation and result disposition |
| `DRAINING(gen, recoveryToken)` | Closed | Recovery owner waits for physical exchange completion |
| `EXIT_UNCONFIRMED(gen, recoveryToken)` | Closed | Child custody retained; replacement forbidden |
| `EXIT_CONFIRMED_WAITING_EXCHANGE(gen, opToken)` | Closed | Child is dead, transport owner has not unwound |
| `STOPPED` or next `STARTING` | Closed until successful bind | Reached only after exit confirmation and physical operation release |

Linearization and safety rules:

1. Close admission when the unique transition/recovery owner is recorded under the lifecycle lock.
2. Begin an exchange only when the owner atomically checks `RUNNING`, expected configuration and generation and installs a unique operation token.
3. Publish a response only after framing and validation and an atomic check that the operation token, generation and presentation epoch remain current/nonterminal.
4. End child custody only on exit observed for that generation. End physical-operation custody only when its token is released after the read path unwinds. Neither substitutes for the other.
5. Commit cleanup only if both recovery-owner token and child generation match current state. Late callbacks cannot clear replacement state or publish results.
6. Treat timeout as an observation bound that initiates recovery; if exit or unwind is unproven, admission remains closed and no replacement launches.
7. Never automatically replay an uncertain request; any later request must obtain its own normal authorization and configuration binding.

Deterministic regressions proposed: two recoveries for A with one delayed past B startup; stale cleanup attempting to clear B configuration/buffer/ownership; multiple exit waiters; confirmed child exit while read remains blocked; late valid response after presentation invalidation; stop racing a transition before exchange-token acquisition; unresolved exit followed by exit observation; legacy/aggregate configuration-bound requests contending with replacement; and a negative assertion that drain timeout creates no inference deadline.

### Evidence limitations

F03 did not create a new durable report file or commit because the assignment was read-only. Existing F03 evidence is at commit `30b9894a9f30bbf8ce956d8ebd385f26f75273e1` in `docs/agent-runs/2026-12-13-vip-unified-integration/c03-independent-reviews/C03-INV-F03.md` and `C03-INV-F03-SUPPLEMENT.md`, Draft PR #352. Those are prior F03 materials, not this recovery investigation.

No tests/reports/builds were rerun. Runtime behavior, actual `Process` termination-handler races, and whether the counterexample occurs under ordinary app scheduling are `NOT_OBSERVED`. No formal acceptance or certification is claimed.

## Citation erratum — coordinator transcription

The concise coordinator status sent to the Architect accidentally reversed two call-site ranges. The authoritative investigator response and the citations above have the correct association: **`beginTransition()` at `VIPDesktopApp.swift:916–933`; `stop()` at `:1050–1058`.** No technical conclusion changes.

## Principal Architect adjudication — VIP-EX-052

The Principal Architect independently verified the candidate identity/ancestry and source finding. The research is **accepted with qualifications**; the medium severity label does not supersede the integration-blocking disposition under EX-049.

Accepted architectural requirements:

- Unique generation-bound recovery ownership.
- Atomic reconciliation across lifecycle and transport state.
- Explicit separation of child termination from physical operation completion.
- Stale recovery has no effect on replacement generations.
- No premature admission reopening.
- No automatic replay or repeated authorization/debit.

The Architect notes that the defect is broader than a missing generation comparison: there is no single authoritative ownership boundary covering process termination, recovery, configuration, transport buffers and admission. The unified recovery owner and authoritative lifecycle state machine remain promising options; an actor coordinator is conditional on safe blocking-I/O isolation; wholesale baseline reconstruction is not presently justified. Architectural selection remains held pending the independent Boost research campaign.

The Architect independently reported no Antigravity research PRs observed at adjudication time. Boost-01 had last been observed at an Antigravity permission prompt; Boost-02 and Boost-03 publication were not observed. Boost-04 investigation was reported complete, publication not observed. Do not treat these as PR receipts.

VIP-EX-052 authorizes publication of this documentation only. Product implementation, implementation planning, Generation 4 and portfolio integration remain held. The candidate PR #354 remains draft/open/unmerged; PR #352 was not modified.
