import Foundation

struct StorageProcessLaunch: Sendable {
    let executableURL: URL
    let arguments: [String]
    let inputData: Data
}

private final class StorageProcessLifecycle: @unchecked Sendable {
    private let lock = NSLock()
    private var process: Process?
    private var cancelled = false
    private var finished = false

    func attachAndStart(_ process: Process) throws -> Bool {
        lock.lock()
        defer { lock.unlock() }
        guard !cancelled else { return false }
        try process.run()
        self.process = process
        return true
    }

    func cancel() {
        lock.lock()
        cancelled = true
        let running = finished ? nil : process
        lock.unlock()
        running?.terminate()
    }

    func markFinished() -> Bool {
        lock.lock()
        defer { lock.unlock() }
        finished = true
        process = nil
        return cancelled
    }
}

private final class LockedDataBox: @unchecked Sendable {
    private let lock = NSLock()
    private var value = Data()

    func store(_ data: Data) {
        lock.lock()
        value = data
        lock.unlock()
    }

    func load() -> Data {
        lock.lock()
        defer { lock.unlock() }
        return value
    }
}

private final class UncheckedHandleBox: @unchecked Sendable {
    let handle: FileHandle
    init(_ handle: FileHandle) { self.handle = handle }
}

enum VIPStorage {
    static let maximumStderrBytes = 16_384
    private static let ioWorker = DispatchQueue(
        label: "vip.storage.io",
        qos: .userInitiated,
        attributes: .concurrent
    )

    enum Failure: String, LocalizedError, Equatable, Sendable {
        case storageReleaseMismatch = "STORAGE_RELEASE_MISMATCH"
        case storageInterpreterMismatch = "STORAGE_INTERPRETER_MISMATCH"
        case invalidPublicKey = "INVALID_PUBLIC_KEY"
        case wrongPublisher = "WRONG_PUBLISHER"
        case invalidName = "INVALID_NAME"
        case rollbackOrFork = "ROLLBACK_OR_FORK"
        case destinationExists = "DESTINATION_EXISTS"
        case staleLibraryGeneration = "STALE_LIBRARY_GENERATION"
        case noPreview = "NO_PREVIEW"
        case launchAgentFailed = "LAUNCH_AGENT_FAILED"
        case invalidAgent = "INVALID_AGENT"
        case sourceNotFound = "SOURCE_NOT_FOUND"
        case invalidVault = "INVALID_VAULT"
        case unknownLibrary = "UNKNOWN_LIBRARY"
        case invalidAction = "INVALID_ACTION"
        case unorderedExport = "UNORDERED_EXPORT"
        case damagedBackup = "DAMAGED_BACKUP_OBJECT"
        case libraryScopeDenied = "LIBRARY_SCOPE_DENIED"
        case permissionDenied = "PERMISSION_DENIED"
        case diskFull = "DISK_FULL"
        case fileNotFound = "FILE_NOT_FOUND"
        case unavailable = "STORAGE_UNAVAILABLE"

        private static let descriptions: [Failure: String] = [
            .storageReleaseMismatch: "Storage helper release does not match this workspace. Re-run workspace setup and try again.",
            .storageInterpreterMismatch: "Storage helper Python interpreter does not match the configured runtime. Re-run workspace setup and try again.",
            .invalidPublicKey: "Invalid publisher public key. Paste the 64-character hexadecimal Ed25519 public key and try again.",
            .wrongPublisher: "Publisher key mismatch or invalid signature. Confirm the publisher public key with the library owner.",
            .invalidName: "Invalid library name. Use a printable name between 1 and 100 characters.",
            .rollbackOrFork: "Import rejected because the snapshot is older than or conflicts with the currently active version.",
            .destinationExists: "Destination folder already exists. Choose a new, unused folder name for the export.",
            .staleLibraryGeneration: "The library was updated while this request was running. Refresh and try again.",
            .noPreview: "No preview frame is available for this moment.",
            .launchAgentFailed: "Could not update the automatic backup schedule with launchctl. Check system permissions and try again.",
            .invalidAgent: "The existing automatic backup agent configuration is invalid and cannot be modified.",
            .sourceNotFound: "The requested video source was not found in this library snapshot.",
            .invalidVault: "Backup vault location is invalid. Check that the workspace backups folder is not a symbolic link.",
            .unknownLibrary: "The requested library is no longer registered. Refresh storage status and try again.",
            .invalidAction: "Unsupported storage action requested.",
            .unorderedExport: "Import rejected because the snapshot does not contain a valid backup sequence number.",
            .damagedBackup: "Backup verification failed because stored backup data is damaged or incomplete.",
            .libraryScopeDenied: "Access to this imported reader is no longer permitted. Refresh storage status and try again.",
            .permissionDenied: "Folder permission denied. Check read and write permissions for the selected folder.",
            .diskFull: "Not enough available disk space to complete this storage operation.",
            .fileNotFound: "Required library or backup files were not found in the selected folder.",
            .unavailable: "Storage request failed. Check the release, folder permissions, publisher key and available space.",
        ]

