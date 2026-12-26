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
        let stream_index: Int?
        let start_pts, end_pts_exclusive, timebase_num, timebase_den: Int64
        let source_revision_id: String?
        let relative_path: String?
        let search_receipt: String?
        var id: String { occurrence_id + window_fingerprint }

        init(
            occurrence_id: String,
            window_fingerprint: String,
            score: Double,
            stream_index: Int?,
            start_pts: Int64,
            end_pts_exclusive: Int64,
            timebase_num: Int64,
            timebase_den: Int64,
            source_revision_id: String?,
            relative_path: String?,
            search_receipt: String? = nil
        ) {
            self.occurrence_id = occurrence_id
            self.window_fingerprint = window_fingerprint
            self.score = score
            self.stream_index = stream_index
            self.start_pts = start_pts
            self.end_pts_exclusive = end_pts_exclusive
            self.timebase_num = timebase_num
            self.timebase_den = timebase_den
            self.source_revision_id = source_revision_id
            self.relative_path = relative_path
            self.search_receipt = search_receipt
        }
    }
    struct CatalogSource: Decodable, Identifiable, Equatable {
        let occurrence_id, source_revision_id, relative_path, index_state: String
        var id: String { occurrence_id }
    }
    struct SourceSample: Decodable, Identifiable {
        let window_fingerprint: String
        let expected_ordinal, stream_index: Int
        let start_pts, end_pts_exclusive, timebase_num, timebase_den: Int64
        var id: String { window_fingerprint }
    }
    let items: [CatalogSource]?
    let samples: [SourceSample]?
    let occurrence_id, source_revision_id: String?
    let offset: Int?
    let hits: [Hit]?
    let status: String
    let libraries: [Item]?
    let library_id, state, job_id, coverage, availability: String?
    let completed, total, included, excluded: Int?
    let can_index: Bool?
    let generation, source_path, error_code: String?
    let source_pts, stream_start_pts: Int64?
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
    static let maximumConcurrentRequests = 3
    static let maximumIncomingBytes = 2 * 1_024 * 1_024
    static let maximumDecodedBytes = 16 * 1_024 * 1_024 - maximumConcurrentRequests * maximumIncomingBytes
    private(set) var library = ""
    private(set) var generation: String?
    private(set) var images: [String: NSImage] = [:]
    private(set) var decodedBytes = 0
    private var insertionOrder: [String] = []

    mutating func sync(library: String, generation: String?) -> Bool {
        guard self.library != library || self.generation != generation else { return false }
        self.library = library
        self.generation = generation
        images.removeAll()
        decodedBytes = 0
        insertionOrder = []
        return true
    }

    struct StoreResult: Equatable, Sendable {
        let stored: Bool
        let evictedIDs: [String]
    }

    @discardableResult
    mutating func store(_ image: NSImage, for hitID: String, library: String, generation: String?) -> StoreResult {
        guard self.library == library, self.generation == generation else {
            return StoreResult(stored: false, evictedIDs: [])
        }
        let cost = Self.decodedCost(image)
        guard cost > 0, cost <= Self.maximumDecodedBytes else {
            return StoreResult(stored: false, evictedIDs: [])
        }
        if let previous = images.removeValue(forKey: hitID) {
            decodedBytes = max(0, decodedBytes - Self.decodedCost(previous))
        }
        insertionOrder.removeAll { $0 == hitID }
        var evictedIDs: [String] = []
        while decodedBytes + cost > Self.maximumDecodedBytes, !insertionOrder.isEmpty {
            let oldest = insertionOrder.removeFirst()
            if let evicted = images.removeValue(forKey: oldest) {
                decodedBytes = max(0, decodedBytes - Self.decodedCost(evicted))
                evictedIDs.append(oldest)
            }
        }
        images[hitID] = image
        decodedBytes += cost
        insertionOrder.append(hitID)
        return StoreResult(stored: true, evictedIDs: evictedIDs)
    }

    @discardableResult
    mutating func store(
        _ image: NSImage,
        for hitID: String,
        library: String,
        generation: String?,
        updating states: inout [String: PersonalPreviewCardState]
    ) -> StoreResult {
        guard self.library == library, self.generation == generation else {
            return StoreResult(stored: false, evictedIDs: [])
        }
        let result = store(image, for: hitID, library: library, generation: generation)
        for evictedID in result.evictedIDs {
            states[evictedID] = .notRequested
        }
        states[hitID] = images[hitID] != nil ? .available : .unavailable
        return result
    }

    mutating func clear() {
        library = ""
        generation = nil
        images.removeAll()
        decodedBytes = 0
        insertionOrder = []
    }

    static func decodedCost(_ image: NSImage) -> Int {
        var total = 0
        for representation in image.representations where representation.pixelsWide > 0 && representation.pixelsHigh > 0 {
            let (pixels, overflow) = representation.pixelsWide.multipliedReportingOverflow(by: representation.pixelsHigh)
            guard !overflow else { return maximumDecodedBytes + 1 }
            let (bytes, byteOverflow) = pixels.multipliedReportingOverflow(by: 4)
            guard !byteOverflow else { return maximumDecodedBytes + 1 }
            let (sum, sumOverflow) = total.addingReportingOverflow(bytes)
            guard !sumOverflow else { return maximumDecodedBytes + 1 }
            total = sum
        }
        if total > 0 { return total }
        let width = max(1, Int(image.size.width.rounded(.up)))
        let height = max(1, Int(image.size.height.rounded(.up)))
        let (pixels, overflow) = width.multipliedReportingOverflow(by: height)
        guard !overflow else { return maximumDecodedBytes + 1 }
        let (bytes, byteOverflow) = pixels.multipliedReportingOverflow(by: 4)
        return byteOverflow ? maximumDecodedBytes + 1 : bytes
    }
}

