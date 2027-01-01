import XCTest
import AppKit
@testable import VIPDesktop

@MainActor
final class WorkspacePresentationTests: XCTestCase {
    func testBrowsingPresetsRetainAppearanceAndCanBeCustomized() {
        var view = WorkspacePresentation(appearance: .dark)
        view.applyPreset(.gallery)
        XCTAssertEqual(view.display, .cards)
        XCTAssertFalse(view.inspectorOpen)
        view.applyPreset(.research)
        XCTAssertEqual(view.display, .filmstrip)
        XCTAssertTrue(view.inspectorOpen)
        XCTAssertEqual(view.appearance, .dark)
        view.display = .list
        XCTAssertEqual(view.layout, .research)
        view.applyPreset(.discovery)
        XCTAssertEqual(view, WorkspacePresentation(appearance: .dark))
    }

    func testLibraryPageFilterMatchesOnlyIdentityAndAvailabilityAndCanClear() {
        let first = BridgeSource(occurrence_id: "Occurrence-A", occurrence_identity_state: "VERIFIED", revision_id: "revision-A", source_sha256: "digest-A", stream_index: 0, source_availability: "AVAILABLE", index_evidence_state: "READY", generation_id: nil, semantic_space_id: nil, preview_availability: "AVAILABLE", playback_state: "NOT_REQUESTED")
        let second = BridgeSource(occurrence_id: "Occurrence-B", occurrence_identity_state: "UNKNOWN", revision_id: "revision-B", source_sha256: "digest-B", stream_index: 1, source_availability: "MISSING", index_evidence_state: "NOT_OBSERVED", generation_id: nil, semantic_space_id: nil, preview_availability: "NOT_OBSERVED", playback_state: "NOT_REQUESTED")
        let filter = LibraryPageFilter(text: "  REVISION-a ", sourceAvailability: "AVAILABLE", indexEvidenceState: "READY", contactSheetAvailability: "AVAILABLE")

        XCTAssertTrue(filter.matches(first))
        XCTAssertFalse(filter.matches(second))
        XCTAssertFalse(LibraryPageFilter(text: "semantic title").matches(first))
        XCTAssertTrue(LibraryPageFilter().isEmpty)
    }

    func testLibraryCatalogFilterStateTracksDraftAndAppliedIndependently() {
        var state = LibraryCatalogFilterState()
        XCTAssertTrue(state.draft.isEmpty)
        XCTAssertTrue(state.applied.isEmpty)
        XCTAssertFalse(state.canClear)

        state.draft = LibraryPageFilter(text: "clip-7", sourceAvailability: "PRESENT")
        XCTAssertFalse(state.draft.isEmpty)
        XCTAssertTrue(state.applied.isEmpty)
        XCTAssertTrue(state.canClear)

        state.draft = LibraryPageFilter()
        state.applied = LibraryPageFilter(indexEvidenceState: "INDEXED")
        XCTAssertTrue(state.draft.isEmpty)
        XCTAssertFalse(state.applied.isEmpty)
        XCTAssertTrue(state.canClear)

        state.applied = LibraryPageFilter()
        XCTAssertFalse(state.canClear)
    }

    func testStartupSettingsChangeResetsLibraryCatalogFilterState() {
        let model = DiscoveryModel()
        let draft = LibraryPageFilter(text: "draft-clip", sourceAvailability: "PRESENT")
        let applied = LibraryPageFilter(text: "applied-clip", indexEvidenceState: "INDEXED")
        model.libraryCatalogFilterState = LibraryCatalogFilterState(draft: draft, applied: applied)
        XCTAssertEqual(model.libraryCatalogFilter, applied)
        XCTAssertTrue(model.libraryCatalogFilterState.canClear)

        model.manifestPath = "/tmp/updated-catalog-manifest.json"

        XCTAssertEqual(model.libraryCatalogFilterState, LibraryCatalogFilterState())
        XCTAssertEqual(model.libraryCatalogFilter, LibraryPageFilter())
        XCTAssertFalse(model.libraryCatalogFilterState.canClear)
    }

    func testPersonalSourceMetadataFilterUsesOnlyPathAndIndexState() {
        XCTAssertTrue(PersonalSourceCatalogProjection.matches(
            relativePath: "Studio/Rehearsal A.mp4", indexState: "INDEXED", query: "rehearsal", scope: .all))
        XCTAssertTrue(PersonalSourceCatalogProjection.matches(
            relativePath: "Studio/Rehearsal A.mp4", indexState: "INDEXED", query: "", scope: .indexed))
        XCTAssertTrue(PersonalSourceCatalogProjection.matches(
            relativePath: "Archive/Transfer.mov", indexState: "EXCLUDED", query: "transfer", scope: .notIndexed))
        XCTAssertFalse(PersonalSourceCatalogProjection.matches(
            relativePath: "Studio/Rehearsal A.mp4", indexState: "INDEXED", query: "orchestra", scope: .all))
        XCTAssertFalse(PersonalSourceCatalogProjection.matches(
            relativePath: "Studio/Rehearsal A.mp4", indexState: "INDEXED", query: "rehearsal", scope: .notIndexed))
        XCTAssertEqual(PersonalSourceCatalogProjection.noMatchMessage(loadedCount: 50, totalCount: 60),
                       "No loaded sources match. Load more sources to continue searching.")
        XCTAssertEqual(PersonalSourceCatalogProjection.noMatchMessage(loadedCount: 60, totalCount: 60),
                       "No sources match this filter.")
        XCTAssertTrue(PersonalSourceCatalogProjection.canPreview(indexState: "INDEXED"))
        XCTAssertFalse(PersonalSourceCatalogProjection.canPreview(indexState: "EXCLUDED"))
        XCTAssertEqual(PersonalSourceCatalogProjection.inspectorStatus(indexState: "EXCLUDED"),
                       "EXCLUDED · cached windows unavailable")
    }

