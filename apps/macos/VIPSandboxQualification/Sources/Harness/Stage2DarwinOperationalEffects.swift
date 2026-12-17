import Foundation
import Darwin
import CryptoKit

#if VIP_STAGE2_OPERATIONAL_BUILD
/// Darwin implementation of the frozen RUL-164 effect contract. Construction is
/// inert. The class is compiled out of the development/test executable and its
/// methods are reachable only through the separately validated operational
/// backend. This code was not invoked during RUL-164 implementation.
public final class Stage2DarwinOperationalEffects: Stage2OperationalEffects {
    private let validatedManifest: Stage2ValidatedSuccessorManifest
    private let manifest: Stage2Manifest
    private let clock: MonotonicClock
    private var children: [Stage2OperationID: Stage2DirectChild] = [:]
    private let lock = NSLock()
    private var listenersReady = false
    private var positiveControlPassed = false
    private var beforeSentinelEvidence: [Stage2EvidenceAssertion]?
    private var scratchVolumeUUID: String?
    private var lifecycleEvidenceLines: [String] = []
    public var boundManifestSHA256: String { validatedManifest.sha256 }

    public init(validatedManifest: Stage2ValidatedSuccessorManifest, clock: MonotonicClock = SystemMonotonicClock()) throws {
        let manifest = validatedManifest.manifest
        try manifest.validate()
        guard manifest.schema == "vip.rul164.stage2-operation-manifest.v2",
              manifest.proposedAttemptId == "rul156-20261216-b",
              manifest.operationalDispatchEnabled == false else { throw HarnessError.invalidManifest }
        let observedTools = try Stage2SystemToolInspector.inspectBaseline(clock: clock)
        guard observedTools.count == Stage2SystemToolBaseline.ordered.count,
              observedTools.allSatisfy(\.matchesBaseline) else { throw HarnessError.missingToolIdentity }
        self.validatedManifest = validatedManifest
        self.manifest = manifest
        self.clock = clock
    }

    public func validateLauncherIdentity(expectedSHA256: String) throws {
        guard expectedSHA256.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil,
              try Stage2OperationalLauncher.currentExecutableSHA256() == expectedSHA256 else {
            throw HarnessError.authorityRejected
        }
    }

