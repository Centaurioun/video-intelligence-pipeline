import XCTest
import CryptoKit
import Combine
@testable import VIPDesktop

private final class LockedExchangeToken: @unchecked Sendable {
    private let lock = NSLock()
    private var token: BridgeOperationOwnership.ExchangeToken?

    func set(_ token: BridgeOperationOwnership.ExchangeToken?) {
        lock.lock()
        self.token = token
        lock.unlock()
    }

    func get() -> BridgeOperationOwnership.ExchangeToken? {
        lock.lock()
        defer { lock.unlock() }
        return token
    }
}

private actor AsyncResponseGate {
    private var releaseContinuation: CheckedContinuation<Void, Never>?
    private var arrivalContinuation: CheckedContinuation<Void, Never>?

    func block() async {
        await withCheckedContinuation { continuation in
            releaseContinuation = continuation
            arrivalContinuation?.resume()
            arrivalContinuation = nil
        }
    }

    func waitUntilBlocked() async {
        if releaseContinuation != nil { return }
        await withCheckedContinuation { arrivalContinuation = $0 }
    }

    func release() {
        releaseContinuation?.resume()
        releaseContinuation = nil
    }
}

private actor AsyncResponseGateQueue {
    private var gates: [AsyncResponseGate]
    init(_ gates: [AsyncResponseGate]) { self.gates = gates }
    func blockNext() async {
        guard !gates.isEmpty else { return }
        await gates.removeFirst().block()
    }
}

private final class ControlledExchangeReadBarrier: @unchecked Sendable {
    private let entered = DispatchSemaphore(value: 0)
    private let released = DispatchSemaphore(value: 0)

    func waitUntilEntered(timeout: TimeInterval = 5) -> Bool {
        entered.wait(timeout: .now() + timeout) == .success
    }

    func blockRead(timeout: TimeInterval = 10) {
        entered.signal()
        _ = released.wait(timeout: .now() + timeout)
    }

    func release() { released.signal() }
}

private final class ControlledBridgeChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private let exchangeEntered = DispatchSemaphore(value: 0)
    private let exchangeRelease = DispatchSemaphore(value: 0)
    private let postInterruptReadRelease = DispatchSemaphore(value: 0)
    private var running = false
    private var config: BridgeLaunchConfiguration?
    private var generation: UUID?
    private var shouldBlockNextExchange = false
    private var queuedReadBarriers: [ControlledExchangeReadBarrier] = []
    private var currentReadBarrier: ControlledExchangeReadBarrier?
    private var exitOnInterrupt = true
    private var holdReadAfterInterrupt = false
    private var blockCurrentRead = false
    private var launches: [BridgeLaunchConfiguration] = []
    private var interruptions = 0
    private var exchangedConfigurations: [BridgeLaunchConfiguration] = []
    private var exchangedRequests: [[String: Any]] = []
    private var responseChunks: [Data] = []
    private var nextResponseChunks: [Data]?
    private var responseSequence: [[Data]] = []
    private var nextQueryDigestOverride: String?
    private var failNextWriteAfterAccepting = false
    private var failNextReadAsNotRunning = false

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var launchConfigurations: [BridgeLaunchConfiguration] { lock.lock(); defer { lock.unlock() }; return launches }
    var interruptionCount: Int { lock.lock(); defer { lock.unlock() }; return interruptions }
    var requestConfigurations: [BridgeLaunchConfiguration] { lock.lock(); defer { lock.unlock() }; return exchangedConfigurations }
    var requests: [[String: Any]] { lock.lock(); defer { lock.unlock() }; return exchangedRequests }

    func start(configuration: BridgeLaunchConfiguration, generation requestedGeneration: UUID) throws -> UUID {
        lock.lock(); defer { lock.unlock() }
        if running && config == configuration, let generation { return generation }
        config = configuration
        running = true
        generation = requestedGeneration
        launches.append(configuration)
        return generation!
    }

    func blockNextExchange() {
        lock.lock(); shouldBlockNextExchange = true; lock.unlock()
    }

    func enqueueReadBarrier() -> ControlledExchangeReadBarrier {
        let barrier = ControlledExchangeReadBarrier()
        lock.lock(); queuedReadBarriers.append(barrier); lock.unlock()
        return barrier
    }

    func waitForExchange(timeout: TimeInterval = 1) -> Bool { exchangeEntered.wait(timeout: .now() + timeout) == .success }

    func releaseBlockedExchange() { exchangeRelease.signal() }

    func holdReadAfterInterruptUntilReleased() {
        lock.lock(); holdReadAfterInterrupt = true; lock.unlock()
    }

    func releaseReadAfterInterrupt() { postInterruptReadRelease.signal() }

    func setNextResponseChunks(_ chunks: [Data]) {
        lock.lock(); responseSequence = []; nextResponseChunks = chunks; lock.unlock()
    }

    func setResponseSequence(_ responses: [[Data]]) {
        lock.lock(); responseSequence = responses; nextResponseChunks = nil; lock.unlock()
    }

    func setNextQueryDigestOverride(_ digest: String) {
        lock.lock(); nextQueryDigestOverride = digest; lock.unlock()
    }

    func failNextWriteAfterAcceptingRequest() {
        lock.lock(); failNextWriteAfterAccepting = true; lock.unlock()
    }

    func failNextReadWithNotRunning() {
        lock.lock(); failNextReadAsNotRunning = true; lock.unlock()
    }

    func leaveChildRunningOnInterrupt() { lock.lock(); exitOnInterrupt = false; lock.unlock() }

    func confirmExternalExit() {
        lock.lock(); running = false; lock.unlock()
        exchangeRelease.signal()
    }

    func writeRequest(_ request: Data, generation expectedGeneration: UUID) throws {
        guard let value = try JSONSerialization.jsonObject(with: request) as? [String: Any],
              let requestID = value["request_id"] as? String,
              let operation = value["operation"] as? String else { throw BridgeError.invalidEnvelope }
        lock.lock()
        guard running, let config, generation == expectedGeneration else { lock.unlock(); throw BridgeError.notRunning }
        exchangedConfigurations.append(config)
        exchangedRequests.append(value)
        let failAfterAccepting = failNextWriteAfterAccepting
        failNextWriteAfterAccepting = false
        let blocks = shouldBlockNextExchange
        shouldBlockNextExchange = false
        currentReadBarrier = queuedReadBarriers.isEmpty ? nil : queuedReadBarriers.removeFirst()
        blockCurrentRead = blocks || currentReadBarrier != nil
        let queryDigestOverride = nextQueryDigestOverride
        nextQueryDigestOverride = nil
        let responseOverride: [Data]?
        if !responseSequence.isEmpty {
            responseOverride = responseSequence.removeFirst()
        } else {
            responseOverride = nextResponseChunks
            nextResponseChunks = nil
        }
        if let responseOverride {
            responseChunks = responseOverride.map { chunk in
                let marker = Data("\"__VIP_REQUEST_ID__\"".utf8)
                let replacement = Data("\"\(requestID)\"".utf8)
                guard let range = chunk.range(of: marker) else { return chunk }
                var bytes = chunk
                bytes.replaceSubrange(range, with: replacement)
                return bytes
            }
        } else {
            var payload: [String: Any] = ["status": "OK", "operation": operation, "configuration": config.executable]
            switch operation {
            case "search", "search_hybrid": payload["candidates"] = []
            case "search_video", "search_video_v2", "search_personal_local", "search_by_image", "search_by_video", "similarity":
                payload["hits"] = []
            case "inspect_visual_evidence": payload["bundle"] = [:]; payload["images"] = []
            case "candidate_detail": payload["candidate"] = [:]
            case "source_playback":
                payload["availability"] = "AVAILABLE"; payload["source_locator"] = "/fixture/source.mov"
                payload["source_verification_state"] = "VERIFIED_AT_ADMISSION"
                payload["playback_identity_continuity"] = "NOT_ESTABLISHED"
            case "cached_preview", "cached_preview_identity":
                payload["availability"] = "AVAILABLE"; payload["preview_kind"] = "CONTACT_SHEET"
                payload["preview_bytes_base64"] = "AQ=="
            case "library": payload["sources"] = []; payload["total"] = 0; payload["offset"] = 0
            case "collection_list": payload["collections"] = []
            case "collection_detail": payload["collection"] = [:]; payload["selections"] = []
            case "collection_list_references": payload["references"] = []
            case "collection_create", "collection_rename": payload["collection"] = [:]
            case "collection_add_candidate": payload["selection"] = [:]
            case "collection_add_window": payload["reference"] = [:]
            case "collection_remove_selection", "collection_remove_window": break
            case "media_accept_snapshot":
                payload["query_id"] = (value["arguments"] as? [String: Any])?["query_id"] ?? "query"
                payload["accepted_hit_count"] = 1
            case "index_manager":
                payload["index_evidence_state"] = "NOT_VERIFIED"; payload["source_count"] = 0
                payload["activation_state"] = "STATUS_ONLY"; payload["mutation_capability"] = "UNAVAILABLE"
            case "index_manager_reconcile":
                payload["operation_count"] = 0; payload["complete_count"] = 0; payload["deferred_count"] = 0
            case "source_identity_playback":
                payload["availability"] = "AVAILABLE"; payload["source_locator"] = "/fixture/source.mov"
                payload["occurrence_id"] = "occ-1"; payload["occurrence_identity_state"] = "VERIFIED"
                payload["custody_state"] = "PRESERVED"; payload["source_revision_id"] = "rev-1"
                payload["playback_identity_continuity"] = "NOT_ESTABLISHED"
            default: break
            }
            if let arguments = value["arguments"] as? [String: Any], let query = arguments["query"] {
                payload["query"] = query
            }
            if operation == "media_accept_snapshot" {
                payload = [
                    "status": "OK",
                    "query_id": (value["arguments"] as? [String: Any])?["query_id"] ?? "query",
                    "accepted_hit_count": 1,
                ]
            } else if operation == "search_personal_local_library", let arguments = value["arguments"] as? [String: Any],
               let query = arguments["query"] as? String {
                let queryHash = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
                payload = [
                    "query_id": "query-\(requestID)", "snapshot_sha256": String(repeating: "b", count: 64),
                    "query_sha256": queryDigestOverride ?? queryHash, "compatibility_sha256": String(repeating: "c", count: 64),
                    "hits": [[
                        "rank": 1, "score": 0.9, "generation_id": "g", "revision_id": "r", "row_id": 0,
                        "expected_ordinal": 0, "window_fingerprint": "w", "occurrence_id": "o",
                        "source_revision_id": "s", "source_sha256": String(repeating: "a", count: 64),
                        "stream_index": 0, "start_pts": 9_007_199_254_740_993,
                        "end_pts_exclusive": 9_007_199_254_741_993, "timebase_num": 1, "timebase_den": 1000,
                        "processor_receipt": ["processor_id": "fixture"], "policy": ["policy_id": "fixture"],
                        "evidence_class": "MATCHED", "binding_eligible": false,
                    ]],
                ]
            }
            let frame = try JSONSerialization.data(withJSONObject: [
                "protocol_version": 1, "request_id": requestID, "status": "OK", "result": payload,
            ], options: [.sortedKeys]) + Data([0x0a])
            responseChunks = [frame]
        }
        lock.unlock()
        if failAfterAccepting { throw BridgeError.processExited }
    }

    func readChunk(generation expectedGeneration: UUID) throws -> Data {
        lock.lock()
        let shouldBlock = blockCurrentRead
        blockCurrentRead = false
        let readBarrier = currentReadBarrier
        currentReadBarrier = nil
        lock.unlock()
        if shouldBlock {
            if let readBarrier {
                readBarrier.blockRead()
            } else {
                exchangeEntered.signal()
                _ = exchangeRelease.wait(timeout: .now() + 2)
            }
            lock.lock(); let holdAfterInterrupt = holdReadAfterInterrupt; lock.unlock()
            if holdAfterInterrupt { _ = postInterruptReadRelease.wait(timeout: .now() + 2) }
        }
        lock.lock(); defer { lock.unlock() }
        if failNextReadAsNotRunning {
            failNextReadAsNotRunning = false
            throw BridgeError.notRunning
        }
        guard generation == expectedGeneration else { throw BridgeError.staleOperation }
        guard !responseChunks.isEmpty else { return Data() }
        return responseChunks.removeFirst()
    }

    func interruptAndWait(timeout: TimeInterval, generation expectedGeneration: UUID?) -> Bool {
        lock.lock()
        guard let expectedGeneration, expectedGeneration == generation else { lock.unlock(); return false }
        interruptions += 1
        let exited = !running || exitOnInterrupt
        if exited { running = false }
        lock.unlock()
        if exited { exchangeRelease.signal() }
        return exited
    }

    func cleanupAfterExit(generation expectedGeneration: UUID?) -> Bool {
        lock.lock()
        guard let expectedGeneration, expectedGeneration == generation else { lock.unlock(); return false }
        running = false; config = nil; generation = nil
        lock.unlock()
        return true
    }
}

private final class StartupRaceChild: BridgeChildController, @unchecked Sendable {
    private let lock = NSLock()
    private let startEntered = DispatchSemaphore(value: 0)
    private let startRelease = DispatchSemaphore(value: 0)
    private let preCreationEntered = DispatchSemaphore(value: 0)
    private let preCreationRelease = DispatchSemaphore(value: 0)
    private let interruptEntered = DispatchSemaphore(value: 0)
    private let interruptRelease = DispatchSemaphore(value: 0)
    private var running = false
    private var generation: UUID?
    private var shouldBlockStart: Bool
    private var shouldBlockBeforeCreation = false
    private var shouldBlockInterrupt = false
    private var interruptions = 0
    private var overlappingInterruptions = 0
    private var interruptInFlight = false
    private let terminateOnInterrupt: Bool
    private var configurations: [BridgeLaunchConfiguration] = []

    init(terminateOnInterrupt: Bool = true, blockFirstStart: Bool = true) {
        self.terminateOnInterrupt = terminateOnInterrupt
        self.shouldBlockStart = blockFirstStart
    }

    var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return running }
    var startedConfigurations: [BridgeLaunchConfiguration] { lock.lock(); defer { lock.unlock() }; return configurations }
    var interruptionCount: Int { lock.lock(); defer { lock.unlock() }; return interruptions }
    var overlappingInterruptionCount: Int { lock.lock(); defer { lock.unlock() }; return overlappingInterruptions }
    func waitForStart() -> Bool { startEntered.wait(timeout: .now() + 1) == .success }
    func releaseStart() { startRelease.signal() }
    func blockNextStart() { lock.lock(); shouldBlockStart = true; lock.unlock() }
    func blockNextStartBeforeCreation() { lock.lock(); shouldBlockBeforeCreation = true; lock.unlock() }
    func waitForPreCreation() -> Bool { preCreationEntered.wait(timeout: .now() + 3) == .success }
    func releasePreCreation() { preCreationRelease.signal() }
    func confirmExternalExit() { lock.lock(); running = false; lock.unlock() }
    func blockNextInterrupt() { lock.lock(); shouldBlockInterrupt = true; lock.unlock() }
    func waitForInterrupt() -> Bool { interruptEntered.wait(timeout: .now() + 1) == .success }
    func releaseInterrupt() { interruptRelease.signal() }

    func start(configuration: BridgeLaunchConfiguration, generation requestedGeneration: UUID) throws -> UUID {
        lock.lock()
        let shouldBlockBefore = shouldBlockBeforeCreation
        shouldBlockBeforeCreation = false
        let shouldBlock = shouldBlockStart
        shouldBlockStart = false
        lock.unlock()
        if shouldBlockBefore {
            preCreationEntered.signal()
            _ = preCreationRelease.wait(timeout: .now() + 5)
        }
        lock.lock()
        configurations.append(configuration)
        generation = requestedGeneration
        running = true
        lock.unlock()
        if shouldBlock {
            startEntered.signal()
            _ = startRelease.wait(timeout: .now() + 1)
        }
        return requestedGeneration
    }

    func writeRequest(_ request: Data, generation: UUID) throws { throw BridgeError.notRunning }
    func readChunk(generation: UUID) throws -> Data { throw BridgeError.notRunning }

    func interruptAndWait(timeout: TimeInterval, generation expectedGeneration: UUID?) -> Bool {
        lock.lock()
        guard let expectedGeneration, generation == expectedGeneration else { lock.unlock(); return false }
        interruptions += 1
        if interruptInFlight { overlappingInterruptions += 1 }
        interruptInFlight = true
        let shouldBlock = shouldBlockInterrupt
        shouldBlockInterrupt = false
        if terminateOnInterrupt { running = false }
        lock.unlock()
        if shouldBlock {
            interruptEntered.signal()
            _ = interruptRelease.wait(timeout: .now() + 2)
        }
        lock.lock(); interruptInFlight = false; let exited = !running; lock.unlock()
        return exited
    }

    func cleanupAfterExit(generation expectedGeneration: UUID?) -> Bool {
        lock.lock(); defer { lock.unlock() }
        guard expectedGeneration == generation else { return false }
        generation = nil
        return true
    }
}

final class BridgeEnvelopeTests: XCTestCase {
    private func wireFixture(_ name: String) throws -> Data {
        let directory = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .appendingPathComponent("tests/contracts/bridge_wire", isDirectory: true)
        return try Data(contentsOf: directory.appendingPathComponent(name))
    }

