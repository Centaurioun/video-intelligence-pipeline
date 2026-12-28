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

    func summary(for libraryID: String) -> String {
        let listed = libraries.contains(libraryID) ? "Listed" : "Not explicitly listed"
        let playback = playback_library_ids.contains(libraryID) ? "Playback configured" : "Playback off"
        return "\(listed) · \(playback)"
    }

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
    let libraries: [ManagedLibraryReply.Item]
    let refreshLibraries: () -> Void
    @State private var copied = false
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
            if let profile { libraryAccess(profile) }
            connectionActions
            DisclosureGroup("How to verify a live connection") {
                Text("In Codex, ask VIP to list libraries. Confirm the expected library appears, then search for a scene. If the launcher or profile is unavailable, check the workspace installation and restart the client.")
                    .frame(maxWidth: .infinity, alignment: .leading).padding(10)
            }
        }
        .padding(20)
        .frame(maxWidth: 820)
        .task(id: revision) { await refresh() }
    }

    private func permissionRow(_ title: String, value: String) -> some View {
        HStack {
            Text(title)
            Spacer()
            Text(value).foregroundStyle(.secondary)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text(title))
        .accessibilityValue(Text(value))
    }

    @ViewBuilder private var profileDetails: some View {
        permissionRow("Local launcher", value: launcherFound ? "Executable found" : "Unavailable")
        if let profile {
            GroupBox {
                VStack(spacing: 12) {
                    permissionRow("Listed libraries", value: String(Set(profile.libraries).count))
                    permissionRow("Frame previews", value: profile.frames ? "Allowed" : "Off")
                    permissionRow("Relative paths", value: profile.paths ? "Allowed" : "Off")
                    permissionRow("Playback authorizations", value: String(Set(profile.playback_library_ids).count))
                }.padding(12)
                .accessibilityElement(children: .contain)
            } label: {
                Text("Configured permissions").accessibilityAddTraits(.isHeader)
            }
        } else {
            Label("No readable profile. Permissions could not be verified.", systemImage: "exclamationmark.triangle")
        }
    }

    private func libraryAccess(_ profile: LocalMCPProfile) -> some View {
        GroupBox {
            VStack(alignment: .leading, spacing: 10) {
                ForEach(libraries) { library in
                    permissionRow(library.name, value: profile.summary(for: library.id))
                }
                Text("Managed folders may also be available. A live client request confirms access.")
                    .font(.caption).foregroundStyle(.secondary)
                Button("Refresh library list", action: refreshLibraries)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(12)
            .accessibilityElement(children: .contain)
        } label: {
            Text("Desktop libraries").accessibilityAddTraits(.isHeader)
        }
    }

    private var connectionActions: some View {
        HStack {
            Button(copied ? "Test prompt copied" : "Copy connection test", systemImage: "doc.on.doc") {
                let board = NSPasteboard.general
                board.clearContents()
                copied = board.setString(
                    "Use vip_discovery to list libraries and check their indexing status. Report availability and coverage only. Do not modify anything or open a player.",
                    forType: .string
                )
            }
            if let workspace, profile != nil {
                Button("Show profile in Finder", systemImage: "folder") {
                    let file = URL(fileURLWithPath: workspace).appendingPathComponent("codex-mcp/settings.json")
                    NSWorkspace.shared.activateFileViewerSelecting([file])
                }
            }
        }
    }

    private func refresh() async {
        copied = false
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
