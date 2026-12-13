import Foundation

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
}

struct LibraryPreviewPresentation<Preview> {
    static var initialStatus: String { "Select a source to inspect its cached preview." }

    private(set) var selectedIdentity: LibrarySourcePresentationIdentity?
    private(set) var activeRequest: LibraryPreviewRequest?
    private(set) var preview: Preview?
    private(set) var previewStatus = LibraryPreviewPresentation<Preview>.initialStatus

    mutating func select(_ identity: LibrarySourcePresentationIdentity?) {
        guard selectedIdentity != identity else { return }
        selectedIdentity = identity
        activeRequest = nil
        preview = nil
        previewStatus = Self.initialStatus
    }

    mutating func beginRequest(
        for identity: LibrarySourcePresentationIdentity,
        startupContextID: UUID
    ) -> LibraryPreviewRequest {
        select(identity)
        let request = LibraryPreviewRequest(
            requestID: UUID(), sourceIdentity: identity, startupContextID: startupContextID
        )
        activeRequest = request
        return request
    }

    mutating func invalidateForStartupContextChange() {
        selectedIdentity = nil
        activeRequest = nil
        preview = nil
        previewStatus = Self.initialStatus
    }

    mutating func applyResponse(
        _ request: LibraryPreviewRequest,
        selectedIdentity: LibrarySourcePresentationIdentity?,
        startupContextID: UUID,
        responseStreamIndex: Int?,
        preview: Preview?,
        status: String
    ) -> Bool {
        guard activeRequest == request,
              selectedIdentity == request.sourceIdentity,
              self.selectedIdentity == request.sourceIdentity,
              startupContextID == request.startupContextID,
              (preview == nil || responseStreamIndex == request.sourceIdentity.streamIndex) else { return false }
        activeRequest = nil
        self.preview = preview
        previewStatus = status
        return true
    }

    mutating func setPreview(_ preview: Preview?, status: String) {
        self.preview = preview
        previewStatus = status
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
