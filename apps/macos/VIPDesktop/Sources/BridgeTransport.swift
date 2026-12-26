import Foundation
import Darwin

typealias BridgePipeWrite = (Int32, UnsafeRawPointer, Int) -> Int

func writeAllToPipe(
    fd: Int32,
    data: Data,
    write: BridgePipeWrite = { Darwin.write($0, $1, $2) },
    lastError: () -> Int32 = { errno },
    setNoSigPipe: (Int32) -> Int32 = { Darwin.fcntl($0, F_SETNOSIGPIPE, 1) }
) throws {
    guard fd >= 0 else { throw BridgeError.transportUncertain("pipe_invalid_descriptor") }
    guard setNoSigPipe(fd) == 0 else {
        throw BridgeError.transportUncertain("pipe_sigpipe_protection_errno_\(errno)")
    }

    try data.withUnsafeBytes { (buffer: UnsafeRawBufferPointer) in
        guard let baseAddress = buffer.baseAddress else { return }
        var offset = 0
        while offset < buffer.count {
            let written = write(fd, baseAddress.advanced(by: offset), buffer.count - offset)
            if written > 0 {
                offset += written
                continue
            }
            if written < 0, lastError() == EINTR { continue }
            let code = written == 0 ? 0 : lastError()
            throw BridgeError.transportUncertain("pipe_write_errno_\(code)_after_\(offset)_bytes")
        }
    }
}

typealias BridgePipePoll = (UnsafeMutablePointer<pollfd>, nfds_t, Int32) -> Int32
typealias BridgePipeRead = (Int32, UnsafeMutableRawPointer, Int) -> Int

struct BridgePipeReadHooks {
    var poll: BridgePipePoll = { Darwin.poll($0, $1, $2) }
    var read: BridgePipeRead = { Darwin.read($0, $1, $2) }
    var lastError: () -> Int32 = { errno }
    var now: () -> DispatchTime = { .now() }
}

private enum PipeReadStep {
    case data(Data)
    case retry
}

private func configureWakeDescriptor(_ fd: Int32, suppressSigPipe: Bool = false) -> Bool {
    let fdFlags = Darwin.fcntl(fd, F_GETFD)
    guard fdFlags >= 0, Darwin.fcntl(fd, F_SETFD, fdFlags | FD_CLOEXEC) == 0 else {
        return false
    }
    let statusFlags = Darwin.fcntl(fd, F_GETFL)
    guard statusFlags >= 0, Darwin.fcntl(fd, F_SETFL, statusFlags | O_NONBLOCK) == 0 else {
        return false
    }
    if suppressSigPipe, Darwin.fcntl(fd, F_SETNOSIGPIPE, 1) != 0 {
        return false
    }
    return true
}

private func makeWakePipe() -> (readFd: Int32, writeFd: Int32) {
    var fds: [Int32] = [-1, -1]
    guard Darwin.pipe(&fds) == 0 else { return (-1, -1) }
    guard configureWakeDescriptor(fds[0]), configureWakeDescriptor(fds[1], suppressSigPipe: true) else {
        _ = Darwin.close(fds[0])
        _ = Darwin.close(fds[1])
        return (-1, -1)
    }
    return (fds[0], fds[1])
}

func remainingPollTimeoutMilliseconds(
    deadline: DispatchTime?,
    now: DispatchTime = .now()
) -> Int32? {
    guard let deadline else { return -1 }
    let nowNs = now.uptimeNanoseconds
    let deadlineNs = deadline.uptimeNanoseconds
    guard deadlineNs > nowNs else { return nil }
    let remainingNs = deadlineNs - nowNs
    let wholeMs = remainingNs / 1_000_000
    let remainderNs = remainingNs % 1_000_000
    let roundedMs = remainderNs > 0 ? wholeMs + 1 : wholeMs
    return Int32(min(roundedMs, UInt64(Int32.max)))
}

private func readAvailablePipeBytes(
    fd: Int32,
    maxBytes: Int,
    revents: Int16,
    hooks: BridgePipeReadHooks
) throws -> PipeReadStep {
    var bytes = [UInt8](repeating: 0, count: maxBytes)
    let bytesRead = bytes.withUnsafeMutableBytes { buffer -> Int in
        guard let baseAddress = buffer.baseAddress else { return 0 }
        return hooks.read(fd, baseAddress, buffer.count)
    }
    if bytesRead > 0 { return .data(Data(bytes.prefix(bytesRead))) }
    if bytesRead == 0 { return .data(Data()) }
    let code = hooks.lastError()
    if code == EINTR { return .retry }
    if code == EAGAIN || code == EWOULDBLOCK {
        if revents & Int16(POLLERR) != 0 {
            throw BridgeError.transportUncertain("pipe_poll_error_without_data")
        }
        if revents & Int16(POLLHUP) != 0 { return .data(Data()) }
        return .retry
    }
    throw BridgeError.transportUncertain("pipe_read_errno_\(code)")
}

