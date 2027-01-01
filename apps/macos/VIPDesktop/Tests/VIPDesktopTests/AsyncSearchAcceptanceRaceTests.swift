import AVFoundation
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

final class RaceBarrierBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private var running = false
    private var generation: UUID?
    private var nextFrame = Data()
    private var lastOperation: String?
    private let responseEntered = DispatchSemaphore(value: 0)
    private let responseRelease = DispatchSemaphore(value: 0)
    private var blockedOperation: String?
    private let playbackLocator: String

    init(playbackLocator: String = "/synthetic/source.mov") {
        self.playbackLocator = playbackLocator
    }
    enum AckReply {
        case accepted, rejected, wrongQuery, wrongCount, malformed, lost
    }
    private var nextAck = AckReply.accepted
    private var acceptedQueryID: String?
    var serverAcceptedQueryID: String? { lock.withLock { acceptedQueryID } }

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return running
    }

    func setNextAck(_ reply: AckReply) {
        lock.withLock { nextAck = reply }
    }

    func blockNextResponse(_ operation: String) {
        lock.withLock { blockedOperation = operation }
    }

    func waitForResponse(timeout: TimeInterval = 2) -> Bool {
        responseEntered.wait(timeout: .now() + timeout) == .success
    }

    func releaseResponse() { responseRelease.signal() }

    func start(configuration: BridgeLaunchConfiguration, generation: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        running = true
        self.generation = generation
        return generation
    }

    func writeRequest(_ request: Data, generation: UUID) throws {
        guard let object = try JSONSerialization.jsonObject(with: request) as? [String: Any],
              let requestID = object["request_id"] as? String,
              let operation = object["operation"] as? String,
              let arguments = object["arguments"] as? [String: Any] else {
            throw BridgeError.invalidEnvelope
        }
        lock.lock(); defer { lock.unlock() }
        guard running, self.generation == generation else { throw BridgeError.notRunning }
        lastOperation = operation
        let result = try responseResult(for: operation, arguments: arguments)
        let envelope: [String: Any] = [
            "protocol_version": 1, "request_id": requestID,
            "status": result["status"] as? String ?? "OK", "result": result,
        ]
        var data = try JSONSerialization.data(withJSONObject: envelope)
        data.append(0x0a)
        nextFrame = data
    }

    private func responseResult(for operation: String, arguments: [String: Any]) throws -> [String: Any] {
        switch operation {
        case "search_personal_local_library":
            return searchResult(query: (arguments["query"] as? String) ?? "")
        case "media_accept_snapshot":
            return try acknowledgementResult(arguments: arguments)
        case "source_identity_playback":
            return [
                "status": "OK", "availability": "AVAILABLE", "occurrence_id": "occ-1",
                "occurrence_identity_state": "VERIFIED", "custody_state": "PRESERVED",
                "source_revision_id": "rev-1", "source_locator": playbackLocator,
                "playback_identity_continuity": "NOT_ESTABLISHED",
            ]
        case "media_manifest":
            return ["status": "UNAVAILABLE", "error_code": "MEDIA_PRESENTATION_UNCONFIGURED"]
        default:
            return ["status": "OK"]
        }
    }

    private func searchResult(query: String) -> [String: Any] {
        let hits: [[String: Any]] = [[
            "rank": 1, "score": 0.9, "generation_id": "g-1", "revision_id": "r-1",
            "row_id": query == "A" ? 1 : 2, "expected_ordinal": 1,
            "window_fingerprint": Self.sha256("window-\(query)"),
            "occurrence_id": "occ-\(query)", "source_revision_id": "sr-1",
            "source_sha256": String(repeating: "a", count: 64),
            "stream_index": 0, "start_pts": 0, "end_pts_exclusive": 1000,
            "timebase_num": 1, "timebase_den": 1000,
            "processor_receipt": ["processor_id": "synthetic"],
            "policy": ["policy_id": "synthetic"],
            "evidence_class": "MATCHED", "binding_eligible": true,
        ]]
        return [
            "query_id": "q-\(query)",
            "snapshot_sha256": String(repeating: "b", count: 64),
            "query_sha256": Self.sha256(query),
            "compatibility_sha256": String(repeating: "c", count: 64),
            "hits": hits,
        ]
    }

    private func acknowledgementResult(arguments: [String: Any]) throws -> [String: Any] {
        guard let queryID = arguments["query_id"] as? String else { throw BridgeError.invalidArguments }
        let reply = nextAck
        nextAck = .accepted
        if reply == .rejected {
            return ["status": "ERROR", "error_code": "MEDIA_ACK_NOT_STAGED"]
        }
        // The server replaces its single slot before the caller receives the reply.
        acceptedQueryID = queryID
        if reply == .lost { throw BridgeError.processExited }
        if reply == .malformed { return ["status": "OK", "query_id": queryID] }
        return ["status": "OK", "query_id": reply == .wrongQuery ? "other" : queryID,
                "accepted_hit_count": reply == .wrongCount ? 2 : 1]
    }

    func readChunk(generation: UUID) throws -> Data {
        lock.lock()
        guard running, self.generation == generation else {
            lock.unlock()
            throw BridgeError.notRunning
        }
        let frame = nextFrame
        nextFrame = Data()
        let shouldBlock = blockedOperation != nil && blockedOperation == lastOperation
        if shouldBlock { blockedOperation = nil }
        lock.unlock()
        if shouldBlock {
            responseEntered.signal()
            guard responseRelease.wait(timeout: .now() + 5) == .success else {
                XCTFail("Timed out waiting for the test to release the pending reply")
                throw BridgeError.notRunning
            }
        }
        return frame
    }

    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
        lock.lock(); running = false; lock.unlock()
        return true
    }

    @discardableResult
    func cleanupAfterExit(generation: UUID?) -> Bool {
        lock.lock(); running = false; self.generation = nil; lock.unlock()
        return true
    }

    private static func sha256(_ value: String) -> String {
        SHA256.hash(data: Data(value.utf8)).map { String(format: "%02x", $0) }.joined()
    }
}

