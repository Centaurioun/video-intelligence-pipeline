import Foundation
import Darwin

public enum HarnessError: Error, Equatable {
    case invalidDuration
    case invalidCommand
    case exhaustedBudget
    case unsafePath
    case existingPath
    case consumedAttempt
    case invalidDeadlineContract
    case writeFailure(Int32)
    case incompleteMarker(Int)
}

public struct DurationBudget: Equatable {
    public let nanoseconds: UInt64

    public init(nanoseconds: UInt64) throws {
        guard nanoseconds > 0 else { throw HarnessError.invalidDuration }
        self.nanoseconds = nanoseconds
    }

    public init(argument: String) throws {
        guard argument.range(of: #"^(?:0\.[0-9]{1,9}|[1-9][0-9]*(?:\.[0-9]{1,9})?)s$"#, options: .regularExpression) != nil else {
            throw HarnessError.invalidDuration
        }
        let number = String(argument.dropLast())
        let parts = number.split(separator: ".", omittingEmptySubsequences: false)
        guard let whole = UInt64(parts[0]), whole <= UInt64.max / 1_000_000_000 else {
            throw HarnessError.invalidDuration
        }
        var value = whole * 1_000_000_000
        if parts.count == 2 {
            let fractionText = String(parts[1]).padding(toLength: 9, withPad: "0", startingAt: 0)
            guard let fraction = UInt64(fractionText), value <= UInt64.max - fraction else {
                throw HarnessError.invalidDuration
            }
            value += fraction
        }
        try self.init(nanoseconds: value)
    }

    public var argument: String {
        let seconds = nanoseconds / 1_000_000_000
        let fraction = nanoseconds % 1_000_000_000
        guard fraction != 0 else { return "\(seconds)s" }
        var digits = String(format: "%09llu", fraction)
        while digits.last == "0" { digits.removeLast() }
        return "\(seconds).\(digits)s"
    }
}

public struct HarnessCommand: Equatable {
    public let executable: String
    public let arguments: [String]
    public let localBudget: DurationBudget

    public init(executable: String, arguments: [String], localBudget: DurationBudget) throws {
        guard executable.hasPrefix("/"), !executable.contains("\0"), !arguments.contains(where: { $0.contains("\0") }) else {
            throw HarnessError.invalidCommand
        }
        self.executable = executable
        self.arguments = arguments
        self.localBudget = localBudget
    }
}

public struct DeadlineContract {
    public let globalDeadline: UInt64
    public let phaseDeadline: UInt64
    public let stopReapReserve: UInt64
    public let evidenceDeadline: UInt64
    public let detachDeadline: UInt64

    public init(globalDeadline: UInt64, phaseDeadline: UInt64, stopReapReserve: UInt64, evidenceDeadline: UInt64, detachDeadline: UInt64) {
        self.globalDeadline = globalDeadline
        self.phaseDeadline = phaseDeadline
        self.stopReapReserve = stopReapReserve
        self.evidenceDeadline = evidenceDeadline
        self.detachDeadline = detachDeadline
    }

    public var isValid: Bool {
        globalDeadline > stopReapReserve &&
        phaseDeadline <= globalDeadline &&
        evidenceDeadline >= globalDeadline &&
        detachDeadline >= evidenceDeadline
    }

    public func operationBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard isValid, now < phaseDeadline else { return nil }
        let operationalDeadline = globalDeadline - stopReapReserve
        guard now < operationalDeadline else { return nil }
        let remaining = min(phaseDeadline - now, operationalDeadline - now, localBudget.nanoseconds)
        return try? DurationBudget(nanoseconds: remaining)
    }

    public func evidenceBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard isValid, now < evidenceDeadline else { return nil }
        return try? DurationBudget(nanoseconds: min(evidenceDeadline - now, localBudget.nanoseconds))
    }

    public func detachBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard isValid, now < detachDeadline else { return nil }
        return try? DurationBudget(nanoseconds: min(detachDeadline - now, localBudget.nanoseconds))
    }
}

public struct ProcessInvocation: Equatable {
    public let executable: String
    public let arguments: [String]
    public let timeout: DurationBudget

    public init(executable: String, arguments: [String], timeout: DurationBudget) throws {
        guard executable.hasPrefix("/"), !executable.contains("\0"), !arguments.contains(where: { $0.contains("\0") }) else {
            throw HarnessError.invalidCommand
        }
        self.executable = executable
        self.arguments = arguments
        self.timeout = timeout
    }
}

