import AppKit
import AVKit
import SwiftUI

struct ManagedLibraryEnvelope: Decodable {
    let protocol_version: Int
    let request_id, status: String
    let error_code: String?
    let result: ManagedLibraryReply?
}

struct ManagedLibraryReply: Decodable {
    struct Item: Decodable, Identifiable {
        let library_id: String
        let name: String
        var id: String { library_id }
    }
    struct Hit: Decodable, Identifiable {
        let occurrence_id, window_fingerprint: String
        let score: Double
        let start_pts, end_pts_exclusive, timebase_num, timebase_den: Int64
        var id: String { occurrence_id + window_fingerprint }
    }
    let hits: [Hit]?
    let status: String
    let libraries: [Item]?
    let library_id, state, job_id, coverage, availability: String?
    let completed, total, included, excluded: Int?
    let can_index: Bool?
    let generation, source_path, error_code: String?
    let relative_pts, timebase_num, timebase_den: Int64?

    func validateStatus(for key: String) throws {
        guard status == "OK", library_id == key, let state,
              ["IDLE", "PREPARING", "QUEUED", "RUNNING", "CANCELLING", "CANCELLED", "FAILED",
               "COMPLETE", "INTERRUPTED_UNCERTAIN"].contains(state),
              let completed, let total, completed >= 0, completed <= total,
              state == "IDLE" ? (job_id == nil && total == 0) : (job_id?.isEmpty == false && (state == "PREPARING" ? total == 0 : total > 0)),
              state != "COMPLETE" || completed == total,
              let availability, ["AVAILABLE", "OFFLINE"].contains(availability),
              let coverage, ["COMPLETE", "PARTIAL", "INVALID", "UNPUBLISHED"].contains(coverage),
              coverage != "PARTIAL" || (excluded ?? 0) > 0 else { throw BridgeError.invalidPayload }
    }
    var mayStart: Bool {
        can_index == true && availability == "AVAILABLE" &&
            ["IDLE", "COMPLETE", "FAILED", "CANCELLED"].contains(state ?? "")
    }
    var mayCancel: Bool { state == "PREPARING" || state == "RUNNING" || state == "QUEUED" }
    var summary: String {
        var parts = [state == "INTERRUPTED_UNCERTAIN" ? "Indexing interrupted. Waiting for worker confirmation."
                     : (state ?? "Idle").capitalized]
        if availability == "OFFLINE" { parts.append("Folder offline. Reconnect or relink it.") }
        if coverage == "INVALID" { parts.append("Index verification failed.") }
        if coverage == "UNPUBLISHED" { parts.append("No published index.") }
        if coverage == "PARTIAL" { parts.append("Partial coverage") }
        if let included { parts.append("\(included) indexed") }
        if let excluded { parts.append("\(excluded) excluded") }
        if let error_code {
            parts.append(error_code.replacingOccurrences(of: "_", with: " ").capitalized)
        }
        return parts.joined(separator: " · ")
    }
}

func decodeManagedLibraryReply(_ data: Data, requestID: String) throws -> ManagedLibraryReply {
    guard let envelope = try? JSONDecoder().decode(ManagedLibraryEnvelope.self, from: data),
          envelope.protocol_version == 1, envelope.request_id == requestID else {
        throw BridgeError.invalidPayload
    }
    guard let result = envelope.result else {
        if ["ERROR", "UNAVAILABLE"].contains(envelope.status) {
            throw BridgeError.operationFailure(envelope.error_code ?? envelope.status)
        }
        throw BridgeError.invalidPayload
    }
    guard envelope.status == "OK", result.status == "OK" else {
        if ["ERROR", "UNAVAILABLE"].contains(envelope.status),
           result.status == envelope.status {
            throw BridgeError.operationFailure(result.error_code ?? envelope.error_code ?? envelope.status)
        }
        throw BridgeError.invalidPayload
    }
    return result
}

struct PersonalPreviewCache {
    private(set) var library = ""
    private(set) var generation: String?
    private(set) var images: [String: NSImage] = [:]

    mutating func sync(library: String, generation: String?) -> Bool {
        guard self.library != library || self.generation != generation else { return false }
        self.library = library
        self.generation = generation
        images.removeAll()
        return true
    }

    mutating func store(_ image: NSImage, for hitID: String, library: String, generation: String?) {
        guard self.library == library, self.generation == generation else { return }
        images[hitID] = image
    }

    mutating func clear() {
        library = ""
        generation = nil
        images.removeAll()
    }
}

