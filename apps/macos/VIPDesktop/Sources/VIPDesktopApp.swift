import SwiftUI
import AVKit
import AppKit
import Foundation

private let maximumBridgeLineBytes = 65_536

struct BridgeLaunchConfiguration: Equatable {
    let executable: String
    let arguments: [String]
    let environment: [String: String]
}

func makeBridgeLaunchConfiguration(python: String, projectRoot: String, manifest: String,
                                   indexRoot: String, modelProfile: String,
                                   parentEnvironment: [String: String]) -> BridgeLaunchConfiguration {
    let collections = URL(fileURLWithPath: indexRoot).appendingPathComponent("collections.sqlite3").path
    let previewCache = URL(fileURLWithPath: indexRoot).appendingPathComponent("preview-cache").path
    let playbackPolicy = URL(fileURLWithPath: indexRoot).appendingPathComponent("source-playback-policy.json").path
    var arguments = ["-m", "vip_fvs.bridge", "--manifest", manifest,
                     "--index-root", indexRoot, "--fake-embedder",
                     "--attribute-verified-occurrences", "--collections-db", collections,
                     "--source-playback-policy", playbackPolicy,
                     "--preview-cache-root", previewCache]
    if !modelProfile.isEmpty { arguments += ["--model-profile-json", modelProfile] }
    if let recovery = parentEnvironment["VIP_FVS_SYNTHETIC_RECOVERY_CONFIG"], !recovery.isEmpty {
        arguments += ["--synthetic-recovery-config", recovery]
    }
    var environment = [
        "PYTHONPATH": ["\(projectRoot)/src", "\(projectRoot)/experiments"].joined(separator: ":"),
        "PYTHONNOUSERSITE": "1",
    ]
    for key in ["PATH", "TMPDIR", "LANG", "LC_ALL"] {
        if let value = parentEnvironment[key] { environment[key] = value }
    }
    return BridgeLaunchConfiguration(executable: python, arguments: arguments, environment: environment)
}

struct BridgeEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: BridgeResult?
}

struct BridgeResult: Decodable {
    let status: String?
    let index_availability: String?
    let error_code: String?
    let candidates: [BridgeCandidate]?
    let candidate: BridgeCandidate?
    let availability: String?
    let source_locator: String?
    let source_verification_state: String?
    let playback_identity_continuity: String?
    let preview_bytes_base64: String?
    let preview_kind: String?
    let requested_sample_offsets_seconds: [Double]?
    let timing_basis: String?
    let sources: [BridgeSource]?
    let collections: [BridgeCollection]?
    let collection: BridgeCollection?
    let selections: [BridgeSavedSelection]?
    let total: Int?
    let offset: Int?
    let index_evidence_state: String?
    let generation_id: String?
    let semantic_space_id: String?
    let source_count: Int?
    let reconciliation_preview: [[String: String]]?
    let mutation_capability: String?
    let activation_state: String?
    let frame_count: Int?
    let layout: String?
}

enum WorkspaceSection: String, CaseIterable, Identifiable {
    case search = "AI Search", library = "Video Library", collections = "Collections"
    case indexManager = "Index Manager", settings = "Settings"
    var id: String { rawValue }
    var symbol: String {
        switch self {
        case .search: "sparkle.magnifyingglass"
        case .library: "film.stack"
        case .collections: "rectangle.stack"
        case .indexManager: "externaldrive"
        case .settings: "gearshape"
        }
    }
}

struct BridgeSource: Decodable, Identifiable {
    let occurrence_id: String?
    let occurrence_identity_state: String?
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let source_availability: String
    let index_evidence_state: String
    let generation_id: String?
    let semantic_space_id: String?
    let preview_availability: String
    let playback_state: String
    var id: String { occurrence_id ?? revision_id }
}

struct BridgeCollection: Decodable, Identifiable {
    let collection_id: String
    let title: String
    let created_at: String
    let updated_at: String
    var id: String { collection_id }
}

