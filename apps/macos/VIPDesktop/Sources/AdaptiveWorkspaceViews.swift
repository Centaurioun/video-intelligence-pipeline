import SwiftUI

enum PersonalSettingsProjection {
    static func coverage(_ coverage: String?, completed: Int?, total: Int?) -> String {
        guard let coverage, !coverage.isEmpty else {
            return "Select a registered library to see index coverage."
        }
        guard let completed, let total, completed >= 0, total >= completed else {
            return "\(coverage) · sampled-window counts unavailable"
        }
        return "\(coverage) · \(completed) of \(total) sampled windows"
    }
}

struct PersonalSettingsContent: View {
    @Binding var presentation: WorkspacePresentation
    let runtimeRelease: String
    let registeredLibraryCount: Int
    let selectedLibraryName: String?
    let coverage: String?
    let completedWindows: Int?
    let totalWindows: Int?
    @FocusState private var focusedPreset: WorkspaceLayout?

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                Text("Settings").font(.largeTitle.bold())
                Spacer()
                Button("Reset appearance & layout") { presentation = WorkspacePresentation() }
            }
            GroupBox("Start with a workspace") {
                HStack(spacing: 12) {
                    preset(.gallery, "Browse", "Full-width gallery", "square.grid.2x2")
                    preset(.discovery, "Find moments", "Cards and inspector", "magnifyingglass")
                    preset(.research, "Compare", "Compact filmstrip", "rectangle.split.2x1")
                }.padding(10)
            }
            GroupBox("Appearance") {
                VStack(alignment: .leading, spacing: 8) {
                    Picker("Appearance", selection: $presentation.appearance) {
                        ForEach(WorkspaceAppearance.allCases) { value in Text(value.rawValue).tag(value) }
                    }.pickerStyle(.segmented).labelsHidden().fixedSize()
                }.padding(10).frame(maxWidth: .infinity, alignment: .leading)
            }
            GroupBox("Visual browsing") {
                ViewThatFits(in: .horizontal) {
                    HStack(spacing: 16) { browsingControls }
                    VStack(alignment: .leading, spacing: 8) { browsingControls }
                }.padding(10).frame(maxWidth: .infinity, alignment: .leading)
            }
            DisclosureGroup("Library and system details") {
                VStack(alignment: .leading, spacing: 8) {
                    LabeledContent("Runtime release", value: runtimeRelease)
                    LabeledContent("Registered libraries", value: "\(registeredLibraryCount)")
                    LabeledContent("Selected library", value: selectedLibraryName ?? "None selected")
                    LabeledContent("Index coverage", value: PersonalSettingsProjection.coverage(coverage,
                        completed: completedWindows, total: totalWindows))
                }.padding(10).frame(maxWidth: .infinity, alignment: .leading)
            }
        }.frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .padding(16)
            .environment(\.controlSize, presentation.density == .compact ? .small : .regular)
    }

    private func preset(_ layout: WorkspaceLayout, _ name: String, _ detail: String, _ icon: String) -> some View {
        var target = presentation
        target.applyPreset(layout)
        let active = presentation == target
        return Button {
            presentation.applyPreset(layout)
        } label: {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Image(systemName: icon).font(.title2).foregroundStyle(Color.accentColor)
                    Spacer()
                    if active { Image(systemName: "checkmark.circle.fill").foregroundStyle(Color.accentColor) }
                }
                Text(name).font(.headline)
                Text(detail).font(.callout).foregroundStyle(.secondary)
            }
            .padding(14)
            .frame(maxWidth: .infinity, alignment: .leading)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: active,
            focusValue: layout,
            focused: $focusedPreset,
            cornerRadius: 10,
            badgeStyle: .none,
            unselectedFill: Color.primary.opacity(0.04),
            selectedFill: Color.accentColor.opacity(0.12)
        )
        .accessibilityAddTraits(active ? .isSelected : [])
    }

    @ViewBuilder
    private var browsingControls: some View {
        Picker("Layout", selection: $presentation.layout) {
            ForEach(WorkspaceLayout.allCases) { value in Text(value.rawValue).tag(value) }
        }.pickerStyle(.menu).fixedSize()
        Picker("Display", selection: $presentation.display) {
            ForEach(WorkspaceDisplay.allCases) { value in Text(value.title).tag(value) }
        }.pickerStyle(.menu).fixedSize()
        Picker("Density", selection: $presentation.density) {
            ForEach(WorkspaceDensity.allCases) { value in Text(value.rawValue).tag(value) }
        }.pickerStyle(.menu).fixedSize()
        Toggle(isOn: $presentation.inspectorOpen) {
            Label("Inspector", systemImage: "sidebar.right")
        }.toggleStyle(.button).fixedSize()
    }
}

