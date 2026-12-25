import AppKit
import SwiftUI

enum PersonalPreviewCardState: Equatable {
    case notRequested
    case loading
    case available
    case unavailable
    case failed(String)

    var accessibilityDescription: String {
        switch self {
        case .notRequested: "Preview not requested"
        case .loading: "Loading preview"
        case .available: "Preview available"
        case .unavailable: "Preview unavailable for this source sample"
        case .failed(let code): "Preview failed: \(code)"
        }
    }
}

struct PersonalDiscoveryResults: View {
    let hits: [ManagedLibraryReply.Hit]
    let presentation: WorkspacePresentation
    let selected: String?
    let hasSearched: Bool
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onPreviewVisible: (ManagedLibraryReply.Hit) -> Void
    let onPreviewHidden: (String) -> Void
    let onSelect: (String) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)?

    init(
        hits: [ManagedLibraryReply.Hit],
        presentation: WorkspacePresentation,
        selected: String?,
        hasSearched: Bool,
        previewImages: [String: NSImage] = [:],
        previewStates: [String: PersonalPreviewCardState] = [:],
        onPreviewVisible: @escaping (ManagedLibraryReply.Hit) -> Void = { _ in },
        onPreviewHidden: @escaping (String) -> Void = { _ in },
        onSelect: @escaping (String) -> Void,
        onPlay: @escaping (ManagedLibraryReply.Hit) -> Void,
        onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)? = nil
    ) {
        self.hits = hits
        self.presentation = presentation
        self.selected = selected
        self.hasSearched = hasSearched
        self.previewImages = previewImages
        self.previewStates = previewStates
        self.onPreviewVisible = onPreviewVisible
        self.onPreviewHidden = onPreviewHidden
        self.onSelect = onSelect
        self.onPlay = onPlay
        self.onSaveToCollection = onSaveToCollection
    }

    private func item(_ hit: ManagedLibraryReply.Hit, compact: Bool) -> some View {
        PersonalDiscoveryHitView(
            hit: hit,
            compact: compact,
            layout: presentation.layout,
            selected: selected == hit.id,
            previewImage: previewImages[hit.id],
            previewState: previewStates[hit.id] ?? .notRequested,
            onPreviewVisible: { onPreviewVisible(hit) },
            onPreviewHidden: { onPreviewHidden(hit.id) },
            onSelect: { onSelect(hit.id) },
            onPlay: { onPlay(hit) },
            onSaveToCollection: onSaveToCollection.map { handler in { handler(hit) } }
        )
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(presentation.layout == .gallery ? "Visual browsing" :
                 presentation.layout == .research ? "Evidence results" : "Search results")
                .font(.headline).padding(.horizontal, 12)
            if hits.isEmpty {
                Text(hasSearched ? "No matching moments found. Try a different search." : "Search this library to find matching moments.")
                    .foregroundStyle(.secondary).padding(12)
            } else {
                WorkspaceItems(items: hits, display: presentation.display) { hit in
                    item(hit, compact: false)
                } row: { hit in
                    item(hit, compact: true)
                }
            }
        }
    }
}

struct PersonalDiscoveryHitView: View {
    let hit: ManagedLibraryReply.Hit
    let compact: Bool
    let layout: WorkspaceLayout
    let selected: Bool
    let previewImage: NSImage?
    let previewState: PersonalPreviewCardState
    let onPreviewVisible: () -> Void
    let onPreviewHidden: () -> Void
    let onSelect: () -> Void
    let onPlay: () -> Void
    let onSaveToCollection: (() -> Void)?

    @FocusState private var isSelectButtonFocused: Bool

    init(
        hit: ManagedLibraryReply.Hit,
        compact: Bool,
        layout: WorkspaceLayout,
        selected: Bool,
        previewImage: NSImage? = nil,
        previewState: PersonalPreviewCardState = .notRequested,
        onPreviewVisible: @escaping () -> Void = {},
        onPreviewHidden: @escaping () -> Void = {},
        onSelect: @escaping () -> Void,
        onPlay: @escaping () -> Void,
        onSaveToCollection: (() -> Void)? = nil
    ) {
        self.hit = hit
        self.compact = compact
        self.layout = layout
        self.selected = selected
        self.previewImage = previewImage
        self.previewState = previewState
        self.onPreviewVisible = onPreviewVisible
        self.onPreviewHidden = onPreviewHidden
        self.onSelect = onSelect
        self.onPlay = onPlay
        self.onSaveToCollection = onSaveToCollection
    }

