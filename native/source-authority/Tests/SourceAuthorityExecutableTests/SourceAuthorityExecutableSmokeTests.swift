import Darwin
import Dispatch
import Foundation
import Testing

/// End-to-end smoke tests for the built `SourceAuthority` executable (`source-authority`).
/// Exercises only read-only `capabilities` and unsupported-operation refusal paths without
/// `@testable import` and without invoking `sign`, `enroll`, `/dev/tty`, or Secure Enclave keys.
@Suite
struct SourceAuthorityExecutableSmokeTests {
    @Test func capabilitiesOperationReturnsOkAndReadOnlyMetadata() throws {
        let stdoutData = try runSmokeRequest(
            #"{"operation":"capabilities","version":1}"#,
            expectedStatus: 0
        )
        let response = try JSONDecoder().decode(CapabilitiesResponse.self, from: stdoutData)
        #expect(response.version == 1)
        #expect(response.ok == true)
        #expect(response.secureEnclaveSigning == "NOT_OBSERVED")
    }

    @Test func unknownOperationExitsTwoWithUnsupportedOperationCode() throws {
        let stdoutData = try runSmokeRequest(
            #"{"operation":"unknown","version":1}"#,
            expectedStatus: 2
        )
        let response = try JSONDecoder().decode(RefusalResponse.self, from: stdoutData)
        #expect(response.version == 1)
        #expect(response.ok == false)
        #expect(response.code == "UNSUPPORTED_OPERATION")
    }

    private func runSmokeRequest(_ json: String, expectedStatus: Int32) throws -> Data {
        let executableURL = try #require(
            ExecutableSmokeSession.locateExecutable(),
            "SourceAuthority executable not found beside test bundle"
        )
        let run = try ExecutableSmokeSession.run(executableURL: executableURL, input: Data(json.utf8))
        #expect(run.completedWithinWatchdog)
        #expect(run.terminationReason == .exit)
        #expect(run.terminationStatus == expectedStatus)
        return run.stdoutData
    }
}

private final class SmokeBundleAnchor {}

private struct CapabilitiesResponse: Decodable {
    let version: Int
    let ok: Bool
    let macosSupported: Bool
    let secureEnclaveHostCandidate: Bool
    let userPresenceCapability: Bool
    let secureEnclaveSigning: String

    enum CodingKeys: String, CodingKey {
        case version
        case ok
        case macosSupported = "macos_supported"
        case secureEnclaveHostCandidate = "secure_enclave_host_candidate"
        case userPresenceCapability = "user_presence_capability"
        case secureEnclaveSigning = "secure_enclave_signing"
    }
}

private struct RefusalResponse: Decodable {
    let version: Int
    let ok: Bool
    let code: String
}

private struct ExecutableSmokeRun {
    let stdoutData: Data
    let stderrData: Data
    let terminationReason: Process.TerminationReason
    let terminationStatus: Int32
    let completedWithinWatchdog: Bool
}

private struct ExecutableSmokeFailure: Error, CustomStringConvertible {
    let description: String
}

private final class ExecutableSmokeSession {
    private static let candidateExecutableNames = ["source-authority", "SourceAuthority"]
    private static let watchdogNanoseconds: UInt64 = 5_000_000_000
    private static let maximumReadBytes = 65_536

    private let process: Process
    private let stdinPipe = Pipe()
    private let stdoutPipe = Pipe()
    private let stderrPipe = Pipe()
    private let deadlineNs: UInt64
    private var stdoutData = Data()
    private var stderrData = Data()

    private init(executableURL: URL) throws {
        let process = Process()
        process.executableURL = executableURL
        process.standardInput = stdinPipe
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe
        try process.run()
        try? stdinPipe.fileHandleForReading.close()
        try? stdoutPipe.fileHandleForWriting.close()
        try? stderrPipe.fileHandleForWriting.close()
        self.process = process
        self.deadlineNs = DispatchTime.now().uptimeNanoseconds + Self.watchdogNanoseconds
    }

    static func locateExecutable() -> URL? {
        for directory in candidateDirectories() {
            for executableName in candidateExecutableNames {
                let candidate = directory.appendingPathComponent(executableName)
                if isExecutableRegularFile(at: candidate) {
                    return candidate
                }
            }
        }
        return nil
    }

    private static func isExecutableRegularFile(at url: URL) -> Bool {
        var isDirectory: ObjCBool = false
        guard FileManager.default.fileExists(atPath: url.path, isDirectory: &isDirectory),
              !isDirectory.boolValue else {
            return false
        }
        return FileManager.default.isExecutableFile(atPath: url.path)
    }

