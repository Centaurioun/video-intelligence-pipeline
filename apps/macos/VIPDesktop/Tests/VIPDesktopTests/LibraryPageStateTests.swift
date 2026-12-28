import XCTest
@testable import VIPDesktop

final class LibraryPageStateTests: XCTestCase {
    private func legacyLoadLibraryRequestedOffset(_ currentOffset: Int, next: Bool = false) -> Int {
        next ? currentOffset : 0
    }
    func testPreviousFromThirdPageRequestsSecondPage() {
        XCTAssertEqual(LibraryPageState(offset: 100, total: 151, displayedCount: 50).requestedOffset(.previous), 50)
    }
    func testNextOnlyWhenAnotherPageExists() {
        XCTAssertEqual(LibraryPageState(offset: 50, total: 151, displayedCount: 50).requestedOffset(.next), 100)
        XCTAssertNil(LibraryPageState(offset: 100, total: 101, displayedCount: 1).requestedOffset(.next))
        XCTAssertNil(LibraryPageState(offset: 50, total: nil, displayedCount: 50).requestedOffset(.next))
    }
    func testFirstAndPreviousAtZero() {
        XCTAssertEqual(LibraryPageState.initial.requestedOffset(.first), 0)
        XCTAssertNil(LibraryPageState.initial.requestedOffset(.previous))
    }
    func testKnownEmptyAndUnknownLabels() {
        XCTAssertEqual(LibraryPageState.initial.rangeLabel, "0 shown · total unknown")
        XCTAssertEqual(LibraryPageState.initial.accepting(requestedOffset: 0, returnedOffset: 0, total: 0, count: 0)?.rangeLabel, "0 sources")
        XCTAssertEqual(LibraryPageState(offset: 50, total: 151, displayedCount: 50).rangeLabel, "51–100 of 151")
        XCTAssertEqual(LibraryPageState.initial.accepting(requestedOffset: 50, returnedOffset: 50, total: nil, count: 10)?.rangeLabel, "51–60 shown · total unknown")
        XCTAssertEqual(LibraryPageState.initial.accepting(requestedOffset: 100, returnedOffset: 100, total: 151, count: 0)?.rangeLabel, "0 shown of 151")
    }
    func testRejectMismatchedOrInvalidPageResponse() {
        let prior = LibraryPageState(offset: 50, total: 151, displayedCount: 50)
        XCTAssertNil(prior.accepting(requestedOffset: 50, returnedOffset: 0, total: 151, count: 50))
        XCTAssertNil(prior.accepting(requestedOffset: 50, returnedOffset: nil, total: 151, count: 50))
        XCTAssertNil(prior.accepting(requestedOffset: 50, returnedOffset: 50, total: 151, count: 51))
        XCTAssertNil(prior.accepting(requestedOffset: 50, returnedOffset: 50, total: 40, count: 50))
        XCTAssertNil(prior.accepting(requestedOffset: -50, returnedOffset: -50, total: 151, count: 1))
        XCTAssertNil(prior.accepting(requestedOffset: 50, returnedOffset: 50, total: -1, count: 1))
        let largestAlignedOffset = (Int.max / LibraryPageState.pageSize) * LibraryPageState.pageSize
        XCTAssertNil(prior.accepting(requestedOffset: largestAlignedOffset, returnedOffset: largestAlignedOffset, total: nil, count: 1))
        XCTAssertEqual(prior.offset, 50)
        XCTAssertEqual(prior.displayedCount, 50)
    }
    func testAcceptedPageUsesReturnedCountAndKeepsUnknownTotal() {
        let page = LibraryPageState.initial.accepting(requestedOffset: 50, returnedOffset: 50, total: nil, count: 10)
        XCTAssertEqual(page?.offset, 50); XCTAssertNil(page?.total); XCTAssertEqual(page?.displayedCount, 10)
        XCTAssertEqual(page?.rangeLabel, "51–60 shown · total unknown")
    }
    func testPreviousResetRegressionFromCurrentViewCallSequence() {
        // Mirrors LibraryWorkspaceViews.swift Previous followed by VIPDesktopApp.swift loadLibrary(next: Bool = false).
        let previousButtonOffset = max(0, 100 - LibraryPageState.pageSize)
        let requestIssuedByDefaultLoadLibrary = legacyLoadLibraryRequestedOffset(previousButtonOffset)
        XCTAssertEqual(previousButtonOffset, 50)
        XCTAssertEqual(requestIssuedByDefaultLoadLibrary, 0, "source-derived legacy call sequence reproduces the reset")
        XCTAssertEqual(LibraryPageState(offset: 100, total: 151, displayedCount: 50).requestedOffset(.previous), 50)
    }


