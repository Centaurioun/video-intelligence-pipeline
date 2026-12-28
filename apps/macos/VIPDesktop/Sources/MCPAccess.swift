import Darwin
import Foundation
import SwiftUI

struct MCPAccess {
    private typealias Object = [String: Any]
    private let file: URL
    private let original: Data
    private let document: Object
    let folderCount: Int
    var hasFolders: Bool { folderCount > 0 }
    var folders: Bool
    var read: Bool
    var write: Bool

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
        guard let raw = data["session_capabilities"] else { return true }
        return granted((raw as? Object)?[key])
    }

    init(file: URL) throws {
        self.file = file
        original = try Self.bytes(file)
        let data = try Self.decode(original)
        document = data
        let rules = (data["folders"] ?? data["paused_folders"]) as? Object
        folderCount = rules?.count ?? 0
        folders = folderCount > 0 && data["folders"] != nil && Self.enabled(data, "allow_library_management")
        read = Self.granted(data["collection_read"]) && Self.enabled(data, "allow_collection_read")
        write = Self.granted(data["collection_write"]) && Self.enabled(data, "allow_collection_write")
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

struct MCPAccessPanel: View {
    let workspace: String
    @State private var access: MCPAccess?
    @State private var message = ""
    @State private var edited = false

    var body: some View {
        GroupBox("MCP access on this Mac") {
            VStack(alignment: .leading, spacing: 8) {
                if let current = access {
                    control("Manage folders and indexes", key: \.folders).disabled(!current.hasFolders)
                    Text(current.hasFolders ? "Approved folders: \(current.folderCount). Only approved locations can be managed." :
                         "No approved folders. Add a library and configure folder access first.")
                        .font(.caption).foregroundStyle(.secondary)
                    Divider()
                    control("Read collections", key: \.read)
                    control("Save to collections", key: \.write)
                }
                HStack {
                    Button("Apply access", action: apply).disabled(!edited)
                    Button(edited ? "Discard changes" : "Reload", action: reload)
                    Text(message).font(.caption).foregroundStyle(.secondary)
                }
                Text("Reconnect MCP after applying changes. Video and frame sharing are configured separately.")
                    .font(.caption).foregroundStyle(.secondary)
            }.frame(maxWidth: .infinity, alignment: .leading).padding(8)
        }.padding(.horizontal, 16).onAppear(perform: reload)
    }

    private func control(_ title: String, key: WritableKeyPath<MCPAccess, Bool>) -> some View {
        Toggle(title, isOn: Binding(get: { access?[keyPath: key] ?? false }, set: {
            access?[keyPath: key] = $0
            edited = true
            message = "Unsaved changes"
        })).toggleStyle(.switch)
    }

    private func reload() {
        edited = false
        let url = URL(fileURLWithPath: workspace).appendingPathComponent("config/management.json")
        access = try? MCPAccess(file: url)
        message = access == nil ? "A private, valid management.json is required." : ""
    }

    private func apply() {
        do {
            try access?.save()
            reload()
            if access != nil { message = "Saved." }
        } catch {
            message = "Could not save. Reload and check the private settings file."
        }
    }
}
