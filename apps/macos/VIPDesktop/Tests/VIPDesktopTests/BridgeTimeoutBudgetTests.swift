import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

private final class TimeoutBudgetSpyController: BridgeChildController, @unchecked Sendable {
    struct RecordedRead {
        let generation: UUID
        let operation: String
        let remainingSeconds: TimeInterval
    }

    private let lock = NSLock()
    private var running = false
    private var config: BridgeLaunchConfiguration?
    private var activeGeneration: UUID?
    private var pendingResponse: Data?
    private var pendingOperation = ""
    private var delayQueue: [TimeInterval] = []
    private var reads: [RecordedRead] = []
    private var interruptions = 0

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var recordedReads: [RecordedRead] { lock.lock(); defer { lock.unlock() }; return reads }
    var interruptionCount: Int { lock.lock(); defer { lock.unlock() }; return interruptions }

    func enqueueDelays(_ delays: [TimeInterval]) {
        lock.lock()
        delayQueue.append(contentsOf: delays)
        lock.unlock()
    }

    func start(configuration: BridgeLaunchConfiguration, generation requestedGeneration: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        if running && config == configuration, let activeGeneration { return activeGeneration }
        config = configuration
        running = true
        activeGeneration = requestedGeneration
        return requestedGeneration
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        lock.lock(); defer { lock.unlock() }
        guard running, activeGeneration == generation else { throw BridgeError.notRunning }
        guard let object = try JSONSerialization.jsonObject(with: request) as? [String: Any],
              let requestID = object["request_id"] as? String,
              let operation = object["operation"] as? String else {
            throw BridgeError.invalidEnvelope
        }
        let arguments = object["arguments"] as? [String: Any] ?? [:]
        pendingOperation = operation
        pendingResponse = try Self.makeResponse(requestID: requestID, operation: operation, arguments: arguments)
    }

    func readChunk(generation: UUID) throws -> Data {
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        let now = DispatchTime.now().uptimeNanoseconds
        let remaining: TimeInterval = (deadline.map { $0.uptimeNanoseconds > now ? Double($0.uptimeNanoseconds - now) / 1_000_000_000 : 0 }) ?? 0
        let (delay, response) = try dequeueNextRead(generation: generation, remaining: remaining)

        if delay > 0 {
            let sleepDuration = deadline == nil ? delay : min(delay, remaining + 0.01)
            if sleepDuration > 0 {
                Thread.sleep(forTimeInterval: sleepDuration)
            }
            if let deadline, DispatchTime.now().uptimeNanoseconds >= deadline.uptimeNanoseconds {
                throw BridgeError.transportUncertain("pipe_read_timeout")
            }
        }
        return response
    }

    private func dequeueNextRead(generation: UUID, remaining: TimeInterval) throws -> (TimeInterval, Data) {
        lock.lock(); defer { lock.unlock() }
        guard running, activeGeneration == generation else { throw BridgeError.notRunning }
        reads.append(RecordedRead(generation: generation, operation: pendingOperation, remainingSeconds: remaining))
        let nextDelay = delayQueue.isEmpty ? 0 : delayQueue.removeFirst()
        guard let response = pendingResponse else { return (nextDelay, Data()) }
        pendingResponse = nil
        return (nextDelay, response)
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        interruptions += 1
        running = false
        activeGeneration = nil
        config = nil
        pendingResponse = nil
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool { true }

    private static func makeResponse(
        requestID: String,
        operation: String,
        arguments: [String: Any]
    ) throws -> Data {
        let result: [String: Any]
        switch operation {
        case "library_list":
            result = ["status": "OK", "libraries": []]
        case "library_search":
            result = ["status": "OK", "hits": []]
        case "search":
            result = ["status": "OK", "candidates": []]
        case "search_personal_local_library":
            let query = arguments["query"] as? String ?? ""
            let digest = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
            result = [
                "query_id": "query-budget-test",
                "snapshot_sha256": String(repeating: "a", count: 64),
                "query_sha256": digest,
                "compatibility_sha256": String(repeating: "b", count: 64),
                "hits": [],
            ]
        case "source_identity_playback":
            result = [
                "status": "OK",
                "availability": "AVAILABLE",
                "source_locator": "/fixture/source.mov",
                "occurrence_id": arguments["occurrence_id"] as? String ?? "occ-1",
                "occurrence_identity_state": "VERIFIED",
                "custody_state": "PRESERVED",
                "source_revision_id": arguments["source_revision_id"] as? String ?? "rev-1",
                "playback_identity_continuity": "NOT_ESTABLISHED",
            ]
        default:
            result = ["status": "OK"]
        }
        let envelope: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "status": "OK",
            "result": result,
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope, options: [.sortedKeys])
        data.append(0x0a)
        return data
    }
}

