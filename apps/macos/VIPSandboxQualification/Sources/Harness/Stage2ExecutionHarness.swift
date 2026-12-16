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
    case invalidManifest
    case unauthorizedRehearsal
}

/// Operational descriptors are data only. This decoder never creates a ProcessInvocation
/// from an operational executable path; callers may only map descriptors to inert fixtures.
public struct Stage2Manifest: Decodable {
    public struct Paths: Decodable {
        public let qualificationRoot: String
        public let stage2Root: String
        public let sparseImage: String
        public let mountPoint: String
        public let userSentinelParent: String
        public let userSentinel: String
        public let tmpSentinelParent: String
        public let tmpSentinel: String
    }
    public struct ArtifactIdentities: Decodable {
        public let appExecutableSha256: String
        public let helperExecutableSha256: String
        public let loopbackControlSha256: String
        public let bundleManifestSha256: String
        public let appEntitlementSha256: String
        public let helperEntitlementSha256: String
    }
    public struct Operation: Decodable {
        public let id: String
        public let dependsOn: [String]
        public let executablePath: String?
        public let executionKind: String
        public let adapterEntryPoint: String?
        public let argv: [JSONValue]
        public let localBudgetNs: UInt64
        public let deadlineOffsetNs: UInt64?
        public let abortOnFailure: Bool
    }
    public enum JSONValue: Codable {
        case string(String)
        case object([String: JSONValue])
        case integer(Int64)
        case bool(Bool)
        case null
        public init(from decoder: Decoder) throws {
            let c = try decoder.singleValueContainer()
            if c.decodeNil() { self = .null }
            else if let v = try? c.decode(String.self) { self = .string(v) }
            else if let v = try? c.decode(Bool.self) { self = .bool(v) }
            else if let v = try? c.decode(Int64.self) { self = .integer(v) }
            else if let v = try? c.decode([String: JSONValue].self) { self = .object(v) }
            else { throw HarnessError.invalidManifest }
        }
        public func encode(to encoder: Encoder) throws {
            var c = encoder.singleValueContainer()
            switch self {
            case .string(let v): try c.encode(v)
            case .object(let v): try c.encode(v)
            case .integer(let v): try c.encode(v)
            case .bool(let v): try c.encode(v)
            case .null: try c.encodeNil()
            }
        }
    }
    public let schema: String
    public let authority: String
    public let qualificationBranch: String
    public let qualificationSourceCommit: String
    public let qualificationSourceTree: String
    public let proposedAttemptId: String
    public let consumedAttemptId: String
    public let operationalDispatchEnabled: Bool
    public let globalBudgetNs: UInt64
    public let operationalStopStartOffsetNs: UInt64
    public let stopReapReserveNs: UInt64
    public let termGraceMaxNs: UInt64
    public let directChildReapMaxNs: UInt64
    public let postAttemptEvidenceMaxNs: UInt64
    public let separateDetachMaxNs: UInt64
    public let scratchNominalBytes: UInt64
    public let requestedLogicalWriteMaxBytes: UInt64
    public let allowedEndpoints: [String]
    public let acceptedArtifacts: ArtifactIdentities
    public let paths: Paths
    public let operations: [Operation]

    public static let operationIDs: Set<String> = [
        "verify-app-signature", "verify-app-executable-hash", "verify-helper-executable-hash",
        "verify-control-executable-hash", "verify-canonical-bundle-manifest", "verify-entitlement-digests",
        "preflight-exact-paths", "create-attempt-evidence-root", "create-apfs-sparse-image",
        "create-mountpoint", "attach-scratch-image", "capture-volume-identity", "read-volume-uuid",
        "capture-scratch-capacity-before", "capture-mount-identity", "create-sentinel-parent-directories",
        "create-exclusive-sentinel-files", "capture-sentinel-identities-before", "start-loopback-control",
        "verify-loopback-readiness", "positive-control-loopback-endpoints", "single-app-helper-sandbox-attempt",
        "stop-and-reap-direct-children", "post-attempt-read-only-evidence-capture", "optional-exact-volume-detach"
    ]
    public static let orderedOperationIDs: [String] = [
        "verify-app-signature", "verify-app-executable-hash", "verify-helper-executable-hash",
        "verify-control-executable-hash", "verify-canonical-bundle-manifest", "verify-entitlement-digests",
        "preflight-exact-paths", "create-attempt-evidence-root", "create-apfs-sparse-image",
        "create-mountpoint", "attach-scratch-image", "capture-volume-identity", "read-volume-uuid",
        "capture-scratch-capacity-before", "capture-mount-identity", "create-sentinel-parent-directories",
        "create-exclusive-sentinel-files", "capture-sentinel-identities-before", "start-loopback-control",
        "verify-loopback-readiness", "positive-control-loopback-endpoints", "single-app-helper-sandbox-attempt",
        "stop-and-reap-direct-children", "post-attempt-read-only-evidence-capture", "optional-exact-volume-detach"
    ]