    func testLibraryResponseProjectionAcceptsMatchingPage() {
        let current = LibraryPageSnapshot(page: LibraryPageState.initial, items: ["first"])
        let next = LibraryPageSnapshot.accepting(
            current: current,
            requestID: "r2",
            activeRequestID: "r2",
            envelopeStatus: "OK",
            resultStatus: "OK",
            requestedOffset: 50,
            returnedOffset: 50,
            total: 151,
            items: ["51", "52"]
        )
        XCTAssertEqual(next?.page.offset, 50)
        XCTAssertEqual(next?.page.total, 151)
        XCTAssertEqual(next?.items, ["51", "52"])
    }

    func testRejectedAndStaleResponsesKeepPreviouslyAcceptedPageAndItems() {
        let original = LibraryPageSnapshot(
            page: LibraryPageState(offset: 50, total: 151, displayedCount: 2),
            items: ["51", "52"]
        )
        var presented = original
        if let rejected = LibraryPageSnapshot.accepting(
            current: presented, requestID: "r3", activeRequestID: "r3",
            envelopeStatus: "OK", resultStatus: "OK", requestedOffset: 100,
            returnedOffset: 0, total: 151, items: ["wrong-page"]
        ) { presented = rejected }
        XCTAssertEqual(presented.page.offset, 50)
        XCTAssertEqual(presented.items, ["51", "52"])

        if let failed = LibraryPageSnapshot.accepting(
            current: presented, requestID: "r4", activeRequestID: "r4",
            envelopeStatus: "ERROR", resultStatus: "OK", requestedOffset: 100,
            returnedOffset: 100, total: 151, items: ["failed"]
        ) { presented = failed }
        XCTAssertEqual(presented.page.offset, 50)
        XCTAssertEqual(presented.items, ["51", "52"])

        if let stale = LibraryPageSnapshot.accepting(
            current: presented, requestID: "r5", activeRequestID: "r6",
            envelopeStatus: "OK", resultStatus: "OK", requestedOffset: 100,
            returnedOffset: 100, total: 151, items: ["stale-page"]
        ) { presented = stale }
        XCTAssertEqual(presented.page.offset, 50)
        XCTAssertEqual(presented.items, ["51", "52"])
    }


    func testSameContextRejectedResponseRetainsRowsSelectionAndPreview() {
        var presentation = LibraryPagePresentation<String, Bool>()
        XCTAssertTrue(presentation.applyResponse(
            requestID: "r1", activeRequestID: "r1", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 151, items: ["source-1", "source-2"]
        ))
        presentation.select("source-1")
        presentation.setPreview(true, status: "Cached preview.")

        XCTAssertFalse(presentation.applyResponse(
            requestID: "r2", activeRequestID: "r2", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 50, returnedOffset: 0, total: 151, items: ["wrong-page"]
        ))
        XCTAssertEqual(presentation.snapshot.page.offset, 0)
        XCTAssertEqual(presentation.snapshot.items, ["source-1", "source-2"])
        XCTAssertEqual(presentation.selectedItem, "source-1")
        XCTAssertEqual(presentation.preview, true)
        XCTAssertEqual(presentation.previewStatus, "Cached preview.")
    }

