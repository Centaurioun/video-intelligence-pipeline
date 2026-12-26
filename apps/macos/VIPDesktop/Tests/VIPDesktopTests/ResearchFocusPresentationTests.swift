import XCTest
@testable import VIPDesktop

final class ResearchFocusPresentationTests: XCTestCase {
    private func hit(_ fingerprint: String, occurrenceID: String, startPTS: Int64,
                     timebaseNum: Int64 = 1, timebaseDen: Int64 = 1000, stream: Int = 0,
                     sourceRevisionID: String? = "revision") -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: occurrenceID, window_fingerprint: fingerprint, score: 1,
            stream_index: stream, start_pts: startPTS, end_pts_exclusive: startPTS + 10,
            timebase_num: timebaseNum, timebase_den: timebaseDen,
            source_revision_id: sourceRevisionID, relative_path: "clip.mp4")
    }

    private func catalogReply(
        libraryID: String? = "lib-1",
        generation: String? = "gen-1",
        offset: Int? = 0,
        total: Int? = 1,
        items: [[String: Any]]? = [[
            "occurrence_id": "occ-1500",
            "source_revision_id": "rev-1500",
            "relative_path": "clips/source_1500.mp4",
            "index_state": "INDEXED",
        ]]
    ) throws -> ManagedLibraryReply {
        var payload: [String: Any] = ["status": "OK"]
        if let libraryID { payload["library_id"] = libraryID }
        if let generation { payload["generation"] = generation }
        if let offset { payload["offset"] = offset }
        if let total { payload["total"] = total }
        if let items { payload["items"] = items }
        let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
    }

    func testDefaultAndIndependentResearchFocus() {
        let presentation = ResearchFocusPresentation()

        XCTAssertFalse(presentation.isRequested)
        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: true),
            .standard
        )

        var requested = presentation
        requested.isRequested = true
        XCTAssertEqual(
            requested.content(section: .search, layout: .research, hasSelection: true),
            .selectedDetail
        )
        XCTAssertFalse(presentation.isRequested)
    }

    func testFocusOnlyInDiscoveryResearch() {
        let presentation = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: true),
            .selectedDetail
        )
        XCTAssertEqual(
            presentation.content(section: .search, layout: .discovery, hasSelection: true),
            .standard
        )
        XCTAssertEqual(
            presentation.content(section: .library, layout: .research, hasSelection: true),
            .standard
        )
    }

    func testNoSelectionHasHonestEmptyState() {
        let presentation = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: false),
            .noSelection
        )
    }

    func testFocusRestoresStandardWithoutMutatingPreferences() {
        let workspace = WorkspacePresentation(layout: .research, display: .list, inspectorOpen: false)
        var focus = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            focus.content(section: .search, layout: workspace.layout, hasSelection: true),
            .selectedDetail
        )
        focus.isRequested = false

        XCTAssertEqual(
            focus.content(section: .search, layout: workspace.layout, hasSelection: true),
            .standard
        )
        XCTAssertEqual(workspace, WorkspacePresentation(layout: .research, display: .list, inspectorOpen: false))
    }

    func testFocusedSampleNavigationIsBoundedAndRejectsInvalidScope() {
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: -1, count: 3), 0)
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 1, delta: 1, count: 3), 2)
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 2, delta: 1, count: 3), 2)
        XCTAssertNil(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: 0, count: 3))
        XCTAssertNil(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: 1, count: 0))
    }

    func testFocusSamplesStayInSelectedOccurrenceAndUseChronologicalPTSOrder() {
        let hits = [
            hit("late", occurrenceID: "source-a", startPTS: 90, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("foreign", occurrenceID: "source-b", startPTS: 10, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("early", occurrenceID: "source-a", startPTS: 10, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("middle", occurrenceID: "source-a", startPTS: 40, timebaseNum: 1, timebaseDen: 1000, stream: 0),
        ]

        XCTAssertEqual(ResearchResultProjection.orderedCandidateLocalSamples(hits, selectedOccurrenceID: "source-a", selectedStreamIndex: 0)
            .map(\.window_fingerprint), ["early", "middle", "late"])
    }

    func testFocusOrderingUsesExactRationalTimeAndExcludesDifferentStreams() {
        let hits = [
            hit("two-seconds", occurrenceID: "source-a", startPTS: 2, timebaseNum: 1, timebaseDen: 1, stream: 0),
            hit("one-second", occurrenceID: "source-a", startPTS: 100, timebaseNum: 1, timebaseDen: 100, stream: 0),
            hit("other-stream", occurrenceID: "source-a", startPTS: 0, timebaseNum: 1, timebaseDen: 1000, stream: 1),
        ]

        XCTAssertEqual(ResearchResultProjection.orderedCandidateLocalSamples(hits, selectedOccurrenceID: "source-a", selectedStreamIndex: 0)
            .map(\.window_fingerprint), ["one-second", "two-seconds"])
    }

    func testFocusOrderingFailsClosedForInvalidOrUnrepresentableTiming() {
        let valid = hit("valid", occurrenceID: "source-a", startPTS: 20, timebaseNum: 1, timebaseDen: 10)
        let invalidDenominator = hit("invalid-denominator", occurrenceID: "source-a", startPTS: 1,
            timebaseNum: 1, timebaseDen: 0)
        let overflow = hit("overflow", occurrenceID: "source-a", startPTS: Int64.max - 10,
            timebaseNum: 2, timebaseDen: 1)

        XCTAssertTrue(ResearchResultProjection.orderedCandidateLocalSamples(
            [valid, invalidDenominator], selectedOccurrenceID: "source-a", selectedStreamIndex: 0).isEmpty)
        XCTAssertTrue(ResearchResultProjection.orderedCandidateLocalSamples(
            [valid, overflow], selectedOccurrenceID: "source-a", selectedStreamIndex: 0).isEmpty)
    }

    func testCrossPageSelectionRequestsMoreSourceSamplesUntilSelectedWindowIsLoaded() {
        XCTAssertTrue(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: "window-34", loadedWindowFingerprints: Set((1...32).map { "window-\($0)" }),
            loadedCount: 32, totalCount: 34))
        XCTAssertFalse(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: "window-34", loadedWindowFingerprints: ["window-34"],
            loadedCount: 34, totalCount: 34))
        XCTAssertFalse(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: nil, loadedWindowFingerprints: [], loadedCount: 0, totalCount: 34))
    }

    func testTargetedSourceContextLookupCachesPerGenerationAndReusesWithoutRefetch() throws {
        var state = ResearchSourceContextState()
        let hitA = hit("w-1", occurrenceID: "occ-1500", startPTS: 10, sourceRevisionID: "rev-1500")
        let hitASameSource = hit("w-2", occurrenceID: "occ-1500", startPTS: 40, sourceRevisionID: "rev-1500")

        let context = try XCTUnwrap(state.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: hitA))
        XCTAssertEqual(state.status, .loading)
        XCTAssertEqual(context.occurrenceID, "occ-1500")
        XCTAssertEqual(context.sourceRevisionID, "rev-1500")

        state.applyReply(try catalogReply(), for: hitA, context: context, taskCancelled: false)
        XCTAssertEqual(state.status, .loaded)
        XCTAssertEqual(state.cachedSource(for: hitA)?.relative_path, "clips/source_1500.mp4")

        // Another hit from the same source reuses the generation-scoped cache with zero bridge calls
        XCTAssertNil(state.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: hitASameSource))
        XCTAssertEqual(state.status, .loaded)
        XCTAssertEqual(state.cachedSource(for: hitASameSource)?.occurrence_id, "occ-1500")

        // Changing generation clears the cache and starts a fresh lookup
        let nextGenContext = state.beginLookup(libraryID: "lib-1", generation: "gen-2", hit: hitA)
        XCTAssertNotNil(nextGenContext)
        XCTAssertNil(state.cachedSource(for: hitA))
        XCTAssertEqual(state.status, .loading)
    }

    func testTargetedSourceContextIgnoresStaleAndCancelledReplies() throws {
        var state = ResearchSourceContextState()
        let hitA = hit("w-a", occurrenceID: "occ-1500", startPTS: 10, sourceRevisionID: "rev-1500")
        let hitB = hit("w-b", occurrenceID: "occ-1600", startPTS: 20, sourceRevisionID: "rev-1600")

        let contextA = try XCTUnwrap(state.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: hitA))
        let contextB = try XCTUnwrap(state.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: hitB))

        // Stale reply or failure for contextA must not overwrite contextB
        state.applyReply(try catalogReply(), for: hitA, context: contextA, taskCancelled: false)
        XCTAssertNil(state.cachedSource(for: hitA))
        XCTAssertEqual(state.status, .loading)
        state.applyFailure(context: contextA, taskCancelled: false)
        XCTAssertEqual(state.status, .loading)

        // Cancelled reply for contextB must not mutate state
        let replyB = try catalogReply(items: [[
            "occurrence_id": "occ-1600",
            "source_revision_id": "rev-1600",
            "relative_path": "clips/source_1600.mp4",
            "index_state": "INDEXED",
        ]])
        state.applyReply(replyB, for: hitB, context: contextB, taskCancelled: true)
        XCTAssertNil(state.cachedSource(for: hitB))
        XCTAssertEqual(state.status, .loading)
    }

    func testTargetedSourceContextRejectsMalformedGenerationMismatchAndMissingReplies() throws {
        let targetHit = hit("w-1", occurrenceID: "occ-1500", startPTS: 10, sourceRevisionID: "rev-1500")

        // Malformed offset != 0 transitions to unavailable with retry instead of stalling on loading
        var offsetState = ResearchSourceContextState()
        let offsetContext = try XCTUnwrap(offsetState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        offsetState.applyReply(try catalogReply(offset: 1), for: targetHit, context: offsetContext, taskCancelled: false)
        XCTAssertNil(offsetState.cachedSource(for: targetHit))
        XCTAssertEqual(offsetState.displayedStatus(for: targetHit), .unavailable)
        XCTAssertTrue(offsetState.displayedStatus(for: targetHit).allowsRetry)
        XCTAssertNotEqual(offsetState.displayedStatus(for: targetHit).message, "Source context loaded.")

        // Missing items array (nil) transitions to unavailable with retry
        var nilItemsState = ResearchSourceContextState()
        let nilItemsContext = try XCTUnwrap(nilItemsState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        nilItemsState.applyReply(try catalogReply(items: nil), for: targetHit, context: nilItemsContext, taskCancelled: false)
        XCTAssertEqual(nilItemsState.displayedStatus(for: targetHit), .unavailable)
        XCTAssertTrue(nilItemsState.displayedStatus(for: targetHit).allowsRetry)

        // Wrong library_id transitions to unavailable with retry
        var wrongLibraryState = ResearchSourceContextState()
        let wrongLibraryContext = try XCTUnwrap(wrongLibraryState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        wrongLibraryState.applyReply(try catalogReply(libraryID: "lib-other"), for: targetHit, context: wrongLibraryContext, taskCancelled: false)
        XCTAssertEqual(wrongLibraryState.displayedStatus(for: targetHit), .unavailable)
        XCTAssertTrue(wrongLibraryState.displayedStatus(for: targetHit).allowsRetry)

        // Generation mismatch clears cache and transitions to generationMismatch with retry
        var genState = ResearchSourceContextState()
        let genContext = try XCTUnwrap(genState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        genState.applyReply(try catalogReply(generation: "gen-2"), for: targetHit, context: genContext, taskCancelled: false)
        XCTAssertEqual(genState.displayedStatus(for: targetHit), .generationMismatch)
        XCTAssertTrue(genState.displayedStatus(for: targetHit).allowsRetry)

        // Empty items transitions to notFound with retry
        var emptyState = ResearchSourceContextState()
        let emptyContext = try XCTUnwrap(emptyState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        emptyState.applyReply(try catalogReply(total: 0, items: []), for: targetHit, context: emptyContext, taskCancelled: false)
        XCTAssertEqual(emptyState.displayedStatus(for: targetHit), .notFound)
        XCTAssertTrue(emptyState.displayedStatus(for: targetHit).allowsRetry)

        // Revision mismatch refuses to bind stale source and transitions to notFound with retry
        var staleRevisionState = ResearchSourceContextState()
        let staleRevisionContext = try XCTUnwrap(staleRevisionState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        staleRevisionState.applyReply(try catalogReply(items: [[
            "occurrence_id": "occ-1500",
            "source_revision_id": "rev-old",
            "relative_path": "clips/source_1500.mp4",
            "index_state": "INDEXED",
        ]]), for: targetHit, context: staleRevisionContext, taskCancelled: false)
        XCTAssertNil(staleRevisionState.cachedSource(for: targetHit))
        XCTAssertEqual(staleRevisionState.displayedStatus(for: targetHit), .notFound)
        XCTAssertTrue(staleRevisionState.displayedStatus(for: targetHit).allowsRetry)

        // Wrong occurrence_id transitions to unavailable with retry
        var wrongOccState = ResearchSourceContextState()
        let wrongOccContext = try XCTUnwrap(wrongOccState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        wrongOccState.applyReply(try catalogReply(items: [[
            "occurrence_id": "occ-9999",
            "source_revision_id": "rev-1500",
            "relative_path": "clips/other.mp4",
            "index_state": "INDEXED",
        ]]), for: targetHit, context: wrongOccContext, taskCancelled: false)
        XCTAssertEqual(wrongOccState.displayedStatus(for: targetHit), .unavailable)
        XCTAssertTrue(wrongOccState.displayedStatus(for: targetHit).allowsRetry)

        // Bridge error transitions to unavailable with retry
        var failureState = ResearchSourceContextState()
        let failureContext = try XCTUnwrap(failureState.beginLookup(libraryID: "lib-1", generation: "gen-1", hit: targetHit))
        failureState.applyFailure(context: failureContext, taskCancelled: false)
        XCTAssertEqual(failureState.displayedStatus(for: targetHit), .unavailable)
        XCTAssertTrue(failureState.displayedStatus(for: targetHit).allowsRetry)

        // No status ever produces the contradictory "Source context loaded." fallback copy
        for status in [ResearchSourceContextStatus.loading, .loaded, .generationMismatch, .unavailable, .notFound] {
            XCTAssertNotEqual(status.message, "Source context loaded.")
        }
    }
}
