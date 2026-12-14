import Foundation
import XCTest
@testable import VIPDesktop

/// Direct observations are wrapper call records, Process.isRunning, and the search caller unwinding.
/// A successful physical cleanup return is evidence reported by ProcessBridgeChildController;
/// private pipe closure itself is not externally observable through its current API.
private final class ForwardingProcessController: BridgeChildController, @unchecked Sendable {
    enum Event: Equatable {
        case childCreated(UUID)
        case lifecycleInstallBarrierEntered(UUID)
        case lifecycleInstallBarrierReleased(UUID)
        case requestSubmitted(UUID)
        case interruptRequested(UUID)
        case cleanupRequested(UUID)
        case cleanupReportedRetired(UUID, Bool)
        case watchdogRetirement(UUID, Bool)
    }

    private let physical = ProcessBridgeChildController()
    private let lock = NSLock()
    private var storedEvents: [Event] = []
    private var generations: [UUID] = []
    private var holdNextInstallation = false
    private let childCreated = DispatchSemaphore(value: 0)
    private let allowLifecycleInstall = DispatchSemaphore(value: 0)
    private let watchdogDelay: TimeInterval

    init(watchdogDelay: TimeInterval = 22) { self.watchdogDelay = watchdogDelay }

    var isRunning: Bool { physical.isRunning }
    var events: [Event] { lock.lock(); defer { lock.unlock() }; return storedEvents }
    var launchedGenerations: [UUID] { lock.lock(); defer { lock.unlock() }; return generations }

    func holdNextLifecycleInstallation() {
        lock.lock(); holdNextInstallation = true; lock.unlock()
    }

    func waitForChildCreation(timeout: TimeInterval = 5) -> Bool {
        childCreated.wait(timeout: .now() + timeout) == .success
    }

    func releaseLifecycleInstallation() { allowLifecycleInstall.signal() }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        let started = try physical.start(configuration: configuration, generation: generation)
        record(.childCreated(started))
        lock.lock(); generations.append(started)
        let shouldHold = holdNextInstallation
        holdNextInstallation = false
        lock.unlock()

        // This generation-bound retirement remains live if the XCTest caller stops making progress.
        DispatchQueue.global(qos: .utility).asyncAfter(deadline: .now() + watchdogDelay) { [weak self] in
            guard let self else { return }
            let retired = self.physical.interruptAndWait(timeout: 3, generation: started)
            self.record(.watchdogRetirement(started, retired))
        }

        if shouldHold {
            record(.lifecycleInstallBarrierEntered(started))
            childCreated.signal()
            guard allowLifecycleInstall.wait(timeout: .now() + 5) == .success else {
                throw BridgeError.drainTimedOut
            }
            record(.lifecycleInstallBarrierReleased(started))
        }
        return started
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        try physical.writeRequest(request, generation: generation)
        record(.requestSubmitted(generation))
    }

    func readChunk(generation: UUID) throws -> Data { try physical.readChunk(generation: generation) }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        guard let generation else { return false }
        record(.interruptRequested(generation))
        return physical.interruptAndWait(timeout: timeout, generation: generation)
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        guard let generation else { return false }
        record(.cleanupRequested(generation))
        let retired = physical.cleanupAfterExit(generation: generation)
        record(.cleanupReportedRetired(generation, retired))
        return retired
    }

    private func record(_ event: Event) {
        lock.lock(); storedEvents.append(event); lock.unlock()
    }
}