    private var seconds: Double? {
        guard hit.timebase_den > 0, hit.timebase_num > 0 else { return nil }
        return Double(hit.start_pts) * Double(hit.timebase_num) / Double(hit.timebase_den)
    }

    private var title: String {
        seconds.map { String(format: "Candidate at %.1f s", $0) } ?? "Candidate moment"
    }

    var body: some View {
        VStack(alignment: .leading, spacing: compact ? 3 : 9) {
            Button(action: onSelect) {
                VStack(alignment: .leading, spacing: 6) {
                    if compact && (layout == .gallery || layout == .discovery || layout == .research) {
                        HStack(spacing: 8) {
                            if let previewImage {
                                Image(nsImage: previewImage).resizable().scaledToFill()
                                    .frame(width: 52, height: 38).clipped()
                                    .clipShape(RoundedRectangle(cornerRadius: 5))
                            } else {
                                Image(systemName: previewState == .loading ? "hourglass" : "photo")
                                    .frame(width: 52, height: 38)
                                    .foregroundStyle(.secondary)
                                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 5))
                            }
                            Text(previewState.accessibilityDescription)
                                .font(.caption).foregroundStyle(.secondary).lineLimit(1)
                        }
                    }
                    if !compact && (layout == .gallery || layout == .discovery || layout == .research) {
                        if let previewImage {
                            Image(nsImage: previewImage)
                                .resizable()
                                .scaledToFit()
                                .frame(maxWidth: .infinity, maxHeight: 120)
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                        } else {
                            previewPlaceholder
                        }
                    }
                    Text(title).font(.headline)
                    Text(hit.occurrence_id).font(.caption).lineLimit(1)
                    if layout == .research {
                        Text("Score \(hit.score, specifier: "%.3f")")
                        Text("PTS \(hit.start_pts)–\(hit.end_pts_exclusive) · \(hit.timebase_num)/\(hit.timebase_den)")
                            .font(.caption.monospaced())
                    }
                }.frame(maxWidth: .infinity, alignment: .leading).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .focused($isSelectButtonFocused)
            .overlay(RoundedRectangle(cornerRadius: 6)
                .stroke(isSelectButtonFocused ? Color(nsColor: .keyboardFocusIndicatorColor) : Color.clear, lineWidth: 2.5))
            .accessibilityAddTraits(selected ? .isSelected : [])
            HStack(spacing: 8) {
                Button("Play original", systemImage: "play.fill", action: onPlay)
                if let onSaveToCollection {
                    Button("Save", systemImage: "bookmark", action: onSaveToCollection)
                        .controlSize(.small)
                }
            }
        }
        .padding(compact ? 5 : 12)
        .background(selected ? Color.accentColor.opacity(0.12) : Color.secondary.opacity(0.06),
                    in: RoundedRectangle(cornerRadius: 8))
        .overlay(RoundedRectangle(cornerRadius: 8)
            .stroke(selected ? Color.accentColor : Color.secondary.opacity(0.2), lineWidth: selected ? 1.5 : 1))
        .overlay(alignment: .topTrailing) {
            if selected {
                Image(systemName: "checkmark.circle.fill")
                    .font(.caption)
                    .foregroundStyle(Color.accentColor)
                    .padding(compact ? 4 : 6)
                    .accessibilityHidden(true)
            }
        }
        .accessibilityElement(children: .contain)
        .onAppear(perform: onPreviewVisible)
        .onDisappear(perform: onPreviewHidden)
    }

    @ViewBuilder
    private var previewPlaceholder: some View {
        switch previewState {
        case .notRequested:
            Label("Preview not requested", systemImage: "photo")
                .font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
        case .loading:
            ProgressView("Loading preview")
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
        case .available:
            Label("Preview is being displayed", systemImage: "photo")
                .font(.caption).foregroundStyle(.secondary)
        case .unavailable:
            Label("Source preview unavailable", systemImage: "photo.badge.exclamationmark")
                .font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
        case .failed(let code):
            Label("Preview failed · \(code)", systemImage: "exclamationmark.triangle")
                .font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
        }
    }
}

struct PersonalResearchResults: View {
    let model: DiscoveryModel
    let libraryID: String
    let generation: String
    let query: String
    let hits: [ManagedLibraryReply.Hit]
    let selected: String?
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onPreviewVisible: (ManagedLibraryReply.Hit) -> Void
    let onPreviewHidden: (String) -> Void
    let onSelect: (String) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSave: (ManagedLibraryReply.Hit) -> Void

