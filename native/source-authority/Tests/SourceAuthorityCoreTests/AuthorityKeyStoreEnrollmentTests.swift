import Darwin
import Dispatch
import Foundation
import Testing
@testable import SourceAuthorityCore

/// Synthetic injected-dependency tests plus an isolated child-process live Darwin `sigaction`
/// regression test for `AuthorityKeyStore.enroll(dependencies:)` and `EnrollmentSignalGuard`.
/// Neither creates a Secure Enclave key or exercises `/dev/tty` `fgets` `EINTR`, which remains
/// `NOT_OBSERVED` and requires separate macOS runtime verification.
private final class EnrollmentTestHarness {
    static let sampleKeyReference = "vip.source-authority.owner.00000000-0000-4000-8000-000000000001"
    static let samplePublicKey = Data([0x04]) + Data(repeating: 0x11, count: 64)
    static let sampleFingerprint = String(repeating: "a", count: 64)

    var events: [String] = []
    var installedSignals: [Int32] = []
    var installedFlags: [Int32] = []
    var installedHandlersNonNil = true
    var restoredEntries: [(Int32, Int32)] = []
    var deletedKeys: [String] = []
    var capturedPrompt = ""
    var capturedExpected = ""
    var terminated = false
    var confirmed = false
    var createdKey = false
    var extractedKey = false
    var capturedTermHandler: (@convention(c) (Int32) -> Void)?

    var failInstallOnSignal: Int32?
    var deleteSucceeds = true
    var useLiveFlagHooks = false
    var onConfirm: ((EnrollmentTestHarness) throws -> Void)?
    var onCreateKey: ((EnrollmentTestHarness) throws -> String)?
    var onExtractPublicKey: ((EnrollmentTestHarness) throws -> Data)?
    var onComputeFingerprint: ((EnrollmentTestHarness) throws -> String)?

    init(_ configure: (EnrollmentTestHarness) -> Void = { _ in }) {
        configure(self)
    }

    var restoredSignals: [Int32] { restoredEntries.map(\.0) }
    var restoredFlags: [Int32] { restoredEntries.map(\.1) }

    func enroll() throws -> EnrolledPublicKey {
        try AuthorityKeyStore.enroll(dependencies: makeDependencies())
    }

    func expectRefusal(
        _ expected: AuthorityRefusal,
        deleted: [String] = [],
        restored: [Int32] = [SIGINT, SIGTERM]
    ) {
        #expect(throws: expected) { try enroll() }
        #expect(deletedKeys == deleted)
        #expect(restoredSignals == restored)
    }

    private func makeSignalHooks() -> EnrollmentSignalGuard.Hooks {
        let liveHooks = EnrollmentSignalGuard.Hooks.live
        return EnrollmentSignalGuard.Hooks(
            installHandler: { [self] signalNumber, action, previous in
                recordInstall(signalNumber: signalNumber, action: action, previous: previous)
            },
            restoreHandler: { [self] signalNumber, action in
                events.append("restore:\(signalNumber)")
                restoredEntries.append((signalNumber, action.pointee.sa_flags))
                return 0
            },
            hasReceivedSignal: useLiveFlagHooks ? liveHooks.hasReceivedSignal : { [self] in terminated },
            resetSignal: useLiveFlagHooks ? liveHooks.resetSignal : { [self] in
                events.append("reset")
                terminated = false
            }
        )
    }

    private func recordInstall(
        signalNumber: Int32,
        action: UnsafePointer<sigaction>,
        previous: UnsafeMutablePointer<sigaction>
    ) -> Int32 {
        events.append("install:\(signalNumber)")
        if failInstallOnSignal == signalNumber {
            return -1
        }
        installedSignals.append(signalNumber)
        installedFlags.append(action.pointee.sa_flags)
        let handler = action.pointee.__sigaction_u.__sa_handler
        installedHandlersNonNil = installedHandlersNonNil && (handler != nil)
        if signalNumber == SIGTERM {
            capturedTermHandler = handler
        }
        previous.pointee.sa_flags = signalNumber * 10
        return 0
    }

    private func makeDependencies() -> AuthorityKeyStore.EnrollmentDependencies<String> {
        AuthorityKeyStore.EnrollmentDependencies<String>(
            isSecureEnclaveHostCandidate: { true },
            requireTerminal: { [self] in events.append("requireTerminal") },
            makeKeyReference: { Self.sampleKeyReference },
            confirmOnTerminal: { [self] prompt, expected in
                events.append("confirm")
                confirmed = true
                capturedPrompt = prompt
                capturedExpected = expected
                if let onConfirm {
                    try onConfirm(self)
                }
            },
            createPermanentKey: { [self] keyRef in
                events.append("create:\(keyRef)")
                createdKey = true
                return try onCreateKey?(self) ?? "synthetic-key-handle"
            },
            extractPublicKey: { [self] _ in
                events.append("extract")
                extractedKey = true
                return try onExtractPublicKey?(self) ?? Self.samplePublicKey
            },
            computeFingerprint: { [self] _ in
                events.append("fingerprint")
                return try onComputeFingerprint?(self) ?? Self.sampleFingerprint
            },
            deleteNewKey: { [self] keyRef in
                deletedKeys.append(keyRef)
                return deleteSucceeds
            },
            signalHooks: makeSignalHooks()
        )
    }
}

