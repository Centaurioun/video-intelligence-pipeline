import Foundation

private final class UncheckedBox<Value>: @unchecked Sendable {
    let value: Value
    init(_ value: Value) { self.value = value }
}

private final class LockedData: @unchecked Sendable {
    private let lock = NSLock()
    private var value = Data()

    func set(_ data: Data) {
        lock.lock()
        value = data
        lock.unlock()
    }

    func get() -> Data {
        lock.lock()
        defer { lock.unlock() }
        return value
    }
}

private final class ProcessCancellationState: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    private var process: Process?

    func launch(_ process: Process) throws -> Bool {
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
        let running = process
        lock.unlock()
        if let running, running.isRunning {
            running.terminate()
        }
    }

    func finish() -> Bool {
        lock.lock()
        defer { lock.unlock() }
        process = nil
        return cancelled
    }
}

private struct ProcessPipes {
    let input: Pipe
    let output: Pipe
    let error: Pipe
}

actor StorageConcurrencyLimiter {
    private struct Waiter {
        let id: UUID
        let continuation: CheckedContinuation<Void, Error>
    }

    private let limit: Int
    private var active = 0
    private var waiters: [Waiter] = []

    init(limit: Int) {
        self.limit = max(1, limit)
    }

    func withPermit<T: Sendable>(
        _ operation: @Sendable () async throws -> T
    ) async throws -> T {
        try await acquire()
        defer { release() }
        try Task.checkCancellation()
        return try await operation()
    }

    private func acquire() async throws {
        try Task.checkCancellation()
        if active < limit {
            active += 1
            return
        }
        let id = UUID()
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                enqueueWaiter(id: id, continuation: continuation)
            }
        } onCancel: {
            Task { await self.cancelWaiter(id: id) }
        }
    }

    private func enqueueWaiter(id: UUID, continuation: CheckedContinuation<Void, Error>) {
        if Task.isCancelled {
            continuation.resume(throwing: CancellationError())
            return
        }
        if active < limit {
            active += 1
            continuation.resume()
            return
        }
        waiters.append(Waiter(id: id, continuation: continuation))
    }

    private func cancelWaiter(id: UUID) {
        guard let index = waiters.firstIndex(where: { $0.id == id }) else { return }
        let waiter = waiters.remove(at: index)
        waiter.continuation.resume(throwing: CancellationError())
    }

    private func release() {
        if !waiters.isEmpty {
            let next = waiters.removeFirst()
            next.continuation.resume()
            return
        }
        active = max(0, active - 1)
    }
}

enum VIPStorage {
    enum Failure: LocalizedError, Equatable, Hashable, Sendable {
        case unavailable
        case releaseMismatch
        case interpreterMismatch
        case wrongPublisher
        case invalidName
        case rollbackOrFork
        case unorderedExport
        case invalidVault
        case invalidAgent
        case staleLibraryGeneration
        case sourceNotFound
        case noPreview
        case destinationExists
        case invalidPublicKey
        case permissionDenied
        case noSpaceLeft
        case launchAgentFailed

        private static let descriptions: [Failure: String] = [
            .unavailable: "Storage request failed. Check the release, folder permissions, publisher key and available space.",
            .releaseMismatch: "The installed storage release does not match the pinned manifest.",
            .interpreterMismatch: "The configured Python interpreter does not match the pinned storage release.",
            .wrongPublisher: "The publisher public key does not match this library.",
            .invalidName: "The library name is invalid. Choose a different name and try again.",
            .rollbackOrFork: "The backup history conflicts with an earlier version or fork.",
            .unorderedExport: "The backup export sequence is out of order.",
            .invalidVault: "The backup vault location is invalid.",
            .invalidAgent: "The automatic backup launch agent configuration is invalid.",
            .staleLibraryGeneration: "The library changed while loading. Refresh and try again.",
            .sourceNotFound: "The requested video source was not found in this library.",
            .noPreview: "No cached preview is available for this moment.",
            .destinationExists: "The export destination already exists. Choose a new folder name.",
            .invalidPublicKey: "The publisher public key must be valid hexadecimal text.",
            .permissionDenied: "Permission was denied while accessing the storage folder.",
            .noSpaceLeft: "Not enough free disk space is available to complete the storage request.",
            .launchAgentFailed: "Could not update the automatic backup launch agent.",
        ]

        var errorDescription: String? {
            Self.descriptions[self] ?? Self.descriptions[.unavailable]
        }
    }

    static let maximumConcurrentPreviews = 3
    static let maximumStderrBytes = 16_384
    static let ioQueue = DispatchQueue(
        label: "vip.storage.io",
        qos: .userInitiated,
        attributes: .concurrent
    )

    private static let previewLimiter = StorageConcurrencyLimiter(limit: maximumConcurrentPreviews)

