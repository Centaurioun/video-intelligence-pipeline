import Foundation
import Darwin

// MARK: - Transport Abstraction & Framing

enum BridgeReadChunk: Equatable, Sendable {
    case data(Data)
    case eof
    case interrupted
    case timedOut
}

enum BridgeRetirementOutcome: Equatable, Sendable {
    case retired(exitStatus: Int32?, reason: Int?)
    case unresolved
}

protocol BridgeChildSession: AnyObject, Sendable {
    var generationID: BridgeGenerationID { get }
    var configuration: BridgeLaunchConfiguration { get }
    var isRunning: Bool { get }
    var processIdentifier: Int32? { get }

    func writeAll(_ data: Data) throws
    func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk
    func interruptIO()
    func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome
    func closeHandlesAfterUnwind()
}

typealias BridgeExitObserver = @Sendable (BridgeGenerationID, Int32, Process.TerminationReason) -> Void

protocol BridgeSessionFactory: Sendable {
    func launch(
        generationID: BridgeGenerationID,
        configuration: BridgeLaunchConfiguration,
        onExit: @escaping BridgeExitObserver
    ) throws -> any BridgeChildSession
}

/// Strictly frames a single LF-terminated NDJSON response from incremental reads.
/// Preserves exact received bytes (no silent trimming, stripping, or mutation).
enum BridgeLineFramer {
    static func readSingleResponseLine(
        from session: any BridgeChildSession,
        maxLineBytes: Int = maximumBridgeLineBytes,
        readTimeout: TimeInterval = 30.0
    ) throws -> Data {
        var buffer = Data()
        let deadline = Date().addingTimeInterval(readTimeout)

        while true {
            let remainingTime = deadline.timeIntervalSinceNow
            if remainingTime <= 0 {
                throw BridgeError.postWriteTransportUncertain(detail: "read_deadline_exceeded")
            }
            let remainingBudget = max(1, (maxLineBytes + 1) - buffer.count)
            let chunk: BridgeReadChunk
            do {
                chunk = try session.readChunk(maxBytes: remainingBudget, timeout: remainingTime)
            } catch let error as BridgeError {
                throw error
            } catch {
                throw BridgeError.postWriteTransportUncertain(detail: "read_io_error:\(error.localizedDescription)")
            }

            switch chunk {
            case .interrupted:
                throw BridgeError.postWriteTransportUncertain(detail: "read_interrupted")
            case .timedOut:
                throw BridgeError.postWriteTransportUncertain(detail: "read_timed_out")
            case .eof:
                if buffer.isEmpty {
                    throw BridgeError.processExited
                }
                throw BridgeError.protocolViolation(.missingNewline)
            case .data(let bytes):
                guard !bytes.isEmpty else {
                    if buffer.isEmpty {
                        throw BridgeError.processExited
                    }
                    throw BridgeError.protocolViolation(.missingNewline)
                }
                buffer.append(bytes)
                if let newlineIndex = buffer.firstIndex(of: 0x0a) {
                    let frameLengthInclusive = newlineIndex + 1
                    if frameLengthInclusive > maxLineBytes {
                        throw BridgeError.responseTooLarge
                    }
                    if newlineIndex == 0 {
                        throw BridgeError.protocolViolation(.blankRecord)
                    }
                    let trailingCount = buffer.count - frameLengthInclusive
                    if trailingCount > 0 {
                        throw BridgeError.protocolViolation(.unsolicitedTrailingBytes(count: trailingCount))
                    }
                    return Data(buffer[..<newlineIndex])
                }
                // No newline yet; if we already reached or exceeded maxLineBytes, even a subsequent '\n'
                // would exceed the LF-inclusive limit.
                if buffer.count >= maxLineBytes {
                    throw BridgeError.responseTooLarge
                }
            }
        }
    }
}

// MARK: - Production Darwin Process Transport

/// Production subprocess transport using `Foundation.Process` + POSIX `poll()`/`Darwin.read()`
/// with a dedicated self-pipe wake mechanism so reads return promptly while the child stays alive
/// and unwind cleanly on concurrent shutdown without closing file descriptors under active syscalls.
final class ProcessBridgeSession: BridgeChildSession, @unchecked Sendable {
    let generationID: BridgeGenerationID
    let configuration: BridgeLaunchConfiguration

    private let process: Process
    private let stdinPipe: Pipe
    private let stdoutPipe: Pipe
    private let stderrPipe: Pipe
    private let wakePipe: Pipe

    private let stateLock = NSLock()
    private var stdinClosed = false
    private var handlesClosed = false
    private var interrupted = false
    private var observedExitStatus: Int32?
    private var observedTerminationReason: Process.TerminationReason?
    private let exitSemaphore = DispatchSemaphore(value: 0)
    private var didSignalExit = false

    var isRunning: Bool {
        stateLock.lock()
        let exited = didSignalExit
        stateLock.unlock()
        if exited { return false }
        return process.isRunning
    }

