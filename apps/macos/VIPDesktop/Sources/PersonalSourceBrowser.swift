import AppKit
import SwiftUI

struct PersonalSourceBrowser: View {
    let model: DiscoveryModel
    let libraryID: String
    let generation: String
    let display: WorkspaceDisplay
    let images: [String: NSImage]
    let states: [String: PersonalPreviewCardState]
    let onVisible: (ManagedLibraryReply.Hit) -> Void
    let onHidden: (String) -> Void

    @State private var sources: [ManagedLibraryReply.CatalogSource] = []
    @State private var total = 0
    @State private var failed = false
    @State private var selected: ManagedLibraryReply.CatalogSource?
    @State private var hoveredSampleID: String?
    @State private var sampleSelection = PersonalSourceSampleSelection()
    @State private var filterQuery = ""
    @State private var sourceScope = PersonalSourceCatalogProjection.Scope.all
    @State private var catalogContext: PersonalSourceRequestContext?
    @State private var catalogLoadToken: UUID?
    @FocusState private var focusedSourceID: String?

    var body: some View {
        AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
            VStack(alignment: .leading, spacing: 12) {
                VStack(alignment: .leading, spacing: 4) {
                    Text("Video library")
                        .font(.system(size: 25, weight: .semibold))
                    Text("\(filteredSources.count) of \(total) registered sources · indexed windows are sampled moments, not every native video frame.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                HStack(spacing: 10) {
                    TextField("Filter by source path", text: $filterQuery)
                        .textFieldStyle(.roundedBorder)
                        .accessibilityLabel("Filter video sources by path")
                    Picker("Source scope", selection: $sourceScope) {
                        Text("All sources").tag(PersonalSourceCatalogProjection.Scope.all)
                        Text("Indexed").tag(PersonalSourceCatalogProjection.Scope.indexed)
                        Text("Not indexed").tag(PersonalSourceCatalogProjection.Scope.notIndexed)
                    }
                    .labelsHidden()
                    .frame(maxWidth: 180)
                }
                if failed { Text("Source catalog unavailable.").foregroundStyle(.secondary) }
                if !sources.isEmpty && filteredSources.isEmpty {
                    Text(PersonalSourceCatalogProjection.noMatchMessage(
                        loadedCount: sources.count, totalCount: total))
                        .foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, minHeight: 120, alignment: .center)
                } else if display == .cards {
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 320), spacing: 12)],
                              alignment: .leading, spacing: 12) {
                        ForEach(filteredSources) { source in
                            if source.index_state == "INDEXED" {
                                let isSelected = selected?.id == source.id
                                let isFocused = focusedSourceID == source.id
                                Button { select(source) } label: {
                                    samples(for: source, display: .cards)
                                        .padding(8)
                                        .frame(maxWidth: .infinity, minHeight: 236, alignment: .topLeading)
                                        .background(Color(nsColor: .controlBackgroundColor),
                                                    in: RoundedRectangle(cornerRadius: 12))
                                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(
                                            isSelected ? Color.accentColor : Color.secondary.opacity(0.22),
                                            lineWidth: isSelected ? 2 : 1))
                                        .overlay(alignment: .topTrailing) {
                                            if isSelected {
                                                Image(systemName: "checkmark.circle.fill")
                                                    .font(.caption)
                                                    .foregroundStyle(Color.accentColor)
                                                    .background(Color(nsColor: .controlBackgroundColor), in: Circle())
                                                    .padding(6)
                                                    .accessibilityHidden(true)
                                            }
                                        }
                                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(
                                            isFocused ? Color(nsColor: .keyboardFocusIndicatorColor) : Color.clear,
                                            lineWidth: 2.5))
                                }
                                .buttonStyle(.plain)
                                .focused($focusedSourceID, equals: source.id)
                                .accessibilityLabel("\(source.relative_path), indexed source")
                                .accessibilityAddTraits(isSelected ? .isSelected : [])
                            } else {
                                HStack(alignment: .firstTextBaseline, spacing: 8) {
                                    Label(source.relative_path, systemImage: "film")
                                        .foregroundStyle(.secondary)
                                        .lineLimit(2)
                                    Spacer(minLength: 4)
                                    Text(source.index_state)
                                        .font(.caption2.weight(.medium))
                                        .foregroundStyle(.secondary)
                                        .padding(.horizontal, 6)
                                        .padding(.vertical, 2)
                                        .background(Color.secondary.opacity(0.14),
                                                    in: RoundedRectangle(cornerRadius: 4))
                                        .overlay(RoundedRectangle(cornerRadius: 4)
                                            .stroke(Color.secondary.opacity(0.35), lineWidth: 1))
                                }
                                .padding(10)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .background(Color(nsColor: .controlBackgroundColor).opacity(0.6),
                                            in: RoundedRectangle(cornerRadius: 12))
                                .overlay(RoundedRectangle(cornerRadius: 12)
                                    .stroke(Color.secondary.opacity(0.22), lineWidth: 1))
                                .accessibilityElement(children: .combine)
                                .accessibilityHint("Excluded from index")
                            }
                        }
                    }
                } else {
                    ForEach(filteredSources) { source in
                        if display == .filmstrip && source.index_state == "INDEXED" {
                            VStack(alignment: .leading, spacing: 4) {
                                Button(source.relative_path) { select(source) }
                                samples(for: source, display: .filmstrip)
                            }
                        } else {
                            Button(source.relative_path) { select(source) }
                                .disabled(source.index_state != "INDEXED")
                        }
                    }
                }
                if sources.count < total {
                    Button("Load more sources") {
                        guard let context = catalogContext else { return }
                        let offset = sources.count
                        Task { await load(offset: offset, context: context) }
                    }
                }
                if [.contactSheet, .list].contains(display), let selected {
                    if PersonalSourceCatalogProjection.canPreview(indexState: selected.index_state) {
                        samples(for: selected, display: display).id(selected.id + generation)
                    } else {
                        Text("Cached windows are unavailable for this source.")
                            .foregroundStyle(.secondary)
                    }
                }
            }
        } inspection: {
            VStack(alignment: .leading, spacing: 10) {
                Text("Source inspector").font(.headline)
                if let selected {
                    Text(selected.relative_path).font(.subheadline.weight(.semibold))
                    Text(PersonalSourceCatalogProjection.inspectorStatus(indexState: selected.index_state))
                        .font(.caption).foregroundStyle(.secondary)
                    Text("Occurrence \(selected.occurrence_id)")
                        .font(.caption.monospaced()).textSelection(.enabled)
                    Text("Source revision \(selected.source_revision_id)")
                        .font(.caption.monospaced()).textSelection(.enabled)
                    Divider()
                    if PersonalSourceCatalogProjection.canPreview(indexState: selected.index_state) {
                        samples(for: selected, display: .filmstrip, showsHoverPreview: true)
                            .id("inspector-\(selected.id)-\(generation)")
                    } else {
                        Text("This source has no indexed windows available for preview.")
                            .foregroundStyle(.secondary)
                    }
                } else {
                    Text("Select a registered source to inspect its cached windows.")
                        .foregroundStyle(.secondary)
                }
            }
            .padding(12)
        }
        .frame(minHeight: 420)
        .task(id: libraryID + "|" + generation) {
            let context = PersonalSourceRequestContext(requestID: UUID(), libraryID: libraryID,
                generation: generation, occurrenceID: nil, sourceRevisionID: nil)
            catalogContext = context
            sources = []
            total = 0
            failed = false
            selected = nil
            hoveredSampleID = nil
            sampleSelection.reset()
            await load(offset: 0, context: context)
        }
        .onDisappear {
            catalogContext = nil
        }
        .onChange(of: filterQuery) { _, _ in repairSelectionAfterFiltering() }
        .onChange(of: sourceScope) { _, _ in repairSelectionAfterFiltering() }
    }

    private var filteredSources: [ManagedLibraryReply.CatalogSource] {
        sources.filter { PersonalSourceCatalogProjection.matches(
            relativePath: $0.relative_path, indexState: $0.index_state,
            query: filterQuery, scope: sourceScope) }
    }

    private func repairSelectionAfterFiltering() {
        if let selected, filteredSources.contains(where: { $0.id == selected.id }) { return }
        let replacement = filteredSources.first(where: { $0.index_state == "INDEXED" })
            ?? filteredSources.first
        if selected?.id != replacement?.id {
            hoveredSampleID = nil
            sampleSelection.reset()
        }
        selected = replacement
    }

    private func samples(for source: ManagedLibraryReply.CatalogSource) -> some View {
        samples(for: source, display: display)
    }

    private func samples(for source: ManagedLibraryReply.CatalogSource, display: WorkspaceDisplay) -> some View {
        PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
            display: display, images: images, states: states, onVisible: onVisible,
            onHidden: onHidden, source: source, hoveredSampleID: $hoveredSampleID,
            sampleSelection: $sampleSelection, onSelect: { sample in select(source, sample: sample) })
    }

    private func samples(
        for source: ManagedLibraryReply.CatalogSource,
        display: WorkspaceDisplay,
        showsHoverPreview: Bool
    ) -> some View {
        PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
            display: display, images: images, states: states, onVisible: onVisible,
            onHidden: onHidden, source: source, showsHoverPreview: showsHoverPreview,
            hoveredSampleID: $hoveredSampleID, sampleSelection: $sampleSelection,
            onSelect: { sample in select(source, sample: sample) })
    }

    private func select(_ source: ManagedLibraryReply.CatalogSource, sample: ManagedLibraryReply.SourceSample? = nil) {
        selected = source
        hoveredSampleID = nil
        sampleSelection.selectSource(libraryID: libraryID, generation: generation,
            occurrenceID: source.occurrence_id, sourceRevisionID: source.source_revision_id)
        if let sample {
            sampleSelection.select(libraryID: libraryID, generation: generation, occurrenceID: source.occurrence_id,
                sourceRevisionID: source.source_revision_id, windowFingerprint: sample.window_fingerprint)
        }
    }

    private func load(offset: Int, context: PersonalSourceRequestContext) async {
        while catalogLoadToken != nil {
            guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) else { return }
            try? await Task.sleep(for: .milliseconds(20))
        }
        guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled), sources.count == offset else { return }
        let token = UUID()
        catalogLoadToken = token
        defer { if catalogLoadToken == token { catalogLoadToken = nil } }
        do {
            let reply = try await model.manageLibrary(.library_catalog,
                ["library_id": libraryID, "limit": 50, "offset": offset])
            guard context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) else { return }
            guard context.acceptsCatalogGeneration(reply.generation) else { failed = true; return }
            guard
                  reply.library_id == context.libraryID, reply.offset == offset,
                  let page = reply.items, let count = reply.total, sources.count == offset,
                  page.count <= 50, count >= offset + page.count else { return }
            sources.append(contentsOf: page)
            if selected == nil {
                selected = filteredSources.first(where: { $0.index_state == "INDEXED" })
                    ?? filteredSources.first
            }
            total = count
            failed = false
        } catch { if context.isCurrent(catalogContext, taskCancelled: Task.isCancelled) { failed = true } }
    }
}

