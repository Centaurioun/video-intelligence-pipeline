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

    func testFocusScopeSteppingAcrossSameOccurrenceAndAllRankedHits() {
        let clipALate = hit("a-late", occurrenceID: "source-a", startPTS: 90, stream: 0)
        let clipB = hit("b-only", occurrenceID: "source-b", startPTS: 20, stream: 0)
        let clipAEarly = hit("a-early", occurrenceID: "source-a", startPTS: 10, stream: 0)
        let rankedHits = [clipALate, clipB, clipAEarly]

        // Same-occurrence scope restricts to chronological samples of selected source
        let sameOccurrence = ResearchResultProjection.focusItems(
            hits: rankedHits,
            selectedHit: clipALate,
            scope: .sameOccurrence
        )
        XCTAssertEqual(sameOccurrence.map(\.window_fingerprint), ["a-early", "a-late"])
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipAEarly.id, delta: 1)?.id,
            clipALate.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipAEarly.id, delta: -1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipALate.id, delta: 1)?.id,
            clipALate.id
        )

        // All-ranked scope preserves rank order across different source occurrences
        let allRanked = ResearchResultProjection.focusItems(
            hits: rankedHits,
            selectedHit: clipALate,
            scope: .allRankedHits
        )
        XCTAssertEqual(allRanked.map(\.window_fingerprint), ["a-late", "b-only", "a-early"])
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipALate.id, delta: 1)?.id,
            clipB.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipB.id, delta: 1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipAEarly.id, delta: 1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipALate.id, delta: -1)?.id,
            clipALate.id
        )
    }

    func testFocusScopeHandlesEmptyListsUnknownSelectionAndInvalidDelta() {
        let sample = hit("only", occurrenceID: "source-a", startPTS: 10, stream: 0)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [], selectedHit: nil, scope: .sameOccurrence).isEmpty)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [], selectedHit: nil, scope: .allRankedHits).isEmpty)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [sample], selectedHit: nil, scope: .sameOccurrence).isEmpty)
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [], currentHitID: sample.id, delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: nil, delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: "unknown", delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: sample.id, delta: 0))
    }

    func testFocusAnnouncementIncludesSourceTimingAndIndexForBothScopes() {
        let named = ManagedLibraryReply.Hit(
            occurrence_id: "occ-1", window_fingerprint: "win-1", score: 0.9,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, relative_path: "folder/clip.mp4"
        )
        let rankedAnnouncement = ResearchResultProjection.focusAnnouncement(
            for: named, index: 1, count: 4, scope: .allRankedHits
        )
        XCTAssertTrue(rankedAnnouncement.contains("folder/clip.mp4"))
        XCTAssertTrue(rankedAnnouncement.contains(named.windowTiming))
        XCTAssertTrue(rankedAnnouncement.contains("2 of 4"))
        XCTAssertTrue(rankedAnnouncement.contains("all ranked results"))

        let unnamed = ManagedLibraryReply.Hit(
            occurrence_id: "occ-fallback", window_fingerprint: "win-2", score: 0.8,
            stream_index: 0, start_pts: 30, end_pts_exclusive: 40,
            timebase_num: 1, timebase_den: 30, relative_path: nil
        )
        let localAnnouncement = ResearchResultProjection.focusAnnouncement(
            for: unnamed, index: 0, count: 2, scope: .sameOccurrence
        )
        XCTAssertTrue(localAnnouncement.contains("occ-fallback"))
        XCTAssertTrue(localAnnouncement.contains("1 of 2"))
        XCTAssertTrue(localAnnouncement.contains("same source"))
    }
}
