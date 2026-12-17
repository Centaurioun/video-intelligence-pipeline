import Foundation
import Darwin
import CryptoKit

private let authorizedOuterRoot = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    .appendingPathComponent("apps/macos/VIPSandboxQualification/.build/vip-fin26-f11", isDirectory: true)
    .standardizedFileURL.path
private var testRootPath: String {
    guard let root = TestRunRoot.current?.childPath else { fatalError("test root contract was not admitted") }
    return root
}
private var rehearsalRootPath: String { testRootPath }
private enum TestRootContractFailure: Error { case rejected(String) }

private struct TestRunRoot {
    let childPath: String
    let runID: String
    static var current: TestRunRoot?

    static func parse(_ arguments: [String]) throws -> (root: String, runID: String, reuse: Bool, remaining: [String]) {
        guard arguments.count >= 5, arguments[1] == "--test-root", arguments[3] == "--run-id" else {
            throw TestRootContractFailure.rejected("required --test-root and --run-id contract missing")
        }
        let root = arguments[2]
        let runID = arguments[4]
        guard root == authorizedOuterRoot else { throw TestRootContractFailure.rejected("test root is not the exact worktree-local VIP-FIN-26 F11 root") }
        guard runID.range(of: #"^vipfin26-f11-[a-f0-9]{32}$"#, options: .regularExpression) != nil else {
            throw TestRootContractFailure.rejected("run id is malformed")
        }
        let tail = Array(arguments.dropFirst(5))
        let reuse = tail.first == "--reuse-run-root"
        guard !tail.contains("--test-root"), !tail.contains("--run-id"),
              tail.filter({ $0 == "--reuse-run-root" }).count == (reuse ? 1 : 0) else {
            throw TestRootContractFailure.rejected("duplicate or misplaced root contract argument")
        }
        return (root, runID, reuse, reuse ? Array(tail.dropFirst()) : tail)
    }

    static func admit(_ arguments: [String], create: Bool) throws -> TestRunRoot {
        let parsed = try parse(arguments)
        let outerFD = try openValidatedPrivateDirectory(parsed.root)
        defer { _ = Darwin.close(outerFD) }
        let childFD: Int32
        if create && !parsed.reuse {
            let made = parsed.runID.withCString { Darwin.mkdirat(outerFD, $0, mode_t(S_IRWXU)) }
            guard made == 0 else { throw TestRootContractFailure.rejected("fresh run directory already exists or could not be created") }
        }
        childFD = parsed.runID.withCString { Darwin.openat(outerFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW) }
        guard childFD >= 0 else { throw TestRootContractFailure.rejected("run directory is missing or unsafe") }
        var info = stat()
        guard Darwin.fstat(childFD, &info) == 0,
              (info.st_mode & S_IFMT) == S_IFDIR,
              info.st_uid == getuid(),
              (info.st_mode & 0o777) == 0o700 else {
            _ = Darwin.close(childFD)
            throw TestRootContractFailure.rejected("run directory ownership, type, or mode is invalid")
        }
        _ = Darwin.close(childFD)
        return TestRunRoot(childPath: parsed.root + "/" + parsed.runID, runID: parsed.runID)
    }

    static func validateStartup(_ parsed: (root: String, runID: String, reuse: Bool, remaining: [String])) throws -> String? {
        if parsed.reuse {
            guard let mode = parsed.remaining.first else {
                throw TestRootContractFailure.rejected("run-root reuse requires an explicit fixture selector")
            }
            let values = Array(parsed.remaining.dropFirst())
            switch mode {
            case "--rul155-fixture":
                guard let fixture = values.first else { throw TestRootContractFailure.rejected("RUL-155 fixture selector missing") }
                let fixtureValues = Array(values.dropFirst())
                switch fixture {
                case "echo":
                    guard fixtureValues.count == 4 else { throw TestRootContractFailure.rejected("echo fixture requires exactly four literal values") }
                case "exit", "sleep", "ignore-term":
                    guard fixtureValues.count == 1 else { throw TestRootContractFailure.rejected("fixture requires exactly one value") }
                case "consume":
                    guard fixtureValues.count == 2 else { throw TestRootContractFailure.rejected("consume fixture requires exactly two values") }
                case "rul156-inert-fixture":
                    guard fixtureValues.count == 1 else { throw TestRootContractFailure.rejected("RUL-156 inert fixture requires exactly one payload") }
                default: throw TestRootContractFailure.rejected("unknown RUL-155 fixture selector")
                }
            case "--rul157-fixture":
                guard let fixture = values.first else { throw TestRootContractFailure.rejected("RUL-157 fixture selector missing") }
                let fixtureValues = Array(values.dropFirst())
                switch fixture {
                case "emit-bytes":
                    guard fixtureValues.count == 1 else { throw TestRootContractFailure.rejected("emit-bytes fixture requires exactly one length") }
                case "no-output", "long-lived":
                    guard fixtureValues.isEmpty else { throw TestRootContractFailure.rejected("fixture accepts no additional values") }
                default: throw TestRootContractFailure.rejected("unknown RUL-157 fixture selector")
                }
            default: throw TestRootContractFailure.rejected("unknown fixture entrypoint")
            }
            return mode
        }
        guard parsed.remaining.isEmpty || parsed.remaining == ["--rul159-isolation-tests-only"] else {
            throw TestRootContractFailure.rejected("top-level runner received an ambiguous or unsupported startup mode")
        }
        return parsed.remaining.first
    }

    static func openValidatedPrivateDirectory(_ path: String) throws -> Int32 {
        guard path.hasPrefix("/"), !path.split(separator: "/").contains("..") else { throw TestRootContractFailure.rejected("invalid absolute test root") }
        var fd = Darwin.open("/", O_RDONLY | O_DIRECTORY)
        guard fd >= 0 else { throw TestRootContractFailure.rejected("cannot open filesystem root") }
        for component in path.split(separator: "/") {
            let next = String(component).withCString { Darwin.openat(fd, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW) }
            _ = Darwin.close(fd)
            guard next >= 0 else { throw TestRootContractFailure.rejected("test root path contains a missing or symlink component") }
            fd = next
        }
        var info = stat()
        guard Darwin.fstat(fd, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR,
              info.st_uid == getuid(), (info.st_mode & 0o777) == 0o700 else {
            _ = Darwin.close(fd)
            throw TestRootContractFailure.rejected("outer test root ownership, type, or mode is invalid")
        }
        return fd
    }
}

private final class Stage2RecordingBackend: Stage2OperationBackend {
    private(set) var calls: [Stage2OperationID] = []
    let failingOperation: Stage2OperationID?
    private let outputsByOperation: [String: [String]]
    private let manifest: Stage2Manifest
    private let trace: Stage2SequenceTrace?

    init(manifest: Stage2Manifest, failingOperation: Stage2OperationID? = nil, trace: Stage2SequenceTrace? = nil) {
        self.failingOperation = failingOperation
        self.manifest = manifest
        self.trace = trace
        self.outputsByOperation = Dictionary(uniqueKeysWithValues: manifest.operations.map { ($0.id, $0.outputs ?? []) })
    }

    func perform(_ operation: Stage2OperationID, manifest: Stage2Manifest,
                 priorEvidence: [String: Stage2EvidenceAssertion], attemptStart: UInt64?) throws -> Stage2OperationResult {
        calls.append(operation)
        trace?.events.append("operation:\(operation.rawValue)")
        let expectedOutputIDs = outputsByOperation[operation.rawValue] ?? []
        let failed = operation == failingOperation
        let outputIDs = failed ? [] : expectedOutputIDs
        let evidence = outputIDs.map { syntheticEvidence($0, manifest: manifest) }
        let unavailable = failed ? expectedOutputIDs : []
        return Stage2OperationResult(operation: operation, evidence: evidence, unavailableOutputIDs: unavailable,
                                     failure: failed ? .operationRejected(code: "synthetic_failure") : nil,
                                     passed: !failed)
    }
}

private func syntheticEvidence(_ outputID: String, manifest: Stage2Manifest) -> Stage2EvidenceAssertion {
    let matched = Stage2EvidenceAssertion.Classification.matched
    let measured = Stage2EvidenceAssertion.Classification.measured
    switch outputID {
    case "signature-verification/app":
        return Stage2EvidenceAssertion(outputID: outputID, value: .boolean(true), classification: matched)
    case "identity/app-executable":
        let digest = manifest.acceptedArtifacts.appExecutableSha256
        return Stage2EvidenceAssertion(outputID: outputID, value: .digest(expected: digest, observed: digest), classification: matched)
    case "identity/helper-executable":
        let digest = manifest.acceptedArtifacts.helperExecutableSha256
        return Stage2EvidenceAssertion(outputID: outputID, value: .digest(expected: digest, observed: digest), classification: matched)
    case "identity/loopback-control":
        let digest = manifest.acceptedArtifacts.loopbackControlSha256
        return Stage2EvidenceAssertion(outputID: outputID, value: .digest(expected: digest, observed: digest), classification: matched)
    case "identity/bundle-manifest":
        let digest = manifest.acceptedArtifacts.bundleManifestSha256
        return Stage2EvidenceAssertion(outputID: outputID, value: .digest(expected: digest, observed: digest), classification: matched)
    case "identity/effective-entitlements":
        let pair = manifest.acceptedArtifacts.appEntitlementSha256 + ":" + manifest.acceptedArtifacts.helperEntitlementSha256
        return Stage2EvidenceAssertion(outputID: outputID, value: .digest(expected: pair, observed: pair), classification: matched)
    case "preflight/path-component-identities":
        return Stage2EvidenceAssertion(outputID: outputID, value: .text("synthetic-path-snapshot"), classification: measured)
    case "evidence.scratchVolumeUUID":
        return Stage2EvidenceAssertion(outputID: outputID, value: .uuid("00000000-0000-0000-0000-000000000001"), classification: measured)
    case "evidence.listenersReady":
        return Stage2EvidenceAssertion(outputID: outputID,
            value: .endpointStates(Dictionary(uniqueKeysWithValues: manifest.allowedEndpoints.map { ($0, true) })), classification: measured)
    case "termination-requested", "termination-observed", "direct-child-reaped":
        return Stage2EvidenceAssertion(outputID: outputID, value: .boolean(true), classification: measured)
    case "descendant-NOT_OBSERVED-unless-measured":
        return Stage2EvidenceAssertion(outputID: outputID, value: .text("NOT_OBSERVED"), classification: measured)
    case "exit-status":
        return Stage2EvidenceAssertion(outputID: outputID, value: .integer(0), classification: measured)
    case "userSentinelParent.device", "userSentinelParent.inode", "userSentinel.device", "userSentinel.inode",
         "tmpSentinelParent.device", "tmpSentinelParent.inode", "tmpSentinel.device", "tmpSentinel.inode":
        let prefix = String(outputID.split(separator: ".").dropLast().joined(separator: "."))
        let path: String, kind: String, size: UInt64, hash: String?
        switch prefix {
        case "userSentinelParent": path = manifest.paths.userSentinelParent; kind = "directory"; size = 0; hash = nil
        case "userSentinel": path = manifest.paths.userSentinel; kind = "regularFile"; size = 1; hash = SHA256.hash(data: Data([0x56])).map { String(format: "%02x", $0) }.joined()
        case "tmpSentinelParent": path = manifest.paths.tmpSentinelParent; kind = "directory"; size = 0; hash = nil
        default: path = manifest.paths.tmpSentinel; kind = "regularFile"; size = 1; hash = SHA256.hash(data: Data([0x56])).map { String(format: "%02x", $0) }.joined()
        }
        let ordinal: UInt64 = ["userSentinelParent": 1, "userSentinel": 2, "tmpSentinelParent": 3, "tmpSentinel": 4][prefix]!
        return Stage2EvidenceAssertion(outputID: outputID,
            value: .filesystemIdentity(path: path, device: ordinal, inode: ordinal + 100, kind: kind, size: size, sha256: hash), classification: measured)
    default:
        return Stage2EvidenceAssertion(outputID: outputID, value: .text("unmapped"), classification: measured)
    }
}

private struct Stage2SingleResultBackend: Stage2OperationBackend {
    let result: Stage2OperationResult
    func perform(_ operation: Stage2OperationID, manifest: Stage2Manifest,
                 priorEvidence: [String: Stage2EvidenceAssertion], attemptStart: UInt64?) throws -> Stage2OperationResult { result }
}

private final class Stage2SequenceTrace { var events: [String] = [] }

private final class Stage2TestAdmissionBackend: Stage2AdmissionBackend {
    private(set) var calls = 0
    private(set) var activationRecordDigest: String?
    let start: UInt64
    private let trace: Stage2SequenceTrace?
    init(start: UInt64 = 700, trace: Stage2SequenceTrace? = nil) { self.start = start; self.trace = trace }
    func admit(_ manifest: Stage2Manifest, activationRecordDigest: String?) throws -> UInt64 {
        calls += 1
        self.activationRecordDigest = activationRecordDigest
        trace?.events.append("admission")
        return start
    }
}

private final class Stage2DigestTamperingBackend: Stage2OperationBackend {
    let manifest: Stage2Manifest
    init(manifest: Stage2Manifest) { self.manifest = manifest }