enum PersonalSourceCatalogProjection {
    enum Scope: Hashable { case all, indexed, notIndexed }

    static func noMatchMessage(loadedCount: Int, totalCount: Int) -> String {
        loadedCount < totalCount
            ? "No loaded sources match. Load more sources to continue searching."
            : "No sources match this filter."
    }

    static func canPreview(indexState: String) -> Bool { indexState == "INDEXED" }

    static func inspectorStatus(indexState: String) -> String {
        canPreview(indexState: indexState)
            ? "Indexed · cached source windows"
            : "\(indexState) · cached windows unavailable"
    }

    static func matches(relativePath: String, indexState: String, query: String, scope: Scope) -> Bool {
        let indexed = indexState == "INDEXED"
        let scopeMatches = switch scope {
        case .all: true
        case .indexed: indexed
        case .notIndexed: !indexed
        }
        let needle = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return scopeMatches && (needle.isEmpty || relativePath.localizedCaseInsensitiveContains(needle))
    }
}

struct PersonalSourceSamples: View {
    let model: DiscoveryModel
    let libraryID: String
    let generation: String
    let display: WorkspaceDisplay
    let images: [String: NSImage]
    let states: [String: PersonalPreviewCardState]
    let onVisible: (ManagedLibraryReply.Hit) -> Void
    let onHidden: (String) -> Void
    let source: ManagedLibraryReply.CatalogSource
    var showsHoverPreview = false
    @Binding var hoveredSampleID: String?
    @Binding var sampleSelection: PersonalSourceSampleSelection
    let onSelect: (ManagedLibraryReply.SourceSample) -> Void
    @State private var samples: [ManagedLibraryReply.SourceSample] = []
    @State private var total = 0
    @State private var failed = false
    @State private var didFinishInitialLoad = false
    @State private var activeLoadToken: UUID?
    @State private var requestContext: PersonalSourceRequestContext?
    @FocusState private var focusedSampleID: String?