    func testResearchCandidateLocalEvidenceIsLimitedToSelectedSourceOccurrence() {
        let selected = ManagedLibraryReply.Hit(occurrence_id: "occ-A", window_fingerprint: "window-A",
            score: 0.9, stream_index: 0, start_pts: 0, end_pts_exclusive: 10, timebase_num: 1, timebase_den: 24,
            source_revision_id: nil, relative_path: nil)
        let sameSource = ManagedLibraryReply.Hit(occurrence_id: "occ-A", window_fingerprint: "window-B",
            score: 0.8, stream_index: 0, start_pts: 10, end_pts_exclusive: 20, timebase_num: 1, timebase_den: 24,
            source_revision_id: nil, relative_path: nil)
        let otherSource = ManagedLibraryReply.Hit(occurrence_id: "occ-B", window_fingerprint: "window-C",
            score: 0.7, stream_index: 0, start_pts: 0, end_pts_exclusive: 10, timebase_num: 1, timebase_den: 24,
            source_revision_id: nil, relative_path: nil)

        XCTAssertEqual(ResearchResultProjection.candidateLocalHits([selected, sameSource, otherSource],
            selectedOccurrenceID: "occ-A").map(\.window_fingerprint), ["window-A", "window-B"])
        XCTAssertTrue(ResearchResultProjection.candidateLocalHits([selected, sameSource, otherSource],
            selectedOccurrenceID: "missing").isEmpty)
        let source = ManagedLibraryReply.CatalogSource(occurrence_id: "occ-A", source_revision_id: "rev-A",
            relative_path: "Portrait.mp4", index_state: "INDEXED")
        let pinnedHit = ManagedLibraryReply.Hit(occurrence_id: "occ-A", window_fingerprint: "window-A",
            score: 0.9, stream_index: 0, start_pts: 0, end_pts_exclusive: 10, timebase_num: 1, timebase_den: 24,
            source_revision_id: "rev-A", relative_path: nil)
        let staleHit = ManagedLibraryReply.Hit(occurrence_id: "occ-A", window_fingerprint: "window-A",
            score: 0.9, stream_index: 0, start_pts: 0, end_pts_exclusive: 10, timebase_num: 1, timebase_den: 24,
            source_revision_id: "rev-old", relative_path: nil)
        XCTAssertEqual(ResearchResultProjection.sourceContext(in: [source], for: pinnedHit)?.relative_path, "Portrait.mp4")
        XCTAssertNil(ResearchResultProjection.sourceContext(in: [source], for: staleHit))
    }

    func testSettingsCoverageLabelsSampledWindowsAndFailsClosedOnInvalidCounts() {
        XCTAssertEqual(PersonalSettingsProjection.coverage("COMPLETE", completed: 77, total: 77),
                       "COMPLETE · 77 of 77 sampled windows")
        XCTAssertEqual(PersonalSettingsProjection.coverage(nil, completed: nil, total: nil),
                       "Select a registered library to see index coverage.")
        XCTAssertEqual(PersonalSettingsProjection.coverage("PARTIAL", completed: 4, total: 3),
                       "PARTIAL · sampled-window counts unavailable")
    }

    func testLibraryPreviewMetadataRequiresCompleteHonestContract() {
        func metadata(_ requestedKind: String = "CONTACT_SHEET", _ responseKind: String? = "CONTACT_SHEET", envelope: String? = "OK", result: String? = "OK", availability: String? = "AVAILABLE", layout: String? = "3x2", frames: Int? = 6, offsets: [Double]? = [0, 1, 2, 3, 4, 5], timing: String? = "REQUESTED_OFFSETS_NOT_NATIVE_PTS") -> LibraryPreviewMetadata? {
            LibraryPreviewMetadata.accepted(envelopeStatus: envelope, resultStatus: result, availability: availability, requestedKind: requestedKind, responseKind: responseKind, streamIndex: 0, layout: layout, frameCount: frames, offsets: offsets, timingBasis: timing)
        }
        XCTAssertNotNil(metadata())
        XCTAssertNil(metadata(envelope: "ERROR"))
        XCTAssertNil(metadata(result: nil))
        XCTAssertNil(metadata(availability: "UNAVAILABLE"))
        XCTAssertNil(metadata("FILMSTRIP", "CONTACT_SHEET", layout: "6x1"))
        XCTAssertNil(metadata("FILMSTRIP", "FILMSTRIP", layout: "3x2"))
        XCTAssertNotNil(metadata("FILMSTRIP", "FILMSTRIP", layout: "6x1"))
        XCTAssertNil(metadata(frames: 5))
        XCTAssertNil(metadata(offsets: [0, 1]))
        XCTAssertNil(metadata(offsets: [0, 1, 2, 3, 4, .infinity]))
        XCTAssertNil(metadata(timing: "NATIVE_PTS"))
    }

