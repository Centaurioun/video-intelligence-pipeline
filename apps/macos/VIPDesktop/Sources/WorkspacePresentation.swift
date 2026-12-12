import Foundation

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