public enum DescendantObservation: Equatable {
    case notObserved
    case observedRunning
    case observedExited
}

public struct LifecycleObservation: Equatable {
    public let launchRequested: Bool
    public let launchObserved: Bool
    public let terminationRequested: Bool
    public let terminationObserved: Bool
    public let exitStatus: Int32?
    public let directChildReaped: Bool
    public let descendant: DescendantObservation

    public init(launchRequested: Bool, launchObserved: Bool, terminationRequested: Bool, terminationObserved: Bool, exitStatus: Int32?, directChildReaped: Bool, descendant: DescendantObservation = .notObserved) {
        self.launchRequested = launchRequested
        self.launchObserved = launchObserved
        self.terminationRequested = terminationRequested
        self.terminationObserved = terminationObserved
        self.exitStatus = exitStatus
        self.directChildReaped = directChildReaped
        self.descendant = descendant
    }

    public var succeeded: Bool { launchObserved && directChildReaped && exitStatus == 0 && !terminationRequested }
}

public protocol MonotonicClock {
    var now: UInt64 { get }
}

public protocol CommandExecutor {
    func run(_ invocation: ProcessInvocation) -> LifecycleObservation
}

public struct SystemMonotonicClock: MonotonicClock {
    public init() {}
    public var now: UInt64 { DispatchTime.now().uptimeNanoseconds }
}

public struct InertProcessLimits {
    public let maximumRuntime: DurationBudget
    public let terminationGrace: DurationBudget
    public let reapGrace: DurationBudget
    public let pollIntervalNanoseconds: UInt64

    public init(maximumRuntime: DurationBudget = try! DurationBudget(argument: "10s"),
                terminationGrace: DurationBudget = try! DurationBudget(argument: "5s"),
                reapGrace: DurationBudget = try! DurationBudget(argument: "10s"),
                pollIntervalNanoseconds: UInt64 = 5_000_000) throws {
        guard pollIntervalNanoseconds > 0,
              pollIntervalNanoseconds <= 100_000_000,
              maximumRuntime.nanoseconds <= 30_000_000_000,
              terminationGrace.nanoseconds <= 5_000_000_000,
              reapGrace.nanoseconds <= 10_000_000_000 else { throw HarnessError.invalidDeadlineContract }
        self.maximumRuntime = maximumRuntime
        self.terminationGrace = terminationGrace
        self.reapGrace = reapGrace
        self.pollIntervalNanoseconds = pollIntervalNanoseconds
    }
}

public enum InertProcessCompletion: Equatable {
    case exited(Int32)
    case timedOut(Int32?)
    case failedToLaunch
    case notReaped
    case rejectedExecutable
}

public struct InertProcessRecord: Equatable {
    public let invocation: ProcessInvocation
    public let lifecycle: LifecycleObservation
    public let monotonicStart: UInt64
    public let monotonicCompletion: UInt64
    public let completion: InertProcessCompletion
    public let standardOutput: Data
    public let effectiveTimeout: DurationBudget
}

/// Runs only an explicitly allowlisted inert executable; it has no shell or PATH dispatch.
public final class InertProcessExecutor: CommandExecutor {
    private let allowedExecutables: Set<String>
    private let clock = SystemMonotonicClock()
    private let limits: InertProcessLimits

    public init(allowedExecutables: Set<String>, limits: InertProcessLimits = try! InertProcessLimits()) {
        self.allowedExecutables = allowedExecutables
        self.limits = limits
    }

    public func run(_ invocation: ProcessInvocation) -> LifecycleObservation {
        execute(invocation).lifecycle
    }

