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
        let executableURL = try #require(
            ExecutableSmokeSession.locateExecutable(),
            "SourceAuthority executable not found beside test bundle"
        )
        let request = Data(#"{"operation":"capabilities","version":1}"#.utf8)
        let run = try ExecutableSmokeSession.run(executableURL: executableURL, input: request)

        #expect(run.completedWithinWatchdog)
        #expect(run.terminationReason == .exit)
        #expect(run.terminationStatus == 0)

        let response = try JSONDecoder().decode(CapabilitiesResponse.self, from: run.stdoutData)
        #expect(response.version == 1)
        #expect(response.ok == true)
        #expect(response.secureEnclaveSigning == "NOT_OBSERVED")
    }

    @Test func unknownOperationExitsTwoWithUnsupportedOperationCode() throws {
        let executableURL = try #require(
            ExecutableSmokeSession.locateExecutable(),
            "SourceAuthority executable not found beside test bundle"
        )
        let request = Data(#"{"operation":"unknown","version":1}"#.utf8)
        let run = try ExecutableSmokeSession.run(executableURL: executableURL, input: request)

        #expect(run.completedWithinWatchdog)
        #expect(run.terminationReason == .exit)
        #expect(run.terminationStatus == 2)

        let response = try JSONDecoder().decode(RefusalResponse.self, from: run.stdoutData)
        #expect(response.version == 1)
        #expect(response.ok == false)
        #expect(response.code == "UNSUPPORTED_OPERATION")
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

    private func drainOutputPipes() -> Bool {
        let stdoutFd = stdoutPipe.fileHandleForReading.fileDescriptor
        let stderrFd = stderrPipe.fileHandleForReading.fileDescriptor
        var stdoutOpen = true
        var stderrOpen = true
        var chunk = [UInt8](repeating: 0, count: 4096)

        while (stdoutOpen || stderrOpen) && DispatchTime.now().uptimeNanoseconds < deadlineNs {
            var descriptors: [pollfd] = []
            if stdoutOpen {
                descriptors.append(pollfd(fd: stdoutFd, events: Int16(POLLIN), revents: 0))
            }
            if stderrOpen {
                descriptors.append(pollfd(fd: stderrFd, events: Int16(POLLIN), revents: 0))
            }
            let ready = descriptors.withUnsafeMutableBufferPointer { buffer in
                poll(buffer.baseAddress, nfds_t(buffer.count), 25)
            }
            if ready == 0 { continue }
            if ready < 0 {
                if errno == EINTR { continue }
                return false
            }

            for descriptor in descriptors {
                let revents = descriptor.revents
                if (revents & Int16(POLLNVAL)) != 0 {
                    if descriptor.fd == stdoutFd { stdoutOpen = false } else { stderrOpen = false }
                    continue
                }
                if (revents & Int16(POLLIN | POLLHUP | POLLERR)) == 0 {
                    continue
                }
                let bytesRead = Darwin.read(descriptor.fd, &chunk, chunk.count)
                if bytesRead > 0 {
                    if descriptor.fd == stdoutFd {
                        stdoutData.append(contentsOf: chunk.prefix(bytesRead))
                        if stdoutData.count > Self.maximumReadBytes { return false }
                    } else {
                        stderrData.append(contentsOf: chunk.prefix(bytesRead))
                        if stderrData.count > Self.maximumReadBytes { return false }
                    }
                } else if bytesRead == 0 {
                    if descriptor.fd == stdoutFd { stdoutOpen = false } else { stderrOpen = false }
                } else if errno != EINTR {
                    return false
                }
            }
        }
        return !stdoutOpen && !stderrOpen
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

    private func decodedText(_ data: Data) -> String {
        String(decoding: data, as: UTF8.self)
    }
}
