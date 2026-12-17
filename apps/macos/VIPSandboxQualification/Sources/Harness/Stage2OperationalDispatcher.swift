import Foundation

/// This source is absent from the development/test executable unless a separately
/// reviewed operational build explicitly defines VIP_STAGE2_OPERATIONAL_BUILD.
#if VIP_STAGE2_OPERATIONAL_BUILD
public protocol Stage2OperationalEffects {
    var boundManifestSHA256: String { get }
    func validateLauncherIdentity(expectedSHA256: String) throws
    func runFixedProcess(_ operation: Stage2OperationID, executable: String, arguments: [String], budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func inspectArtifact(_ operation: Stage2OperationID, path: String, expectedSHA256: String) throws -> Stage2OperationResult
    func inspectPathComponents(_ operation: Stage2OperationID, manifest: Stage2Manifest) throws -> Stage2OperationResult
    func captureSentinelIdentities(_ operation: Stage2OperationID, paths: [String]) throws -> Stage2OperationResult
    func createExclusiveSentinels(_ operation: Stage2OperationID, paths: [String], byte: UInt8) throws -> Stage2OperationResult
    func startLoopbackControl(_ operation: Stage2OperationID, executable: String, attemptID: String, budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func verifyLoopbackReadiness(_ operation: Stage2OperationID, endpoints: [String], budgetNs: UInt64) throws -> Stage2OperationResult
    func positiveControl(_ operation: Stage2OperationID, executable: String, attemptID: String, endpoints: [String], budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func launchQualificationApp(_ operation: Stage2OperationID, executable: String, arguments: [String], budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func stopAndReap(_ operation: Stage2OperationID, termGraceNs: UInt64, reapMaxNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func captureReadOnlyEvidence(_ operation: Stage2OperationID, root: String, maximumDurationNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
    func detachExactVolume(_ operation: Stage2OperationID, executable: String, mountPoint: String, maximumDurationNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult
}

/// Exhaustive typed action dispatcher. It never converts manifest executable or
/// argv fields into commands; those were discarded by Stage2OperationalPlanBuilder.
public struct Stage2TypedOperationalDispatcher {
    private let effects: Stage2OperationalEffects
    public init(effects: Stage2OperationalEffects) { self.effects = effects }

    public func dispatch(_ plan: Stage2OperationalPlan, manifest: Stage2Manifest, attemptStart: UInt64?) throws -> Stage2OperationResult {
        switch plan.action {
        case .process(let executable, let arguments):
            return try effects.runFixedProcess(plan.operation, executable: executable, arguments: arguments,
                budgetNs: plan.localBudgetNs, attemptStart: attemptStart)
        case .inspectArtifact(let path, let digest):
            return try effects.inspectArtifact(plan.operation, path: path, expectedSHA256: digest)
        case .inspectPathComponents:
            return try effects.inspectPathComponents(plan.operation, manifest: manifest)
        case .captureSentinelIdentities(let paths):
            return try effects.captureSentinelIdentities(plan.operation, paths: paths)
        case .createExclusiveSentinels(let paths, let byte):
            return try effects.createExclusiveSentinels(plan.operation, paths: paths, byte: byte)
        case .startLoopbackControl(let executable, let attemptID):
            return try effects.startLoopbackControl(plan.operation, executable: executable, attemptID: attemptID,
                budgetNs: plan.localBudgetNs, attemptStart: attemptStart)
        case .verifyLoopbackReadiness(let endpoints):
            return try effects.verifyLoopbackReadiness(plan.operation, endpoints: endpoints, budgetNs: plan.localBudgetNs)
        case .positiveControl(let executable, let attemptID, let endpoints):
            return try effects.positiveControl(plan.operation, executable: executable, attemptID: attemptID,
                endpoints: endpoints, budgetNs: plan.localBudgetNs, attemptStart: attemptStart)
        case .launchQualificationApp(let executable, let typedArguments):
            let arguments = try typedArguments.map { argument -> String in
                guard case .literal(let value) = argument else { throw HarnessError.invalidArtifact }
                return value
            }
            return try effects.launchQualificationApp(plan.operation, executable: executable, arguments: arguments,
                budgetNs: plan.localBudgetNs, attemptStart: attemptStart)
        case .stopAndReapDirectChildren(let termGraceNs, let reapMaxNs):
            return try effects.stopAndReap(plan.operation, termGraceNs: termGraceNs, reapMaxNs: reapMaxNs, attemptStart: attemptStart)
        case .captureReadOnlyEvidence(let root, let maximumDurationNs):
            return try effects.captureReadOnlyEvidence(plan.operation, root: root, maximumDurationNs: maximumDurationNs, attemptStart: attemptStart)
        case .detachExactVolume(let executable, let mountPoint, let maximumDurationNs):
            return try effects.detachExactVolume(plan.operation, executable: executable, mountPoint: mountPoint,
                maximumDurationNs: maximumDurationNs, attemptStart: attemptStart)
        }
    }

}

public final class Stage2ConcreteOperationalBackend: Stage2OperationBackend {
    private let validatedManifest: Stage2ValidatedSuccessorManifest
    private let activation: Stage2ValidatedActivationRecord
    private let dispatcher: Stage2TypedOperationalDispatcher
    private var dispatched = Set<Stage2OperationID>()
    private var failed = false
    private var detachConsumed = false

    public init(validatedManifest: Stage2ValidatedSuccessorManifest,
                activation: Stage2ValidatedActivationRecord,
                effects: Stage2OperationalEffects) throws {
        guard activation.attemptID == validatedManifest.manifest.proposedAttemptId,
              activation.contract.successorManifestSHA256 == validatedManifest.sha256,
              effects.boundManifestSHA256 == validatedManifest.sha256,
              activation.contract.acceptedArtifacts["app"] == validatedManifest.manifest.acceptedArtifacts.appExecutableSha256,
              activation.contract.acceptedArtifacts["helper"] == validatedManifest.manifest.acceptedArtifacts.helperExecutableSha256,
              activation.contract.acceptedArtifacts["control"] == validatedManifest.manifest.acceptedArtifacts.loopbackControlSha256 else {
            throw HarnessError.authorityRejected
        }
        try effects.validateLauncherIdentity(expectedSHA256: activation.contract.compiledLauncherSHA256)
        self.validatedManifest = validatedManifest
        self.activation = activation
        self.dispatcher = Stage2TypedOperationalDispatcher(effects: effects)
    }

    public func perform(_ operation: Stage2OperationID, manifest: Stage2Manifest,
                        priorEvidence: [String: Stage2EvidenceAssertion], attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard manifest.proposedAttemptId == validatedManifest.manifest.proposedAttemptId,
              manifest.integrity?.canonicalPayloadSHA256 == validatedManifest.sha256,
              activation.contract.successorManifestSHA256 == validatedManifest.sha256,
              !dispatched.contains(operation), Self.isNext(operation, after: dispatched, failed: failed) else {
            throw HarnessError.authorityRejected
        }
        let result: Stage2OperationResult
        do {
            let plan = try Stage2OperationalPlanBuilder.make(operation, manifest: manifest, priorEvidence: priorEvidence)
            result = try dispatcher.dispatch(plan, manifest: manifest, attemptStart: attemptStart)
        } catch {
            let unavailable = operation.expectedOutputIDs(in: manifest)
            let failure = Stage2OperationResult(operation: operation, evidence: [],
                unavailableOutputIDs: unavailable,
                failure: .operationRejected(code: "handler-error"), passed: false)
            dispatched.insert(operation); failed = true
            return failure
        }
        guard result.operation == operation,
              result.evidence.count + result.unavailableOutputIDs.count == operation.expectedOutputIDs(in: manifest).count else {
            throw HarnessError.invalidArtifact
        }
        dispatched.insert(operation)
        if !result.passed { failed = true }
        return result
    }

    private static func isNext(_ operation: Stage2OperationID, after dispatched: Set<Stage2OperationID>, failed: Bool) -> Bool {
        let ordered = Stage2Manifest.orderedOperationIDs.compactMap(Stage2OperationID.init(rawValue:))
            .filter { $0 != .optionalExactVolumeDetach }
        if failed {
            if !dispatched.contains(.stopAndReapDirectChildren) { return operation == .stopAndReapDirectChildren }
            if !dispatched.contains(.postAttemptReadOnlyEvidenceCapture) { return operation == .postAttemptReadOnlyEvidenceCapture }
            return false
        }
        return ordered.first(where: { !dispatched.contains($0) }) == operation
    }

    public func performSeparatelyAuthorizedDetach(manifest: Stage2Manifest,
                                                   after sequence: Stage2SequenceResult) throws -> Stage2OperationResult {
        guard sequence.activationRecordDigest == activation.digest,
              sequence.completed.last?.operation == .postAttemptReadOnlyEvidenceCapture,
              sequence.completed.last?.passed == true,
              let start = sequence.attemptStart, !detachConsumed else { throw HarnessError.authorityRejected }
        let plan = try Stage2OperationalPlanBuilder.makeSeparatelyAuthorizedDetach(manifest: manifest, activation: activation)
        detachConsumed = true
        return try dispatcher.dispatch(plan, manifest: manifest, attemptStart: start)
    }
}

public final class Stage2ConcreteOperationalAdmissionBackend: Stage2AdmissionBackend {
    private let validatedManifest: Stage2ValidatedSuccessorManifest
    private let activation: Stage2ValidatedActivationRecord
    private let registry: AttemptRegistry
    private let clock: MonotonicClock

    /// Construction opens only the already-existing marker parent. It never
    /// creates that parent; the RUL-164 operational entrypoint remains disabled.
    public init(validatedManifest: Stage2ValidatedSuccessorManifest,
                activation: Stage2ValidatedActivationRecord,
                clock: MonotonicClock = SystemMonotonicClock()) throws {
        let manifest = validatedManifest.manifest
        let expectedMarker = manifest.paths.qualificationRoot + "/.build/stage2/attempt-\(manifest.proposedAttemptId).consumed"
        guard activation.attemptID == manifest.proposedAttemptId,
              activation.contract.successorManifestSHA256 == validatedManifest.sha256,
              activation.contract.durableAdmissionMarkerPath == expectedMarker else { throw HarnessError.authorityRejected }
        let writer = try DescriptorRelativeWriter(rootPath: manifest.paths.qualificationRoot + "/.build/stage2")
        self.validatedManifest = validatedManifest
        self.activation = activation
        self.registry = AttemptRegistry(writer: writer)
        self.clock = clock
    }

    public func admit(_ manifest: Stage2Manifest, activationRecordDigest: String?) throws -> UInt64 {
        guard manifest.proposedAttemptId == validatedManifest.manifest.proposedAttemptId,
              manifest.integrity?.canonicalPayloadSHA256 == validatedManifest.sha256,
              activationRecordDigest == activation.digest,
              activation.contract.successorManifestSHA256 == validatedManifest.sha256 else { throw HarnessError.authorityRejected }
        try registry.consume(manifest.proposedAttemptId, activationRecordDigest: activation.digest)
        return clock.now
    }
}
#endif
