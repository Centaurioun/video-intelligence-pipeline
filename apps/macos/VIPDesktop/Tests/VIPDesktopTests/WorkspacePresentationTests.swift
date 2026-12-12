import XCTest
import AppKit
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

    func testDestinationTitlesAndEntryActionsMapToExistingSections() {
        XCTAssertEqual(WorkspaceSection.library.navigationTitle, "Library")
        XCTAssertEqual(WorkspaceSection.library.entryAction, .loadLibrary)
        XCTAssertEqual(WorkspaceSection.search.navigationTitle, "Discover")
        XCTAssertEqual(WorkspaceSection.search.entryAction, .none)
        XCTAssertEqual(WorkspaceSection.collections.navigationTitle, "Collections")
        XCTAssertEqual(WorkspaceSection.collections.entryAction, .loadCollections)
        XCTAssertEqual(WorkspaceSection.indexManager.navigationTitle, "Index & System")
        XCTAssertEqual(WorkspaceSection.indexManager.entryAction, .loadIndexStatus)
        XCTAssertEqual(WorkspaceSection.settings.navigationTitle, "Settings")
        XCTAssertEqual(WorkspaceSection.settings.entryAction, .none)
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
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-1","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"opaque-point-1","rank":7,"score":0.61,"point_key":"point-1","source_revision_id":"revision-1","occurrence_id":"occurrence-1","location_kind":"POINT","evidence_class":"MATCHED"},{"candidate_ref":"opaque-point-2","rank":12,"score":0.37,"point_key":"point-2","source_revision_id":"revision-2","occurrence_id":"occurrence-2","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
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
        let priorOrderedReferences = model.candidates.compactMap(\.candidate_ref)
        let priorRawRanks = model.candidates.compactMap(\.rank)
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
        XCTAssertEqual(priorOrderedReferences, ["opaque-point-1", "opaque-point-2"])
        XCTAssertEqual(model.candidates.compactMap(\.candidate_ref), priorOrderedReferences)
        XCTAssertEqual(model.candidates.compactMap(\.rank), priorRawRanks)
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

    func testPaneWidthRespectsPresetsAndInspectorState() {
        XCTAssertEqual(WorkspacePresentation(layout: .gallery).leadingPaneWidth(availableWidth: 1280), 870.4, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .discovery).leadingPaneWidth(availableWidth: 1280), 704, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .research).leadingPaneWidth(availableWidth: 1280), 460.8, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .research).leadingPaneWidth(availableWidth: 900), 324, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .gallery).leadingPaneWidth(availableWidth: 900), 580, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(inspectorOpen: false).leadingPaneWidth(availableWidth: 1280), 1280, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .research).leadingPaneWidth(availableWidth: 639), 319.5, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation().leadingPaneWidth(availableWidth: 0), 0)
        XCTAssertEqual(WorkspacePresentation().leadingPaneWidth(availableWidth: -10), 0)
        XCTAssertEqual(WorkspacePresentation().leadingPaneWidth(availableWidth: .infinity), 0)
        XCTAssertEqual(WorkspacePresentation().leadingPaneWidth(availableWidth: .nan), 0)
    }

    func testPresentationSwitchesPreserveSourcePageAndSelection() throws {
        let model = DiscoveryModel()
        let source = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"occurrence-1","occurrence_identity_state":"VERIFIED","revision_id":"revision-1","source_sha256":"abc","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"generation-1","semantic_space_id":"space-1","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        model.selectedSource = source
        let priorPage = model.libraryPage
        let priorSourceIDs = model.sources.map(\.id)

        model.workspacePresentation.layout = .gallery
        model.workspacePresentation.display = .list
        model.workspacePresentation.inspectorOpen = false

        XCTAssertEqual(model.libraryPage, priorPage)
        XCTAssertEqual(model.sources.map(\.id), priorSourceIDs)
        XCTAssertEqual(model.selectedSource?.id, "occurrence-1")
        XCTAssertFalse(model.isWorking)
    }

    func testChangingSelectedSourceClearsPreviousCachedPreviewWithoutFetching() throws {
        let model = DiscoveryModel()
        let firstSource = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"occurrence-a","occurrence_identity_state":"VERIFIED","revision_id":"revision-a","source_sha256":"abc","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"generation-a","semantic_space_id":"space-a","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        let secondSource = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"occurrence-b","occurrence_identity_state":"VERIFIED","revision_id":"revision-b","source_sha256":"def","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"generation-b","semantic_space_id":"space-b","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        let preview = NSImage(size: NSSize(width: 1, height: 1))
        model.selectedSource = firstSource
        model.libraryPreviewImage = preview
        model.libraryPreviewStatus = "Cached preview for revision-a."

        model.selectLibrarySource(firstSource)

        XCTAssertTrue(model.libraryPreviewImage === preview)
        XCTAssertEqual(model.libraryPreviewStatus, "Cached preview for revision-a.")

        model.selectLibrarySource(secondSource)

        XCTAssertEqual(model.selectedSource?.id, "occurrence-b")
        XCTAssertNil(model.libraryPreviewImage)
        XCTAssertEqual(
            model.libraryPreviewStatus,
            LibraryPagePresentation<BridgeSource, NSImage>.initialPreviewStatus
        )
        XCTAssertFalse(model.isWorking)
    }

    func testVideoWindowSelectionSurvivesPresentationSwitches() throws {
        let model = DiscoveryModel()
        model.retrievalMode = .video
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-window","status":"OK","result":{"status":"VIDEO","hits":[{"rank":12,"score":0.42,"representation_kind":"VIDEO_WINDOW","generation_id":"generation-1","revision_id":"revision-1","video_space_id":"space-1","vector_row_id":4,"expected_ordinal":7,"window_fingerprint":"opaque-window-1","source_sha256":"abc","stream_index":2,"start_pts":1000,"end_pts_exclusive":2000,"timebase_num":1,"timebase_den":90000,"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!)
        model.applySearchResponse(response, forMode: .video, settings: model.startupSettings)
        model.selectedVideoHit = try XCTUnwrap(model.videoHits.first)
        let priorID = model.selectedVideoHit?.id
        let priorRank = model.selectedVideoHit?.rank
        let priorWindow = model.selectedVideoHit?.window_fingerprint

        model.workspacePresentation.layout = .research
        model.workspacePresentation.display = .cards
        model.workspacePresentation.inspectorOpen = false

        XCTAssertEqual(model.retrievalMode, .video)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertEqual(model.videoHits.map(\.rank), [12])
        XCTAssertEqual(model.selectedVideoHit?.id, priorID)
        XCTAssertEqual(model.selectedVideoHit?.rank, priorRank)
        XCTAssertEqual(model.selectedVideoHit?.window_fingerprint, priorWindow)
        XCTAssertFalse(model.isWorking)
    }
}