struct BridgeSavedSelection: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let occurrence_id: String
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let generation_id: String?
    let semantic_space_id: String?
    let source_availability: String?
    let current_identity_state: String?
    let index_evidence_state: String?
    var id: String { selection_id }
}

struct BridgeCandidate: Decodable, Identifiable {
    let candidate_ref: String?
    let source_revision_ref: String?
    let source_occurrence_ref: String?
    let query: String?
    let rank: Int?
    let score: Double?
    let candidate_type: String?
    let evidence_class: String?
    let source_sample_pts: Int?
    let source_timebase_num: Int?
    let source_timebase_den: Int?
    let selected_stream_index: Int?
    let stream_attribution_state: String?
    let occurrence_identity_state: String?
    let source_availability: String?
    let preview_availability: String?
    let interval_availability: String?
    let interval_start_pts: Int?
    let interval_end_pts_exclusive: Int?
    let interval_timebase_num: Int?
    let interval_timebase_den: Int?
    let interval_provenance: String?

    var id: String { candidate_ref ?? "candidate-\(rank ?? 0)" }
}

/// Serializes all IO so a live reference context cannot be used concurrently or out of order.
final class PythonBridge: @unchecked Sendable {
    private let queue = DispatchQueue(label: "vip.local-bridge.serial")
    private var process: Process?
    private var input: FileHandle?
    private var output: FileHandle?
    private var stderrPipe: Pipe?
    private var launchConfiguration: BridgeLaunchConfiguration?
    private var responseBuffer = Data()
    private var requestCounter: UInt64 = 0

    func start(python: String, projectRoot: String, manifest: String, indexRoot: String,
               modelProfile: String = "") throws {
        try queue.sync {
            let configuration = makeBridgeLaunchConfiguration(
                python: python, projectRoot: projectRoot, manifest: manifest,
                indexRoot: indexRoot, modelProfile: modelProfile,
                parentEnvironment: ProcessInfo.processInfo.environment
            )
            if process?.isRunning == true, launchConfiguration == configuration { return }
            if process?.isRunning == true { process?.terminate(); process?.waitUntilExit() }
            try? input?.close()
            try? output?.close()
            try? stderrPipe?.fileHandleForReading.close()
            let child = Process()
            child.executableURL = URL(fileURLWithPath: python)
            child.arguments = configuration.arguments
            child.environment = configuration.environment
            let stdin = Pipe()
            let stdout = Pipe()
            let stderr = Pipe()
            child.standardInput = stdin
            child.standardOutput = stdout
            child.standardError = stderr
            try child.run()
            process = child
            input = stdin.fileHandleForWriting
            output = stdout.fileHandleForReading
            stderrPipe = stderr
            launchConfiguration = configuration
            responseBuffer.removeAll(keepingCapacity: true)
            let stderrReader = stderr.fileHandleForReading
            DispatchQueue.global(qos: .utility).async {
                while !stderrReader.availableData.isEmpty { }
            }
        }
    }

    func search(query: String, topK: Int) throws -> Data {
        try exchange(operation: "search", arguments: ["query": query, "top_k": topK])
    }

    func detail(candidateRef: String) throws -> Data {
        try exchange(operation: "candidate_detail", arguments: ["candidate_ref": candidateRef])
    }

    func sourcePlayback(candidateRef: String) throws -> Data {
        try exchange(operation: "source_playback", arguments: ["candidate_ref": candidateRef])
    }

