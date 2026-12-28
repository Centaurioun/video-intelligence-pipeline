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

    func testComparisonAndFocusSteppingSupportsAllRankedCrossSourceAndSameOccurrence() {
        let hitA1 = hit("a-late", occurrenceID: "source-a", startPTS: 90, stream: 0)
        let hitB1 = hit("b-mid", occurrenceID: "source-b", startPTS: 20, stream: 0)
        let hitA2 = hit("a-early", occurrenceID: "source-a", startPTS: 10, stream: 0)
        let ranked = [hitA1, hitB1, hitA2]

        let allCandidates = MomentComparisonStepping.candidates(from: ranked, anchor: hitA1, scope: .allRanked)
        XCTAssertEqual(allCandidates.map(\.id), ranked.map(\.id))
        XCTAssertEqual(MomentComparisonStepping.steppedHit(in: allCandidates, currentID: hitA1.id, delta: 1)?.id, hitB1.id)
        XCTAssertEqual(MomentComparisonStepping.steppedHit(in: allCandidates, currentID: hitB1.id, delta: 1)?.id, hitA2.id)
        XCTAssertNil(MomentComparisonStepping.steppedHit(in: allCandidates, currentID: hitA2.id, delta: 1))
        XCTAssertNil(MomentComparisonStepping.steppedHit(in: allCandidates, currentID: hitA1.id, delta: -1))

        let sameCandidates = MomentComparisonStepping.candidates(from: ranked, anchor: hitA1, scope: .sameOccurrence)
        XCTAssertEqual(sameCandidates.map(\.id), [hitA2.id, hitA1.id])
        XCTAssertEqual(MomentComparisonStepping.steppedHit(in: sameCandidates, currentID: hitA1.id, delta: -1)?.id, hitA2.id)
        XCTAssertNil(MomentComparisonStepping.steppedHit(in: sameCandidates, currentID: hitA1.id, delta: 1))
    }
}