    var body: some View {
        VStack(alignment: .leading) {
            if display == .cards {
                HStack(alignment: .firstTextBaseline) {
                    Text(URL(fileURLWithPath: source.relative_path).lastPathComponent)
                        .font(.subheadline.weight(.semibold)).lineLimit(1)
                    Spacer(minLength: 4)
                    Text(source.index_state).font(.caption2).foregroundStyle(.secondary)
                }
            } else {
                Text("\(source.relative_path) · \(samples.count) of \(total) indexed windows")
            }
            if failed { Text("Indexed windows unavailable.") }
            if showsHoverPreview { hoverPreviewContent }
            sampleCollectionContent
            if (display != .cards && samples.count < total) || failed {
                Button("Load windows") {
                    guard let context = requestContext else { return }
                    Task { await load(context: context) }
                }
            }
        }
        .task(id: libraryID + "|" + generation + "|" + source.occurrence_id + "|" + source.source_revision_id) {
            let context = PersonalSourceRequestContext(requestID: UUID(), libraryID: libraryID,
                generation: generation, occurrenceID: source.occurrence_id,
                sourceRevisionID: source.source_revision_id)
            requestContext = context
            samples = []
            total = 0
            failed = false
            didFinishInitialLoad = false
            await load(context: context)
            if context.isCurrent(requestContext, taskCancelled: Task.isCancelled) {
                didFinishInitialLoad = true
            }
            if let identity = matchingSelection { await loadSelectedWindow(identity, context: context) }
        }
        .onChange(of: sampleSelection.identity) { _, identity in
            guard showsHoverPreview, let identity, matchesSource(identity), let context = requestContext else { return }
            Task { await loadSelectedWindow(identity, context: context) }
        }
        .onDisappear {
            requestContext = nil
        }
    }

