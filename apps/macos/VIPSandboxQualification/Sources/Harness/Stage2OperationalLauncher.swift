import Foundation
import Darwin
import CryptoKit

#if VIP_STAGE2_OPERATIONAL_BUILD
public enum Stage2OperationalLauncherError: Error, Equatable {
    case invalidInvocation
    case activationRecordMissing
    case boundedInputRejected
    case manifestIdentityMismatch
    case activationIdentityMismatch
    case authorityRejected
    case sequenceFailed
    case detachFailed
}

public struct Stage2OperationalBuildIdentity: Equatable {
    public let sourceCommit: String
    public let sourceTree: String
    public let manifestSHA256: String
    public let buildInputCommitmentSHA256: String

    public init(sourceCommit: String, sourceTree: String, manifestSHA256: String,
                buildInputCommitmentSHA256: String) {
        self.sourceCommit = sourceCommit
        self.sourceTree = sourceTree
        self.manifestSHA256 = manifestSHA256
        self.buildInputCommitmentSHA256 = buildInputCommitmentSHA256
    }

    fileprivate func validate() throws {
        guard sourceCommit.matches(#"^[0-9a-f]{40}$"#), sourceTree.matches(#"^[0-9a-f]{40}$"#),
              manifestSHA256.matches(#"^[0-9a-f]{64}$"#), buildInputCommitmentSHA256.matches(#"^[0-9a-f]{64}$"#) else {
            throw Stage2OperationalLauncherError.activationIdentityMismatch
        }
    }
}

public struct Stage2OperationalLaunchArguments: Equatable {
    public let activationRecordPath: String
    public let requestSeparateDetach: Bool
}

public enum Stage2OperationalArgumentParser {
    public static let fixedActivationRecordPath = "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage2/activation-rul156-20261216-b.json"

    public static func parse(_ arguments: [String]) throws -> Stage2OperationalLaunchArguments {
        guard arguments.count == 2 || arguments.count == 3,
              arguments.first == "--activation-record",
              arguments[1] == fixedActivationRecordPath,
              arguments.filter({ $0 == "--activation-record" }).count == 1 else {
            throw Stage2OperationalLauncherError.invalidInvocation
        }
        let detach = arguments.count == 3
        guard !detach || arguments[2] == "--detach-after-evidence",
              arguments.filter({ $0 == "--detach-after-evidence" }).count == (detach ? 1 : 0) else {
            throw Stage2OperationalLauncherError.invalidInvocation
        }
        return Stage2OperationalLaunchArguments(activationRecordPath: fixedActivationRecordPath,
            requestSeparateDetach: detach)
    }
}

public struct Stage2OperationalLaunchContext {
    public let validatedManifest: Stage2ValidatedSuccessorManifest
    public let validatedActivation: Stage2ValidatedActivationRecord
    public let requestSeparateDetach: Bool

    fileprivate init(validatedManifest: Stage2ValidatedSuccessorManifest,
                     validatedActivation: Stage2ValidatedActivationRecord,
                     requestSeparateDetach: Bool) {
        self.validatedManifest = validatedManifest
        self.validatedActivation = validatedActivation
        self.requestSeparateDetach = requestSeparateDetach
    }
}

public protocol Stage2OperationalDetachHandler {
    func performSeparatelyAuthorizedDetach(manifest: Stage2Manifest,
                                           after sequence: Stage2SequenceResult) throws -> Stage2OperationResult
}

extension Stage2ConcreteOperationalBackend: Stage2OperationalDetachHandler {}

public struct Stage2OperationalLaunchOutcome {
    public let sequence: Stage2SequenceResult
    public let detach: Stage2OperationResult?
}

public enum Stage2OperationalLauncher {
    public static let maximumActivationRecordBytes = 65_536
    public static let maximumManifestBytes = 1_048_576
    public static let fixedManifestPath = "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/docs/agent-runs/2026-12-17-rul164-stage2-operation-manifest-v2.json"
    public static let consumedAttemptID = "rul147-20261216-a"
    public static let proposedAttemptID = "rul156-20261216-b"

