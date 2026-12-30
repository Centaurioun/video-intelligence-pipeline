import SwiftUI

struct AllVideosMatch: Identifiable {
    let library: ManagedLibraryReply.Item
    let generation: String
    let hit: ManagedLibraryReply.Hit
    var workspace: URL? = nil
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
            let value = await match.preview(model: model)
            if !Task.isCancelled { image = value }
        }
    }
}

struct DiscoveryReturn {
    let query: String
    let scope: [String]
    let results: [AllVideosMatch]
    let message: String

    func matches(_ text: String, _ currentScope: [String]) -> Bool {
        query == text && scope == currentScope
    }
}

struct AllVideosView: View {
    @ObservedObject var model: DiscoveryModel
    let libraries: [ManagedLibraryReply.Item]
    var workspace: URL? = nil
    var portable: [ManagedLibraryReply.Item] = []
    @Binding var query: String
    let scope: [String]
    @Binding var saved: DiscoveryReturn?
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
                Button("Find moments") { submit() }
                    .disabled(searching || query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                if searching { ProgressView().controlSize(.small) }
            }
            Text(message.isEmpty ? "Search across \(libraries.count + portable.count) folders" : message)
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
            guard let saved, saved.matches(query, scope) else { return }
            results = saved.results
            message = saved.message
        }
        .onChange(of: query) { reset() }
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
        var found: [AllVideosMatch] = []
        var missing = 0
        for (library, location) in libraries.map({ ($0, Optional<URL>.none) })
            + portable.compactMap({ library in workspace.map { (library, Optional($0)) } }) {
            guard !Task.isCancelled, token == request else { return }
            do {
                let reply: ManagedLibraryReply
                if let location {
                    reply = try await AllVideosMatch.portableReply(location, [
                        "action": "search", "library_id": library.id, "query": text
                    ])
                } else {
                    reply = try await model.manageLibrary(.library_search,
                        ["library_id": library.id, "query": text, "top_k": 10])
                }
                guard reply.library_id == library.id else { missing += 1; continue }
                guard let generation = reply.generation, let hits = reply.hits else {
                    missing += 1
                    continue
                }
                if reply.coverage == "PARTIAL" { missing += 1 }
                found += hits.map { AllVideosMatch(library: library, generation: generation, hit: $0, workspace: location) }
            } catch is CancellationError { return }
            catch { missing += 1 }
        }
        guard !Task.isCancelled, token == request, text == query else { return }
        results = AllVideosMatch.ranked(found)
        searching = false
        message = "\(results.count) moments across \(libraries.count + portable.count) folders"
        if missing > 0 { message += " · \(missing) incomplete or unavailable" }
        saved = DiscoveryReturn(query: text, scope: scope, results: results, message: message)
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

actor PortablePreviewLimiter {
    static let maximumConcurrentRequests = PersonalPreviewCache.maximumConcurrentRequests
    static let shared = PortablePreviewLimiter(limit: maximumConcurrentRequests)

    let limit: Int
    private var active = 0
    private var waiters: [(id: UUID, continuation: CheckedContinuation<Void, Error>)] = []

    init(limit: Int = maximumConcurrentRequests) {
        self.limit = max(1, limit)
    }

    func withPermit<Value: Sendable>(
        _ operation: @Sendable () async throws -> Value
    ) async throws -> Value {
        try await acquire()
        defer { release() }
        try Task.checkCancellation()
        return try await operation()
    }

    private func acquire() async throws {
        try Task.checkCancellation()
        if active < limit {
            active += 1
            return
        }
        let waiterID = UUID()
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
                enqueueWaiter(id: waiterID, continuation: continuation)
            }
        } onCancel: {
            Task { await self.cancelWaiter(id: waiterID) }
        }
    }

    private func enqueueWaiter(id: UUID, continuation: CheckedContinuation<Void, Error>) {
        if Task.isCancelled {
            continuation.resume(throwing: CancellationError())
            return
        }
        if active < limit {
            active += 1
            continuation.resume()
            return
        }
        waiters.append((id: id, continuation: continuation))
    }

    private func cancelWaiter(id: UUID) {
        guard let index = waiters.firstIndex(where: { $0.id == id }) else { return }
        let waiter = waiters.remove(at: index)
        waiter.continuation.resume(throwing: CancellationError())
    }

    private func release() {
        if !waiters.isEmpty {
            let next = waiters.removeFirst()
            next.continuation.resume()
            return
        }
        active = max(0, active - 1)
    }
}

extension AllVideosMatch {
    static func portableReply(_ workspace: URL, _ arguments: [String: String]) async throws -> ManagedLibraryReply {
        let data = try await VIPStorage.request(workspace, arguments)
        try Task.checkCancellation()
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
    }

    func preview(model: DiscoveryModel) async -> NSImage? {
        guard !Task.isCancelled else { return nil }
        if let workspace {
            guard let revision = hit.source_revision_id else { return nil }
            let requestArgs = [
                "action": "preview", "library_id": library.id, "generation": generation,
                "occurrence_id": hit.occurrence_id, "source_revision_id": revision,
                "window_fingerprint": hit.window_fingerprint
            ]
            do {
                let data = try await PortablePreviewLimiter.shared.withPermit {
                    try await VIPStorage.request(workspace, requestArgs)
                }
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
