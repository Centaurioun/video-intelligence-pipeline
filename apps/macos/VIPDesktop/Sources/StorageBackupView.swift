import AppKit
import SwiftUI

struct StorageBackupStatus: Decodable, Equatable, Sendable {
    struct Backup: Decodable, Equatable, Sendable {
        let library_id: String
        let versions: [Int]
        let payload_bytes: Int
        let automatic: Bool
        let saved: Int?
        let retry: String?
    }
    struct Reader: Decodable, Equatable, Sendable {
        let library_id: String
        let name: String
        let visual: Bool
        let search: Bool
        let revision: String?
    }
    let backups: [Backup]
    let readers: [Reader]
    let publisher_public: String?
    let free_bytes: Int
}

struct BackupActivity: Equatable, Sendable {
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
}

enum StorageBackupError: LocalizedError, Equatable, Sendable {
    case accessDenied(URL)

    var errorDescription: String? {
        switch self {
        case .accessDenied(let url):
            return "Could not access \"\(url.lastPathComponent)\". Choose the folder again to grant permission."
        }
    }
}

struct StorageBackupImportRequest: Sendable {
    let source: URL
    let publicKey: String
    let name: String
    let search: Bool
    let visual: Bool

    var requestArguments: [String: String] {
        [
            "action": "import",
            "source": source.path,
            "public": publicKey.trimmingCharacters(in: .whitespacesAndNewlines),
            "name": name,
            "search": String(search),
            "visual": String(visual),
        ]
    }
}

struct StorageBackupMutation: Sendable {
    let args: [String: String]
    let libraryName: String
    let scopedURL: URL?
    let expectedReader: StorageBackupStatus.Reader?

    init(
        args: [String: String], libraryName: String = "library", scopedURL: URL? = nil,
        expectedReader: StorageBackupStatus.Reader? = nil
    ) {
        self.args = args
        self.libraryName = libraryName
        self.scopedURL = scopedURL
        self.expectedReader = expectedReader
    }
}

@MainActor
final class StorageBackupModel: ObservableObject {
    typealias RequestHandler = @Sendable (URL, [String: String]) async throws -> Data
    typealias SecurityScopeAcquirer = @Sendable (URL, Bool) -> SecurityScopedAccessLease?
    typealias SandboxChecker = @Sendable () -> Bool

    private static let readerChangeActions: Set<String> = [
        "import", "restore", "remove", "permissions",
    ]
    nonisolated private static let defaultAccessManager = SecurityScopedAccessManager()

    private struct OperationToken {
        let id: UUID
        let workspace: URL
        let generation: Int
    }

    @Published private(set) var status: StorageBackupStatus?
    @Published private(set) var activity = BackupActivity()
    private(set) var activeWorkspace: URL?

    private var workspaceGeneration = 0
    private var activeOperationID: UUID?
    private let requestHandler: RequestHandler
    private let acquireSecurityScope: SecurityScopeAcquirer
    private let isSandboxed: SandboxChecker

    init(
        requestHandler: @escaping RequestHandler = VIPStorage.request,
        acquireSecurityScope: @escaping SecurityScopeAcquirer = StorageBackupModel.defaultAcquireSecurityScope,
        isSandboxed: @escaping SandboxChecker = isCurrentProcessKernelSandboxed
    ) {
        self.requestHandler = requestHandler
        self.acquireSecurityScope = acquireSecurityScope
        self.isSandboxed = isSandboxed
    }

    nonisolated static func defaultAcquireSecurityScope(
        url: URL,
        requireAccess: Bool
    ) -> SecurityScopedAccessLease? {
        defaultAccessManager.acquire(url: url, requireAccess: requireAccess)
    }

    func syncWorkspace(_ workspace: URL) async {
        guard !Task.isCancelled else { return }
        let normalized = workspace.standardizedFileURL
        if activeWorkspace == normalized {
            guard !activity.busy else { return }
            await refresh(for: workspace, keeping: activity.message)
            return
        }
        activeWorkspace = normalized
        workspaceGeneration += 1
        status = nil
        if !activity.busy {
            activity.finish(nil)
            await refresh(for: workspace)
        }
    }

    @discardableResult
    func refresh(for workspace: URL, keeping feedback: String? = nil) async -> Bool {
        guard let token = beginOperation(for: workspace, progress: "Refreshing storage…") else {
            return false
        }
        do {
            try await loadStatus(for: token)
            await finishOperation(token, message: feedback)
            return isCurrent(token)
        } catch {
            await finishOperation(token, message: Self.feedback(for: error))
            return false
        }
    }