@Suite(.serialized)
struct AuthorityKeyStoreEnrollmentTests {
    private static func signalDuringCreate(_ harness: EnrollmentTestHarness) -> String {
        harness.terminated = true
        return "created-key"
    }

    @Test func enrollConfirmsBeforeCreatingKeyAndRestoresHandlersOnSuccess() throws {
        let harness = EnrollmentTestHarness()
        let enrolled = try harness.enroll()

        #expect(enrolled == EnrolledPublicKey(
            keyReference: EnrollmentTestHarness.sampleKeyReference,
            publicKey: EnrollmentTestHarness.samplePublicKey,
            fingerprint: EnrollmentTestHarness.sampleFingerprint
        ))
        #expect(harness.capturedExpected == "ENROLL \(EnrollmentTestHarness.sampleKeyReference)")
        #expect(harness.capturedPrompt.contains("ENROLL \(EnrollmentTestHarness.sampleKeyReference)"))
        #expect(harness.installedSignals == [SIGTERM, SIGINT])
        #expect(harness.installedHandlersNonNil)
        #expect(harness.installedFlags.allSatisfy { ($0 & SA_RESTART) == 0 })
        #expect(harness.restoredSignals == [SIGINT, SIGTERM])
        #expect(harness.restoredFlags == [SIGINT * 10, SIGTERM * 10])
        #expect(harness.deletedKeys.isEmpty)
        let confirmIndex = try #require(harness.events.firstIndex(of: "confirm"))
        let createIndex = try #require(harness.events.firstIndex(of: "create:\(EnrollmentTestHarness.sampleKeyReference)"))
        #expect(confirmIndex < createIndex)
    }

    @Test func preCreationCancellationAndSignalCreateNoKey() {
        let cancelHarness = EnrollmentTestHarness {
            $0.onConfirm = { _ in throw AuthorityRefusal.cancelled }
        }
        cancelHarness.expectRefusal(.cancelled)
        #expect(!cancelHarness.createdKey)

        let signalHarness = EnrollmentTestHarness {
            $0.onConfirm = { $0.terminated = true }
        }
        signalHarness.expectRefusal(.cancelled)
        #expect(!signalHarness.createdKey)
    }

    @Test func signalDuringKeyCreationHandlesFailureAndSuccessRollback() {
        EnrollmentTestHarness {
            $0.onCreateKey = {
                $0.terminated = true
                throw AuthorityRefusal.secureEnclaveUnavailable
            }
        }.expectRefusal(.cancelled)

        let createdThenSignalled = EnrollmentTestHarness {
            $0.onCreateKey = Self.signalDuringCreate
        }
        createdThenSignalled.expectRefusal(.cancelled, deleted: [EnrollmentTestHarness.sampleKeyReference])
        #expect(!createdThenSignalled.extractedKey)
    }

    @Test func signalAndErrorsAfterCreationRollBackKey() {
        let deleted = [EnrollmentTestHarness.sampleKeyReference]

        EnrollmentTestHarness {
            $0.onComputeFingerprint = {
                $0.terminated = true
                return EnrollmentTestHarness.sampleFingerprint
            }
        }.expectRefusal(.cancelled, deleted: deleted)

        EnrollmentTestHarness {
            $0.onExtractPublicKey = { _ in throw AuthorityRefusal.invalidPublicKey }
        }.expectRefusal(.invalidPublicKey, deleted: deleted)

        EnrollmentTestHarness {
            $0.deleteSucceeds = false
            $0.onCreateKey = Self.signalDuringCreate
        }.expectRefusal(.keychainFailure, deleted: deleted)
    }

    @Test func sigactionInstallFailureFailsClosedAndRestoresPartialHandlers() {
        let cases: [(signal: Int32, restored: [Int32], flags: [Int32])] = [
            (SIGTERM, [], []),
            (SIGINT, [SIGTERM], [SIGTERM * 10]),
        ]
        for entry in cases {
            let harness = EnrollmentTestHarness { $0.failInstallOnSignal = entry.signal }
            harness.expectRefusal(.nativeCryptoFailure, restored: entry.restored)
            #expect(!harness.confirmed && !harness.createdKey)
            #expect(harness.restoredFlags == entry.flags)
        }
    }

    @Test func directCHandlerCallbackSetsAtomicFlagAndTriggersRollback() {
        // Exercises the real `@convention(c)` handler's `sig_atomic_t` flag write via direct
        // synthetic callback invocation; does not prove real OS signal delivery or `/dev/tty` EINTR.
        let harness = EnrollmentTestHarness {
            $0.useLiveFlagHooks = true
            $0.onCreateKey = {
                $0.capturedTermHandler?(SIGTERM)
                return "created-key"
            }
        }
        harness.expectRefusal(.cancelled, deleted: [EnrollmentTestHarness.sampleKeyReference])
        #expect(!EnrollmentSignalGuard.Hooks.live.hasReceivedSignal())
    }

    @Test func liveDarwinSigtermInIsolatedChildRollsBackKeyAndRestoresHandlers() throws {
        // Runs in a dedicated child process so live `sigaction` installation and `SIGTERM`
        // delivery are isolated from the Swift Testing runner's signal mask and dispositions.
        let probeURL = try #require(
            LiveSignalProbeRunner.locateExecutable(),
            "EnrollmentSignalProbe helper executable not found beside test bundle"
        )
        let run = try LiveSignalProbeRunner.runAndDeliverSigterm(executableURL: probeURL)
        #expect(run.completedWithinWatchdog)
        #expect(run.terminationReason == .exit)
        #expect(run.terminationStatus == 0)
        #expect(run.receipt.refusal == AuthorityRefusal.cancelled.rawValue)
        #expect(run.receipt.confirmed)
        #expect(run.receipt.createdKey)
        #expect(run.receipt.signalObserved)
        #expect(!run.receipt.extractedPublicKey)
        #expect(!run.receipt.computedFingerprint)
        #expect(run.receipt.deletedKeys == [LiveSignalProbeRunner.expectedKeyReference])
        #expect(run.receipt.priorHandlersRestored)
        #expect(run.receipt.signalMaskRestored)
        #expect(run.receipt.liveFlagResetAfterExit)
        #expect(!run.receipt.priorSentinelInvoked)
    }
}