final class BridgeProcessQualificationTests: XCTestCase {
    /// Python's standard-library alarm is an independent child-owned upper bound if the caller hangs.
    private let fixture = #"""
    import json, signal, sys, time
    signal.alarm(18)
    mode = sys.argv[1]
    if mode == "exit-after-delay":
        time.sleep(1)
        sys.exit(0)
    for line in sys.stdin:
        request = json.loads(line)
        if mode == "block":
            while True:
                time.sleep(1)
        if mode == "exit-after-request":
            sys.exit(0)
        operation = request["operation"]
        result = {"status": "OK", "operation": operation, "candidates": []}
        response = {"protocol_version": 1, "request_id": request["request_id"], "status": "OK", "result": result}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    """#

    private func configuration(_ mode: String) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", fixture, mode],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
    }

    private func waitUntil(_ predicate: () -> Bool, timeout: TimeInterval = 5) -> Bool {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if predicate() { return true }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return predicate()
    }

    private func retireExitedChild(_ controller: ForwardingProcessController, generation: UUID) -> Bool {
        let deadline = Date(timeIntervalSinceNow: 5)
        while Date() < deadline {
            if controller.cleanupAfterExit(generation: generation) { return true }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return false
    }

    func testStartupStopOverlapBetweenPhysicalChildCreationAndLifecycleInstallation() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        controller.holdNextLifecycleInstallation()
        let startupConfiguration = configuration("idle")
        let started = expectation(description: "startup call unwinds after stop retires the pending child")
        DispatchQueue.global().async {
            defer { started.fulfill() }
            do {
                try bridge.start(configuration: startupConfiguration)
                XCTFail("Startup must not install a generation retired while lifecycle installation was held.")
            } catch { }
        }

        XCTAssertTrue(controller.waitForChildCreation(), "Underlying ProcessBridgeChildController.start created the child before the barrier.")
        let actualGeneration = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertEqual(controller.events.first, .childCreated(actualGeneration))
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierEntered(actualGeneration)))

        // PythonBridge owns an uninstalled generation here; stop forwards retirement for that exact generation.
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertTrue(controller.events.contains(.interruptRequested(actualGeneration)))
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(actualGeneration, true)))
        controller.releaseLifecycleInstallation()
        wait(for: [started], timeout: 5)
        XCTAssertFalse(controller.isRunning)
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierReleased(actualGeneration)))
        XCTAssertEqual(controller.launchedGenerations.count, 1)
    }

    func testBlockedChildIOIsInterruptedAndSearchCallerUnwinds() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.1, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        try bridge.start(configuration: configuration("block"))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        let finished = expectation(description: "blocked read caller unwinds after physical child interruption")
        DispatchQueue.global().async {
            defer { finished.fulfill() }
            do {
                _ = try bridge.search(query: "blocked", topK: 1)
                XCTFail("The blocked child exchange must unwind with an error after interruption.")
            } catch { }
        }
        XCTAssertTrue(waitUntil { controller.events.contains(.requestSubmitted(generation)) })
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        wait(for: [finished], timeout: 5)
        XCTAssertTrue(controller.events.contains(.interruptRequested(generation)))
        XCTAssertFalse(controller.isRunning)
    }

    func testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        try bridge.start(configuration: configuration("exit-after-request"))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertThrowsError(try bridge.search(query: "exit", topK: 1))
        XCTAssertTrue(waitUntil { !controller.isRunning }, "Direct observation: the physical Process is no longer running.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation), "Controller reported exact-generation resource retirement after observed exit.")
        XCTAssertFalse(controller.isRunning)
        XCTAssertEqual(controller.events.filter {
            if case let .requestSubmitted(id) = $0 { return id == generation }
            return false
        }.count, 1)
        XCTAssertEqual(bridge.stop(), .stopped)
    }

    func testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        try bridge.start(configuration: configuration("exit-after-delay"))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertTrue(waitUntil { !controller.isRunning })
        let wrongGeneration = UUID()
        XCTAssertFalse(controller.cleanupAfterExit(generation: wrongGeneration), "Direct result: wrong-generation cleanup was rejected.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation), "Controller reported matching-generation process and pipe retirement.")
        let cleanupResults = controller.events.compactMap { event -> (UUID, Bool)? in
            guard case let .cleanupReportedRetired(id, retired) = event else { return nil }
            return (id, retired)
        }
        XCTAssertTrue(cleanupResults.contains { $0.0 == wrongGeneration && !$0.1 })
        XCTAssertTrue(cleanupResults.contains { $0.0 == generation && $0.1 })
        XCTAssertEqual(bridge.stop(), .stopped)
    }

    @MainActor
    func testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        var model: DiscoveryModel? = DiscoveryModel(bridge: bridge)
        XCTAssertNotNil(model)
        try bridge.start(configuration: configuration("idle"))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        // Actual ARC release invokes DiscoveryModel.deinit; stop/retirement calls are observed on the forwarded controller.
        model = nil
        XCTAssertTrue(waitUntil { controller.events.contains(.interruptRequested(generation)) })
        XCTAssertFalse(controller.isRunning)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
    }

    func testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch() throws {
        let controller = ForwardingProcessController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop() }
        try bridge.start(configuration: configuration("respond"))
        let first = try XCTUnwrap(controller.launchedGenerations.first)
        _ = try bridge.search(query: "first", topK: 1)
        try bridge.start(configuration: configuration("respond-changed"))
        let generations = controller.launchedGenerations
        XCTAssertEqual(generations.count, 2)
        let second = generations[1]
        let events = controller.events
        let interruptionIndex = try XCTUnwrap(events.firstIndex(of: .interruptRequested(first)))
        let retirementIndex = try XCTUnwrap(events.firstIndex(of: .cleanupReportedRetired(first, true)))
        let secondCreationIndex = try XCTUnwrap(events.firstIndex(of: .childCreated(second)))
        XCTAssertLessThan(interruptionIndex, retirementIndex)
        XCTAssertLessThan(retirementIndex, secondCreationIndex,
                          "Observed ordering: prior generation retirement was reported before the next child creation.")
        XCTAssertTrue(controller.isRunning)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(controller.isRunning)
    }
}