    private static func candidateDirectories() -> [URL] {
        var directories = [Bundle(for: SmokeBundleAnchor.self).bundleURL.deletingLastPathComponent()]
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

    static func run(executableURL: URL, input: Data) throws -> ExecutableSmokeRun {
        let session = try ExecutableSmokeSession(executableURL: executableURL)
        return try session.execute(input: input)
    }

    private func execute(input: Data) throws -> ExecutableSmokeRun {
        defer { reapIfRunning() }
        writeAndCloseStdin(input)
        let drainedWithinWatchdog = drainOutputPipes()
        guard drainedWithinWatchdog else {
            reapIfRunning()
            throw ExecutableSmokeFailure(
                description: "SourceAuthority helper timed out or exceeded output bound. stdout=\(decodedText(stdoutData)) stderr=\(decodedText(stderrData))"
            )
        }
        let exitedWithinWatchdog = waitForExit()
        return ExecutableSmokeRun(
            stdoutData: stdoutData,
            stderrData: stderrData,
            terminationReason: process.terminationReason,
            terminationStatus: process.terminationStatus,
            completedWithinWatchdog: exitedWithinWatchdog
        )
    }

    private func writeAndCloseStdin(_ input: Data) {
        let writer = stdinPipe.fileHandleForWriting
        try? writer.write(contentsOf: input)
        try? writer.close()
    }

    private struct PipeStreamState {
        let fd: Int32
        var isOpen = true
        var data = Data()

        mutating func append(_ chunk: [UInt8], count: Int, limit: Int) -> Bool {
            data.append(contentsOf: chunk.prefix(count))
            return data.count <= limit
        }
    }

    private enum PollOutcome {
        case ready
        case retry
        case failed
    }

    private enum ReadOutcome {
        case ok
        case closed
        case failed
    }

    private func drainOutputPipes() -> Bool {
        var streams = [
            PipeStreamState(fd: stdoutPipe.fileHandleForReading.fileDescriptor),
            PipeStreamState(fd: stderrPipe.fileHandleForReading.fileDescriptor),
        ]
        defer {
            stdoutData = streams[0].data
            stderrData = streams[1].data
        }
        var chunk = [UInt8](repeating: 0, count: 4096)

        while hasOpenStream(streams) && isWithinWatchdog() {
            if !drainPollCycle(streams: &streams, buffer: &chunk) {
                return false
            }
        }
        return !hasOpenStream(streams)
    }

    private func isWithinWatchdog() -> Bool {
        DispatchTime.now().uptimeNanoseconds < deadlineNs
    }

    private func hasOpenStream(_ streams: [PipeStreamState]) -> Bool {
        streams.contains { $0.isOpen }
    }

    private func activePollDescriptors(for streams: [PipeStreamState]) -> [pollfd] {
        streams
            .filter { $0.isOpen }
            .map { pollfd(fd: $0.fd, events: Int16(POLLIN), revents: 0) }
    }

    private func pollOnce(_ descriptors: inout [pollfd]) -> PollOutcome {
        let ready = descriptors.withUnsafeMutableBufferPointer { buffer in
            poll(buffer.baseAddress, nfds_t(buffer.count), 25)
        }
        if ready > 0 { return .ready }
        if ready == 0 { return .retry }
        return errno == EINTR ? .retry : .failed
    }

    private func drainPollCycle(streams: inout [PipeStreamState], buffer: inout [UInt8]) -> Bool {
        var descriptors = activePollDescriptors(for: streams)
        switch pollOnce(&descriptors) {
        case .retry:
            return true
        case .failed:
            return false
        case .ready:
            return processDescriptors(descriptors, streams: &streams, buffer: &buffer)
        }
    }

    private func processDescriptors(
        _ descriptors: [pollfd],
        streams: inout [PipeStreamState],
        buffer: inout [UInt8]
    ) -> Bool {
        for descriptor in descriptors {
            if !processDescriptor(descriptor, streams: &streams, buffer: &buffer) {
                return false
            }
        }
        return true
    }

    private func processDescriptor(
        _ descriptor: pollfd,
        streams: inout [PipeStreamState],
        buffer: inout [UInt8]
    ) -> Bool {
        guard let index = streams.firstIndex(where: { $0.fd == descriptor.fd }) else {
            return true
        }
        if isInvalidDescriptor(descriptor.revents) {
            streams[index].isOpen = false
            return true
        }
        guard isReadableOrClosed(descriptor.revents) else {
            return true
        }
        let outcome = readAndAppend(into: &streams[index], buffer: &buffer)
        return applyReadOutcome(outcome, to: &streams[index])
    }

    private func isInvalidDescriptor(_ revents: Int16) -> Bool {
        (revents & Int16(POLLNVAL)) != 0
    }

    private func isReadableOrClosed(_ revents: Int16) -> Bool {
        let readyMask = Int16(POLLIN | POLLHUP | POLLERR)
        return (revents & readyMask) != 0
    }

    private func readAndAppend(
        into stream: inout PipeStreamState,
        buffer: inout [UInt8]
    ) -> ReadOutcome {
        let bytesRead = Darwin.read(stream.fd, &buffer, buffer.count)
        if bytesRead > 0 {
            let withinBound = stream.append(buffer, count: bytesRead, limit: Self.maximumReadBytes)
            return withinBound ? .ok : .failed
        }
        if bytesRead == 0 { return .closed }
        return errno == EINTR ? .ok : .failed
    }

    private func applyReadOutcome(_ outcome: ReadOutcome, to stream: inout PipeStreamState) -> Bool {
        switch outcome {
        case .ok:
            return true
        case .closed:
            stream.isOpen = false
            return true
        case .failed:
            return false
        }
    }

    private func waitForExit() -> Bool {
        while process.isRunning && isWithinWatchdog() {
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

    private func decodedText(_ data: Data) -> String {
        String(decoding: data, as: UTF8.self)
    }
}
