import XCTest
@testable import VIPDesktop

final class PersonalDiscoveryStateTests: XCTestCase {
    private func hit() throws -> ManagedLibraryReply.Hit {
        try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"one","window_fingerprint":"window","score":0.8,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}
        """.utf8))
    }

    func testLayoutChangesPreserveSelectionAndGeneration() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("library")
        state.setQuery("dance")
        let token = state.beginSearch()
        let result = try hit()
        XCTAssertTrue(state.accept(token, generation: "generation", hits: [result]))
        var layout = WorkspacePresentation()
        for value in WorkspaceLayout.allCases {
            layout.layout = value
            XCTAssertEqual(state.selectedHit, result.id)
            XCTAssertEqual(state.generation, "generation")
            XCTAssertEqual(state.query, "dance")
        }
    }

    func testStaleSearchCannotReplaceCurrentLibraryOrQuery() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("one")
        state.setQuery("dance")
        let token = state.beginSearch()
        state.setQuery("music")
        XCTAssertFalse(state.accept(token, generation: "old", hits: [try hit()]))
        let next = state.beginSearch()
        state.selectLibrary("two")
        XCTAssertFalse(state.accept(next, generation: "old", hits: [try hit()]))
        XCTAssertNil(state.generation)
    }
    func testStructuredErrorsRemainDistinguishable() {
        XCTAssertEqual(personalLibraryErrorMessage(BridgeError.operationFailure("STALE_PLAYBACK_SOURCE")),
                       "Local operation failed (STALE_PLAYBACK_SOURCE). Refresh the library and try again.")
        XCTAssertNotEqual(personalLibraryErrorMessage(BridgeError.invalidPayload),
                          personalLibraryErrorMessage(BridgeError.processExited))
    }

    func testNewSearchInvalidatesEarlierGenerationAndSelection() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("one")
        state.setQuery("dance")
        let first = state.beginSearch()
        XCTAssertTrue(state.accept(first, generation: "g1", hits: [try hit()]))
        let second = state.beginSearch()
        XCTAssertNil(state.selectedHit)
        XCTAssertFalse(state.accept(first, generation: "g1", hits: [try hit()]))
        XCTAssertTrue(state.accept(second, generation: "g2", hits: []))
        XCTAssertEqual(state.generation, "g2")
        XCTAssertNil(state.selectedHit)
    }
    func testPlaybackRequiresCurrentSelectionAndGeneration() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("one")
        state.setQuery("dance")
        let result = try hit()
        let token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [result]))
        XCTAssertTrue(state.isCurrentPlayback(library: "one", generation: "g1", hit: result.id))
        state.setQuery("music")
        XCTAssertFalse(state.isCurrentPlayback(library: "one", generation: "g1", hit: result.id))
    }
    func testManagedLibraryErrorPreservesBackendCode() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"request","status":"ERROR","result":{"status":"ERROR","error_code":"FIXTURE_SOURCE_UNAVAILABLE"}}"#.utf8)
        XCTAssertThrowsError(try decodeManagedLibraryReply(data, requestID: "request")) { error in
            XCTAssertEqual(personalLibraryErrorMessage(error),
                "Local operation failed (FIXTURE_SOURCE_UNAVAILABLE). Refresh the library and try again.")
        }
    }

    func testManagedLibraryTopLevelErrorWithNilResultDecodesOperationFailure() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"req-offline","status":"ERROR","error_code":"LIBRARY_OFFLINE","result":null}"#.utf8)
        XCTAssertThrowsError(try decodeManagedLibraryReply(data, requestID: "req-offline")) { error in
            guard case BridgeError.operationFailure(let code) = error else {
                return XCTFail("Expected BridgeError.operationFailure, got \(error)")
            }
            XCTAssertEqual(code, "LIBRARY_OFFLINE")
        }
    }

}

extension PersonalDiscoveryStateTests {
    func testAutomaticPreviewPresentationStatesRemainDistinct() {
        let states: [PersonalPreviewCardState] = [
            .notRequested, .loading, .available, .unavailable, .failed("MEDIA_IMAGE_FAILED"),
        ]
        XCTAssertEqual(Set(states.map(\.accessibilityDescription)).count, states.count)
    }

    func testPersonalPreviewCacheBoundsDecodedMemoryAndClearsOnGenerationChange() {
        var cache = PersonalPreviewCache()
        XCTAssertTrue(cache.sync(library: "library", generation: "g1"))
        let image = NSImage(size: NSSize(width: 1024, height: 1024))
        image.addRepresentation(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024,
                                                  bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                                  isPlanar: false, colorSpaceName: .deviceRGB,
                                                  bytesPerRow: 0, bitsPerPixel: 0)!)
        for index in 0..<12 {
            cache.store(image, for: "hit-\(index)", library: "library", generation: "g1")
        }
        // Each retained bitmap is 4 MiB; the 10 MiB cache budget therefore
        // retains exactly two images after FIFO eviction of the first ten.
        XCTAssertEqual(PersonalPreviewCache.decodedCost(image), 4 * 1_024 * 1_024)
        XCTAssertEqual(cache.decodedBytes, 8 * 1_024 * 1_024)
        XCTAssertEqual(Set(cache.images.keys), Set(["hit-10", "hit-11"]))
        XCTAssertTrue(cache.sync(library: "library", generation: "g2"))
        XCTAssertTrue(cache.images.isEmpty)
        XCTAssertEqual(cache.decodedBytes, 0)
    }

    func testPersonalPreviewCacheStoreReturnsEvictedIDsAndResetsPreviewStates() {
        var cache = PersonalPreviewCache()
        var states: [String: PersonalPreviewCardState] = [:]
        XCTAssertTrue(cache.sync(library: "library", generation: "g1"))

        let image = NSImage(size: NSSize(width: 1024, height: 1024))
        image.addRepresentation(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024,
                                                  bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                                  isPlanar: false, colorSpaceName: .deviceRGB,
                                                  bytesPerRow: 0, bitsPerPixel: 0)!)

        let first = cache.store(image, for: "hit-0", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(first, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: []))
        XCTAssertEqual(states["hit-0"], .available)

        let second = cache.store(image, for: "hit-1", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(second, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: []))
        XCTAssertEqual(states["hit-1"], .available)

        // Third 4 MiB image exceeds 10 MiB budget and FIFO-evicts hit-0, resetting its state to .notRequested.
        let third = cache.store(image, for: "hit-2", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(third, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: ["hit-0"]))
        XCTAssertNil(cache.images["hit-0"])
        XCTAssertEqual(states["hit-0"], .notRequested)
        XCTAssertEqual(states["hit-1"], .available)
        XCTAssertEqual(states["hit-2"], .available)

        // Re-storing an evicted key succeeds and evicts the next oldest key (hit-1).
        let refetch = cache.store(image, for: "hit-0", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(refetch, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: ["hit-1"]))
        XCTAssertNotNil(cache.images["hit-0"])
        XCTAssertNil(cache.images["hit-1"])
        XCTAssertEqual(states["hit-0"], .available)
        XCTAssertEqual(states["hit-1"], .notRequested)
        XCTAssertEqual(states["hit-2"], .available)

        // Oversized image (> 10 MiB) is rejected and must never be marked .available.
        let oversized = NSImage(size: NSSize(width: 2048, height: 2048))
        oversized.addRepresentation(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 2048, pixelsHigh: 2048,
                                                      bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                                      isPlanar: false, colorSpaceName: .deviceRGB,
                                                      bytesPerRow: 0, bitsPerPixel: 0)!)
        let oversizedResult = cache.store(oversized, for: "hit-oversized", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(oversizedResult, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertNil(cache.images["hit-oversized"])
        XCTAssertEqual(states["hit-oversized"], .unavailable)

        // Stale generation store is rejected without mutating states.
        let staleResult = cache.store(image, for: "hit-stale", library: "library", generation: "g0", updating: &states)
        XCTAssertEqual(staleResult, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertNil(cache.images["hit-stale"])
        XCTAssertNil(states["hit-stale"])
    }

    func testPreviewCardStateResolutionNeverReportsAvailableWithoutImage() {
        let allStates: [PersonalPreviewCardState] = [
            .notRequested, .loading, .available, .unavailable, .failed("MEDIA_IMAGE_FAILED"),
        ]
        for state in allStates {
            XCTAssertNotEqual(state.resolved(hasImage: false), .available)
        }
        XCTAssertEqual(PersonalPreviewCardState.available.resolved(hasImage: false), .notRequested)
        XCTAssertEqual(PersonalPreviewCardState.notRequested.resolved(hasImage: false), .notRequested)
        XCTAssertEqual(PersonalPreviewCardState.loading.resolved(hasImage: false), .loading)
        XCTAssertEqual(PersonalPreviewCardState.unavailable.resolved(hasImage: false), .unavailable)
        XCTAssertEqual(PersonalPreviewCardState.failed("ERR").resolved(hasImage: false), .failed("ERR"))
        XCTAssertEqual(PersonalPreviewCardState.available.resolved(hasImage: true), .available)
    }

    func testHoverPreviewFallbackMessageDistinguishesLoadingNotRequestedAndUnavailable() {
        let loading = PersonalSourceSamples.hoverPreviewFallbackMessage(for: .loading)
        let notRequested = PersonalSourceSamples.hoverPreviewFallbackMessage(for: .notRequested)
        let staleAvailable = PersonalSourceSamples.hoverPreviewFallbackMessage(for: .available)
        let nilState = PersonalSourceSamples.hoverPreviewFallbackMessage(for: nil)
        let unavailable = PersonalSourceSamples.hoverPreviewFallbackMessage(for: .unavailable)
        let failed = PersonalSourceSamples.hoverPreviewFallbackMessage(for: .failed("MEDIA_IMAGE_FAILED"))

        XCTAssertEqual(loading, "Loading selected sample preview…")
        XCTAssertEqual(notRequested, "Selected sample preview not requested.")
        XCTAssertEqual(staleAvailable, notRequested)
        XCTAssertEqual(nilState, notRequested)
        XCTAssertEqual(unavailable, "Selected sample preview unavailable.")
        XCTAssertEqual(failed, "Selected sample preview failed (MEDIA_IMAGE_FAILED).")
        XCTAssertNotEqual(loading, unavailable)
        XCTAssertNotEqual(notRequested, unavailable)
        XCTAssertNotEqual(failed, unavailable)
    }

    func testStatusObservationRejectsSupersededJobAndRequest() {
        var observation = PersonalStatusObservation()
        let token = observation.beginRequest()
        XCTAssertTrue(observation.matches(token, library: "a", job: "j", currentLibrary: "a", currentJob: "j"))
        XCTAssertFalse(observation.matches(token, library: "a", job: "j", currentLibrary: "a", currentJob: "other"))
        _ = observation.beginRequest()
        XCTAssertFalse(observation.matches(token, library: "a", job: "j", currentLibrary: "a", currentJob: "j"))
    }

    func testPreviewCacheClearsOnLibraryOrGenerationChange() {
        var cache = PersonalPreviewCache()
        let image = NSImage(size: NSSize(width: 2, height: 2))
        XCTAssertTrue(cache.sync(library: "lib-a", generation: "g1"))
        cache.store(image, for: "hit-1", library: "lib-a", generation: "g1")
        XCTAssertNotNil(cache.images["hit-1"])

        // Mismatched generation store is ignored
        cache.store(image, for: "hit-stale", library: "lib-a", generation: "g0")
        XCTAssertNil(cache.images["hit-stale"])

        // Generation change clears cached previews
        XCTAssertTrue(cache.sync(library: "lib-a", generation: "g2"))
        XCTAssertTrue(cache.images.isEmpty)

        cache.store(image, for: "hit-2", library: "lib-a", generation: "g2")
        XCTAssertNotNil(cache.images["hit-2"])

        // Library change clears cached previews
        XCTAssertTrue(cache.sync(library: "lib-b", generation: "g2"))
        XCTAssertTrue(cache.images.isEmpty)
    }

    @MainActor
    func testFetchPersonalPreviewImageReturnsUnavailableWhenCancelledOrMissingScope() async throws {
        let model = DiscoveryModel()
        let sampleHit = try hit()
        let emptyLib = await model.fetchPersonalPreviewImage(libraryID: "", generationID: "g1", hit: sampleHit)
        guard case .unavailable = emptyLib else { return XCTFail("Missing library scope must be unavailable.") }
        let emptyGen = await model.fetchPersonalPreviewImage(libraryID: "lib-1", generationID: "", hit: sampleHit)
        guard case .unavailable = emptyGen else { return XCTFail("Missing generation scope must be unavailable.") }

        let cancelledTask = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            return await model.fetchPersonalPreviewImage(libraryID: "lib-1", generationID: "g1", hit: sampleHit)
        }
        let cancelledResult = await cancelledTask.value
        guard case .unavailable = cancelledResult else { return XCTFail("Cancelled preview request must be unavailable.") }
    }

    private func makeHit(occurrenceID: String, windowFingerprint: String) throws -> ManagedLibraryReply.Hit {
        try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"\(occurrenceID)","window_fingerprint":"\(windowFingerprint)","score":0.8,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}
        """.utf8))
    }

    private func makeBitmapImage(pixelsWide: Int, pixelsHigh: Int) -> NSImage {
        let image = NSImage(size: NSSize(width: pixelsWide, height: pixelsHigh))
        image.addRepresentation(NSBitmapImageRep(
            bitmapDataPlanes: nil,
            pixelsWide: pixelsWide,
            pixelsHigh: pixelsHigh,
            bitsPerSample: 8,
            samplesPerPixel: 4,
            hasAlpha: true,
            isPlanar: false,
            colorSpaceName: .deviceRGB,
            bytesPerRow: 0,
            bitsPerPixel: 0
        )!)
        return image
    }

    func testVisibleSelectedPreviewEvictionAndExplicitRecoveryWithoutDisappearance() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let hit0 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-0")
        let hit1 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-1")
        let hit2 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-2")
        let image = makeBitmapImage(pixelsWide: 1024, pixelsHigh: 1024) // 4 MiB

        // Load visible selected hit0 and visible unselected hit1.
        lifecycle.enqueueIfNeeded(hit0, library: "lib", generation: "g1")
        lifecycle.enqueueIfNeeded(hit1, library: "lib", generation: "g1")
        let batch1 = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(batch1.map(\.id), [hit0.id, hit1.id])
        for request in batch1 {
            lifecycle.complete(request, result: .available(image), cancelled: false,
                               currentLibrary: "lib", currentGeneration: "g1")
        }
        XCTAssertEqual(lifecycle.states[hit0.id], .available)
        XCTAssertNotNil(lifecycle.cache.images[hit0.id])

        // Loading hit2 exceeds 10 MiB and evicts visible selected hit0 without disappearance.
        lifecycle.enqueueIfNeeded(hit2, library: "lib", generation: "g1")
        let batch2 = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(batch2.map(\.id), [hit2.id])
        lifecycle.complete(batch2[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g1")

        XCTAssertTrue(lifecycle.visibleIDs.contains(hit0.id))
        XCTAssertNil(lifecycle.cache.images[hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .notRequested)
        XCTAssertTrue(lifecycle.pendingIDs.isEmpty, "Evicted visible cards must not auto-requeue.")
        XCTAssertEqual(lifecycle.inFlightCount, 0)
        XCTAssertEqual(
            (lifecycle.states[hit0.id] ?? .notRequested).retryActionState(selected: true, hasImage: false),
            .enabled
        )

        // Explicit Retry Preview recovers selected hit0 without disappearance/reappearance.
        lifecycle.retrySelectedPreview(hit0, selectedHitID: hit0.id, library: "lib", generation: "g1")
        XCTAssertEqual(lifecycle.states[hit0.id], .loading)
        let retryBatch = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(retryBatch.map(\.id), [hit0.id])
        lifecycle.complete(retryBatch[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g1")

        XCTAssertNotNil(lifecycle.cache.images[hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .available)
        XCTAssertNil(lifecycle.cache.images[hit1.id])
        XCTAssertEqual(lifecycle.states[hit1.id], .notRequested)
        XCTAssertTrue(lifecycle.pendingIDs.isEmpty, "Newly evicted unselected hit1 must not auto-requeue.")
        XCTAssertEqual(
            (lifecycle.states[hit1.id] ?? .notRequested).retryActionState(selected: false, hasImage: false),
            .hidden
        )
    }

    func testRetrySelectedPreviewDeduplicatesPendingInFlightAndCachedRequests() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let hits = try (0..<4).map { try makeHit(occurrenceID: "occ", windowFingerprint: "win-\($0)") }
        let image = makeBitmapImage(pixelsWide: 512, pixelsHigh: 512) // 1 MiB

        // Fill all 3 concurrency slots with hits 0..2.
        for index in 0..<3 {
            lifecycle.enqueueIfNeeded(hits[index], library: "lib", generation: "g1")
        }
        let active = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(active.count, PersonalPreviewCache.maximumConcurrentRequests)

        // Unselected hit retry is ignored.
        lifecycle.retrySelectedPreview(hits[3], selectedHitID: hits[0].id, library: "lib", generation: "g1")
        XCTAssertTrue(lifecycle.pendingIDs.isEmpty)

        // Repeated retries for selected hit while pending are deduplicated.
        lifecycle.retrySelectedPreview(hits[3], selectedHitID: hits[3].id, library: "lib", generation: "g1")
        lifecycle.retrySelectedPreview(hits[3], selectedHitID: hits[3].id, library: "lib", generation: "g1")
        XCTAssertEqual(lifecycle.pendingIDs, [hits[3].id])
        XCTAssertEqual(lifecycle.states[hits[3].id], .loading)
        XCTAssertTrue(lifecycle.dequeueRequests(library: "lib", generation: "g1").isEmpty)

        // Free one slot so hits[3] moves in-flight; repeated retries while in-flight are deduplicated.
        lifecycle.complete(active[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g1")
        let started = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(started.map(\.id), [hits[3].id])
        let token = started[0].token
        lifecycle.retrySelectedPreview(hits[3], selectedHitID: hits[3].id, library: "lib", generation: "g1")
        XCTAssertTrue(lifecycle.pendingIDs.isEmpty)
        XCTAssertEqual(lifecycle.inFlightTokens[hits[3].id], token)

        // Once cached, retry does not enqueue again.
        lifecycle.complete(started[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g1")
        XCTAssertEqual(lifecycle.states[hits[3].id], .available)
        lifecycle.retrySelectedPreview(hits[3], selectedHitID: hits[3].id, library: "lib", generation: "g1")
        XCTAssertTrue(lifecycle.pendingIDs.isEmpty)
        XCTAssertTrue(lifecycle.dequeueRequests(library: "lib", generation: "g1").isEmpty)
    }

    func testPreviewLifecyclePreservesConcurrencyAndDecodedMemoryBounds() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let hits = try (0..<6).map { try makeHit(occurrenceID: "occ", windowFingerprint: "win-\($0)") }
        let image = makeBitmapImage(pixelsWide: 1024, pixelsHigh: 1024) // 4 MiB

        for item in hits {
            lifecycle.enqueueIfNeeded(item, library: "lib", generation: "g1")
        }
        var inFlight = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(inFlight.count, PersonalPreviewCache.maximumConcurrentRequests)
        XCTAssertEqual(lifecycle.inFlightCount, PersonalPreviewCache.maximumConcurrentRequests)
        XCTAssertEqual(lifecycle.pendingIDs.count, 3)

        while !inFlight.isEmpty {
            let next = inFlight.removeFirst()
            lifecycle.complete(next, result: .available(image), cancelled: false,
                               currentLibrary: "lib", currentGeneration: "g1")
            XCTAssertLessThanOrEqual(lifecycle.cache.decodedBytes, PersonalPreviewCache.maximumDecodedBytes)
            let launched = lifecycle.dequeueRequests(library: "lib", generation: "g1")
            inFlight.append(contentsOf: launched)
            XCTAssertLessThanOrEqual(lifecycle.inFlightCount, PersonalPreviewCache.maximumConcurrentRequests)
        }
        XCTAssertEqual(lifecycle.inFlightCount, 0)
        XCTAssertEqual(lifecycle.cache.decodedBytes, 8 * 1_024 * 1_024)
        XCTAssertEqual(Set(lifecycle.cache.images.keys), Set([hits[4].id, hits[5].id]))
    }

    func testRepeatedEvictionUnderPressureDoesNotLoopAndAllowsExplicitRecovery() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let selected = try makeHit(occurrenceID: "occ", windowFingerprint: "selected")
        let others = try (0..<4).map { try makeHit(occurrenceID: "occ", windowFingerprint: "other-\($0)") }
        let image = makeBitmapImage(pixelsWide: 1024, pixelsHigh: 1024) // 4 MiB

        lifecycle.enqueueIfNeeded(selected, library: "lib", generation: "g1")
        let initial = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        lifecycle.complete(initial[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g1")

        for round in 0..<2 {
            // Two 4 MiB images under a 10 MiB budget evict the selected preview.
            for offset in 0..<2 {
                let candidate = others[round * 2 + offset]
                lifecycle.enqueueIfNeeded(candidate, library: "lib", generation: "g1")
                let started = lifecycle.dequeueRequests(library: "lib", generation: "g1")
                XCTAssertEqual(started.count, 1)
                lifecycle.complete(started[0], result: .available(image), cancelled: false,
                                   currentLibrary: "lib", currentGeneration: "g1")
            }
            XCTAssertNil(lifecycle.cache.images[selected.id])
            XCTAssertEqual(lifecycle.states[selected.id], .notRequested)
            XCTAssertTrue(lifecycle.pendingIDs.isEmpty, "Eviction must never trigger an automatic retry loop.")
            XCTAssertEqual(lifecycle.inFlightCount, 0)
            XCTAssertLessThanOrEqual(lifecycle.cache.decodedBytes, PersonalPreviewCache.maximumDecodedBytes)

            // Explicit retry recovers selected preview cleanly each round.
            lifecycle.retrySelectedPreview(selected, selectedHitID: selected.id, library: "lib", generation: "g1")
            let recovered = lifecycle.dequeueRequests(library: "lib", generation: "g1")
            XCTAssertEqual(recovered.map(\.id), [selected.id])
            lifecycle.complete(recovered[0], result: .available(image), cancelled: false,
                               currentLibrary: "lib", currentGeneration: "g1")
            XCTAssertNotNil(lifecycle.cache.images[selected.id])
            XCTAssertEqual(lifecycle.states[selected.id], .available)
            XCTAssertLessThanOrEqual(lifecycle.cache.decodedBytes, PersonalPreviewCache.maximumDecodedBytes)
        }
    }

    func testOversizedReplacementPreservesValidCachedImageAndAvailableState() {
        var cache = PersonalPreviewCache()
        var states: [String: PersonalPreviewCardState] = [:]
        XCTAssertTrue(cache.sync(library: "library", generation: "g1"))

        let valid = makeBitmapImage(pixelsWide: 1024, pixelsHigh: 1024) // 4 MiB
        let oversized = makeBitmapImage(pixelsWide: 2048, pixelsHigh: 2048) // 16 MiB (> 10 MiB)

        let stored = cache.store(valid, for: "hit-0", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(stored, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: []))
        XCTAssertEqual(states["hit-0"], .available)
        XCTAssertTrue(cache.images["hit-0"] === valid)

        // Oversized replacement for an already cached hit must preserve the valid image and .available state.
        let rejected = cache.store(oversized, for: "hit-0", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(rejected, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertTrue(cache.images["hit-0"] === valid)
        XCTAssertEqual(cache.decodedBytes, 4 * 1_024 * 1_024)
        XCTAssertEqual(states["hit-0"], .available)

        // Oversized store for an uncached hit still marks .unavailable.
        let uncachedOversized = cache.store(oversized, for: "hit-new", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(uncachedOversized, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertNil(cache.images["hit-new"])
        XCTAssertEqual(states["hit-new"], .unavailable)

        // Stale library/generation write leaves current cached image and state untouched.
        let staleGeneration = cache.store(oversized, for: "hit-0", library: "library", generation: "g0", updating: &states)
        XCTAssertEqual(staleGeneration, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertTrue(cache.images["hit-0"] === valid)
        XCTAssertEqual(states["hit-0"], .available)

        let staleLibrary = cache.store(valid, for: "hit-new", library: "other-library", generation: "g1", updating: &states)
        XCTAssertEqual(staleLibrary, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertNil(cache.images["hit-new"])
        XCTAssertEqual(states["hit-new"], .unavailable)
    }

    func testStaleGenerationCompletionDoesNotMutateCurrentCacheOrState() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let hit0 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-0")
        let image = makeBitmapImage(pixelsWide: 512, pixelsHigh: 512)

        lifecycle.enqueueIfNeeded(hit0, library: "lib", generation: "g1")
        let g1Requests = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(g1Requests.count, 1)
        XCTAssertEqual(lifecycle.inFlightCount, 1)

        // Generation advances to g2 and starts a fresh request for hit0.
        XCTAssertTrue(lifecycle.enqueueIfNeeded(hit0, library: "lib", generation: "g2"))
        let g2Requests = lifecycle.dequeueRequests(library: "lib", generation: "g2")
        XCTAssertEqual(g2Requests.count, 1)
        XCTAssertEqual(lifecycle.inFlightCount, 2)
        XCTAssertEqual(lifecycle.states[hit0.id], .loading)

        // Late g1 completion must not store into g2 or overwrite g2's loading state, and must release its slot.
        lifecycle.complete(g1Requests[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g2")
        XCTAssertEqual(lifecycle.inFlightCount, 1)
        XCTAssertNil(lifecycle.cache.images[hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .loading)

        // Current g2 completion succeeds cleanly.
        lifecycle.complete(g2Requests[0], result: .available(image), cancelled: false,
                           currentLibrary: "lib", currentGeneration: "g2")
        XCTAssertEqual(lifecycle.inFlightCount, 0)
        XCTAssertNotNil(lifecycle.cache.images[hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .available)
    }

    func testSelectionChangeAndDisappearanceCancelRequestsAndFreeSlots() throws {
        var lifecycle = PersonalPreviewLifecycle()
        let hit0 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-0")
        let hit1 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-1")
        let hit2 = try makeHit(occurrenceID: "occ", windowFingerprint: "win-2")
        let image = makeBitmapImage(pixelsWide: 512, pixelsHigh: 512)

        // Start an appearance-driven load for unselected hit1 and an explicit retry for selected hit0.
        lifecycle.enqueueIfNeeded(hit1, library: "lib", generation: "g1")
        lifecycle.retrySelectedPreview(hit0, selectedHitID: hit0.id, library: "lib", generation: "g1")
        let started = lifecycle.dequeueRequests(library: "lib", generation: "g1")
        XCTAssertEqual(started.map(\.id), [hit1.id, hit0.id])
        XCTAssertEqual(lifecycle.inFlightCount, 2)

        // Changing selection from hit0 to hit2 cancels hit0's explicit retry without cancelling hit1's appearance load.
        let cancelledIDs = lifecycle.selectionDidChange(to: hit2.id)
        XCTAssertEqual(cancelledIDs, [hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .notRequested)
        XCTAssertEqual(lifecycle.states[hit1.id], .loading)

        // Cancelled completion for hit0 releases its slot without storing the image.
        lifecycle.complete(started[1], result: .available(image), cancelled: true,
                           currentLibrary: "lib", currentGeneration: "g1")
        XCTAssertEqual(lifecycle.inFlightCount, 1)
        XCTAssertNil(lifecycle.cache.images[hit0.id])
        XCTAssertEqual(lifecycle.states[hit0.id], .notRequested)

        // Disappearance cancels hit1 and releases its slot on completion.
        XCTAssertTrue(lifecycle.markDisappeared(hit1.id))
        XCTAssertEqual(lifecycle.states[hit1.id], .notRequested)
        lifecycle.complete(started[0], result: .available(image), cancelled: true,
                           currentLibrary: "lib", currentGeneration: "g1")
        XCTAssertEqual(lifecycle.inFlightCount, 0)
        XCTAssertNil(lifecycle.cache.images[hit1.id])
    }

    func testRetryActionStateAndAccessibilityDistinguishSelectedEvictedLoadingAndUnselected() {
        let missingStates: [PersonalPreviewCardState] = [
            .notRequested, .available, .unavailable, .failed("MEDIA_IMAGE_FAILED"),
        ]
        for state in missingStates {
            // Unselected cards never show Retry Preview.
            XCTAssertEqual(state.retryActionState(selected: false, hasImage: false), .hidden)
            // Selected cards with missing image show enabled Retry Preview.
            let selectedRetry = state.retryActionState(selected: true, hasImage: false)
            XCTAssertEqual(selectedRetry, .enabled)
            XCTAssertTrue(selectedRetry.isVisible)
            XCTAssertTrue(selectedRetry.isEnabled)
            XCTAssertEqual(selectedRetry.accessibilityLabel, "Retry Preview")
            XCTAssertFalse(selectedRetry.accessibilityHint.isEmpty)
        }

        // Loading selected card shows disabled loading state.
        let loadingRetry = PersonalPreviewCardState.loading.retryActionState(selected: true, hasImage: false)
        XCTAssertEqual(loadingRetry, .loading)
        XCTAssertTrue(loadingRetry.isVisible)
        XCTAssertFalse(loadingRetry.isEnabled)
        XCTAssertEqual(loadingRetry.accessibilityLabel, "Loading preview")
        XCTAssertNotEqual(loadingRetry.accessibilityHint, PersonalPreviewRetryState.enabled.accessibilityHint)

        // Cached image hides Retry Preview even when selected.
        XCTAssertEqual(PersonalPreviewCardState.available.retryActionState(selected: true, hasImage: true), .hidden)
        XCTAssertEqual(PersonalPreviewCardState.notRequested.retryActionState(selected: true, hasImage: true), .hidden)
    }

    func testSelectionChangesAndStaleAsyncResultsPreservePerHitReceipts() throws {
        let hitA = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-a","window_fingerprint":"fp-a","score":0.9,"start_pts":0,"end_pts_exclusive":9000,"timebase_num":1,"timebase_den":9000,"search_receipt":"sr-aaaa"}
        """.utf8))
        let hitB = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-b","window_fingerprint":"fp-b","score":0.8,"start_pts":9000,"end_pts_exclusive":18000,"timebase_num":1,"timebase_den":9000,"search_receipt":"sr-bbbb"}
        """.utf8))
        let staleHitA = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-a","window_fingerprint":"fp-a","score":0.9,"start_pts":0,"end_pts_exclusive":9000,"timebase_num":1,"timebase_den":9000,"search_receipt":"sr-stale"}
        """.utf8))

        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-1")
        state.setQuery("first")
        let staleToken = state.beginSearch()
        state.setQuery("second")
        let currentToken = state.beginSearch()

        XCTAssertTrue(state.accept(currentToken, generation: "gen-1", hits: [hitA, hitB]))
        XCTAssertEqual(state.selectedHitValue?.search_receipt, "sr-aaaa")

        state.selectHit(hitB.id)
        XCTAssertEqual(state.selectedHitValue?.search_receipt, "sr-bbbb")

        XCTAssertFalse(state.accept(staleToken, generation: "gen-1", hits: [staleHitA]))
        XCTAssertEqual(state.selectedHitValue?.id, hitB.id)
        XCTAssertEqual(state.selectedHitValue?.search_receipt, "sr-bbbb")
    }

    func testMakePersonalPlaybackFailureCoversAllBackendLibraryPlaybackCodes() {
        let expected: [(code: String, retryable: Bool)] = [
            ("LIBRARY_OFFLINE", true),
            ("STALE_PLAYBACK_GENERATION", true),
            ("STALE_PLAYBACK_SOURCE", false),
            ("PLAYBACK_NOT_FOUND", true),
            ("INVALID_PLAYBACK_ARGUMENTS", true),
            ("PLAYBACK_TIMING_MISMATCH", false),
            ("INVALID_STAGING_FILE", true),
        ]
        var summaries: Set<String> = []
        for entry in expected {
            let failure = makePersonalPlaybackFailure(BridgeError.operationFailure(entry.code))
            XCTAssertEqual(failure.code, entry.code)
            XCTAssertEqual(failure.isRetryable, entry.retryable)
            XCTAssertFalse(failure.summary.isEmpty)
            XCTAssertFalse(failure.recoveryHint.isEmpty)
            XCTAssertTrue(failure.accessibilityDescription.contains(entry.code))
            XCTAssertTrue(failure.accessibilityDescription.contains(failure.recoveryHint))
            summaries.insert(failure.summary)
        }
        XCTAssertEqual(summaries.count, expected.count)

        let unsanitized = makePersonalPlaybackFailure(BridgeError.operationFailure("/Users/private/secret.mov"))
        XCTAssertEqual(unsanitized.code, "PLAYBACK_OPERATION_FAILED")
        XCTAssertFalse(unsanitized.accessibilityDescription.contains("/Users/private"))
        XCTAssertFalse(unsanitized.accessibilityDescription.contains("secret.mov"))
    }

    func testMakePersonalPlaybackFailureCoversBridgeAndVerificationErrors() {
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.processExited).code, "BRIDGE_NOT_RUNNING")
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.notRunning).code, "BRIDGE_NOT_RUNNING")
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.invalidPayload).code, "BRIDGE_INVALID_RESPONSE")
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.invalidEnvelope).code, "BRIDGE_INVALID_RESPONSE")
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.responseMismatch).code, "BRIDGE_INVALID_RESPONSE")

        let uncertain = makePersonalPlaybackFailure(BridgeError.transportUncertain("eof"))
        XCTAssertEqual(uncertain.code, "BRIDGE_STATE_UNCERTAIN")
        XCTAssertFalse(uncertain.isRetryable)
        XCTAssertEqual(makePersonalPlaybackFailure(BridgeError.transportFailure("broken_pipe")).code, "BRIDGE_TRANSPORT_FAILURE")

        XCTAssertEqual(makePersonalPlaybackFailure(PersonalPlaybackVerificationError.invalidPayload).code, "PLAYBACK_INVALID_PAYLOAD")
        let missingTrack = makePersonalPlaybackFailure(PersonalPlaybackVerificationError.missingVideoTrack)
        XCTAssertEqual(missingTrack.code, "MISSING_VIDEO_TRACK")
        XCTAssertFalse(missingTrack.isRetryable)
        let coordMismatch = makePersonalPlaybackFailure(PersonalPlaybackVerificationError.coordinateMismatch)
        XCTAssertEqual(coordMismatch.code, "PLAYBACK_COORDINATE_MISMATCH")
        XCTAssertFalse(coordMismatch.isRetryable)
    }

    func testMakePersonalPlaybackFailureCoversAllEditListRefusalAndSeekReasons() {
        let mappingExpectations: [(PlaybackMappingRefusalReason, String)] = [
            (.invalidTimestamp, "EDIT_LIST_INVALID_TIMESTAMP"),
            (.emptySegments, "EDIT_LIST_EMPTY_SEGMENTS"),
            (.invalidSegmentRange, "EDIT_LIST_INVALID_SEGMENT_RANGE"),
            (.durationMismatch, "EDIT_LIST_DURATION_MISMATCH"),
            (.timelineGapOrOverlap, "EDIT_LIST_GAP_OR_OVERLAP"),
            (.unmappedOrEmptyTarget, "EDIT_LIST_EMPTY_TARGET"),
        ]
        for (reason, expectedCode) in mappingExpectations {
            let failure = makePersonalPlaybackFailure(reason)
            XCTAssertEqual(failure.code, expectedCode)
            XCTAssertFalse(failure.isRetryable)
            XCTAssertTrue(failure.accessibilityDescription.contains(expectedCode))
        }

        let seekExpectations: [(PlaybackSeekFailureReason, String, Bool)] = [
            (.cancelled, "PLAYER_SEEK_CANCELLED", true),
            (.missingPlayerItem, "PLAYER_ITEM_MISSING", true),
            (.itemFailed, "PLAYER_ITEM_FAILED", false),
            (.seekRejected, "PLAYER_SEEK_REJECTED", true),
        ]
        for (reason, expectedCode, retryable) in seekExpectations {
            let failure = makePersonalPlaybackFailure(reason)
            XCTAssertEqual(failure.code, expectedCode)
            XCTAssertEqual(failure.isRetryable, retryable)
            XCTAssertTrue(failure.accessibilityDescription.contains(expectedCode))
        }
    }

    func testMakePersonalPlaybackFailureRedactsRawPathsInUnexpectedErrors() {
        let rawError = NSError(
            domain: "AVFoundationErrorDomain",
            code: -11800,
            userInfo: [NSLocalizedDescriptionKey: "Failed to open /Users/alice/Private/secret_clip.mov"]
        )
        let failure = makePersonalPlaybackFailure(rawError)
        XCTAssertEqual(failure.code, "PLAYBACK_MEDIA_LOAD_FAILED")
        XCTAssertFalse(failure.code.contains("/Users/alice"))
        XCTAssertFalse(failure.summary.contains("/Users/alice"))
        XCTAssertFalse(failure.recoveryHint.contains("secret_clip.mov"))
        XCTAssertFalse(failure.accessibilityDescription.contains("secret_clip.mov"))

        XCTAssertEqual(makePersonalPlaybackFailure(CancellationError()).code, "PLAYER_SEEK_CANCELLED")
    }
}