/// Reads a single available pipe chunk. `FileHandle.read(upToCount:)` may wait for the
/// requested count or EOF on Darwin, so process pipes use poll + one POSIX read instead.
func readIncrementalPipeChunk(
    fd: Int32,
    maxBytes: Int,
    wakeFd: Int32 = -1,
    deadline: DispatchTime? = nil,
    isCancelled: () -> Bool = { false },
    hooks: BridgePipeReadHooks = BridgePipeReadHooks()
) throws -> Data {
    guard fd >= 0, maxBytes > 0 else {
        throw BridgeError.transportUncertain("pipe_invalid_descriptor_or_size")
    }

    while true {
        guard let timeoutMs = remainingPollTimeoutMilliseconds(deadline: deadline, now: hooks.now()) else {
            throw BridgeError.transportUncertain("pipe_read_timeout")
        }
        var descriptors: [pollfd] = [
            pollfd(fd: fd, events: Int16(POLLIN | POLLHUP | POLLERR), revents: 0)
        ]
        if wakeFd >= 0 {
            descriptors.append(
                pollfd(fd: wakeFd, events: Int16(POLLIN | POLLHUP | POLLERR), revents: 0)
            )
        }
        let pollResult = descriptors.withUnsafeMutableBufferPointer { buffer -> Int32 in
            guard let baseAddress = buffer.baseAddress else { return -1 }
            return hooks.poll(baseAddress, nfds_t(buffer.count), timeoutMs)
        }
        if pollResult < 0 {
            let code = hooks.lastError()
            if code == EINTR { continue }
            throw BridgeError.transportUncertain("pipe_poll_errno_\(code)")
        }
        guard pollResult > 0 else { continue }
        let wakeTriggered = descriptors.count > 1 &&
            (descriptors[1].revents & Int16(POLLIN | POLLHUP | POLLERR | POLLNVAL) != 0)
        let fdReadable = descriptors[0].revents & Int16(POLLIN) != 0
        if wakeTriggered && (isCancelled() || !fdReadable) {
            return Data()
        }
        if descriptors[0].revents & Int16(POLLNVAL) != 0 {
            throw BridgeError.transportUncertain("pipe_poll_nval")
        }
        switch try readAvailablePipeBytes(
            fd: fd,
            maxBytes: maxBytes,
            revents: descriptors[0].revents,
            hooks: hooks
        ) {
        case .data(let data): return data
        case .retry: continue
        }
    }
}

final class BridgeStderrRingBuffer: @unchecked Sendable {
    static let defaultCapacityBytes = 8_192

    private let lock = NSLock()
    private let capacityBytes: Int
    private var buffer = Data()

    init(capacityBytes: Int = BridgeStderrRingBuffer.defaultCapacityBytes) {
        self.capacityBytes = max(1, capacityBytes)
    }

    func append(_ data: Data) {
        guard !data.isEmpty else { return }
        lock.lock(); defer { lock.unlock() }
        if data.count >= capacityBytes {
            buffer = Data(data.suffix(capacityBytes))
            return
        }
        buffer.append(data)
        if buffer.count > capacityBytes {
            buffer.removeFirst(buffer.count - capacityBytes)
        }
    }

    var byteCount: Int {
        lock.lock(); defer { lock.unlock() }
        return buffer.count
    }

    func redactedTail() -> String {
        lock.lock()
        let snapshot = buffer
        lock.unlock()
        guard !snapshot.isEmpty else { return "" }
        return Self.redact(String(decoding: snapshot, as: UTF8.self))
    }

