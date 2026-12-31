import Foundation
import XCTest
@testable import VIPDesktop

final class BridgeTieredTimeoutTests: XCTestCase {
    func testPythonBridgeTieredTimeoutBudgetsApplyStartupMetadataAndModelTiers() throws {
        let defaultBridge = PythonBridge()
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_list", isFirstExchange: true), 15)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_list", isFirstExchange: false), 5)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_status", isFirstExchange: false), 5)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_search", isFirstExchange: true), 60)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_search", isFirstExchange: false), 60)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "library_playback", isFirstExchange: false), 60)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "search_personal_local_library", isFirstExchange: false), 60)
        XCTAssertEqual(defaultBridge.timeoutBudget(for: "source_identity_playback", isFirstExchange: false), 60)

        let shortBridge = PythonBridge(operationTimeout: 0.25)
        XCTAssertEqual(shortBridge.timeoutBudget(for: "library_list", isFirstExchange: true), 0.25)
        XCTAssertEqual(shortBridge.timeoutBudget(for: "library_search", isFirstExchange: false), 0.25)

        let controller = DeadlineRecordingBridgeController { operation, requestID in
            switch operation {
            case "library_list":
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK","libraries":[]}}"#
            case "library_status":
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK","library_id":"lib-1","coverage":"UNPUBLISHED","state":"IDLE","completed":0,"total":0,"availability":"AVAILABLE"}}"#
            case "library_search":
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK","generation":"gen-1","hits":[]}}"#
            case "library_playback":
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK","source_path":"/tmp/clip.mp4","relative_pts":0,"timebase_num":1,"timebase_den":30}}"#
            default:
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK"}}"#
            }
        }
        let bridge = PythonBridge(
            controller: controller,
            operationTimeout: 2,
            startupTimeout: 10,
            modelOperationTimeout: 45,
            parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/test-workspace"] }
        )
        let settings = BridgeStartupSettings(
            pythonPath: "/fake/python", projectRoot: "/project",
            manifestPath: "/manifest.json", indexRoot: "/index",
            developmentRuntimeOverride: true
        )

        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: settings, operation: "library_status", arguments: ["library_id": "lib-1"])
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: ["library_id": "lib-1", "query": "sunset", "top_k": 5])
        _ = try bridge.run(settings: settings, operation: "library_playback", arguments: [
            "library_id": "lib-1", "occurrence_id": "occ-1", "window_fingerprint": "win-1", "generation": "gen-1",
        ])

        XCTAssertEqual(controller.recordedTimeouts.count, 4)
        XCTAssertGreaterThan(controller.recordedTimeouts[0], 8.0)
        XCTAssertLessThan(controller.recordedTimeouts[1], 4.0)
        XCTAssertGreaterThan(controller.recordedTimeouts[2], 40.0)
        XCTAssertGreaterThan(controller.recordedTimeouts[3], 40.0)

        XCTAssertEqual(bridge.stop(), .stopped)
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        XCTAssertEqual(controller.recordedTimeouts.count, 5)
        XCTAssertGreaterThan(controller.recordedTimeouts[4], 8.0)
    }

    func testPythonBridgePreservesChildOnStructuredModelWarmingUnavailableResponse() throws {
        var searchAttempt = 0
        let controller = DeadlineRecordingBridgeController { _, requestID in
            searchAttempt += 1
            if searchAttempt == 1 {
                return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"UNAVAILABLE","result":{"status":"UNAVAILABLE","error_code":"MODEL_WARMING"}}"#
            }
            return #"{"protocol_version":1,"request_id":"\#(requestID)","status":"OK","result":{"status":"OK","generation":"gen-1","hits":[]}}"#
        }
        let bridge = PythonBridge(
            controller: controller,
            parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/test-workspace"] }
        )
        let settings = BridgeStartupSettings(
            pythonPath: "/fake/python", projectRoot: "/project",
            manifestPath: "/manifest.json", indexRoot: "/index",
            developmentRuntimeOverride: true
        )

        let first = try bridge.runCorrelated(
            settings: settings,
            operation: "library_search",
            arguments: ["library_id": "lib-1", "query": "sunset", "top_k": 5]
        )
        XCTAssertThrowsError(try decodeManagedLibraryReply(first.data, requestID: first.requestID)) { error in
            guard case BridgeError.operationFailure(let code) = error else {
                return XCTFail("Expected MODEL_WARMING operationFailure, got \(error)")
            }
            XCTAssertEqual(code, "MODEL_WARMING")
        }
        XCTAssertTrue(controller.isRunning, "Structured MODEL_WARMING response must not quarantine or kill the child.")
        XCTAssertEqual(controller.interruptCount, 0)
        XCTAssertEqual(controller.startCount, 1)

        let second = try bridge.runCorrelated(
            settings: settings,
            operation: "library_search",
            arguments: ["library_id": "lib-1", "query": "sunset", "top_k": 5]
        )
        let reply = try decodeManagedLibraryReply(second.data, requestID: second.requestID)
        XCTAssertEqual(reply.status, "OK")
        XCTAssertEqual(controller.startCount, 1, "Child generation should be reused without restart after warming.")
    }
}

private final class DeadlineRecordingBridgeController: BridgeChildController {
    private let responder: (String, String) -> String
    private var activeGeneration: UUID?
    private var pendingResponse = Data()
    private(set) var recordedTimeouts: [TimeInterval] = []
    private(set) var startCount = 0
    private(set) var interruptCount = 0

    init(responder: @escaping (String, String) -> String) {
        self.responder = responder
    }

    var isRunning: Bool { activeGeneration != nil }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        startCount += 1
        activeGeneration = generation
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        guard activeGeneration == generation else { throw BridgeError.notRunning }
        let object = try JSONSerialization.jsonObject(with: request) as? [String: Any]
        let operation = object?["operation"] as? String ?? ""
        let requestID = object?["request_id"] as? String ?? ""
        pendingResponse = Data((responder(operation, requestID) + "\n").utf8)
    }

    func readChunk(generation: UUID) throws -> Data {
        try readChunk(generation: generation, deadline: nil)
    }

    func readChunk(generation: UUID, deadline: DispatchTime?) throws -> Data {
        guard activeGeneration == generation else { throw BridgeError.notRunning }
        if let deadline {
            let now = DispatchTime.now().uptimeNanoseconds
            let remaining = deadline.uptimeNanoseconds >= now
                ? Double(deadline.uptimeNanoseconds - now) / 1_000_000_000
                : 0
            recordedTimeouts.append(remaining)
        }
        let data = pendingResponse
        pendingResponse = Data()
        return data
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        interruptCount += 1
        activeGeneration = nil
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        true
    }
}