    public func execute(_ invocation: ProcessInvocation) -> InertProcessRecord {
        let start = clock.now
        guard allowedExecutables.contains(invocation.executable), isRegularExecutable(invocation.executable) else {
            return record(invocation, start: start, completion: .rejectedExecutable, lifecycle: LifecycleObservation(launchRequested: false, launchObserved: false, terminationRequested: false, terminationObserved: false, exitStatus: nil, directChildReaped: false), output: Data(), effectiveTimeout: invocation.timeout)
        }
        let runtime = min(invocation.timeout.nanoseconds, limits.maximumRuntime.nanoseconds)
        let (deadline, overflow) = start.addingReportingOverflow(runtime)
        guard !overflow else {
            return record(invocation, start: start, completion: .failedToLaunch, lifecycle: LifecycleObservation(launchRequested: false, launchObserved: false, terminationRequested: false, terminationObserved: false, exitStatus: nil, directChildReaped: false), output: Data(), effectiveTimeout: invocation.timeout)
        }

        let process = Process()
        process.executableURL = URL(fileURLWithPath: invocation.executable)
        process.arguments = invocation.arguments
        process.environment = ["PATH": "/usr/bin:/bin"]
        let outputPipe = Pipe()
        process.standardOutput = outputPipe
        process.standardError = outputPipe
        do {
            try process.run()
        } catch {
            outputPipe.fileHandleForReading.closeFile()
            outputPipe.fileHandleForWriting.closeFile()
            return record(invocation, start: start, completion: .failedToLaunch, lifecycle: LifecycleObservation(launchRequested: true, launchObserved: false, terminationRequested: false, terminationObserved: false, exitStatus: nil, directChildReaped: false), output: Data(), effectiveTimeout: invocation.timeout)
        }

        var terminationRequested = false
        var terminationObserved = false
        while process.isRunning && clock.now < deadline { pause() }
        let runtimeExpired = clock.now >= deadline
        if process.isRunning && runtimeExpired {
            terminationRequested = true
            process.terminate()
            let termDeadline = add(clock.now, limits.terminationGrace.nanoseconds)
            while process.isRunning && clock.now < termDeadline { pause() }
            if process.isRunning {
                _ = Darwin.kill(process.processIdentifier, SIGKILL)
                let reapDeadline = add(clock.now, limits.reapGrace.nanoseconds)
                while process.isRunning && clock.now < reapDeadline { pause() }
            }
            terminationObserved = !process.isRunning
        }

        let reaped = !process.isRunning
        if reaped { process.waitUntilExit() }
        let status: Int32? = reaped ? process.terminationStatus : nil
        let processCompletionTime = clock.now
        let completion: InertProcessCompletion
        if !reaped { completion = .notReaped }
        else if runtimeExpired || terminationRequested { completion = .timedOut(status) }
        else { completion = .exited(status ?? -1) }
        guard reaped else {
            outputPipe.fileHandleForReading.closeFile()
            outputPipe.fileHandleForWriting.closeFile()
            let lifecycle = LifecycleObservation(launchRequested: true, launchObserved: true,
                                                 terminationRequested: terminationRequested, terminationObserved: terminationObserved,
                                                 exitStatus: nil, directChildReaped: false, descendant: .notObserved)
            return record(invocation, start: start, completion: .notReaped, lifecycle: lifecycle, output: Data(),
                          effectiveTimeout: try! DurationBudget(nanoseconds: runtime), completionTime: processCompletionTime)
        }
        let output = outputPipe.fileHandleForReading.readDataToEndOfFile()
        outputPipe.fileHandleForReading.closeFile()
        outputPipe.fileHandleForWriting.closeFile()
        let lifecycle = LifecycleObservation(launchRequested: true, launchObserved: true,
                                             terminationRequested: terminationRequested, terminationObserved: terminationObserved,
                                             exitStatus: status, directChildReaped: reaped, descendant: .notObserved)
        return record(invocation, start: start, completion: completion, lifecycle: lifecycle, output: output,
                      effectiveTimeout: try! DurationBudget(nanoseconds: runtime), completionTime: processCompletionTime)
    }

    private func isRegularExecutable(_ path: String) -> Bool {
        var info = stat()
        return Darwin.lstat(path, &info) == 0 && (info.st_mode & S_IFMT) == S_IFREG && access(path, X_OK) == 0
    }

    private func pause() {
        Thread.sleep(forTimeInterval: Double(limits.pollIntervalNanoseconds) / 1_000_000_000)
    }

    private func add(_ now: UInt64, _ duration: UInt64) -> UInt64 {
        let (value, overflow) = now.addingReportingOverflow(duration)
        return overflow ? UInt64.max : value
    }

    private func record(_ invocation: ProcessInvocation, start: UInt64, completion: InertProcessCompletion,
                        lifecycle: LifecycleObservation, output: Data, effectiveTimeout: DurationBudget,
                        completionTime: UInt64? = nil) -> InertProcessRecord {
        InertProcessRecord(invocation: invocation, lifecycle: lifecycle, monotonicStart: start,
                           monotonicCompletion: completionTime ?? clock.now, completion: completion,
                           standardOutput: output, effectiveTimeout: effectiveTimeout)
    }
}