    public static func validateBoundedActivation(_ data: Data?) throws -> Data {
        guard let data else { throw Stage2OperationalLauncherError.activationRecordMissing }
        guard data.count <= maximumActivationRecordBytes else { throw Stage2OperationalLauncherError.boundedInputRejected }
        return data
    }

    public static func currentExecutableSHA256() throws -> String {
        try Stage2OperationalInputReader.currentExecutableSHA256()
    }

    public static func prepare(manifestBytes: Data, activationBytes: Data,
                               arguments: Stage2OperationalLaunchArguments,
                               buildIdentity: Stage2OperationalBuildIdentity,
                               observedLauncherSHA256: String,
                               architectDirectiveID: String,
                               ownerApprovalEvidenceReference: String) throws -> Stage2OperationalLaunchContext {
        try buildIdentity.validate()
        _ = try validateBoundedActivation(activationBytes)
        guard manifestBytes.count <= maximumManifestBytes,
              observedLauncherSHA256.matches(#"^[0-9a-f]{64}$"#) else {
            throw Stage2OperationalLauncherError.boundedInputRejected
        }

        let manifest: Stage2ValidatedSuccessorManifest
        do { manifest = try Stage2ValidatedSuccessorManifest.load(manifestBytes) }
        catch { throw Stage2OperationalLauncherError.manifestIdentityMismatch }
        guard manifest.sha256 == buildIdentity.manifestSHA256,
              manifest.manifest.operationalDispatchEnabled == false,
              manifest.manifest.proposedAttemptId == proposedAttemptID,
              manifest.manifest.consumedAttemptId == consumedAttemptID else {
            throw Stage2OperationalLauncherError.manifestIdentityMismatch
        }

        guard let claims = try? JSONSerialization.jsonObject(with: activationBytes) as? [String: Any],
              let compiledLauncherSHA256 = claims["compiledLauncherSHA256"] as? String,
              let optionalDetachAuthorized = claims["optionalDetachAuthorized"] as? Bool,
              compiledLauncherSHA256 == observedLauncherSHA256 else {
            throw Stage2OperationalLauncherError.activationIdentityMismatch
        }
        if arguments.requestSeparateDetach && !optionalDetachAuthorized {
            throw Stage2OperationalLauncherError.authorityRejected
        }
        let contract: Stage2ActivationContract
        do {
            contract = try Stage2ActivationContract.bind(validatedManifest: manifest,
                operationalSourceCommit: buildIdentity.sourceCommit,
                operationalSourceTree: buildIdentity.sourceTree,
                buildInputCommitmentSHA256: buildIdentity.buildInputCommitmentSHA256,
                compiledLauncherSHA256: compiledLauncherSHA256,
                architectDirectiveID: architectDirectiveID,
                ownerApprovalEvidenceReference: ownerApprovalEvidenceReference,
                optionalDetachAuthorized: optionalDetachAuthorized)
        } catch { throw Stage2OperationalLauncherError.activationIdentityMismatch }

        let activation: Stage2ValidatedActivationRecord
        do { activation = try Stage2ActivationRecordValidator.validate(activationBytes, against: contract) }
        catch { throw Stage2OperationalLauncherError.activationIdentityMismatch }
        return Stage2OperationalLaunchContext(validatedManifest: manifest,
            validatedActivation: activation, requestSeparateDetach: arguments.requestSeparateDetach)
    }

