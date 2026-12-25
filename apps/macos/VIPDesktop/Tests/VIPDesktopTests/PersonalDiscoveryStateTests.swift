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
}