public struct SequenceResult: Equatable {
    public let outcomes: [LifecycleObservation]
    public let status: SequenceStatus
    public var aborted: Bool { status != .completed }
}

public enum SequenceStatus: Equatable {
    case completed
    case lateSuccessfulExit
    case failedExecution
    case deadlineExhaustedBeforeDispatch
    case incompleteTerminationOrReap
}

public struct ExecutionSequence {
    private let clock: MonotonicClock
    private let deadlines: DeadlineContract
    private let executor: CommandExecutor

    public init(clock: MonotonicClock, deadlines: DeadlineContract, executor: CommandExecutor) {
        self.clock = clock
        self.deadlines = deadlines
        self.executor = executor
    }

    public func run(_ commands: [HarnessCommand]) -> SequenceResult {
        var outcomes: [LifecycleObservation] = []
        for command in commands {
            let start = clock.now
            guard let budget = deadlines.operationBudget(now: start, localBudget: command.localBudget),
                  let invocation = try? ProcessInvocation(executable: command.executable, arguments: command.arguments, timeout: budget) else {
                return SequenceResult(outcomes: outcomes, status: .deadlineExhaustedBeforeDispatch)
            }
            let (operationDeadline, overflow) = start.addingReportingOverflow(budget.nanoseconds)
            guard !overflow else { return SequenceResult(outcomes: outcomes, status: .deadlineExhaustedBeforeDispatch) }
            let outcome = executor.run(invocation)
            outcomes.append(outcome)
            if !outcome.directChildReaped {
                return SequenceResult(outcomes: outcomes, status: .incompleteTerminationOrReap)
            }
            if !outcome.succeeded {
                return SequenceResult(outcomes: outcomes, status: .failedExecution)
            }
            if clock.now > operationDeadline {
                return SequenceResult(outcomes: outcomes, status: .lateSuccessfulExit)
            }
        }
        return SequenceResult(outcomes: outcomes, status: .completed)
    }
}

public enum PathKind: Equatable {
    case missing
    case directory
    case regularFile
    case symbolicLink
    case other
}

public protocol PathInspector {
    func kind(at path: String) -> PathKind
}

public struct AttemptPathScope {
    private let root: String
    private let inspector: PathInspector

    public init(root: String, inspector: PathInspector) throws {
        guard root.hasPrefix("/"), !root.contains("\0"), inspector.kind(at: root) == .directory else { throw HarnessError.unsafePath }
        self.root = URL(fileURLWithPath: root).standardizedFileURL.path
        self.inspector = inspector
    }

    public func newFilePath(relativePath: String) throws -> String {
        guard !relativePath.isEmpty, !relativePath.hasPrefix("/"), !relativePath.contains("\0") else { throw HarnessError.unsafePath }
        let components = relativePath.split(separator: "/", omittingEmptySubsequences: false).map(String.init)
        guard !components.isEmpty, components.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else { throw HarnessError.unsafePath }
        var current = root
        for component in components.dropLast() {
            current += "/" + component
            switch inspector.kind(at: current) {
            case .directory: continue
            case .symbolicLink, .other, .regularFile: throw HarnessError.unsafePath
            case .missing: throw HarnessError.unsafePath
            }
        }
        let target = current + "/" + components.last!
        guard inspector.kind(at: target) == .missing else { throw HarnessError.existingPath }
        return target
    }
}

public enum FileWriteResult: Equatable {
    case written
    case existingTarget
    case ioFailure(Int32)
    case partialWrite(bytesWritten: Int)
}

/// Holds a no-follow directory descriptor and creates files relative to pinned directory handles.
public final class DescriptorRelativeWriter {
    private let rootDescriptor: Int32
    private let beforeExclusiveCreate: (() -> Void)?

    public convenience init(rootPath: String) throws {
        try self.init(rootPath: rootPath, beforeExclusiveCreate: nil)
    }