    @discardableResult
    func performMutation(
        _ mutation: StorageBackupMutation,
        workspace: URL,
        onChange: @escaping @MainActor () -> Void = {}
    ) async -> Bool {
        let action = mutation.args["action"]
        var args = mutation.args
        // A queued toggle writes both grants. Reject a card captured before a
        // refresh changed or removed the reader, even after the view remounts.
        if action == "permissions" || action == "remove" {
            guard let reader = mutation.expectedReader,
                  let revision = reader.revision, !revision.isEmpty,
                  reader.library_id == mutation.args["library_id"],
                  status?.readers.contains(reader) == true else { return false }
            args["expected_revision"] = revision
        }
        let verifying = action == "verify"
        let progress = verifying
            ? "Verifying latest backup for \(mutation.libraryName)…"
            : "Updating storage…"
        guard let token = beginOperation(for: workspace, progress: progress) else {
            return false
        }
        // A helper may commit a grant change before its response is lost.
        // Only a fresh status read can make these reader controls actionable.
        if action == "permissions" || action == "remove" { status = nil }
        do {
            _ = try await executeRequest(
                workspace: workspace,
                args: args,
                scopedURL: mutation.scopedURL
            )
            try Task.checkCancellation()
            guard isCurrent(token) else {
                await finishOperation(token, message: nil)
                return false
            }
            if let action, Self.readerChangeActions.contains(action) {
                onChange()
            }
            try await loadStatus(for: token)
            let completion = verifying
                ? "\(mutation.libraryName) · Latest backup restored and verified in temporary storage."
                : "Storage updated."
            await finishOperation(token, message: completion)
            return isCurrent(token)
        } catch {
            await finishOperation(token, message: Self.feedback(for: error))
            return false
        }
    }

    @discardableResult
    func startMutation(
        _ mutation: StorageBackupMutation,
        workspace: URL,
        onChange: @escaping @MainActor () -> Void = {}
    ) -> Task<Void, Never> {
        Task { @MainActor in
            _ = await performMutation(mutation, workspace: workspace, onChange: onChange)
        }
    }

    @discardableResult
    func importLibrary(
        _ request: StorageBackupImportRequest,
        workspace: URL,
        onChange: @escaping @MainActor () -> Void = {}
    ) async -> Bool {
        let mutation = StorageBackupMutation(
            args: request.requestArguments,
            scopedURL: request.source
        )
        return await performMutation(mutation, workspace: workspace, onChange: onChange)
    }

    @discardableResult
    func exportBackup(
        libraryID: String,
        version: Int,
        destination: URL,
        workspace: URL
    ) async -> Bool {
        let mutation = StorageBackupMutation(
            args: [
                "action": "export",
                "library_id": libraryID,
                "sequence": String(version),
                "destination": destination.path,
            ],
            scopedURL: destination
        )
        return await performMutation(mutation, workspace: workspace)
    }

    private func beginOperation(for workspace: URL, progress: String) -> OperationToken? {
        let normalized = workspace.standardizedFileURL
        guard !Task.isCancelled, activeWorkspace == nil || activeWorkspace == normalized,
              activity.begin(progress) else { return nil }
        if activeWorkspace == nil {
            activeWorkspace = normalized
            workspaceGeneration += 1
            status = nil
        }
        let id = UUID()
        activeOperationID = id
        return OperationToken(id: id, workspace: normalized, generation: workspaceGeneration)
    }

    private static func feedback(for error: Error) -> String? {
        if Task.isCancelled || error is CancellationError { return nil }
        if let local = error as? StorageBackupError { return local.errorDescription }
        return ((error as? VIPStorage.Failure) ?? .unavailable).errorDescription
    }

    private func finishOperation(_ token: OperationToken, message: String?) async {
        guard activeOperationID == token.id else { return }
        activeOperationID = nil
        activity.finish(isCurrent(token) ? message : nil)
        // A workspace switch during the request deferred its first status load.
        if !isCurrent(token), let activeWorkspace {
            // The outgoing view may have cancelled its own task. A replacement
            // workspace must be able to refresh independently of that task.
            _ = await Task { await refresh(for: activeWorkspace) }.value
        }
    }

    private func isCurrent(_ token: OperationToken) -> Bool {
        activeWorkspace == token.workspace && workspaceGeneration == token.generation
    }

