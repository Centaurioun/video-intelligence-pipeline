import Foundation
import XCTest
import Darwin
@testable import VIPDesktop

/// File evidence records only externally observed wrapper/fixture facts. Private pipe
/// closure and an OS-level process exit notification remain NOT_OBSERVED here.
private final class QualificationEvidence: @unchecked Sendable {
    let directory: URL
    let childFile: URL
    let controllerFile: URL
    private let lock = NSLock()

    init() throws {
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("vip-bridge-qualification-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
        childFile = directory.appendingPathComponent("child.jsonl")
        controllerFile = directory.appendingPathComponent("controller.jsonl")
    }

    func recordController(_ kind: String, generation: UUID? = nil, requestID: String? = nil,
                          result: String? = nil) {
        var readEntry = "NOT_OBSERVED"
        var readReturn = "NOT_OBSERVED"
        var readInterruption = "NOT_OBSERVED"
        var retirement = "NOT_OBSERVED"
        if kind == "read_entered" { readEntry = "OBSERVED" }
        if kind == "read_returned" { readReturn = result ?? "OBSERVED" }
        if kind == "read_interrupted" { readInterruption = result ?? "OBSERVED" }
        if kind == "cleanup_reported_retired" || kind == "interrupt_returned" { retirement = result ?? "NOT_OBSERVED" }
        append(to: controllerFile, record: [
            "kind": kind, "generation": generation?.uuidString as Any? ?? NSNull(),
            "request_id": requestID as Any? ?? NSNull(), "result": result as Any? ?? NSNull(),
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "request_id_consumption": kind == "request_submitted" ? (requestID ?? "NOT_OBSERVED") : "NOT_OBSERVED",
            "forwarding_read_entry": readEntry, "forwarding_read_return": readReturn,
            "forwarding_read_interruption": readInterruption, "forwarding_retirement": retirement,
        ])
    }

    func childEvidence() -> [[String: Any]] {
        (try? String(contentsOf: childFile, encoding: .utf8))?.split(separator: "\n").compactMap {
            guard let data = String($0).data(using: .utf8),
                  let value = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return value
        } ?? []
    }

    func controllerEvidence() -> [[String: Any]] {
        (try? String(contentsOf: controllerFile, encoding: .utf8))?.split(separator: "\n").compactMap {
            guard let data = String($0).data(using: .utf8),
                  let value = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
            return value
        } ?? []
    }

    private func append(to url: URL, record: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: record, options: [.sortedKeys]) else { return }
        lock.lock(); defer { lock.unlock() }
        if !FileManager.default.fileExists(atPath: url.path) {
            _ = FileManager.default.createFile(atPath: url.path, contents: nil, attributes: [.posixPermissions: 0o600])
        }
        guard let handle = try? FileHandle(forWritingTo: url) else { return }
        defer { try? handle.close() }
        try? handle.seekToEnd()
        try? handle.write(contentsOf: data + Data([0x0a]))
        try? FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
    }
}

private final class QualificationLaunchBudget: @unchecked Sendable {
    static let shared = QualificationLaunchBudget()
    static let maximum = 7
    private let lock = NSLock()
    private var attempts = 0

    func consumeAttempt() -> Bool {
        lock.lock(); defer { lock.unlock() }
        attempts += 1
        return attempts <= Self.maximum
    }
}

/// Direct observations are child-authored readiness/PID/request records, controller call
/// records, Process.isRunning and the search caller unwinding. Pipe closure itself is
/// NOT_OBSERVED through this API.
private final class ForwardingProcessController: BridgeChildController, @unchecked Sendable {
    enum Event: Equatable {
        case childCreated(UUID)
        case lifecycleInstallBarrierEntered(UUID)
        case lifecycleInstallBarrierReleased(UUID)
        case requestSubmitted(UUID, String)
        case readEntered(UUID)
        case readReturned(UUID)
        case readInterrupted(UUID, String)
        case interruptRequested(UUID)
        case cleanupRequested(UUID)
        case cleanupReportedRetired(UUID, Bool)
    }

    private let physical = ProcessBridgeChildController()
    private let lock = NSLock()
    private var storedEvents: [Event] = []
    private var generations: [UUID] = []
    private var launchAttempts = 0
    private var holdNextInstallation = false
    private let childCreated = DispatchSemaphore(value: 0)
    private let allowLifecycleInstall = DispatchSemaphore(value: 0)
    private let evidence: QualificationEvidence

    init(evidence: QualificationEvidence) { self.evidence = evidence }

    var isRunning: Bool { physical.isRunning }
    var events: [Event] { lock.lock(); defer { lock.unlock() }; return storedEvents }
    var launchedGenerations: [UUID] { lock.lock(); defer { lock.unlock() }; return generations }
    var attempts: Int { lock.lock(); defer { lock.unlock() }; return launchAttempts }

