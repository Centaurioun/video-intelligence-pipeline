import AppKit
import SwiftUI

struct StorageBackupStatus: Decodable {
    struct Backup: Decodable {
        let library_id: String
        let versions: [Int]
        let payload_bytes: Int
        let automatic: Bool
        let saved: Int?
        let retry: String?
    }
    struct Reader: Decodable {
        let library_id: String
        let name: String
        let visual: Bool
        let search: Bool
    }
    let backups: [Backup]
    let readers: [Reader]
    let publisher_public: String?
    let free_bytes: Int
}

struct BackupActivity {
    private(set) var busy = false
    private(set) var message: String?

    mutating func begin(_ progress: String) -> Bool {
        guard !busy else { return false }
        busy = true
        message = progress
        return true
    }

    mutating func finish(_ result: String?) {
        message = result
        busy = false
    }

    mutating func finish(error: Error) {
        if error is CancellationError {
            finish(nil)
            return
        }
        finish(error.localizedDescription)
    }
}

struct StorageBackupView: View {
    let workspace: URL
    let libraries: [ManagedLibraryReply.Item]
    let onChange: () -> Void

    @State private var status: StorageBackupStatus?
    @State private var activity = BackupActivity()
    @State private var importing = false
    @State private var source: URL?
    @State private var publicKey = ""
    @State private var importName = ""
    @State private var importSearch = false
    @State private var importVisual = false
    @State private var pendingRestore: Restore?
    @State private var pendingRemoval: StorageBackupStatus.Reader?

