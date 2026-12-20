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

    var body: some View {
        AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
            GroupBox("Video library") {
                ScrollView {
                    VStack(alignment: .leading, spacing: 12) {
                        Text("Registered sources · indexed windows are sampled moments, not every native video frame.")
                            .font(.caption).foregroundStyle(.secondary)
                        if failed { Text("Source catalog unavailable.") }
                        if display == .cards {
                            LazyVGrid(columns: [GridItem(.adaptive(minimum: 220))], alignment: .leading) {
                                ForEach(sources) { source in
                                    if source.index_state == "INDEXED" {
                                        Button { selected = source; hoveredSampleID = nil } label: {
                                            samples(for: source, display: .cards)
                                                .padding(8)
                                                .background(selected?.id == source.id ? Color.accentColor.opacity(0.12) : Color.clear,
                                                            in: RoundedRectangle(cornerRadius: 9))
                                                .overlay(RoundedRectangle(cornerRadius: 9).stroke(
                                                    selected?.id == source.id ? Color.accentColor : Color.secondary.opacity(0.22), lineWidth: 1))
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
                                        Button(source.relative_path) { selected = source; hoveredSampleID = nil }
                                        samples(for: source, display: .filmstrip)
                                    }
                                } else {
                                    Button(source.relative_path) { selected = source; hoveredSampleID = nil }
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
        .task { await load(offset: 0) }
    }

    private func samples(for source: ManagedLibraryReply.CatalogSource) -> some View {
        samples(for: source, display: display)
    }

    private func samples(for source: ManagedLibraryReply.CatalogSource, display: WorkspaceDisplay) -> some View {
        PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
            display: display, images: images, states: states, onVisible: onVisible,
            onHidden: onHidden, source: source, hoveredSampleID: $hoveredSampleID)
    }

    private func samples(
        for source: ManagedLibraryReply.CatalogSource,
        display: WorkspaceDisplay,
        showsHoverPreview: Bool
    ) -> some View {
        PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
            display: display, images: images, states: states, onVisible: onVisible,
            onHidden: onHidden, source: source, showsHoverPreview: showsHoverPreview,
            hoveredSampleID: $hoveredSampleID)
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
    @State private var samples: [ManagedLibraryReply.SourceSample] = []
    @State private var total = 0
    @State private var failed = false

    var body: some View {
        VStack(alignment: .leading) {
            Text("\(source.relative_path) · \(samples.count) of \(total) indexed windows")
            if failed { Text("Indexed windows unavailable.") }
            if display == .cards {
                if let first = samples.first { card(first) }
            } else if display == .contactSheet {
                ScrollView {
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: 155))]) {
                        ForEach(samples) { card($0) }
                    }
                }.frame(maxHeight: 320)
            } else {
                if showsHoverPreview {
                    if let previewSample = samples.first(where: { $0.id == hoveredSampleID }) ?? samples.first,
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
                ScrollView(.horizontal) {
                    LazyHStack { ForEach(samples) { card($0) } }
                }
            }
            if (display != .cards && samples.count < total) || failed {
                Button("Load windows") { Task { await load() } }
            }
        }
        .task { await load() }
    }

    private func card(_ sample: ManagedLibraryReply.SourceSample) -> some View {
        let hit = hit(for: sample)
        return VStack(alignment: .leading) {
            if let image = images[hit.id] {
                Image(nsImage: image).resizable().scaledToFit().frame(width: 150, height: 88)
            } else {
                Text(states[hit.id]?.accessibilityDescription ?? "Preview not requested")
                    .font(.caption).frame(width: 150, height: 88)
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
    }

    private func hit(for sample: ManagedLibraryReply.SourceSample) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: source.occurrence_id, window_fingerprint: sample.window_fingerprint,
            score: 0, start_pts: sample.start_pts, end_pts_exclusive: sample.end_pts_exclusive,
            timebase_num: sample.timebase_num, timebase_den: sample.timebase_den,
            source_revision_id: source.source_revision_id, relative_path: source.relative_path)
    }

    private func load() async {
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
}