    static func redact(_ text: String) -> String {
        var sanitized = text
        let home = FileManager.default.homeDirectoryForCurrentUser.path
        if !home.isEmpty {
            sanitized = sanitized.replacingOccurrences(of: home, with: "<HOME>")
        }
        let patterns: [(String, String)] = [
            (#"/Users/[^/\s'\")]+"#, "<HOME>"),
            (#"(?i)\b(bearer)\s+[A-Za-z0-9._\-]+"#, "$1 <REDACTED>"),
            (#"(?i)\b(api[_-]?key|token|secret|password|authorization)\s*([:=])\s*[^\s,;\"']+"#, "$1$2<REDACTED>"),
        ]
        for (pattern, template) in patterns {
            if let regex = try? NSRegularExpression(pattern: pattern) {
                let range = NSRange(sanitized.startIndex..., in: sanitized)
                sanitized = regex.stringByReplacingMatches(in: sanitized, range: range, withTemplate: template)
            }
        }
        return sanitized
    }
}

func validatedShortTmpDir(from environment: [String: String] = ProcessInfo.processInfo.environment) -> String? {
    guard let candidate = environment["TMPDIR"]?.trimmingCharacters(in: .whitespacesAndNewlines),
          !candidate.isEmpty,
          candidate.hasPrefix("/"),
          candidate.utf8.count <= 64 else {
        return nil
    }
    var isDirectory: ObjCBool = false
    guard FileManager.default.fileExists(atPath: candidate, isDirectory: &isDirectory),
          isDirectory.boolValue,
          Darwin.access(candidate, W_OK | X_OK) == 0 else {
        return nil
    }
    return candidate
}

protocol BridgeChildController: AnyObject {
    var isRunning: Bool { get }
    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID
    func writeRequest(_ request: Data, generation: UUID) throws
    func readChunk(generation: UUID) throws -> Data
    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data
    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool
    @discardableResult func cleanupAfterExit(generation: UUID?) -> Bool
}

extension BridgeChildController {
    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        try readChunk(generation: generation)
    }
}

final class BridgeChildSession: @unchecked Sendable {
    let process: Process
    let input: FileHandle
    let output: FileHandle
    let stderr: FileHandle
    let configuration: BridgeLaunchConfiguration
    let generation: UUID

    private let condition = NSCondition()
    private let exitLatch = DispatchGroup()
    private var wakeReadFd: Int32
    private var wakeWriteFd: Int32
    private var exitObserved = false
    private var ioInFlight = 0
    private var cleanupRequested = false
    private var retiring = false
    private var resourcesRetired = false
    private let stderrBuffer = BridgeStderrRingBuffer()
    private var retirementFailed = false

    init(process: Process, input: FileHandle, output: FileHandle, stderr: FileHandle,
         configuration: BridgeLaunchConfiguration, generation: UUID) {
        self.process = process
        self.input = input
        self.output = output
        self.stderr = stderr
        self.configuration = configuration
        self.generation = generation
        let wakePipe = makeWakePipe()
        self.wakeReadFd = wakePipe.readFd
        self.wakeWriteFd = wakePipe.writeFd
        exitLatch.enter()
    }

    deinit {
        _ = closeWakePipe()
    }

    var wakeReadDescriptor: Int32 {
        condition.lock(); defer { condition.unlock() }
        return wakeReadFd
    }

    var wakeWriteDescriptor: Int32 {
        condition.lock(); defer { condition.unlock() }
        return wakeWriteFd
    }

    var hasWakePipe: Bool {
        condition.lock(); defer { condition.unlock() }
        return wakeReadFd >= 0 && wakeWriteFd >= 0
    }

    var isCleanupRequested: Bool {
        condition.lock(); defer { condition.unlock() }
        return cleanupRequested
    }

    var hasExited: Bool {
        condition.lock(); defer { condition.unlock() }
        return exitObserved
    }

    var isRetired: Bool {
        condition.lock(); defer { condition.unlock() }
        return resourcesRetired
    }

    var didFailRetirement: Bool {
        condition.lock(); defer { condition.unlock() }
        return retirementFailed
    }

    func appendStderr(_ data: Data) {
        stderrBuffer.append(data)
    }

    func stderrTail() -> String {
        stderrBuffer.redactedTail()
    }

    func beginIO(generation expected: UUID) throws {
        condition.lock(); defer { condition.unlock() }
        guard generation == expected, !resourcesRetired, !cleanupRequested else {
            throw BridgeError.staleOperation
        }
        ioInFlight += 1
    }

    func endIO() {
        condition.lock()
        ioInFlight -= 1
        let shouldRetire = beginRetirementIfReadyLocked()
        condition.broadcast()
        condition.unlock()
        if shouldRetire { retireHandles() }
    }

    func observeExit() {
        condition.lock()
        guard !exitObserved else { condition.unlock(); return }
        exitObserved = true
        let shouldRetire = beginRetirementIfReadyLocked()
        if !shouldRetire { signalWakePipeLocked() }
        condition.broadcast()
        condition.unlock()
        exitLatch.leave()
        if shouldRetire { retireHandles() }
    }

    func waitForExit(timeout: TimeInterval) -> Bool {
        exitLatch.wait(timeout: .now() + timeout) == .success
    }

    func requestCleanup() {
        condition.lock()
        cleanupRequested = true
        let shouldRetire = beginRetirementIfReadyLocked()
        if !shouldRetire { signalWakePipeLocked() }
        condition.broadcast()
        condition.unlock()
        if shouldRetire { retireHandles() }
    }

    func waitForRetirement(timeout: TimeInterval) -> Bool {
        let deadline = Date(timeIntervalSinceNow: timeout)
        condition.lock(); defer { condition.unlock() }
        while !resourcesRetired && !retirementFailed {
            guard condition.wait(until: deadline) else { return false }
        }
        return resourcesRetired
    }

    private func signalWakePipeLocked() {
        guard wakeWriteFd >= 0 else { return }
        guard !retiring else { return }
        guard !resourcesRetired else { return }
        var byte: UInt8 = 1
        while Darwin.write(wakeWriteFd, &byte, 1) < 0 {
            if errno == EINTR { continue }
            // EAGAIN, EWOULDBLOCK, EPIPE, and unexpected write errors are non-fatal;
            // the wake pipe is already signaled or closed.
            return
        }
    }

    @discardableResult
    private func closeWakePipe() -> Bool {
        condition.lock()
        let readFd = wakeReadFd
        let writeFd = wakeWriteFd
        wakeReadFd = -1
        wakeWriteFd = -1
        condition.unlock()

        var succeeded = true
        for fd in [readFd, writeFd] where fd >= 0 {
            if Darwin.close(fd) != 0 {
                succeeded = false
            }
        }
        return succeeded
    }

    private func beginRetirementIfReadyLocked() -> Bool {
        guard cleanupRequested, exitObserved, ioInFlight == 0, !retiring, !resourcesRetired else { return false }
        retiring = true
        return true
    }

    private func retireHandles() {
        var closeFailed = false
        for handle in [input, output, stderr] {
            do { try handle.close() }
            catch { closeFailed = true }
        }
        if !closeWakePipe() {
            closeFailed = true
        }
        condition.lock()
        resourcesRetired = !closeFailed
        retirementFailed = closeFailed
        retiring = false
        condition.broadcast()
        condition.unlock()
    }
}

final class ProcessBridgeChildController: BridgeChildController {
    private let lock = NSLock()
    private var session: BridgeChildSession?
    private var retiredGenerations: Set<UUID> = []
    private var recordedStderrTail: String = ""

    var lastStderrTail: String {
        lock.lock(); defer { lock.unlock() }
        if let activeTail = session?.stderrTail(), !activeTail.isEmpty {
            return activeTail
        }
        return recordedStderrTail
    }

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return session?.process.isRunning == true
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); let existing = session; lock.unlock()
        if let existing, existing.process.isRunning, existing.configuration == configuration,
           existing.generation == generation {
            return existing.generation
        }
        guard existing == nil else { throw BridgeError.lifecycleUnresolved }

        let newSession = makeChildSession(configuration: configuration, generation: generation)
        guard newSession.hasWakePipe else {
            abortUnstartedSession(newSession, endIO: false)
            throw BridgeError.transportUncertain("wake_pipe_creation_failed")
        }
        try newSession.beginIO(generation: generation)
        newSession.process.terminationHandler = { [weak newSession] _ in newSession?.observeExit() }
        lock.lock()
        guard session == nil else {
            lock.unlock()
            abortUnstartedSession(newSession, endIO: true)
            throw BridgeError.lifecycleUnresolved
        }
        session = newSession
        lock.unlock()
        do {
            try newSession.process.run()
        } catch {
            abortUnstartedSession(newSession, endIO: true)
            retireSessionIfCurrent(newSession)
            throw error
        }
        startStderrDrainLoop(for: newSession)
        return generation
    }

