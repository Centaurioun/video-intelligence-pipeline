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
    struct Terms: Decodable, Equatable {
        static let catalogVersion = "ballet-ontology-v2-exploratory-1"
        struct Variant: Decodable, Equatable { let text, role: String }
        let catalog_version, mode: String
        let variants: [Variant]
        var summary: String {
            if mode == "DIRECT" { return "No unambiguous term found. Searched your original words." }
            return "Also searched for " + variants.dropFirst().map(\.text).joined(separator: " · ")
        }
    }
    let query_assistance: Terms?

    func verifiedTerms(for text: String, requested: Bool) throws -> Terms? {
        guard requested else {
            guard query_assistance == nil else { throw BridgeError.invalidPayload }
            return nil
        }
        guard let info = query_assistance, info.catalog_version == Terms.catalogVersion,
              (1...4).contains(info.variants.count),
              info.mode == (info.variants.count > 1 ? "LOCAL_TERMS" : "DIRECT"),
              info.variants.first?.text == text, info.variants.first?.role == "original",
              info.variants.allSatisfy({ !$0.text.isEmpty && $0.text.utf8.count <= 1024 }),
              info.variants.dropFirst().allSatisfy({ ["canonical_fr", "en_visual", "tr_alias"].contains($0.role) })
        else { throw BridgeError.invalidPayload }
        return info
    }

    struct Item: Decodable, Identifiable {
        let library_id: String
        let name: String
        var id: String { library_id }
    }
    struct Hit: Decodable, Identifiable {
        // Local rank before All Videos narrows the inspection to one hit. Never decoded.
        var displayedSearchRank: Int?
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
    struct CatalogSource: Decodable, Equatable, Identifiable {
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
    let compatibility_sha256: String?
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

    enum IndexProgressPresentation: Equatable, Sendable {
        case hidden
        case indeterminate
        case determinate(completed: Int, total: Int)
    }

    static func showsIndexProgress(_ state: String?) -> Bool {
        guard let state else { return false }
        return ["PREPARING", "QUEUED", "RUNNING", "CANCELLING"].contains(state)
    }

    var indexProgressPresentation: IndexProgressPresentation {
        guard Self.showsIndexProgress(state), let total, total >= 0 else { return .hidden }
        if total == 0 {
            return .indeterminate
        }
        return .determinate(completed: completed ?? 0, total: total)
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
    var needsIndexRebuild: Bool {
        coverage == "INVALID" && error_code == "LIBRARY_INDEX_VERIFICATION_FAILED" &&
            (state == "COMPLETE" || state == "IDLE")
    }

    var indexActionTitle: String {
        if state == "FAILED" || state == "CANCELLED" { return "Retry" }
        return needsIndexRebuild ? "Rebuild index" : "Index folder"
    }

    var recoveryGuidance: String? {
        if availability == "OFFLINE" { return "Reconnect the drive or relink the original folder." }
        if needsIndexRebuild {
            return mayStart
                ? "This index could not be verified. Choose Rebuild index in Index & System to scan the original videos again."
                : "This index could not be verified. Check indexing permissions in Settings."
        }
        switch state {
        case "INTERRUPTED_UNCERTAIN": return "Check the interrupted job before starting another index."
        case "FAILED", "CANCELLED": return "Check folder access, then retry indexing."
        case "IDLE": return "Index this folder to make its moments searchable."
        default: return nil
        }
    }

    var summary: String {
        var parts = [state == "INTERRUPTED_UNCERTAIN" ? "Indexing interrupted. Waiting for worker confirmation."
                     : (state ?? "Idle").capitalized]
        if coverage == "INVALID" && state == "COMPLETE" { parts.removeAll() }
        if availability == "OFFLINE" { parts.append("Folder offline. Reconnect or relink it.") }
        if coverage == "INVALID" { parts.append("Index verification failed.") }
        if coverage == "UNPUBLISHED" { parts.append("No published index.") }
        if coverage == "PARTIAL" { parts.append("Partial coverage") }
        if let included { parts.append("\(included) indexed") }
        if let excluded { parts.append("\(excluded) excluded") }
        if let error_code, !(coverage == "INVALID" && error_code == "LIBRARY_INDEX_VERIFICATION_FAILED") {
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
    typealias SleepHandler = @MainActor (Duration) async throws -> Void

    nonisolated static let defaultStatusPollDelay: Duration = .milliseconds(650)
    nonisolated static let defaultStatusRetryDelays: [Duration] = [
        .milliseconds(650),
        .milliseconds(1_300),
        .milliseconds(2_600)
    ]
    nonisolated static let transientStatusRetryMessage = "Status check interrupted. Retrying..."

    @Published var libraries: [ManagedLibraryReply.Item] = []
    @Published var selection = ""
    @Published var detail: ManagedLibraryReply?
    @Published var busy = false
    @Published var message = ""
    @Published var playbackPermissionDenied = false

    private var statusObservation = PersonalStatusObservation()
    private var statusObservationTask: Task<Void, Never>?
    private let statusPollDelay: Duration
    private let statusRetryDelays: [Duration]
    private let statusSleep: SleepHandler
    private let manageHandler: ManageHandler?

    init(
        libraries: [ManagedLibraryReply.Item] = [],
        selection: String = "",
        detail: ManagedLibraryReply? = nil,
        statusPollDelay: Duration = PersonalLibraryManagementModel.defaultStatusPollDelay,
        statusRetryDelays: [Duration] = PersonalLibraryManagementModel.defaultStatusRetryDelays,
        manageHandler: ManageHandler? = nil,
        statusSleep: @escaping SleepHandler = { try await Task.sleep(for: $0) }
    ) {
        self.libraries = libraries
        self.selection = selection
        self.detail = detail
        self.statusPollDelay = statusPollDelay
        self.statusRetryDelays = statusRetryDelays
        self.statusSleep = statusSleep
        self.manageHandler = manageHandler
    }

    private func beginStatusObservation() -> UUID {
        statusObservationTask?.cancel()
        return statusObservation.beginRequest()
    }

    func invalidateStatusObservation() {
        _ = beginStatusObservation()
    }

    func waitForStatusObservation() async {
        await statusObservationTask?.value
    }

    func clearDetail() {
        detail = nil
    }

    @discardableResult
    func reconcileInterruptedJob(using handler: ManageHandler? = nil) async -> Bool {
        await perform(.library_reconcile, using: handler)
    }

    @discardableResult
    func handleRelinkedLibrary(
        _ relinkedID: String,
        refreshedStatus: ManagedLibraryReply?,
        statusMessage: String
    ) -> Bool {
        guard selection == relinkedID else { return false }
        if let refreshedStatus {
            detail = refreshedStatus
            message = ""
        } else if !statusMessage.isEmpty {
            message = statusMessage
        }
        playbackPermissionDenied = false
        return true
    }

    @discardableResult
    func relinkSelectedLibrary(
        to url: URL,
        using model: DiscoveryModel
    ) async -> Bool {
        guard !busy, !selection.isEmpty else { return false }
        let targetID = selection
        busy = true
        defer { busy = false }
        invalidateStatusObservation()
        message = ""
        let succeeded = await model.reauthorizePersonalLibrary(
            targetID,
            url: url,
            enqueuePromptOnFailure: false
        ) { [weak self] refreshedStatus in
            self?.handleRelinkedLibrary(
                targetID,
                refreshedStatus: refreshedStatus,
                statusMessage: model.status
            )
        }
        if !succeeded {
            message = model.status
        }
        return succeeded
    }

    @discardableResult
    func perform(
        _ operation: BridgeOperation,
        path: String? = nil,
        query: String? = nil,
        expandTerms: Bool = false,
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
        let statusToken = beginStatusObservation()
        message = ""
        var args: [String: Any] = [:]
        if operation == .library_search {
            args["query"] = expandTerms ? (query ?? "") : searchText
            if expandTerms { args["expand_terms"] = true }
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
            if operation == .library_search {
                _ = try result.verifiedTerms(for: query ?? "", requested: expandTerms)
            }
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
            if ManagedLibraryReply.showsIndexProgress(current.state) {
                observeStatus(library: selection, job: current.job_id, token: statusToken, using: manage)
            }
            return true
        } catch {
            message = personalLibraryErrorMessage(error)
            if operation == .library_list,
               case BridgeError.transportUncertain(let detail) = error,
               detail != "pipe_read_timeout" {
                message += " If another VIP app or MCP client is using the model in a different workspace, close that client first."
            }
            return false
        }
    }

    private func isActiveStatusObservation(token: UUID, library: String, job: String?) -> Bool {
        statusObservation.matches(
            token,
            library: library,
            job: job,
            currentLibrary: selection,
            currentJob: detail?.job_id
        ) && !busy
    }

    private func handleStatusObservationFailure(_ error: Error, consecutiveFailures: inout Int) -> Duration? {
        consecutiveFailures += 1
        guard consecutiveFailures <= statusRetryDelays.count else {
            message = personalLibraryErrorMessage(error)
            return nil
        }
        if message.isEmpty {
            message = Self.transientStatusRetryMessage
        }
        return statusRetryDelays[consecutiveFailures - 1]
    }

    func observeStatus(library: String, job: String?, token: UUID, using handler: ManageHandler? = nil) {
        guard let manage = handler ?? manageHandler else { return }
        statusObservationTask?.cancel()
        statusObservationTask = Task { @MainActor in
            var consecutiveFailures = 0
            var nextDelay = statusPollDelay
            while !Task.isCancelled {
                do {
                    try await statusSleep(nextDelay)
                } catch {
                    return
                }
                guard !Task.isCancelled,
                      isActiveStatusObservation(token: token, library: library, job: job) else { return }
                do {
                    let current = try await manage(.library_status, ["library_id": library])
                    try current.validateStatus(for: library)
                    guard !Task.isCancelled,
                          isActiveStatusObservation(token: token, library: library, job: job),
                          current.job_id == job else { return }
                    detail = current
                    consecutiveFailures = 0
                    if message == Self.transientStatusRetryMessage {
                        message = ""
                    }
                    guard ManagedLibraryReply.showsIndexProgress(current.state) else { return }
                    nextDelay = statusPollDelay
                } catch {
                    guard !Task.isCancelled,
                          isActiveStatusObservation(token: token, library: library, job: job) else { return }
                    guard let retryDelay = handleStatusObservationFailure(error, consecutiveFailures: &consecutiveFailures) else {
                        return
                    }
                    nextDelay = retryDelay
                }
            }
        }
    }
}

struct PersonalLibraryManagementView: View {
    @ObservedObject var model: DiscoveryModel
    @StateObject private var libraryModel = PersonalLibraryManagementModel()
    @StateObject private var storageBackupModel = StorageBackupModel()
    @State private var presentationState = PersonalDiscoveryState()
    private var termPreference: Binding<Bool> {
        Binding(get: { presentationState.expandTerms }, set: { enabled in
            guard enabled != presentationState.expandTerms else { return }
            stopPlayback()
            savedDiscovery = nil
            presentationState.setExpandTerms(enabled)
        })
    }
    @State private var player: AVPlayer?
    @State private var playbackAccessLease: SecurityScopedAccessLease?
    @State private var previewCache = PersonalPreviewCache()
    @State private var previewStates: [String: PersonalPreviewCardState] = [:]
    @State private var collectionMessage = ""
    @State private var showCollectionActions = false
    @State private var newCollectionTitle = ""
    @State private var selectedCollectionID = ""
    @State private var previewVisibility = PersonalPreviewVisibilityTracker()
    @State private var pendingPreviews = PersonalPreviewQueue()
    @State private var previewTasks: [String: Task<Void, Never>] = [:]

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
        case index = "Index & System", connections = "MCP", settings = "Settings"
        var icon: String {
            switch self {
            case .discover: "magnifyingglass"
            case .library: "film.stack"
            case .collections: "rectangle.stack"
            case .index: "externaldrive"
            case .connections: "link"
            case .settings: "gearshape"
            }
        }
        var guardSurface: PersonalDiscoverGuardContext.Surface {
            switch self {
            case .discover: .discover
            case .library: .library
            default: .other
            }
        }
        var id: Self { self }
    }

    @State private var pendingInspection: AllVideosMatch?
    @State private var savedDiscovery: DiscoveryReturn?
    private var discoveryScope: [String] {
        (libraryModel.libraries + readers).map(\.id) + [readerSelection, String(storageRevision)]
    }
    @State private var allVideos = true
    @State private var readers: [ManagedLibraryReply.Item] = []
    @State private var readerSelection = ""
    @State private var storageRevision = 0
    private var storageURL: URL? { discoveryWorkspace.map { URL(fileURLWithPath: $0) } }
    private var discoverGuardContext: PersonalDiscoverGuardContext {
        PersonalDiscoverGuardContext(
            surface: destination.guardSurface,
            allVideos: allVideos,
            readerSelection: readerSelection,
            hasLibraries: !libraryModel.libraries.isEmpty,
            hasReaders: !readers.isEmpty
        )
    }
    private var showingAll: Bool {
        PersonalDiscoverGuardPolicy.showingAll(for: discoverGuardContext)
    }

    private func refreshReaders() async {
        guard let url = storageURL, let data = try? await VIPStorage.request(url, ["action":"status"]),
              let status = try? JSONDecoder().decode(StorageBackupStatus.self, from: data),
              !Task.isCancelled else { return }
        readers = status.readers.map { .init(library_id: $0.library_id, name: $0.name) }
        if !readerSelection.isEmpty && !readers.contains(where: { $0.id == readerSelection }) {
            readerSelection = ""
            allVideos = true
        }
    }

    private var folderSelection: Binding<String> {
        Binding(get: { showingAll ? readerSelection : libraryModel.selection }, set: { key in
            pendingInspection = nil
            savedDiscovery = nil
            guard destination == .discover else {
                if !key.isEmpty { libraryModel.selection = key }
                stopPlayback()
                return
            }
            readerSelection = readers.contains(where: { $0.id == key }) ? key : ""
            allVideos = key.isEmpty
            if !readerSelection.isEmpty {
                clearPortableReaderOverlap()
                return
            }
            if allVideos {
                showCollectionActions = false
                presentationState.invalidatePlayback()
            } else {
                libraryModel.selection = key
            }
            stopPlayback()
        })
    }

    private func clearPortableReaderOverlap() {
        showCollectionActions = false
        presentationState.clearResults()
        cancelPreviewWork()
        previewStates = [:]
        stopPlayback()
    }

    private func inspectMatch(_ match: AllVideosMatch) {
        performInspection(match, attempt: .initial)
    }

    private func performInspection(
        _ match: AllVideosMatch,
        attempt: PersonalDiscoverGuardPolicy.HandoffAttempt
    ) {
        stopPlayback()
        readerSelection = ""
        allVideos = false
        let handoff = LocalMatchHandoffContext(
            selectedLibrary: libraryModel.selection,
            detailGeneration: libraryModel.detail?.generation,
            match: match,
            attempt: attempt
        )
        switch PersonalDiscoverGuardPolicy.localMatchHandoffAction(for: handoff) {
        case .switchLibrary:
            pendingInspection = match
            libraryModel.selection = match.library.id
        case .refreshStatus:
            pendingInspection = match
            request(.library_status)
        case .reportIndexChanged:
            libraryModel.message = "The index changed. Search again to see current results."
        case .acceptHit:
            presentationState.selectLibrary(match.library.id)
            let token = presentationState.beginSearch()
            if presentationState.accept(token, generation: match.generation, hits: [match.hit]) {
                refreshVisiblePreviews([match.hit], generationID: match.generation)
            }
        }
    }

    @State private var destination: Destination = .discover
    @State private var showsFocus = false
    @State private var focusScope: ResearchFocusScope = .sameOccurrence
    @FocusState private var focusedDestination: Destination?

    var body: some View {
        HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 10) {
                Label("VIP", systemImage: "film.stack")
                    .font(.title2.bold()).padding(.bottom, 12)
                ForEach(Destination.allCases) { target in
                    destinationTabButton(for: target)
                }
                Spacer()
                Label("On this Mac", systemImage: "internaldrive")
                    .font(.caption).foregroundStyle(.secondary)
            }
            .padding(12)
            .frame(width: 170)
            .background(.bar)
            Divider()
            VStack(spacing: 0) {
            ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                if PersonalDiscoverGuardPolicy.shouldShowBrowseControls(for: discoverGuardContext) {
                    WorkspaceBrowseControls(presentation: $model.workspacePresentation)
                }
                if destination == .connections {
                    MCPWorkspacePanel(workspace: discoveryWorkspace, libraries: libraryModel.libraries) {
                        if !libraryModel.busy && !model.isWorking { request(.library_list) }
                    }
                        .frame(maxWidth: .infinity)
                }
                if destination == .settings {
                    settingsContent
                }
                if destination == .discover || destination == .library || destination == .index {
                    HStack {
                        if destination == .library {
                            Button("Add folder…") { choose(.library_create) }
                        }
                        Button("Refresh libraries", systemImage: "arrow.clockwise") { request(.library_list) }
                            .labelStyle(.iconOnly).help("Refresh libraries")
                        if !libraryModel.libraries.isEmpty || (destination == .discover && !readers.isEmpty) {
                            Picker("Library", selection: folderSelection) {
                                if destination == .discover { Text("All Videos").tag("")
                                    ForEach(readers) { Text("Portable · " + $0.name).tag($0.id) }
                                }
                                ForEach(libraryModel.libraries) { Text($0.name).tag($0.id) }
                            }.frame(maxWidth: 360).onChange(of: libraryModel.selection) { _, _ in
                                libraryModel.invalidateStatusObservation()
                                presentationState.selectLibrary(libraryModel.selection)
                                cancelPreviewWork()
                                previewStates = [:]
                                _ = previewCache.sync(library: libraryModel.selection, generation: nil)
                                stopPlayback()
                                libraryModel.clearDetail()
                                if !libraryModel.busy && !libraryModel.selection.isEmpty { request(.library_status) }
                            }
                        }
                    }.disabled(libraryModel.busy || model.isWorking)
                }
                if destination == .discover && libraryModel.libraries.isEmpty && readers.isEmpty && !libraryModel.busy {
                    VStack(alignment: .leading, spacing: 20) {
                        Image(systemName: "film.stack").font(.system(size: 38)).foregroundStyle(Color.accentColor)
                        Text("Find moments in your videos").font(.largeTitle.bold())
                        Text("Choose a folder on this Mac. VIP keeps your original files in place.")
                        Divider()
                        Label("Add a folder to your library", systemImage: "1.circle")
                        Label("Review the folder and start indexing", systemImage: "2.circle")
                        Label("Search by describing an action or scene", systemImage: "3.circle")
                        Button("Add video folder…", systemImage: "folder.badge.plus") {
                            destination = .library
                            choose(.library_create)
                        }
                        .buttonStyle(.borderedProminent)
                        .controlSize(.large)
                        .disabled(model.isWorking)
                    }
                    .padding(32)
                    .frame(maxWidth: 560, alignment: .leading)
                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 18))
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 32)
                }
                if showingAll && (!libraryModel.libraries.isEmpty || !readers.isEmpty) {
                    AllVideosView(model: model, libraries: readerSelection.isEmpty ? libraryModel.libraries : [],
                        workspace: storageURL, portable: readers.filter { readerSelection.isEmpty || $0.id == readerSelection },
                        query: Binding(get: { presentationState.query }, set: { presentationState.setQuery($0) }),
                        scope: discoveryScope, saved: $savedDiscovery, expandTerms: termPreference, inspect: inspectMatch)
                        .id(discoveryScope)
                        .disabled(libraryModel.busy || model.isWorking)
                } else if let detail = libraryModel.detail, detail.library_id == libraryModel.selection {
                    if destination == .discover && !["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        ContentUnavailableView {
                            Label("Search needs a published index", systemImage: "externaldrive")
                        } description: {
                            Text(detail.recoveryGuidance ?? detail.summary)
                        } actions: {
                            Button("Open Index & System") { destination = .index }
                        }
                    }
                    if ["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        if destination == .discover {
                            HStack {
                                Image(systemName: "magnifyingglass").foregroundStyle(.secondary)
                                TextField("Describe a scene, action or subject", text: Binding(get: { presentationState.query }, set: {
                                    if $0 != presentationState.query {
                                        stopPlayback()
                                        presentationState.setQuery($0)
                                    }
                                })).textFieldStyle(.roundedBorder)
                                .onSubmit { submitSearch() }
                                LocalTermToggle(enabled: termPreference)
                                Button("Find moments") { submitSearch() }
                                    .buttonStyle(.borderedProminent)
                                    .disabled(presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                            }
                            .controlSize(.large)
                            .padding(12)
                            .background(.quaternary, in: RoundedRectangle(cornerRadius: 12))
                            .disabled(libraryModel.busy || model.isWorking)
                            if let terms = presentationState.terms {
                                Text(terms.summary).font(.callout).foregroundStyle(.secondary)
                            }
                        }
                        if destination == .library, let generation = detail.generation {
                            PersonalSourceBrowser(model: model, libraryID: libraryModel.selection, generation: generation,
                                display: model.workspacePresentation.display, images: previewCache.images,
                                states: previewStates, onVisible: enqueuePreviewIfNeeded,
                                onHidden: previewDidDisappear)
                                .id(generation)
                        } else if destination == .discover {
                            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                                if model.workspacePresentation.layout == .research {
                                    PersonalResearchResults(
                                        model: model, libraryID: libraryModel.selection,
                                        generation: presentationState.generation ?? "",
                                        query: presentationState.query, hits: presentationState.hits,
                                        selected: presentationState.selectedHit,
                                        pinned: presentationState.pinnedHitID,
                                        previewImages: previewCache.images, previewStates: previewStates,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: selectResearchHit,
                                        onTogglePin: togglePin,
                                        onPlay: play,
                                        onSave: saveToCollection
                                    )
                                } else {
                                    PersonalDiscoveryResults(
                                        hits: presentationState.hits, presentation: model.workspacePresentation,
                                        selected: presentationState.selectedHit,
                                        pinned: presentationState.pinnedHitID,
                                        hasSearched: presentationState.generation != nil,
                                        previewImages: previewCache.images,
                                        previewStates: previewStates,
                                        onPreviewVisible: enqueuePreviewIfNeeded,
                                        onPreviewHidden: previewDidDisappear,
                                        onSelect: selectResearchHit,
                                        onTogglePin: togglePin,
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
                                PersonalDiscoverInspectorView(
                                    selectedHit: presentationState.selectedHitItem,
                                    pinnedHit: presentationState.pinnedHitItem,
                                    generation: presentationState.generation,
                                    previewImages: previewCache.images,
                                    previewStates: previewStates,
                                    onFocus: { showsFocus = true },
                                    onSelectHit: selectResearchHit,
                                    onTogglePin: togglePin,
                                    onClearPin: { presentationState.clearPinnedHit() },
                                    onPreviewVisible: enqueuePreviewIfNeeded,
                                    onPreviewHidden: previewDidDisappear
                                )
                            }
                            .containerRelativeFrame(.vertical) { height, _ in max(320, height - 220) }
                            .disabled(libraryModel.busy || model.isWorking)
                            PersonalDiscoverPlayerRegion(
                                player: player,
                                selectedHit: presentationState.selectedHitItem,
                                onPlaySelected: play
                            )
                        }
                    }
                    if destination == .discover,
                       PersonalLibraryRelinkPolicy.shouldShowDiscoverInlineRelink(
                           detail: detail,
                           playbackPermissionDenied: libraryModel.playbackPermissionDenied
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
                        if let guidance = detail.recoveryGuidance {
                            Label(guidance, systemImage: "exclamationmark.triangle")
                                .foregroundStyle(.orange).fixedSize(horizontal: false, vertical: true)
                        }
                        HStack {
                            let retry = detail.state == "FAILED" || detail.state == "CANCELLED"
                            Button(detail.indexActionTitle) {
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
                if destination == .discover, !showingAll, !presentationState.hits.isEmpty {
                    DisclosureGroup("Save to collection", isExpanded: $showCollectionActions) {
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
                                    guard newValue != model.selectedCollection?.collection_id,
                                          let collection = model.collections.first(where: { $0.collection_id == newValue }) else {
                                        return
                                    }
                                    model.openCollection(collection)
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
                PersonalFocusSheetView(
                    hits: presentationState.hits,
                    selectedHitID: presentationState.selectedHit,
                    scope: $focusScope,
                    previewImages: previewCache.images,
                    previewStates: previewStates,
                    onSelectHit: selectResearchHit,
                    onPreviewVisible: enqueuePreviewIfNeeded,
                    onPreviewHidden: previewDidDisappear,
                    onPlay: { hit in
                        showsFocus = false
                        play(hit)
                    },
                    onClose: { showsFocus = false }
                )
            }
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 12)
            if !showingAll, destination == .index || destination == .library || destination == .discover,
               let detail = libraryModel.detail, detail.library_id == libraryModel.selection {
                Divider()
                HStack(spacing: 16) {
                    Text(detail.summary).font(.callout).foregroundStyle(.secondary)
                    Spacer(minLength: 8)
                    switch detail.indexProgressPresentation {
                    case .hidden:
                        EmptyView()
                    case .indeterminate:
                        ProgressView {
                            Text("Preparing index...").font(.caption)
                        }
                        .controlSize(.small)
                        .frame(maxWidth: 240, alignment: .trailing)
                    case .determinate(let completed, let total):
                        ProgressView(value: Double(completed), total: Double(total)) {
                            Text("\(completed) of \(total) windows").font(.caption)
                        }
                        .frame(maxWidth: 240)
                    }
                }
                .padding(.horizontal, 24)
                .frame(minHeight: 54)
                .background(Color(nsColor: .controlBackgroundColor))
            }
        }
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
                        savedDiscovery = nil
                        let handledSelected = libraryModel.handleRelinkedLibrary(
                            relinkedID,
                            refreshedStatus: refreshedStatus,
                            statusMessage: model.status
                        )
                        if !handledSelected, !libraryModel.busy {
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
            stopPlayback()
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
            stopPlayback()
            if target != .settings && target != .discover { savedDiscovery = nil }
            if target == .collections { model.loadCollections() }
        }
        .onChange(of: model.selectedCollection?.collection_id) { _, newID in
            selectedCollectionID = newID ?? ""
        }
        .task(id: storageRevision) { await refreshReaders() }
        .onAppear {
            selectedCollectionID = model.selectedCollection?.collection_id ?? ""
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
            stopPlayback()
            previewCache.clear(); previewStates = [:]
        }
    }

    @ViewBuilder
    private var settingsContent: some View {
        VStack(alignment: .leading, spacing: 4) {
            PersonalSettingsContent(
                presentation: $model.workspacePresentation,
                runtimeRelease: discoveryWorkspace.map(runtimeRelease(at:)) ?? "Unavailable",
                registeredLibraryCount: libraryModel.libraries.count,
                selectedLibraryName: libraryModel.libraries.first(where: { $0.id == libraryModel.selection })?.name,
                coverage: libraryModel.detail?.coverage,
                completedWindows: libraryModel.detail?.completed,
                totalWindows: libraryModel.detail?.total
            )
            if let workspace = discoveryWorkspace { MCPAccessPanel(workspace: workspace) }
            if let url = storageURL {
                StorageBackupView(
                    workspace: url,
                    libraries: libraryModel.libraries,
                    backupModel: storageBackupModel
                ) { storageRevision += 1 }
            }
            DisclosureGroup("Advanced settings file") {
                DesktopSettingsFileControls(model: model)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .disabled(libraryModel.busy)
            }
            .padding(.horizontal, 16)
        }
        .frame(maxWidth: 840)
        .frame(maxWidth: .infinity)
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

    private func destinationTabButton(for target: Destination) -> some View {
        Button {
            focusedDestination = target
            destination = target
        } label: {
            Label(target.rawValue, systemImage: target.icon)
                .frame(maxWidth: .infinity, alignment: .leading)
                .font(.subheadline.weight(destination == target ? .semibold : .regular))
                .padding(.horizontal, 10)
                .padding(.vertical, 7)
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: destination == target,
            focusValue: target,
            focused: $focusedDestination,
            cornerRadius: 7,
            badgeStyle: .inlineTrailing,
            unselectedFill: .clear,
            selectedFill: Color.accentColor.opacity(0.16)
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

    private struct PersonalPreviewScope {
        let library: String
        let generation: String
    }

    private func enqueuePreviewIfNeeded(_ event: PersonalPreviewVisibilityEvent) {
        let hit = event.hit
        let id = hit.id
        guard let generation = previewGeneration, !libraryModel.selection.isEmpty else { return }
        if previewCache.sync(library: libraryModel.selection, generation: generation) {
            previewStates = [:]
            cancelPreviewWork()
        }
        switch event.trigger {
        case .appearance:
            _ = previewVisibility.markVisible(hitID: id, consumer: event.consumer)
        case .evictionRecovery:
            let hasImage = previewCache.images[id] != nil
            let observation = PersonalPreviewObservation(
                hitID: id,
                hasCachedImage: hasImage,
                state: PersonalPreviewCardState.resolved(
                    hasCachedImage: hasImage,
                    recordedState: previewStates[id]
                )
            )
            guard previewVisibility.canAutoReloadEvictedPreview(for: observation) else { return }
            previewVisibility.recordEvictionReloadAttempt(for: id)
        }
        schedulePreviewFetchIfNeeded(hit)
    }

    private func schedulePreviewFetchIfNeeded(_ hit: ManagedLibraryReply.Hit) {
        let id = hit.id
        if previewCache.images[id] != nil {
            previewStates[id] = .available
            return
        }
        if previewStates[id] == .available {
            previewStates[id] = .notRequested
        }
        guard previewStates[id] == nil || previewStates[id] == .notRequested else { return }
        guard pendingPreviews.enqueue(hit, running: previewTasks[id]) else { return }
        previewStates[id] = .loading
        drainPreviewQueue()
    }

    private func previewDidDisappear(_ event: PersonalPreviewHiddenEvent) {
        let id = event.hitID
        _ = previewVisibility.markHidden(hitID: id, consumer: event.consumer)
        guard !previewVisibility.isVisible(id) else { return }
        pendingPreviews.remove(id)
        previewTasks[id]?.cancel()
        if previewCache.images[id] == nil { previewStates[id] = .notRequested }
        drainPreviewQueue()
    }

    private func drainPreviewQueue() {
        while previewTasks.count < PersonalPreviewCache.maximumConcurrentRequests,
              let hit = pendingPreviews.next(whileRunning: previewTasks) {
            let id = hit.id
            guard previewVisibility.isVisible(id),
                  let generation = previewGeneration else { continue }
            let scope = PersonalPreviewScope(library: libraryModel.selection, generation: generation)
            previewTasks[id] = Task { @MainActor in
                let result = await model.fetchPersonalPreviewImage(
                    libraryID: scope.library, generationID: scope.generation, hit: hit, profile: "CARD"
                )
                let cancelled = Task.isCancelled
                previewTasks[id] = nil
                let current = libraryModel.selection == scope.library && previewGeneration == scope.generation
                if !cancelled && current && previewVisibility.isVisible(id) {
                    applyPreviewResult(result, for: id, in: scope)
                }
                // The queue owns any replacement. Never replay a cancelled
                // task's old hit or overwrite the next generation's state.
                drainPreviewQueue()
            }
        }
    }

    private func applyPreviewResult(
        _ result: PersonalPreviewImageResult,
        for id: String,
        in scope: PersonalPreviewScope
    ) {
        switch result {
        case .available(let image):
            let stored = previewCache.store(
                image,
                for: id,
                library: scope.library,
                generation: scope.generation,
                updating: &previewStates
            )
            if !stored.evictedIDs.isEmpty {
                previewVisibility.recordCacheEvictions(
                    stored.evictedIDs,
                    cachedImageCount: previewCache.images.count
                )
            }
        case .unavailable:
            previewStates[id] = .unavailable
        case .failed(let code):
            previewStates[id] = .failed(code)
        }
    }

    private func cancelPreviewWork() {
        previewTasks.values.forEach { $0.cancel() }
        pendingPreviews = PersonalPreviewQueue()
        previewVisibility.reset()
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
        let rank = hits[hitIndex].displayedSearchRank ?? (hitIndex + 1)
        return .valid(query: trimmed, rank: rank, evidenceClass: evidenceClass)
    }

    private func saveToCollection(_ hit: ManagedLibraryReply.Hit) {
        guard !showingAll else { return }
        showCollectionActions = true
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
            collectionMessage = "Choose a collection or create one, then click Save Selected Hit."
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
        stopPlayback()
        guard let generation = presentationState.generation else { return }
        let library = libraryModel.selection
        libraryModel.busy = true
        Task { @MainActor in
            var pendingLease: SecurityScopedAccessLease?
            defer {
                pendingLease?.release()
                libraryModel.busy = false
            }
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
                pendingLease = model.acquirePlaybackLease(for: assetURL)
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
                try await PlaybackController.seekWhenReadyOrThrow(player: next, to: target)
                guard presentationState.playbackContext == context, libraryModel.selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                playbackAccessLease = pendingLease
                pendingLease = nil
                player = next
                next.play()
            } catch is CancellationError {
                return
            } catch {
                guard presentationState.playbackContext == context, libraryModel.selection == library,
                      presentationState.isCurrentPlayback(library: library, generation: generation, hit: hit.id) else { return }
                if PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(error) {
                    libraryModel.playbackPermissionDenied = true
                }
                libraryModel.message = personalPlaybackErrorMessage(error)
            }
        }
    }

    private func stopPlayback() {
        libraryModel.playbackPermissionDenied = false
        model.clearPlayer()
        player?.pause()
        player = nil
        playbackAccessLease?.release()
        playbackAccessLease = nil
    }

    private func togglePin(_ hitID: String) {
        if presentationState.pinnedHitID == hitID {
            presentationState.clearPinnedHit()
        } else {
            presentationState.pinHit(hitID)
        }
    }

    private func selectResearchHit(_ hitID: String) {
        guard hitID != presentationState.selectedHit else { return }
        stopPlayback()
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
        if operation == .library_relink {
            guard !libraryModel.busy, !model.isReauthorizing else { return }
            savedDiscovery = nil
            let targetID = libraryModel.selection
            presentationState.selectLibrary(targetID)
            Task { @MainActor in
                guard targetID == libraryModel.selection else { return }
                _ = await libraryModel.relinkSelectedLibrary(to: url, using: model)
            }
            return
        }
        request(operation, path: url.path, authorizedURL: url)
    }

    private func submitSearch() {
        guard !libraryModel.busy, !model.isWorking,
              !presentationState.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        stopPlayback()
        request(.library_search)
    }

    private func refreshVisiblePreviews(_ found: [ManagedLibraryReply.Hit], generationID: String) {
        let retainedIDs = Set(found.map(\.id))
        previewTasks.values.forEach { $0.cancel() }
        pendingPreviews = PersonalPreviewQueue()
        previewVisibility.retainOnly(hitIDs: retainedIDs)
        previewStates = [:]
        _ = previewCache.sync(library: libraryModel.selection, generation: generationID)
        for hit in found where previewVisibility.isVisible(hit.id) {
            schedulePreviewFetchIfNeeded(hit)
        }
    }

    private func finishInspection(_ outcome: PersonalDiscoverGuardPolicy.StatusRefreshOutcome) {
        guard let pending = pendingInspection else { return }
        pendingInspection = nil
        guard outcome == .succeeded, destination == .discover, !showingAll,
              libraryModel.selection == pending.library.id else { return }
        performInspection(pending, attempt: .afterStatusRefresh)
    }

    private func request(_ operation: BridgeOperation, path: String? = nil, authorizedURL: URL? = nil) {
        guard !libraryModel.busy else { return }
        savedDiscovery = nil
        presentationState.selectLibrary(libraryModel.selection)
        let searchToken = operation == .library_search ? presentationState.beginSearch() : nil
        let query = presentationState.query
        let expandTerms = presentationState.expandTerms
        Task { @MainActor in
            guard !libraryModel.busy else { return }
            if let authorizedURL { model.authorizePersonalLibraryURL(authorizedURL) }
            var pendingFolder = authorizedURL
            defer {
                if let pendingFolder {
                    model.removePersonalLibraryBookmark(forKey: pendingFolder.standardizedFileURL.path)
                }
            }
            let succeeded = await libraryModel.perform(
                operation,
                path: path,
                query: query,
                expandTerms: expandTerms,
                using: model.manageLibrary,
                onLibraryCreated: { createdID in
                    if let authorizedURL {
                        model.rekeyPersonalLibraryBookmark(for: authorizedURL, to: createdID)
                        pendingFolder = nil
                    }
                }
            ) { result in
                if let searchToken, let generationID = result.generation {
                    let found = result.hits ?? []
                    if presentationState.accept(searchToken, generation: generationID, hits: found,
                                                terms: result.query_assistance) {
                        refreshVisiblePreviews(found, generationID: generationID)
                    }
                }
            }
            if operation == .library_status {
                finishInspection(succeeded ? .succeeded : .failed)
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
