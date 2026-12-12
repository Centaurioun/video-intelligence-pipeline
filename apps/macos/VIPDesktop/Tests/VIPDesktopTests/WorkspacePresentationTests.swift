import XCTest
@testable import VIPDesktop

@MainActor
final class WorkspacePresentationTests: XCTestCase {
    func testDefaultPresentationStartsDiscoveryWithCardsAndInspector() {
        XCTAssertEqual(WorkspacePresentation(), WorkspacePresentation(
            layout: .discovery,
            display: .cards,
            inspectorOpen: true
        ))
    }

    func testLayoutDisplayAndInspectorPreferencesAreIndependent() {
        var presentation = WorkspacePresentation()

        presentation.layout = .gallery
        XCTAssertEqual(presentation.display, .cards)
        XCTAssertTrue(presentation.inspectorOpen)

        presentation.display = .list
        XCTAssertEqual(presentation.layout, .gallery)
        XCTAssertTrue(presentation.inspectorOpen)

        presentation.inspectorOpen = false
        XCTAssertEqual(presentation.layout, .gallery)
        XCTAssertEqual(presentation.display, .list)
    }

    func testPresentationChangesPreserveSearchAndTrustContext() throws {
        let model = DiscoveryModel()
        model.query = "person turning"
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-1","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"opaque-point-1","rank":7,"score":0.61,"point_key":"point-1","source_revision_id":"revision-1","occurrence_id":"occurrence-1","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
        model.applySearchResponse(response, forMode: .dense, settings: model.startupSettings)
        let candidate = try XCTUnwrap(model.candidates.first)
        model.selectedCandidate = candidate
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: #"{"collection_id":"collection-1","title":"Saved","created_at":"2026-01-01T00:00:00Z","updated_at":"2026-01-01T00:00:00Z"}"#.data(using: .utf8)!)

        let priorQuery = model.query
        let priorSettings = model.startupSettings
        let priorMode = model.retrievalMode
        let priorSection = model.section
        let priorStatus = model.status
        let priorSelectedCandidate = model.selectedCandidate?.candidate_ref
        let priorRawRank = model.selectedCandidate?.rank
        let priorCollection = model.selectedCollection?.collection_id
        let priorLibraryPage = model.libraryPage
        let priorSources = model.sources

        model.workspacePresentation.layout = .research
        model.workspacePresentation.display = .list
        model.workspacePresentation.inspectorOpen = false

        XCTAssertEqual(model.query, priorQuery)
        XCTAssertEqual(model.startupSettings, priorSettings)
        XCTAssertEqual(model.retrievalMode, priorMode)
        XCTAssertEqual(model.section, priorSection)
        XCTAssertEqual(model.status, priorStatus)
        XCTAssertEqual(model.selectedCandidate?.candidate_ref, priorSelectedCandidate)
        XCTAssertEqual(model.selectedCandidate?.rank, priorRawRank)
        XCTAssertEqual(model.selectedCollection?.collection_id, priorCollection)
        XCTAssertEqual(model.libraryPage, priorLibraryPage)
        XCTAssertEqual(model.sources.map(\.id), priorSources.map(\.id))
        XCTAssertFalse(model.isWorking)
    }

    func testStartupSettingsChangeClearsStaleLibraryStatus() {
        let model = DiscoveryModel()
        model.status = "151 manifest sources · browse does not run semantic search"

        model.manifestPath = "/tmp/updated-manifest.json"

        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("configuration changed"))
        XCTAssertFalse(model.status.contains("151"))
        XCTAssertEqual(model.libraryPage, .initial)
        XCTAssertTrue(model.sources.isEmpty)
    }
}
