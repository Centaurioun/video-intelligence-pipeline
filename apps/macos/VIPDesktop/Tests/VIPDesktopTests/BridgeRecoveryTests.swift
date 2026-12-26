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

    func testReadIncrementalPipeChunkTimesOutOnStalledPipe() throws {
        let pipe = Pipe()
        defer {
            try? pipe.fileHandleForReading.close()
            try? pipe.fileHandleForWriting.close()
        }
        let started = DispatchTime.now().uptimeNanoseconds
        XCTAssertThrowsError(
            try readIncrementalPipeChunk(
                fd: pipe.fileHandleForReading.fileDescriptor,
                maxBytes: 64,
                wakeFd: -1,
                deadline: .now() + 0.05
            )
        ) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout transportUncertain, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        let elapsedMs = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000
        XCTAssertLessThan(elapsedMs, 1_000)
    }

    func testReadIncrementalPipeChunkWakesImmediatelyOnSelfPipeSignal() throws {
        let dataPipe = Pipe()
        let wakePipe = Pipe()
        defer {
            try? dataPipe.fileHandleForReading.close()
            try? dataPipe.fileHandleForWriting.close()
            try? wakePipe.fileHandleForReading.close()
            try? wakePipe.fileHandleForWriting.close()
        }
        let wakeWriteFd = wakePipe.fileHandleForWriting.fileDescriptor
        DispatchQueue.global().asyncAfter(deadline: .now() + 0.02) {
            var byte: UInt8 = 1
            _ = Darwin.write(wakeWriteFd, &byte, 1)
        }
        let started = DispatchTime.now().uptimeNanoseconds
        let chunk = try readIncrementalPipeChunk(
            fd: dataPipe.fileHandleForReading.fileDescriptor,
            maxBytes: 64,
            wakeFd: wakePipe.fileHandleForReading.fileDescriptor,
            deadline: nil
        )
        let elapsedMs = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000
        XCTAssertTrue(chunk.isEmpty)
        XCTAssertLessThan(elapsedMs, 1_000)
    }

    func testReadIncrementalPipeChunkWakesOnWakePipeHangup() throws {
        let dataPipe = Pipe()
        let wakePipe = Pipe()
        defer {
            try? dataPipe.fileHandleForReading.close()
            try? dataPipe.fileHandleForWriting.close()
            try? wakePipe.fileHandleForReading.close()
        }
        try wakePipe.fileHandleForWriting.close()
        let chunk = try readIncrementalPipeChunk(
            fd: dataPipe.fileHandleForReading.fileDescriptor,
            maxBytes: 64,
            wakeFd: wakePipe.fileHandleForReading.fileDescriptor,
            deadline: nil
        )
        XCTAssertTrue(chunk.isEmpty)
    }

    func testReadIncrementalPipeChunkPreservesDeadlineAcrossEINTRRetries() {
        var currentNs: UInt64 = 1_000_000_000
        let deadline = DispatchTime(uptimeNanoseconds: currentNs + 100_000_000)
        var observedTimeouts: [Int32] = []
        let hooks = BridgePipeReadHooks(
            poll: { _, _, timeoutMs in
                observedTimeouts.append(timeoutMs)
                currentNs += 40_000_000
                return -1
            },
            read: { _, _, _ in
                XCTFail("read should not be called when poll fails with EINTR")
                return -1
            },
            lastError: { EINTR },
            now: { DispatchTime(uptimeNanoseconds: currentNs) }
        )

        XCTAssertThrowsError(
            try readIncrementalPipeChunk(
                fd: 42,
                maxBytes: 64,
                wakeFd: 43,
                deadline: deadline,
                hooks: hooks
            )
        ) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout after EINTR exhaustion, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        XCTAssertEqual(observedTimeouts, [100, 60, 20])
    }

    func testChildSessionWakePipeFlagsSignalAndRetirementClose() throws {
        let child = session()
        let readFd = child.wakeReadDescriptor
        let writeFd = child.wakeWriteDescriptor
        XCTAssertGreaterThanOrEqual(readFd, 0)
        XCTAssertGreaterThanOrEqual(writeFd, 0)
        XCTAssertNotEqual(Darwin.fcntl(readFd, F_GETFD) & FD_CLOEXEC, 0)
        XCTAssertNotEqual(Darwin.fcntl(writeFd, F_GETFD) & FD_CLOEXEC, 0)
        XCTAssertNotEqual(Darwin.fcntl(readFd, F_GETFL) & O_NONBLOCK, 0)
        XCTAssertNotEqual(Darwin.fcntl(writeFd, F_GETFL) & O_NONBLOCK, 0)

        try child.beginIO(generation: child.generation)
        child.observeExit()
        var wakeDescriptor = pollfd(fd: readFd, events: Int16(POLLIN), revents: 0)
        XCTAssertEqual(Darwin.poll(&wakeDescriptor, 1, 0), 1)
        XCTAssertNotEqual(wakeDescriptor.revents & Int16(POLLIN), 0)
        var drained: UInt8 = 0
        XCTAssertEqual(Darwin.read(readFd, &drained, 1), 1)
        wakeDescriptor.revents = 0
        XCTAssertEqual(Darwin.poll(&wakeDescriptor, 1, 0), 0)

        child.requestCleanup()
        wakeDescriptor.revents = 0
        XCTAssertEqual(Darwin.poll(&wakeDescriptor, 1, 0), 1)
        XCTAssertNotEqual(wakeDescriptor.revents & Int16(POLLIN), 0)

        XCTAssertFalse(child.isRetired)
        child.endIO()
        XCTAssertTrue(child.waitForRetirement(timeout: 0.5))
        XCTAssertTrue(child.isRetired)
        XCTAssertEqual(child.wakeReadDescriptor, -1)
        XCTAssertEqual(child.wakeWriteDescriptor, -1)
        XCTAssertEqual(Darwin.fcntl(readFd, F_GETFD), -1)
        XCTAssertEqual(errno, EBADF)
        XCTAssertEqual(Darwin.fcntl(writeFd, F_GETFD), -1)
        XCTAssertEqual(errno, EBADF)
    }

    func testPythonBridgeReadTimeoutQuarantinesAndAllowsFreshStart() throws {
        let controller = TimeoutRecoveryTestController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.2, childExitTimeout: 1)
        let config = BridgeLaunchConfiguration(executable: "/fake/python", arguments: [], environment: [:])
        try bridge.start(configuration: config)

        XCTAssertThrowsError(try bridge.search(query: "stalled", topK: 1)) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout transportUncertain, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        XCTAssertTrue(controller.observedNonNilDeadline)
        XCTAssertEqual(controller.interruptedGenerations.count, 1)
        XCTAssertEqual(controller.cleanedGenerations.count, 1)
        XCTAssertFalse(controller.isRunning)

        try bridge.start(configuration: config)
        let response = try bridge.search(query: "recovered", topK: 1)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: response)
        XCTAssertEqual(envelope.status, "OK")
        XCTAssertEqual(bridge.stop(), .stopped)
    }
}

