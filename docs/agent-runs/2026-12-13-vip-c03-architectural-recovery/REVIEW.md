# VIP-C03 Independent Adversarial Review

## Review identity

- Candidate base: `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`).
- Candidate head: `587d07addcfef1a8d382ffde012934ed52bb699d` (tree `d669e82daba20c8d5444df80ab1f4808bf465207`).
- Review worktree branch: `codex/vip-c03-review-20261214`.
- Changed candidate paths: two Swift source files plus `VIPDesktopApp.swift`, two Swift test files, three JSONL fixtures, one Python fixture test, design, plan, TDD receipts and verification receipts. No Python production source or package manifest changed.
- Disposition: **NEEDS WORK**. The implemented compatibility fixes and framing checks are useful, and the reported Swift/Python test evidence is bounded. The implementation does not yet satisfy several load-bearing architectural and contract requirements in its own approved plan.

## Findings

### P1 — Process resources are still retired without physical-I/O custody

[VIPDesktopApp.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:79) still performs stdout reads using `FileHandle.availableData`. `interruptAndWait` installs/replaces `Process.terminationHandler` only when stopping at lines 86–98, and `cleanupAfterExit` clears the controller state and closes output/stderr handles immediately at lines 102–108. There is no per-generation session object, read/write in-flight accounting, exit latch, or join for the stderr reader. Thus exit confirmation can race with a blocked `availableData` call or the stderr drainer, and cleanup can close a handle still in physical use. A termination before the handler is installed is also not observed through a persistent latch. The bounded echo-process test checks reuse/restart; it does not exercise blocked read + concurrent supervision + deferred close.

**Required:** implement the plan’s generation-owned `ChildSession`, one pre-launch termination notification with multiple observers, independent supervision, and retirement only after both exit and physical I/O unwind. Keep an unresolved generation closed to replacement when that unwind is not observed.

### P1 — Post-write I/O uncertainty is not a terminal disposition

[VIPDesktopApp.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:950) classifies a failed exchange only through `isBridgeCorruption`. That classifier at lines 1091–1099 omits `processExited` and all non-`BridgeError` `FileHandle.write`/read failures. `exchangeOnController` writes before reading at lines 1016–1018. A partial write or EOF after a write does not prove that the child received no request or that the stream is synchronized, yet the simple exchange path calls `finishExchange(... terminal: false)` and may return admission to `running`. Public synchronous operations such as `search(query:topK:)` use that simple path. A still-running child with a closed/partial stream can therefore receive a subsequent request after an uncertain prior request.

**Required:** track whether the first write began and classify any post-write I/O failure as execution-uncertain for that exact generation; close admission and reconcile/retire only under confirmed custody. Never retry/replay automatically. Add an injected partial-write/EOF regression that asserts no subsequent write and exact generation disposition.

### P1 — The response buffer has no aggregate memory bound

[BridgeLifecycle.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift:63) appends the entire chunk before validating it. `validateBufferedResponseLines` at lines 70–80 checks each LF-delimited record size and the final partial record size, but does not cap total buffered bytes or record count. A child can deliver a very large chunk containing many individually short LF records; validation scans it and only later `takeResponseLine` rejects trailing data. This is not a bounded read despite the per-line 65,536-byte check.

**Required:** impose a separate bounded total-chunk/aggregate-buffer budget before retaining input, preserve the LF-inclusive per-record cap, and test a chunk of many individually valid records that exceeds the aggregate limit.

### P1 — Most operations still accept unvalidated success payloads

[VIPDesktopApp.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:1020) scans JSON and decodes a generic envelope, but `result` is optional and success does not require it. The only operation-specific validations in `exchangeOnController` are `search_personal_local_library` and `source_identity_playback` at lines 1030–1040. For the other registered operations, an `OK` envelope with no result, mismatched inner status, or wrong operation payload passes this boundary and is returned as if synchronized success. The UI later decodes it outside exchange custody. `BridgeContracts.swift` defines request argument keys, not typed request/response variants or response validators.

**Required:** enforce required result and status consistency for every response type while exchange custody is held; retain legitimate `null` and extension fields. Add per-operation fixture cases, including missing-result nominal success and contradictory inner status, and verify exact classification.