    @ViewBuilder
    private var sampleCollectionContent: some View {
        if display == .cards {
            if let first = samples.first { card(first) }
        } else {
            Group {
                if display == .contactSheet {
                    ScrollView {
                        LazyVGrid(columns: [GridItem(.adaptive(minimum: 155))]) {
                            ForEach(samples) { card($0) }
                        }
                    }.frame(maxHeight: 320)
                } else {
                    ScrollView(.horizontal) {
                        LazyHStack { ForEach(samples) { card($0) } }
                    }
                }
            }
            .focusable()
            .onMoveCommand { direction in
                switch direction {
                case .left: stepSample(by: -1)
                case .right: stepSample(by: 1)
                default: break
                }
            }
        }
    }

    private func stepSample(by delta: Int) {
        guard !samples.isEmpty else { return }
        let selectedFingerprint = sampleSelection.identity.flatMap { matchesSource($0) ? $0.windowFingerprint : nil }
        let currentIndex = focusedSampleID.flatMap { id in samples.firstIndex(where: { $0.id == id }) }
            ?? selectedFingerprint.flatMap { fp in samples.firstIndex(where: { $0.window_fingerprint == fp }) }
            ?? hoveredSampleID.flatMap { id in samples.firstIndex(where: { $0.id == id }) }
            ?? 0
        guard let nextIndex = ResearchFocusPresentation.steppedSampleIndex(
            current: currentIndex, delta: delta, count: samples.count
        ) else { return }
        let target = samples[nextIndex]
        hoveredSampleID = nil
        focusedSampleID = target.id
        onSelect(target)
    }