    var processIdentifier: Int32? {
        let pid = process.processIdentifier
        return pid > 0 ? pid : nil
    }

    init(
        generationID: BridgeGenerationID,
        configuration: BridgeLaunchConfiguration,
        onExit: @escaping BridgeExitObserver
    ) throws {
        self.generationID = generationID
        self.configuration = configuration

        let child = Process()
        child.executableURL = URL(fileURLWithPath: configuration.executable)
        child.arguments = configuration.arguments
        child.environment = configuration.environment

        let stdin = Pipe()
        let stdout = Pipe()
        let stderr = Pipe()
        let wake = Pipe()

        child.standardInput = stdin
        child.standardOutput = stdout
        child.standardError = stderr

        self.process = child
        self.stdinPipe = stdin
        self.stdoutPipe = stdout
        self.stderrPipe = stderr
        self.wakePipe = wake

        // Prevent SIGPIPE from terminating the host process when writing to an exited child.
        let stdinWriteFd = stdin.fileHandleForWriting.fileDescriptor
        if stdinWriteFd >= 0 {
            _ = fcntl(stdinWriteFd, F_SETNOSIGPIPE, 1)
        }
        let wakeWriteFd = wake.fileHandleForWriting.fileDescriptor
        if wakeWriteFd >= 0 {
            _ = fcntl(wakeWriteFd, F_SETNOSIGPIPE, 1)
        }

        // Install exactly one termination observer before launching the process.
        child.terminationHandler = { [weak self] terminatedProcess in
            let status = terminatedProcess.terminationStatus
            let reason = terminatedProcess.terminationReason
            if let self {
                self.recordExit(status: status, reason: reason)
            }
            onExit(generationID, status, reason)
        }

        do {
            try child.run()
        } catch {
            child.terminationHandler = nil
            try? stdin.fileHandleForWriting.close()
            try? stdin.fileHandleForReading.close()
            try? stdout.fileHandleForReading.close()
            try? stdout.fileHandleForWriting.close()
            try? stderr.fileHandleForReading.close()
            try? stderr.fileHandleForWriting.close()
            try? wake.fileHandleForReading.close()
            try? wake.fileHandleForWriting.close()
            throw error
        }

        // Close parent-side child ends so EOF propagates promptly when child exits.
        try? stdin.fileHandleForReading.close()
        try? stdout.fileHandleForWriting.close()
        try? stderr.fileHandleForWriting.close()

        // Drain stderr asynchronously so the child never blocks on a full stderr pipe buffer.
        // Exclusive ownership of stderrPipe.fileHandleForReading stays with this drainer so
        // closeHandlesAfterUnwind() never closes an FD while Darwin.read() is using it.
        let stderrFd = stderr.fileHandleForReading.fileDescriptor
        let retainedStderrPipe = stderr
        DispatchQueue.global(qos: .utility).async {
            var discard = [UInt8](repeating: 0, count: 4096)
            while true {
                let n = Darwin.read(stderrFd, &discard, discard.count)
                if n > 0 { continue }
                if n < 0 && errno == EINTR { continue }
                break
            }
            try? retainedStderrPipe.fileHandleForReading.close()
        }
    }

    private func recordExit(status: Int32, reason: Process.TerminationReason) {
        stateLock.lock()
        let shouldSignal = !didSignalExit
        if shouldSignal {
            observedExitStatus = status
            observedTerminationReason = reason
            didSignalExit = true
        }
        stateLock.unlock()
        if shouldSignal {
            exitSemaphore.signal()
            // Do NOT call interruptIO() on child exit: closing the child's stdout write-end
            // wakes poll() with POLLIN/POLLHUP so any buffered response bytes are drained first
            // and clean EOF maps to BridgeError.processExited rather than read_interrupted.
        }
    }

    func writeAll(_ data: Data) throws {
        stateLock.lock()
        let closed = stdinClosed || handlesClosed
        stateLock.unlock()
        guard !closed else {
            // Zero bytes written before detecting closed stdin.
            throw BridgeError.processExited
        }
        let fd = stdinPipe.fileHandleForWriting.fileDescriptor
        guard fd >= 0 else {
            throw BridgeError.postWriteTransportUncertain(detail: "stdin_invalid_fd")
        }

        try data.withUnsafeBytes { rawBuffer in
            guard let base = rawBuffer.baseAddress else { return }
            var totalWritten = 0
            while totalWritten < data.count {
                let written = Darwin.write(fd, base.advanced(by: totalWritten), data.count - totalWritten)
                if written > 0 {
                    totalWritten += written
                    continue
                }
                if written < 0 && errno == EINTR {
                    continue
                }
                let err = errno
                if totalWritten == 0 && (err == EPIPE || err == EBADF) {
                    throw BridgeError.processExited
                }
                throw BridgeError.postWriteTransportUncertain(detail: "write_errno_\(err)_after_\(totalWritten)_bytes")
            }
        }
    }