    init(rootPath: String, beforeExclusiveCreate: (() -> Void)?) throws {
        guard rootPath.hasPrefix("/"), !rootPath.contains("\0") else { throw HarnessError.unsafePath }
        let components = rootPath.split(separator: "/").map(String.init)
        guard components.allSatisfy({ $0 != "." && $0 != ".." }) else { throw HarnessError.unsafePath }
        var descriptor = Darwin.open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC)
        guard descriptor >= 0 else { throw HarnessError.unsafePath }
        for component in components {
            let next = component.withCString { Darwin.openat(descriptor, $0, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW, 0) }
            guard next >= 0 else { Darwin.close(descriptor); throw HarnessError.unsafePath }
            Darwin.close(descriptor)
            descriptor = next
        }
        var info = stat()
        guard Darwin.fstat(descriptor, &info) == 0,
              (info.st_mode & S_IFMT) == S_IFDIR,
              info.st_uid == geteuid(),
              (info.st_mode & mode_t(0o077)) == 0 else {
            Darwin.close(descriptor)
            throw HarnessError.unsafePath
        }
        self.rootDescriptor = descriptor
        self.beforeExclusiveCreate = beforeExclusiveCreate
    }

    deinit { Darwin.close(rootDescriptor) }

    public func writeNewFile(relativePath: String, contents: Data) -> FileWriteResult {
        guard let components = Self.safeComponents(relativePath) else { return .ioFailure(EINVAL) }
        let parentDescriptor: Int32
        if components.count == 1 {
            parentDescriptor = Darwin.fcntl(rootDescriptor, F_DUPFD_CLOEXEC, 0)
        } else {
            var current = Darwin.fcntl(rootDescriptor, F_DUPFD_CLOEXEC, 0)
            guard current >= 0 else { return .ioFailure(errno) }
            for component in components.dropLast() {
                let next = component.withCString { Darwin.openat(current, $0, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW, 0) }
                guard next >= 0 else { Darwin.close(current); return .ioFailure(errno) }
                Darwin.close(current)
                current = next
            }
            parentDescriptor = current
        }
        guard parentDescriptor >= 0 else { return .ioFailure(errno) }
        defer { Darwin.close(parentDescriptor) }

        beforeExclusiveCreate?()
        let filename = components.last!
        let fileDescriptor = filename.withCString {
            Darwin.openat(parentDescriptor, $0, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, mode_t(S_IRUSR | S_IWUSR))
        }
        guard fileDescriptor >= 0 else { return errno == EEXIST ? .existingTarget : .ioFailure(errno) }

        var fileInfo = stat()
        guard Darwin.fstat(fileDescriptor, &fileInfo) == 0, (fileInfo.st_mode & S_IFMT) == S_IFREG else {
            let code = errno == 0 ? EINVAL : errno
            Darwin.close(fileDescriptor)
            return .ioFailure(code)
        }
        var pathInfo = stat()
        let statResult = filename.withCString { Darwin.fstatat(parentDescriptor, $0, &pathInfo, AT_SYMLINK_NOFOLLOW) }
        guard statResult == 0, fileInfo.st_dev == pathInfo.st_dev, fileInfo.st_ino == pathInfo.st_ino else {
            let code = errno == 0 ? ESTALE : errno
            Darwin.close(fileDescriptor)
            return .ioFailure(code)
        }

        var written = 0
        let bytes = [UInt8](contents)
        while written < bytes.count {
            let amount = bytes.withUnsafeBytes { raw in
                Darwin.write(fileDescriptor, raw.baseAddress!.advanced(by: written), bytes.count - written)
            }
            if amount < 0 {
                let code = errno
                Darwin.close(fileDescriptor)
                return written == 0 ? .ioFailure(code) : .partialWrite(bytesWritten: written)
            }
            if amount == 0 {
                Darwin.close(fileDescriptor)
                return .partialWrite(bytesWritten: written)
            }
            written += amount
        }
        guard Darwin.fsync(fileDescriptor) == 0 else {
            let code = errno
            Darwin.close(fileDescriptor)
            return .ioFailure(code)
        }
        guard Darwin.close(fileDescriptor) == 0 else { return .ioFailure(errno) }
        guard Darwin.fsync(parentDescriptor) == 0 else { return .ioFailure(errno) }
        return .written
    }

    private static func safeComponents(_ path: String) -> [String]? {
        guard !path.isEmpty, !path.hasPrefix("/"), !path.contains("\0") else { return nil }
        let parts = path.split(separator: "/", omittingEmptySubsequences: false).map(String.init)
        guard !parts.isEmpty, parts.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else { return nil }
        return parts
    }
}

/// Consumes an attempt durably. This records admission only and does not grant authority.
public final class AttemptRegistry {
    private let writer: DescriptorRelativeWriter