struct PersonalPreviewLifecycle {
    struct Request {
        let token: UUID
        let id: String
        let hit: ManagedLibraryReply.Hit
        let library: String
        let generation: String
    }

    var cache = PersonalPreviewCache()
    var states: [String: PersonalPreviewCardState] = [:]
    private(set) var visibleIDs: Set<String> = []
    private(set) var pendingIDs: [String] = []
    private(set) var pendingHits: [String: ManagedLibraryReply.Hit] = [:]
    private(set) var inFlightTokens: [String: UUID] = [:]
    private(set) var inFlightCount = 0
    private(set) var selectedRetryID: String?

    func isEligible(_ id: String) -> Bool {
        visibleIDs.contains(id) || selectedRetryID == id
    }

    func isQueuedOrInFlight(_ id: String) -> Bool {
        inFlightTokens[id] != nil || pendingHits[id] != nil
    }

    mutating func sync(library: String, generation: String?) -> Bool {
        guard cache.sync(library: library, generation: generation) else { return false }
        states = [:]
        cancelAll()
        return true
    }

    @discardableResult
    mutating func enqueueIfNeeded(
        _ hit: ManagedLibraryReply.Hit,
        library: String,
        generation: String?
    ) -> Bool {
        let id = hit.id
        guard let generation, !generation.isEmpty, !library.isEmpty else { return false }
        let reset = sync(library: library, generation: generation)
        visibleIDs.insert(id)
        if cache.images[id] != nil {
            states[id] = .available
            return reset
        }
        if isQueuedOrInFlight(id) { return reset }
        guard states[id] == nil || states[id] == .notRequested else { return reset }
        queueRequest(hit)
        return reset
    }

    @discardableResult
    mutating func retrySelectedPreview(
        _ hit: ManagedLibraryReply.Hit,
        selectedHitID: String?,
        library: String,
        generation: String?
    ) -> Bool {
        let id = hit.id
        guard selectedHitID == id,
              let generation, !generation.isEmpty, !library.isEmpty else { return false }
        let reset = sync(library: library, generation: generation)
        if cache.images[id] != nil {
            states[id] = .available
            return reset
        }
        if isQueuedOrInFlight(id) { return reset }
        selectedRetryID = id
        queueRequest(hit)
        return reset
    }

    mutating func markDisappeared(_ id: String) -> Bool {
        visibleIDs.remove(id)
        if selectedRetryID == id { selectedRetryID = nil }
        let hadTask = cancelPendingOrActive(id)
        if cache.images[id] == nil {
            states[id] = .notRequested
        }
        return hadTask
    }

