import Darwin
import Foundation
import SwiftUI

enum CapabilityConfigState: String, Equatable {
    case configured
    case missingSessionCapabilities
    case invalidSessionCapabilities
}

struct MCPAccess {
    private typealias Object = [String: Any]
    private static let capabilityKeys = [
        "allow_library_management",
        "allow_collection_read",
        "allow_collection_write",
    ]
    private let file: URL
    private let original: Data
    private let document: Object
    private let initialFolders: Bool
    private let initialRead: Bool
    private let initialWrite: Bool
    let folderCount: Int
    let capabilityState: CapabilityConfigState
    var hasFolders: Bool { folderCount > 0 }
    var folders: Bool
    var read: Bool
    var write: Bool

    var hasPendingChanges: Bool {
        folders != initialFolders || read != initialRead || write != initialWrite
    }

    var hasLegacyGrants: Bool {
        (hasFolders && document["folders"] != nil)
            || Self.granted(document["collection_read"])
            || Self.granted(document["collection_write"])
    }

    var capabilityNotice: String? {
        switch capabilityState {
        case .configured:
            return nil
        case .missingSessionCapabilities:
            if hasLegacyGrants {
                return "Legacy grants exist, but session_capabilities is unconfigured. MCP access is blocked until you save explicit settings."
            }
            return "session_capabilities is unconfigured. MCP access is blocked until you save explicit settings."
        case .invalidSessionCapabilities:
            return "session_capabilities is invalid. Invalid flags fail closed until you save explicit settings."
        }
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

    private static func isBoolean(_ value: Any) -> Bool {
        guard let number = value as? NSNumber else { return false }
        return CFGetTypeID(number) == CFBooleanGetTypeID()
    }

    private static func granted(_ value: Any?) -> Bool {
        guard let value, isBoolean(value), let number = value as? NSNumber else { return false }
        return number.boolValue
    }

    private static func isValidFolderAlias(_ alias: String) -> Bool {
        let scalars = alias.unicodeScalars
        guard !scalars.isEmpty, scalars.count <= 64 else { return false }
        return scalars.allSatisfy { scalar in
            (scalar.value >= 0x41 && scalar.value <= 0x5A)
                || (scalar.value >= 0x61 && scalar.value <= 0x7A)
                || (scalar.value >= 0x30 && scalar.value <= 0x39)
                || scalar.value == 0x5F
                || scalar.value == 0x2D
        }
    }

    private static func validFolderCount(_ raw: Any?) -> Int {
        guard let rules = raw as? [String: Object], !rules.isEmpty else { return 0 }
        guard rules.keys.allSatisfy(isValidFolderAlias) else { return 0 }
        return rules.count
    }

    private static func decode(_ bytes: Data) throws -> Object {
        guard let data = try JSONSerialization.jsonObject(with: bytes) as? Object,
              data["folders"] == nil || data["paused_folders"] == nil else { throw Failure.unsafe }
        for key in ["folders", "paused_folders"] where data[key] != nil {
            guard data[key] is [String: Object] else { throw Failure.unsafe }
        }
        return data
    }

    private static func capabilityConfigState(_ data: Object) -> CapabilityConfigState {
        guard let raw = data["session_capabilities"] else { return .missingSessionCapabilities }
        guard let flags = raw as? Object else { return .invalidSessionCapabilities }
        for key in capabilityKeys {
            if let value = flags[key], !isBoolean(value) {
                return .invalidSessionCapabilities
            }
        }
        return .configured
    }

    private static func enabled(_ data: Object, _ key: String) -> Bool {
        guard let flags = data["session_capabilities"] as? Object else { return false }
        return granted(flags[key])
    }

    init(file: URL) throws {
        self.file = file
        original = try Self.bytes(file)
        let data = try Self.decode(original)
        document = data
        folderCount = Self.validFolderCount(data["folders"] ?? data["paused_folders"])
        capabilityState = Self.capabilityConfigState(data)
        let resolvedFolders = folderCount > 0 && data["folders"] != nil && Self.enabled(data, "allow_library_management")
        let resolvedRead = Self.granted(data["collection_read"]) && Self.enabled(data, "allow_collection_read")
        let resolvedWrite = Self.granted(data["collection_write"]) && Self.enabled(data, "allow_collection_write")
        initialFolders = resolvedFolders
        initialRead = resolvedRead
        initialWrite = resolvedWrite
        folders = resolvedFolders
        read = resolvedRead
        write = resolvedWrite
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
    var edited: Bool { access?.hasPendingChanges ?? false }
    var needsExplicitDefaultsSave: Bool {
        guard let access else { return false }
        return access.capabilityState != .configured && !edited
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
        guard var current = access, current[keyPath: key] != value else { return }
        current[keyPath: key] = value
        access = current
        message = edited ? "Unsaved changes" : ""
    }

    mutating func apply() {
        guard let current = access, edited else { return }
        do {
            try current.save()
            reload()
            if access != nil { message = "Saved." }
        } catch {
            message = "Could not save. Reload and check the private settings file."
        }
    }

    mutating func saveExplicitDefaults() {
        guard let current = access, current.capabilityState != .configured, !edited else { return }
        do {
            try current.save()
            reload()
            if access != nil { message = "Saved explicit defaults." }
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
                    if let notice = current.capabilityNotice {
                        Text(notice)
                            .font(.caption)
                            .foregroundStyle(.orange)
                    }
                    control("Manage folders and indexes", key: \.folders).disabled(!current.hasFolders)
                    Text(current.hasFolders ? "Approved folders: \(current.folderCount). Only approved locations can be managed." :
                         "No approved folders. Add a library and configure folder access first.")
                        .font(.caption).foregroundStyle(.secondary)
                    Divider()
                    control("Read collections", key: \.read)
                    control("Save to collections", key: \.write)
                }
                HStack {
                    if state.needsExplicitDefaultsSave {
                        Button("Save explicit defaults") { state.saveExplicitDefaults() }
                    }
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
