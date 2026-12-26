import XCTest
@testable import VIPDesktop

final class PersonalSourceSampleSelectionTests: XCTestCase {
    func testSelectionIsBoundToSourceOccurrenceRevisionAndWindow() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        XCTAssertTrue(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-b"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-b",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-2", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-2", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
    }

    func testChangingSourceClearsSelectionButSameSourceDoesNot() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.selectSource(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNotNil(selection.windowFingerprint)

        selection.selectSource(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-b", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
    }

    func testChangingLibraryOrGenerationClearsSelection() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.selectSource(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
        selection.select(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")
        selection.selectSource(libraryID: "library-b", generation: "gen-2", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
    }

    func testResetClearsSelection() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.reset()

        XCTAssertNil(selection.windowFingerprint)
    }

    func testSelectedWindowRequiresNextPageOnlyForTheExactSourceAndGeneration() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-34")

        XCTAssertTrue(selection.needsWindowPage(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", loadedWindowFingerprints: Set((1...32).map { "window-\($0)" }),
            loadedCount: 32, totalCount: 34))
        XCTAssertFalse(selection.needsWindowPage(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-b",
            sourceRevisionID: "rev-1", loadedWindowFingerprints: Set((1...32).map { "window-\($0)" }),
            loadedCount: 32, totalCount: 34))
        XCTAssertFalse(selection.needsWindowPage(libraryID: "library-a", generation: "gen-2", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", loadedWindowFingerprints: Set((1...32).map { "window-\($0)" }),
            loadedCount: 32, totalCount: 34))
        XCTAssertFalse(selection.needsWindowPage(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", loadedWindowFingerprints: Set((1...34).map { "window-\($0)" }),
            loadedCount: 34, totalCount: 34))
    }

    func testRequestContextRejectsCancelledOrReplacedLibraryGenerationAndSource() {
        let base = PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a", generation: "gen-1",
            occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertTrue(base.isCurrent(base, taskCancelled: false))
        XCTAssertTrue(base.acceptsCatalogGeneration("gen-1"))
        XCTAssertFalse(base.acceptsCatalogGeneration("gen-2"),
            "A catalog page from a different published generation must be rejected.")
        XCTAssertFalse(base.acceptsCatalogGeneration(nil),
            "A catalog page without a published-generation identity must be rejected.")
        XCTAssertFalse(base.isCurrent(base, taskCancelled: true))
        XCTAssertFalse(base.isCurrent(PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a",
            generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1"), taskCancelled: false),
            "A response from a previous inspector lifetime must not be accepted after reopening the same source.")
        XCTAssertFalse(base.isCurrent(PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-b",
            generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1"), taskCancelled: false))
        XCTAssertFalse(base.isCurrent(PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a",
            generation: "gen-2", occurrenceID: "occ-a", sourceRevisionID: "rev-1"), taskCancelled: false))
        XCTAssertFalse(base.isCurrent(PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a",
            generation: "gen-1", occurrenceID: "occ-b", sourceRevisionID: "rev-1"), taskCancelled: false))
        XCTAssertFalse(base.isCurrent(PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a",
            generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-2"), taskCancelled: false))
    }

    private func decodeCatalogSource(occurrenceID: String, previewSampleJSON: String? = nil) throws -> ManagedLibraryReply.CatalogSource {
        let extra = previewSampleJSON.map { ",\"preview_sample\":\($0)" } ?? ""
        let json = "{\"occurrence_id\":\"\(occurrenceID)\",\"source_revision_id\":\"rev-1\",\"relative_path\":\"clip.mp4\",\"index_state\":\"INDEXED\"\(extra)}"
        return try JSONDecoder().decode(ManagedLibraryReply.CatalogSource.self, from: Data(json.utf8))
    }

    private func makeRequestContext(generation: String) -> PersonalSourceRequestContext {
        PersonalSourceRequestContext(requestID: UUID(), libraryID: "library-a", generation: generation, occurrenceID: "occ-a", sourceRevisionID: "rev-1")
    }

    func testBatchedCatalogPreviewSampleUsedInCardsModeAndRejectedWhenStaleOrCancelled() throws {
        let sampleJSON = #"{"window_fingerprint":"wf-first","expected_ordinal":0,"stream_index":0,"start_pts":10,"end_pts_exclusive":40,"timebase_num":1,"timebase_den":30}"#
        let withSample = try decodeCatalogSource(occurrenceID: "occ-a", previewSampleJSON: sampleJSON)
        let legacyWithoutSample = try decodeCatalogSource(occurrenceID: "occ-b")

        XCTAssertEqual(withSample.preview_sample?.window_fingerprint, "wf-first")
        XCTAssertNil(legacyWithoutSample.preview_sample)

        let current = makeRequestContext(generation: "gen-1")
        let newerGen = makeRequestContext(generation: "gen-2")

        // Cards mode uses embedded sample without a per-card RPC; non-card, stale, or cancelled cases reject it
        let cases: [(WorkspaceDisplay, PersonalSourceRequestContext, Bool, String?)] = [
            (.cards, current, false, "wf-first"),
            (.filmstrip, current, false, nil),
            (.contactSheet, current, false, nil),
            (.cards, newerGen, false, nil),
            (.cards, current, true, nil),
        ]
        for (display, activeContext, cancelled, expectedFingerprint) in cases {
            let resolved = PersonalSourceCatalogProjection.embeddedCardSample(
                for: withSample, display: display, context: current,
                currentContext: activeContext, taskCancelled: cancelled
            )
            XCTAssertEqual(resolved?.window_fingerprint, expectedFingerprint)
        }
    }
}
