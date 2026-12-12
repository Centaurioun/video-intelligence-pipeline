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
}
