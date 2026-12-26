import XCTest
@testable import VIPDesktop

final class PersonalSourceCatalogPreviewSampleTests: XCTestCase {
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