    public func validate() throws {
        guard schema == "vip.rul156.stage2-operation-manifest.v1",
              authority == "RUL-156 preparation only; operational execution not authorized",
              qualificationBranch == "codex/vip-rul145-sandbox-qualification-stage1-20261216",
              qualificationSourceCommit == "a34b3bd0b47ea082d946668abcba026583dbf262",
              qualificationSourceTree == "3a614a634dbe38daabdf04ebf3df7baf147c4c4a",
              proposedAttemptId == "rul156-20261216-b",
              consumedAttemptId == "rul147-20261216-a",
              operationalDispatchEnabled == false,
              globalBudgetNs == 180_000_000_000,
              operationalStopStartOffsetNs == 150_000_000_000,
              stopReapReserveNs == 30_000_000_000,
              termGraceMaxNs == 5_000_000_000,
              directChildReapMaxNs == 10_000_000_000,
              postAttemptEvidenceMaxNs == 30_000_000_000,
              separateDetachMaxNs == 10_000_000_000,
              scratchNominalBytes == 268_435_456,
              requestedLogicalWriteMaxBytes == 269_484_032,
              allowedEndpoints == ["127.0.0.1:49152/TCP", "[::1]:49153/TCP", "127.0.0.1:49154/UDP"],
              acceptedArtifacts.appExecutableSha256 == "6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36",
              acceptedArtifacts.helperExecutableSha256 == "8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9",
              acceptedArtifacts.loopbackControlSha256 == "cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564",
              acceptedArtifacts.bundleManifestSha256 == "1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4",
              acceptedArtifacts.appEntitlementSha256 == "266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9",
              acceptedArtifacts.helperEntitlementSha256 == "367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568",
              !operations.isEmpty,
              operations.map(\.id) == Self.orderedOperationIDs,
              paths.qualificationRoot == "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification",
              paths.stage2Root == paths.qualificationRoot + "/.build/stage2/rul156-20261216-b",
              paths.sparseImage == paths.stage2Root + "/scratch.sparseimage",
              paths.mountPoint == "/Volumes/VIPRUL142-rul156-20261216-b",
              paths.userSentinelParent == "/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul156-20261216-b",
              paths.userSentinel == "/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user/rul156-20261216-b/sentinel.bin",
              paths.tmpSentinelParent == "/private/tmp/VIP-RUL142-denied-target-rul156-20261216-b",
              paths.tmpSentinel == "/private/tmp/VIP-RUL142-denied-target-rul156-20261216-b/sentinel.bin" else { throw HarnessError.invalidManifest }
        var seen = Set<String>()
        for operation in operations {
            guard Self.operationIDs.contains(operation.id), seen.insert(operation.id).inserted,
                  operation.localBudgetNs > 0,
                  operation.dependsOn.allSatisfy({ seen.contains($0) }),
                  (operation.executionKind == "absoluteProcessTarget" && operation.executablePath?.hasPrefix("/") == true && operation.adapterEntryPoint == nil) ||
                  (operation.executionKind == "inProcessAdapter" && operation.executablePath == nil && operation.adapterEntryPoint?.isEmpty == false) else {
                throw HarnessError.invalidManifest
            }
            guard operation.argv.allSatisfy({ value in
                switch value {
                case .string(let s): return !s.contains("\0") && !s.contains("\n") && !s.contains("${") && !s.contains("$(")
                case .object(let object):
                    guard object.count == 1, let (key, payload) = object.first else { return false }
                    switch (key, payload) {
                    case ("literal", .string(let s)): return !s.contains("\0") && !s.contains("\n") && !s.contains("${") && !s.contains("$(")
                    case ("attemptId", .bool(true)): return true
                    case ("evidence", .string(let s)): return !s.isEmpty && !s.contains("\0") && !s.contains("\n")
                    default: return false
                    }
                default: return false
                }
            }) else { throw HarnessError.invalidManifest }
            if let offset = operation.deadlineOffsetNs, offset > globalBudgetNs + postAttemptEvidenceMaxNs { throw HarnessError.invalidManifest }
        }
    }
}

public struct InertRehearsalAdapter {
    public let manifest: Stage2Manifest
    public let fixtureExecutable: String

    public init(manifest: Stage2Manifest, fixtureExecutable: String, authorizedInertRehearsal: Bool) throws {
        guard authorizedInertRehearsal, fixtureExecutable.hasPrefix("/"), !fixtureExecutable.contains("\0") else {
            throw HarnessError.unauthorizedRehearsal
        }
        try manifest.validate()
        self.manifest = manifest
        self.fixtureExecutable = URL(fileURLWithPath: fixtureExecutable).standardizedFileURL.path
    }

    /// Produces fixture-only invocations. The manifest executable is retained as inert data.
    public func fixtureInvocations() throws -> [ProcessInvocation] {
        try manifest.operations.filter { $0.id != "optional-exact-volume-detach" }.map { operation in
            let encoded = try JSONEncoder().encode(operation.argv)
            let data = try JSONSerialization.data(withJSONObject: ["operation": operation.id,
                                                                   "descriptorKind": operation.executionKind,
                                                                   "descriptorExecutable": operation.executablePath ?? "inProcessAdapter:\(operation.adapterEntryPoint ?? "INVALID")",
                                                                   "argv": String(data: encoded, encoding: .utf8) ?? "[]"])
            guard let payload = String(data: data, encoding: .utf8), !payload.contains("\0") else { throw HarnessError.invalidManifest }
            return try ProcessInvocation(executable: fixtureExecutable,
                                         arguments: ["--rul155-fixture", "rul156-inert-fixture", payload],
                                         timeout: DurationBudget(nanoseconds: min(operation.localBudgetNs, manifest.globalBudgetNs)))
        }
    }

    /// Consumes only a fresh rehearsal identity before any bounded test-runner process starts.
    /// No operation descriptor executable is ever used as a Process executable.
    public func rehearse(attemptID: String, writer: DescriptorRelativeWriter,
                         executor: InertProcessExecutor) throws -> [InertProcessRecord] {
        guard attemptID.hasPrefix("rul156-test-"),
              attemptID != manifest.proposedAttemptId,
              attemptID != manifest.consumedAttemptId else { throw HarnessError.unauthorizedRehearsal }
        try AttemptRegistry(writer: writer).consume(attemptID)
        var records: [InertProcessRecord] = []
        for invocation in try fixtureInvocations() {
            let record = executor.execute(invocation)
            records.append(record)
            guard record.completion == .exited(0), record.lifecycle.directChildReaped else { break }
        }
        return records
    }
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