    func testAcceptedPreviewRetainsMetadataWithImageAndClearsBothOnSelectionChange() {
        let source = LibrarySourcePresentationIdentity(occurrenceID: "occurrence", occurrenceIdentityState: "VERIFIED", revisionID: "revision", sourceSHA256: "digest", streamIndex: 0)
        let metadata = LibraryPreviewMetadata(kind: "CONTACT_SHEET", streamIndex: 0, layout: "3x2", requestedOffsets: [0, 1, 2, 3, 4, 5], timingBasis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        var presentation = LibraryPreviewPresentation<String>()
        let context = UUID()
        let request = presentation.beginRequest(for: source, startupContextID: context, kind: "CONTACT_SHEET")

        XCTAssertTrue(presentation.applyResponse(request, selectedIdentity: source, startupContextID: context, responseKind: "CONTACT_SHEET", responseStreamIndex: 0, metadata: metadata, preview: "image", status: "Admitted"))
        XCTAssertEqual(presentation.preview, "image")
        XCTAssertEqual(presentation.metadata, metadata)
        presentation.select(LibrarySourcePresentationIdentity(occurrenceID: "other", occurrenceIdentityState: "VERIFIED", revisionID: "revision", sourceSHA256: "digest", streamIndex: 0))
        XCTAssertNil(presentation.preview)
        XCTAssertNil(presentation.metadata)
    }

    func testLibraryPreviewRetainsSameIdentityAndInvalidatesEveryIdentityComponent() {
        let source = LibrarySourcePresentationIdentity(
            occurrenceID: "occurrence-1", occurrenceIdentityState: "VERIFIED",
            revisionID: "revision-1", sourceSHA256: "digest-1", streamIndex: 0
        )
        var presentation = LibraryPreviewPresentation<String>()
        presentation.select(source)
        presentation.setPreview("cached", status: "Admitted preview")

        presentation.select(source)

        XCTAssertEqual(presentation.preview, "cached")
        XCTAssertEqual(presentation.previewStatus, "Admitted preview")

        let changed = [
            LibrarySourcePresentationIdentity(occurrenceID: "occurrence-2", occurrenceIdentityState: "VERIFIED", revisionID: "revision-1", sourceSHA256: "digest-1", streamIndex: 0),
            LibrarySourcePresentationIdentity(occurrenceID: "occurrence-1", occurrenceIdentityState: "VERIFIED", revisionID: "revision-2", sourceSHA256: "digest-1", streamIndex: 0),
            LibrarySourcePresentationIdentity(occurrenceID: "occurrence-1", occurrenceIdentityState: "VERIFIED", revisionID: "revision-1", sourceSHA256: "digest-2", streamIndex: 0),
            LibrarySourcePresentationIdentity(occurrenceID: "occurrence-1", occurrenceIdentityState: "VERIFIED", revisionID: "revision-1", sourceSHA256: "digest-1", streamIndex: 1),
            LibrarySourcePresentationIdentity(occurrenceID: "occurrence-1", occurrenceIdentityState: "NOT_OBSERVED", revisionID: "revision-1", sourceSHA256: "digest-1", streamIndex: 0)
        ]
        for identity in changed {
            presentation.select(source)
            presentation.setPreview("cached", status: "Admitted preview")
            presentation.select(identity)
            XCTAssertNil(presentation.preview)
            XCTAssertEqual(presentation.previewStatus, LibraryPreviewPresentation<String>.initialStatus)
        }
    }

    func testLatePreviewResponseRequiresActiveRequestSourceAndStartupContext() {
        let sourceA = LibrarySourcePresentationIdentity(occurrenceID: "a", occurrenceIdentityState: "VERIFIED", revisionID: "r1", sourceSHA256: "d1", streamIndex: 0)
        let sourceB = LibrarySourcePresentationIdentity(occurrenceID: "b", occurrenceIdentityState: "VERIFIED", revisionID: "r2", sourceSHA256: "d2", streamIndex: 1)
        let contextA = UUID()
        let contextB = UUID()
        let metadata = LibraryPreviewMetadata(kind: "CONTACT_SHEET", streamIndex: 0, layout: "3x2", requestedOffsets: [0, 1, 2, 3, 4, 5], timingBasis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        var presentation = LibraryPreviewPresentation<String>()
        let request = presentation.beginRequest(for: sourceA, startupContextID: contextA, kind: "CONTACT_SHEET")

        XCTAssertTrue(presentation.applyResponse(
            request, selectedIdentity: sourceA, startupContextID: contextA, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, metadata: metadata, preview: "accepted", status: "Admitted"
        ))
        let staleRequest = presentation.beginRequest(for: sourceA, startupContextID: contextA, kind: "CONTACT_SHEET")
        presentation.select(sourceB)
        presentation.select(sourceA) // Returning to A does not revive its old request.
        let currentRequest = presentation.beginRequest(for: sourceA, startupContextID: contextA, kind: "CONTACT_SHEET")
        XCTAssertTrue(presentation.applyResponse(
            currentRequest, selectedIdentity: sourceA, startupContextID: contextA, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, metadata: metadata, preview: "current", status: "current"
        ))
        XCTAssertFalse(presentation.applyResponse(
            staleRequest, selectedIdentity: sourceA, startupContextID: contextA, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, preview: "stale", status: "stale"
        ))
        XCTAssertEqual(presentation.preview, "current")
        XCTAssertEqual(presentation.previewStatus, "current")
        XCTAssertEqual(presentation.metadata, metadata)

        let changedContextRequest = presentation.beginRequest(for: sourceA, startupContextID: contextA, kind: "CONTACT_SHEET")
        XCTAssertFalse(presentation.applyResponse(
            changedContextRequest, selectedIdentity: sourceA, startupContextID: contextB, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, preview: "old-context", status: "stale"
        ))
        XCTAssertFalse(presentation.applyResponse(
            changedContextRequest, selectedIdentity: sourceB, startupContextID: contextA, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, preview: "wrong-source", status: "stale"
        ))
        presentation.invalidateForStartupContextChange()
        presentation.select(sourceA) // Returning to A and its old settings still cannot revive the request.
        let newContextRequest = presentation.beginRequest(for: sourceA, startupContextID: contextB, kind: "CONTACT_SHEET")
        XCTAssertTrue(presentation.applyResponse(
            newContextRequest, selectedIdentity: sourceA, startupContextID: contextB, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, metadata: metadata, preview: "new-context-preview", status: "new context"
        ))
        XCTAssertFalse(presentation.applyResponse(
            changedContextRequest, selectedIdentity: sourceA, startupContextID: contextA, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 0, preview: "context-returned", status: "stale"
        ))
        XCTAssertEqual(presentation.preview, "new-context-preview")

        let streamMismatch = presentation.beginRequest(for: sourceA, startupContextID: contextB, kind: "CONTACT_SHEET")
        XCTAssertTrue(presentation.applyResponse(
            streamMismatch, selectedIdentity: sourceA, startupContextID: contextB, responseKind: "CONTACT_SHEET",
            responseStreamIndex: 9, preview: "wrong-stream", status: "stale"
        ))
        XCTAssertNil(presentation.preview)
        XCTAssertNil(presentation.activeRequest)
        XCTAssertEqual(presentation.previewStatus, "Cached preview unavailable for this revision.")
    }

    func testCurrentPreviewResponseMustMatchKindStreamImageAndMetadata() {
        let source = LibrarySourcePresentationIdentity(occurrenceID: "a", occurrenceIdentityState: "VERIFIED", revisionID: "r1", sourceSHA256: "d1", streamIndex: 2)
        let context = UUID()
        let metadata = LibraryPreviewMetadata(kind: "FILMSTRIP", streamIndex: 2, layout: "6x1", requestedOffsets: [0, 1, 2, 3, 4, 5], timingBasis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        var presentation = LibraryPreviewPresentation<String>()

        let accepted = presentation.beginRequest(for: source, startupContextID: context, kind: "FILMSTRIP")
        presentation.markLoading(kind: accepted.kind)
        XCTAssertTrue(presentation.applyResponse(
            accepted, selectedIdentity: source, startupContextID: context,
            responseKind: "FILMSTRIP", responseStreamIndex: 2, metadata: metadata,
            preview: "image", status: "Admitted"
        ))
        XCTAssertEqual(presentation.preview, "image")
        XCTAssertEqual(presentation.metadata, metadata)

        let mismatches: [(String?, Int?, LibraryPreviewMetadata?, String?)] = [
            ("CONTACT_SHEET", 2, metadata, "wrong kind"),
            ("FILMSTRIP", 3, metadata, "wrong stream"),
            ("FILMSTRIP", 2, nil, nil),
            ("FILMSTRIP", 2, LibraryPreviewMetadata(kind: "CONTACT_SHEET", streamIndex: 2, layout: "3x2", requestedOffsets: [0, 1, 2, 3, 4, 5], timingBasis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS"), "wrong metadata")
        ]
        for (kind, stream, responseMetadata, image) in mismatches {
            let request = presentation.beginRequest(for: source, startupContextID: context, kind: "FILMSTRIP")
            presentation.markLoading(kind: request.kind)
            XCTAssertTrue(presentation.applyResponse(
                request, selectedIdentity: source, startupContextID: context,
                responseKind: kind, responseStreamIndex: stream, metadata: responseMetadata,
                preview: image, status: "must not be presented"
            ))
            XCTAssertNil(presentation.preview)
            XCTAssertNil(presentation.metadata)
            XCTAssertNil(presentation.activeRequest)
            XCTAssertEqual(presentation.previewStatus, "Cached preview unavailable for this revision.")
        }
    }

    func testPlaybackPresentationIsBoundToSourceAndWorkspace() {
        let source = LibrarySourcePresentationIdentity(occurrenceID: "a", occurrenceIdentityState: "VERIFIED", revisionID: "r1", sourceSHA256: "d1", streamIndex: 0)
        let libraryOwner = PlaybackPresentationOwner.library(source)
        let otherSource = PlaybackPresentationOwner.library(
            LibrarySourcePresentationIdentity(occurrenceID: "b", occurrenceIdentityState: "VERIFIED", revisionID: "r1", sourceSHA256: "d1", streamIndex: 0)
        )
        let candidateOwner = PlaybackPresentationOwner.candidate("candidate-ref")

        XCTAssertTrue(libraryOwner.owns(libraryOwner))
        XCTAssertFalse(libraryOwner.owns(otherSource))
        XCTAssertFalse(libraryOwner.owns(candidateOwner))
    }

    func testWorkspacePreferenceStoreRoundTripsOnlyValidatedUISettings() throws {
        let suite = "WorkspacePreferenceStoreTests-\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = WorkspacePreferenceStore(defaults: defaults)
        let expected = WorkspacePresentation(layout: .gallery, display: .filmstrip, inspectorOpen: false,
                                             appearance: .dark, density: .compact)

        store.save(expected)

        XCTAssertEqual(store.load(), expected)
        let data = try XCTUnwrap(defaults.data(forKey: WorkspacePreferenceStore.key))
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertEqual(Set(object.keys), ["version", "appearance", "layout", "display", "density", "inspectorOpen"])
    }

    func testWorkspacePreferenceStoreDefaultsMalformedAndUnknownVersionData() throws {
        let suite = "WorkspacePreferenceStoreInvalidTests-\(UUID().uuidString)"
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let store = WorkspacePreferenceStore(defaults: defaults)
        let defaultPresentation = WorkspacePresentation()

        defaults.set(Data(repeating: 0x41, count: 513), forKey: WorkspacePreferenceStore.key)
        XCTAssertEqual(store.load(), defaultPresentation)
        defaults.set(Data("{invalid".utf8), forKey: WorkspacePreferenceStore.key)
        XCTAssertEqual(store.load(), defaultPresentation)
        defaults.set(try JSONSerialization.data(withJSONObject: [
            "version": 2, "appearance": "Dark", "layout": "Gallery", "display": "List",
            "density": "Compact", "inspectorOpen": false,
        ]), forKey: WorkspacePreferenceStore.key)
        XCTAssertEqual(store.load(), defaultPresentation)
        defaults.set(try JSONSerialization.data(withJSONObject: [
            "version": 1, "appearance": "Dark", "layout": "Gallery", "display": "List",
            "density": "Compact", "inspectorOpen": false, "startup_authorization": "/private/session.json",
        ]), forKey: WorkspacePreferenceStore.key)
        XCTAssertEqual(store.load(), defaultPresentation, "Unknown fields must not admit session or authority data.")
    }

    func testBusyStateBlocksIdentityChangesButAllowsPresentationPreferences() throws {
        XCTAssertFalse(WorkspaceInteractionPolicy.canChangeIdentity(isWorking: true))
        XCTAssertTrue(WorkspaceInteractionPolicy.canChangeIdentity(isWorking: false))
        let model = DiscoveryModel()
        let source = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"a","occurrence_identity_state":"VERIFIED","revision_id":"r1","source_sha256":"d1","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"g1","semantic_space_id":"s1","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        model.isWorking = true
        model.navigate(to: .library)
        model.selectLibrarySource(source)
        model.workspacePresentation.layout = .research

        XCTAssertEqual(model.section, .search)
        XCTAssertNil(model.selectedSource)
        XCTAssertEqual(model.workspacePresentation.layout, .research)
    }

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

    func testSearchAcceptanceUsesCapturedSubmissionAndReportsSubmittedQueryOrigin() throws {
        let model = DiscoveryModel()
        model.query = "  dancer turning  "
        let submission = try XCTUnwrap(model.beginSearchSubmission())
        model.query = "editable draft changed after submit"

        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-search","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"opaque-point-1","rank":7,"score":0.61,"point_key":"point-1","source_revision_id":"revision-1","occurrence_id":"occurrence-1","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
        XCTAssertTrue(model.applySearchResponse(response, submission: submission, settings: model.startupSettings))

        XCTAssertEqual(model.discoveryQueryPresentation.accepted, submission)
        XCTAssertEqual(model.discoveryQueryPresentation.accepted?.query, "  dancer turning  ")
        XCTAssertEqual(model.query, "editable draft changed after submit")
        XCTAssertEqual(model.resultOrigin, .submittedQuery(submission))
        XCTAssertEqual(model.candidates.map(\.rank), [7])
        XCTAssertFalse(model.isWorking)
    }

    func testVideoWindowSearchUsesCapturedQueryForSharedOrigin() throws {
        let model = DiscoveryModel()
        model.retrievalMode = .video
        model.query = "  window query  "
        let submission = try XCTUnwrap(model.beginSearchSubmission())
        model.query = "editable draft"
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-video","status":"OK","result":{"status":"VIDEO","hits":[{"rank":1,"score":0.8,"representation_kind":"VIDEO_WINDOW","generation_id":"g","revision_id":"r","video_space_id":"v","vector_row_id":1,"expected_ordinal":2,"window_fingerprint":"w","source_sha256":"sha","stream_index":0,"start_pts":100,"end_pts_exclusive":200,"timebase_num":1,"timebase_den":25,"evidence_class":"MEASURED","binding_eligible":false}]}}"#.data(using: .utf8)!)

        XCTAssertTrue(model.applySearchResponse(response, submission: submission, settings: model.startupSettings))
        XCTAssertEqual(model.videoHits.count, 1)
        XCTAssertEqual(model.resultOriginLabel, "Submitted query:   window query  ")
        model.workspacePresentation.layout = .research
        XCTAssertEqual(model.resultOriginLabel, "Submitted query:   window query  ")
    }

    func testModeInvalidationKeepsSearchBusyUntilItsOwnCompletion() throws {
        let model = DiscoveryModel()
        model.query = "in-flight query"
        let oldSubmission = try XCTUnwrap(model.beginSearchSubmission())

        model.retrievalMode = .hybrid

        XCTAssertTrue(model.isWorking, "Invalidating presentation must not complete the dispatched bridge operation.")
        XCTAssertNil(model.beginSearchSubmission(), "A second search must remain inadmissible while the old operation drains.")

        let staleResponse = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"stale","status":"OK","result":{"status":"DENSE","candidates":[]}}"#.data(using: .utf8)!)
        XCTAssertFalse(model.applySearchResponse(staleResponse, submission: oldSubmission, settings: model.startupSettings))
        XCTAssertFalse(model.isWorking, "The matching stale completion should release only its own operation lease.")

        model.retrievalMode = .dense
        model.query = "fresh query"
        let freshSubmission = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.isWorking)
        XCTAssertFalse(model.applySearchFailure(message: "duplicate old completion", submission: oldSubmission))
        XCTAssertTrue(model.isWorking, "A duplicate old completion must not release a newer operation's busy state.")

        XCTAssertTrue(model.applySearchFailure(message: "fresh failure", submission: freshSubmission))
        XCTAssertFalse(model.isWorking)
    }

    func testStaleSuccessAndFailureAfterModeChangeAndReturnPreserveNewerState() throws {
        let model = DiscoveryModel()
        model.query = "old submission"
        let oldSubmission = try XCTUnwrap(model.beginSearchSubmission())
        model.retrievalMode = .hybrid
        model.retrievalMode = .dense

        model.query = "new submission"
        XCTAssertNil(model.beginSearchSubmission(), "Returning to the original mode does not complete the outstanding operation.")
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-stale","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"new-point","rank":2,"score":0.8,"point_key":"new","source_revision_id":"r2","occurrence_id":"o2","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
        let pendingStatus = model.status
        XCTAssertTrue(model.isWorking)
        XCTAssertFalse(model.applySearchResponse(response, submission: oldSubmission, settings: model.startupSettings))
        XCTAssertFalse(model.applySearchFailure(message: "stale failure", submission: oldSubmission))
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertEqual(model.status, pendingStatus)
        XCTAssertFalse(model.isWorking)

        let currentSubmission = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.isWorking)

        XCTAssertTrue(model.applySearchResponse(response, submission: currentSubmission, settings: model.startupSettings))
        let candidatesBeforeLateCallbacks = model.candidates
        let statusBeforeLateCallbacks = model.status
        let originBeforeLateCallbacks = model.resultOrigin
        let workingBeforeLateCallbacks = model.isWorking

        XCTAssertFalse(model.applySearchResponse(response, submission: oldSubmission, settings: model.startupSettings))
        XCTAssertFalse(model.applySearchFailure(message: "stale failure", submission: oldSubmission))
        XCTAssertEqual(model.candidates.map(\.candidate_ref), candidatesBeforeLateCallbacks.map(\.candidate_ref))
        XCTAssertEqual(model.status, statusBeforeLateCallbacks)
        XCTAssertEqual(model.resultOrigin, originBeforeLateCallbacks)
        XCTAssertEqual(model.isWorking, workingBeforeLateCallbacks)
    }

    func testStartupContextChangeAndReturnInvalidatesOldSearchCallbacks() throws {
        let model = DiscoveryModel()
        model.query = "old context query"
        let oldSubmission = try XCTUnwrap(model.beginSearchSubmission())
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"context-response","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"current-point","rank":3,"score":0.7,"point_key":"current","source_revision_id":"r3","occurrence_id":"o3","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)

        model.manifestPath = "/tmp/synthetic-context.json"
        model.manifestPath = ""
        model.query = "new context query"
        XCTAssertNil(model.beginSearchSubmission(), "A context change does not release the old operation's lease.")
        XCTAssertTrue(model.isWorking)
        XCTAssertFalse(model.applySearchResponse(response, submission: oldSubmission, settings: model.startupSettings))
        XCTAssertFalse(model.isWorking)
        let currentSubmission = try XCTUnwrap(model.beginSearchSubmission())
        let pendingStatus = model.status

        XCTAssertFalse(model.applySearchFailure(message: "stale context failure", submission: oldSubmission))
        XCTAssertEqual(model.status, pendingStatus)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertTrue(model.isWorking)

        XCTAssertTrue(model.applySearchResponse(response, submission: currentSubmission, settings: model.startupSettings))
        XCTAssertEqual(model.resultOrigin, .submittedQuery(currentSubmission))
        XCTAssertEqual(model.candidates.first?.candidate_ref, "current-point")
    }

    func testCachedPreviewByteAdmissionRejectsMalformedAndOversizedPayloads() throws {
        XCTAssertNil(CachedPreviewByteAdmission.admittedData("not-base64"))
        let oversized = Data(repeating: 0x5A, count: 40 * 1024 + 1).base64EncodedString()
        XCTAssertNil(CachedPreviewByteAdmission.admittedData(oversized))

        let boundary = Data(repeating: 0x5A, count: 40 * 1024)
        XCTAssertEqual(CachedPreviewByteAdmission.admittedData(boundary.base64EncodedString()), boundary)
    }

    func testMalformedImageDecodeTerminatesCurrentLibraryPreviewAndLateKindIsIgnored() throws {
        let source = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"occurrence-1","occurrence_identity_state":"VERIFIED","revision_id":"revision-1","source_sha256":"abc","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"generation-1","semantic_space_id":"space-1","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        let model = DiscoveryModel()
        let malformedImageBytes = Data("valid base64, invalid image".utf8).base64EncodedString()
        let malformedResponse = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"preview-malformed-image","status":"OK","result":{"status":"OK","availability":"AVAILABLE","preview_kind":"CONTACT_SHEET","preview_bytes_base64":"\#(malformedImageBytes)","stream_index":0,"layout":"3x2","frame_count":6,"requested_sample_offsets_seconds":[0,1,2,3,4,5],"timing_basis":"REQUESTED_OFFSETS_NOT_NATIVE_PTS"}}"#.data(using: .utf8)!)
        let malformedResult = try XCTUnwrap(malformedResponse.result)
        XCTAssertNotNil(CachedPreviewByteAdmission.admittedData(malformedResult.preview_bytes_base64))
        let malformedImage = CachedPreviewByteAdmission.decodedImage(malformedResult.preview_bytes_base64)
        XCTAssertNil(malformedImage)
        let malformedMetadata = LibraryPreviewMetadata.accepted(
            envelopeStatus: malformedResponse.status, resultStatus: malformedResult.status,
            availability: malformedResult.availability, requestedKind: "CONTACT_SHEET",
            responseKind: malformedResult.preview_kind, streamIndex: malformedResult.stream_index,
            layout: malformedResult.layout, frameCount: malformedResult.frame_count,
            offsets: malformedResult.requested_sample_offsets_seconds,
            timingBasis: malformedResult.timing_basis
        )

        let malformedRequest = try XCTUnwrap(model.beginLibraryPreviewRequest(for: source))
        model.libraryPreviewStatus = "Loading cached contact sheet…"
        XCTAssertTrue(model.applyLibraryPreviewResponse(
            malformedRequest, responseKind: malformedResult.preview_kind,
            responseStreamIndex: malformedResult.stream_index, metadata: malformedMetadata,
            preview: malformedImage,
            status: "Cached preview unavailable for this revision."
        ))
        XCTAssertNil(model.libraryPreviewPresentation.activeRequest)
        XCTAssertNil(model.libraryPreviewImage)
        XCTAssertEqual(model.libraryPreviewStatus, "Cached preview unavailable for this revision.")

        let oldKindRequest = try XCTUnwrap(model.beginLibraryPreviewRequest(for: source, kind: "CONTACT_SHEET"))
        let currentRequest = try XCTUnwrap(model.beginLibraryPreviewRequest(for: source, kind: "FILMSTRIP"))
        model.libraryPreviewStatus = "Loading cached filmstrip…"
        let validImageBytes = try XCTUnwrap(Data(base64Encoded: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="))
        let currentImage = try XCTUnwrap(NSImage(data: validImageBytes))
        let currentMetadata = LibraryPreviewMetadata(kind: "FILMSTRIP", streamIndex: 0, layout: "6x1", requestedOffsets: [0, 1, 2, 3, 4, 5], timingBasis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        XCTAssertFalse(model.applyLibraryPreviewResponse(
            oldKindRequest, responseKind: "CONTACT_SHEET", responseStreamIndex: 0,
            preview: currentImage, status: "late different kind"
        ))
        XCTAssertEqual(model.libraryPreviewStatus, "Loading cached filmstrip…")
        XCTAssertTrue(model.applyLibraryPreviewResponse(
            currentRequest, responseKind: "FILMSTRIP", responseStreamIndex: 0,
            metadata: currentMetadata, preview: currentImage, status: "Accepted filmstrip"
        ))
        XCTAssertEqual(model.libraryPreviewImage?.size, currentImage.size)
        XCTAssertEqual(model.libraryPreviewStatus, "Accepted filmstrip")
    }

    func testCurrentSearchFailureClearsReceiptAndSimilarityOriginIsDistinct() throws {
        let model = DiscoveryModel()
        model.query = "first query"
        let first = try XCTUnwrap(model.beginSearchSubmission())
        let success = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic-first","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"point","rank":1,"score":0.9,"point_key":"p","source_revision_id":"r","occurrence_id":"o","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
        XCTAssertTrue(model.applySearchResponse(success, submission: first, settings: model.startupSettings))
        XCTAssertEqual(model.resultOrigin, .submittedQuery(first))

        model.query = "second query"
        let second = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.applySearchFailure(message: "current failure", submission: second))
        XCTAssertNil(model.discoveryQueryPresentation.accepted)
        XCTAssertNil(model.resultOrigin)

        model.query = "similarity seed"
        let seedSubmission = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.applySearchResponse(success, submission: seedSubmission, settings: model.startupSettings))
        model.selectedCandidate = try XCTUnwrap(model.candidates.first)
        let similarityRequest = try XCTUnwrap(model.beginSimilarityOperation())
        XCTAssertEqual(model.resultOriginLabel, "Submitted query: similarity seed")
        XCTAssertTrue(model.applySimilarityResponse(
            success, mode: "moment", request: similarityRequest
        ))
        XCTAssertNil(model.discoveryQueryPresentation.accepted)
        XCTAssertEqual(model.resultOrigin, .similarity(mode: "moment"))
        XCTAssertEqual(model.candidates.first?.rank, 1)
    }

    func testSimilarityKeepsAcceptedOriginAndRejectsStaleSuccessAndFailure() throws {
        let model = DiscoveryModel()
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: #"{"protocol_version":1,"request_id":"synthetic","status":"OK","result":{"status":"DENSE","candidates":[{"candidate_ref":"point","rank":1,"score":0.9,"point_key":"p","source_revision_id":"r","occurrence_id":"o","location_kind":"POINT","evidence_class":"MATCHED"}]}}"#.data(using: .utf8)!)
        model.query = "first similarity query"
        let search = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.applySearchResponse(response, submission: search, settings: model.startupSettings))
        model.selectedCandidate = try XCTUnwrap(model.candidates.first)
        let oldRequest = try XCTUnwrap(model.beginSimilarityOperation())
        XCTAssertEqual(model.resultOriginLabel, "Submitted query: \(search.query)")

        model.manifestPath = "/tmp/changed-context.json"
        XCTAssertTrue(model.isWorking, "Context invalidation must preserve the in-flight similarity lease.")
        XCTAssertNil(model.beginSearchSubmission())
        let invalidatedStatus = model.status
        XCTAssertFalse(model.applySimilarityResponse(
            response, mode: "moment", request: oldRequest
        ))
        XCTAssertFalse(model.isWorking)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertNil(model.resultOrigin)
        XCTAssertEqual(model.status, invalidatedStatus)

        model.manifestPath = ""
        model.query = "current similarity query"
        let currentSearch = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.applySearchResponse(response, submission: currentSearch, settings: model.startupSettings))
        model.selectedCandidate = try XCTUnwrap(model.candidates.first)
        let currentRequest = try XCTUnwrap(model.beginSimilarityOperation())
        let originWhilePending = model.resultOrigin
        let candidatesWhilePending = model.candidates.map(\.candidate_ref)
        let selectedCandidateWhilePending = try XCTUnwrap(model.selectedCandidate?.candidate_ref)
        let acceptedQueryWhilePending = model.discoveryQueryPresentation.accepted
        let statusWhilePending = model.status
        XCTAssertEqual(model.resultOriginLabel, "Submitted query: \(currentSearch.query)")

