import XCTest
@testable import VIPDesktop

final class PersonalDiscoveryStateTests: XCTestCase {
    private func hit() throws -> ManagedLibraryReply.Hit {
        try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"one","window_fingerprint":"window","score":0.8,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}
        """.utf8))
    }

    @MainActor
    func testPreviewRefreshWaitsForCancelledRequestWithoutLosingTheNewRevision() throws {
        var queue = PersonalPreviewQueue()
        let first = try hit()
        let updated = ManagedLibraryReply.Hit(
            occurrence_id: first.occurrence_id, window_fingerprint: first.window_fingerprint, score: 0.9,
            stream_index: 0, start_pts: 1, end_pts_exclusive: 2, timebase_num: 1, timebase_den: 30,
            source_revision_id: "new"
        )
        let sibling = ManagedLibraryReply.Hit(
            occurrence_id: "other", window_fingerprint: "frame", score: 0.8, stream_index: 0,
            start_pts: 1, end_pts_exclusive: 2, timebase_num: 1, timebase_den: 30
        )
        let task = Task { @MainActor in }
        let running = [first.id: task]
        XCTAssertFalse(queue.enqueue(first, running: task))
        task.cancel()
        XCTAssertTrue(queue.enqueue(updated, running: task))
        XCTAssertEqual(first.id, updated.id)
        XCTAssertTrue(queue.enqueue(sibling, running: nil))
        XCTAssertEqual(queue.next(whileRunning: running)?.id, sibling.id)
        XCTAssertNil(queue.next(whileRunning: running))
        XCTAssertEqual(queue.next(whileRunning: [:])?.source_revision_id, "new")
        XCTAssertNil(queue.next(whileRunning: [:]))
        XCTAssertTrue(queue.enqueue(updated, running: task))
        queue.remove(updated.id)
        XCTAssertNil(queue.next(whileRunning: [:]))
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

    func testPersonalPreviewCacheStoreReturnsEvictedKeysAndSynchronizesPreviewStates() {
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

        // Storing a third 4 MiB image exceeds the 10 MiB budget and evicts hit-0.
        let third = cache.store(image, for: "hit-2", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(third, PersonalPreviewCache.StoreResult(stored: true, evictedIDs: ["hit-0"]))
        XCTAssertNil(cache.images["hit-0"])
        XCTAssertEqual(states["hit-0"], .notRequested)
        XCTAssertEqual(states["hit-1"], .available)
        XCTAssertEqual(states["hit-2"], .available)

        // Oversized image (> 10 MiB) is rejected without evicting retained entries or marking .available.
        let oversized = NSImage(size: NSSize(width: 2048, height: 2048))
        oversized.addRepresentation(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 2048, pixelsHigh: 2048,
                                                      bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                                      isPlanar: false, colorSpaceName: .deviceRGB,
                                                      bytesPerRow: 0, bitsPerPixel: 0)!)
        states["hit-oversized"] = .loading
        let rejected = cache.store(oversized, for: "hit-oversized", library: "library", generation: "g1", updating: &states)
        XCTAssertEqual(rejected, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertNil(cache.images["hit-oversized"])
        XCTAssertEqual(states["hit-oversized"], .unavailable)
        XCTAssertEqual(Set(cache.images.keys), Set(["hit-1", "hit-2"]))

        // Mismatched generation is rejected and never marks the entry .available.
        states["hit-stale"] = .loading
        let stale = cache.store(image, for: "hit-stale", library: "library", generation: "g0", updating: &states)
        XCTAssertEqual(stale, PersonalPreviewCache.StoreResult(stored: false, evictedIDs: []))
        XCTAssertEqual(states["hit-stale"], .notRequested)
    }

    func testPreviewPlaceholderStateNeverResolvesAvailableWithoutImage() {
        let allStates: [PersonalPreviewCardState] = [
            .notRequested, .loading, .available, .unavailable, .failed("MEDIA_IMAGE_FAILED"),
        ]
        for state in allStates {
            let resolvedWithoutImage = state.resolved(hasImage: false)
            XCTAssertNotEqual(resolvedWithoutImage, .available)
            XCTAssertNotEqual(resolvedWithoutImage.accessibilityDescription, "Preview available")
        }
        XCTAssertEqual(PersonalPreviewCardState.available.resolved(hasImage: false), .notRequested)
        XCTAssertEqual(PersonalPreviewCardState.available.resolved(hasImage: true), .available)
        XCTAssertEqual(PersonalPreviewCardState.loading.resolved(hasImage: false), .loading)
        XCTAssertEqual(PersonalPreviewCardState.unavailable.resolved(hasImage: false), .unavailable)
        XCTAssertEqual(PersonalPreviewCardState.failed("ERR").resolved(hasImage: false), .failed("ERR"))
    }

    func testHoverPreviewMissingImageMessageDistinguishesLoadingNotRequestedAndUnavailable() {
        let loading = PersonalSourceSamples.missingHoverPreviewMessage(for: .loading)
        let notRequested = PersonalSourceSamples.missingHoverPreviewMessage(for: .notRequested)
        let missingState = PersonalSourceSamples.missingHoverPreviewMessage(for: nil)
        let staleAvailable = PersonalSourceSamples.missingHoverPreviewMessage(for: .available)
        let unavailable = PersonalSourceSamples.missingHoverPreviewMessage(for: .unavailable)
        let failed = PersonalSourceSamples.missingHoverPreviewMessage(for: .failed("MEDIA_IMAGE_FAILED"))

        XCTAssertEqual(unavailable, "Selected sample preview unavailable.")
        XCTAssertNotEqual(loading, unavailable)
        XCTAssertNotEqual(notRequested, unavailable)
        XCTAssertEqual(missingState, notRequested)
        XCTAssertEqual(staleAvailable, notRequested)
        XCTAssertTrue(loading.localizedCaseInsensitiveContains("loading"))
        XCTAssertTrue(failed.contains("MEDIA_IMAGE_FAILED"))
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
}

extension PersonalDiscoveryStateTests {
    func testLeavingDiscoverInvalidatesPendingPlaybackWithoutClearingHits() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("a")
        state.setQuery("dance")
        let search = state.beginSearch()
        let row = try hit()
        XCTAssertTrue(state.accept(search, generation: "g", hits: [row]))
        let request = state.playbackContext
        state.invalidatePlayback()
        XCTAssertNotEqual(request, state.playbackContext)
        XCTAssertEqual(state.selectedHit, row.id)
        XCTAssertEqual(state.generation, "g")
        let next = state.playbackContext
        _ = state.beginSearch()
        XCTAssertNotEqual(next, state.playbackContext)
    }
}

extension PersonalDiscoveryStateTests {
    func testGenerationRefreshClearsOldResultsButKeepsSearchText() throws {
        var state = PersonalDiscoveryState()
        state.selectLibrary("library")
        state.setQuery("dance")
        let token = state.beginSearch()
        let row = try hit()
        XCTAssertTrue(state.accept(token, generation: "original", hits: [row]))
        XCTAssertFalse(state.discardObsoleteResults(library: "other", generation: "new"))
        XCTAssertFalse(state.discardObsoleteResults(library: "library", generation: "original"))
        XCTAssertEqual(state.selectedHit, row.id)
        XCTAssertTrue(state.discardObsoleteResults(library: "library", generation: "new"))
        XCTAssertNil(state.selectedHit)
        XCTAssertTrue(state.hits.isEmpty)
        XCTAssertEqual(state.query, "dance")
        XCTAssertFalse(state.accept(token, generation: "original", hits: [row]))
        let next = state.beginSearch()
        XCTAssertTrue(state.accept(next, generation: "new", hits: [row]))
        XCTAssertTrue(state.discardObsoleteResults(library: "library", generation: nil))
    }

    func testPinnedHitPreservesAcrossSelectionAndClearsOnInvalidation() throws {
        let hitA = ManagedLibraryReply.Hit(
            occurrence_id: "occ-a", window_fingerprint: "win-a", score: 0.95,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 40,
            timebase_num: 1, timebase_den: 30, relative_path: "clip-a.mp4"
        )
        let hitB = ManagedLibraryReply.Hit(
            occurrence_id: "occ-b", window_fingerprint: "win-b", score: 0.85,
            stream_index: 0, start_pts: 50, end_pts_exclusive: 80,
            timebase_num: 1, timebase_den: 30, relative_path: "clip-b.mp4"
        )

        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-1")
        state.setQuery("dance")
        let token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB]))
        XCTAssertNil(state.pinnedHitID)
        XCTAssertNil(state.pinnedHitItem)

        // Unknown hit IDs are ignored
        state.pinHit("nonexistent")
        XCTAssertNil(state.pinnedHitID)

        // Pin hitA and switch selection to hitB: pinnedHitID persists while playback invalidates
        state.pinHit(hitA.id)
        XCTAssertEqual(state.pinnedHitID, hitA.id)
        XCTAssertEqual(state.pinnedHitItem?.id, hitA.id)

        let playbackBeforeSwitch = state.playbackContext
        state.selectHit(hitB.id)
        XCTAssertEqual(state.selectedHit, hitB.id)
        XCTAssertEqual(state.pinnedHitID, hitA.id)
        XCTAssertNotEqual(state.playbackContext, playbackBeforeSwitch)

        // Explicit unpin clears only pinnedHitID
        state.clearPinnedHit()
        XCTAssertNil(state.pinnedHitID)
        XCTAssertEqual(state.selectedHit, hitB.id)

        // Generation invalidation clears pinnedHitID
        state.pinHit(hitB.id)
        XCTAssertEqual(state.pinnedHitID, hitB.id)
        XCTAssertTrue(state.discardObsoleteResults(library: "lib-1", generation: "g2"))
        XCTAssertNil(state.pinnedHitID)

        // Query change clears pinnedHitID
        let queryToken = state.beginSearch()
        XCTAssertTrue(state.accept(queryToken, generation: "g2", hits: [hitA, hitB]))
        state.pinHit(hitA.id)
        XCTAssertEqual(state.pinnedHitID, hitA.id)
        state.setQuery("music")
        XCTAssertNil(state.pinnedHitID)

        // Library change clears pinnedHitID
        let libraryToken = state.beginSearch()
        XCTAssertTrue(state.accept(libraryToken, generation: "g2", hits: [hitA, hitB]))
        state.pinHit(hitA.id)
        XCTAssertEqual(state.pinnedHitID, hitA.id)
        state.selectLibrary("lib-2")
        XCTAssertNil(state.pinnedHitID)
    }

    func testResolvedPreviewStateNeverReportsEvictedImageAsAvailable() {
        XCTAssertEqual(
            PersonalPreviewCardState.resolved(hasCachedImage: true, recordedState: .notRequested),
            .available
        )
        XCTAssertEqual(
            PersonalPreviewCardState.resolved(hasCachedImage: false, recordedState: .available),
            .unavailable
        )
        XCTAssertEqual(
            PersonalPreviewCardState.resolved(hasCachedImage: false, recordedState: .loading),
            .loading
        )
        XCTAssertEqual(
            PersonalPreviewCardState.resolved(hasCachedImage: false, recordedState: .failed("BRIDGE_ERR")),
            .failed("BRIDGE_ERR")
        )
        XCTAssertEqual(
            PersonalPreviewCardState.resolved(hasCachedImage: false, recordedState: nil),
            .notRequested
        )
    }
}

extension PersonalDiscoveryStateTests {
    func testAllVideosKeepsSameOccurrenceInTwoLibraries() throws {
        let item = try hit()
        let hits = ["b", "a"].map { id in
            AllVideosMatch(library: .init(library_id: id, name: id), generation: id, hit: item)
        }
        let ranked = AllVideosMatch.ranked(hits)
        XCTAssertEqual(ranked.map { $0.library.id }, ["a", "b"])
        XCTAssertNotEqual(ranked[0].id, ranked[1].id)
    }
}

extension PersonalDiscoveryStateTests {
    func testOverviewOffsetsCoverEntireSourceWithoutRepeats() {
        XCTAssertEqual(AllVideosMatch.offsets(0), [])
        XCTAssertEqual(AllVideosMatch.offsets(3), [0, 1, 2])
        let offsets = AllVideosMatch.offsets(9000)
        XCTAssertEqual(offsets.first, 0)
        XCTAssertEqual(offsets.last, 8999)
        XCTAssertEqual(Set(offsets).count, 12)
        XCTAssertEqual(offsets, offsets.sorted())
    }
}

extension PersonalDiscoveryStateTests {
    func testVisibilityTrackerRefCountsMultipleConsumersSharingOneHit() {
        var tracker = PersonalPreviewVisibilityTracker()
        let discoverConsumer = PersonalPreviewConsumerToken()
        let inspectorConsumer = PersonalPreviewConsumerToken()

        XCTAssertTrue(tracker.markVisible(hitID: "hit-1", consumer: discoverConsumer))
        XCTAssertTrue(tracker.markVisible(hitID: "hit-1", consumer: inspectorConsumer))
        XCTAssertTrue(tracker.isVisible("hit-1"))
        XCTAssertEqual(tracker.activeConsumerCount(for: "hit-1"), 2)

        // Hiding one consumer preserves active visibility for the remaining surface.
        XCTAssertFalse(tracker.markHidden(hitID: "hit-1", consumer: discoverConsumer))
        XCTAssertTrue(tracker.isVisible("hit-1"))
        XCTAssertEqual(tracker.activeConsumerCount(for: "hit-1"), 1)

        // Hiding the final consumer reaches zero and signals cancellation.
        XCTAssertTrue(tracker.markHidden(hitID: "hit-1", consumer: inspectorConsumer))
        XCTAssertFalse(tracker.isVisible("hit-1"))
        XCTAssertEqual(tracker.activeConsumerCount(for: "hit-1"), 0)
        XCTAssertFalse(tracker.markHidden(hitID: "hit-1", consumer: inspectorConsumer))
    }

    func testVisibilityTrackerDuplicateConsumerTokenDoesNotInflateCount() {
        var tracker = PersonalPreviewVisibilityTracker()
        let consumer = PersonalPreviewConsumerToken()

        XCTAssertTrue(tracker.markVisible(hitID: "hit-1", consumer: consumer))
        XCTAssertFalse(tracker.markVisible(hitID: "hit-1", consumer: consumer))
        XCTAssertEqual(tracker.activeConsumerCount(for: "hit-1"), 1)

        XCTAssertTrue(tracker.markHidden(hitID: "hit-1", consumer: consumer))
        XCTAssertFalse(tracker.isVisible("hit-1"))
        XCTAssertEqual(tracker.activeConsumerCount(for: "hit-1"), 0)
    }

    func testVisibilityTrackerResearchHitSwitchAndRefreshRetainOnly() throws {
        let hitA = ManagedLibraryReply.Hit(
            occurrence_id: "occ-a", window_fingerprint: "win-a", score: 0.9,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 40,
            timebase_num: 1, timebase_den: 30, relative_path: "clip-a.mp4"
        )
        let hitB = ManagedLibraryReply.Hit(
            occurrence_id: "occ-b", window_fingerprint: "win-b", score: 0.8,
            stream_index: 0, start_pts: 50, end_pts_exclusive: 80,
            timebase_num: 1, timebase_den: 30, relative_path: "clip-b.mp4"
        )
        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-1")
        state.setQuery("dance")
        let token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB]))

        var tracker = PersonalPreviewVisibilityTracker()
        let primaryConsumer = PersonalPreviewConsumerToken()
        let pinnedConsumer = PersonalPreviewConsumerToken()
        tracker.markVisible(hitID: hitA.id, consumer: primaryConsumer)
        tracker.markVisible(hitID: hitA.id, consumer: pinnedConsumer)

        // Switching primary Research hit hides hitA on primaryConsumer while pinnedConsumer keeps hitA visible.
        let playbackBefore = state.playbackContext
        state.selectHit(hitB.id)
        XCTAssertNotEqual(state.playbackContext, playbackBefore)
        XCTAssertFalse(tracker.markHidden(hitID: hitA.id, consumer: primaryConsumer))
        XCTAssertTrue(tracker.markVisible(hitID: hitB.id, consumer: primaryConsumer))
        XCTAssertTrue(tracker.isVisible(hitA.id))
        XCTAssertTrue(tracker.isVisible(hitB.id))

        // Refresh retaining only hitB drops hitA while keeping primaryConsumer on hitB.
        tracker.retainOnly(hitIDs: [hitB.id])
        XCTAssertFalse(tracker.isVisible(hitA.id))
        XCTAssertEqual(tracker.activeConsumerCount(for: hitB.id), 1)
    }

    func testCacheEvictionRecoveryAllowsBoundedReloadAndBlocksTerminalStates() {
        var tracker = PersonalPreviewVisibilityTracker()
        let pinnedConsumer = PersonalPreviewConsumerToken()
        let activeConsumer = PersonalPreviewConsumerToken()

        tracker.markVisible(hitID: "pinned", consumer: pinnedConsumer)
        tracker.markVisible(hitID: "active", consumer: activeConsumer)

        // Visible set (2) fits cache capacity (2): pinned eviction is recoverable once.
        tracker.recordCacheEvictions(["pinned"], cachedImageCount: 2)
        let evictedPinned = PersonalPreviewObservation(hitID: "pinned", hasCachedImage: false, state: .notRequested)
        XCTAssertTrue(tracker.canAutoReloadEvictedPreview(for: evictedPinned))
        XCTAssertFalse(
            tracker.canAutoReloadEvictedPreview(
                for: PersonalPreviewObservation(hitID: "pinned", hasCachedImage: false, state: .unavailable)
            )
        )
        XCTAssertFalse(
            tracker.canAutoReloadEvictedPreview(
                for: PersonalPreviewObservation(hitID: "pinned", hasCachedImage: false, state: .failed("ERR"))
            )
        )
        XCTAssertFalse(
            tracker.canAutoReloadEvictedPreview(
                for: PersonalPreviewObservation(hitID: "pinned", hasCachedImage: false, state: .loading)
            )
        )
        XCTAssertFalse(
            tracker.canAutoReloadEvictedPreview(
                for: PersonalPreviewObservation(hitID: "pinned", hasCachedImage: true, state: .notRequested)
            )
        )

        tracker.recordEvictionReloadAttempt(for: "pinned")
        XCTAssertFalse(tracker.canAutoReloadEvictedPreview(for: evictedPinned))

        // Leaving and re-entering visibility resets the per-session eviction reload budget.
        XCTAssertTrue(tracker.markHidden(hitID: "pinned", consumer: pinnedConsumer))
        XCTAssertTrue(tracker.markVisible(hitID: "pinned", consumer: pinnedConsumer))
        XCTAssertTrue(tracker.canAutoReloadEvictedPreview(for: evictedPinned))
    }

    func testCacheEvictionRecoverySuppressesThrashWhenVisibleSetExceedsCacheBudget() {
        var tracker = PersonalPreviewVisibilityTracker()
        tracker.markVisible(hitID: "hit-0", consumer: PersonalPreviewConsumerToken())
        tracker.markVisible(hitID: "hit-1", consumer: PersonalPreviewConsumerToken())
        tracker.markVisible(hitID: "hit-2", consumer: PersonalPreviewConsumerToken())

        // 3 visible hits exceed 2 cached 4 MiB images in the 10 MiB cache: suppress auto-reload.
        tracker.recordCacheEvictions(["hit-0"], cachedImageCount: 2)
        XCTAssertFalse(
            tracker.canAutoReloadEvictedPreview(
                for: PersonalPreviewObservation(hitID: "hit-0", hasCachedImage: false, state: .notRequested)
            )
        )
    }

    func testShouldTriggerEvictionRecoveryRequiresSameVisibleHitTransitionToNotRequested() {
        let cached = PersonalPreviewObservation(hitID: "hit-1", hasCachedImage: true, state: .available)
        let evicted = PersonalPreviewObservation(hitID: "hit-1", hasCachedImage: false, state: .notRequested)
        let unavailable = PersonalPreviewObservation(hitID: "hit-1", hasCachedImage: false, state: .unavailable)
        let otherHit = PersonalPreviewObservation(hitID: "hit-2", hasCachedImage: false, state: .notRequested)

        XCTAssertTrue(
            PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
                activeHitID: "hit-1", previous: cached, current: evicted
            )
        )
        XCTAssertFalse(
            PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
                activeHitID: nil, previous: cached, current: evicted
            )
        )
        XCTAssertFalse(
            PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
                activeHitID: "hit-1", previous: evicted, current: evicted
            )
        )
        XCTAssertFalse(
            PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
                activeHitID: "hit-1", previous: cached, current: unavailable
            )
        )
        XCTAssertFalse(
            PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
                activeHitID: "hit-2", previous: cached, current: otherHit
            )
        )
    }
}
