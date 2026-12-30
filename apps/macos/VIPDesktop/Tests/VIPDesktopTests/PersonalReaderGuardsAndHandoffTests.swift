import XCTest
@testable import VIPDesktop

final class PersonalReaderGuardsAndHandoffTests: XCTestCase {
    private func sampleHit(id suffix: String = "1") -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: "occ-\(suffix)",
            window_fingerprint: "win-\(suffix)",
            score: 0.9,
            stream_index: 0,
            start_pts: 10,
            end_pts_exclusive: 40,
            timebase_num: 1,
            timebase_den: 30,
            relative_path: "clip-\(suffix).mp4"
        )
    }

    private func sampleMatch(libraryID: String = "lib-1", generation: String = "gen-2") -> AllVideosMatch {
        AllVideosMatch(
            library: ManagedLibraryReply.Item(library_id: libraryID, name: "Library \(libraryID)"),
            generation: generation,
            hit: sampleHit()
        )
    }

    func testClearResultsClearsHitsAndInvalidatesPlaybackWhileKeepingQuery() {
        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-1")
        state.setQuery("sunset")
        let token = state.beginSearch()
        let hit = sampleHit()
        XCTAssertTrue(state.accept(token, generation: "gen-1", hits: [hit]))
        state.pinHit(hit.id)
        let playbackBeforeClear = state.playbackContext

        state.clearResults()

        XCTAssertEqual(state.query, "sunset")
        XCTAssertEqual(state.library, "lib-1")
        XCTAssertTrue(state.hits.isEmpty)
        XCTAssertNil(state.generation)
        XCTAssertNil(state.selectedHit)
        XCTAssertNil(state.pinnedHitID)
        XCTAssertNotEqual(state.playbackContext, playbackBeforeClear)
        XCTAssertFalse(state.isCurrentPlayback(library: "lib-1", generation: "gen-1", hit: hit.id))
        XCTAssertFalse(state.accept(token, generation: "gen-1", hits: [hit]))
    }

    func testShowingAllIsTrueForPortableReaderAndAllVideosInDiscoverOnly() {
        XCTAssertTrue(PersonalDiscoverGuardPolicy.showingAll(
            for: PersonalDiscoverGuardContext(surface: .discover, allVideos: true, readerSelection: "")
        ))
        XCTAssertTrue(PersonalDiscoverGuardPolicy.showingAll(
            for: PersonalDiscoverGuardContext(surface: .discover, allVideos: false, readerSelection: "reader-1")
        ))
        XCTAssertFalse(PersonalDiscoverGuardPolicy.showingAll(
            for: PersonalDiscoverGuardContext(surface: .discover, allVideos: false, readerSelection: "")
        ))
        XCTAssertFalse(PersonalDiscoverGuardPolicy.showingAll(
            for: PersonalDiscoverGuardContext(surface: .other, allVideos: true, readerSelection: "reader-1")
        ))
    }

    func testBrowseControlsRenderInDiscoverOnReaderOnlyMac() {
        XCTAssertTrue(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .discover, hasLibraries: false, hasReaders: true)
        ))
        XCTAssertTrue(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .discover, hasLibraries: true, hasReaders: false)
        ))
        XCTAssertFalse(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .discover, hasLibraries: false, hasReaders: false)
        ))
        XCTAssertFalse(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .library, hasLibraries: false, hasReaders: true)
        ))
        XCTAssertTrue(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .library, hasLibraries: true, hasReaders: false)
        ))
        XCTAssertFalse(PersonalDiscoverGuardPolicy.shouldShowBrowseControls(
            for: PersonalDiscoverGuardContext(surface: .other, hasLibraries: true, hasReaders: true)
        ))
    }

    func testLocalMatchHandoffRefreshesOnceOnMissingOrStaleDetail() {
        let match = sampleMatch(libraryID: "lib-1", generation: "gen-2")

        XCTAssertEqual(
            PersonalDiscoverGuardPolicy.localMatchHandoffAction(
                for: LocalMatchHandoffContext(
                    selectedLibrary: "lib-other",
                    detailGeneration: "gen-2",
                    match: match,
                    attempt: .initial
                )
            ),
            .switchLibrary
        )
        XCTAssertEqual(
            PersonalDiscoverGuardPolicy.localMatchHandoffAction(
                for: LocalMatchHandoffContext(
                    selectedLibrary: "lib-1",
                    detailGeneration: nil,
                    match: match,
                    attempt: .initial
                )
            ),
            .refreshStatus
        )
        XCTAssertEqual(
            PersonalDiscoverGuardPolicy.localMatchHandoffAction(
                for: LocalMatchHandoffContext(
                    selectedLibrary: "lib-1",
                    detailGeneration: "gen-1",
                    match: match,
                    attempt: .initial
                )
            ),
            .refreshStatus
        )
        XCTAssertEqual(
            PersonalDiscoverGuardPolicy.localMatchHandoffAction(
                for: LocalMatchHandoffContext(
                    selectedLibrary: "lib-1",
                    detailGeneration: "gen-1",
                    match: match,
                    attempt: .afterStatusRefresh
                )
            ),
            .reportIndexChanged
        )
        XCTAssertEqual(
            PersonalDiscoverGuardPolicy.localMatchHandoffAction(
                for: LocalMatchHandoffContext(
                    selectedLibrary: "lib-1",
                    detailGeneration: "gen-2",
                    match: match,
                    attempt: .afterStatusRefresh
                )
            ),
            .acceptHit
        )
    }
}
