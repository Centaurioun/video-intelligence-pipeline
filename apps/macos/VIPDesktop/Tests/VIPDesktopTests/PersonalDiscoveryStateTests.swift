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

    private func makeHit(occurrenceID: String, fingerprint: String, startPTS: Int64) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: occurrenceID,
            window_fingerprint: fingerprint,
            score: 0.75,
            stream_index: 0,
            start_pts: startPTS,
            end_pts_exclusive: startPTS + 30,
            timebase_num: 1,
            timebase_den: 30,
            relative_path: "\(occurrenceID).mp4"
        )
    }

    func testComparisonPairAssignmentTogglingSwappingAndInvalidHitRejection() {
        var state = PersonalDiscoveryState()
        state.selectLibrary("lib")
        state.setQuery("sunset")
        let token = state.beginSearch()
        let hitA = makeHit(occurrenceID: "clip-a", fingerprint: "win-1", startPTS: 0)
        let hitB = makeHit(occurrenceID: "clip-b", fingerprint: "win-2", startPTS: 60)
        let unknownHit = makeHit(occurrenceID: "clip-unknown", fingerprint: "win-unknown", startPTS: 120)
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB]))

        state.assignComparison(unknownHit, to: .primary)
        XCTAssertNil(state.comparison.primaryHitID)

        state.assignComparison(hitA, to: .primary)
        XCTAssertEqual(state.comparison.primaryHitID, DiscoveryHitID(hitA))
        XCTAssertEqual(state.comparison.activeSlot, .primary)
        XCTAssertEqual(state.selectedHit, hitA.id)

        let playbackBeforeB = state.playbackContext
        state.assignComparison(hitB, to: .secondary)
        XCTAssertEqual(state.comparison.secondaryHitID, DiscoveryHitID(hitB))
        XCTAssertEqual(state.comparison.activeSlot, .secondary)
        XCTAssertEqual(state.selectedHit, hitB.id)
        XCTAssertTrue(state.comparison.isComplete)
        XCTAssertNotEqual(state.playbackContext, playbackBeforeB)

        let playbackBeforeToggle = state.playbackContext
        state.toggleActiveComparisonSlot()
        XCTAssertEqual(state.comparison.activeSlot, .primary)
        XCTAssertEqual(state.selectedHit, hitA.id)
        XCTAssertNotEqual(state.playbackContext, playbackBeforeToggle)

        state.swapComparisonSlots()
        XCTAssertEqual(state.comparison.primaryHitID, DiscoveryHitID(hitB))
        XCTAssertEqual(state.comparison.secondaryHitID, DiscoveryHitID(hitA))
        XCTAssertEqual(state.comparison.activeSlot, .primary)
        XCTAssertEqual(state.selectedHit, hitB.id)

        state.clearComparisonSlot(.secondary)
        XCTAssertNil(state.comparison.secondaryHitID)
        XCTAssertEqual(state.comparison.primaryHitID, DiscoveryHitID(hitB))
    }

    func testComparisonAutoAssignPopulatesPrimaryThenSecondaryThenActiveSlot() {
        var state = PersonalDiscoveryState()
        state.selectLibrary("lib")
        state.setQuery("ocean")
        let token = state.beginSearch()
        let hitA = makeHit(occurrenceID: "clip-a", fingerprint: "win-1", startPTS: 0)
        let hitB = makeHit(occurrenceID: "clip-b", fingerprint: "win-2", startPTS: 30)
        let hitC = makeHit(occurrenceID: "clip-c", fingerprint: "win-3", startPTS: 60)
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB, hitC]))

        state.assignComparisonAuto(hitA)
        XCTAssertEqual(state.comparison.primaryHitID, DiscoveryHitID(hitA))
        state.assignComparisonAuto(hitB)
        XCTAssertEqual(state.comparison.secondaryHitID, DiscoveryHitID(hitB))
        XCTAssertEqual(state.comparison.activeSlot, .secondary)
        state.assignComparisonAuto(hitC)
        XCTAssertEqual(state.comparison.primaryHitID, DiscoveryHitID(hitA))
        XCTAssertEqual(state.comparison.secondaryHitID, DiscoveryHitID(hitC))
    }

    func testComparisonClearsDeterministicallyOnLibraryQueryAndGenerationInvalidation() {
        let hitA = makeHit(occurrenceID: "clip-a", fingerprint: "win-1", startPTS: 0)
        let hitB = makeHit(occurrenceID: "clip-b", fingerprint: "win-2", startPTS: 30)

        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-1")
        state.setQuery("cars")
        var token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB]))
        state.assignComparison(hitA, to: .primary)
        state.assignComparison(hitB, to: .secondary)
        XCTAssertTrue(state.comparison.isComplete)

        // Query change clears comparison
        state.setQuery("boats")
        XCTAssertFalse(state.comparison.hasAnyHit)
        XCTAssertEqual(state.comparison.activeSlot, .primary)

        // Generation change clears comparison
        token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g1", hits: [hitA, hitB]))
        state.assignComparison(hitA, to: .primary)
        state.assignComparison(hitB, to: .secondary)
        XCTAssertTrue(state.discardObsoleteResults(library: "lib-1", generation: "g2"))
        XCTAssertFalse(state.comparison.hasAnyHit)
        XCTAssertEqual(state.comparison.activeSlot, .primary)

        // Library change clears comparison
        token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: "g2", hits: [hitA, hitB]))
        state.assignComparison(hitA, to: .primary)
        state.assignComparison(hitB, to: .secondary)
        state.selectLibrary("lib-2")
        XCTAssertFalse(state.comparison.hasAnyHit)
        XCTAssertEqual(state.comparison.activeSlot, .primary)
    }
}