    func cachedPreview(candidateRef: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview", arguments: [
            "candidate_ref": candidateRef, "preview_kind": kind,
        ])
    }

    func similarity(candidateRef: String, mode: String, topK: Int) throws -> Data {
        try exchange(operation: "similarity", arguments: [
            "candidate_ref": candidateRef, "mode": mode, "top_k": topK,
        ])
    }

    func library(limit: Int = 50, offset: Int = 0) throws -> Data {
        try exchange(operation: "library", arguments: ["limit": limit, "offset": offset])
    }

    func collectionList() throws -> Data {
        try exchange(operation: "collection_list", arguments: ["limit": 100, "offset": 0])
    }

    func collectionCreate(title: String) throws -> Data {
        try exchange(operation: "collection_create", arguments: ["title": title])
    }

    func collectionDetail(id: String) throws -> Data {
        try exchange(operation: "collection_detail", arguments: ["collection_id": id])
    }

    func collectionRename(id: String, title: String) throws -> Data {
        try exchange(operation: "collection_rename", arguments: ["collection_id": id, "title": title])
    }

    func collectionAddCandidate(collectionID: String, candidateRef: String) throws -> Data {
        try exchange(operation: "collection_add_candidate", arguments: [
            "collection_id": collectionID, "candidate_ref": candidateRef,
        ])
    }

    func collectionRemoveSelection(collectionID: String, selectionID: String) throws -> Data {
        try exchange(operation: "collection_remove_selection", arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func indexManager() throws -> Data {
        try exchange(operation: "index_manager", arguments: [:])
    }

    func indexManagerReconcile() throws -> Data {
        try exchange(operation: "index_manager_reconcile", arguments: [:])
    }

    func sourceIdentityPlayback(occurrenceID: String) throws -> Data {
        try exchange(operation: "source_identity_playback", arguments: ["occurrence_id": occurrenceID])
    }

    func cachedPreviewIdentity(occurrenceID: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview_identity", arguments: [
            "occurrence_id": occurrenceID, "preview_kind": kind,
        ])
    }

    func stop() {
        queue.sync {
            if process?.isRunning == true { process?.terminate(); process?.waitUntilExit() }
            try? input?.close()
            try? output?.close()
            try? stderrPipe?.fileHandleForReading.close()
            process = nil
            input = nil
            output = nil
            stderrPipe = nil
            launchConfiguration = nil
            responseBuffer.removeAll(keepingCapacity: false)
        }
    }

    private func exchange(operation: String, arguments: [String: Any]) throws -> Data {
        try queue.sync {
            guard process?.isRunning == true, let input, let output else {
                throw BridgeError.notRunning
            }
            requestCounter &+= 1
            let requestID = "vip-\(requestCounter)"
            let request: [String: Any] = [
                "protocol_version": 1, "request_id": requestID,
                "operation": operation, "arguments": arguments,
            ]
            var bytes = try JSONSerialization.data(withJSONObject: request, options: [.sortedKeys])
            guard bytes.count <= maximumBridgeLineBytes else { throw BridgeError.requestTooLarge }
            bytes.append(0x0a)
            try input.write(contentsOf: bytes)
            let response = try readResponse(from: output)
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: response)
            guard envelope.protocol_version == 1, envelope.request_id == requestID else {
                throw BridgeError.responseMismatch
            }
            return response
        }
    }

    private func readResponse(from handle: FileHandle) throws -> Data {
        while let newline = responseBuffer.firstIndex(of: 0x0a) {
            let line = responseBuffer[..<newline]
            responseBuffer.removeSubrange(...newline)
            if line.isEmpty { continue }
            return Data(line)
        }
        while true {
            let chunk = handle.availableData
            guard !chunk.isEmpty else { throw BridgeError.processExited }
            responseBuffer.append(chunk)
            guard responseBuffer.count <= maximumBridgeLineBytes + 1 else {
                throw BridgeError.responseTooLarge
            }
            if let newline = responseBuffer.firstIndex(of: 0x0a) {
                let line = responseBuffer[..<newline]
                responseBuffer.removeSubrange(...newline)
                return Data(line)
            }
        }
    }
}

enum BridgeError: LocalizedError {
    case notRunning, requestTooLarge, responseTooLarge, responseMismatch, processExited
    var errorDescription: String? {
        switch self {
        case .notRunning: "The local search bridge is not running."
        case .requestTooLarge: "The request exceeded the bridge limit."
        case .responseTooLarge: "The bridge response exceeded the limit."
        case .responseMismatch: "The bridge response did not match this request."
        case .processExited: "The local search bridge stopped. Start it again to search."
        }
    }
}