final class BridgeTimeoutBudgetTests: XCTestCase {
    private func testSettings(_ name: String = "budget") -> BridgeStartupSettings {
        BridgeStartupSettings(
            pythonPath: "/fake/\(name)",
            projectRoot: "/project/\(name)",
            manifestPath: "/manifest.json",
            indexRoot: "/index",
            developmentRuntimeOverride: true
        )
    }

    private func makeBridge(
        controller: TimeoutBudgetSpyController,
        operationTimeout: TimeInterval = PythonBridge.defaultOperationTimeout,
        startupTimeout: TimeInterval? = nil,
        slowOperationTimeout: TimeInterval? = nil
    ) -> PythonBridge {
        PythonBridge(
            controller: controller,
            operationTimeout: operationTimeout,
            startupTimeout: startupTimeout,
            slowOperationTimeout: slowOperationTimeout,
            childExitTimeout: 3,
            parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/test-workspace"] }
        )
    }

    func testDefaultTimeoutBudgetsApplyPerGenerationAndPerOperation() throws {
        let controller = TimeoutBudgetSpyController()
        let bridge = makeBridge(controller: controller)
        defer { _ = bridge.stop() }

        let settings = testSettings("default-budgets")

        // First exchange on a newly spawned generation receives startupTimeout (140s).
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])

        // Subsequent warm metadata RPCs retain operationTimeout (5s).
        _ = try bridge.run(settings: settings, operation: "library_status", arguments: ["library_id": "lib-1"])

        // Warm slow RPCs receive slowOperationTimeout (60s).
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: [
            "library_id": "lib-1", "query": "sunset", "top_k": 5,
        ])
        _ = try bridge.run(settings: settings, operation: "library_playback", arguments: [
            "library_id": "lib-1", "occurrence_id": "occ-1", "window_fingerprint": "wf-1", "generation": "g1",
        ])
        _ = try bridge.searchPersonalLocalLibrary(query: "sunset", topK: 5, settings: settings)
        _ = try bridge.sourceIdentityPlayback(occurrenceID: "occ-1", sourceRevisionID: "rev-1", settings: settings)

        // Warm fast metadata call still uses operationTimeout (5s).
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])

        let reads = controller.recordedReads
        XCTAssertEqual(reads.count, 7)
        XCTAssertEqual(reads[0].operation, "library_list")
        XCTAssertEqual(reads[0].remainingSeconds, 140, accuracy: 2.0)
        XCTAssertEqual(reads[1].operation, "library_status")
        XCTAssertEqual(reads[1].remainingSeconds, 5, accuracy: 1.0)
        XCTAssertEqual(reads[2].operation, "library_search")
        XCTAssertEqual(reads[2].remainingSeconds, 60, accuracy: 2.0)
        XCTAssertEqual(reads[3].operation, "library_playback")
        XCTAssertEqual(reads[3].remainingSeconds, 60, accuracy: 2.0)
        XCTAssertEqual(reads[4].operation, "search_personal_local_library")
        XCTAssertEqual(reads[4].remainingSeconds, 60, accuracy: 2.0)
        XCTAssertEqual(reads[5].operation, "source_identity_playback")
        XCTAssertEqual(reads[5].remainingSeconds, 60, accuracy: 2.0)
        XCTAssertEqual(reads[6].operation, "library_list")
        XCTAssertEqual(reads[6].remainingSeconds, 5, accuracy: 1.0)
    }

    func testFreshGenerationAfterRestartReceivesStartupTimeoutAgain() throws {
        let controller = TimeoutBudgetSpyController()
        let bridge = makeBridge(controller: controller)
        defer { _ = bridge.stop() }

        let firstSettings = testSettings("gen-one")
        let secondSettings = testSettings("gen-two")

        _ = try bridge.run(settings: firstSettings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: firstSettings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: secondSettings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: secondSettings, operation: "library_list", arguments: [:])

        let reads = controller.recordedReads
        XCTAssertEqual(reads.count, 4)
        XCTAssertNotEqual(reads[0].generation, reads[2].generation)
        XCTAssertEqual(reads[0].remainingSeconds, 140, accuracy: 2.0)
        XCTAssertEqual(reads[1].remainingSeconds, 5, accuracy: 1.0)
        XCTAssertEqual(reads[2].remainingSeconds, 140, accuracy: 2.0)
        XCTAssertEqual(reads[3].remainingSeconds, 5, accuracy: 1.0)
    }

    func testShortOperationTimeoutInjectionDefaultsStartupAndSlowBudgetsForFastStallTests() throws {
        let controller = TimeoutBudgetSpyController()
        let bridge = makeBridge(controller: controller, operationTimeout: 0.25)
        defer { _ = bridge.stop() }

        let settings = testSettings("short-default")
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: [
            "library_id": "lib-1", "query": "sunset", "top_k": 5,
        ])

        let reads = controller.recordedReads
        XCTAssertEqual(reads.count, 2)
        XCTAssertLessThanOrEqual(reads[0].remainingSeconds, 0.35)
        XCTAssertLessThanOrEqual(reads[1].remainingSeconds, 0.35)
    }

    func testColdStartSucceedsWithinStartupBudgetThenWarmFastRPCTimesOutAndQuarantines() throws {
        let controller = TimeoutBudgetSpyController()
        let bridge = makeBridge(
            controller: controller,
            operationTimeout: 0.08,
            startupTimeout: 0.45,
            slowOperationTimeout: 0.35
        )
        defer { _ = bridge.stop() }

        // First response exceeds operationTimeout (0.08s) but completes within startupTimeout (0.45s).
        // Second response (warm library_list) exceeds operationTimeout (0.08s) and must time out.
        controller.enqueueDelays([0.16, 0.20])

        let settings = testSettings("cold-start")
        let first = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        XCTAssertFalse(first.isEmpty)
        XCTAssertTrue(controller.isRunning)
        XCTAssertEqual(controller.interruptionCount, 0)

        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "library_list", arguments: [:])) { error in
            guard case BridgeError.transportUncertain(let reason) = error else {
                return XCTFail("Expected pipe_read_timeout transportUncertain error, got \(error)")
            }
            XCTAssertEqual(reason, "pipe_read_timeout")
        }
        XCTAssertEqual(controller.interruptionCount, 1, "Warm timeout must quarantine and terminate the stalled child.")
        XCTAssertFalse(controller.isRunning)
    }

    func testWarmSlowSearchAndPlaybackSucceedWithinSlowBudgetWithoutTerminatingChild() throws {
        let controller = TimeoutBudgetSpyController()
        let bridge = makeBridge(
            controller: controller,
            operationTimeout: 0.08,
            startupTimeout: 0.45,
            slowOperationTimeout: 0.40
        )
        defer { _ = bridge.stop() }

        // Fast warmup, then slow library_search and library_playback exceeding operationTimeout (0.08s).
        controller.enqueueDelays([0.0, 0.16, 0.16])

        let settings = testSettings("slow-warm")
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        let searchData = try bridge.run(settings: settings, operation: "library_search", arguments: [
            "library_id": "lib-1", "query": "ocean", "top_k": 5,
        ])
        let playbackData = try bridge.run(settings: settings, operation: "library_playback", arguments: [
            "library_id": "lib-1", "occurrence_id": "occ-1", "window_fingerprint": "wf-1", "generation": "g1",
        ])

        XCTAssertFalse(searchData.isEmpty)
        XCTAssertFalse(playbackData.isEmpty)
        XCTAssertTrue(controller.isRunning, "Slow search and playback within budget must keep the child alive.")
        XCTAssertEqual(controller.interruptionCount, 0)
    }
}
