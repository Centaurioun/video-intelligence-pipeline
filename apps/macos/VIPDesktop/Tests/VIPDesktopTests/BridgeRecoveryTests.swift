import XCTest
@testable import VIPDesktop

final class BridgeRecoveryTests: XCTestCase {
    private func installChild(
        _ lifecycle: BridgeLifecycleCoordinator,
        generation: UUID,
        configuration: BridgeLaunchConfiguration
    ) throws {
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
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
        XCTAssertTrue(lifecycle.installChild(transition: transition, generation: replacementGeneration, configuration: configuration))
        XCTAssertTrue(lifecycle.finishTransition(transition, configuration: configuration, childRunning: true, success: true))

        XCTAssertFalse(lifecycle.reconcileChildExit(generation: oldGeneration))

        XCTAssertEqual(lifecycle.currentChildGeneration(), replacementGeneration)
        XCTAssertTrue(lifecycle.canBeginExchange, "A stale exit must not close replacement-generation admission.")
    }

    func testUninstalledChildCustodyStaysClosedUntilExactGenerationIsReconciled() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let rejectedGeneration = UUID()
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: rejectedGeneration))
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), rejectedGeneration)
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertFalse(lifecycle.reconcileUninstalledChild(generation: UUID()), "A stale exit cannot retire uninstalled child custody.")

        XCTAssertFalse(lifecycle.finishTransition(transition, configuration: nil, childRunning: true, success: false))
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
        XCTAssertTrue(lifecycle.reconcileUninstalledChild(generation: rejectedGeneration))
        XCTAssertEqual(lifecycle.shutdownDisposition, .stopped)
        XCTAssertFalse(lifecycle.canBeginExchange)
        XCTAssertNil(lifecycle.currentUninstalledChildGeneration())
    }

    func testWrongGenerationCannotConfirmUninstalledChildRetirement() throws {
        let lifecycle = BridgeLifecycleCoordinator()
        let transition = try XCTUnwrap(lifecycle.beginTransition(seconds: 0))
        let ownedGeneration = UUID()
        XCTAssertTrue(lifecycle.recordUninstalledChild(transition: transition, generation: ownedGeneration))
        XCTAssertFalse(lifecycle.reconcileUninstalledChild(generation: UUID()), "A wrong-generation retirement confirmation must be rejected.")
        XCTAssertEqual(lifecycle.currentUninstalledChildGeneration(), ownedGeneration)
        XCTAssertEqual(lifecycle.shutdownDisposition, .unresolved)
        XCTAssertFalse(lifecycle.canBeginExchange)

        XCTAssertTrue(lifecycle.reconcileUninstalledChild(generation: ownedGeneration))
        XCTAssertEqual(lifecycle.shutdownDisposition, .stopped)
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
}

private final class LockedExitResults: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: [Bool] = []
    var values: [Bool] { lock.lock(); defer { lock.unlock() }; return storage }
    func append(_ value: Bool) { lock.lock(); storage.append(value); lock.unlock() }
}
