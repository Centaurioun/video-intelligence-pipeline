import XCTest
@testable import VIPDesktop

final class ResearchFocusPresentationTests: XCTestCase {
    private func hit(_ fingerprint: String, occurrenceID: String, startPTS: Int64) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: occurrenceID, window_fingerprint: fingerprint, score: 1,
            start_pts: startPTS, end_pts_exclusive: startPTS + 10, timebase_num: 1, timebase_den: 1000,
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
            hit("late", occurrenceID: "source-a", startPTS: 90),
            hit("foreign", occurrenceID: "source-b", startPTS: 10),
            hit("early", occurrenceID: "source-a", startPTS: 10),
            hit("middle", occurrenceID: "source-a", startPTS: 40),
        ]

        XCTAssertEqual(ResearchResultProjection.orderedCandidateLocalSamples(hits, selectedOccurrenceID: "source-a")
            .map(\.window_fingerprint), ["early", "middle", "late"])
    }
}
