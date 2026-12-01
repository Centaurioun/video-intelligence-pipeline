import SwiftUI
import AVKit
import AppKit
import Foundation

private let maximumBridgeLineBytes = 65_536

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
    private var launchConfiguration: [String]?
    private var responseBuffer = Data()
    private var requestCounter: UInt64 = 0

    func start(python: String, projectRoot: String, manifest: String, indexRoot: String) throws {
        try queue.sync {
            let configuration = [python, projectRoot, manifest, indexRoot]
            if process?.isRunning == true, launchConfiguration == configuration { return }
            if process?.isRunning == true { process?.terminate(); process?.waitUntilExit() }
            try? input?.close()
            try? output?.close()
            try? stderrPipe?.fileHandleForReading.close()
            let child = Process()
            child.executableURL = URL(fileURLWithPath: python)
            child.arguments = ["-m", "vip_fvs.bridge", "--manifest", manifest,
                               "--index-root", indexRoot, "--fake-embedder",
                               "--source-playback-policy", "\(indexRoot)/source-playback-policy.json",
                               "--preview-cache-root", "\(indexRoot)/preview-cache"]
            var environment = ProcessInfo.processInfo.environment
            environment["PYTHONPATH"] = ["\(projectRoot)/src", "\(projectRoot)/experiments"]
                .joined(separator: ":")
            child.environment = environment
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
    @Published var projectRoot = ""
    @Published var pythonPath = ""
    @Published var manifestPath = ""
    @Published var indexRoot = ""
    @Published var query = ""
    @Published var candidates: [BridgeCandidate] = []
    @Published var selectedCandidate: BridgeCandidate?
    @Published var player: AVPlayer?
    @Published var previewStatus = "Preview not requested."
    @Published var cachedPreviewImage: NSImage?
    @Published var cachedPreviewStatus = "Cached contact sheet not requested."
    @Published var status = "Configure a synthetic manifest and index to begin."
    @Published var isWorking = false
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
        let text = query
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index)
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
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index)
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
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index)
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
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index)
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
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.start(python: python, projectRoot: project, manifest: manifest, indexRoot: index)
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
            VStack(alignment: .leading, spacing: 14) {
                Label("VIP Local Discovery", systemImage: "film.stack")
                    .font(.headline)
                Text("Synthetic runtime")
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(.secondary)
                Divider()
                Text("Python project")
                TextField("Project folder", text: $model.projectRoot)
                    .textFieldStyle(.roundedBorder)
                Text("Python executable")
                TextField("Python path", text: $model.pythonPath)
                    .textFieldStyle(.roundedBorder)
                Text("Manifest")
                TextField("Manifest path", text: $model.manifestPath)
                    .textFieldStyle(.roundedBorder)
                Text("Index folder")
                TextField("Index root", text: $model.indexRoot)
                    .textFieldStyle(.roundedBorder)
                Spacer()
                Text("Search and attribution run in the shared Python core. Results hide source paths.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .padding(18)
            .navigationSplitViewColumnWidth(min: 280, ideal: 320)
        } detail: {
            VStack(spacing: 0) {
                HStack {
                    TextField("Search synthetic archive", text: $model.query)
                        .textFieldStyle(.roundedBorder)
                        .onSubmit(model.search)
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
                            CandidateRow(candidate: item)
                                .tag(item.id)
                        }
                    }
                    .listStyle(.plain)
                    .frame(minWidth: 380)
                    Divider()
                    detailPanel
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
                Divider()
                HStack {
                    if model.isWorking { ProgressView().controlSize(.small) }
                    Text(model.status).font(.caption).foregroundStyle(.secondary)
                    Spacer()
                    Text("local only").font(.caption2).foregroundStyle(.tertiary)
                }
                .padding(.horizontal, 18).padding(.vertical, 10)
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


private struct NativePlayerView: NSViewRepresentable {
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