    private static let stderrTokenRules: [(token: String, failure: Failure)] = [
        ("STORAGE_RELEASE_MISMATCH", .releaseMismatch),
        ("STORAGE_INTERPRETER_MISMATCH", .interpreterMismatch),
        ("WRONG_PUBLISHER", .wrongPublisher),
        ("INVALID_NAME", .invalidName),
        ("ROLLBACK_OR_FORK", .rollbackOrFork),
        ("UNORDERED_EXPORT", .unorderedExport),
        ("INVALID_VAULT", .invalidVault),
        ("INVALID_AGENT", .invalidAgent),
        ("STALE_LIBRARY_GENERATION", .staleLibraryGeneration),
        ("SOURCE_NOT_FOUND", .sourceNotFound),
        ("NO_PREVIEW", .noPreview),
        ("FileExistsError", .destinationExists),
        ("non-hexadecimal", .invalidPublicKey),
        ("PermissionError", .permissionDenied),
        ("No space left on device", .noSpaceLeft),
        ("launchctl", .launchAgentFailed),
    ]

    static func classifyFailure(stderr: Data) -> Failure {
        let text = String(decoding: stderr, as: UTF8.self)
        return stderrTokenRules.first { text.contains($0.token) }?.failure ?? .unavailable
    }

    static func request(_ workspace: URL, _ args: [String: String]) async throws -> Data {
        try Task.checkCancellation()
        if args["action"] == "preview" {
            return try await previewLimiter.withPermit {
                try await executeRequest(workspace: workspace, args: args)
            }
        }
        return try await executeRequest(workspace: workspace, args: args)
    }

    static func runOffPool<T: Sendable>(
        _ work: @escaping @Sendable () throws -> T
    ) async throws -> T {
        try await withCheckedThrowingContinuation { continuation in
            ioQueue.async {
                do {
                    continuation.resume(returning: try work())
                } catch {
                    continuation.resume(throwing: error)
                }
            }
        }
    }

    private static func executeRequest(workspace: URL, args: [String: String]) async throws -> Data {
        try Task.checkCancellation()
        let state = ProcessCancellationState()
        return try await withTaskCancellationHandler {
            try await runOffPool {
                let python = try String(
                    contentsOf: workspace.appendingPathComponent("config/python-executable"),
                    encoding: .utf8
                )
                let executableURL = URL(
                    fileURLWithPath: python.trimmingCharacters(in: .whitespacesAndNewlines)
                )
                let arguments = ["-I", "-B", workspace.appendingPathComponent("storage/start.py").path]
                let payload = try JSONEncoder().encode(args)
                return try runProcess(
                    executableURL: executableURL,
                    arguments: arguments,
                    payload: payload,
                    state: state
                )
            }
        } onCancel: {
            state.cancel()
        }
    }

    private static func runProcess(
        executableURL: URL,
        arguments: [String],
        payload: Data,
        state: ProcessCancellationState
    ) throws -> Data {
        let process = Process()
        let pipes = ProcessPipes(input: Pipe(), output: Pipe(), error: Pipe())
        process.executableURL = executableURL
        process.arguments = arguments
        process.standardInput = pipes.input
        process.standardOutput = pipes.output
        process.standardError = pipes.error

        guard try state.launch(process) else {
            throw CancellationError()
        }
        defer {
            try? pipes.output.fileHandleForReading.close()
        }
        return try communicate(process: process, pipes: pipes, payload: payload, state: state)
    }

    private static func communicate(
        process: Process,
        pipes: ProcessPipes,
        payload: Data,
        state: ProcessCancellationState
    ) throws -> Data {
        let stderrData = LockedData()
        let errorHandleBox = UncheckedBox(pipes.error.fileHandleForReading)
        let stderrGroup = DispatchGroup()
        stderrGroup.enter()
        ioQueue.async {
            defer {
                try? errorHandleBox.value.close()
                stderrGroup.leave()
            }
            stderrData.set(readBounded(errorHandleBox.value, limit: maximumStderrBytes))
        }

        try? pipes.input.fileHandleForWriting.write(contentsOf: payload)
        try? pipes.input.fileHandleForWriting.close()

        let stdout = (try? pipes.output.fileHandleForReading.readToEnd()) ?? Data()
        stderrGroup.wait()
        process.waitUntilExit()

        if state.finish() {
            throw CancellationError()
        }
        guard process.terminationStatus == 0 else {
            throw classifyFailure(stderr: stderrData.get())
        }
        return stdout
    }

    private static func readBounded(_ handle: FileHandle, limit: Int) -> Data {
        var captured = Data()
        while let chunk = try? handle.read(upToCount: 4_096), !chunk.isEmpty {
            let remaining = limit - captured.count
            if remaining > 0 {
                captured.append(chunk.prefix(remaining))
            }
        }
        return captured
    }
}