    private var ownershipConfiguration: BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(executable: "/fake/python", arguments: ["-m", "bridge"], environment: [:])
    }

    private func configuration(_ name: String) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(executable: "/fake/\(name)", arguments: ["-m", "bridge"], environment: [:])
    }

    private func aggregateSettings(_ name: String) -> BridgeStartupSettings {
        BridgeStartupSettings(
            pythonPath: "/fake/\(name)", projectRoot: "/project/\(name)",
            manifestPath: "/manifest.json", indexRoot: "/index",
            developmentRuntimeOverride: true
        )
    }

    private func personalLocalAggregateWireFrame(
        status: String, submittedQuery: String, echoedQuery: String?
    ) throws -> Data {
        let digest = SHA256.hash(data: Data(submittedQuery.utf8)).map { String(format: "%02x", $0) }.joined()
        var result: [String: Any] = [
            "query_id": "query-wire",
            "snapshot_sha256": String(repeating: "b", count: 64),
            "query_sha256": digest,
            "compatibility_sha256": String(repeating: "c", count: 64),
            "hits": [[
                "rank": 1, "score": status == "NO_MATCH" ? 0.0 : 0.9, "generation_id": "generation",
                "revision_id": "index-revision", "row_id": 2, "expected_ordinal": 2,
                "window_fingerprint": "window", "occurrence_id": "occurrence",
                "source_revision_id": "source-revision",
                "source_sha256": String(repeating: "a", count: 64),
                "stream_index": 0, "start_pts": 9001, "end_pts_exclusive": 18001,
                "timebase_num": 1001, "timebase_den": 30000,
                "processor_receipt": ["processor_id": "synthetic"],
                "policy": ["policy_id": "synthetic"],
                "evidence_class": "MATCHED", "binding_eligible": false,
            ]],
        ]
        if let echoedQuery { result["query"] = echoedQuery }
        return try JSONSerialization.data(withJSONObject: [
            "protocol_version": 1, "request_id": "__VIP_REQUEST_ID__",
            "status": "OK", "result": result,
        ], options: [.sortedKeys]) + Data([0x0a])
    }

    @MainActor
    private func configuredAggregateDiscoveryModel(child: ControlledBridgeChild) -> DiscoveryModel {
        DiscoveryModel(launcherArguments: [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ], bridge: PythonBridge(controller: child))
    }

    @MainActor
    func testDiscoverModelAcceptsActualTypedOKResponseWithoutQueryEcho() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try personalLocalAggregateWireFrame(
            status: "OK", submittedQuery: "turn", echoedQuery: nil
        )])
        let model = configuredAggregateDiscoveryModel(child: child)
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"

        await model.searchPersonalLocal()

        XCTAssertEqual(model.personalLocalStatus, "Found 1 source-attributed result(s).")
        XCTAssertEqual(model.personalLocalHits.count, 1)
        XCTAssertEqual(model.personalLocalAcceptance?.query, "turn")
        XCTAssertEqual(model.personalLocalAcceptance?.queryID, "query-wire")
        XCTAssertEqual(model.personalLocalAcceptance?.snapshotSHA256, String(repeating: "b", count: 64))
        XCTAssertEqual(model.personalLocalAcceptance?.compatibilitySHA256, String(repeating: "c", count: 64))
        XCTAssertEqual(model.personalLocalAcceptance?.querySHA256,
                       SHA256.hash(data: Data("turn".utf8)).map { String(format: "%02x", $0) }.joined())
        XCTAssertNotNil(model.personalLocalAcceptance?.requestID)
        XCTAssertEqual(child.requests.count, 2)
        XCTAssertEqual(child.requests.first?["operation"] as? String, "search_personal_local_library")
        XCTAssertEqual(child.requests.last?["operation"] as? String, "media_accept_snapshot")
    }

    @MainActor
    func testDiscoverModelKeepsZeroScoreAsRankedCandidateWithoutNoMatchSemantics() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try personalLocalAggregateWireFrame(
            status: "NO_MATCH", submittedQuery: "turn", echoedQuery: nil
        )])
        let model = configuredAggregateDiscoveryModel(child: child)
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"

        await model.searchPersonalLocal()

        XCTAssertEqual(model.personalLocalStatus, "Found 1 source-attributed result(s).")
        XCTAssertEqual(model.personalLocalHits.count, 1)
        XCTAssertEqual(model.personalLocalHits.first?.score, 0.0)
        XCTAssertEqual(model.personalLocalAcceptance?.query, "turn")
        XCTAssertEqual(model.personalLocalAcceptance?.queryID, "query-wire")
        XCTAssertEqual(model.personalLocalAcceptance?.snapshotSHA256, String(repeating: "b", count: 64))
        XCTAssertEqual(model.personalLocalAcceptance?.compatibilitySHA256, String(repeating: "c", count: 64))
        XCTAssertNotNil(model.personalLocalAcceptance?.requestID)
        XCTAssertEqual(child.requests.count, 2)
    }

    @MainActor
    func testDiscoverModelRejectsActualTypedResponseWithMismatchedQueryEcho() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try personalLocalAggregateWireFrame(
            status: "OK", submittedQuery: "turn", echoedQuery: "different query"
        )])
        let model = configuredAggregateDiscoveryModel(child: child)
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "turn"

        await model.searchPersonalLocal()

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertTrue(model.personalLocalStatus.contains("failed"))
        XCTAssertEqual(child.requests.count, 1)
    }

    private func rawFrame(requestID: String, status: String = "OK", result: String = #"{"status":"OK","candidates":[]}"#) -> Data {
        let wireRequestID = requestID == "vip-1" ? "__VIP_REQUEST_ID__" : requestID
        return Data("{\"protocol_version\":1,\"request_id\":\"\(wireRequestID)\",\"status\":\"\(status)\",\"result\":\(result)}".utf8)
    }

    private func wireFrame(_ result: [String: Any], envelopeStatus: String = "OK") throws -> Data {
        try JSONSerialization.data(withJSONObject: [
            "protocol_version": 1, "request_id": "__VIP_REQUEST_ID__",
            "status": envelopeStatus, "result": result,
        ], options: [.sortedKeys]) + Data([0x0a])
    }

    private func collectionListFrame(_ collections: Any) throws -> Data {
        try wireFrame(["status": "OK", "collections": collections])
    }

    private func collectionMutationFrame(collectionID: String, title: String) throws -> Data {
        try wireFrame(["status": "OK", "collection": collectionRecord(collectionID: collectionID, title: title)])
    }

    private func collectionAddWindowFrame(
        collectionID: String,
        title: String,
        reference: [String: Any]
    ) throws -> Data {
        try wireFrame([
            "status": "OK",
            "collection": collectionRecord(collectionID: collectionID, title: title),
            "reference": reference,
        ])
    }

    private func mediaStatusFrame(declaredCount: Int) throws -> Data {
        try wireFrame([
            "status": "OK", "declared_count": declaredCount,
            "presence_counts": [String: Int](), "index_counts": [String: Int](),
            "preview_counts": [String: Int](),
            "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": declaredCount,
                      "archive_coverage_state": "NOT_OBSERVED"],
            "coverage_state": "UNKNOWN",
            "operation_eligibility": ["media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
                "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL", "media_prepare": "UNAVAILABLE"],
        ])
    }

    private func mediaStatusFailureFrame(status: String, code: String) throws -> Data {
        try wireFrame(["status": status, "error_code": code], envelopeStatus: status)
    }

    private func collectionRecord(collectionID: String, title: String) -> [String: String] {
        ["collection_id": collectionID, "title": title, "created_at": "now", "updated_at": "now"]
    }

    private func collectionReferencesFrame(_ references: Any) throws -> Data {
        try wireFrame(["status": "OK", "references": references])
    }

    private func savedWindowReferenceRecord(
        selectionID: String = "selection-window-1",
        collectionID: String = "collection-window-1"
    ) -> [String: Any] {
        let query = "saved dance phrase"
        let querySHA256 = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
        return [
            "selection_id": selectionID,
            "collection_id": collectionID,
            "hit_key": [
                "query_id": "query-original-1", "query_sha256": querySHA256,
                "snapshot_sha256": String(repeating: "b", count: 64),
                "compatibility_sha256": String(repeating: "c", count: 64),
                "generation_id": "generation-1", "revision_id": "index-revision-1",
                "row_id": 17, "expected_ordinal": 3,
                "window_fingerprint": String(repeating: "d", count: 64),
                "occurrence_id": "occurrence-original-1", "source_revision_id": "source-revision-1",
                "source_sha256": String(repeating: "a", count: 64), "stream_index": 2,
                "start_pts": 9_007_199_254_740_993, "end_pts_exclusive": 9_007_199_254_741_993,
                "timebase_num": 1001, "timebase_den": 30000,
            ],
            "original_query": query, "original_rank": 4, "score": 0.8125,
            "evidence_class": "MATCHED", "created_at": "2026-12-14T12:00:00Z",
        ]
    }

    private func collectionDetailFrame(collectionID: String = "collection-window-1",
                                       title: String = "Saved moments",
                                       selections: [[String: Any]] = []) throws -> Data {
        try wireFrame(["status": "OK", "collection": [
            "collection_id": collectionID, "title": title,
            "created_at": "2026-12-14T00:00:00Z", "updated_at": "2026-12-14T00:00:00Z",
        ], "selections": selections])
    }

    private func pointSelectionRecord(selectionID: String = "point-selection-1",
                                      collectionID: String = "collection-window-1") -> [String: Any] {
        [
            "selection_id": selectionID, "collection_id": collectionID,
            "occurrence_id": "occurrence-point", "revision_id": "revision-point",
            "source_sha256": String(repeating: "e", count: 64), "stream_index": 0,
            "pts": 9001, "timebase_num": 1, "timebase_den": 30,
            "generation_id": NSNull(), "semantic_space_id": NSNull(),
            "source_availability": "UNKNOWN", "current_identity_state": "NOT_OBSERVED",
            "index_evidence_state": "NOT_OBSERVED",
        ]
    }

    private func pointCandidateFrame(representation: String? = "POINT", candidateType: String? = "POINT") throws -> Data {
        var candidate: [String: Any] = ["candidate_ref": "point-candidate-1", "query": "plié", "rank": 1]
        if let candidateType { candidate["candidate_type"] = candidateType }
        var result: [String: Any] = ["status": "OK", "candidates": [candidate]]
        if let representation { result["representation_kind"] = representation }
        return try wireFrame(result)
    }

    @MainActor
    private func acceptPointCandidate(_ model: DiscoveryModel, representation: String? = "POINT",
                                      candidateType: String? = "POINT") throws {
        model.query = "plié"
        let submission = try XCTUnwrap(model.beginSearchSubmission())
        let response = try JSONDecoder().decode(BridgeEnvelope.self,
                                                from: pointCandidateFrame(representation: representation,
                                                                          candidateType: candidateType))
        XCTAssertTrue(model.applySearchResponse(response, submission: submission, settings: model.startupSettings))
        model.selectedCandidate = model.candidates.first
    }

    private func libraryFrame(revision: String, total: Int, knownEntryCount: Int?, includeScope: Bool = true) throws -> Data {
        var result: [String: Any] = [
            "status": "OK", "total": total, "offset": 0,
            "sources": [[
                "occurrence_id": "occ-\(revision)", "occurrence_identity_state": "VERIFIED",
                "revision_id": revision, "source_sha256": String(repeating: "a", count: 64),
                "stream_index": 0, "source_availability": "UNAVAILABLE",
                "index_evidence_state": "UNVERIFIED", "preview_availability": "NOT_OBSERVED",
                "playback_state": "UNAVAILABLE",
            ]],
        ]
        if includeScope {
            result["scope"] = [
                "basis": "CURRENT_MANIFEST", "known_entry_count": knownEntryCount as Any? ?? NSNull(),
                "archive_coverage_state": "NOT_OBSERVED",
            ]
        }
        return try wireFrame(result)
    }

    private func mediaCatalogFrame(itemCount: Int, declaredCount: Int? = nil, offset: Int = 0,
                                   ambiguousIndices: Set<Int> = [], labelPrefix: String = "clip-",
                                   sharedSourceIdentity: Bool = false) throws -> Data {
        let declared = declaredCount ?? itemCount
        let items: [[String: Any]] = (0..<itemCount).map { index in
            ["source_key": ambiguousIndices.contains(index) ? NSNull() as Any : [
                "catalog_sha256": String(repeating: "a", count: 64),
                "occurrence_id": sharedSourceIdentity ? "shared-occ" : "occ-\(index)",
                "source_revision_id": sharedSourceIdentity ? "shared-rev" : "rev-\(index)",
                "source_sha256": String(repeating: "b", count: 64), "stream_index": index % 2,
            ] as Any, "label": "\(labelPrefix)\(index).mov", "presence_state": "PRESENT",
             "identity_state": ambiguousIndices.contains(index) ? "AMBIGUOUS" : "VERIFIED",
             "index_state": "INDEXED", "preview_state": "UNKNOWN",
             "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": NSNull()]
        }
        return try wireFrame([
            "status": "OK", "items": items, "declared_count": declared,
            "presence_counts": ["PRESENT": declared], "index_counts": ["INDEXED": declared],
            "preview_counts": ["UNKNOWN": declared],
            "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": declared,
                      "archive_coverage_state": "NOT_OBSERVED"],
            "coverage_state": "UNKNOWN", "filtered_count": declared, "limit": 50,
            "offset": offset, "next_offset": offset + itemCount < declared ? offset + itemCount : NSNull(),
        ])
    }

    @MainActor
    private func waitForModelIdle(_ model: DiscoveryModel) async {
        for _ in 0..<10_000 {
            if !model.isWorking { return }
            await Task.yield()
        }
    }

    @MainActor
    func testMountedCollectionsAcceptsProductionContractWithoutPaginationMetadata() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionListFrame([[
            "collection_id": "e5f43c47-4aaf-4be0-a0ba-175123f7c18d",
            "title": "Saved ballet moments",
            "created_at": "2026-12-02T00:00:00Z",
            "updated_at": "2026-12-02T00:00:00Z",
        ]])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .collections

        model.loadCollections()
        await waitForModelIdle(model)

        XCTAssertEqual(model.collections.map(\.title), ["Saved ballet moments"])
        XCTAssertEqual(model.status, "Showing 1 collection on this bounded page · total coverage not reported")
        XCTAssertEqual(child.requests.first?["operation"] as? String, "collection_list")
    }

    @MainActor
    func testMountedCollectionsAcceptsEmptyAndRejectsMalformedListPayloads() async throws {
        let child = ControlledBridgeChild()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .collections

        child.setNextResponseChunks([try collectionListFrame([])])
        model.loadCollections()
        await waitForModelIdle(model)
        XCTAssertTrue(model.collections.isEmpty)
        XCTAssertEqual(model.status, "Showing 0 collections on this bounded page · total coverage not reported")

        child.setNextResponseChunks([try collectionListFrame([["collection_id": "missing-title"]])])
        model.loadCollections()
        await waitForModelIdle(model)
        XCTAssertTrue(model.collections.isEmpty)
        XCTAssertNotEqual(model.status, "Showing 0 collections on this bounded page · total coverage not reported")
        XCTAssertEqual(child.requests.count, 2)
    }

    @MainActor
    func testMountedCollectionsRejectsNonSuccessStatusAndRetainsPreviousRows() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionListFrame([[
            "collection_id": "e5f43c47-4aaf-4be0-a0ba-175123f7c18d",
            "title": "Saved ballet moments",
            "created_at": "2026-12-02T00:00:00Z",
            "updated_at": "2026-12-02T00:00:00Z",
        ]])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadCollections()
        await waitForModelIdle(model)

        child.setNextResponseChunks([try wireFrame(
            ["status": "NO_MATCH", "collections": []], envelopeStatus: "NO_MATCH"
        )])
        model.loadCollections()
        await waitForModelIdle(model)

        XCTAssertEqual(model.collections.map(\.title), ["Saved ballet moments"])
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("current list retained"))
    }

    @MainActor
    func testMountedLibraryDisclosesE02ManifestCountAndUnobservedArchiveCoverage() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(revision: "rev-a", total: 1, knownEntryCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library

        model.loadLibrary()
        await waitForModelIdle(model)

        XCTAssertEqual(model.sources.map(\.revision_id), ["rev-a"])
        XCTAssertTrue(model.status.contains("CURRENT_MANIFEST"))
        XCTAssertTrue(model.status.contains("1"))
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("archive coverage not observed"))
    }

    @MainActor
    func testMountedLibraryUsesMetadataCatalogWithoutMediaPresentationConfiguration() async throws {
        let child = ControlledBridgeChild()
        let catalogResponse = try mediaCatalogFrame(itemCount: 50, declaredCount: 60)
        do {
            let envelope = try XCTUnwrap(JSONSerialization.jsonObject(with: catalogResponse) as? [String: Any])
            let result = try XCTUnwrap(envelope["result"])
            _ = try JSONDecoder().decode(LibraryCatalogPayload.self, from: JSONSerialization.data(withJSONObject: result))
        } catch { XCTFail("catalog fixture decode failed: \(error)") }
        child.setNextResponseChunks([catalogResponse])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library

        model.loadLibraryCatalog()
        await waitForModelIdle(model)

        XCTAssertTrue(model.status.contains("metadata only"), model.status)
        XCTAssertEqual(child.requests.map { $0["operation"] as? String }, ["media_catalog"],
                       "Library browsing must use the metadata catalog even when image authority is absent.")
        XCTAssertEqual(model.libraryCatalogItems.count, 50)
        XCTAssertEqual(model.libraryCatalogDeclaredCount, 60)
        XCTAssertEqual(model.libraryCatalogFilteredCount, 60)
        XCTAssertEqual(model.libraryCatalogNextOffset, 50)
        XCTAssertEqual(model.libraryCatalogItems.first?.source_key?.streamIndex, 0)
        XCTAssertFalse(child.launchConfigurations.contains { configuration in
            configuration.arguments.contains("--media-presentation-config")
        })
        XCTAssertFalse(child.requests.contains { ["media_manifest", "media_image", "media_accept_snapshot"].contains($0["operation"] as? String ?? "") })
    }

    @MainActor
    func testCatalogKeepsAmbiguousRowsVisibleButDoesNotSelectThem() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaCatalogFrame(itemCount: 2, ambiguousIndices: [1])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadLibraryCatalog()
        await waitForModelIdle(model)

        XCTAssertEqual(model.libraryCatalogItems.map(\.identity_state), ["VERIFIED", "AMBIGUOUS"])
        XCTAssertFalse(model.libraryCatalogItems[1].isActionable)
        model.selectLibraryCatalogRow(model.libraryCatalogItems[1])
        XCTAssertNil(model.selectedLibraryCatalogKey)
        XCTAssertNil(model.selectedSource)
        XCTAssertEqual(child.requests.map { $0["operation"] as? String }, ["media_catalog"])
    }

    @MainActor
    func testCatalogSelectionRetainsCompleteStreamAwareSourceKey() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaCatalogFrame(itemCount: 2, sharedSourceIdentity: true)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadLibraryCatalog()
        await waitForModelIdle(model)

        let first = try XCTUnwrap(model.libraryCatalogItems.first)
        let second = try XCTUnwrap(model.libraryCatalogItems.last)
        let firstKey = try XCTUnwrap(first.source_key)
        let secondKey = try XCTUnwrap(second.source_key)
        XCTAssertEqual(firstKey.occurrenceID, secondKey.occurrenceID)
        XCTAssertEqual(firstKey.sourceRevisionID, secondKey.sourceRevisionID)
        XCTAssertEqual(firstKey.sourceSHA256, secondKey.sourceSHA256)
        XCTAssertEqual(firstKey.catalogSHA256, secondKey.catalogSHA256)
        XCTAssertNotEqual(firstKey.streamIndex, secondKey.streamIndex)

        model.selectLibraryCatalogRow(first)
        XCTAssertEqual(model.selectedLibraryCatalogKey, firstKey)
        model.selectLibraryCatalogRow(second)
        XCTAssertEqual(model.selectedLibraryCatalogKey, secondKey)
        XCTAssertEqual(child.requests.map { $0["operation"] as? String }, ["media_catalog"])
    }

    @MainActor
    func testCatalogFilterResetsOffsetAndUsesDisplayNameOnly() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try mediaCatalogFrame(itemCount: 50, declaredCount: 60)],
            [try mediaCatalogFrame(itemCount: 10, declaredCount: 60, offset: 50)],
            [try mediaCatalogFrame(itemCount: 1, declaredCount: 1, labelPrefix: "clip-7-")],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadLibraryCatalog()
        await waitForModelIdle(model)
        model.loadLibraryCatalog(direction: .next)
        await waitForModelIdle(model)
        XCTAssertEqual(model.libraryCatalogPage.offset, 50)

        var filter = LibraryPageFilter()
        filter.text = "clip-7"
        model.loadLibraryCatalog(filter: filter)
        await waitForModelIdle(model)

        XCTAssertEqual(model.libraryCatalogPage.offset, 0)
        XCTAssertEqual(model.libraryCatalogItems.first?.label, "clip-7-0.mov")
        let request = try XCTUnwrap(child.requests.last)
        XCTAssertEqual(request["operation"] as? String, "media_catalog")
        XCTAssertEqual((request["arguments"] as? [String: Any])?["offset"] as? Int, 0)
        XCTAssertEqual(((request["arguments"] as? [String: Any])?["filter"] as? [String: String])?["text"], "clip-7")
        XCTAssertEqual(child.requests.count, 3)
    }

    @MainActor
    func testStaleCatalogCompletionCannotReplaceNewFilterOrClearWorkingState() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaCatalogFrame(itemCount: 1, labelPrefix: "accepted-")])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadLibraryCatalog()
        await waitForModelIdle(model)
        let acceptedKey = try XCTUnwrap(model.libraryCatalogItems.first?.source_key)
        model.selectLibraryCatalogRow(try XCTUnwrap(model.libraryCatalogItems.first))
        XCTAssertEqual(model.selectedLibraryCatalogKey, acceptedKey)

        child.setResponseSequence([
            [try mediaCatalogFrame(itemCount: 1, labelPrefix: "stale-")],
            [try mediaCatalogFrame(itemCount: 1, labelPrefix: "new-filter-")],
        ])
        let oldGate = AsyncResponseGate()
        let newGate = AsyncResponseGate()
        let gates = AsyncResponseGateQueue([oldGate, newGate])
        model.libraryCatalogResponseBarrierForTesting = { await gates.blockNext() }

        var oldFilter = LibraryPageFilter()
        oldFilter.text = "stale"
        model.loadLibraryCatalog(filter: oldFilter)
        await oldGate.waitUntilBlocked()
        var filter = LibraryPageFilter()
        filter.text = "new-filter"
        model.loadLibraryCatalog(filter: filter)
        await newGate.waitUntilBlocked()

        await oldGate.release()
        for _ in 0..<10_000 { await Task.yield() }
        XCTAssertTrue(model.isWorking, "The stale completion cannot clear the replacement catalog request state.")
        XCTAssertEqual(model.libraryCatalogItems.map(\.label), ["accepted-0.mov"])
        XCTAssertEqual(model.libraryCatalogDeclaredCount, 1)
        XCTAssertEqual(model.libraryCatalogFilteredCount, 1)
        XCTAssertEqual(model.selectedLibraryCatalogKey, acceptedKey)

        await newGate.release()
        await waitForModelIdle(model)
        XCTAssertEqual(model.libraryCatalogFilter.text, "new-filter")
        XCTAssertEqual(model.libraryCatalogItems.map(\.label), ["new-filter-0.mov"])
        XCTAssertNil(model.selectedLibraryCatalogKey)
        XCTAssertTrue(model.status.contains("metadata only"))
    }

    func testCatalogPageKeepsServerMatchedUnicodeRowWithoutLocalRefiltering() throws {
        let payload = try JSONDecoder().decode(
            LibraryCatalogPayload.self,
            from: JSONSerialization.data(withJSONObject: [
                "status": "OK", "items": [[
                    "source_key": NSNull(), "label": "İstanbul.mov", "presence_state": "PRESENT",
                    "identity_state": "AMBIGUOUS", "index_state": "UNKNOWN", "preview_state": "UNKNOWN",
                    "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": NSNull(),
                ]], "declared_count": 1, "filtered_count": 1, "offset": 0, "limit": 50,
                "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": 1,
                          "archive_coverage_state": "NOT_OBSERVED"], "next_offset": NSNull(),
            ])
        )
        // Python casefold expands U+0130 to "i" plus combining dot, so a server filter "i"
        // can return this row even when Foundation's locale-aware substring rules differ.
        var filter = LibraryPageFilter()
        filter.text = "i"
        XCTAssertEqual(filter.text, "i")
        XCTAssertEqual(LibraryCatalogPageProjection.visibleRows(payload.items).map(\.label), ["İstanbul.mov"])
    }

    @MainActor
    func testFailedCatalogFilterKeepsPreviouslyAcceptedServerPageVisible() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try mediaCatalogFrame(itemCount: 50, declaredCount: 60, labelPrefix: "İstanbul")],
            [try wireFrame(["status": "ERROR", "error_code": "CATALOG_UNAVAILABLE"], envelopeStatus: "ERROR")],
            [try mediaCatalogFrame(itemCount: 1, declaredCount: 1, labelPrefix: "filtered-")],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadLibraryCatalog()
        await waitForModelIdle(model)
        XCTAssertEqual(model.libraryCatalogItems.map(\.label).count, 50)
        XCTAssertEqual(model.libraryCatalogPage.offset, 0)

        var filter = LibraryPageFilter()
        filter.text = "does-not-match"
        model.loadLibraryCatalog(filter: filter)
        await waitForModelIdle(model)

        XCTAssertEqual(model.libraryCatalogItems.map(\.label).count, 50)
        XCTAssertEqual(LibraryCatalogPageProjection.visibleRows(model.libraryCatalogItems).map(\.label).count, 50)
        XCTAssertEqual(model.libraryCatalogFilter, LibraryPageFilter(), "The failed filter must not become the accepted page scope.")

        model.loadLibraryCatalog(filter: filter, direction: .next)
        await waitForModelIdle(model)
        let nextRequest = try XCTUnwrap(child.requests.last)
        XCTAssertEqual((nextRequest["arguments"] as? [String: Any])?["offset"] as? Int, 0)
        XCTAssertEqual(((nextRequest["arguments"] as? [String: Any])?["filter"] as? [String: String])?["text"], "does-not-match")
        XCTAssertEqual(model.libraryCatalogItems.map(\.label), ["filtered-0.mov"])
        XCTAssertEqual(model.libraryCatalogFilter, filter)
    }

    @MainActor
    func testCatalogFailureDoesNotFallBackToLegacyLibrary() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try wireFrame(
            ["status": "ERROR", "error_code": "CATALOG_UNAVAILABLE"], envelopeStatus: "ERROR"
        )])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadLibraryCatalog()
        await waitForModelIdle(model)

        XCTAssertEqual(child.requests.map { $0["operation"] as? String }, ["media_catalog"])
        XCTAssertTrue(model.status.contains("fallback is disabled"))
        XCTAssertTrue(model.libraryCatalogItems.isEmpty)
    }

    @MainActor
    func testCatalogResponseAfterStartupContextChangeIsDiscarded() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaCatalogFrame(itemCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let gate = AsyncResponseGate()
        model.libraryCatalogResponseBarrierForTesting = { await gate.block() }

        model.loadLibraryCatalog()
        await gate.waitUntilBlocked()
        model.projectRoot = "/replacement-catalog-context"
        model.status = "Current startup context"
        await gate.release()
        await waitForModelIdle(model)

        XCTAssertTrue(model.libraryCatalogItems.isEmpty)
        XCTAssertNil(model.libraryCatalogDeclaredCount)
        XCTAssertNil(model.selectedLibraryCatalogKey)
        XCTAssertEqual(model.status, "Current startup context")
        XCTAssertEqual(child.requests.map { $0["operation"] as? String }, ["media_catalog"])
    }

    @MainActor
    func testContradictoryLibraryScopeRetainsPreviouslyAcceptedPage() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(revision: "accepted-revision", total: 1, knownEntryCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library

        model.loadLibrary()
        await waitForModelIdle(model)
        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])

        child.setNextResponseChunks([try libraryFrame(revision: "contradictory-revision", total: 1, knownEntryCount: 0)])
        model.loadLibrary()
        await waitForModelIdle(model)

        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("scope"))
    }

    @MainActor
    func testLegacyLibraryResponseIsAcceptedWithExplicitUnobservedScopeDisclosure() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(
            revision: "legacy-revision", total: 1, knownEntryCount: nil, includeScope: false
        )])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library

        model.loadLibrary()
        await waitForModelIdle(model)

        XCTAssertEqual(model.sources.map(\.revision_id), ["legacy-revision"])
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("scope unavailable"))
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("archive coverage not observed"))
    }

    @MainActor
    func testPresentMalformedOrUnsupportedLibraryScopeRejectsResponseAndRetainsAcceptedPage() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(revision: "accepted-revision", total: 1, knownEntryCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library
        model.loadLibrary()
        await waitForModelIdle(model)

        var malformed = try XCTUnwrap(JSONSerialization.jsonObject(
            with: libraryFrame(revision: "malformed-revision", total: 1, knownEntryCount: 1)
        ) as? [String: Any])
        var malformedResult = try XCTUnwrap(malformed["result"] as? [String: Any])
        malformedResult["scope"] = ["basis": "CURRENT_MANIFEST", "known_entry_count": "one"]
        malformed["result"] = malformedResult
        child.setNextResponseChunks([try JSONSerialization.data(withJSONObject: malformed) + Data([0x0a])])
        model.loadLibrary()
        await waitForModelIdle(model)
        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])

        child.setNextResponseChunks([try libraryFrame(revision: "unsupported-revision", total: 1, knownEntryCount: 1)])
        var unsupported = try XCTUnwrap(JSONSerialization.jsonObject(
            with: libraryFrame(revision: "unsupported-revision", total: 1, knownEntryCount: 1)
        ) as? [String: Any])
        var unsupportedResult = try XCTUnwrap(unsupported["result"] as? [String: Any])
        unsupportedResult["scope"] = [
            "basis": "WHOLE_ARCHIVE", "known_entry_count": 1, "archive_coverage_state": "OBSERVED",
        ]
        unsupported["result"] = unsupportedResult
        child.setNextResponseChunks([try JSONSerialization.data(withJSONObject: unsupported) + Data([0x0a])])
        model.loadLibrary()
        await waitForModelIdle(model)

        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])
        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("scope"))
    }

    @MainActor
    func testExplicitNullLibraryScopeRejectsResponseAndRetainsAcceptedRowsAndScope() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(revision: "accepted-revision", total: 1, knownEntryCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.section = .library
        model.loadLibrary()
        await waitForModelIdle(model)
        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])
        XCTAssertEqual(model.librarySnapshot.scope, .currentManifest(knownEntryCount: 1))

        var response = try XCTUnwrap(JSONSerialization.jsonObject(
            with: libraryFrame(revision: "replacement-revision", total: 1, knownEntryCount: 1)
        ) as? [String: Any])
        var result = try XCTUnwrap(response["result"] as? [String: Any])
        result["scope"] = NSNull()
        response["result"] = result
        child.setNextResponseChunks([try JSONSerialization.data(withJSONObject: response) + Data([0x0a])])
        model.loadLibrary()
        await waitForModelIdle(model)

        XCTAssertEqual(model.sources.map(\.revision_id), ["accepted-revision"])
        XCTAssertEqual(model.librarySnapshot.scope, .currentManifest(knownEntryCount: 1))
    }

    @MainActor
    func testStartupContextChangeClearsAcceptedLibraryScopeAndRows() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try libraryFrame(revision: "rev-a", total: 1, knownEntryCount: 1)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.loadLibrary()
        await waitForModelIdle(model)
        XCTAssertEqual(model.librarySnapshot.scope, .currentManifest(knownEntryCount: 1))
        XCTAssertEqual(model.sources.map(\.revision_id), ["rev-a"])

        model.projectRoot = "/new-startup-context"

        XCTAssertEqual(model.librarySnapshot.scope, .unobserved)
        XCTAssertTrue(model.sources.isEmpty)
    }

    func testLaunchConfigurationBindsStoreRecoveryAndExcludesAmbientAuthority() {
        let parent = [
            "PATH": "/usr/bin", "TMPDIR": "/tmp", "HOME": "/private/home",
            "VIP_FVS_TRUST_CONFIG": "/private/trust.json",
            "VIP_FVS_ACTIVATION_SLOT": "archive",
            "VIP_FVS_SYNTHETIC_RECOVERY_CONFIG": "/tmp/recovery.json",
        ]
        let first = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3", projectRoot: "/tmp/project", manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/index", modelProfile: "", parentEnvironment: parent
        )
        let changedStoreRoot = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3", projectRoot: "/tmp/project", manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/other-index", modelProfile: "", parentEnvironment: parent
        )

        XCTAssertTrue(first.arguments.contains("/tmp/index/collections.sqlite3"))
        XCTAssertFalse(first.arguments.contains("--synthetic-recovery-config"))
        XCTAssertFalse(first.arguments.contains("/tmp/recovery.json"))
        XCTAssertFalse(first.environment.keys.contains("HOME"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_TRUST_CONFIG"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_ACTIVATION_SLOT"))
        XCTAssertFalse(first.environment.keys.contains("VIP_FVS_SYNTHETIC_RECOVERY_CONFIG"))
        XCTAssertEqual(first.environment["HF_HUB_OFFLINE"], "1")
        XCTAssertEqual(first.environment["TRANSFORMERS_OFFLINE"], "1")
        XCTAssertNotEqual(first, changedStoreRoot)
    }

    func testBridgeChildReceivesRequiredOfflineEnvironment() throws {
        let config = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3", projectRoot: "/tmp/project", manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/index", modelProfile: "", parentEnvironment: [:]
        )
        let child = ProcessBridgeChildController()
        let generation = UUID()
        let childConfig = BridgeLaunchConfiguration(
            executable: "/bin/sh",
            arguments: ["-c", "printf '%s\\n%s\\n' \"$HF_HUB_OFFLINE\" \"$TRANSFORMERS_OFFLINE\""],
            environment: config.environment
        )
        let started = try child.start(configuration: childConfig, generation: generation)
        defer { _ = child.cleanupAfterExit(generation: started) }

        let output = try XCTUnwrap(child.readChunk(generation: started))
        XCTAssertEqual(String(data: output, encoding: .utf8), "1\n1\n")
    }

    func testSearchResponseDecodesPathFreeCandidateAndNativeTiming() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-1","status":"OK","result":{"status":"OK","index_availability":"AVAILABLE","candidates":[{"candidate_ref":"opaque-ref","source_revision_ref":"opaque-revision","source_occurrence_ref":null,"query":"plié","rank":1,"score":0.8,"candidate_type":"POINT","evidence_class":"MATCHED","source_sample_pts":9001,"source_timebase_num":1001,"source_timebase_den":30000,"selected_stream_index":0,"stream_attribution_state":"VERIFIED","occurrence_identity_state":"VERIFIED","source_availability":"AVAILABLE","preview_availability":"NOT_OBSERVED","interval_availability":"UNAVAILABLE","interval_start_pts":null,"interval_end_pts_exclusive":null,"interval_timebase_num":null,"interval_timebase_den":null,"interval_provenance":null}]}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        let candidate = try XCTUnwrap(response.result?.candidates?.first)
        XCTAssertEqual(candidate.candidate_ref, "opaque-ref")
        XCTAssertEqual(candidate.source_sample_pts, 9001)
        XCTAssertEqual(candidate.source_timebase_num, 1001)
        XCTAssertNil(candidate.interval_start_pts)
    }
    func testPreviewResponseDecodesOnlyItsLocalLocator() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-2","status":"OK","result":{"status":"OK","availability":"AVAILABLE","source_verification_state":"VERIFIED_AT_ADMISSION","playback_identity_continuity":"NOT_ESTABLISHED","error_code":null,"source_locator":"/tmp/synthetic.mp4"}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        XCTAssertEqual(response.result?.availability, "AVAILABLE")
        XCTAssertEqual(response.result?.source_locator, "/tmp/synthetic.mp4")
    }

    func testCachedPreviewDecodesBoundedMetadataAndImagePayload() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-3","status":"OK","result":{"status":"OK","availability":"AVAILABLE","preview_kind":"FILMSTRIP","stream_index":0,"layout":"6x1","frame_count":6,"requested_sample_offsets_seconds":[0,1,2,3,4,5],"timing_basis":"REQUESTED_OFFSETS_NOT_NATIVE_PTS","preview_bytes_base64":"/9j/2Q==","error_code":null}}"#.data(using: .utf8)!
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        XCTAssertEqual(response.result?.preview_kind, "FILMSTRIP")
        XCTAssertEqual(response.result?.timing_basis, "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        XCTAssertEqual(response.result?.requested_sample_offsets_seconds, [0, 1, 2, 3, 4, 5])
        XCTAssertEqual(Data(base64Encoded: try XCTUnwrap(response.result?.preview_bytes_base64)), Data([0xff, 0xd8, 0xff, 0xd9]))
        XCTAssertNil(response.result?.source_locator)
    }

    func testLibraryAndCollectionResponsesKeepAvailabilitySeparateFromSavedIdentity() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-4","status":"OK","result":{"status":"OK","total":1,"offset":0,"sources":[{"occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"UNAVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"AVAILABLE","playback_state":"UNAVAILABLE"}],"collection":{"collection_id":"e5f43c47-4aaf-4be0-a0ba-175123f7c18d","title":"Saved","created_at":"2026-12-02T00:00:00Z","updated_at":"2026-12-02T00:00:00Z"},"selections":[{"selection_id":"543a983f-fafc-4724-a93a-f33131aebd75","collection_id":"e5f43c47-4aaf-4be0-a0ba-175123f7c18d","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"pts":9001,"timebase_num":1001,"timebase_den":30000,"generation_id":"gen-1","semantic_space_id":"space-1","source_availability":"UNAVAILABLE","current_identity_state":"MATCHED","index_evidence_state":"INDEXED"}]}}"#.data(using: .utf8)!
        let result = try XCTUnwrap(JSONDecoder().decode(BridgeEnvelope.self, from: data).result)
        let source = try XCTUnwrap(result.sources?.first)
        let selection = try XCTUnwrap(result.selections?.first)
        XCTAssertEqual(source.index_evidence_state, "INDEXED")
        XCTAssertEqual(source.source_availability, "UNAVAILABLE")
        XCTAssertEqual(selection.current_identity_state, "MATCHED")
        XCTAssertEqual(selection.pts, 9001)
        XCTAssertEqual(selection.timebase_num, 1001)
    }

    func testLaunchConfigurationBindsHybridAndVideoConfigsWithoutAmbientForwarding() {
        let parent = [
            "PATH": "/usr/bin",
            "VIP_FVS_HYBRID_CONFIG": "/ambient/hybrid.json",
            "VIP_FVS_VIDEO_CONFIG": "/ambient/video.json",
        ]
        let cfg = makeBridgeLaunchConfiguration(
            python: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifest: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            modelProfile: "",
            hybridConfigPath: "/trusted/hybrid.json",
            videoConfigPath: "/trusted/video.json",
            parentEnvironment: parent
        )
        XCTAssertTrue(cfg.arguments.contains("--hybrid-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/hybrid.json"))
        XCTAssertTrue(cfg.arguments.contains("--video-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/video.json"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_HYBRID_CONFIG"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_VIDEO_CONFIG"))
    }

    func testNormalDesktopBridgeUsesStableManagedRuntimeLauncher() throws {
        let config = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/temporary/worktree/bin/python",
                projectRoot: "/temporary/agent-worktree",
                manifestPath: "/data/manifest.json",
                indexRoot: "/data/index"
            ),
            parentEnvironment: ["PATH": "/usr/bin", "PYTHONPATH": "/temporary/agent-worktree/src"]
        )
        let workspace = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("VIP-Workspace", isDirectory: true)
        let launcher = workspace.appendingPathComponent("runtime/current/launchers/vip-runtime.sh").path
        XCTAssertEqual(config.executable, "/bin/sh")
        XCTAssertEqual(config.arguments.first, launcher)
        XCTAssertEqual(config.arguments.dropFirst().first, "desktop")
        XCTAssertFalse(config.arguments.contains("/temporary/worktree/bin/python"))
        XCTAssertFalse(config.arguments.contains("/temporary/agent-worktree"))
        XCTAssertNil(config.environment["PYTHONPATH"])
        XCTAssertEqual(config.environment["VIP_WORKSPACE"], workspace.path)
    }

    func testExplicitDevelopmentModePreservesCheckoutLaunchPath() throws {
        let parsed = try XCTUnwrap(CoreBridgeStartupConfiguration.parse(arguments: [
            "--python-path", "/dev/python", "--project-root", "/dev/checkout",
            "--manifest-path", "/data/manifest", "--index-root", "/data/index",
            "--development-runtime",
        ]))
        XCTAssertTrue(parsed.developmentRuntimeOverride)
        let config = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: parsed.pythonPath, projectRoot: parsed.projectRoot,
                manifestPath: parsed.manifestPath, indexRoot: parsed.indexRoot,
                developmentRuntimeOverride: parsed.developmentRuntimeOverride
            ), parentEnvironment: [:]
        )
        XCTAssertEqual(config.executable, "/dev/python")
        XCTAssertEqual(config.arguments.prefix(2), ["-m", "vip_fvs.bridge"])
        XCTAssertEqual(config.environment["PYTHONPATH"], "/dev/checkout/src:/dev/checkout/experiments")
    }

    func testLaunchConfigurationUsesSharedLocalV2StartupContractOnlyWhenSelected() throws {
        let selected = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            localV2Selected: true,
            localV2ConfigPath: "/trusted/local-v2.json",
            expectedLocalV2ConfigSHA256: String(repeating: "a", count: 64)
        )
        let config = try makeBridgeLaunchConfiguration(settings: selected, parentEnvironment: [:])
        XCTAssertTrue(config.arguments.contains("--local-v2-selected"))
        XCTAssertTrue(config.arguments.contains("--local-v2-config"))
        XCTAssertTrue(config.arguments.contains("/trusted/local-v2.json"))
        XCTAssertTrue(config.arguments.contains("--expected-local-v2-config-sha256"))
        XCTAssertTrue(config.arguments.contains(String(repeating: "a", count: 64)))

        let ordinary = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/tmp/project",
                manifestPath: "/tmp/manifest.json", indexRoot: "/tmp/index"
            ), parentEnvironment: [:]
        )
        XCTAssertFalse(ordinary.arguments.contains("--local-v2-selected"))
    }

    func testHybridPointAndOrderedVideoResponsesDecodeAsDistinctRepresentations() throws {
        let hybridJSON = #"{"protocol_version":1,"request_id":"vip-h1","status":"OK","result":{"status":"HYBRID","lexical_state":"AVAILABLE","representation_kind":"POINT","terminology":{"lookup_key":"arabesque","canonical_terms":["arabesque"],"status":"CANONICAL"},"candidates":[{"rank":1,"score":0.032,"point_key":"pk-1","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["arabesque"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}]}}"#.data(using: .utf8)!
        let hybridEnv = try JSONDecoder().decode(BridgeEnvelope.self, from: hybridJSON)
        XCTAssertEqual(hybridEnv.result?.representation_kind, "POINT")
        XCTAssertEqual(hybridEnv.result?.lexical_state, "AVAILABLE")
        XCTAssertEqual(hybridEnv.result?.terminology?.status, "CANONICAL")
        let cand = try XCTUnwrap(hybridEnv.result?.candidates?.first)
        XCTAssertNil(cand.candidate_ref)
        XCTAssertEqual(cand.channelSummary, "Lexical only (FTS5)")
        XCTAssertEqual(cand.exact_term_matches, ["arabesque"])
        XCTAssertEqual(cand.binding_eligible, false)

        let videoJSON = #"{"protocol_version":1,"request_id":"vip-v1","status":"OK","result":{"status":"OK","representation_kind":"VIDEO_WINDOW","generation_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision_id":"11111111-1111-4111-8111-111111111111","hits":[{"rank":1,"score":0.95,"representation_kind":"VIDEO_WINDOW","generation_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision_id":"11111111-1111-4111-8111-111111111111","video_space_id":"vs-1","vector_row_id":0,"expected_ordinal":0,"window_fingerprint":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","source_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","stream_index":0,"start_pts":0,"end_pts_exclusive":3000,"timebase_num":1,"timebase_den":1000,"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!
        let videoEnv = try JSONDecoder().decode(BridgeEnvelope.self, from: videoJSON)
        XCTAssertEqual(videoEnv.result?.representation_kind, "VIDEO_WINDOW")
        let hit = try XCTUnwrap(videoEnv.result?.hits?.first)
        XCTAssertEqual(hit.start_pts, 0)
        XCTAssertEqual(hit.end_pts_exclusive, 3000)
        XCTAssertEqual(hit.timebase_num, 1)
        XCTAssertEqual(hit.timebase_den, 1000)
        XCTAssertFalse(hit.binding_eligible)
    }

    func testStartupSettingsCarryFullQualifiedTrustContextWithoutAmbientOverride() throws {
        let parent = [
            "PATH": "/usr/bin",
            "TMPDIR": "/tmp",
            "VIP_FVS_HYBRID_CONFIG": "/ambient/hybrid.json",
            "VIP_FVS_VIDEO_CONFIG": "/ambient/video.json",
            "VIP_FVS_SOURCE_MANIFEST": "/ambient/source.json",
            "VIP_FVS_EXPECTED_ATTESTATION_SHA256": "ambient-sha",
            "VIP_FVS_ALLOWED_INVENTORY_ROOT": "/ambient/inventory",
        ]
        let settings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            modelProfilePath: "/tmp/profile.json",
            sourceManifestPaths: ["/trusted/src1.json", "/trusted/src2.json"],
            expectedAttestationSHA256: "deadbeef1234",
            allowedInventoryRoot: "/trusted/inventory",
            attributeVerifiedOccurrences: true,
            hybridConfigPath: "/trusted/hybrid.json",
            videoConfigPath: "/trusted/video.json"
        )
        let cfg = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: parent)
        XCTAssertTrue(cfg.arguments.contains("--source-manifest-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/src1.json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/src2.json"))
        XCTAssertTrue(cfg.arguments.contains("--expected-attestation-sha256"))
        XCTAssertTrue(cfg.arguments.contains("deadbeef1234"))
        XCTAssertTrue(cfg.arguments.contains("--allowed-inventory-root"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/inventory"))
        XCTAssertTrue(cfg.arguments.contains("--attribute-verified-occurrences"))
        XCTAssertTrue(cfg.arguments.contains("--hybrid-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/hybrid.json"))
        XCTAssertTrue(cfg.arguments.contains("--video-config-json"))
        XCTAssertTrue(cfg.arguments.contains("/trusted/video.json"))
        XCTAssertFalse(cfg.arguments.contains("/ambient/source.json"))
        XCTAssertFalse(cfg.arguments.contains("ambient-sha"))
        XCTAssertFalse(cfg.arguments.contains("/ambient/inventory"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_SOURCE_MANIFEST"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_EXPECTED_ATTESTATION_SHA256"))
        XCTAssertFalse(cfg.environment.keys.contains("VIP_FVS_ALLOWED_INVENTORY_ROOT"))
    }

    func testAggregateResponseDecodesNestedPayloadAndPreservesIntegerPTS() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-17","status":"OK","result":{"query_id":"query-17","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","hits":[{"rank":1,"score":0.9,"generation_id":"gen-1","revision_id":"rev-1","row_id":0,"expected_ordinal":0,"window_fingerprint":"window-1","occurrence_id":"occ-1","source_revision_id":"source-rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"start_pts":9007199254740993,"end_pts_exclusive":9007199254741993,"timebase_num":1001,"timebase_den":30000,"processor_receipt":{"processor_id":"fixture"},"policy":{"sampling_policy_id":"policy-1"},"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!

        let response = try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-17", submittedQuery: "plié"
        )

        XCTAssertEqual(response.status, "OK")
        XCTAssertEqual(response.hits.first?.start_pts, 9_007_199_254_740_993)
        XCTAssertEqual(response.hits.first?.end_pts_exclusive, 9_007_199_254_741_993)
        XCTAssertEqual(response.hits.first?.timebase_num, 1001)
        XCTAssertEqual(response.hits.first?.timebase_den, 30000)
    }

    func testAggregateResponseRejectsDuplicateKeysBeforeDecoding() {
        let data = #"{"protocol_version":1,"request_id":"vip-18","status":"OK","result":{"query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertNoThrow(try JSONDecoder().decode(BridgeEnvelope.self, from: data))
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-18", submittedQuery: "plié"
        ))
    }

    func testAggregateResponseRejectsRequestIdentityAndExtraB22Fields() {
        let data = #"{"protocol_version":1,"request_id":"vip-other","status":"OK","result":{"query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-19", submittedQuery: "plié"
        ))
        let extraField = #"{"protocol_version":1,"request_id":"vip-19","status":"OK","result":{"query_id":"q","snapshot_sha256":"b","query_sha256":"3126006469a2be139d5385823dbd364221a1d55d69266ab320d119e1baf32ddf","compatibility_sha256":"c","hits":[],"operation":"search"}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: extraField, expectedRequestID: "vip-19", submittedQuery: "plié"
        ))
    }

    func testAggregateResponseAcceptsZeroScoreCandidateAndRejectsEmbeddedErrorCode() throws {
        let zeroScore = #"{"protocol_version":1,"request_id":"vip-24","status":"OK","result":{"query_id":"q","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","hits":[{"rank":1,"score":0.0,"generation_id":"g","revision_id":"r","row_id":0,"expected_ordinal":0,"window_fingerprint":"w","occurrence_id":"o","source_revision_id":"s","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":1,"processor_receipt":{"processor_id":"fixture"},"policy":{"policy_id":"fixture"},"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!
        XCTAssertEqual(try decodePersonalLocalSearchResponse(
            from: zeroScore, expectedRequestID: "vip-24", submittedQuery: "q"
        ).hits.first?.score, 0)
        let embeddedError = #"{"protocol_version":1,"request_id":"vip-24","status":"OK","result":{"query_id":"q","snapshot_sha256":"b","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"c","error_code":"SHOULD_NOT_BE_HERE","hits":[{"rank":1,"score":0.9,"generation_id":"g","revision_id":"r","row_id":0,"expected_ordinal":0,"window_fingerprint":"w","occurrence_id":"o","source_revision_id":"s","source_sha256":"a","stream_index":0,"start_pts":1,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":1,"processor_receipt":{},"policy":{},"evidence_class":"MATCHED","binding_eligible":false}]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: embeddedError, expectedRequestID: "vip-24", submittedQuery: "q"
        ))
    }

    func testPlaybackTransportFailureDoesNotRequireNestedResult() {
        let transport = #"{"protocol_version":1,"request_id":"vip-25","status":"ERROR","error_code":"BRIDGE_REQUEST_INVALID"}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalPlaybackResponse(
            from: transport, expectedRequestID: "vip-25", occurrenceID: "o", sourceRevisionID: "s"
        )) { error in
            guard case BridgeError.transportFailure("BRIDGE_REQUEST_INVALID") = error else {
                return XCTFail("Expected transport failure, received \(error)")
            }
        }
    }

    func testAggregateJSONScannerRejectsExcessiveNesting() {
        let nested = String(repeating: "[", count: 65) + "0" + String(repeating: "]", count: 65)
        let data = "{\"protocol_version\":1,\"request_id\":\"vip-26\",\"status\":\"OK\",\"result\":\(nested)}".data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: data, expectedRequestID: "vip-26", submittedQuery: "q"
        ))
    }

    func testAggregateScannerAcceptsMaximumContainerDepthAndRejectsOneMore() throws {
        func response(depth: Int) throws -> Data {
            let query = "q"
            let hash = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
            var receipt: Any = 0
            for _ in 0..<depth { receipt = [receipt] }
            let hit: [String: Any] = [
                "rank": 1, "score": 0.5, "generation_id": "g", "revision_id": "r", "row_id": 0,
                "expected_ordinal": 0, "window_fingerprint": "w", "occurrence_id": "o",
                "source_revision_id": "s", "source_sha256": String(repeating: "a", count: 64),
                "stream_index": 0, "start_pts": 1, "end_pts_exclusive": 2,
                "timebase_num": 1, "timebase_den": 1, "processor_receipt": ["nested": receipt],
                "policy": ["policy_id": "p"], "evidence_class": "MATCHED", "binding_eligible": false,
            ]
            let result: [String: Any] = [
                "query_id": "qid",
                "snapshot_sha256": String(repeating: "b", count: 64), "query_sha256": hash,
                "compatibility_sha256": String(repeating: "c", count: 64), "hits": [hit],
            ]
            return try JSONSerialization.data(withJSONObject: [
                "protocol_version": 1, "request_id": "vip-depth", "status": "OK", "result": result,
            ], options: [.sortedKeys])
        }
        XCTAssertEqual(try decodePersonalLocalSearchResponse(
            from: response(depth: 60), expectedRequestID: "vip-depth", submittedQuery: "q"
        ).status, "OK")
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: response(depth: 61), expectedRequestID: "vip-depth", submittedQuery: "q"
        ))
    }

    func testBridgeRequestWireBudgetIncludesNewlineAtExactBoundary() throws {
        let baseline = try encodeBridgeRequest(requestID: "vip-1", operation: "search", arguments: ["query": ""])
        let exactQuery = String(repeating: "a", count: 65_536 - baseline.count)
        let exact = try encodeBridgeRequest(requestID: "vip-1", operation: "search", arguments: ["query": exactQuery])
        XCTAssertEqual(exact.count, 65_536)
        XCTAssertEqual(exact.last, 0x0a)
        XCTAssertThrowsError(try encodeBridgeRequest(
            requestID: "vip-1", operation: "search", arguments: ["query": exactQuery + "a"]
        )) { error in
            guard case BridgeError.requestTooLarge = error else { return XCTFail("Expected requestTooLarge") }
        }
    }

    func testPythonBridgeRejectsOversizedSplitAndBufferedRecordsThroughInjectedTransport() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.setNextResponseChunks([Data(repeating: 0x20, count: 32_000), Data(repeating: 0x20, count: 33_537)])
        XCTAssertThrowsError(try bridge.search(query: "split", topK: 1)) { error in
            guard case BridgeError.responseTooLarge = error else { return XCTFail("Expected split-record responseTooLarge") }
        }
        XCTAssertEqual(child.interruptionCount, 1)
        try bridge.start(configuration: configuration("B"))
        let valid = rawFrame(requestID: "vip-2") + Data([0x0a])
        child.setNextResponseChunks([valid + Data(repeating: 0x20, count: 65_537) + Data([0x0a])])
        XCTAssertThrowsError(try bridge.search(query: "buffered", topK: 1)) { error in
            guard case BridgeError.responseTooLarge = error else { return XCTFail("Expected buffered-record responseTooLarge") }
        }
        XCTAssertEqual(child.interruptionCount, 2)
    }

    func testPythonBridgeAcceptsExactResponseLineLimit() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        let frame = rawFrame(requestID: "vip-1")
        let bindingGrowth = "vip-00000000000000000000000000000000-00000000000000000000000000".utf8.count - "__VIP_REQUEST_ID__".utf8.count
        let padded = frame + Data(repeating: 0x20, count: 65_536 - frame.count - bindingGrowth - 1) + Data([0x0a])
        child.setNextResponseChunks([padded])
        XCTAssertNoThrow(try bridge.search(query: "boundary", topK: 1))
        XCTAssertEqual(child.interruptionCount, 0)
    }

    func testPythonBridgeRejectsBlankNDJSONRecordInsteadOfSkippingIt() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.setNextResponseChunks([Data([0x0a]) + rawFrame(requestID: "vip-1") + Data([0x0a])])
        XCTAssertThrowsError(try bridge.search(query: "blank-line", topK: 1)) { error in
            guard case BridgeError.invalidEnvelope = error else {
                return XCTFail("Expected blank NDJSON records to be rejected, got \(error)")
            }
        }
        XCTAssertEqual(child.interruptionCount, 1)
    }

    func testPythonBridgeRejectsAlreadyObservedTrailingRecordBytes() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        let first = rawFrame(requestID: "vip-1") + Data([0x0a])
        child.setNextResponseChunks([first + rawFrame(requestID: "vip-unsolicited") + Data([0x0a])])
        XCTAssertThrowsError(try bridge.search(query: "coalesced", topK: 1)) { error in
            guard case BridgeError.invalidEnvelope = error else {
                return XCTFail("Expected coalesced trailing bytes to be rejected, got \(error)")
            }
        }
        XCTAssertEqual(child.interruptionCount, 1)
    }

    func testBridgeRequestPreflightRejectsUnknownOperationsAndMissingRequiredArguments() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let settings = BridgeStartupSettings(pythonPath: "/fake/python")
        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "unknown_operation", arguments: [:]))
        XCTAssertThrowsError(try bridge.run(settings: settings, operation: "search", arguments: ["top_k": 5]))
        XCTAssertTrue(child.requests.isEmpty, "Invalid local requests must be rejected before the first pipe write.")
        XCTAssertEqual(child.interruptionCount, 0)
    }

    func testBridgeRequestPreflightRejectsOutOfRangeAndWrongVariantArguments() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let settings = BridgeStartupSettings(pythonPath: "/fake/python")
        for topK in [0, 101] {
            XCTAssertThrowsError(try bridge.run(settings: settings, operation: "search", arguments: ["query": "q", "top_k": topK]))
        }
        XCTAssertThrowsError(try bridge.run(
            settings: settings, operation: "search", arguments: ["query": "q", "metadata_filter": []]
        ))
        XCTAssertThrowsError(try bridge.run(
            settings: settings, operation: "inspect_visual_evidence", arguments: ["candidates": [], "include_images": "yes"]
        ))
        XCTAssertTrue(child.requests.isEmpty)
        XCTAssertEqual(child.interruptionCount, 0)
    }

    func testSourceIdentityPlaybackRequiresOccurrenceRevisionPairBeforeWrite() throws {
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "vip-pair", operation: "source_identity_playback", arguments: ["occurrence_id": "occ-1"]
        )) { error in
            guard case BridgeError.invalidArguments = error else {
                return XCTFail("Expected missing revision pair to fail preflight, received \(error)")
            }
        }
        XCTAssertNoThrow(try BridgeRequestContract.encode(
            requestID: "vip-pair", operation: "source_identity_playback",
            arguments: ["occurrence_id": "occ-1", "source_revision_id": "rev-1"]
        ))
    }

    func testWindowReferenceOperationsHaveTypedRequestContracts() throws {
        XCTAssertNoThrow(try BridgeRequestContract.encode(
            requestID: "vip-window-list", operation: "collection_list_references",
            arguments: ["collection_id": "collection-1", "limit": 50, "offset": 0]
        ))
        XCTAssertNoThrow(try BridgeRequestContract.encode(
            requestID: "vip-window-remove", operation: "collection_remove_window",
            arguments: ["collection_id": "collection-1", "selection_id": "selection-1"]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "vip-window-list", operation: "collection_list_references", arguments: [:]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "vip-window-remove", operation: "collection_remove_window",
            arguments: ["collection_id": "collection-1"]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "vip-window-list", operation: "collection_list_references",
            arguments: ["collection_id": "collection-1", "limit": 101, "offset": 0]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "vip-window-list", operation: "collection_list_references",
            arguments: ["collection_id": "collection-1", "limit": 50, "offset": -1]
        ))
    }

    func testSavedWindowReferenceDecoderPreservesExactOriginalIdentityAndRejectsQueryMismatch() throws {
        let record = savedWindowReferenceRecord()
        let data = try JSONSerialization.data(withJSONObject: record)
        let reference = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: data)
        XCTAssertEqual(reference.selection_id, "selection-window-1")
        XCTAssertEqual(reference.original_query, "saved dance phrase")
        XCTAssertEqual(reference.original_rank, 4)
        XCTAssertEqual(reference.evidence_class, "MATCHED")
        XCTAssertEqual(reference.hit_key.startPTS, 9_007_199_254_740_993)
        XCTAssertEqual(reference.hit_key.endPTSExclusive, 9_007_199_254_741_993)
        XCTAssertEqual(reference.hit_key.streamIndex, 2)
        XCTAssertEqual(reference.hit_key.sourceSHA256, String(repeating: "a", count: 64))

        var invalid = record
        invalid["original_query"] = "a different query"
        XCTAssertThrowsError(try JSONDecoder().decode(
            BridgeSavedWindowReference.self,
            from: JSONSerialization.data(withJSONObject: invalid)
        ))
    }

    @MainActor
    func testOpeningCollectionLoadsHistoricalWindowReferencesAndPreservesPointSelections() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame(selections: [pointSelectionRecord()])],
            [try collectionReferencesFrame([savedWindowReferenceRecord()])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let collection = BridgeCollection(
            collection_id: "collection-window-1", title: "Saved moments",
            created_at: "2026-12-14T00:00:00Z", updated_at: "2026-12-14T00:00:00Z"
        )

        model.openCollection(collection)
        await waitForModelIdle(model)

        XCTAssertEqual(model.savedWindowReferences.count, 1)
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["point-selection-1"])
        XCTAssertEqual(model.savedWindowReferences[0].hit_key.occurrenceID, "occurrence-original-1")
        XCTAssertEqual(model.savedWindowReferences[0].hit_key.sourceRevisionID, "source-revision-1")
        XCTAssertEqual(model.savedWindowReferences[0].hit_key.timebaseDen, 30000)
        XCTAssertTrue(model.status.contains("historical records"))
        XCTAssertTrue(model.status.contains("total coverage not reported"))
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, [
            "collection_detail", "collection_list_references",
        ])
        let listRequest = try XCTUnwrap(child.requests.last)
        let arguments = try XCTUnwrap(listRequest["arguments"] as? [String: Any])
        XCTAssertEqual(arguments["collection_id"] as? String, "collection-window-1")
        XCTAssertEqual(arguments["limit"] as? Int, 50)
        XCTAssertEqual(arguments["offset"] as? Int, 0)
    }

    @MainActor
    func testFailedCollectionOpenKeepsPriorSelectedIdentityTitleAndRowsTogether() async throws {
        let scenarios: [([String: Any], [[String: Any]])] = [
            (pointSelectionRecord(selectionID: "point-b", collectionID: "collection-b"),
             [savedWindowReferenceRecord(selectionID: "window-b", collectionID: "collection-b")]),
            (pointSelectionRecord(selectionID: "point-foreign", collectionID: "collection-a"),
             [savedWindowReferenceRecord(selectionID: "window-b", collectionID: "collection-b")]),
            (pointSelectionRecord(selectionID: "point-b", collectionID: "collection-b"),
             [savedWindowReferenceRecord(selectionID: "window-foreign", collectionID: "collection-a")]),
        ]

        for (index, scenario) in scenarios.enumerated() {
            let child = ControlledBridgeChild()
            let model = DiscoveryModel(bridge: PythonBridge(controller: child))
            let collectionA = BridgeCollection(collection_id: "collection-a", title: "Collection A",
                                               created_at: "now", updated_at: "now")
            let collectionB = BridgeCollection(collection_id: "collection-b", title: "Collection B",
                                               created_at: "now", updated_at: "now")
            child.setResponseSequence([
                [try collectionDetailFrame(collectionID: "collection-a", title: "Collection A",
                                           selections: [pointSelectionRecord(selectionID: "point-a", collectionID: "collection-a")])],
                [try collectionReferencesFrame([savedWindowReferenceRecord(selectionID: "window-a", collectionID: "collection-a")])],
            ])
            model.openCollection(collectionA)
            await waitForModelIdle(model)
            XCTAssertEqual(model.selectedCollection?.collection_id, "collection-a")
            XCTAssertEqual(model.collectionTitle, "Collection A")

            let detailCollectionID = index == 0 ? "collection-a" : "collection-b"
            child.setResponseSequence([
                [try collectionDetailFrame(collectionID: detailCollectionID, title: "Collection B", selections: [scenario.0])],
                [try collectionReferencesFrame(scenario.1)],
            ])
            model.openCollection(collectionB)
            await waitForModelIdle(model)

            XCTAssertEqual(model.selectedCollection?.collection_id, "collection-a")
            XCTAssertEqual(model.collectionTitle, "Collection A")
            XCTAssertEqual(model.savedSelections.map(\.selection_id), ["point-a"])
            XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["window-a"])
        }
    }

    @MainActor
    func testCollectionIdentityDoesNotSwitchUntilBothBRowsAreAccepted() async throws {
        let child = ControlledBridgeChild()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let collectionA = BridgeCollection(collection_id: "collection-a", title: "Collection A",
                                           created_at: "now", updated_at: "now")
        let collectionB = BridgeCollection(collection_id: "collection-b", title: "Collection B",
                                           created_at: "now", updated_at: "now")
        child.setResponseSequence([
            [try collectionDetailFrame(collectionID: "collection-a", title: "Collection A",
                                       selections: [pointSelectionRecord(selectionID: "point-a", collectionID: "collection-a")])],
            [try collectionReferencesFrame([savedWindowReferenceRecord(selectionID: "window-a", collectionID: "collection-a")])],
        ])
        model.openCollection(collectionA)
        await waitForModelIdle(model)

        let barrier = AsyncResponseGate()
        model.collectionResponseBarrierForTesting = { await barrier.block() }
        child.setResponseSequence([
            [try collectionDetailFrame(collectionID: "collection-b", title: "Collection B",
                                       selections: [pointSelectionRecord(selectionID: "point-b", collectionID: "collection-b")])],
            [try collectionReferencesFrame([savedWindowReferenceRecord(selectionID: "window-b", collectionID: "collection-b")])],
        ])
        model.openCollection(collectionB)
        await barrier.waitUntilBlocked()
        XCTAssertEqual(model.selectedCollection?.collection_id, "collection-a")
        XCTAssertEqual(model.collectionTitle, "Collection A")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["point-a"])
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["window-a"])

        model.collectionResponseBarrierForTesting = nil
        await barrier.release()
        await waitForModelIdle(model)
        XCTAssertEqual(model.selectedCollection?.collection_id, "collection-b")
        XCTAssertEqual(model.collectionTitle, "Collection B")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["point-b"])
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["window-b"])
    }

    @MainActor
    func testRemovingWindowReferenceUsesItsCollectionAndSelectionIDsOnly() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame()],
            [try collectionReferencesFrame([savedWindowReferenceRecord()])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let collection = BridgeCollection(
            collection_id: "collection-window-1", title: "Saved moments",
            created_at: "2026-12-14T00:00:00Z", updated_at: "2026-12-14T00:00:00Z"
        )
        model.openCollection(collection)
        await waitForModelIdle(model)
        child.setResponseSequence([
            [try wireFrame(["status": "OK"])],
            [try collectionReferencesFrame([])],
        ])

        model.removeWindowReference(try XCTUnwrap(model.savedWindowReferences.first))
        await waitForModelIdle(model)

        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        let operations = child.requests.compactMap { $0["operation"] as? String }
        XCTAssertEqual(operations, [
            "collection_detail", "collection_list_references", "collection_remove_window", "collection_list_references",
        ])
        let removal = child.requests[2]
        let arguments = try XCTUnwrap(removal["arguments"] as? [String: Any])
        XCTAssertEqual(arguments["collection_id"] as? String, "collection-window-1")
        XCTAssertEqual(arguments["selection_id"] as? String, "selection-window-1")
    }

    @MainActor
    func testAcceptedWindowRemovalStaysNonactionableWhenReferenceRefreshFails() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame()],
            [try collectionReferencesFrame([savedWindowReferenceRecord()])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.openCollection(BridgeCollection(collection_id: "collection-window-1", title: "Saved",
                                              created_at: "now", updated_at: "now"))
        await waitForModelIdle(model)
        let reference = try XCTUnwrap(model.savedWindowReferences.first)
        child.setResponseSequence([[try wireFrame(["status": "OK"])],
                                   [try wireFrame(["status": "ERROR", "error_code": "REFRESH_FAILED"]) ]])

        model.removeWindowReference(reference)
        await waitForModelIdle(model)

        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertTrue(model.status.contains("mutation accepted, refresh unsuccessful"))
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }.suffix(2),
                       ["collection_remove_window", "collection_list_references"])
    }

    @MainActor
    func testWindowRemovalRefreshCannotRestoreRecordsAfterStartupContextReplacement() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame(collectionID: "collection-window-1", title: "Saved",
                                       selections: [pointSelectionRecord(collectionID: "collection-window-1")])],
            [try collectionReferencesFrame([savedWindowReferenceRecord()])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let collection = BridgeCollection(collection_id: "collection-window-1", title: "Saved",
                                          created_at: "now", updated_at: "now")
        model.openCollection(collection)
        await waitForModelIdle(model)
        let reference = try XCTUnwrap(model.savedWindowReferences.first)
        XCTAssertEqual(model.savedSelections.count, 1)

        child.setResponseSequence([
            [try wireFrame(["status": "OK"])],
            [try collectionReferencesFrame([])],
        ])
        let reloadGate = AsyncResponseGate()
        var responseCount = 0
        model.collectionResponseBarrierForTesting = {
            responseCount += 1
            if responseCount == 2 { await reloadGate.block() }
        }
        model.removeWindowReference(reference)
        await reloadGate.waitUntilBlocked()

        model.projectRoot = "/replacement-context"
        XCTAssertNil(model.selectedCollection)
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        model.status = "Current context status"

        let replacementGate = AsyncResponseGate()
        model.collectionResponseBarrierForTesting = { await replacementGate.block() }
        child.setResponseSequence([
            [try collectionDetailFrame(collectionID: "collection-current", title: "Current")],
            [try collectionReferencesFrame([savedWindowReferenceRecord(selectionID: "window-current",
                                                                         collectionID: "collection-current")])],
        ])
        model.openCollection(BridgeCollection(collection_id: "collection-current", title: "Current",
                                              created_at: "now", updated_at: "now"))
        await replacementGate.waitUntilBlocked()

        await reloadGate.release()
        for _ in 0..<10_000 where model.isWorking { await Task.yield() }
        XCTAssertTrue(model.isWorking, "Stale removal/reload completion must not clear the replacement open operation.")
        XCTAssertNil(model.selectedCollection)
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertEqual(model.status, "Current context status")

        model.collectionResponseBarrierForTesting = nil
        await replacementGate.release()
        await waitForModelIdle(model)
        XCTAssertEqual(model.selectedCollection?.collection_id, "collection-current")
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["window-current"])
    }

    @MainActor
    func testSaveCurrentCandidateAllowsOnlyExplicitLegacyPointProvenance() async throws {
        let pointChild = ControlledBridgeChild()
        let savedPoint = pointSelectionRecord(selectionID: "saved-point", collectionID: "collection-1")
        let preexistingPoint = pointSelectionRecord(selectionID: "existing-point", collectionID: "collection-1")
        pointChild.setResponseSequence([
            [try wireFrame(["status": "OK", "selection": savedPoint])],
            [try collectionDetailFrame(collectionID: "collection-1", title: "Refreshed after save",
                                       selections: [savedPoint, preexistingPoint])],
            [try collectionReferencesFrame([savedWindowReferenceRecord(selectionID: "existing-window",
                                                                         collectionID: "collection-1")])],
        ])
        let pointModel = DiscoveryModel(bridge: PythonBridge(controller: pointChild))
        pointModel.selectedCollection = BridgeCollection(collection_id: "collection-1", title: "Saved",
                                                         created_at: "now", updated_at: "now")
        try acceptPointCandidate(pointModel)
        pointModel.saveCurrentCandidate()
        await waitForModelIdle(pointModel)
        XCTAssertEqual(pointChild.requests.compactMap { $0["operation"] as? String },
                       ["collection_add_candidate", "collection_detail", "collection_list_references"])
        XCTAssertEqual(pointModel.selectedCollection?.title, "Refreshed after save",
                       "The collection detail response, rather than the immediate mutation response, must be adopted.")
        XCTAssertEqual(pointModel.savedSelections.map(\.selection_id), ["saved-point", "existing-point"],
                       "The full refreshed POINT collection must include the newly saved and preexisting selections.")
        XCTAssertEqual(pointModel.savedWindowReferences.map(\.selection_id), ["existing-window"],
                       "The post-save reference refresh must preserve existing WINDOW evidence.")

        let legacyChild = ControlledBridgeChild()
        let legacyModel = DiscoveryModel(bridge: PythonBridge(controller: legacyChild))
        legacyModel.selectedCollection = BridgeCollection(collection_id: "collection-1", title: "Saved",
                                                          created_at: "now", updated_at: "now")
        try acceptPointCandidate(legacyModel, representation: nil, candidateType: "POINT")
        legacyModel.selectedCandidate = legacyModel.candidates.first
        legacyModel.saveCurrentCandidate()
        await waitForModelIdle(legacyModel)
        XCTAssertEqual(legacyChild.requests.first?["operation"] as? String, "collection_add_candidate")

        for (representation, candidateType) in [(Optional("VIDEO_WINDOW"), Optional("POINT")),
                                                 (Optional("POINT"), Optional<String>.none),
                                                 (Optional<String>.none, Optional<String>.none)] {
            let child = ControlledBridgeChild()
            let model = DiscoveryModel(bridge: PythonBridge(controller: child))
            model.selectedCollection = BridgeCollection(collection_id: "collection-1", title: "Saved",
                                                         created_at: "now", updated_at: "now")
            try acceptPointCandidate(model, representation: representation, candidateType: candidateType)
            model.saveCurrentCandidate()
            await waitForModelIdle(model)
            XCTAssertTrue(child.requests.isEmpty, "Unverified or non-POINT candidates must not be saved.")
        }
    }

    @MainActor
    func testHistoricalWindowReferenceDoesNotTriggerLiveSaveSearchOrMedia() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame()],
            [try collectionReferencesFrame([savedWindowReferenceRecord()])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let collection = BridgeCollection(collection_id: "collection-window-1", title: "Saved",
                                          created_at: "now", updated_at: "now")
        model.openCollection(collection)
        await waitForModelIdle(model)
        model.saveCurrentCandidate()
        await waitForModelIdle(model)
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String },
                       ["collection_detail", "collection_list_references"])
        XCTAssertEqual(model.savedWindowReferences.count, 1)
    }

    @MainActor
    func testCollectionListRejectsSuccessAfterStartupContextABAAndPreservesNewOperationOwnership() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionListFrame([["collection_id": "stale", "title": "Stale",
                                                               "created_at": "now", "updated_at": "now"]])])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.collections = [BridgeCollection(collection_id: "current", title: "Current",
                                              created_at: "now", updated_at: "now")]
        model.status = "Current status"
        model.loadCollections()
        let firstExchangeEntered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(firstExchangeEntered)

        model.projectRoot = "/context-b"
        model.projectRoot = ""
        model.status = "Current status"
        XCTAssertFalse(model.isWorking, "Startup-context invalidation must release the old collection operation.")
        child.setNextResponseChunks([try collectionListFrame([])])
        child.blockNextExchange()
        model.loadCollections()
        let secondExchangeEntered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(secondExchangeEntered)

        child.releaseBlockedExchange()
        for _ in 0..<10_000 where child.requestConfigurations.count < 2 { await Task.yield() }
        XCTAssertTrue(model.isWorking, "A stale completion must not clear the newer collection operation's working state.")
        XCTAssertTrue(model.collections.isEmpty, "Startup-context replacement retires the old list while the new response is pending.")
        XCTAssertEqual(model.status, "Current status")
        child.releaseBlockedExchange()
        await waitForModelIdle(model)
        XCTAssertTrue(model.collections.isEmpty)
        XCTAssertTrue(model.status.contains("Showing 0 collections"))
    }

    @MainActor
    func testStaleSuccessfulCollectionResponseCannotOverwriteNewContextOrOperation() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionListFrame([[
            "collection_id": "stale", "title": "Stale", "created_at": "now", "updated_at": "now",
        ]])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.collections = [BridgeCollection(collection_id: "preserved", title: "Preserved",
                                              created_at: "now", updated_at: "now")]
        model.status = "Before context change"
        let barrier = AsyncResponseGate()
        model.collectionResponseBarrierForTesting = { await barrier.block() }

        model.loadCollections()
        await barrier.waitUntilBlocked()
        model.projectRoot = "/context-b"
        model.projectRoot = ""
        let selected = BridgeCollection(collection_id: "new-selection", title: "New selection",
                                        created_at: "now", updated_at: "now")
        model.selectedCollection = selected
        model.status = "Current response pending"
        model.collectionResponseBarrierForTesting = nil

        child.setNextResponseChunks([try collectionListFrame([[
            "collection_id": "current", "title": "Current", "created_at": "now", "updated_at": "now",
        ]])])
        child.blockNextExchange()
        model.loadCollections()
        let currentExchangeEntered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(currentExchangeEntered)

        await barrier.release()
        for _ in 0..<10_000 where model.isWorking { await Task.yield() }
        XCTAssertTrue(model.isWorking, "Stale completion must not release the current collection operation.")
        XCTAssertTrue(model.collections.isEmpty, "A stale completion cannot restore retired collection rows.")
        XCTAssertEqual(model.selectedCollection?.collection_id, "new-selection")
        XCTAssertEqual(model.status, "Current response pending")

        child.releaseBlockedExchange()
        await waitForModelIdle(model)
        XCTAssertEqual(model.collections.map(\.collection_id), ["current"])
        XCTAssertEqual(model.selectedCollection?.collection_id, "new-selection")
        XCTAssertTrue(model.status.contains("Showing 1 collection"))
    }

    @MainActor
    func testCollectionOpenRejectsStaleErrorAfterStartupContextChange() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([Data("not-json".utf8)])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.status = "Current status"
        let collection = BridgeCollection(collection_id: "old", title: "Old",
                                          created_at: "now", updated_at: "now")
        model.openCollection(collection)
        let exchangeEntered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(exchangeEntered)
        model.projectRoot = "/new-context"
        let current = BridgeCollection(collection_id: "current", title: "Current",
                                       created_at: "now", updated_at: "now")
        model.selectedCollection = current
        model.savedSelections = [BridgeSavedSelection(selection_id: "preserved", collection_id: "current",
            occurrence_id: "occ", revision_id: "rev", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 1, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)]
        model.status = "Current status"
        child.releaseBlockedExchange()
        await waitForModelIdle(model)
        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["preserved"])
        XCTAssertEqual(model.status, "Current status")
    }

    @MainActor
    func testCreateCollectionDoesNotReassignPreviousRowsToNewCollection() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionDetailFrame(collectionID: "previous", title: "Previous",
                                       selections: [pointSelectionRecord(collectionID: "previous")])],
            [try collectionReferencesFrame([savedWindowReferenceRecord(collectionID: "previous")])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.openCollection(BridgeCollection(collection_id: "previous", title: "Previous",
                                               created_at: "now", updated_at: "now"))
        await waitForModelIdle(model)
        XCTAssertEqual(model.savedSelections.count, 1)
        XCTAssertEqual(model.savedWindowReferences.count, 1)
        child.setResponseSequence([
            [try collectionMutationFrame(collectionID: "created", title: "New collection")],
            [try collectionListFrame([collectionRecord(collectionID: "created", title: "New collection")])],
        ])
        model.collectionTitle = "New collection"

        model.createCollection()
        await waitForModelIdle(model)

        XCTAssertEqual(model.selectedCollection?.collection_id, "created")
        XCTAssertEqual(model.collectionTitle, "New collection")
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String },
                       ["collection_detail", "collection_list_references", "collection_create", "collection_list"])
    }

    @MainActor
    func testRenameRejectsReturnedIdentityMismatchAndPreservesBoundRows() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionMutationFrame(collectionID: "wrong", title: "Renamed")])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        model.savedSelections = [BridgeSavedSelection(selection_id: "owned", collection_id: "current",
            occurrence_id: "occ", revision_id: "rev", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 1, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)]
        model.collectionTitle = "Renamed"

        model.renameCollection()
        await waitForModelIdle(model)

        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.selectedCollection?.title, "Current")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["owned"])
        XCTAssertEqual(model.collectionTitle, "Renamed")
        XCTAssertNotEqual(model.status, "Collection renamed.")
    }

    @MainActor
    func testRenameAcceptedIdentityPreservesRowsBoundToSameCollection() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionMutationFrame(collectionID: "current", title: "Renamed")],
            [try collectionListFrame([collectionRecord(collectionID: "current", title: "Renamed")])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        model.savedSelections = [BridgeSavedSelection(selection_id: "owned", collection_id: "current",
            occurrence_id: "occ", revision_id: "rev", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 1, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)]
        model.collectionTitle = "Renamed"

        model.renameCollection()
        await waitForModelIdle(model)

        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.selectedCollection?.title, "Renamed")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["owned"])
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, ["collection_rename", "collection_list"])
        XCTAssertTrue(model.status.contains("collection list refreshed"))
    }

    @MainActor
    func testPointRemovalRequiresSelectionOwnedByCurrentCollection() async throws {
        let child = ControlledBridgeChild()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        let foreign = BridgeSavedSelection(selection_id: "foreign", collection_id: "other",
            occurrence_id: "occ", revision_id: "rev", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 1, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)

        model.removeSelection(foreign)
        await waitForModelIdle(model)

        XCTAssertTrue(child.requests.isEmpty)
    }

    @MainActor
    func testPointRemovalAcceptsOnlyCurrentOwnedRowAndRefreshesEvidence() async throws {
        let child = ControlledBridgeChild()
        let current = pointSelectionRecord(selectionID: "owned", collectionID: "current")
        child.setResponseSequence([
            [try wireFrame(["status": "OK"])],
            [try collectionDetailFrame(collectionID: "current", title: "Current")],
            [try collectionReferencesFrame([])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self,
            from: JSONSerialization.data(withJSONObject: current))
        model.savedSelections = [selection]

        model.removeSelection(selection)
        await waitForModelIdle(model)

        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String },
                       ["collection_remove_selection", "collection_detail", "collection_list_references"])
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.status.contains("evidence refreshed"))
    }

    @MainActor
    func testAcceptedPointRemovalStaysNonactionableWhenEvidenceRefreshFails() async throws {
        let child = ControlledBridgeChild()
        let record = pointSelectionRecord(selectionID: "owned", collectionID: "current")
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self,
            from: JSONSerialization.data(withJSONObject: record))
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        model.savedSelections = [selection]
        child.setResponseSequence([[try wireFrame(["status": "OK"])],
                                   [try wireFrame(["status": "ERROR", "error_code": "DETAIL_REFRESH_FAILED"]) ]])

        model.removeSelection(selection)
        await waitForModelIdle(model)

        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.status.contains("mutation accepted, refresh unsuccessful"))
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String },
                       ["collection_remove_selection", "collection_detail"])
    }

    @MainActor
    func testCreateCompletionAfterStartupContextReplacementCannotSelectOldContextCollection() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionMutationFrame(collectionID: "stale", title: "Stale")])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.collectionTitle = "Stale"
        model.status = "Before"

        model.createCollection()
        let entered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(entered)
        model.projectRoot = "/replacement-context"
        model.projectRoot = ""
        model.status = "Replacement status"
        child.releaseBlockedExchange()
        for _ in 0..<10_000 { await Task.yield() }

        XCTAssertNil(model.selectedCollection)
        XCTAssertTrue(model.collections.isEmpty)
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertEqual(model.status, "Replacement status")
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, ["collection_create"])
    }

    @MainActor
    func testStaleRenameSuccessAfterStartupContextABACannotReplaceCurrentCollection() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try collectionMutationFrame(collectionID: "old", title: "Renamed")])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "old", title: "Old",
                                                     created_at: "now", updated_at: "now")
        model.collectionTitle = "Renamed"
        model.renameCollection()
        let entered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(entered)

        model.projectRoot = "/context-b"
        model.projectRoot = ""
        let current = BridgeCollection(collection_id: "current", title: "Current",
                                       created_at: "now", updated_at: "now")
        model.selectedCollection = current
        model.collectionTitle = "Current"
        model.status = "Current context status"
        child.releaseBlockedExchange()
        for _ in 0..<10_000 { await Task.yield() }

        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.collectionTitle, "Current")
        XCTAssertEqual(model.status, "Current context status")
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, ["collection_rename"])
    }

    @MainActor
    func testStalePointRemovalFailureAfterContextReplacementCannotOverwriteCurrentState() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([Data("not-json".utf8)])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let oldCollection = BridgeCollection(collection_id: "old", title: "Old",
                                             created_at: "now", updated_at: "now")
        model.selectedCollection = oldCollection
        let oldSelection = BridgeSavedSelection(selection_id: "old-selection", collection_id: "old",
            occurrence_id: "old-occ", revision_id: "old-rev", source_sha256: String(repeating: "a", count: 64),
            stream_index: 0, pts: 1, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)
        model.savedSelections = [oldSelection]
        model.removeSelection(oldSelection)
        let entered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(entered)

        model.projectRoot = "/new-context"
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        let currentSelection = BridgeSavedSelection(selection_id: "current-selection", collection_id: "current",
            occurrence_id: "current-occ", revision_id: "current-rev", source_sha256: String(repeating: "b", count: 64),
            stream_index: 0, pts: 2, timebase_num: 1, timebase_den: 30, generation_id: nil,
            semantic_space_id: nil, source_availability: nil, current_identity_state: nil, index_evidence_state: nil)
        model.savedSelections = [currentSelection]
        model.status = "Current context status"
        child.releaseBlockedExchange()
        for _ in 0..<10_000 { await Task.yield() }

        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.savedSelections.map(\.selection_id), ["current-selection"])
        XCTAssertEqual(model.status, "Current context status")
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, ["collection_remove_selection"])
    }

    @MainActor
    func testStalePointSaveSuccessAfterStartupContextABAIsIgnored() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try wireFrame(["status": "OK",
            "selection": pointSelectionRecord(collectionID: "old")])])
        child.blockNextExchange()
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.selectedCollection = BridgeCollection(collection_id: "old", title: "Old",
                                                     created_at: "now", updated_at: "now")
        try acceptPointCandidate(model)
        model.saveCurrentCandidate()
        let entered = await Task.detached { child.waitForExchange(timeout: 5) }.value
        XCTAssertTrue(entered)

        model.projectRoot = "/context-b"
        model.projectRoot = ""
        model.selectedCollection = BridgeCollection(collection_id: "current", title: "Current",
                                                     created_at: "now", updated_at: "now")
        model.collectionTitle = "Current"
        model.status = "Current context status"
        child.releaseBlockedExchange()
        for _ in 0..<10_000 { await Task.yield() }

        XCTAssertEqual(model.selectedCollection?.collection_id, "current")
        XCTAssertEqual(model.collectionTitle, "Current")
        XCTAssertEqual(model.status, "Current context status")
        XCTAssertEqual(child.requests.compactMap { $0["operation"] as? String }, ["collection_add_candidate"])
    }

    @MainActor
    func testAcceptedCreateWithFailedRefreshKeepsNewEmptyCollectionAndReportsPartialOutcome() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try collectionMutationFrame(collectionID: "created", title: "New collection")],
            [try wireFrame(["status": "OK", "collections": "malformed"])],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        model.collectionTitle = "New collection"

        model.createCollection()
        await waitForModelIdle(model)

        XCTAssertEqual(model.selectedCollection?.collection_id, "created")
        XCTAssertEqual(model.collectionTitle, "New collection")
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertTrue(model.savedWindowReferences.isEmpty)
        XCTAssertTrue(model.status.contains("mutation accepted, refresh unsuccessful"))
    }

    @MainActor
    func testMediaStatusShowsMetadataEligibilityAndValidZeroCounts() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaStatusFrame(declaredCount: 0)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadMediaStatus()
        await waitForModelIdle(model)

        XCTAssertEqual(child.requests.first?["operation"] as? String, "media_status")
        XCTAssertEqual(child.requests.count, 1, "Metadata status must not fan out into catalog, source media, search or playback operations.")
        XCTAssertEqual((child.requests.first?["arguments"] as? [String: Any])?.count, 0)
        XCTAssertTrue(model.mediaStatusSummary.contains("AVAILABLE"))
        XCTAssertTrue(model.mediaStatusSummary.contains("0 declared"))
        XCTAssertEqual(model.mediaOperationEligibility["media_status"], "AVAILABLE")
        XCTAssertEqual(model.mediaOperationEligibility["media_catalog"], "AVAILABLE")
        XCTAssertEqual(model.mediaOperationEligibility["media_manifest"], "CONDITIONAL")
        XCTAssertEqual(model.mediaOperationEligibility["media_image"], "CONDITIONAL")
        XCTAssertEqual(model.mediaOperationEligibility["media_prepare"], "UNAVAILABLE")
    }

    @MainActor
    func testMediaStatusUnavailableAndExpiredAuthorityDoNotAppearAsZeroCounts() async throws {
        for (status, code, expected) in [("UNAVAILABLE", "MEDIA_PRESENTATION_UNCONFIGURED", "UNAVAILABLE"),
                                         ("ERROR", "MEDIA_AUTHORITY_EXPIRED", "ERROR")] {
            let child = ControlledBridgeChild()
            child.setNextResponseChunks([try mediaStatusFailureFrame(status: status, code: code)])
            let model = DiscoveryModel(bridge: PythonBridge(controller: child))

            model.loadMediaStatus()
            await waitForModelIdle(model)

            XCTAssertTrue(model.mediaStatusSummary.contains(expected))
            XCTAssertTrue(model.mediaStatusSummary.contains(code))
            XCTAssertFalse(model.mediaStatusSummary.contains("0 declared"))
            XCTAssertTrue(model.mediaOperationEligibility.isEmpty)
        }
    }

    @MainActor
    func testIndexManagerResponseAfterStartupContextChangeCannotRestoreEligibility() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([[try wireFrame([
            "status": "OK", "index_evidence_state": "READY", "source_count": 0,
            "activation_state": "STATUS_ONLY", "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ])], [try wireFrame([
            "status": "OK", "index_evidence_state": "CURRENT", "source_count": 0,
            "activation_state": "STATUS_ONLY", "mutation_capability": "UNAVAILABLE",
            "reconciliation_preview": [],
        ])]])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let previousEligibility = model.indexMutationCapability
        let staleGate = AsyncResponseGate()
        model.indexManagerResponseBarrierForTesting = { await staleGate.block() }

        model.loadIndexManager()
        await staleGate.waitUntilBlocked()
        model.projectRoot = "/replacement-context"
        model.projectRoot = "" // Context ABA: the same settings do not revive old ownership.
        model.status = "Current context status"
        let currentGate = AsyncResponseGate()
        model.indexManagerResponseBarrierForTesting = { await currentGate.block() }
        model.loadIndexManager()
        await currentGate.waitUntilBlocked()

        await staleGate.release()
        for _ in 0..<10_000 { await Task.yield() }
        XCTAssertTrue(model.isWorking, "The stale completion cannot clear the newer request's working state.")
        XCTAssertEqual(model.indexMutationCapability, previousEligibility)
        XCTAssertFalse(model.indexSummary.contains("READY"))
        XCTAssertEqual(model.status, "Current context status")

        model.indexManagerResponseBarrierForTesting = nil
        await currentGate.release()
        await waitForModelIdle(model)

        XCTAssertEqual(model.indexMutationCapability, "UNAVAILABLE")
        XCTAssertTrue(model.indexSummary.contains("CURRENT"))
    }

    @MainActor
    func testIndexManagerMalformedInnerStatusCannotGrantEligibility() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try wireFrame([
            "status": "ERROR", "index_evidence_state": "READY", "source_count": 0,
            "activation_state": "STATUS_ONLY", "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadIndexManager()
        await waitForModelIdle(model)

        XCTAssertNotEqual(model.indexMutationCapability, "AUTHORIZED_SYNTHETIC_RECOVERY")
        XCTAssertTrue(model.indexSummary.localizedCaseInsensitiveContains("unavailable")
                      || model.indexSummary.localizedCaseInsensitiveContains("error"))
    }

    @MainActor
    func testIndexManagerValidZeroIsDistinctFromFailureAndStatusCannotGrantMutationAuthority() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try wireFrame([
            "status": "OK", "index_evidence_state": "READY", "source_count": 0,
            "activation_state": "STATUS_ONLY", "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ])])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadIndexManager()
        await waitForModelIdle(model)

        XCTAssertTrue(model.indexSummary.contains("READY"))
        XCTAssertTrue(model.indexSummary.contains("0 sources"))
        XCTAssertEqual(model.indexMutationCapability, "AUTHORIZED_SYNTHETIC_RECOVERY")
        XCTAssertFalse(model.indexReconciliationAuthorizedAtStartup,
                       "A displayed capability is informational and cannot grant a mutation path.")
        model.reconcileIndex()
        XCTAssertFalse(child.requests.contains { $0["operation"] as? String == "index_manager_reconcile" },
                       "Normal native startup has no recovery binding, so status cannot dispatch mutation.")
    }

    @MainActor
    func testIndexManagerOuterFailureCannotGrantEligibilityFromSuccessShapedResult() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try wireFrame([
            "status": "OK", "index_evidence_state": "READY", "source_count": 0,
            "activation_state": "STATUS_ONLY", "mutation_capability": "AUTHORIZED_SYNTHETIC_RECOVERY",
            "reconciliation_preview": [],
        ], envelopeStatus: "ERROR")])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadIndexManager()
        await waitForModelIdle(model)

        XCTAssertNotEqual(model.indexMutationCapability, "AUTHORIZED_SYNTHETIC_RECOVERY")
        XCTAssertTrue(model.indexSummary.localizedCaseInsensitiveContains("unavailable"))
    }

    @MainActor
    func testIndexManagerFailureReplacesStaleReconciliationFooterStatus() async throws {
        let child = ControlledBridgeChild()
        child.setResponseSequence([
            [try wireFrame([
                "status": "OK", "index_evidence_state": "READY", "source_count": 4,
                "activation_state": "STATUS_ONLY", "mutation_capability": "UNAVAILABLE",
                "reconciliation_preview": [["source_id": "synthetic"]],
            ])],
            [try wireFrame(["status": "ERROR", "error_code": "INDEX_UNAVAILABLE"], envelopeStatus: "ERROR")],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadIndexManager()
        await waitForModelIdle(model)
        XCTAssertTrue(model.status.contains("1 operations"))
        model.loadIndexManager()
        await waitForModelIdle(model)

        XCTAssertTrue(model.status.localizedCaseInsensitiveContains("index status failed"))
        XCTAssertFalse(model.status.contains("1 operations"))
        XCTAssertTrue(model.indexSummary.localizedCaseInsensitiveContains("unavailable"))
    }

    @MainActor
    func testMediaStatusPresentsValidatedIndependentCountsAndRejectsInconsistentCoverage() async throws {
        let child = ControlledBridgeChild()
        let success = try wireFrame([
            "status": "OK", "declared_count": 3,
            "presence_counts": ["PRESENT": 2, "MISSING": 1],
            "index_counts": ["INDEXED": 1, "UNINDEXED": 2],
            "preview_counts": ["READY": 1, "NOT_OBSERVED": 2],
            "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": 3,
                      "archive_coverage_state": "NOT_OBSERVED"],
            "coverage_state": "UNKNOWN",
            "operation_eligibility": ["media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
                "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL", "media_prepare": "UNAVAILABLE"],
        ])
        let invalid = try wireFrame([
            "status": "OK", "declared_count": 3,
            "presence_counts": ["PRESENT": 3], "index_counts": ["INDEXED": 2],
            "preview_counts": ["READY": 3],
            "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": 3,
                      "archive_coverage_state": "NOT_OBSERVED"],
            "coverage_state": "UNKNOWN",
            "operation_eligibility": ["media_status": "AVAILABLE", "media_catalog": "AVAILABLE",
                "media_manifest": "CONDITIONAL", "media_image": "CONDITIONAL", "media_prepare": "UNAVAILABLE"],
        ])
        child.setResponseSequence([[success], [invalid]])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        model.loadMediaStatus()
        await waitForModelIdle(model)
        XCTAssertEqual(model.mediaStatusPresenceCounts, ["PRESENT": 2, "MISSING": 1])
        XCTAssertEqual(model.mediaStatusIndexCounts, ["INDEXED": 1, "UNINDEXED": 2])
        XCTAssertEqual(model.mediaStatusPreviewCounts, ["READY": 1, "NOT_OBSERVED": 2])
        XCTAssertTrue(model.mediaStatusSummary.contains("archive coverage NOT_OBSERVED"))

        model.loadMediaStatus()
        await waitForModelIdle(model)
        XCTAssertTrue(model.mediaStatusSummary.contains("ERROR"))
        XCTAssertTrue(model.mediaStatusPresenceCounts.isEmpty)
    }

    @MainActor
    func testStaleMediaStatusResponseAfterContextReplacementIsIgnored() async throws {
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([try mediaStatusFrame(declaredCount: 0)])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let gate = AsyncResponseGate()
        model.mediaStatusResponseBarrierForTesting = { await gate.block() }

        model.loadMediaStatus()
        await gate.waitUntilBlocked()
        model.projectRoot = "/replacement-context"
        XCTAssertEqual(model.mediaStatusSummary, "Media metadata status has not been checked.")
        model.status = "Current context"
        model.mediaStatusResponseBarrierForTesting = nil
        await gate.release()
        for _ in 0..<10_000 { await Task.yield() }

        XCTAssertEqual(model.mediaStatusSummary, "Media metadata status has not been checked.")
        XCTAssertTrue(model.mediaOperationEligibility.isEmpty)
        XCTAssertEqual(model.status, "Current context")
    }

    func testPythonBridgeBoundsAggregateCoalescedResponseBuffer() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.setNextResponseChunks([rawFrame(requestID: "vip-1") + Data([0x0a]) + Data(repeating: 0x0a, count: 65_536)])
        XCTAssertThrowsError(try bridge.search(query: "aggregate-buffer", topK: 1)) { error in
            guard case BridgeError.responseTooLarge = error else {
                return XCTFail("Expected aggregate responseTooLarge, got \(error)")
            }
        }
        XCTAssertEqual(child.interruptionCount, 1)
    }

    func testPostWriteEOFQuarantinesExactGenerationAndPreventsAnotherWrite() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.failNextWriteAfterAcceptingRequest()
        XCTAssertThrowsError(try bridge.search(query: "uncertain-write", topK: 1))
        let writesAfterFailure = child.requests.count
        XCTAssertEqual(child.interruptionCount, 1, "Post-write EOF makes this generation's stream uncertain.")
        XCTAssertThrowsError(try bridge.search(query: "must-not-write", topK: 1))
        XCTAssertEqual(child.requests.count, writesAfterFailure, "The uncertain generation must not receive another request.")
    }

    func testCommonResponseContractRejectsMissingAndContradictorySuccessResults() throws {
        for result in ["", #",\"result\":{\"status\":\"ERROR\"}"#] {
            let child = ControlledBridgeChild()
            let bridge = PythonBridge(controller: child)
            try bridge.start(configuration: configuration("A"))
            let response = #"{"protocol_version":1,"request_id":"vip-1","status":"OK""# + result + "}\n"
            child.setNextResponseChunks([Data(response.utf8)])
            XCTAssertThrowsError(try bridge.search(query: "bad-success", topK: 1))
            XCTAssertEqual(child.interruptionCount, 1)
        }
    }

    func testCommonResponseContractRequiresStringInnerStatusForEveryOutcome() throws {
        for result in [#"{"payload":1}"#, #"{"status":7}"#] {
            let json = #"{"protocol_version":1,"request_id":"request","status":"OK","result":\#(result)}"#
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: Data(json.utf8))
            XCTAssertThrowsError(try BridgeResponseContract.validate(envelope), "Accepted malformed result: \(result)")
        }
    }

    func testLibraryScopePresenceValidationIsOperationSpecific() throws {
        let libraryJSON = #"{"protocol_version":1,"request_id":"request","status":"OK","result":{"status":"OK","sources":[],"total":0,"offset":0,"scope":null}}"#
        let libraryEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: Data(libraryJSON.utf8))
        XCTAssertThrowsError(try BridgeResponseContract.validate(libraryEnvelope, operation: .library)) { error in
            guard case BridgeError.invalidPayload = error else {
                return XCTFail("Expected explicit null library scope to be rejected, received \(error)")
            }
        }

        let searchJSON = #"{"protocol_version":1,"request_id":"request","status":"OK","result":{"status":"OK","candidates":[],"scope":null}}"#
        let searchEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: Data(searchJSON.utf8))
        XCTAssertNoThrow(try BridgeResponseContract.validate(searchEnvelope, operation: .search))
    }

    func testSearchOperationRejectsStatusOnlySuccessPayload() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.setNextResponseChunks([rawFrame(requestID: "vip-1", result: #"{"status":"OK"}"#) + Data([0x0a])])

        XCTAssertThrowsError(try bridge.search(query: "typed-search", topK: 1)) { error in
            guard case BridgeError.invalidPayload = error else {
                return XCTFail("Expected operation-specific invalidPayload, received \(error)")
            }
        }
    }

    func testPersonalLocalEvidenceValidatesPTSIntervalAndIdentityFields() throws {
        let query = "plié"
        let queryHash = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
        let baseHit: [String: Any] = [
            "rank": 1, "score": 0.5, "generation_id": "generation-1", "revision_id": "revision-1",
            "row_id": 0, "expected_ordinal": 0, "window_fingerprint": "window-1",
            "occurrence_id": "occurrence-1", "source_revision_id": "source-revision-1",
            "source_sha256": String(repeating: "a", count: 64), "stream_index": 0,
            "start_pts": -100, "end_pts_exclusive": 100, "timebase_num": 1001, "timebase_den": 30000,
            "processor_receipt": ["processor_id": "fixture"], "policy": ["policy_id": "fixture"],
            "evidence_class": "MATCHED", "binding_eligible": false,
        ]
        func decode(_ hit: [String: Any], extraResultFields: [String: Any] = [:]) throws -> PersonalLocalSearchResponse {
            var result: [String: Any] = [
                "query_id": "query-1", "snapshot_sha256": String(repeating: "b", count: 64),
                "query_sha256": queryHash, "compatibility_sha256": String(repeating: "c", count: 64),
                "hits": [hit],
            ]
            result.merge(extraResultFields) { _, new in new }
            let response = try JSONSerialization.data(withJSONObject: [
                "protocol_version": 1, "request_id": "vip-semantic", "status": "OK",
                "result": result,
            ], options: [.sortedKeys])
            return try decodePersonalLocalSearchResponse(
                from: response, expectedRequestID: "vip-semantic", submittedQuery: query
            )
        }

        XCTAssertEqual(try decode(baseHit).hits.first?.start_pts, -100, "Negative native PTS values can be valid.")
        var negativeScore = baseHit
        negativeScore["score"] = -0.5
        XCTAssertEqual(try decode(negativeScore).hits.first?.score, -0.5)
        var excessiveScore = baseHit
        excessiveScore["score"] = 1.01
        XCTAssertThrowsError(try decode(excessiveScore))
        var reversedInterval = baseHit
        reversedInterval["end_pts_exclusive"] = -100
        XCTAssertThrowsError(try decode(reversedInterval))
        var invalidTimebase = baseHit
        invalidTimebase["timebase_den"] = 0
        XCTAssertThrowsError(try decode(invalidTimebase))
        var invalidRank = baseHit
        invalidRank["rank"] = 0
        XCTAssertThrowsError(try decode(invalidRank))
        var unsafeFloatPTS = baseHit
        unsafeFloatPTS["start_pts"] = 9_007_199_254_740_993.0
        XCTAssertThrowsError(try decode(unsafeFloatPTS))
        var preciseLargeIntegerPTS = baseHit
        preciseLargeIntegerPTS["start_pts"] = Int64(9_007_199_254_740_993)
        preciseLargeIntegerPTS["end_pts_exclusive"] = Int64(9_007_199_254_741_993)
        XCTAssertEqual(try decode(preciseLargeIntegerPTS).hits.first?.start_pts, 9_007_199_254_740_993)
    }

    func testClosureWireCasesMatchSwiftResponseContract() throws {
        let fixture = try String(contentsOf: URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
            .appendingPathComponent("tests/contracts/bridge_wire/closure-cases.jsonl"), encoding: .utf8)
        let lines = fixture.split(whereSeparator: \.isNewline)
        XCTAssertEqual(lines.count, 17)
        for line in lines {
            let record = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(line.utf8)) as? [String: Any])
            let shouldPass = try XCTUnwrap(record["valid"] as? Bool)
            let operation = (record["operation"] as? String).flatMap(BridgeOperation.init(rawValue:))
            let envelopeData = try JSONSerialization.data(withJSONObject: try XCTUnwrap(record["envelope"]))
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: envelopeData)
            if shouldPass {
                XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: operation), "\(record["case"] ?? "case")")
            } else {
                XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: operation), "\(record["case"] ?? "case")")
            }
        }
    }

    func testMismatchedEnvelopeQuarantinesItsGenerationAndTypedDenialDoesNot() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.setNextResponseChunks([rawFrame(requestID: "vip-wrong") + Data([0x0a])])
        XCTAssertThrowsError(try bridge.search(query: "mismatch", topK: 1)) { error in
            guard case BridgeError.responseMismatch = error else { return XCTFail("Expected responseMismatch") }
        }
        XCTAssertEqual(child.interruptionCount, 1)
        try bridge.start(configuration: configuration("B"))
        let denial = #"{"status":"ERROR","operation":"personal-local-library-search","error_code":"PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED","hits":[]}"#
        child.setNextResponseChunks([rawFrame(requestID: "vip-1", status: "ERROR", result: denial) + Data([0x0a])])
        XCTAssertThrowsError(try bridge.searchPersonalLocalLibrary(
            query: "denied", topK: 1, settings: aggregateSettings("B")
        )) { error in
            guard case BridgeError.operationFailure("PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED") = error else {
                return XCTFail("Expected a typed operation denial")
            }
        }
        XCTAssertNoThrow(try bridge.search(query: "after-denial", topK: 1))
        XCTAssertEqual(child.interruptionCount, 2,
                       "The old generation is explicitly retired before the configuration-bound child starts.")
    }

    func testAlreadyExitedOwnedChildIsReconciledBeforeRestart() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.confirmExternalExit()
        XCTAssertEqual(bridge.stop(), .stopped)
        try bridge.start(configuration: configuration("B"))
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
        XCTAssertNoThrow(try bridge.search(query: "after-exit", topK: 1))
    }

    func testSameConfigurationReuseAndLegacyAggregateOperationsShareBoundSession() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let first = configuration("A")
        try bridge.start(configuration: first)
        try bridge.start(configuration: first)
        _ = try bridge.search(query: "legacy-before", topK: 1)
        _ = try bridge.searchPersonalLocalLibrary(query: "aggregate", topK: 1, settings: aggregateSettings("B"))
        _ = try bridge.search(query: "legacy-after", topK: 1)
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
        XCTAssertEqual(child.requestConfigurations.map(\.executable), ["/fake/A", "/fake/B", "/fake/B"])
        XCTAssertEqual(child.requests.compactMap { ($0["arguments"] as? [String: Any])?["query"] as? String },
                       ["legacy-before", "aggregate", "legacy-after"])
    }

    func testLegacyCallerCannotExecuteAgainstConfigurationInstalledByCompetitor() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let callerSettings = aggregateSettings("A")
        let callerConfiguration = try makeBridgeLaunchConfiguration(
            settings: callerSettings, parentEnvironment: ProcessInfo.processInfo.environment
        )
        try bridge.start(configuration: configuration("B"))
        _ = try bridge.run(settings: callerSettings, operation: "search", arguments: ["query": "from-A", "top_k": 1])

        XCTAssertEqual(child.requestConfigurations.last, callerConfiguration,
                       "A legacy operation must retain the immutable configuration chosen by its caller.")
    }

    func testStaleCleanupCannotAffectReplacementChildGeneration() throws {
        let child = ControlledBridgeChild()
        let oldGeneration = UUID()
        XCTAssertEqual(try child.start(configuration: configuration("A"), generation: oldGeneration), oldGeneration)
        XCTAssertFalse(child.interruptAndWait(timeout: 0, generation: UUID()), "A wrong generation cannot confirm retirement.")
        XCTAssertFalse(child.interruptAndWait(timeout: 0, generation: nil), "A missing generation cannot confirm retirement.")
        XCTAssertTrue(child.cleanupAfterExit(generation: oldGeneration))
        let newGeneration = UUID()
        XCTAssertEqual(try child.start(configuration: configuration("B"), generation: newGeneration), newGeneration)
        XCTAssertFalse(child.cleanupAfterExit(generation: oldGeneration), "A stale cleanup cannot claim retirement of a replacement generation.")
        XCTAssertNotEqual(oldGeneration, newGeneration)
        XCTAssertTrue(child.isRunning)
        XCTAssertEqual(child.launchConfigurations.last?.executable, "/fake/B")
    }

    func testConfirmedChildExitDoesNotPretendAggregateExchangeUnwound() throws {
        let child = ControlledBridgeChild()
        child.blockNextExchange()
        child.holdReadAfterInterruptUntilReleased()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let finished = expectation(description: "physical operation unwinds after exit")
        DispatchQueue.global().async {
            _ = try? bridge.searchPersonalLocalLibrary(query: "terminal", topK: 1, settings: self.aggregateSettings("A"))
            finished.fulfill()
        }
        XCTAssertTrue(child.waitForExchange())
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        XCTAssertThrowsError(try bridge.start(configuration: configuration("B")),
                             "Confirmed child exit alone must not release physical operation ownership.")
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A"])
        child.releaseBlockedExchange()
        child.releaseReadAfterInterrupt()
        XCTAssertEqual(XCTWaiter.wait(for: [finished], timeout: 1), .completed)
        try bridge.start(configuration: configuration("B"))
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
    }

    func testHungAggregateExchangeUsesBoundedTerminalCleanupLikeLegacyExchange() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        child.blockNextExchange()
        child.holdReadAfterInterruptUntilReleased()
        let finished = expectation(description: "aggregate exchange unwinds after its owned child is interrupted")
        DispatchQueue.global().async {
            _ = try? bridge.searchPersonalLocalLibrary(query: "hung-aggregate", topK: 1, settings: self.aggregateSettings("A"))
            finished.fulfill()
        }
        XCTAssertTrue(child.waitForExchange())

        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        XCTAssertEqual(child.interruptionCount, 1,
                       "Aggregate IO must participate in the same terminal cleanup as legacy IO.")
        XCTAssertThrowsError(try bridge.start(configuration: configuration("B")))
        child.releaseBlockedExchange()
        child.releaseReadAfterInterrupt()
        XCTAssertEqual(XCTWaiter.wait(for: [finished], timeout: 1), .completed)
        try bridge.start(configuration: configuration("B"))
    }

    func testConcurrentConfigurationBoundRequestsCannotCrossRoute() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let names = ["A", "B", "C", "D"]
        let group = DispatchGroup()
        let resultLock = NSLock()
        var returned: [(String, String)] = []
        for name in names {
            group.enter()
            DispatchQueue.global().async {
                defer { group.leave() }
                do {
                    let (requestID, data) = try bridge.searchPersonalLocalLibrary(
                        query: name, topK: 1, settings: self.aggregateSettings(name)
                    )
                    let envelope = try JSONSerialization.jsonObject(with: data) as? [String: Any]
                    let result = envelope?["result"] as? [String: Any]
                    XCTAssertEqual(result?["query_id"] as? String, "query-\(requestID)")
                    let row = (name, result?["query_sha256"] as? String ?? "")
                    resultLock.lock(); returned.append(row); resultLock.unlock()
                } catch { XCTFail("Request \(name) failed: \(error)") }
            }
        }
        XCTAssertEqual(group.wait(timeout: .now() + 5), .success)
        let expectedDigests = Set(names.map { name in
            let digest = SHA256.hash(data: Data(name.utf8)).map { String(format: "%02x", $0) }.joined()
            return "\(name):\(digest)"
        })
        XCTAssertEqual(Set(returned.map { "\($0.0):\($0.1)" }), expectedDigests)
        let recorded = zip(child.requests, child.requestConfigurations).map { req, cfg in
            let q = (req["arguments"] as? [String: Any])?["query"] as? String ?? ""
            return "\(q):\(cfg.executable)"
        }
        XCTAssertEqual(Set(recorded), Set(names.map { "\($0):/fake/\($0)" }))
    }

    func testLegacyAndAggregateRequestsRetainTheirConfigurationUnderContention() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        child.blockNextExchange()
        let group = DispatchGroup()
        let resultLock = NSLock()
        var legacyResult: String?
        var aggregateQueryDigest: String?
        group.enter()
        DispatchQueue.global().async {
            defer { group.leave() }
            do {
                let data = try bridge.run(settings: self.aggregateSettings("A"), operation: "search", arguments: [
                    "query": "legacy-A", "top_k": 1,
                ])
                let envelope = try JSONSerialization.jsonObject(with: data) as? [String: Any]
                let result = envelope?["result"] as? [String: Any]
                resultLock.lock(); legacyResult = result?["configuration"] as? String; resultLock.unlock()
            } catch { XCTFail("Legacy bound operation failed: \(error)") }
        }
        XCTAssertTrue(child.waitForExchange())
        group.enter()
        DispatchQueue.global().async {
            defer { group.leave() }
            do {
                let (requestID, data) = try bridge.searchPersonalLocalLibrary(
                    query: "aggregate-B", topK: 1, settings: self.aggregateSettings("B")
                )
                let envelope = try JSONSerialization.jsonObject(with: data) as? [String: Any]
                let result = envelope?["result"] as? [String: Any]
                XCTAssertEqual(result?["query_id"] as? String, "query-\(requestID)")
                resultLock.lock(); aggregateQueryDigest = result?["query_sha256"] as? String; resultLock.unlock()
            } catch { XCTFail("Aggregate bound operation failed: \(error)") }
        }
        child.releaseBlockedExchange()
        XCTAssertEqual(group.wait(timeout: .now() + 5), .success)
        XCTAssertEqual(legacyResult, "/fake/A")
        XCTAssertEqual(aggregateQueryDigest, SHA256.hash(data: Data("aggregate-B".utf8)).map { String(format: "%02x", $0) }.joined())
        let recorded = zip(child.requests, child.requestConfigurations).map { req, cfg in
            let op = req["operation"] as? String ?? ""
            let q = (req["arguments"] as? [String: Any])?["query"] as? String ?? ""
            return "\(op):\(q):\(cfg.executable)"
        }
        XCTAssertEqual(Set(recorded), Set([
            "search:legacy-A:/fake/A",
            "search_personal_local_library:aggregate-B:/fake/B",
        ]))
    }

    @MainActor
    func testLateAggregateResultAfterShutdownCannotPromoteCapability() async throws {
        let args = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model", "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let child = ControlledBridgeChild()
        child.blockNextExchange()
        child.holdReadAfterInterruptUntilReleased()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let model = DiscoveryModel(launcherArguments: args, bridge: bridge)
        let finished = expectation(description: "late Personal Local request rejected")
        Task {
            _ = try? await model.personalLocalDiscoveryClient.searchPersonalLocalLibrary(query: "late", topK: 1)
            finished.fulfill()
        }
        let exchangeEntered = await Task.detached { child.waitForExchange() }.value
        XCTAssertTrue(exchangeEntered)
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        child.releaseReadAfterInterrupt()
        await fulfillment(of: [finished], timeout: 1)
        if case .operationallyAccepted = model.personalLocalLibrarySearchCapability {
            XCTFail("A shutdown-invalidated late result must not promote capability.")
        }
    }

    func testCorruptedExchangeClosesAdmissionAtomicallyBeforeRelease() {
        let ownership = BridgeOperationOwnership()
        let transition = try! XCTUnwrap(ownership.beginTransition(seconds: 0))
        XCTAssertTrue(ownership.finishTransition(transition, configuration: ownershipConfiguration, childRunning: true, success: true))
        let token = try! XCTUnwrap(ownership.beginExchange())
        XCTAssertTrue(ownership.finishExchange(token, terminal: true))
        XCTAssertNil(ownership.beginExchange(seconds: 0), "Corruption terminalization closes admission atomically with token release.")
    }

    func testMalformedAggregatePayloadQuarantinesItsGeneration() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        child.setNextResponseChunks([rawFrame(
            requestID: "vip-1", result: #"{"status":"OK","operation":"different-operation","hits":[]}"#
        ) + Data([0x0a])])
        XCTAssertThrowsError(try bridge.searchPersonalLocalLibrary(
            query: "malformed", topK: 1, settings: aggregateSettings("A")
        ))
        XCTAssertEqual(child.interruptionCount, 1)
    }

    func testDuplicateKeyAggregatePayloadQuarantinesItsGeneration() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        let duplicate = #"{"protocol_version":1,"request_id":"vip-1","status":"OK","result":{"query_id":"q","snapshot_sha256":"b","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":"c","hits":[],"hits":[]}}"#.data(using: .utf8)! + Data([0x0a])
        child.setNextResponseChunks([duplicate])
        XCTAssertThrowsError(try bridge.searchPersonalLocalLibrary(
            query: "q", topK: 1, settings: aggregateSettings("A")
        ))
        XCTAssertEqual(child.interruptionCount, 1)
    }

    func testHungExchangeIsInvalidatedAndOwnedChildCleanupAllowsRestart() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        try bridge.start(configuration: configuration("A"))
        child.blockNextExchange()
        let finished = expectation(description: "exchange unwinds after owned child interrupt")
        let outcomeLock = NSLock()
        var outcome: Result<Data, Error>?
        DispatchQueue.global().async {
            defer { finished.fulfill() }
            do { outcome = .success(try bridge.search(query: "hung", topK: 1)) }
            catch { outcomeLock.lock(); outcome = .failure(error); outcomeLock.unlock() }
        }
        XCTAssertTrue(child.waitForExchange())
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        XCTAssertEqual(child.interruptionCount, 1)
        XCTAssertEqual(XCTWaiter.wait(for: [finished], timeout: 1), .completed)
        try bridge.start(configuration: configuration("B"))
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
        if case .failure(let error) = outcome { XCTAssertTrue(error is BridgeError) }
        else { XCTFail("The late exchange must not publish after terminal admission.") }
    }

    func testUnresolvedChildExitRetainsCustodyAndBlocksStartupUntilExitObserved() throws {
        let child = ControlledBridgeChild()
        child.leaveChildRunningOnInterrupt()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        try bridge.start(configuration: configuration("A"))
        child.blockNextExchange()
        let finished = expectation(description: "exchange unwinds after exit observation")
        DispatchQueue.global().async {
            _ = try? bridge.search(query: "held", topK: 1)
            finished.fulfill()
        }
        XCTAssertTrue(child.waitForExchange())
        XCTAssertEqual(bridge.stop(), .childExitTimedOut)
        XCTAssertThrowsError(try bridge.start(configuration: configuration("B")))
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A"])
        child.confirmExternalExit()
        XCTAssertEqual(XCTWaiter.wait(for: [finished], timeout: 1), .completed)
        try bridge.start(configuration: configuration("B"))
        XCTAssertEqual(child.launchConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
    }

    @MainActor
    func testValidatedAggregateResponsePromotesOnlyLatestQueryAndContextInvalidatesAcceptance() async throws {
        let config = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7", weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-digest"
        )
        let args = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model", "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let child = ControlledBridgeChild()
        let model = DiscoveryModel(launcherArguments: args, bridge: PythonBridge(controller: child))
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(config))
        let response = try await model.personalLocalDiscoveryClient.searchPersonalLocalLibrary(query: "plié", topK: 1)
        XCTAssertEqual(response.hits.first?.start_pts, 9_007_199_254_740_993)
        guard case let .operationallyAccepted(acceptedConfig, requestID, contextID, digest) = model.personalLocalLibrarySearchCapability else {
            return XCTFail("Validated backend success should promote the current configuration.")
        }
        XCTAssertEqual(acceptedConfig, config)
        XCTAssertFalse(requestID.isEmpty)
        XCTAssertEqual(contextID, model.discoveryOperationContextID)
        XCTAssertEqual(digest, SHA256.hash(data: Data("plié".utf8)).map { String(format: "%02x", $0) }.joined())
        model.projectRoot = "/changed/context"
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(config))
    }

    @MainActor
    func testObsoleteAggregateCompletionCannotPromoteWhileNewerResponseIsBlocked() async throws {
        let config = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7", weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-digest"
        )
        let args = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model", "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let child = ControlledBridgeChild()
        let model = DiscoveryModel(launcherArguments: args, bridge: PythonBridge(controller: child))
        let client = model.personalLocalDiscoveryClient
        let firstResponseBarrier = child.enqueueReadBarrier()
        let secondResponseBarrier = child.enqueueReadBarrier()
        let first = Task { _ = try? await client.searchPersonalLocalLibrary(query: "first", topK: 1) }
        let firstResponseEntered = await Task.detached { firstResponseBarrier.waitUntilEntered() }.value
        XCTAssertTrue(firstResponseEntered, "The first Bridge response must be held at its read boundary.")
        let firstOperationID = try XCTUnwrap(model.activePersonalLocalSearchID)
        let secondStarted = expectation(description: "the second search owns capability promotion")
        secondStarted.assertForOverFulfill = false
        let activeSearchObservation = model.objectWillChange.sink {
            if model.activePersonalLocalSearchID != firstOperationID { secondStarted.fulfill() }
        }
        let second = Task { _ = try? await client.searchPersonalLocalLibrary(query: "second", topK: 1) }
        await fulfillment(of: [secondStarted], timeout: 5)
        let secondOperationID = try XCTUnwrap(model.activePersonalLocalSearchID)
        XCTAssertNotEqual(firstOperationID, secondOperationID)

        firstResponseBarrier.release()
        let secondResponseEntered = await Task.detached { secondResponseBarrier.waitUntilEntered() }.value
        XCTAssertTrue(secondResponseEntered, "The second request must reach and block its own response.")
        let exchangedRequests = child.requests
        XCTAssertEqual(exchangedRequests.count, 2)
        XCTAssertEqual(exchangedRequests.compactMap { ($0["arguments"] as? [String: Any])?["query"] as? String }, ["first", "second"])
        await first.value
        activeSearchObservation.cancel()
        XCTAssertEqual(model.activePersonalLocalSearchID, secondOperationID)
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(config),
                       "The obsolete first completion must not promote while the second response is demonstrably blocked.")

        secondResponseBarrier.release()
        await second.value
        let digest = SHA256.hash(data: Data("second".utf8)).map { String(format: "%02x", $0) }.joined()
        guard case let .operationallyAccepted(_, _, _, acceptedDigest) = model.personalLocalLibrarySearchCapability else {
            return XCTFail("The latest validated request should be accepted.")
        }
        XCTAssertEqual(acceptedDigest, digest)
        let acceptedRequestID = try XCTUnwrap(child.requests.last?["request_id"] as? String)
        guard case let .operationallyAccepted(_, acceptedID, acceptedContext, acceptedQueryDigest) = model.personalLocalLibrarySearchCapability else {
            return XCTFail("The second request's accepted identity should remain available.")
        }
        XCTAssertEqual(acceptedID, acceptedRequestID)
        XCTAssertEqual(acceptedContext, model.discoveryOperationContextID)
        XCTAssertEqual(acceptedQueryDigest, digest)

    }

    @MainActor
    func testCapabilityPromotionRequiresValidatedResponseEvidence() async throws {
        let config = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7", weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-digest"
        )
        let args = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model", "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let child = ControlledBridgeChild()
        child.setNextQueryDigestOverride(String(repeating: "f", count: 64))
        let model = DiscoveryModel(launcherArguments: args, bridge: PythonBridge(controller: child))
        do {
            _ = try await model.personalLocalDiscoveryClient.searchPersonalLocalLibrary(query: "q", topK: 1)
            XCTFail("A syntactically valid but mismatched digest must not constitute backend acceptance.")
        } catch { }
        if case .operationallyAccepted = model.personalLocalLibrarySearchCapability {
            XCTFail("Unvalidated response data cannot promote the capability.")
        }
    }

    func testAggregateTransportAndNestedOperationFailuresStayDistinct() {
        let transport = #"{"protocol_version":1,"request_id":"vip-21","status":"ERROR","error_code":"BRIDGE_REQUEST_INVALID"}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: transport, expectedRequestID: "vip-21", submittedQuery: "q"
        )) { error in
            guard case BridgeError.transportFailure("BRIDGE_REQUEST_INVALID") = error else {
                return XCTFail("Expected transport failure, received \(error)")
            }
        }
        let operation = #"{"protocol_version":1,"request_id":"vip-22","status":"ERROR","result":{"status":"ERROR","error_code":"PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED","hits":[]}}"#.data(using: .utf8)!
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: operation, expectedRequestID: "vip-22", submittedQuery: "q"
        )) { error in
            guard case BridgeError.operationFailure("PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED") = error else {
                return XCTFail("Expected operation failure, received \(error)")
            }
        }
    }

    func testAggregateResponsePreservesThe65536ByteLimitWithoutTruncation() throws {
        let baseString = #"{"protocol_version":1,"request_id":"vip-23","status":"OK","result":{"query_id":"q","snapshot_sha256":""# + String(repeating: "b", count: 64) + #"","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","compatibility_sha256":""# + String(repeating: "c", count: 64) + #"","hits":[]}}"#
        let base = Data(baseString.utf8)
        let exactlyAtLimit = base + Data(repeating: 0x20, count: 65_536 - base.count)
        XCTAssertEqual(try decodePersonalLocalSearchResponse(
            from: exactlyAtLimit, expectedRequestID: "vip-23", submittedQuery: "q"
        ).status, "OK")
        let overLimit = exactlyAtLimit + Data([0x20])
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: overLimit, expectedRequestID: "vip-23", submittedQuery: "q"
        )) { error in
            guard case BridgeError.responseTooLarge = error else {
                return XCTFail("Expected responseTooLarge, received \(error)")
            }
        }
    }

    func testBridgeWireLimitCountsTerminatingNewline() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        let base = rawFrame(requestID: "vip-1")
        let bindingGrowth = "vip-00000000000000000000000000000000-00000000000000000000000000".utf8.count - "__VIP_REQUEST_ID__".utf8.count
        let exactWireFrame = base + Data(repeating: 0x20, count: 65_536 - base.count - bindingGrowth - 1) + Data([0x0a])
        child.setNextResponseChunks([exactWireFrame])
        XCTAssertNoThrow(try bridge.search(query: "exact-wire", topK: 1),
                         "65,536 bytes including LF is the valid wire boundary.")

        let overBase = rawFrame(requestID: "vip-1")
        let overLimitWireFrame = overBase + Data(repeating: 0x20, count: 65_537 - overBase.count - bindingGrowth - 1) + Data([0x0a])
        child.setNextResponseChunks([overLimitWireFrame])
        XCTAssertThrowsError(try bridge.search(query: "over-wire", topK: 1)) { error in
            guard case BridgeError.responseTooLarge = error else {
                return XCTFail("Expected responseTooLarge for a 65,537-byte wire record, received \(error)")
            }
        }
    }

    func testNotRunningAfterRequestWriteQuarantinesThatGeneration() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.failNextReadWithNotRunning()

        XCTAssertThrowsError(try bridge.search(query: "written-then-not-running", topK: 1))
        XCTAssertEqual(child.interruptionCount, 1, "A post-write notRunning result leaves stream custody uncertain and must retire the generation.")
        let writesBeforeRetry = child.requests.count
        XCTAssertThrowsError(try bridge.search(query: "must-not-reuse", topK: 1))
        XCTAssertEqual(child.requests.count, writesBeforeRetry)
    }

    func testNotRunningBeforeWriteStillReconcilesExitedGeneration() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        child.confirmExternalExit()

        XCTAssertThrowsError(try bridge.search(query: "exit-before-write", topK: 1))
        XCTAssertEqual(child.interruptionCount, 1, "A known generation that reports notRunning must still pass through confirmed retirement.")
        let writesAfterExit = child.requests.count
        XCTAssertThrowsError(try bridge.search(query: "must-remain-closed", topK: 1))
        XCTAssertEqual(child.requests.count, writesAfterExit)
    }

    func testStopDuringRejectedStartupWaitsForConfirmedChildTermination() throws {
        let child = StartupRaceChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let startFinished = expectation(description: "startup rejection is reconciled")
        let firstConfiguration = configuration("A")
        DispatchQueue.global().async {
            defer { startFinished.fulfill() }
            do {
                try bridge.start(configuration: firstConfiguration)
                XCTFail("Lifecycle rejection must surface after the started child is reconciled.")
            } catch { }
        }
        XCTAssertTrue(child.waitForStart())
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "Stop cannot claim completion while startup still owns its transition.")
        child.releaseStart()
        wait(for: [startFinished], timeout: 1)
        XCTAssertFalse(child.isRunning, "A child rejected by lifecycle installation must be physically stopped.")
        XCTAssertNoThrow(try bridge.start(configuration: configuration("B")), "Confirmed reconciliation must release stop intent.")
    }

    func testStopDuringInitialConfigurationBoundStartupRetiresUninstalledChild() throws {
        let child = StartupRaceChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let startupFinished = expectation(description: "configuration-bound startup settles")
        let settings = aggregateSettings("A")
        DispatchQueue.global().async {
            defer { startupFinished.fulfill() }
            _ = try? bridge.searchPersonalLocalLibrary(
                query: "initial", topK: 1, settings: settings
            )
        }

        XCTAssertTrue(child.waitForStart(), "The configuration-bound child must be created before stop races it.")
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "Stop must wait for the startup owner to settle.")
        child.releaseStart()
        XCTAssertEqual(XCTWaiter.wait(for: [startupFinished], timeout: 1), .completed)

        XCTAssertEqual(bridge.stop(), .stopped, "Stop must retire and reconcile the exact child created during startup.")
        XCTAssertFalse(child.isRunning)
        XCTAssertNoThrow(try bridge.start(configuration: configuration("B")), "Confirmed retirement must permit a later start.")
    }

    func testConcurrentStopsAgainstPendingStartupHaveOneRetirementOwner() throws {
        let child = StartupRaceChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.2)
        let startupFinished = expectation(description: "pending startup settles")
        DispatchQueue.global().async {
            defer { startupFinished.fulfill() }
            try? bridge.start(configuration: self.configuration("B"))
        }
        XCTAssertTrue(child.waitForStart())
        let stops = DispatchGroup()
        for _ in 0..<2 {
            stops.enter()
            DispatchQueue.global().async { _ = bridge.stop(); stops.leave() }
        }
        XCTAssertEqual(stops.wait(timeout: .now() + 1), .success)
        child.releaseStart()
        XCTAssertEqual(XCTWaiter.wait(for: [startupFinished], timeout: 1), .completed)
        XCTAssertEqual(child.interruptionCount, 1)
        XCTAssertEqual(child.overlappingInterruptionCount, 0)
    }

    func testStartupCleanupAndConcurrentRecoveryNeverOverlap() throws {
        let child = StartupRaceChild()
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.2)
        let startupFinished = expectation(description: "rejected startup cleanup settles")
        DispatchQueue.global().async {
            defer { startupFinished.fulfill() }
            try? bridge.start(configuration: self.configuration("B"))
        }
        XCTAssertTrue(child.waitForStart())
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        child.blockNextInterrupt()
        child.releaseStart()
        XCTAssertTrue(child.waitForInterrupt(), "Startup owns the pending-child cleanup effect.")
        _ = bridge.stop()
        child.releaseInterrupt()
        XCTAssertEqual(XCTWaiter.wait(for: [startupFinished], timeout: 1), .completed)
        XCTAssertEqual(child.interruptionCount, 1)
        XCTAssertEqual(child.overlappingInterruptionCount, 0)
    }

    func testActiveQuarantineOwnsRetirementBeforeConcurrentStop() throws {
        let child = StartupRaceChild(blockFirstStart: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.2)
        let settings = aggregateSettings("A")
        try bridge.start(configuration: try makeBridgeLaunchConfiguration(
            settings: settings, parentEnvironment: ProcessInfo.processInfo.environment
        ))
        child.blockNextInterrupt()
        let searchFinished = expectation(description: "quarantine completes")
        DispatchQueue.global().async {
            defer { searchFinished.fulfill() }
            _ = try? bridge.searchPersonalLocalLibrary(
                query: "corrupt", topK: 1, settings: settings
            )
        }
        XCTAssertTrue(child.waitForInterrupt(), "Quarantine acquired active-generation retirement ownership.")
        _ = bridge.stop()
        child.releaseInterrupt()
        XCTAssertEqual(XCTWaiter.wait(for: [searchFinished], timeout: 1), .completed)
        XCTAssertEqual(child.interruptionCount, 1)
        XCTAssertEqual(child.overlappingInterruptionCount, 0)
    }

    func testTimedOutStopHandsRetirementToRecoveryForReconciliation() throws {
        let child = StartupRaceChild(terminateOnInterrupt: false, blockFirstStart: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        try bridge.start(configuration: configuration("A"))
        XCTAssertEqual(bridge.stop(), .childExitTimedOut)
        child.confirmExternalExit()
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(child.isRunning)
        XCTAssertEqual(child.interruptionCount, 2, "The recovery owner retries exact retirement after the timed-out owner releases custody.")
    }

    func testStopDuringConfigurationReplacementRetiresNewChildGeneration() throws {
        let child = StartupRaceChild(blockFirstStart: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        try bridge.start(configuration: configuration("A"))
        child.blockNextStart()
        let replacementFinished = expectation(description: "configuration replacement settles")
        let settings = aggregateSettings("B")
        DispatchQueue.global().async {
            defer { replacementFinished.fulfill() }
            _ = try? bridge.searchPersonalLocalLibrary(
                query: "replacement", topK: 1, settings: settings
            )
        }

        XCTAssertTrue(child.waitForStart(), "The replacement child must be created before stop races it.")
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "Stop must wait for the replacement transition owner.")
        child.releaseStart()
        XCTAssertEqual(XCTWaiter.wait(for: [replacementFinished], timeout: 1), .completed)

        XCTAssertEqual(bridge.stop(), .stopped, "Stop must retire the replacement generation, not confirm stale A custody.")
        XCTAssertFalse(child.isRunning)
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
        XCTAssertNoThrow(try bridge.start(configuration: configuration("C")), "Confirmed retirement must permit the next configuration.")
    }

    func testFailedRetirementOfInstalledGenerationBlocksReplacementLaunch() throws {
        let child = StartupRaceChild(terminateOnInterrupt: false, blockFirstStart: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        try bridge.start(configuration: configuration("A"))

        XCTAssertThrowsError(try bridge.start(configuration: configuration("B")))
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/A"],
                       "B cannot launch while exact retirement of A is uncertain.")
        XCTAssertThrowsError(try bridge.start(configuration: configuration("B")))
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/A"])

        child.confirmExternalExit()
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "The exact A exit is reconciled before a later eligible restart.")
        try bridge.start(configuration: configuration("B"))
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/A", "/fake/B"])
    }

    func testFailedRetirementOfPendingReplacementRetainsItsExactCustody() throws {
        let child = StartupRaceChild(terminateOnInterrupt: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let startFinished = expectation(description: "pending B cleanup remains exact and unresolved")
        DispatchQueue.global().async {
            defer { startFinished.fulfill() }
            try? bridge.start(configuration: self.configuration("B"))
        }
        XCTAssertTrue(child.waitForStart(), "B is physically created while lifecycle activation is still pending.")
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        child.releaseStart()
        XCTAssertEqual(XCTWaiter.wait(for: [startFinished], timeout: 2), .completed)
        XCTAssertTrue(child.isRunning)
        XCTAssertThrowsError(try bridge.start(configuration: configuration("C")))
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/B"],
                       "C cannot start while pending B retirement is unconfirmed.")

        child.confirmExternalExit()
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        try bridge.start(configuration: configuration("C"))
        XCTAssertEqual(child.startedConfigurations.map(\.executable), ["/fake/B", "/fake/C"])
    }

    func testStopBeforeChildCreationKeepsReservedGenerationAndClosesAdmission() throws {
        let child = StartupRaceChild(blockFirstStart: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        child.blockNextStartBeforeCreation()
        let startFinished = expectation(description: "pre-creation reservation settles after stop")
        DispatchQueue.global().async {
            defer { startFinished.fulfill() }
            try? bridge.start(configuration: self.configuration("A"))
        }

        XCTAssertTrue(child.waitForPreCreation(), "The lifecycle reservation exists before the fake child creation side effect.")
        XCTAssertFalse(child.isRunning)
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        child.releasePreCreation()
        XCTAssertEqual(XCTWaiter.wait(for: [startFinished], timeout: 2), .completed)
        XCTAssertEqual(bridge.stop(), .stopped)
        XCTAssertFalse(child.isRunning)
        XCTAssertNoThrow(try bridge.start(configuration: configuration("B")))
    }

    func testRejectedStartupRemainsUnresolvedUntilPhysicalExitCanBeReconciled() throws {
        let child = StartupRaceChild(terminateOnInterrupt: false)
        let bridge = PythonBridge(controller: child, operationTimeout: 0.02, childExitTimeout: 0.02)
        let startFinished = expectation(description: "startup rejection retains uninstalled generation")
        let firstConfiguration = configuration("A")
        DispatchQueue.global().async {
            defer { startFinished.fulfill() }
            try? bridge.start(configuration: firstConfiguration)
        }
        XCTAssertTrue(child.waitForStart())
        XCTAssertEqual(bridge.stop(), .drainTimedOut)
        child.releaseStart()
        wait(for: [startFinished], timeout: 1)
        XCTAssertTrue(child.isRunning, "Failed termination must retain unresolved custody.")
        XCTAssertEqual(bridge.stop(), .childExitTimedOut)

        child.confirmExternalExit()
        XCTAssertEqual(bridge.stop(), .drainTimedOut, "Confirmed physical exit should reconcile the exact uninstalled generation.")
        XCTAssertNoThrow(try bridge.start(configuration: configuration("B")))
    }

    func testFixtureRequestIDBindingDoesNotTrimTrailingPayloadBytes() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: configuration("A"))
        let base = rawFrame(requestID: "vip-1")
        let atBoundaryBeforeBinding = base + Data(repeating: 0x20, count: 65_536 - base.count - 1) + Data([0x0a])
        child.setNextResponseChunks([atBoundaryBeforeBinding])

        XCTAssertThrowsError(try bridge.search(query: "preserve-fixture-bytes", topK: 1)) { error in
            guard case BridgeError.responseTooLarge = error else {
                return XCTFail("Request-ID binding must preserve fixture bytes and expose its actual over-limit size; received \(error)")
            }
        }
    }

    func testLegacyOccurrenceOnlyPlaybackIsRejectedBeforeBridgeWrite() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        try bridge.start(configuration: ownershipConfiguration)
        let request = try XCTUnwrap(
            JSONSerialization.jsonObject(with: wireFixture("legacy-playback-request.jsonl")) as? [String: Any]
        )
        XCTAssertEqual(request["operation"] as? String, "source_identity_playback")
        XCTAssertEqual(request["request_id"] as? String, "vip-1")
        XCTAssertEqual((request["arguments"] as? [String: String])?["occurrence_id"], "occ-1")
        XCTAssertThrowsError(try bridge.sourceIdentityPlayback(occurrenceID: "occ-1")) { error in
            guard case BridgeError.invalidArguments = error else {
                return XCTFail("Expected exact occurrence and revision pair validation, received \(error)")
            }
        }
        XCTAssertTrue(child.requests.isEmpty)
        XCTAssertEqual(child.interruptionCount, 0)
        XCTAssertTrue(child.isRunning)
    }

    func testContradictoryNominalSuccessEnvelopeIsRejectedBeforeReturningLegacyResponse() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        child.setNextResponseChunks([try wireFixture("contradictory-ok-error-response.jsonl")])

        var receivedError: Error?
        do {
            _ = try bridge.run(
                settings: BridgeStartupSettings(pythonPath: "/fake/python"),
                operation: "search",
                arguments: ["query": "pirouette"]
            )
        } catch {
            receivedError = error
        }

        guard let receivedError else {
            XCTFail("A nominal success carrying an outer error_code must be rejected as corrupt.")
            return
        }
        guard case BridgeError.invalidEnvelope = receivedError else {
            XCTFail("Expected invalidEnvelope, got \(receivedError)")
            return
        }
        XCTAssertEqual(child.interruptionCount, 1)
        XCTAssertFalse(child.isRunning)
    }

    func testAggregatePlaybackRequiresTheExactOccurrenceRevisionPair() throws {
        let data = #"{"protocol_version":1,"request_id":"vip-20","status":"OK","result":{"status":"OK","availability":"AVAILABLE","occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","custody_state":"PRESERVED","source_revision_id":"source-rev-1","source_locator":"/tmp/source.mp4","playback_identity_continuity":"NOT_ESTABLISHED","error_code":null}}"#.data(using: .utf8)!
        let response = try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: "vip-20", occurrenceID: "occ-1", sourceRevisionID: "source-rev-1"
        )
        XCTAssertEqual(response.occurrence_id, "occ-1")
        XCTAssertEqual(response.source_revision_id, "source-rev-1")
        XCTAssertEqual(sourceIdentityPlaybackArguments(occurrenceID: "occ-1", sourceRevisionID: "source-rev-1"), [
            "occurrence_id": "occ-1", "source_revision_id": "source-rev-1",
        ])
        XCTAssertThrowsError(try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: "vip-20", occurrenceID: "occ-1", sourceRevisionID: "other-revision"
        ))
    }

    @MainActor
    func testLibraryPlaybackSubmitsSelectedOccurrenceRevisionPairAndRejectsMismatchedResponse() async throws {
        let source = try JSONDecoder().decode(BridgeSource.self, from: Data(#"{"occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"NOT_OBSERVED","playback_state":"AVAILABLE"}"#.utf8))

        for mismatch in [("other-occurrence", "rev-1"), ("occ-1", "other-revision")] {
            let child = ControlledBridgeChild()
            let response = #"{"protocol_version":1,"request_id":"__VIP_REQUEST_ID__","status":"OK","result":{"status":"OK","availability":"AVAILABLE","occurrence_id":"\#(mismatch.0)","occurrence_identity_state":"VERIFIED","custody_state":"PRESERVED","source_revision_id":"\#(mismatch.1)","source_locator":"/tmp/no-media-is-opened","playback_identity_continuity":"NOT_ESTABLISHED","error_code":null}}"#.data(using: .utf8)!
            child.setNextResponseChunks([response + Data([0x0a])])
            let model = DiscoveryModel(bridge: PythonBridge(controller: child))
            model.playLibrarySource(source)

            let deadline = Date().addingTimeInterval(3)
            while model.isWorking && Date() < deadline {
                try await Task.sleep(for: .milliseconds(10))
            }

            XCTAssertFalse(model.isWorking, "The rejected playback request must release its UI work state.")
            XCTAssertNil(model.player, "A mismatched response must never create an AVPlayer.")
            let request = try XCTUnwrap(child.requests.first)
            XCTAssertEqual(request["operation"] as? String, "source_identity_playback")
            XCTAssertEqual(request["arguments"] as? [String: String], [
                "occurrence_id": "occ-1", "source_revision_id": "rev-1",
            ])
            XCTAssertEqual(child.requests.count, 1)
        }
    }

    @MainActor
    func testLibraryPlaybackMissingIdentitySendsNoBridgeRequest() async throws {
        let sourceJSON = #"{"occurrence_id":null,"occurrence_identity_state":"VERIFIED","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":0,"source_availability":"AVAILABLE","index_evidence_state":"INDEXED","generation_id":"gen-1","semantic_space_id":"space-1","preview_availability":"NOT_OBSERVED","playback_state":"AVAILABLE"}"#
        let missingOccurrence = try JSONDecoder().decode(BridgeSource.self, from: Data(sourceJSON.utf8))
        let missingRevisionJSON = sourceJSON.replacingOccurrences(of: "\"occurrence_id\":null", with: "\"occurrence_id\":\"occ-1\"")
            .replacingOccurrences(of: "\"revision_id\":\"rev-1\"", with: "\"revision_id\":\"\"")
        let missingRevision = try JSONDecoder().decode(BridgeSource.self, from: Data(missingRevisionJSON.utf8))

        for source in [missingOccurrence, missingRevision] {
            let child = ControlledBridgeChild()
            let model = DiscoveryModel(bridge: PythonBridge(controller: child))
            model.playLibrarySource(source)
            let deadline = Date().addingTimeInterval(3)
            while model.isWorking && Date() < deadline {
                try await Task.sleep(for: .milliseconds(10))
            }
            XCTAssertFalse(model.isWorking)
            XCTAssertTrue(child.requests.isEmpty, "Invalid selected identity must fail before any bridge request.")
            XCTAssertTrue(child.launchConfigurations.isEmpty, "Invalid selected identity must fail before child startup.")
            XCTAssertNil(model.player)
        }
    }

    func testAggregateStartupArgumentsAreExplicitAndExcludeAmbientEnvironment() throws {
        let aggregate = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/authorization.json",
            authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model",
            modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64),
            processorDigest: "processor-sha256:fixture"
        )
        let launch = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/project",
                manifestPath: "/manifest.json", indexRoot: "/index",
                personalLocalLibrarySearchConfiguration: aggregate
            ),
            parentEnvironment: ["PATH": "/usr/bin", "VIP_FVS_PERSONAL_LOCAL_LIBRARY_SEARCH_AUTHORIZATION_RECORD": "/ambient/record"]
        )

        XCTAssertTrue(launch.arguments.contains("--personal-local-library-search-authorization-record"))
        XCTAssertTrue(launch.arguments.contains("/trusted/authorization.json"))
        XCTAssertTrue(launch.arguments.contains("--expected-personal-local-library-search-authorization-sha256"))
        XCTAssertTrue(launch.arguments.contains(String(repeating: "a", count: 64)))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-model-root"))
        XCTAssertTrue(launch.arguments.contains("/trusted/model"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-model-revision"))
        XCTAssertTrue(launch.arguments.contains("revision-7"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-weights-sha256"))
        XCTAssertTrue(launch.arguments.contains(String(repeating: "b", count: 64)))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-processor-digest"))
        XCTAssertTrue(launch.arguments.contains("processor-sha256:fixture"))
        XCTAssertFalse(launch.arguments.contains("/ambient/record"))
        XCTAssertFalse(launch.environment.keys.contains("VIP_FVS_PERSONAL_LOCAL_LIBRARY_SEARCH_AUTHORIZATION_RECORD"))
    }

    func testAggregateStartupCanPinSharedOwnerWithoutRelyingOnAmbientEnvironment() throws {
        let release = #"{"profile_fingerprint":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","release_id":"vip07-real-eg2-video-direct-modality-v2","revision":"revision-7"}"#
        let configuration = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/authorization.json",
            authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64), processorDigest: "processor-digest",
            modelOwnerSocket: "/private/vip/model-owner.sock", modelOwnerReleaseJSON: release
        )
        let launch = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/project",
                manifestPath: "/manifest.json", indexRoot: "/index",
                personalLocalLibrarySearchConfiguration: configuration
            ), parentEnvironment: ["PATH": "/usr/bin"]
        )
        XCTAssertTrue(launch.arguments.contains("--personal-local-model-owner-socket"))
        XCTAssertTrue(launch.arguments.contains("/private/vip/model-owner.sock"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-model-owner-release-json"))
        XCTAssertTrue(launch.arguments.contains(release))
        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: launch.arguments), .configured(configuration))
    }

    func testAggregateStartupParserDistinguishesAbsentPartialAndMalformedBindings() throws {
        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: []), .unconfigured)
        XCTAssertEqual(
            PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
                "--personal-local-library-search-authorization-record", "/trusted/record"
            ]),
            .invalid
        )
        XCTAssertEqual(
            PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
                "--personal-local-library-search-authorization-record", "/trusted/record",
                "--expected-personal-local-library-search-authorization-sha256", "not-a-sha256"
            ]),
            .invalid
        )
        let configured = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64), processorDigest: "processor-digest"
        )
        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]), .configured(configured))

        XCTAssertEqual(PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
            "--personal-local-model-owner-socket", "/private/vip/model-owner.sock",
        ]), .invalid)

        let invalidLaunch = try makeBridgeLaunchConfiguration(
            settings: BridgeStartupSettings(
                pythonPath: "/usr/bin/python3", projectRoot: "/project",
                manifestPath: "/manifest.json", indexRoot: "/index",
                personalLocalLibrarySearchConfiguration: nil
            ), parentEnvironment: [:]
        )
        XCTAssertFalse(invalidLaunch.arguments.contains("--personal-local-library-search-authorization-record"))
    }

    @MainActor
    func testAggregateCapabilitySeparatesConfigurationFromObservedBackendAcceptance() {
        let configuration = PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: "/trusted/record", authorizationSHA256: String(repeating: "a", count: 64),
            modelRoot: "/trusted/model", modelRevision: "revision-7",
            weightsSHA256: String(repeating: "b", count: 64), processorDigest: "processor-digest"
        )
        let arguments = [
            "--personal-local-library-search-authorization-record", "/trusted/record",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "processor-digest",
        ]
        let model = DiscoveryModel(launcherArguments: arguments)
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration))
        XCTAssertEqual(model.startupSettings.personalLocalLibrarySearchConfiguration, configuration)
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration),
                       "Configuration alone cannot be reported as operational acceptance.")
        model.projectRoot = "/changed/startup/context"
        XCTAssertEqual(model.personalLocalLibrarySearchCapability, .configured(configuration),
                       "A startup-context change must clear any prior acceptance.")
    }

    func testOperationOwnershipSurvivesPresentationInvalidationAndIgnoresStaleCompletion() {
        let ownership = BridgeOperationOwnership()
        let transition = ownership.beginTransition(seconds: 0)
        XCTAssertNotNil(transition)
        XCTAssertTrue(ownership.finishTransition(transition!, configuration: ownershipConfiguration, childRunning: true, success: true))
        let first = ownership.beginExchange()
        XCTAssertNotNil(first)
        ownership.invalidatePresentation()
        XCTAssertFalse(ownership.finishExchange(first))

        let second = ownership.beginExchange()
        XCTAssertNotNil(second)
        XCTAssertFalse(ownership.finishExchange(first))
        XCTAssertFalse(ownership.canBeginExchange)
        XCTAssertTrue(ownership.finishExchange(second))
        XCTAssertTrue(ownership.canBeginExchange)
    }

    func testOperationOwnershipTimeoutAndConfirmedChildExitKeepAdmissionClosed() {
        let timedOut = BridgeOperationOwnership()
        let initialTransition = timedOut.beginTransition(seconds: 0)
        XCTAssertNotNil(initialTransition)
        XCTAssertTrue(timedOut.finishTransition(initialTransition!, configuration: ownershipConfiguration, childRunning: true, success: true))
        let active = timedOut.beginExchange()
        XCTAssertNotNil(active)
        XCTAssertNil(timedOut.beginTransition(seconds: 0))
        timedOut.markTransitionUnresolved(.drainTimedOut)
        XCTAssertFalse(timedOut.canBeginExchange)
        XCTAssertFalse(timedOut.finishExchange(active))
        XCTAssertFalse(timedOut.canBeginExchange)
        XCTAssertEqual(timedOut.shutdownDisposition, .drainTimedOut)

        let exited = BridgeOperationOwnership()
        let exitTransition = exited.beginTransition(seconds: 0)
        XCTAssertNotNil(exitTransition)
        XCTAssertTrue(exited.finishTransition(exitTransition!, configuration: nil, childRunning: false, success: true))
        XCTAssertFalse(exited.canBeginExchange)
        XCTAssertEqual(exited.shutdownDisposition, .stopped)
    }

    func testLifecycleTransitionExcludesCompetingExchangeUntilConfigurationIsBound() throws {
        let ownership = BridgeOperationOwnership()
        let transition = try XCTUnwrap(ownership.beginTransition(seconds: 0))
        let acquiredExchange = expectation(description: "exchange waits for transition")
        let releaseExchange = DispatchSemaphore(value: 0)
        let group = DispatchGroup()
        group.enter()
        let tokenBox = LockedExchangeToken()
        DispatchQueue.global().async {
            let token = ownership.beginExchange()
            tokenBox.set(token)
            acquiredExchange.fulfill()
            _ = releaseExchange.wait(timeout: .now() + 1)
            group.leave()
        }
        XCTAssertTrue(ownership.finishTransition(transition, configuration: ownershipConfiguration, childRunning: true, success: true))
        wait(for: [acquiredExchange], timeout: 1)
        releaseExchange.signal()
        XCTAssertEqual(group.wait(timeout: .now() + 1), .success)
        let token = tokenBox.get()
        XCTAssertNotNil(token)
        XCTAssertTrue(ownership.finishExchange(token))
        XCTAssertTrue(ownership.canBeginExchange)
    }

    func testStaleExchangeCannotReopenAdmissionAndUnresolvedTransitionIsObservable() throws {
        let ownership = BridgeOperationOwnership()
        let transition = try XCTUnwrap(ownership.beginTransition(seconds: 0))
        XCTAssertTrue(ownership.finishTransition(transition, configuration: ownershipConfiguration, childRunning: true, success: true))
        let exchange = try XCTUnwrap(ownership.beginExchange())
        ownership.invalidatePresentation()
        XCTAssertFalse(ownership.finishExchange(exchange))
        XCTAssertTrue(ownership.canBeginExchange)
        let unresolvedTransition = try XCTUnwrap(ownership.beginTransition(seconds: 0.001))
        ownership.markTransitionUnresolved()
        XCTAssertFalse(ownership.finishTransition(unresolvedTransition, configuration: nil, childRunning: true, success: true))
        XCTAssertFalse(ownership.canBeginExchange)
        XCTAssertEqual(ownership.shutdownDisposition, .unresolved)
    }

    func testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange() throws {
        let child = ControlledBridgeChild()
        let bridge = PythonBridge(controller: child)
        defer { _ = bridge.stop() }

        let cfg1 = BridgeLaunchConfiguration(
            executable: "/fixture/python",
            arguments: ["-u", "fixture.py"],
            environment: ["PATH": "/fixture"]
        )
        let cfg2 = BridgeLaunchConfiguration(
            executable: "/fixture/python",
            arguments: ["-u", "fixture.py", "--replacement"],
            environment: ["PATH": "/fixture"]
        )

        try bridge.start(configuration: cfg1)
        let first = try bridge.search(query: "q1", topK: 1)
        try bridge.start(configuration: cfg1)
        let second = try bridge.search(query: "q2", topK: 1)
        try bridge.start(configuration: cfg2)
        let third = try bridge.search(query: "q3", topK: 1)

        XCTAssertFalse(first.isEmpty)
        XCTAssertFalse(second.isEmpty)
        XCTAssertFalse(third.isEmpty)
        XCTAssertEqual(child.launchConfigurations, [cfg1, cfg2], "Unchanged configuration must reuse the injected child; changed configuration must replace it")
        XCTAssertEqual(child.requestConfigurations, [cfg1, cfg1, cfg2])
    }

    @MainActor
    func testCoreCLIStartupDefaultsRemainEmptyWhenFlagsAbsent() {
        let model = DiscoveryModel(launcherArguments: [])
        let settings = model.startupSettings
        XCTAssertEqual(settings.pythonPath, "")
        XCTAssertEqual(settings.projectRoot, "")
        XCTAssertEqual(settings.manifestPath, "")
        XCTAssertEqual(settings.indexRoot, "")
        XCTAssertEqual(settings.sourceManifestPaths, [])
        XCTAssertEqual(settings.allowedInventoryRoot, "")
        XCTAssertEqual(settings.expectedAttestationSHA256, "")
        XCTAssertEqual(settings.modelProfilePath, "")
        XCTAssertEqual(settings.hybridConfigPath, "")
        XCTAssertEqual(settings.videoConfigPath, "")
        XCTAssertFalse(settings.localV2Selected)
        XCTAssertEqual(settings.realEG2ModelRoot, "")
        XCTAssertEqual(settings.realEG2ReceiptPath, "")
        XCTAssertEqual(settings.expectedRealEG2ReceiptSHA256, "")
    }

    @MainActor
    func testCoreCLIStartupFlagsPopulateSettingsAlongsidePersonalLocalAndMediaPresentation() throws {
        let attestationSHA = String(repeating: "c", count: 64)
        let authSHA = String(repeating: "a", count: 64)
        let weightsSHA = String(repeating: "b", count: 64)
        let mediaSHA = String(repeating: "d", count: 64)
        let arguments = [
            "/Applications/VIPDesktop.app/Contents/MacOS/VIPDesktop",
            "-NSDocumentRevisionsDebugMode", "YES",
            "--python-path", "/trusted/bin/python3",
            "--project-root", "/trusted/project",
            "--manifest-path", "/trusted/manifest.json",
            "--index-root", "/trusted/index",
            "--source-manifest-json", "/trusted/source_a.json",
            "--source-manifest-json", "/trusted/source_b.json",
            "--allowed-inventory-root", "/trusted/inventory",
            "--expected-attestation-sha256", attestationSHA,
            "--model-profile-json", "/trusted/profile.json",
            "--hybrid-config-json", "/trusted/hybrid.json",
            "--video-config-json", "/trusted/video.json",
            "--personal-local-library-search-authorization-record", "/trusted/record.json",
            "--expected-personal-local-library-search-authorization-sha256", authSHA,
            "--personal-local-library-model-root", "/trusted/model",
            "--personal-local-library-model-revision", "revision-7",
            "--personal-local-library-weights-sha256", weightsSHA,
            "--personal-local-library-processor-digest", "processor-digest",
            "--media-presentation-config", "/trusted/media_presentation.json",
            "--expected-media-presentation-config-sha256", mediaSHA,
        ]

        let model = DiscoveryModel(launcherArguments: arguments)
        let settings = model.startupSettings
        XCTAssertEqual(settings.pythonPath, "/trusted/bin/python3")
        XCTAssertEqual(settings.projectRoot, "/trusted/project")
        XCTAssertEqual(settings.manifestPath, "/trusted/manifest.json")
        XCTAssertEqual(settings.indexRoot, "/trusted/index")
        XCTAssertEqual(settings.sourceManifestPaths, ["/trusted/source_a.json", "/trusted/source_b.json"])
        XCTAssertEqual(settings.allowedInventoryRoot, "/trusted/inventory")
        XCTAssertEqual(settings.expectedAttestationSHA256, attestationSHA)
        XCTAssertEqual(settings.modelProfilePath, "/trusted/profile.json")
        XCTAssertEqual(settings.hybridConfigPath, "/trusted/hybrid.json")
        XCTAssertEqual(settings.videoConfigPath, "/trusted/video.json")
        XCTAssertFalse(settings.localV2Selected)
        XCTAssertEqual(settings.realEG2ModelRoot, "")
        XCTAssertEqual(settings.mediaPresentationConfigPath, "/trusted/media_presentation.json")
        XCTAssertEqual(settings.expectedMediaPresentationConfigSHA256, mediaSHA)
        XCTAssertNotNil(settings.personalLocalLibrarySearchConfiguration)

        let launch = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: ["PATH": "/usr/bin"])
        XCTAssertEqual(launch.executable, "/bin/sh")
        XCTAssertEqual(launch.arguments.dropFirst().first, "desktop")
        XCTAssertNil(launch.environment["PYTHONPATH"])
        XCTAssertFalse(launch.arguments.contains("/trusted/project"))
        XCTAssertTrue(launch.arguments.contains("--manifest"))
        XCTAssertTrue(launch.arguments.contains("/trusted/manifest.json"))
        XCTAssertTrue(launch.arguments.contains("--index-root"))
        XCTAssertTrue(launch.arguments.contains("/trusted/index"))
        XCTAssertTrue(launch.arguments.contains("--source-manifest-json"))
        XCTAssertTrue(launch.arguments.contains("/trusted/source_a.json"))
        XCTAssertTrue(launch.arguments.contains("/trusted/source_b.json"))
        XCTAssertTrue(launch.arguments.contains("--allowed-inventory-root"))
        XCTAssertTrue(launch.arguments.contains("/trusted/inventory"))
        XCTAssertTrue(launch.arguments.contains("--expected-attestation-sha256"))
        XCTAssertTrue(launch.arguments.contains(attestationSHA))
        XCTAssertTrue(launch.arguments.contains("--model-profile-json"))
        XCTAssertTrue(launch.arguments.contains("/trusted/profile.json"))
        XCTAssertTrue(launch.arguments.contains("--hybrid-config-json"))
        XCTAssertTrue(launch.arguments.contains("/trusted/hybrid.json"))
        XCTAssertTrue(launch.arguments.contains("--video-config-json"))
        XCTAssertTrue(launch.arguments.contains("/trusted/video.json"))
        XCTAssertTrue(launch.arguments.contains("--personal-local-library-model-root"))
        XCTAssertTrue(launch.arguments.contains("--media-presentation-config"))
    }

    @MainActor
    func testIncompleteOrMalformedCoreCLIFlagsFailClosedWithoutPartialState() {
        let invalidCases: [[String]] = [
            ["--python-path", "/trusted/bin/python3", "--project-root"],
            ["--python-path", "/trusted/bin/python3", "--manifest-path", "--index-root", "/trusted/index"],
            ["--python-path", "/trusted/bin/python3", "--source-manifest-json"],
            ["--python-path", "/trusted/bin/python3", "--index-root", ""],
            ["--python-path", "/trusted/bin/python3", "--python-path", "/other/python3"],
            ["--python-path", "/trusted/bin/python3", "--expected-attestation-sha256", "not-a-sha256"],
        ]

        for arguments in invalidCases {
            XCTAssertNil(CoreBridgeStartupConfiguration.parse(arguments: arguments))
            let model = DiscoveryModel(launcherArguments: arguments)
            let settings = model.startupSettings
            XCTAssertEqual(settings.pythonPath, "", "Failed parse must not leave partial state for \(arguments)")
            XCTAssertEqual(settings.projectRoot, "")
            XCTAssertEqual(settings.manifestPath, "")
            XCTAssertEqual(settings.indexRoot, "")
            XCTAssertEqual(settings.sourceManifestPaths, [])
            XCTAssertEqual(settings.allowedInventoryRoot, "")
            XCTAssertEqual(settings.expectedAttestationSHA256, "")
            XCTAssertEqual(settings.modelProfilePath, "")
            XCTAssertEqual(settings.hybridConfigPath, "")
            XCTAssertEqual(settings.videoConfigPath, "")
        }
    }

    func testLibraryReconcileAndLibraryCatalogContracts() throws {
        let reconcileData = try BridgeRequestContract.encode(
            requestID: "req-reconcile", operation: "library_reconcile",
            arguments: ["library_id": "lib-1", "job_id": "job-1"]
        )
        XCTAssertFalse(reconcileData.isEmpty)
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "req-reconcile-missing-job", operation: "library_reconcile",
            arguments: ["library_id": "lib-1"]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "req-reconcile-bad", operation: "library_reconcile",
            arguments: ["library_id": "lib-1", "job_id": "job-1", "extra": true]
        ))
        let reconcileEnvelope = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-reconcile", status: "OK", error_code: nil,
            result: .object(["status": .string("OK"), "library_id": .string("lib-1"), "state": .string("RECONCILED")])
        )
        XCTAssertNoThrow(try BridgeResponseContract.validate(reconcileEnvelope, operation: .library_reconcile))

        let catalogData = try BridgeRequestContract.encode(
            requestID: "req-catalog", operation: "library_catalog",
            arguments: ["library_id": "lib-1", "limit": 25, "offset": 0]
        )
        XCTAssertFalse(catalogData.isEmpty)
        let catalogMinimal = try BridgeRequestContract.encode(
            requestID: "req-catalog-min", operation: "library_catalog",
            arguments: ["library_id": "lib-1"]
        )
        XCTAssertFalse(catalogMinimal.isEmpty)
        let catalogTargeted = try BridgeRequestContract.encode(
            requestID: "req-catalog-occ", operation: "library_catalog",
            arguments: ["library_id": "lib-1", "occurrence_id": "occ-1500", "limit": 1, "offset": 0]
        )
        XCTAssertFalse(catalogTargeted.isEmpty)
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "req-catalog-blank-occ", operation: "library_catalog",
            arguments: ["library_id": "lib-1", "occurrence_id": "   "]
        ))
        XCTAssertThrowsError(try BridgeRequestContract.encode(
            requestID: "req-catalog-missing", operation: "library_catalog",
            arguments: ["limit": 10]
        ))
        let catalogEnvelope = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-catalog", status: "OK", error_code: nil,
            result: .object([
                "status": .string("OK"),
                "items": .array([]),
                "total": .integer(0),
                "offset": .integer(0),
            ])
        )
        XCTAssertNoThrow(try BridgeResponseContract.validate(catalogEnvelope, operation: .library_catalog))
        let generationBoundCatalogEnvelope = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-catalog-bound", status: "OK", error_code: nil,
            result: .object([
                "status": .string("OK"), "items": .array([]), "total": .integer(0),
                "offset": .integer(0), "generation": .string(String(repeating: "a", count: 64)),
            ])
        )
        XCTAssertNoThrow(try BridgeResponseContract.validate(generationBoundCatalogEnvelope, operation: .library_catalog))
    }

    func testTopLevelErrorCodeValidationWithOptionalResult() throws {
        let validOmitted = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-err-1", status: "ERROR",
            error_code: "BRIDGE_OPERATION_FAILED_01", result: nil
        )
        XCTAssertNoThrow(try BridgeResponseContract.validate(validOmitted, operation: .library_reconcile))

        let validNull = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-err-2", status: "UNAVAILABLE",
            error_code: "NOT_READY", result: .null
        )
        XCTAssertNoThrow(try BridgeResponseContract.validate(validNull, operation: .library_catalog))

        let invalidLowercase = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-err-3", status: "ERROR",
            error_code: "lowercase_not_allowed", result: nil
        )
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalidLowercase, operation: .library_reconcile))

        let invalidTooLong = RawBridgeTransportEnvelope(
            protocol_version: 1, request_id: "req-err-4", status: "ERROR",
            error_code: String(repeating: "A", count: 65), result: nil
        )
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalidTooLong, operation: .library_reconcile))
    }

    func testStderrRingBufferIsBoundedAndRedactsSecretsAndHomePaths() {
        let ring = BridgeStderrRingBuffer()
        let prefix = String(repeating: "x", count: 10_000)
        let suffix = " path=/Users/alice/secret token=abc123 Bearer eyJhbGciOiJIUzI1NiJ9 api_key:sk-live-999"
        ring.append(Data((prefix + suffix).utf8))

        XCTAssertEqual(ring.byteCount, 8_192)
        let tail = ring.redactedTail()
        XCTAssertFalse(tail.contains("/Users/alice"))
        XCTAssertTrue(tail.contains("<HOME>"))
        XCTAssertFalse(tail.contains("abc123"))
        XCTAssertFalse(tail.contains("eyJhbGciOiJIUzI1NiJ9"))
        XCTAssertFalse(tail.contains("sk-live-999"))
        XCTAssertTrue(tail.contains("<REDACTED>"))
    }

    func testValidatedShortTmpDirRules() throws {
        XCTAssertNil(validatedShortTmpDir(from: [:]))
        XCTAssertNil(validatedShortTmpDir(from: ["TMPDIR": "relative/tmp"]))
        XCTAssertNil(validatedShortTmpDir(from: ["TMPDIR": "/" + String(repeating: "a", count: 70)]))
        XCTAssertEqual(validatedShortTmpDir(from: ["TMPDIR": "/tmp"]), "/tmp")
    }

    private func personalSavedWindowReference(
        collectionID: String,
        generationID: String,
        windowFingerprint: String
    ) -> [String: Any] {
        var record = savedWindowReferenceRecord(selectionID: "selection-personal-1", collectionID: collectionID)
        var hitKey = (record["hit_key"] as? [String: Any]) ?? [:]
        hitKey["generation_id"] = generationID
        hitKey["window_fingerprint"] = windowFingerprint
        hitKey["occurrence_id"] = "occ-personal-1"
        hitKey["source_revision_id"] = "rev-personal-1"
        hitKey["stream_index"] = 0
        hitKey["start_pts"] = 9001
        hitKey["end_pts_exclusive"] = 18001
        record["hit_key"] = hitKey
        record["original_rank"] = 1
        record["score"] = 0.91
        return record
    }

    private func makePersonalMatchedHitJSON(windowFingerprint: String) -> Data {
        Data("""
        {
            "occurrence_id": "occ-personal-1",
            "window_fingerprint": "\(windowFingerprint)",
            "score": 0.91,
            "stream_index": 0,
            "start_pts": 9001,
            "end_pts_exclusive": 18001,
            "timebase_num": 1001,
            "timebase_den": 30000,
            "source_revision_id": "rev-personal-1",
            "relative_path": "clip.mp4",
            "evidence_class": "MATCHED"
        }
        """.utf8)
    }

    private func assertPersonalMatchedReferenceAndSummary(
        _ responseFrame: Data,
        collectionID: String,
        generationID: String,
        windowFingerprint: String
    ) throws {
        let decodedEnvelope = try JSONDecoder().decode(BridgeEnvelope.self, from: responseFrame)
        let savedReference = try XCTUnwrap(decodedEnvelope.result?.reference)
        XCTAssertEqual(savedReference.collection_id, collectionID)
        XCTAssertEqual(savedReference.evidence_class, "MATCHED")
        XCTAssertEqual(savedReference.hit_key.occurrenceID, "occ-personal-1")
        XCTAssertEqual(savedReference.hit_key.sourceRevisionID, "rev-personal-1")
        XCTAssertEqual(savedReference.hit_key.windowFingerprint, windowFingerprint)
        XCTAssertEqual(savedReference.hit_key.generationID, generationID)
        let summary = SourceTimingFormatting.windowSummary(
            startPTS: savedReference.hit_key.startPTS,
            endPTSExclusive: savedReference.hit_key.endPTSExclusive,
            timebaseNumerator: savedReference.hit_key.timebaseNum,
            timebaseDenominator: savedReference.hit_key.timebaseDen,
            evidenceClass: savedReference.evidence_class
        )
        XCTAssertTrue(summary.hasSuffix(" · MATCHED"))
        XCTAssertFalse(summary.contains("VISUALLY_OBSERVED"))
    }

    @MainActor
    func testPersonalHitDecodesAndPreservesMatchedEvidenceClassAcrossCollectionSaveAndSummary() async throws {
        let generationID = String(repeating: "a", count: 64)
        let windowFingerprint = String(repeating: "d", count: 64)
        let decodedHit = try JSONDecoder().decode(
            ManagedLibraryReply.Hit.self,
            from: makePersonalMatchedHitJSON(windowFingerprint: windowFingerprint)
        )
        XCTAssertEqual(decodedHit.evidence_class, "MATCHED")
        XCTAssertEqual(decodedHit.occurrence_id, "occ-personal-1")
        XCTAssertEqual(decodedHit.source_revision_id, "rev-personal-1")
        XCTAssertEqual(decodedHit.window_fingerprint, windowFingerprint)

        let responseFrame = try collectionAddWindowFrame(
            collectionID: "col-personal-1",
            title: "Personal Saved",
            reference: personalSavedWindowReference(
                collectionID: "col-personal-1",
                generationID: generationID,
                windowFingerprint: windowFingerprint
            )
        )
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([responseFrame])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        let savedCollection = try await model.savePersonalHitToCollection(
            collectionID: "col-personal-1",
            libraryID: "lib-personal-1",
            generationID: generationID,
            hit: decodedHit
        )
        XCTAssertEqual(savedCollection.collection_id, "col-personal-1")
        XCTAssertEqual(savedCollection.title, "Personal Saved")

        let request = try XCTUnwrap(child.requests.last)
        XCTAssertEqual(request["operation"] as? String, BridgeOperation.collection_add_window.rawValue)
        let arguments = try XCTUnwrap(request["arguments"] as? [String: Any])
        XCTAssertEqual(arguments["collection_id"] as? String, "col-personal-1")
        let forwardedHit = try XCTUnwrap(arguments["hit"] as? [String: Any])
        XCTAssertEqual(forwardedHit["library_id"] as? String, "lib-personal-1")
        XCTAssertEqual(forwardedHit["generation"] as? String, generationID)
        XCTAssertEqual(forwardedHit["occurrence_id"] as? String, "occ-personal-1")
        XCTAssertEqual(forwardedHit["window_fingerprint"] as? String, windowFingerprint)
        XCTAssertEqual(forwardedHit["evidence_class"] as? String, "MATCHED")

        try assertPersonalMatchedReferenceAndSummary(
            responseFrame,
            collectionID: "col-personal-1",
            generationID: generationID,
            windowFingerprint: windowFingerprint
        )
    }

    @MainActor
    func testCollectionAddWindowRejectsMissingOrMalformedReference() async throws {
        let missingRefFrame = try collectionMutationFrame(collectionID: "col-personal-1", title: "Missing Ref")
        let nonObjectRefFrame = try wireFrame(["status": "OK", "reference": "not-an-object"])
        for (label, frame) in [("missing reference", missingRefFrame), ("non-object reference", nonObjectRefFrame)] {
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: frame)
            XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: .collection_add_window)) { error in
                guard case BridgeError.invalidPayload = error else {
                    return XCTFail("Expected BridgeError.invalidPayload for \(label), got \(error)")
                }
            }
        }

        let hit = ManagedLibraryReply.Hit(
            occurrence_id: "occ-personal-1",
            window_fingerprint: String(repeating: "d", count: 64),
            score: 0.91,
            stream_index: 0,
            start_pts: 9001,
            end_pts_exclusive: 18001,
            timebase_num: 1001,
            timebase_den: 30000,
            source_revision_id: "rev-personal-1",
            relative_path: "clip.mp4",
            evidence_class: "MATCHED"
        )
        let child = ControlledBridgeChild()
        child.setNextResponseChunks([missingRefFrame])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))
        do {
            _ = try await model.savePersonalHitToCollection(
                collectionID: "col-personal-1",
                libraryID: "lib-personal-1",
                generationID: String(repeating: "a", count: 64),
                hit: hit
            )
            XCTFail("Expected collection_add_window without reference to fail closed")
        } catch let error as BridgeError {
            guard case .invalidPayload = error else {
                return XCTFail("Expected BridgeError.invalidPayload, got \(error)")
            }
        }

        var malformedReference = savedWindowReferenceRecord(collectionID: "col-personal-1")
        malformedReference["evidence_class"] = "UNSUPPORTED"
        let malformedFrame = try collectionAddWindowFrame(
            collectionID: "col-personal-1",
            title: "Malformed Ref",
            reference: malformedReference
        )
        XCTAssertThrowsError(try JSONDecoder().decode(BridgeEnvelope.self, from: malformedFrame))
    }

    func testBridgeResponseContractAcceptsCanonicalOperationAndRejectsUnnormalizedOperation() throws {
        let cases: [(BridgeOperation, String, String, String, String)] = [
            (.search_hybrid, "HYBRID", "candidates", "query-point-hybrid", "search"),
            (.search_video, "OK", "hits", "query-video", "search_hybrid"),
            (.search_by_image, "OK", "hits", "search-by-image", "search_video"),
            (.similarity, "OK", "candidates", "SIMILARITY", "search"),
        ]

        for (operation, innerStatus, payloadKey, unnormalizedLabel, mismatchedLabel) in cases {
            let canonicalEnvelope = RawBridgeTransportEnvelope(
                protocol_version: 1,
                request_id: "req-canon-\(operation.rawValue)",
                status: "OK",
                error_code: nil,
                result: .object([
                    "status": .string(innerStatus),
                    "operation": .string(operation.rawValue),
                    payloadKey: .array([]),
                ])
            )
            XCTAssertNoThrow(
                try BridgeResponseContract.validate(canonicalEnvelope, operation: operation),
                "Canonical bridge operation \(operation.rawValue) must be accepted"
            )

            for invalidLabel in [unnormalizedLabel, mismatchedLabel] {
                let invalidEnvelope = RawBridgeTransportEnvelope(
                    protocol_version: 1,
                    request_id: "req-invalid-\(operation.rawValue)-\(invalidLabel)",
                    status: "OK",
                    error_code: nil,
                    result: .object([
                        "status": .string(innerStatus),
                        "operation": .string(invalidLabel),
                        payloadKey: .array([]),
                    ])
                )
                XCTAssertThrowsError(
                    try BridgeResponseContract.validate(invalidEnvelope, operation: operation),
                    "Unnormalized or mismatched operation '\(invalidLabel)' must be rejected for \(operation.rawValue)"
                ) { error in
                    guard case BridgeError.invalidPayload = error else {
                        return XCTFail("Expected BridgeError.invalidPayload for \(operation.rawValue) with '\(invalidLabel)', got \(error)")
                    }
                }
            }
        }
    }

    func testManagedLibraryReplyHitDecodesOptionalEvidenceClass() throws {
        let withEvidenceClass = Data(#"""
        {
            "occurrence_id": "occ-personal-1",
            "window_fingerprint": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
            "score": 0.91,
            "stream_index": 0,
            "start_pts": 1000,
            "end_pts_exclusive": 2000,
            "timebase_num": 1,
            "timebase_den": 1000,
            "source_revision_id": "rev-personal-1",
            "relative_path": "clip.mp4",
            "evidence_class": "MATCHED"
        }
        """#.utf8)
        let decodedWith = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: withEvidenceClass)
        XCTAssertEqual(decodedWith.occurrence_id, "occ-personal-1")
        XCTAssertEqual(decodedWith.evidence_class, "MATCHED")

        let withoutEvidenceClass = Data(#"""
        {
            "occurrence_id": "occ-personal-2",
            "window_fingerprint": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
            "score": 0.85,
            "stream_index": 0,
            "start_pts": 2000,
            "end_pts_exclusive": 3000,
            "timebase_num": 1,
            "timebase_den": 1000,
            "source_revision_id": "rev-personal-2",
            "relative_path": "clip2.mp4"
        }
        """#.utf8)
        let decodedWithout = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: withoutEvidenceClass)
        XCTAssertEqual(decodedWithout.occurrence_id, "occ-personal-2")
        XCTAssertNil(decodedWithout.evidence_class)
    }

    func testSavedWindowReferenceDecoderPreservesPersonalMatchedAndRejectsInvalidEvidenceClass() throws {
        var record = savedWindowReferenceRecord()
        var hitKey = try XCTUnwrap(record["hit_key"] as? [String: Any])
        hitKey["query_id"] = "personal:lib_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        record["hit_key"] = hitKey
        record["evidence_class"] = "MATCHED"

        let reference = try JSONDecoder().decode(
            BridgeSavedWindowReference.self,
            from: JSONSerialization.data(withJSONObject: record)
        )
        XCTAssertEqual(reference.hit_key.queryID, "personal:lib_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        XCTAssertEqual(reference.evidence_class, "MATCHED")

        var invalid = record
        invalid["evidence_class"] = "NOT_OBSERVED"
        XCTAssertThrowsError(try JSONDecoder().decode(
            BridgeSavedWindowReference.self,
            from: JSONSerialization.data(withJSONObject: invalid)
        ))
    }

    @MainActor
    func testSavePersonalHitToCollectionForwardsEvidenceClassOrDefaultsToMatched() async throws {
        let child = ControlledBridgeChild()
        let generationID = String(repeating: "b", count: 64)
        let firstFingerprint = String(repeating: "a", count: 64)
        let secondFingerprint = String(repeating: "c", count: 64)
        child.setResponseSequence([
            [try collectionAddWindowFrame(
                collectionID: "col-personal-1",
                title: "Personal Saves",
                reference: personalSavedWindowReference(
                    collectionID: "col-personal-1",
                    generationID: generationID,
                    windowFingerprint: firstFingerprint
                )
            )],
            [try collectionAddWindowFrame(
                collectionID: "col-personal-1",
                title: "Personal Saves",
                reference: personalSavedWindowReference(
                    collectionID: "col-personal-1",
                    generationID: generationID,
                    windowFingerprint: secondFingerprint
                )
            )],
        ])
        let model = DiscoveryModel(bridge: PythonBridge(controller: child))

        let matchedHit = ManagedLibraryReply.Hit(
            occurrence_id: "occ-1",
            window_fingerprint: firstFingerprint,
            score: 0.9,
            stream_index: 0,
            start_pts: 1000,
            end_pts_exclusive: 2000,
            timebase_num: 1,
            timebase_den: 1000,
            source_revision_id: "rev-1",
            relative_path: "clip.mp4",
            evidence_class: "MATCHED"
        )
        _ = try await model.savePersonalHitToCollection(
            collectionID: "col-personal-1",
            libraryID: "lib-1",
            generationID: generationID,
            hit: matchedHit
        )

        let omittedEvidenceHit = ManagedLibraryReply.Hit(
            occurrence_id: "occ-2",
            window_fingerprint: secondFingerprint,
            score: 0.8,
            stream_index: 0,
            start_pts: 2000,
            end_pts_exclusive: 3000,
            timebase_num: 1,
            timebase_den: 1000,
            source_revision_id: "rev-2",
            relative_path: "clip2.mp4"
        )
        _ = try await model.savePersonalHitToCollection(
            collectionID: "col-personal-1",
            libraryID: "lib-1",
            generationID: generationID,
            hit: omittedEvidenceHit
        )

        XCTAssertEqual(child.requests.count, 2)
        for request in child.requests {
            XCTAssertEqual(request["operation"] as? String, "collection_add_window")
            let arguments = try XCTUnwrap(request["arguments"] as? [String: Any])
            let hit = try XCTUnwrap(arguments["hit"] as? [String: Any])
            XCTAssertEqual(hit["evidence_class"] as? String, "MATCHED")
        }
    }

}
