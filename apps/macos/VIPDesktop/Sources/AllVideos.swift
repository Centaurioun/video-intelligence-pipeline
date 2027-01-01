import SwiftUI

struct AllVideosMatch: Identifiable {
    let library: ManagedLibraryReply.Item
    let generation: String
    var hit: ManagedLibraryReply.Hit
    var workspace: URL? = nil
    var id: String { library.id + ":" + generation + ":" + hit.id }

    static func ranked(_ input: [Self]) -> [Self] {
        let ordered = input.sorted {
            if $0.hit.score != $1.hit.score { return $0.hit.score > $1.hit.score }
            if $0.library.id != $1.library.id { return $0.library.id < $1.library.id }
            return false
        }.prefix(10)
        return ordered.enumerated().map { index, match in
            var ranked = match
            ranked.hit.displayedSearchRank = index + 1
            return ranked
        }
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
            let value = await match.preview(model: model)
            if !Task.isCancelled { image = value }
        }
    }
}

struct LocalTermToggle: View {
    @Binding var enabled: Bool

    var body: some View {
        Toggle("Related terms", isOn: $enabled)
            .toggleStyle(.checkbox)
            .help("Also search local variants for a single unambiguous ballet term. Longer descriptions stay unchanged.")
    }
}

struct DiscoveryReturn {
    let query: String
    let scope: [String]
    let results: [AllVideosMatch]
    let message: String

    var expandTerms = false
    var catalogVersion: String? = nil

    func matches(_ text: String, _ currentScope: [String], expandTerms requested: Bool = false) -> Bool {
        query == text && scope == currentScope && requested == expandTerms
            && (!requested || catalogVersion == ManagedLibraryReply.Terms.catalogVersion)
    }
}

struct AllVideosBatch {
    typealias Item = ManagedLibraryReply.Item

    let found: [AllVideosMatch]
    let missing: Int
    let plan: ManagedLibraryReply.Terms?

    private static func publicationUnavailable(_ error: Error) -> Bool {
        guard let bridge = error as? BridgeError else { return false }
        switch bridge {
        case .operationFailure("LIBRARY_NOT_INDEXED"), .operationFailure("LIBRARY_GENERATION_INVALID"),
             .operationFailure("LIBRARY_INDEX_VERIFICATION_FAILED"):
            return true
        default:
            return false
        }
    }

    @MainActor
    static func collect(_ sources: [(Item, URL?)], text: String, expandTerms requested: Bool,
                        fetch: (Item, URL?) async throws -> ManagedLibraryReply) async throws -> Self {
        var plan: ManagedLibraryReply.Terms?
        var found: [AllVideosMatch] = []
        var missing = 0
        var profile: String?
        var receivedReply = false
        var firstUnavailable: Error?
        for (library, location) in sources {
            try Task.checkCancellation()
            do {
                let reply = try await fetch(library, location)
                guard reply.status == "OK", reply.library_id == library.id,
                      let generation = reply.generation, !generation.isEmpty, let hits = reply.hits
                else { throw BridgeError.invalidPayload }
                let terms = try reply.verifiedTerms(for: text, requested: requested)
                if requested {
                    guard let digest = reply.compatibility_sha256, !digest.isEmpty,
                          profile == nil || profile == digest,
                          plan == nil || plan == terms else { throw BridgeError.invalidPayload }
                    profile = digest
                    plan = terms
                }
                receivedReply = true
                if reply.coverage == "PARTIAL" { missing += 1 }
                found += hits.map { AllVideosMatch(library: library, generation: generation, hit: $0, workspace: location) }
            } catch {
                if error is CancellationError { throw error }
                // A known unavailable publication can leave other folders usable.
                // A failed assisted query cannot establish comparable scores.
                if requested && !publicationUnavailable(error) { throw error }
                if firstUnavailable == nil { firstUnavailable = error }
                missing += 1
            }
        }
        if !receivedReply, let firstUnavailable { throw firstUnavailable }
        return Self(found: found, missing: missing, plan: plan)
    }
}

struct AllVideosView: View {
    nonisolated static func countText(moments: Int?, folders: Int) -> String {
        let prefix = moments.map { $0 == 1 ? "1 moment" : "\($0) moments" } ?? "Search"
        let scope = folders == 1 ? "1 folder" : "\(folders) folders"
        return "\(prefix) across \(scope)"
    }