    /// Runs the shared ordered sequence. Tests inject only synthetic backends;
    /// production supplies the concrete, compile-gated backend after preparation.
    public static func execute(_ context: Stage2OperationalLaunchContext,
                               backend: Stage2OperationBackend,
                               admission: Stage2AdmissionBackend,
                               detachHandler: Stage2OperationalDetachHandler? = nil) throws -> Stage2OperationalLaunchOutcome {
        let manifest = context.validatedManifest.manifest
        let sequence = try Stage2OperationSequence.run(manifest, backend: backend, admission: admission,
            activationRecord: context.validatedActivation)
        guard sequence.succeeded || !context.requestSeparateDetach else {
            throw Stage2OperationalLauncherError.sequenceFailed
        }
        guard context.requestSeparateDetach else {
            return Stage2OperationalLaunchOutcome(sequence: sequence, detach: nil)
        }
        guard let detachHandler else { throw Stage2OperationalLauncherError.authorityRejected }
        let detach = try detachHandler.performSeparatelyAuthorizedDetach(manifest: manifest, after: sequence)
        return Stage2OperationalLaunchOutcome(sequence: sequence, detach: detach)
    }

    public static func exitCode(for error: Error) -> Int32 {
        switch error {
        case Stage2OperationalLauncherError.invalidInvocation: return 64
        case Stage2OperationalLauncherError.activationRecordMissing: return 66
        case Stage2OperationalLauncherError.boundedInputRejected: return 65
        case Stage2OperationalLauncherError.manifestIdentityMismatch: return 65
        case Stage2OperationalLauncherError.activationIdentityMismatch: return 77
        case Stage2OperationalLauncherError.authorityRejected: return 77
        case Stage2OperationalLauncherError.sequenceFailed: return 20
        case Stage2OperationalLauncherError.detachFailed: return 21
        default: return 70
        }
    }

    public static func exitCode(for sequence: Stage2SequenceResult) -> Int32 {
        guard let failed = sequence.completed.last(where: { !$0.passed }), let failure = failed.failure else { return 20 }
        switch failure {
        case .predicateFailed, .requiredOutputIncomplete: return 65
        case .processExited(let status): return status > 0 && status < 126 ? status : 70
        case .deadlineExceeded: return 124
        case .operationRejected: return 70
        }
    }

    public static func failureSummary(for sequence: Stage2SequenceResult) -> String {
        let operation = sequence.stoppedAt?.rawValue ?? "unknown"
        guard let failed = sequence.completed.last(where: { !$0.passed }) else {
            return "operation=\(operation) failure=NOT_RECORDED"
        }
        return "operation=\(failed.operation.rawValue) failure=\(String(describing: failed.failure ?? .requiredOutputIncomplete))"
    }
}

private enum Stage2OperationalInputReader {
    static func read(_ path: String, maximumBytes: Int) throws -> Data {
        guard path.hasPrefix("/"), maximumBytes > 0 else { throw Stage2OperationalLauncherError.boundedInputRejected }
        let components = path.split(separator: "/").map(String.init)
        guard !components.isEmpty, components.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else {
            throw Stage2OperationalLauncherError.boundedInputRejected
        }
        var directory = Darwin.open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard directory >= 0 else { throw Stage2OperationalLauncherError.activationRecordMissing }
        defer { _ = Darwin.close(directory) }
        for component in components.dropLast() {
            let next = component.withCString { Darwin.openat(directory, $0, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW) }
            guard next >= 0 else { throw Stage2OperationalLauncherError.activationRecordMissing }
            _ = Darwin.close(directory)
            directory = next
        }
        let leaf = components.last!
        let descriptor = leaf.withCString { Darwin.openat(directory, $0, O_RDONLY | O_CLOEXEC | O_NOFOLLOW) }
        guard descriptor >= 0 else { throw Stage2OperationalLauncherError.activationRecordMissing }
        defer { _ = Darwin.close(descriptor) }
        var before = stat()
        guard Darwin.fstat(descriptor, &before) == 0, (before.st_mode & S_IFMT) == S_IFREG,
              before.st_size >= 0, before.st_size <= maximumBytes else {
            throw Stage2OperationalLauncherError.boundedInputRejected
        }
        var data = Data()
        var buffer = [UInt8](repeating: 0, count: 16 * 1024)
        while true {
            let count = Darwin.read(descriptor, &buffer, buffer.count)
            if count == 0 { break }
            guard count > 0, data.count <= maximumBytes - count else {
                throw Stage2OperationalLauncherError.boundedInputRejected
            }
            data.append(contentsOf: buffer.prefix(count))
        }
        var after = stat()
        guard Darwin.fstat(descriptor, &after) == 0,
              before.st_dev == after.st_dev, before.st_ino == after.st_ino,
              before.st_size == after.st_size, data.count == after.st_size,
              before.st_mtimespec.tv_sec == after.st_mtimespec.tv_sec,
              before.st_mtimespec.tv_nsec == after.st_mtimespec.tv_nsec else {
            throw Stage2OperationalLauncherError.boundedInputRejected
        }
        return data
    }

