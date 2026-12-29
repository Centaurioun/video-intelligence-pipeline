import SwiftUI

struct AllVideosMatch: Identifiable {
    let library: ManagedLibraryReply.Item
    let generation: String
    let hit: ManagedLibraryReply.Hit
    var id: String { library.id + ":" + generation + ":" + hit.id }

    static func ranked(_ input: [Self]) -> [Self] {
        Array(input.sorted {
            if $0.hit.score != $1.hit.score { return $0.hit.score > $1.hit.score }
            if $0.library.id != $1.library.id { return $0.library.id < $1.library.id }
            return false
        }.prefix(10))
    }
}

private struct AllVideosThumbnail: View {
    let match: AllVideosMatch
    let model: DiscoveryModel
    @State private var image: NSImage?

    var body: some View {
        ZStack {
            Color.secondary.opacity(0.08)
            if let image { Image(nsImage: image).resizable().scaledToFit() }
            else { Image(systemName: "film").foregroundStyle(.secondary) }
        }
        .frame(width: 144, height: 81)
        .clipShape(RoundedRectangle(cornerRadius: 6))
        .task(id: match.id) {
            image = nil
            let result = await model.fetchPersonalPreviewImage(
                libraryID: match.library.id, generationID: match.generation, hit: match.hit)
            if !Task.isCancelled, case .available(let value) = result { image = value }
        }
    }
}

struct AllVideosView: View {
    @ObservedObject var model: DiscoveryModel
    let libraries: [ManagedLibraryReply.Item]
    @Binding var query: String
    let inspect: (AllVideosMatch) -> Void
    @State private var results: [AllVideosMatch] = []
    @State private var request: UUID?
    @State private var searching = false
    @State private var message = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Image(systemName: "magnifyingglass")
                TextField("Describe a scene, action or subject", text: $query)
                    .textFieldStyle(.roundedBorder).onSubmit { submit() }
                Button("Find moments") { submit() }
                    .disabled(searching || query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                if searching { ProgressView().controlSize(.small) }
            }
            Text(message.isEmpty ? "Search across \(libraries.count) folders" : message)
                .font(.callout).foregroundStyle(.secondary)
            ScrollView {
                LazyVStack(spacing: 8) {
                    ForEach(results) { match in
                        Button { inspect(match) } label: {
                            HStack(spacing: 14) {
                                AllVideosThumbnail(match: match, model: model)
                                VStack(alignment: .leading, spacing: 5) {
                                    Text(match.hit.relative_path ?? match.library.name).font(.headline).lineLimit(1)
                                    Label(match.library.name, systemImage: "folder")
                                    Text(match.hit.windowTiming).font(.caption).foregroundStyle(.secondary)
                                }
                                Spacer()
                                Image(systemName: "chevron.right")
                            }.padding(8).contentShape(Rectangle())
                        }.buttonStyle(.plain).help("Inspect this moment in its folder")
                    }
                }
            }
        }
        .onChange(of: query) { reset() }
        .task(id: request) {
            guard let token = request else { return }
            await run(token)
        }
    }

    private func reset() {
        request = nil
        searching = false
        results = []
        message = ""
    }

    private func submit() {
        guard !searching, !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        reset()
        searching = true
        request = UUID()
    }

    private func run(_ token: UUID) async {
        let text = query
        var found: [AllVideosMatch] = []
        var missing = 0
        for library in libraries {
            guard !Task.isCancelled, token == request else { return }
            do {
                let reply = try await model.manageLibrary(.library_search,
                    ["library_id": library.id, "query": text, "top_k": 10])
                guard let generation = reply.generation, let hits = reply.hits else {
                    missing += 1
                    continue
                }
                if reply.coverage == "PARTIAL" { missing += 1 }
                found += hits.map { AllVideosMatch(library: library, generation: generation, hit: $0) }
            } catch { missing += 1 }
        }
        guard !Task.isCancelled, token == request, text == query else { return }
        results = AllVideosMatch.ranked(found)
        searching = false
        message = "\(results.count) moments across \(libraries.count) folders"
        if missing > 0 { message += " · \(missing) incomplete or unavailable" }
    }
}
