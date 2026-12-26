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

    func testStatusPollBackoffDoublesWhenUnchangedCapsAt2500msAndResetsOnProgress() {
        var backoff = PersonalStatusPollBackoff(state: "RUNNING", completed: 2, total: 10)
        XCTAssertEqual(backoff.currentIntervalMilliseconds, 650)

        // Unchanged state and completed units back off up to 2,500ms
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "RUNNING", completed: 2, total: 10), 1_300)
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "RUNNING", completed: 2, total: 10), 2_500)
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "RUNNING", completed: 2, total: 10), 2_500)

        // Any progress change resets interval back to 650ms
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "RUNNING", completed: 3, total: 10), 650)
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "RUNNING", completed: 3, total: 10), 1_300)

        // Any state transition resets interval back to 650ms
        XCTAssertEqual(backoff.nextIntervalMilliseconds(state: "CANCELLING", completed: 3, total: 10), 650)
    }

    func testRequestPolicySkipsPostRequestRefreshForReadOnlyLibrarySearchOnly() {
        XCTAssertFalse(PersonalLibraryRequestPolicy.requiresPostRequestRefresh(for: .library_search))
        let refreshingOperations: [BridgeOperation] = [
            .library_list, .library_status, .library_create, .library_relink,
            .library_index, .library_retry, .library_cancel, .library_reconcile,
        ]
        for operation in refreshingOperations {
            XCTAssertTrue(PersonalLibraryRequestPolicy.requiresPostRequestRefresh(for: operation))
        }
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