private final class ProbeBundleAnchor {}

private struct LiveSignalProbeReceipt: Decodable {
    let refusal: String
    let confirmed: Bool
    let createdKey: Bool
    let signalObserved: Bool
    let extractedPublicKey: Bool
    let computedFingerprint: Bool
    let deletedKeys: [String]
    let priorHandlersRestored: Bool
    let signalMaskRestored: Bool
    let liveFlagResetAfterExit: Bool
    let priorSentinelInvoked: Bool
}

private struct LiveSignalProbeRun {
    let receipt: LiveSignalProbeReceipt
    let terminationReason: Process.TerminationReason
    let terminationStatus: Int32
    let completedWithinWatchdog: Bool
}

private enum LiveSignalProbeError: Error, CustomStringConvertible {
    case readinessTimedOut(stdout: String, stderr: String)
    case signalSendFailed(errnoCode: Int32)
    case stdoutDrainTimedOut(stdout: String, stderr: String)
    case missingReceiptPayload(stdout: String, stderr: String)

    var description: String {
        switch self {
        case let .readinessTimedOut(stdout, stderr):
            "Probe did not reach post-create readiness within watchdog. stdout=\(stdout) stderr=\(stderr)"
        case let .signalSendFailed(errnoCode):
            "Failed to send live SIGTERM to probe child (errno=\(errnoCode))."
        case let .stdoutDrainTimedOut(stdout, stderr):
            "Probe did not finish writing receipt within watchdog. stdout=\(stdout) stderr=\(stderr)"
        case let .missingReceiptPayload(stdout, stderr):
            "Probe exited without JSON receipt payload. stdout=\(stdout) stderr=\(stderr)"
        }
    }
}

private enum LiveSignalProbeRunner {
    static let expectedKeyReference = "vip.source-authority.owner.00000000-0000-4000-8000-000000000002"
    private static let readyMarker = Data("READY_AFTER_KEY_CREATE\n".utf8)
    private static let watchdogNanoseconds: UInt64 = 5_000_000_000

    static func locateExecutable() -> URL? {
        for directory in candidateDirectories() {
            let candidate = directory.appendingPathComponent("EnrollmentSignalProbe")
            if FileManager.default.isExecutableFile(atPath: candidate.path) {
                return candidate
            }
        }
        return nil
    }