    mutating func selectionDidChange(to selectedHitID: String?) -> [String] {
        guard let retryID = selectedRetryID, retryID != selectedHitID else { return [] }
        selectedRetryID = nil
        let hadTask = cancelPendingOrActive(retryID)
        if cache.images[retryID] == nil {
            states[retryID] = .notRequested
        }
        return hadTask ? [retryID] : []
    }

    mutating func dequeueRequests(library: String, generation: String?) -> [Request] {
        guard let generation, !generation.isEmpty, !library.isEmpty,
              cache.library == library, cache.generation == generation else { return [] }
        var started: [Request] = []
        while inFlightCount < PersonalPreviewCache.maximumConcurrentRequests, !pendingIDs.isEmpty {
            let id = pendingIDs.removeFirst()
            let hit = pendingHits.removeValue(forKey: id)
            guard isEligible(id), let hit else { continue }
            let token = UUID()
            inFlightTokens[id] = token
            inFlightCount += 1
            started.append(Request(token: token, id: id, hit: hit, library: library, generation: generation))
        }
        return started
    }

    mutating func complete(
        _ request: Request,
        result: PersonalPreviewImageResult,
        cancelled: Bool,
        currentLibrary: String,
        currentGeneration: String?
    ) {
        inFlightCount = max(0, inFlightCount - 1)
        let isActiveToken = inFlightTokens[request.id] == request.token
        if isActiveToken {
            inFlightTokens.removeValue(forKey: request.id)
        }
        let isCurrentScope = currentLibrary == request.library
            && currentGeneration == request.generation
            && cache.library == request.library
            && cache.generation == request.generation
        guard isActiveToken, isCurrentScope else { return }

        let eligible = isEligible(request.id)
        if selectedRetryID == request.id {
            selectedRetryID = nil
        }
        if !cancelled && eligible {
            apply(result, for: request)
        } else if eligible && cache.images[request.id] == nil {
            states[request.id] = .notRequested
        }
    }

    mutating func cancelAll() {
        pendingIDs = []
        pendingHits = [:]
        visibleIDs = []
        inFlightTokens = [:]
        selectedRetryID = nil
    }

    mutating func clear() {
        cancelAll()
        cache.clear()
        states = [:]
    }

    private mutating func queueRequest(_ hit: ManagedLibraryReply.Hit) {
        let id = hit.id
        states[id] = .loading
        pendingHits[id] = hit
        if !pendingIDs.contains(id) {
            pendingIDs.append(id)
        }
    }

    private mutating func cancelPendingOrActive(_ id: String) -> Bool {
        pendingHits[id] = nil
        pendingIDs.removeAll { $0 == id }
        return inFlightTokens.removeValue(forKey: id) != nil
    }

    private mutating func apply(_ result: PersonalPreviewImageResult, for request: Request) {
        switch result {
        case .available(let image):
            _ = cache.store(
                image,
                for: request.id,
                library: request.library,
                generation: request.generation,
                updating: &states
            )
        case .unavailable:
            if cache.images[request.id] == nil {
                states[request.id] = .unavailable
            }
        case .failed(let code):
            if cache.images[request.id] == nil {
                states[request.id] = .failed(code)
            }
        }
    }
}

func formatSavedCollectionReference(library: String, generation: String?, hit: ManagedLibraryReply.Hit) -> String {
    let gen = generation ?? "unknown"
    return "\(library):\(gen):\(hit.occurrence_id):\(hit.window_fingerprint):\(hit.start_pts)-\(hit.end_pts_exclusive)@\(hit.timebase_num)/\(hit.timebase_den)"
}

func personalCollectionAddWindowArguments(
    collectionID: String,
    libraryID: String,
    generationID: String,
    hit: ManagedLibraryReply.Hit
) -> [String: Any] {
    var hitPayload: [String: Any] = [
        "library_id": libraryID,
        "generation": generationID,
        "occurrence_id": hit.occurrence_id,
        "window_fingerprint": hit.window_fingerprint,
        "score": hit.score,
        "start_pts": hit.start_pts,
        "end_pts_exclusive": hit.end_pts_exclusive,
        "timebase_num": hit.timebase_num,
        "timebase_den": hit.timebase_den,
    ]
    if let receipt = hit.search_receipt {
        hitPayload["search_receipt"] = receipt
    }
    return [
        "collection_id": collectionID,
        "hit": hitPayload,
    ]
}

