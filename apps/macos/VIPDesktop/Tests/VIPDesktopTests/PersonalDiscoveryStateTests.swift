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

    func testPersonalPlaybackErrorMessageFormatsBackendPlaybackRefusalCodes() {
        let codes = [
            "LIBRARY_OFFLINE",
            "STALE_PLAYBACK_GENERATION",
            "STALE_PLAYBACK_SOURCE",
            "PLAYBACK_NOT_FOUND",
            "INVALID_PLAYBACK_ARGUMENTS",
            "PLAYBACK_TIMING_MISMATCH",
        ]
        var messages: [String] = []
        for code in codes {
            let formatted = personalPlaybackErrorMessage(BridgeError.operationFailure(code))
            XCTAssertFalse(formatted.isEmpty, "Message for \(code) must not be empty.")
            XCTAssertTrue(formatted.contains(code), "Message for \(code) must preserve the exact backend code.")
            XCTAssertNotEqual(formatted, personalLibraryErrorMessage(BridgeError.operationFailure(code)),
                              "Known playback refusal \(code) must provide playback-specific guidance.")
            messages.append(formatted)
        }
        XCTAssertEqual(Set(messages).count, codes.count, "Each backend playback refusal code must produce distinct guidance.")
        XCTAssertTrue(personalPlaybackErrorMessage(BridgeError.operationFailure("LIBRARY_OFFLINE")).localizedCaseInsensitiveContains("reconnect"))
        XCTAssertTrue(personalPlaybackErrorMessage(BridgeError.operationFailure("STALE_PLAYBACK_GENERATION")).localizedCaseInsensitiveContains("refresh"))
    }

    func testPersonalPlaybackErrorCasesProduceDistinctMessagesFromInvalidPayload() {
        let invalidPayloadMessage = personalLibraryErrorMessage(BridgeError.invalidPayload)
        let messages = PersonalPlaybackError.allCases.map { personalPlaybackErrorMessage($0) }
        for message in messages {
            XCTAssertFalse(message.isEmpty)
            XCTAssertNotEqual(message, invalidPayloadMessage)
        }
        XCTAssertEqual(Set(messages).count, PersonalPlaybackError.allCases.count,
                       "Every PersonalPlaybackError case must produce a distinct message.")
    }

    func testPersonalPlaybackErrorMessageDelegatesUnknownCodesAndTransportErrors() {
        let unknownCode = BridgeError.operationFailure("CUSTOM_BACKEND_CODE")
        XCTAssertEqual(personalPlaybackErrorMessage(unknownCode), personalLibraryErrorMessage(unknownCode))

        let delegatedErrors: [BridgeError] = [
            .processExited,
            .notRunning,
            .invalidPayload,
            .transportUncertain("eof"),
            .lifecycleUnresolved,
        ]
        for error in delegatedErrors {
            XCTAssertEqual(personalPlaybackErrorMessage(error), personalLibraryErrorMessage(error))
        }
    }

    func testPersonalPlaybackErrorMessageSanitizesUnsafeCodesAndUnknownErrors() {
        let unsafeInputs = [
            "",
            "/Users/private/Movies/clip.mov",
            "lowercase_code",
            "BAD CODE WITH SPACES",
            String(repeating: "A", count: 65),
        ]
        for unsafe in unsafeInputs {
            let formatted = personalPlaybackErrorMessage(BridgeError.operationFailure(unsafe))
            XCTAssertTrue(formatted.contains("OPERATION_FAILED"),
                          "Unsafe code '\(unsafe)' must sanitize to OPERATION_FAILED.")
            if !unsafe.isEmpty {
                XCTAssertFalse(formatted.contains(unsafe),
                               "Unsafe code '\(unsafe)' must never leak into user-facing text.")
            }
        }

        let osError = NSError(
            domain: NSCocoaErrorDomain,
            code: 260,
            userInfo: [NSLocalizedDescriptionKey: "The file /Users/private/secret.mov could not be opened."]
        )
        let osMessage = personalPlaybackErrorMessage(osError)
        XCTAssertFalse(osMessage.contains("/Users/private/secret.mov"))
        XCTAssertEqual(osMessage, personalLibraryErrorMessage(osError))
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