    func holdNextLifecycleInstallation() {
        lock.lock(); holdNextInstallation = true; lock.unlock()
    }

    func waitForChildCreation(timeout: TimeInterval = 5) -> Bool {
        childCreated.wait(timeout: .now() + timeout) == .success
    }

    func releaseLifecycleInstallation() { allowLifecycleInstall.signal() }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock()
        launchAttempts += 1
        let withinControllerBudget = launchAttempts <= QualificationLaunchBudget.maximum
        lock.unlock()
        guard withinControllerBudget,
              QualificationLaunchBudget.shared.consumeAttempt() else { throw BridgeError.lifecycleUnresolved }

        let started = try physical.start(configuration: configuration, generation: generation)
        record(.childCreated(started), evidenceKind: "child_created")
        lock.lock(); generations.append(started)
        let shouldHold = holdNextInstallation
        holdNextInstallation = false
        lock.unlock()

        if shouldHold {
            record(.lifecycleInstallBarrierEntered(started), evidenceKind: "lifecycle_install_barrier_entered")
            childCreated.signal()
            guard allowLifecycleInstall.wait(timeout: .now() + 5) == .success else {
                throw BridgeError.drainTimedOut
            }
            record(.lifecycleInstallBarrierReleased(started), evidenceKind: "lifecycle_install_barrier_released")
        }
        return started
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        let object = try JSONSerialization.jsonObject(with: request) as? [String: Any]
        let requestID = object?["request_id"] as? String ?? "NOT_OBSERVED"
        try physical.writeRequest(request, generation: generation)
        record(.requestSubmitted(generation, requestID), evidenceKind: "request_submitted", requestID: requestID)
    }

    func readChunk(generation: UUID) throws -> Data {
        record(.readEntered(generation), evidenceKind: "read_entered")
        do {
            let chunk = try physical.readChunk(generation: generation)
            record(.readReturned(generation), evidenceKind: "read_returned", result: chunk.isEmpty ? "empty" : "data")
            return chunk
        } catch {
            record(.readInterrupted(generation, String(describing: error)), evidenceKind: "read_interrupted",
                   result: String(describing: error))
            throw error
        }
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        guard let generation else { return false }
        record(.interruptRequested(generation), evidenceKind: "interrupt_requested")
        let retired = physical.interruptAndWait(timeout: timeout, generation: generation)
        evidence.recordController("interrupt_returned", generation: generation, result: retired ? "true" : "false")
        return retired
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        guard let generation else { return false }
        record(.cleanupRequested(generation), evidenceKind: "cleanup_requested")
        let retired = physical.cleanupAfterExit(generation: generation)
        record(.cleanupReportedRetired(generation, retired), evidenceKind: "cleanup_reported_retired",
               result: retired ? "true" : "false")
        return retired
    }

    private func record(_ event: Event, evidenceKind: String, requestID: String? = nil, result: String? = nil) {
        lock.lock(); storedEvents.append(event); lock.unlock()
        let generation: UUID
        switch event {
        case .childCreated(let id), .lifecycleInstallBarrierEntered(let id), .lifecycleInstallBarrierReleased(let id),
             .requestSubmitted(let id, _), .readEntered(let id), .readReturned(let id), .readInterrupted(let id, _),
             .interruptRequested(let id), .cleanupRequested(let id), .cleanupReportedRetired(let id, _): generation = id
        }
        evidence.recordController(evidenceKind, generation: generation,
                                  requestID: requestID ?? { if case let .requestSubmitted(_, id) = event { return id }; return nil }(),
                                  result: result)
    }
}

final class BridgeProcessQualificationTests: XCTestCase {
    private static let fixtureLease = DispatchSemaphore(value: 1)

    /// Child-owned alarm bounds a fixture that remains alive if a caller stalls; it is not
    /// evidence that the bridge observed exit or retired any pipe resource.
    private let fixture = #"""
    import json, os, signal, sys, time
    signal.alarm(18)
    evidence_path = sys.argv[2]
    def record(event, **fields):
        payload = {"event": event, "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
                   "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
                   "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
                   "forwarding_retirement": "NOT_OBSERVED", **fields}
        if event == "ready":
            payload["child_readiness"] = "OBSERVED"
            payload["child_pid"] = fields.get("pid", "NOT_OBSERVED")
        if event == "request_consumed":
            payload["child_pid"] = fields.get("pid", "NOT_OBSERVED")
            payload["request_id_consumption"] = fields.get("request_id", "NOT_OBSERVED")
        fd = os.open(evidence_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, (json.dumps(payload, sort_keys=True) + "\n").encode())
        finally:
            os.close(fd)
    mode = sys.argv[1]
    record("ready", pid=os.getpid())
    if mode == "exit-after-delay":
        time.sleep(1)
        sys.exit(0)
    for line in sys.stdin:
        request = json.loads(line)
        record("request_consumed", pid=os.getpid(), request_id=request.get("request_id"))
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