    private var matchingSelection: PersonalSourceSampleSelection.Identity? {
        guard showsHoverPreview, let identity = sampleSelection.identity, matchesSource(identity) else { return nil }
        return identity
    }

    private var hoverPreviewSample: ManagedLibraryReply.SourceSample? {
        if let hoveredSampleID, let hovered = samples.first(where: { $0.id == hoveredSampleID }) { return hovered }
        if let focusedSampleID, let focused = samples.first(where: { $0.id == focusedSampleID }) { return focused }
        if let matchingSelection {
            return samples.first(where: { $0.window_fingerprint == matchingSelection.windowFingerprint })
        }
        return samples.first
    }

    @ViewBuilder
    private var hoverPreviewContent: some View {
        if let previewSample = hoverPreviewSample {
            if let image = images[hit(for: previewSample).id] {
                Image(nsImage: image).resizable().scaledToFit().frame(maxWidth: .infinity).frame(height: 150)
                Text(verbatim: SourceTimingFormatting.windowSummary(
                    startPTS: previewSample.start_pts, endPTSExclusive: previewSample.end_pts_exclusive,
                    timebaseNumerator: previewSample.timebase_num, timebaseDenominator: previewSample.timebase_den,
                    evidenceClass: "MATCHED")).font(.caption.monospaced())
            } else {
                Text("Selected sample preview unavailable.").font(.caption).foregroundStyle(.secondary)
            }
        } else if matchingSelection != nil {
            if failed || (didFinishInitialLoad && samples.count >= total) {
                Text("Selected sample unavailable.").font(.caption).foregroundStyle(.secondary)
            } else {
                Text("Loading selected sample…").font(.caption).foregroundStyle(.secondary)
            }
        } else {
            Text("Hover over an available cached sample to preview it.")
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private func matchesSource(_ identity: PersonalSourceSampleSelection.Identity) -> Bool {
        identity.libraryID == libraryID && identity.generation == generation
            && identity.occurrenceID == source.occurrence_id
            && identity.sourceRevisionID == source.source_revision_id
    }

    private func card(_ sample: ManagedLibraryReply.SourceSample) -> some View {
        let hit = hit(for: sample)
        let content = VStack(alignment: .leading) {
            if let image = images[hit.id] {
                Image(nsImage: image).resizable().scaledToFit()
                    .frame(maxWidth: display == .cards ? .infinity : 150)
                    .frame(height: display == .cards ? 160 : 88)
            } else {
                Text(states[hit.id]?.accessibilityDescription ?? "Preview not requested")
                    .font(.caption)
                    .frame(maxWidth: display == .cards ? .infinity : 150)
                    .frame(height: display == .cards ? 160 : 88)
            }
            Text(verbatim: SourceTimingFormatting.windowSummary(
                startPTS: sample.start_pts, endPTSExclusive: sample.end_pts_exclusive,
                timebaseNumerator: sample.timebase_num, timebaseDenominator: sample.timebase_den,
                evidenceClass: "MATCHED")).font(.caption.monospaced())
        }
        .onAppear { onVisible(hit) }
        .onDisappear { onHidden(hit.id) }
        .onHover { inside in
            hoveredSampleID = inside && images[hit.id] != nil ? sample.id : nil
        }
        if display == .cards {
            return AnyView(content.frame(maxWidth: .infinity, alignment: .leading))
        }
        let isSelected = sampleSelection.contains(libraryID: libraryID, generation: generation,
            occurrenceID: source.occurrence_id,
            sourceRevisionID: source.source_revision_id, windowFingerprint: sample.window_fingerprint)
        let isFocused = focusedSampleID == sample.id
        return AnyView(Button { onSelect(sample) } label: {
            content.padding(4)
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
        .focused($focusedSampleID, equals: sample.id)
        .accessibilityLabel("Select \(source.relative_path) sample at PTS \(sample.start_pts)")
        .accessibilityAddTraits(isSelected ? .isSelected : []))
    }

    private func hit(for sample: ManagedLibraryReply.SourceSample) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: source.occurrence_id, window_fingerprint: sample.window_fingerprint,
            score: 0, stream_index: sample.stream_index, start_pts: sample.start_pts,
            end_pts_exclusive: sample.end_pts_exclusive,
            timebase_num: sample.timebase_num, timebase_den: sample.timebase_den,
            source_revision_id: source.source_revision_id, relative_path: source.relative_path)
    }

    private func load(context: PersonalSourceRequestContext) async {
        while activeLoadToken != nil {
            guard context.isCurrent(requestContext, taskCancelled: Task.isCancelled) else { return }
            try? await Task.sleep(for: .milliseconds(20))
        }
        guard context.isCurrent(requestContext, taskCancelled: Task.isCancelled) else { return }
        let token = UUID()
        activeLoadToken = token
        defer { if activeLoadToken == token { activeLoadToken = nil } }
        let offset = samples.count
        let pageSize = display == .cards ? 1 : 32
        do {
            let reply = try await model.manageLibrary(.library_samples, [
                "library_id": libraryID, "generation": generation, "occurrence_id": source.occurrence_id,
                "source_revision_id": source.source_revision_id, "limit": pageSize, "offset": offset
            ])
            guard context.isCurrent(requestContext, taskCancelled: Task.isCancelled) else { return }
            guard reply.library_id == context.libraryID, reply.generation == context.generation,
                  reply.occurrence_id == context.occurrenceID, reply.source_revision_id == context.sourceRevisionID,
                  reply.offset == offset else { failed = true; return }
            guard samples.count == offset, let page = reply.samples,
                  page.count <= pageSize, let count = reply.total, count >= offset + page.count,
                  count == offset || !page.isEmpty else {
                failed = true
                return
            }
            samples.append(contentsOf: page)
            total = count
            failed = false
        } catch { if context.isCurrent(requestContext, taskCancelled: Task.isCancelled) { failed = true } }
    }

    private func loadSelectedWindow(_ identity: PersonalSourceSampleSelection.Identity,
                                    context: PersonalSourceRequestContext) async {
        while context.isCurrent(requestContext, taskCancelled: Task.isCancelled),
            sampleSelection.identity == identity, matchesSource(identity),
            sampleSelection.needsWindowPage(libraryID: libraryID, generation: generation,
                occurrenceID: source.occurrence_id, sourceRevisionID: source.source_revision_id,
                loadedWindowFingerprints: Set(samples.map(\.window_fingerprint)),
                loadedCount: samples.count, totalCount: total) {
            let priorCount = samples.count
            await load(context: context)
            if samples.count <= priorCount { return }
        }
    }
}
