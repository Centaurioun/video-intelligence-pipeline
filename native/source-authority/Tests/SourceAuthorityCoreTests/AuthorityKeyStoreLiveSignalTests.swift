import Darwin
import Dispatch
import Foundation
import Testing
@testable import SourceAuthorityCore

/// Isolated child-process Darwin regression test exercising real live `sigaction` installation
/// and cross-process `SIGTERM` delivery after synthetic permanent-key creation, without
/// contaminating the Swift Testing runner's signal mask or dispositions and without creating
/// a real Secure Enclave key or claiming `/dev/tty` `fgets` `EINTR` coverage.
@Suite(.serialized)
struct AuthorityKeyStoreLiveSignalTests {
    @Test func liveDarwinSigtermInIsolatedChildRollsBackKeyAndRestoresHandlers() throws {
        let probeURL = try #require(
            LiveSignalProbeRunner.locateExecutable(),
            "EnrollmentSignalProbe helper executable not found beside test bundle"
        )
        let run = try LiveSignalProbeRunner.runAndDeliverSigterm(executableURL: probeURL)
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

private enum LiveSignalProbeRunner {
    private static let readyMarker = Data("READY_AFTER_KEY_CREATE\n".utf8)
    private static let watchdogNanoseconds: UInt64 = 5_000_000_000

    private enum ReadStep {
        case continueReading
        case reachedEOF
        case failed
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
        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        let process = try launchProbe(executableURL: executableURL, stdout: stdoutPipe, stderr: stderrPipe)
        defer { reapIfRunning(process) }

        let deadlineNs = DispatchTime.now().uptimeNanoseconds + watchdogNanoseconds
        let stdoutFD = stdoutPipe.fileHandleForReading.fileDescriptor
        var stdoutData = Data()

        try expectPipeRead(
            readPipe(fd: stdoutFD, into: &stdoutData, until: readyMarker, deadlineNs: deadlineNs),
            phase: "post-create readiness",
            process: process,
            stdoutData: stdoutData,
            stderrPipe: stderrPipe
        )
        guard kill(process.processIdentifier, SIGTERM) == 0 else {
            throw LiveSignalProbeFailure(description: "kill(SIGTERM) failed with errno=\(errno)")
        }
        try expectPipeRead(
            readPipe(fd: stdoutFD, into: &stdoutData, until: nil, deadlineNs: deadlineNs),
            phase: "receipt drain",
            process: process,
            stdoutData: stdoutData,
            stderrPipe: stderrPipe
        )

        let completedWithinWatchdog = waitForExit(process, deadlineNs: deadlineNs)
        let receipt = try decodeReceipt(from: stdoutData, stderrPipe: stderrPipe)
        return LiveSignalProbeRun(
            receipt: receipt,
            terminationReason: process.terminationReason,
            terminationStatus: process.terminationStatus,
            completedWithinWatchdog: completedWithinWatchdog
        )
    }

    private static func launchProbe(executableURL: URL, stdout: Pipe, stderr: Pipe) throws -> Process {
        let process = Process()
        process.executableURL = executableURL
        process.standardOutput = stdout
        process.standardError = stderr
        try process.run()
        try? stdout.fileHandleForWriting.close()
        try? stderr.fileHandleForWriting.close()
        return process
    }

    private static func expectPipeRead(
        _ succeeded: Bool,
        phase: String,
        process: Process,
        stdoutData: Data,
        stderrPipe: Pipe
    ) throws {
        guard !succeeded else { return }
        reapIfRunning(process)
        let stderrText = decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
        throw LiveSignalProbeFailure(
            description: "Probe timed out during \(phase). stdout=\(decodedText(stdoutData)) stderr=\(stderrText)"
        )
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

    private static func decodeReceipt(from stdoutData: Data, stderrPipe: Pipe) throws -> [String: String] {
        guard let markerRange = stdoutData.range(of: readyMarker) else {
            let stderrText = decodedText(stderrPipe.fileHandleForReading.readDataToEndOfFile())
            throw LiveSignalProbeFailure(
                description: "Missing receipt payload. stdout=\(decodedText(stdoutData)) stderr=\(stderrText)"
            )
        }
        let payload = Data(stdoutData[markerRange.upperBound...])
        return try JSONDecoder().decode([String: String].self, from: payload)
    }

    private static func decodedText(_ data: Data) -> String {
        String(decoding: data, as: UTF8.self)
    }
}
