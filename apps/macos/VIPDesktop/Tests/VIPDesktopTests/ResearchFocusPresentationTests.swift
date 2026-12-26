import XCTest
@testable import VIPDesktop

final class ResearchFocusPresentationTests: XCTestCase {
    private func hit(_ fingerprint: String, occurrenceID: String, startPTS: Int64,
                     timebaseNum: Int64 = 1, timebaseDen: Int64 = 1000, stream: Int = 0) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: occurrenceID, window_fingerprint: fingerprint, score: 1,
            stream_index: stream, start_pts: startPTS, end_pts_exclusive: startPTS + 10,
            timebase_num: timebaseNum, timebase_den: timebaseDen,
            source_revision_id: "revision", relative_path: "clip.mp4")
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

    private func catalogSource(_ index: Int, revision: String = "revision") -> ManagedLibraryReply.CatalogSource {
        ManagedLibraryReply.CatalogSource(
            occurrence_id: "occ-\(index)",
            source_revision_id: revision,
            relative_path: "clips/source-\(index).mp4",
            index_state: "INDEXED"
        )
    }

    private func catalogContext(libraryID: String = "lib-1", generation: String = "gen-1") -> PersonalSourceRequestContext {
        PersonalSourceRequestContext(
            requestID: UUID(),
            libraryID: libraryID,
            generation: generation,
            occurrenceID: nil,
            sourceRevisionID: nil
        )
    }

    func testResearchCatalogStopsEarlyOnPageZeroMatchAndResumesForLaterSelection() {
        var state = ResearchSourceCatalogState()
        let context = catalogContext()
        let hit75 = hit("w-75", occurrenceID: "occ-75", startPTS: 10)
        let hit140 = hit("w-140", occurrenceID: "occ-140", startPTS: 20)

        XCTAssertEqual(ResearchSourceCatalogState.pageSize, 100)
        XCTAssertTrue(state.shouldLoadNextPage(for: hit75))
        XCTAssertEqual(state.nextOffset, 0)

        let page0 = (0..<100).map { catalogSource($0) }
        let outcome0 = state.applyPage(
            .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: page0, total: 160),
            expectedOffset: 0,
            context: context
        )
        XCTAssertEqual(outcome0, .accepted)
        XCTAssertEqual(state.sources.count, 100)
        XCTAssertEqual(state.total, 160)
        XCTAssertEqual(state.sourceContext(for: hit75)?.occurrence_id, "occ-75")
        XCTAssertFalse(state.shouldLoadNextPage(for: hit75))

        XCTAssertNil(state.sourceContext(for: hit140))
        XCTAssertTrue(state.shouldLoadNextPage(for: hit140))
        XCTAssertEqual(state.nextOffset, 100)
        XCTAssertEqual(
            state.unresolvedSourceStatus,
            "Selected source not yet loaded (100 of 160 sources loaded)."
        )

        state.beginLoading()
        XCTAssertEqual(state.unresolvedSourceStatus, "Loading source catalog (100 of 160 sources)…")

        let page1 = (100..<160).map { catalogSource($0) }
        let outcome1 = state.applyPage(
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: page1, total: 160),
            expectedOffset: 100,
            context: context
        )
        XCTAssertEqual(outcome1, .accepted)
        XCTAssertEqual(state.sources.count, 160)
        XCTAssertEqual(state.sourceContext(for: hit140)?.occurrence_id, "occ-140")
        XCTAssertFalse(state.shouldLoadNextPage(for: hit140))
    }

    func testResearchCatalogPreservesStrictRevisionBindingAndReportsMissingSource() {
        var state = ResearchSourceCatalogState()
        let context = catalogContext()
        let page = [catalogSource(0, revision: "rev-other")]
        let hitMissing = hit("w-0", occurrenceID: "occ-0", startPTS: 10)

        XCTAssertEqual(
            state.applyPage(
                .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: page, total: 1),
                expectedOffset: 0,
                context: context
            ),
            .accepted
        )
        XCTAssertNil(state.sourceContext(for: hitMissing))
        XCTAssertFalse(state.shouldLoadNextPage(for: hitMissing))
        XCTAssertEqual(state.unresolvedSourceStatus, "Selected source is not present in the current catalog.")
        XCTAssertNotEqual(state.unresolvedSourceStatus, "Source context loaded.")
    }

    func testResearchCatalogRejectsGenerationMismatchAndResetsOnRetry() {
        var state = ResearchSourceCatalogState()
        let context = catalogContext(generation: "gen-1")
        let hit140 = hit("w-140", occurrenceID: "occ-140", startPTS: 10)
        let page0 = (0..<100).map { catalogSource($0) }
        XCTAssertEqual(
            state.applyPage(
                .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: page0, total: 160),
                expectedOffset: 0,
                context: context
            ),
            .accepted
        )

        var nilGenerationState = state
        XCTAssertEqual(
            nilGenerationState.applyPage(
                .init(libraryID: "lib-1", generation: nil, offset: 100, items: [catalogSource(100)], total: 160),
                expectedOffset: 100,
                context: context
            ),
            .generationChanged
        )
        XCTAssertEqual(nilGenerationState.phase, .generationChanged)
        XCTAssertTrue(nilGenerationState.canRetry)

        let driftOutcome = state.applyPage(
            .init(libraryID: "lib-1", generation: "gen-2", offset: 100, items: [catalogSource(100)], total: 160),
            expectedOffset: 100,
            context: context
        )
        XCTAssertEqual(driftOutcome, .generationChanged)
        XCTAssertEqual(state.phase, .generationChanged)
        XCTAssertEqual(state.sources.count, 100)
        XCTAssertTrue(state.canRetry)
        XCTAssertFalse(state.shouldLoadNextPage(for: hit140))
        XCTAssertEqual(
            state.unresolvedSourceStatus,
            "Source catalog generation changed; refresh the library."
        )

        state.prepareForRetry()
        XCTAssertEqual(state.phase, .loading)
        XCTAssertTrue(state.sources.isEmpty)
        XCTAssertNil(state.total)
        XCTAssertEqual(state.nextOffset, 0)
    }

    func testResearchCatalogRejectsMalformedRepliesWithoutCorruptingLoadedPages() {
        var state = ResearchSourceCatalogState()
        let context = catalogContext()
        let hit140 = hit("w-140", occurrenceID: "occ-140", startPTS: 10)
        let page0 = (0..<100).map { catalogSource($0) }
        XCTAssertEqual(
            state.applyPage(
                .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: page0, total: 160),
                expectedOffset: 0,
                context: context
            ),
            .accepted
        )

        let malformedReplies: [ResearchSourceCatalogState.PageReply] = [
            .init(libraryID: "wrong-lib", generation: "gen-1", offset: 100, items: [catalogSource(100)], total: 160),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: [catalogSource(100)], total: 160),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: nil, total: 160),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: [catalogSource(100)], total: nil),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: [], total: 160),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: (0..<101).map { catalogSource($0) }, total: 201),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: [catalogSource(100), catalogSource(101)], total: 101),
            .init(libraryID: "lib-1", generation: "gen-1", offset: 100, items: [catalogSource(100)], total: 150),
        ]

        for reply in malformedReplies {
            var candidate = state
            XCTAssertEqual(candidate.applyPage(reply, expectedOffset: 100, context: context), .invalid)
            XCTAssertEqual(candidate.phase, .unavailable)
            XCTAssertEqual(candidate.sources.count, 100)
            XCTAssertEqual(candidate.total, 160)
            XCTAssertTrue(candidate.canRetry)
            XCTAssertFalse(candidate.shouldLoadNextPage(for: hit140))
            XCTAssertEqual(
                candidate.unresolvedSourceStatus,
                "Source catalog unavailable after loading 100 of 160 sources."
            )
            candidate.prepareForRetry()
            XCTAssertEqual(candidate.phase, .loading)
            XCTAssertEqual(candidate.sources.count, 100)
            XCTAssertEqual(candidate.nextOffset, 100)
        }
    }

    func testResearchCatalogReportsTruthfulEmptyAndInitialErrorStates() {
        var state = ResearchSourceCatalogState()
        let context = catalogContext()
        XCTAssertEqual(state.unresolvedSourceStatus, "Loading source catalog…")

        state.markUnavailable()
        XCTAssertEqual(state.unresolvedSourceStatus, "Source catalog unavailable.")
        XCTAssertTrue(state.canRetry)

        state.reset()
        XCTAssertEqual(
            state.applyPage(
                .init(libraryID: "lib-1", generation: "gen-1", offset: 0, items: [], total: 0),
                expectedOffset: 0,
                context: context
            ),
            .accepted
        )
        XCTAssertEqual(state.unresolvedSourceStatus, "No indexed source context is available.")
        XCTAssertFalse(state.canRetry)
        XCTAssertFalse(state.shouldLoadNextPage(for: hit("w-0", occurrenceID: "occ-0", startPTS: 10)))
    }
}
