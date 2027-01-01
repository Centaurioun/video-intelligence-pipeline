import Darwin
import Foundation
import SwiftUI

struct MCPAccess {
    private typealias Object = [String: Any]
    private let file: URL
    private let original: Data
    private let document: Object
    let folderCount: Int
    let hasSessionCapabilities: Bool
    var hasFolders: Bool { folderCount > 0 }
    var folders: Bool
    var read: Bool
    var write: Bool
    private let initialFolders: Bool
    private let initialRead: Bool
    private let initialWrite: Bool
    var hasChanges: Bool {
        folders != initialFolders || read != initialRead || write != initialWrite
    }

    enum Failure: Error { case unsafe, stale }

    private static func bytes(_ url: URL) throws -> Data {
        var info = stat()
        guard lstat(url.deletingLastPathComponent().path, &info) == 0,
              info.st_mode & S_IFMT == S_IFDIR, info.st_uid == getuid(),
              info.st_mode & 0o022 == 0 else { throw Failure.unsafe }
        let fd = open(url.path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK)
        guard fd >= 0 else { throw Failure.unsafe }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close() }
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_uid == getuid(), info.st_nlink == 1, info.st_mode & 0o077 == 0,
              let data = try handle.read(upToCount: 1_048_577), data.count <= 1_048_576
        else { throw Failure.unsafe }
        return data
    }

    private static func granted(_ value: Any?) -> Bool {
        guard let number = value as? NSNumber else { return false }
        return CFGetTypeID(number) == CFBooleanGetTypeID() && number.boolValue
    }

    private static func decode(_ bytes: Data) throws -> Object {
        guard let data = try JSONSerialization.jsonObject(with: bytes) as? Object,
              data["folders"] == nil || data["paused_folders"] == nil else { throw Failure.unsafe }
        for key in ["folders", "paused_folders"] where data[key] != nil {
            guard data[key] is [String: Object] else { throw Failure.unsafe }
        }
        return data
    }

    private static func enabled(_ data: Object, _ key: String) -> Bool {
        guard let raw = data["session_capabilities"] as? Object else { return false }
        return granted(raw[key])
    }

    init(file: URL) throws {
        self.file = file
        original = try Self.bytes(file)
        let data = try Self.decode(original)
        document = data
        hasSessionCapabilities = data["session_capabilities"] is Object
        let rules = (data["folders"] ?? data["paused_folders"]) as? Object
        folderCount = rules?.count ?? 0
        let loadedFolders = folderCount > 0 && data["folders"] != nil && Self.enabled(data, "allow_library_management")
        let loadedRead = Self.granted(data["collection_read"]) && Self.enabled(data, "allow_collection_read")
        let loadedWrite = Self.granted(data["collection_write"]) && Self.enabled(data, "allow_collection_write")
        folders = loadedFolders
        read = loadedRead
        write = loadedWrite
        initialFolders = loadedFolders
        initialRead = loadedRead
        initialWrite = loadedWrite
    }

    private func encoded() throws -> Data {
        var data = document
        var flags = data["session_capabilities"] as? Object ?? [:]
        flags["allow_library_management"] = folders && hasFolders
        flags["allow_collection_read"] = read
        flags["allow_collection_write"] = write
        data["session_capabilities"] = flags
        data["collection_read"] = read
        data["collection_write"] = write
        if hasFolders {
            let rules = data.removeValue(forKey: "folders") ?? data.removeValue(forKey: "paused_folders")
            data[folders ? "folders" : "paused_folders"] = rules
        }
        return try JSONSerialization.data(withJSONObject: data, options: [.prettyPrinted, .sortedKeys])
    }

    func save() throws {
        let temp = file.deletingLastPathComponent().appendingPathComponent(UUID().uuidString)
        let fd = open(temp.path, O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW, 0o600)
        guard fd >= 0 else { throw Failure.unsafe }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close(); unlink(temp.path) }
        try handle.write(contentsOf: encoded())
        try handle.synchronize()
        guard try Self.bytes(file) == original else { throw Failure.stale }
        guard rename(temp.path, file.path) == 0 else { throw Failure.unsafe }
    }
}

struct MCPAccessPanelState {
    private(set) var workspace: String = ""
    var access: MCPAccess?
    private(set) var message: String = ""
    var edited: Bool { access?.hasChanges ?? false }
    var unconfiguredNote: String? {
        guard let access, !access.hasSessionCapabilities else { return nil }
        return "Session capabilities are missing or invalid in management.json. All MCP access is off until explicitly enabled and applied."
    }

    mutating func syncWorkspace(_ nextWorkspace: String) {
        guard workspace != nextWorkspace || (access == nil && message.isEmpty) else { return }
        reload(for: nextWorkspace)
    }

    mutating func reload(for nextWorkspace: String? = nil) {
        if let nextWorkspace { workspace = nextWorkspace }
        access = nil
        let trimmed = workspace.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            message = "A private, valid management.json is required."
            return
        }
        let url = URL(fileURLWithPath: trimmed).appendingPathComponent("config/management.json")
        access = try? MCPAccess(file: url)
        message = access == nil ? "A private, valid management.json is required." : ""
    }

    mutating func update(_ key: WritableKeyPath<MCPAccess, Bool>, to value: Bool) {
        guard access != nil else { return }
        access?[keyPath: key] = value
        message = edited ? "Unsaved changes" : ""
    }

    mutating func apply() {
        guard let current = access else { return }
        do {
            try current.save()
            reload()
            if access != nil { message = "Saved." }
        } catch {
            message = "Could not save. Reload and check the private settings file."
        }
    }
}

struct MCPAccessPanel: View {
    let workspace: String
    @State private var state = MCPAccessPanelState()

    var body: some View {
        GroupBox("MCP access on this Mac") {
            VStack(alignment: .leading, spacing: 8) {
                if let current = state.access {
                    control("Manage folders and indexes", key: \.folders).disabled(!current.hasFolders)
                    Text(current.hasFolders ? "Approved folders: \(current.folderCount). Only approved locations can be managed." :
                         "No approved folders. Add a library and configure folder access first.")
                        .font(.caption).foregroundStyle(.secondary)
                    Divider()
                    control("Read collections", key: \.read)
                    control("Save to collections", key: \.write)
                    if let note = state.unconfiguredNote {
                        Text(note)
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
                HStack {
                    Button("Apply access") { state.apply() }.disabled(!state.edited)
                    Button(state.edited ? "Discard changes" : "Reload") { state.reload(for: workspace) }
                    Text(state.message).font(.caption).foregroundStyle(.secondary)
                }
                Text("Reconnect MCP after applying changes. Video and frame sharing are configured separately.")
                    .font(.caption).foregroundStyle(.secondary)
            }.frame(maxWidth: .infinity, alignment: .leading).padding(8)
        }
        .padding(.horizontal, 16)
        .onAppear { state.reload(for: workspace) }
        .onChange(of: workspace) { _, nextWorkspace in
            state.syncWorkspace(nextWorkspace)
        }
    }

    private func control(_ title: String, key: WritableKeyPath<MCPAccess, Bool>) -> some View {
        Toggle(title, isOn: Binding(
            get: { state.access?[keyPath: key] ?? false },
            set: { state.update(key, to: $0) }
        )).toggleStyle(.switch)
    }
}
