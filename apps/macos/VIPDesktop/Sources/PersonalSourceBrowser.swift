import SwiftUI

struct PersonalSourceBrowser: View {
    let model: DiscoveryModel
    let libraryID: String
    let generation: String

    @State private var sources: [ManagedLibraryReply.CatalogSource] = []
    @State private var total = 0
    @State private var failed = false
    @State private var selected: ManagedLibraryReply.CatalogSource?

    var body: some View {
        GroupBox("Indexed sources") {
            VStack(alignment: .leading) {
                if failed { Text("Source catalog unavailable.") }
                ForEach(sources) { source in
                    Button(source.relative_path) { selected = source }
                        .disabled(source.index_state != "INDEXED")
                }
                if sources.count < total {
                    Button("More sources") { Task { await load(offset: sources.count) } }
                }
                if let selected {
                    PersonalSourceSamples(model: model, libraryID: libraryID, generation: generation,
                                          source: selected).id(selected.id)
                }
            }
        }
        .task { await load(offset: 0) }
    }

    private func load(offset: Int) async {
        do {
            let reply = try await model.manageLibrary(.library_catalog,
                ["library_id": libraryID, "limit": 50, "offset": offset])
            guard !Task.isCancelled, reply.library_id == libraryID, reply.offset == offset,
                  let page = reply.items, let count = reply.total, sources.count == offset,
                  page.count <= 50, count >= offset + page.count else { return }
            sources.append(contentsOf: page)
            total = count
            failed = false
        } catch { if !Task.isCancelled { failed = true } }
    }
}

private struct PersonalSourceSamples: View {
    let model: DiscoveryModel
    let libraryID: String
    let generation: String
    let source: ManagedLibraryReply.CatalogSource
    @State private var samples: [ManagedLibraryReply.SourceSample] = []
    @State private var total = 0
    @State private var failed = false

    var body: some View {
        VStack(alignment: .leading) {
            Text("\(source.relative_path) · \(samples.count) of \(total) indexed windows")
            if failed { Text("Indexed windows unavailable.") }
            ScrollView(.horizontal) {
                LazyHStack {
                    ForEach(samples) { sample in
                        Text(verbatim: SourceTimingFormatting.windowSummary(
                            startPTS: sample.start_pts, endPTSExclusive: sample.end_pts_exclusive,
                            timebaseNumerator: sample.timebase_num, timebaseDenominator: sample.timebase_den,
                            evidenceClass: "MATCHED"))
                            .font(.caption.monospaced())
                    }
                }
            }
            if samples.count < total || failed {
                Button("Load windows") { Task { await load() } }
            }
        }
        .task { await load() }
    }

    private func load() async {
        let offset = samples.count
        do {
            let reply = try await model.manageLibrary(.library_samples, [
                "library_id": libraryID, "generation": generation, "occurrence_id": source.occurrence_id,
                "source_revision_id": source.source_revision_id, "limit": 32, "offset": offset
            ])
            guard !Task.isCancelled, reply.library_id == libraryID, reply.generation == generation,
                  reply.occurrence_id == source.occurrence_id, reply.source_revision_id == source.source_revision_id,
                  reply.offset == offset, samples.count == offset, let page = reply.samples,
                  page.count <= 32, let count = reply.total, count >= offset + page.count else { return }
            samples.append(contentsOf: page)
            total = count
            failed = false
        } catch { if !Task.isCancelled { failed = true } }
    }
}