    func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk {
        stateLock.lock()
        let wasInterrupted = interrupted
        let closed = handlesClosed
        stateLock.unlock()
        if wasInterrupted { return .interrupted }
        if closed { return .eof }

        let stdoutFd = stdoutPipe.fileHandleForReading.fileDescriptor
        let wakeFd = wakePipe.fileHandleForReading.fileDescriptor
        guard stdoutFd >= 0, wakeFd >= 0 else { return .eof }

        let deadline = Date().addingTimeInterval(timeout)
        while true {
            stateLock.lock()
            let isInterruptedNow = interrupted
            stateLock.unlock()
            if isInterruptedNow { return .interrupted }

            let remainingMs = Int32(max(0, min(Int(Int32.max), Int(ceil(deadline.timeIntervalSinceNow * 1000.0)))))
            if remainingMs <= 0 {
                return .timedOut
            }

            var fds = [
                pollfd(fd: stdoutFd, events: Int16(POLLIN), revents: 0),
                pollfd(fd: wakeFd, events: Int16(POLLIN), revents: 0),
            ]
            let ready = Darwin.poll(&fds, nfds_t(fds.count), remainingMs)
            if ready < 0 {
                if errno == EINTR { continue }
                throw BridgeError.postWriteTransportUncertain(detail: "poll_errno_\(errno)")
            }
            if ready == 0 {
                return .timedOut
            }

            // Handle POLLNVAL explicitly to prevent spinning on invalidated descriptors.
            if (fds[0].revents & Int16(POLLNVAL)) != 0 {
                return .eof
            }

            // If stdout has readable bytes (even alongside POLLHUP), read them promptly first.
            if (fds[0].revents & Int16(POLLIN | POLLHUP | POLLERR)) != 0 {
                var buf = [UInt8](repeating: 0, count: max(1, maxBytes))
                while true {
                    let n = Darwin.read(stdoutFd, &buf, buf.count)
                    if n > 0 {
                        return .data(Data(buf[0..<n]))
                    }
                    if n == 0 {
                        return .eof
                    }
                    if errno == EINTR { continue }
                    throw BridgeError.postWriteTransportUncertain(detail: "read_errno_\(errno)")
                }
            }

            // Otherwise check wake pipe (interruption requested or descriptor closed).
            if (fds[1].revents & Int16(POLLIN | POLLHUP | POLLERR | POLLNVAL)) != 0 {
                return .interrupted
            }
        }
    }

    func interruptIO() {
        stateLock.lock()
        let alreadyInterrupted = interrupted
        interrupted = true
        let closed = handlesClosed
        stateLock.unlock()

        if !alreadyInterrupted && !closed {
            let wakeWriteFd = wakePipe.fileHandleForWriting.fileDescriptor
            if wakeWriteFd >= 0 {
                var byte: UInt8 = 1
                _ = Darwin.write(wakeWriteFd, &byte, 1)
            }
        }
    }

    func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome {
        interruptIO()
        closeStdinIfOpen()

        stateLock.lock()
        let alreadyExited = didSignalExit
        let existingStatus = observedExitStatus
        let existingReason = observedTerminationReason
        stateLock.unlock()

        if alreadyExited {
            return .retired(exitStatus: existingStatus, reason: existingReason?.rawValue)
        }

        if process.isRunning {
            process.terminate() // SIGTERM only; never SIGKILL or process-group kill.
        }

        let waitResult = exitSemaphore.wait(timeout: .now() + max(0.0, timeout))
        if waitResult == .success {
            // Re-signal so any subsequent observer never deadlocks.
            exitSemaphore.signal()
            stateLock.lock()
            let status = observedExitStatus
            let reason = observedTerminationReason
            stateLock.unlock()
            return .retired(exitStatus: status, reason: reason?.rawValue)
        }

        // Timeout does NOT establish exit or retirement.
        return .unresolved
    }

    func closeHandlesAfterUnwind() {
        closeStdinIfOpen()
        stateLock.lock()
        let shouldClose = !handlesClosed
        handlesClosed = true
        stateLock.unlock()
        guard shouldClose else { return }

        try? stdoutPipe.fileHandleForReading.close()
        // stderrPipe.fileHandleForReading is closed exclusively by the stderr drainer on EOF.
        try? wakePipe.fileHandleForReading.close()
        try? wakePipe.fileHandleForWriting.close()
    }

    private func closeStdinIfOpen() {
        stateLock.lock()
        let shouldClose = !stdinClosed
        stdinClosed = true
        stateLock.unlock()
        if shouldClose {
            try? stdinPipe.fileHandleForWriting.close()
        }
    }
}

struct ProcessBridgeSessionFactory: BridgeSessionFactory {
    func launch(
        generationID: BridgeGenerationID,
        configuration: BridgeLaunchConfiguration,
        onExit: @escaping BridgeExitObserver
    ) throws -> any BridgeChildSession {
        try ProcessBridgeSession(
            generationID: generationID,
            configuration: configuration,
            onExit: onExit
        )
    }
}
