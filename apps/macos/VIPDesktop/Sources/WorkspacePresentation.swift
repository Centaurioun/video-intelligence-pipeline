import Foundation

struct LibraryPageFilter: Equatable {
    var text = ""
    var sourceAvailability: String?
    var indexEvidenceState: String?
    var contactSheetAvailability: String?

    func matches(_ source: BridgeSource) -> Bool {
        let query = text.trimmingCharacters(in: .whitespacesAndNewlines)
        let textMatches = query.isEmpty || [source.occurrence_id, Optional(source.revision_id)]
            .compactMap { $0 }.contains { $0.localizedCaseInsensitiveContains(query) }
        return textMatches
            && (sourceAvailability == nil || source.source_availability == sourceAvailability)
            && (indexEvidenceState == nil || source.index_evidence_state == indexEvidenceState)
            && (contactSheetAvailability == nil || source.preview_availability == contactSheetAvailability)
    }

    var isEmpty: Bool { text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && sourceAvailability == nil && indexEvidenceState == nil && contactSheetAvailability == nil }
}

struct LibraryPreviewMetadata: Equatable {
    let kind: String
    let streamIndex: Int
    let layout: String
    let requestedOffsets: [Double]
    let timingBasis: String

    static func accepted(envelopeStatus: String?, resultStatus: String?, availability: String?, requestedKind: String, responseKind: String?, streamIndex: Int?, layout: String?, frameCount: Int?, offsets: [Double]?, timingBasis: String?) -> LibraryPreviewMetadata? {
        guard let streamIndex, let layout, let frameCount, let offsets, let timingBasis,
              envelopeStatus == "OK", resultStatus == "OK", availability == "AVAILABLE",
              responseKind == requestedKind,
              (requestedKind == "CONTACT_SHEET" || requestedKind == "FILMSTRIP"),
              (layout == "3x2" || layout == "6x1"), frameCount == 6, offsets.count == 6,
              (requestedKind != "CONTACT_SHEET" || layout == "3x2"),
              (requestedKind != "FILMSTRIP" || layout == "6x1"),
              offsets.allSatisfy({ $0.isFinite && $0 >= 0 }),
              timingBasis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" else { return nil }
        return LibraryPreviewMetadata(kind: requestedKind, streamIndex: streamIndex, layout: layout, requestedOffsets: offsets, timingBasis: timingBasis)
    }
}

struct LibrarySourcePresentationIdentity: Equatable {
    let occurrenceID: String?
    let occurrenceIdentityState: String?
    let revisionID: String
    let sourceSHA256: String
    let streamIndex: Int
}

struct LibraryPreviewRequest: Equatable {
    let requestID: UUID
    let sourceIdentity: LibrarySourcePresentationIdentity
    let startupContextID: UUID
    let kind: String
}

struct LibraryPreviewPresentation<Preview> {
    static var initialStatus: String { "Select a source to inspect its cached preview." }

    private(set) var selectedIdentity: LibrarySourcePresentationIdentity?
    private(set) var activeRequest: LibraryPreviewRequest?
    private(set) var preview: Preview?
    private(set) var previewStatus = LibraryPreviewPresentation<Preview>.initialStatus
    private(set) var metadata: LibraryPreviewMetadata?

    mutating func select(_ identity: LibrarySourcePresentationIdentity?) {
        guard selectedIdentity != identity else { return }
        selectedIdentity = identity
        activeRequest = nil
        preview = nil
        metadata = nil
        previewStatus = Self.initialStatus
    }

    mutating func beginRequest(
        for identity: LibrarySourcePresentationIdentity,
        startupContextID: UUID,
        kind: String = "CONTACT_SHEET"
    ) -> LibraryPreviewRequest {
        select(identity)
        let request = LibraryPreviewRequest(
            requestID: UUID(), sourceIdentity: identity, startupContextID: startupContextID, kind: kind
        )
        activeRequest = request
        return request
    }

    mutating func invalidateForStartupContextChange() {
        selectedIdentity = nil
        activeRequest = nil
        preview = nil
        metadata = nil
        previewStatus = Self.initialStatus
    }

    mutating func applyResponse(
        _ request: LibraryPreviewRequest,
        selectedIdentity: LibrarySourcePresentationIdentity?,
        startupContextID: UUID,
        responseKind: String?,
        responseStreamIndex: Int?,
        metadata: LibraryPreviewMetadata? = nil,
        preview: Preview?,
        status: String
    ) -> Bool {
        guard activeRequest == request,
              selectedIdentity == request.sourceIdentity,
              self.selectedIdentity == request.sourceIdentity,
              startupContextID == request.startupContextID else { return false }
        activeRequest = nil
        let isAdmissible = responseKind == request.kind
            && responseStreamIndex == request.sourceIdentity.streamIndex
            && preview != nil
            && metadata?.kind == request.kind
            && metadata?.streamIndex == request.sourceIdentity.streamIndex
        self.preview = isAdmissible ? preview : nil
        self.metadata = isAdmissible ? metadata : nil
        previewStatus = isAdmissible ? status : "Cached preview unavailable for this revision."
        return true
    }

    mutating func setPreview(_ preview: Preview?, status: String) {
        self.preview = preview
        if preview == nil { metadata = nil }
        previewStatus = status
    }

    mutating func setPreview(_ preview: Preview?, metadata: LibraryPreviewMetadata?, status: String) {
        self.preview = preview
        self.metadata = preview == nil ? nil : metadata
        previewStatus = status
    }

    mutating func markLoading(kind: String) {
        preview = nil
        metadata = nil
        previewStatus = "Loading cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet")…"
    }
}

enum PlaybackPresentationOwner: Equatable {
    case library(LibrarySourcePresentationIdentity)
    case candidate(String)

    func owns(_ requestedOwner: PlaybackPresentationOwner?) -> Bool {
        self == requestedOwner
    }
}

enum WorkspaceInteractionPolicy {
    static func canChangeIdentity(isWorking: Bool) -> Bool { !isWorking }
}

enum WorkspaceLayout: String, CaseIterable, Identifiable {
    case gallery = "Gallery"
    case discovery = "Discovery"
    case research = "Research"

    var id: String { rawValue }
}

enum WorkspaceDisplay: String, CaseIterable, Identifiable {
    case cards = "Cards"
    case list = "List"
    case filmstrip = "Filmstrip"
    case contactSheet = "Contact sheet"

    var id: String { rawValue }
}

struct WorkspacePresentation: Equatable {
    var layout: WorkspaceLayout = .discovery
    var display: WorkspaceDisplay = .cards
    var inspectorOpen = true

    func leadingPaneWidth(availableWidth: Double) -> Double {
        guard availableWidth.isFinite, availableWidth > 0 else { return 0 }
        guard inspectorOpen else { return availableWidth }
        guard availableWidth >= 640 else { return availableWidth / 2 }

        let fraction: Double = switch layout {
        case .gallery: 0.68
        case .discovery: 0.55
        case .research: 0.36
        }
        return min(max(availableWidth * fraction, 320), availableWidth - 320)
    }
}

enum WorkspaceEntryAction: Equatable {
    case none
    case loadLibrary
    case loadCollections
    case loadIndexStatus
}

extension WorkspaceSection {
    var navigationTitle: String {
        switch self {
        case .library: "Library"
        case .search: "Discover"
        case .collections: "Collections"
        case .indexManager: "Index & System"
        case .settings: "Settings"
        }
    }

    var entryAction: WorkspaceEntryAction {
        switch self {
        case .library: .loadLibrary
        case .search, .settings: .none
        case .collections: .loadCollections
        case .indexManager: .loadIndexStatus
        }
    }
}
