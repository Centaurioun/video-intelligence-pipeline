import SwiftUI

enum LoadedWindow {
    static func index(x: CGFloat, width: CGFloat, count: Int) -> Int? {
        guard x.isFinite, width.isFinite, width > 0, count > 0 else { return nil }
        let fraction = min(max(x / width, 0), 1)
        return min(Int(fraction * CGFloat(count)), count - 1)
    }
}

struct LocalMCPProfile: Decodable, Sendable {
    let libraries: [String]
    let frames: Bool
    let paths: Bool
    let playback_library_ids: [String]

    static func read(in directory: URL) throws -> Self {
        let url = directory.appendingPathComponent("settings.json")
        let info = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true else { throw CocoaError(.fileReadUnknown) }
        let file = try FileHandle(forReadingFrom: url)
        defer { try? file.close() }
        let data = try file.read(upToCount: 65537) ?? Data()
        guard data.count <= 65536 else { throw CocoaError(.fileReadTooLarge) }
        return try JSONDecoder().decode(Self.self, from: data)
    }
}

struct MCPWorkspacePanel: View {
    let workspace: String?
    @State private var profile: LocalMCPProfile?
    @State private var launcherFound = false
    @State private var revision = 0
    @State private var checking = true

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                Label("MCP connections", systemImage: "point.3.connected.trianglepath.dotted")
                    .font(.title2.bold())
                Spacer()
                Button("Check again") { revision += 1 }.disabled(checking)
            }
            Text("Local Codex profile · These settings describe configured access. Each client starts its own session.")
                .foregroundStyle(.secondary)
            if checking {
                ProgressView("Checking local setup")
            } else {
                profileDetails
            }
            DisclosureGroup("How to verify a live connection") {
                Text("In Codex, ask VIP to list libraries. Confirm the expected library appears, then search for a scene. If the launcher or profile is unavailable, check the workspace installation and restart the client.")
                    .frame(maxWidth: .infinity, alignment: .leading).padding(10)
            }
        }
        .padding(20)
        .frame(maxWidth: 820)
        .task(id: revision) { await refresh() }
    }

    @ViewBuilder private var profileDetails: some View {
        LabeledContent("Local launcher", value: launcherFound ? "Executable found" : "Unavailable")
        if let profile {
            GroupBox("Configured permissions") {
                VStack(spacing: 12) {
                    LabeledContent("Listed libraries", value: String(Set(profile.libraries).count))
                    LabeledContent("Frame previews", value: profile.frames ? "Allowed" : "Off")
                    LabeledContent("Relative paths", value: profile.paths ? "Allowed" : "Off")
                    LabeledContent("Playback authorizations", value: String(Set(profile.playback_library_ids).count))
                }.padding(12)
            }
        } else {
            Label("No readable profile. Permissions could not be verified.", systemImage: "exclamationmark.triangle")
        }
    }

    private func refresh() async {
        checking = true
        defer { checking = false }
        guard let workspace, workspace.hasPrefix("/") else { return }
        let directory = URL(fileURLWithPath: workspace).appendingPathComponent("codex-mcp")
        let result = await Task.detached {
            let launcher = directory.appendingPathComponent("vip.sh")
            return (FileManager.default.isExecutableFile(atPath: launcher.path), try? LocalMCPProfile.read(in: directory))
        }.value
        guard !Task.isCancelled else { return }
        (launcherFound, profile) = result
    }
}
