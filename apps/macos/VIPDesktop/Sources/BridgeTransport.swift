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

func configureNonBlockingPipeDescriptor(_ fd: Int32) throws {
    guard fd >= 0 else {
        throw BridgeError.transportUncertain("pipe_invalid_descriptor")
    }
    let flags = Darwin.fcntl(fd, F_GETFL)
    guard flags >= 0 else {
        throw BridgeError.transportUncertain("pipe_fcntl_getfl_errno_\(errno)")
    }
    if (flags & O_NONBLOCK) == 0 {
        guard Darwin.fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0 else {
            throw BridgeError.transportUncertain("pipe_fcntl_setfl_errno_\(errno)")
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
    func readChunk(generation: UUID, deadline: DispatchTime) throws -> Data
    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool
    @discardableResult func cleanupAfterExit(generation: UUID?) -> Bool
}

extension BridgeChildController {
    func readChunk(generation: UUID, deadline: DispatchTime) throws -> Data {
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

    private let maximumStdoutBufferBytes: Int
    private let ioQueue: DispatchQueue
    private let condition = NSCondition()
    private let exitLatch = DispatchGroup()
    private var exitObserved = false
    private var ioInFlight = 0
    private var cleanupRequested = false
    private var retiring = false
    private var resourcesRetired = false
    private let stderrBuffer = BridgeStderrRingBuffer()
    private var retirementFailed = false

    private var stdoutSource: DispatchSourceRead?
    private var stderrSource: DispatchSourceRead?
    private var stdoutSourceSuspended = false
    private var stdoutSourceCancelRequested = false
    private var stderrSourceCancelRequested = false
    private var activeReadSources = 0

    private var stdoutChunks: [Data] = []
    private var stdoutBufferedBytes = 0
    private var stdoutEOF = false
    private var stdoutError: Error?

    init(
        process: Process,
        input: FileHandle,
        output: FileHandle,
        stderr: FileHandle,
        configuration: BridgeLaunchConfiguration,
        generation: UUID,
        maximumStdoutBufferBytes: Int = maximumBridgeLineBytes + 1
    ) {
        self.process = process
        self.input = input
        self.output = output
        self.stderr = stderr
        self.configuration = configuration
        self.generation = generation
        self.maximumStdoutBufferBytes = max(1, maximumStdoutBufferBytes)
        self.ioQueue = DispatchQueue(
            label: "vip.bridge.session.io.\(generation.uuidString)",
            qos: .userInitiated
        )
        exitLatch.enter()
    }

    deinit {
        if let source = stdoutSource {
            if stdoutSourceSuspended {
                stdoutSourceSuspended = false
                source.resume()
            }
            if !stdoutSourceCancelRequested {
                stdoutSourceCancelRequested = true
                source.cancel()
            }
        }
        if let source = stderrSource, !stderrSourceCancelRequested {
            stderrSourceCancelRequested = true
            source.cancel()
        }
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

    var isStdoutSourceSuspended: Bool {
        condition.lock(); defer { condition.unlock() }
        return stdoutSourceSuspended
    }

    var activeReadSourceCount: Int {
        condition.lock(); defer { condition.unlock() }
        return activeReadSources
    }

    var bufferedStdoutByteCount: Int {
        condition.lock(); defer { condition.unlock() }
        return stdoutBufferedBytes
    }

    func appendStderr(_ data: Data) {
        stderrBuffer.append(data)
    }

    func stderrTail() -> String {
        stderrBuffer.redactedTail()
    }

    func startReadSources() {
        condition.lock()
        guard !cleanupRequested, !resourcesRetired, !retiring,
              stdoutSource == nil, stderrSource == nil else {
            condition.unlock()
            return
        }

        let stdoutMonitor = DispatchSource.makeReadSource(
            fileDescriptor: self.output.fileDescriptor,
            queue: ioQueue
        )
        let stderrMonitor = DispatchSource.makeReadSource(
            fileDescriptor: self.stderr.fileDescriptor,
            queue: ioQueue
        )
        stdoutMonitor.setEventHandler { [weak self] in
            self?.handleStdoutReadable()
        }
        stdoutMonitor.setCancelHandler { [weak self] in
            self?.handleStdoutSourceCancelled()
        }
        stderrMonitor.setEventHandler { [weak self] in
            self?.handleStderrReadable()
        }
        stderrMonitor.setCancelHandler { [weak self] in
            self?.handleStderrSourceCancelled()
        }

        stdoutSource = stdoutMonitor
        stderrSource = stderrMonitor
        stdoutSourceSuspended = false
        stdoutSourceCancelRequested = false
        stderrSourceCancelRequested = false
        activeReadSources = 2
        let alreadyExited = exitObserved

        stdoutMonitor.resume()
        stderrMonitor.resume()
        condition.unlock()

        if alreadyExited {
            ioQueue.async { [weak self] in
                self?.drainAndCancelReadSources()
            }
        }
    }

    private enum StdoutReadStep {
        case chunk(Data)
        case eof
        case wait
    }

    private enum NonBlockingReadResult {
        case data(Data)
        case eof
        case interrupted
        case wouldBlock
        case error(Int32)
    }

    func readStdoutChunk(deadline: DispatchTime?) throws -> Data {
        condition.lock()
        defer { condition.unlock() }

        while true {
            switch try nextStdoutReadStepLocked() {
            case .chunk(let chunk):
                return chunk
            case .eof:
                return Data()
            case .wait:
                try waitForStdoutEventLocked(deadline: deadline)
            }
        }
    }

    private func nextStdoutReadStepLocked() throws -> StdoutReadStep {
        if let error = stdoutError { throw error }
        if cleanupRequested { return .eof }
        if let chunk = dequeueStdoutChunkLocked() { return .chunk(chunk) }
        return stdoutEOF ? .eof : .wait
    }

    private func dequeueStdoutChunkLocked() -> Data? {
        guard !stdoutChunks.isEmpty else { return nil }
        let chunk = stdoutChunks.removeFirst()
        stdoutBufferedBytes -= chunk.count
        resumeStdoutSourceIfNeededLocked()
        return chunk
    }

    private func resumeStdoutSourceIfNeededLocked() {
        guard stdoutSourceSuspended, stdoutBufferedBytes < maximumStdoutBufferBytes else { return }
        guard !stdoutSourceCancelRequested, !cleanupRequested else { return }
        guard let source = stdoutSource else { return }
        stdoutSourceSuspended = false
        source.resume()
    }

    private func waitForStdoutEventLocked(deadline: DispatchTime?) throws {
        guard let deadline, deadline != .distantFuture else {
            condition.wait()
            return
        }
        let now = DispatchTime.now()
        guard now < deadline else {
            throw BridgeError.transportUncertain("pipe_read_timeout")
        }
        let remainingNanoseconds = deadline.uptimeNanoseconds - now.uptimeNanoseconds
        let remainingSeconds = TimeInterval(remainingNanoseconds) / 1_000_000_000
        _ = condition.wait(until: Date(timeIntervalSinceNow: remainingSeconds))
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
        let hasActiveSources = activeReadSources > 0
        let shouldRetire = beginRetirementIfReadyLocked()
        condition.broadcast()
        condition.unlock()
        exitLatch.leave()
        if hasActiveSources {
            ioQueue.async { [weak self] in
                self?.drainAndCancelReadSources()
            }
        }
        if shouldRetire { retireHandles() }
    }

    func waitForExit(timeout: TimeInterval) -> Bool {
        exitLatch.wait(timeout: .now() + timeout) == .success
    }

    func requestCleanup() {
        condition.lock()
        cleanupRequested = true
        let sourcesToCancel = prepareAllSourceCancelsLocked()
        let shouldRetire = beginRetirementIfReadyLocked()
        condition.broadcast()
        condition.unlock()
        for source in sourcesToCancel {
            source.cancel()
        }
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

    private func handleStdoutReadable() {
        let stdoutFd = output.fileDescriptor
        guard stdoutFd >= 0 else {
            recordStdoutFatalError(BridgeError.transportUncertain("pipe_invalid_descriptor"))
            return
        }

        while let readLength = nextStdoutReadCapacity() {
            let result = readNonBlockingChunk(fd: stdoutFd, maxLength: readLength)
            if !processStdoutReadResult(result) { return }
        }
    }

    private var isStdoutReadStoppedLocked: Bool {
        if cleanupRequested || stdoutSourceCancelRequested { return true }
        return stdoutEOF || stdoutError != nil
    }

    private func suspendStdoutSourceLocked() {
        guard !stdoutSourceSuspended, !stdoutSourceCancelRequested else { return }
        guard let source = stdoutSource else { return }
        stdoutSourceSuspended = true
        source.suspend()
    }

    private func nextStdoutReadCapacity() -> Int? {
        condition.lock()
        defer { condition.unlock() }
        guard !isStdoutReadStoppedLocked else { return nil }
        let availableSpace = maximumStdoutBufferBytes - stdoutBufferedBytes
        guard availableSpace > 0 else {
            suspendStdoutSourceLocked()
            return nil
        }
        return min(availableSpace, 16_384)
    }

    private func readNonBlockingChunk(fd: Int32, maxLength: Int) -> NonBlockingReadResult {
        var bytes = [UInt8](repeating: 0, count: maxLength)
        let bytesRead = bytes.withUnsafeMutableBytes { rawBuffer -> Int in
            guard let baseAddress = rawBuffer.baseAddress else { return 0 }
            return Darwin.read(fd, baseAddress, rawBuffer.count)
        }
        if bytesRead > 0 { return .data(Data(bytes.prefix(bytesRead))) }
        if bytesRead == 0 { return .eof }
        return Self.classifyNonBlockingReadError(errno)
    }

    private static func classifyNonBlockingReadError(_ err: Int32) -> NonBlockingReadResult {
        if err == EINTR { return .interrupted }
        if err == EAGAIN || err == EWOULDBLOCK { return .wouldBlock }
        return .error(err)
    }

    private func processStdoutReadResult(_ result: NonBlockingReadResult) -> Bool {
        switch result {
        case .data(let chunk):
            recordStdoutChunk(chunk)
            return true
        case .eof:
            handleStdoutEOF()
            return false
        case .interrupted:
            return true
        case .wouldBlock:
            return false
        case .error(let err):
            recordStdoutFatalError(BridgeError.transportUncertain("pipe_read_errno_\(err)"))
            return false
        }
    }

    private func recordStdoutChunk(_ chunk: Data) {
        condition.lock()
        stdoutChunks.append(chunk)
        stdoutBufferedBytes += chunk.count
        condition.broadcast()
        condition.unlock()
    }

    private func handleStdoutEOF() {
        condition.lock()
        stdoutEOF = true
        let sourceToCancel = prepareStdoutCancelLocked()
        condition.broadcast()
        condition.unlock()
        sourceToCancel?.cancel()
    }

    private func recordStdoutFatalError(_ error: Error) {
        condition.lock()
        if stdoutError == nil {
            stdoutError = error
        }
        stdoutEOF = true
        let sourceToCancel = prepareStdoutCancelLocked()
        condition.broadcast()
        condition.unlock()
        sourceToCancel?.cancel()
    }

    private func handleStderrReadable() {
        let stderrFd = stderr.fileDescriptor
        guard stderrFd >= 0 else {
            cancelStderrSource()
            return
        }

        var bytes = [UInt8](repeating: 0, count: 4_096)
        while true {
            condition.lock()
            let shouldStop = cleanupRequested || stderrSourceCancelRequested
            condition.unlock()
            if shouldStop { return }

            let bytesRead = bytes.withUnsafeMutableBytes { rawBuffer -> Int in
                guard let baseAddress = rawBuffer.baseAddress else { return 0 }
                return Darwin.read(stderrFd, baseAddress, rawBuffer.count)
            }
            if bytesRead > 0 {
                appendStderr(Data(bytes.prefix(bytesRead)))
                continue
            }
            if bytesRead == 0 {
                cancelStderrSource()
                return
            }
            let err = errno
            if err == EINTR { continue }
            if err == EAGAIN || err == EWOULDBLOCK { return }
            cancelStderrSource()
            return
        }
    }

    private func cancelStderrSource() {
        condition.lock()
        let sourceToCancel = prepareStderrCancelLocked()
        condition.unlock()
        sourceToCancel?.cancel()
    }

    private func drainAndCancelReadSources() {
        handleStdoutReadable()
        handleStderrReadable()
        condition.lock()
        let sourcesToCancel = prepareAllSourceCancelsLocked()
        condition.unlock()
        for source in sourcesToCancel {
            source.cancel()
        }
    }

    private func prepareStdoutCancelLocked() -> DispatchSourceRead? {
        guard !stdoutSourceCancelRequested, let source = stdoutSource else { return nil }
        stdoutSourceCancelRequested = true
        if stdoutSourceSuspended {
            stdoutSourceSuspended = false
            source.resume()
        }
        return source
    }

    private func prepareStderrCancelLocked() -> DispatchSourceRead? {
        guard !stderrSourceCancelRequested, let source = stderrSource else { return nil }
        stderrSourceCancelRequested = true
        return source
    }

    private func prepareAllSourceCancelsLocked() -> [DispatchSourceRead] {
        var sources: [DispatchSourceRead] = []
        if let stdout = prepareStdoutCancelLocked() { sources.append(stdout) }
        if let stderr = prepareStderrCancelLocked() { sources.append(stderr) }
        return sources
    }

    private func handleStdoutSourceCancelled() {
        condition.lock()
        stdoutSource = nil
        stdoutSourceSuspended = false
        stdoutEOF = true
        activeReadSources -= 1
        let shouldRetire = beginRetirementIfReadyLocked()
        condition.broadcast()
        condition.unlock()
        if shouldRetire { retireHandles() }
    }

    private func handleStderrSourceCancelled() {
        condition.lock()
        stderrSource = nil
        activeReadSources -= 1
        let shouldRetire = beginRetirementIfReadyLocked()
        condition.broadcast()
        condition.unlock()
        if shouldRetire { retireHandles() }
    }

    private func beginRetirementIfReadyLocked() -> Bool {
        guard cleanupRequested, exitObserved, ioInFlight == 0, activeReadSources == 0,
              !retiring, !resourcesRetired else { return false }
        retiring = true
        return true
    }

    private func retireHandles() {
        var closeFailed = false
        for handle in [input, output, stderr] {
            do { try handle.close() }
            catch { closeFailed = true }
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

        let child = Process()
        child.executableURL = URL(fileURLWithPath: configuration.executable)
        child.arguments = configuration.arguments
        var environment = configuration.environment
        if environment["TMPDIR"] == nil, let tmpDir = validatedShortTmpDir() {
            environment["TMPDIR"] = tmpDir
        }
        child.environment = environment
        let stdin = Pipe(), stdout = Pipe(), stderrPipe = Pipe()
        try configureNonBlockingPipeDescriptor(stdout.fileHandleForReading.fileDescriptor)
        try configureNonBlockingPipeDescriptor(stderrPipe.fileHandleForReading.fileDescriptor)
        child.standardInput = stdin
        child.standardOutput = stdout
        child.standardError = stderrPipe
        let newSession = BridgeChildSession(
            process: child,
            input: stdin.fileHandleForWriting,
            output: stdout.fileHandleForReading,
            stderr: stderrPipe.fileHandleForReading,
            configuration: configuration,
            generation: generation
        )
        child.terminationHandler = { [weak newSession] _ in newSession?.observeExit() }
        lock.lock()
        guard session == nil else { lock.unlock(); throw BridgeError.lifecycleUnresolved }
        session = newSession
        lock.unlock()
        do {
            try child.run()
        } catch {
            newSession.observeExit()
            newSession.requestCleanup()
            _ = newSession.waitForRetirement(timeout: 1)
            retireSessionIfCurrent(newSession)
            throw error
        }
        newSession.startReadSources()
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let session = try sessionFor(generation)
        try session.beginIO(generation: generation)
        defer { session.endIO() }
        guard session.process.isRunning else { throw BridgeError.notRunning }
        try writeAllToPipe(fd: session.input.fileDescriptor, data: request)
    }

    func readChunk(generation: UUID) throws -> Data {
        let session = try sessionFor(generation)
        try session.beginIO(generation: generation)
        defer { session.endIO() }
        return try session.readStdoutChunk(deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime) throws -> Data {
        let session = try sessionFor(generation)
        try session.beginIO(generation: generation)
        defer { session.endIO() }
        return try session.readStdoutChunk(deadline: deadline)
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
