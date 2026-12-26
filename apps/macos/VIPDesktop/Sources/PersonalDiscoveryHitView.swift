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
            }.buttonStyle(.plain)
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

    @State private var catalogState = ResearchSourceCatalogState()
    @State private var catalogContext: PersonalSourceRequestContext?
    @State private var catalogLoadToken: UUID?
    @State private var catalogSelectionTask: Task<Void, Never>?
    @State private var hoveredSampleID: String?
    @State private var sampleSelection = PersonalSourceSampleSelection()

    private var selectedHit: ManagedLibraryReply.Hit? {
        hits.first { $0.id == selected } ?? hits.first
    }

    private var selectedSource: ManagedLibraryReply.CatalogSource? {
        catalogState.sourceContext(for: selectedHit)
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
                            Button { onSelect(hit.id) } label: {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(sourceName).font(.caption.weight(.medium)).lineLimit(1)
                                    Text(timing).font(.caption2.monospaced()).lineLimit(2)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading).padding(8)
                                .background(selected == hit.id ? Color.accentColor.opacity(0.14) : Color.secondary.opacity(0.06),
                                            in: RoundedRectangle(cornerRadius: 8))
                            }.buttonStyle(.plain)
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
                                    }.buttonStyle(.plain)
                                }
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
                            VStack(alignment: .leading, spacing: 6) {
                                Text(catalogState.unresolvedSourceStatus)
                                    .font(.caption).foregroundStyle(.secondary)
                                if catalogState.canRetry {
                                    Button("Retry source catalog") {
                                        retrySourceCatalog()
                                    }
                                    .controlSize(.small)
                                }
                            }
                        }
                    } else {
                        ContentUnavailableView("No research result", systemImage: "magnifyingglass",
                            description: Text("Search the indexed library to inspect a candidate and its source context."))
                    }
                }.padding(12)
            }
        }
        .task(id: libraryID + "|" + generation) {
            catalogSelectionTask?.cancel()
            catalogSelectionTask = nil
            catalogLoadToken = nil
            catalogState.reset()
            sampleSelection.reset()
            guard !libraryID.isEmpty, !generation.isEmpty else {
                catalogContext = nil
                return
            }
            let context = PersonalSourceRequestContext(
                requestID: UUID(),
                libraryID: libraryID,
                generation: generation,
                occurrenceID: nil,
                sourceRevisionID: nil
            )
            catalogContext = context
            await loadSourceCatalog(context: context)
        }
        .onChange(of: selectedHit?.id) { _, _ in
            guard let context = catalogContext,
                  catalogState.shouldLoadNextPage(for: selectedHit),
                  catalogLoadToken == nil else { return }
            catalogSelectionTask?.cancel()
            catalogSelectionTask = Task {
                await loadSourceCatalog(context: context)
            }
        }
        .onDisappear {
            catalogSelectionTask?.cancel()
            catalogSelectionTask = nil
            catalogContext = nil
            catalogLoadToken = nil
        }
    }

    @MainActor
    private func retrySourceCatalog() {
        guard !libraryID.isEmpty, !generation.isEmpty else { return }
        catalogSelectionTask?.cancel()
        catalogLoadToken = nil
        let context = PersonalSourceRequestContext(
            requestID: UUID(),
            libraryID: libraryID,
            generation: generation,
            occurrenceID: nil,
            sourceRevisionID: nil
        )
        catalogContext = context
        catalogState.prepareForRetry()
        catalogSelectionTask = Task {
            await loadSourceCatalog(context: context)
        }
    }

    @MainActor
    private func loadSourceCatalog(context: PersonalSourceRequestContext) async {
        guard !context.libraryID.isEmpty, !context.generation.isEmpty else { return }
        while context.isCurrent(catalogContext, taskCancelled: Task.isCancelled),
              catalogState.shouldLoadNextPage(for: selectedHit) {
            let priorCount = catalogState.sources.count
            let outcome = await loadCatalogPage(context: context)
            guard outcome == .accepted, catalogState.sources.count > priorCount else { return }
        }
    }

    @MainActor
    private func loadCatalogPage(context: PersonalSourceRequestContext) async -> ResearchSourceCatalogState.PageOutcome? {
        while catalogLoadToken != nil {
            guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) else { return nil }
            try? await Task.sleep(for: .milliseconds(20))
        }
        guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled),
              catalogState.shouldLoadNextPage(for: selectedHit) else { return nil }
        let token = UUID()
        catalogLoadToken = token
        defer { if catalogLoadToken == token { catalogLoadToken = nil } }

        let offset = catalogState.nextOffset
        catalogState.beginLoading()
        do {
            let reply = try await model.manageLibrary(.library_catalog, [
                "library_id": context.libraryID,
                "limit": ResearchSourceCatalogState.pageSize,
                "offset": offset,
            ])
            guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) else { return nil }
            return catalogState.applyPage(
                ResearchSourceCatalogState.PageReply(reply),
                expectedOffset: offset,
                context: context
            )
        } catch {
            if context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) {
                catalogState.markUnavailable()
            }
            return nil
        }
    }
}