    @ObservedObject var model: DiscoveryModel
    let libraries: [ManagedLibraryReply.Item]
    var workspace: URL? = nil
    var portable: [ManagedLibraryReply.Item] = []
    @Binding var query: String
    let scope: [String]
    @Binding var saved: DiscoveryReturn?
    @Binding var expandTerms: Bool
    let inspect: (AllVideosMatch) -> Void
    @State private var portableDetail: AllVideosMatch?
    @State private var overviewID: String?
    private var display: WorkspaceDisplay { model.workspacePresentation.display }
    private var showOverview: Bool { display == .filmstrip || display == .contactSheet }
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
                LocalTermToggle(enabled: $expandTerms)
                Button("Find moments") { submit() }
                    .disabled(searching || query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                if searching { ProgressView().controlSize(.small) }
            }
            Text(message.isEmpty ? Self.countText(moments: nil, folders: libraries.count + portable.count) : message)
                .font(.callout).foregroundStyle(.secondary)
            if showOverview, let selected = results.first(where: { $0.id == overviewID }) ?? results.first {
                AllVideosOverview(model: model, match: selected, display: display, inspect: openMatch)
                    .id(selected.id)
            }
            ScrollView {
                LazyVStack(spacing: 8) {
                    ForEach(results) { match in
                        Button {
                            if showOverview { overviewID = match.id } else { openMatch(match) }
                        } label: {
                            HStack(spacing: 14) {
                                if display != .list { AllVideosThumbnail(match: match, model: model) }
                                VStack(alignment: .leading, spacing: 5) {
                                    Text(match.hit.relative_path ?? match.library.name).font(.headline).lineLimit(1)
                                    Label(match.library.name, systemImage: "folder")
                                    Text(match.hit.windowTiming).font(.caption).foregroundStyle(.secondary)
                                }
                                Spacer()
                                Image(systemName: showOverview && (overviewID ?? results.first?.id) == match.id ? "checkmark.circle.fill" : "chevron.right")
                            }.padding(8).contentShape(Rectangle())
                        }.buttonStyle(.plain).help(showOverview ? "Show source samples" : "Inspect this moment in its folder")
                    }
                }
            }
        }
        .sheet(item: $portableDetail) { match in
            PortableMomentDetail(match: match, model: model)
        }
        .onAppear {
            guard let saved, saved.matches(query, scope, expandTerms: expandTerms) else { return }
            results = saved.results
            message = saved.message
        }
        .onChange(of: query) { reset() }
        .onChange(of: expandTerms) { reset() }
        .task(id: request) {
            guard let token = request else { return }
            await run(token)
        }
    }

    private func openMatch(_ match: AllVideosMatch) {
        if match.workspace != nil { portableDetail = match }
        else { inspect(match) }
    }

    private func reset() {
        saved = nil
        request = nil
        searching = false
        overviewID = nil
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
        let requested = expandTerms
        let sources = libraries.map({ ($0, Optional<URL>.none) })
            + portable.compactMap({ library in workspace.map { (library, Optional($0)) } })
        let batch: AllVideosBatch
        do {
            batch = try await AllVideosBatch.collect(sources, text: text, expandTerms: requested) { library, location in
                guard token == request else { throw CancellationError() }
                if let location {
                    return try await AllVideosMatch.portableReply(location, [
                        "action": "search", "library_id": library.id, "query": text
                    ], expandTerms: requested)
                }
                var args: [String: Any] = ["library_id": library.id, "query": text, "top_k": 10]
                if requested { args["expand_terms"] = true }
                return try await model.manageLibrary(.library_search, args)
            }
        } catch {
            guard !Task.isCancelled, token == request, text == query, expandTerms == requested else { return }
            reset()
            message = personalLibraryErrorMessage(error)
            return
        }
        let (found, missing, plan) = (batch.found, batch.missing, batch.plan)
        guard !Task.isCancelled, token == request, text == query, expandTerms == requested else { return }
        results = AllVideosMatch.ranked(found)
        searching = false
        message = Self.countText(moments: results.count, folders: libraries.count + portable.count)
        if missing > 0 { message += " · \(missing) incomplete or unavailable" }
        if let plan { message += " · " + plan.summary }
        saved = DiscoveryReturn(query: text, scope: scope, results: results, message: message,
                                expandTerms: requested, catalogVersion: plan?.catalog_version)
    }
}

extension AllVideosMatch {
    static func offsets(_ count: Int) -> [Int] {
        guard count > 0 else { return [] }
        if count <= 12 { return Array(0..<count) }
        let span = count - 1
        return (0..<12).map { i in (span / 11) * i + (span % 11) * i / 11 }
    }

    func sample(_ item: ManagedLibraryReply.SourceSample) -> Self {
        let window = ManagedLibraryReply.Hit(
            occurrence_id: hit.occurrence_id, window_fingerprint: item.window_fingerprint,
            score: 0, stream_index: item.stream_index, start_pts: item.start_pts,
            end_pts_exclusive: item.end_pts_exclusive, timebase_num: item.timebase_num,
            timebase_den: item.timebase_den, source_revision_id: hit.source_revision_id,
            relative_path: hit.relative_path)
        return Self(library: library, generation: generation, hit: window, workspace: workspace)
    }
}

