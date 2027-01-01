import XCTest
@testable import VIPDesktop

final class ResearchSourceCatalogPaginationTests: XCTestCase {
    private func makeSources(range: ClosedRange<Int>) -> [ManagedLibraryReply.CatalogSource] {
        range.map { index in
            ManagedLibraryReply.CatalogSource(
                occurrence_id: "occ-\(index)",
                source_revision_id: "rev-\(index)",
                relative_path: "videos/clip-\(index).mp4",
                index_state: "INDEXED"
            )
        }
    }

    private func makeHit(index: Int) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: "occ-\(index)",
            window_fingerprint: "win-\(index)",
            score: 0.92,
            stream_index: 0,
            start_pts: 100,
            end_pts_exclusive: 200,
            timebase_num: 1,
            timebase_den: 1000,
            source_revision_id: "rev-\(index)",
            relative_path: "videos/clip-\(index).mp4"
        )
    }

    private func makeContext(
        libraryID: String = "lib-1",
        generation: String = "gen-1"
    ) -> PersonalSourceRequestContext {
        PersonalSourceRequestContext(
            requestID: UUID(),
            libraryID: libraryID,
            generation: generation,
            occurrenceID: nil,
            sourceRevisionID: nil
        )
    }

    func testPaginationContinuesUntilSelectedHitBeyondFirstFiftySourcesIsFound() {
        let targetHit = makeHit(index: 115)
        let firstPage = makeSources(range: 1...100)
        let secondPage = makeSources(range: 101...120)

        let initialState = ResearchSourceCatalogPageState()
        XCTAssertTrue(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: initialState, hasSelectedHit: true, hasSelectedSource: false, pagesFetched: 0)
            )
        )

        let afterPage1 = ResearchSourceCatalogPageState(
            loadedCount: firstPage.count,
            totalCount: 120,
            hasLoadedFirstPage: true
        )
        XCTAssertNil(ResearchResultProjection.sourceContext(in: firstPage, for: targetHit))
        XCTAssertTrue(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: afterPage1, hasSelectedHit: true, hasSelectedSource: false, pagesFetched: 1)
            )
        )

        let combined = firstPage + secondPage
        let matchedSource = ResearchResultProjection.sourceContext(in: combined, for: targetHit)
        XCTAssertEqual(matchedSource?.occurrence_id, "occ-115")

        let afterPage2 = ResearchSourceCatalogPageState(
            loadedCount: combined.count,
            totalCount: 120,
            hasLoadedFirstPage: true
        )
        XCTAssertFalse(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: afterPage2, hasSelectedHit: true, hasSelectedSource: matchedSource != nil, pagesFetched: 2)
            )
        )
    }

    func testPaginationStopsEarlyWhenSelectedHitMatchesFirstPage() {
        let hitOnFirstPage = makeHit(index: 65)
        let firstPage = makeSources(range: 1...100)
        let matchedSource = ResearchResultProjection.sourceContext(in: firstPage, for: hitOnFirstPage)
        XCTAssertEqual(matchedSource?.occurrence_id, "occ-65")

        let state = ResearchSourceCatalogPageState(
            loadedCount: 100,
            totalCount: 350,
            hasLoadedFirstPage: true
        )
        XCTAssertFalse(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: state, hasSelectedHit: true, hasSelectedSource: true, pagesFetched: 1)
            )
        )
    }

    func testPaginationStopsAtBoundedAutomaticPageCapAndAllowsManualContinuation() {
        let cap = ResearchResultProjection.automaticSourceCatalogPageCap
        let truncatedState = ResearchSourceCatalogPageState(
            loadedCount: cap * ResearchResultProjection.sourceCatalogPageLimit,
            totalCount: 1200,
            hasLoadedFirstPage: true
        )

        XCTAssertFalse(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: truncatedState, hasSelectedHit: true, hasSelectedSource: false, pagesFetched: cap)
            )
        )
        XCTAssertTrue(ResearchResultProjection.canLoadMoreCatalogSources(truncatedState))
        XCTAssertTrue(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: truncatedState, hasSelectedHit: true, hasSelectedSource: false, pagesFetched: 0)
            )
        )
    }

    func testPaginationStopsWhenCatalogIsExhaustedOrHasNoSelectedHit() {
        let exhausted = ResearchSourceCatalogPageState(
            loadedCount: 120,
            totalCount: 120,
            hasLoadedFirstPage: true
        )
        XCTAssertFalse(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: exhausted, hasSelectedHit: true, hasSelectedSource: false, pagesFetched: 2)
            )
        )
        XCTAssertFalse(ResearchResultProjection.canLoadMoreCatalogSources(exhausted))

        let partialWithoutHit = ResearchSourceCatalogPageState(
            loadedCount: 100,
            totalCount: 250,
            hasLoadedFirstPage: true
        )
        XCTAssertFalse(
            ResearchResultProjection.shouldLoadNextCatalogPage(
                .init(state: partialWithoutHit, hasSelectedHit: false, hasSelectedSource: false, pagesFetched: 1)
            )
        )
    }

    func testValidateCatalogPageAcceptsMatchingReplyAndRejectsStaleOrMalformedReplies() {
        let context = makeContext(libraryID: "lib-a", generation: "gen-4")
        let limit = ResearchResultProjection.sourceCatalogPageLimit

        let validReply = ResearchSourceCatalogPageReply(
            libraryID: "lib-a",
            generation: "gen-4",
            offset: 100,
            itemCount: 20,
            total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: validReply
            ),
            .accept(totalCount: 120)
        )

        let emptyTerminalReply = ResearchSourceCatalogPageReply(
            libraryID: "lib-a",
            generation: "gen-4",
            offset: 0,
            itemCount: 0,
            total: 0
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 0, pageLimit: limit, reply: emptyTerminalReply
            ),
            .accept(totalCount: 0)
        )

        let mismatchedGeneration = ResearchSourceCatalogPageReply(
            libraryID: "lib-a", generation: "gen-5", offset: 100, itemCount: 20, total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: mismatchedGeneration
            ),
            .generationMismatch
        )

        let missingGeneration = ResearchSourceCatalogPageReply(
            libraryID: "lib-a", generation: nil, offset: 100, itemCount: 20, total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: missingGeneration
            ),
            .generationMismatch
        )

        let mismatchedLibrary = ResearchSourceCatalogPageReply(
            libraryID: "lib-b", generation: "gen-4", offset: 100, itemCount: 20, total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: mismatchedLibrary
            ),
            .invalidResponse
        )

        let mismatchedOffset = ResearchSourceCatalogPageReply(
            libraryID: "lib-a", generation: "gen-4", offset: 0, itemCount: 20, total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: mismatchedOffset
            ),
            .invalidResponse
        )

        let emptyNonTerminal = ResearchSourceCatalogPageReply(
            libraryID: "lib-a", generation: "gen-4", offset: 100, itemCount: 0, total: 120
        )
        XCTAssertEqual(
            ResearchResultProjection.validateCatalogPage(
                context: context, expectedOffset: 100, pageLimit: limit, reply: emptyNonTerminal
            ),
            .invalidResponse
        )
    }

    func testFallbackStatusMessagesAreTruthfulAndNeverClaimSourceContextLoaded() {
        let initialLoading = ResearchSourceCatalogPageState(isLoading: true)
        let loadingStatus = ResearchResultProjection.missingSourceCatalogStatus(for: initialLoading)
        XCTAssertEqual(loadingStatus, "Loading source catalog…")
        XCTAssertNotEqual(loadingStatus, "Source context loaded.")

        let pageLoading = ResearchSourceCatalogPageState(
            loadedCount: 200, totalCount: 650, hasLoadedFirstPage: true, isLoading: true
        )
        let pageLoadingStatus = ResearchResultProjection.missingSourceCatalogStatus(for: pageLoading)
        XCTAssertTrue(pageLoadingStatus.contains("200 of 650"))
        XCTAssertNotEqual(pageLoadingStatus, "Source context loaded.")

        let truncated = ResearchSourceCatalogPageState(
            loadedCount: 500, totalCount: 820, hasLoadedFirstPage: true, isLoading: false
        )
        let truncatedStatus = ResearchResultProjection.missingSourceCatalogStatus(for: truncated)
        XCTAssertTrue(truncatedStatus.contains("500 of 820"))
        XCTAssertNotEqual(truncatedStatus, "Source context loaded.")
        XCTAssertEqual(
            ResearchResultProjection.loadMoreCatalogSourcesAccessibilityLabel(loadedCount: 500, totalCount: 820),
            "Load more sources, 500 of 820 loaded"
        )

        let exhausted = ResearchSourceCatalogPageState(
            loadedCount: 120, totalCount: 120, hasLoadedFirstPage: true, isLoading: false
        )
        let exhaustedStatus = ResearchResultProjection.missingSourceCatalogStatus(for: exhausted)
        XCTAssertTrue(exhaustedStatus.contains("not found"))
        XCTAssertTrue(exhaustedStatus.contains("120"))
        XCTAssertNotEqual(exhaustedStatus, "Source context loaded.")

        let empty = ResearchSourceCatalogPageState(
            loadedCount: 0, totalCount: 0, hasLoadedFirstPage: true, isLoading: false
        )
        XCTAssertEqual(
            ResearchResultProjection.missingSourceCatalogStatus(for: empty),
            "No indexed source context is available."
        )

        let generationChanged = ResearchSourceCatalogPageState(
            loadedCount: 100, totalCount: 300, hasLoadedFirstPage: true, failure: .generationChanged
        )
        XCTAssertEqual(
            ResearchResultProjection.missingSourceCatalogStatus(for: generationChanged),
            "Source catalog generation changed; refresh the library."
        )
        XCTAssertFalse(ResearchResultProjection.canLoadMoreCatalogSources(generationChanged))

        let unavailablePartial = ResearchSourceCatalogPageState(
            loadedCount: 100, totalCount: 300, hasLoadedFirstPage: true, failure: .unavailable
        )
        XCTAssertTrue(
            ResearchResultProjection.missingSourceCatalogStatus(for: unavailablePartial).contains("100 of 300")
        )
        XCTAssertTrue(ResearchResultProjection.canLoadMoreCatalogSources(unavailablePartial))
    }
}