    func testContextChangeClearsPageRowsSelectionAndPreviewAndRejectsLateResponse() {
        var presentation = LibraryPagePresentation<String, Bool>()
        XCTAssertTrue(presentation.applyResponse(
            requestID: "old", activeRequestID: "old", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 10, items: ["manifest-a-source"]
        ))
        presentation.select("manifest-a-source")
        presentation.setPreview(true, status: "Manifest A preview.")

        presentation.invalidateForContextChange()
        XCTAssertEqual(presentation.snapshot.page, .initial)
        XCTAssertTrue(presentation.snapshot.items.isEmpty)
        XCTAssertNil(presentation.selectedItem)
        XCTAssertNil(presentation.preview)
        XCTAssertEqual(presentation.previewStatus, LibraryPagePresentation<String, Bool>.initialPreviewStatus)

        XCTAssertFalse(presentation.applyResponse(
            requestID: "old", activeRequestID: "new", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 10, items: ["late-manifest-a-source"]
        ))
        XCTAssertEqual(presentation.snapshot.page, .initial)
        XCTAssertTrue(presentation.snapshot.items.isEmpty)
        XCTAssertNil(presentation.selectedItem)
        XCTAssertNil(presentation.preview)
    }

    func testAcceptedScopeKeepsManifestCountSeparateFromPageCount() {
        var presentation = LibraryPagePresentation<String, Bool>()
        XCTAssertTrue(presentation.applyResponse(
            requestID: "scope-1", activeRequestID: "scope-1", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 60,
            scope: BridgeLibraryScope(
                basis: "CURRENT_MANIFEST", known_entry_count: 60, archive_coverage_state: "NOT_OBSERVED"
            ),
            items: ["page-row"]
        ))
        XCTAssertEqual(presentation.snapshot.page.total, 60)
        XCTAssertEqual(presentation.snapshot.page.displayedCount, 1)
        XCTAssertEqual(presentation.snapshot.scope, .currentManifest(knownEntryCount: 60))
    }

    func testContradictoryScopeIsRejectedWithoutReplacingAcceptedPageOrDisclosure() {
        var presentation = LibraryPagePresentation<String, Bool>()
        let validScope = BridgeLibraryScope(
            basis: "CURRENT_MANIFEST", known_entry_count: 1, archive_coverage_state: "NOT_OBSERVED"
        )
        XCTAssertTrue(presentation.applyResponse(
            requestID: "scope-1", activeRequestID: "scope-1", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 1, scope: validScope, items: ["accepted"]
        ))

        XCTAssertFalse(presentation.applyResponse(
            requestID: "scope-2", activeRequestID: "scope-2", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 1,
            scope: BridgeLibraryScope(
                basis: "CURRENT_MANIFEST", known_entry_count: 0, archive_coverage_state: "NOT_OBSERVED"
            ),
            items: ["contradictory"]
        ))
        XCTAssertEqual(presentation.snapshot.items, ["accepted"])
        XCTAssertEqual(presentation.snapshot.scope, .currentManifest(knownEntryCount: 1))
    }

    func testLegacyMissingScopeRemainsUnobservedAndContextInvalidationClearsIt() {
        var presentation = LibraryPagePresentation<String, Bool>()
        XCTAssertTrue(presentation.applyResponse(
            requestID: "legacy", activeRequestID: "legacy", envelopeStatus: "OK", resultStatus: "OK",
            requestedOffset: 0, returnedOffset: 0, total: 1, items: ["legacy-row"]
        ))
        XCTAssertEqual(presentation.snapshot.scope, .unobserved)

        presentation.invalidateForContextChange()
        XCTAssertEqual(presentation.snapshot.scope, .unobserved)
        XCTAssertTrue(presentation.snapshot.items.isEmpty)
    }
}
