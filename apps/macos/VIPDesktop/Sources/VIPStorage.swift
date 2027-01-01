import Darwin
import Foundation

private actor StorageConcurrencyLimiter {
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
        active -= 1
    }
}

enum VIPStorage {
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
            struct Payload: Decodable { let error_code: String }
            guard let text = String(data: stderrData, encoding: .utf8),
                  let line = text.split(whereSeparator: \.isNewline).last else { return .unavailable }
            if let payload = try? JSONDecoder().decode(Payload.self, from: Data(line.utf8)) {
                return Failure(rawValue: payload.error_code) ?? .unavailable
            }
            // Pinned helpers predating structured errors end in a Python exception.
            // Never classify arbitrary substrings in a traceback or display its text.
            if line.hasPrefix("PermissionError:") { return .permissionDenied }
            if line.hasPrefix("FileNotFoundError:") { return .fileNotFound }
            if line.hasPrefix("FileExistsError:") { return .destinationExists }
            if line.hasPrefix("OSError: [Errno 28]") { return .diskFull }
            if line.hasPrefix("ValueError: non-hexadecimal") { return .invalidPublicKey }
            if line == "cryptography.exceptions.InvalidSignature" { return .wrongPublisher }
            for prefix in ["ValueError: ", "RuntimeError: "] where line.hasPrefix(prefix) {
                return Failure(rawValue: String(line.dropFirst(prefix.count))) ?? .unavailable
            }
            return .unavailable
        }
    }

    // The limit covers every caller, including preview grids in different views.
    private static let limiter = StorageConcurrencyLimiter(limit: 3)
    private static let ioWorker = DispatchQueue(
        label: "vip.storage.io", qos: .userInitiated, attributes: .concurrent
    )

    static func request(_ workspace: URL, _ args: [String: String]) async throws -> Data {
        try await send(workspace, args, expandTerms: nil)
    }

    static func request(_ workspace: URL, _ args: [String: String], expandTerms: Bool) async throws -> Data {
        guard args["action"] == "search" else { throw Failure.invalidAction }
        return try await send(workspace, args, expandTerms: expandTerms)
    }

    private static func send(_ workspace: URL, _ args: [String: String], expandTerms: Bool?) async throws -> Data {
        try await limiter.withPermit {
            let cancellation = StorageCancellation()
            let result: Result<Data, Error> = await withTaskCancellationHandler {
                await withCheckedContinuation { continuation in
                    ioWorker.async {
                        continuation.resume(returning: Result {
                            var payload: [String: Any] = args
                            if let expandTerms { payload["expand_terms"] = expandTerms }
                            let data = try JSONSerialization.data(withJSONObject: payload)
                            guard data.count <= 128 * 1024 else { throw Failure.unavailable }
                            return try StorageHelper().run(workspace, request: data, cancellation: cancellation)
                        })
                    }
                }
            } onCancel: {
                cancellation.cancel()
            }
            try Task.checkCancellation()
            switch result {
            case .success(let data): return data
            case .failure(let error): throw (error as? Failure) ?? .unavailable
            }
        }
    }
}

private final class StorageCancellation: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false

    func cancel() { lock.withLock { cancelled = true } }
    func check() throws {
        if lock.withLock({ cancelled }) { throw CancellationError() }
    }
}

// A single I/O worker owns the pipes and is the only reaper. The cancellation
// handler never touches file descriptors or signals a possibly recycled PID.
private struct StorageHelper {
    private typealias Failure = VIPStorage.Failure
    private let input = Pipe()
    private let output = Pipe()
    private let errors = Pipe()

    func run(_ workspace: URL, request: Data, cancellation: StorageCancellation) throws -> Data {
        try cancellation.check()
        let config = try FileHandle(forReadingFrom: workspace.appendingPathComponent("config/python-executable"))
        defer { try? config.close() }
        guard let contents = try config.read(upToCount: 4097), contents.count <= 4096,
              let python = String(data: contents, encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines),
              python.hasPrefix("/"), !python.utf8.contains(0) else { throw Failure.unavailable }
        let writer = input.fileHandleForWriting
        let flags = fcntl(writer.fileDescriptor, F_GETFL)
        guard flags >= 0, fcntl(writer.fileDescriptor, F_SETFL, flags | O_NONBLOCK) == 0,
              fcntl(writer.fileDescriptor, F_SETNOSIGPIPE, 1) == 0 else { throw Failure.unavailable }

        let arguments = [python, "-I", "-B", workspace.appendingPathComponent("storage/start.py").path]
        try cancellation.check()
        let pid = try spawn(arguments)
        var reaped = false
        defer {
            if !reaped { terminateAndReap(pid) }
            try? writer.close()
            try? output.fileHandleForReading.close()
            try? errors.fileHandleForReading.close()
        }
        try input.fileHandleForReading.close()
        try output.fileHandleForWriting.close()
        try errors.fileHandleForWriting.close()
        var exchange = StorageExchange(input: writer, output: output.fileHandleForReading,
                                       errors: errors.fileHandleForReading, request: request)
        while !exchange.finished {
            try cancellation.check()
            try exchange.step()
        }
        var status: Int32 = 0
        while true {
            try cancellation.check()
            let waited = waitpid(pid, &status, WNOHANG)
            if waited == pid { break }
            if waited < 0 && errno != EINTR {
                reaped = errno == ECHILD
                throw Failure.unavailable
            }
            usleep(20_000)
        }
        reaped = true
        return try exchange.result(status: status)
    }