    private func configuration(_ mode: String, evidence: QualificationEvidence) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", fixture, mode, evidence.childFile.path],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
    }

    private func evidence() throws -> QualificationEvidence { try QualificationEvidence() }

    private func acquireFixtureLease(file: StaticString = #filePath, line: UInt = #line) -> Bool {
        let acquired = Self.fixtureLease.wait(timeout: .now() + 5) == .success
        XCTAssertTrue(acquired, "Timed out waiting for the single-child fixture lease.", file: file, line: line)
        return acquired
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

    private func assertEvidenceIsRestricted(_ evidence: QualificationEvidence, file: StaticString = #filePath, line: UInt = #line) {
        let directoryMode = (try? FileManager.default.attributesOfItem(atPath: evidence.directory.path)[.posixPermissions] as? NSNumber)?.intValue
        XCTAssertEqual(directoryMode.map { $0 & 0o777 }, 0o700, file: file, line: line)
        for url in [evidence.childFile, evidence.controllerFile] where FileManager.default.fileExists(atPath: url.path) {
            let mode = (try? FileManager.default.attributesOfItem(atPath: url.path)[.posixPermissions] as? NSNumber)?.intValue
            XCTAssertEqual(mode.map { $0 & 0o777 }, 0o600, file: file, line: line)
        }
    }

    func testStartupStopOverlapBetweenPhysicalChildCreationAndLifecycleInstallation() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { controller.releaseLifecycleInstallation(); _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        controller.holdNextLifecycleInstallation()
        let startupConfiguration = configuration("idle", evidence: evidence)
        let started = expectation(description: "startup rejects installation and retires its pending generation")
        DispatchQueue.global().async {
            defer { started.fulfill() }
            do {
                try bridge.start(configuration: startupConfiguration)
                XCTFail("Startup must reject installing after stop intent was recorded.")
            } catch { }
        }

        XCTAssertTrue(controller.waitForChildCreation(), "Physical child creation precedes the held lifecycle-install barrier.")
        let actualGeneration = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierEntered(actualGeneration)))
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "A concurrent stop records intent but cannot retire a startup-owned pending generation.")
        XCTAssertFalse(controller.events.contains(.interruptRequested(actualGeneration)))
        XCTAssertFalse(controller.events.contains(.cleanupReportedRetired(actualGeneration, true)))

        controller.releaseLifecycleInstallation()
        wait(for: [started], timeout: 5)
        XCTAssertTrue(waitUntil { controller.events.contains(.cleanupReportedRetired(actualGeneration, true)) })
        XCTAssertTrue(controller.events.contains(.lifecycleInstallBarrierReleased(actualGeneration)))
        XCTAssertFalse(controller.isRunning)
        XCTAssertEqual(bridge.stop(), .stopped, "A confirmed later shutdown observes the startup owner's completed retirement.")
        XCTAssertEqual(controller.launchedGenerations.count, 1)
        XCTAssertLessThanOrEqual(controller.attempts, 7)
        XCTAssertTrue(evidence.childEvidence().contains { $0["event"] as? String == "ready" && $0["child_readiness"] as? String == "OBSERVED" && $0["child_pid"] is Int })
    }

    func testBlockedChildIOIsInterruptedAndSearchCallerUnwinds() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.1, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("block", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        let finished = expectation(description: "blocked read caller unwinds after interruption")
        DispatchQueue.global().async {
            defer { finished.fulfill() }
            do { _ = try bridge.search(query: "blocked", topK: 1); XCTFail("Blocked exchange must fail after interruption.") }
            catch { }
        }
        XCTAssertTrue(waitUntil { controller.events.contains { if case .requestSubmitted(generation, _) = $0 { return true }; return false } })
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        wait(for: [finished], timeout: 5)
        XCTAssertTrue(controller.events.contains(.interruptRequested(generation)))
        XCTAssertFalse(controller.isRunning)
        let events = controller.events
        XCTAssertTrue(events.contains(.readEntered(generation)))
        XCTAssertTrue(events.contains { if case .readReturned(generation) = $0 { return true }; return false } ||
                      events.contains { if case .readInterrupted(generation, _) = $0 { return true }; return false })
        XCTAssertTrue(events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertTrue(evidence.controllerEvidence().contains { $0["kind"] as? String == "interrupt_returned" })
        XCTAssertEqual(controller.attempts, 1)
    }

    func testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("exit-after-request", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        var observedError: BridgeError?
        do { _ = try bridge.search(query: "exit", topK: 1); XCTFail("Child exit after submit must fail the exchange.") }
        catch let error as BridgeError { observedError = error }
        catch { XCTFail("Expected typed BridgeError; received \(error).") }
        guard case .transportUncertain = observedError else { XCTFail("Expected typed transportUncertain, received \(String(describing: observedError))."); return }
        XCTAssertTrue(waitUntil { !controller.isRunning }, "Direct observation: Process.isRunning became false.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation), "Controller reports exact-generation resource retirement.")
        XCTAssertFalse(controller.isRunning)
        let submitted = try XCTUnwrap(controller.events.compactMap { event -> String? in
            if case let .requestSubmitted(id, requestID) = event, id == generation { return requestID }
            return nil
        }.first)
        XCTAssertNotEqual(submitted, "NOT_OBSERVED")
        XCTAssertTrue(evidence.childEvidence().contains { $0["event"] as? String == "request_consumed" && $0["request_id"] as? String == submitted })
        XCTAssertEqual(controller.events.filter { if case let .requestSubmitted(id, _) = $0 { return id == generation }; return false }.count, 1)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertEqual(controller.attempts, 1)
    }

    func testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("exit-after-delay", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        XCTAssertTrue(waitUntil { evidence.childEvidence().contains { $0["event"] as? String == "ready" } })
        let wrongGeneration = UUID()
        XCTAssertTrue(controller.isRunning, "The matching child is alive during the wrong-generation rejection.")
        XCTAssertFalse(controller.cleanupAfterExit(generation: wrongGeneration))
        XCTAssertTrue(controller.isRunning)
        XCTAssertTrue(waitUntil { !controller.isRunning }, "Matching child exits on its bounded fixture timer.")
        XCTAssertTrue(retireExitedChild(controller, generation: generation))
        XCTAssertFalse(controller.isRunning)
        XCTAssertNotEqual(generation, wrongGeneration)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(wrongGeneration, false)))
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertEqual(controller.attempts, 1)
    }

    @MainActor
    func testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        var model: DiscoveryModel? = DiscoveryModel(bridge: bridge)
        weak var weakModel = model
        XCTAssertNotNil(model)
        try bridge.start(configuration: configuration("idle", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        model = nil
        XCTAssertNil(weakModel, "Weak reference confirms DiscoveryModel was released before observing deinit shutdown.")
        XCTAssertTrue(waitUntil { controller.events.contains(.interruptRequested(generation)) })
        XCTAssertFalse(controller.isRunning)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertEqual(controller.attempts, 1)
    }

    func testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("respond", evidence: evidence))
        let first = try XCTUnwrap(controller.launchedGenerations.first)
        _ = try bridge.search(query: "first", topK: 1)
        try bridge.start(configuration: configuration("respond-changed", evidence: evidence))
        let generations = controller.launchedGenerations
        XCTAssertEqual(generations.count, 2)
        let second = generations[1]
        XCTAssertNotEqual(first, second, "Replacement starts a distinct generation.")
        let secondResponse = try bridge.search(query: "second", topK: 1)
        XCTAssertFalse(secondResponse.isEmpty, "Generation B completed a successful exchange.")
        let events = controller.events
        let interruptionIndex = try XCTUnwrap(events.firstIndex(of: .interruptRequested(first)))
        let retirementIndex = try XCTUnwrap(events.firstIndex(of: .cleanupReportedRetired(first, true)))
        let secondCreationIndex = try XCTUnwrap(events.firstIndex(of: .childCreated(second)))
        XCTAssertLessThan(interruptionIndex, retirementIndex)
        XCTAssertLessThan(retirementIndex, secondCreationIndex,
                          "Controller reported prior-generation retirement before second child creation.")
        XCTAssertTrue(controller.isRunning)
        let consumedIDs = Set(evidence.childEvidence().compactMap { $0["request_id"] as? String })
        let submittedIDs = Set(events.compactMap { event -> String? in
            if case let .requestSubmitted(_, requestID) = event { return requestID }
            return nil
        })
        XCTAssertEqual(submittedIDs.count, 2)
        XCTAssertEqual(consumedIDs.intersection(submittedIDs), submittedIDs)
        let readyPIDs = evidence.childEvidence().filter { $0["event"] as? String == "ready" }.compactMap { $0["pid"] as? Int }
        XCTAssertEqual(readyPIDs.count, 2)
        XCTAssertGreaterThan(readyPIDs[0], 0)
        XCTAssertGreaterThan(readyPIDs[1], 0)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(controller.isRunning)
        XCTAssertEqual(controller.attempts, 2)
    }
}
