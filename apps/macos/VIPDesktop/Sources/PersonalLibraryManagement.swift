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
        let evidence_class: String?
        var id: String { occurrence_id + window_fingerprint }
        var windowTiming: String {
            SourceTimingFormatting.windowSummary(
                startPTS: start_pts, endPTSExclusive: end_pts_exclusive,
                timebaseNumerator: timebase_num, timebaseDenominator: timebase_den,
                evidenceClass: evidence_class)
        }

        private enum CodingKeys: String, CodingKey {
            case occurrence_id, window_fingerprint, score, stream_index
            case start_pts, end_pts_exclusive, timebase_num, timebase_den
            case source_revision_id, relative_path, evidence_class
        }

        init(
            occurrence_id: String,
            window_fingerprint: String,
            score: Double,
            stream_index: Int? = nil,
            start_pts: Int64,
            end_pts_exclusive: Int64,
            timebase_num: Int64,
            timebase_den: Int64,
            source_revision_id: String? = nil,
            relative_path: String? = nil,
            evidence_class: String? = nil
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
            self.evidence_class = evidence_class
        }

        init(from decoder: Decoder) throws {
            let container = try decoder.container(keyedBy: CodingKeys.self)
            occurrence_id = try container.decode(String.self, forKey: .occurrence_id)
            window_fingerprint = try container.decode(String.self, forKey: .window_fingerprint)
            score = try container.decode(Double.self, forKey: .score)
            stream_index = try container.decodeIfPresent(Int.self, forKey: .stream_index)
            if let stream_index, stream_index < 0 {
                throw DecodingError.dataCorruptedError(
                    forKey: .stream_index,
                    in: container,
                    debugDescription: "Invalid negative stream_index: \(stream_index)"
                )
            }
            start_pts = try container.decode(Int64.self, forKey: .start_pts)
            end_pts_exclusive = try container.decode(Int64.self, forKey: .end_pts_exclusive)
            guard end_pts_exclusive > start_pts else {
                throw DecodingError.dataCorruptedError(
                    forKey: .end_pts_exclusive,
                    in: container,
                    debugDescription: "Invalid PTS interval: end_pts_exclusive (\(end_pts_exclusive)) <= start_pts (\(start_pts))"
                )
            }
            timebase_num = try container.decode(Int64.self, forKey: .timebase_num)
            timebase_den = try container.decode(Int64.self, forKey: .timebase_den)
            guard TemporalContract.isValidReducedTimebase(timebase_num, timebase_den) else {
                throw DecodingError.dataCorruptedError(
                    forKey: .timebase_num,
                    in: container,
                    debugDescription: "Invalid or unreduced timebase: \(timebase_num)/\(timebase_den)"
                )
            }
            source_revision_id = try container.decodeIfPresent(String.self, forKey: .source_revision_id)
            relative_path = try container.decodeIfPresent(String.self, forKey: .relative_path)
            let decodedEvidence = try container.decodeIfPresent(String.self, forKey: .evidence_class)
            if let decodedEvidence, !AssertionEvidenceClass.isValid(decodedEvidence) {
                throw DecodingError.dataCorruptedError(
                    forKey: .evidence_class,
                    in: container,
                    debugDescription: "Invalid assertion evidence_class: \(decodedEvidence)"
                )
            }
            evidence_class = decodedEvidence
        }
    }
    struct CatalogSource: Decodable, Identifiable {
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
    let library_id, state, job_id, execution_id, coverage, availability: String?
    let completed, total, included, excluded: Int?
    let can_index: Bool?
    let generation, source_path, error_code: String?
    let source_pts, stream_start_pts: Int64?
    let relative_pts, timebase_num, timebase_den: Int64?

    private static func hasValidTotal(_ total: Int, for state: String) -> Bool {
        switch state {
        case "IDLE", "PREPARING":
            return total == 0
        case "FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN":
            return total >= 0
        default:
            return total > 0
        }
    }

    func validateStatus(for key: String) throws {
        guard status == "OK", library_id == key, let state,
              ["IDLE", "PREPARING", "QUEUED", "RUNNING", "CANCELLING", "CANCELLED", "FAILED",
               "COMPLETE", "INTERRUPTED_UNCERTAIN"].contains(state),
              let completed, let total, completed >= 0, completed <= total,
              state == "IDLE" ? job_id == nil : job_id?.isEmpty == false,
              Self.hasValidTotal(total, for: state),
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
    var mayReconcile: Bool { state == "INTERRUPTED_UNCERTAIN" && job_id?.isEmpty == false }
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
    struct StoreResult: Equatable, Sendable {
        let stored: Bool
        let evictedIDs: [String]
    }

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
        let result = store(image, for: hitID, library: library, generation: generation)
        for evictedID in result.evictedIDs {
            states[evictedID] = .notRequested
        }
        if result.stored && images[hitID] != nil {
            states[hitID] = .available
        } else if self.library == library && self.generation == generation {
            states[hitID] = .unavailable
        } else if states[hitID] == .loading || states[hitID] == .available {
            states[hitID] = .notRequested
        }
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

func formatSavedCollectionReference(library: String, generation: String?, hit: ManagedLibraryReply.Hit) -> String {
    let gen = generation ?? "unknown"
    return "\(library):\(gen):\(hit.occurrence_id):\(hit.window_fingerprint):\(hit.start_pts)-\(hit.end_pts_exclusive)@\(hit.timebase_num)/\(hit.timebase_den)"
}

enum PersonalLibraryRelinkPolicy {
    static func isPlaybackPermissionOrOfflineError(_ error: Error) -> Bool {
        if case BridgeError.operationFailure("LIBRARY_OFFLINE") = error {
            return true
        }
        var current: NSError? = error as NSError
        var depth = 0
        while let nsError = current, depth < 4 {
            if nsError.domain == NSCocoaErrorDomain && nsError.code == NSFileReadNoPermissionError {
                return true
            }
            if nsError.domain == NSPOSIXErrorDomain &&
                (nsError.code == Int(POSIXErrorCode.EACCES.rawValue) ||
                 nsError.code == Int(POSIXErrorCode.EPERM.rawValue)) {
                return true
            }
            current = nsError.userInfo[NSUnderlyingErrorKey] as? NSError
            depth += 1
        }
        return false
    }

    static func shouldShowDiscoverInlineRelink(
        detail: ManagedLibraryReply,
        playbackPermissionDenied: Bool
    ) -> Bool {
        detail.availability == "OFFLINE" || playbackPermissionDenied
    }

    static func isRelinkDisabled(
        detail: ManagedLibraryReply,
        libraryBusy: Bool,
        modelWorking: Bool
    ) -> Bool {
        libraryBusy
            || modelWorking
            || detail.mayCancel
            || detail.state == "CANCELLING"
            || detail.state == "INTERRUPTED_UNCERTAIN"
    }
}

@MainActor
final class PersonalLibraryManagementModel: ObservableObject {
    typealias ManageHandler = @MainActor (BridgeOperation, [String: Any]) async throws -> ManagedLibraryReply

    @Published var libraries: [ManagedLibraryReply.Item] = []
    @Published var selection = ""
    @Published var detail: ManagedLibraryReply?
    @Published var busy = false
    @Published var message = ""

    private var statusObservation = PersonalStatusObservation()
    private let manageHandler: ManageHandler?

    init(
        libraries: [ManagedLibraryReply.Item] = [],
        selection: String = "",
        detail: ManagedLibraryReply? = nil,
        manageHandler: ManageHandler? = nil
    ) {
        self.libraries = libraries
        self.selection = selection
        self.detail = detail
        self.manageHandler = manageHandler
    }

    func invalidateStatusObservation() {
        _ = statusObservation.beginRequest()
    }

    func clearDetail() {
        detail = nil
    }

    @discardableResult
    func reconcileInterruptedJob(using handler: ManageHandler? = nil) async -> Bool {
        await perform(.library_reconcile, using: handler)
    }

    @discardableResult
    func perform(
        _ operation: BridgeOperation,
        path: String? = nil,
        query: String? = nil,
        using handler: ManageHandler? = nil,
        onLibraryCreated: (@MainActor (String) -> Void)? = nil,
        onSearchResult: (@MainActor (ManagedLibraryReply) -> Void)? = nil
    ) async -> Bool {
        guard !busy, let manage = handler ?? manageHandler else { return false }
        let searchText = query?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        guard operation != .library_search || !searchText.isEmpty else { return false }
        if operation == .library_reconcile {
            guard !selection.isEmpty,
                  let currentDetail = detail,
                  currentDetail.library_id == selection,
                  currentDetail.mayReconcile,
                  let jobID = currentDetail.job_id,
                  !jobID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                message = "No interrupted job is available to reconcile."
                return false
            }
        }
        busy = true
        defer { busy = false }
        let statusToken = statusObservation.beginRequest()
        message = ""
        var args: [String: Any] = [:]
        if operation == .library_search {
            args["query"] = searchText
            args["top_k"] = 10
        }
        if let path { args["path"] = path }
        if operation.allowedArguments.contains("library_id") { args["library_id"] = selection }
        if operation.allowedArguments.contains("job_id") { args["job_id"] = detail?.job_id }
        if operation.allowedArguments.contains("execution_id"),
           let executionID = detail?.execution_id?.trimmingCharacters(in: .whitespacesAndNewlines),
           !executionID.isEmpty {
            args["execution_id"] = executionID
        }
        do {
            let result = try await manage(operation, args)
            if operation == .library_create, let createdID = result.library_id, !createdID.isEmpty {
                onLibraryCreated?(createdID)
            }
            onSearchResult?(result)
            let listing = operation == .library_list ? result : try await manage(.library_list, [:])
            libraries = listing.libraries ?? []
            let key = result.library_id ?? selection
            selection = libraries.contains { $0.id == key } ? key : libraries.first?.id ?? ""
            guard !selection.isEmpty else {
                detail = nil
                return true
            }
            let current = try await manage(.library_status, ["library_id": selection])
            try current.validateStatus(for: selection)
            detail = current
            if current.state == "PREPARING" || current.state == "RUNNING" || current.state == "QUEUED" || current.state == "CANCELLING" {
                observeStatus(library: selection, job: current.job_id, token: statusToken, using: manage)
            }
            return true
        } catch {
            message = personalLibraryErrorMessage(error)
            if operation == .library_list, case BridgeError.transportUncertain = error {
                message += " If another VIP app or MCP client is using the model in a different workspace, close that client first."
            }
            return false
        }
    }

    func observeStatus(library: String, job: String?, token: UUID, using handler: ManageHandler? = nil) {
        guard let manage = handler ?? manageHandler else { return }
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(650))
            guard statusObservation.matches(token, library: library, job: job,
                currentLibrary: selection, currentJob: detail?.job_id), !busy else { return }
            do {
                let current = try await manage(.library_status, ["library_id": library])
                try current.validateStatus(for: library)
                guard statusObservation.matches(token, library: library, job: job,
                    currentLibrary: selection, currentJob: detail?.job_id), !busy,
                    current.job_id == job else { return }
                detail = current
                if ["PREPARING", "RUNNING", "QUEUED", "CANCELLING"].contains(current.state ?? "") {
                    observeStatus(library: library, job: job, token: token, using: manage)
                }
            } catch {
                guard statusObservation.matches(token, library: library, job: job,
                    currentLibrary: selection, currentJob: detail?.job_id), !busy else { return }
                message = personalLibraryErrorMessage(error)
            }
        }
    }
}