    static func currentExecutableSHA256() throws -> String {
        guard let path = Bundle.main.executableURL?.standardizedFileURL.path, path.hasPrefix("/") else {
            throw Stage2OperationalLauncherError.activationIdentityMismatch
        }
        return SHA256.hash(data: try read(path, maximumBytes: 512 * 1024 * 1024))
            .map { String(format: "%02x", $0) }.joined()
    }
}

private extension String {
    func matches(_ expression: String) -> Bool {
        range(of: expression, options: .regularExpression) != nil
    }
}

#if VIP_STAGE2_OPERATIONAL_LAUNCHER_ENTRYPOINT
@main
private struct Stage2OperationalLauncherMain {
    static func main() {
        do {
            let arguments = try Stage2OperationalArgumentParser.parse(Array(CommandLine.arguments.dropFirst()))
            let manifestBytes = try Stage2OperationalInputReader.read(Stage2OperationalLauncher.fixedManifestPath,
                maximumBytes: Stage2OperationalLauncher.maximumManifestBytes)
            let activationBytes = try Stage2OperationalInputReader.read(arguments.activationRecordPath,
                maximumBytes: Stage2OperationalLauncher.maximumActivationRecordBytes)
            let observedLauncherSHA256 = try Stage2OperationalLauncher.currentExecutableSHA256()
            let claims = try JSONSerialization.jsonObject(with: activationBytes) as? [String: Any]
            guard let directiveID = claims?["architectDirectiveId"] as? String,
                  let approvalReference = claims?["ownerApprovalEvidenceReference"] as? String else {
                throw Stage2OperationalLauncherError.activationIdentityMismatch
            }
            let context = try Stage2OperationalLauncher.prepare(manifestBytes: manifestBytes,
                activationBytes: activationBytes, arguments: arguments,
                buildIdentity: Stage2OperationalCompiledBuildIdentity.current,
                observedLauncherSHA256: observedLauncherSHA256,
                architectDirectiveID: directiveID, ownerApprovalEvidenceReference: approvalReference)
            let effects = try Stage2DarwinOperationalEffects(validatedManifest: context.validatedManifest)
            let backend = try Stage2ConcreteOperationalBackend(validatedManifest: context.validatedManifest,
                activation: context.validatedActivation, effects: effects)
            let admission = try Stage2ConcreteOperationalAdmissionBackend(validatedManifest: context.validatedManifest,
                activation: context.validatedActivation)
            let outcome = try Stage2OperationalLauncher.execute(context, backend: backend, admission: admission,
                detachHandler: backend)
            guard outcome.sequence.succeeded else {
                fputs("VIP_STAGE2_OPERATIONAL_LAUNCHER_FAILURE exit_code=\(Stage2OperationalLauncher.exitCode(for: outcome.sequence)) \(Stage2OperationalLauncher.failureSummary(for: outcome.sequence))\n", stderr)
                exit(Stage2OperationalLauncher.exitCode(for: outcome.sequence))
            }
            if let detach = outcome.detach, !detach.passed { exit(21) }
            exit(0)
        } catch {
            fputs("VIP_STAGE2_OPERATIONAL_LAUNCHER_FAILURE exit_code=\(Stage2OperationalLauncher.exitCode(for: error)) error=\(error)\n", stderr)
            exit(Stage2OperationalLauncher.exitCode(for: error))
        }
    }
}
#endif
#endif