func formatSavedCollectionReference(library: String, generation: String?, hit: ManagedLibraryReply.Hit) -> String {
    let gen = generation ?? "unknown"
    return "\(library):\(gen):\(hit.occurrence_id):\(hit.window_fingerprint):\(hit.start_pts)-\(hit.end_pts_exclusive)@\(hit.timebase_num)/\(hit.timebase_den)"
}

struct PersonalLibraryManagementView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var presentationState = PersonalDiscoveryState()
    @State private var libraries: [ManagedLibraryReply.Item] = []
    @State private var selection = ""
    @State private var detail: ManagedLibraryReply?
    @State private var busy = false
    @State private var player: AVPlayer?
    @State private var message = ""
    @State private var statusObservation = PersonalStatusObservation()
    @State private var previewCache = PersonalPreviewCache()
    @State private var previewImages: [String: NSImage] = [:]
    @State private var collectionMessage = ""
    @State private var newCollectionTitle = ""
    @State private var selectedCollectionID = ""
    @State private var previewTask: Task<Void, Never>?

    var body: some View {
        GroupBox("Personal libraries") {
            VStack(alignment: .leading, spacing: 12) {
                WorkspacePresentationControls(presentation: $model.workspacePresentation)
                HStack {
                    Button("Add folder…") { choose(.library_create) }
                    Button("Refresh libraries") { request(.library_list) }
                    if !libraries.isEmpty {
                        Picker("Library", selection: $selection) {
                            ForEach(libraries) { Text($0.name).tag($0.id) }
                        }.onChange(of: selection) { _, _ in
                            _ = statusObservation.beginRequest()
                            presentationState.selectLibrary(selection)
                            if previewCache.sync(library: selection, generation: nil) {
                                previewImages = previewCache.images
                            }
                            player?.pause(); player = nil
                            detail = nil
                            if !busy && !selection.isEmpty { request(.library_status) }
                        }
                    }
                }.disabled(busy || model.isWorking)
                if let detail, detail.library_id == selection {
                    if ["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        HStack {
                            TextField("Search this library", text: Binding(get: { presentationState.query }, set: {
                                if $0 != presentationState.query {
                                    player?.pause(); player = nil
                                    presentationState.setQuery($0)
                                }
                            })).textFieldStyle(.roundedBorder)
                            Button("Find moments") { request(.library_search) }
                                .disabled(presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        }.disabled(busy || model.isWorking)
                        AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                            PersonalDiscoveryResults(
                                hits: presentationState.hits, presentation: model.workspacePresentation,
                                selected: presentationState.selectedHit, hasSearched: presentationState.generation != nil,
                                previewImages: previewImages,
                                onSelect: { hitID in
                                    if hitID != presentationState.selectedHit {
                                        player?.pause(); player = nil
                                        presentationState.selectHit(hitID)
                                    }
                                    if let hit = presentationState.hits.first(where: { $0.id == hitID }) {
                                        loadPreviewIfAvailable(for: hit)
                                    }
                                },
                                onPlay: { hit in
                                    presentationState.selectHit(hit.id)
                                    play(hit)
                                },
                                onSaveToCollection: { hit in
                                    presentationState.selectHit(hit.id)
                                    saveToCollection(hit)
                                })
                        } inspection: {
                            VStack(alignment: .leading, spacing: 8) {
                                Text("Inspector").font(.headline)
                                if let hit = presentationState.hits.first(where: { $0.id == presentationState.selectedHit }) {
                                    Text("Occurrence \(hit.occurrence_id)")
                                    Text("Generation \(presentationState.generation ?? "Unavailable")").font(.caption.monospaced())
                                    Text("PTS \(hit.start_pts)–\(hit.end_pts_exclusive) · \(hit.timebase_num)/\(hit.timebase_den)")
                                        .font(.caption.monospaced())
                                }
                            }.padding(12)
                        }.frame(height: 300).disabled(busy || model.isWorking)
                        if let player { VideoPlayer(player: player).frame(height: 320) }
                    }
                    Text(detail.summary).font(.callout)
                    if let total = detail.total, total > 0 {
                        ProgressView(value: Double(detail.completed ?? 0), total: Double(total)) {
                            Text("\(detail.completed ?? 0) of \(total) windows")
                        }
                    }
                    HStack {
                        let retry = detail.state == "FAILED" || detail.state == "CANCELLED"
                        Button(retry ? "Retry" : "Index folder") {
                            request(retry ? .library_retry : .library_index)
                        }.disabled(!detail.mayStart)
                        Button("Cancel indexing") { request(.library_cancel) }.disabled(!detail.mayCancel)
                        Button("Relink folder…") { choose(.library_relink) }
                            .disabled(detail.mayCancel || detail.state == "CANCELLING" ||
                                      detail.state == "INTERRUPTED_UNCERTAIN")
                    }.disabled(busy || model.isWorking)
                }
                if !message.isEmpty { Text(message).foregroundStyle(.secondary) }
                GroupBox("Collections") {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            TextField("New collection title", text: $newCollectionTitle)
                                .textFieldStyle(.roundedBorder)
                            Button("Create Collection") {
                                createCollection()
                            }
                            .disabled(newCollectionTitle.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        }.disabled(busy || model.isWorking)
                        HStack {
                            Button("Reload Collections") {
                                collectionMessage = ""
                                model.loadCollections()
                            }
                            if let selectedHit = presentationState.hits.first(where: { $0.id == presentationState.selectedHit }) {
                                Button("Save Selected Hit") {
                                    saveToCollection(selectedHit)
                                }
                                .disabled(selectedCollectionID.isEmpty)
                            }
                        }.disabled(busy || model.isWorking)
                        if !model.collections.isEmpty {
                            Picker("Collection", selection: $selectedCollectionID) {
                                Text("Select a collection").tag("")
                                ForEach(model.collections, id: \.collection_id) { collection in
                                    Text(collection.title).tag(collection.collection_id)
                                }
                            }
                            .onChange(of: selectedCollectionID) { _, newValue in
                                if let collection = model.collections.first(where: { $0.collection_id == newValue }) {
                                    model.openCollection(collection)
                                }
                            }
                        }
                        if let error = model.personalCollectionError, !error.isEmpty {
                            Text(error).font(.caption).foregroundStyle(.red)
                        } else if !collectionMessage.isEmpty {
                            Text(collectionMessage).font(.caption).foregroundStyle(.secondary)
                        } else if !model.status.isEmpty {
                            Text(model.status).font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            }.preferredColorScheme(model.workspacePresentation.appearance.colorScheme)
                .onAppear { if discoveryWorkspace != nil { request(.library_list) } }
                .onDisappear {
                    _ = statusObservation.beginRequest()
                    previewTask?.cancel(); previewTask = nil
                    player?.pause(); player = nil
                    previewCache.clear(); previewImages = [:]
                }
        }
    }

    private func loadPreviewIfAvailable(for hit: ManagedLibraryReply.Hit) {
        let library = selection
        guard let generation = presentationState.generation else { return }
        if previewCache.sync(library: library, generation: generation) {
            previewImages = previewCache.images
        }
        if previewCache.images[hit.id] != nil {
            previewImages = previewCache.images
            return
        }
        previewTask?.cancel()
        previewTask = Task { @MainActor in
            let image = await model.fetchPersonalPreviewImage(
                libraryID: library,
                generationID: generation,
                hit: hit,
                profile: "CARD"
            )
            guard !Task.isCancelled,
                  selection == library,
                  presentationState.generation == generation else { return }
            if let image {
                previewCache.store(image, for: hit.id, library: library, generation: generation)
                previewImages = previewCache.images
            }
        }
    }

    private func createCollection() {
        let title = newCollectionTitle.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty else { return }
        collectionMessage = ""
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let created = try await model.createPersonalCollection(title: title)
                selectedCollectionID = created.collection_id
                newCollectionTitle = ""
                collectionMessage = "Created collection \"\(created.title)\"."
            } catch {
                collectionMessage = personalLibraryErrorMessage(error)
            }
        }
    }

    private func saveToCollection(_ hit: ManagedLibraryReply.Hit) {
        guard let generation = presentationState.generation else { return }
        guard !selectedCollectionID.isEmpty else {
            let ref = formatSavedCollectionReference(library: selection, generation: generation, hit: hit)
            collectionMessage = "Select or create a collection first. Reference: \(ref)"
            return
        }
        let targetCollectionID = selectedCollectionID
        let library = selection
        collectionMessage = ""
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let saved = try await model.savePersonalHitToCollection(
                    collectionID: targetCollectionID,
                    libraryID: library,
                    generationID: generation,
                    hit: hit
                )
                collectionMessage = "Saved to \"\(saved.title)\"."
            } catch {
                collectionMessage = personalLibraryErrorMessage(error)
            }
        }
    }

    private func play(_ hit: ManagedLibraryReply.Hit) {
        player?.pause()
        player = nil
        guard let generation = presentationState.generation else { return }
        let library = selection
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let reply = try await model.manageLibrary(.library_playback, [
                    "library_id": library, "occurrence_id": hit.occurrence_id,
                    "window_fingerprint": hit.window_fingerprint, "generation": generation])
                guard let path = reply.source_path, let pts = reply.relative_pts, pts >= 0,
                      let n = reply.timebase_num, let d = reply.timebase_den,
                      let offset = sourcePTSAsCMTime(pts: Int(pts), timebaseNumerator: Int(n),
                                                     timebaseDenominator: Int(d)) else { throw BridgeError.invalidPayload }
                let asset = AVURLAsset(url: URL(fileURLWithPath: path))
                guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                    throw BridgeError.invalidPayload
                }
                let segments = try await track.load(.segments)
                guard let target = PlaybackController.mapSourceOffsetToTarget(offset, trackSegments: segments) else {
                    throw BridgeError.invalidPayload
                }
                let next = AVPlayer(playerItem: AVPlayerItem(asset: asset))
                guard await PlaybackController.seekWhenReady(player: next, to: target) else {
                    throw BridgeError.invalidPayload
                }
                guard selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                player = next
                next.play()
            } catch {
                message = "Could not verify or play this source. Refresh the library and search again."
            }
        }
    }

    private func choose(_ operation: BridgeOperation) {
        let panel = NSOpenPanel()
        if let fixture = generatedQualificationFixture(in: ProcessInfo.processInfo.environment) {
            panel.directoryURL = URL(fileURLWithPath: fixture)
        }
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        panel.canCreateDirectories = false
        if panel.runModal() == .OK, let url = panel.url { request(operation, path: url.path) }
    }

    private func observeStatus(library: String, job: String?, token: UUID) {
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(650))
            guard statusObservation.matches(token, library: library, job: job,
                currentLibrary: selection, currentJob: detail?.job_id), !busy else { return }
            do {
                let current = try await model.manageLibrary(.library_status, ["library_id": library])
                try current.validateStatus(for: library)
                guard statusObservation.matches(token, library: library, job: job,
                    currentLibrary: selection, currentJob: detail?.job_id), !busy,
                    current.job_id == job else { return }
                detail = current
                if ["PREPARING", "RUNNING", "QUEUED", "CANCELLING"].contains(current.state ?? "") {
                    observeStatus(library: library, job: job, token: token)
                }
            } catch {
                guard statusObservation.matches(token, library: library, job: job,
                    currentLibrary: selection, currentJob: detail?.job_id), !busy else { return }
                message = personalLibraryErrorMessage(error)
            }
        }
    }

    private func request(_ operation: BridgeOperation, path: String? = nil) {
        guard !busy else { return }
        busy = true
        let statusToken = statusObservation.beginRequest()
        message = ""
        var args: [String: Any] = [:]
        presentationState.selectLibrary(selection)
        let searchToken = operation == .library_search ? presentationState.beginSearch() : nil
        if operation == .library_search {
            args["query"] = presentationState.query
            args["top_k"] = 10
        }
        if let path { args["path"] = path }
        if operation.allowedArguments.contains("library_id") { args["library_id"] = selection }
        if operation.allowedArguments.contains("job_id") { args["job_id"] = detail?.job_id }
        Task { @MainActor in
            defer { busy = false }
            do {
                let result = try await model.manageLibrary(operation, args)
                if let searchToken, let generationID = result.generation {
                    let found = result.hits ?? []
                    if presentationState.accept(searchToken, generation: generationID, hits: found) {
                        if previewCache.sync(library: selection, generation: generationID) {
                            previewImages = previewCache.images
                        }
                    }
                }
                let listing = operation == .library_list ? result : try await model.manageLibrary(.library_list, [:])
                libraries = listing.libraries ?? []
                let key = result.library_id ?? selection
                selection = libraries.contains { $0.id == key } ? key : libraries.first?.id ?? ""
                guard !selection.isEmpty else { detail = nil; return }
                let current = try await model.manageLibrary(.library_status, ["library_id": selection])
                try current.validateStatus(for: selection)
                detail = current
                if current.state == "PREPARING" || current.state == "RUNNING" || current.state == "QUEUED" || current.state == "CANCELLING" {
                    observeStatus(library: selection, job: current.job_id, token: statusToken)
                }
            } catch {
                message = personalLibraryErrorMessage(error)
            }
        }
    }
}