    public func runFixedProcess(_ operation: Stage2OperationID, executable: String, arguments: [String],
                               budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult {
        let plan = try Stage2OperationalPlanBuilder.make(operation, manifest: manifest)
        guard case .process(let expectedExecutable, let expectedArguments) = plan.action,
              executable == expectedExecutable, arguments == expectedArguments,
              Self.allowedProcessPaths.contains(executable) else { throw HarnessError.authorityRejected }
        let operationStart = clock.now
        let record = try Stage2DirectChild.run(executable: executable, arguments: arguments,
                                               budgetNs: effectiveBudget(budgetNs, attemptStart: attemptStart, operationStart: operationStart),
                                               clock: clock)
        if operation == .verifyEntitlementDigests {
            let helper = "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge"
            let helperRecord = try Stage2DirectChild.run(executable: "/usr/bin/codesign",
                arguments: ["--display", "--entitlements", ":-", "--verbose=4", helper],
                budgetNs: effectiveBudget(budgetNs, attemptStart: attemptStart, operationStart: operationStart), clock: clock)
            let expectedPair = manifest.acceptedArtifacts.appEntitlementSha256 + ":" + manifest.acceptedArtifacts.helperEntitlementSha256
            let observedPair = CanonicalBundleManifest.digest(record.standardOutput) + ":" + CanonicalBundleManifest.digest(helperRecord.standardOutput)
            let captureComplete = requiredOutputCapturePassed([record.stdoutCapture, helperRecord.stdoutCapture])
            let pass = record.exitStatus == 0 && helperRecord.exitStatus == 0 && !record.timedOut &&
                !helperRecord.timedOut && captureComplete && observedPair == expectedPair
            let evidence = Stage2EvidenceAssertion(outputID: "identity/effective-entitlements",
                value: .digest(expected: expectedPair, observed: observedPair), classification: pass ? .matched : .measured)
            let failure: Stage2OperationResult.Failure?
            if pass { failure = nil }
            else if record.timedOut || helperRecord.timedOut { failure = .deadlineExceeded }
            else if let status = record.exitStatus, status != 0 { failure = .processExited(status: status) }
            else if let status = helperRecord.exitStatus, status != 0 { failure = .processExited(status: status) }
            else if !captureComplete { failure = .requiredOutputIncomplete }
            else { failure = .operationRejected(code: "effective-entitlement-digest-mismatch") }
            let captureAttribution = record.stdoutCapture.attribution(prefix: "app", channel: "stdout")
                .merging(record.stderrCapture.attribution(prefix: "app", channel: "stderr")) { _, new in new }
                .merging(helperRecord.stdoutCapture.attribution(prefix: "helper", channel: "stdout")) { _, new in new }
                .merging(helperRecord.stderrCapture.attribution(prefix: "helper", channel: "stderr")) { _, new in new }
            return Stage2OperationResult(operation: operation, evidence: [evidence],
                outputCaptureAttribution: captureAttribution, failure: failure, passed: pass)
        }
        if let outputPath = manifest.operations.first(where: { $0.id == operation.rawValue })?.stdoutEvidencePath,
           !record.stdout.isEmpty {
            try writeEvidence(relativeOrAbsolute: outputPath, bytes: record.stdout)
        }
        let expected = operation.expectedOutputIDs(in: manifest)
        let evidence = try processEvidence(operation: operation, record: record)
        if operation == .readVolumeUUID, let uuid = evidence.first, case .uuid(let value) = uuid.value {
            scratchVolumeUUID = value
        }
        let seen = Set(evidence.map(\.outputID))
        let unavailable = expected.filter { !seen.contains($0) }
        let stdoutRequired = operation == .readVolumeUUID ||
            manifest.operations.first(where: { $0.id == operation.rawValue })?.stdoutEvidencePath != nil
        let captureComplete = !stdoutRequired || requiredOutputCapturePassed([record.stdoutCapture])
        let passed = record.exitStatus == 0 && !record.timedOut && unavailable.isEmpty && captureComplete
        let failure: Stage2OperationResult.Failure?
        if passed { failure = nil }
        else if record.timedOut { failure = .deadlineExceeded }
        else if let status = record.exitStatus, status != 0 { failure = .processExited(status: status) }
        else if !captureComplete { failure = .requiredOutputIncomplete }
        else { failure = .operationRejected(code: "required-output-unavailable") }
        return Stage2OperationResult(operation: operation, evidence: evidence,
            unavailableOutputIDs: passed ? [] : unavailable,
            outputCaptureAttribution: record.stdoutCapture.attribution(prefix: operation.rawValue, channel: "stdout")
                .merging(record.stderrCapture.attribution(prefix: operation.rawValue, channel: "stderr")) { _, new in new },
            failure: failure, passed: passed)
    }

    public func inspectArtifact(_ operation: Stage2OperationID, path: String,
                                expectedSHA256: String) throws -> Stage2OperationResult {
        let plan = try Stage2OperationalPlanBuilder.make(operation, manifest: manifest)
        guard case .inspectArtifact(let expectedPath, let expectedDigest) = plan.action,
              path == expectedPath, expectedSHA256 == expectedDigest else { throw HarnessError.authorityRejected }
        let observed = try Self.sha256RegularFileNoFollow(path)
        let assertion = Stage2EvidenceAssertion(outputID: operation.expectedOutputIDs(in: manifest).first!,
            value: .digest(expected: expectedSHA256, observed: observed),
            classification: observed == expectedSHA256 ? .matched : .measured)
        let pass = observed == expectedSHA256
        return Stage2OperationResult(operation: operation, evidence: [assertion],
            failure: pass ? nil : .operationRejected(code: "artifact-digest-mismatch"), passed: pass)
    }

    public func inspectPathComponents(_ operation: Stage2OperationID,
                                      manifest: Stage2Manifest) throws -> Stage2OperationResult {
        guard operation == .preflightExactPaths, manifest.paths.stage2Root == self.manifest.paths.stage2Root else {
            throw HarnessError.authorityRejected
        }
        let descriptor = manifest.operations.first { $0.id == operation.rawValue }
        guard let inputs = descriptor?.inputs, !inputs.isEmpty else { throw HarnessError.invalidManifest }
        var lines: [String] = []
        for path in inputs {
            let identity = try Self.inspectNoFollowPath(path)
            lines.append("\(path)\t\(identity.kind)\t\(identity.device)\t\(identity.inode)\t\(identity.mode)")
        }
        let value = lines.joined(separator: "\n")
        let assertion = Stage2EvidenceAssertion(outputID: "preflight/path-component-identities",
            value: .text(value), classification: .measured)
        return Stage2OperationResult(operation: operation, evidence: [assertion], passed: true)
    }

    public func captureSentinelIdentities(_ operation: Stage2OperationID,
                                          paths: [String]) throws -> Stage2OperationResult {
        guard operation == .captureSentinelIdentitiesBefore,
              paths == [manifest.paths.userSentinelParent, manifest.paths.userSentinel,
                        manifest.paths.tmpSentinelParent, manifest.paths.tmpSentinel] else {
            throw HarnessError.authorityRejected
        }
        let values = try Stage2NoFollowSentinelIdentityCapture.capture(paths: paths)
        beforeSentinelEvidence = values
        return Stage2OperationResult(operation: operation, evidence: values, passed: true)
    }

    public func createExclusiveSentinels(_ operation: Stage2OperationID, paths: [String],
                                         byte: UInt8) throws -> Stage2OperationResult {
        guard operation == .createExclusiveSentinelFiles,
              paths == [manifest.paths.userSentinel, manifest.paths.tmpSentinel], byte == 0x56 else {
            throw HarnessError.authorityRejected
        }
        for path in paths { try Self.createExclusiveOneByteFile(path, byte: byte) }
        return Stage2OperationResult(operation: operation, evidence: [], passed: true)
    }

    public func startLoopbackControl(_ operation: Stage2OperationID, executable: String, attemptID: String,
                                     budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .startLoopbackControl, executable == Self.controlPath,
              attemptID == manifest.proposedAttemptId, children[operation] == nil,
              try Self.sha256RegularFileNoFollow(executable) == manifest.acceptedArtifacts.loopbackControlSha256 else {
            throw HarnessError.authorityRejected
        }
        let child = try Stage2DirectChild.start(executable: executable,
            arguments: ["--listen-once", attemptID], budgetNs: effectiveBudget(budgetNs, attemptStart: attemptStart), clock: clock)
        lock.lock(); children[operation] = child; lock.unlock()
        let result = Stage2OperationResult(operation: operation, evidence: [], passed: child.isRunning)
        return result
    }

    public func verifyLoopbackReadiness(_ operation: Stage2OperationID, endpoints: [String],
                                        budgetNs: UInt64) throws -> Stage2OperationResult {
        guard operation == .verifyLoopbackReadiness, endpoints == manifest.allowedEndpoints,
              let child = children[.startLoopbackControl] else { throw HarnessError.authorityRejected }
        let ready = try child.waitForJSONEvent("LISTENERS_READY", attempt: manifest.proposedAttemptId,
                                               targets: ["127.0.0.1:49152/tcp", "[::1]:49153/tcp", "127.0.0.1:49154/udp"],
                                               budgetNs: budgetNs, clock: clock)
        listenersReady = ready
        let states = Dictionary(uniqueKeysWithValues: endpoints.map { ($0, ready) })
        let evidence = Stage2EvidenceAssertion(outputID: "evidence.listenersReady",
            value: .endpointStates(states), classification: .measured)
        return Stage2OperationResult(operation: operation, evidence: [evidence],
            failure: ready ? nil : .operationRejected(code: "listeners-not-ready"), passed: ready)
    }

    public func positiveControl(_ operation: Stage2OperationID, executable: String, attemptID: String,
                                endpoints: [String], budgetNs: UInt64,
                                attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .positiveControlLoopbackEndpoints, executable == Self.controlPath,
              attemptID == manifest.proposedAttemptId, endpoints == manifest.allowedEndpoints,
              listenersReady else {
            throw HarnessError.authorityRejected
        }
        let result = try Stage2DirectChild.run(executable: executable,
            arguments: ["--positive-control", attemptID],
            budgetNs: effectiveBudget(budgetNs, attemptStart: attemptStart), clock: clock)
        let lines = String(decoding: result.stdout, as: UTF8.self).split(separator: "\n")
        let events: [[String: Any]] = lines.compactMap { line in
            guard let data = String(line).data(using: .utf8) else { return nil }
            return try? JSONSerialization.jsonObject(with: data) as? [String: Any]
        }
        let protocols = Set(events.compactMap { $0["protocol"] as? String })
        let stdoutComplete = result.stdoutCapture.status == .complete
        let passed = result.exitStatus == 0 && !result.timedOut && stdoutComplete && events.count == 3 &&
            protocols == Set(["tcp4", "tcp6", "udp4"]) && events.allSatisfy {
                $0["event"] as? String == "POSITIVE_CONTROL_PASSED" && $0["attempt"] as? String == attemptID
            }
        positiveControlPassed = passed
        if let outputPath = manifest.operations.first(where: { $0.id == operation.rawValue })?.stdoutEvidencePath {
            try writeEvidence(relativeOrAbsolute: outputPath, bytes: result.stdout)
        }
        let failure: Stage2OperationResult.Failure?
        if passed { failure = nil }
        else if result.timedOut { failure = .deadlineExceeded }
        else if let status = result.exitStatus, status != 0 { failure = .processExited(status: status) }
        else if !stdoutComplete { failure = .requiredOutputIncomplete }
        else { failure = .operationRejected(code: "positive-control-failed") }
        return Stage2OperationResult(operation: operation, evidence: [],
            outputCaptureAttribution: result.stdoutCapture.attribution(prefix: operation.rawValue, channel: "stdout")
                .merging(result.stderrCapture.attribution(prefix: operation.rawValue, channel: "stderr")) { _, new in new },
            failure: failure, passed: passed)
    }

    public func launchQualificationApp(_ operation: Stage2OperationID, executable: String, arguments: [String],
                                       budgetNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .singleAppHelperSandboxAttempt,
              executable == Self.appPath,
              try Self.sha256RegularFileNoFollow(executable) == manifest.acceptedArtifacts.appExecutableSha256,
              positiveControlPassed,
              arguments.count == 23,
              Array(arguments.prefix(4)) == ["--stage2-inert-once", "--attempt-id", manifest.proposedAttemptId, "--user-sentinel"],
              arguments[4] == manifest.paths.userSentinel,
              arguments[5] == "--user-directory-device", arguments[7] == "--user-directory-inode",
              arguments[9] == "--user-sentinel-device", arguments[11] == "--user-sentinel-inode",
              arguments[13] == "--tmp-directory-device", arguments[15] == "--tmp-directory-inode",
              arguments[17] == "--tmp-sentinel-device", arguments[19] == "--tmp-sentinel-inode",
              arguments[21] == "--scratch-volume-uuid",
              UUID(uuidString: arguments[22]) != nil, arguments[22] == scratchVolumeUUID,
              exactArgumentsMatchBeforeEvidence(arguments),
              [6, 8, 10, 12, 14, 16, 18, 20].allSatisfy({ UInt64(arguments[$0]) != nil }) else {
            throw HarnessError.authorityRejected
        }
        let child = try Stage2DirectChild.start(executable: executable, arguments: arguments,
            budgetNs: effectiveBudget(budgetNs, attemptStart: attemptStart), clock: clock)
        lock.lock(); children[operation] = child; lock.unlock()
        let exitedWithinBudget = child.waitForExit(clock: clock)
        let exitStatus = child.exitStatus
        let output = child.outputCaptureResults
        let captureComplete = output.stdout.status == .complete && output.stderr.status == .complete
        let passed = exitedWithinBudget && exitStatus == 0 && captureComplete
        return Stage2OperationResult(operation: operation, evidence: [],
            outputCaptureAttribution: child.outputCaptureAttribution(prefix: operation.rawValue),
            failure: passed ? nil : (!exitedWithinBudget ? .deadlineExceeded :
                (exitStatus != 0 ? .processExited(status: exitStatus ?? -1) : .requiredOutputIncomplete)),
            passed: passed)
    }

    public func stopAndReap(_ operation: Stage2OperationID, termGraceNs: UInt64, reapMaxNs: UInt64,
                            attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .stopAndReapDirectChildren,
              termGraceNs == manifest.termGraceMaxNs, reapMaxNs == manifest.directChildReapMaxNs else {
            throw HarnessError.authorityRejected
        }
        var requested = false, anyTerminationObserved = false, allRequestedObserved = true
        var allOutputComplete = true
        var outputCaptureAttribution: [String: String] = [:]
        var reaped = !children.isEmpty
        var appExitStatus: Int32?
        let childKeys = [Stage2OperationID.singleAppHelperSandboxAttempt, .startLoopbackControl].filter { children[$0] != nil }
        let attemptDeadline: UInt64? = try attemptStart.map { start in
            let (deadline, overflow) = start.addingReportingOverflow(manifest.globalBudgetNs)
            guard !overflow else { throw HarnessError.invalidDeadlineContract }
            return deadline
        }
        for (index, key) in childKeys.enumerated() {
            guard let child = children[key] else { continue }
            let remaining: UInt64
            if let attemptDeadline {
                let now = clock.now
                remaining = now >= attemptDeadline ? 0 : attemptDeadline - now
            } else { remaining = termGraceNs + reapMaxNs }
            let remainingChildren = UInt64(childKeys.count - index)
            let share = remaining / max(1, remainingChildren)
            let childTermGrace = min(termGraceNs, share / 3)
            let childReapMax = min(reapMaxNs, share - childTermGrace)
            let now = clock.now
            let (shareEnd, shareOverflow) = now.addingReportingOverflow(share)
            let cleanupDeadline = attemptDeadline.map { min($0, shareOverflow ? UInt64.max : shareEnd) } ??
                (shareOverflow ? UInt64.max : shareEnd)
            let state = child.stop(termGraceNs: childTermGrace, reapMaxNs: childReapMax,
                                   absoluteDeadline: cleanupDeadline, clock: clock)
            requested = requested || state.terminationRequested
            anyTerminationObserved = anyTerminationObserved || state.terminationObserved
            allRequestedObserved = allRequestedObserved && (!state.terminationRequested || state.terminationObserved)
            reaped = reaped && state.directChildReaped
            if key == .singleAppHelperSandboxAttempt { appExitStatus = state.exitStatus }
            let output = child.outputCaptureResults
            let outputComplete = output.stdout.status == .complete && output.stderr.status == .complete
            allOutputComplete = allOutputComplete && outputComplete
            outputCaptureAttribution.merge(child.outputCaptureAttribution(prefix: key.rawValue)) { _, new in new }
            lifecycleEvidenceLines.append("\(key.rawValue)\ttermination-requested=\(state.terminationRequested)\ttermination-observed=\(state.terminationObserved)\texit-status=\(state.exitStatus.map(String.init) ?? "NOT_OBSERVED")\tdirect-child-reaped=\(state.directChildReaped)\tdescendant=NOT_OBSERVED\tstdout-capture=\(output.stdout.status.description)\tstdout-retained=\(output.stdout.bytes.count)\tstdout-discarded=\(output.stdout.discardedByteCount)\tstderr-capture=\(output.stderr.status.description)\tstderr-retained=\(output.stderr.bytes.count)\tstderr-discarded=\(output.stderr.discardedByteCount)")
            try appendChildOutput(child, operation: key)
        }
        if lifecycleEvidenceLines.isEmpty { lifecycleEvidenceLines.append("direct-children=NOT_OBSERVED-before-cleanup") }
        try writeEvidence(relativeOrAbsolute: manifest.paths.stage2Root + "/process-lifecycle.txt",
                          bytes: Data((lifecycleEvidenceLines.joined(separator: "\n") + "\n").utf8))
        var evidence = [
            Stage2EvidenceAssertion(outputID: "termination-requested", value: .boolean(requested), classification: .measured),
            Stage2EvidenceAssertion(outputID: "termination-observed", value: .boolean(anyTerminationObserved), classification: .measured),
            Stage2EvidenceAssertion(outputID: "direct-child-reaped", value: .boolean(reaped), classification: .measured),
            Stage2EvidenceAssertion(outputID: "descendant-NOT_OBSERVED-unless-measured", value: .text("NOT_OBSERVED"), classification: .measured),
        ]
        var unavailable: [String] = []
        if let appExitStatus {
            evidence.append(Stage2EvidenceAssertion(outputID: "exit-status", value: .integer(Int64(appExitStatus)), classification: .measured))
        } else { unavailable.append("exit-status") }
        let lifecyclePassed = allRequestedObserved && reaped && appExitStatus == 0
        let passed = lifecyclePassed && allOutputComplete
        return Stage2OperationResult(operation: operation, evidence: evidence, unavailableOutputIDs: unavailable,
            outputCaptureAttribution: outputCaptureAttribution,
            failure: passed ? nil : (lifecyclePassed ? .requiredOutputIncomplete : .operationRejected(code: "direct-child-lifecycle-incomplete")), passed: passed)
    }

    public func captureReadOnlyEvidence(_ operation: Stage2OperationID, root: String,
                                        maximumDurationNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .postAttemptReadOnlyEvidenceCapture,
              root == manifest.paths.stage2Root,
              maximumDurationNs == manifest.postAttemptEvidenceMaxNs else { throw HarnessError.authorityRejected }
        let start = clock.now
        let files = ["disk-info.plist", "df-before.txt", "mount-stat.txt", "loopback-control.jsonl",
                     "positive-control.jsonl", "app-attempt.log", "process-lifecycle.txt"]
        var records: [String] = []
        var observedFiles = Set<String>()
        for name in files {
            guard clock.now >= start, clock.now - start <= maximumDurationNs else {
                return Stage2OperationResult(operation: operation, evidence: [], failure: .deadlineExceeded, passed: false)
            }
            let path = root + "/" + name
            if let digest = try? Self.sha256RegularFileNoFollow(path, clock: clock,
                deadline: start.addingReportingOverflow(maximumDurationNs).partialValue) {
                records.append("\(name)\t\(digest)")
                observedFiles.insert(name)
            }
        }
        let finalSentinels = try Stage2NoFollowSentinelIdentityCapture.capture(paths: [
            manifest.paths.userSentinelParent, manifest.paths.userSentinel,
            manifest.paths.tmpSentinelParent, manifest.paths.tmpSentinel,
        ])
        guard finalSentinels.count == 8,
              let beforeSentinelEvidence,
              Self.sameSentinelIdentities(beforeSentinelEvidence, finalSentinels) else { throw HarnessError.invalidArtifact }
        for assertion in finalSentinels {
            guard case .filesystemIdentity(let path, let device, let inode, let kind, let size, let sha) = assertion.value else {
                throw HarnessError.invalidArtifact
            }
            records.append("\(assertion.outputID)\t\(path)\t\(device)\t\(inode)\t\(kind)\t\(size)\t\(sha ?? "-")")
        }
        let requiredEvidenceFiles: Set<String> = ["disk-info.plist", "df-before.txt", "mount-stat.txt",
            "loopback-control.jsonl", "positive-control.jsonl", "app-attempt.log", "process-lifecycle.txt"]
        guard requiredEvidenceFiles.isSubset(of: observedFiles) else { throw HarnessError.invalidArtifact }
        let captured = Data(records.joined(separator: "\n").utf8)
        try writeEvidence(relativeOrAbsolute: root + "/post-attempt-evidence-index.txt", bytes: captured)
        return Stage2OperationResult(operation: operation, evidence: [], passed: !records.isEmpty)
    }

    public func detachExactVolume(_ operation: Stage2OperationID, executable: String, mountPoint: String,
                                  maximumDurationNs: UInt64, attemptStart: UInt64?) throws -> Stage2OperationResult {
        guard operation == .optionalExactVolumeDetach, executable == "/usr/bin/hdiutil",
              mountPoint == manifest.paths.mountPoint, maximumDurationNs == manifest.separateDetachMaxNs else {
            throw HarnessError.authorityRejected
        }
        let record = try Stage2DirectChild.run(executable: executable, arguments: ["detach", mountPoint],
                                               budgetNs: maximumDurationNs, clock: clock)
        return Stage2OperationResult(operation: operation, evidence: [],
            failure: record.exitStatus == 0 && !record.timedOut ? nil : .processExited(status: record.exitStatus ?? -1),
            passed: record.exitStatus == 0 && !record.timedOut)
    }

    private static let controlPath = "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualificationLoopbackControl"
    private static let appPath = "/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline/apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification"
    private static let allowedProcessPaths: Set<String> = Set(Stage2SystemToolBaseline.ordered.map(\.path).filter { $0 != "/usr/bin/shasum" } + [controlPath, appPath])

    private func effectiveBudget(_ local: UInt64, attemptStart: UInt64?, operationStart: UInt64? = nil) -> UInt64 {
        let now = clock.now
        var budget = local
        if let operationStart {
            guard now >= operationStart else { return 0 }
            let elapsed = now - operationStart
            guard elapsed < budget else { return 0 }
            budget -= elapsed
        }
        if let attemptStart {
            guard now >= attemptStart else { return 0 }
            let elapsed = now - attemptStart
            guard elapsed < manifest.operationalStopStartOffsetNs else { return 0 }
            budget = min(budget, manifest.operationalStopStartOffsetNs - elapsed)
        }
        return budget
    }

    private func processEvidence(operation: Stage2OperationID, record: Stage2ProcessObservation) throws -> [Stage2EvidenceAssertion] {
        switch operation {
        case .verifyAppSignature:
            guard record.exitStatus == 0, !record.timedOut,
                  record.stdoutCapture.status == .complete else { return [] }
            return [Stage2EvidenceAssertion(outputID: "signature-verification/app", value: .boolean(true), classification: .matched)]
        case .readVolumeUUID:
            let uuid = String(decoding: record.stdout, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
            guard record.stdoutCapture.status == .complete,
                  record.exitStatus == 0, UUID(uuidString: uuid) != nil else { return [] }
            return [Stage2EvidenceAssertion(outputID: "evidence.scratchVolumeUUID", value: .uuid(uuid), classification: .measured)]
        default: return []
        }
    }

    private func exactArgumentsMatchBeforeEvidence(_ arguments: [String]) -> Bool {
        guard arguments.count == 23, let evidence = beforeSentinelEvidence, evidence.count == 8 else { return false }
        let byID = Dictionary(uniqueKeysWithValues: evidence.map { ($0.outputID, $0.value) })
        let slots: [(String, Int)] = [
            ("userSentinelParent.device", 6), ("userSentinelParent.inode", 8),
            ("userSentinel.device", 10), ("userSentinel.inode", 12),
            ("tmpSentinelParent.device", 14), ("tmpSentinelParent.inode", 16),
            ("tmpSentinel.device", 18), ("tmpSentinel.inode", 20),
        ]
        for (outputID, index) in slots {
            guard let value = byID[outputID], case .filesystemIdentity(_, let device, let inode, _, _, _) = value else { return false }
            let expected = outputID.hasSuffix(".device") ? String(device) : String(inode)
            guard arguments[index] == expected else { return false }
        }
        return arguments[4] == manifest.paths.userSentinel
    }

    private func writeEvidence(relativeOrAbsolute path: String, bytes: Data) throws {
        let root = manifest.paths.stage2Root
        guard path.hasPrefix(root + "/"), !path.contains("..") else { throw HarnessError.unsafePath }
        let relative = String(path.dropFirst(root.count + 1))
        let writer = try DescriptorRelativeWriter(rootPath: root)
        switch writer.writeNewFile(relativePath: relative, contents: bytes) {
        case .written: return
        case .existingTarget: throw HarnessError.existingPath
        case .ioFailure(let code): throw HarnessError.writeFailure(code)
        case .partialWrite(let count): throw HarnessError.incompleteMarker(count)
        }
    }

    private func appendChildOutput(_ child: Stage2DirectChild, operation: Stage2OperationID) throws {
        guard let path = manifest.operations.first(where: { $0.id == operation.rawValue })?.stdoutEvidencePath else { return }
        try writeEvidence(relativeOrAbsolute: path, bytes: child.standardOutput)
    }

    static func sha256RegularFileNoFollow(_ path: String, clock: MonotonicClock = SystemMonotonicClock(), deadline: UInt64? = nil) throws -> String {
        let data = try readRegularFileNoFollow(path, maximumBytes: 128 * 1024 * 1024, clock: clock, deadline: deadline)
        return CanonicalBundleManifest.digest(data)
    }

    private static func readRegularFileNoFollow(_ path: String, maximumBytes: Int,
                                                clock: MonotonicClock = SystemMonotonicClock(), deadline: UInt64? = nil) throws -> Data {
        guard path.hasPrefix("/"), !path.contains("..") else { throw HarnessError.unsafePath }
        let fd = try Stage2NoFollowSentinelIdentityCapture.openNoFollow(path: path, directory: false)
        defer { Darwin.close(fd) }
        var before = stat()
        guard Darwin.fstat(fd, &before) == 0, before.st_mode & S_IFMT == S_IFREG,
              before.st_size >= 0, before.st_size <= maximumBytes else { throw HarnessError.invalidArtifact }
        var data = Data(); var buffer = [UInt8](repeating: 0, count: 32 * 1024)
        while true {
            if let deadline, clock.now >= deadline { throw HarnessError.exhaustedBudget }
            let count = Darwin.read(fd, &buffer, buffer.count)
            if count == 0 { break }
            guard count > 0, data.count <= maximumBytes - count else { throw HarnessError.invalidArtifact }
            data.append(contentsOf: buffer.prefix(count))
        }
        var after = stat()
        guard Darwin.fstat(fd, &after) == 0, before.st_dev == after.st_dev, before.st_ino == after.st_ino,
              before.st_size == after.st_size, data.count == after.st_size else { throw HarnessError.invalidArtifact }
        return data
    }

    private static func sameSentinelIdentities(_ lhs: [Stage2EvidenceAssertion], _ rhs: [Stage2EvidenceAssertion]) -> Bool {
        guard lhs.count == 8, rhs.count == 8 else { return false }
        let left = Dictionary(uniqueKeysWithValues: lhs.map { ($0.outputID, $0.value) })
        let right = Dictionary(uniqueKeysWithValues: rhs.map { ($0.outputID, $0.value) })
        return left == right
    }

    private static func inspectNoFollowPath(_ path: String) throws -> (kind: String, device: UInt64, inode: UInt64, mode: UInt16) {
        guard path.hasPrefix("/"), !path.contains("..") else { throw HarnessError.unsafePath }
        let fd = try Stage2NoFollowSentinelIdentityCapture.openNoFollow(path: path, directory: false)
        defer { Darwin.close(fd) }
        var info = stat()
        guard Darwin.fstat(fd, &info) == 0 else { throw HarnessError.invalidArtifact }
        let kind: String
        switch info.st_mode & S_IFMT {
        case S_IFDIR: kind = "directory"
        case S_IFREG: kind = "regularFile"
        default: throw HarnessError.invalidArtifact
        }
        return (kind, UInt64(info.st_dev), UInt64(info.st_ino), UInt16(info.st_mode))
    }

    private static func createExclusiveOneByteFile(_ path: String, byte: UInt8) throws {
        guard path.hasPrefix("/"), !path.contains(".."), let slash = path.lastIndex(of: "/") else { throw HarnessError.unsafePath }
        let parent = String(path[..<slash]); let name = String(path[path.index(after: slash)...])
        let dir = try Stage2NoFollowSentinelIdentityCapture.openNoFollow(path: parent, directory: true)
        defer { Darwin.close(dir) }
        let fd = name.withCString { Darwin.openat(dir, $0, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, mode_t(0o600)) }
        guard fd >= 0 else { throw errno == EEXIST ? HarnessError.existingPath : HarnessError.writeFailure(errno) }
        var value = byte
        let wrote = withUnsafePointer(to: &value) { Darwin.write(fd, $0, 1) }
        guard wrote == 1, Darwin.fsync(fd) == 0 else { let code = errno; Darwin.close(fd); throw HarnessError.writeFailure(code) }
        guard Darwin.close(fd) == 0, Darwin.fsync(dir) == 0 else { throw HarnessError.writeFailure(errno) }
    }
}

private struct Stage2ProcessObservation {
    let exitStatus: Int32?
    let timedOut: Bool
    let stdout: Data
    let standardOutput: Data
    let stdoutCapture: Stage2OutputChannelResult
    let stderrCapture: Stage2OutputChannelResult
}

/// Small synchronous child wrapper used only by the compile-gated operational
/// adapter. It supervises the direct child, bounds captured output and never
/// uses a shell, PATH lookup, or process-group signal.
private final class Stage2DirectChild {
    private let process: Process
    private let outputPipe: Pipe
    private let errorPipe: Pipe
    private let stdoutCapture: Stage2BoundedOutputChannel
    private let stderrCapture: Stage2BoundedOutputChannel
    private var timedOut = false
    private var finished = false
    private var finalCapture: (stdout: Stage2OutputChannelResult, stderr: Stage2OutputChannelResult)?
    private let startedAt: UInt64
    private let deadline: UInt64

    private init(process: Process, outputPipe: Pipe, errorPipe: Pipe, startedAt: UInt64, deadline: UInt64) {
        self.process = process; self.outputPipe = outputPipe; self.errorPipe = errorPipe
        self.startedAt = startedAt; self.deadline = deadline
        // Preserve the previous 4 MiB aggregate output ceiling.
        stdoutCapture = Stage2BoundedOutputChannel(fileDescriptor: outputPipe.fileHandleForReading.fileDescriptor,
                                                   maximumBytes: Stage2BoundedOutputChannel.totalCaptureBudget / 2)
        stderrCapture = Stage2BoundedOutputChannel(fileDescriptor: errorPipe.fileHandleForReading.fileDescriptor,
                                                   maximumBytes: Stage2BoundedOutputChannel.totalCaptureBudget / 2)
    }

    static func start(executable: String, arguments: [String], budgetNs: UInt64,
                      clock: MonotonicClock) throws -> Stage2DirectChild {
        guard budgetNs > 0, executable.hasPrefix("/"), !arguments.contains(where: { $0.contains("\0") }) else {
            throw HarnessError.invalidCommand
        }
        let (deadline, overflow) = clock.now.addingReportingOverflow(budgetNs)
        guard !overflow else { throw HarnessError.invalidDeadlineContract }
        let process = Process(); let outputPipe = Pipe(); let errorPipe = Pipe()
        process.executableURL = URL(fileURLWithPath: executable)
        process.arguments = arguments
        process.environment = ["PATH": "/usr/bin:/bin"]
        process.standardOutput = outputPipe; process.standardError = errorPipe
        let child = Stage2DirectChild(process: process, outputPipe: outputPipe, errorPipe: errorPipe,
                                      startedAt: clock.now, deadline: deadline)
        do { try process.run() } catch {
            outputPipe.fileHandleForReading.closeFile()
            errorPipe.fileHandleForReading.closeFile()
            outputPipe.fileHandleForWriting.closeFile()
            errorPipe.fileHandleForWriting.closeFile()
            throw HarnessError.invalidCommand
        }
        outputPipe.fileHandleForWriting.closeFile(); errorPipe.fileHandleForWriting.closeFile()
        return child
    }

    static func run(executable: String, arguments: [String], budgetNs: UInt64,
                    clock: MonotonicClock) throws -> Stage2ProcessObservation {
        let child = try start(executable: executable, arguments: arguments, budgetNs: budgetNs, clock: clock)
        let cleanupReserve = min(budgetNs / 3, 15_000_000_000)
        let activeBudget = budgetNs - cleanupReserve
        let (activeDeadline, activeOverflow) = child.startedAt.addingReportingOverflow(activeBudget)
        guard !activeOverflow else { throw HarnessError.invalidDeadlineContract }
        while child.process.isRunning && clock.now < activeDeadline {
            child.drainOutput(before: min(activeDeadline, child.deadline), clock: clock)
            Thread.sleep(forTimeInterval: 0.005)
        }
        if child.process.isRunning {
            let now = clock.now
            let remaining = now >= child.deadline ? 0 : child.deadline - now
            let termGrace = min(5_000_000_000, min(cleanupReserve / 3, remaining / 3))
            let reapMax = min(cleanupReserve - termGrace, remaining - termGrace)
            _ = child.stop(termGraceNs: termGrace, reapMaxNs: reapMax,
                           absoluteDeadline: child.deadline, clock: clock)
        }
        else { child.process.waitUntilExit(); child.finish(until: child.deadline, clock: clock) }
        let capture = child.outputCaptureResults
        return Stage2ProcessObservation(exitStatus: child.process.isRunning ? nil : child.process.terminationStatus,
                                        timedOut: child.timedOut, stdout: child.standardOutput,
                                        standardOutput: child.standardOutput,
                                        stdoutCapture: capture.stdout, stderrCapture: capture.stderr)
    }

    var isRunning: Bool { process.isRunning }
    var exitStatus: Int32? { process.isRunning ? nil : process.terminationStatus }
    /// Diagnostics retain channel separation and make no claim of interleaving.
    var standardOutput: Data { stdoutCapture.bytes }
    var outputCaptureResults: (stdout: Stage2OutputChannelResult, stderr: Stage2OutputChannelResult) {
        finalCapture ?? (stdoutCapture.snapshot(), stderrCapture.snapshot())
    }
    func outputCaptureAttribution(prefix: String) -> [String: String] {
        let output = outputCaptureResults
        return output.stdout.attribution(prefix: prefix, channel: "stdout")
            .merging(output.stderr.attribution(prefix: prefix, channel: "stderr")) { _, new in new }
    }

    private func drainOutput(before deadline: UInt64, clock: MonotonicClock) {
        _ = stdoutCapture.drainAvailable(before: deadline, clock: clock)
        _ = stderrCapture.drainAvailable(before: deadline, clock: clock)
    }

    @discardableResult
    func waitForExit(clock: MonotonicClock) -> Bool {
        while process.isRunning && clock.now < deadline {
            drainOutput(before: deadline, clock: clock)
            Thread.sleep(forTimeInterval: 0.005)
        }
        if process.isRunning {
            timedOut = true
            return false
        }
        process.waitUntilExit()
        finish(until: deadline, clock: clock)
        return true
    }

    func waitForJSONEvent(_ event: String, attempt: String, targets: [String], budgetNs: UInt64,
                          clock: MonotonicClock) throws -> Bool {
        let (localDeadline, overflow) = clock.now.addingReportingOverflow(budgetNs)
        guard !overflow else { throw HarnessError.invalidDeadlineContract }
        let until = min(localDeadline, deadline)
        func found() -> Bool {
            guard clock.now < until, clock.now < deadline else { return false }
            _ = stdoutCapture.drainAvailable(before: until, clock: clock)
            _ = stderrCapture.drainAvailable(before: until, clock: clock)
            let lines = String(decoding: standardOutput, as: UTF8.self).split(separator: "\n")
            let matched = lines.contains(where: { line in
                guard let data = String(line).data(using: .utf8),
                      let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return false }
                guard json["event"] as? String == event, json["attempt"] as? String == attempt,
                      let observedTargets = json["targets"] as? [String] else { return false }
                return Set(observedTargets) == Set(targets) && observedTargets.count == targets.count
            })
            return matched && clock.now < until && clock.now < deadline
        }
        while clock.now < until && process.isRunning {
            if found() { return true }
            Thread.sleep(forTimeInterval: 0.005)
        }
        guard clock.now < until, clock.now < deadline else { return false }
        return found()
    }

    func stop(termGraceNs: UInt64, reapMaxNs: UInt64, absoluteDeadline: UInt64,
              clock: MonotonicClock) -> LifecycleObservation {
        var requested = false
        if process.isRunning { requested = true; process.terminate() }
        let termNow = clock.now
        let (proposedTermEnd, termOverflow) = termNow.addingReportingOverflow(termGraceNs)
        let termEnd = min(termOverflow ? UInt64.max : proposedTermEnd, absoluteDeadline)
        while process.isRunning && clock.now < termEnd {
            drainOutput(before: absoluteDeadline, clock: clock)
            Thread.sleep(forTimeInterval: 0.005)
        }
        if process.isRunning { _ = Darwin.kill(process.processIdentifier, SIGKILL) }
        let reapNow = clock.now
        let (proposedReapEnd, reapOverflow) = reapNow.addingReportingOverflow(reapMaxNs)
        let reapEnd = min(reapOverflow ? UInt64.max : proposedReapEnd, absoluteDeadline)
        while process.isRunning && clock.now < reapEnd {
            drainOutput(before: absoluteDeadline, clock: clock)
            Thread.sleep(forTimeInterval: 0.005)
        }
        let reaped = !process.isRunning
        if reaped { process.waitUntilExit() }
        timedOut = requested
        finish(until: reapEnd, clock: clock)
        return LifecycleObservation(launchRequested: true, launchObserved: true, terminationRequested: requested,
            terminationObserved: requested && reaped, exitStatus: reaped ? process.terminationStatus : nil,
            directChildReaped: reaped, descendant: .notObserved)
    }

    private func finish(until finalizationDeadline: UInt64, clock: MonotonicClock) {
        guard !finished else { return }
        let results = finalizeOutputChannels([stdoutCapture, stderrCapture], until: finalizationDeadline, clock: clock)
        let stdout = results[0]
        let stderr = results[1]
        finalCapture = (stdout, stderr)
        finished = true
        outputPipe.fileHandleForReading.closeFile()
        errorPipe.fileHandleForReading.closeFile()
    }
}
#endif
