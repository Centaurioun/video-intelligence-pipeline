import Foundation
import XCTest
import Darwin
import CryptoKit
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
                          invocationID: String? = nil, errorType: String? = nil, result: String? = nil) {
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
            "invocation_id": invocationID as Any? ?? NSNull(), "error_type": errorType as Any? ?? NSNull(),
            "request_id_consumption": "NOT_OBSERVED",
            "forwarding_read_entry": readEntry, "forwarding_read_return": readReturn,
            "forwarding_read_interruption": readInterruption, "forwarding_retirement": retirement,
        ])
    }

    /// Test-owned causal join: production BridgeError intentionally carries no request ID.
    func recordJoinedError(invocationID: String, generation: UUID, requestID: String, errorType: String) {
        append(to: controllerFile, record: [
            "kind": "invocation_error_outcome", "invocation_id": invocationID,
            "generation": generation.uuidString, "request_id": requestID,
            "error_type": errorType, "result": "returned_to_same_invocation",
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
            "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
            "forwarding_retirement": "NOT_OBSERVED",
        ])
    }

    func recordInvocationStarted(invocationID: String, generation: UUID) {
        recordController("invocation_started", generation: generation, invocationID: invocationID,
                         result: "search_call_entered")
    }

    func recordTransportTiming(generation: UUID, requestID: String, startedAt: UInt64,
                               completedAt: UInt64, childAlive: Bool) {
        append(to: controllerFile, record: [
            "kind": "transport_response_timing",
            "generation": generation.uuidString,
            "request_id": requestID,
            "monotonic_clock": "DispatchTime.uptimeNanoseconds",
            "monotonic_started_ns": Int64(startedAt),
            "monotonic_completed_ns": Int64(completedAt),
            "elapsed_milliseconds": Double(completedAt - startedAt) / 1_000_000,
            "child_alive_after_decode": childAlive,
        ])
    }

    func recordPIDComparison(firstGeneration: UUID, firstPID: Int, secondGeneration: UUID,
                             secondPID: Int, inequality: String) {
        append(to: controllerFile, record: [
            "kind": "generation_pid_comparison", "first_generation": firstGeneration.uuidString,
            "first_pid": firstPID, "second_generation": secondGeneration.uuidString,
            "second_pid": secondPID, "pid_inequality": inequality,
            "child_readiness": "NOT_OBSERVED", "child_pid": "NOT_OBSERVED",
            "request_id_consumption": "NOT_OBSERVED", "forwarding_read_entry": "NOT_OBSERVED",
            "forwarding_read_return": "NOT_OBSERVED", "forwarding_read_interruption": "NOT_OBSERVED",
            "forwarding_retirement": "NOT_OBSERVED",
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
        _ = try? handle.seekToEnd()
        _ = try? handle.write(contentsOf: data + Data([0x0a]))
        try? FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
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
    private let maximumLaunchAttempts: Int
    private var holdNextInstallation = false
    private let childCreated = DispatchSemaphore(value: 0)
    private let allowLifecycleInstall = DispatchSemaphore(value: 0)
    private let evidence: QualificationEvidence
    private let testIdentity: String

    init(evidence: QualificationEvidence, testIdentity: String, maximumLaunchAttempts: Int = 1) {
        self.evidence = evidence
        self.testIdentity = testIdentity
        self.maximumLaunchAttempts = maximumLaunchAttempts
    }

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
        let launchNumber = launchAttempts
        let withinCaseBudget = launchAttempts <= maximumLaunchAttempts
        lock.unlock()
        evidence.recordController("launch_guard_checked", generation: generation,
                                  result: withinCaseBudget ? "allowed" : "denied")
        guard withinCaseBudget else { throw BridgeError.lifecycleUnresolved }
        if launchNumber > 1 {
            lock.lock()
            let previousGeneration = generations.last
            let previousRetired = previousGeneration.map { previous in
                storedEvents.contains(.cleanupReportedRetired(previous, true))
            } ?? false
            lock.unlock()
            guard previousRetired else {
                throw BridgeError.lifecycleUnresolved
            }
        }
        guard try PhysicalFixtureAdmission.consume(testIdentity: testIdentity, launchCount: launchNumber) else {
            throw BridgeError.lifecycleUnresolved
        }

        // Echo the bridge-assigned generation from the child so PID records are attributed directly.
        let childConfiguration = BridgeLaunchConfiguration(
            executable: configuration.executable,
            arguments: configuration.arguments + [generation.uuidString],
            environment: configuration.environment
        )
        let started = try physical.start(configuration: childConfiguration, generation: generation)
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
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        record(.readEntered(generation), evidenceKind: "read_entered")
        do {
            let chunk = try physical.readChunk(generation: generation, deadline: deadline)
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

/// A physical start is possible only with a matching, one-use reservation in a private run directory.
/// Reservation fields are supplied by the qualification controller after it hashes the built test bundle.
private enum PhysicalFixtureAdmission {
    private struct Reservation: Decodable {
        let test_identity: String
        let candidate_sha: String
        let test_bundle_sha256: String
        let run_id: String
        let launch_count: Int
    }

    static func consume(testIdentity: String, launchCount: Int) throws -> Bool {
        guard let reservationURL = try matchingReservation(testIdentity: testIdentity, launchCount: launchCount) else { return false }
        let consumedURL = reservationURL.deletingLastPathComponent().appendingPathComponent("consumed-\(launchCount).json")
        guard !FileManager.default.fileExists(atPath: consumedURL.path) else { return false }
        try FileManager.default.moveItem(at: reservationURL, to: consumedURL)
        return true
    }

    static func isAdmitted(testIdentity: String, launchCount: Int) -> Bool {
        guard let reservation = try? matchingReservation(testIdentity: testIdentity, launchCount: launchCount),
              !FileManager.default.fileExists(atPath: reservation.deletingLastPathComponent().appendingPathComponent("consumed-\(launchCount).json").path) else {
            return false
        }
        return true
    }

    private static func matchingReservation(testIdentity: String, launchCount: Int) throws -> URL? {
        let environment = ProcessInfo.processInfo.environment
        guard let runDirectory = environment["VIP_C03_RUN_DIRECTORY"],
              let candidateSHA = environment["VIP_C03_CANDIDATE_SHA"],
              let bundlePath = environment["VIP_C03_TEST_BUNDLE"],
              let runID = environment["VIP_C03_RUN_ID"],
              !runID.isEmpty else { return nil }
        let directory = URL(fileURLWithPath: runDirectory, isDirectory: true)
        let mode = (try? FileManager.default.attributesOfItem(atPath: directory.path)[.posixPermissions] as? NSNumber)?.intValue
        guard mode.map({ $0 & 0o777 }) == 0o700 else { return nil }
        let bundle = URL(fileURLWithPath: bundlePath)
        let bundleBytes = try Data(contentsOf: bundle)
        let bundleDigest = SHA256.hash(data: bundleBytes).map { String(format: "%02x", $0) }.joined()
        let reservationURL = directory.appendingPathComponent("advance-reservation-\(launchCount).json")
        let reservationAttributes = try? FileManager.default.attributesOfItem(atPath: reservationURL.path)
        let reservationMode = (reservationAttributes?[.posixPermissions] as? NSNumber)?.intValue
        guard FileManager.default.fileExists(atPath: reservationURL.path),
              reservationMode.map({ $0 & 0o777 }) == 0o600,
              reservationAttributes?[.type] as? FileAttributeType == .typeRegular,
              !FileManager.default.fileExists(atPath: directory.appendingPathComponent("consumed-\(launchCount).json").path) else { return nil }
        let data = try Data(contentsOf: reservationURL)
        let reservation = try JSONDecoder().decode(Reservation.self, from: data)
        guard reservation.test_identity == testIdentity,
              reservation.candidate_sha == candidateSHA,
              reservation.test_bundle_sha256 == bundleDigest,
              reservation.run_id == runID,
              reservation.launch_count == launchCount else { return nil }
        return reservationURL
    }
}

final class BridgeProcessQualificationTests: XCTestCase {
    // Per-test guards allow one physical start, or two for restart. The seven-start total
    // across six independently invoked XCTest cases is enforced by the external controller.
    private static let fixtureLease = DispatchSemaphore(value: 1)

    func testPhysicalFixtureAdmissionDefaultsClosed() {
        XCTAssertFalse(PhysicalFixtureAdmission.isAdmitted(
            testIdentity: "unreserved-test", launchCount: 1
        ))
    }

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
    generation = sys.argv[3]
    record("ready", pid=os.getpid(), generation=generation)
    if mode == "exit-after-delay":
        time.sleep(1)
        sys.exit(0)
    for line in sys.stdin:
        request = json.loads(line)
        record("request_consumed", pid=os.getpid(), generation=generation, request_id=request.get("request_id"))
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
        record("response_flushed", pid=os.getpid(), generation=generation,
               request_id=request.get("request_id"))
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

    private func waitForSubmittedRequestID(_ controller: ForwardingProcessController, generation: UUID,
                                           timeout: TimeInterval = 5) -> String? {
        let deadline = Date(timeIntervalSinceNow: timeout)
        while Date() < deadline {
            if let requestID = controller.events.compactMap({ event -> String? in
                if case let .requestSubmitted(id, value) = event, id == generation { return value }
                return nil
            }).first { return requestID }
            Thread.sleep(forTimeInterval: 0.01)
        }
        return controller.events.compactMap { event -> String? in
            if case let .requestSubmitted(id, value) = event, id == generation { return value }
            return nil
        }.first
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
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function)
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
        XCTAssertLessThanOrEqual(controller.attempts, 1)
        XCTAssertTrue(evidence.childEvidence().contains { $0["event"] as? String == "ready" && $0["child_readiness"] as? String == "OBSERVED" && $0["child_pid"] is Int })
    }

    func testBlockedChildIOIsInterruptedAndSearchCallerUnwinds() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function)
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
        let submittedRequestID = try XCTUnwrap(waitForSubmittedRequestID(controller, generation: generation))
        XCTAssertNotEqual(submittedRequestID, "NOT_OBSERVED")
        XCTAssertTrue(waitUntil {
            evidence.childEvidence().contains {
                $0["event"] as? String == "request_consumed" &&
                $0["generation"] as? String == generation.uuidString &&
                $0["request_id"] as? String == submittedRequestID
            }
        }, "Child-authored consumption must match the submitted generation and request before stop.")
        XCTAssertTrue(controller.events.contains(.readEntered(generation)), "Controller entered its blocking read before stop.")
        XCTAssertTrue(evidence.controllerEvidence().contains {
            $0["kind"] as? String == "read_entered" && $0["generation"] as? String == generation.uuidString
        })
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
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testChildExitAfterRequestSubmissionIsObservedAndExactGenerationCanBeCleaned() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("exit-after-request", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        let invocationID = UUID().uuidString
        evidence.recordInvocationStarted(invocationID: invocationID, generation: generation)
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
        let consumedRecords = evidence.childEvidence().filter {
            $0["event"] as? String == "request_consumed" &&
            $0["generation"] as? String == generation.uuidString &&
            $0["request_id"] as? String == submitted
        }
        XCTAssertEqual(consumedRecords.count, 1)
        evidence.recordJoinedError(invocationID: invocationID, generation: generation, requestID: submitted,
                                   errorType: "BridgeError.transportUncertain")
        let joinedOutcomes = evidence.controllerEvidence().filter { $0["kind"] as? String == "invocation_error_outcome" }
        let invocationStarts = evidence.controllerEvidence().filter { $0["kind"] as? String == "invocation_started" }
        XCTAssertEqual(invocationStarts.count, 1)
        XCTAssertEqual(invocationStarts.first?["invocation_id"] as? String, invocationID)
        XCTAssertEqual(invocationStarts.first?["generation"] as? String, generation.uuidString)
        XCTAssertEqual(joinedOutcomes.count, 1)
        XCTAssertEqual(joinedOutcomes.first?["invocation_id"] as? String, invocationID)
        XCTAssertEqual(joinedOutcomes.first?["generation"] as? String, generation.uuidString)
        XCTAssertEqual(joinedOutcomes.first?["request_id"] as? String, submitted)
        XCTAssertEqual(joinedOutcomes.first?["error_type"] as? String, "BridgeError.transportUncertain")
        XCTAssertEqual(joinedOutcomes.first?["result"] as? String, "returned_to_same_invocation")
        XCTAssertEqual(controller.events.filter { if case let .requestSubmitted(id, _) = $0 { return id == generation }; return false }.count, 1)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testWrongGenerationCleanupIsRejectedAndMatchingGenerationRetiresExitedChild() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function)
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
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    @MainActor
    func testDiscoveryModelDeinitInvokesBridgeShutdownAndRetiresItsChild() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function)
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        var model: DiscoveryModel? = DiscoveryModel(bridge: bridge)
        weak let weakModel = model
        XCTAssertNotNil(model)
        try bridge.start(configuration: configuration("idle", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        guard waitUntil({
            evidence.childEvidence().contains {
                $0["event"] as? String == "ready" &&
                $0["generation"] as? String == generation.uuidString &&
                $0["child_readiness"] as? String == "OBSERVED"
            }
        }) else {
            XCTFail("Child-authored readiness must be established before model deinit.")
            throw BridgeError.notRunning
        }
        model = nil
        XCTAssertNil(weakModel, "Weak reference confirms DiscoveryModel was released before observing deinit shutdown.")
        XCTAssertTrue(waitUntil { controller.events.contains(.interruptRequested(generation)) })
        XCTAssertFalse(controller.isRunning)
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertLessThanOrEqual(controller.attempts, 1)
    }

    func testRestartWaitsForReportedPriorGenerationRetirementBeforeSecondLaunch() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching first-launch reservation.") }
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(evidence: evidence, testIdentity: #function, maximumLaunchAttempts: 2)
        let bridge = PythonBridge(controller: controller, operationTimeout: 3, childExitTimeout: 3)
        defer { _ = bridge.stop(); assertEvidenceIsRestricted(evidence) }
        try bridge.start(configuration: configuration("respond", evidence: evidence))
        let first = try XCTUnwrap(controller.launchedGenerations.first)
        let firstResponse = try bridge.search(query: "first", topK: 1)
        let firstRequestID = try XCTUnwrap(waitForSubmittedRequestID(controller, generation: first))
        guard !firstResponse.isEmpty,
              controller.isRunning,
              evidence.childEvidence().contains(where: {
                  $0["event"] as? String == "response_flushed" &&
                  $0["generation"] as? String == first.uuidString &&
                  $0["request_id"] as? String == firstRequestID
              }) else {
            XCTFail("Generation A must flush a successful response and remain alive before replacement admission.")
            throw BridgeError.notRunning
        }
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 2) else {
            XCTFail("Generation B requires its own one-use advance reservation after Generation A predicates pass.")
            throw BridgeError.lifecycleUnresolved
        }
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
        let readyRecords = evidence.childEvidence().filter { $0["event"] as? String == "ready" }
        XCTAssertEqual(readyRecords.count, 2)
        let firstReady = try XCTUnwrap(readyRecords.first { $0["generation"] as? String == first.uuidString })
        let secondReady = try XCTUnwrap(readyRecords.first { $0["generation"] as? String == second.uuidString })
        let firstPID = try XCTUnwrap(firstReady["pid"] as? Int)
        let secondPID = try XCTUnwrap(secondReady["pid"] as? Int)
        XCTAssertGreaterThan(firstPID, 0)
        XCTAssertGreaterThan(secondPID, 0)
        XCTAssertNotEqual(first, second, "PID observations are attributed to distinct generation IDs.")
        let pidInequality = firstPID == secondPID ? "NOT_ESTABLISHED" : "OBSERVED"
        evidence.recordPIDComparison(firstGeneration: first, firstPID: firstPID,
                                     secondGeneration: second, secondPID: secondPID,
                                     inequality: pidInequality)
        if pidInequality == "OBSERVED" {
            XCTAssertNotEqual(firstPID, secondPID)
        }
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(controller.isRunning)
        XCTAssertLessThanOrEqual(controller.attempts, 2)
    }

    func testPhysicalTransportReturnsFlushedResponseBeforeLiveChildExit() throws {
        guard PhysicalFixtureAdmission.isAdmitted(testIdentity: #function, launchCount: 1) else { throw XCTSkip("No matching one-use physical fixture reservation.") }
        guard acquireFixtureLease() else { throw XCTSkip("Single-child lease unavailable.") }
        defer { Self.fixtureLease.signal() }
        let evidence = try evidence()
        let controller = ForwardingProcessController(
            evidence: evidence, testIdentity: #function
        )
        let bridge = PythonBridge(controller: controller, operationTimeout: 1, childExitTimeout: 3)
        var retirementConfirmed = false
        defer {
            if !retirementConfirmed { _ = bridge.stop() }
            assertEvidenceIsRestricted(evidence)
        }
        try bridge.start(configuration: configuration("respond", evidence: evidence))
        let generation = try XCTUnwrap(controller.launchedGenerations.first)
        guard waitUntil({
            evidence.childEvidence().contains {
                $0["event"] as? String == "ready" &&
                $0["generation"] as? String == generation.uuidString &&
                $0["child_readiness"] as? String == "OBSERVED"
            }
        }) else {
            XCTFail("The fixture must author readiness before the exchange starts.")
            throw BridgeError.notRunning
        }
        let started = DispatchTime.now().uptimeNanoseconds
        let data = try bridge.search(query: "transport regression", topK: 1)
        let completed = DispatchTime.now().uptimeNanoseconds
        let elapsed = Double(completed - started) / 1_000_000
        let requestID = try XCTUnwrap(waitForSubmittedRequestID(controller, generation: generation))
        let childAlive = controller.isRunning
        evidence.recordTransportTiming(generation: generation, requestID: requestID,
                                       startedAt: started, completedAt: completed, childAlive: childAlive)
        let responseEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
        XCTAssertEqual(responseEnvelope.protocol_version, 1)
        XCTAssertEqual(responseEnvelope.request_id, requestID)
        XCTAssertEqual(responseEnvelope.status, "OK")
        try BridgeResponseContract.validate(responseEnvelope, operation: .search)
        XCTAssertFalse(data.isEmpty)
        XCTAssertTrue(evidence.childEvidence().contains {
            $0["event"] as? String == "response_flushed" &&
            $0["generation"] as? String == generation.uuidString &&
            $0["request_id"] as? String == requestID
        }, "The child-authored flush must match this exact generation and request.")
        XCTAssertLessThan(elapsed, 1_000, "A flushed complete response must return while the child remains alive.")
        XCTAssertTrue(childAlive, "The child must still be alive immediately after response decoding.")
        let shutdown = bridge.stop()
        XCTAssertEqual(shutdown, .stopped)
        retirementConfirmed = shutdown == .stopped
        XCTAssertTrue(controller.events.contains(.cleanupReportedRetired(generation, true)))
        XCTAssertFalse(controller.isRunning)
    }

    func testStalledChildStdoutTimesOutQuarantinesAndAllowsRecovery() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }

        let stalledScript = #"""
        import signal, sys, time
        signal.alarm(10)
        for _ in sys.stdin:
            while True:
                time.sleep(1)
        """#
        let healthyScript = #"""
        import json, signal, sys
        signal.alarm(10)
        for line in sys.stdin:
            request = json.loads(line)
            response = {
                "protocol_version": 1,
                "request_id": request["request_id"],
                "status": "OK",
                "result": {"status": "OK", "operation": request["operation"], "candidates": []},
            }
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        """#

        let controller = ProcessBridgeChildController()
        let operationTimeout: TimeInterval = 0.25
        let bridge = PythonBridge(controller: controller, operationTimeout: operationTimeout, childExitTimeout: 3)
        defer { _ = bridge.stop() }

        let stalledConfig = BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", stalledScript],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
        try bridge.start(configuration: stalledConfig)

        let started = DispatchTime.now().uptimeNanoseconds
        XCTAssertThrowsError(try bridge.search(query: "stalled", topK: 1)) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout transportUncertain error, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        let elapsedSeconds = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000_000
        XCTAssertLessThan(elapsedSeconds, operationTimeout + 1.0)
        XCTAssertFalse(controller.isRunning, "Quarantine recovery must terminate and retire the stalled child.")

        let healthyConfig = BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", healthyScript],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
        try bridge.start(configuration: healthyConfig)
        let recovered = try bridge.search(query: "recovered", topK: 1)
        XCTAssertFalse(recovered.isEmpty)
        XCTAssertEqual(bridge.stop(), .stopped)
    }

    func testInheritedPipeGrandchildDoesNotBlockInterruptAndWaitRetirement() throws {
        guard acquireFixtureLease() else { return }
        defer { Self.fixtureLease.signal() }

        let grandchildScript = #"""
        import signal, subprocess, sys, time
        signal.alarm(6)
        subprocess.Popen(
            ["/bin/sleep", "3"],
            stdout=sys.stdout,
            stderr=sys.stderr,
            start_new_session=True,
        )
        sys.stdout.write("READY\n")
        sys.stdout.flush()
        while True:
            time.sleep(1)
        """#

        let controller = ProcessBridgeChildController()
        let generation = UUID()
        let config = BridgeLaunchConfiguration(
            executable: "/usr/bin/python3",
            arguments: ["-u", "-c", grandchildScript],
            environment: ["PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"]
        )
        let started = try controller.start(configuration: config, generation: generation)
        defer { _ = controller.interruptAndWait(timeout: 2, generation: started) }

        let ready = try controller.readChunk(generation: started, deadline: .now() + 2)
        XCTAssertEqual(String(data: ready, encoding: .utf8), "READY\n")

        let readFinished = expectation(description: "blocked stdout read wakes when interruptAndWait cleans up")
        let readOutcome = LockedQualificationReadOutcome()
        DispatchQueue.global().async {
            defer { readFinished.fulfill() }
            do {
                let chunk = try controller.readChunk(generation: started, deadline: .now() + 5)
                readOutcome.record(.success(chunk))
            } catch {
                readOutcome.record(.failure(error))
            }
        }

        Thread.sleep(forTimeInterval: 0.05)
        let interruptStarted = DispatchTime.now().uptimeNanoseconds
        let retired = controller.interruptAndWait(timeout: 1.5, generation: started)
        let interruptElapsedSeconds = Double(DispatchTime.now().uptimeNanoseconds - interruptStarted) / 1_000_000_000

        XCTAssertTrue(retired, "interruptAndWait must retire session handles even while a grandchild holds pipes open.")
        XCTAssertLessThan(interruptElapsedSeconds, 1.5)
        XCTAssertFalse(controller.isRunning)

        wait(for: [readFinished], timeout: 1.0)
        switch readOutcome.value {
        case .success(let chunk):
            XCTAssertTrue(chunk.isEmpty, "Wakeup after child exit must return empty data rather than blocking on grandchild.")
        case .failure(BridgeError.staleOperation):
            break
        case .failure(let error):
            XCTFail("Expected empty wakeup or BridgeError.staleOperation, got \(error)")
        case .none:
            XCTFail("Expected blocked stdout read to record an outcome")
        }
    }
}

private final class LockedQualificationReadOutcome: @unchecked Sendable {
    private let lock = NSLock()
    private var storage: Result<Data, Error>?
    var value: Result<Data, Error>? { lock.lock(); defer { lock.unlock() }; return storage }
    func record(_ result: Result<Data, Error>) { lock.lock(); storage = result; lock.unlock() }
}