    func perform(_ operation: Stage2OperationID, manifest: Stage2Manifest,
                 priorEvidence: [String: Stage2EvidenceAssertion], attemptStart: UInt64?) throws -> Stage2OperationResult {
        if operation == .verifyAppExecutableHash {
            let expected = manifest.acceptedArtifacts.appExecutableSha256
            let mismatch = String(repeating: "0", count: 64)
            return Stage2OperationResult(operation: operation,
                evidence: [Stage2EvidenceAssertion(outputID: "identity/app-executable",
                    value: .digest(expected: expected, observed: mismatch), classification: .matched)], passed: true)
        }
        let outputs = manifest.operations.first { $0.id == operation.rawValue }?.outputs ?? []
        return Stage2OperationResult(operation: operation, evidence: outputs.map { syntheticEvidence($0, manifest: manifest) }, passed: true)
    }
}

private func createSymlink(target: String, path: String) -> Int32 {
    target.withCString { targetPointer in path.withCString { pathPointer in Darwin.symlink(targetPointer, pathPointer) } }
}

private enum TestFailure: Error { case assertion(String) }

private func expect(_ condition: @autoclosure () throws -> Bool, _ message: String) throws {
    if !(try condition()) { throw TestFailure.assertion(message) }
}

private func expectThrows<T>(_ body: () throws -> T, _ message: String) throws {
    do { _ = try body(); throw TestFailure.assertion(message) }
    catch is TestFailure { throw TestFailure.assertion(message) }
    catch { return }
}

private final class FakeClock: MonotonicClock {
    var now: UInt64
    var incrementOnRead: UInt64
    init(_ now: UInt64 = 0, incrementOnRead: UInt64 = 0) { self.now = now; self.incrementOnRead = incrementOnRead }
    func tick(_ amount: UInt64) { now += amount }
}

private final class FakeExecutor: CommandExecutor {
    var results: [LifecycleObservation]
    var invocations: [ProcessInvocation] = []
    let clock: FakeClock?
    let tickAfterRun: UInt64
    init(results: [LifecycleObservation], clock: FakeClock? = nil, tickAfterRun: UInt64 = 0) {
        self.results = results; self.clock = clock; self.tickAfterRun = tickAfterRun
    }
    func run(_ invocation: ProcessInvocation) -> LifecycleObservation {
        invocations.append(invocation)
        clock?.tick(tickAfterRun)
        if results.isEmpty {
            return LifecycleObservation(launchRequested: true, launchObserved: false, terminationRequested: false, terminationObserved: false, exitStatus: nil, directChildReaped: false)
        }
        return results.removeFirst()
    }
}

private final class FakePathInspector: PathInspector {
    var entries: [String: PathKind]
    init(_ entries: [String: PathKind]) { self.entries = entries }
    func kind(at path: String) -> PathKind { entries[path] ?? .missing }
}

private final class MemorySink: EvidenceSink {
    var records: [String] = []
    let clock: FakeClock
    let tickPerAppend: UInt64
    init(clock: FakeClock, tickPerAppend: UInt64 = 0) { self.clock = clock; self.tickPerAppend = tickPerAppend }
    func append(_ record: String, before deadline: UInt64) -> EvidenceAppendResult {
        guard clock.now < deadline else { return .deadlineExhausted }
        records.append(record)
        clock.tick(tickPerAppend)
        return .appended
    }
}

private struct FailingEvidenceSink: EvidenceSink {
    func append(_ record: String, before deadline: UInt64) -> EvidenceAppendResult { .ioFailure(5) }
}

private struct PartialEvidenceSink: EvidenceSink {
    func append(_ record: String, before deadline: UInt64) -> EvidenceAppendResult { .partialWrite(bytesWritten: 3) }
}

private func ok() -> LifecycleObservation {
    LifecycleObservation(launchRequested: true, launchObserved: true, terminationRequested: false, terminationObserved: false, exitStatus: 0, directChildReaped: true)
}

private func inertExecutor(graceMilliseconds: UInt64 = 50) throws -> InertProcessExecutor {
    let termGrace = try DurationBudget(nanoseconds: graceMilliseconds * 1_000_000)
    let reapGrace = try DurationBudget(argument: "1s")
    let maximumRuntime = try DurationBudget(argument: "3s")
    let limits = try InertProcessLimits(maximumRuntime: maximumRuntime, terminationGrace: termGrace, reapGrace: reapGrace, pollIntervalNanoseconds: 1_000_000)
    let executable = URL(fileURLWithPath: CommandLine.arguments[0], relativeTo: URL(fileURLWithPath: FileManager.default.currentDirectoryPath)).standardizedFileURL.path
    return InertProcessExecutor(allowedExecutables: [executable], limits: limits)
}

private func processInvocation(_ arguments: [String], timeout: String, requiresOutputEvidence: Bool = false) throws -> ProcessInvocation {
    let executable = URL(fileURLWithPath: CommandLine.arguments[0], relativeTo: URL(fileURLWithPath: FileManager.default.currentDirectoryPath)).standardizedFileURL.path
    guard let run = TestRunRoot.current else { throw TestFailure.assertion("child process has no admitted test-root contract") }
    let contract = ["--test-root", authorizedOuterRoot, "--run-id", run.runID, "--reuse-run-root"]
    return try ProcessInvocation(executable: executable, arguments: contract + arguments, timeout: DurationBudget(argument: timeout), requiresOutputEvidence: requiresOutputEvidence)
}

private func runIsolationContractChecks() throws {
    func rejected(_ args: [String], _ label: String) throws {
        try expectThrows({ try TestRunRoot.parse(args) }, "accepted \(label)")
    }
    let validRunID = "vipfin26-f11-0123456789abcdef0123456789abcdef"
    try rejected(["runner", "--test-root", authorizedOuterRoot], "missing run id")
    try rejected(["runner", "--run-id", validRunID], "missing root contract")
    for legacy in ["/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul155-harness-tests",
                   "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/rul156-harness-rehearsal",
                   "/Volumes/VIPRUL142-rul147-20261216-a",
                   "/tmp/rul159-external"] {
        try rejected(["runner", "--test-root", legacy, "--run-id", validRunID], "historical, Stage 2, or external root")
    }
    try rejected(["runner", "--test-root", authorizedOuterRoot, "--run-id", "vipfin26-f11-not-a-uuid"], "malformed run id")
    try rejected(["runner", "--test-root", authorizedOuterRoot, "--run-id", validRunID, "--reuse-run-root", "--run-id", validRunID], "duplicate run-id option")
    let malformedReuse = try TestRunRoot.parse(["runner", "--test-root", authorizedOuterRoot, "--run-id", validRunID, "--reuse-run-root", "unknown", "--rul157-fixture", "no-output"])
    try expectThrows({ try TestRunRoot.validateStartup(malformedReuse) }, "accepted a misplaced fixture selector after run-root reuse")
    let trailingFixtureArg = try TestRunRoot.parse(["runner", "--test-root", authorizedOuterRoot, "--run-id", validRunID, "--reuse-run-root", "--rul157-fixture", "no-output", "unexpected"])
    try expectThrows({ try TestRunRoot.validateStartup(trailingFixtureArg) }, "accepted surplus fixture arguments")
    let surplusEchoArg = try TestRunRoot.parse(["runner", "--test-root", authorizedOuterRoot, "--run-id", validRunID, "--reuse-run-root", "--rul155-fixture", "echo", "a", "b", "c", "d", "e"])
    try expectThrows({ try TestRunRoot.validateStartup(surplusEchoArg) }, "accepted surplus echo fixture arguments")
    try expect(testRootPath == authorizedOuterRoot + "/" + TestRunRoot.current!.runID, "run output root is not the admitted private child")
    try expect(TestRunRoot.current!.runID != validRunID, "active run collided with the existing-child rejection fixture")
    try expectThrows({ try TestRunRoot.admit(["runner", "--test-root", authorizedOuterRoot, "--run-id", TestRunRoot.current!.runID], create: true) }, "reused an existing run child")
    let linkPath = testRootPath + "/root-link"
    try expect(createSymlink(target: testRootPath, path: linkPath) == 0, "could not create in-scope symlink rejection fixture")
    try expectThrows({ try TestRunRoot.openValidatedPrivateDirectory(linkPath) }, "accepted symlink path component")
    let invocation = try processInvocation(["--rul157-fixture", "no-output"], timeout: "1s")
    try expect(Array(invocation.arguments.prefix(5)) == ["--test-root", authorizedOuterRoot, "--run-id", TestRunRoot.current!.runID, "--reuse-run-root"], "child invocation did not receive the same root contract")
    try expect(invocation.arguments.contains("--rul157-fixture"), "child fixture mode was lost after contract propagation")
}

@main
private struct Stage2ExecutionHarnessTests {
    static func main() throws {
        let parsed = try TestRunRoot.parse(CommandLine.arguments)
        let remaining = parsed.remaining
        let startupMode = try TestRunRoot.validateStartup(parsed)
        let admission = try TestRunRoot.admit(CommandLine.arguments, create: true)
        TestRunRoot.current = admission
        if remaining.first == "--rul159-isolation-tests-only" {
            try runIsolationContractChecks()
            print("RUL159_ISOLATION_CONTRACT_CHECKS_PASSED")
            return
        }
        if startupMode == "--rul155-fixture" {
            exit(runFixture(Array(remaining.dropFirst())))
        }
        if startupMode == "--rul157-fixture" {
            exit(runFixture(["rul157-fixture"] + Array(remaining.dropFirst())))
        }
        var count = 0
        let selectedTestSubstring = ProcessInfo.processInfo.environment["VIP_SYNTHETIC_TEST_FILTER"]
        func test(_ name: String, _ body: () throws -> Void) {
            if let selectedTestSubstring, !name.contains(selectedTestSubstring) { return }
            do { try body(); print("PASS \(name)"); count += 1 }
            catch { fputs("FAIL \(name): \(error)\n", stderr); exit(1) }
        }

        test("RUL157 system tool identity contract fails closed on NOT_OBSERVED hashes") {
            let missing = SystemToolIdentityContract(mode: "exact-path-sha256-required-before-admission",
                paths: SystemToolIdentityContract.requiredPaths.map { SystemToolIdentity(path: $0, sha256: nil) })
            try expectThrows({ try missing.validateBaseline() }, "admitted without static identity evidence")
            let complete = SystemToolIdentityContract(mode: "exact-path-sha256-required-before-admission",
                paths: SystemToolIdentityContract.requiredPaths.map { SystemToolIdentity(path: $0, sha256: String(repeating: "a", count: 64)) })
            try complete.validateBaseline()
            let wrong = SystemToolIdentityContract(mode: "exact-path-sha256-required-before-admission",
                paths: [SystemToolIdentity(path: "/tmp/not-authorized", sha256: String(repeating: "a", count: 64))])
            try expectThrows({ try wrong.validateBaseline() }, "accepted a non-exact system utility path inventory")
        }

        test("RUL164 successor manifest digest binds canonical bytes and rejects tampering") {
            let path = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json")
            let bytes = try Data(contentsOf: path)
            let digest = try Stage2SuccessorManifestIntegrity.validate(bytes)
            try expect(digest == "f5dbf91d3873f393fe1095763070444ebf7932cfa610e623b49c0340f6bb0a9a", "successor manifest canonical digest differs")
            let validatedManifest = try Stage2ValidatedSuccessorManifest.load(bytes)
            let manifest = validatedManifest.manifest
            try manifest.validate()
            let captureOutputs = manifest.operations.first { $0.id == Stage2OperationID.captureSentinelIdentitiesBefore.rawValue }?.outputs ?? []
            try expect(captureOutputs == ["userSentinelParent.device", "userSentinelParent.inode", "userSentinel.device", "userSentinel.inode",
                "tmpSentinelParent.device", "tmpSentinelParent.inode", "tmpSentinel.device", "tmpSentinel.inode"], "F34 outputs are missing, reordered or ambiguous")
            try expect(manifest.operations.first { $0.id == Stage2OperationID.stopAndReapDirectChildren.rawValue }?.outputs?.contains("descendant-NOT_OBSERVED-unless-measured") == true,
                "descendant observation output correction is absent")
            var missingProducer = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
            var missingProducerOperations = missingProducer["operations"] as! [[String: Any]]
            let captureIndex = missingProducerOperations.firstIndex { $0["id"] as? String == Stage2OperationID.captureSentinelIdentitiesBefore.rawValue }!
            var captureDescriptor = missingProducerOperations[captureIndex]
            captureDescriptor["outputs"] = [String]()
            missingProducerOperations[captureIndex] = captureDescriptor
            missingProducer["operations"] = missingProducerOperations
            try expectThrows({ try JSONDecoder().decode(Stage2Manifest.self, from: JSONSerialization.data(withJSONObject: missingProducer)).validate() },
                "accepted a dynamic app argument after its producer outputs were removed")
            var duplicateProducer = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
            var duplicateProducerOperations = duplicateProducer["operations"] as! [[String: Any]]
            let duplicateCaptureIndex = duplicateProducerOperations.firstIndex { $0["id"] as? String == Stage2OperationID.captureSentinelIdentitiesBefore.rawValue }!
            var duplicateCapture = duplicateProducerOperations[duplicateCaptureIndex]
            duplicateCapture["outputs"] = captureOutputs + [captureOutputs[0]]
            duplicateProducerOperations[duplicateCaptureIndex] = duplicateCapture
            duplicateProducer["operations"] = duplicateProducerOperations
            try expectThrows({ try JSONDecoder().decode(Stage2Manifest.self, from: JSONSerialization.data(withJSONObject: duplicateProducer)).validate() },
                "accepted an ambiguous duplicate producer output")
            var missingDependency = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
            var dependencyOperations = missingDependency["operations"] as! [[String: Any]]
            let appIndex = dependencyOperations.firstIndex { $0["id"] as? String == Stage2OperationID.singleAppHelperSandboxAttempt.rawValue }!
            var appDescriptor = dependencyOperations[appIndex]
            appDescriptor["dependsOn"] = (appDescriptor["dependsOn"] as! [String]).filter { $0 != Stage2OperationID.captureSentinelIdentitiesBefore.rawValue }
            dependencyOperations[appIndex] = appDescriptor
            missingDependency["operations"] = dependencyOperations
            try expectThrows({ try JSONDecoder().decode(Stage2Manifest.self, from: JSONSerialization.data(withJSONObject: missingDependency)).validate() },
                "accepted a dynamic app argument without a producer dependency path")
            var changed = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
            changed["revisionPurpose"] = "tampered"
            let tampered = try JSONSerialization.data(withJSONObject: changed)
            try expectThrows({ try Stage2SuccessorManifestIntegrity.validate(tampered) }, "accepted a changed manifest under its old digest")
            let predecessor = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            try expect(SHA256.hash(data: Data(contentsOf: predecessor)).map { String(format: "%02x", $0) }.joined()
                == "ea66c5d5cb08479d1d5c743fab4637cb77a618a7266def61ad543b5ebf404235", "historical predecessor bytes changed")

            let pathByPrefix: [String: (String, String, UInt64, UInt64, String?)] = ["userSentinelParent": (manifest.paths.userSentinelParent, "directory", UInt64.max, UInt64.max - 1, nil),
                "userSentinel": (manifest.paths.userSentinel, "regularFile", UInt64.max - 2, UInt64.max - 3, SHA256.hash(data: Data([0x56])).map { String(format: "%02x", $0) }.joined()),
                "tmpSentinelParent": (manifest.paths.tmpSentinelParent, "directory", UInt64.max - 4, UInt64.max - 5, nil as String?),
                "tmpSentinel": (manifest.paths.tmpSentinel, "regularFile", UInt64.max - 6, UInt64.max - 7, SHA256.hash(data: Data([0x56])).map { String(format: "%02x", $0) }.joined())]
            var evidence: [String: Stage2EvidenceAssertion] = ["evidence.scratchVolumeUUID": Stage2EvidenceAssertion(outputID: "evidence.scratchVolumeUUID", value: .uuid("00000000-0000-0000-0000-000000000001"), classification: .measured)]
            for (prefix, record) in pathByPrefix {
                let size: UInt64 = record.1 == "regularFile" ? 1 : 0
                for suffix in ["device", "inode"] {
                    let assertion = Stage2EvidenceAssertion(outputID: prefix + "." + suffix,
                        value: .filesystemIdentity(path: record.0, device: record.2, inode: record.3, kind: record.1, size: size, sha256: record.4),
                        classification: .measured)
                    evidence[assertion.outputID] = assertion
                }
            }
            let plan = try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest, priorEvidence: evidence)
            guard case .launchQualificationApp(_, let arguments) = plan.action else { throw TestFailure.assertion("app operation was not mapped to the app launch action") }
            let literals = arguments.compactMap { if case .literal(let value) = $0 { return value }; return nil }
            try expect(literals.count == arguments.count && literals.contains(String(UInt64.max)) && literals.contains(String(UInt64.max - 7)),
                "typed evidence did not resolve to lossless decimal UInt64 app arguments")
            var missing = evidence
            missing.removeValue(forKey: "tmpSentinel.inode")
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest, priorEvidence: missing) },
                "built app arguments with a missing identity output")
            var wrongPath = evidence
            wrongPath["userSentinel.device"] = Stage2EvidenceAssertion(outputID: "userSentinel.device",
                value: .filesystemIdentity(path: "/wrong/sentinel", device: 1, inode: 2, kind: "regularFile", size: 1, sha256: pathByPrefix["userSentinel"]!.4), classification: .measured)
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest, priorEvidence: wrongPath) },
                "built app arguments from evidence tied to the wrong path")
            var wrongType = evidence
            wrongType["userSentinel.device"] = Stage2EvidenceAssertion(outputID: "userSentinel.device",
                value: .filesystemIdentity(path: manifest.paths.userSentinel, device: 1, inode: 2, kind: "directory", size: 0, sha256: nil), classification: .measured)
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest, priorEvidence: wrongType) },
                "built app arguments from an identity with the wrong filesystem type")
            var duplicateIdentity = evidence
            let userSentinel = evidence["userSentinel.device"]!
            let tmpSentinel = evidence["tmpSentinel.device"]!
            guard case .filesystemIdentity(_, let duplicateDevice, let duplicateInode, _, _, _) = userSentinel.value,
                  case .filesystemIdentity(let tmpPath, _, _, let tmpKind, let tmpSize, let tmpHash) = tmpSentinel.value else {
                throw TestFailure.assertion("synthetic sentinel identity fixture shape changed")
            }
            for suffix in ["device", "inode"] {
                duplicateIdentity["tmpSentinel." + suffix] = Stage2EvidenceAssertion(outputID: "tmpSentinel." + suffix,
                    value: .filesystemIdentity(path: tmpPath, device: duplicateDevice, inode: duplicateInode,
                        kind: tmpKind, size: tmpSize, sha256: tmpHash), classification: .measured)
            }
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest, priorEvidence: duplicateIdentity) },
                "built app arguments after two filesystem objects shared one device/inode identity")
        }

        test("RUL164 no-follow sentinel capture returns eight paired typed outputs") {
            let root = testRootPath + "/identity-fixtures"
            let userParent = root + "/user"
            let tmpParent = root + "/tmp"
            try FileManager.default.createDirectory(atPath: userParent, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
            try FileManager.default.createDirectory(atPath: tmpParent, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
            let userFile = userParent + "/sentinel.bin"
            let tmpFile = tmpParent + "/sentinel.bin"
            try Data([0x56]).write(to: URL(fileURLWithPath: userFile), options: .withoutOverwriting)
            try Data([0x56]).write(to: URL(fileURLWithPath: tmpFile), options: .withoutOverwriting)
            let paths = [userParent, userFile, tmpParent, tmpFile]
            let assertions = try Stage2NoFollowSentinelIdentityCapture.capture(paths: paths)
            try expect(assertions.count == 8 && Set(assertions.map(\.outputID)).count == 8, "capture did not produce exactly eight unique outputs")
            for prefix in ["userSentinelParent", "userSentinel", "tmpSentinelParent", "tmpSentinel"] {
                let pair = assertions.filter { $0.outputID.hasPrefix(prefix + ".") }
                try expect(pair.count == 2 && pair[0].value == pair[1].value, "device and inode outputs did not bind the same observed path identity")
            }
            _ = unlink(userFile)
            try Data([0x57]).write(to: URL(fileURLWithPath: userFile), options: .withoutOverwriting)
            try expectThrows({ try Stage2NoFollowSentinelIdentityCapture.capture(paths: paths) }, "accepted a wrong sentinel content byte")
            let linkParent = root + "/link"
            try FileManager.default.createDirectory(atPath: linkParent, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
            let linkPath = root + "/symlink"
            try FileManager.default.createSymbolicLink(atPath: linkPath, withDestinationPath: linkParent)
            try expectThrows({ try Stage2NoFollowSentinelIdentityCapture.capture(paths: [linkPath, userFile, tmpParent, tmpFile]) }, "followed a symlinked identity path")
        }

        test("RUL164 activation record enforces strict local binding and external trust boundary") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json")
            let validatedManifest = try Stage2ValidatedSuccessorManifest.load(Data(contentsOf: manifestPath))
            let manifest = validatedManifest.manifest
            let toolIdentities = Stage2SystemToolBaseline.ordered.map { Stage2SystemToolActivationIdentity(path: $0.path, sha256: $0.sha256) }
            let artifacts = ["app": manifest.acceptedArtifacts.appExecutableSha256,
                "helper": manifest.acceptedArtifacts.helperExecutableSha256,
                "control": manifest.acceptedArtifacts.loopbackControlSha256,
                "bundleManifest": manifest.acceptedArtifacts.bundleManifestSha256,
                "appEntitlements": manifest.acceptedArtifacts.appEntitlementSha256,
                "helperEntitlements": manifest.acceptedArtifacts.helperEntitlementSha256]
            let deadlines: [String: UInt64] = ["globalBudgetNs": 180_000_000_000, "operationalStopStartOffsetNs": 150_000_000_000,
                "stopReapReserveNs": 30_000_000_000, "termGraceMaxNs": 5_000_000_000,
                "directChildReapMaxNs": 10_000_000_000, "postAttemptEvidenceMaxNs": 30_000_000_000,
                "separateDetachMaxNs": 10_000_000_000]
            let operations = Stage2OperationID.allCases.filter { $0 != .optionalExactVolumeDetach }.map(\.rawValue)
            let filesystemScope = [manifest.paths.stage2Root, manifest.paths.sparseImage, manifest.paths.mountPoint,
                manifest.paths.userSentinelParent, manifest.paths.userSentinel, manifest.paths.tmpSentinelParent, manifest.paths.tmpSentinel]
            let endpoints = manifest.allowedEndpoints
            let abortRules = ["one attempt only", "stop on missing prerequisite or mismatched identity", "preserve all evidence", "no retry"]
            let contract = try Stage2ActivationContract.bind(validatedManifest: validatedManifest,
                operationalSourceCommit: String(repeating: "a", count: 40), operationalSourceTree: String(repeating: "b", count: 40),
                buildInputCommitmentSHA256: String(repeating: "d", count: 64),
                compiledLauncherSHA256: String(repeating: "c", count: 64), architectDirectiveID: "VIP-RUL-150",
                ownerApprovalEvidenceReference: "synthetic-owner-approval-reference", optionalDetachAuthorized: false)
            try expect(contract.acceptedArtifacts == artifacts && contract.allowedOperations == operations &&
                contract.filesystemMutationScope == filesystemScope && contract.loopbackEndpoints == endpoints &&
                contract.deadlines == deadlines && contract.abortAndPreservationRules == abortRules,
                "activation contract builder diverged from the frozen manifest")
            let toolRecords = toolIdentities.map { ["path": $0.path, "sha256": $0.sha256] }
            let record: [String: Any] = ["schema": "vip.rul168.stage2.activation-record.v2", "attemptId": contract.attemptID,
                "architectDirectiveId": contract.architectDirectiveID, "ownerApprovalEvidenceReference": contract.ownerApprovalEvidenceReference,
                "successorManifestSHA256": contract.successorManifestSHA256, "operationalSourceCommit": contract.operationalSourceCommit,
                "operationalSourceTree": contract.operationalSourceTree, "buildInputCommitmentSHA256": contract.buildInputCommitmentSHA256,
                "compiledLauncherSHA256": contract.compiledLauncherSHA256,
                "acceptedArtifacts": artifacts, "systemToolIdentities": toolRecords, "durableAdmissionMarkerPath": contract.durableAdmissionMarkerPath,
                "allowedOperations": operations, "filesystemMutationScope": filesystemScope, "loopbackEndpoints": endpoints,
                "deadlines": deadlines, "abortAndPreservationRules": abortRules, "optionalDetachAuthorized": false,
                "trustModel": ["humanOwnerAuthentication": "EXTERNAL_TO_LAUNCHER", "localExecutionContractValidation": "REQUIRED",
                    "selfAssertedRecordIsNotIndependentOwnerAuthentication": true]]
            let bytes = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys, .withoutEscapingSlashes])
            let validated = try Stage2ActivationRecordValidator.validate(bytes, against: contract)
            try expect(validated.digest.count == 64 && validated.attemptID == contract.attemptID,
                "synthetic record did not bind a canonical digest and exact attempt")
            let admission = Stage2TestAdmissionBackend()
            let sequence = try Stage2OperationSequence.run(manifest, backend: Stage2RecordingBackend(manifest: manifest),
                admission: admission, activationRecord: validated)
            try expect(sequence.succeeded && sequence.activationRecordDigest == validated.digest && admission.activationRecordDigest == validated.digest,
                "activation digest was not carried through ordered admission evidence")
            let markerName = "attempt-\(TestRunRoot.current!.runID).consumed"
            try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath))
                .consume(TestRunRoot.current!.runID, activationRecordDigest: validated.digest)
            let markerBytes = try Data(contentsOf: URL(fileURLWithPath: testRootPath + "/" + markerName))
            try expect(String(decoding: markerBytes, as: UTF8.self).contains("activation-record-sha256:\(validated.digest)"),
                "synthetic durable admission marker omitted the validated activation digest")
            try expectThrows({ try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath))
                .consume(TestRunRoot.current!.runID, activationRecordDigest: validated.digest) }, "replayed a consumed synthetic activation")
            var unknown = record
            unknown["runtimeOverride"] = true
            try expectThrows({ try Stage2ActivationRecordValidator.validate(try JSONSerialization.data(withJSONObject: unknown, options: [.sortedKeys, .withoutEscapingSlashes]), against: contract) },
                "accepted an unknown activation field")
            var mismatched = record
            mismatched["compiledLauncherSHA256"] = String(repeating: "d", count: 64)
            try expectThrows({ try Stage2ActivationRecordValidator.validate(try JSONSerialization.data(withJSONObject: mismatched, options: [.sortedKeys, .withoutEscapingSlashes]), against: contract) },
                "accepted a compiled-launcher identity mismatch")
            try expect(validated.ownerApprovalEvidenceReference == "synthetic-owner-approval-reference",
                "validator output should retain an evidence reference without claiming human authentication")
        }

        test("RUL164 operational dispatch is absent from development and test builds") {
            try expect(!Stage2BuildMode.operationalDispatchAvailable,
                "development/test executable was compiled with operational dispatch enabled")
        }

