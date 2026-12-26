import XCTest
import Darwin
@testable import VIPDesktop

final class BridgeRecoveryTests: XCTestCase {
    func testPipeWriteHandlesPartialWritesAndEINTR() throws {
        let payload = Data("abcdef".utf8)
        var results: [Int] = [2, -1, 4]
        var captured = Data()
        try writeAllToPipe(fd: 42, data: payload, write: { _, pointer, count in
            let result = results.removeFirst()
            if result > 0 {
                captured.append(Data(bytes: pointer, count: result))
            }
            return result
        }, lastError: { EINTR }, setNoSigPipe: { _ in 0 })
        XCTAssertEqual(captured, payload)
        XCTAssertTrue(results.isEmpty)
    }

    func testPipeWriteErrorAfterPartialSubmissionDoesNotReplayRequest() {
        let payload = Data("abcdef".utf8)
        var calls = 0
        var captured = Data()
        XCTAssertThrowsError(try writeAllToPipe(fd: 42, data: payload, write: { _, pointer, _ in
            calls += 1
            if calls == 1 {
                captured.append(Data(bytes: pointer, count: 2))
                return 2
            }
            return -1
        }, lastError: { EPIPE }, setNoSigPipe: { _ in 0 })) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected typed uncertain transport error, got \(error)")
            }
            XCTAssertTrue(reason.contains("after_2_bytes"))
        }
        XCTAssertEqual(calls, 2)
        XCTAssertEqual(captured, Data("ab".utf8))
    }

    func testPipeWriteSuppressesSIGPIPEOnChildDescriptorAndReturnsEPIPE() throws {
        let pipe = Pipe()
        defer { try? pipe.fileHandleForWriting.close() }
        try pipe.fileHandleForReading.close()
        XCTAssertThrowsError(try writeAllToPipe(fd: pipe.fileHandleForWriting.fileDescriptor, data: Data("x".utf8))) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected typed uncertain transport error, got \(error)")
            }
            XCTAssertTrue(reason.contains("pipe_write_errno_\(EPIPE)_after_0_bytes"))
        }
        XCTAssertEqual(Darwin.fcntl(pipe.fileHandleForWriting.fileDescriptor, F_GETNOSIGPIPE), 1)
    }

    private func installChild(
        _ lifecycle: BridgeLifecycleCoordinator,
        generation: UUID,
        configuration: BridgeLaunchConfiguration
    ) throws {
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: generation, configuration: configuration))
        XCTAssertTrue(lifecycle.installChild(transition: transition, generation: generation, configuration: configuration))
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: configuration, childRunning: true, success: true))
    }

    private func session() -> BridgeChildSession {
        BridgeChildSession(
            process: Process(),
            input: Pipe().fileHandleForWriting,
            output: Pipe().fileHandleForReading,
            stderr: Pipe().fileHandleForReading,
            configuration: BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:]),
            generation: UUID()
        )
    }

    func testChildSessionDefersHandleRetirementUntilExitAndPhysicalIOUnwind() throws {
        let child = session()
        try child.beginIO(generation: child.generation)
        child.requestCleanup()
        child.observeExit()

        XCTAssertFalse(child.isRetired, "Confirmed exit cannot retire resources while read/write custody remains active.")

        child.endIO()
        XCTAssertTrue(child.waitForRetirement(timeout: 0.1))
        XCTAssertTrue(child.isRetired)
        XCTAssertThrowsError(try child.beginIO(generation: child.generation))
    }

    func testChildSessionExitLatchSupportsMultipleWaiters() {
        let child = session()
        let entered = DispatchSemaphore(value: 0)
        let completed = DispatchGroup()
        let results = LockedExitResults()
        for _ in 0..<2 {
            completed.enter()
            DispatchQueue.global().async {
                entered.signal()
                results.append(child.waitForExit(timeout: 1))
                completed.leave()
            }
        }
        XCTAssertEqual(entered.wait(timeout: .now() + 1), .success)
        XCTAssertEqual(entered.wait(timeout: .now() + 1), .success)
        child.observeExit()
        XCTAssertEqual(completed.wait(timeout: .now() + 1), .success)
        XCTAssertEqual(results.values, [true, true])
    }

    func testStickyStopIntentRejectsQueuedExchangesUntilStopCompletes() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let start = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.finishTransition(start, configuration: configuration, childRunning: true, success: true))

        let stop = try XCTUnwrap(lifecycle.beginStop(seconds: 0))
        XCTAssertNil(lifecycle.beginExchange(seconds: 0), "Stop intent closes exchange admission before physical shutdown.")
        XCTAssertNil(lifecycle.beginTransition(seconds: 0), "Configuration changes cannot overtake a pending stop.")
        XCTAssertTrue(lifecycle.finishTransition(stop, configuration: nil, childRunning: false, success: true))
        XCTAssertEqual(lifecycle.shutdownDisposition, .stopped)
        XCTAssertNil(lifecycle.beginExchange(seconds: 0))
    }

    func testRecoveryOwnershipIsExclusiveAndTokenFenced() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let generation = UUID()
        try installChild(lifecycle, generation: generation,
                         configuration: BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:]))
        let owner = try XCTUnwrap(lifecycle.beginRecovery(generation: generation))
        XCTAssertNil(lifecycle.beginRecovery(generation: generation))
        XCTAssertFalse(lifecycle.finishRecovery(.init(id: UUID(), generation: generation, admissionWasOpen: false)), "A stale owner cannot release active recovery custody.")
        XCTAssertTrue(lifecycle.finishRecovery(owner))
        XCTAssertNotNil(lifecycle.beginRecovery(generation: generation))
    }

    func testRecoveryOwnerClosesExchangeAdmissionUntilReleased() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let config = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let generation = UUID()
        try installChild(lifecycle, generation: generation, configuration: config)
        let recovery = try XCTUnwrap(lifecycle.beginRecovery(generation: generation))
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertNil(lifecycle.beginExchange(seconds: 0))
        XCTAssertTrue(lifecycle.finishRecovery(recovery))
        XCTAssertTrue(lifecycle.canBeginExchange)
    }

    func testTransitionTimeoutRestoresPreviouslyOpenAdmission() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let config = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: config, childRunning: true, success: true))
        let exchange = try XCTUnwrap(lifecycle.beginExchange(seconds: 0))

        XCTAssertNil(lifecycle.beginTransition(seconds: 0), "An in-flight exchange prevents transition ownership.")
        XCTAssertTrue(lifecycle.finishExchange(exchange))
        XCTAssertTrue(lifecycle.canBeginExchange, "A timed-out transition must not strand previously open admission.")
    }

    func testRecoveryOwnershipBlocksReplacementUntilReleased() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let config = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let old = UUID(), replacement = UUID()
        try installChild(lifecycle, generation: old, configuration: config)
        let recovery = try XCTUnwrap(lifecycle.beginRecovery(generation: old))

        let blockedTransition = lifecycle.beginTransition(seconds: 0)
        XCTAssertNil(blockedTransition, "A replacement cannot install while recovery owns the old generation.")
        XCTAssertTrue(lifecycle.finishRecovery(recovery))
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: replacement, configuration: config))
        XCTAssertTrue(lifecycle.retireActiveForReplacement(transition: transition, generation: old))
        XCTAssertTrue(lifecycle.installChild(transition: transition, generation: replacement, configuration: config))
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: config, childRunning: true, success: true))
        XCTAssertTrue(lifecycle.canBeginExchange, "Released recovery custody permits the transition-owned replacement.")
    }

    func testStaleChildExitCannotReconcileReplacementGeneration() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let oldGeneration = UUID()
        let replacementGeneration = UUID()
        try installChild(lifecycle, generation: oldGeneration, configuration: configuration)
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: replacementGeneration, configuration: configuration))
        XCTAssertTrue(lifecycle.retireActiveForReplacement(transition: transition, generation: oldGeneration))
        XCTAssertTrue(lifecycle.installChild(transition: transition, generation: replacementGeneration, configuration: configuration))
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: configuration, childRunning: true, success: true))

        let staleTransition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertFalse(lifecycle.reconcileChildExit(generation: oldGeneration, transition: staleTransition))
        XCTAssertTrue(lifecycle.finishTransition(staleTransition, configuration: configuration, childRunning: true, success: true))

        XCTAssertEqual(lifecycle.currentChildGeneration(), replacementGeneration)
        XCTAssertTrue(lifecycle.canBeginExchange, "A stale exit must not close replacement-generation admission.")
    }

    func testUninstalledChildCustodyStaysClosedUntilExactGenerationIsReconciled() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let rejectedGeneration = UUID()
        let rejectedConfiguration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: rejectedGeneration, configuration: rejectedConfiguration))
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: rejectedGeneration))
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), rejectedGeneration)
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertFalse(lifecycle.reconcileUninstalledChild(generation: UUID(), transition: transition), "A stale exit cannot retire uninstalled child custody.")

        XCTAssertFalse(lifecycle.finishTransition(transition, configuration: nil, childRunning: true, success: false))
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
        let recovery = try XCTUnwrap(lifecycle.beginRecovery(generation: rejectedGeneration))
        XCTAssertTrue(lifecycle.reconcilePendingChild(generation: rejectedGeneration, recovery: recovery))
        XCTAssertEqual(lifecycle.shutdownDisposition, .stopped)
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertNil(lifecycle.currentUninstalledChildGeneration())
    }

    func testWrongGenerationCannotConfirmUninstalledChildRetirement() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let ownedGeneration = UUID()
        let ownedConfiguration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: ownedGeneration, configuration: ownedConfiguration))
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: ownedGeneration))
        XCTAssertFalse(lifecycle.reconcileUninstalledChild(generation: UUID(), transition: transition), "A wrong-generation retirement confirmation must be rejected.")
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), ownedGeneration)
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
        XCTAssertFalse(lifecycle.canBeginExchange)

        XCTAssertTrue(lifecycle.reconcileUninstalledChild(generation: ownedGeneration, transition: transition))
        XCTAssertEqual(lifecycle.shutdownDisposition, .stopped)
    }

    func testReservedGenerationOwnsCustodyBeforeActivationAndTransfersAtomically() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let generation = UUID()
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: generation, configuration: configuration))
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), generation)
        XCTAssertNil(lifecycle.currentChildGeneration())
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertFalse(lifecycle.installChild(transition: transition, generation: UUID(), configuration: configuration))
        XCTAssertFalse(lifecycle.installChild(
            transition: transition, generation: generation,
            configuration: BridgeLaunchConfiguration(executable: "/fake/other", arguments: [], environment: [:])
        ))
        XCTAssertTrue(lifecycle.installChild(transition: transition, generation: generation, configuration: configuration))
        XCTAssertNil(lifecycle.currentUninstalledChildGeneration())
        XCTAssertEqual(lifecycle.currentChildGeneration(), generation)
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: configuration, childRunning: true, success: true))
        XCTAssertTrue(lifecycle.canBeginExchange)
    }

    func testPendingRecoveryHasExclusiveExactGenerationOwnership() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let generation = UUID()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: generation, configuration: configuration))
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: generation))
        XCTAssertFalse(lifecycle.finishTransition(transition, configuration: nil, childRunning: true, success: false))
        let owner = try XCTUnwrap(lifecycle.beginRecovery(generation: generation))
        XCTAssertNil(lifecycle.beginRecovery(generation: generation))
        XCTAssertFalse(lifecycle.finishRecovery(.init(id: UUID(), generation: generation, admissionWasOpen: false)))
        XCTAssertTrue(lifecycle.reconcilePendingChild(generation: generation, recovery: owner))
        XCTAssertFalse(lifecycle.finishRecovery(owner), "Reconciliation clears the matching recovery lease atomically.")
        XCTAssertNil(lifecycle.currentUninstalledChildGeneration())
        XCTAssertFalse(lifecycle.canBeginExchange)
    }

    func testRecoveryCannotOverlapTransitionOwnedRetirement() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let generation = UUID()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: generation, configuration: configuration))
        XCTAssertNil(lifecycle.beginRecovery(generation: generation), "A startup transition already owns pending-child effects.")
    }

    func testPendingReconciliationRequiresMatchingRecoveryToken() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let generation = UUID()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: generation, configuration: configuration))
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: generation))
        let wrongToken = BridgeLifecycleCoordinator.RecoveryToken(id: UUID(), generation: generation, admissionWasOpen: false)
        XCTAssertFalse(lifecycle.reconcilePendingChild(generation: generation, recovery: wrongToken), "Generation identity alone must not release custody.")
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), generation)
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
    }

    func testStaleActiveExitCannotClearPendingReplacementCustodyOrReportStopped() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let configuration = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        let old = UUID(), pending = UUID()
        try installChild(lifecycle, generation: old, configuration: configuration)
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        XCTAssertTrue(lifecycle.reserveChildStart(transition: transition, generation: pending, configuration: configuration))

        XCTAssertTrue(lifecycle.reconcileChildExit(generation: old, transition: transition))
        XCTAssertFalse(lifecycle.finishTransition(transition, configuration: nil, childRunning: false, success: false))
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), pending)
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
        XCTAssertFalse(lifecycle.reconcilePendingChild(generation: old, recovery: .init(id: UUID(), generation: old, admissionWasOpen: false)))
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), pending)
    }

    func testOversizedChunkIsRejectedBeforeItChangesBufferedBytes() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let generation = UUID()
        try installChild(lifecycle, generation: generation,
                         configuration: BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:]))
        let validLine = Data("{\"x\":1}\n".utf8)
        try lifecycle.appendResponseChunk(validLine, generation: generation)

        XCTAssertThrowsError(try lifecycle.appendResponseChunk(Data(repeating: 0x20, count: 65_536), generation: generation))
        XCTAssertEqual(try lifecycle.takeResponseLine(generation: generation), Data("{\"x\":1}".utf8))
    }

    func testRequestIDsAreUnpredictableLengthBoundedAndGenerationBound() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let generation = UUID()
        try installChild(lifecycle, generation: generation,
                         configuration: BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:]))
        let first = lifecycle.nextRequestID(generation: generation)
        let second = lifecycle.nextRequestID(generation: generation)
        XCTAssertLessThanOrEqual(first.utf8.count, 64)
        XCTAssertTrue(first.contains(generation.uuidString.replacingOccurrences(of: "-", with: "").lowercased()))
        XCTAssertTrue(first.range(of: #"^vip-[0-9a-f]{32}-[0-9a-f]{26}$"#, options: .regularExpression) != nil)
        XCTAssertNotEqual(first, second)
    }

    private func waitUntil(_ predicate: () -> Bool, timeout: TimeInterval = 2) -> Bool {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if predicate() { return true }
            Thread.sleep(forTimeInterval: 0.005)
        }
        return predicate()
    }

    private func monitoredSession(
        maximumStdoutBufferBytes: Int = maximumBridgeLineBytes + 1
    ) throws -> (session: BridgeChildSession, stdinPipe: Pipe, stdoutPipe: Pipe, stderrPipe: Pipe) {
        let stdinPipe = Pipe()
        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        try configureNonBlockingPipeDescriptor(stdoutPipe.fileHandleForReading.fileDescriptor)
        try configureNonBlockingPipeDescriptor(stderrPipe.fileHandleForReading.fileDescriptor)
        let childSession = BridgeChildSession(
            process: Process(),
            input: stdinPipe.fileHandleForWriting,
            output: stdoutPipe.fileHandleForReading,
            stderr: stderrPipe.fileHandleForReading,
            configuration: BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:]),
            generation: UUID(),
            maximumStdoutBufferBytes: maximumStdoutBufferBytes
        )
        childSession.startReadSources()
        return (childSession, stdinPipe, stdoutPipe, stderrPipe)
    }

    func testReadChunkTimesOutWithTypedTransportUncertainError() throws {
        let harness = try monitoredSession()
        defer {
            harness.session.observeExit()
            harness.session.requestCleanup()
            _ = harness.session.waitForRetirement(timeout: 1)
            try? harness.stdinPipe.fileHandleForReading.close()
            try? harness.stdoutPipe.fileHandleForWriting.close()
            try? harness.stderrPipe.fileHandleForWriting.close()
        }

        XCTAssertThrowsError(try harness.session.readStdoutChunk(deadline: .now() + 0.05)) { error in
            guard case BridgeError.transportUncertain(let detail) = error else {
                return XCTFail("Expected BridgeError.transportUncertain, got \(error)")
            }
            XCTAssertEqual(detail, "pipe_read_timeout")
        }

        harness.session.observeExit()
        harness.session.requestCleanup()
        XCTAssertTrue(harness.session.waitForRetirement(timeout: 1))
        XCTAssertTrue(harness.session.isRetired)
        XCTAssertEqual(harness.session.activeReadSourceCount, 0)
    }

    func testStdoutBackpressureSuspendsResumesAndCancelsCleanly() throws {
        let harness = try monitoredSession(maximumStdoutBufferBytes: 16)
        defer {
            harness.session.observeExit()
            harness.session.requestCleanup()
            _ = harness.session.waitForRetirement(timeout: 1)
            try? harness.stdinPipe.fileHandleForReading.close()
            try? harness.stdoutPipe.fileHandleForWriting.close()
            try? harness.stderrPipe.fileHandleForWriting.close()
        }

        let firstBurst = Data("0123456789abcdefABCDEFGHIJKLMNOP".utf8)
        try writeAllToPipe(fd: harness.stdoutPipe.fileHandleForWriting.fileDescriptor, data: firstBurst)
        XCTAssertTrue(waitUntil {
            harness.session.isStdoutSourceSuspended && harness.session.bufferedStdoutByteCount == 16
        }, "Stdout DispatchSourceRead must suspend at the configured buffer cap.")

        let firstChunk = try harness.session.readStdoutChunk(deadline: .now() + 1)
        XCTAssertEqual(firstChunk, Data("0123456789abcdef".utf8))
        let secondChunk = try harness.session.readStdoutChunk(deadline: .now() + 1)
        XCTAssertEqual(secondChunk, Data("ABCDEFGHIJKLMNOP".utf8))

        // Refill past cap so the source is suspended again, then cancel and retire while suspended.
        try writeAllToPipe(fd: harness.stdoutPipe.fileHandleForWriting.fileDescriptor, data: firstBurst)
        XCTAssertTrue(waitUntil {
            harness.session.isStdoutSourceSuspended && harness.session.bufferedStdoutByteCount == 16
        })

        harness.session.observeExit()
        harness.session.requestCleanup()
        XCTAssertTrue(harness.session.waitForRetirement(timeout: 1))
        XCTAssertTrue(harness.session.isRetired)
        XCTAssertEqual(harness.session.activeReadSourceCount, 0)
        XCTAssertFalse(harness.session.isStdoutSourceSuspended)
    }

    func testStderrDrainsIntoRingBufferAndRetiresWithInheritedWriteDescriptors() throws {
        let harness = try monitoredSession()
        defer {
            try? harness.stdinPipe.fileHandleForReading.close()
            try? harness.stdoutPipe.fileHandleForWriting.close()
            try? harness.stderrPipe.fileHandleForWriting.close()
        }

        let message = Data("worker diagnostic line\n".utf8)
        try writeAllToPipe(fd: harness.stderrPipe.fileHandleForWriting.fileDescriptor, data: message)
        XCTAssertTrue(waitUntil { harness.session.stderrTail().contains("worker diagnostic line") })

        // Keep stdout and stderr write descriptors open to simulate an inherited grandchild FD.
        harness.session.observeExit()
        harness.session.requestCleanup()
        XCTAssertTrue(harness.session.waitForRetirement(timeout: 1))
        XCTAssertTrue(harness.session.isRetired)
        XCTAssertEqual(harness.session.activeReadSourceCount, 0)
    }

    func testPythonBridgeReadResponsePropagatesTimeoutDeadlineAndQuarantinesChild() throws {
        let controller = TimeoutProbingBridgeController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.2, childExitTimeout: 1)
        let config = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        try bridge.start(configuration: config)

        let beforeCall = DispatchTime.now()
        XCTAssertThrowsError(try bridge.search(query: "stalled", topK: 1)) { error in
            guard case BridgeError.transportUncertain(let detail) = error else {
                return XCTFail("Expected BridgeError.transportUncertain, got \(error)")
            }
            XCTAssertEqual(detail, "pipe_read_timeout")
        }

        let observedDeadline = try XCTUnwrap(controller.lastObservedDeadline)
        XCTAssertGreaterThan(observedDeadline.uptimeNanoseconds, beforeCall.uptimeNanoseconds)
        XCTAssertEqual(controller.interruptCount, 1, "Timeout must quarantine and interrupt the stalled child.")
        XCTAssertEqual(controller.cleanupCount, 1)
        XCTAssertFalse(controller.isRunning)
    }

    func testRapidStartStopSessionCyclesRetireCleanly() throws {
        for _ in 0..<25 {
            let harness = try monitoredSession(maximumStdoutBufferBytes: 64)
            try writeAllToPipe(
                fd: harness.stdoutPipe.fileHandleForWriting.fileDescriptor,
                data: Data(repeating: 0x61, count: 64)
            )
            harness.session.observeExit()
            harness.session.requestCleanup()
            XCTAssertTrue(harness.session.waitForRetirement(timeout: 1))
            XCTAssertTrue(harness.session.isRetired)
            XCTAssertEqual(harness.session.activeReadSourceCount, 0)
            try? harness.stdinPipe.fileHandleForReading.close()
            try? harness.stdoutPipe.fileHandleForWriting.close()
            try? harness.stderrPipe.fileHandleForWriting.close()
        }
    }
}

