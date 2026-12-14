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

/// Reads a single available pipe chunk. `FileHandle.read(upToCount:)` may wait for the
/// requested count or EOF on Darwin, so process pipes use poll + one POSIX read instead.
private func readIncrementalPipeChunk(fd: Int32, maxBytes: Int) throws -> Data {
    guard fd >= 0, maxBytes > 0 else {
        throw BridgeError.transportUncertain("pipe_invalid_descriptor_or_size")
    }

    while true {
        var descriptor = pollfd(
            fd: fd,
            events: Int16(POLLIN | POLLHUP | POLLERR),
            revents: 0
        )
        let pollResult = Darwin.poll(&descriptor, 1, -1)
        if pollResult < 0 {
            if errno == EINTR { continue }
            throw BridgeError.transportUncertain("pipe_poll_errno_\(errno)")
        }
        guard pollResult > 0 else { continue }
        if descriptor.revents & Int16(POLLNVAL) != 0 {
            throw BridgeError.transportUncertain("pipe_poll_nval")
        }

        var bytes = [UInt8](repeating: 0, count: maxBytes)
        let bytesRead = bytes.withUnsafeMutableBytes { buffer -> Int in
            guard let baseAddress = buffer.baseAddress else { return 0 }
            return Darwin.read(fd, baseAddress, buffer.count)
        }
        if bytesRead > 0 { return Data(bytes.prefix(bytesRead)) }
        if bytesRead == 0 { return Data() }
        if errno == EINTR { continue }
        if errno == EAGAIN || errno == EWOULDBLOCK {
            if descriptor.revents & Int16(POLLERR) != 0 {
                throw BridgeError.transportUncertain("pipe_poll_error_without_data")
            }
            if descriptor.revents & Int16(POLLHUP) != 0 { return Data() }
            continue
        }
        throw BridgeError.transportUncertain("pipe_read_errno_\(errno)")
    }
}

protocol BridgeChildController: AnyObject {
    var isRunning: Bool { get }
    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID
    func writeRequest(_ request: Data, generation: UUID) throws
    func readChunk(generation: UUID) throws -> Data
    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool
    @discardableResult func cleanupAfterExit(generation: UUID?) -> Bool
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
    private var exitObserved = false
    private var ioInFlight = 0
    private var cleanupRequested = false
    private var retiring = false
    private var resourcesRetired = false
    private var retirementFailed = false

    init(process: Process, input: FileHandle, output: FileHandle, stderr: FileHandle,
         configuration: BridgeLaunchConfiguration, generation: UUID) {
        self.process = process
        self.input = input
        self.output = output
        self.stderr = stderr
        self.configuration = configuration
        self.generation = generation
        exitLatch.enter()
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
        child.environment = configuration.environment
        let stdin = Pipe(), stdout = Pipe(), stderrPipe = Pipe()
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
        try newSession.beginIO(generation: generation)
        child.terminationHandler = { [weak newSession] _ in newSession?.observeExit() }
        lock.lock()
        guard session == nil else { lock.unlock(); throw BridgeError.lifecycleUnresolved }
        session = newSession
        lock.unlock()
        do {
            try child.run()
        } catch {
            newSession.endIO()
            newSession.observeExit()
            newSession.requestCleanup()
            _ = newSession.waitForRetirement(timeout: 1)
            retireSessionIfCurrent(newSession)
            throw error
        }
        let stderrFd = stderrPipe.fileHandleForReading.fileDescriptor
        DispatchQueue.global(qos: .utility).async {
            defer { newSession.endIO() }
            while true {
                do {
                    let chunk = try readIncrementalPipeChunk(fd: stderrFd, maxBytes: 4_096)
                    guard !chunk.isEmpty else { break }
                } catch { break }
            }
        }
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
        return try readIncrementalPipeChunk(
            fd: session.output.fileDescriptor,
            maxBytes: maximumBridgeLineBytes + 1
        )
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
            session = nil
            retiredGenerations.insert(retiring.generation)
        }
        lock.unlock()
    }
}