private struct AllVideosOverview: View {
    let model: DiscoveryModel
    let match: AllVideosMatch
    let display: WorkspaceDisplay
    let inspect: (AllVideosMatch) -> Void
    @State private var samples: [AllVideosMatch] = []
    @State private var loading = true

    var body: some View {
        Group {
            if loading {
                ProgressView("Loading indexed moments")
            } else if samples.isEmpty {
                Text("No samples available. Refresh the search to check for index changes.")
            } else if display == .filmstrip {
                ScrollView(.horizontal) { LazyHStack { frames } }
            } else {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 160))], spacing: 12) { frames }
            }
        }.task(id: match.id) { await load() }
    }

    private var frames: some View {
        ForEach(samples) { item in
            Button { inspect(item) } label: {
                VStack {
                    AllVideosThumbnail(match: item, model: model)
                    Text(item.hit.windowTiming).font(.caption2).frame(width: 148)
                }
            }.buttonStyle(.plain)
        }
    }

    private func page(_ offset: Int, revision: String) async throws -> ManagedLibraryReply {
        try Task.checkCancellation()
        let reply: ManagedLibraryReply
        if let workspace = match.workspace {
            reply = try await AllVideosMatch.portableReply(workspace, [
                "action": "samples", "library_id": match.library.id, "generation": match.generation,
                "occurrence_id": match.hit.occurrence_id, "source_revision_id": revision,
                "limit": "32", "offset": String(offset)
            ])
        } else {
            reply = try await model.manageLibrary(.library_samples, [
            "library_id": match.library.id, "generation": match.generation,
            "occurrence_id": match.hit.occurrence_id, "source_revision_id": revision,
            "limit": 32, "offset": offset
            ])
        }
        guard reply.library_id == match.library.id, reply.generation == match.generation,
              reply.occurrence_id == match.hit.occurrence_id, reply.source_revision_id == revision,
              reply.offset == offset, let count = reply.total, count >= offset,
              reply.samples?.count == min(32, count - offset) else { throw BridgeError.staleOperation }
        return reply
    }

    private func load() async {
        defer { loading = false }
        guard let revision = match.hit.source_revision_id else { return }
        do {
            var batch = try await page(0, revision: revision)
            let total = batch.total ?? 0
            var found: [AllVideosMatch] = []
            for offset in AllVideosMatch.offsets(total) {
                let start = offset / 32 * 32
                if batch.offset != start { batch = try await page(start, revision: revision) }
                guard batch.total == total, let items = batch.samples else { return }
                let item = items[offset - start]
                if item.stream_index == match.hit.stream_index { found.append(match.sample(item)) }
            }
            if !Task.isCancelled { samples = found }
        } catch is CancellationError { return }
        catch { samples = [] }
    }
}

extension AllVideosMatch {
    static func portableReply(_ workspace: URL, _ arguments: [String: String],
                              expandTerms: Bool = false) async throws -> ManagedLibraryReply {
        let data: Data
        if expandTerms {
            data = try await VIPStorage.request(workspace, arguments, expandTerms: true)
        } else {
            data = try await VIPStorage.request(workspace, arguments)
        }
        try Task.checkCancellation()
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
    }

    func preview(model: DiscoveryModel) async -> NSImage? {
        guard !Task.isCancelled else { return nil }
        if let workspace {
            guard let revision = hit.source_revision_id else { return nil }
            do {
                let data = try await VIPStorage.request(workspace, [
                    "action": "preview", "library_id": library.id, "generation": generation,
                    "occurrence_id": hit.occurrence_id, "source_revision_id": revision,
                    "window_fingerprint": hit.window_fingerprint
                ])
                struct Preview: Decodable { let image: String }
                let reply = try JSONDecoder().decode(Preview.self, from: data)
                guard !Task.isCancelled, let bytes = Data(base64Encoded: reply.image),
                      let image = NSImage(data: bytes) else { return nil }
                return image
            } catch { return nil }
        }
        let result = await model.fetchPersonalPreviewImage(
            libraryID: library.id, generationID: generation, hit: hit)
        guard !Task.isCancelled, case .available(let image) = result else { return nil }
        return image
    }
}

private struct PortableMomentDetail: View {
    let match: AllVideosMatch
    let model: DiscoveryModel
    @State private var image: NSImage?
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(match.hit.relative_path ?? match.library.name).font(.headline)
            if let image {
                Image(nsImage: image).resizable().scaledToFit()
            } else {
                ContentUnavailableView("Preview unavailable", systemImage: "film")
                    .frame(height: 220)
            }
            Text(match.library.name).foregroundStyle(.secondary)
            Text(match.hit.windowTiming).font(.caption)
            HStack { Spacer(); Button("Done") { dismiss() } }
        }
        .padding(20)
        .frame(width: 560)
        .task(id: match.id) {
            image = nil
            let value = await match.preview(model: model)
            if !Task.isCancelled { image = value }
        }
    }
}