struct WorkspacePresentationControls: View {
    @Binding var presentation: WorkspacePresentation

    private var layoutPicker: some View {
        Picker("Layout", selection: $presentation.layout) {
            ForEach(WorkspaceLayout.allCases) { layout in
                Text(layout.rawValue).tag(layout)
            }
        }
        .pickerStyle(.menu)
        .fixedSize()
    }

    @ViewBuilder
    private func displayPicker(segmented: Bool) -> some View {
        if segmented {
            Picker("Display", selection: $presentation.display) {
                ForEach(WorkspaceDisplay.allCases) { display in
                    Text(display.title).tag(display)
                }
            }
            .pickerStyle(.segmented)
            .fixedSize()
        } else {
            Picker("Display", selection: $presentation.display) {
                ForEach(WorkspaceDisplay.allCases) { display in
                    Text(display.title).tag(display)
                }
            }
            .pickerStyle(.menu)
            .fixedSize()
        }
    }

    private var inspectorToggle: some View {
        Toggle(isOn: $presentation.inspectorOpen) {
            Label("Inspector", systemImage: "sidebar.right")
        }
        .toggleStyle(.button)
        .fixedSize()
        .accessibilityValue(presentation.inspectorOpen ? "Shown" : "Hidden")
    }

    private var appearancePicker: some View {
        Picker("Appearance", selection: $presentation.appearance) {
            ForEach(WorkspaceAppearance.allCases) { appearance in
                Text(appearance.rawValue).tag(appearance)
            }
        }
        .pickerStyle(.menu)
        .fixedSize()
    }

    private var densityPicker: some View {
        Picker("Density", selection: $presentation.density) {
            ForEach(WorkspaceDensity.allCases) { density in
                Text(density.rawValue).tag(density)
            }
        }
        .pickerStyle(.menu)
        .fixedSize()
    }

    var body: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: 12) {
                layoutPicker
                displayPicker(segmented: true)
                inspectorToggle
                appearancePicker
                densityPicker
            }
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 12) {
                    layoutPicker
                    displayPicker(segmented: true)
                }
                HStack(spacing: 12) {
                    inspectorToggle
                    appearancePicker
                    densityPicker
                }
            }
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 12) {
                    layoutPicker
                    displayPicker(segmented: false)
                }
                HStack(spacing: 12) {
                    inspectorToggle
                    appearancePicker
                    densityPicker
                }
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 18)
        .padding(.vertical, 10)
        .environment(\.controlSize, presentation.density == .compact ? .small : .regular)
    }
}

struct WorkspaceBrowseControls: View {
    @Binding var presentation: WorkspacePresentation

    private var displayPicker: some View {
        Picker("Display", selection: $presentation.display) {
            ForEach(WorkspaceDisplay.allCases) { display in
                Text(display.title).tag(display)
            }
        }
        .pickerStyle(.segmented)
        .fixedSize()
    }

    private var inspectorToggle: some View {
        Toggle(isOn: $presentation.inspectorOpen) {
            Label("Inspector", systemImage: "sidebar.right")
        }
        .toggleStyle(.button)
        .fixedSize()
        .accessibilityValue(presentation.inspectorOpen ? "Shown" : "Hidden")
    }

    private var densityPicker: some View {
        Picker("Density", selection: $presentation.density) {
            ForEach(WorkspaceDensity.allCases) { density in
                Text(density.rawValue).tag(density)
            }
        }
        .pickerStyle(.menu)
        .fixedSize()
    }

    @ViewBuilder private var options: some View {
        Picker("Layout", selection: $presentation.layout) {
            ForEach(WorkspaceLayout.allCases) { layout in Text(layout.rawValue).tag(layout) }
        }.fixedSize()
        densityPicker
        inspectorToggle
    }

    var body: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: 14) {
                displayPicker
                Spacer()
                options
            }
            VStack(alignment: .leading) {
                displayPicker
                HStack { options }
            }
        }
        .controlSize(.small)
        .padding(.vertical, 4)
    }
}

struct AdaptiveWorkspaceSplit<Leading: View, Inspection: View>: View {
    let presentation: WorkspacePresentation
    private let leading: Leading
    private let inspection: Inspection

    init(
        presentation: WorkspacePresentation,
        @ViewBuilder leading: () -> Leading,
        @ViewBuilder inspection: () -> Inspection
    ) {
        self.presentation = presentation
        self.leading = leading()
        self.inspection = inspection()
    }

