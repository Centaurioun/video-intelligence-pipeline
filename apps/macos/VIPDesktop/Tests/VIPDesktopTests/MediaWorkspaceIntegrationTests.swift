import XCTest
import CryptoKit
import CoreGraphics
import ImageIO
import Foundation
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
        private let imageEntered = DispatchSemaphore(value: 0)
        private let imageRelease = DispatchSemaphore(value: 0)
        private let imageData: Data
        private var running = false
        private var generation: UUID?
        private var nextFrame = Data()
        private var blockNextAcknowledgement = false
        private var blockNextImage = false
        private var nextAckResponseQueryID: String?
        private var nextManifestOffset: Int?
        private var imageCommitmentMismatchKinds = Set<String>()
        private var operations: [String] = []
        private var nextSearchStatus = "OK"
        private var noMatchQueryIDs = Set<String>()
        private var acknowledgedQueryIDs: [String] = []
        private var acceptedQueryID: String?
        private var manifestCommitments: [String: String] = [:]
        private var samplesByScope: [String: [String: Any]] = [:]

        init(imageData: Data) { self.imageData = imageData }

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

        var serverAcceptedQueryID: String? {
            lock.lock(); defer { lock.unlock() }
            return acceptedQueryID
        }

        func operationCount(_ operation: String) -> Int { observedOperations.filter { $0 == operation }.count }

        func blockNextAcknowledgementResponse() {
            lock.lock(); blockNextAcknowledgement = true; lock.unlock()
        }

        func waitForAcknowledgement(timeout: TimeInterval = 2) -> Bool {
            acknowledgementEntered.wait(timeout: .now() + timeout) == .success
        }

        func releaseAcknowledgement() { acknowledgementRelease.signal() }

        func makeNextAcknowledgementUncertain() {
            lock.lock(); nextAckResponseQueryID = "unexpected-query-id"; lock.unlock()
        }

        func setNextManifestOffset(_ offset: Int) {
            lock.lock(); nextManifestOffset = offset; lock.unlock()
        }

        func mismatchNextImageCommitment(for kind: String) {
            lock.lock(); imageCommitmentMismatchKinds.insert(kind); lock.unlock()
        }

        func blockNextImageResponse() {
            lock.lock(); blockNextImage = true; lock.unlock()
        }

        func waitForImage(timeout: TimeInterval = 2) -> Bool {
            imageEntered.wait(timeout: .now() + timeout) == .success
        }

        func releaseImage() { imageRelease.signal() }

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
            defer { lock.unlock() }
            guard running, self.generation == generation else { throw BridgeError.notRunning }
            operations.append(operation)
            let result: [String: Any]
            switch operation {
            case "search_personal_local_library":
                guard let query = arguments["query"] as? String else { throw BridgeError.invalidEnvelope }
                let queryDigest = Self.digest(Data(query.utf8))
                let status = nextSearchStatus
                nextSearchStatus = "OK"
                if status == "NO_MATCH" { noMatchQueryIDs.insert("q-\(query)") }
                let hits: [[String: Any]] = status == "NO_MATCH" ? [] : [[
                    "rank": 1, "score": 0.8, "generation_id": "g", "revision_id": "r",
                    "row_id": query == "A" ? 1 : 2, "expected_ordinal": 1,
                    "window_fingerprint": Self.digest(Data("window-\(query)".utf8)), "occurrence_id": "occ-\(query)",
                    "source_revision_id": "sr", "source_sha256": String(repeating: "a", count: 64),
                    "stream_index": 0, "start_pts": -4, "end_pts_exclusive": 10,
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
                guard let queryID = arguments["query_id"] as? String else { throw BridgeError.invalidEnvelope }
                acknowledgedQueryIDs.append(queryID)
                acceptedQueryID = queryID
                let responseQueryID = nextAckResponseQueryID ?? queryID
                nextAckResponseQueryID = nil
                result = ["status": "OK", "query_id": queryID,
                          "accepted_hit_count": noMatchQueryIDs.contains(queryID) ? 0 : 1]
                var ack = result
                ack["query_id"] = responseQueryID
                let frame = try Self.frame(requestID: requestID, status: "OK", result: ack)
                nextFrame = frame
                return
            case "media_catalog":
                let key: [String: Any] = [
                    "catalog_sha256": Self.digest(Data("catalog".utf8)), "occurrence_id": "source-occurrence",
                    "source_revision_id": "source-revision", "source_sha256": String(repeating: "9", count: 64),
                    "stream_index": 0,
                ]
                result = [
                    "status": "OK", "items": [[
                        "source_key": key, "label": "synthetic-source", "presence_state": "PRESENT",
                        "identity_state": "VERIFIED", "index_state": "INDEXED", "preview_state": "NOT_OBSERVED",
                        "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": NSNull(),
                    ]], "declared_count": 1, "presence_counts": ["PRESENT": 1], "index_counts": ["INDEXED": 1],
                    "preview_counts": ["NOT_OBSERVED": 1],
                    "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": 1,
                              "archive_coverage_state": "NOT_OBSERVED"],
                    "coverage_state": "UNKNOWN", "filtered_count": 1,
                    "limit": arguments["limit"] as? Int ?? 50, "offset": arguments["offset"] as? Int ?? 0,
                    "next_offset": NSNull(),
                ]
            case "media_manifest":
                guard let scope = arguments["scope"] as? [String: Any],
                      let kind = scope["kind"] as? String else { throw BridgeError.invalidEnvelope }
                let scopeKey = try Self.canonicalKey(scope)
                let commitment = Self.digest(Data("manifest-\(scopeKey)".utf8))
                let profile = kind == "SOURCE" ? "SELECTED" : "CARD"
                let sample: [String: Any] = [
                    "sample_id": "sample-1", "pts": 0, "timebase_num": 1, "timebase_den": 1000,
                    "timing_basis": "SOURCE_NATIVE_PTS", "requested_position": NSNull(), "media_state": "READY",
                    "derivative_id": "derivative-1", "profile": profile,
                    "artifact_sha256": Self.digest(imageData), "mime": "image/png", "byte_length": imageData.count,
                    "width": 1, "height": 1, "parent_commitment_sha256": commitment,
                ]
                manifestCommitments[scopeKey] = commitment
                samplesByScope[scopeKey] = sample
                let offset = nextManifestOffset ?? (arguments["offset"] as? Int ?? 0)
                nextManifestOffset = nil
                result = [
                    "status": "OK", "scope": scope, "samples": [sample],
                    "manifest_commitment_sha256": commitment, "physical_sample_count": 1, "rendition_count": 1,
                    "limit": arguments["limit"] as? Int ?? 8, "offset": offset, "next_offset": NSNull(),
                ]
            case "media_image":
                guard let scope = arguments["scope"] as? [String: Any],
                      let kind = scope["kind"] as? String else { throw BridgeError.invalidEnvelope }
                let scopeKey = try Self.canonicalKey(scope)
                guard let sample = samplesByScope[scopeKey], let commitment = manifestCommitments[scopeKey] else {
                    throw BridgeError.invalidPayload
                }
                let responseCommitment = imageCommitmentMismatchKinds.remove(kind) == nil
                    ? commitment : Self.digest(Data("wrong-manifest".utf8))
                result = [
                    "status": "OK", "scope": scope, "sample": sample,
                    "manifest_commitment_sha256": responseCommitment,
                    "image_bytes_base64": imageData.base64EncodedString(), "image_byte_length": imageData.count,
                ]
            default:
                result = ["status": "OK"]
            }
            let envelopeStatus = operation == "search_personal_local_library"
                ? result["status"] as? String ?? "OK" : "OK"
            nextFrame = try Self.frame(requestID: requestID, status: envelopeStatus, result: result)
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.lock()
            guard running, self.generation == generation else { lock.unlock(); throw BridgeError.notRunning }
            let frame = nextFrame
            nextFrame = Data()
            let shouldBlockAcknowledgement = blockNextAcknowledgement && operations.last == "media_accept_snapshot"
            if shouldBlockAcknowledgement { blockNextAcknowledgement = false }
            let shouldBlockImage = blockNextImage && operations.last == "media_image"
            if shouldBlockImage { blockNextImage = false }
            lock.unlock()
            if shouldBlockAcknowledgement {
                acknowledgementEntered.signal()
                _ = acknowledgementRelease.wait(timeout: .now() + 2)
            }
            if shouldBlockImage {
                imageEntered.signal()
                _ = imageRelease.wait(timeout: .now() + 2)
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

        private static func frame(requestID: String, status: String, result: [String: Any]) throws -> Data {
            try JSONSerialization.data(withJSONObject: [
                "protocol_version": 1, "request_id": requestID, "status": status, "result": result,
            ], options: [.sortedKeys]) + Data([0x0a])
        }

        private static func canonicalKey(_ value: [String: Any]) throws -> String {
            String(decoding: try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]), as: UTF8.self)
        }

        private static func digest(_ data: Data) -> String {
            SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        }
    }

    private func digest(_ value: String) -> String {
        SHA256.hash(data: Data(value.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    private func imageFixture() -> Data {
        let bitmap = CGImage(width: 1, height: 1, bitsPerComponent: 8, bitsPerPixel: 32,
            bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
            provider: CGDataProvider(data: Data(repeating: 0, count: 4) as CFData)!, decode: nil,
            shouldInterpolate: false, intent: .defaultIntent)!
        let output = NSMutableData()
        let destination = CGImageDestinationCreateWithData(output, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(destination, bitmap, nil)
        precondition(CGImageDestinationFinalize(destination))
        return output as Data
    }

    private func makeChild() -> AcknowledgementBarrierChild {
        AcknowledgementBarrierChild(imageData: imageFixture())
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
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let acceptedHits = model.personalLocalHits
        let acceptedSnapshot = model.personalLocalAcceptance
        let manifestsBefore = child.operationCount("media_manifest")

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
        XCTAssertEqual(child.operationCount("media_manifest"), manifestsBefore)
        XCTAssertTrue(child.observedAcknowledgements.contains("q-B"), "The server-side B ACK completed before stale UI state was rejected")
        XCTAssertTrue(model.personalLocalStatus.contains("Showing accepted results for: A"))
        if case .operationallyAccepted = model.personalLocalLibrarySearchCapability {
            XCTFail("A stale ACK must not restore live search authority for the visible old presentation")
        }
    }

    func testPendingAcknowledgementRejectsQueryContextABA() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let acceptedHits = model.personalLocalHits
        let acceptedSnapshot = model.personalLocalAcceptance
        let manifestsBefore = child.operationCount("media_manifest")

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
        XCTAssertEqual(child.operationCount("media_manifest"), manifestsBefore)
        XCTAssertTrue(model.personalLocalStatus.contains("Showing accepted results for: A"))
    }

    func testExactCurrentAcknowledgementAcceptsReplacementSnapshot() async {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "B"

        await model.searchPersonalLocal()

        XCTAssertEqual(model.personalLocalHits.first?.occurrence_id, "occ-B")
        XCTAssertEqual(model.personalLocalAcceptance?.query, "B")
        XCTAssertEqual(child.observedOperations.filter { $0 == "media_accept_snapshot" }.count, 1)
    }

    func testPendingAcknowledgementCannotCommitAfterDiscoverContextReplacement() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let manifestsBefore = child.operationCount("media_manifest")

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
        XCTAssertEqual(child.operationCount("media_manifest"), manifestsBefore)
    }

    func testCancelledSearchCannotCommitAfterAcknowledgementCompletes() async throws {
        let child = makeChild()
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
        let child = makeChild()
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

    func testAcknowledgedLiveWindowRequestLoadsManifestAndImage() async {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"

        await model.searchPersonalLocal()

        XCTAssertTrue(child.observedOperations.contains("media_accept_snapshot"))
        XCTAssertTrue(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(child.observedOperations.contains("media_image"))
        XCTAssertEqual(child.operationCount("media_manifest"), 1)
        XCTAssertEqual(child.operationCount("media_image"), 1)
        XCTAssertNotNil(model.personalLocalMediaImages[model.personalLocalHits.first?.id ?? ""],
                        "The valid image must be decoded and admitted")
    }

    func testHistoricalHitCannotIssueWindowRequestAfterNewAcknowledgement() async {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let oldHit = try! XCTUnwrap(model.personalLocalHits.first)
        let initialManifestCount = child.operationCount("media_manifest")

        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.personalLocalQuery = "C"
        child.releaseAcknowledgement()
        await pending.value
        XCTAssertEqual(model.personalLocalAcceptance?.query, "A")
        XCTAssertEqual(child.observedAcknowledgements.last, "q-B")
        XCTAssertEqual(child.serverAcceptedQueryID, "q-B")

        model.selectPersonalLocalHit(oldHit)
        for _ in 0..<100 where child.operationCount("media_manifest") == initialManifestCount { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertEqual(child.operationCount("media_manifest"), initialManifestCount,
                       "B's server-side ACK must not make historical A live for WINDOW media requests")
    }

    func testUncertainAcknowledgementDoesNotPromoteHistoricalHitToLiveWindow() async {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let oldHit = try! XCTUnwrap(model.personalLocalHits.first)
        let initialManifestCount = child.operationCount("media_manifest")

        model.personalLocalQuery = "B"
        child.makeNextAcknowledgementUncertain()
        await model.searchPersonalLocal()
        XCTAssertEqual(model.personalLocalAcceptance?.query, "A")
        XCTAssertEqual(child.observedAcknowledgements.last, "q-B")
        XCTAssertEqual(child.serverAcceptedQueryID, "q-B")
        model.selectPersonalLocalHit(oldHit)
        for _ in 0..<100 where child.operationCount("media_manifest") == initialManifestCount { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertEqual(child.operationCount("media_manifest"), initialManifestCount,
                       "An uncertain ACK cannot make historical A live again")
    }

    func testWindowImageWithDifferentManifestCommitmentIsNotAdmitted() async {
        let child = makeChild()
        child.mismatchNextImageCommitment(for: "WINDOW")
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hitID = model.personalLocalHits.first?.id ?? ""
        XCTAssertTrue(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(child.observedOperations.contains("media_image"))
        XCTAssertNil(model.personalLocalMediaImages[hitID],
                     "An image with a different accepted-manifest commitment cannot enter cache/display state")
    }

    func testUnexpectedWindowManifestPageIdentityDoesNotDeliverImage() async {
        let child = makeChild()
        child.setNextManifestOffset(1)
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hitID = model.personalLocalHits.first?.id ?? ""
        XCTAssertFalse(child.observedOperations.contains("media_image"),
                       "A response for a different page identity must be refused before image fetch")
        XCTAssertNil(model.personalLocalMediaImages[hitID])
    }

    func testContextChangeDuringImageDeliveryCannotPublishStaleWindowVisual() async throws {
        let child = makeChild()
        child.blockNextImageResponse()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        let search = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(entered, "The valid WINDOW image exchange should reach its deterministic barrier")
        model.personalLocalQuery = "B"
        child.releaseImage()
        await search.value
        let hitID = model.personalLocalHits.first?.id ?? ""
        XCTAssertNil(model.personalLocalMediaImages[hitID], "A stale delivery cannot publish after context generation changes")
    }

    func testSourceImageWithDifferentManifestCommitmentIsNotAdmitted() async throws {
        let child = makeChild()
        child.mismatchNextImageCommitment(for: "SOURCE")
        let model = configuredModel(child: child)
        let source = try JSONDecoder().decode(BridgeSource.self, from: JSONSerialization.data(withJSONObject: [
            "occurrence_id": "source-occurrence", "occurrence_identity_state": "VERIFIED",
            "revision_id": "source-revision", "source_sha256": String(repeating: "9", count: 64),
            "stream_index": 0, "source_availability": "PRESENT", "index_evidence_state": "INDEXED",
            "generation_id": NSNull(), "semantic_space_id": NSNull(), "preview_availability": "NOT_OBSERVED",
            "playback_state": "NOT_REQUESTED",
        ]))

        model.selectLibrarySource(source)
        for _ in 0..<100 where !child.observedOperations.contains("media_image") { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertTrue(child.observedOperations.contains("media_catalog"))
        XCTAssertTrue(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(child.observedOperations.contains("media_image"))
        XCTAssertNil(model.sourceMediaImages[source.id],
                     "SOURCE image commitment must match its exact admitted manifest commitment")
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