#if VIP_STAGE2_OPERATIONAL_BUILD
        test("VIP-RUL-168 launcher accepts only the fixed invocation and rejects duplicates") {
            let fixed = Stage2OperationalArgumentParser.fixedActivationRecordPath
            let parsed = try Stage2OperationalArgumentParser.parse(["--activation-record", fixed])
            try expect(parsed.activationRecordPath == fixed && !parsed.requestSeparateDetach,
                "did not preserve the fixed activation input contract")
            try expect(try Stage2OperationalArgumentParser.parse(["--activation-record", fixed, "--detach-after-evidence"]).requestSeparateDetach,
                "did not parse the one separately authorized detach request")
            for args in [
                [String](), ["--unknown"], ["--activation-record", "/tmp/activation.json"],
                ["--activation-record", fixed, "--unknown"],
                ["--activation-record", fixed, "--detach-after-evidence", "--detach-after-evidence"],
                ["--activation-record", fixed, "--activation-record", fixed],
            ] {
                try expectThrows({ try Stage2OperationalArgumentParser.parse(args) }, "accepted malformed, duplicate, or caller-selected invocation data")
            }
        }

        test("VIP-RUL-168 bounded activation input rejects missing and oversized bytes") {
            try expectThrows({ try Stage2OperationalLauncher.validateBoundedActivation(nil) }, "accepted a missing activation record")
            try expectThrows({ try Stage2OperationalLauncher.validateBoundedActivation(
                Data(repeating: 0x41, count: Stage2OperationalLauncher.maximumActivationRecordBytes + 1)) },
                "accepted an activation record larger than the frozen input limit")
            try expect(Stage2OperationalLauncher.exitCode(for: Stage2OperationalLauncherError.activationRecordMissing) == 66,
                "missing activation rejection lost its attributable exit code")
        }

        test("VIP-RUL-168 activation binds source, manifest, build input, and actual launcher identities") {
            let path = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json")
            let manifestBytes = try Data(contentsOf: path)
            let validatedManifest = try Stage2ValidatedSuccessorManifest.load(manifestBytes)
            let buildIdentity = Stage2OperationalBuildIdentity(sourceCommit: String(repeating: "a", count: 40),
                sourceTree: String(repeating: "b", count: 40), manifestSHA256: validatedManifest.sha256,
                buildInputCommitmentSHA256: String(repeating: "d", count: 64))
            let launcherSHA256 = String(repeating: "c", count: 64)
            let directive = "VIP-RUL-168"
            let approvalReference = "synthetic-external-owner-attestation-reference"
            let contract = try Stage2ActivationContract.bind(validatedManifest: validatedManifest,
                operationalSourceCommit: buildIdentity.sourceCommit, operationalSourceTree: buildIdentity.sourceTree,
                buildInputCommitmentSHA256: buildIdentity.buildInputCommitmentSHA256,
                compiledLauncherSHA256: launcherSHA256, architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference, optionalDetachAuthorized: false)
            let record: [String: Any] = [
                "schema": "vip.rul168.stage2.activation-record.v2", "attemptId": contract.attemptID,
                "architectDirectiveId": directive, "ownerApprovalEvidenceReference": approvalReference,
                "successorManifestSHA256": contract.successorManifestSHA256,
                "operationalSourceCommit": contract.operationalSourceCommit,
                "operationalSourceTree": contract.operationalSourceTree,
                "buildInputCommitmentSHA256": contract.buildInputCommitmentSHA256,
                "compiledLauncherSHA256": contract.compiledLauncherSHA256,
                "acceptedArtifacts": contract.acceptedArtifacts,
                "systemToolIdentities": contract.systemToolIdentities.map { ["path": $0.path, "sha256": $0.sha256] },
                "durableAdmissionMarkerPath": contract.durableAdmissionMarkerPath,
                "allowedOperations": contract.allowedOperations,
                "filesystemMutationScope": contract.filesystemMutationScope,
                "loopbackEndpoints": contract.loopbackEndpoints,
                "deadlines": contract.deadlines,
                "abortAndPreservationRules": contract.abortAndPreservationRules,
                "optionalDetachAuthorized": false,
                "trustModel": ["humanOwnerAuthentication": "EXTERNAL_TO_LAUNCHER",
                    "localExecutionContractValidation": "REQUIRED",
                    "selfAssertedRecordIsNotIndependentOwnerAuthentication": true],
            ]
            let activationBytes = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys, .withoutEscapingSlashes])
            let args = try Stage2OperationalArgumentParser.parse(["--activation-record", Stage2OperationalArgumentParser.fixedActivationRecordPath])
            let context = try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: args, buildIdentity: buildIdentity,
                observedLauncherSHA256: launcherSHA256, architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference)
            try expect(context.validatedActivation.digest.count == 64 &&
                context.validatedActivation.contract.buildInputCommitmentSHA256 == buildIdentity.buildInputCommitmentSHA256,
                "activation digest or build input commitment was not bound")

            for (field, badValue) in [("operationalSourceCommit", String(repeating: "e", count: 40)),
                                      ("operationalSourceTree", String(repeating: "f", count: 40)),
                                      ("buildInputCommitmentSHA256", String(repeating: "0", count: 64)),
                                      ("compiledLauncherSHA256", String(repeating: "1", count: 64))] {
                var changed = record
                changed[field] = badValue
                let tampered = try JSONSerialization.data(withJSONObject: changed, options: [.sortedKeys, .withoutEscapingSlashes])
                try expectThrows({ try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                    activationBytes: tampered, arguments: args, buildIdentity: buildIdentity,
                    observedLauncherSHA256: launcherSHA256, architectDirectiveID: directive,
                    ownerApprovalEvidenceReference: approvalReference) }, "accepted mismatched \(field)")
            }
            let wrongManifestIdentity = Stage2OperationalBuildIdentity(sourceCommit: buildIdentity.sourceCommit,
                sourceTree: buildIdentity.sourceTree, manifestSHA256: String(repeating: "0", count: 64),
                buildInputCommitmentSHA256: buildIdentity.buildInputCommitmentSHA256)
            try expectThrows({ try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: args, buildIdentity: wrongManifestIdentity,
                observedLauncherSHA256: launcherSHA256, architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference) }, "accepted a successor manifest identity mismatch")
            try expectThrows({ try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: args, buildIdentity: buildIdentity,
                observedLauncherSHA256: String(repeating: "9", count: 64), architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference) }, "accepted a runtime executable digest mismatch")
        }

        test("VIP-RUL-168 shared sequence keeps preflight before admission and carries activation digest") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json")
            let manifestBytes = try Data(contentsOf: manifestPath)
            let validatedManifest = try Stage2ValidatedSuccessorManifest.load(manifestBytes)
            let buildIdentity = Stage2OperationalBuildIdentity(sourceCommit: String(repeating: "a", count: 40),
                sourceTree: String(repeating: "b", count: 40), manifestSHA256: validatedManifest.sha256,
                buildInputCommitmentSHA256: String(repeating: "d", count: 64))
            let binarySHA = String(repeating: "c", count: 64)
            let directive = "VIP-RUL-168", approvalReference = "synthetic-external-owner-attestation-reference"
            let contract = try Stage2ActivationContract.bind(validatedManifest: validatedManifest,
                operationalSourceCommit: buildIdentity.sourceCommit, operationalSourceTree: buildIdentity.sourceTree,
                buildInputCommitmentSHA256: buildIdentity.buildInputCommitmentSHA256, compiledLauncherSHA256: binarySHA,
                architectDirectiveID: directive, ownerApprovalEvidenceReference: approvalReference,
                optionalDetachAuthorized: true)
            let record: [String: Any] = [
                "schema": "vip.rul168.stage2.activation-record.v2", "attemptId": contract.attemptID,
                "architectDirectiveId": directive, "ownerApprovalEvidenceReference": approvalReference,
                "successorManifestSHA256": contract.successorManifestSHA256,
                "operationalSourceCommit": contract.operationalSourceCommit,
                "operationalSourceTree": contract.operationalSourceTree,
                "buildInputCommitmentSHA256": contract.buildInputCommitmentSHA256,
                "compiledLauncherSHA256": contract.compiledLauncherSHA256,
                "acceptedArtifacts": contract.acceptedArtifacts,
                "systemToolIdentities": contract.systemToolIdentities.map { ["path": $0.path, "sha256": $0.sha256] },
                "durableAdmissionMarkerPath": contract.durableAdmissionMarkerPath,
                "allowedOperations": contract.allowedOperations,
                "filesystemMutationScope": contract.filesystemMutationScope,
                "loopbackEndpoints": contract.loopbackEndpoints, "deadlines": contract.deadlines,
                "abortAndPreservationRules": contract.abortAndPreservationRules,
                "optionalDetachAuthorized": true,
                "trustModel": ["humanOwnerAuthentication": "EXTERNAL_TO_LAUNCHER",
                    "localExecutionContractValidation": "REQUIRED",
                    "selfAssertedRecordIsNotIndependentOwnerAuthentication": true],
            ]
            let activationBytes = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys, .withoutEscapingSlashes])
            let args = try Stage2OperationalArgumentParser.parse(["--activation-record", Stage2OperationalArgumentParser.fixedActivationRecordPath])
            let context = try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: args, buildIdentity: buildIdentity,
                observedLauncherSHA256: binarySHA, architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference)
            let detachArgs = try Stage2OperationalArgumentParser.parse(["--activation-record",
                Stage2OperationalArgumentParser.fixedActivationRecordPath, "--detach-after-evidence"])
            let detachContext = try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: detachArgs, buildIdentity: buildIdentity,
                observedLauncherSHA256: binarySHA, architectDirectiveID: directive,
                ownerApprovalEvidenceReference: approvalReference)
            let admission = Stage2TestAdmissionBackend()
            let backend = Stage2RecordingBackend(manifest: validatedManifest.manifest,
                failingOperation: .verifyAppSignature)
            let failed = try Stage2OperationalLauncher.execute(detachContext, backend: backend, admission: admission)
            try expect(!failed.sequence.succeeded && failed.detach == nil && admission.calls == 0 &&
                Stage2OperationalLauncher.exitCode(for: failed.sequence) == 70 &&
                Stage2OperationalLauncher.failureSummary(for: failed.sequence).contains("verify-app-signature") &&
                Stage2OperationalLauncher.failureSummary(for: failed.sequence).contains("synthetic_failure"),
                "failed read-only preflight admission ordering or failure/exit attribution was lost")
            let passingAdmission = Stage2TestAdmissionBackend()
            let passingBackend = Stage2RecordingBackend(manifest: validatedManifest.manifest)
            let passed = try Stage2OperationalLauncher.execute(context, backend: passingBackend, admission: passingAdmission)
            try expect(passed.sequence.succeeded && passingAdmission.activationRecordDigest == context.validatedActivation.digest,
                "shared sequence did not bind the validated activation digest at admission")
        }

        test("VIP-RUL-168 wrong proposed attempt and unauthorized detach fail closed") {
            let path = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json")
            let bytes = try Data(contentsOf: path)
            var wrong = try JSONSerialization.jsonObject(with: bytes) as! [String: Any]
            wrong["proposedAttemptId"] = Stage2OperationalLauncher.consumedAttemptID
            var integrity = wrong["integrity"] as! [String: Any]
            integrity["canonicalPayloadSHA256"] = ""
            wrong["integrity"] = integrity
            let payload = try JSONSerialization.data(withJSONObject: wrong, options: [.sortedKeys, .withoutEscapingSlashes])
            let recomputedDigest = try Stage2SuccessorManifestIntegrity.canonicalPayloadDigest(payload)
            integrity["canonicalPayloadSHA256"] = recomputedDigest
            wrong["integrity"] = integrity
            let wrongBytes = try JSONSerialization.data(withJSONObject: wrong, options: [.sortedKeys, .withoutEscapingSlashes])
            try expect(try Stage2SuccessorManifestIntegrity.validate(wrongBytes) == recomputedDigest,
                "consumed-attempt rejection fixture does not carry a valid successor manifest digest")
            try expectThrows({ try Stage2ValidatedSuccessorManifest.load(wrongBytes) },
                "accepted the permanently consumed original attempt as the proposed one")
            let detachArgs = try Stage2OperationalArgumentParser.parse(["--activation-record",
                Stage2OperationalArgumentParser.fixedActivationRecordPath, "--detach-after-evidence"])
            let validated = try Stage2ValidatedSuccessorManifest.load(bytes)
            let identity = Stage2OperationalBuildIdentity(sourceCommit: String(repeating: "a", count: 40),
                sourceTree: String(repeating: "b", count: 40), manifestSHA256: validated.sha256,
                buildInputCommitmentSHA256: String(repeating: "d", count: 64))
            let contract = try Stage2ActivationContract.bind(validatedManifest: validated,
                operationalSourceCommit: identity.sourceCommit, operationalSourceTree: identity.sourceTree,
                buildInputCommitmentSHA256: identity.buildInputCommitmentSHA256,
                compiledLauncherSHA256: String(repeating: "c", count: 64), architectDirectiveID: "VIP-RUL-168",
                ownerApprovalEvidenceReference: "synthetic-external-owner-attestation-reference",
                optionalDetachAuthorized: false)
            let record: [String: Any] = [
                "schema": "vip.rul168.stage2.activation-record.v2", "attemptId": contract.attemptID,
                "architectDirectiveId": contract.architectDirectiveID,
                "ownerApprovalEvidenceReference": contract.ownerApprovalEvidenceReference,
                "successorManifestSHA256": contract.successorManifestSHA256,
                "operationalSourceCommit": contract.operationalSourceCommit,
                "operationalSourceTree": contract.operationalSourceTree,
                "buildInputCommitmentSHA256": contract.buildInputCommitmentSHA256,
                "compiledLauncherSHA256": contract.compiledLauncherSHA256,
                "acceptedArtifacts": contract.acceptedArtifacts,
                "systemToolIdentities": contract.systemToolIdentities.map { ["path": $0.path, "sha256": $0.sha256] },
                "durableAdmissionMarkerPath": contract.durableAdmissionMarkerPath,
                "allowedOperations": contract.allowedOperations,
                "filesystemMutationScope": contract.filesystemMutationScope,
                "loopbackEndpoints": contract.loopbackEndpoints, "deadlines": contract.deadlines,
                "abortAndPreservationRules": contract.abortAndPreservationRules,
                "optionalDetachAuthorized": false,
                "trustModel": ["humanOwnerAuthentication": "EXTERNAL_TO_LAUNCHER",
                    "localExecutionContractValidation": "REQUIRED",
                    "selfAssertedRecordIsNotIndependentOwnerAuthentication": true],
            ]
            let activation = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys, .withoutEscapingSlashes])
            try expectThrows({ try Stage2OperationalLauncher.prepare(manifestBytes: bytes,
                activationBytes: activation, arguments: detachArgs, buildIdentity: identity,
                observedLauncherSHA256: String(repeating: "c", count: 64),
                architectDirectiveID: "VIP-RUL-168",
                ownerApprovalEvidenceReference: "synthetic-external-owner-attestation-reference") },
                "accepted detach without its separate activation grant")
        }
