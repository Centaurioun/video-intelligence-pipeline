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

    var body: some View {
        AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
            VStack(alignment: .leading, spacing: 12) {
                VStack(alignment: .leading, spacing: 4) {
                    Text("Video library")
                        .font(.system(size: 25, weight: .semibold))
                    Text("\(total) registered sources · indexed windows are sampled moments, not every native video frame.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                if failed { Text("Source catalog unavailable.").foregroundStyle(.secondary) }
                if display == .cards {
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 320), spacing: 12)],
                              alignment: .leading, spacing: 12) {
                        ForEach(sources) { source in
                            if source.index_state == "INDEXED" {
                                Button { select(source) } label: {
                                    samples(for: source, display: .cards)
                                        .padding(8)
                                        .frame(maxWidth: .infinity, minHeight: 236, alignment: .topLeading)
                                        .background(Color(nsColor: .controlBackgroundColor),
                                                    in: RoundedRectangle(cornerRadius: 12))
                                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(
                                            selected?.id == source.id ? Color.accentColor : Color.secondary.opacity(0.22),
                                            lineWidth: selected?.id == source.id ? 2 : 1))
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel("\(source.relative_path), indexed source")
                                .accessibilityAddTraits(selected?.id == source.id ? .isSelected : [])
                            } else {
                                Label(source.relative_path, systemImage: "film")
                                    .foregroundStyle(.secondary)
                                    .accessibilityHint("Excluded from index")
                            }
                        }
                    }
                } else {
                    ForEach(sources) { source in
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
                    Button("More sources") { Task { await load(offset: sources.count) } }
                }
                if [.contactSheet, .list].contains(display), let selected {
                    samples(for: selected, display: display).id(selected.id + generation)
                }
            }
        } inspection: {
            VStack(alignment: .leading, spacing: 10) {
                Text("Source inspector").font(.headline)
                if let selected {
                    Text(selected.relative_path).font(.subheadline.weight(.semibold))
                    Text("Indexed · cached source windows").font(.caption).foregroundStyle(.secondary)
                    Text("Occurrence \(selected.occurrence_id)")
                        .font(.caption.monospaced()).textSelection(.enabled)
                    Text("Source revision \(selected.source_revision_id)")
                        .font(.caption.monospaced()).textSelection(.enabled)
                    Divider()
                    samples(for: selected, display: .filmstrip, showsHoverPreview: true)
                        .id("inspector-\(selected.id)-\(generation)")
                } else {
                    Text("Select a registered source to inspect its cached windows.")
                        .foregroundStyle(.secondary)
                }
            }
            .padding(12)
        }
        .frame(minHeight: 420)
        .task(id: libraryID + "|" + generation) {
            sources = []
            total = 0
            failed = false
            selected = nil
            hoveredSampleID = nil
            sampleSelection.reset()
            await load(offset: 0)
        }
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

    private func load(offset: Int) async {
        do {
            let reply = try await model.manageLibrary(.library_catalog,
                ["library_id": libraryID, "limit": 50, "offset": offset])
            guard !Task.isCancelled, reply.library_id == libraryID, reply.offset == offset,
                  let page = reply.items, let count = reply.total, sources.count == offset,
                  page.count <= 50, count >= offset + page.count else { return }
            sources.append(contentsOf: page)
            if selected == nil { selected = page.first(where: { $0.index_state == "INDEXED" }) }
            total = count
            failed = false
        } catch { if !Task.isCancelled { failed = true } }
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
    @State private var activeLoadToken: UUID?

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
            if showsHoverPreview {
                if let previewSample = samples.first(where: { $0.id == hoveredSampleID })
                    ?? samples.first(where: { sampleSelection.contains(libraryID: libraryID, generation: generation,
                        occurrenceID: source.occurrence_id,
                        sourceRevisionID: source.source_revision_id, windowFingerprint: $0.window_fingerprint) })
                    ?? samples.first,
                   let image = images[hit(for: previewSample).id] {
                    Image(nsImage: image).resizable().scaledToFit().frame(maxWidth: .infinity).frame(height: 150)
                    Text(verbatim: SourceTimingFormatting.windowSummary(
                        startPTS: previewSample.start_pts, endPTSExclusive: previewSample.end_pts_exclusive,
                        timebaseNumerator: previewSample.timebase_num, timebaseDenominator: previewSample.timebase_den,
                        evidenceClass: "MATCHED")).font(.caption.monospaced())
                } else {
                    Text("Hover over an available cached sample to preview it.")
                        .font(.caption).foregroundStyle(.secondary)
                }
            }
            if display == .cards {
                if let first = samples.first { card(first) }
            } else if display == .contactSheet {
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
            if (display != .cards && samples.count < total) || failed {
                Button("Load windows") { Task { await load() } }
            }
        }
        .task(id: libraryID + "|" + generation + "|" + source.occurrence_id + "|" + source.source_revision_id) {
            samples = []
            total = 0
            failed = false
            await load()
        }
        .onChange(of: sampleSelection.windowFingerprint) { _, fingerprint in
            guard showsHoverPreview, let fingerprint else { return }
            Task { await loadSelectedWindow(fingerprint) }
        }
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
        return AnyView(Button { onSelect(sample) } label: {
            content.padding(4)
                .background(sampleSelection.contains(libraryID: libraryID, generation: generation,
                    occurrenceID: source.occurrence_id,
                    sourceRevisionID: source.source_revision_id, windowFingerprint: sample.window_fingerprint)
                    ? Color.accentColor.opacity(0.14) : Color.clear, in: RoundedRectangle(cornerRadius: 7))
        }.buttonStyle(.plain).accessibilityLabel("Select \(source.relative_path) sample at PTS \(sample.start_pts)"))
    }

    private func hit(for sample: ManagedLibraryReply.SourceSample) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: source.occurrence_id, window_fingerprint: sample.window_fingerprint,
            score: 0, stream_index: sample.stream_index, start_pts: sample.start_pts,
            end_pts_exclusive: sample.end_pts_exclusive,
            timebase_num: sample.timebase_num, timebase_den: sample.timebase_den,
            source_revision_id: source.source_revision_id, relative_path: source.relative_path)
    }

    private func load() async {
        guard activeLoadToken == nil else { return }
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
            guard !Task.isCancelled, reply.library_id == libraryID, reply.generation == generation,
                  reply.occurrence_id == source.occurrence_id, reply.source_revision_id == source.source_revision_id,
                  reply.offset == offset, samples.count == offset, let page = reply.samples,
                  page.count <= pageSize, let count = reply.total, count >= offset + page.count else { return }
            samples.append(contentsOf: page)
            total = count
            failed = false
        } catch { if !Task.isCancelled { failed = true } }
    }

    private func loadSelectedWindow(_ fingerprint: String) async {
        while !Task.isCancelled && sampleSelection.windowFingerprint == fingerprint &&
            ResearchResultProjection.shouldLoadNextSamplePage(selectedWindowFingerprint: fingerprint,
                loadedWindowFingerprints: Set(samples.map(\.window_fingerprint)),
                loadedCount: samples.count, totalCount: total) {
            if activeLoadToken != nil {
                try? await Task.sleep(for: .milliseconds(20))
                continue
            }
            let priorCount = samples.count
            await load()
            if samples.count <= priorCount { return }
        }
    }
}
