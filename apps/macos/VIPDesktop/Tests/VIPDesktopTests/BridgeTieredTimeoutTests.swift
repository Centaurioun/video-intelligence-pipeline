import Foundation
import XCTest
@testable import VIPDesktop

final class BridgeTieredTimeoutTests: XCTestCase {
    private let settings = BridgeStartupSettings(workspaceRoot: "/isolated/test-workspace")
    private let searchArguments: [String: Any] = ["library_id": "lib-1", "query": "sunset", "top_k": 5]

    private func assertBudgets(
        _ controller: MockBridgeChildController, _ expected: [TimeInterval],
        file: StaticString = #filePath, line: UInt = #line
    ) {
        let actual = controller.recordedTimeouts
        XCTAssertEqual(actual.count, expected.count, file: file, line: line)
        for (observed, seconds) in zip(actual, expected) {
            XCTAssertEqual(observed, seconds, accuracy: min(1, seconds / 2), file: file, line: line)
        }
    }

    func testFirstMetadataResponseGetsStartupTimeOncePerGeneration() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(controller: controller, parentEnvironmentProvider: { [:] })
        try bridge.start(settings: settings)
        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "search", arguments: [:]))
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: settings, operation: "library_status", arguments: ["library_id": "lib-1"])
        let replacement = BridgeStartupSettings(workspaceRoot: "/isolated/new-workspace")
        _ = try bridge.run(settings: replacement, operation: "library_list", arguments: [:])
        _ = try bridge.library()
        XCTAssertEqual(bridge.stop(), .stopped)
        _ = try bridge.run(settings: replacement, operation: "library_list", arguments: [:])
        XCTAssertEqual(controller.startCount, 3)
        assertBudgets(controller, [15, 5, 15, 5, 15])
    }

    func testSearchAndPlaybackReceiveLongerReadDeadlinesWithoutExtendingMetadata() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(controller: controller, parentEnvironmentProvider: { [:] })
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: searchArguments)
        _ = try bridge.run(settings: settings, operation: "library_playback", arguments: [
            "library_id": "lib-1", "occurrence_id": "occ-1", "window_fingerprint": "win-1", "generation": "gen-1"
        ])
        _ = try bridge.searchPersonalLocalLibrary(query: "sunset", topK: 5, settings: settings)
        _ = try bridge.sourceIdentityPlayback(occurrenceID: "occ-1", sourceRevisionID: "rev-1", settings: settings)
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        XCTAssertEqual(controller.startCount, 1)
        assertBudgets(controller, [60, 60, 60, 60, 5])
    }

    func testExplicitShortTimeoutStillBoundsColdAndWarmRequests() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(controller: controller, operationTimeout: 0.25, parentEnvironmentProvider: { [:] })
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: searchArguments)
        assertBudgets(controller, [0.25, 0.25])
    }

    func testTypedDenialCompletesStartupWithoutResettingOperationBudgets() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(
            controller: controller, operationTimeout: 2, startupTimeout: 20, modelOperationTimeout: 10,
            parentEnvironmentProvider: { [:] }
        )
        controller.setNextUnavailable("OWNER_UNAVAILABLE")
        XCTAssertThrowsError(try bridge.searchPersonalLocalLibrary(query: "sunset", topK: 5, settings: settings)) { error in
            guard case BridgeError.operationFailure("OWNER_UNAVAILABLE") = error else {
                return XCTFail("Expected typed denial, got \(error)")
            }
        }
        _ = try bridge.library()
        _ = try bridge.run(settings: settings, operation: "library_search", arguments: searchArguments)
        XCTAssertEqual(controller.startCount, 1)
        XCTAssertEqual(controller.interruptCount, 0)
        assertBudgets(controller, [20, 2, 10])
    }

    func testStructuredWarmingDenialKeepsChildWithoutReplayingSearch() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(controller: controller, parentEnvironmentProvider: { [:] })
        controller.setNextUnavailable("MODEL_WARMING")
        let first = try bridge.runCorrelated(settings: settings, operation: "library_search", arguments: searchArguments)
        XCTAssertThrowsError(try decodeManagedLibraryReply(first.data, requestID: first.requestID)) { error in
            guard case BridgeError.operationFailure("MODEL_WARMING") = error else {
                return XCTFail("Expected MODEL_WARMING, got \(error)")
            }
        }
        XCTAssertEqual(controller.writeCount, 1)
        _ = try bridge.library()
        let second = try bridge.runCorrelated(settings: settings, operation: "library_search", arguments: searchArguments)
        XCTAssertEqual(try decodeManagedLibraryReply(second.data, requestID: second.requestID).status, "OK")
        XCTAssertEqual(controller.startCount, 1)
        XCTAssertEqual(controller.interruptCount, 0)
        assertBudgets(controller, [60, 5, 60])
    }

    func testTimedOutReadRetiresGenerationAndNeverReplaysRequest() throws {
        let controller = MockBridgeChildController()
        let bridge = PythonBridge(controller: controller, parentEnvironmentProvider: { [:] })
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        controller.setNextReadError(BridgeError.transportUncertain("pipe_read_timeout"))
        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "library_search", arguments: searchArguments)) { error in
            guard case BridgeError.transportUncertain("pipe_read_timeout") = error else {
                return XCTFail("Expected timeout, got \(error)")
            }
        }
        XCTAssertEqual(controller.writeCount, 2)
        XCTAssertEqual(controller.interruptCount, 1)
        XCTAssertFalse(controller.isRunning)
        XCTAssertThrowsError(try bridge.library())
        _ = try bridge.run(settings: settings, operation: "library_list", arguments: [:])
        XCTAssertEqual(controller.startCount, 2)
        assertBudgets(controller, [15, 60, 15])
    }
}
