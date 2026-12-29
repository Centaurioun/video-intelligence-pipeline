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

    func testChildSessionWakePipeFlagsSignalingAndRetirementClosure() throws {
        let child = session()
        XCTAssertTrue(child.hasWakePipe)
        let readFd = child.wakeReadDescriptor
        let writeFd = child.wakeWriteDescriptor
        XCTAssertGreaterThanOrEqual(readFd, 0)
        XCTAssertGreaterThanOrEqual(writeFd, 0)

        XCTAssertNotEqual(Darwin.fcntl(readFd, F_GETFD) & FD_CLOEXEC, 0)
        XCTAssertNotEqual(Darwin.fcntl(writeFd, F_GETFD) & FD_CLOEXEC, 0)
        XCTAssertNotEqual(Darwin.fcntl(readFd, F_GETFL) & O_NONBLOCK, 0)
        XCTAssertNotEqual(Darwin.fcntl(writeFd, F_GETFL) & O_NONBLOCK, 0)

        try child.beginIO(generation: child.generation)
        child.requestCleanup()
        XCTAssertTrue(child.isCleanupRequested)
        XCTAssertFalse(child.isRetired, "Wake descriptors must remain open while ioInFlight > 0.")

        var pollDescriptor = pollfd(fd: readFd, events: Int16(POLLIN), revents: 0)
        XCTAssertEqual(Darwin.poll(&pollDescriptor, 1, 0), 1)
        XCTAssertNotEqual(pollDescriptor.revents & Int16(POLLIN), 0)

        child.observeExit()
        child.endIO()
        XCTAssertTrue(child.waitForRetirement(timeout: 0.2))
        XCTAssertTrue(child.isRetired)
        XCTAssertEqual(child.wakeReadDescriptor, -1)
        XCTAssertEqual(child.wakeWriteDescriptor, -1)
        XCTAssertEqual(Darwin.fcntl(readFd, F_GETFD), -1)
        XCTAssertEqual(errno, EBADF)
        XCTAssertEqual(Darwin.fcntl(writeFd, F_GETFD), -1)
        XCTAssertEqual(errno, EBADF)
    }

    func testReadIncrementalPipeChunkTimesOutAtMonotonicDeadline() throws {
        let dataPipe = Pipe()
        let wakePipe = Pipe()
        defer {
            try? dataPipe.fileHandleForReading.close()
            try? dataPipe.fileHandleForWriting.close()
            try? wakePipe.fileHandleForReading.close()
            try? wakePipe.fileHandleForWriting.close()
        }

        let started = DispatchTime.now().uptimeNanoseconds
        XCTAssertThrowsError(try readIncrementalPipeChunk(
            fd: dataPipe.fileHandleForReading.fileDescriptor,
            maxBytes: 64,
            wakeFd: wakePipe.fileHandleForReading.fileDescriptor,
            deadline: .now() + 0.05
        )) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout error, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        let elapsedMs = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000
        XCTAssertLessThan(elapsedMs, 1_000)
    }

    func testReadIncrementalPipeChunkEINTRDoesNotExtendDeadline() {
        let deadline = DispatchTime(uptimeNanoseconds: 1_000_000_000)
        var clockReadings: [UInt64] = [900_000_000, 960_000_000, 1_000_000_000]
        var observedTimeouts: [Int32] = []

        XCTAssertThrowsError(try readIncrementalPipeChunk(
            fd: 10,
            maxBytes: 64,
            wakeFd: 11,
            deadline: deadline,
            poll: { _, count, timeout in
                XCTAssertEqual(count, 2)
                observedTimeouts.append(timeout)
                return -1
            },
            read: { _, _, _ in
                XCTFail("read should not be invoked when poll fails with EINTR")
                return 0
            },
            lastError: { EINTR },
            nowUptimeNanoseconds: {
                clockReadings.isEmpty ? 1_000_000_000 : clockReadings.removeFirst()
            }
        )) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout error, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }

        XCTAssertEqual(observedTimeouts, [100, 40])
    }

    func testReadIncrementalPipeChunkUnblocksImmediatelyOnWakePipeSignal() throws {
        let dataPipe = Pipe()
        let child = session()
        defer {
            try? dataPipe.fileHandleForReading.close()
            try? dataPipe.fileHandleForWriting.close()
            child.observeExit()
            child.requestCleanup()
            _ = child.waitForRetirement(timeout: 0.2)
        }

        let readFd = dataPipe.fileHandleForReading.fileDescriptor
        let wakeReadFd = child.wakeReadDescriptor
        let finished = expectation(description: "blocked pipe read wakes immediately on session cleanup")
        let outcome = LockedReadOutcome()
        let started = DispatchTime.now().uptimeNanoseconds

        DispatchQueue.global().async {
            defer { finished.fulfill() }
            do {
                let chunk = try readIncrementalPipeChunk(
                    fd: readFd,
                    maxBytes: 64,
                    wakeFd: wakeReadFd,
                    deadline: .now() + 5
                )
                outcome.record(.success(chunk))
            } catch {
                outcome.record(.failure(error))
            }
        }

        Thread.sleep(forTimeInterval: 0.02)
        child.requestCleanup()
        wait(for: [finished], timeout: 1.0)
        let elapsedMs = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000
        XCTAssertLessThan(elapsedMs, 1_000)
        switch outcome.value {
        case .success(let data):
            XCTAssertTrue(data.isEmpty)
        case .failure(let error):
            XCTFail("Expected empty data wake return, got error \(error)")
        case .none:
            XCTFail("Expected read outcome")
        }
    }

    func testReadIncrementalPipeChunkReturnsImmediatelyOnWakePollHupOrPollErr() throws {
        for wakeEvent in [Int16(POLLHUP), Int16(POLLERR)] {
            let chunk = try readIncrementalPipeChunk(
                fd: 10,
                maxBytes: 64,
                wakeFd: 11,
                deadline: .now() + 5,
                poll: { descriptors, count, _ in
                    XCTAssertEqual(count, 2)
                    descriptors[0].revents = 0
                    descriptors[1].revents = wakeEvent
                    return 1
                },
                read: { _, _, _ in
                    XCTFail("read should not be called when wakeFd signals without data on fd")
                    return 0
                }
            )
            XCTAssertTrue(chunk.isEmpty)
        }
    }

    private var mockBridgeSettings: BridgeStartupSettings {
        BridgeStartupSettings(workspaceRoot: "/isolated/test-workspace")
    }

    private func makeMockBridge(_ controller: MockBridgeChildController) -> PythonBridge {
        PythonBridge(
            controller: controller,
            operationTimeout: 1,
            childExitTimeout: 1,
            parentEnvironmentProvider: { [:] }
        )
    }

    private func assertHealthyStandaloneExchanges(_ bridge: PythonBridge, query: String) throws {
        XCTAssertFalse(try bridge.search(query: query, topK: 5).isEmpty)
        XCTAssertFalse(try bridge.library().isEmpty)
    }

    private func assertStandaloneExchangesThrowNotRunning(_ bridge: PythonBridge) {
        XCTAssertThrowsError(try bridge.search(query: "after-quarantine", topK: 5)) { error in
            guard case BridgeError.notRunning = error else {
                return XCTFail("Expected BridgeError.notRunning for search, got \(error)")
            }
        }
        XCTAssertThrowsError(try bridge.library()) { error in
            guard case BridgeError.notRunning = error else {
                return XCTFail("Expected BridgeError.notRunning for library, got \(error)")
            }
        }
    }

    func testNonCorruptErrorsKeepHealthyChildAdmissionOpen() throws {
        let controller = MockBridgeChildController()
        let bridge = makeMockBridge(controller)
        let settings = mockBridgeSettings
        try bridge.start(settings: settings)

        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "search", arguments: [:])) { error in
            guard case BridgeError.invalidArguments = error else {
                return XCTFail("Expected BridgeError.invalidArguments, got \(error)")
            }
        }
        try assertHealthyStandaloneExchanges(bridge, query: "after-invalid-arguments")

        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "unknown_operation", arguments: [:])) { error in
            guard case BridgeError.unsupportedOperation = error else {
                return XCTFail("Expected BridgeError.unsupportedOperation, got \(error)")
            }
        }
        try assertHealthyStandaloneExchanges(bridge, query: "after-unsupported-operation")

        controller.setOnNextRead { bridge.invalidatePresentation() }
        XCTAssertThrowsError(try bridge.run(
            settings: settings,
            operation: "search",
            arguments: ["query": "stale", "top_k": 5]
        )) { error in
            guard case BridgeError.staleOperation = error else {
                return XCTFail("Expected BridgeError.staleOperation, got \(error)")
            }
        }
        try assertHealthyStandaloneExchanges(bridge, query: "after-stale-operation")

        XCTAssertEqual(controller.startCount, 1)
        XCTAssertEqual(controller.interruptCount, 0)
        XCTAssertEqual(controller.cleanupCount, 0)
        XCTAssertTrue(controller.isRunning)
    }

    private func assertCorruptErrorQuarantinesChild(
        configure: (MockBridgeChildController) -> Void,
        isExpectedError: (Error) -> Bool
    ) throws {
        let controller = MockBridgeChildController()
        let bridge = makeMockBridge(controller)
        try bridge.start(settings: mockBridgeSettings)
        configure(controller)

        XCTAssertThrowsError(try bridge.run(
            settings: mockBridgeSettings,
            operation: "search",
            arguments: ["query": "corrupt", "top_k": 5]
        )) { error in
            XCTAssertTrue(isExpectedError(error), "Unexpected error: \(error)")
        }
        XCTAssertFalse(controller.isRunning)
        XCTAssertEqual(controller.interruptCount, 1)
        XCTAssertEqual(controller.cleanupCount, 1)
        assertStandaloneExchangesThrowNotRunning(bridge)
    }

    func testCorruptErrorsCloseAdmissionAndQuarantineChild() throws {
        try assertCorruptErrorQuarantinesChild(
            configure: { $0.setNextResponseRequestID("mismatched-request-id") },
            isExpectedError: {
                if case BridgeError.responseMismatch = $0 { return true }
                return false
            }
        )
        try assertCorruptErrorQuarantinesChild(
            configure: { $0.setNextReadError(BridgeError.transportUncertain("synthetic_read_failure")) },
            isExpectedError: {
                if case BridgeError.transportUncertain = $0 { return true }
                return false
            }
        )
    }

    func testStaleOperationBeforeChildInstallKeepsAdmissionClosed() {
        let controller = MockBridgeChildController()
        controller.setMismatchedStartGeneration(true)
        controller.setExitOnInterrupt(false)
        let bridge = makeMockBridge(controller)

        XCTAssertThrowsError(try bridge.run(
            settings: mockBridgeSettings,
            operation: "search",
            arguments: ["query": "uninstalled", "top_k": 5]
        )) { error in
            guard case BridgeError.staleOperation = error else {
                return XCTFail("Expected BridgeError.staleOperation, got \(error)")
            }
        }
        XCTAssertTrue(controller.isRunning)
        XCTAssertEqual(controller.interruptCount, 1)
        assertStandaloneExchangesThrowNotRunning(bridge)
    }
}

