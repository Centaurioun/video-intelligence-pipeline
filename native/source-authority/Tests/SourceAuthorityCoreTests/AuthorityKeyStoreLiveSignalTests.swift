import Darwin
import Dispatch
import Foundation
import Testing
@testable import SourceAuthorityCore

#if DEBUG
private let isDebugBuild = true
#else
private let isDebugBuild = false
#endif

/// Isolated child-process Darwin regression test exercising real live `sigaction` installation
/// and cross-process `SIGTERM` delivery after synthetic permanent-key creation, without
/// contaminating the Swift Testing runner's signal mask or dispositions and without creating
/// a real Secure Enclave key or claiming `/dev/tty` `fgets` `EINTR` coverage.
@Suite(.serialized)
struct AuthorityKeyStoreLiveSignalTests {
    @Test(.enabled(if: isDebugBuild, "EnrollmentSignalProbe requires a DEBUG build for @testable import SourceAuthorityCore"))
    func liveDarwinSigtermInIsolatedChildRollsBackKeyAndRestoresHandlers() throws {
        let probeURL = try #require(
            LiveSignalProbeSession.locateExecutable(),
            "EnrollmentSignalProbe helper executable not found beside test bundle"
        )
        let run = try LiveSignalProbeSession.runAndDeliverSigterm(executableURL: probeURL)
        #expect(run.completedWithinWatchdog)
        #expect(run.terminationReason == .exit)
        #expect(run.terminationStatus == 0)
        #expect(run.receipt == [
            "refusal": AuthorityRefusal.cancelled.rawValue,
            "confirmed": "true",
            "createdKey": "true",
            "signalObserved": "true",
            "extractedPublicKey": "false",
            "computedFingerprint": "false",
            "deletedKeys": "vip.source-authority.owner.00000000-0000-4000-8000-000000000002",
            "priorHandlersRestored": "true",
            "signalMaskRestored": "true",
            "previousThreadMaskRestored": "true",
            "liveFlagResetAfterExit": "true",
            "priorSentinelInvoked": "false",
        ])
    }
}

private final class ProbeBundleAnchor {}

private struct LiveSignalProbeRun {
    let receipt: [String: String]
    let terminationReason: Process.TerminationReason
    let terminationStatus: Int32
    let completedWithinWatchdog: Bool
}

private struct LiveSignalProbeFailure: Error, CustomStringConvertible {
    let description: String
}

private final class LiveSignalProbeSession {
    private static let readyMarker = Data("READY_AFTER_KEY_CREATE\n".utf8)
    private static let watchdogNanoseconds: UInt64 = 5_000_000_000

    private enum ReadStep {
        case continueReading
        case reachedEOF
        case failed
    }

    private let process: Process
    private let stdoutPipe = Pipe()
    private let stderrPipe = Pipe()
    private let deadlineNs: UInt64
    private var stdoutData = Data()

    private init(executableURL: URL) throws {
        let process = Process()
        process.executableURL = executableURL
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe
        try process.run()
        try? stdoutPipe.fileHandleForWriting.close()
        try? stderrPipe.fileHandleForWriting.close()
        self.process = process
        self.deadlineNs = DispatchTime.now().uptimeNanoseconds + Self.watchdogNanoseconds
    }

    static func locateExecutable() -> URL? {
        candidateDirectories()
            .map { $0.appendingPathComponent("EnrollmentSignalProbe") }
            .first { FileManager.default.isExecutableFile(atPath: $0.path) }
    }

    private static func candidateDirectories() -> [URL] {
        var directories = [Bundle(for: ProbeBundleAnchor.self).bundleURL.deletingLastPathComponent()]
        directories.append(contentsOf: Bundle.allBundles
            .filter { $0.bundlePath.hasSuffix(".xctest") }
            .map { $0.bundleURL.deletingLastPathComponent() })
        let arguments = ProcessInfo.processInfo.arguments
        if let flagIndex = arguments.firstIndex(of: "--test-bundle-path"),
           arguments.indices.contains(flagIndex + 1) {
            directories.append(URL(fileURLWithPath: arguments[flagIndex + 1]).deletingLastPathComponent())
        }
        return directories
    }

    static func runAndDeliverSigterm(executableURL: URL) throws -> LiveSignalProbeRun {
        let session = try LiveSignalProbeSession(executableURL: executableURL)
        return try session.execute()
    }

    private func execute() throws -> LiveSignalProbeRun {
        defer { reapIfRunning() }
        try expectPipeRead(readPipe(until: Self.readyMarker), phase: "post-create readiness")
        guard kill(process.processIdentifier, SIGTERM) == 0 else {
            throw LiveSignalProbeFailure(description: "kill(SIGTERM) failed with errno=\(errno)")
        }
        try expectPipeRead(readPipe(until: nil), phase: "receipt drain")
        let completedWithinWatchdog = waitForExit()
        return LiveSignalProbeRun(
            receipt: try decodeReceipt(),
            terminationReason: process.terminationReason,
            terminationStatus: process.terminationStatus,
            completedWithinWatchdog: completedWithinWatchdog
        )
    }

    private func expectPipeRead(_ succeeded: Bool, phase: String) throws {
        guard !succeeded else { return }
        reapIfRunning()
        let stderrText = decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
        throw LiveSignalProbeFailure(
            description: "Probe timed out during \(phase). stdout=\(decodedText(stdoutData)) stderr=\(stderrText)"
        )
    }

    private func readPipe(until marker: Data?) -> Bool {
        var chunk = [UInt8](repeating: 0, count: 4096)
        while DispatchTime.now().uptimeNanoseconds < deadlineNs {
            if let marker, stdoutData.range(of: marker) != nil { return true }
            switch pollAndReadChunk(chunk: &chunk) {
            case .continueReading: continue
            case .reachedEOF: return marker == nil
            case .failed: return false
            }
        }
        return marker.map { stdoutData.range(of: $0) != nil } ?? false
    }

    private func pollAndReadChunk(chunk: inout [UInt8]) -> ReadStep {
        let fd = stdoutPipe.fileHandleForReading.fileDescriptor
        var descriptor = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
        let ready = poll(&descriptor, 1, 25)
        if ready == 0 { return .continueReading }
        if ready < 0 { return errno == EINTR ? .continueReading : .failed }

        let bytesRead = Darwin.read(fd, &chunk, chunk.count)
        if bytesRead > 0 {
            stdoutData.append(contentsOf: chunk.prefix(bytesRead))
            return .continueReading
        }
        if bytesRead == 0 { return .reachedEOF }
        return errno == EINTR ? .continueReading : .failed
    }

    private func waitForExit() -> Bool {
        while process.isRunning && DispatchTime.now().uptimeNanoseconds < deadlineNs {
            _ = usleep(5_000)
        }
        if process.isRunning {
            reapIfRunning()
            return false
        }
        process.waitUntilExit()
        return true
    }

    private func reapIfRunning() {
        if process.isRunning {
            _ = kill(process.processIdentifier, SIGKILL)
            process.waitUntilExit()
        }
    }

    private func decodeReceipt() throws -> [String: String] {
        guard let markerRange = stdoutData.range(of: Self.readyMarker) else {
            let stderrText = decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
            throw LiveSignalProbeFailure(
                description: "Missing receipt payload. stdout=\(decodedText(stdoutData)) stderr=\(stderrText)"
            )
        }
        return try JSONDecoder().decode([String: String].self, from: Data(stdoutData[markerRange.upperBound...]))
    }

    private func decodedText(_ data: Data) -> String {
        String(decoding: data, as: UTF8.self)
    }
}