private final class TimeoutRecoveryTestController: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var activeGeneration: UUID?
    private var lastRequestID: String?
    private var startCount = 0
    private(set) var observedNonNilDeadline = false
    private(set) var interruptedGenerations: [UUID] = []
    private(set) var cleanedGenerations: [UUID] = []

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return running
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        startCount += 1
        activeGeneration = generation
        running = true
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let object = try JSONSerialization.jsonObject(with: request) as? [String: Any]
        lock.lock(); defer { lock.unlock() }
        guard activeGeneration == generation, running else { throw BridgeError.notRunning }
        lastRequestID = object?["request_id"] as? String
    }

    func readChunk(generation: UUID) throws -> Data {
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        lock.lock()
        let attempt = startCount
        let requestID = lastRequestID ?? ""
        if deadline != nil { observedNonNilDeadline = true }
        lock.unlock()
        if attempt == 1 {
            throw BridgeError.transportUncertain("pipe_read_timeout")
        }
        let payload: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "status": "OK",
            "result": ["status": "OK", "operation": "search", "candidates": []]
        ]
        var bytes = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        bytes.append(0x0a)
        return bytes
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        guard let generation, activeGeneration == generation else { return false }
        running = false
        interruptedGenerations.append(generation)
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        guard let generation, activeGeneration == generation, !running else { return false }
        activeGeneration = nil
        cleanedGenerations.append(generation)
        return true
    }
}

private final class LockedExitResults: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: [Bool] = []
    var values: [Bool] { lock.lock(); defer { lock.unlock() }; return storage }
    func append(_ value: Bool) { lock.lock(); storage.append(value); lock.unlock() }
}
