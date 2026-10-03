import Foundation
import CryptoKit

public struct RunnerAttestation: Codable, Equatable {
    public let bundleIdentifier: String
    public let executablePath: String
    public let executableDigest: String?
    public let configDigest: String
    public let childExecutablePath: String
    public let childPID: Int32
    public let childExitStatus: Int32
    public let lifecycle: ChildLifecycleRecord
    public let environmentKeys: [String]
    public let outputArtifactDigests: [String: String]

    public init(bundleIdentifier: String, executableURL: URL, configData: Data, child: ChildResult, environment: [String: String], outputs: [URL: String] = [:]) {
        self.bundleIdentifier = bundleIdentifier; self.executablePath = executableURL.path
        self.executableDigest = Self.digest(executableURL); self.configDigest = Self.hash(configData)
        self.childExecutablePath = executableURL.path; self.childPID = child.pid; self.childExitStatus = child.exitStatus
        self.lifecycle = child.lifecycle
        self.environmentKeys = environment.keys.sorted(); self.outputArtifactDigests = outputs.reduce(into: [:]) { result, item in result[item.0.lastPathComponent] = item.1 }
    }

    public func write(to url: URL) throws {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted, .sortedKeys]; encoder.dataEncodingStrategy = .base64
        try encoder.encode(self).write(to: url, options: .atomic)
    }

    public static func hash(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
    public static func digest(_ url: URL) -> String? { guard let data = try? Data(contentsOf: url) else { return nil }; return hash(data) }
}