    public init(writer: DescriptorRelativeWriter) { self.writer = writer }

    public func consume(_ attemptID: String) throws {
        guard attemptID.range(of: #"^[a-z0-9]+(?:-[a-z0-9]+)*$"#, options: .regularExpression) != nil else { throw HarnessError.invalidCommand }
        let marker = "attempt-\(attemptID).consumed"
        switch writer.writeNewFile(relativePath: marker, contents: Data("consumed:\(attemptID)\n".utf8)) {
        case .written: return
        case .existingTarget: throw HarnessError.consumedAttempt
        case .ioFailure(let code): throw HarnessError.writeFailure(code)
        case .partialWrite(let count): throw HarnessError.incompleteMarker(count)
        }
    }
}

public enum EvidenceAppendResult: Equatable {
    case appended
    case deadlineExhausted
    case ioFailure(Int32)
    case partialWrite(bytesWritten: Int)
    case completedAfterDeadline
}

public protocol EvidenceSink {
    func append(_ record: String, before deadline: UInt64) -> EvidenceAppendResult
}

public final class DescriptorRelativeEvidenceSink: EvidenceSink {
    private let writer: DescriptorRelativeWriter
    private let clock: MonotonicClock
    private let recordPrefix: String
    private var nextRecord = 0

    public convenience init(writer: DescriptorRelativeWriter, clock: MonotonicClock = SystemMonotonicClock()) {
        self.init(writer: writer, clock: clock, recordPrefix: "evidence-\(UUID().uuidString.lowercased())")
    }

    init(writer: DescriptorRelativeWriter, clock: MonotonicClock, recordPrefix: String) {
        self.writer = writer
        self.clock = clock
        self.recordPrefix = recordPrefix
    }

    public func append(_ record: String, before deadline: UInt64) -> EvidenceAppendResult {
        guard clock.now < deadline else { return .deadlineExhausted }
        let name = String(format: "%@-%06d.record", recordPrefix, nextRecord)
        nextRecord += 1
        switch writer.writeNewFile(relativePath: name, contents: Data(record.utf8)) {
        case .written:
            return clock.now > deadline ? .completedAfterDeadline : .appended
        case .existingTarget:
            return .ioFailure(EEXIST)
        case .ioFailure(let code):
            return .ioFailure(code)
        case .partialWrite(let count):
            return .partialWrite(bytesWritten: count)
        }
    }
}

public enum CaptureStatus: Equatable {
    case completed
    case deadlineExhausted
    case writeFailed(Int32)
    case partialWrite(bytesWritten: Int)
    case completedAfterDeadline
}

public struct CaptureResult: Equatable {
    public let captured: [String]
    public let partialBytes: Data?
    public let status: CaptureStatus
    public var stoppedAtDeadline: Bool {
        status == .deadlineExhausted || status == .completedAfterDeadline
    }
}

public struct EvidenceCapture {
    private let clock: MonotonicClock
    private let deadline: UInt64
    private let sink: EvidenceSink

    public init(clock: MonotonicClock, deadline: UInt64, sink: EvidenceSink) {
        self.clock = clock
        self.deadline = deadline
        self.sink = sink
    }

    public func capture(_ records: [String]) -> CaptureResult {
        var captured: [String] = []
        for record in records {
            guard clock.now < deadline else {
                return CaptureResult(captured: captured, partialBytes: nil, status: .deadlineExhausted)
            }
            switch sink.append(record, before: deadline) {
            case .appended:
                captured.append(record)
                if clock.now > deadline {
                    return CaptureResult(captured: captured, partialBytes: nil, status: .completedAfterDeadline)
                }
            case .deadlineExhausted:
                return CaptureResult(captured: captured, partialBytes: nil, status: .deadlineExhausted)
            case .ioFailure(let code):
                return CaptureResult(captured: captured, partialBytes: nil, status: .writeFailed(code))
            case .partialWrite(let bytesWritten):
                let data = Data(record.utf8)
                return CaptureResult(captured: captured, partialBytes: Data(data.prefix(min(bytesWritten, data.count))), status: .partialWrite(bytesWritten: bytesWritten))
            case .completedAfterDeadline:
                captured.append(record)
                return CaptureResult(captured: captured, partialBytes: nil, status: .completedAfterDeadline)
            }
        }
        return CaptureResult(captured: captured, partialBytes: nil, status: .completed)
    }
}
