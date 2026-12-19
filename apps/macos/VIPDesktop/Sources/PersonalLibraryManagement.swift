import AppKit
import AVKit
import SwiftUI

struct ManagedLibraryEnvelope: Decodable {
    let protocol_version: Int
    let request_id, status: String
    let result: ManagedLibraryReply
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

struct PersonalLibraryManagementView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var libraries: [ManagedLibraryReply.Item] = []
    @State private var selection = ""
    @State private var detail: ManagedLibraryReply?
    @State private var busy = false
    @State private var query = ""
    @State private var hits: [ManagedLibraryReply.Hit] = []
    @State private var player: AVPlayer?
    @State private var generation: String?
    @State private var message = ""

    var body: some View {
        GroupBox("Personal libraries") {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Button("Add folder…") { choose(.library_create) }
                    Button("Refresh libraries") { request(.library_list) }
                    if !libraries.isEmpty {
                        Picker("Library", selection: $selection) {
                            ForEach(libraries) { Text($0.name).tag($0.id) }
                        }.onChange(of: selection) { _, _ in
                            player?.pause(); player = nil; hits = []
                            detail = nil
                            if !busy && !selection.isEmpty { request(.library_status) }
                        }
                    }
                }
                if let detail, detail.library_id == selection {
                    if ["COMPLETE", "PARTIAL"].contains(detail.coverage ?? "") {
                        HStack {
                            TextField("Search this library", text: $query).textFieldStyle(.roundedBorder)
                            Button("Find moments") { request(.library_search) }
                                .disabled(query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        }
                        if let player { VideoPlayer(player: player).frame(height: 320) }
                        ForEach(hits) { hit in
                            HStack {
                                if discoveryWorkspace != nil {
                                    Button("Play original", systemImage: "play.fill") { play(hit) }
                                }
                            Text("\(hit.occurrence_id.prefix(12)) · PTS \(hit.start_pts)–\(hit.end_pts_exclusive) · \(hit.timebase_num)/\(hit.timebase_den)")
                                .font(.caption.monospaced())
                            }
                        }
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
                    }
                }
                if !message.isEmpty { Text(message).foregroundStyle(.secondary) }
            }.disabled(busy || model.isWorking)
                .onAppear { if discoveryWorkspace != nil { request(.library_list) } }
                .onDisappear { player?.pause(); player = nil }
        }
    }

    private func play(_ hit: ManagedLibraryReply.Hit) {
        player?.pause()
        player = nil
        guard let generation else { return }
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let reply = try await model.manageLibrary(.library_playback, [
                    "library_id": selection, "occurrence_id": hit.occurrence_id,
                    "window_fingerprint": hit.window_fingerprint, "generation": generation])
                guard let path = reply.source_path, let pts = reply.relative_pts, pts >= 0,
                      let n = reply.timebase_num, let d = reply.timebase_den,
                      let offset = sourcePTSAsCMTime(pts: Int(pts), timebaseNumerator: Int(n),
                                                     timebaseDenominator: Int(d)) else { throw BridgeError.invalidPayload }
                let asset = AVURLAsset(url: URL(fileURLWithPath: path))
                guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                    throw BridgeError.invalidPayload
                }
                let segments = try await track.load(.segments).filter { !$0.isEmpty }
                guard segments.count == 1 else { throw BridgeError.invalidPayload }
                let range = segments[0].timeMapping.target
                let target = CMTimeAdd(range.start, offset)
                guard CMTimeRangeContainsTime(range, time: target) else { throw BridgeError.invalidPayload }
                let next = AVPlayer(playerItem: AVPlayerItem(asset: asset))
                guard await next.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero) else {
                    throw BridgeError.invalidPayload
                }
                player = next
                next.play()
            } catch {
                message = "Could not verify or play this source. Refresh the library and search again."
            }
        }
    }

    private func choose(_ operation: BridgeOperation) {
        let panel = NSOpenPanel()
        if let fixture = ProcessInfo.processInfo.environment["VIP_CP05_FIXTURE"] {
            panel.directoryURL = URL(fileURLWithPath: fixture)
        }
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        panel.canCreateDirectories = false
        if panel.runModal() == .OK, let url = panel.url { request(operation, path: url.path) }
    }

    private func request(_ operation: BridgeOperation, path: String? = nil) {
        guard !busy else { return }
        busy = true
        message = ""
        var args: [String: Any] = [:]
        if operation == .library_search {
            args["query"] = query
            args["top_k"] = 10
        }
        if let path { args["path"] = path }
        if operation.allowedArguments.contains("library_id") { args["library_id"] = selection }
        if operation.allowedArguments.contains("job_id") { args["job_id"] = detail?.job_id }
        Task { @MainActor in
            defer { busy = false }
            do {
                let result = try await model.manageLibrary(operation, args)
                if operation == .library_search { hits = result.hits ?? []; generation = result.generation }
                let listing = operation == .library_list ? result : try await model.manageLibrary(.library_list, [:])
                libraries = listing.libraries ?? []
                let key = result.library_id ?? selection
                selection = libraries.contains { $0.id == key } ? key : libraries.first?.id ?? ""
                guard !selection.isEmpty else { detail = nil; return }
                let current = try await model.manageLibrary(.library_status, ["library_id": selection])
                try current.validateStatus(for: selection)
                detail = current
                if current.state == "PREPARING" || current.state == "RUNNING" || current.state == "QUEUED" || current.state == "CANCELLING" {
                    let observed = current.job_id
                    Task { @MainActor in
                        try? await Task.sleep(for: .milliseconds(650))
                        if !busy && detail?.job_id == observed { request(.library_status) }
                    }
                }
            } catch {
                detail = nil
                message = "Library unavailable. Check folder access and refresh before trying again."
            }
        }
    }
}