    @State private var sources: [ManagedLibraryReply.CatalogSource] = []
    @State private var sourceCatalogStatus = "Loading source catalog…"
    @State private var hoveredSampleID: String?
    @State private var sampleSelection = PersonalSourceSampleSelection()
    @FocusState private var focusedResearchHitID: String?
    @FocusState private var focusedLocalHitID: String?

    private var selectedHit: ManagedLibraryReply.Hit? {
        hits.first { $0.id == selected } ?? hits.first
    }

    private var selectedSource: ManagedLibraryReply.CatalogSource? {
        guard let selectedHit else { return nil }
        return ResearchResultProjection.sourceContext(in: sources, for: selectedHit)
    }

    var body: some View {
        HStack(alignment: .top, spacing: 0) {
            VStack(alignment: .leading, spacing: 10) {
                Text("Search session").font(.headline)
                Text(query.isEmpty ? "No query entered" : query).font(.callout).lineLimit(3)
                Text("\(hits.count) ranked moments · this index contains sampled windows").font(.caption).foregroundStyle(.secondary)
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 8) {
                        ForEach(hits) { hit in
                            let sourceName = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
                            let timing = SourceTimingFormatting.windowSummary(
                                startPTS: hit.start_pts, endPTSExclusive: hit.end_pts_exclusive,
                                timebaseNumerator: hit.timebase_num,
                                timebaseDenominator: hit.timebase_den, evidenceClass: "MATCHED")
                            let isSelected = selected == hit.id
                            let isFocused = focusedResearchHitID == hit.id
                            Button { onSelect(hit.id) } label: {
                                VStack(alignment: .leading, spacing: 4) {
                                    HStack(alignment: .firstTextBaseline, spacing: 4) {
                                        if isSelected {
                                            Image(systemName: "checkmark.circle.fill")
                                                .font(.caption2)
                                                .foregroundStyle(Color.accentColor)
                                                .accessibilityHidden(true)
                                        }
                                        Text(sourceName).font(.caption.weight(.medium)).lineLimit(1)
                                    }
                                    Text(timing).font(.caption2.monospaced()).lineLimit(2)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading).padding(8)
                                .background(isSelected ? Color.accentColor.opacity(0.14) : Color.secondary.opacity(0.06),
                                            in: RoundedRectangle(cornerRadius: 8))
                                .overlay(RoundedRectangle(cornerRadius: 8)
                                    .stroke(isSelected ? Color.accentColor : Color.clear, lineWidth: 1.5))
                                .overlay(RoundedRectangle(cornerRadius: 8)
                                    .stroke(isFocused ? Color(nsColor: .keyboardFocusIndicatorColor) : Color.clear, lineWidth: 2.5))
                            }
                            .buttonStyle(.plain)
                            .focused($focusedResearchHitID, equals: hit.id)
                            .accessibilityAddTraits(isSelected ? .isSelected : [])
                        }
                    }
                }
            }
            .padding(12).frame(width: 155).frame(maxHeight: .infinity, alignment: .topLeading)
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    if let selectedHit {
                        PersonalDiscoveryHitView(hit: selectedHit, compact: false, layout: .research,
                            selected: true, previewImage: previewImages[selectedHit.id],
                            previewState: previewStates[selectedHit.id] ?? .notRequested,
                            onPreviewVisible: { onPreviewVisible(selectedHit) },
                            onPreviewHidden: { onPreviewHidden(selectedHit.id) },
                            onSelect: { onSelect(selectedHit.id) },
                            onPlay: { onPlay(selectedHit) }, onSaveToCollection: { onSave(selectedHit) })

                        let local = ResearchResultProjection.candidateLocalHits(hits,
                            selectedOccurrenceID: selectedHit.occurrence_id,
                            selectedStreamIndex: selectedHit.stream_index)
                        Text("Candidate-local matches · this query · \(local.count)")
                            .font(.subheadline.weight(.semibold))
                        ScrollView(.horizontal) {
                            LazyHStack(alignment: .top, spacing: 8) {
                                ForEach(local) { hit in
                                    let isSelected = selectedHit.id == hit.id
                                    let isFocused = focusedLocalHitID == hit.id
                                    Button { onSelect(hit.id) } label: {
                                        VStack(alignment: .leading, spacing: 4) {
                                            if let image = previewImages[hit.id] {
                                                Image(nsImage: image).resizable().scaledToFit().frame(width: 112, height: 68)
                                            } else {
                                                Text((previewStates[hit.id] ?? .notRequested).accessibilityDescription)
                                                    .font(.caption2).frame(width: 112, height: 68)
                                            }
                                            Text("PTS \(hit.start_pts) · \(hit.timebase_num)/\(hit.timebase_den)")
                                                .font(.caption2.monospaced())
                                        }
                                        .padding(4)
                                        .background(isSelected ? Color.accentColor.opacity(0.14) : Color.clear,
                                                    in: RoundedRectangle(cornerRadius: 7))
                                        .overlay(RoundedRectangle(cornerRadius: 7)
                                            .stroke(isSelected ? Color.accentColor : Color.clear, lineWidth: 1.5))
                                        .overlay(alignment: .topTrailing) {
                                            if isSelected {
                                                Image(systemName: "checkmark.circle.fill")
                                                    .font(.caption)
                                                    .foregroundStyle(Color.accentColor)
                                                    .background(Color(nsColor: .controlBackgroundColor), in: Circle())
                                                    .padding(4)
                                                    .accessibilityHidden(true)
                                            }
                                        }
                                        .overlay(RoundedRectangle(cornerRadius: 7)
                                            .stroke(isFocused ? Color(nsColor: .keyboardFocusIndicatorColor) : Color.clear, lineWidth: 2.5))
                                    }
                                    .buttonStyle(.plain)
                                    .focused($focusedLocalHitID, equals: hit.id)
                                    .accessibilityAddTraits(isSelected ? .isSelected : [])
                                }
                            }
                        }
                        .focusable()
                        .onMoveCommand { direction in
                            guard !local.isEmpty else { return }
                            let currentIndex = focusedLocalHitID.flatMap { id in local.firstIndex(where: { $0.id == id }) }
                                ?? local.firstIndex(where: { $0.id == selectedHit.id })
                                ?? 0
                            let delta: Int
                            switch direction {
                            case .left: delta = -1
                            case .right: delta = 1
                            default: return
                            }
                            if let nextIndex = ResearchFocusPresentation.steppedSampleIndex(
                                current: currentIndex, delta: delta, count: local.count
                            ) {
                                let nextHit = local[nextIndex]
                                focusedLocalHitID = nextHit.id
                                onSelect(nextHit.id)
                            }
                        }

                        Text("Whole-source indexed samples").font(.subheadline.weight(.semibold))
                        Text("Indexed/cached windows only; this does not represent every native video frame.")
                            .font(.caption).foregroundStyle(.secondary)
                        if let source = selectedSource {
                            PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
                                display: .contactSheet, images: previewImages, states: previewStates,
                                onVisible: onPreviewVisible, onHidden: onPreviewHidden, source: source,
                                showsHoverPreview: true, hoveredSampleID: $hoveredSampleID,
                                sampleSelection: $sampleSelection, onSelect: { sample in
                                    sampleSelection.select(libraryID: libraryID, generation: generation,
                                        occurrenceID: source.occurrence_id,
                                        sourceRevisionID: source.source_revision_id,
                                        windowFingerprint: sample.window_fingerprint)
                                })
                                .id(source.id + generation).frame(maxHeight: 250)
                        } else {
                            Text(sourceCatalogStatus).font(.caption).foregroundStyle(.secondary)
                        }
                    } else {
                        ContentUnavailableView("No research result", systemImage: "magnifyingglass",
                            description: Text("Search the indexed library to inspect a candidate and its source context."))
                    }
                }.padding(12)
            }
        }
        .task(id: libraryID + "|" + generation) {
            sources = []
            sourceCatalogStatus = "Loading source catalog…"
            sampleSelection.reset()
            await loadSourceCatalog()
        }
    }

    @MainActor
    private func loadSourceCatalog() async {
        guard !libraryID.isEmpty, !generation.isEmpty else { return }
        do {
            let reply = try await model.manageLibrary(.library_catalog,
                ["library_id": libraryID, "limit": 50, "offset": 0])
            guard !Task.isCancelled else { return }
            guard reply.library_id == libraryID, reply.generation == generation else {
                sourceCatalogStatus = "Source catalog generation changed; refresh the library."
                return
            }
            guard reply.offset == 0, let page = reply.items else { return }
            sources = page
            sourceCatalogStatus = page.isEmpty ? "No indexed source context is available." : "Source context loaded."
        } catch {
            if !Task.isCancelled { sourceCatalogStatus = "Source catalog unavailable." }
        }
    }
}