struct PersonalLibraryManagementView: View {
    @ObservedObject var model: DiscoveryModel
    @StateObject private var libraryModel = PersonalLibraryManagementModel()
    @State private var presentationState = PersonalDiscoveryState()
    @State private var player: AVPlayer?
    @State private var playbackAccessLease: SecurityScopedAccessLease?
    @State private var previewCache = PersonalPreviewCache()
    @State private var previewStates: [String: PersonalPreviewCardState] = [:]
    @State private var collectionMessage = ""
    @State private var newCollectionTitle = ""
    @State private var selectedCollectionID = ""
    @State private var visiblePreviewIDs: Set<String> = []
    @State private var pendingPreviewIDs: [String] = []
    @State private var pendingPreviewHits: [String: ManagedLibraryReply.Hit] = [:]
    @State private var previewTasks: [String: Task<Void, Never>] = [:]
    @State private var previewInFlightCount = 0
    @State private var playbackPermissionDenied = false

    nonisolated static func shouldEagerlyLoadPersonalLibraries(
        bundleWorkspace: String?,
        settings: BridgeStartupSettings,
        environment: [String: String]
    ) -> Bool {
        guard let bundleWorkspace, !bundleWorkspace.isEmpty else { return false }
        if settings.developmentRuntimeOverride { return false }
        if !settings.workspaceRoot.isEmpty { return false }
        if generatedQualificationFixture(in: environment) != nil { return false }
        return true
    }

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
                        registeredLibraryCount: libraryModel.libraries.count,
                        selectedLibraryName: libraryModel.libraries.first(where: { $0.id == libraryModel.selection })?.name,
                        coverage: libraryModel.detail?.coverage, completedWindows: libraryModel.detail?.completed,
                        totalWindows: libraryModel.detail?.total)
                    GroupBox("Settings file") {
                        DesktopSettingsFileControls(model: model)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .disabled(libraryModel.busy)
                    }
                    .padding(.horizontal, 16)
                }
                if destination == .discover || destination == .library || destination == .index {
                    HStack {
                        if destination == .library {
                            Button("Add folder…") { choose(.library_create) }
                        }
                        Button("Refresh libraries") { request(.library_list) }
                        if !libraryModel.libraries.isEmpty {
                            Picker("Library", selection: $libraryModel.selection) {
                                ForEach(libraryModel.libraries) { Text($0.name).tag($0.id) }
                            }.onChange(of: libraryModel.selection) { _, _ in
                                libraryModel.invalidateStatusObservation()
                                presentationState.selectLibrary(libraryModel.selection)
                                cancelPreviewWork()
                                previewStates = [:]
                                _ = previewCache.sync(library: libraryModel.selection, generation: nil)
                                player?.pause(); player = nil
                                playbackAccessLease?.release(); playbackAccessLease = nil
                                playbackPermissionDenied = false
                                libraryModel.clearDetail()
                                if !libraryModel.busy && !libraryModel.selection.isEmpty { request(.library_status) }
                            }
                        }
                    }.disabled(libraryModel.busy || model.isWorking)
                }
                if let detail = libraryModel.detail, detail.library_id == libraryModel.selection {
                    if ["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        if destination == .discover {
                            HStack {
                                TextField("Search this library", text: Binding(get: { presentationState.query }, set: {
                                    if $0 != presentationState.query {
                                        player?.pause(); player = nil
                                        playbackAccessLease?.release(); playbackAccessLease = nil
                                        presentationState.setQuery($0)
                                    }
                                })).textFieldStyle(.roundedBorder)
                                .onSubmit { submitSearch() }
                                Button("Find moments") { submitSearch() }
                                    .disabled(presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                            }.disabled(libraryModel.busy || model.isWorking)
                        }
                        if destination == .library, let generation = detail.generation {
                            PersonalSourceBrowser(model: model, libraryID: libraryModel.selection, generation: generation,
                                display: model.workspacePresentation.display, images: previewCache.images,
                                states: previewStates, onVisible: enqueuePreviewIfNeeded,
                                onHidden: previewDidDisappear)
                                .id(generation + model.workspacePresentation.display.rawValue)
                        } else if destination == .discover {
                            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                                if model.workspacePresentation.layout == .research {
                                    PersonalResearchResults(
                                        model: model, libraryID: libraryModel.selection,
                                        generation: presentationState.generation ?? "",
                                        query: presentationState.query, hits: presentationState.hits,
                                        selected: presentationState.selectedHit,
                                        previewImages: previewCache.images, previewStates: previewStates,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: selectResearchHit,
                                        onPlay: play,
                                        onSave: saveToCollection
                                    )
                                } else {
                                    PersonalDiscoveryResults(
                                        hits: presentationState.hits, presentation: model.workspacePresentation,
                                        selected: presentationState.selectedHit, hasSearched: presentationState.generation != nil,
                                        previewImages: previewCache.images,
                                        previewStates: previewStates,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: { hitID in
                                            if hitID != presentationState.selectedHit {
                                                player?.pause(); player = nil
                                                playbackAccessLease?.release(); playbackAccessLease = nil
                                                presentationState.selectHit(hitID)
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
                                }
                            } inspection: {
                                VStack(alignment: .leading, spacing: 8) {
                                    Text("Inspector").font(.headline)
                                    if let hit = presentationState.hits.first(where: { $0.id == presentationState.selectedHit }) {
                                        Text("Candidate window").font(.subheadline.weight(.medium))
                                        Button("Focus") { showsFocus = true }
                                            .disabled(previewCache.images[hit.id] == nil)
                                        Text("Occurrence \(hit.occurrence_id)")
                                        Text("Generation \(presentationState.generation ?? "Unavailable")").font(.caption.monospaced())
                                        Text(verbatim: hit.windowTiming)
                                            .font(.caption.monospaced())
                                    }
                                }.padding(12)
                            }.frame(height: 300).disabled(libraryModel.busy || model.isWorking)
                        }
                        if let player { VideoPlayer(player: player).frame(height: 320) }
                    }
                    if destination == .index || destination == .library || destination == .discover {
                        Text(detail.summary).font(.callout)
                        if let total = detail.total, total > 0 {
                            ProgressView(value: Double(detail.completed ?? 0), total: Double(total)) {
                                Text("\(detail.completed ?? 0) of \(total) windows")
                            }
                        }
                    }
                    if destination == .discover,
                       PersonalLibraryRelinkPolicy.shouldShowDiscoverInlineRelink(
                           detail: detail,
                           playbackPermissionDenied: playbackPermissionDenied
                       ) {
                        HStack(spacing: 10) {
                            Image(systemName: "folder.badge.questionmark")
                                .foregroundStyle(.orange)
                                .accessibilityHidden(true)
                            Text(detail.availability == "OFFLINE"
                                 ? "Source folder is offline. Reconnect the drive or relink the folder."
                                 : "Folder access is required to play this media.")
                                .font(.callout)
                                .foregroundStyle(.secondary)
                            Spacer()
                            Button("Relink folder…") {
                                choose(.library_relink)
                            }
                            .disabled(
                                PersonalLibraryRelinkPolicy.isRelinkDisabled(
                                    detail: detail,
                                    libraryBusy: libraryModel.busy,
                                    modelWorking: model.isWorking
                                )
                            )
                            .accessibilityLabel("Relink folder")
                            .accessibilityHint("Opens a folder picker to restore access and relink this library.")
                        }
                        .padding(.horizontal, 12)
                        .padding(.vertical, 8)
                        .background(Color.orange.opacity(0.10), in: RoundedRectangle(cornerRadius: 8))
                    }
                    if destination == .library || destination == .index {
                        HStack {
                            let retry = detail.state == "FAILED" || detail.state == "CANCELLED"
                            Button(retry ? "Retry" : "Index folder") {
                                request(retry ? .library_retry : .library_index)
                            }.disabled(!detail.mayStart)
                            Button("Cancel indexing") { request(.library_cancel) }.disabled(!detail.mayCancel)
                            if detail.state == "INTERRUPTED_UNCERTAIN" {
                                Button("Reconcile interrupted job") {
                                    request(.library_reconcile)
                                }.disabled(!detail.mayReconcile)
                            }
                            Button("Relink folder…") { choose(.library_relink) }
                                .disabled(detail.mayCancel || detail.state == "CANCELLING" ||
                                          detail.state == "INTERRUPTED_UNCERTAIN")
                                .accessibilityLabel("Relink folder")
                                .accessibilityHint("Opens a folder picker to update the folder for this library.")
                        }.disabled(libraryModel.busy || model.isWorking)
                    }
                }
                if !libraryModel.message.isEmpty { Text(libraryModel.message).foregroundStyle(.secondary) }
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
                            }.disabled(libraryModel.busy || model.isWorking)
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
                            }.disabled(libraryModel.busy || model.isWorking)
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
                        if let image = previewCache.images[hit.id] {
                            Image(nsImage: image).resizable().scaledToFit().frame(maxHeight: 430)
                                .accessibilityLabel("Selected cached candidate sample")
                        } else {
                            Text(previewStates[hit.id]?.resolved(hasImage: false).accessibilityDescription ?? "Loading selected sample preview…")
                                .frame(maxWidth: .infinity, minHeight: 180)
                        }
                        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
                        Text("\(sourceLabel) · candidate-local indexed samples")
                            .font(.subheadline.weight(.medium))
                        Text(verbatim: hit.windowTiming).font(.caption.monospaced())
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
                                            if let preview = previewCache.images[sample.id] {
                                                Image(nsImage: preview).resizable().scaledToFit()
                                                    .frame(width: 150, height: 86)
                                            } else {
                                                Text(previewStates[sample.id]?.resolved(hasImage: false).accessibilityDescription ?? "Cached sample unavailable")
                                                    .font(.caption).frame(width: 150, height: 86)
                                            }
                                            Text(verbatim: sample.windowTiming)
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
        .sheet(item: activeReauthorizationPrompt) { prompt in
            PersonalReauthorizationSheetView(
                prompt: prompt,
                pendingCount: model.reauthorizationPromptQueue.count,
                isReauthorizing: model.isReauthorizing,
                onReauthorize: {
                    model.reauthorizeSlot(prompt.slot) { relinkedID, refreshedStatus in
                        if libraryModel.selection == relinkedID {
                            libraryModel.detail = refreshedStatus
                            playbackPermissionDenied = false
                        } else if !libraryModel.busy {
                            request(.library_list)
                        }
                    }
                },
                onDismiss: {
                    model.dismissCurrentReauthorizationPrompt()
                }
            )
        }
        .onChange(of: libraryModel.detail?.generation) { _, generation in
            guard let detail = libraryModel.detail, let library = detail.library_id,
                  library == libraryModel.selection,
                  presentationState.discardObsoleteResults(library: library, generation: generation) else { return }
            player?.pause()
            player = nil
            playbackAccessLease?.release()
            playbackAccessLease = nil
            showsFocus = false
            if !browsingSourceWindows {
                cancelPreviewWork()
                previewCache.clear()
                previewStates = [:]
            }
            if libraryModel.message.isEmpty {
                libraryModel.message = generation == nil
                    ? "The previous index is unavailable. Check Index & System."
                    : "The index changed. Search again to see current results."
            }
        }
        .onChange(of: destination) { _, target in
            presentationState.invalidatePlayback()
            player?.pause()
            player = nil
            playbackAccessLease?.release()
            playbackAccessLease = nil
            playbackPermissionDenied = false
            model.clearPlayer()
            if target == .collections { model.loadCollections() }
        }
        .onAppear {
            model.restorePersonalLibraryBookmarks()
            if Self.shouldEagerlyLoadPersonalLibraries(
                bundleWorkspace: discoveryWorkspace,
                settings: model.startupSettings,
                environment: ProcessInfo.processInfo.environment
            ) {
                request(.library_list)
                if model.collections.isEmpty && !model.isWorking {
                    model.loadCollections()
                }
            }
        }
        .onDisappear {
            presentationState.invalidatePlayback()
            libraryModel.invalidateStatusObservation()
            cancelPreviewWork()
            player?.pause(); player = nil
            playbackAccessLease?.release(); playbackAccessLease = nil
            model.clearPlayer()
            previewCache.clear(); previewStates = [:]
        }
    }

    private var activeReauthorizationPrompt: Binding<ReauthorizationPrompt?> {
        Binding(
            get: { model.reauthorizationPrompt },
            set: { newValue in
                if newValue == nil, model.reauthorizationPrompt != nil {
                    model.dismissCurrentReauthorizationPrompt()
                }
            }
        )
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
        browsingSourceWindows ? libraryModel.detail?.generation : presentationState.generation
    }

    private func enqueuePreviewIfNeeded(_ hit: ManagedLibraryReply.Hit) {
        let id = hit.id
        guard let generation = previewGeneration, !libraryModel.selection.isEmpty else { return }
        if previewCache.sync(library: libraryModel.selection, generation: generation) {
            previewStates = [:]
            cancelPreviewWork()
        }
        visiblePreviewIDs.insert(id)
        if previewCache.images[id] != nil {
            previewStates[id] = .available
            return
        }
        if previewStates[id] == .available {
            previewStates[id] = .notRequested
        }
        if previewTasks[id] != nil { return }
        guard previewStates[id] == nil || previewStates[id] == .notRequested else { return }
        previewStates[id] = .loading
        pendingPreviewHits[id] = hit
        if !pendingPreviewIDs.contains(id) { pendingPreviewIDs.append(id) }
        drainPreviewQueue()
    }

    private func previewDidDisappear(_ id: String) {
        visiblePreviewIDs.remove(id)
        pendingPreviewHits[id] = nil
        pendingPreviewIDs.removeAll { $0 == id }
        previewTasks[id]?.cancel()
        if previewCache.images[id] == nil { previewStates[id] = .notRequested }
        drainPreviewQueue()
    }

    private func drainPreviewQueue() {
        while previewInFlightCount < PersonalPreviewCache.maximumConcurrentRequests, !pendingPreviewIDs.isEmpty {
            let id = pendingPreviewIDs.removeFirst()
            guard visiblePreviewIDs.contains(id), let hit = pendingPreviewHits.removeValue(forKey: id),
                  let generation = previewGeneration else { continue }
            let library = libraryModel.selection
            previewInFlightCount += 1
            previewTasks[id] = Task { @MainActor in
                let result = await model.fetchPersonalPreviewImage(
                    libraryID: library, generationID: generation, hit: hit, profile: "CARD"
                )
                let cancelled = Task.isCancelled
                previewTasks[id] = nil
                previewInFlightCount = max(0, previewInFlightCount - 1)
                let current = libraryModel.selection == library && previewGeneration == generation
                if !cancelled && current && visiblePreviewIDs.contains(id) {
                    switch result {
                    case .available(let image):
                        previewCache.store(
                            image,
                            for: id,
                            library: library,
                            generation: generation,
                            updating: &previewStates
                        )
                    case .unavailable:
                        previewStates[id] = .unavailable
                    case .failed(let code):
                        previewStates[id] = .failed(code)
                    }
                } else if visiblePreviewIDs.contains(id) {
                    previewStates[id] = .notRequested
                    if current { enqueuePreviewIfNeeded(hit) }
                }
                drainPreviewQueue()
            }
        }
    }

    private func cancelPreviewWork() {
        previewTasks.values.forEach { $0.cancel() }
        pendingPreviewIDs = []
        pendingPreviewHits = [:]
        visiblePreviewIDs = []
    }

    private func createCollection() {
        let title = newCollectionTitle.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty else { return }
        collectionMessage = ""
        libraryModel.busy = true
        Task { @MainActor in
            defer { libraryModel.busy = false }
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

    enum PersonalHitSaveValidationResult: Equatable {
        case valid(query: String, rank: Int, evidenceClass: String)
        case invalid(message: String)
    }

    nonisolated static func validatePersonalHitSaveProvenance(
        query: String,
        hits: [ManagedLibraryReply.Hit],
        hit: ManagedLibraryReply.Hit
    ) -> PersonalHitSaveValidationResult {
        let trimmed = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty,
              let hitIndex = hits.firstIndex(where: { $0.id == hit.id }) else {
            return .invalid(message: "Search provenance is unavailable for saving this hit.")
        }
        guard let evidenceClass = hit.evidence_class, AssertionEvidenceClass.isValid(evidenceClass) else {
            return .invalid(message: "Assertion evidence class is unavailable for saving this hit.")
        }
        return .valid(query: trimmed, rank: hitIndex + 1, evidenceClass: evidenceClass)
    }

    private func saveToCollection(_ hit: ManagedLibraryReply.Hit) {
        guard let generation = presentationState.generation else { return }
        let validatedQuery: String
        let rank: Int
        let evidenceClass: String
        switch Self.validatePersonalHitSaveProvenance(
            query: presentationState.query,
            hits: presentationState.hits,
            hit: hit
        ) {
        case .valid(let q, let r, let ec):
            validatedQuery = q
            rank = r
            evidenceClass = ec
        case .invalid(let message):
            collectionMessage = message
            return
        }
        guard !selectedCollectionID.isEmpty else {
            let ref = formatSavedCollectionReference(library: libraryModel.selection, generation: generation, hit: hit)
            collectionMessage = "Select or create a collection first. Reference: \(ref)"
            return
        }
        let targetCollectionID = selectedCollectionID
        let library = libraryModel.selection
        collectionMessage = ""
        libraryModel.busy = true
        Task { @MainActor in
            defer { libraryModel.busy = false }
            do {
                let saved = try await model.savePersonalHitToCollection(
                    collectionID: targetCollectionID,
                    libraryID: library,
                    generationID: generation,
                    hit: hit,
                    query: validatedQuery,
                    rank: rank,
                    evidenceClass: evidenceClass
                )
                collectionMessage = "Saved to \"\(saved.title)\"."
            } catch {
                collectionMessage = personalLibraryErrorMessage(error)
            }
        }
    }

    private func play(_ hit: ManagedLibraryReply.Hit) {
        guard !libraryModel.busy, destination == .discover else { return }
        presentationState.invalidatePlayback()
        let context = presentationState.playbackContext
        libraryModel.message = ""
        playbackPermissionDenied = false
        player?.pause()
        player = nil
        playbackAccessLease?.release()
        playbackAccessLease = nil
        guard let generation = presentationState.generation else { return }
        let library = libraryModel.selection
        libraryModel.busy = true
        Task { @MainActor in
            defer { libraryModel.busy = false }
            do {
                let reply = try await model.manageLibrary(.library_playback, [
                    "library_id": library, "occurrence_id": hit.occurrence_id,
                    "window_fingerprint": hit.window_fingerprint, "generation": generation])
                guard presentationState.playbackContext == context else { return }
                guard let path = reply.source_path, let pts = reply.relative_pts, pts >= 0,
                      let n = reply.timebase_num, let d = reply.timebase_den,
                      let offset = sourcePTSAsCMTime(pts: Int(pts), timebaseNumerator: Int(n),
                                                     timebaseDenominator: Int(d)) else { throw BridgeError.invalidPayload }
                let assetURL = URL(fileURLWithPath: path)
                let nextLease = model.acquirePlaybackLease(for: assetURL)
                let asset = AVURLAsset(url: assetURL)
                guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                    throw BridgeError.invalidPayload
                }
                let segments = try await track.load(.segments)
                let target: CMTime
                if let sourcePTS = reply.source_pts, let streamStartPTS = reply.stream_start_pts {
                    let (relativePTS, overflow) = sourcePTS.subtractingReportingOverflow(streamStartPTS)
                    guard !overflow, relativePTS == pts,
                          let presentationTime = sourcePTSAsCMTime(
                            pts: Int(sourcePTS), timebaseNumerator: Int(n), timebaseDenominator: Int(d)
                          ),
                          let mapped = PlaybackController.mapPresentationTimeToTarget(
                            presentationTime, trackSegments: segments
                          ) else { throw BridgeError.invalidPayload }
                    target = mapped
                } else {
                    // RC02 response compatibility: retain its established
                    // source-coordinate path for old bridge runtimes.
                    guard let mapped = PlaybackController.mapSourceOffsetToTarget(offset, trackSegments: segments) else {
                        throw BridgeError.invalidPayload
                    }
                    target = mapped
                }
                let next = AVPlayer(playerItem: AVPlayerItem(asset: asset))
                guard await PlaybackController.seekWhenReady(player: next, to: target) else {
                    throw BridgeError.invalidPayload
                }
                guard presentationState.playbackContext == context, libraryModel.selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                playbackAccessLease = nextLease
                player = next
                next.play()
            } catch {
                guard presentationState.playbackContext == context, libraryModel.selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                if PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(error) {
                    playbackPermissionDenied = true
                }
                libraryModel.message = personalPlaybackErrorMessage(error)
            }
        }
    }

    private func selectResearchHit(_ hitID: String) {
        guard hitID != presentationState.selectedHit else { return }
        player?.pause(); player = nil
        playbackAccessLease?.release(); playbackAccessLease = nil
        presentationState.selectHit(hitID)
    }

    private func choose(_ operation: BridgeOperation) {
        let initialDirectory = generatedQualificationFixture(in: ProcessInfo.processInfo.environment).map {
            URL(fileURLWithPath: $0, isDirectory: true)
        }
        guard let url = model.presentOpenPanel(
            title: operation == .library_relink ? "Relink Personal Library Folder" : "Add Personal Library Folder",
            prompt: "Authorize",
            canChooseFiles: false,
            canChooseDirectories: true,
            initialDirectory: initialDirectory
        ) else { return }
        model.authorizePersonalLibraryURL(
            url,
            libraryID: operation == .library_relink && !libraryModel.selection.isEmpty ? libraryModel.selection : nil
        )
        request(operation, path: url.path, authorizedURL: url)
    }

    private func submitSearch() {
        guard !libraryModel.busy, !model.isWorking,
              !presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        player?.pause()
        player = nil
        playbackAccessLease?.release()
        playbackAccessLease = nil
        request(.library_search)
    }

    private func request(_ operation: BridgeOperation, path: String? = nil, authorizedURL: URL? = nil) {
        guard !libraryModel.busy else { return }
        presentationState.selectLibrary(libraryModel.selection)
        let searchToken = operation == .library_search ? presentationState.beginSearch() : nil
        let query = presentationState.query
        Task { @MainActor in
            var rekeyedCreatedBookmark = false
            let succeeded = await libraryModel.perform(
                operation,
                path: path,
                query: query,
                using: model.manageLibrary,
                onLibraryCreated: { createdID in
                    if let authorizedURL {
                        model.rekeyPersonalLibraryBookmark(for: authorizedURL, to: createdID)
                        rekeyedCreatedBookmark = true
                    }
                }
            ) { result in
                if let searchToken, let generationID = result.generation {
                    let found = result.hits ?? []
                    if presentationState.accept(searchToken, generation: generationID, hits: found) {
                        let previouslyVisible = visiblePreviewIDs
                        cancelPreviewWork()
                        previewStates = [:]
                        _ = previewCache.sync(library: libraryModel.selection, generation: generationID)
                        for hit in found where previouslyVisible.contains(hit.id) {
                            enqueuePreviewIfNeeded(hit)
                        }
                    }
                }
            }
            if operation == .library_create, !succeeded, !rekeyedCreatedBookmark, let authorizedURL {
                model.removePersonalLibraryBookmark(forKey: authorizedURL.standardizedFileURL.path)
            }
            if succeeded, operation == .library_relink {
                playbackPermissionDenied = false
            }
        }
    }
}