    private static func candidateDirectories() -> [URL] {
        var directories: [URL] = [
            Bundle(for: ProbeBundleAnchor.self).bundleURL.deletingLastPathComponent(),
        ]
        for bundle in Bundle.allBundles where bundle.bundlePath.hasSuffix(".xctest") {
            directories.append(bundle.bundleURL.deletingLastPathComponent())
        }
        let arguments = ProcessInfo.processInfo.arguments
        if let flagIndex = arguments.firstIndex(of: "--test-bundle-path"),
           arguments.indices.contains(flagIndex + 1) {
            directories.append(URL(fileURLWithPath: arguments[flagIndex + 1]).deletingLastPathComponent())
        }
        return directories
    }

    static func runAndDeliverSigterm(executableURL: URL) throws -> LiveSignalProbeRun {
        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        let process = Process()
        process.executableURL = executableURL
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe
        try process.run()
        try? stdoutPipe.fileHandleForWriting.close()
        try? stderrPipe.fileHandleForWriting.close()
        defer { reapIfRunning(process) }

        let deadlineNs = DispatchTime.now().uptimeNanoseconds + watchdogNanoseconds
        let stdoutFD = stdoutPipe.fileHandleForReading.fileDescriptor
        var stdoutData = Data()

        guard readPipe(fd: stdoutFD, into: &stdoutData, until: readyMarker, deadlineNs: deadlineNs) else {
            reapIfRunning(process)
            throw LiveSignalProbeError.readinessTimedOut(
                stdout: decodedText(stdoutData),
                stderr: decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
            )
        }
        guard kill(process.processIdentifier, SIGTERM) == 0 else {
            throw LiveSignalProbeError.signalSendFailed(errnoCode: errno)
        }
        guard readPipe(fd: stdoutFD, into: &stdoutData, until: nil, deadlineNs: deadlineNs) else {
            reapIfRunning(process)
            throw LiveSignalProbeError.stdoutDrainTimedOut(
                stdout: decodedText(stdoutData),
                stderr: decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
            )
        }

        let completedWithinWatchdog = waitForExit(process, deadlineNs: deadlineNs)
        let stderrData = stderrPipe.fileHandleForReading.readDataToEndOfFile()
        let receipt = try decodeReceipt(from: stdoutData, stderrData: stderrData)
        return LiveSignalProbeRun(
            receipt: receipt,
            terminationReason: process.terminationReason,
            terminationStatus: process.terminationStatus,
            completedWithinWatchdog: completedWithinWatchdog
        )
    }

    private enum ReadStep {
        case continueReading
        case reachedEOF
        case failed
    }

    private static func readPipe(
        fd: Int32,
        into buffer: inout Data,
        until marker: Data?,
        deadlineNs: UInt64
    ) -> Bool {
        var chunk = [UInt8](repeating: 0, count: 4096)
        while DispatchTime.now().uptimeNanoseconds < deadlineNs {
            if let marker, buffer.range(of: marker) != nil { return true }
            switch pollAndReadChunk(fd: fd, chunk: &chunk, into: &buffer) {
            case .continueReading: continue
            case .reachedEOF: return marker == nil
            case .failed: return false
            }
        }
        return marker.map { buffer.range(of: $0) != nil } ?? false
    }

    private static func pollAndReadChunk(
        fd: Int32,
        chunk: inout [UInt8],
        into buffer: inout Data
    ) -> ReadStep {
        var descriptor = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
        let ready = poll(&descriptor, 1, 25)
        if ready == 0 { return .continueReading }
        if ready < 0 { return errno == EINTR ? .continueReading : .failed }

        let bytesRead = Darwin.read(fd, &chunk, chunk.count)
        if bytesRead > 0 {
            buffer.append(contentsOf: chunk.prefix(bytesRead))
            return .continueReading
        }
        if bytesRead == 0 { return .reachedEOF }
        return errno == EINTR ? .continueReading : .failed
    }

    private static func waitForExit(_ process: Process, deadlineNs: UInt64) -> Bool {
        while process.isRunning && DispatchTime.now().uptimeNanoseconds < deadlineNs {
            _ = usleep(5_000)
        }
        if process.isRunning {
            reapIfRunning(process)
            return false
        }
        process.waitUntilExit()
        return true
    }

    private static func reapIfRunning(_ process: Process) {
        if process.isRunning {
            _ = kill(process.processIdentifier, SIGKILL)
            process.waitUntilExit()
        }
    }

    private static func decodeReceipt(from stdoutData: Data, stderrData: Data) throws -> LiveSignalProbeReceipt {
        guard let markerRange = stdoutData.range(of: readyMarker) else {
            throw LiveSignalProbeError.missingReceiptPayload(
                stdout: decodedText(stdoutData),
                stderr: decodedText(stderrData)
            )
        }
        let payload = Data(stdoutData[markerRange.upperBound...])
        return try JSONDecoder().decode(LiveSignalProbeReceipt.self, from: payload)
    }

    private static func decodedText(_ data: Data) -> String {
        String(decoding: data, as: UTF8.self)
    }
}