    private func makeChildSession(
        configuration: BridgeLaunchConfiguration,
        generation: UUID
    ) -> BridgeChildSession {
        let child = Process()
        child.executableURL = URL(fileURLWithPath: configuration.executable)
        child.arguments = configuration.arguments
        var environment = configuration.environment
        if environment["TMPDIR"] == nil, let tmpDir = validatedShortTmpDir() {
            environment["TMPDIR"] = tmpDir
        }
        child.environment = environment
        let stdin = Pipe(), stdout = Pipe(), stderrPipe = Pipe()
        child.standardInput = stdin
        child.standardOutput = stdout
        child.standardError = stderrPipe
        return BridgeChildSession(
            process: child,
            input: stdin.fileHandleForWriting,
            output: stdout.fileHandleForReading,
            stderr: stderrPipe.fileHandleForReading,
            configuration: configuration,
            generation: generation
        )
    }

    private func abortUnstartedSession(_ newSession: BridgeChildSession, endIO: Bool) {
        if endIO { newSession.endIO() }
        newSession.observeExit()
        newSession.requestCleanup()
        _ = newSession.waitForRetirement(timeout: 1)
    }

    private func startStderrDrainLoop(for newSession: BridgeChildSession) {
        let stderrFd = newSession.stderr.fileDescriptor
        let wakeReadFd = newSession.wakeReadDescriptor
        DispatchQueue.global(qos: .utility).async {
            defer { newSession.endIO() }
            while !newSession.isCleanupRequested {
                do {
                    let chunk = try readIncrementalPipeChunk(
                        fd: stderrFd,
                        maxBytes: 4_096,
                        wakeFd: wakeReadFd,
                        deadline: nil,
                        isCancelled: { newSession.isCleanupRequested }
                    )
                    guard !chunk.isEmpty else { break }
                    newSession.appendStderr(chunk)
                } catch { break }
            }
        }
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let session = try sessionFor(generation)
        try session.beginIO(generation: generation)
        defer { session.endIO() }
        guard session.process.isRunning else { throw BridgeError.notRunning }
        try writeAllToPipe(fd: session.input.fileDescriptor, data: request)
    }