    var body: some View {
        GeometryReader { geometry in
            let dividerWidth: CGFloat = presentation.inspectorOpen ? 1 : 0
            let availableWidth = max(0, geometry.size.width - dividerWidth)
            HStack(spacing: 0) {
                leading
                    .frame(
                        width: CGFloat(presentation.leadingPaneWidth(availableWidth: Double(availableWidth))),
                        alignment: .topLeading
                    )
                    .frame(maxHeight: .infinity, alignment: .topLeading)
                    .clipped()

                if presentation.inspectorOpen {
                    Divider().frame(width: dividerWidth)
                    inspection
                        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                        .frame(minWidth: 0)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        }
    }
}

private struct WorkspaceIdentifiedItem<Value>: Identifiable {
    let id: AnyHashable
    let value: Value
}

struct WorkspaceItems<Item: Identifiable, Card: View, Row: View>: View where Item.ID: Hashable {
    let items: [Item]
    let display: WorkspaceDisplay
    private let card: (Item) -> Card
    private let row: (Item) -> Row
    private let identity: (Item) -> AnyHashable
    private var identifiedItems: [WorkspaceIdentifiedItem<Item>] {
        items.map { WorkspaceIdentifiedItem(id: identity($0), value: $0) }
    }

    init(
        items: [Item],
        display: WorkspaceDisplay,
        identity: ((Item) -> AnyHashable)? = nil,
        @ViewBuilder card: @escaping (Item) -> Card,
        @ViewBuilder row: @escaping (Item) -> Row
    ) {
        self.items = items
        self.display = display
        self.card = card
        self.row = row
        self.identity = identity ?? { AnyHashable($0.id) }
    }

    var body: some View {
        if display == .cards {
            ScrollView {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 220), spacing: 12)], alignment: .leading, spacing: 12) {
                    ForEach(identifiedItems) { item in card(item.value) }
                }
                .padding(12)
            }
        } else if display == .filmstrip {
            ScrollView(.horizontal) {
                HStack(alignment: .top, spacing: 12) {
                    ForEach(identifiedItems) { item in card(item.value).frame(width: 240) }
                }.padding(12)
            }
        } else if display == .contactSheet {
            ScrollView {
                LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 12), count: 3), alignment: .leading, spacing: 12) {
                    ForEach(identifiedItems) { item in card(item.value) }
                }.padding(12)
            }
        } else {
            List(identifiedItems) { item in row(item.value) }
                .listStyle(.plain)
        }
    }
}

struct LibrarySourcePresentation: View {
    let source: BridgeSource
    let isSelected: Bool
    let isWorking: Bool
    let display: WorkspaceDisplay
    let preview: NSImage?
    let previewLabel: String
    let onSelect: () -> Void
    let onPreview: () -> Void
    let onPlay: () -> Void
    @FocusState private var focusedControl: Bool?

    var body: some View {
        VStack(alignment: .leading, spacing: 9) {
            Button(action: onSelect) {
                VStack(alignment: .leading, spacing: 8) {
                    if display != .list {
                        if let preview {
                            Image(nsImage: preview).resizable().scaledToFit()
                                .frame(maxWidth: .infinity, maxHeight: 112)
                                .accessibilityLabel(previewLabel)
                        } else {
                            Label("Source preview not loaded", systemImage: "photo")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                            .frame(maxWidth: .infinity, minHeight: 72)
                            .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        }
                    }
                    Text("Revision \(source.revision_id)")
                        .font(.subheadline.weight(.medium))
                        .textSelection(.enabled)
                    Label("Source \(source.source_availability)", systemImage: source.source_availability == "AVAILABLE" ? "checkmark.circle" : "externaldrive.badge.minus")
                    Label("Index \(source.index_evidence_state)", systemImage: "square.stack.3d.up")
                    Label("Preview \(source.preview_availability)", systemImage: "photo")
                }
                .font(.caption)
                .foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(display == .cards ? 10 : 4)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .personalSelectableSurface(
                isSelected: isSelected,
                focusValue: true,
                focused: $focusedControl,
                cornerRadius: 10,
                badgeStyle: .topTrailing,
                unselectedFill: .clear,
                selectedFill: Color.accentColor.opacity(0.12)
            )
            .disabled(isWorking)
            .accessibilityAddTraits(isSelected ? .isSelected : [])

            HStack {
                Button("Preview", systemImage: "rectangle.grid.2x2", action: onPreview)
                    .disabled(source.occurrence_id == nil || source.occurrence_identity_state != "VERIFIED")
                Button("Play", systemImage: "play.fill", action: onPlay)
                    .disabled(source.source_availability != "AVAILABLE" || source.occurrence_identity_state != "VERIFIED")
            }
            .buttonStyle(.borderless)
            .disabled(isWorking)
        }
        .padding(display == .cards ? 10 : 4)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background {
            if display == .cards {
                RoundedRectangle(cornerRadius: 12).fill(.quaternary)
            }
        }
    }
}

struct CandidatePresentation: View {
    let context: UUID
    let loadPreview: @MainActor (UUID) async -> NSImage?
    @State private var preview: NSImage?
    @State private var finished = false
    let candidate: BridgeCandidate
    let isSelected: Bool
    let display: WorkspaceDisplay
    let isWorking: Bool
    let onSelect: () -> Void
    @FocusState private var focusedControl: Bool?