        XCTAssertNil(model.beginSimilarityOperation(), "A second similarity operation must be rejected while the current request owns the operation.")
        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.selectedCandidate?.candidate_ref, selectedCandidateWhilePending)
        XCTAssertEqual(model.candidates.map(\.candidate_ref), candidatesWhilePending)
        XCTAssertEqual(model.discoveryQueryPresentation.accepted, acceptedQueryWhilePending)
        XCTAssertEqual(model.resultOrigin, originWhilePending)
        XCTAssertEqual(model.status, statusWhilePending)

        XCTAssertFalse(model.applySimilarityResponse(
            response, mode: "stale", request: oldRequest
        ))
        XCTAssertFalse(model.applySimilarityFailure(
            message: "stale similarity failure", request: oldRequest
        ))
        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.candidates.map(\.candidate_ref), candidatesWhilePending)
        XCTAssertEqual(model.resultOrigin, originWhilePending)
        XCTAssertEqual(model.status, statusWhilePending)

        XCTAssertTrue(model.applySimilarityResponse(
            response, mode: "moment", request: currentRequest
        ))
        XCTAssertEqual(model.resultOrigin, .similarity(mode: "moment"))
        XCTAssertFalse(model.isWorking)

        model.query = "failure path query"
        let failureSearch = try XCTUnwrap(model.beginSearchSubmission())
        XCTAssertTrue(model.applySearchResponse(response, submission: failureSearch, settings: model.startupSettings))
        model.selectedCandidate = try XCTUnwrap(model.candidates.first)
        let failureRequest = try XCTUnwrap(model.beginSimilarityOperation())
        XCTAssertTrue(model.applySimilarityFailure(
            message: "similarity unavailable", request: failureRequest
        ))
        XCTAssertFalse(model.isWorking)
        XCTAssertTrue(model.candidates.isEmpty)
        XCTAssertNil(model.resultOrigin)
        XCTAssertEqual(model.status, "similarity unavailable")
    }

    func testStartupSettingsChangeClearsStaleLibraryStatus() throws {
        let model = DiscoveryModel()
        let source = try JSONDecoder().decode(BridgeSource.self, from: #"{"occurrence_id":"occurrence-1","occurrence_identity_state":"VERIFIED","revision_id":"revision-1","source_sha256":"abc","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"generation-1","semantic_space_id":"space-1","preview_availability":"AVAILABLE","playback_state":"AVAILABLE"}"#.data(using: .utf8)!)
        let request = try XCTUnwrap(model.beginLibraryPreviewRequest(for: source))
        model.libraryPreviewImage = NSImage(size: NSSize(width: 1, height: 1))
        model.libraryPreviewStatus = "stale preview"
        model.status = "151 manifest sources · browse does not run semantic search"

        model.manifestPath = "/tmp/updated-manifest.json"

        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("configuration changed"))
        XCTAssertFalse(model.status.contains("151"))
        XCTAssertEqual(model.libraryPage, .initial)
        XCTAssertTrue(model.sources.isEmpty)
        XCTAssertNil(model.libraryPreviewPresentation.activeRequest)
        XCTAssertNil(model.libraryPreviewImage)
        XCTAssertFalse(model.applyLibraryPreviewResponse(
            request, responseStreamIndex: 0,
            preview: NSImage(size: NSSize(width: 1, height: 1)), status: "late"
        ))
    }

    func testPaneWidthRespectsPresetsAndInspectorState() {
        XCTAssertEqual(WorkspacePresentation(layout: .gallery).leadingPaneWidth(availableWidth: 1280), 960, accuracy: 0.01)
        XCTAssertEqual(WorkspacePresentation(layout: .gallery).leadingPaneWidth(availableWidth: 1408), 1088, accuracy: 0.01)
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

    func testMinimumWindowRemainsAt900By620AndWorkspacePanesRemainReachable() {
        XCTAssertEqual(WorkspacePresentation.minimumWindowWidth, 900)
        XCTAssertEqual(WorkspacePresentation.minimumWindowHeight, 620)
        for layout in WorkspaceLayout.allCases {
            let presentation = WorkspacePresentation(layout: layout, inspectorOpen: true)
            let leading = presentation.leadingPaneWidth(availableWidth: WorkspacePresentation.minimumWindowWidth)
            XCTAssertGreaterThan(leading, 0)
            XCTAssertLessThan(leading, WorkspacePresentation.minimumWindowWidth)
        }
    }

    func testSourceSampleGroupsExposeLaterBoundedGroups() {
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: 18, groupIndex: 0), 0..<8)
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: 18, groupIndex: 1), 8..<16)
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: 18, groupIndex: 2), 16..<18)
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: 18, groupIndex: 99), 16..<18)
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: 0, groupIndex: 0), 0..<0)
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

    func testSourceTimingFormattingUsesUngroupedPTSAndTimebaseDigits() {
        let point = SourceTimingFormatting.pointSummary(
            pts: 69120, timebaseNumerator: 1, timebaseDenominator: 15360, streamIndex: 0
        )
        XCTAssertEqual(point, "PTS 69120 · timebase 1/15360 · stream 0")
        XCTAssertFalse(point.contains("69.120"))
        XCTAssertFalse(point.contains("69,120"))
        XCTAssertFalse(point.contains("15.360"))
        XCTAssertFalse(point.contains("15,360"))

        let completed = SourceTimingFormatting.seekCompleted(
            pts: 69120, timebaseNumerator: 1, timebaseDenominator: 15360
        )
        XCTAssertEqual(completed, "Source seek completed · PTS 69120 · timebase 1/15360.")

        let inProgress = SourceTimingFormatting.seekInProgress(
            pts: 69120, timebaseNumerator: 1, timebaseDenominator: 15360
        )
        XCTAssertEqual(inProgress, "Playback authorized · seeking to source PTS 69120 at timebase 1/15360…")

        let window = SourceTimingFormatting.windowSummary(
            startPTS: 9001, endPTSExclusive: 18001,
            timebaseNumerator: 1001, timebaseDenominator: 30000, evidenceClass: "MATCHED"
        )
        XCTAssertEqual(window, "PTS 9001..<18001 · timebase 1001/30000 · MATCHED")

        XCTAssertEqual(
            SourceTimingFormatting.sampleTiming(pts: 69120, timebaseNumerator: 1, timebaseDenominator: 15360),
            "PTS 69120 · timebase 1/15360"
        )
        XCTAssertEqual(
            SourceTimingFormatting.sampleTiming(pts: 69120, timebaseNumerator: 1, timebaseDenominator: 15360, includeTimebaseLabel: false),
            "PTS 69120 · 1/15360"
        )
    }

    func testCollectionSeekResolutionErrorSurfacesUnavailableAndErrorCodes() throws {
        let unavailable = try JSONDecoder().decode(
            BridgeEnvelope.self,
            from: Data(#"{"protocol_version":1,"status":"UNAVAILABLE","result":{"status":"UNAVAILABLE","error_code":"SOURCE_SEEK_UNAVAILABLE","source_locator":null}}"#.utf8)
        )
        XCTAssertEqual(
            DiscoveryModel.collectionSeekResolutionError(from: unavailable),
            "Source is unavailable or could not be verified (SOURCE_SEEK_UNAVAILABLE)."
        )

        let customUnavailable = try JSONDecoder().decode(
            BridgeEnvelope.self,
            from: Data(#"{"protocol_version":1,"status":"UNAVAILABLE","result":{"status":"UNAVAILABLE","error_code":"POLICY_DENIED","source_locator":null}}"#.utf8)
        )
        XCTAssertEqual(
            DiscoveryModel.collectionSeekResolutionError(from: customUnavailable),
            "Source seek unavailable (POLICY_DENIED)."
        )

        let bridgeError = try JSONDecoder().decode(
            BridgeEnvelope.self,
            from: Data(#"{"protocol_version":1,"status":"ERROR","error_code":"BRIDGE_BUSY","result":null}"#.utf8)
        )
        XCTAssertEqual(
            DiscoveryModel.collectionSeekResolutionError(from: bridgeError),
            "Bridge error (BRIDGE_BUSY)."
        )

        let okEnvelope = try JSONDecoder().decode(
            BridgeEnvelope.self,
            from: Data(#"{"protocol_version":1,"status":"OK","result":{"status":"OK"}}"#.utf8)
        )
        XCTAssertNil(DiscoveryModel.collectionSeekResolutionError(from: okEnvelope))
    }
}