@MainActor
final class AsyncSearchAcceptanceRaceTests: XCTestCase {
    private func makePersonalLocalModel(child: RaceBarrierBridgeChild) -> DiscoveryModel {
        let model = DiscoveryModel(
            launcherArguments: [
                "--personal-local-library-search-authorization-record", "/trusted/authorization.json",
                "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
                "--personal-local-library-model-root", "/trusted/model",
                "--personal-local-library-model-revision", "revision-1",
                "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
                "--personal-local-library-processor-digest", "processor-digest-1",
                "--media-presentation-config", "/trusted/media.json",
                "--expected-media-presentation-config-sha256", String(repeating: "d", count: 64),
            ],
            bridge: PythonBridge(controller: child, parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }),
            makePlaybackPlayer: { _ in AVPlayer() },
            seekPlaybackPlayer: { _, _ in true }
        )
        model.discoverSearchMode = .personalLocal
        model.selectedCollection = BridgeCollection(collection_id: "c", title: "Synthetic", created_at: "now", updated_at: "now")
        return model
    }

    func testRejectedPersonalLocalAcknowledgementPreservesPriorAcceptanceAndMediaGeneration() async throws {
        let child = RaceBarrierBridgeChild()
        let model = makePersonalLocalModel(child: child)

        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()

        let priorAcknowledged = model.acknowledgedPersonalLocalAcceptance
        let priorLive = model.livePersonalLocalMediaAcceptance
        let priorGeneration = model.mediaRequestGeneration
        let priorHit = try XCTUnwrap(model.personalLocalHits.first)
        XCTAssertTrue(model.canSavePersonalLocalWindow(priorHit))
        XCTAssertNotNil(priorAcknowledged, model.personalLocalStatus)
        XCTAssertEqual(priorLive, priorAcknowledged)

        // Retry same query with failing acknowledgement: both acceptance fields and generation stay intact.
        child.setNextAck(.rejected)
        await model.searchPersonalLocal()

        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)
        XCTAssertEqual(model.livePersonalLocalMediaAcceptance, priorLive)
        XCTAssertEqual(model.mediaRequestGeneration, priorGeneration)
        XCTAssertTrue(model.personalLocalStatus.contains("Search acknowledgement failed"))

        // New query whose acknowledgement fails must still preserve prior acknowledged acceptance for saves.
        model.personalLocalQuery = "B"
        child.setNextAck(.rejected)
        await model.searchPersonalLocal()

        XCTAssertEqual(child.serverAcceptedQueryID, "q-A")
        XCTAssertTrue(model.canSavePersonalLocalWindow(priorHit))
        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)
        XCTAssertEqual(model.personalLocalAcceptance, priorAcknowledged)
        XCTAssertTrue(model.personalLocalStatus.contains("Search acknowledgement failed"))
    }

    func testStaleCommittedAcknowledgementKeepsDisplayButRevokesPreviousSave() async throws {
        let child = RaceBarrierBridgeChild()
        let model = makePersonalLocalModel(child: child)

        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let priorAcknowledged = model.acknowledgedPersonalLocalAcceptance
        let priorHit = try XCTUnwrap(model.personalLocalHits.first)
        XCTAssertTrue(model.canSavePersonalLocalWindow(priorHit))
        XCTAssertEqual(priorAcknowledged?.query, "A")

        model.personalLocalQuery = "B"
        child.blockNextResponse("media_accept_snapshot")
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForResponse() }.value
        XCTAssertTrue(entered)
        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.acknowledgedPersonalLocalAcceptance, priorAcknowledged)

        model.personalLocalQuery = "C"
        child.releaseResponse()
        await pending.value

        XCTAssertEqual(child.serverAcceptedQueryID, "q-B")
        XCTAssertEqual(model.personalLocalHits, [priorHit])
        XCTAssertFalse(model.canSavePersonalLocalWindow(priorHit))
        XCTAssertNil(model.acknowledgedPersonalLocalAcceptance)
        XCTAssertEqual(model.personalLocalAcceptance, priorAcknowledged)
        XCTAssertNil(model.livePersonalLocalMediaAcceptance)
        XCTAssertFalse(model.isWorking)
    }

    func testUncertainAcknowledgementKeepsDisplayButRevokesLiveMediaAndSave() async throws {
        for reply in [RaceBarrierBridgeChild.AckReply.wrongQuery, .wrongCount, .malformed, .lost] {
            let child = RaceBarrierBridgeChild()
            let model = makePersonalLocalModel(child: child)
            model.personalLocalQuery = "A"
            await model.searchPersonalLocal()
            let priorHit = try XCTUnwrap(model.personalLocalHits.first)
            let priorAcceptance = try XCTUnwrap(model.livePersonalLocalMediaAcceptance)
            let generation = model.mediaRequestGeneration
            XCTAssertTrue(model.canSavePersonalLocalWindow(priorHit))

            // Same input leaves live rights intact until the ACK outcome is known.
            child.setNextAck(reply)
            await model.searchPersonalLocal()

            XCTAssertEqual(model.personalLocalHits, [priorHit])
            XCTAssertEqual(model.personalLocalAcceptance, priorAcceptance)
            XCTAssertFalse(model.canSavePersonalLocalWindow(priorHit), "\(reply)")
            XCTAssertNil(model.acknowledgedPersonalLocalAcceptance, "\(reply)")
            XCTAssertNil(model.livePersonalLocalMediaAcceptance, "\(reply)")
            XCTAssertGreaterThan(model.mediaRequestGeneration, generation, "\(reply)")
        }
    }
}
