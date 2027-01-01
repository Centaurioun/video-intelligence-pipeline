import Foundation
import XCTest
@testable import VIPDesktop

final class BridgeTransitionReconciliationTests: XCTestCase {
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
        XCTAssertEqual(controller.writeCount, 1)
        XCTAssertEqual(controller.interruptCount, 1)
        XCTAssertEqual(controller.cleanupCount, 1)
        assertStandaloneExchangesThrowNotRunning(bridge)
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

        XCTAssertEqual(controller.writeCount, 7)
        XCTAssertEqual(controller.startCount, 1)
        XCTAssertEqual(controller.interruptCount, 0)
        XCTAssertEqual(controller.cleanupCount, 0)
        XCTAssertTrue(controller.isRunning)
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

    func testStaleReadAfterSubmissionIsUncertainEvenIfChildIsRunning() throws {
        try assertCorruptErrorQuarantinesChild(
            configure: { $0.setNextReadError(BridgeError.staleOperation) },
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
        XCTAssertEqual(controller.writeCount, 0)
        assertStandaloneExchangesThrowNotRunning(bridge)
    }
}

private func mockBridgeResultPayload(for operation: String) -> [String: Any] {
    switch operation {
    case "library":
        return ["status": "OK", "operation": "library", "sources": [Any](), "total": 0, "offset": 0]
    case "library_list":
        return ["status": "OK", "libraries": [Any]()]
    case "library_status":
        return ["status": "OK", "library_id": "lib-1", "coverage": "UNPUBLISHED", "state": "IDLE",
                "completed": 0, "total": 0, "availability": "AVAILABLE"]
    case "library_search":
        return ["status": "OK", "generation": "gen-1", "hits": [Any]()]
    case "library_playback":
        return ["status": "OK", "source_path": "/fixture/source.mov", "relative_pts": 0,
                "timebase_num": 1, "timebase_den": 30]
    case "search_personal_local_library":
        return ["query_id": "query-budget", "snapshot_sha256": String(repeating: "a", count: 64),
                "query_sha256": querySHA256("sunset"), "compatibility_sha256": String(repeating: "b", count: 64),
                "hits": [Any]()]
    case "source_identity_playback":
        return ["status": "OK", "availability": "AVAILABLE", "source_locator": "/fixture/source.mov",
                "occurrence_id": "occ-1", "occurrence_identity_state": "VERIFIED", "custody_state": "PRESERVED",
                "source_revision_id": "rev-1", "playback_identity_continuity": "NOT_ESTABLISHED"]
    default:
        return ["status": "OK", "operation": operation, "candidates": [Any]()]
    }
}

final class MockBridgeChildController: BridgeChildController, @unchecked Sendable {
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
    private var writes = 0
    private var timeouts: [TimeInterval] = []
    private var unavailable: String?
    private var interrupts = 0
    private var cleanups = 0

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var recordedTimeouts: [TimeInterval] { lock.withLock { timeouts } }
    var writeCount: Int { lock.withLock { writes } }
    var startCount: Int { lock.lock(); defer { lock.unlock() }; return starts }
    var interruptCount: Int { lock.lock(); defer { lock.unlock() }; return interrupts }
    var cleanupCount: Int { lock.lock(); defer { lock.unlock() }; return cleanups }

    func setNextResponseRequestID(_ requestID: String?) {
        lock.lock(); nextResponseRequestID = requestID; lock.unlock()
    }

    func setNextReadError(_ error: Error?) {
        lock.lock(); nextReadError = error; lock.unlock()
    }

    func setNextUnavailable(_ code: String) {
        lock.withLock { unavailable = code }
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
        writes += 1
        let result = unavailable.map { ["status": "UNAVAILABLE", "error_code": $0] as [String: Any] }
            ?? mockBridgeResultPayload(for: operation)
        let envelope: [String: Any] = [
            "protocol_version": 1,
            "request_id": responseID,
            "status": unavailable == nil ? "OK" : "UNAVAILABLE",
            "result": result,
        ]
        unavailable = nil
        var bytes = try JSONSerialization.data(withJSONObject: envelope)
        bytes.append(0x0a)
        pendingResponse = bytes
    }

    func readChunk(generation: UUID) throws -> Data {
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        lock.lock()
        guard running, activeGeneration == generation else { lock.unlock(); throw BridgeError.notRunning }
        if let deadline {
            let now = DispatchTime.now().uptimeNanoseconds
            timeouts.append(Double(max(now, deadline.uptimeNanoseconds) - now) / 1_000_000_000)
        }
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
        guard let generation, generation == activeGeneration, exitOnInterrupt else { return false }
        running = false
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        cleanups += 1
        guard let generation, generation == activeGeneration, !running else { return false }
        activeGeneration = nil
        return true
    }
}