@MainActor
final class DiscoveryModel: ObservableObject {
    @Published var section: WorkspaceSection = .search
    @Published var projectRoot = ""
    @Published var pythonPath = ""
    @Published var manifestPath = ""
    @Published var indexRoot = ""
    @Published var modelProfilePath = ""
    @Published var query = ""
    @Published var candidates: [BridgeCandidate] = []
    @Published var selectedCandidate: BridgeCandidate?
    @Published var player: AVPlayer?
    @Published var previewStatus = "Preview not requested."
    @Published var cachedPreviewImage: NSImage?
    @Published var cachedPreviewStatus = "Cached contact sheet not requested."
    @Published var status = "Configure a synthetic manifest and index to begin."
    @Published var isWorking = false
    @Published var sources: [BridgeSource] = []
    @Published var selectedSource: BridgeSource?
    @Published var libraryPreviewImage: NSImage?
    @Published var libraryPreviewStatus = "Select a source to inspect its cached preview."
    @Published var collections: [BridgeCollection] = []
    @Published var selectedCollection: BridgeCollection?
    @Published var savedSelections: [BridgeSavedSelection] = []
    @Published var collectionTitle = ""
    @Published var indexSummary = "Index status not checked."
    @Published var indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    @Published var libraryOffset = 0
    @Published var libraryTotal = 0
    private let bridge = PythonBridge()

