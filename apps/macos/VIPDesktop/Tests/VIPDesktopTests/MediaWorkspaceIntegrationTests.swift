import XCTest
import CryptoKit
@testable import VIPDesktop

@MainActor
final class MediaWorkspaceIntegrationTests: XCTestCase {
    private final class Client: PersonalLocalDiscoveryClient {
        var responses: [PersonalLocalSearchResponse]
        init(_ responses: [PersonalLocalSearchResponse]) { self.responses = responses }
        func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
            responses.removeFirst()
        }
        func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
            XCTFail("Visual presentation must not initiate playback")
            throw BridgeError.invalidPayload
        }
    }

    private final class AcknowledgementBarrierChild: BridgeChildController, @unchecked Sendable {
        private let lock = NSLock()
        private let acknowledgementEntered = DispatchSemaphore(value: 0)
        private let acknowledgementRelease = DispatchSemaphore(value: 0)
        private var running = false
        private var generation: UUID?
        private var nextFrame = Data()
        private var blockNextAcknowledgement = false
        private var operations: [String] = []
        private var nextSearchStatus = "OK"
        private var noMatchQueryIDs = Set<String>()
        private var acknowledgedQueryIDs: [String] = []

        var isRunning: Bool {
            lock.lock(); defer { lock.unlock() }
            return running
        }

        var observedOperations: [String] {
            lock.lock(); defer { lock.unlock() }
            return operations
        }

        var observedAcknowledgements: [String] {
            lock.lock(); defer { lock.unlock() }
            return acknowledgedQueryIDs
        }

        func blockNextAcknowledgementResponse() {
            lock.lock(); blockNextAcknowledgement = true; lock.unlock()
        }

        func waitForAcknowledgement(timeout: TimeInterval = 2) -> Bool {
            acknowledgementEntered.wait(timeout: .now() + timeout) == .success
        }

        func releaseAcknowledgement() { acknowledgementRelease.signal() }

        func prepareNextSearch(status: String) {
            lock.lock(); nextSearchStatus = status; lock.unlock()
        }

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
                  let arguments = object["arguments"] as? [String: Any] else { throw BridgeError.invalidEnvelope }
            lock.lock()
            guard running, self.generation == generation else { lock.unlock(); throw BridgeError.notRunning }
            operations.append(operation)
            let result: [String: Any]
            switch operation {
            case "search_personal_local_library":
                guard let query = arguments["query"] as? String else { lock.unlock(); throw BridgeError.invalidEnvelope }
                let queryDigest = SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
                let status = nextSearchStatus
                nextSearchStatus = "OK"
                if status == "NO_MATCH" { noMatchQueryIDs.insert("q-\(query)") }
                let hits: [[String: Any]] = status == "NO_MATCH" ? [] : [[
                    "rank": 1, "score": 0.8, "generation_id": "g", "revision_id": "r",
                    "row_id": query == "A" ? 1 : 2, "expected_ordinal": 1,
                    "window_fingerprint": "window-\(query)", "occurrence_id": "occ-\(query)",
                    "source_revision_id": "sr", "source_sha256": String(repeating: "a", count: 64),
                    "stream_index": 0, "start_pts": 10, "end_pts_exclusive": 20,
                    "timebase_num": 1, "timebase_den": 1000,
                    "processor_receipt": ["processor_id": "fixture"], "policy": ["policy_id": "fixture"],
                    "evidence_class": "MATCHED", "binding_eligible": false,
                ]]
                result = [
                    "status": status, "operation": "personal-local-library-search", "query": query,
                    "query_id": "q-\(query)", "snapshot_sha256": String(repeating: "b", count: 64),
                    "query_sha256": queryDigest, "compatibility_sha256": String(repeating: "c", count: 64),
                    "hits": hits,
                ]
            case "media_accept_snapshot":
                guard let queryID = arguments["query_id"] as? String else { lock.unlock(); throw BridgeError.invalidEnvelope }
                acknowledgedQueryIDs.append(queryID)
                result = ["status": "OK", "query_id": queryID,
                          "accepted_hit_count": noMatchQueryIDs.contains(queryID) ? 0 : 1]
            default:
                result = ["status": "OK"]
            }
            let frame = try JSONSerialization.data(withJSONObject: [
                "protocol_version": 1, "request_id": requestID, "status": "OK", "result": result,
            ], options: [.sortedKeys]) + Data([0x0a])
            nextFrame = frame
            let envelopeStatus = operation == "search_personal_local_library"
                ? result["status"] as? String ?? "OK" : "OK"
            if envelopeStatus != "OK" {
                let statusFrame = try JSONSerialization.data(withJSONObject: [
                    "protocol_version": 1, "request_id": requestID, "status": envelopeStatus, "result": result,
                ], options: [.sortedKeys]) + Data([0x0a])
                nextFrame = statusFrame
            }
            lock.unlock()
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.lock()
            guard running, self.generation == generation else { lock.unlock(); throw BridgeError.notRunning }
            let frame = nextFrame
            nextFrame = Data()
            let shouldBlock = blockNextAcknowledgement && !operations.isEmpty && operations.last == "media_accept_snapshot"
            if shouldBlock { blockNextAcknowledgement = false }
            lock.unlock()
            if shouldBlock {
                acknowledgementEntered.signal()
                _ = acknowledgementRelease.wait(timeout: .now() + 2)
            }
            return frame
        }

        func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
            lock.lock(); defer { lock.unlock() }
            guard generation == self.generation else { return false }
            running = false
            acknowledgementRelease.signal()
            return true
        }

        func cleanupAfterExit(generation: UUID?) -> Bool {
            lock.lock(); defer { lock.unlock() }
            guard generation == self.generation else { return false }
            running = false
            self.generation = nil
            return true
        }
    }

    private func digest(_ value: String) -> String {
        SHA256.hash(data: Data(value.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    private func hit() -> PersonalLocalSearchHit {
        PersonalLocalSearchHit(rank: 1, score: 0.8, generation_id: "g", revision_id: "r", row_id: 1,
            expected_ordinal: 1, window_fingerprint: "window", occurrence_id: "occ", source_revision_id: "sr",
            source_sha256: String(repeating: "a", count: 64), stream_index: 0, start_pts: 10,
            end_pts_exclusive: 20, timebase_num: 1, timebase_den: 1000,
            processor_receipt: [:], policy: [:], evidence_class: "MATCHED", binding_eligible: false)
    }

    private func response(_ query: String, status: String, hits: [PersonalLocalSearchHit] = []) -> PersonalLocalSearchResponse {
        PersonalLocalSearchResponse(status: status, error_code: status == "ERROR" ? "SEARCH_FAILED" : nil,
            query: query, query_id: "q-\(query)", snapshot_sha256: String(repeating: "b", count: 64),
            query_sha256: digest(query), compatibility_sha256: String(repeating: "c", count: 64), hits: hits)
    }

    func testMountedDiscoveryKeepsAcceptedHitsAfterLaterFailure() async {
        let model = DiscoveryModel(launcherArguments: [
            "--personal-local-library-search-authorization-record", "/synthetic/authorization.json",
            "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
            "--personal-local-library-model-root", "/synthetic/model", "--personal-local-library-model-revision", "r1",
            "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
            "--personal-local-library-processor-digest", "synthetic-processor",
        ])
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "first"
        let first = hit()
        let client = Client([response("first", status: "OK", hits: [first]), response("second", status: "ERROR")])

        await model.searchPersonalLocal(using: client)
        XCTAssertEqual(model.personalLocalHits, [first])
        model.personalLocalQuery = "second"
        await model.searchPersonalLocal(using: client)

        XCTAssertEqual(model.personalLocalHits, [first])
        XCTAssertTrue(model.personalLocalStatus.contains("Showing previous accepted results"))
        XCTAssertEqual(WorkspaceDisplay.allCases.count, 4)
    }

    func testPendingAcknowledgementDoesNotCommitAfterQueryChanges() async throws {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let acceptedHits = model.personalLocalHits
        let acceptedSnapshot = model.personalLocalAcceptance

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.personalLocalQuery = "C"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertEqual(model.personalLocalQuery, "C")
        XCTAssertEqual(model.personalLocalHits, acceptedHits)
        XCTAssertEqual(model.personalLocalAcceptance, acceptedSnapshot)
        XCTAssertFalse(model.isWorking)
        XCTAssertFalse(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(child.observedAcknowledgements.contains("q-B"), "The server-side B ACK completed before stale UI state was rejected")
        XCTAssertTrue(model.personalLocalStatus.contains("Showing accepted results for: A"))
        if case .operationallyAccepted = model.personalLocalLibrarySearchCapability {
            XCTFail("A stale ACK must not restore live search authority for the visible old presentation")
        }
    }

    func testPendingAcknowledgementRejectsQueryContextABA() async throws {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let acceptedHits = model.personalLocalHits
        let acceptedSnapshot = model.personalLocalAcceptance

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.personalLocalQuery = "C"
        model.personalLocalQuery = "B"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertEqual(model.personalLocalHits, acceptedHits)
        XCTAssertEqual(model.personalLocalAcceptance, acceptedSnapshot)
        XCTAssertFalse(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(model.personalLocalStatus.contains("Showing accepted results for: A"))
    }

    func testExactCurrentAcknowledgementAcceptsReplacementSnapshot() async {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "B"

        await model.searchPersonalLocal()

        XCTAssertEqual(model.personalLocalHits.first?.occurrence_id, "occ-B")
        XCTAssertEqual(model.personalLocalAcceptance?.query, "B")
        XCTAssertEqual(child.observedOperations.filter { $0 == "media_accept_snapshot" }.count, 1)
    }

    func testPendingAcknowledgementCannotCommitAfterDiscoverContextReplacement() async throws {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.discoverSearchMode = .workspace
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertFalse(child.observedOperations.contains("media_manifest"))
    }

    func testCancelledSearchCannotCommitAfterAcknowledgementCompletes() async throws {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        pending.cancel()
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertTrue(model.personalLocalHits.isEmpty)
        XCTAssertNil(model.personalLocalAcceptance)
        XCTAssertFalse(child.observedOperations.contains("media_manifest"))
        XCTAssertFalse(model.isWorking)
        XCTAssertEqual(model.personalLocalStatus, "Personal Local search was cancelled.")
    }

    func testStaleNoMatchCannotClearAcceptedResultsAfterQueryChanges() async throws {
        let child = AcknowledgementBarrierChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let acceptedHits = model.personalLocalHits
        let acceptedSnapshot = model.personalLocalAcceptance
        child.prepareNextSearch(status: "NO_MATCH")

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.personalLocalQuery = "C"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertEqual(model.personalLocalHits, acceptedHits)
        XCTAssertEqual(model.personalLocalAcceptance, acceptedSnapshot)
        XCTAssertFalse(model.personalLocalStatus.contains("No matching moments were found."))
        XCTAssertTrue(model.personalLocalStatus.contains("Showing accepted results for: A"))
    }

    func testCurrentSearchFailureRetainsAcceptedResultsAndTheirAttribution() async {
        let model = DiscoveryModel(launcherArguments: personalLocalArguments)
        model.discoverSearchMode = .personalLocal
        model.personalLocalQuery = "A"
        let first = hit()
        let client = Client([response("A", status: "OK", hits: [first]), response("B", status: "ERROR")])
        await model.searchPersonalLocal(using: client)
        model.personalLocalQuery = "B"
        await model.searchPersonalLocal(using: client)

        XCTAssertEqual(model.personalLocalHits, [first])
        XCTAssertEqual(model.personalLocalAcceptance?.query, "A")
        XCTAssertTrue(model.personalLocalStatus.contains("Showing previous accepted results"))
        XCTAssertTrue(model.personalLocalStatus.contains("SEARCH_FAILED"))
    }

    private var personalLocalArguments: [String] { [
        "--personal-local-library-search-authorization-record", "/synthetic/authorization.json",
        "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
        "--personal-local-library-model-root", "/synthetic/model", "--personal-local-library-model-revision", "r1",
        "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
        "--personal-local-library-processor-digest", "synthetic-processor",
    ] }

    private func configuredModel(child: AcknowledgementBarrierChild) -> DiscoveryModel {
        let model = DiscoveryModel(launcherArguments: personalLocalArguments + [
            "--media-presentation-config", "/synthetic/config.json",
            "--expected-media-presentation-config-sha256", String(repeating: "d", count: 64),
        ], bridge: PythonBridge(controller: child))
        model.discoverSearchMode = .personalLocal
        return model
    }

    func testMediaStartupConfigurationRequiresPairedDigestAndPreservesOfflineBridgeFlags() {
        let digest = String(repeating: "d", count: 64)
        XCTAssertNil(MediaPresentationStartupConfiguration.parse(arguments: ["--media-presentation-config", "/synthetic/config.json"]))
        XCTAssertNil(MediaPresentationStartupConfiguration.parse(arguments: ["--expected-media-presentation-config-sha256", digest]))
        XCTAssertEqual(MediaPresentationStartupConfiguration.parse(arguments: [
            "--media-presentation-config", "/synthetic/config.json",
            "--expected-media-presentation-config-sha256", digest,
        ])?.configSHA256, digest)

        var settings = BridgeStartupSettings()
        settings.pythonPath = "/synthetic/python"
        settings.projectRoot = "/synthetic/project"
        settings.manifestPath = "/synthetic/manifest.json"
        settings.indexRoot = "/synthetic/index"
        settings.mediaPresentationConfigPath = "/synthetic/config.json"
        settings.expectedMediaPresentationConfigSHA256 = digest
        let launch = makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:])
        XCTAssertEqual(launch.environment["HF_HUB_OFFLINE"], "1")
        XCTAssertEqual(launch.environment["TRANSFORMERS_OFFLINE"], "1")
        XCTAssertTrue(launch.arguments.contains("--media-presentation-config"))
        XCTAssertTrue(launch.arguments.contains("--expected-media-presentation-config-sha256"))
    }

    private func rawSearchResponse(startPTS: String, endPTS: String,
                                   processorReceipt: String = #"{"processor_id":"fixture"}"#) -> Data {
        let queryHash = digest("q")
        return Data("""
        {"protocol_version":1,"request_id":"raw-boundary-1","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","query":"q","query_id":"raw-q","snapshot_sha256":"\(String(repeating: "b", count: 64))","query_sha256":"\(queryHash)","compatibility_sha256":"\(String(repeating: "c", count: 64))","hits":[{"rank":1,"score":0.5,"generation_id":"g","revision_id":"r","row_id":0,"expected_ordinal":0,"window_fingerprint":"w","occurrence_id":"o","source_revision_id":"sr","source_sha256":"\(String(repeating: "a", count: 64))","stream_index":0,"start_pts":\(startPTS),"end_pts_exclusive":\(endPTS),"timebase_num":1,"timebase_den":1,"processor_receipt":\(processorReceipt),"policy":{"policy_id":"fixture"},"evidence_class":"MATCHED","binding_eligible":false}]}}
        """.utf8)
    }

    func testRawBridgeIntegerBoundaryPreservesInt64ExtremesExactly() throws {
        let raw = rawSearchResponse(startPTS: "-9223372036854775808", endPTS: "9223372036854775807")
        let response = try decodePersonalLocalSearchResponse(
            from: raw, expectedRequestID: "raw-boundary-1", submittedQuery: "q", requestedTopK: 1
        )
        XCTAssertEqual(response.hits.first?.start_pts, Int.min)
        XCTAssertEqual(response.hits.first?.end_pts_exclusive, Int.max)
    }

    func testRawBridgeIntegerBoundaryRejectsOverflowExponentFractionAndBooleanTokens() {
        let invalidPairs = [
            ("9223372036854775808", "9223372036854775809"),
            ("-9223372036854775809", "-9223372036854775808"),
            ("1e0", "2"),
            ("1.0", "2"),
            ("1.5", "2"),
            ("true", "2"),
        ]
        for (start, end) in invalidPairs {
            XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
                from: rawSearchResponse(startPTS: start, endPTS: end),
                expectedRequestID: "raw-boundary-1", submittedQuery: "q", requestedTopK: 1
            ), "Expected raw integer tokens \(start)..<\(end) to be rejected")
        }
    }

    func testRawBridgeScannerRejectsNestedDuplicateKeysInHitEvidence() {
        let raw = rawSearchResponse(startPTS: "1", endPTS: "2",
                                    processorReceipt: #"{"processor_id":"first","nested":{"value":1,"value":2}}"#)
        XCTAssertThrowsError(try decodePersonalLocalSearchResponse(
            from: raw, expectedRequestID: "raw-boundary-1", submittedQuery: "q", requestedTopK: 1
        ))
    }

    func testRawBridgeJSONDecimalRoundTripsExactlyAndRejectsLossyFraction() throws {
        let token = "0.125"
        let raw = Data(token.utf8)
        let value = try JSONDecoder().decode(JSONValue.self, from: raw)
        XCTAssertEqual(value, .number(try XCTUnwrap(Decimal(string: token))))
        let encoded = try JSONEncoder().encode(value)
        XCTAssertEqual(try JSONDecoder().decode(JSONValue.self, from: encoded), value)
        XCTAssertEqual(String(data: encoded, encoding: .utf8), token)
        for lossy in ["0.123456789", "0.1234567890123456789012345678"] {
            XCTAssertThrowsError(try JSONDecoder().decode(JSONValue.self, from: Data(lossy.utf8)))
        }
    }
}