    private var cardStyle: VIPCandidateResultCardStyle {
        VIPCandidateResultCardStyle.resolve(isSelected: isSelected)
    }

    var body: some View {
        Button(action: onSelect) {
            VStack(alignment: .leading, spacing: CGFloat(cardStyle.verticalSpacing)) {
                Text(candidate.rank.map { "#\($0) · \(candidate.candidate_type ?? "POINT")" } ?? "POINT · rank not observed")
                    .font(cardStyle.titleTypography.font)
                    .foregroundStyle(cardStyle.titleColor.color)
                CandidateRow(candidate: candidate)
                if display == .cards {
                    Group {
                        if let preview {
                            Image(nsImage: preview).resizable().scaledToFit()
                                .accessibilityLabel("Cached source contact sheet")
                        } else {
                            Label(finished ? "No cached contact sheet" : "Loading contact sheet…", systemImage: "photo")
                                .font(cardStyle.metadataTypography.font)
                                .foregroundStyle(cardStyle.metadataColor.color)
                        }
                    }
                    .frame(maxWidth: .infinity, minHeight: 64, maxHeight: 120)
                    .background(VIPThemeColors.surfacePanel.color, in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.componentGap)))
                    .task(id: context) {
                        preview = nil
                        finished = false
                        let loaded = await loadPreview(context)
                        guard !Task.isCancelled else { return }
                        preview = loaded
                        finished = true
                    }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, CGFloat(cardStyle.verticalPadding))
            .padding(.horizontal, CGFloat(cardStyle.horizontalPadding))
            .contentShape(RoundedRectangle(cornerRadius: CGFloat(cardStyle.cornerRadius)))
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: CGFloat(cardStyle.cornerRadius),
            badgeStyle: .topTrailing,
            unselectedFill: VIPThemeColors.elevatedCard.color,
            selectedFill: VIPThemeColors.accentSurface.color
        )
        .disabled(isWorking)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

struct VideoHitPresentation: View {
    let hit: BridgeVideoHit
    let isSelected: Bool
    let isWorking: Bool
    var preview: NSImage? = nil
    let onSelect: () -> Void
    @FocusState private var focusedControl: Bool?

    private var cardStyle: VIPCandidateResultCardStyle {
        VIPCandidateResultCardStyle.resolve(isSelected: isSelected)
    }

    var body: some View {
        Button(action: onSelect) {
            VStack(alignment: .leading, spacing: CGFloat(cardStyle.verticalSpacing)) {
                VideoHitRow(hit: hit)
                if let preview {
                    Image(nsImage: preview)
                        .resizable()
                        .scaledToFit()
                        .frame(maxWidth: .infinity, maxHeight: 112)
                        .accessibilityLabel("Cached visual preview for VIDEO_WINDOW; requested visual offsets are not native media timing")
                } else {
                    Label("VIDEO_WINDOW preview unavailable", systemImage: "lock.slash")
                        .font(cardStyle.metadataTypography.font)
                        .foregroundStyle(cardStyle.metadataColor.color)
                        .frame(maxWidth: .infinity, minHeight: 64)
                        .background(VIPThemeColors.surfacePanel.color, in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.componentGap)))
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, CGFloat(cardStyle.verticalPadding))
            .padding(.horizontal, CGFloat(cardStyle.horizontalPadding))
            .contentShape(RoundedRectangle(cornerRadius: CGFloat(cardStyle.cornerRadius)))
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: CGFloat(cardStyle.cornerRadius),
            badgeStyle: .topTrailing,
            unselectedFill: VIPThemeColors.elevatedCard.color,
            selectedFill: VIPThemeColors.accentSurface.color
        )
        .disabled(isWorking)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}
