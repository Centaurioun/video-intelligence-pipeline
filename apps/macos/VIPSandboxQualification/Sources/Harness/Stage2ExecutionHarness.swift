import Foundation

public enum HarnessError: Error, Equatable {
    case invalidDuration
    case invalidCommand
    case exhaustedBudget
    case unsafePath
    case existingPath
    case consumedAttempt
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

    public func operationBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard globalDeadline > stopReapReserve, now < phaseDeadline else { return nil }
        let operationalDeadline = globalDeadline - stopReapReserve
        guard now < operationalDeadline else { return nil }
        let remaining = min(phaseDeadline - now, operationalDeadline - now, localBudget.nanoseconds)
        return try? DurationBudget(nanoseconds: remaining)
    }

    public func evidenceBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard now < evidenceDeadline else { return nil }
        return try? DurationBudget(nanoseconds: min(evidenceDeadline - now, localBudget.nanoseconds))
    }

    public func detachBudget(now: UInt64, localBudget: DurationBudget) -> DurationBudget? {
        guard now < detachDeadline else { return nil }
        return try? DurationBudget(nanoseconds: min(detachDeadline - now, localBudget.nanoseconds))
    }
}

public struct ProcessInvocation: Equatable {
    public let executable: String
    public let arguments: [String]
    public let timeout: DurationBudget
}

public enum InvocationBuilder {
    public static func build(timeoutExecutable: String, command: HarnessCommand, budget: DurationBudget) throws -> ProcessInvocation {
        guard timeoutExecutable.hasPrefix("/"), !timeoutExecutable.contains("\0") else { throw HarnessError.invalidCommand }
        let args = ["--foreground", "--signal=TERM", "--kill-after=5s", budget.argument, command.executable] + command.arguments
        return ProcessInvocation(executable: timeoutExecutable, arguments: args, timeout: budget)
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

public struct SequenceResult: Equatable {
    public let outcomes: [LifecycleObservation]
    public let aborted: Bool
}

public struct ExecutionSequence {
    private let clock: MonotonicClock
    private let deadlines: DeadlineContract
    private let executor: CommandExecutor
    private let timeoutExecutable: String

    public init(clock: MonotonicClock, deadlines: DeadlineContract, executor: CommandExecutor, timeoutExecutable: String) {
        self.clock = clock
        self.deadlines = deadlines
        self.executor = executor
        self.timeoutExecutable = timeoutExecutable
    }

    public func run(_ commands: [HarnessCommand]) -> SequenceResult {
        var outcomes: [LifecycleObservation] = []
        for command in commands {
            guard let budget = deadlines.operationBudget(now: clock.now, localBudget: command.localBudget),
                  let invocation = try? InvocationBuilder.build(timeoutExecutable: timeoutExecutable, command: command, budget: budget) else {
                return SequenceResult(outcomes: outcomes, aborted: true)
            }
            let outcome = executor.run(invocation)
            outcomes.append(outcome)
            if !outcome.succeeded { return SequenceResult(outcomes: outcomes, aborted: true) }
        }
        return SequenceResult(outcomes: outcomes, aborted: false)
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

/// Prevents reuse during one harness process. Cross-process persistence is intentionally not claimed.
public final class AttemptRegistry {
    private var consumed: Set<String> = []

    public init() {}

    public func consume(_ attemptID: String) throws {
        guard attemptID.range(of: #"^[a-z0-9]+(?:-[a-z0-9]+)*$"#, options: .regularExpression) != nil else { throw HarnessError.invalidCommand }
        guard consumed.insert(attemptID).inserted else { throw HarnessError.consumedAttempt }
    }
}

public protocol EvidenceSink {
    func append(_ record: String, before deadline: UInt64) -> Bool
}

public struct CaptureResult: Equatable {
    public let captured: [String]
    public let stoppedAtDeadline: Bool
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
            guard clock.now < deadline else { return CaptureResult(captured: captured, stoppedAtDeadline: true) }
            guard sink.append(record, before: deadline) else {
                return CaptureResult(captured: captured, stoppedAtDeadline: true)
            }
            captured.append(record)
            guard clock.now <= deadline else {
                return CaptureResult(captured: captured, stoppedAtDeadline: true)
            }
        }
        return CaptureResult(captured: captured, stoppedAtDeadline: false)
    }
}