    func search() {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty, !isWorking else { return }
        player?.pause()
        player = nil
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        isWorking = true
        status = "Searching the local index…"
        let python = pythonPath, project = projectRoot, manifest = manifestPath, index = indexRoot
        let profile = modelProfilePath
        let text = query
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index, modelProfile: profile)
                    return try bridge.search(query: text, topK: 20)
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                candidates = response.result?.candidates ?? []
                selectedCandidate = nil
                player?.pause()
                player = nil
                previewStatus = "Preview not requested."
                cachedPreviewImage = nil
                cachedPreviewStatus = "Cached contact sheet not requested."
                status = response.status == "OK"
                    ? "\(candidates.count) results · local synthetic runtime"
                    : response.result?.error_code ?? response.error_code ?? response.status
            } catch {
                candidates = []
                selectedCandidate = nil
                status = error.localizedDescription
            }
            isWorking = false
        }
    }

    func select(_ candidate: BridgeCandidate) {
        guard let ref = candidate.candidate_ref, !isWorking,
              !pythonPath.isEmpty, !projectRoot.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty else { return }
        isWorking = true
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        let python = pythonPath, project = projectRoot, manifest = manifestPath, index = indexRoot
        let profile = modelProfilePath
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index, modelProfile: profile)
                    return try bridge.detail(candidateRef: ref)
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                player?.pause()
                player = nil
                previewStatus = "Preview not requested."
                selectedCandidate = response.result?.candidate
                if selectedCandidate == nil { status = response.result?.error_code ?? "Candidate detail unavailable." }
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func playPreview() {
        guard let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        isWorking = true
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        let python = pythonPath, project = projectRoot, manifest = manifestPath, index = indexRoot
        let profile = modelProfilePath
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index, modelProfile: profile)
                    return try bridge.sourcePlayback(candidateRef: ref)
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let locator = response.result?.source_locator,
                   response.result?.availability == "AVAILABLE",
                   response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
                   response.result?.playback_identity_continuity == "NOT_ESTABLISHED" {
                    let url = URL(fileURLWithPath: locator)
                    let asset = AVURLAsset(url: url)
                    guard try await asset.load(.isPlayable) else {
                        player?.pause()
                        player = nil
                        previewStatus = "Source is verified at admission, but AVKit cannot play this format."
                        isWorking = false
                        return
                    }
                    player?.pause()
                    player = AVPlayer(url: url)
                    previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
                } else {
                    player?.pause()
                    player = nil
                    previewStatus = response.result?.error_code ?? "Original source playback unavailable."
                }
            } catch {
                player?.pause()
                player = nil
                previewStatus = "Original source playback unavailable."
            }
            isWorking = false
        }
    }

    func loadCachedPreview(kind: String) {
        guard let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        isWorking = true
        cachedPreviewStatus = "Loading the cached \(kind.lowercased().replacingOccurrences(of: "_", with: " "))…"
        let python = pythonPath, project = projectRoot, manifest = manifestPath, index = indexRoot
        let profile = modelProfilePath
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index, modelProfile: profile)
                    return try bridge.cachedPreview(candidateRef: ref, kind: kind)
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let encoded = response.result?.preview_bytes_base64,
                   response.result?.availability == "AVAILABLE",
                   response.result?.preview_kind == kind,
                   response.result?.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
                   let imageData = Data(base64Encoded: encoded),
                   let image = NSImage(data: imageData) {
                    cachedPreviewImage = image
                    let offsets = response.result?.requested_sample_offsets_seconds ?? []
                    cachedPreviewStatus = "Cached \(kind.lowercased().replacingOccurrences(of: "_", with: " ")) · requested offsets: \(offsets.map { String($0) }.joined(separator: ", ")) s · not native PTS."
                } else {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            } catch {
                cachedPreviewImage = nil
                cachedPreviewStatus = "Cached contact sheet unavailable."
            }
            isWorking = false
        }
    }

    func similar(mode: String) {
        guard let ref = selectedCandidate?.candidate_ref, !isWorking,
              !pythonPath.isEmpty, !projectRoot.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty else { return }
        isWorking = true
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        let python = pythonPath, project = projectRoot, manifest = manifestPath, index = indexRoot
        let profile = modelProfilePath
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index, modelProfile: profile)
                    return try bridge.similarity(candidateRef: ref, mode: mode, topK: 20)
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                candidates = response.result?.candidates ?? []
                selectedCandidate = nil
                player?.pause()
                player = nil
                previewStatus = "Preview not requested."
                status = response.status == "OK"
                    ? "\(candidates.count) similar results · \(mode.lowercased())"
                    : response.result?.error_code ?? response.error_code ?? response.status
            } catch {
                candidates = []
                selectedCandidate = nil
                status = error.localizedDescription
            }
            isWorking = false
        }
    }

    func loadLibrary(next: Bool = false) {
        guard !isWorking else { return }
        if next { libraryOffset = min(libraryOffset + 50, max(0, libraryTotal - 1)) }
        else { libraryOffset = 0 }
        let offset = libraryOffset
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.library(offset: offset)
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                sources = result?.sources ?? []
                libraryTotal = result?.total ?? 0
                status = result?.status == "OK" ? "\(libraryTotal) manifest sources · browse does not run semantic search" : (result?.error_code ?? "Library unavailable.")
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func loadCollections() {
        guard !isWorking else { return }
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionList()
                }.value
                collections = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collections ?? []
                status = "\(collections.count) saved collections"
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func openCollection(_ collection: BridgeCollection) {
        guard !isWorking else { return }
        selectedCollection = collection
        collectionTitle = collection.title
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionDetail(id: collection.collection_id)
                }.value
                savedSelections = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.selections ?? []
                status = "Saved evidence reopened; current source and index states are shown separately."
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func createCollection() {
        guard !isWorking else { return }
        let title = collectionTitle
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionCreate(title: title)
                }.value
                let item = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collection
                if let item { selectedCollection = item; collectionTitle = item.title }
                status = item == nil ? "Collection could not be created." : "Collection saved locally."
            } catch { status = error.localizedDescription }
            isWorking = false
            loadCollections()
        }
    }

    func renameCollection() {
        guard let selectedCollection, !isWorking else { return }
        let title = collectionTitle
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionRename(id: selectedCollection.collection_id, title: title)
                }.value
                self.selectedCollection = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collection
                status = "Collection renamed."
            } catch { status = error.localizedDescription }
            isWorking = false
            loadCollections()
        }
    }

    func saveCurrentCandidate() {
        guard let collection = selectedCollection, let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionAddCandidate(collectionID: collection.collection_id, candidateRef: ref)
                }.value
                status = try JSONDecoder().decode(BridgeEnvelope.self, from: data).status == "OK" ? "Native source timing saved to collection." : "Selection could not be saved."
            } catch { status = error.localizedDescription }
            isWorking = false
            openCollection(collection)
        }
    }

    func removeSelection(_ selection: BridgeSavedSelection) {
        guard let collection = selectedCollection, !isWorking else { return }
        isWorking = true
        Task {
            do {
                let _ = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.collectionRemoveSelection(collectionID: collection.collection_id, selectionID: selection.selection_id)
                }.value
            } catch { status = error.localizedDescription }
            isWorking = false
            openCollection(collection)
        }
    }

    func loadIndexManager() {
        guard !isWorking else { return }
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.indexManager()
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                indexMutationCapability = result?.mutation_capability ?? "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
                indexSummary = "Index \(result?.index_evidence_state ?? "NOT_OBSERVED") · \(result?.source_count ?? 0) sources · activation \(result?.activation_state ?? "STATUS_ONLY") · mutations \(result?.mutation_capability ?? "UNAVAILABLE")"
                status = "Read-only reconciliation preview: \(result?.reconciliation_preview?.count ?? 0) operations."
            } catch { indexSummary = error.localizedDescription }
            isWorking = false
        }
    }

    func reconcileIndex() {
        guard !isWorking else { return }
        isWorking = true
        Task {
            var shouldRefresh = false
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.indexManagerReconcile()
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                status = response.status == "OK" ? "Authorized synthetic reconciliation completed." : (response.result?.error_code ?? response.error_code ?? "Synthetic reconciliation unavailable.")
                shouldRefresh = response.status == "OK"
            } catch { status = error.localizedDescription }
            isWorking = false
            if shouldRefresh { loadIndexManager() }
        }
    }

    func playLibrarySource(_ source: BridgeSource) {
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED", !isWorking else {
            previewStatus = "A verified occurrence identity is required for source playback."
            return
        }
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.sourceIdentityPlayback(occurrenceID: occurrenceID)
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                guard let locator = result?.source_locator, result?.availability == "AVAILABLE" else {
                    previewStatus = "Source unavailable or playback policy refused."
                    isWorking = false
                    return
                }
                player?.pause()
                player = AVPlayer(url: URL(fileURLWithPath: locator))
                previewStatus = "Source playback is inspection-only; no exact PTS seek is asserted."
            } catch { previewStatus = "Source unavailable or playback policy refused." }
            isWorking = false
        }
    }

    func loadLibraryPreview(_ source: BridgeSource, kind: String = "CONTACT_SHEET") {
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED", !isWorking else {
            libraryPreviewImage = nil
            libraryPreviewStatus = "A verified occurrence identity is required for this preview."
            return
        }
        selectedSource = source
        isWorking = true
        Task {
            do {
                let data = try await Task.detached { [bridge, pythonPath, projectRoot, manifestPath, indexRoot, profile = modelProfilePath] in
                    try bridge.start(python: pythonPath, projectRoot: projectRoot, manifest: manifestPath, indexRoot: indexRoot, modelProfile: profile)
                    return try bridge.cachedPreviewIdentity(occurrenceID: occurrenceID, kind: kind)
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                if let encoded = result?.preview_bytes_base64, result?.availability == "AVAILABLE",
                   result?.preview_kind == kind, let bytes = Data(base64Encoded: encoded),
                   let image = NSImage(data: bytes) {
                    libraryPreviewImage = image
                    libraryPreviewStatus = "Cached preview · \(result?.requested_sample_offsets_seconds?.count ?? 0) requested offsets · not native PTS."
                } else {
                    libraryPreviewImage = nil
                    libraryPreviewStatus = "Cached preview unavailable for this revision."
                }
            } catch {
                libraryPreviewImage = nil
                libraryPreviewStatus = "Cached preview unavailable for this revision."
            }
            isWorking = false
        }
    }

    deinit { bridge.stop() }
}

