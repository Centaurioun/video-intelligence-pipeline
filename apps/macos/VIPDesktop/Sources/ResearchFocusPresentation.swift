import SwiftUI

enum ResearchFocusContent: Equatable {
    case standard
    case selectedDetail
    case noSelection
}

struct ResearchFocusPresentation: Equatable {
    var isRequested = false

    func content(section: WorkspaceSection, layout: WorkspaceLayout, hasSelection: Bool) -> ResearchFocusContent {
        guard isRequested, section == .search, layout == .research else { return .standard }
        return hasSelection ? .selectedDetail : .noSelection
    }
}

struct ResearchFocusControl: View {
    @Binding var isRequested: Bool

    var body: some View {
        Button {
            isRequested.toggle()
        } label: {
            Label(
                isRequested ? "Exit Focus" : "Focus",
                systemImage: isRequested ? "arrow.down.right.and.arrow.up.left" : "arrow.up.left.and.arrow.down.right"
            )
        }
        .accessibilityAddTraits(isRequested ? .isSelected : [])
        .help(isRequested ? "Exit Research Focus" : "Focus the selected research result")
    }
}

struct ResearchFocusContainer<Standard: View, Detail: View>: View {
    let content: ResearchFocusContent
    private let standard: Standard
    private let detail: Detail

    init(
        content: ResearchFocusContent,
        @ViewBuilder standard: () -> Standard,
        @ViewBuilder detail: () -> Detail
    ) {
        self.content = content
        self.standard = standard()
        self.detail = detail()
    }

    @ViewBuilder
    var body: some View {
        switch content {
        case .standard:
            standard
        case .selectedDetail:
            detail
        case .noSelection:
            ContentUnavailableView(
                "No selection",
                systemImage: "scope",
                description: Text("Select a research result to focus its details.")
            )
        }
    }
}
