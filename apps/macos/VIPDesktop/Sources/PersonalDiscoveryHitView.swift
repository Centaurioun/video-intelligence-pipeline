import AppKit
import SwiftUI

enum PersonalPreviewCardState: Equatable, Sendable {
    case notRequested
    case loading
    case available
    case unavailable
    case failed(String)

    func resolved(hasImage: Bool) -> Self {
        if self == .available && !hasImage {
            return .notRequested
        }
        return self
    }

    var accessibilityDescription: String {
        switch self {
        case .notRequested: "Preview not requested"
        case .loading: "Loading preview"
        case .available: "Preview available"
        case .unavailable: "Preview unavailable for this source sample"
        case .failed(let code): "Preview failed: \(code)"
        }
    }

    static func resolved(hasCachedImage: Bool, recordedState: Self?) -> Self {
        if hasCachedImage { return .available }
        if case .available = recordedState { return .unavailable }
        return recordedState ?? .notRequested
    }
}

struct PersonalDiscoveryResults: View {
    let hits: [ManagedLibraryReply.Hit]
    let presentation: WorkspacePresentation
    let selected: String?
    let pinned: String?
    let hasSearched: Bool
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onPreviewVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onPreviewHidden: (PersonalPreviewHiddenEvent) -> Void
    let onSelect: (String) -> Void
    let onTogglePin: ((String) -> Void)?
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)?

    init(
        hits: [ManagedLibraryReply.Hit],
        presentation: WorkspacePresentation,
        selected: String?,
        pinned: String? = nil,
        hasSearched: Bool,
        previewImages: [String: NSImage] = [:],
        previewStates: [String: PersonalPreviewCardState] = [:],
        onPreviewVisible: @escaping (PersonalPreviewVisibilityEvent) -> Void = { _ in },
        onPreviewHidden: @escaping (PersonalPreviewHiddenEvent) -> Void = { _ in },
        onSelect: @escaping (String) -> Void,
        onTogglePin: ((String) -> Void)? = nil,
        onPlay: @escaping (ManagedLibraryReply.Hit) -> Void,
        onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)? = nil
    ) {
        self.hits = hits
        self.presentation = presentation
        self.selected = selected
        self.pinned = pinned
        self.hasSearched = hasSearched
        self.previewImages = previewImages
        self.previewStates = previewStates
        self.onPreviewVisible = onPreviewVisible
        self.onPreviewHidden = onPreviewHidden
        self.onSelect = onSelect
        self.onTogglePin = onTogglePin
        self.onPlay = onPlay
        self.onSaveToCollection = onSaveToCollection
    }

    private func item(_ hit: ManagedLibraryReply.Hit, compact: Bool) -> some View {
        let image = previewImages[hit.id]
        return PersonalDiscoveryHitView(
            hit: hit,
            compact: compact,
            layout: presentation.layout,
            selected: selected == hit.id,
            pinned: pinned == hit.id,
            previewImage: image,
            previewState: PersonalPreviewCardState.resolved(
                hasCachedImage: image != nil,
                recordedState: previewStates[hit.id]
            ),
            onPreviewVisible: onPreviewVisible,
            onPreviewHidden: onPreviewHidden,
            onSelect: { onSelect(hit.id) },
            onTogglePin: onTogglePin.map { handler in { handler(hit.id) } },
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
    let pinned: Bool
    let previewImage: NSImage?
    let previewState: PersonalPreviewCardState
    let onPreviewVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onPreviewHidden: (PersonalPreviewHiddenEvent) -> Void
    let onSelect: () -> Void
    let onTogglePin: (() -> Void)?
    let onPlay: () -> Void
    let onSaveToCollection: (() -> Void)?

    private enum FocusTarget: Hashable { case select }
    @FocusState private var focusedTarget: FocusTarget?

    init(
        hit: ManagedLibraryReply.Hit,
        compact: Bool,
        layout: WorkspaceLayout,
        selected: Bool,
        pinned: Bool = false,
        previewImage: NSImage? = nil,
        previewState: PersonalPreviewCardState = .notRequested,
        onPreviewVisible: @escaping (PersonalPreviewVisibilityEvent) -> Void = { _ in },
        onPreviewHidden: @escaping (PersonalPreviewHiddenEvent) -> Void = { _ in },
        onSelect: @escaping () -> Void,
        onTogglePin: (() -> Void)? = nil,
        onPlay: @escaping () -> Void,
        onSaveToCollection: (() -> Void)? = nil
    ) {
        self.hit = hit
        self.compact = compact
        self.layout = layout
        self.selected = selected
        self.pinned = pinned
        self.previewImage = previewImage
        self.previewState = previewState
        self.onPreviewVisible = onPreviewVisible
        self.onPreviewHidden = onPreviewHidden
        self.onSelect = onSelect
        self.onTogglePin = onTogglePin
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

    private var resolvedPreviewState: PersonalPreviewCardState {
        previewState.resolved(hasImage: previewImage != nil)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: compact ? 3 : 9) {
            Button {
                focusedTarget = .select
                onSelect()
            } label: {
                VStack(alignment: .leading, spacing: 6) {
                    if compact && (layout == .gallery || layout == .discovery || layout == .research) {
                        HStack(spacing: 8) {
                            if let previewImage {
                                Image(nsImage: previewImage).resizable().scaledToFill()
                                    .frame(width: 52, height: 38).clipped()
                                    .clipShape(RoundedRectangle(cornerRadius: 5))
                            } else {
                                Image(systemName: resolvedPreviewState == .loading ? "hourglass" : "photo")
                                    .frame(width: 52, height: 38)
                                    .foregroundStyle(.secondary)
                                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 5))
                            }
                            Text(resolvedPreviewState.accessibilityDescription)
                                .font(.caption).foregroundStyle(.secondary).lineLimit(1)
                        }
                    }
                    if !compact && (layout == .gallery || layout == .discovery || layout == .research) {
                        if let previewImage {
                            Image(nsImage: previewImage)
                                .resizable()
                                .scaledToFit()
                                .frame(maxWidth: .infinity, maxHeight: 168)
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                        } else {
                            previewPlaceholder
                        }
                    }
                    Text(title).font(.headline)
                    if let path = hit.relative_path, !path.isEmpty {
                        Text(path).font(.caption).lineLimit(1).truncationMode(.middle)
                    }
                    if layout == .research {
                        Text("Score \(hit.score, specifier: "%.3f")")
                        Text(verbatim: hit.windowTiming)
                            .font(.caption.monospaced())
                    }
                }
                .padding(compact ? 4 : 6)
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .personalSelectableSurface(
                isSelected: selected,
                focusValue: FocusTarget.select,
                focused: $focusedTarget,
                cornerRadius: 8,
                badgeStyle: .topTrailing,
                selectionBadgeText: compact ? nil : "Selected",
                unselectedFill: .clear,
                selectedFill: Color.accentColor.opacity(0.12)
            )
            HStack(spacing: 8) {
                Button("Play original", systemImage: "play.fill", action: onPlay)
                if let onTogglePin {
                    Button(pinned ? "Unpin" : "Pin", systemImage: pinned ? "pin.slash" : "pin", action: onTogglePin)
                        .controlSize(.small)
                        .accessibilityLabel(pinned ? "Unpin moment from comparison" : "Pin moment for comparison")
                        .accessibilityValue(pinned ? "Pinned" : "Not pinned")
                        .accessibilityAddTraits(pinned ? .isSelected : [])
                }
                if let onSaveToCollection {
                    Button("Save", systemImage: "bookmark", action: onSaveToCollection)
                        .controlSize(.small)
                }
            }
        }
        .padding(compact ? 5 : 12)
        .background(selected ? Color.accentColor.opacity(0.08) : Color.secondary.opacity(0.06),
                    in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .strokeBorder(selected ? Color.accentColor : Color.secondary.opacity(0.24),
                              lineWidth: selected ? 2 : 1)
        )
        .accessibilityElement(children: .contain)
        .personalPreviewLifecycle(
            hit: hit,
            hasCachedImage: previewImage != nil,
            previewState: resolvedPreviewState,
            onVisible: onPreviewVisible,
            onHidden: onPreviewHidden
        )
    }

    @ViewBuilder
    private var previewPlaceholder: some View {
        switch resolvedPreviewState {
        case .notRequested, .available:
            Label("Preview not requested", systemImage: "photo")
                .font(.caption).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
        case .loading:
            ProgressView("Loading preview")
                .frame(maxWidth: .infinity, minHeight: 72)
                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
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
    let pinned: String?
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onPreviewVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onPreviewHidden: (PersonalPreviewHiddenEvent) -> Void
    let onSelect: (String) -> Void
    let onTogglePin: ((String) -> Void)?
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSave: (ManagedLibraryReply.Hit) -> Void

    init(
        model: DiscoveryModel,
        libraryID: String,
        generation: String,
        query: String,
        hits: [ManagedLibraryReply.Hit],
        selected: String?,
        pinned: String? = nil,
        previewImages: [String: NSImage],
        previewStates: [String: PersonalPreviewCardState],
        onPreviewVisible: @escaping (PersonalPreviewVisibilityEvent) -> Void,
        onPreviewHidden: @escaping (PersonalPreviewHiddenEvent) -> Void,
        onSelect: @escaping (String) -> Void,
        onTogglePin: ((String) -> Void)? = nil,
        onPlay: @escaping (ManagedLibraryReply.Hit) -> Void,
        onSave: @escaping (ManagedLibraryReply.Hit) -> Void
    ) {
        self.model = model
        self.libraryID = libraryID
        self.generation = generation
        self.query = query
        self.hits = hits
        self.selected = selected
        self.pinned = pinned
        self.previewImages = previewImages
        self.previewStates = previewStates
        self.onPreviewVisible = onPreviewVisible
        self.onPreviewHidden = onPreviewHidden
        self.onSelect = onSelect
        self.onTogglePin = onTogglePin
        self.onPlay = onPlay
        self.onSave = onSave
    }

    private struct SourceLookupKey: Hashable {
        let libraryID: String
        let generation: String
        let hitID: String?
        let occurrenceID: String?
        let sourceRevisionID: String?
    }

    @State private var sourceCatalogCache = ResearchSourceCatalogCache()
    @State private var hoveredSampleID: String?
    @State private var sampleSelection = PersonalSourceSampleSelection()
    @FocusState private var focusedRowID: String?
    @FocusState private var focusedLocalHitID: String?

    private var selectedHit: ManagedLibraryReply.Hit? {
        hits.first { $0.id == selected } ?? hits.first
    }

    private var selectedSource: ManagedLibraryReply.CatalogSource? {
        guard let selectedHit else { return nil }
        return sourceCatalogCache.source(for: selectedHit)
    }

    private var sourceLookupKey: SourceLookupKey {
        SourceLookupKey(
            libraryID: libraryID,
            generation: generation,
            hitID: selectedHit?.id,
            occurrenceID: selectedHit?.occurrence_id,
            sourceRevisionID: selectedHit?.source_revision_id
        )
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
                            let timing = hit.windowTiming
                            Button {
                                focusedRowID = hit.id
                                onSelect(hit.id)
                            } label: {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(sourceName).font(.caption.weight(.medium)).lineLimit(1)
                                    Text(timing).font(.caption2.monospaced()).lineLimit(2)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading).padding(8)
                            }
                            .buttonStyle(.plain)
                            .personalSelectableSurface(
                                isSelected: selected == hit.id,
                                focusValue: hit.id,
                                focused: $focusedRowID,
                                cornerRadius: 8,
                                badgeStyle: .inlineTrailing,
                                unselectedFill: Color.secondary.opacity(0.06),
                                selectedFill: Color.accentColor.opacity(0.14)
                            )
                            .accessibilityLabel("\(sourceName), \(timing)")
                        }
                    }
                }
            }
            .padding(12).frame(width: 155).frame(maxHeight: .infinity, alignment: .topLeading)
            Divider()
            ScrollView {
                VStack(alignment: .leading, spacing: 12) {
                    if let selectedHit {
                        let selectedImage = previewImages[selectedHit.id]
                        PersonalDiscoveryHitView(
                            hit: selectedHit,
                            compact: false,
                            layout: .research,
                            selected: true,
                            pinned: pinned == selectedHit.id,
                            previewImage: selectedImage,
                            previewState: PersonalPreviewCardState.resolved(
                                hasCachedImage: selectedImage != nil,
                                recordedState: previewStates[selectedHit.id]
                            ),
                            onPreviewVisible: onPreviewVisible,
                            onPreviewHidden: onPreviewHidden,
                            onSelect: { onSelect(selectedHit.id) },
                            onTogglePin: onTogglePin.map { handler in { handler(selectedHit.id) } },
                            onPlay: { onPlay(selectedHit) },
                            onSaveToCollection: { onSave(selectedHit) }
                        )
                        .id(selectedHit.id)

                        let local = ResearchResultProjection.candidateLocalHits(hits,
                            selectedOccurrenceID: selectedHit.occurrence_id,
                            selectedStreamIndex: selectedHit.stream_index)
                        Text("Candidate-local matches · this query · \(local.count)")
                            .font(.subheadline.weight(.semibold))
                        candidateLocalStrip(local: local, selectedHit: selectedHit)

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
                            Text(sourceCatalogCache.statusMessage(for: selectedHit))
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    } else {
                        ContentUnavailableView("No research result", systemImage: "magnifyingglass",
                            description: Text("Search the indexed library to inspect a candidate and its source context."))
                    }
                }.padding(12)
            }
        }
        .task(id: sourceLookupKey) {
            if sourceCatalogCache.bind(libraryID: libraryID, generation: generation) {
                sampleSelection.reset()
            }
            guard let hit = selectedHit else { return }
            await loadSourceContext(for: hit)
        }
    }

    private func candidateLocalStrip(local: [ManagedLibraryReply.Hit], selectedHit: ManagedLibraryReply.Hit) -> some View {
        let activeIndex = PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
            sampleIDs: local.map(\.id),
            focusedID: focusedLocalHitID,
            selectedID: selectedHit.id,
            hoveredID: nil
        ) ?? 0
        return PersonalKeyboardSampleScrubber(
            sampleCount: local.count,
            activeIndex: activeIndex,
            accessibilityLabel: "Candidate-local matches strip",
            onStepIndex: { nextIndex in
                guard local.indices.contains(nextIndex) else { return }
                let target = local[nextIndex]
                focusedLocalHitID = target.id
                onSelect(target.id)
            },
            onFocusActivate: {
                guard local.indices.contains(activeIndex) else { return }
                onSelect(local[activeIndex].id)
            }
        ) {
            ScrollView(.horizontal) {
                LazyHStack(alignment: .top, spacing: 8) {
                    ForEach(local) { hit in
                        let image = previewImages[hit.id]
                        let state = PersonalPreviewCardState.resolved(
                            hasCachedImage: image != nil,
                            recordedState: previewStates[hit.id]
                        )
                        let timing = SourceTimingFormatting.sampleTiming(
                            pts: hit.start_pts,
                            timebaseNumerator: hit.timebase_num,
                            timebaseDenominator: hit.timebase_den
                        )
                        Button {
                            focusedLocalHitID = hit.id
                            onSelect(hit.id)
                        } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                if let image {
                                    Image(nsImage: image).resizable().scaledToFit().frame(width: 112, height: 68)
                                } else {
                                    Text(state.accessibilityDescription)
                                        .font(.caption2).frame(width: 112, height: 68)
                                }
                                Text(verbatim: timing)
                                    .font(.caption2.monospaced())
                            }
                            .padding(4)
                        }
                        .buttonStyle(.plain)
                        .personalSelectableSurface(
                            isSelected: selectedHit.id == hit.id,
                            focusValue: hit.id,
                            focused: $focusedLocalHitID,
                            cornerRadius: 7,
                            badgeStyle: .topTrailing,
                            unselectedFill: Color.secondary.opacity(0.06),
                            selectedFill: Color.accentColor.opacity(0.14)
                        )
                        .accessibilityLabel("Candidate-local match at \(timing)")
                        .personalPreviewLifecycle(
                            hit: hit,
                            hasCachedImage: image != nil,
                            previewState: state,
                            onVisible: onPreviewVisible,
                            onHidden: onPreviewHidden
                        )
                    }
                }
                .padding(.vertical, 2)
            }
        }
    }

    @MainActor
    private func loadSourceContext(for hit: ManagedLibraryReply.Hit) async {
        let expectedLibraryID = libraryID
        let expectedGeneration = generation
        let expectedHitID = hit.id
        guard !expectedLibraryID.isEmpty, !expectedGeneration.isEmpty else {
            sourceCatalogCache.markUnavailable(
                expectedLibraryID: expectedLibraryID,
                expectedGeneration: expectedGeneration,
                for: hit
            )
            return
        }
        guard sourceCatalogCache.beginLookup(for: hit) else { return }
        guard let arguments = ResearchResultProjection.catalogLookupArguments(
            libraryID: expectedLibraryID,
            for: hit
        ) else {
            sourceCatalogCache.markUnavailable(
                expectedLibraryID: expectedLibraryID,
                expectedGeneration: expectedGeneration,
                for: hit
            )
            return
        }
        do {
            let reply = try await model.manageLibrary(.library_catalog, arguments)
            guard !Task.isCancelled,
                  libraryID == expectedLibraryID,
                  generation == expectedGeneration,
                  selectedHit?.id == expectedHitID else { return }
            sourceCatalogCache.applyReply(
                reply,
                expectedLibraryID: expectedLibraryID,
                expectedGeneration: expectedGeneration,
                for: hit
            )
        } catch {
            guard !Task.isCancelled,
                  libraryID == expectedLibraryID,
                  generation == expectedGeneration,
                  selectedHit?.id == expectedHitID else { return }
            sourceCatalogCache.markUnavailable(
                expectedLibraryID: expectedLibraryID,
                expectedGeneration: expectedGeneration,
                for: hit
            )
        }
    }
}
