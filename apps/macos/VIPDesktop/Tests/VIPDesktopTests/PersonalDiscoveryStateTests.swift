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
    func testManagedLibraryCatalogDecodesAuthenticatedSourceIdentityRows() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"catalog-1","status":"OK","result":{"status":"OK","library_id":"lib_123","items":[{"occurrence_id":"occ_123","source_revision_id":"rev_123","relative_path":"One.mp4","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","index_state":"INDEXED"}],"total":1,"offset":0}}"#.utf8)
        let reply = try decodeManagedLibraryReply(data, requestID: "catalog-1")
        XCTAssertEqual(reply.library_id, "lib_123")
        XCTAssertEqual(reply.offset, 0)
        XCTAssertEqual(reply.total, 1)
        XCTAssertEqual(reply.items?.first?.relative_path, "One.mp4")
        XCTAssertEqual(reply.items?.first?.source_revision_id, "rev_123")
    }

    func testAutomaticPreviewPresentationStatesRemainDistinct() {
        let states: [PersonalPreviewCardState] = [
            .notRequested, .loading, .available, .unavailable, .failed("MEDIA_IMAGE_FAILED"),
        ]
        XCTAssertEqual(Set(states.map(\.accessibilityDescription)).count, states.count)
    }

    func testPersonalPreviewCacheBoundsDecodedMemoryAndClearsOnGenerationChange() {
        var cache = PersonalPreviewCache()
        XCTAssertTrue(cache.sync(library: "library", generation: "g1"))
        let image = NSImage(size: NSSize(width: 1024, height: 512))
        image.addRepresentation(NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 512,
                                                  bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                                  isPlanar: false, colorSpaceName: .deviceRGB,
                                                  bytesPerRow: 0, bitsPerPixel: 0)!)
        for index in 0..<12 {
            cache.store(image, for: "hit-\(index)", library: "library", generation: "g1")
        }
        XCTAssertLessThanOrEqual(cache.decodedBytes, PersonalPreviewCache.maximumDecodedBytes)
        XCTAssertLessThanOrEqual(cache.images.count, 5)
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
