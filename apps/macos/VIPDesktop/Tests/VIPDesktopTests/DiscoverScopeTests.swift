import XCTest
@testable import VIPDesktop

final class DiscoverScopeTests: XCTestCase {
    private func sampleHit(occurrenceID: String = "occ-1", fingerprint: String = "win-1") -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: occurrenceID,
            window_fingerprint: fingerprint,
            score: 0.9,
            stream_index: 0,
            start_pts: 10,
            end_pts_exclusive: 40,
            timebase_num: 1,
            timebase_den: 30,
            relative_path: "clip.mp4",
            evidence_class: "MATCHED"
        )
    }

    private func sampleMatch(
        libraryID: String = "lib-a",
        generation: String = "gen-2"
    ) -> AllVideosMatch {
        AllVideosMatch(
            library: ManagedLibraryReply.Item(library_id: libraryID, name: "Library A"),
            generation: generation,
            hit: sampleHit()
        )
    }

    func testScopeResolutionAndReconciliation() {
        let readerIDs: Set<String> = ["reader-1"]

        XCTAssertEqual(DiscoverScope.resolve(pickerKey: "", portableReaderIDs: readerIDs), .allVideos)
        XCTAssertEqual(
            DiscoverScope.resolve(pickerKey: "reader-1", portableReaderIDs: readerIDs),
            .portableReader("reader-1")
        )
        XCTAssertEqual(
            DiscoverScope.resolve(pickerKey: "lib-a", portableReaderIDs: readerIDs),
            .localLibrary("lib-a")
        )

        XCTAssertEqual(DiscoverScope.allVideos.pickerSelection, "")
        XCTAssertEqual(DiscoverScope.portableReader("reader-1").pickerSelection, "reader-1")
        XCTAssertEqual(DiscoverScope.localLibrary("lib-a").pickerSelection, "lib-a")

        XCTAssertTrue(DiscoverScope.allVideos.usesAllVideosView)
        XCTAssertTrue(DiscoverScope.portableReader("reader-1").usesAllVideosView)
        XCTAssertFalse(DiscoverScope.localLibrary("lib-a").usesAllVideosView)

        XCTAssertEqual(DiscoverScope.portableReader("reader-1").reconciled(portableReaderIDs: readerIDs), .portableReader("reader-1"))
        XCTAssertEqual(DiscoverScope.portableReader("reader-1").reconciled(portableReaderIDs: []), .allVideos)
        XCTAssertEqual(DiscoverScope.localLibrary("lib-a").reconciled(portableReaderIDs: []), .localLibrary("lib-a"))
    }

    func testCollectionDrawerAndSaveExecutionRequireLocalLibraryScope() {
        XCTAssertFalse(
            DiscoverScopePolicy.showsCollectionDrawer(
                isDiscover: true,
                scope: .allVideos,
                hasLocalHits: true
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.showsCollectionDrawer(
                isDiscover: true,
                scope: .portableReader("reader-1"),
                hasLocalHits: true
            )
        )
        XCTAssertTrue(
            DiscoverScopePolicy.showsCollectionDrawer(
                isDiscover: true,
                scope: .localLibrary("lib-a"),
                hasLocalHits: true
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.showsCollectionDrawer(
                isDiscover: true,
                scope: .localLibrary("lib-a"),
                hasLocalHits: false
            )
        )

        XCTAssertFalse(
            DiscoverScopePolicy.canSaveToCollection(
                isDiscover: true,
                scope: .allVideos,
                selectedLibraryID: "lib-a"
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.canSaveToCollection(
                isDiscover: true,
                scope: .portableReader("reader-1"),
                selectedLibraryID: "lib-a"
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.canSaveToCollection(
                isDiscover: true,
                scope: .localLibrary("lib-b"),
                selectedLibraryID: "lib-a"
            )
        )
        XCTAssertTrue(
            DiscoverScopePolicy.canSaveToCollection(
                isDiscover: true,
                scope: .localLibrary("lib-a"),
                selectedLibraryID: "lib-a"
            )
        )
    }

    func testBrowseControlsVisibleForReaderOnlyDiscoverAndGuardedInLibrary() {
        XCTAssertTrue(
            DiscoverScopePolicy.showsBrowseControls(
                isDiscover: true,
                isLibrary: false,
                hasLocalLibraries: false,
                hasPortableReaders: true
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.showsBrowseControls(
                isDiscover: true,
                isLibrary: false,
                hasLocalLibraries: false,
                hasPortableReaders: false
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.showsBrowseControls(
                isDiscover: false,
                isLibrary: true,
                hasLocalLibraries: false,
                hasPortableReaders: true
            )
        )
        XCTAssertTrue(
            DiscoverScopePolicy.showsBrowseControls(
                isDiscover: false,
                isLibrary: true,
                hasLocalLibraries: true,
                hasPortableReaders: false
            )
        )
    }

    func testAllVideosRoutingStatusBarAndPickerSelection() {
        let localLibraries = [ManagedLibraryReply.Item(library_id: "lib-a", name: "Local A")]
        let readers = [
            ManagedLibraryReply.Item(library_id: "reader-1", name: "Reader 1"),
            ManagedLibraryReply.Item(library_id: "reader-2", name: "Reader 2"),
        ]

        XCTAssertTrue(
            DiscoverScopePolicy.showsAllVideosView(
                isDiscover: true,
                scope: .portableReader("reader-1"),
                hasLocalLibraries: false,
                hasPortableReaders: true
            )
        )
        XCTAssertFalse(
            DiscoverScopePolicy.showsAllVideosView(
                isDiscover: true,
                scope: .localLibrary("lib-a"),
                hasLocalLibraries: true,
                hasPortableReaders: true
            )
        )

        XCTAssertEqual(DiscoverScopePolicy.allVideosLibraries(scope: .allVideos, libraries: localLibraries).map(\.id), ["lib-a"])
        XCTAssertTrue(DiscoverScopePolicy.allVideosLibraries(scope: .portableReader("reader-1"), libraries: localLibraries).isEmpty)
        XCTAssertEqual(
            DiscoverScopePolicy.allVideosPortableReaders(scope: .portableReader("reader-1"), readers: readers).map(\.id),
            ["reader-1"]
        )
        XCTAssertEqual(
            DiscoverScopePolicy.allVideosPortableReaders(scope: .allVideos, readers: readers).map(\.id),
            ["reader-1", "reader-2"]
        )
        XCTAssertTrue(DiscoverScopePolicy.allVideosPortableReaders(scope: .localLibrary("lib-a"), readers: readers).isEmpty)

        XCTAssertFalse(DiscoverScopePolicy.showsStatusBar(isDiscover: true, isLibrary: false, isIndex: false, scope: .allVideos))
        XCTAssertFalse(DiscoverScopePolicy.showsStatusBar(isDiscover: true, isLibrary: false, isIndex: false, scope: .portableReader("reader-1")))
        XCTAssertTrue(DiscoverScopePolicy.showsStatusBar(isDiscover: true, isLibrary: false, isIndex: false, scope: .localLibrary("lib-a")))
        XCTAssertTrue(DiscoverScopePolicy.showsStatusBar(isDiscover: false, isLibrary: true, isIndex: false, scope: .allVideos))
        XCTAssertTrue(DiscoverScopePolicy.showsStatusBar(isDiscover: false, isLibrary: false, isIndex: true, scope: .portableReader("reader-1")))

        XCTAssertEqual(DiscoverScopePolicy.pickerSelection(isDiscover: true, scope: .portableReader("reader-1"), localSelection: "lib-a"), "reader-1")
        XCTAssertEqual(DiscoverScopePolicy.pickerSelection(isDiscover: false, scope: .portableReader("reader-1"), localSelection: "lib-a"), "lib-a")
    }

    func testClearResultsPreservingQueryDropsLocalHitsAndPlaybackContext() {
        var state = PersonalDiscoveryState()
        state.selectLibrary("lib-a")
        state.setQuery("sunrise over harbor")
        let token = state.beginSearch()
        let hit = sampleHit()
        XCTAssertTrue(state.accept(token, generation: "gen-1", hits: [hit]))
        state.pinHit(hit.id)

        let playbackBeforeTransition = state.playbackContext
        XCTAssertTrue(DiscoverScopePolicy.shouldClearLocalDiscoveryResults(entering: .portableReader("reader-1")))
        XCTAssertTrue(DiscoverScopePolicy.shouldClearLocalDiscoveryResults(entering: .allVideos))
        XCTAssertFalse(DiscoverScopePolicy.shouldClearLocalDiscoveryResults(entering: .localLibrary("lib-a")))

        state.clearResultsPreservingQuery()

        XCTAssertEqual(state.query, "sunrise over harbor")
        XCTAssertTrue(state.hits.isEmpty)
        XCTAssertNil(state.generation)
        XCTAssertNil(state.selectedHit)
        XCTAssertNil(state.pinnedHitID)
        XCTAssertNotEqual(state.playbackContext, playbackBeforeTransition)
        XCTAssertFalse(state.accept(token, generation: "gen-1", hits: [hit]))
    }

    func testHandoffRefreshesOnceOnNilOrStaleDetailThenAcceptsOrReportsError() {
        let match = sampleMatch(libraryID: "lib-a", generation: "gen-2")

        // Nil detail triggers a single refresh and accepts when refreshed generation matches.
        var nilDetailCoordinator = DiscoverMatchHandoffCoordinator()
        let firstAction = nilDetailCoordinator.beginInspection(
            match,
            snapshot: .init(selectedLibraryID: "lib-a", detailLibraryID: nil, detailGeneration: nil)
        )
        XCTAssertEqual(firstAction, .refreshStatus("lib-a"))
        XCTAssertNotNil(nilDetailCoordinator.pending)

        let acceptedOutcome = nilDetailCoordinator.completeStatusRefresh(
            succeeded: true,
            isDiscover: true,
            scope: .localLibrary("lib-a"),
            snapshot: .init(selectedLibraryID: "lib-a", detailLibraryID: "lib-a", detailGeneration: "gen-2")
        )
        XCTAssertEqual(acceptedOutcome.action, .accept(libraryID: "lib-a", generation: "gen-2", hitID: match.hit.id))
        XCTAssertNil(nilDetailCoordinator.pending)

        // Stale detail triggers a single refresh and reports index-changed error if generation still differs.
        var staleDetailCoordinator = DiscoverMatchHandoffCoordinator()
        let refreshAction = staleDetailCoordinator.beginInspection(
            match,
            snapshot: .init(selectedLibraryID: "lib-a", detailLibraryID: "lib-a", detailGeneration: "gen-1")
        )
        XCTAssertEqual(refreshAction, .refreshStatus("lib-a"))

        let errorOutcome = staleDetailCoordinator.completeStatusRefresh(
            succeeded: true,
            isDiscover: true,
            scope: .localLibrary("lib-a"),
            snapshot: .init(selectedLibraryID: "lib-a", detailLibraryID: "lib-a", detailGeneration: "gen-3")
        )
        XCTAssertEqual(errorOutcome.action, .reportIndexChanged(DiscoverMatchHandoffCoordinator.indexChangedMessage))
        XCTAssertNil(staleDetailCoordinator.pending)
    }

    func testHandoffHandlesImmediateMatchSelectionChangeAndCancellation() {
        let match = sampleMatch(libraryID: "lib-b", generation: "gen-2")
        var coordinator = DiscoverMatchHandoffCoordinator()

        // Immediate accept when selection and detail already match.
        let immediate = coordinator.beginInspection(
            match,
            snapshot: .init(selectedLibraryID: "lib-b", detailLibraryID: "lib-b", detailGeneration: "gen-2")
        )
        XCTAssertEqual(immediate, .accept(libraryID: "lib-b", generation: "gen-2", hitID: match.hit.id))
        XCTAssertNil(coordinator.pending)

        // Different selection requests library switch, then ignores completion if user switched to portable reader.
        let selectAction = coordinator.beginInspection(
            match,
            snapshot: .init(selectedLibraryID: "lib-a", detailLibraryID: "lib-a", detailGeneration: "gen-1")
        )
        XCTAssertEqual(selectAction, .selectLibrary("lib-b"))

        let ignoredOutcome = coordinator.completeStatusRefresh(
            succeeded: true,
            isDiscover: true,
            scope: .portableReader("reader-1"),
            snapshot: .init(selectedLibraryID: "lib-b", detailLibraryID: "lib-b", detailGeneration: "gen-2")
        )
        XCTAssertEqual(ignoredOutcome.action, .ignore)
        XCTAssertNil(ignoredOutcome.match)
    }
}