    private func spawn(_ arguments: [String]) throws -> pid_t {
        var actions: posix_spawn_file_actions_t?
        guard posix_spawn_file_actions_init(&actions) == 0 else { throw Failure.unavailable }
        defer { posix_spawn_file_actions_destroy(&actions) }
        var attributes: posix_spawnattr_t?
        guard posix_spawnattr_init(&attributes) == 0 else { throw Failure.unavailable }
        defer { posix_spawnattr_destroy(&attributes) }
        let flags = Int16(POSIX_SPAWN_CLOEXEC_DEFAULT | POSIX_SPAWN_SETPGROUP)
        guard posix_spawnattr_setflags(&attributes, flags) == 0,
              posix_spawnattr_setpgroup(&attributes, 0) == 0,
              posix_spawn_file_actions_adddup2(&actions, input.fileHandleForReading.fileDescriptor, STDIN_FILENO) == 0,
              posix_spawn_file_actions_adddup2(&actions, output.fileHandleForWriting.fileDescriptor, STDOUT_FILENO) == 0,
              posix_spawn_file_actions_adddup2(&actions, errors.fileHandleForWriting.fileDescriptor, STDERR_FILENO) == 0
        else { throw Failure.unavailable }
        var argv = arguments.map { strdup($0) } + [nil]
        var env = ProcessInfo.processInfo.environment.map { strdup("\($0.key)=\($0.value)") } + [nil]
        defer {
            argv.forEach { free($0) }
            env.forEach { free($0) }
        }
        var pid: pid_t = 0
        guard !argv.dropLast().contains(nil), !env.dropLast().contains(nil),
              posix_spawn(&pid, arguments[0], &actions, &attributes, &argv, &env) == 0 else {
            throw Failure.unavailable
        }
        return pid
    }

    private func terminateAndReap(_ pid: pid_t) {
        // Keep the leader unreaped until the final group signal, even when it
        // exits first and leaves a descendant holding a pipe open.
        guard pid > 1 else { return }
        kill(-pid, SIGTERM)
        usleep(100_000)
        kill(-pid, SIGKILL)
        while waitpid(pid, nil, 0) < 0 && errno == EINTR {}
    }
}

// Poll all three directions together. A helper may fill either output pipe
// before it consumes the request, or close its input on a startup error.
private struct StorageExchange {
    private typealias Failure = VIPStorage.Failure
    private static let stdoutLimit = 4 * 1024 * 1024
    private static let stderrLimit = 16 * 1024
    private let writer: FileHandle
    private let request: Data
    private var descriptors: [pollfd]
    private var offset = 0
    private var stdout = Data()
    private var stderr = Data()
    private var truncated = false

    init(input: FileHandle, output: FileHandle, errors: FileHandle, request: Data) {
        writer = input
        self.request = request
        descriptors = [
            pollfd(fd: input.fileDescriptor, events: Int16(POLLOUT), revents: 0),
            pollfd(fd: output.fileDescriptor, events: Int16(POLLIN), revents: 0),
            pollfd(fd: errors.fileDescriptor, events: Int16(POLLIN), revents: 0)
        ]
    }

    var finished: Bool { descriptors.allSatisfy { $0.fd < 0 } }

    mutating func step() throws {
        let ready = Darwin.poll(&descriptors, 3, 25)
        if ready < 0 && errno != EINTR { throw Failure.unavailable }
        guard ready > 0 else { return }
        if descriptors[0].revents != 0 { try writeChunk() }
        if descriptors[1].revents != 0 { try readChunk(at: 1) }
        if descriptors[2].revents != 0 { try readChunk(at: 2) }
    }

    private mutating func writeChunk() throws {
        let count = request.withUnsafeBytes { bytes in
            Darwin.write(descriptors[0].fd, bytes.baseAddress!.advanced(by: offset), request.count - offset)
        }
        if count < 0 {
            if errno == EINTR || errno == EAGAIN { return }
            guard errno == EPIPE else { throw Failure.unavailable }
        } else {
            offset += count
            if offset < request.count { return }
        }
        descriptors[0].fd = -1
        try writer.close()
    }

    private mutating func readChunk(at index: Int) throws {
        var bytes = [UInt8](repeating: 0, count: 16 * 1024)
        let count = Darwin.read(descriptors[index].fd, &bytes, bytes.count)
        if count < 0 && (errno == EAGAIN || errno == EINTR) { return }
        guard count >= 0 else { throw Failure.unavailable }
        if count == 0 {
            descriptors[index].fd = -1
        } else if index == 1 {
            guard stdout.count + count <= Self.stdoutLimit else { throw Failure.unavailable }
            stdout.append(contentsOf: bytes.prefix(count))
        } else if !truncated {
            truncated = stderr.count + count > Self.stderrLimit
            if !truncated { stderr.append(contentsOf: bytes.prefix(count)) }
        }
    }

    func result(status: Int32) throws -> Data {
        guard status == 0 else {
            throw truncated ? Failure.unavailable : Failure.decode(stderrData: stderr)
        }
        guard offset == request.count else { throw Failure.unavailable }
        return stdout
    }
}
