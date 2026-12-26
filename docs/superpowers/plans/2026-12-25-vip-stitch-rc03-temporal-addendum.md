# RC03 temporal integrity plan addendum

## Status and lineage

This is a documentation-only addendum under Ruling 22. It grants no product implementation, native execution, model, provider, protected-media, signing or merge authority. The [original temporal plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/11886c22eb902e6fd83ee4e3454c26d57d4ecbcc/docs/superpowers/plans/2026-12-25-vip-stitch-rc03-temporal.md) at `11886c22eb902e6fd83ee4e3454c26d57d4ecbcc` remains unchanged. Read its task details with the boundaries below.

The backend starting point is RC03 merge `59a44f2adc98fa5db3a8b19e06da63fedbba3764`. Its tree is `8c654d7e92c220f05c941c5d8bafcf97e426e4d0`, identical to the signed #456 head `780ad05f53915a1ec4b828b823bfa74626b97b41`. The older `5268f5508fb7f7883b60a7915e2ce62266583370` reference in the original plan is historical. The complete signed #446 candidate `de708528a78fd915d8e5d43c2496f147132f5daa` is a comparison source. Its native changes are deferred and are not present in the #456 tree. Do not use #446 as the implementation base or assume its native behavior has shipped.

#456 carries the backend catalog and scoped validation changes, the shared catalog fixture, and the narrow library-search schema adjustment. The #446 native differences include `PersonalAccessibilityControls.swift`, `PersonalDiscoveryHitView.swift`, `PersonalLibraryManagement.swift`, `PersonalSourceBrowser.swift` and their associated tests, including `PersonalCatalogWireTests.swift`. They remain separate work. Inspect the actual target's native wire decoding and UI paths before planning any compatibility changes. Any port of deferred native catalog behavior needs its own disposition and exclusive ownership. Temporal work must not implicitly import that entire candidate.

## Observed starting contracts

- `src/vip_fvs/media_presentation_contracts.py` and the Swift media contracts distinguish source identity and integer PTS/timebase. Check the actual wire fields and consumers before proposing a version change. A requested position, mapped player target and observed playback position are separate evidence.
- `personal_preview_adapter.py` currently seeks using a floating-point offset in `_extract_on_demand` and records the window start as the derivative PTS. A successful image extraction does not establish the decoded frame's native PTS. The cache writes objects and its manifest separately, with a per-instance threading lock. Its bounded eviction can remove objects. Atomic replacement of one file alone does not establish generation-wide publication or cross-process reader lifetime.
- `personal_library_publication.py` switches the current index under the publisher lock and the job publication guard. Any preview binding must coordinate with the generation-changing operation itself. A check before taking the lock leaves a race.
- `PlaybackController.swift` already contains source and presentation mapping guards and a cancellation-aware readiness observer. Its seek path has no explicit deadline in the inspected implementation. Audit all call sites and ownership across suspension before extending it. AVPlayer's reported time does not establish the identity of a displayed source frame.

These are source observations at the backend base. Native behavior, actual media timing, cross-process crash safety and host filesystem durability remain unqualified by this document.

## Task A boundary