    struct Restore: Identifiable {
        let library: String
        let sequence: Int
        var id: String { library + ":" + String(sequence) }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                Label("Storage & Backup", systemImage: "externaldrive")
                    .font(.title2.bold())
                if activity.busy { ProgressView().controlSize(.small) }
                Spacer()
                Button("Refresh", systemImage: "arrow.clockwise") { Task { await refresh() } }
            }
            Text("Manage local backups and read-only imports. Reader permissions apply to MCP; the desktop retains local access.")
                .foregroundStyle(.secondary)
            if let status {
                Text("\(Self.size(status.free_bytes)) available")
                    .font(.callout).foregroundStyle(.secondary)
                if let key = status.publisher_public {
                    DisclosureGroup("Publisher public key") {
                        Text(key).font(.caption.monospaced()).textSelection(.enabled)
                        Text("Confirm this key separately on the receiving Mac. Never send publisher.key.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
                ForEach(status.backups, id: \.library_id) { backup in
                    backupCard(backup)
                }
                ForEach(status.readers, id: \.library_id) { reader in
                    readerCard(reader)
                }
            }
            Button("Import library", systemImage: "folder.badge.plus") { importing = true }
            if let message = activity.message {
                Text(message).font(.callout).textSelection(.enabled)
                    .foregroundStyle(.secondary)
            }
        }
        .disabled(activity.busy)
        .task { await refresh() }
        .sheet(isPresented: $importing) { importSheet }
        .alert("Unregister reader?", isPresented: Binding(
            get: { pendingRemoval != nil },
            set: { if !$0 { pendingRemoval = nil } }
        ), presenting: pendingRemoval) { reader in
            Button("Unregister", role: .destructive) {
                mutate(["action": "remove", "library_id": reader.library_id])
                pendingRemoval = nil
            }
            Button("Cancel", role: .cancel) { pendingRemoval = nil }
        } message: { _ in
            Text("This removes the reader registration only. Its files remain in place.")
        }
        .alert("Restore backup?", isPresented: Binding(
            get: { pendingRestore != nil },
            set: { if !$0 { pendingRestore = nil } }
        ), presenting: pendingRestore) { item in
            Button("Restore as managed reader") {
                mutate(["action": "restore", "library_id": item.library, "sequence": String(item.sequence)])
                pendingRestore = nil
            }
            Button("Cancel", role: .cancel) { pendingRestore = nil }
        } message: { _ in
            Text("The backup will be restored as a managed reader. The live library remains unchanged.")
        }
    }

    private func backupCard(_ backup: StorageBackupStatus.Backup) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(libraries.first { $0.library_id == backup.library_id }?.name ?? backup.library_id)
                .font(.headline)
            Text("\(Self.size(backup.payload_bytes)) · \(backup.versions.count) \(backup.versions.count == 1 ? "backup" : "backups")")
                .font(.callout).foregroundStyle(.secondary)
            Toggle("Automatic backups", isOn: Binding(
                get: { backup.automatic },
                set: { mutate(["action": "automatic", "library_id": backup.library_id, "enabled": String($0)]) }
            ))
            if let retry = backup.retry {
                Text(retry).font(.caption).foregroundStyle(.orange)
            }
            HStack {
                Button("Back up now") { mutate(["action": "save", "library_id": backup.library_id]) }
                Button("Verify latest") { mutate(["action": "verify", "library_id": backup.library_id]) }
                    .disabled(backup.versions.isEmpty)
            }
            ForEach(backup.versions, id: \.self) { version in
                HStack {
                    Text("Version \(version)").font(.callout)
                    Spacer()
                    Button("Export…") { export(backup.library_id, version: version) }
                    Button("Restore…") { pendingRestore = Restore(library: backup.library_id, sequence: version) }
                }
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12))
    }

    private func readerCard(_ reader: StorageBackupStatus.Reader) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Label(reader.name, systemImage: "books.vertical").font(.headline)
            Text("Managed reader · Restart the MCP connection after granting access.").font(.caption).foregroundStyle(.secondary)
            Toggle("Allow search", isOn: Binding(get: { reader.search }, set: {
                permissions(reader, search: $0, visual: reader.visual)
            }))
            Toggle("Allow visual previews", isOn: Binding(get: { reader.visual }, set: {
                permissions(reader, search: reader.search, visual: $0)
            })).disabled(!reader.search)
            Button("Unregister", role: .destructive) {
                pendingRemoval = reader
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12))
    }

    private var importSheet: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Import library").font(.title2.bold())
            Text(source?.path ?? "Choose a library folder").foregroundStyle(.secondary)
                .lineLimit(2).truncationMode(.middle)
            Button("Choose folder…") {
                let panel = NSOpenPanel()
                panel.canChooseDirectories = true
                panel.canChooseFiles = false
                if panel.runModal() == .OK { source = panel.url }
            }
            TextField("Library name", text: $importName)
            TextField("Public key (hex)", text: $publicKey)
            Toggle("Allow search", isOn: $importSearch)
            Toggle("Allow visual previews", isOn: $importVisual).disabled(!importSearch)
            HStack {
                Button("Cancel") { importing = false }
                Spacer()
                Button("Import") {
                    guard let source else { return }
                    let args = ["action": "import", "source": source.path, "public": publicKey.trimmingCharacters(in: .whitespacesAndNewlines),
                                "name": importName, "search": String(importSearch), "visual": String(importVisual)]
                    importing = false
                    mutate(args)
                }
                .disabled(source == nil || importName.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty ||
                          publicKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
        }
        .padding(24).frame(width: 440)
        .onDisappear {
            source = nil
            publicKey = ""
            importName = ""
            importSearch = false
            importVisual = false
        }
    }

    private func permissions(_ reader: StorageBackupStatus.Reader, search: Bool, visual: Bool) {
        mutate(["action": "permissions", "library_id": reader.library_id,
                "search": String(search), "visual": String(visual)])
    }

    private func export(_ library: String, version: Int) {
        let panel = NSSavePanel()
        panel.title = "Export backup to a new folder"
        panel.nameFieldStringValue = "Library-backup-\(version)"
        panel.canCreateDirectories = true
        if panel.runModal() == .OK, let destination = panel.url {
            mutate(["action": "export", "library_id": library, "sequence": String(version),
                    "destination": destination.path])
        }
    }

    private func refresh() async {
        guard activity.begin("Refreshing storage…") else { return }
        do {
            try await loadStatus()
            activity.finish(nil)
        } catch {
            activity.finish(error: error)
        }
    }

    private func loadStatus() async throws {
        let data = try await VIPStorage.request(workspace, ["action": "status"])
        status = try JSONDecoder().decode(StorageBackupStatus.self, from: data)
    }

    private func mutate(_ args: [String: String]) {
        let action = args["action"]
        let name = libraries.first { $0.library_id == args["library_id"] }?.name ?? "library"
        let verifying = action == "verify"
        guard activity.begin(verifying ? "Verifying latest backup for \(name)…" : "Updating storage…") else { return }
        Task {
            do {
                _ = try await VIPStorage.request(workspace, args)
                if ["import", "restore", "remove", "permissions"].contains(action ?? "") { onChange() }
                try await loadStatus()
                activity.finish(verifying
                    ? "\(name) · Latest backup restored and verified in temporary storage."
                    : "Storage updated.")
            } catch {
                activity.finish(error: error)
            }
        }
    }

    static func size(_ bytes: Int) -> String {
        ByteCountFormatter.string(fromByteCount: Int64(bytes), countStyle: .file)
    }
}