### P1 — Lifecycle coordinator is not the planned sole lifecycle authority

[BridgeLifecycle.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift:3) moves the previous `BridgeOperationOwnership` mechanism and adds generation/buffer fields, but there is still no explicit lifecycle phase table, sticky stop intent, recovery-owner token, or exit-observation state. `activeChildGeneration` remains optional (lines 19, 32–35), and `clearChild` accepts an optional generation (lines 43–49). Meanwhile `ProcessBridgeChildController` continues to independently own mutable process, handles, launch configuration and generation behind a second lock. This does not implement the design’s coordinator/session split and does not establish the claimed one-writer lifecycle invariants for child resources.

**Required:** make coordinator transitions generation-specific and event-driven, add recovery ownership and sticky stop semantics, and represent each physical child as an immutable-generation session whose effects are reconciled through that coordinator. Keep wildcard/nil termination and cleanup impossible at the API boundary.

### P2 — Request identities remain predictable and are not generation-bound

[BridgeLifecycle.swift](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift:37) creates request IDs from a process-local incrementing counter (`vip-1`, `vip-2`, …). The approved design explicitly requires unpredictable request identities bound to a generation. The ID is reset only if the `PythonBridge` instance is recreated, not when a child generation changes, and generation is not encoded or checked as part of the wire identity.

**Required:** use an unpredictable per-generation request identity source and bind response correlation to both request and immutable child generation. Add restart and cross-generation mismatch tests.

### P2 — The fixture set and evidence receipts do not establish the planned coverage

Only three shared wire fixtures are present: legacy playback request/response and one contradictory outer-success/error response. There are no shared fixtures for aggregate playback, `NO_MATCH`, hybrid `ABSTAIN`, valid denial, transport error, duplicate keys, PTS, or byte boundaries as promised by plan step 1 and the design. Some cases exist as inline Swift JSON, but the Python fixture consumer only checks three JSON shapes and does not validate Python bridge request/response behavior against the common cases. The TDD receipt summarizes RED outcomes but does not preserve the raw failing output or output hashes required by the plan. Mutation checks, deterministic lifecycle recovery/stop-during-start cases and the generation quarantine/fence scenarios listed in the plan are not evidenced.

**Required:** complete the shared fixtures and production-owner assertions, persist command/output hashes for chronological RED, and record the targeted mutation/interleaving evidence or explicitly disposition any requirement that cannot be exercised under scope.

### P2 — Verification receipt references a stale candidate SHA

[VERIFICATION.md](/Users/yusuf/.codex/worktrees/vip-c03-review-20261214/video-intelligence-pipeline/docs/agent-runs/2026-12-13-vip-c03-architectural-recovery/VERIFICATION.md:8) and line 29 refer to `ced866a2e21c76144bb3fb0ffc0bf599806d1f27`, while the reviewed candidate is `587d07addcfef1a8d382ffde012934ed52bb699d`. The receipt itself says final verification must bind to final HEAD, so this evidence is not bound to the reviewed tree. It also says the build was before the latest async facade at line 14, though the current candidate includes that facade; the final build command/evidence should be updated against the exact head.

**Required:** refresh the receipt after fixes with exact final HEAD/tree and rerun applicable final checks on that revision. Do not attach this review memo to a different candidate without a new review.

## Test/evidence notes

- Candidate tests add focused coverage for legacy occurrence-only playback, contradictory outer envelope, blank/coalesced framing, basic request preflight, and `NO_MATCH`/hybrid `ABSTAIN`. Those are useful, single-purpose additions.
- The candidate reports 114 synthetic Swift tests passing, 28 selected Python tests passing, two bounded synthetic-process invocations, and a workspace verifier pass with one reference-source/map integrity skip. The actual-process evidence is limited to a standard-library echo child and does not qualify blocked-reader custody, handler races, or GUI integration.
- No Python production files or package dependencies were changed in the candidate, consistent with the authority boundary.

## Review disposition

This is a focused partial recovery, **not ready for Architect adjudication** under the plan’s acceptance criteria. The confirmed P1 lifecycle/resource, uncertain-I/O, framing-budget and generic-success validation gaps are in-scope and load-bearing. No merge or production-readiness conclusion follows from this review.