        var errorDescription: String? {
            Self.descriptions[self] ?? Self.descriptions[.unavailable]
        }

        static func decode(stderrData: Data) -> Failure {
            if let failure = decodePayload(stderrData) {
                return failure
            }
            guard let text = String(data: stderrData, encoding: .utf8),
                  let lastLine = text.split(whereSeparator: \.isNewline).last else {
                return .unavailable
            }
            return decodePayload(Data(lastLine.utf8)) ?? .unavailable
        }

        private static func decodePayload(_ data: Data) -> Failure? {
            struct Payload: Decodable { let error_code: String }
            guard let payload = try? JSONDecoder().decode(Payload.self, from: data) else {
                return nil
            }
            return Failure(rawValue: payload.error_code)
        }
    }

    static func request(_ workspace: URL, _ args: [String: String]) async throws -> Data {
        try Task.checkCancellation()
        guard let inputData = try? JSONEncoder().encode(args) else {
            throw Failure.unavailable
        }
        let launch = try await resolveLaunch(workspace: workspace, inputData: inputData)
        return try await execute(launch)
    }

    static func execute(_ launch: StorageProcessLaunch) async throws -> Data {
        try Task.checkCancellation()
        let lifecycle = StorageProcessLifecycle()
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                ioWorker.async {
                    runProcess(launch, lifecycle: lifecycle, continuation: continuation)
                }
            }
        } onCancel: {
            lifecycle.cancel()
        }
    }

    private static func resolveLaunch(workspace: URL, inputData: Data) async throws -> StorageProcessLaunch {
        try Task.checkCancellation()
        return try await withCheckedThrowingContinuation { continuation in
            ioWorker.async {
                let executableFile = workspace.appendingPathComponent("config/python-executable")
                guard let rawPython = try? String(contentsOf: executableFile, encoding: .utf8) else {
                    continuation.resume(throwing: Failure.unavailable)
                    return
                }
                let trimmed = rawPython.trimmingCharacters(in: .whitespacesAndNewlines)
                guard !trimmed.isEmpty else {
                    continuation.resume(throwing: Failure.unavailable)
                    return
                }
                let startScript = workspace.appendingPathComponent("storage/start.py").path
                continuation.resume(returning: StorageProcessLaunch(
                    executableURL: URL(fileURLWithPath: trimmed),
                    arguments: ["-I", "-B", startScript],
                    inputData: inputData
                ))
            }
        }
    }

    private static func runProcess(
        _ launch: StorageProcessLaunch,
        lifecycle: StorageProcessLifecycle,
        continuation: CheckedContinuation<Data, Error>
    ) {
        let process = Process()
        let input = Pipe()
        let output = Pipe()
        let errorPipe = Pipe()
        process.executableURL = launch.executableURL
        process.arguments = launch.arguments
        process.standardInput = input
        process.standardOutput = output
        process.standardError = errorPipe
        defer {
            try? input.fileHandleForWriting.close()
            try? output.fileHandleForReading.close()
            try? errorPipe.fileHandleForReading.close()
        }
        do {
            guard try lifecycle.attachAndStart(process) else {
                continuation.resume(throwing: CancellationError())
                return
            }
        } catch {
            let cancelled = lifecycle.markFinished()
            continuation.resume(throwing: cancelled ? CancellationError() : Failure.unavailable)
            return
        }
        writeAndClose(launch.inputData, to: input.fileHandleForWriting)
        let (stdoutData, stderrData) = drainPipes(
            output: output.fileHandleForReading,
            error: errorPipe.fileHandleForReading
        )
        process.waitUntilExit()
        if lifecycle.markFinished() {
            continuation.resume(throwing: CancellationError())
            return
        }
        guard process.terminationStatus == 0 else {
            continuation.resume(throwing: Failure.decode(stderrData: stderrData))
            return
        }
        continuation.resume(returning: stdoutData)
    }

    private static func writeAndClose(_ data: Data, to handle: FileHandle) {
        try? handle.write(contentsOf: data)
        try? handle.close()
    }

    private static func drainPipes(output: FileHandle, error: FileHandle) -> (Data, Data) {
        let stderrBox = LockedDataBox()
        let errorHandleBox = UncheckedHandleBox(error)
        let group = DispatchGroup()
        group.enter()
        ioWorker.async {
            stderrBox.store(readBounded(from: errorHandleBox.handle, maxBytes: maximumStderrBytes))
            group.leave()
        }
        let stdoutData = (try? output.readToEnd()) ?? Data()
        group.wait()
        return (stdoutData, stderrBox.load())
    }

    private static func readBounded(from handle: FileHandle, maxBytes: Int) -> Data {
        var collected = Data()
        while let chunk = try? handle.read(upToCount: 4096), !chunk.isEmpty {
            let remaining = maxBytes - collected.count
            if remaining > 0 {
                collected.append(chunk.prefix(remaining))
            }
        }
        return collected
    }
}