Task A is the proposed first implementation packet once separately authorized. This addendum does not execute it. Limit A to independent synthetic temporal oracle definitions and fixtures, Python/Swift fixture tests, and a versioned internal publication-contract document. The original plan reserves `tests/vip_fvs/unit/test_temporal_contract_fixtures.py`, `tests/fixtures/temporal/`, `docs/architecture/VIP_TEMPORAL_PUBLICATION_CONTRACT.md` and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/TemporalContractFixtureTests.swift`. Confirm exclusive paths and the exact base before any write-capable packet starts.

Derive expected rational times independently for zero, nonzero and negative origins, variable frame durations, 1001/30000 timebases, partial pairs, mismatches, edit gaps, overlaps, non-unit rates and priming. Separate expected refusal from expected mapping. Fixtures describe synthetic cases and contract expectations. They do not certify the current extractor or player. Run only authorized fixture tests and record unsupported behavior as such.

The internal contract should specify job and generation identity, immutable object digests, manifest version, atomic visibility, idempotent retry and recovery. Define lock ordering with the existing publisher lock and job guard, including the generation-changing operation. Specify reader descriptor acquisition while protected, the read lifetime and deferred deletion where unlink semantics cannot be established. Compare leases and journals if immutable objects and locked acquisition cannot meet the contract. Hand off exact fixture and contract digests for review before dependent work. A does not modify product code or canonical contracts.

## Deferred packets

| Packet | Dependency and exclusive scope | Qualification before handoff |
| --- | --- | --- |
| B | A contract review. Own publication and recovery in `personal_delivery.py`, `personal_library_publication.py` and a proposed preview-publication module and tests. Coordinate any cache interface change before C. | Inject failures around object writes, manifest replacement and index switch. Recheck current generation while holding the same cross-process lock as the switch. Test competing binders, stale generations, repeat binds, restart and concurrent readers/cleanup. Preserve the sealed index on preview failure. |
| C | A and B's frozen interface. Own `personal_preview_adapter.py` extraction and attribution plus dedicated Python tests. B must release any overlapping adapter work first. | Generate FFmpeg fixtures and verify actual decoded frame PTS, timebase, stream, VFR and nonzero origins against independent expectations. Reject mismatches. Preserve requested-offset labels where permitted and test cancellation, eviction and interrupted staging. |
| D | A contract review. Own `PlaybackController.swift` and playback call sites in `VIPDesktopApp.swift` and `PersonalLibraryManagement.swift`, plus dedicated tests. Coordinate shared wire changes with C. | Test edit mapping, partial timing pairs, readiness and seek deadlines, cancellation and owner replacement. Check ownership after each suspension. Cancel underlying seeks best effort and complete waiters once. Suppress stale callbacks and playback. |
| E | B, C and D handoffs. Own integration in `PersonalLibraryManagement.swift` and `PersonalDiscoveryHitView.swift` after D releases shared paths, with dedicated state tests. Assess deferred native catalog compatibility separately. | Preserve bounded eviction and explicit selected retry. Test cache pressure, selection replacement and stale responses. Verify Python/Swift wire parity and full regressions against the exact candidate. |
| F | E candidate. Own dedicated qualification tests. Native operation requires separate authorization and isolated synthetic identity/state. | Test interruption, restart, source custody, concurrent readers and native timing. Record automated, interactive and hosted evidence separately. Mark unobserved cases explicitly. Run workspace and secret checks before any separately authorized publication. |

B and D may proceed concurrently after A only with disjoint ownership. C depends on B's interface. E must wait for D to release shared Swift paths. F qualifies the integrated candidate and records its exact SHA and dependency fingerprints. No packet is authorized by this table.

## Assumptions and reconsideration

The proposed immutable-object design assumes the supported filesystem can provide the required atomic replacement, durability and reader lifetime. Validate file and directory sync behavior and cross-process lock ordering. If those assumptions fail, document the evidence and reconsider a durable idempotent journal. A lock by itself cannot recover a partial write. Ignore unknown cache versions safely and preserve source media and sealed generations during rollback.

The extraction design assumes pixels and native PTS can be tied to the same decoded frame. If FFmpeg evidence cannot establish that link, leave native timing unavailable. The playback design assumes supported edit mappings can be represented without guessing; unsupported gaps, overlaps or warps fail closed. A legacy requested offset may be used only under the separately reviewed fallback contract and must retain its requested label.

Rollback isolated candidates in reverse dependency order, beginning with F/E, then D/C/B and A. Retain the original plan, prior readers and source evidence. Never reinterpret an unbound preview as verified. Editing, rendering, export and model or protected-source execution remain outside this plan.