private final class TimeoutProbingBridgeController: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var generation: UUID?
    private var recordedDeadline: DispatchTime?
    private var interrupts = 0
    private var cleanups = 0

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var lastObservedDeadline: DispatchTime? { lock.lock(); defer { lock.unlock() }; return recordedDeadline }
    var interruptCount: Int { lock.lock(); defer { lock.unlock() }; return interrupts }
    var cleanupCount: Int { lock.lock(); defer { lock.unlock() }; return cleanups }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        self.generation = generation
        self.running = true
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        lock.lock(); defer { lock.unlock() }
        guard running, self.generation == generation else { throw BridgeError.notRunning }
    }

    func readChunk(generation: UUID) throws -> Data {
        throw BridgeError.transportUncertain("unexpected_undeadlined_read")
    }

    func readChunk(generation: UUID, deadline: DispatchTime) throws -> Data {
        lock.lock()
        recordedDeadline = deadline
        lock.unlock()
        throw BridgeError.transportUncertain("pipe_read_timeout")
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        guard let generation, self.generation == generation else { return false }
        interrupts += 1
        running = false
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        guard let generation, self.generation == generation else { return false }
        cleanups += 1
        running = false
        self.generation = nil
        return true
    }
}

private final class LockedExitResults: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: [Bool] = []
    var values: [Bool] { lock.lock(); defer { lock.unlock() }; return storage }
    func append(_ value: Bool) { lock.lock(); storage.append(value); lock.unlock() }
}