struct PersonalPlaybackFailureBanner: View {
    let failure: PersonalPlaybackFailure
    let onDismiss: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            HStack(alignment: .top, spacing: 10) {
                Image(systemName: "exclamationmark.triangle.fill")
                    .foregroundStyle(.red)
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: 4) {
                    HStack(alignment: .firstTextBaseline, spacing: 6) {
                        Text("Playback unavailable")
                            .font(.subheadline.weight(.semibold))
                        Text(verbatim: failure.code)
                            .font(.caption.monospaced().weight(.medium))
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(Color.red.opacity(0.14), in: RoundedRectangle(cornerRadius: 4))
                    }
                    Text(failure.summary)
                        .font(.callout)
                        .fixedSize(horizontal: false, vertical: true)
                    Text(failure.recoveryHint)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            .accessibilityElement(children: .combine)
            .accessibilityLabel(failure.accessibilityDescription)
            Spacer(minLength: 8)
            Button("Dismiss", action: onDismiss)
                .buttonStyle(.borderless)
                .font(.caption)
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.red.opacity(0.08), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(Color.red.opacity(0.3), lineWidth: 1)
        )
        .accessibilityElement(children: .contain)
    }
}

struct PersonalLibraryManagementView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var presentationState = PersonalDiscoveryState()
    @State private var libraries: [ManagedLibraryReply.Item] = []
    @State private var selection = ""
    @State private var detail: ManagedLibraryReply?
    @State private var busy = false
    @State private var player: AVPlayer?
    @State private var playbackFailure: PersonalPlaybackFailure?
    @State private var message = ""
    private struct PreviewTaskHandle {
        let token: UUID
        let task: Task<Void, Never>
    }

    @State private var statusObservation = PersonalStatusObservation()
    @State private var previewLifecycle = PersonalPreviewLifecycle()
    @State private var collectionMessage = ""
    @State private var newCollectionTitle = ""
    @State private var selectedCollectionID = ""
    @State private var previewTasks: [String: PreviewTaskHandle] = [:]

    private enum Destination: String, CaseIterable, Identifiable {
        case discover = "Discover", library = "Library", collections = "Collections"
        case index = "Index & System", settings = "Settings"
        var id: Self { self }
    }

    @State private var destination: Destination = .discover
    @State private var showsFocus = false

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 8) {
                Label("VIP", systemImage: "film.stack")
                    .font(.headline)
                    .foregroundStyle(Color.accentColor)
                    .padding(.trailing, 4)
                Picker("Browse layout", selection: $model.workspacePresentation.layout) {
                    ForEach(WorkspaceLayout.allCases) { layout in
                        Text(layout.rawValue).tag(layout)
                    }
                }
                .pickerStyle(.menu)
                .fixedSize()
                ForEach(Destination.allCases) { target in
                    Button {
                        destination = target
                    } label: {
                        Text(target.rawValue)
                            .font(.subheadline.weight(destination == target ? .semibold : .regular))
                            .padding(.horizontal, 10)
                            .padding(.vertical, 7)
                            .background(destination == target ? Color.accentColor.opacity(0.16) : Color.clear,
                                        in: RoundedRectangle(cornerRadius: 7))
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(destination == target ? .isSelected : [])
                }
                Spacer(minLength: 8)
                Text("LOCAL · PERSONAL")
                    .font(.caption2.weight(.medium))
                    .foregroundStyle(.secondary)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            .background(Color(nsColor: .controlBackgroundColor))
            Divider()
            ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                if destination == .discover || destination == .library {
                    WorkspaceBrowseControls(presentation: $model.workspacePresentation)
                }
                if destination == .settings {
                    PersonalSettingsContent(presentation: $model.workspacePresentation,
                        runtimeRelease: discoveryWorkspace.map(runtimeRelease(at:)) ?? "Unavailable",
                        registeredLibraryCount: libraries.count,
                        selectedLibraryName: libraries.first(where: { $0.id == selection })?.name,
                        coverage: detail?.coverage, completedWindows: detail?.completed,
                        totalWindows: detail?.total)
                }
                if destination == .discover || destination == .library || destination == .index {
                    HStack {
                        if destination == .library {
                            Button("Add folder…") { choose(.library_create) }
                        }
                        Button("Refresh libraries") { request(.library_list) }
                        if !libraries.isEmpty {
                            Picker("Library", selection: $selection) {
                                ForEach(libraries) { Text($0.name).tag($0.id) }
                            }.onChange(of: selection) { _, _ in
                                _ = statusObservation.beginRequest()
                                presentationState.selectLibrary(selection)
                                cancelPreviewWork()
                                previewLifecycle.states = [:]
                                _ = previewLifecycle.cache.sync(library: selection, generation: nil)
                                player?.pause(); player = nil
                                playbackFailure = nil
                                detail = nil
                                if !busy && !selection.isEmpty { request(.library_status) }
                            }
                        }
                    }.disabled(busy || model.isWorking)
                }
                if let detail, detail.library_id == selection {
                    if ["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        if destination == .discover {
                            HStack {
                                TextField("Search this library", text: Binding(get: { presentationState.query }, set: {
                                    if $0 != presentationState.query {
                                        player?.pause(); player = nil
                                        playbackFailure = nil
                                        presentationState.setQuery($0)
                                    }
                                })).textFieldStyle(.roundedBorder)
                                Button("Find moments") { request(.library_search) }
                                    .disabled(presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                            }.disabled(busy || model.isWorking)
                        }
                        if destination == .library, let generation = detail.generation {
                            PersonalSourceBrowser(model: model, libraryID: selection, generation: generation,
                                display: model.workspacePresentation.display, images: previewLifecycle.cache.images,
                                states: previewLifecycle.states, onVisible: enqueuePreviewIfNeeded,
                                onHidden: previewDidDisappear)
                                .id(generation + model.workspacePresentation.display.rawValue)
                        } else if destination == .discover {
                            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                                if model.workspacePresentation.layout == .research {
                                    PersonalResearchResults(
                                        model: model, libraryID: selection,
                                        generation: presentationState.generation ?? "",
                                        query: presentationState.query, hits: presentationState.hits,
                                        selected: presentationState.selectedHit,
                                        previewImages: previewLifecycle.cache.images,
                                        previewStates: previewLifecycle.states,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: selectResearchHit,
                                        onPlay: play,
                                        onSave: saveToCollection,
                                        onRetryPreview: retrySelectedPreview
                                    )
                                } else {
                                    PersonalDiscoveryResults(
                                        hits: presentationState.hits, presentation: model.workspacePresentation,
                                        selected: presentationState.selectedHit, hasSearched: presentationState.generation != nil,
                                        previewImages: previewLifecycle.cache.images,
                                        previewStates: previewLifecycle.states,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: { selectHit($0) },
                                        onPlay: { hit in
                                            selectHit(hit.id, stopPlayback: false)
                                            play(hit)
                                        },
                                        onSaveToCollection: { hit in
                                            selectHit(hit.id, stopPlayback: false)
                                            saveToCollection(hit)
                                        },
                                        onRetryPreview: retrySelectedPreview)
                                }
                            } inspection: {
                                VStack(alignment: .leading, spacing: 8) {
                                    Text("Inspector").font(.headline)
                                    if let hit = presentationState.selectedHitValue {
                                        let hasPreview = previewLifecycle.cache.images[hit.id] != nil
                                        let resolvedState = (previewLifecycle.states[hit.id] ?? .notRequested)
                                            .resolved(hasImage: hasPreview)
                                        let retryState = resolvedState.retryActionState(
                                            selected: true,
                                            hasImage: hasPreview
                                        )
                                        Text("Candidate window").font(.subheadline.weight(.medium))
                                        HStack(spacing: 8) {
                                            Button("Focus") { showsFocus = true }
                                                .disabled(!hasPreview)
                                            PersonalPreviewRetryButton(state: retryState) {
                                                retrySelectedPreview(hit)
                                            }
                                        }
                                        if !hasPreview {
                                            Text(resolvedState.accessibilityDescription)
                                                .font(.caption)
                                                .foregroundStyle(.secondary)
                                        }
                                        Text("Occurrence \(hit.occurrence_id)")
                                        Text("Generation \(presentationState.generation ?? "Unavailable")").font(.caption.monospaced())
                                        Text("PTS \(hit.start_pts)–\(hit.end_pts_exclusive) · \(hit.timebase_num)/\(hit.timebase_den)")
                                            .font(.caption.monospaced())
                                    }
                                }.padding(12)
                            }.frame(height: 300).disabled(busy || model.isWorking)
                        }
                        if let player { VideoPlayer(player: player).frame(height: 320) }
                        if let failure = playbackFailure {
                            PersonalPlaybackFailureBanner(failure: failure, onDismiss: { playbackFailure = nil })
                        }
                    }
                    if destination == .index || destination == .library || destination == .discover {
                        Text(detail.summary).font(.callout)
                        if let total = detail.total, total > 0 {
                            ProgressView(value: Double(detail.completed ?? 0), total: Double(total)) {
                                Text("\(detail.completed ?? 0) of \(total) windows")
                            }
                        }
                    }
                    if destination == .library || destination == .index {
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
                }
                if !message.isEmpty { Text(message).foregroundStyle(.secondary) }
                if destination == .collections {
                    CollectionsWorkspaceView(model: model).frame(minHeight: 420)
                }
                if destination == .discover {
                    DisclosureGroup("Save to collection") {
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
                                if let selectedHit = presentationState.selectedHitValue {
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
                }
            }
            .sheet(isPresented: $showsFocus) {
                VStack(alignment: .leading, spacing: 14) {
                    HStack {
                        Text("Focus").font(.title2)
                        Spacer()
                        Button("Back to results") { showsFocus = false }.keyboardShortcut(.cancelAction)
                    }
                    if let hit = presentationState.hits.first(where: { $0.id == presentationState.selectedHit }) {
                        let localSamples = ResearchResultProjection.orderedCandidateLocalSamples(
                            presentationState.hits, selectedOccurrenceID: hit.occurrence_id,
                            selectedStreamIndex: hit.stream_index)
                        let selectedIndex = localSamples.firstIndex(where: { $0.id == hit.id }) ?? 0
                        if let image = previewLifecycle.cache.images[hit.id] {
                            Image(nsImage: image).resizable().scaledToFit().frame(maxHeight: 430)
                                .accessibilityLabel("Selected cached candidate sample")
                        } else {
                            let resolvedState = (previewLifecycle.states[hit.id] ?? .notRequested)
                                .resolved(hasImage: false)
                            let retryState = resolvedState.retryActionState(selected: true, hasImage: false)
                            VStack(spacing: 8) {
                                Text(resolvedState.accessibilityDescription)
                                PersonalPreviewRetryButton(state: retryState) {
                                    retrySelectedPreview(hit)
                                }
                            }
                            .frame(maxWidth: .infinity, minHeight: 180)
                        }
                        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
                        Text("\(sourceLabel) · candidate-local indexed samples")
                            .font(.subheadline.weight(.medium))
                        Text(verbatim: SourceTimingFormatting.windowSummary(
                            startPTS: hit.start_pts, endPTSExclusive: hit.end_pts_exclusive,
                            timebaseNumerator: hit.timebase_num, timebaseDenominator: hit.timebase_den,
                            evidenceClass: "MATCHED")).font(.caption.monospaced())
                        if localSamples.isEmpty {
                            Text("Chronological sample order unavailable.")
                                .font(.caption).foregroundStyle(.secondary)
                        } else {
                        HStack {
                            Button("Previous sample") {
                                if let index = ResearchFocusPresentation.steppedSampleIndex(
                                    current: selectedIndex, delta: -1, count: localSamples.count) {
                                    selectResearchHit(localSamples[index].id)
                                }
                            }.disabled(ResearchFocusPresentation.steppedSampleIndex(
                                current: selectedIndex, delta: -1, count: localSamples.count) == selectedIndex)
                            Button("Next sample") {
                                if let index = ResearchFocusPresentation.steppedSampleIndex(
                                    current: selectedIndex, delta: 1, count: localSamples.count) {
                                    selectResearchHit(localSamples[index].id)
                                }
                            }.disabled(ResearchFocusPresentation.steppedSampleIndex(
                                current: selectedIndex, delta: 1, count: localSamples.count) == selectedIndex)
                            Text(hit.stream_index == nil ? "Sample stream identity unavailable" :
                                "Candidate-local samples · selected \(selectedIndex + 1) of \(localSamples.count)")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        ScrollView(.horizontal) {
                            LazyHStack(alignment: .top, spacing: 10) {
                                ForEach(localSamples) { sample in
                                    Button { selectResearchHit(sample.id) } label: {
                                        VStack(alignment: .leading, spacing: 4) {
                                            if let preview = previewLifecycle.cache.images[sample.id] {
                                                Image(nsImage: preview).resizable().scaledToFit()
                                                    .frame(width: 150, height: 86)
                                            } else {
                                                Text(previewLifecycle.states[sample.id]?.resolved(hasImage: false).accessibilityDescription ?? "Cached sample unavailable")
                                                    .font(.caption).frame(width: 150, height: 86)
                                            }
                                            Text(verbatim: SourceTimingFormatting.windowSummary(
                                                startPTS: sample.start_pts, endPTSExclusive: sample.end_pts_exclusive,
                                                timebaseNumerator: sample.timebase_num, timebaseDenominator: sample.timebase_den,
                                                evidenceClass: "MATCHED"))
                                                .font(.caption2.monospaced()).lineLimit(2)
                                        }
                                        .padding(4)
                                        .background(sample.id == hit.id ? Color.accentColor.opacity(0.16) : Color.clear,
                                                    in: RoundedRectangle(cornerRadius: 7))
                                    }
                                    .buttonStyle(.plain)
                                    .accessibilityLabel("Select candidate sample at PTS \(sample.start_pts)")
                                    .onAppear { enqueuePreviewIfNeeded(sample) }
                                }
                            }.padding(.vertical, 4)
                        }.frame(height: 124)
                        }
                        Button("Play original") {
                            showsFocus = false
                            play(hit)
                        }
                    } else {
                        Text("Cached visual unavailable.").foregroundStyle(.secondary)
                    }
                }.padding(24).frame(minWidth: 520, minHeight: 340)
            }
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 12)
        }
        .frame(minWidth: WorkspacePresentation.minimumWindowWidth,
               minHeight: WorkspacePresentation.minimumWindowHeight)
        .background(Color(nsColor: .windowBackgroundColor))
        .preferredColorScheme(model.workspacePresentation.appearance.colorScheme)
        .onChange(of: destination) { _, target in
            player?.pause()
            player = nil
            playbackFailure = nil
            if target == .collections { model.loadCollections() }
        }
        .onAppear { if discoveryWorkspace != nil { request(.library_list) } }
        .onDisappear {
            _ = statusObservation.beginRequest()
            cancelAllPreviewTasks()
            player?.pause(); player = nil
            playbackFailure = nil
            previewLifecycle.clear()
        }
    }

    private func runtimeRelease(at workspace: String) -> String {
        let pointer = URL(fileURLWithPath: workspace).appendingPathComponent("runtime/current")
        guard let target = try? FileManager.default.destinationOfSymbolicLink(atPath: pointer.path) else {
            return "Unavailable"
        }
        return URL(fileURLWithPath: target).lastPathComponent
    }

    private var browsingSourceWindows: Bool {
        destination == .library
    }

    private var previewGeneration: String? {
        browsingSourceWindows ? detail?.generation : presentationState.generation
    }

    private func enqueuePreviewIfNeeded(_ hit: ManagedLibraryReply.Hit) {
        if previewLifecycle.enqueueIfNeeded(hit, library: selection, generation: previewGeneration) {
            cancelAllPreviewTasks()
        }
        drainPreviewQueue()
    }

    private func retrySelectedPreview(_ hit: ManagedLibraryReply.Hit) {
        if previewLifecycle.retrySelectedPreview(
            hit,
            selectedHitID: presentationState.selectedHit,
            library: selection,
            generation: previewGeneration
        ) {
            cancelAllPreviewTasks()
        }
        drainPreviewQueue()
    }

    private func previewDidDisappear(_ id: String) {
        if previewLifecycle.markDisappeared(id) {
            cancelPreviewTask(for: id)
        }
        drainPreviewQueue()
    }

    private func drainPreviewQueue() {
        let requests = previewLifecycle.dequeueRequests(library: selection, generation: previewGeneration)
        for request in requests {
            let task = Task { @MainActor in
                let result = await model.fetchPersonalPreviewImage(
                    libraryID: request.library,
                    generationID: request.generation,
                    hit: request.hit,
                    profile: "CARD"
                )
                let cancelled = Task.isCancelled
                if previewTasks[request.id]?.token == request.token {
                    previewTasks[request.id] = nil
                }
                previewLifecycle.complete(
                    request,
                    result: result,
                    cancelled: cancelled,
                    currentLibrary: selection,
                    currentGeneration: previewGeneration
                )
                drainPreviewQueue()
            }
            previewTasks[request.id] = PreviewTaskHandle(token: request.token, task: task)
        }
    }

    private func cancelPreviewTask(for id: String) {
        previewTasks.removeValue(forKey: id)?.task.cancel()
    }

    private func cancelAllPreviewTasks() {
        previewTasks.values.forEach { $0.task.cancel() }
        previewTasks = [:]
    }

    private func cancelPreviewWork() {
        cancelAllPreviewTasks()
        previewLifecycle.cancelAll()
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
        playbackFailure = nil
        guard let generation = presentationState.generation else { return }
        let library = selection
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let reply = try await model.manageLibrary(.library_playback, [
                    "library_id": library, "occurrence_id": hit.occurrence_id,
                    "window_fingerprint": hit.window_fingerprint, "generation": generation])
                guard let path = reply.source_path, !path.isEmpty,
                      let pts = reply.relative_pts, pts >= 0,
                      let n = reply.timebase_num, let d = reply.timebase_den,
                      let offset = sourcePTSAsCMTime(pts: Int(pts), timebaseNumerator: Int(n),
                                                     timebaseDenominator: Int(d)) else {
                    throw PersonalPlaybackVerificationError.invalidPayload
                }
                let asset = AVURLAsset(url: URL(fileURLWithPath: path))
                guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                    throw PersonalPlaybackVerificationError.missingVideoTrack
                }
                let segments = try await track.load(.segments)
                let target: CMTime
                if let sourcePTS = reply.source_pts, let streamStartPTS = reply.stream_start_pts {
                    let (relativePTS, overflow) = sourcePTS.subtractingReportingOverflow(streamStartPTS)
                    guard !overflow, relativePTS == pts,
                          let presentationTime = sourcePTSAsCMTime(
                            pts: Int(sourcePTS), timebaseNumerator: Int(n), timebaseDenominator: Int(d)
                          ) else {
                        throw PersonalPlaybackVerificationError.coordinateMismatch
                    }
                    target = try PlaybackController.mapPresentationTimeToTargetResult(
                        presentationTime, trackSegments: segments
                    ).get()
                } else {
                    // RC02 response compatibility: retain its established
                    // source-coordinate path for old bridge runtimes.
                    target = try PlaybackController.mapSourceOffsetToTargetResult(
                        offset, trackSegments: segments
                    ).get()
                }
                let next = AVPlayer(playerItem: AVPlayerItem(asset: asset))
                let seekResult = await PlaybackController.seekWhenReadyResult(player: next, to: target)
                try seekResult.get()
                guard selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                playbackFailure = nil
                player = next
                next.play()
            } catch {
                guard selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                playbackFailure = makePersonalPlaybackFailure(error)
            }
        }
    }

    private func selectHit(_ hitID: String, stopPlayback: Bool = true) {
        guard hitID != presentationState.selectedHit else { return }
        if stopPlayback {
            player?.pause(); player = nil
            playbackFailure = nil
        }
        presentationState.selectHit(hitID)
        let cancelledIDs = previewLifecycle.selectionDidChange(to: presentationState.selectedHit)
        for id in cancelledIDs {
            cancelPreviewTask(for: id)
        }
        drainPreviewQueue()
    }

    private func selectResearchHit(_ hitID: String) {
        selectHit(hitID)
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
            player?.pause(); player = nil
            playbackFailure = nil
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
                        let previouslyVisible = previewLifecycle.visibleIDs
                        cancelPreviewWork()
                        previewLifecycle.states = [:]
                        _ = previewLifecycle.cache.sync(library: selection, generation: generationID)
                        for hit in found where previouslyVisible.contains(hit.id) {
                            enqueuePreviewIfNeeded(hit)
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
