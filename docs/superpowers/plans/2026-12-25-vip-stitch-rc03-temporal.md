# RC03 Temporal Integrity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use the repository's throughput and lane protocols with Superpowers TDD and verification-before-completion. Track steps with checkboxes. This document grants no implementation or merge authority.

**Goal:** Preserve source-native temporal evidence through preview publication and coordinate playback without stale ownership or invented frame precision.

**Architecture:** Keep sealed index authority separate from optional preview availability. Stage derivatives by job and publish a verified generation manifest over immutable objects where feasible. Coordinate typed playback mapping and cancellation centrally while preserving existing selection ownership.

**Tech Stack:** Python, FFmpeg/ffprobe, Swift, AVFoundation, existing local storage and XCTest.

**Spec:** docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md; docs/architecture/CANONICAL_CONTRACTS.md; candidate baseline 5268f5508fb7f7883b60a7915e2ce62266583370 (#446). Co-Owner ruling VIP-STITCH-RC03-TEMPORAL-PLAN-01.

## Global Constraints

- Planning only. Select the final base after #446 disposition; no product changes, live providers, protected media, or canonical-main merge.
- Preserve source bytes, source-native integer PTS and rational timebase, provenance and assertion evidence classes. Requested offsets, mapped seek targets and observed playback time remain distinct.
- A sealed index can remain valid when preview binding fails. Unbound, stale or mismatched previews must never appear as verified.
- Keep the #446 bounded cache and explicit retry. Avoid automatic regeneration loops.
- No editing, rendering, montage or export work. No new persistence service without evidence that existing storage cannot satisfy the contract.

## Review Focus

1. Interrupted publication never exposes a mismatched preview.
2. Concurrent readers see one committed generation or an unavailable preview.
3. VFR and nonzero origins retain decoded frame identity.
4. Partial timing metadata cannot become an exact seek.
5. Cancellation and selection replacement prevent stale playback.

## Contract and dependency order

A freezes shared contracts and independently generated fixtures. B owns publication and recovery. C owns extraction and attribution after B's interface is frozen. D owns the Swift coordinator and its call sites after A. E integrates #446 preview behavior after B/C and D. F performs cross-language and native qualification after E. B and D may run concurrently with exclusive paths. C and E must serialize changes to shared files.

## Task A — Shared contracts and independent oracles

**Owner:** Contract lane. **Files:** proposed new tests/vip_fvs/unit/test_temporal_contract_fixtures.py, shared synthetic fixture data under tests/fixtures/temporal/, and docs/architecture/VIP_TEMPORAL_PUBLICATION_CONTRACT.md (proposed internal contract). Existing canonical contracts change only under separate authority. No product edits in this task.

- [ ] Inventory existing wire fields in media_presentation_contracts.py and MediaPresentationContracts.swift. Record typed source PTS/timebase, requested position, mapping target, generation and evidence class.
- [ ] Write independent fixtures for zero/nonzero/negative origins, VFR, rational 1001/30000, partial and mismatched timing, edit-list gaps/overlaps/warps and priming. Derive expected values independently of the implementation.
- [ ] Freeze internal publication contract v1 in the proposed contract document. Specify job identity, immutable object digest, generation binding, atomic manifest visibility, idempotent bind outcomes and recovery. Hand off its commit and content digest to B/C/D. Record compatibility and migration choices for existing cache entries.
- [ ] Compare reader leases, locked descriptor acquisition and deferred garbage collection. Prefer a shared publication/cleanup lock while opening a verified immutable object, retaining its descriptor for the read lifetime, with deferred cleanup if safe unlink semantics cannot be established. Freeze lock ordering, cross-process behavior, reader lifetime and deletion eligibility in the contract. Reserve apps/macos/VIPDesktop/Tests/VIPDesktopTests/TemporalContractFixtureTests.swift for A alongside the Python fixtures. Both languages consume the same versioned wire contract.
- [ ] Run focused Python and Swift fixture tests. Confirm expected RED for unsupported behavior, then hand off fixture hashes and contract ownership. No invented passing evidence.

## Task B — Publication and recovery

**Depends on:** A. **Owner:** Python publication lane. **Files:** src/vip_fvs/personal_delivery.py, src/vip_fvs/personal_library_publication.py, proposed src/vip_fvs/personal_preview_publication.py and tests/vip_fvs/unit/test_personal_preview_publication.py. Own publication interfaces only. Coordinate any required cache API change before C starts.

- [ ] Inject failures before staging, after object write, before/after manifest replace and after index publication. Assert index validity and preview unavailability until binding verifies.
- [ ] Prefer immutable content-addressed objects and an atomically replaced generation manifest. Bind to source revision, stream, native timing and sealed generation. Prove durability requirements for file and directory sync on supported filesystems.
- [ ] Preserve the existing index pointer switch in personal_library_publication.py. Bind only after the switched generation is verified current; a crash after the switch leaves the index valid and previews unavailable. Reject stale binders, make repeated binding idempotent, and protect objects still referenced by concurrent readers from cleanup. Never roll back source or sealed index on preview failure.
- [ ] Prevent the check/bind race with a conditional commit under the same cross-process publisher lock used by the index pointer switch. Recheck current generation while holding that lock, then atomically replace the generation-scoped preview manifest before releasing it. Readers validate generation and acquire object descriptors under the corresponding lock; cleanup follows the frozen lifetime contract. Test a competing pointer switch between the initial check and commit, repeated binds and concurrent cleanup deterministically. Confirm lock ordering with the existing publication guard before implementation.
- [ ] If immutable publication cannot satisfy existing layout, document evidence and use a durable idempotent journal. A lock alone cannot recover interrupted writes.
- [ ] Test competing publishers, concurrent readers, restart recovery, stale generation and failed publication. Make recovery idempotent and cleanup bounded without deleting source media.
- [ ] Run focused tests and review exact changed paths before releasing B's interface to C.

## Task C — Native extraction and attribution

**Depends on:** A and B's frozen interface. **Owner:** Python extraction lane. **Files:** src/vip_fvs/personal_preview_adapter.py, proposed tests/vip_fvs/unit/test_personal_preview_native_pts.py and tests/vip_fvs/integration/test_personal_preview_native_pts.py. B may not edit the adapter concurrently.

- [ ] Add independent FFmpeg-generated tests for actual decoded PTS, filter timebase, VFR, nonzero origins, stream selection and source immutability.
- [ ] Reuse #438's decoded-frame direction only when pixels and native PTS are proven to come from the same frame. Reject mismatched timebases and stale bindings.
- [ ] Reuse #442's requested-offset labels only for explicitly permitted retained-window previews. Never promote a requested offset to native PTS. Resolve Python/Swift wire parity with D before changing shared fields.
- [ ] Test generation isolation, concurrent extraction, cancellation, cache eviction and interrupted staging. Run focused tests and retain the original source hashes.

## Task D — Playback coordinator

**Depends on:** A. **Owner:** Swift playback lane. **Files:** apps/macos/VIPDesktop/Sources/PlaybackController.swift, relevant playback call sites in VIPDesktopApp.swift and PersonalLibraryManagement.swift, proposed PlaybackControllerTests.swift. Reserve these paths until handoff to E.

- [ ] Test mapping gaps, overlaps, non-unit rates, empty edits, priming, missing/partial timing pairs and out-of-range seeks with independent segment fixtures.
- [ ] Adapt #441's shared typed mapping, preserving #435's useful guards. Permit legacy fallback only when both native fields are absent and the UI labels the result as requested.
- [ ] Bound readiness and seek waits. Check cancellation and owner token after every suspension, before binding a player and before playing. Do not claim AVPlayer time establishes displayed source-frame identity.
- [ ] On seek timeout or cancellation request best-effort cancellation of the underlying AVFoundation seek. Complete the observable waiter exactly once and suppress stale callbacks and playback side effects even if cancellation is cooperative. Use a controllable clock and callback fixtures to test timeout/completion races and cleanup.
- [ ] Test replacement during readiness and seek, timeout, cancellation and unsupported mappings across source, collection and personal-library surfaces. Run focused XCTest and full Swift regression.

## Task E — Controlled integration with #446

**Depends on:** B, C and D. **Owner:** Integration lane. **Files:** PersonalLibraryManagement.swift and PersonalDiscoveryHitView.swift after D releases ownership; PersonalDiscoveryStateTests.swift and PersonalLibraryManagementTests.swift.

- [ ] Reconcile selected and unselected evictions with verified generation-bound previews. Preserve explicit selected retry and prevent repeated automatic requests.
- [ ] Exercise cache pressure, rapid selection changes and stale asynchronous responses with deterministic limits. Verify no false available state or playback side effect.
- [ ] Run Python/Swift wire compatibility tests, then full regressions. Record the exact candidate SHA and dependency fingerprints.

## Task F — Qualification and rollback

**Depends on:** E. **Owner:** Verification lane. **Files:** proposed tests/vip_fvs/integration/test_temporal_publication_qualification.py and apps/macos/VIPDesktop/Tests/VIPDesktopTests/TemporalQualificationTests.swift only. Existing product and other lanes' tests remain read-only. Native evidence under docs/agent-runs/ requires separate authorization.

- [ ] Inject interruption at every material publication boundary and verify restart and simultaneous readers. Verify source custody and generation isolation.
- [ ] Run genuine FFmpeg synthetic fixtures and XCTest/AVFoundation mapping tests. Record separately what was observed interactively, in automation, and in hosted CI.
- [ ] Use an isolated synthetic app identity for native focus, keyboard, VoiceOver, eviction/retry and cancellation qualification where supported. Record NOT_OBSERVED for unavailable cases.
- [ ] Run workspace verifier and secret audit. Report limitations and exact SHAs for independent review before any merge decision.
- [ ] Roll back isolated candidate commits in reverse dependency order F/E, then D/C/B, then A. Keep the prior reader compatible with existing cache entries or ignore unrecognized versions; never reinterpret them. Preserve original PRs, sealed indexes and source media. Incomplete preview bindings remain unavailable and recoverable.

## Alternative reconsideration

Revisit immutable manifests if the existing cache layout cannot provide atomic visibility without incompatible migration. Reconsider native extraction if decoded evidence cannot be tied to returned pixels and timebase. Reconsider shared playback mapping if container edit semantics cannot be represented faithfully. A cross-process lock alone cannot establish crash recovery. No original PR is closed by this plan.