#endif

        test("RUL161 shared operation sequence is typed, ordered, and omits separately authorized detach") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let trace = Stage2SequenceTrace()
            let admission = Stage2TestAdmissionBackend(trace: trace)
            let backend = Stage2RecordingBackend(manifest: manifest, trace: trace)
            let result = try Stage2OperationSequence.run(manifest, backend: backend, admission: admission)
            let expected = manifest.operations.compactMap { descriptor in
                descriptor.id == Stage2OperationID.optionalExactVolumeDetach.rawValue ? nil : Stage2OperationID(rawValue: descriptor.id)
            }
            let explicitInventory = ["verify-app-signature", "verify-app-executable-hash", "verify-helper-executable-hash",
                "verify-control-executable-hash", "verify-canonical-bundle-manifest", "verify-entitlement-digests",
                "preflight-exact-paths", "create-attempt-evidence-root", "create-apfs-sparse-image", "create-mountpoint",
                "attach-scratch-image", "capture-volume-identity", "read-volume-uuid", "capture-scratch-capacity-before",
                "capture-mount-identity", "create-sentinel-parent-directories", "create-exclusive-sentinel-files",
                "capture-sentinel-identities-before", "start-loopback-control", "verify-loopback-readiness",
                "positive-control-loopback-endpoints", "single-app-helper-sandbox-attempt", "stop-and-reap-direct-children",
                "post-attempt-read-only-evidence-capture", "optional-exact-volume-detach"]
            try expect(Stage2OperationID.allCases.map(\.rawValue) == explicitInventory,
                       "typed operation inventory differs from the frozen 25-operation contract")
            try expect(explicitInventory == Stage2Manifest.orderedOperationIDs,
                       "manifest operation IDs differ from the frozen explicit inventory")
            try expect(result.succeeded && result.completed.map(\.operation) == expected && backend.calls == expected,
                       "shared sequence did not preserve frozen order or dispatched optional detach")
            try expect(result.attemptStart == 700 && admission.calls == 1 &&
                       trace.events[7] == "admission" && trace.events[8] == "operation:create-attempt-evidence-root",
                       "authority/admission boundary did not occur between read-only preflight and first mutation")
            let expectedOutputMap: [String: [String]] = [
                "verify-app-signature": ["signature-verification/app"],
                "verify-app-executable-hash": ["identity/app-executable"],
                "verify-helper-executable-hash": ["identity/helper-executable"],
                "verify-control-executable-hash": ["identity/loopback-control"],
                "verify-canonical-bundle-manifest": ["identity/bundle-manifest"],
                "verify-entitlement-digests": ["identity/effective-entitlements"],
                "preflight-exact-paths": ["preflight/path-component-identities"],
                "create-attempt-evidence-root": [],
                "create-apfs-sparse-image": [],
                "create-mountpoint": [],
                "attach-scratch-image": [],
                "capture-volume-identity": [],
                "read-volume-uuid": ["evidence.scratchVolumeUUID"],
                "capture-scratch-capacity-before": [],
                "capture-mount-identity": [],
                "create-sentinel-parent-directories": [],
                "create-exclusive-sentinel-files": [],
                "capture-sentinel-identities-before": [],
                "start-loopback-control": [],
                "verify-loopback-readiness": ["evidence.listenersReady"],
                "positive-control-loopback-endpoints": [],
                "single-app-helper-sandbox-attempt": [],
                "stop-and-reap-direct-children": ["termination-requested", "termination-observed", "exit-status", "direct-child-reaped", "descendant-NOT_OBSERVED-unless-measured"],
                "post-attempt-read-only-evidence-capture": [],
                "optional-exact-volume-detach": []
            ]
            let observedOutputMap = Dictionary(uniqueKeysWithValues: manifest.operations.map { ($0.id, $0.outputs ?? []) })
            try expect(observedOutputMap == expectedOutputMap && expectedOutputMap.count == Stage2OperationID.allCases.count,
                       "frozen operation-to-output ownership differs from the explicit 25-operation test contract")
        }

        test("RUL161 operational planner ignores descriptor executable and argv and rejects detach") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let original = try Data(contentsOf: manifestPath)
            let poisoned = String(decoding: original, as: UTF8.self)
                .replacingOccurrences(of: "/usr/bin/codesign", with: "/tmp/untrusted-codesign")
                .replacingOccurrences(of: "--verify", with: "--attacker-controlled")
            let poisonedManifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(poisoned.utf8))
            let manifest = poisonedManifest
            try manifest.validate()
            try expect(manifest.paths.stage2Root == "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/rul156-20261216-b", "frozen stage2 path differs")
            try expect(manifest.operations[0].outputs == Stage2OperationID.verifyAppSignature.expectedOutputIDs, "first output binding differs")
            try expect(manifest.proposedAttemptId == "rul156-20261216-b" && manifest.consumedAttemptId == "rul147-20261216-a", "attempt identifiers differ")
            try expect(manifest.paths.mountPoint == "/Volumes/VIPRUL142-rul156-20261216-b", "frozen mount path differs")
            let plan = try Stage2OperationalPlanBuilder.make(.verifyAppSignature, manifest: manifest)
            try expect(plan.action == .process(executable: "/usr/bin/codesign", arguments: ["--verify", "--deep", "--strict", "--verbose=2", "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app"]),
                       "operational plan copied a manifest executable or argv value")
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.optionalExactVolumeDetach, manifest: manifest) },
                             "optional detach was made available without an authenticated separate authority")
            try expectThrows({ try Stage2OperationalPlanBuilder.make(.singleAppHelperSandboxAttempt, manifest: manifest) },
                "built the v2 evidence-bound app action from the historical v1 manifest")
            for operation in Stage2OperationID.allCases where operation != .optionalExactVolumeDetach && operation != .singleAppHelperSandboxAttempt {
                let operationPlan: Stage2OperationalPlan
                do { operationPlan = try Stage2OperationalPlanBuilder.make(operation, manifest: manifest) }
                catch { throw error }
                try expect(operationPlan.operation == operation && operationPlan.expectedOutputIDs == operation.expectedOutputIDs,
                           "planner did not produce a typed plan for \\(operation.rawValue)")
            }
        }

        test("RUL164 shared sequence enters cleanup after the first unsuccessful attempt operation") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let stopAt = Stage2OperationID.createAPFSSparseImage
            let backend = Stage2RecordingBackend(manifest: manifest, failingOperation: stopAt)
            let result = try Stage2OperationSequence.run(manifest, backend: backend, admission: Stage2TestAdmissionBackend())
            try expect(result.stoppedAt == stopAt && backend.calls.suffix(2).elementsEqual([.stopAndReapDirectChildren, .postAttemptReadOnlyEvidenceCapture]),
                       "sequence failed to skip remaining mutations and run bounded cleanup/evidence capture")
            try expect(!result.succeeded && result.completed.count == backend.calls.count &&
                       !backend.calls.contains(.createMountpoint),
                       "failed operation result was lost or a later mutation was dispatched")
        }

        test("RUL164 app-attempt failure is followed only by stop, reap, and evidence capture") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let failedAttempt = Stage2OperationID.singleAppHelperSandboxAttempt
            let backend = Stage2RecordingBackend(manifest: manifest, failingOperation: failedAttempt)
            let result = try Stage2OperationSequence.run(manifest, backend: backend, admission: Stage2TestAdmissionBackend())
            try expect(result.stoppedAt == failedAttempt && backend.calls.suffix(2).elementsEqual([.stopAndReapDirectChildren, .postAttemptReadOnlyEvidenceCapture]),
                       "sandbox-attempt failure skipped mandatory cleanup or dispatched another operation")
            try expect(!result.succeeded && !backend.calls.contains(.optionalExactVolumeDetach),
                       "failed attempt was promoted or detached automatically")
        }

        test("RUL161 shared sequence rejects missing required operation evidence") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let first = manifest.operations[0]
            let output = first.outputs?.first ?? ""
            let badBackend = Stage2SingleResultBackend(result: Stage2OperationResult(operation: .verifyAppSignature,
                evidence: [Stage2EvidenceAssertion(outputID: "unrelated-output", value: .text("synthetic"), classification: .editorialInference)],
                passed: true))
            try expectThrows({ try Stage2OperationSequence.run(manifest, backend: badBackend, admission: Stage2TestAdmissionBackend()) },
                             "sequence accepted a successful result without the exact required evidence ID")
            let wrongOperation = Stage2SingleResultBackend(result: Stage2OperationResult(operation: .verifyControlExecutableHash,
                evidence: [], passed: false))
            try expectThrows({ try Stage2OperationSequence.run(manifest, backend: wrongOperation, admission: Stage2TestAdmissionBackend()) },
                             "sequence accepted a result attributed to another operation")
            try expect(first.id == Stage2OperationID.verifyAppSignature.rawValue && !output.isEmpty,
                       "test did not target the first frozen operation's required output")
        }

        test("RUL161 shared sequence preserves failed operation with partial evidence") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let stopAt = Stage2OperationID.verifyAppSignature
            let backend = Stage2RecordingBackend(manifest: manifest, failingOperation: stopAt)
            let result = try Stage2OperationSequence.run(manifest, backend: backend, admission: Stage2TestAdmissionBackend())
            try expect(result.stoppedAt == stopAt && result.completed.last?.evidence.isEmpty == true &&
                       result.completed.last?.unavailableOutputIDs == ["signature-verification/app"],
                       "failed operation did not preserve its missing output classification")
        }

        test("RUL161 shared sequence rejects unclassified missing evidence on failure") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let result = Stage2OperationResult(operation: .verifyAppSignature, evidence: [], passed: false)
            try expectThrows({ try Stage2OperationSequence.run(manifest, backend: Stage2SingleResultBackend(result: result), admission: Stage2TestAdmissionBackend()) },
                             "accepted an unclassified missing output for a failed operation")
        }

        test("RUL161 shared sequence rejects success evidence contradicting a failed predicate") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            let contradiction = Stage2OperationResult(operation: .verifyAppSignature,
                evidence: [Stage2EvidenceAssertion(outputID: "signature-verification/app", value: .boolean(true), classification: .matched)],
                failure: .predicateFailed(outputID: "signature-verification/app"), passed: false)
            try expectThrows({ try Stage2OperationSequence.run(manifest, backend: Stage2SingleResultBackend(result: contradiction), admission: Stage2TestAdmissionBackend()) },
                             "preserved a success assertion as the reason that same predicate failed")
        }

        test("RUL161 shared operation sequence preserves frozen operations with no declared outputs") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            try manifest.validate()
            let noOutputIDs = manifest.operations.filter { ($0.outputs ?? []).isEmpty }.map(\.id)
            try expect(!noOutputIDs.isEmpty, "frozen manifest unexpectedly has no operations without outputs")
            let backend = Stage2RecordingBackend(manifest: manifest)
            let result = try Stage2OperationSequence.run(manifest, backend: backend, admission: Stage2TestAdmissionBackend())
            try expect(result.succeeded && result.completed.count == Stage2Manifest.orderedOperationIDs.count - 1,
                       "valid no-output operations prevented shared synthetic sequence completion")
        }

        test("RUL161 shared sequence rejects a fabricated artifact digest") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            try expectThrows({ try Stage2OperationSequence.run(manifest, backend: Stage2DigestTamperingBackend(manifest: manifest), admission: Stage2TestAdmissionBackend()) },
                             "sequence accepted an identity assertion whose observed digest differed from the frozen value")
        }

        test("RUL161 manifest rejects an output owned by a different operation") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let original = try Data(contentsOf: manifestPath)
            let reassigned = String(decoding: original, as: UTF8.self)
                .replacingOccurrences(of: "signature-verification/app", with: "identity/app-executable")
            let changed = try JSONDecoder().decode(Stage2Manifest.self, from: Data(reassigned.utf8))
            try expectThrows({ try changed.validate() }, "manifest reassigned an output ID to a different operation")
        }

        test("RUL157 canonical manifest hashes regular files and records symlinks without following them") {
            let base = testRootPath + "/rul157-test-\(UUID().uuidString.lowercased())"
            let bundle = base + "/VIPSandboxQualification.app"
            try FileManager.default.createDirectory(atPath: bundle + "/Contents", withIntermediateDirectories: true)
            try Data("abc".utf8).write(to: URL(fileURLWithPath: bundle + "/Contents/file"), options: .atomic)
            try expect(createSymlink(target: "Contents/file", path: bundle + "/link") == 0, "could not create synthetic symlink")
            let relative = "VIPSandboxQualification.app"
            let expected = "VIP-RUL-147-CANONICAL-BUNDLE-MANIFEST\t1\n" +
                "D\t0\t-\t\(relative)\n" +
                "D\t0\t-\t\(relative)/Contents\n" +
                "F\t3\tba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\t\(relative)/Contents/file\n" +
                "L\t13\t\(CanonicalBundleManifest.digest(Data("Contents/file".utf8)))\t\(relative)/link\tContents/file\n"
            try expect(try CanonicalBundleManifest.bytes(rootPath: bundle) == Data(expected.utf8), "canonical manifest bytes differ from frozen format")
            try expect(try CanonicalBundleManifest.sha256(rootPath: bundle) == CanonicalBundleManifest.digest(Data(expected.utf8)), "canonical manifest digest mismatch")
        }

        test("duration parsing rejects placeholders and malformed inputs") {
            for invalid in ["${cap}s", "", "0s", "0.0s", "-1s", "1m", "1.1234567890s", "NaNs"] {
                try expectThrows({ try DurationBudget(argument: invalid) }, "accepted malformed duration: \(invalid)")
            }
        }

        test("duration parsing preserves exact positive numeric duration") {
            try expect(DurationBudget(argument: "20s").argument == "20s", "integer duration argv changed")
            try expect(DurationBudget(argument: "0.5s").nanoseconds == 500_000_000, "subsecond duration changed")
            try expect(DurationBudget(argument: "2.125s").argument == "2.125s", "fractional duration changed")
            try expectThrows({ try DurationBudget(nanoseconds: 0) }, "accepted zero budget")
        }

        test("direct process invocation preserves exact argv and numeric budget") {
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: ["--flag", "value"], localBudget: DurationBudget(argument: "30s"))
            let invocation = try ProcessInvocation(executable: command.executable, arguments: command.arguments, timeout: DurationBudget(argument: "20s"))
            try expect(invocation.executable == "/usr/bin/true", "target executable mismatch")
            try expect(invocation.arguments == ["--flag", "value"], "argv was not preserved exactly")
            try expect(invocation.timeout.argument == "20s", "numeric timeout did not reach the executor contract")
        }

        test("command rejects relative executable and NUL arguments") {
            try expectThrows({ try HarnessCommand(executable: "true", arguments: [], localBudget: DurationBudget(argument: "1s")) }, "accepted relative executable")
            try expectThrows({ try HarnessCommand(executable: "/usr/bin/true", arguments: ["bad\0arg"], localBudget: DurationBudget(argument: "1s")) }, "accepted NUL argument")
        }

        test("operational budget is capped by local, phase, and global reserve") {
            let contract = DeadlineContract(globalDeadline: 1_200, phaseDeadline: 800, stopReapReserve: 300, evidenceDeadline: 1_300, detachDeadline: 1_500)
            let budget = contract.operationBudget(now: 100, localBudget: try DurationBudget(nanoseconds: 600))
            try expect(budget?.nanoseconds == 600, "budget did not reserve 300ns for stopping and reaping")
            let phaseLimited = contract.operationBudget(now: 700, localBudget: try DurationBudget(nanoseconds: 900))
            try expect(phaseLimited?.nanoseconds == 100, "phase deadline was not applied")
        }

        test("exhausted operational budget dispatches nothing") {
            let clock = FakeClock(700)
            let contract = DeadlineContract(globalDeadline: 1_000, phaseDeadline: 700, stopReapReserve: 100, evidenceDeadline: 1_100, detachDeadline: 1_200)
            let executor = FakeExecutor(results: [ok()])
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "1s"))
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run([command])
            try expect(result.aborted && executor.invocations.isEmpty, "dispatched after deadline exhaustion")
        }

        test("first operation failure aborts before second dispatch") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 10_000, phaseDeadline: 9_000, stopReapReserve: 1_000, evidenceDeadline: 11_000, detachDeadline: 12_000)
            let failure = LifecycleObservation(launchRequested: true, launchObserved: true, terminationRequested: false, terminationObserved: false, exitStatus: 7, directChildReaped: true)
            let executor = FakeExecutor(results: [failure, ok()])
            let commands = try [
                HarnessCommand(executable: "/usr/bin/true", arguments: ["first"], localBudget: DurationBudget(argument: "2s")),
                HarnessCommand(executable: "/usr/bin/true", arguments: ["second"], localBudget: DurationBudget(argument: "2s"))
            ]
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run(commands)
            try expect(result.aborted && executor.invocations.count == 1, "continued after first failed command")
            try expect(result.outcomes.first?.exitStatus == 7, "failure status was not preserved")
        }

        test("final zero exit after operation deadline is not sequence success") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 5_000, phaseDeadline: 4_000, stopReapReserve: 1_000, evidenceDeadline: 6_000, detachDeadline: 7_000)
            let executor = FakeExecutor(results: [ok()], clock: clock, tickAfterRun: 4_000)
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "3s"))
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run([command])
            try expect(result.aborted, "late exit-zero final command was reported as success")
            try expect(result.outcomes.first?.exitStatus == 0, "actual late exit status was not preserved")
        }

        test("nonfinal late zero exit aborts before next dispatch") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 5_000, phaseDeadline: 4_000, stopReapReserve: 1_000, evidenceDeadline: 6_000, detachDeadline: 7_000)
            let executor = FakeExecutor(results: [ok(), ok()], clock: clock, tickAfterRun: 4_000)
            let first = try HarnessCommand(executable: "/usr/bin/true", arguments: ["first"], localBudget: DurationBudget(argument: "3s"))
            let second = try HarnessCommand(executable: "/usr/bin/true", arguments: ["second"], localBudget: DurationBudget(argument: "3s"))
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run([first, second])
            try expect(result.status == .lateSuccessfulExit, "late first command was not classified as late success")
            try expect(executor.invocations.count == 1, "dispatched after late first completion")
        }

        test("deadline contract rejects inconsistent ordering") {
            let invalid = DeadlineContract(globalDeadline: 1_000, phaseDeadline: 1_100, stopReapReserve: 100, evidenceDeadline: 900, detachDeadline: 800)
            try expect(!invalid.isValid, "accepted phase/evidence/detach deadlines outside parent ordering")
            try expect(invalid.operationBudget(now: 0, localBudget: try DurationBudget(nanoseconds: 10)) == nil, "dispatched with an invalid deadline contract")
            try expect(invalid.evidenceBudget(now: 0, localBudget: try DurationBudget(nanoseconds: 10)) == nil, "captured evidence with invalid deadline ordering")
            try expect(invalid.detachBudget(now: 0, localBudget: try DurationBudget(nanoseconds: 10)) == nil, "detached with invalid deadline ordering")
        }

        test("budget is recomputed after every operation using the same clock") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 5_000, phaseDeadline: 4_000, stopReapReserve: 1_000, evidenceDeadline: 6_000, detachDeadline: 7_000)
            let executor = FakeExecutor(results: [ok(), ok()], clock: clock, tickAfterRun: 1_500)
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "3s"))
            _ = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run([command, command])
            try expect(executor.invocations.map(\.timeout.nanoseconds) == [3_900, 2_400], "remaining budget was not recomputed after operation duration")
        }

        test("attempt identity is consumed once and cannot be reused") {
            let registry = AttemptRegistry(writer: try DescriptorRelativeWriter(rootPath: testRootPath))
            let id = "rul155-\(UUID().uuidString.lowercased())"
            try registry.consume(id)
            try expectThrows({ try registry.consume(id) }, "reused consumed attempt identity")
            try expectThrows({ try registry.consume("bad/../attempt") }, "accepted malformed attempt identity")
        }

        test("attempt identity remains consumed after registry reconstruction") {
            let id = "rul155-\(UUID().uuidString.lowercased())"
            try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath)).consume(id)
            try expectThrows({ try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath)).consume(id) }, "fresh registry forgot durable attempt consumption")
        }

        test("attempt identity remains consumed across a fresh synthetic process") {
            let id = "rul155-\(UUID().uuidString.lowercased())"
            try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath)).consume(id)
            let invocation = try processInvocation(["--rul155-fixture", "consume", id, testRootPath], timeout: "2s")
            let record = try inertExecutor().execute(invocation)
            try expect(record.completion == .exited(43), "fresh process did not observe durable consumption")
            try expect(String(data: record.standardOutput, encoding: .utf8) == "already-consumed", "fresh process returned unexpected consumption result")
            try expect(record.lifecycle.directChildReaped, "consumption fixture child was not reaped")
        }

        test("RUL157 admission orders preflight authority marker clock and first mutation") {
            var events: [String] = []
            let clock = FakeClock(700)
            let id = "rul157-test-\(UUID().uuidString.lowercased())"
            let receipt = try AttemptAdmissionSequence.admit(attemptID: id,
                readOnlyPreflight: { events.append("preflight"); return true },
                authorityValidation: { events.append("authority"); return true },
                registry: AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath)),
                clock: clock,
                firstAttemptMutation: { start in
                    events.append("mutation")
                    try expect(start == 700, "monotonic clock did not start after durable admission")
                    let marker = testRootPath + "/attempt-\(id).consumed"
                    var info = stat()
                    try expect(Darwin.lstat(marker, &info) == 0, "marker was not durable before first attempt mutation")
                })
            events.insert("clock=\(receipt.monotonicStart)", at: 2)
            try expect(events == ["preflight", "authority", "clock=700", "mutation"], "admission order changed")
        }

        test("RUL157 rejected preflight and authority do not consume admission") {
            let registry = AttemptRegistry(writer: try DescriptorRelativeWriter(rootPath: testRootPath))
            let preflightID = "rul157-test-\(UUID().uuidString.lowercased())"
            try expectThrows({ try AttemptAdmissionSequence.admit(attemptID: preflightID, readOnlyPreflight: { false }, authorityValidation: { true }, registry: registry, clock: FakeClock(), firstAttemptMutation: { _ in }) }, "admitted after a failed read-only preflight")
            let authorityID = "rul157-test-\(UUID().uuidString.lowercased())"
            try expectThrows({ try AttemptAdmissionSequence.admit(attemptID: authorityID, readOnlyPreflight: { true }, authorityValidation: { false }, registry: registry, clock: FakeClock(), firstAttemptMutation: { _ in }) }, "admitted after failed authority validation")
            for id in [preflightID, authorityID] {
                var info = stat()
                try expect(Darwin.lstat(testRootPath + "/attempt-\(id).consumed", &info) != 0, "failed gate consumed an admission identity")
            }
        }

        test("RUL161 bounded admission rejects an expired window before marker creation") {
            let clock = FakeClock(100)
            let id = "rul161-test-\(UUID().uuidString.lowercased())"
            let registry = AttemptRegistry(writer: try DescriptorRelativeWriter(rootPath: testRootPath))
            try expectThrows({
                try AttemptAdmissionSequence.admit(attemptID: id, readOnlyPreflight: { true }, authorityValidation: { true },
                    registry: registry, clock: clock, admissionDeadline: 100, firstAttemptMutation: { _ in
                        throw TestFailure.assertion("mutation ran after admission deadline")
                    })
            }, "admitted at an expired admission deadline")
            var info = stat()
            try expect(Darwin.lstat(testRootPath + "/attempt-\(id).consumed", &info) != 0,
                       "expired pre-admission window created a consumed marker")
        }

        test("RUL161 late durable admission stays consumed and never mutates fixtures") {
            let clock = FakeClock(100)
            let id = "rul161-test-\(UUID().uuidString.lowercased())"
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath, beforeExclusiveCreate: { clock.tick(10) })
            let registry = AttemptRegistry(writer: writer)
            try expectThrows({
                try AttemptAdmissionSequence.admit(attemptID: id, readOnlyPreflight: { true }, authorityValidation: { true },
                    registry: registry, clock: clock, admissionDeadline: 105, firstAttemptMutation: { _ in
                        throw TestFailure.assertion("fixture mutation ran after late marker durability")
                    })
            }, "continued after admission exceeded its bounded window")
            var info = stat()
            try expect(Darwin.lstat(testRootPath + "/attempt-\(id).consumed", &info) == 0,
                       "ambiguous late admission was not preserved as consumed")
        }

        test("ambiguous attempt marker fails closed") {
            let id = "rul155-\(UUID().uuidString.lowercased())"
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath)
            try expect(writer.writeNewFile(relativePath: "attempt-\(id).consumed", contents: Data("incomplete".utf8)) == .written, "could not seed ambiguous synthetic marker")
            try expectThrows({ try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: testRootPath)).consume(id) }, "reopened attempt with an ambiguous preexisting marker")
        }

        test("descriptor writer exclusively creates and refuses overwrite") {
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath)
            let path = "exclusive-\(UUID().uuidString.lowercased()).txt"
            try expect(writer.writeNewFile(relativePath: path, contents: Data("first".utf8)) == .written, "exclusive file was not created")
            try expect(writer.writeNewFile(relativePath: path, contents: Data("second".utf8)) == .existingTarget, "existing file was overwritten")
        }

        test("descriptor evidence sink writes complete records and reports I/O failure distinctly") {
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath)
            let prefix = "evidence-test-\(UUID().uuidString.lowercased())"
            let firstSink = DescriptorRelativeEvidenceSink(writer: writer, clock: SystemMonotonicClock(), recordPrefix: prefix)
            let first = EvidenceCapture(clock: SystemMonotonicClock(), deadline: DispatchTime.now().uptimeNanoseconds + 5_000_000_000, sink: firstSink).capture(["durable-record"])
            try expect(first.status == .completed && first.captured == ["durable-record"], "descriptor evidence write did not complete")
            let duplicateSink = DescriptorRelativeEvidenceSink(writer: writer, clock: SystemMonotonicClock(), recordPrefix: prefix)
            let second = EvidenceCapture(clock: SystemMonotonicClock(), deadline: DispatchTime.now().uptimeNanoseconds + 5_000_000_000, sink: duplicateSink).capture(["duplicate"])
            try expect(second.status == .writeFailed(EEXIST), "existing destination was not classified as an I/O failure")
        }

        test("descriptor writer rejects nested symlink redirection") {
            let real = "target-\(UUID().uuidString.lowercased())"
            let link = "link-\(UUID().uuidString.lowercased())"
            try expect(Darwin.mkdir((testRootPath + "/" + real), mode_t(S_IRWXU)) == 0, "could not create synthetic target directory")
            let linkResult = createSymlink(target: real, path: testRootPath + "/" + link)
            try expect(linkResult == 0, "could not create synthetic symlink")
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath)
            let result = writer.writeNewFile(relativePath: link + "/blocked.txt", contents: Data("x".utf8))
            try expect(result != .written, "followed a nested symlink")
        }

        test("descriptor writer rejects symlinked root ancestor") {
            let link = "root-link-\(UUID().uuidString.lowercased())"
            let result = createSymlink(target: testRootPath, path: testRootPath + "/" + link)
            try expect(result == 0, "could not create synthetic root symlink")
            try expectThrows({ try DescriptorRelativeWriter(rootPath: testRootPath + "/" + link + "/child") }, "accepted symlink in root path")
        }

        test("descriptor-relative create resists controlled parent replacement") {
            let id = UUID().uuidString.lowercased()
            let parent = "race-parent-\(id)"
            let moved = "race-original-\(id)"
            let alternate = "race-alternate-\(id)"
            for name in [parent, alternate] {
                try expect(Darwin.mkdir((testRootPath + "/" + name), mode_t(S_IRWXU)) == 0, "could not create synthetic race directory")
            }
            let writer = try DescriptorRelativeWriter(rootPath: testRootPath) {
                _ = Darwin.rename(testRootPath + "/" + parent, testRootPath + "/" + moved)
                _ = createSymlink(target: alternate, path: testRootPath + "/" + parent)
            }
            try expect(writer.writeNewFile(relativePath: parent + "/evidence.txt", contents: Data("safe".utf8)) == .written, "descriptor-relative write failed after parent replacement")
            var info = stat()
            let originalHasFile = Darwin.lstat(testRootPath + "/" + moved + "/evidence.txt", &info) == 0
            try expect(originalHasFile, "write did not remain attached to the validated directory descriptor")
            try expect(Darwin.lstat(testRootPath + "/" + alternate + "/evidence.txt", &info) != 0, "write was redirected to replacement directory")
        }

        test("concrete inert process preserves actual argv and exits successfully") {
            let args = ["--rul155-fixture", "echo", "value with spaces", "$literal", "semi;colon", "quote\"x"]
            let record = try inertExecutor().execute(processInvocation(args, timeout: "2s"))
            let echoed = try JSONSerialization.jsonObject(with: record.standardOutput) as? [String]
            try expect(record.completion == .exited(0), "inert child did not exit successfully")
            try expect(echoed == Array(args.dropFirst(2)), "actual argv transport changed literal arguments")
            try expect(record.lifecycle.launchRequested && record.lifecycle.launchObserved && record.lifecycle.directChildReaped, "launch/reap lifecycle was incomplete")
            try expect(record.lifecycle.descendant == .notObserved, "descendant state was inferred")
            try expect(record.outputCaptureStatus == .full, "small complete output was not classified full")
        }

        test("RUL157 output capture is byte bounded and classifies truncation") {
            let limits = try InertProcessLimits(maximumRuntime: DurationBudget(argument: "2s"),
                terminationGrace: DurationBudget(argument: "0.1s"), reapGrace: DurationBudget(argument: "1s"),
                pollIntervalNanoseconds: 1_000_000, maximumCapturedOutputBytes: 128)
            let runner = URL(fileURLWithPath: CommandLine.arguments[0]).standardizedFileURL.path
            let executor = InertProcessExecutor(allowedExecutables: [runner], limits: limits)
            let record = try executor.execute(processInvocation(["--rul157-fixture", "emit-bytes", "100000"], timeout: "2s", requiresOutputEvidence: true))
            try expect(record.completion == .exited(0), "synthetic output fixture failed")
            try expect(record.standardOutput.count == 128, "output collector exceeded its memory bound")
            try expect(record.outputCaptureStatus == .truncated, "oversized output was not classified as truncated")
            try expect(record.lifecycle.directChildReaped, "oversized-output fixture was not reaped")
        }

        test("RUL157 output capture reports missing required evidence") {
            let invocation = try processInvocation(["--rul157-fixture", "no-output"], timeout: "2s", requiresOutputEvidence: true)
            let record = try inertExecutor().execute(invocation)
            try expect(record.completion == .exited(0) && record.standardOutput.isEmpty, "empty-output fixture was not controlled")
            try expect(record.outputCaptureStatus == .missingEvidence, "empty required evidence was not classified")
        }

        test("RUL171 shared bounded channel capture completes both pipe EOF and bytes") {
            var stdout = [Int32](repeating: -1, count: 2)
            var stderr = [Int32](repeating: -1, count: 2)
            try expect(Darwin.pipe(&stdout) == 0 && Darwin.pipe(&stderr) == 0, "could not create inert pipe pair")
            defer { _ = Darwin.close(stdout[0]); _ = Darwin.close(stdout[1]); _ = Darwin.close(stderr[0]); _ = Darwin.close(stderr[1]) }
            let outCapture = Stage2BoundedOutputChannel(fileDescriptor: stdout[0], maximumBytes: 32)
            let errCapture = Stage2BoundedOutputChannel(fileDescriptor: stderr[0], maximumBytes: 32)
            let outBytes = Data("stdout-complete".utf8), errBytes = Data("stderr-complete".utf8)
            let outWritten = outBytes.withUnsafeBytes { Darwin.write(stdout[1], $0.baseAddress, $0.count) }
            let errWritten = errBytes.withUnsafeBytes { Darwin.write(stderr[1], $0.baseAddress, $0.count) }
            try expect(outWritten == outBytes.count && errWritten == errBytes.count, "could not write inert pipe payloads")
            _ = Darwin.close(stdout[1]); stdout[1] = -1
            _ = Darwin.close(stderr[1]); stderr[1] = -1
            outCapture.drainAvailable(maximumReadCalls: 8); errCapture.drainAvailable(maximumReadCalls: 8)
            let out = outCapture.snapshot(), err = errCapture.snapshot()
            try expect(out.status == .complete && out.eofObserved && out.bytes == outBytes, "stdout EOF or bytes were not captured completely")
            try expect(err.status == .complete && err.eofObserved && err.bytes == errBytes, "stderr EOF or bytes were not captured completely")
        }

        test("RUL171 bounded channel capture attributes overflow without losing its prefix") {
            var descriptors = [Int32](repeating: -1, count: 2)
            try expect(Darwin.pipe(&descriptors) == 0, "could not create inert overflow pipe")
            defer { _ = Darwin.close(descriptors[0]); _ = Darwin.close(descriptors[1]) }
            let capture = Stage2BoundedOutputChannel(fileDescriptor: descriptors[0], maximumBytes: 8)
            let payload = Data("0123456789abcdef".utf8)
            let written = payload.withUnsafeBytes { Darwin.write(descriptors[1], $0.baseAddress, $0.count) }
            try expect(written == payload.count, "could not write inert overflow payload")
            capture.drainAvailable(maximumReadCalls: 8)
            let openResult = capture.snapshot()
            try expect(openResult.status == .limitExceeded && openResult.channelStillOpen,
                       "overflow before EOF was not attributed as limit-exceeded")
            try expect(openResult.bytes == Data("01234567".utf8) && openResult.discardedByteCount == 8,
                       "bounded collector did not retain its prefix and count discarded bytes")
            try expect(!openResult.satisfiesRequiredOutput(true), "incomplete required output was accepted")
            _ = Darwin.close(descriptors[1]); descriptors[1] = -1
            capture.drainAvailable(maximumReadCalls: 8)
            let closedResult = capture.snapshot()
            try expect(closedResult.status == .truncated && closedResult.eofObserved,
                       "overflow followed by EOF was not classified as truncated")
        }

        test("RUL173 production finalizer returns by deadline for a retained pipe writer") {
            var descriptors = [Int32](repeating: -1, count: 2)
            try expect(Darwin.pipe(&descriptors) == 0, "could not create inert retained-writer pipe")
            defer { _ = Darwin.close(descriptors[0]); _ = Darwin.close(descriptors[1]) }
            let capture = Stage2BoundedOutputChannel(fileDescriptor: descriptors[0], maximumBytes: 64)
            let requiredPrefix = Data("REQUIRED-VALUE".utf8)
            let written = requiredPrefix.withUnsafeBytes { Darwin.write(descriptors[1], $0.baseAddress, $0.count) }
            try expect(written == requiredPrefix.count, "could not write inert retained-writer prefix")
            let partial = finalizeOutputChannels([capture], until: SystemMonotonicClock().now + 20_000_000,
                                                 clock: SystemMonotonicClock())[0]
            try expect(partial.status == .deadlineExpired && partial.deadlineExpired && partial.channelStillOpen,
                       "deadline expiry and open-channel state were not reported independently")
            try expect(partial.bytes == requiredPrefix && !partial.satisfiesRequiredOutput(true), "partial required bytes were accepted as complete evidence")
            try expect(!requiredOutputCapturePassed([partial]),
                       "production required-output decision accepted incomplete channel evidence")
        }

        test("RUL171 exhausted finalization deadline preserves partial bytes and reports expiry") {
            var descriptors = [Int32](repeating: -1, count: 2)
            try expect(Darwin.pipe(&descriptors) == 0, "could not create inert deadline pipe")
            defer { _ = Darwin.close(descriptors[0]); _ = Darwin.close(descriptors[1]) }
            let capture = Stage2BoundedOutputChannel(fileDescriptor: descriptors[0], maximumBytes: 64)
            let payload = Data("partial-before-deadline".utf8)
            let written = payload.withUnsafeBytes { Darwin.write(descriptors[1], $0.baseAddress, $0.count) }
            try expect(written == payload.count, "could not write inert deadline payload")
            capture.drainAvailable(maximumReadCalls: 8)
            let deadlineClock = FakeClock(0)
            let result = finalizeOutputChannels([capture], until: 0, clock: deadlineClock)[0]
            try expect(result.status == .deadlineExpired && result.deadlineExpired && result.channelStillOpen,
                       "open channel at deadline was not explicitly classified")
            try expect(result.bytes == payload && !result.satisfiesRequiredOutput(true), "partial deadline evidence was lost or accepted")
        }

        test("RUL173 already expired deadline performs no late output read") {
            var descriptors = [Int32](repeating: -1, count: 2)
            try expect(Darwin.pipe(&descriptors) == 0, "could not create inert late-EOF pipe")
            defer { _ = Darwin.close(descriptors[0]); _ = Darwin.close(descriptors[1]) }
            let capture = Stage2BoundedOutputChannel(fileDescriptor: descriptors[0], maximumBytes: 64)
            _ = Darwin.close(descriptors[1]); descriptors[1] = -1
            let result = finalizeOutputChannels([capture], until: 0, clock: FakeClock(1))[0]
            try expect(result.status == .deadlineExpired && !result.eofObserved,
                       "EOF first read after deadline was misclassified as timely completion")
        }

        test("RUL157 long-lived inert process remains alive through dependent work then stops and reaps") {
            let runner = URL(fileURLWithPath: CommandLine.arguments[0]).standardizedFileURL.path
            let limits = try InertProcessLimits(maximumRuntime: DurationBudget(argument: "3s"),
                terminationGrace: DurationBudget(argument: "0.1s"), reapGrace: DurationBudget(argument: "1s"),
                pollIntervalNanoseconds: 1_000_000, maximumCapturedOutputBytes: 1024)
            let session = try InertProcessSession(invocation: processInvocation(["--rul157-fixture", "long-lived"], timeout: "2s", requiresOutputEvidence: true),
                readinessToken: "RUL157_READY", allowedExecutables: [runner], limits: limits)
            try session.requireReadyAndAlive()
            let dependent = try inertExecutor().execute(processInvocation(["--rul157-fixture", "emit-bytes", "2"], timeout: "2s"))
            try expect(dependent.completion == .exited(0), "dependent inert fixture failed")
            try session.requireReadyAndAlive()
            let lifecycle = session.stop()
            try expect(lifecycle.terminationRequested && lifecycle.terminationObserved && lifecycle.directChildReaped, "owned child stop/reap was not observed")
            try expect(lifecycle.descendant == .notObserved, "descendant cleanup was inferred")
            try expect(session.capturedOutput.starts(with: Data("RUL157_READY".utf8)), "readiness output was not preserved")
        }

        test("concrete inert process preserves nonzero exit status") {
            let record = try inertExecutor().execute(processInvocation(["--rul155-fixture", "exit", "23"], timeout: "2s"))
            try expect(record.completion == .exited(23) && record.lifecycle.exitStatus == 23, "nonzero child status was not preserved")
        }

        test("concrete inert process enforces numeric timeout and reaps direct child") {
            let timeout = try DurationBudget(argument: "0.1s")
            let invocation = try processInvocation(["--rul155-fixture", "ignore-term", "5000"], timeout: timeout.argument)
            let record = try inertExecutor(graceMilliseconds: 50).execute(invocation)
            try expect(record.invocation.timeout == timeout, "numeric timeout changed before execution")
            try expect(record.effectiveTimeout == timeout, "effective numeric timeout changed at execution boundary")
            try expect(record.completion == .timedOut(SIGKILL), "bounded timeout did not kill nonresponsive fixture")
            try expect(record.lifecycle.terminationRequested && record.lifecycle.terminationObserved, "termination lifecycle was not observed")
            try expect(record.lifecycle.directChildReaped, "timed-out direct child was not reaped")
            try expect(record.lifecycle.descendant == .notObserved, "descendant cleanup was inferred")
            try expect(record.monotonicCompletion >= record.monotonicStart, "monotonic process interval was invalid")
        }

        test("concrete synthetic executor rejects nonallowlisted executable") {
            let invocation = try ProcessInvocation(executable: "/usr/bin/true", arguments: [], timeout: DurationBudget(argument: "1s"))
            let record = try inertExecutor().execute(invocation)
            try expect(record.completion == .rejectedExecutable && !record.lifecycle.launchRequested, "nonallowlisted executable reached Process.run")
        }

        test("attempt-root path guard accepts a new contained file") {
            let inspector = FakePathInspector(["/attempt": .directory])
            let scope = try AttemptPathScope(root: "/attempt", inspector: inspector)
            try expect(try scope.newFilePath(relativePath: "attempt.log") == "/attempt/attempt.log", "contained evidence path mismatch")
        }

        test("attempt-root path guard rejects external, traversal, and absolute paths") {
            let scope = try AttemptPathScope(root: "/attempt", inspector: FakePathInspector(["/attempt": .directory]))
            for path in ["/tmp/rul150-start-record", "../outside", "nested/../../outside", ""] {
                try expectThrows({ try scope.newFilePath(relativePath: path) }, "accepted unsafe output path: \(path)")
            }
        }

        test("attempt-root path guard rejects symlink redirection and existing target") {
            let links = FakePathInspector(["/attempt": .directory, "/attempt/link": .symbolicLink])
            let linkScope = try AttemptPathScope(root: "/attempt", inspector: links)
            try expectThrows({ try linkScope.newFilePath(relativePath: "link/out.log") }, "followed symlink parent")
            let existing = try AttemptPathScope(root: "/attempt", inspector: FakePathInspector(["/attempt": .directory, "/attempt/out.log": .regularFile]))
            try expectThrows({ try existing.newFilePath(relativePath: "out.log") }, "overwrote existing target")
            try expectThrows({ try AttemptPathScope(root: "/attempt-link", inspector: FakePathInspector(["/attempt-link": .symbolicLink])) }, "accepted symlink root")
        }

        test("evidence capture stops at its deadline and preserves partial records") {
            let clock = FakeClock(0)
            let sink = MemorySink(clock: clock, tickPerAppend: 1)
            let result = EvidenceCapture(clock: clock, deadline: 2, sink: sink).capture(["one", "two", "three"])
            try expect(result.captured == ["one", "two"], "partial evidence was not preserved")
            try expect(result.stoppedAtDeadline, "capture continued beyond deadline")
            try expect(sink.records == result.captured, "sink/result evidence diverged")
        }

        test("evidence capture reports a record written across the deadline") {
            let clock = FakeClock(0)
            let sink = MemorySink(clock: clock, tickPerAppend: 2)
            let result = EvidenceCapture(clock: clock, deadline: 1, sink: sink).capture(["possibly-late"])
            try expect(result.captured == ["possibly-late"], "successful append was omitted after crossing deadline")
            try expect(result.stoppedAtDeadline, "capture did not stop after crossing deadline")
        }

        test("evidence sink I/O failure is distinct from deadline exhaustion") {
            let clock = FakeClock(0)
            let result = EvidenceCapture(clock: clock, deadline: 10, sink: FailingEvidenceSink()).capture(["not-written"])
            try expect(result.status == .writeFailed(5), "sink write failure was mislabeled as deadline exhaustion")
        }

        test("partial evidence write is represented distinctly") {
            let clock = FakeClock(0)
            let result = EvidenceCapture(clock: clock, deadline: 10, sink: PartialEvidenceSink()).capture(["record"])
            try expect(result.status == .partialWrite(bytesWritten: 3), "partial write was misclassified")
            try expect(result.partialBytes == Data("rec".utf8), "partial byte prefix was not preserved exactly")
        }

        test("descendant state remains not observed after direct child reap") {
            let outcome = ok()
            try expect(outcome.directChildReaped && outcome.exitStatus == 0, "direct-child result missing")
            try expect(outcome.descendant == .notObserved, "inferred descendant cleanup from direct-child exit")
        }

        test("synthetic sequence uses fake executor and dispatches no operational executable") {
            let clock = FakeClock(0)
            let contract = DeadlineContract(globalDeadline: 9_000_000_000, phaseDeadline: 8_000_000_000, stopReapReserve: 1_000_000_000, evidenceDeadline: 10_000_000_000, detachDeadline: 11_000_000_000)
            let executor = FakeExecutor(results: [ok()])
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "1s"))
            _ = ExecutionSequence(clock: clock, deadlines: contract, executor: executor).run([command])
            try expect(executor.invocations.count == 1, "fake executor was not used")
            try expect(!executor.invocations.contains(where: { $0.arguments.contains(where: { $0.contains("hdiutil") || $0.contains("diskutil") }) }), "operational command entered synthetic suite")
        }

        test("RUL156 manifest validates and fixture invocations never target operational executables") {
            let manifestPath = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let manifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(contentsOf: manifestPath))
            try manifest.validate()
            let runner = URL(fileURLWithPath: CommandLine.arguments[0], relativeTo: URL(fileURLWithPath: FileManager.default.currentDirectoryPath)).standardizedFileURL.path
            let adapter = try InertRehearsalAdapter(manifest: manifest, fixtureExecutable: runner, authorizedInertRehearsal: true)
            let rootArguments = ["--test-root", authorizedOuterRoot, "--run-id", TestRunRoot.current!.runID, "--reuse-run-root"]
            let invocations = try adapter.fixtureInvocations(rootContractArguments: rootArguments)
            try expect(invocations.count == manifest.operations.filter { $0.id != "optional-exact-volume-detach" }.count, "volume-free rehearsal scheduled detach")
            try expect(invocations.allSatisfy { $0.executable == runner }, "an operational target escaped the inert fixture boundary")
            try expect(invocations.allSatisfy { Array($0.arguments.prefix(5)) == rootArguments }, "fixture did not inherit the same explicit root contract")
            try expect(invocations.allSatisfy { Array($0.arguments.dropFirst(5).prefix(2)).elementsEqual(["--rul155-fixture", "rul156-inert-fixture"]) }, "fixture mode was not explicit")
            try expect(invocations.allSatisfy { !$0.arguments.contains("--rul147-20261216-a") }, "consumed attempt identity reached rehearsal")
            let processRunner = InertProcessExecutor(allowedExecutables: [runner], limits: try InertProcessLimits(maximumRuntime: DurationBudget(argument: "2s"), terminationGrace: DurationBudget(argument: "0.1s"), reapGrace: DurationBudget(argument: "1s"), pollIntervalNanoseconds: 1_000_000))
            let runID = "rul156-test-\(UUID().uuidString.lowercased())"
            let runRecords = try adapter.rehearse(attemptID: runID, writer: DescriptorRelativeWriter(rootPath: rehearsalRootPath), executor: processRunner, rootContractArguments: rootArguments)
            try expect(runRecords.count == invocations.count, "rehearsal stopped before completing all fixture descriptors")
            for record in runRecords {
                try expect(record.completion == .exited(0) && record.lifecycle.directChildReaped, "bounded inert subprocess failed for a manifest fixture: \(record.completion), reaped=\(record.lifecycle.directChildReaped)")
                let output = try JSONSerialization.jsonObject(with: record.standardOutput) as? [String: String]
                try expect(output?["attemptAuthority"] == "NOT_AUTHORIZED", "fixture success widened authority")
                try expect(output?["denialInference"] == "NOT_ESTABLISHED", "inert positive control implied an operational denial")
            }
            let app = manifest.operations.first(where: { $0.id == "single-app-helper-sandbox-attempt" })
            try expect(app?.abortOnFailure == true, "app/helper failure does not abort")
            try expect(manifest.operations.filter { $0.executionKind == "inProcessAdapter" }.allSatisfy { $0.executablePath == nil && $0.adapterEntryPoint != nil }, "in-process operation was ambiguously represented as an executable")
            let raw = try JSONSerialization.jsonObject(with: Data(contentsOf: manifestPath)) as? [String: Any]
            let operations = raw?["operations"] as? [[String: Any]] ?? []
            let positive = operations.first(where: { ($0["id"] as? String) == "positive-control-loopback-endpoints" })
            try expect(positive?["denialInferenceAllowedWithoutEvidence"] as? Bool == false && positive?["requiredPositiveEvidenceCount"] as? Int == 3, "missing positive controls could permit a denial claim")
            let deadlines = DeadlineContract(globalDeadline: 180_000_000_000, phaseDeadline: 180_000_000_000, stopReapReserve: 30_000_000_000, evidenceDeadline: 210_000_000_000, detachDeadline: 220_000_000_000)
            try expect(deadlines.operationBudget(now: 149_999_999_999, localBudget: DurationBudget(nanoseconds: 5_000_000_000))?.nanoseconds == 1, "operation budget did not preserve the 150-second stop boundary")
            try expect(deadlines.operationBudget(now: 150_000_000_000, localBudget: DurationBudget(nanoseconds: 5_000_000_000)) == nil, "operation dispatched into the 30-second stop/reap reserve")
            try expectThrows({ try InertRehearsalAdapter(manifest: manifest, fixtureExecutable: runner, authorizedInertRehearsal: false) }, "constructed rehearsal adapter without explicit inert authority")
            try expectThrows({ try adapter.rehearse(attemptID: runID, writer: DescriptorRelativeWriter(rootPath: rehearsalRootPath), executor: processRunner, rootContractArguments: rootArguments) }, "synthetic identity was reusable")
            try expectThrows({ try adapter.rehearse(attemptID: manifest.proposedAttemptId, writer: DescriptorRelativeWriter(rootPath: rehearsalRootPath), executor: processRunner, rootContractArguments: rootArguments) }, "proposed operational identity entered inert rehearsal")
            try expectThrows({ try adapter.rehearse(attemptID: manifest.consumedAttemptId, writer: DescriptorRelativeWriter(rootPath: rehearsalRootPath), executor: processRunner, rootContractArguments: rootArguments) }, "historically consumed operational identity entered inert rehearsal")
        }

        test("RUL156 manifest rejects operational enablement and unknown operations") {
            let path = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
                .appendingPathComponent("docs/agent-runs/2026-12-16-rul156-stage2-operation-manifest.json")
            let original = try Data(contentsOf: path)
            let enabled = String(decoding: original, as: UTF8.self).replacingOccurrences(of: "\"operationalDispatchEnabled\": false", with: "\"operationalDispatchEnabled\": true")
            let enabledManifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(enabled.utf8))
            try expectThrows({ try enabledManifest.validate() }, "accepted operational dispatch")
            let unknown = String(decoding: original, as: UTF8.self).replacingOccurrences(of: "verify-app-signature", with: "unknown-operation")
            let unknownManifest = try JSONDecoder().decode(Stage2Manifest.self, from: Data(unknown.utf8))
            try expectThrows({ try unknownManifest.validate() }, "accepted unknown operation")
        }

        guard count > 0 else { fputs("NO_SYNTHETIC_TESTS_SELECTED\n", stderr); exit(2) }
        print("SYNTHETIC_TESTS_PASSED=\(count)")
    }

    private static func runFixture(_ arguments: [String]) -> Int32 {
        guard let mode = arguments.first else { return 90 }
        let values = Array(arguments.dropFirst())
        switch mode {
        case "echo":
            guard values.count == 4 else { return 90 }
            guard let data = try? JSONSerialization.data(withJSONObject: values) else { return 91 }
            FileHandle.standardOutput.write(data)
            return 0
        case "exit":
            guard values.count == 1, let value = values.first, let status = Int32(value) else { return 92 }
            return status
        case "sleep":
            guard values.count == 1, let value = values.first, let ms = UInt32(value) else { return 93 }
            usleep(ms * 1_000)
            return 0
        case "ignore-term":
            guard values.count == 1 else { return 95 }
            _ = Darwin.signal(SIGTERM, SIG_IGN)
            usleep(5_000_000)
            return 0
        case "consume":
            guard values.count == 2 else { return 94 }
            do {
                try AttemptRegistry(writer: DescriptorRelativeWriter(rootPath: values[1])).consume(values[0])
                return 0
            } catch HarnessError.consumedAttempt {
                FileHandle.standardOutput.write(Data("already-consumed".utf8))
                return 43
            } catch {
                return 95
            }
        case "rul156-inert-fixture":
            guard values.count == 1, let payload = values.first,
                  let data = payload.data(using: .utf8),
                  let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let operation = object["operation"] as? String,
                  let argv = object["argv"] as? String,
                  let descriptorExecutable = object["descriptorExecutable"] as? String,
                  Stage2Manifest.operationIDs.contains(operation),
                  !descriptorExecutable.isEmpty else { return 97 }
            let output = ["attemptAuthority": "NOT_AUTHORIZED", "operation": operation,
                          "descriptorExecutable": descriptorExecutable, "argv": argv,
                          "denialInference": "NOT_ESTABLISHED", "descendant": "NOT_OBSERVED"]
            guard let result = try? JSONSerialization.data(withJSONObject: output) else { return 98 }
            FileHandle.standardOutput.write(result)
            return 0
        case "rul157-fixture":
            guard let fixture = values.first else { return 99 }
            switch fixture {
            case "emit-bytes":
                guard values.count == 2, let length = Int(values[1]), (0...1_000_000).contains(length) else { return 100 }
                FileHandle.standardOutput.write(Data(repeating: 0x78, count: length))
                return 0
            case "no-output": return values.count == 1 ? 0 : 102
            case "long-lived":
                guard values.count == 1 else { return 103 }
                FileHandle.standardOutput.write(Data("RUL157_READY\n".utf8))
                while true { usleep(5_000) }
            default: return 101
            }
        default: return 96
        }
    }
}