    private func loadStatus(for token: OperationToken) async throws {
        status = nil
        let data = try await requestHandler(token.workspace, ["action": "status"])
        try Task.checkCancellation()
        let decoded = try JSONDecoder().decode(StorageBackupStatus.self, from: data)
        guard isCurrent(token) else { return }
        status = decoded
    }

    private func executeRequest(
        workspace: URL,
        args: [String: String],
        scopedURL: URL?
    ) async throws -> Data {
        var lease: SecurityScopedAccessLease?
        if let scopedURL {
            guard let acquired = acquireSecurityScope(scopedURL, isSandboxed()) else {
                throw StorageBackupError.accessDenied(scopedURL)
            }
            lease = acquired
        }
        defer { lease?.release() }
        return try await requestHandler(workspace, args)
    }
}

struct StorageBackupView: View {
    let workspace: URL
    let libraries: [ManagedLibraryReply.Item]
    @ObservedObject var backupModel: StorageBackupModel
    let onChange: @MainActor () -> Void

    @State private var importing = false
    @State private var source: URL?
    @State private var publicKey = ""
    @State private var importName = ""
    @State private var importSearch = false
    @State private var importVisual = false
    @State private var pendingRestore: Restore?
    @State private var pendingRemoval: StorageBackupStatus.Reader?
    @State private var mountedWorkspace: URL?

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
                if backupModel.activity.busy { ProgressView().controlSize(.small) }
                Spacer()
                Button("Refresh", systemImage: "arrow.clockwise") {
                    Task { await backupModel.refresh(for: workspace) }
                }
            }
            Text("Manage local backups and read-only imports. Reader permissions apply to MCP; the desktop retains local access.")
                .foregroundStyle(.secondary)
            if mountedWorkspace == workspace, let status = backupModel.status {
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
                        .disabled(reader.revision?.isEmpty != false)
                }
            }
            Button("Import library", systemImage: "folder.badge.plus") { importing = true }
            if let message = backupModel.activity.message {
                Text(message).font(.callout).textSelection(.enabled)
                    .foregroundStyle(.secondary)
            }
        }
        .disabled(backupModel.activity.busy || mountedWorkspace != workspace)
        .task(id: workspace) {
            await backupModel.syncWorkspace(workspace)
            if !Task.isCancelled { mountedWorkspace = workspace }
        }
        .onDisappear { mountedWorkspace = nil }
        .sheet(isPresented: $importing) { importSheet }
        .alert("Unregister reader?", isPresented: Binding(
            get: { pendingRemoval != nil },
            set: { if !$0 { pendingRemoval = nil } }
        ), presenting: pendingRemoval) { reader in
            Button("Unregister", role: .destructive) {
                mutate(["action": "remove", "library_id": reader.library_id], expectedReader: reader)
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
            if reader.revision?.isEmpty != false {
                Text("Update the storage helper and refresh to change permissions.").font(.caption)
            }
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
                panel.allowsMultipleSelection = false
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
                    let request = StorageBackupImportRequest(
                        source: source,
                        publicKey: publicKey,
                        name: importName,
                        search: importSearch,
                        visual: importVisual
                    )
                    importing = false
                    Task {
                        await backupModel.importLibrary(
                            request,
                            workspace: workspace,
                            onChange: onChange
                        )
                    }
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
                "search": String(search), "visual": String(search && visual)], expectedReader: reader)
    }

    private func export(_ library: String, version: Int) {
        let panel = NSSavePanel()
        panel.title = "Export backup to a new folder"
        panel.nameFieldStringValue = "Library-backup-\(version)"
        panel.canCreateDirectories = true
        if panel.runModal() == .OK, let destination = panel.url {
            Task {
                await backupModel.exportBackup(
                    libraryID: library,
                    version: version,
                    destination: destination,
                    workspace: workspace
                )
            }
        }
    }

    private func mutate(_ args: [String: String], expectedReader: StorageBackupStatus.Reader? = nil) {
        let name = libraries.first { $0.library_id == args["library_id"] }?.name ?? "library"
        backupModel.startMutation(
            StorageBackupMutation(args: args, libraryName: name, expectedReader: expectedReader),
            workspace: workspace,
            onChange: onChange
        )
    }

    static func size(_ bytes: Int) -> String {
        ByteCountFormatter.string(fromByteCount: Int64(bytes), countStyle: .file)
    }
}