    func readChunk(generation: UUID) throws -> Data {
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        let session = try sessionFor(generation)
        try session.beginIO(generation: generation)
        defer { session.endIO() }
        let chunk = try readIncrementalPipeChunk(
            fd: session.output.fileDescriptor,
            maxBytes: maximumBridgeLineBytes + 1,
            wakeFd: session.wakeReadDescriptor,
            deadline: deadline,
            isCancelled: { session.isCleanupRequested }
        )
        if chunk.isEmpty, session.isCleanupRequested {
            throw BridgeError.staleOperation
        }
        return chunk
    }

    func interruptAndWait(timeout: TimeInterval, generation expectedGeneration: UUID?) -> Bool {
        lock.lock(); let current = session; lock.unlock()
        guard let expectedGeneration else { return false }
        guard let session = current else {
            lock.lock(); defer { lock.unlock() }
            return retiredGenerations.contains(expectedGeneration)
        }
        guard session.generation == expectedGeneration else { return false }
        if !session.hasExited {
            if session.process.isRunning { session.process.terminate() }
            guard session.waitForExit(timeout: timeout) else { return false }
        }
        session.requestCleanup()
        guard session.waitForRetirement(timeout: timeout) else { return false }
        retireSessionIfCurrent(session)
        return session.isRetired
    }

    func cleanupAfterExit(generation expectedGeneration: UUID?) -> Bool {
        lock.lock(); let current = session; lock.unlock()
        guard let expectedGeneration else { return false }
        guard let session = current else {
            lock.lock(); defer { lock.unlock() }
            return retiredGenerations.contains(expectedGeneration)
        }
        guard session.generation == expectedGeneration else { return false }
        guard session.hasExited else { return false }
        session.requestCleanup()
        guard session.waitForRetirement(timeout: 5) else { return false }
        retireSessionIfCurrent(session)
        return session.isRetired
    }

    private func sessionFor(_ generation: UUID) throws -> BridgeChildSession {
        guard let session = sessionForOptional(generation) else { throw BridgeError.staleOperation }
        return session
    }

    private func sessionForOptional(_ generation: UUID) -> BridgeChildSession? {
        lock.lock(); defer { lock.unlock() }
        guard session?.generation == generation else { return nil }
        return session
    }

    private func retireSessionIfCurrent(_ retiring: BridgeChildSession) {
        guard retiring.isRetired else { return }
        lock.lock()
        if session?.generation == retiring.generation {
            let tail = retiring.stderrTail()
            if !tail.isEmpty { recordedStderrTail = tail }
            session = nil
            retiredGenerations.insert(retiring.generation)
        }
        lock.unlock()
    }
}