@main
struct VIPDesktopApp: App {
    @StateObject private var model = DiscoveryModel()
    var body: some Scene {
        WindowGroup {
            DiscoveryView(model: model)
                .frame(minWidth: 900, minHeight: 620)
        }
    }
}

struct DiscoveryView: View {
    @ObservedObject var model: DiscoveryModel
    var body: some View {
        NavigationSplitView {
            VStack(spacing: 12) {
                Label("VIP Local Discovery", systemImage: "film.stack")
                    .font(.headline).frame(maxWidth: .infinity, alignment: .leading)
                ForEach(WorkspaceSection.allCases) { section in
                    Button {
                        model.section = section
                        switch section {
                        case .search: break
                        case .library: model.loadLibrary()
                        case .collections: model.loadCollections()
                        case .indexManager: model.loadIndexManager()
                        case .settings: break
                        }
                    } label: {
                        Label(section.rawValue, systemImage: section.symbol)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(.vertical, 5)
                            .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(model.section == section ? .isSelected : [])
                }
                if model.section == .settings { settingsForm }
                Spacer()
            }
            .padding(18)
            .navigationSplitViewColumnWidth(min: 220, ideal: 260)
        } detail: {
            Group {
                switch model.section {
                case .search: searchWorkspace
                case .library: LibraryWorkspaceView(model: model)
                case .collections: CollectionsWorkspaceView(model: model)
                case .indexManager: IndexManagerWorkspaceView(model: model)
                case .settings: ContentUnavailableView("Settings", systemImage: "gearshape", description: Text("Configure the trusted local Python project, manifest and index."))
                }
            }
            .safeAreaInset(edge: .bottom) {
                HStack {
                    if model.isWorking { ProgressView().controlSize(.small) }
                    Text(model.status).font(.caption).foregroundStyle(.secondary)
                    Spacer()
                    Text("local only").font(.caption2).foregroundStyle(.tertiary)
                }
                .padding(.horizontal, 18).padding(.vertical, 10)
                .background(.bar)
            }
        }
        .onChange(of: model.section) { _, section in
            switch section {
            case .search, .settings: break
            case .library: model.loadLibrary()
            case .collections: model.loadCollections()
            case .indexManager: model.loadIndexManager()
            }
        }
    }

    private var settingsForm: some View {
        VStack(alignment: .leading, spacing: 10) {
            Divider()
            Text("Trusted local configuration").font(.caption.weight(.semibold))
            TextField("Project folder", text: $model.projectRoot).textFieldStyle(.roundedBorder)
            TextField("Python executable", text: $model.pythonPath).textFieldStyle(.roundedBorder)
            TextField("Manifest path", text: $model.manifestPath).textFieldStyle(.roundedBorder)
            TextField("Index root", text: $model.indexRoot).textFieldStyle(.roundedBorder)
            TextField("Synthetic profile (optional)", text: $model.modelProfilePath).textFieldStyle(.roundedBorder)
            Text("Requests cannot replace these startup paths.")
                .font(.caption2).foregroundStyle(.secondary)
        }
    }

    private var searchWorkspace: some View {
        VStack(spacing: 0) {
            HStack {
                TextField("Search synthetic archive", text: $model.query)
                    .textFieldStyle(.roundedBorder).onSubmit(model.search)
                Button("Search", systemImage: "magnifyingglass", action: model.search)
                    .disabled(model.isWorking || model.query.isEmpty)
            }
            .padding(18)
            Divider()
            HStack(spacing: 0) {
                List(selection: Binding(
                    get: { model.selectedCandidate?.id },
                    set: { id in if let item = model.candidates.first(where: { $0.id == id }) { model.select(item) } }
                )) {
                    ForEach(model.candidates) { item in
                        CandidateRow(candidate: item).tag(item.id)
                    }
                }
                .listStyle(.plain).frame(minWidth: 380)
                Divider()
                detailPanel.frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
    }

    @ViewBuilder private var detailPanel: some View {
        if let item = model.selectedCandidate {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Label(item.candidate_type ?? "POINT", systemImage: "viewfinder")
                        .font(.title3.weight(.semibold))
                if let image = model.cachedPreviewImage {
                    Image(nsImage: image)
                        .resizable()
                        .scaledToFit()
                        .frame(maxWidth: 480, maxHeight: 240)
                        .accessibilityLabel("Cached visual preview; requested visual offsets are not native media timing")
                }
                    LabeledContent("Match score", value: item.score.map { String(format: "%.3f", $0) } ?? "Not observed")
                    LabeledContent("Source timing", value: timing(item))
                    LabeledContent("Stream", value: item.selected_stream_index.map(String.init) ?? "Unverified")
                    LabeledContent("Occurrence", value: item.occurrence_identity_state ?? "Not observed")
                    LabeledContent("Indexed thumbnail", value: item.preview_availability ?? "Not observed")
                    LabeledContent("Original playback", value: model.previewStatus)
                    if item.interval_availability == "AVAILABLE" {
                        LabeledContent("Interval", value: interval(item))
                        LabeledContent("Interval evidence", value: item.interval_provenance ?? "Not observed")
                    } else {
                        Label("Interval evidence unavailable", systemImage: "clock.badge.questionmark")
                            .foregroundStyle(.secondary)
                    }
                    Button("Play original source", action: model.playPreview)
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    if model.selectedCollection != nil {
                        Button("Save to \(model.selectedCollection!.title)", systemImage: "bookmark") {
                            model.saveCurrentCandidate()
                        }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    }
                    Button("Load cached contact sheet") { model.loadCachedPreview(kind: "CONTACT_SHEET") }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    Button("Load cached filmstrip") { model.loadCachedPreview(kind: "FILMSTRIP") }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    Text(model.cachedPreviewStatus)
                        .font(.caption).foregroundStyle(.secondary)
                    if let player = model.player {
                        NativePlayerView(player: player).frame(minHeight: 220)
                    }
                    Text(model.previewStatus)
                        .font(.caption).foregroundStyle(.secondary)
                    HStack {
                        Button("Similar moments") { model.similar(mode: "moment") }
                        Button("Similar videos") { model.similar(mode: "video") }
                    }
                    .disabled(model.isWorking || item.candidate_ref == nil)
                }
                .padding(24)
            }
        } else {
            ContentUnavailableView("Select a search result", systemImage: "rectangle.stack", description: Text("Candidate details stay in the live local bridge context."))
        }
    }

    private func timing(_ item: BridgeCandidate) -> String {
        guard let pts = item.source_sample_pts,
              let n = item.source_timebase_num, let d = item.source_timebase_den else { return "Unavailable" }
        return "PTS \(pts) · \(n)/\(d) s"
    }

    private func interval(_ item: BridgeCandidate) -> String {
        guard let start = item.interval_start_pts, let end = item.interval_end_pts_exclusive,
              let n = item.interval_timebase_num, let d = item.interval_timebase_den else { return "Unavailable" }
        return "\(start)–\(end) PTS · \(n)/\(d) s"
    }
}

struct CandidateRow: View {
    let candidate: BridgeCandidate
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(candidate.candidate_type ?? "POINT").font(.caption.weight(.semibold))
                Spacer()
                Text(candidate.score.map { String(format: "%.3f", $0) } ?? "")
                    .monospacedDigit().foregroundStyle(.secondary)
            }
            Text("Revision \(candidate.source_revision_ref ?? "unavailable")")
                .font(.subheadline)
            Text("PTS \(candidate.source_sample_pts.map(String.init) ?? "—") · \(candidate.preview_availability ?? "preview not observed")")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(.vertical, 5)
        .accessibilityElement(children: .combine)
    }
}


struct NativePlayerView: NSViewRepresentable {
    let player: AVPlayer

    func makeNSView(context: Context) -> AVPlayerView {
        let view = AVPlayerView()
        view.controlsStyle = .inline
        view.player = player
        return view
    }

    func updateNSView(_ view: AVPlayerView, context: Context) {
        if view.player !== player { view.player = player }
    }
}