private final class MockBridgeChildController: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var activeGeneration: UUID?
    private var pendingResponse = Data()
    private var nextResponseRequestID: String?
    private var nextReadError: Error?
    private var onNextRead: (@Sendable () -> Void)?
    private var mismatchedStartGeneration = false
    private var exitOnInterrupt = true
    private var starts = 0
    private var interrupts = 0
    private var cleanups = 0

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var startCount: Int { lock.lock(); defer { lock.unlock() }; return starts }
    var interruptCount: Int { lock.lock(); defer { lock.unlock() }; return interrupts }
    var cleanupCount: Int { lock.lock(); defer { lock.unlock() }; return cleanups }

    func setNextResponseRequestID(_ requestID: String?) {
        lock.lock(); nextResponseRequestID = requestID; lock.unlock()
    }

    func setNextReadError(_ error: Error?) {
        lock.lock(); nextReadError = error; lock.unlock()
    }

    func setOnNextRead(_ action: (@Sendable () -> Void)?) {
        lock.lock(); onNextRead = action; lock.unlock()
    }

    func setMismatchedStartGeneration(_ value: Bool) {
        lock.lock(); mismatchedStartGeneration = value; lock.unlock()
    }

    func setExitOnInterrupt(_ value: Bool) {
        lock.lock(); exitOnInterrupt = value; lock.unlock()
    }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        running = true
        activeGeneration = generation
        starts += 1
        return mismatchedStartGeneration ? UUID() : generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        guard let body = try JSONSerialization.jsonObject(with: request) as? [String: Any],
              let requestID = body["request_id"] as? String,
              let operation = body["operation"] as? String else { throw BridgeError.invalidEnvelope }
        lock.lock(); defer { lock.unlock() }
        guard running, activeGeneration == generation else { throw BridgeError.notRunning }
        let responseID = nextResponseRequestID ?? requestID
        nextResponseRequestID = nil
        let result: [String: Any] = operation == "library"
            ? ["status": "OK", "operation": "library", "sources": [Any](), "total": 0, "offset": 0]
            : ["status": "OK", "operation": operation, "candidates": [Any]()]
        let envelope: [String: Any] = [
            "protocol_version": 1, "request_id": responseID, "status": "OK", "result": result,
        ]
        var bytes = try JSONSerialization.data(withJSONObject: envelope)
        bytes.append(0x0a)
        pendingResponse = bytes
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        guard running, activeGeneration == generation else { lock.unlock(); throw BridgeError.notRunning }
        let action = onNextRead
        onNextRead = nil
        let readError = nextReadError
        nextReadError = nil
        let response = pendingResponse
        pendingResponse = Data()
        lock.unlock()
        action?()
        if let readError { throw readError }
        return response
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        interrupts += 1
        guard exitOnInterrupt else { return false }
        running = false
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        cleanups += 1
        return !running
    }
}

private final class LockedExitResults: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: [Bool] = []
    var values: [Bool] { lock.lock(); defer { lock.unlock() }; return storage }
    func append(_ value: Bool) { lock.lock(); storage.append(value); lock.unlock() }
}

private final class LockedReadOutcome: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: Result<Data, Error>?
    var value: Result<Data, Error>? { lock.lock(); defer { lock.unlock() }; return storage }
    func record(_ result: Result<Data, Error>) { lock.lock(); storage = result; lock.unlock() }
}