private struct PersonalReauthorizationSheetView: View {
    private enum FocusTarget: Hashable {
        case reauthorize
        case dismiss
    }

    let prompt: ReauthorizationPrompt
    let pendingCount: Int
    let isReauthorizing: Bool
    let onReauthorize: () -> Void
    let onDismiss: () -> Void

    @FocusState private var focusedControl: FocusTarget?

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 10) {
                Image(systemName: "exclamationmark.triangle.fill")
                    .font(.title2)
                    .foregroundStyle(.orange)
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: 2) {
                    Text("Folder access required")
                        .font(.title3.weight(.semibold))
                        .accessibilityAddTraits(.isHeader)
                    Text(prompt.slot.displayName)
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                }
            }

            Text(prompt.message)
                .font(.body)
                .fixedSize(horizontal: false, vertical: true)

            if pendingCount > 1 {
                Text("1 of \(pendingCount) folders requiring access")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .accessibilityLabel("Prompt 1 of \(pendingCount) folders requiring access")
            }

            HStack(spacing: 12) {
                if isReauthorizing {
                    ProgressView()
                        .controlSize(.small)
                        .accessibilityLabel("Reauthorizing folder")
                }
                Spacer()
                Button("Dismiss") {
                    onDismiss()
                }
                .keyboardShortcut(.cancelAction)
                .focused($focusedControl, equals: .dismiss)
                .disabled(isReauthorizing)
                .accessibilityLabel("Dismiss reauthorization prompt for \(prompt.slot.displayName)")
                .accessibilityHint("Closes this prompt and moves to the next pending folder if any.")

                Button("Reauthorize…") {
                    onReauthorize()
                }
                .keyboardShortcut(.defaultAction)
                .focused($focusedControl, equals: .reauthorize)
                .disabled(isReauthorizing)
                .accessibilityLabel("Reauthorize \(prompt.slot.displayName)")
                .accessibilityHint("Opens a folder picker to restore access and relink this library.")
            }
        }
        .padding(24)
        .frame(minWidth: 440, maxWidth: 520)
        .onAppear {
            focusedControl = .reauthorize
        }
        .onChange(of: prompt.id) { _, _ in
            focusedControl = .reauthorize
        }
    }
}
