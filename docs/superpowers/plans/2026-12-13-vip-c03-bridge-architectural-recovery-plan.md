# VIP-C03 Bridge Architectural Recovery Implementation Plan

## Goal and fixed authority

Implement and verify the VIP-GOTBA design in [the recovery design](../specs/2026-12-13-vip-c03-bridge-architectural-recovery-design.md). This plan is bounded to the desktop bridge, its current callers, shared wire-contract verification, and task evidence. Base: rejected candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`, tree `40926d236c09ec751d6f327bc38078c7ce319cb1`. Expected PR target: `codex/vip-unified-integration-20261213` at `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`. No canonical-main mutation, Python production edits, new dependencies, protected media, model/provider activity, GUI launch, unrelated portfolio work or Gate promotion.

## Exact write allowlist

Only these paths may be added or changed for this task:

1. `docs/superpowers/specs/2026-12-13-vip-c03-bridge-architectural-recovery-design.md`
2. `docs/superpowers/plans/2026-12-13-vip-c03-bridge-architectural-recovery-plan.md`
3. `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`
4. `apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift` (new authoritative lifecycle and generation-custody types)
5. `apps/macos/VIPDesktop/Sources/BridgeTransport.swift` (new child-session, supervision, framing and transport types)
6. `apps/macos/VIPDesktop/Sources/BridgeContracts.swift` (new typed operation requests, envelopes, validators and failure disposition)
7. `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`
8. `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeRecoveryTests.swift` (new deterministic production-owner regressions)
9. `tests/contracts/bridge_wire/*.jsonl` (shared golden protocol fixtures consumed directly from both test suites)
10. `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py` (new model-free fixture consumer)
11. `docs/agent-runs/2026-12-13-vip-c03-architectural-recovery/TDD-RECEIPTS.md`
12. `docs/agent-runs/2026-12-13-vip-c03-architectural-recovery/VERIFICATION.md`
13. `docs/agent-runs/2026-12-13-vip-c03-architectural-recovery/REVIEW.md`

Do not edit `src/vip_fvs/bridge.py`, the Swift package manifest, other product areas, old task/research records or prior candidate branches. If actual source inspection proves an in-scope required fix cannot be made without an additional path, stop that dependent slice and request exact Architect adjudication before widening the allowlist. The reviewer may create only its path 13 memo; the implementation owner writes all other paths.

## Ownership and interfaces

One implementation writer owns paths 3–12. `BridgeLifecycle.swift` owns the authoritative state and transition table. It has a non-optional generation ID, exact immutable launch configuration, one active operation token, presentation epoch, pending stop intent and one recovery-owner token. All changes linearize under one `NSCondition`; it returns effects and never performs I/O while locked.

`BridgeTransport.swift` owns immutable-generation `ChildSession` resources and the dedicated non-cooperative I/O worker. Process exit notification is installed once before launch and fans out through an exit latch. A separate supervisor requests termination and waits within the existing five-second observation bound. Handles are retired only after child exit and physical I/O unwind. No global signal changes, SIGKILL escalation or process-group signaling.

`BridgeContracts.swift` owns the exhaustive typed bridge operation/variant model, operation-specific argument validation, outer envelope rules, payload contracts and one centralized failure classifier. The legacy and aggregate `source_identity_playback` variants remain distinct in Swift while using the same protocol-v1 operation name. Existing sync helpers remain available to tests and non-UI callers; all app/UI call paths dispatch their blocking work to the dedicated worker through continuation-based async facades, never by blocking MainActor or Swift's cooperative executor.

`VIPDesktopApp.swift` wires existing callers and UI presentation to the new interfaces, removes duplicate mutable lifecycle authority, preserves product behavior, restores valid `NO_MATCH`/hybrid `ABSTAIN`, and ensures stale presentation cannot mutate child health. It keeps inspection-only playback wording and all existing route/settings semantics.

## Dependency order and chronological RED/GREEN steps

### 0. Custody and baseline

- Reconfirm the clean dedicated worktree, exact base/tree, branch, active/remote branch state, signed-commit configuration and target branch tip.
- Record the baseline separately for `5efbfefa` and accepted `a25fca9`; the latter is the ancestry/PR comparison base, not a replacement implementation checkout.
- Inventory the current Swift test selection and inspect excluded real-process behavior before running suites. No source write until the test-only RED receipt is recorded.

### 1. Test-only behavioral RED

- Add single-defect, production-owner regressions for V1–V3 generation/recovery fencing (including a nil-current-generation window), stop-during-start/queued admission, I/O-unwind-after-exit, multi-waiter exit, presentation invalidation, legacy and aggregate playback, contradictory envelopes, request preflight, framing and `NO_MATCH`/`ABSTAIN` presentation.
- Replace timing races with named barriers/scripted child behavior; keep a wall-clock watchdog only for hangs. Assert exact error/disposition, writes, launch counts, child IDs, config/buffer ownership and subsequent operations.
- Add shared fixture files for legacy/aggregate playback, search/`NO_MATCH`, hybrid abstention, denial, transport error, malformed/contradictory envelopes, duplicate keys, PTS and exact byte boundaries. Add the Python fixture consumer.
- Run only new focused cases on the unmodified product baseline. Each must compile and fail for its intended behavioral assertion. Save raw commands/exit codes/output hashes in `TDD-RECEIPTS.md`, then sign a test-only commit before product edits. A compile/setup failure is not RED; repair the test harness without changing product code.
- Preservation gate: compare all existing test method/assertion counts and the existing process-test selection against base; do not delete/skip/weaken a test without a direct stronger replacement recorded in the receipt.

### 2. Lifecycle authority GREEN

- Implement `BridgeLifecycleCoordinator` pure state and effects. Preserve no-I/O-under-lock, explicit startup/transition/exchange/recovery ownership, sticky stop, distinct child exit and I/O unwind, and unresolved closed admission.
- Run lifecycle-only RED tests to GREEN. Add event-table coverage for partial startup failure, child exit during startup, competing stops/configuration requests, same-config reuse, stale completions, late exit and explicitly new operations after full recovery.
- No controller/process changes until the pure state transitions and lifecycle tests pass.

### 3. ChildSession and supervisor GREEN

- Move process, pipes, stdout buffer, stderr drain and request sequence into a generation-owned `ChildSession`. Install one termination handler before `run()`. Support multiple exit observers.
- Place all blocking reads/writes on a dedicated serial I/O worker. Keep supervision/termination independent. Use bounded throwing reads, preserve partial records, exact LF-inclusive 65,536-byte wire bound, and defer safe resource close until physical read/write custody ends.
- Reconcile partial launch, unexpected idle/active exit, EOF, partial write, timeout and late exit through generation-specific lifecycle events. Do not replay a request after any uncertain post-write outcome.
- Run barrier-controlled controller-contract and blocked-reader/supervisor tests to GREEN. Confirm the `Task.detached` UI call sites have moved to continuation-based worker facades.

### 4. Typed contracts and framing GREEN

- Define the full operation matrix against the Python registry and actual Swift production callers. Encode request variants and validate local arguments, JSON representation, request identity and outgoing byte budget before the first pipe write.
- Parse one bounded line at a time; reject blank/malformed records, duplicate keys, excess nesting, wrong request/generation identity and already-observed trailing records. Preserve standalone raw decoder limits as a distinct rule.
- Enforce common envelope consistency and operation-specific response validation before exchange custody is released. Check signed source-native PTS exactly (including negative values and values above `2^53`), interval order, and positive rational timebase without imposing a universal numeric ceiling.
- Distinguish local pre-write failure, valid denial, synchronized backend error with execution uncertainty, corrupt protocol/payload, post-write uncertainty, stale presentation and stale generation. Do not infer backend non-execution solely from an error code; never retry or re-debit.
- Run typed contract, mutation and shared fixture tests in Swift and Python to GREEN. Python source remains unchanged unless a separately recorded Architect ruling authorizes a necessary correction.

### 5. Presentation and compatibility GREEN

- Route `playLibrarySource` through a legacy typed playback request and aggregate playback through an exact-pair typed request. Preserve verified source identity/custody, absolute path and inspection-only behavior.
- Keep transport health separate from `DiscoveryModel` presentation identity. Superseded success/error is discarded without invalidating a healthy child; malformed protocol still quarantines its exact generation.
- Treat valid `NO_MATCH` and hybrid `ABSTAIN` as completed empty/abstained outcomes; retain `hybridTerminology` and `hybridLexicalState`. Preserve valid denial/empty collection distinction and existing product terminology.
- Run caller-level, lifecycle regression and candidate-reference continuity tests to GREEN.

### 6. Complete authorized verification

- Run focused Swift bridge tests, then inspect selection and run the complete authorized Swift desktop test suite; run model-free Python bridge/contract tests only.
- Run repeated deterministic interleaving tests and targeted mutation checks for generation fence, no-wildcard termination, admission closure, duplicate keys, contradictory envelopes, exact playback pair and stale presentation.
- Run applicable workspace verifier, secret audit and production Swift compilation/build checks. Record exact commands, exit codes, counts, skips and exclusions.
- After all synthetic suites pass, use no more than two actual-process qualification invocations and no more than 16 synthetic child launches cumulatively, `/usr/bin/python3` only, each invocation under 120 seconds. Fixture programs use only the Python standard library, launch no descendants and use no network, archive, credentials or model runtime. Never signal a process without positively identifying it as this test's child. No SIGKILL escalation or process-group signaling. Record actual process outcomes separately from synthetic tests; if custody is unresolved, stop that lane.

### 7. Independent adversarial review and bounded fixes

- Request one independent reviewer after a complete candidate diff and evidence bundle exist. The reviewer inspects source, tests, design/plan, exact base/head/tree, changed paths and all critical concurrency/contract scenarios; no formal certification language.
- Resolve confirmed critical/important in-scope findings with at most two correction generations. Each correction begins with behavioral RED. Do not implement speculative recommendations; record their disposition and evidence.
- Re-run all affected and final verification on the exact reviewed candidate. Commit the review disposition and verification receipts.

### 8. Draft PR delivery

- Verify the target remains at the exact expected `a25fca9…` commit, candidate base is the exact rejected `5efbfefa…`, intended branch custody is clean, commit signatures validate, and all changed paths match this allowlist.
- Run diff/secret/workspace/evidence checks; fetch again; push only the assigned branch with a normal non-force operation; create/update only the assigned private Draft PR targeting `codex/vip-unified-integration-20261213`.
- Verify remote parity, exact PR head/base, cumulative changed files, draft/open status and no merge. Do not modify PR #354/#356–#360, target branch, governance branch or canonical main.

## Six-cycle cumulative plan refinement

Planning mode `PLANNING`, intent `REFINE`, exactly six cycles; each pass edits the cumulative plan.

1. **Accuracy:** bind to verified SHAs, test tools, project file locations, app targets and current API callers; label all unmeasured behaviors `NOT_OBSERVED`.
2. **Completeness:** cover lifecycle events and all 24 operation contracts, including both playback variants, denials, status variants, no-match, abstention, malformed framing and resource custody.
3. **Architecture:** keep one lifecycle writer, one immutable physical session per generation, and one typed contract boundary; avoid overlapping file ownership or locks held over effects.
4. **Adversarial checks:** include stale and nil generation windows, duplicate recovery, coalesced/late bytes, blocked reads, child exit, stop intent, malformed nominal success, exact PTS and no replay.
5. **Scope/execution:** use a frozen allowlist, test-only chronological RED commit, compatibility-preserving Swift changes, no unapproved Python product changes, and bounded synthetic child qualification.
6. **Final consistency:** recheck owner corrections, test preservation, mandatory regression scenarios, review cap, PR target and all prohibition boundaries; tie every completion claim to candidate-specific evidence.

Material plan refinements: split logical lifecycle from immutable physical resource custody; moved app-side blocking away from `Task.detached`; added the nil-generation stale window and pending-stop coverage; made fixture ownership and Python consumption explicit; and separated synthetic suite, actual-process qualification and draft publication gates.

## Acceptance and stop conditions

The candidate is `RECOVERY_CANDIDATE_VERIFIED_READY_FOR_ARCHITECT_ADJUDICATION` only if mandatory invariants, findings dispositions, operation coverage, chronological RED/GREEN, deterministic concurrency, critical-guard mutation checks, preservation, focused/full tests, build, secret/workspace checks and independent review are all observed with no unresolved critical/important issue. Otherwise report `RECOVERY_IMPLEMENTED_QUALIFICATION_PENDING`, `PARTIAL_RECOVERY_WITH_EXPLICIT_BLOCKER`, or `RECOVERY_BLOCKED` as evidence warrants. No result implies production readiness or portfolio acceptance.

Stop only the affected dependency slice for an actual source/contract conflict, an unresolved child/resource-custody state, inability to establish chronological behavioral RED, or an unavailable hard verification/review/publication prerequisite. Continue independent authorized Swift/model-free work where safe; never substitute a different base, silently widen file scope, auto-replay an operation, or call an unobserved gate a pass.
