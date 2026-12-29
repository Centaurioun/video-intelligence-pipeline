import XCTest
import CryptoKit
import CoreGraphics
import ImageIO
import Foundation
import Combine
import AVKit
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
        private let manifestEntered = DispatchSemaphore(value: 0)
        private let manifestRelease = DispatchSemaphore(value: 0)
        private let imageData: Data
        private var running = false
        private var generation: UUID?
        private var nextFrame = Data()
        private var blockNextAcknowledgement = false
        private var blockedImageResponses = 0
        private var blockedManifestResponses = 0
        private var failedManifestResponses = 0
        private var nextAckResponseQueryID: String?
        private var nextManifestOffset: Int?
        private var nextManifestLimit: Int?
        private var imageCommitmentMismatchKinds = Set<String>()
        private var imageFailureKinds = Set<String>()
        private var corruptImageKinds = Set<String>()
        private var missingSelectedSampleIDs = Set<String>()
        private var paginatedSourceManifest = false
        private var paginatedSourceSampleCount = 4
        private var streamAwareSourceFixture = false
        private var operations: [String] = []
        private var nextSearchStatus = "OK"
        private var acknowledgedQueryIDs: [String] = []
        private var acceptedQueryID: String?
        private var manifestCommitments: [String: String] = [:]
        private var samplesByScope: [String: [[String: Any]]] = [:]
        private var imageBytesByDerivative: [String: Data] = [:]
        private var lastCollectionSeekArguments: [String: Any]?
        private var addedWindowReference: [String: Any]?
        var collectionSeekKind = "POINT"
        var collectionSeekUnavailable = false
        var collectionSeekUnavailableErrorCode: String?
        var playbackUnavailable = false
        var playbackSourceLocator = "/synthetic/source.mov"
        var collectionSeekTargetPTS = 9001
        var collectionSeekEndPTSExclusive = 18001
        var collectionSeekTimebaseNum = 1001
        var collectionSeekTimebaseDen = 30000
        var observedCollectionSeekArguments: [String: Any]? { lock.lock(); defer { lock.unlock() }; return lastCollectionSeekArguments }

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

        func setNextManifestLimit(_ limit: Int) {
            lock.lock(); nextManifestLimit = limit; lock.unlock()
        }

        func mismatchNextImageCommitment(for kind: String) {
            lock.lock(); imageCommitmentMismatchKinds.insert(kind); lock.unlock()
        }

        func failNextImage(for kind: String) {
            lock.lock(); imageFailureKinds.insert(kind); lock.unlock()
        }

        func corruptNextImage(for kind: String) {
            lock.lock(); corruptImageKinds.insert(kind); lock.unlock()
        }

        func markSelectedSampleMissing(_ sampleID: String) {
            lock.lock(); missingSelectedSampleIDs.insert(sampleID); lock.unlock()
        }

        func enablePaginatedSourceManifest(sampleCount: Int = 4) {
            lock.lock(); paginatedSourceManifest = true; paginatedSourceSampleCount = sampleCount; lock.unlock()
        }

        func blockNextManifestResponse() { lock.lock(); blockedManifestResponses += 1; lock.unlock() }
        func failNextManifestResponse() { lock.lock(); failedManifestResponses += 1; lock.unlock() }
        func waitForManifest(timeout: TimeInterval = 2) -> Bool {
            manifestEntered.wait(timeout: .now() + timeout) == .success
        }
        func releaseManifest() { manifestRelease.signal() }

        func enableStreamAwareSourceFixture() {
            lock.lock(); streamAwareSourceFixture = true; lock.unlock()
        }

        func blockNextImageResponse() {
            lock.lock(); blockedImageResponses += 1; lock.unlock()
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
                let hits: [[String: Any]] = [[
                    "rank": 1, "score": status == "NO_MATCH" ? 0.0 : 0.8, "generation_id": "g", "revision_id": "r",
                    "row_id": query == "A" ? 1 : 2, "expected_ordinal": 1,
                    "window_fingerprint": Self.digest(Data("window-\(query)".utf8)), "occurrence_id": "occ-\(query)",
                    "source_revision_id": "sr", "source_sha256": String(repeating: "a", count: 64),
                    "stream_index": 0, "start_pts": -4, "end_pts_exclusive": 10,
                    "timebase_num": 1, "timebase_den": 1000,
                    "processor_receipt": ["processor_id": "fixture"], "policy": ["policy_id": "fixture"],
                    "evidence_class": "MATCHED", "binding_eligible": false,
                ]]
                result = [
                    "query_id": "q-\(query)", "snapshot_sha256": String(repeating: "b", count: 64),
                    "query_sha256": queryDigest, "compatibility_sha256": String(repeating: "c", count: 64),
                    "hits": hits,
                ]
            case "collection_seek_request":
                lastCollectionSeekArguments = arguments
                if let errorCode = collectionSeekUnavailableErrorCode {
                    result = ["status": "UNAVAILABLE", "error_code": errorCode, "source_locator": NSNull()]
                } else if collectionSeekUnavailable {
                    result = ["status": "UNAVAILABLE", "source_locator": NSNull()]
                } else {
                    var request: [String: Any] = ["selection_kind": collectionSeekKind, "occurrence_id": "occ-1",
                        "source_revision_id": "rev-1", "source_sha256": String(repeating: "a", count: 64),
                        "stream_index": 2, "target_pts": collectionSeekTargetPTS,
                        "timebase_num": collectionSeekTimebaseNum, "timebase_den": collectionSeekTimebaseDen]
                    if collectionSeekKind == "WINDOW" { request["end_pts_exclusive"] = collectionSeekEndPTSExclusive }
                    result = ["status": "OK", "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME", "seek_request": request]
                }
            case "collection_add_window":
                guard let collectionID = arguments["collection_id"] as? String,
                      let hitKey = arguments["hit"] as? [String: Any] else { throw BridgeError.invalidEnvelope }
                let reference: [String: Any] = [
                    "selection_id": "w-1", "collection_id": collectionID, "hit_key": hitKey,
                    "original_query": "find a window", "original_rank": 1, "score": 0.8,
                    "evidence_class": "MATCHED", "created_at": "now",
                ]
                addedWindowReference = reference
                result = ["status": "OK", "reference": reference]
            case "source_identity_playback":
                if playbackUnavailable {
                    result = ["status": "UNAVAILABLE", "availability": "UNAVAILABLE", "source_locator": NSNull(),
                              "error_code": "SYNTHETIC_REFUSAL"]
                } else {
                    result = ["status": "OK", "availability": "AVAILABLE", "source_locator": playbackSourceLocator,
                              "occurrence_id": "occ-1", "occurrence_identity_state": "VERIFIED",
                              "custody_state": "PRESERVED", "source_revision_id": "rev-1",
                              "playback_identity_continuity": "NOT_ESTABLISHED", "error_code": NSNull()]
                }
            case "collection_remove_selection", "collection_remove_window":
                result = ["status": "OK"]
            case "collection_detail":
                result = ["status": "OK", "collection": [
                    "collection_id": "c-1", "title": "Synthetic", "created_at": "now", "updated_at": "now",
                ], "selections": []]
            case "collection_list_references":
                let fallbackReference: [String: Any] = [
                    "selection_id": "w-1", "collection_id": "c-1",
                    "hit_key": [
                        "query_id": "q", "query_sha256": "8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf",
                        "snapshot_sha256": String(repeating: "b", count: 64),
                        "compatibility_sha256": String(repeating: "c", count: 64),
                        "generation_id": "g-1", "revision_id": "r-1", "row_id": 1,
                        "expected_ordinal": 0, "window_fingerprint": String(repeating: "d", count: 64),
                        "occurrence_id": "occ-1", "source_revision_id": "rev-1",
                        "source_sha256": String(repeating: "a", count: 64), "stream_index": 2,
                        "start_pts": 9001, "end_pts_exclusive": 18001,
                        "timebase_num": 1001, "timebase_den": 30000,
                    ],
                    "original_query": "q", "original_rank": 1, "score": 0.8,
                    "evidence_class": "MATCHED", "created_at": "now",
                ]
                result = ["status": "OK", "references": [addedWindowReference ?? fallbackReference]]
            case "media_accept_snapshot":
                guard let queryID = arguments["query_id"] as? String else { throw BridgeError.invalidEnvelope }
                acknowledgedQueryIDs.append(queryID)
                acceptedQueryID = queryID
                let responseQueryID = nextAckResponseQueryID ?? queryID
                nextAckResponseQueryID = nil
                result = ["status": "OK", "query_id": queryID, "accepted_hit_count": 1]
                var ack = result
                ack["query_id"] = responseQueryID
                let frame = try Self.frame(requestID: requestID, status: "OK", result: ack)
                nextFrame = frame
                return
            case "media_catalog":
                let streamIndices = streamAwareSourceFixture ? [0, 1] : [0]
                let items = streamIndices.map { stream in
                    let key: [String: Any] = [
                        "catalog_sha256": Self.digest(Data("catalog".utf8)), "occurrence_id": "source-occurrence",
                        "source_revision_id": "source-revision", "source_sha256": String(repeating: "9", count: 64),
                        "stream_index": stream,
                    ]
                    return [
                        "source_key": key, "label": "synthetic-source-\(stream)", "presence_state": "PRESENT",
                        "identity_state": "VERIFIED", "index_state": "INDEXED", "preview_state": "NOT_OBSERVED",
                        "duration_seconds": NSNull(), "time_basis": NSNull(), "geometry": NSNull(),
                    ] as [String: Any]
                }
                result = [
                    "status": "OK", "items": items, "declared_count": items.count,
                    "presence_counts": ["PRESENT": items.count], "index_counts": ["INDEXED": items.count],
                    "preview_counts": ["NOT_OBSERVED": items.count],
                    "scope": ["basis": "CURRENT_MANIFEST", "declared_entry_count": items.count,
                              "archive_coverage_state": "NOT_OBSERVED"],
                    "coverage_state": "UNKNOWN", "filtered_count": items.count,
                    "limit": arguments["limit"] as? Int ?? 50, "offset": arguments["offset"] as? Int ?? 0,
                    "next_offset": NSNull(),
                ]
            case "media_manifest":
                guard let scope = arguments["scope"] as? [String: Any],
                      let kind = scope["kind"] as? String else { throw BridgeError.invalidEnvelope }
                let scopeKey = try Self.canonicalKey(scope)
                let commitment = Self.digest(Data("manifest-\(scopeKey)".utf8))
                let stream = (scope["source"] as? [String: Any])?["stream_index"] as? Int ?? 0
                let cardID = streamAwareSourceFixture ? "card-\(stream)" : "card-0"
                let cardDerivative = streamAwareSourceFixture ? "derivative-card-\(stream)" : "derivative-card"
                var allSamples = kind == "SOURCE" ? [] : [makeSample(id: cardID, derivative: cardDerivative, pts: stream * 10, profile: "CARD", commitment: commitment)]
                let selectedCount = kind == "SOURCE" && paginatedSourceManifest ? paginatedSourceSampleCount : 2
                allSamples += (0..<selectedCount).map { index in
                    let sampleID = streamAwareSourceFixture ? "selected-\(stream)-\(index)" : "selected-\(index)"
                    let derivativeID = streamAwareSourceFixture ? "derivative-selected-\(stream)-\(index)" : "derivative-selected-\(index)"
                    return makeSample(id: sampleID, derivative: derivativeID,
                               pts: stream * 10 + index, profile: "SELECTED", commitment: commitment)
                }
                let offset = nextManifestOffset ?? (arguments["offset"] as? Int ?? 0)
                let limit = nextManifestLimit ?? (arguments["limit"] as? Int ?? 8)
                nextManifestOffset = nil
                nextManifestLimit = nil
                let pageSamples: [[String: Any]]
                if kind == "SOURCE" && paginatedSourceManifest {
                    pageSamples = Array(allSamples.dropFirst(offset).prefix(2))
                } else {
                    pageSamples = allSamples
                }
                var samples = pageSamples
                samples = samples.map { sample in
                    guard missingSelectedSampleIDs.contains(sample["sample_id"] as? String ?? "") else { return sample }
                    var missing = sample
                    missing["media_state"] = "MISSING"
                    missing["derivative_id"] = NSNull()
                    missing["artifact_sha256"] = NSNull()
                    missing["mime"] = NSNull()
                    missing["byte_length"] = NSNull()
                    missing["width"] = NSNull()
                    missing["height"] = NSNull()
                    return missing
                }
                manifestCommitments[scopeKey] = commitment
                samplesByScope[scopeKey] = allSamples
                let nextOffset: Any = kind == "SOURCE" && paginatedSourceManifest && offset + pageSamples.count < allSamples.count
                    ? offset + pageSamples.count : NSNull()
                result = [
                    "status": "OK", "scope": scope, "samples": samples,
                    "manifest_commitment_sha256": commitment, "physical_sample_count": 1, "rendition_count": 1,
                    "limit": limit, "offset": offset, "next_offset": nextOffset,
                ]
            case "media_image":
                guard let scope = arguments["scope"] as? [String: Any],
                      let kind = scope["kind"] as? String else { throw BridgeError.invalidEnvelope }
                if corruptImageKinds.remove(kind) != nil {
                    nextFrame = Data("not-json".utf8)
                    return
                }
                let scopeKey = try Self.canonicalKey(scope)
                guard let requestedDerivative = arguments["derivative_id"] as? String,
                      let sample = samplesByScope[scopeKey]?.first(where: { $0["derivative_id"] as? String == requestedDerivative }),
                      let commitment = manifestCommitments[scopeKey] else {
                    throw BridgeError.invalidPayload
                }
                let bytes = imageBytesByDerivative[requestedDerivative] ?? imageData
                let responseCommitment = imageCommitmentMismatchKinds.remove(kind) == nil
                    ? commitment : Self.digest(Data("wrong-manifest".utf8))
                let status = imageFailureKinds.remove(kind) == nil ? "OK" : "ERROR"
                result = [
                    "status": status, "scope": scope, "sample": sample,
                    "manifest_commitment_sha256": responseCommitment,
                    "image_bytes_base64": bytes.base64EncodedString(), "image_byte_length": bytes.count,
                ]
            default:
                result = ["status": "OK"]
            }
            let envelopeStatus = operation == "search_personal_local_library"
                ? result["status"] as? String ?? "OK"
                : (operation == "collection_seek_request" && collectionSeekUnavailableErrorCode != nil
                    ? "UNAVAILABLE"
                    : (operation == "media_manifest" && failedManifestResponses > 0 ? "ERROR" : "OK"))
            if operation == "media_manifest", failedManifestResponses > 0 { failedManifestResponses -= 1 }
            nextFrame = try Self.frame(requestID: requestID, status: envelopeStatus, result: result)
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.lock()
            guard running, self.generation == generation else { lock.unlock(); throw BridgeError.notRunning }
            let frame = nextFrame
            nextFrame = Data()
            let shouldBlockAcknowledgement = blockNextAcknowledgement && operations.last == "media_accept_snapshot"
            if shouldBlockAcknowledgement { blockNextAcknowledgement = false }
            let shouldBlockImage = blockedImageResponses > 0 && operations.last == "media_image"
            if shouldBlockImage { blockedImageResponses -= 1 }
            let shouldBlockManifest = blockedManifestResponses > 0 && operations.last == "media_manifest"
            if shouldBlockManifest { blockedManifestResponses -= 1 }
            lock.unlock()
            if shouldBlockAcknowledgement {
                acknowledgementEntered.signal()
                _ = acknowledgementRelease.wait(timeout: .now() + 2)
            }
            if shouldBlockImage {
                imageEntered.signal()
                _ = imageRelease.wait(timeout: .now() + 2)
            }
            if shouldBlockManifest {
                manifestEntered.signal()
                _ = manifestRelease.wait(timeout: .now() + 2)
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

        private func makeSample(id: String, derivative: String, pts: Int, profile: String,
                                commitment: String) -> [String: Any] {
            let color: UInt8 = profile == "CARD" ? 48 : (pts == 0 ? 128 : 208)
            let bytes = sampleImage(color: color)
            imageBytesByDerivative[derivative] = bytes
            return ["sample_id": id, "pts": pts, "timebase_num": 1, "timebase_den": 1000,
             "timing_basis": "SOURCE_NATIVE_PTS", "requested_position": NSNull(), "media_state": "READY",
             "derivative_id": derivative, "profile": profile,
             "artifact_sha256": Self.digest(bytes), "mime": "image/png", "byte_length": bytes.count,
             "width": 1, "height": 1, "parent_commitment_sha256": commitment]
        }

        private func sampleImage(color: UInt8) -> Data {
            let pixel = Data([color, UInt8(255 &- color), 64, 255])
            let bitmap = CGImage(width: 1, height: 1, bitsPerComponent: 8, bitsPerPixel: 32,
                bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
                provider: CGDataProvider(data: pixel as CFData)!, decode: nil,
                shouldInterpolate: false, intent: .defaultIntent)!
            let output = NSMutableData()
            let destination = CGImageDestinationCreateWithData(output, "public.png" as CFString, 1, nil)!
            CGImageDestinationAddImage(destination, bitmap, nil)
            precondition(CGImageDestinationFinalize(destination))
            return output as Data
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

    private func makeSource(stream: Int = 0, occurrence: String = "source-occurrence") throws -> BridgeSource {
        try JSONDecoder().decode(BridgeSource.self, from: JSONSerialization.data(withJSONObject: [
            "occurrence_id": occurrence, "occurrence_identity_state": "VERIFIED",
            "revision_id": "source-revision", "source_sha256": String(repeating: "9", count: 64),
            "stream_index": stream, "source_availability": "PRESENT", "index_evidence_state": "INDEXED",
            "generation_id": NSNull(), "semantic_space_id": NSNull(), "preview_availability": "NOT_OBSERVED",
            "playback_state": "NOT_REQUESTED",
        ]))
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

    func testEmptyPendingAcknowledgementABADoesNotLeaveSearchingStatus() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "B"
        child.blockNextAcknowledgementResponse()
        let pending = Task { await model.searchPersonalLocal() }
        let entered = await Task.detached { child.waitForAcknowledgement() }.value
        XCTAssertTrue(entered)
        model.personalLocalQuery = "C"
        model.personalLocalQuery = "B"
        child.releaseAcknowledgement()
        await pending.value

        XCTAssertFalse(model.isWorking)
        XCTAssertNotEqual(model.personalLocalStatus, "Searching Personal Local index…")
        XCTAssertTrue(model.personalLocalStatus.contains("context changed"))
        XCTAssertTrue(model.personalLocalHits.isEmpty)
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
        XCTAssertNotNil(model.personalLocalHits.first.map { model.personalLocalCardImage(for: $0) } ?? nil,
                        "The valid image must be decoded and admitted")
    }

    func testPersonalPreviewLoadsAuthenticatedCardWithoutSemanticSearch() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ","window_fingerprint":"window","score":0.8,
         "start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":1000}
        """.utf8))

        let result = await model.fetchPersonalPreviewImage(libraryID: "library", generationID: "g", hit: hit)

        guard case .available(let image) = result else { return XCTFail("The generated CARD fixture must be admitted.") }
        XCTAssertGreaterThan(image.size.width, 0)
        XCTAssertEqual(child.observedOperations, ["media_manifest", "media_image"])
        XCTAssertEqual(child.operationCount("search_personal_local_library"), 0)
        XCTAssertEqual(child.operationCount("library_index"), 0)
    }

    func testPersonalPreviewPreservesUnavailableAndBackendFailureOutcomes() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ","window_fingerprint":"window","score":0.8,
         "start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":1000}
        """.utf8))
        child.markSelectedSampleMissing("card-0")
        let unavailable = await model.fetchPersonalPreviewImage(libraryID: "library", generationID: "g", hit: hit)
        guard case .unavailable = unavailable else { return XCTFail("A non-ready source sample is unavailable.") }

        child.failNextManifestResponse()
        let failed = await model.fetchPersonalPreviewImage(libraryID: "library", generationID: "g", hit: hit)
        guard case .failed = failed else { return XCTFail("A structured backend error must remain a failure.") }
        XCTAssertEqual(child.operationCount("search_personal_local_library"), 0)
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

    func testRevokedAcceptanceCannotMutateSelectedSampleOrCacheState() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where model.selectedPersonalLocalImageIdentity == nil {
            try? await Task.sleep(for: .milliseconds(2))
        }
        let displayedIdentity = try XCTUnwrap(model.selectedPersonalLocalImageIdentity)
        let displayedImage = try XCTUnwrap(model.selectedPersonalLocalImage(for: hit))
        let cache = try XCTUnwrap(Mirror(reflecting: model).children
            .first(where: { $0.label == "mediaImageCache" })?.value as? MediaImageCache)
        let selectedCacheIdentity = cache.selectedIdentity
        let displayedIndex = model.personalLocalMediaSelectionIndex[hit.id]

        model.personalLocalQuery = "B"
        let historicalStatus = model.personalLocalMediaStatus
        let mediaOperations = child.observedOperations.filter { $0 == "media_manifest" || $0 == "media_image" }
        model.selectPersonalLocalSample(1, for: hit)
        try? await Task.sleep(for: .milliseconds(40))

        XCTAssertEqual(model.selectedPersonalLocalImageIdentity, displayedIdentity)
        XCTAssertTrue(model.selectedPersonalLocalImage(for: hit) === displayedImage)
        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id], displayedIndex)
        XCTAssertEqual(cache.selectedIdentity, selectedCacheIdentity,
                       "A revoked historical request cannot clear the currently admitted cache selection")
        XCTAssertEqual(model.personalLocalMediaStatus, historicalStatus,
                       "A request that cannot execute must not publish a misleading loading status")
        XCTAssertEqual(child.observedOperations.filter { $0 == "media_manifest" || $0 == "media_image" }, mediaOperations)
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
        XCTAssertNil(model.personalLocalHits.first(where: { $0.id == hitID }).flatMap { model.personalLocalCardImage(for: $0) },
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
        XCTAssertNil(model.personalLocalHits.first(where: { $0.id == hitID }).flatMap { model.personalLocalCardImage(for: $0) })
    }

    func testWindowManifestLimitMismatchIsRefusedBeforeImageRequest() async {
        let child = makeChild()
        child.setNextManifestLimit(7)
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        XCTAssertTrue(child.observedOperations.contains("media_manifest"))
        XCTAssertFalse(child.observedOperations.contains("media_image"),
                       "A manifest from a different requested limit is not the expected page")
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
        XCTAssertNil(model.personalLocalHits.first(where: { $0.id == hitID }).flatMap { model.personalLocalCardImage(for: $0) }, "A stale delivery cannot publish after context generation changes")
    }

    func testSelectedSampleDoesNotChangePTSLabelBeforeImageAdmission() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        let initialImageCalls = child.operationCount("media_image")
        child.blockNextImageResponse()
        model.selectPersonalLocalHit(hit)
        let entered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(entered)
        model.selectPersonalLocalSample(1, for: hit)
        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id] ?? 0, 0,
                       "Displayed sample index must track the admitted image, not the pending request")
        XCTAssertEqual(child.operationCount("media_image"), initialImageCalls + 1)
        child.releaseImage()
        for _ in 0..<100 where (model.personalLocalMediaSelectionIndex[hit.id] ?? 0) != 1 {
            try? await Task.sleep(for: .milliseconds(2))
        }
        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id], 1)
        let selected = try XCTUnwrap(model.selectedPersonalLocalImageIdentity)
        XCTAssertEqual(selected.sampleID, "selected-1")
        XCTAssertEqual(selected.profile, "SELECTED")
        let selectedSample = try XCTUnwrap(model.personalLocalMediaSamples[hit.id]?.filter { $0.profile == "SELECTED" }[1])
        XCTAssertEqual(selectedSample.pts, 1)
        XCTAssertEqual(selectedSample.sampleID, selected.sampleID)
    }

    func testCardImageRemainsIndependentFromSelectedSampleImage() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        let cardImage = try XCTUnwrap(model.personalLocalCardImage(for: hit))

        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where child.operationCount("media_image") < 2 { try? await Task.sleep(for: .milliseconds(2)) }
        for _ in 0..<100 where model.personalLocalMediaSelectionIndex[hit.id] == nil { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertTrue(model.personalLocalCardImage(for: hit) === cardImage,
                      "SELECTED media must not replace the CARD presentation slot")
        XCTAssertEqual(model.personalLocalCardImageIdentities[hit.id]?.profile, "CARD")
        XCTAssertEqual(model.selectedPersonalLocalImageIdentity?.profile, "SELECTED")
        XCTAssertEqual(model.personalLocalMediaSamples[hit.id]?.filter { $0.profile == "SELECTED" }.first?.pts, 0)
    }

    func testFailedSelectedSampleRetainsLastAdmittedImageAndPTS() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where model.selectedPersonalLocalImageIdentity == nil { try? await Task.sleep(for: .milliseconds(2)) }
        let acceptedIdentity = try XCTUnwrap(model.selectedPersonalLocalImageIdentity)
        let acceptedImage = try XCTUnwrap(model.selectedPersonalLocalImage(for: hit))
        let acceptedIndex = model.personalLocalMediaSelectionIndex[hit.id]

        child.failNextImage(for: "WINDOW")
        model.selectPersonalLocalSample(1, for: hit)
        for _ in 0..<100 where model.personalLocalMediaStatus.contains("Loading") { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertEqual(model.selectedPersonalLocalImageIdentity, acceptedIdentity)
        XCTAssertTrue(model.selectedPersonalLocalImage(for: hit) === acceptedImage)
        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id], acceptedIndex)
        XCTAssertTrue(model.personalLocalMediaStatus.localizedCaseInsensitiveContains("unavailable"))
    }

    func testRapidWindowSampleSelectionRejectsLateOlderImageAndStatus() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where model.selectedPersonalLocalImageIdentity == nil { try? await Task.sleep(for: .milliseconds(2)) }

        child.blockNextImageResponse()
        model.selectPersonalLocalSample(1, for: hit)
        let firstEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(firstEntered)
        child.blockNextImageResponse()
        model.selectPersonalLocalSample(0, for: hit)
        child.releaseImage()
        let secondEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(secondEntered)
        try? await Task.sleep(for: .milliseconds(40))

        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id], 0)
        XCTAssertTrue(model.personalLocalMediaStatus.contains("Loading selected sample at PTS 0"))
        child.releaseImage()
        for _ in 0..<100 where !model.personalLocalMediaStatus.contains("Admitted selected visual") {
            try? await Task.sleep(for: .milliseconds(2))
        }
        XCTAssertEqual(model.selectedPersonalLocalImageIdentity?.sampleID, "selected-0")
        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id], 0)
        XCTAssertTrue(model.personalLocalMediaStatus.contains("PTS 0"))
    }

    func testStaleWindowFailureCannotReplaceNewSampleLoadingStatus() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where model.selectedPersonalLocalImageIdentity == nil { try? await Task.sleep(for: .milliseconds(2)) }

        child.blockNextImageResponse()
        child.corruptNextImage(for: "WINDOW")
        model.selectPersonalLocalSample(1, for: hit)
        let firstEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(firstEntered)
        child.blockNextImageResponse()
        model.selectPersonalLocalSample(0, for: hit)
        child.releaseImage()
        let secondEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(secondEntered)
        try? await Task.sleep(for: .milliseconds(40))

        XCTAssertTrue(model.personalLocalMediaStatus.contains("Loading selected sample at PTS 0"))
        child.releaseImage()
        for _ in 0..<100 where !model.personalLocalMediaStatus.contains("Admitted selected visual") {
            try? await Task.sleep(for: .milliseconds(2))
        }
        XCTAssertEqual(model.selectedPersonalLocalImageIdentity?.sampleID, "selected-0")
        XCTAssertTrue(model.personalLocalMediaStatus.contains("PTS 0"))
    }

    func testMissingSelectedSampleRetainsDisplayedSampleAttribution() async throws {
        let child = makeChild()
        child.markSelectedSampleMissing("selected-1")
        let model = configuredModel(child: child)
        model.personalLocalQuery = "A"
        await model.searchPersonalLocal()
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        model.selectPersonalLocalHit(hit)
        for _ in 0..<100 where child.operationCount("media_image") < 2 { try? await Task.sleep(for: .milliseconds(2)) }
        let selectedImage = model.selectedPersonalLocalImage(for: hit)
        let selectedIndex = model.personalLocalMediaSelectionIndex[hit.id] ?? 0

        model.selectPersonalLocalSample(1, for: hit)
        for _ in 0..<100 where model.personalLocalMediaStatus.contains("Loading") { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertEqual(model.personalLocalMediaSelectionIndex[hit.id] ?? 0, selectedIndex)
        XCTAssertTrue(model.selectedPersonalLocalImage(for: hit) === selectedImage)
        XCTAssertTrue(model.personalLocalMediaStatus.localizedCaseInsensitiveContains("unavailable"))
    }

    func testSourceImageWithDifferentManifestCommitmentIsNotAdmitted() async throws {
        let child = makeChild()
        child.mismatchNextImageCommitment(for: "SOURCE")
        let model = configuredModel(child: child)
        let source = try makeSource()

        model.selectLibrarySource(source)
        for _ in 0..<100 where !child.observedOperations.contains("media_image") { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertTrue(child.observedOperations.contains("media_catalog"))
        XCTAssertTrue(child.observedOperations.contains("media_manifest"))
        XCTAssertTrue(child.observedOperations.contains("media_image"))
        XCTAssertNil(model.sourceMediaImage(for: source),
                     "SOURCE image commitment must match its exact admitted manifest commitment")
    }

    func testSourceSampleSelectionOwnsGenerationAtEachUserAction() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        let source = try makeSource()
        model.selectLibrarySource(source)
        for _ in 0..<100 where !model.sourceMediaStatus.contains("Admitted source visual") { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 0)
        let admittedSamples = try XCTUnwrap(model.sourceMediaSamples[source.presentationIdentity])
        XCTAssertTrue(admittedSamples.prefix(8).allSatisfy {
            model.sourceMediaThumbnail(for: source, sample: $0) != nil
        }, "The bounded chronological SOURCE overview uses only images admitted to MediaImageCache.")

        model.forgetSourceSampleImageForTesting(admittedSamples[1], source: source)
        child.blockNextImageResponse()
        model.selectSourceMediaSample(1, for: source)
        let firstEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(firstEntered)
        model.forgetSourceSampleImageForTesting(admittedSamples[0], source: source)
        child.blockNextImageResponse()
        model.selectSourceMediaSample(0, for: source)
        child.releaseImage()
        let secondEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(secondEntered)
        try? await Task.sleep(for: .milliseconds(40))

        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 0,
                       "The late sample-1 response must not change the currently selected PTS")
        XCTAssertTrue(model.sourceMediaStatus.contains("Loading source sample at PTS 0"),
                       "The late response must not replace the current selection's loading status")
        child.releaseImage()
        for _ in 0..<100 where !model.sourceMediaStatus.contains("Admitted source visual") { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 0)
        XCTAssertTrue(model.sourceMediaStatus.contains("PTS 0"))
    }

    func testSourceFilmstripLoadsManifestPagesOnDemandWithCommittedChronologicalSamples() async throws {
        let child = makeChild()
        child.enablePaginatedSourceManifest()
        let model = configuredModel(child: child)
        let source = try makeSource()

        model.selectLibrarySource(source)
        for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaStatus.contains("PTS 0")) { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity]?.map(\.pts), [0, 1])
        XCTAssertTrue(model.sourceMediaHasMoreSamples(for: source))
        XCTAssertTrue((model.sourceMediaSamples[source.presentationIdentity] ?? []).allSatisfy {
            model.sourceMediaThumbnail(for: source, sample: $0) != nil
        })

        model.loadMoreSourceMediaSamples(for: source)
        for _ in 0..<200 where !model.sourceMediaStatus.contains("Loaded 2 more") { try? await Task.sleep(for: .milliseconds(2)) }

        XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity]?.map(\.pts), [0, 1, 2, 3])
        XCTAssertFalse(model.sourceMediaHasMoreSamples(for: source))
        XCTAssertEqual(child.operationCount("media_manifest"), 2)
        XCTAssertEqual(child.operationCount("media_image"), 4,
                       "Each visible admitted sample must use the page commitment and source identity. Observed: \(child.observedOperations); status: \(model.sourceMediaStatus)")
        XCTAssertTrue((model.sourceMediaSamples[source.presentationIdentity] ?? []).allSatisfy {
            model.sourceMediaThumbnail(for: source, sample: $0) != nil
        })
        XCTAssertFalse(child.observedOperations.contains("search_personal_local_library"))
        XCTAssertFalse(child.observedOperations.contains("media_prepare"))
    }

    func testInvalidSourcePageRemainsRetryableAndIsNotReportedAsEndOfManifest() async throws {
        let child = makeChild()
        child.enablePaginatedSourceManifest(sampleCount: 4)
        let model = configuredModel(child: child)
        let source = try makeSource()
        model.selectLibrarySource(source)
        for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaSamples[source.presentationIdentity]?.count == 2) {
            try? await Task.sleep(for: .milliseconds(2))
        }
        child.setNextManifestOffset(0)
        model.loadMoreSourceMediaSamples(for: source)
        for _ in 0..<200 where !model.sourceMediaStatus.contains("unavailable or invalid") {
            try? await Task.sleep(for: .milliseconds(2))
        }
        XCTAssertTrue(model.sourceMediaStatus.contains("unavailable or invalid"))
        XCTAssertTrue(model.sourceMediaHasMoreSamples(for: source),
                      "A malformed page preserves its retry offset and is not treated as a valid end-of-manifest response.")
        XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity]?.map(\.pts), [0, 1])
    }

    func testSelectingCachedSourceSampleDuringPageRequestRetiresPaginationOwner() async throws {
        for shouldFail in [false, true] {
            let child = makeChild()
            child.enablePaginatedSourceManifest(sampleCount: 6)
            let model = configuredModel(child: child)
            let source = try makeSource()
            model.selectLibrarySource(source)
            for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaStatus.contains("PTS 0")) {
                try? await Task.sleep(for: .milliseconds(2))
            }
            XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity]?.map(\.pts), [0, 1])
            XCTAssertFalse(model.sourceMediaLoadingMore)

            if shouldFail { child.failNextManifestResponse() }
            child.blockNextManifestResponse()
            model.loadMoreSourceMediaSamples(for: source)
            let manifestEntered = await Task.detached { child.waitForManifest() }.value
            XCTAssertTrue(manifestEntered)
            XCTAssertTrue(model.sourceMediaLoadingMore)

            model.selectSourceMediaSample(1, for: source)
            XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 1)
            XCTAssertFalse(model.sourceMediaLoadingMore,
                           "Sample selection retires a pagination loader owned by its prior source generation.")
            let selectedStatus = model.sourceMediaStatus
            let samplesBeforeRelease = model.sourceMediaSamples[source.presentationIdentity]
            child.releaseManifest()
            try? await Task.sleep(for: .milliseconds(40))

            XCTAssertEqual(model.sourceMediaStatus, selectedStatus,
                           "Late page \(shouldFail ? "failure" : "success") cannot replace newer sample attribution.")
            XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity], samplesBeforeRelease)
            XCTAssertTrue(model.sourceMediaHasMoreSamples(for: source),
                           "A stale response does not erase a valid next-page capability.")
        }
    }

    func testLateSourcePageAfterContextReplacementCannotRestoreRetiredPresentation() async throws {
        let child = makeChild()
        child.enablePaginatedSourceManifest(sampleCount: 6)
        let model = configuredModel(child: child)
        let source = try makeSource()
        model.selectLibrarySource(source)
        for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaSamples[source.presentationIdentity]?.count == 2) {
            try? await Task.sleep(for: .milliseconds(2))
        }
        child.blockNextManifestResponse()
        model.loadMoreSourceMediaSamples(for: source)
        let manifestEntered = await Task.detached { child.waitForManifest() }.value
        XCTAssertTrue(manifestEntered)
        model.discoverSearchMode = .workspace
        let retiredStatus = model.sourceMediaStatus
        let retainedSamples = model.sourceMediaSamples[source.presentationIdentity]
        child.releaseManifest()
        try? await Task.sleep(for: .milliseconds(40))
        XCTAssertEqual(model.sourceMediaStatus, retiredStatus)
        XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity], retainedSamples)
        XCTAssertFalse(model.sourceMediaLoadingMore)
    }

    func testSourceSampleGroupsNavigateLaterPagesAndHoverUsesOnlyCachedImages() async throws {
        let child = makeChild()
        child.enablePaginatedSourceManifest(sampleCount: 18)
        let model = configuredModel(child: child)
        let source = try makeSource()
        model.selectLibrarySource(source)
        for _ in 0..<300 where !(model.sourceMediaStatus.contains("Admitted source visual")
            && model.sourceMediaSamples[source.presentationIdentity]?.count == 2) {
            try? await Task.sleep(for: .milliseconds(2))
        }

        for expectedCount in stride(from: 4, through: 18, by: 2) {
            model.loadMoreSourceMediaSamples(for: source)
            for _ in 0..<500 where model.sourceMediaLoadingMore
                || (model.sourceMediaSamples[source.presentationIdentity]?.count ?? 0) < expectedCount {
                try? await Task.sleep(for: .milliseconds(2))
            }
            XCTAssertEqual(model.sourceMediaSamples[source.presentationIdentity]?.count, expectedCount)
        }
        let samples = try XCTUnwrap(model.sourceMediaSamples[source.presentationIdentity])
        XCTAssertEqual(samples.count, 18)
        XCTAssertEqual(model.sourceMediaGroupCount(for: source), 3)
        XCTAssertEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: samples.count, groupIndex: 2), 16..<18)
        XCTAssertLessThanOrEqual(LibrarySourceSampleGroups.visibleRange(sampleCount: samples.count, groupIndex: 2).count, 8)

        model.selectSourceMediaSample(0, for: source)
        model.moveSourceMediaGroup(2, for: source)
        XCTAssertEqual(model.sourceMediaVisibleGroup(for: source), 2)
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 0,
                       "Changing visible group does not replace the selected source sample.")

        let firstTileInThirdGroup = try XCTUnwrap(model.sourceMediaVisibleTiles(for: source).first)
        XCTAssertEqual(firstTileInThirdGroup.globalIndex, 16)
        XCTAssertEqual(firstTileInThirdGroup.sample.sampleID, samples[16].sampleID)
        model.selectSourceMediaSample(firstTileInThirdGroup, for: source)
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 16,
                       "The first mounted tile in group 3 selects global sample 16, never sample 0.")
        XCTAssertEqual(model.selectedSourceMediaSampleIdentity(for: source), firstTileInThirdGroup.identity,
                       "The mounted tile action and selected highlight use the exact same sample identity.")
        model.selectSourceMediaSample(0, for: source)

        let searchCount = child.operationCount("search_personal_local_library")
        let imageCount = child.operationCount("media_image")
        let selectedStatus = model.sourceMediaStatus
        let committedImage = try XCTUnwrap(model.sourceMediaThumbnail(for: source, sample: samples[0]))
        let hoverImage = try XCTUnwrap(model.sourceMediaThumbnail(for: source, sample: samples[1]))
        let hoverTile = try XCTUnwrap(model.sourceMediaVisibleTiles(for: source).first(where: { $0.sample == samples[1] }))
        let initialGroupRevision = model.sourceMediaVisibleGroupRevision(for: source)
        let initialInteractionRevision = model.sourceMediaInteractionRevision
        model.setHoveredSourceSample(hoverTile, groupIndex: 0, groupRevision: initialGroupRevision,
                                     interactionRevision: initialInteractionRevision, for: source)
        let hoverPresentation = try XCTUnwrap(model.sourceMediaDisplayPresentation(for: source))
        XCTAssertTrue(hoverPresentation.image === hoverImage,
                      "Hover temporarily presents only the already cached hovered sample.")
        XCTAssertTrue(hoverPresentation.isHover)
        XCTAssertEqual(hoverPresentation.identity, hoverTile.identity)
        XCTAssertEqual(hoverPresentation.sample?.pts, samples[1].pts)
        XCTAssertEqual(hoverPresentation.sample?.timebaseNum, samples[1].timebaseNum)
        XCTAssertEqual(hoverPresentation.sample?.timebaseDen, samples[1].timebaseDen)
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 0,
                       "Hover timing remains independent from the committed sample selection.")
        XCTAssertEqual(model.sourceMediaStatus, selectedStatus,
                       "Hover imagery does not mutate committed sample status.")
        XCTAssertEqual(child.operationCount("media_image"), imageCount,
                       "Hover reads only the existing admitted cache and cannot request a derivative.")
        model.setHoveredSourceSample(nil, groupIndex: 0,
                                     groupRevision: model.sourceMediaVisibleGroupRevision(for: source),
                                     interactionRevision: model.sourceMediaInteractionRevision, for: source)
        let restoredPresentation = try XCTUnwrap(model.sourceMediaDisplayPresentation(for: source))
        XCTAssertTrue(restoredPresentation.image === committedImage,
                      "Hover exit restores the committed selection image.")
        XCTAssertEqual(restoredPresentation.sample?.pts, samples[0].pts)
        XCTAssertEqual(restoredPresentation.identity, model.selectedSourceMediaSampleIdentity(for: source))
        XCTAssertFalse(restoredPresentation.isHover)

        model.moveSourceMediaGroup(1, for: source)
        let staleHoverTile = try XCTUnwrap(model.sourceMediaVisibleTiles(for: source).first)
        let staleGroupRevision = model.sourceMediaVisibleGroupRevision(for: source)
        let staleInteractionRevision = model.sourceMediaInteractionRevision
        var notifications = 0
        let observation = model.objectWillChange.sink { _ in notifications += 1 }
        model.setHoveredSourceSample(staleHoverTile, groupIndex: 1, groupRevision: staleGroupRevision,
                                     interactionRevision: staleInteractionRevision, for: source)
        XCTAssertGreaterThan(notifications, 0, "The mounted LibraryWorkspaceView observes hover changes.")
        notifications = 0
        model.moveSourceMediaGroup(-1, for: source)
        XCTAssertGreaterThan(notifications, 0, "The mounted LibraryWorkspaceView observes visible group changes.")
        model.setHoveredSourceSample(staleHoverTile, groupIndex: 1, groupRevision: staleGroupRevision,
                                     interactionRevision: staleInteractionRevision, for: source)
        XCTAssertNil(model.hoveredSourceSampleIdentity,
                     "A hover callback from the group replaced moments ago is ignored.")
        model.moveSourceMediaGroup(1, for: source)
        model.setHoveredSourceSample(staleHoverTile, groupIndex: 1, groupRevision: staleGroupRevision,
                                     interactionRevision: staleInteractionRevision, for: source)
        XCTAssertNil(model.hoveredSourceSampleIdentity,
                     "A stale hover callback remains rejected after group-index ABA.")
        model.moveSourceMediaGroup(-1, for: source)
        XCTAssertTrue(model.sourceMediaDisplayImage(for: source) === committedImage,
                      "Replacing the visible group retires hover from the prior group.")
        model.moveSourceMediaGroup(1, for: source)
        let replacedSourceGroupRevision = model.sourceMediaVisibleGroupRevision(for: source)
        let replacedSourceInteractionRevision = model.sourceMediaInteractionRevision
        let otherStream = try makeSource(stream: 1)
        model.selectLibrarySource(otherStream)
        XCTAssertNil(model.sourceMediaDisplayImage(for: source),
                     "The prior source is not presented while another stream owns the inspector.")
        model.selectLibrarySource(source)
        model.setHoveredSourceSample(staleHoverTile, groupIndex: 1,
                                     groupRevision: replacedSourceGroupRevision,
                                     interactionRevision: replacedSourceInteractionRevision, for: source)
        XCTAssertNil(model.hoveredSourceSampleIdentity,
                     "A callback from before source replacement cannot be reused after switching back to that source.")
        XCTAssertTrue(model.sourceMediaDisplayImage(for: source) === committedImage)
        withExtendedLifetime(observation) {}
        model.selectLibrarySource(source)

        model.moveSourceMediaSelection(by: 1, for: source)
        XCTAssertEqual(model.sourceMediaSelectionIndex[source.presentationIdentity], 1)
        XCTAssertEqual(child.operationCount("search_personal_local_library"), searchCount,
                       "Scoped sample navigation never submits semantic search.")
        XCTAssertEqual(child.operationCount("media_image"), imageCount,
                       "Navigating to an already cached sample does not issue a media request.")
        XCTAssertFalse(child.observedOperations.contains("media_prepare"))
    }

    func testSourcePresentationStateIsIsolatedByStreamAndRejectsLatePriorStreamImage() async throws {
        let child = makeChild()
        child.enableStreamAwareSourceFixture()
        let model = configuredModel(child: child)
        let source0 = try makeSource(stream: 0)
        let source1 = try makeSource(stream: 1)
        XCTAssertEqual(source0.id, source1.id)
        XCTAssertNotEqual(source0.presentationIdentity, source1.presentationIdentity)

        child.blockNextImageResponse()
        model.selectLibrarySource(source0)
        let firstImageEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(firstImageEntered)

        model.selectLibrarySource(source1)
        child.releaseImage()
        for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaStatus.contains("PTS 10")) { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertTrue(model.sourceMediaStatus.contains("PTS 10"), "The late stream-0 image must not become stream 1's selection. Status: \(model.sourceMediaStatus); operations: \(child.observedOperations)")
        guard case .source(let stream1Key)? = model.sourceMediaImageIdentity?.scope else {
            return XCTFail("Stream 1 must own the visible admitted image. Status: \(model.sourceMediaStatus); operations: \(child.observedOperations)")
        }
        XCTAssertEqual(stream1Key.streamIndex, 1)
        XCTAssertNotNil(model.sourceMediaImage(for: source1))
        XCTAssertEqual(model.sourceMediaSamples[source1.presentationIdentity]?.map(\.pts), [10, 11])
        model.selectSourceMediaSample(1, for: source1)
        XCTAssertTrue(model.sourceMediaStatus.contains("PTS 11"))

        let manifestsBeforeReturning = child.operationCount("media_manifest")
        model.selectLibrarySource(source0)
        for _ in 0..<200 where !(model.sourceMediaStatus.contains("Admitted source visual") && model.sourceMediaStatus.contains("PTS 0")) { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertTrue(model.sourceMediaStatus.contains("PTS 0"), "Returning to stream 0 restores its own selected sample.")
        XCTAssertEqual(model.sourceMediaSamples[source0.presentationIdentity]?.map(\.pts), [0, 1])
        XCTAssertEqual(model.sourceMediaSamples[source1.presentationIdentity]?.map(\.pts), [10, 11])
        XCTAssertEqual(model.sourceMediaSelectionIndex[source0.presentationIdentity], 0)
        XCTAssertEqual(model.sourceMediaSelectionIndex[source1.presentationIdentity], 1)
        XCTAssertEqual(child.operationCount("media_manifest"), manifestsBeforeReturning,
                       "Returning to stream 0 uses its own retained manifest state without relabeling stream 1 data.")
        guard case .source(let stream0Key)? = model.sourceMediaImageIdentity?.scope else {
            return XCTFail("Returning to stream 0 must restore its own admitted image.")
        }
        XCTAssertEqual(stream0Key.streamIndex, 0)
        XCTAssertNotEqual(model.sourceMediaImageIdentities[source0.presentationIdentity],
                          model.sourceMediaImageIdentities[source1.presentationIdentity])
        XCTAssertNotNil(model.sourceMediaImage(for: source0))
    }

    func testSourceManifestLimitAndOffsetMustMatchRequestedPage() async throws {
        for mismatch in [("offset", 8), ("limit", 7)] {
            let child = makeChild()
            if mismatch.0 == "offset" { child.setNextManifestOffset(mismatch.1) }
            else { child.setNextManifestLimit(mismatch.1) }
            let model = configuredModel(child: child)
            let source = try makeSource()
            model.selectLibrarySource(source)
            for _ in 0..<100 where !child.observedOperations.contains("media_manifest") { try? await Task.sleep(for: .milliseconds(2)) }
            XCTAssertTrue(child.observedOperations.contains("media_manifest"))
            XCTAssertFalse(child.observedOperations.contains("media_image"),
                           "SOURCE manifest \(mismatch.0) mismatch must be refused")
            XCTAssertNil(model.sourceMediaImage(for: source))
        }
    }

    func testStaleSourceFailureCannotReplaceNewSampleLoadingStatus() async throws {
        let child = makeChild()
        let model = configuredModel(child: child)
        let source = try makeSource()
        model.selectLibrarySource(source)
        for _ in 0..<100 where !model.sourceMediaStatus.contains("Admitted source visual") { try? await Task.sleep(for: .milliseconds(2)) }

        model.forgetSourceSampleImageForTesting(try XCTUnwrap(model.sourceMediaSamples[source.presentationIdentity]?[1]), source: source)
        child.blockNextImageResponse()
        child.corruptNextImage(for: "SOURCE")
        model.selectSourceMediaSample(1, for: source)
        let firstEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(firstEntered)
        model.forgetSourceSampleImageForTesting(try XCTUnwrap(model.sourceMediaSamples[source.presentationIdentity]?[0]), source: source)
        child.blockNextImageResponse()
        model.selectSourceMediaSample(0, for: source)
        child.releaseImage()
        let secondEntered = await Task.detached { child.waitForImage() }.value
        XCTAssertTrue(secondEntered)
        try? await Task.sleep(for: .milliseconds(40))

        XCTAssertTrue(model.sourceMediaStatus.contains("Loading source sample at PTS 0"),
                      "A stale decode failure must not replace the latest selection status")
        child.releaseImage()
        for _ in 0..<100 where !model.sourceMediaStatus.contains("Admitted source visual") { try? await Task.sleep(for: .milliseconds(2)) }
        XCTAssertTrue(model.sourceMediaStatus.contains("Admitted source visual"))
        XCTAssertTrue(model.sourceMediaStatus.contains("PTS 0"))
    }

    func testSourcePresentationIdentityIncludesStreamIndex() throws {
        let source0 = try makeSource(stream: 0)
        let source1 = try makeSource(stream: 1)
        XCTAssertNotEqual(source0.presentationIdentity, source1.presentationIdentity)
    }

    private var personalLocalArguments: [String] { [
        "--personal-local-library-search-authorization-record", "/synthetic/authorization.json",
        "--expected-personal-local-library-search-authorization-sha256", String(repeating: "a", count: 64),
        "--personal-local-library-model-root", "/synthetic/model", "--personal-local-library-model-revision", "r1",
        "--personal-local-library-weights-sha256", String(repeating: "b", count: 64),
        "--personal-local-library-processor-digest", "synthetic-processor",
    ] }

    private static let defaultContiguousSyntheticSegments: [PlaybackSegmentMapping] = [
        PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1))
        ),
    ]

    private func configuredModel(
        child: AcknowledgementBarrierChild,
        seekPlaybackPlayer: @escaping @MainActor (AVPlayer, CMTime) async -> Bool = { _, _ in true },
        loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])? = { _ in
            MediaWorkspaceIntegrationTests.defaultContiguousSyntheticSegments
        },
        includeMediaPresentation: Bool = true
    ) -> DiscoveryModel {
        let mediaArguments = includeMediaPresentation ? [
            "--media-presentation-config", "/synthetic/config.json",
            "--expected-media-presentation-config-sha256", String(repeating: "d", count: 64),
        ] : []
        let model = DiscoveryModel(launcherArguments: personalLocalArguments + mediaArguments,
           bridge: PythonBridge(controller: child, parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }),
           makePlaybackPlayer: { _ in AVPlayer() },
           seekPlaybackPlayer: seekPlaybackPlayer,
           loadPlaybackTrackSegments: loadPlaybackTrackSegments)
        model.discoverSearchMode = .personalLocal
        return model
    }

    func testMediaStartupConfigurationRequiresPairedDigestAndPreservesOfflineBridgeFlags() throws {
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
        let launch = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["VIP_WORKSPACE": "/isolated/workspace"]
        )
        XCTAssertEqual(launch.environment["HF_HUB_OFFLINE"], "1")
        XCTAssertEqual(launch.environment["TRANSFORMERS_OFFLINE"], "1")
        XCTAssertTrue(launch.arguments.contains("--media-presentation-config"))
        XCTAssertTrue(launch.arguments.contains("--expected-media-presentation-config-sha256"))
    }

    private func rawSearchResponse(startPTS: String, endPTS: String,
                                   processorReceipt: String = #"{"processor_id":"fixture"}"#) -> Data {
        let queryHash = digest("q")
        return Data("""
        {"protocol_version":1,"request_id":"raw-boundary-1","status":"OK","result":{"query_id":"raw-q","snapshot_sha256":"\(String(repeating: "b", count: 64))","query_sha256":"\(queryHash)","compatibility_sha256":"\(String(repeating: "c", count: 64))","hits":[{"rank":1,"score":0.5,"generation_id":"g","revision_id":"r","row_id":0,"expected_ordinal":0,"window_fingerprint":"w","occurrence_id":"o","source_revision_id":"sr","source_sha256":"\(String(repeating: "a", count: 64))","stream_index":0,"start_pts":\(startPTS),"end_pts_exclusive":\(endPTS),"timebase_num":1,"timebase_den":1,"processor_receipt":\(processorReceipt),"policy":{"policy_id":"fixture"},"evidence_class":"MATCHED","binding_eligible":false}]}}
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

    func testSavedSeekResponsesPreservePointAndWindowTimingAndRefuseUnavailable() {
        XCTAssertEqual(BridgeOperation.collection_seek_request.requiredArguments, ["collection_id", "selection_id"])
        let point = #"{"protocol_version":1,"status":"OK","result":{"status":"OK","resolution_state":"AUTHORIZED_AT_RESOLUTION_TIME","seek_request":{"selection_kind":"POINT","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"target_pts":9001,"timebase_num":1001,"timebase_den":30000}}}"#
        let pointResponse = try! JSONDecoder().decode(BridgeEnvelope.self, from: Data(point.utf8))
        XCTAssertEqual(pointResponse.result?.seek_request?.target_pts, 9001)
        XCTAssertNil(pointResponse.result?.source_locator)
        let window = #"{"protocol_version":1,"status":"OK","result":{"status":"OK","resolution_state":"AUTHORIZED_AT_RESOLUTION_TIME","seek_request":{"selection_kind":"WINDOW","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"target_pts":9001,"end_pts_exclusive":18001,"timebase_num":1001,"timebase_den":30000}}}"#
        let windowResponse = try! JSONDecoder().decode(BridgeEnvelope.self, from: Data(window.utf8))
        XCTAssertEqual(windowResponse.result?.seek_request?.target_pts, 9001)
        XCTAssertEqual(windowResponse.result?.seek_request?.end_pts_exclusive, 18001)
        let refused = try! JSONDecoder().decode(BridgeEnvelope.self, from: Data(#"{"protocol_version":1,"status":"ERROR","error_code":"UNAVAILABLE","result":{"status":"UNAVAILABLE","source_locator":null}}"#.utf8))
        XCTAssertNil(refused.result?.seek_request)
    }

    func testSourceNativePTSConversionUsesRationalTimebaseAndRejectsInvalidClock() throws {
        let time = try XCTUnwrap(sourcePTSAsCMTime(pts: 9001, timebaseNumerator: 1001, timebaseDenominator: 30000))
        XCTAssertEqual(CMTimeGetSeconds(time), 9001.0 * 1001.0 / 30000.0, accuracy: 0.000001)
        XCTAssertNil(sourcePTSAsCMTime(pts: 1, timebaseNumerator: 0, timebaseDenominator: 1))
        XCTAssertNil(sourcePTSAsCMTime(pts: 1, timebaseNumerator: 1, timebaseDenominator: 0))
    }

    func testSavedPointPerformsFreshPlaybackAuthorizationAndReportsSeekCompletion() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        var observedTime: CMTime?
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, time in
            observedTime = time
            return true
        })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000,"source_availability":"UNAVAILABLE"}"#.utf8))
        model.savedSelections = [selection]
        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertEqual(child.operationCount("source_identity_playback"), 1)
        XCTAssertEqual(model.collectionSeekStatus["s-1"], "Source seek completed · PTS 9001 · timebase 1001/30000.")
        XCTAssertEqual(CMTimeGetSeconds(try XCTUnwrap(observedTime)), 9001.0 * 1001.0 / 30000.0, accuracy: 0.000001)
        XCTAssertNotNil(model.player)
    }

    func testPlaybackRefusalDoesNotInvokePlayerSeekOrClaimSuccess() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data()); child.playbackUnavailable = true
        var seekInvoked = false
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, _ in
            seekInvoked = true
            return true
        })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]
        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("refused") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertFalse(seekInvoked)
        XCTAssertNil(model.player)
        XCTAssertTrue(model.collectionSeekStatus["s-1"]?.contains("refused") == true)
    }

    func testSearchAcknowledgementAndWindowSaveWorkWithoutMediaPresentationConfig() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child, includeMediaPresentation: false)
        model.personalLocalQuery = "find a window"
        await model.searchPersonalLocal()

        XCTAssertEqual(model.personalLocalHits.count, 1)
        XCTAssertTrue(child.observedOperations.contains("media_accept_snapshot"))
        XCTAssertFalse(child.observedOperations.contains("media_manifest"))
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let hit = try XCTUnwrap(model.personalLocalHits.first)
        XCTAssertTrue(model.canSavePersonalLocalWindow(hit))
        model.savePersonalLocalWindow(hit)
        for _ in 0..<300 where !model.status.contains("VIDEO_WINDOW saved") { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertTrue(child.observedOperations.contains("collection_add_window"))
        XCTAssertTrue(child.observedOperations.contains("collection_detail"))
        XCTAssertTrue(child.observedOperations.contains("collection_list_references"))
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["w-1"])
        XCTAssertTrue(model.status.contains("collection evidence refreshed"))
    }

    func testAuthorizedButUnsuccessfulPlayerSeekIsNotReportedAsCompleted() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, _ in false })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]
        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("source seek failed") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertEqual(child.operationCount("source_identity_playback"), 1)
        XCTAssertEqual(model.collectionSeekStatus["s-1"], "Playback authorized · source seek failed.")
        XCTAssertNil(model.player)
    }


    func testSavedPointSeekButtonActionSendsExactIDsAndPublishesResolution() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child)
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]
        let buttonAction = model.resolveSavedSeekAction(selection)
        buttonAction()
        for _ in 0..<200 where model.collectionSeekStatus["s-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertEqual(child.observedCollectionSeekArguments?["collection_id"] as? String, "c-1")
        XCTAssertEqual(child.observedCollectionSeekArguments?["selection_id"] as? String, "s-1")
        XCTAssertTrue(model.collectionSeekStatus["s-1"]?.contains("PTS 9001") == true)
    }


    func testSavedWindowSeekActionDisplaysExactHalfOpenTiming() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data()); child.collectionSeekKind = "WINDOW"
        let model = configuredModel(child: child)
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let reference = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: Data(#"{"selection_id":"w-1","collection_id":"c-1","hit_key":{"query_id":"q","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"g-1","revision_id":"r-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"start_pts":9001,"end_pts_exclusive":18001,"timebase_num":1001,"timebase_den":30000},"original_query":"q","original_rank":1,"score":0.8,"evidence_class":"MATCHED","created_at":"now"}"#.utf8))
        model.setSavedWindowReferencesForTesting([reference]); model.resolveSavedSeekAction(reference)()
        for _ in 0..<200 where model.collectionSeekStatus["w-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertEqual(child.observedCollectionSeekArguments?["collection_id"] as? String, "c-1")
        XCTAssertEqual(child.observedCollectionSeekArguments?["selection_id"] as? String, "w-1")
        XCTAssertTrue(model.collectionSeekStatus["w-1"]?.contains("PTS 9001 · timebase 1001/30000") == true)
    }

    func testSavedSeekUnavailableResponseFailsClosed() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data()); child.collectionSeekUnavailable = true
        let model = configuredModel(child: child)
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]; model.resolveSavedSeekAction(selection)()
        for _ in 0..<200 where model.collectionSeekStatus["s-1"]?.contains("could not be resolved") != true { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(model.collectionSeekStatus["s-1"]?.contains("could not be resolved") == true)
        XCTAssertNil(model.selectedSource)
    }

    func testSavedSeekResponseIsDiscardedWhenStartupContextChanges() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child)
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]
        let responseReachedBarrier = expectation(description: "seek response reaches the deterministic test barrier")
        var releaseResponse: CheckedContinuation<Void, Never>?
        model.collectionResponseBarrierForTesting = {
            await withCheckedContinuation { continuation in
                releaseResponse = continuation
                responseReachedBarrier.fulfill()
            }
        }

        model.resolveSavedSeekAction(selection)()
        await fulfillment(of: [responseReachedBarrier], timeout: 2)
        XCTAssertEqual(child.observedCollectionSeekArguments?["collection_id"] as? String, "c-1")
        XCTAssertEqual(child.observedCollectionSeekArguments?["selection_id"] as? String, "s-1")
        model.indexRoot = "/synthetic/new-context"
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertNil(model.collectionSeekStatus["s-1"])
        releaseResponse?.resume()
        for _ in 0..<200 where model.isWorking { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.collectionSeekStatus["s-1"], "A response from the previous startup context must not restore seek status")
        XCTAssertNil(model.selectedCollection)
        XCTAssertTrue(child.observedOperations.contains("collection_seek_request"))
    }

    func testRemovingPointRefreshesSavedPointAndWindowEvidence() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child)
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]

        model.removeSelection(selection)
        for _ in 0..<300 where model.isWorking { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertTrue(child.observedOperations.contains("collection_remove_selection"))
        XCTAssertTrue(child.observedOperations.contains("collection_detail"))
        XCTAssertTrue(child.observedOperations.contains("collection_list_references"))
        XCTAssertTrue(model.savedSelections.isEmpty)
        XCTAssertEqual(model.savedWindowReferences.map(\.selection_id), ["w-1"],
                       "The post-mutation refresh must repopulate retained WINDOW evidence")
        XCTAssertTrue(model.status.contains("collection evidence refreshed"))
    }

    func testFailedSavedPointReSeekClearsStalePlayerAndSurfacesUnavailableSourceReason() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, _ in true })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]

        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }
        let owner = PlaybackPresentationOwner.candidate("collection:c-1:s-1")
        XCTAssertNotNil(model.player)
        XCTAssertTrue(model.ownsPlayer(for: owner))

        child.collectionSeekUnavailableErrorCode = "SOURCE_SEEK_UNAVAILABLE"
        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("SOURCE_SEEK_UNAVAILABLE") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.player, "Stale AVPlayer must be cleared when collection re-seek fails.")
        XCTAssertFalse(model.ownsPlayer(for: owner))
        let status = try XCTUnwrap(model.collectionSeekStatus["s-1"])
        XCTAssertTrue(status.contains("Source is unavailable or could not be verified (SOURCE_SEEK_UNAVAILABLE)."))
        XCTAssertFalse(status.contains("invalid result"))
    }

    func testFailedSavedWindowReSeekClearsStalePlayerAndSurfacesUnavailableSourceReason() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        child.collectionSeekKind = "WINDOW"
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, _ in true })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let reference = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: Data(#"{"selection_id":"w-1","collection_id":"c-1","hit_key":{"query_id":"q","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"g-1","revision_id":"r-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"start_pts":9001,"end_pts_exclusive":18001,"timebase_num":1001,"timebase_den":30000},"original_query":"q","original_rank":1,"score":0.8,"evidence_class":"MATCHED","created_at":"now"}"#.utf8))
        model.setSavedWindowReferencesForTesting([reference])

        model.resolveSavedSeekAction(reference)()
        for _ in 0..<300 where model.collectionSeekStatus["w-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }
        let owner = PlaybackPresentationOwner.candidate("collection:c-1:w-1")
        XCTAssertNotNil(model.player)
        XCTAssertTrue(model.ownsPlayer(for: owner))

        child.collectionSeekUnavailableErrorCode = "SOURCE_SEEK_UNAVAILABLE"
        model.resolveSavedSeekAction(reference)()
        for _ in 0..<300 where model.collectionSeekStatus["w-1"]?.contains("SOURCE_SEEK_UNAVAILABLE") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.player, "Stale AVPlayer must be cleared when saved WINDOW re-seek fails.")
        XCTAssertFalse(model.ownsPlayer(for: owner))
        let status = try XCTUnwrap(model.collectionSeekStatus["w-1"])
        XCTAssertTrue(status.contains("Source is unavailable or could not be verified (SOURCE_SEEK_UNAVAILABLE)."))
        XCTAssertFalse(status.contains("invalid result"))
    }

    func testFailedPlaybackAuthorizationOnReSeekClearsStalePlayer() async throws {
        let child = AcknowledgementBarrierChild(imageData: Data())
        let model = configuredModel(child: child, seekPlaybackPlayer: { _, _ in true })
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let selection = try JSONDecoder().decode(BridgeSavedSelection.self, from: Data(#"{"selection_id":"s-1","collection_id":"c-1","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}"#.utf8))
        model.savedSelections = [selection]

        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("completed") != true { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNotNil(model.player)

        child.playbackUnavailable = true
        model.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where model.collectionSeekStatus["s-1"]?.contains("refused") != true { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.player, "Stale AVPlayer must be cleared when fresh playback authorization is refused.")
        XCTAssertFalse(model.ownsPlayer(for: .candidate("collection:c-1:s-1")))
    }

    func testSavedWindowSeekFailsClosedOnEditListGapOverlapAndWarpAnomalies() async throws {
        let anomalies: [(String, [PlaybackSegmentMapping])] = [
            ("empty-segment", []),
            ("gap", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 100, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 100, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: CMTime(value: 100, timescale: 1), duration: CMTime(value: 400, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 110, timescale: 1), duration: CMTime(value: 400, timescale: 1))),
            ]),
            ("overlap", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: CMTime(value: 200, timescale: 1), duration: CMTime(value: 400, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 190, timescale: 1), duration: CMTime(value: 400, timescale: 1))),
            ]),
            ("warped", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 500, timescale: 1))),
            ]),
            ("empty-edit-list-at-target", [
                PlaybackSegmentMapping(isEmpty: true,
                    source: CMTimeRange(start: .zero, duration: .zero),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 400, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 400, timescale: 1), duration: CMTime(value: 200, timescale: 1))),
            ]),
        ]
        for (label, segments) in anomalies {
            let child = AcknowledgementBarrierChild(imageData: Data())
            child.collectionSeekKind = "WINDOW"
            var seekInvoked = false
            let model = configuredModel(
                child: child,
                seekPlaybackPlayer: { _, _ in
                    seekInvoked = true
                    return true
                },
                loadPlaybackTrackSegments: { _ in segments }
            )
            model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
            let reference = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: Data(#"{"selection_id":"w-1","collection_id":"c-1","hit_key":{"query_id":"q","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"g-1","revision_id":"r-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"start_pts":9001,"end_pts_exclusive":18001,"timebase_num":1001,"timebase_den":30000},"original_query":"q","original_rank":1,"score":0.8,"evidence_class":"MATCHED","created_at":"now"}"#.utf8))
            model.setSavedWindowReferencesForTesting([reference])
            model.resolveSavedSeekAction(reference)()
            for _ in 0..<300 where model.collectionSeekStatus["w-1"]?.contains("could not be resolved") != true {
                try await Task.sleep(for: .milliseconds(5))
            }
            XCTAssertFalse(seekInvoked, "Anomalous segment mapping '\(label)' must fail closed without calling seekPlaybackPlayer.")
            XCTAssertNil(model.player, "Anomalous segment mapping '\(label)' must leave player nil.")
            let status = try XCTUnwrap(model.collectionSeekStatus["w-1"])
            XCTAssertTrue(status.contains("could not be resolved"), "Unexpected status for '\(label)': \(status)")
            XCTAssertFalse(status.contains("refused"), "Segment mapping failure must not be mislabeled as playback refusal.")
        }
    }

    func testSavedWindowSeekResolvesRealEditListSegmentsAndFailsClosedOutOfRange() async throws {
        guard let editListPath = ProcessInfo.processInfo.environment["VIP_RC03_EDIT_LIST_FIXTURE_PATH"] else {
            throw XCTSkip("Generated edit-list fixture was not supplied for this qualification run.")
        }
        let child = AcknowledgementBarrierChild(imageData: Data())
        child.collectionSeekKind = "WINDOW"
        child.playbackSourceLocator = editListPath
        child.collectionSeekTargetPTS = 0
        child.collectionSeekEndPTSExclusive = 12_288
        child.collectionSeekTimebaseNum = 1
        child.collectionSeekTimebaseDen = 12_288

        var soughtTime: CMTime?
        let model = configuredModel(
            child: child,
            seekPlaybackPlayer: { _, time in
                soughtTime = time
                return true
            },
            loadPlaybackTrackSegments: nil
        )
        model.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let validRef = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: Data(#"{"selection_id":"w-1","collection_id":"c-1","hit_key":{"query_id":"q","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"g-1","revision_id":"r-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"start_pts":0,"end_pts_exclusive":12288,"timebase_num":1,"timebase_den":12288},"original_query":"q","original_rank":1,"score":0.8,"evidence_class":"MATCHED","created_at":"now"}"#.utf8))
        model.setSavedWindowReferencesForTesting([validRef])
        model.resolveSavedSeekAction(validRef)()
        for _ in 0..<300 where model.collectionSeekStatus["w-1"]?.contains("completed") != true {
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertEqual(CMTimeCompare(try XCTUnwrap(soughtTime), .zero), 0)
        XCTAssertNotNil(model.player)

        // Now request a presentation PTS well beyond the clip duration; real AVAssetTrack.segments must fail closed.
        child.collectionSeekTargetPTS = 12_288_000
        child.collectionSeekEndPTSExclusive = 12_300_288
        var outOfRangeSeekInvoked = false
        let outOfRangeModel = configuredModel(
            child: child,
            seekPlaybackPlayer: { _, _ in
                outOfRangeSeekInvoked = true
                return true
            },
            loadPlaybackTrackSegments: nil
        )
        outOfRangeModel.selectedCollection = try JSONDecoder().decode(BridgeCollection.self, from: Data(#"{"collection_id":"c-1","title":"Synthetic","created_at":"now","updated_at":"now"}"#.utf8))
        let outOfRangeRef = try JSONDecoder().decode(BridgeSavedWindowReference.self, from: Data(#"{"selection_id":"w-2","collection_id":"c-1","hit_key":{"query_id":"q","query_sha256":"8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf","snapshot_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","compatibility_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","generation_id":"g-1","revision_id":"r-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","occurrence_id":"occ-1","source_revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"start_pts":12288000,"end_pts_exclusive":12300288,"timebase_num":1,"timebase_den":12288},"original_query":"q","original_rank":1,"score":0.8,"evidence_class":"MATCHED","created_at":"now"}"#.utf8))
        outOfRangeModel.setSavedWindowReferencesForTesting([outOfRangeRef])
        outOfRangeModel.resolveSavedSeekAction(outOfRangeRef)()
        for _ in 0..<300 where outOfRangeModel.collectionSeekStatus["w-2"]?.contains("could not be resolved") != true {
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertFalse(outOfRangeSeekInvoked)
        XCTAssertNil(outOfRangeModel.player)
    }

    func testPlayVideoHitOriginalSourceFailsClosedOnEditListGapOverlapAndWarpAnomalies() async throws {
        let hit = BridgeVideoHit(
            rank: 1,
            score: 0.9,
            representation_kind: "VIDEO_WINDOW",
            generation_id: "g-1",
            revision_id: "r-1",
            video_space_id: "vs-1",
            vector_row_id: 1,
            expected_ordinal: 0,
            window_fingerprint: String(repeating: "d", count: 64),
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0,
            start_pts: 9001,
            end_pts_exclusive: 18001,
            timebase_num: 1001,
            timebase_den: 30000,
            evidence_class: "MATCHED",
            binding_eligible: true,
            occurrence_id: "occ-1",
            source_revision_id: "rev-1",
            occurrence_bindings: nil
        )
        let anomalies: [(String, [PlaybackSegmentMapping])] = [
            ("empty-segment", []),
            ("gap", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 100, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 100, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: CMTime(value: 100, timescale: 1), duration: CMTime(value: 400, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 110, timescale: 1), duration: CMTime(value: 400, timescale: 1))),
            ]),
            ("overlap", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: CMTime(value: 200, timescale: 1), duration: CMTime(value: 400, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 190, timescale: 1), duration: CMTime(value: 400, timescale: 1))),
            ]),
            ("warped", [
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 600, timescale: 1)),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 500, timescale: 1))),
            ]),
            ("empty-edit-list-at-target", [
                PlaybackSegmentMapping(isEmpty: true,
                    source: CMTimeRange(start: .zero, duration: .zero),
                    target: CMTimeRange(start: .zero, duration: CMTime(value: 400, timescale: 1))),
                PlaybackSegmentMapping(isEmpty: false,
                    source: CMTimeRange(start: .zero, duration: CMTime(value: 200, timescale: 1)),
                    target: CMTimeRange(start: CMTime(value: 400, timescale: 1), duration: CMTime(value: 200, timescale: 1))),
            ]),
        ]
        for (label, segments) in anomalies {
            let child = AcknowledgementBarrierChild(imageData: Data())
            var seekInvoked = false
            let model = configuredModel(
                child: child,
                seekPlaybackPlayer: { _, _ in
                    seekInvoked = true
                    return true
                },
                loadPlaybackTrackSegments: { _ in segments }
            )
            model.selectedVideoHit = hit
            model.playVideoHitOriginalSource(hit)
            for _ in 0..<300 where model.isWorking {
                try await Task.sleep(for: .milliseconds(5))
            }
            XCTAssertFalse(seekInvoked, "Anomalous segment mapping '\(label)' must fail closed without calling seekPlaybackPlayer.")
            XCTAssertNil(model.player, "Anomalous segment mapping '\(label)' must leave player nil.")
            XCTAssertTrue(model.previewStatus.contains("Original source playback unavailable"),
                          "Unexpected previewStatus for '\(label)': \(model.previewStatus)")
        }

        // Valid contiguous segment succeeds.
        let validChild = AcknowledgementBarrierChild(imageData: Data())
        var validSeekTime: CMTime?
        let validModel = configuredModel(
            child: validChild,
            seekPlaybackPlayer: { _, time in
                validSeekTime = time
                return true
            }
        )
        validModel.selectedVideoHit = hit
        validModel.playVideoHitOriginalSource(hit)
        for _ in 0..<300 where validModel.isWorking {
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertNotNil(validModel.player)
        XCTAssertNotNil(validSeekTime)
        XCTAssertTrue(validModel.previewStatus.contains("completed"))
    }

    private final class AsyncSeekGate: @unchecked Sendable {
        private let lock = NSLock()
        private var continuation: CheckedContinuation<Bool, Never>?
        private var enteredFlag = false
        private var cancelledFlag = false
        private var resolvedValue: Bool?

        var hasEntered: Bool {
            lock.lock(); defer { lock.unlock() }
            return enteredFlag
        }

        var observedCancellation: Bool {
            lock.lock(); defer { lock.unlock() }
            return cancelledFlag
        }

        func wait() async -> Bool {
            await withTaskCancellationHandler {
                await withCheckedContinuation { cont in
                    lock.lock()
                    enteredFlag = true
                    if let resolved = resolvedValue {
                        lock.unlock()
                        cont.resume(returning: resolved)
                        return
                    }
                    continuation = cont
                    lock.unlock()
                }
            } onCancel: {
                self.cancel()
            }
        }

        func cancel() {
            lock.lock()
            cancelledFlag = true
            let cont = continuation
            continuation = nil
            if resolvedValue == nil { resolvedValue = false }
            lock.unlock()
            cont?.resume(returning: false)
        }

        func release(returning value: Bool) {
            lock.lock()
            let cont = continuation
            continuation = nil
            if resolvedValue == nil { resolvedValue = value }
            lock.unlock()
            cont?.resume(returning: value)
        }
    }

    private func makeSyntheticVideoHit(vectorRowID: Int = 1) -> BridgeVideoHit {
        BridgeVideoHit(
            rank: 1,
            score: 0.9,
            representation_kind: "VIDEO_WINDOW",
            generation_id: "g-1",
            revision_id: "r-1",
            video_space_id: "vs-1",
            vector_row_id: vectorRowID,
            expected_ordinal: 0,
            window_fingerprint: String(repeating: "d", count: 64),
            source_sha256: String(repeating: "a", count: 64),
            stream_index: 0,
            start_pts: 9001,
            end_pts_exclusive: 18001,
            timebase_num: 1001,
            timebase_den: 30000,
            evidence_class: "MATCHED",
            binding_eligible: true,
            occurrence_id: "occ-1",
            source_revision_id: "rev-1",
            occurrence_bindings: nil
        )
    }

    private func makeSyntheticVerifiedCandidate(pointKey: String = "pk-1") throws -> BridgeCandidate {
        let json = Data("""
        {"rank":1,"score":0.9,"point_key":"\(pointKey)","has_dense_evidence":false,"has_lexical_evidence":true,"dense_score":null,"exact_term_matches":["synthetic"],"source_revision_id":"rev-1","occurrence_id":"occ-1","source_sample_pts":2000,"source_timebase_num":1,"source_timebase_den":1000,"selected_stream_index":0,"occurrence_identity_state":"VERIFIED","stream_attribution_state":"VERIFIED","evidence_class":"MATCHED","binding_eligible":false,"location_kind":"POINT"}
        """.utf8)
        return try JSONDecoder().decode(BridgeCandidate.self, from: json)
    }

    private func makeSyntheticCollection(id: String = "c-1") throws -> BridgeCollection {
        try JSONDecoder().decode(
            BridgeCollection.self,
            from: Data("""
            {"collection_id":"\(id)","title":"Synthetic","created_at":"now","updated_at":"now"}
            """.utf8)
        )
    }

    private func makeSyntheticSavedSelection(selectionID: String = "s-1", collectionID: String = "c-1") throws -> BridgeSavedSelection {
        try JSONDecoder().decode(
            BridgeSavedSelection.self,
            from: Data("""
            {"selection_id":"\(selectionID)","collection_id":"\(collectionID)","occurrence_id":"occ-1","revision_id":"rev-1","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","stream_index":2,"pts":9001,"timebase_num":1001,"timebase_den":30000}
            """.utf8)
        )
    }

    func testAllThreePlaybackCallersFailClosedWhenSeekWhenReadyReturnsFalse() async throws {
        // 1. Video hit original source playback
        let hitModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in false })
        let hit = makeSyntheticVideoHit()
        hitModel.selectedVideoHit = hit
        hitModel.playVideoHitOriginalSource(hit)
        for _ in 0..<300 where hitModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(hitModel.player)
        XCTAssertEqual(hitModel.previewStatus, "Playback authorized · source seek failed.")

        // 2. Candidate preview playback
        let previewModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in false })
        previewModel.selectedCandidate = try makeSyntheticVerifiedCandidate()
        previewModel.playPreview()
        for _ in 0..<300 where previewModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(previewModel.player)
        XCTAssertEqual(previewModel.previewStatus, "Playback authorized · source seek failed.")

        // 3. Collection saved seek playback
        let collectionModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in false })
        collectionModel.selectedCollection = try makeSyntheticCollection()
        let selection = try makeSyntheticSavedSelection()
        collectionModel.savedSelections = [selection]
        collectionModel.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where collectionModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(collectionModel.player)
        XCTAssertEqual(collectionModel.collectionSeekStatus["s-1"], "Playback authorized · source seek failed.")
    }

    func testStopBridgeCancelsPendingSeekWhenReadyAndSuppressesStaleStatusAcrossAllCallers() async throws {
        // 1. Video hit original source playback
        let hitGate = AsyncSeekGate()
        let hitModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await hitGate.wait()
        })
        let hit = makeSyntheticVideoHit()
        hitModel.selectedVideoHit = hit
        hitModel.playVideoHitOriginalSource(hit)
        for _ in 0..<300 where !hitGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(hitGate.hasEntered)
        hitModel.stopBridge()
        for _ in 0..<300 where hitModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(hitGate.observedCancellation)
        XCTAssertNil(hitModel.player)
        XCTAssertFalse(hitModel.previewStatus.contains("completed"))
        XCTAssertFalse(hitModel.previewStatus.contains("source seek failed"))

        // 2. Candidate preview playback
        let previewGate = AsyncSeekGate()
        let previewModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await previewGate.wait()
        })
        previewModel.selectedCandidate = try makeSyntheticVerifiedCandidate()
        previewModel.playPreview()
        for _ in 0..<300 where !previewGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(previewGate.hasEntered)
        previewModel.stopBridge()
        for _ in 0..<300 where previewModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(previewGate.observedCancellation)
        XCTAssertNil(previewModel.player)
        XCTAssertFalse(previewModel.previewStatus.contains("completed"))
        XCTAssertFalse(previewModel.previewStatus.contains("source seek failed"))

        // 3. Collection saved seek playback
        let collectionGate = AsyncSeekGate()
        let collectionModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await collectionGate.wait()
        })
        collectionModel.selectedCollection = try makeSyntheticCollection()
        let selection = try makeSyntheticSavedSelection()
        collectionModel.savedSelections = [selection]
        collectionModel.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where !collectionGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(collectionGate.hasEntered)
        collectionModel.stopBridge()
        for _ in 0..<300 where collectionModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertTrue(collectionGate.observedCancellation)
        XCTAssertNil(collectionModel.player)
        XCTAssertFalse(collectionModel.collectionSeekStatus["s-1"]?.contains("completed") == true)
        XCTAssertFalse(collectionModel.collectionSeekStatus["s-1"]?.contains("source seek failed") == true)
    }

    func testStaleSeekCompletionAfterSelectionChangeIsIgnoredAcrossAllCallers() async throws {
        // 1. Video hit selection changes while awaiting readiness
        let hitGate = AsyncSeekGate()
        let hitModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await hitGate.wait()
        })
        let firstHit = makeSyntheticVideoHit(vectorRowID: 1)
        let secondHit = makeSyntheticVideoHit(vectorRowID: 2)
        hitModel.selectedVideoHit = firstHit
        hitModel.playVideoHitOriginalSource(firstHit)
        for _ in 0..<300 where !hitGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        hitModel.selectedVideoHit = secondHit
        hitGate.release(returning: true)
        for _ in 0..<300 where hitModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(hitModel.player)
        XCTAssertFalse(hitModel.previewStatus.contains("completed"))

        // 2. Candidate selection changes while awaiting readiness
        let previewGate = AsyncSeekGate()
        let previewModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await previewGate.wait()
        })
        previewModel.selectedCandidate = try makeSyntheticVerifiedCandidate(pointKey: "pk-1")
        previewModel.playPreview()
        for _ in 0..<300 where !previewGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        previewModel.selectedCandidate = try makeSyntheticVerifiedCandidate(pointKey: "pk-2")
        previewGate.release(returning: true)
        for _ in 0..<300 where previewModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(previewModel.player)
        XCTAssertFalse(previewModel.previewStatus.contains("completed"))

        // 3. Collection selection changes while awaiting readiness
        let collectionGate = AsyncSeekGate()
        let collectionModel = configuredModel(child: AcknowledgementBarrierChild(imageData: Data()), seekPlaybackPlayer: { _, _ in
            await collectionGate.wait()
        })
        collectionModel.selectedCollection = try makeSyntheticCollection(id: "c-1")
        let selection = try makeSyntheticSavedSelection(selectionID: "s-1", collectionID: "c-1")
        collectionModel.savedSelections = [selection]
        collectionModel.resolveSavedSeekAction(selection)()
        for _ in 0..<300 where !collectionGate.hasEntered { try await Task.sleep(for: .milliseconds(5)) }
        collectionModel.selectedCollection = try makeSyntheticCollection(id: "c-2")
        collectionGate.release(returning: true)
        for _ in 0..<300 where collectionModel.isWorking { try await Task.sleep(for: .milliseconds(5)) }
        XCTAssertNil(collectionModel.player)
        XCTAssertFalse(collectionModel.collectionSeekStatus["s-1"]?.contains("completed") == true)
    }

    private final class CandidateDetailBarrierChild: BridgeChildController, @unchecked Sendable {
        private let lock = NSLock()
        private var running = false
        private var generation: UUID?
        private var nextPayload: Data?
        private var pendingRef: String?
        private var blockedRefs = Set<String>()
        private var enteredByRef: [String: DispatchSemaphore] = [:]
        private var releaseByRef: [String: DispatchSemaphore] = [:]
        private var failedRefs = Set<String>()
        private(set) var requestedRefs: [String] = []

        var isRunning: Bool {
            lock.lock(); defer { lock.unlock() }
            return running
        }

        func blockCandidateDetail(for ref: String) {
            lock.lock()
            blockedRefs.insert(ref)
            enteredByRef[ref] = DispatchSemaphore(value: 0)
            releaseByRef[ref] = DispatchSemaphore(value: 0)
            lock.unlock()
        }

        func failCandidateDetail(for ref: String) {
            lock.lock()
            failedRefs.insert(ref)
            lock.unlock()
        }

        func waitForCandidateDetailEntry(for ref: String, timeout: TimeInterval = 2) -> Bool {
            lock.lock()
            let semaphore = enteredByRef[ref]
            lock.unlock()
            return semaphore?.wait(timeout: .now() + timeout) == .success
        }

        func releaseCandidateDetail(for ref: String) {
            lock.lock()
            let semaphore = releaseByRef[ref]
            lock.unlock()
            semaphore?.signal()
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
                  let arguments = object["arguments"] as? [String: Any] else {
                throw BridgeError.invalidEnvelope
            }
            lock.lock()
            defer { lock.unlock() }
            guard running, self.generation == generation else { throw BridgeError.notRunning }
            let ref = arguments["candidate_ref"] as? String
            if operation == "candidate_detail", let ref {
                requestedRefs.append(ref)
                pendingRef = ref
                if failedRefs.remove(ref) != nil {
                    let envelope: [String: Any] = [
                        "protocol_version": 1,
                        "request_id": requestID,
                        "status": "ERROR",
                        "error_code": "CANDIDATE_DETAIL_FAILED_\(ref)",
                    ]
                    nextPayload = try JSONSerialization.data(withJSONObject: envelope) + Data([0x0a])
                    return
                }
                let envelope: [String: Any] = [
                    "protocol_version": 1,
                    "request_id": requestID,
                    "status": "OK",
                    "result": [
                        "status": "OK",
                        "candidate": [
                            "candidate_ref": ref,
                            "rank": 1,
                            "score": 0.9,
                            "candidate_type": "POINT",
                            "evidence_class": "MATCHED",
                        ],
                    ],
                ]
                nextPayload = try JSONSerialization.data(withJSONObject: envelope) + Data([0x0a])
            } else {
                pendingRef = nil
                let envelope: [String: Any] = [
                    "protocol_version": 1,
                    "request_id": requestID,
                    "status": "OK",
                    "result": ["status": "OK", "candidates": []],
                ]
                nextPayload = try JSONSerialization.data(withJSONObject: envelope) + Data([0x0a])
            }
        }

        func readChunk(generation: UUID) throws -> Data {
            lock.lock()
            guard running, self.generation == generation else {
                lock.unlock()
                throw BridgeError.notRunning
            }
            let payload = nextPayload ?? Data()
            nextPayload = nil
            let ref = pendingRef
            pendingRef = nil
            let shouldBlock = ref.map { blockedRefs.remove($0) != nil } ?? false
            let entered = ref.flatMap { enteredByRef[$0] }
            let release = ref.flatMap { releaseByRef[$0] }
            lock.unlock()
            if shouldBlock {
                entered?.signal()
                _ = release?.wait(timeout: .now() + 2)
            }
            return payload
        }

        func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool {
            lock.lock()
            guard generation == self.generation else { lock.unlock(); return false }
            running = false
            let releases = Array(releaseByRef.values)
            lock.unlock()
            releases.forEach { $0.signal() }
            return true
        }

        @discardableResult
        func cleanupAfterExit(generation: UUID?) -> Bool {
            lock.lock()
            guard generation == self.generation else { lock.unlock(); return false }
            running = false
            self.generation = nil
            let releases = Array(releaseByRef.values)
            lock.unlock()
            releases.forEach { $0.signal() }
            return true
        }
    }

    private func makeSelectionCandidate(ref: String?, pointKey: String = "pk-1") throws -> BridgeCandidate {
        let refFragment = ref.map { "\"candidate_ref\":\"\($0)\"," } ?? ""
        let json = Data("""
        {\(refFragment)"rank":1,"score":0.9,"point_key":"\(pointKey)","candidate_type":"POINT","evidence_class":"MATCHED"}
        """.utf8)
        return try JSONDecoder().decode(BridgeCandidate.self, from: json)
    }

    private func makeWorkspaceDiscoveryModel(child: CandidateDetailBarrierChild) -> DiscoveryModel {
        let model = DiscoveryModel(
            launcherArguments: [
                "--manifest-path", "/synthetic/manifest.json",
                "--index-root", "/synthetic/index",
            ],
            bridge: PythonBridge(
                controller: child,
                parentEnvironmentProvider: { ["VIP_WORKSPACE": "/isolated/workspace"] }
            )
        )
        return model
    }

    func testDelayedSelectionADoesNotOverwriteNewerSelectionBOrUnlockIsWorking() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        let candB = try makeSelectionCandidate(ref: nil, pointKey: "pk-B")
        model.candidates = [candA, candB]

        child.blockCandidateDetail(for: "cand-A")
        model.select(candA)
        let entered = await Task.detached { child.waitForCandidateDetailEntry(for: "cand-A") }.value
        XCTAssertTrue(entered)

        model.isWorking = false
        model.select(candB)
        let newerPlayer = AVPlayer()
        model.bindPlayerForTesting(newerPlayer, to: .candidate("pk-B"))
        model.isWorking = true
        let newerOperationID = UUID()
        model.activeDiscoveryOperationID = newerOperationID
        model.status = "Newer operation active"

        child.releaseCandidateDetail(for: "cand-A")
        try await Task.sleep(for: .milliseconds(50))

        XCTAssertEqual(model.selectedCandidate?.point_key, "pk-B")
        XCTAssertNotEqual(model.selectedCandidate?.candidate_ref, "cand-A")
        XCTAssertTrue(model.player === newerPlayer)
        XCTAssertEqual(model.previewStatus, "Unavailable without session candidate reference.")
        XCTAssertEqual(model.status, "Newer operation active")
        XCTAssertTrue(model.isWorking, "Delayed selection A must not unlock isWorking for active newer operation B")
        XCTAssertEqual(model.activeDiscoveryOperationID, newerOperationID)
    }

    func testDelayedSelectionADoesNotOverwriteAfterStartupContextChange() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        model.candidates = [candA]

        child.blockCandidateDetail(for: "cand-A")
        model.select(candA)
        let entered = await Task.detached { child.waitForCandidateDetailEntry(for: "cand-A") }.value
        XCTAssertTrue(entered)

        model.startupContextID = UUID()
        model.status = "Context reset"
        child.releaseCandidateDetail(for: "cand-A")
        for _ in 0..<300 where model.isWorking { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.selectedCandidate)
        XCTAssertEqual(model.status, "Context reset")
        XCTAssertFalse(model.isWorking)
    }

    func testDelayedSelectionADoesNotOverwriteAfterStartupSettingsChange() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        model.candidates = [candA]

        child.blockCandidateDetail(for: "cand-A")
        model.select(candA)
        let entered = await Task.detached { child.waitForCandidateDetailEntry(for: "cand-A") }.value
        XCTAssertTrue(entered)

        model.manifestPath = "/synthetic/updated-manifest.json"
        let expectedStatus = model.status
        child.releaseCandidateDetail(for: "cand-A")
        for _ in 0..<300 where model.isWorking { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.selectedCandidate)
        XCTAssertEqual(model.status, expectedStatus)
        XCTAssertFalse(model.isWorking)
    }

    func testDelayedSelectionADoesNotOverwriteAfterLeavingOrClearingView() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        model.candidates = [candA]

        child.blockCandidateDetail(for: "cand-A")
        model.select(candA)
        let entered = await Task.detached { child.waitForCandidateDetailEntry(for: "cand-A") }.value
        XCTAssertTrue(entered)

        model.section = .library
        model.clearPresentationAndSelection()
        model.status = "Left search view"
        child.releaseCandidateDetail(for: "cand-A")
        for _ in 0..<300 where model.isWorking { try await Task.sleep(for: .milliseconds(5)) }

        XCTAssertNil(model.selectedCandidate)
        XCTAssertEqual(model.status, "Left search view")
        XCTAssertFalse(model.isWorking)
    }

    func testCancelledSelectionDoesNotMutateStateOrUnlockNewerOperation() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        let candExisting = try makeSelectionCandidate(ref: nil, pointKey: "pk-existing")
        let existingPlayer = AVPlayer()
        model.candidates = [candA, candExisting]
        model.selectedCandidate = candExisting
        model.bindPlayerForTesting(existingPlayer, to: .candidate("pk-existing"))
        model.previewStatus = "Existing preview"
        model.status = "Existing status"

        child.blockCandidateDetail(for: "cand-A")
        let task = try XCTUnwrap(model.select(candA))
        let entered = await Task.detached { child.waitForCandidateDetailEntry(for: "cand-A") }.value
        XCTAssertTrue(entered)

        task.cancel()
        let newerOperationID = UUID()
        model.activeDiscoveryOperationID = newerOperationID
        child.releaseCandidateDetail(for: "cand-A")
        await task.value

        XCTAssertEqual(model.selectedCandidate?.point_key, "pk-existing")
        XCTAssertTrue(model.player === existingPlayer)
        XCTAssertEqual(model.previewStatus, "Existing preview")
        XCTAssertEqual(model.status, "Existing status")
        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.activeDiscoveryOperationID, newerOperationID)
    }

    func testDelayedCandidateDetailAFinishingAfterCandidateDetailBPreservesB() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        let candB = try makeSelectionCandidate(ref: "cand-B", pointKey: "pk-B")
        model.candidates = [candA, candB]

        let enteredA = AsyncStream<Void>.makeStream()
        let releaseA = AsyncStream<Void>.makeStream()
        defer { DiscoveryModel.selectResponseBarrierForTesting = nil }
        DiscoveryModel.selectResponseBarrierForTesting = { ref in
            guard ref == "cand-A" else { return }
            enteredA.continuation.yield(())
            for await _ in releaseA.stream { break }
        }

        let taskA = try XCTUnwrap(model.select(candA))
        for await _ in enteredA.stream { break }

        model.isWorking = false
        let taskB = try XCTUnwrap(model.select(candB))
        await taskB.value
        XCTAssertEqual(model.selectedCandidate?.candidate_ref, "cand-B")
        XCTAssertFalse(model.isWorking)

        let playerForB = AVPlayer()
        model.bindPlayerForTesting(playerForB, to: .candidate("cand-B"))
        model.previewStatus = "Preview for B"
        model.status = "Selected B"

        releaseA.continuation.yield(())
        releaseA.continuation.finish()
        await taskA.value

        XCTAssertEqual(model.selectedCandidate?.candidate_ref, "cand-B")
        XCTAssertTrue(model.player === playerForB)
        XCTAssertEqual(model.previewStatus, "Preview for B")
        XCTAssertEqual(model.status, "Selected B")
        XCTAssertFalse(model.isWorking)
    }

    func testNormalSelectionWithCandidateRefCompletesAndClearsBusyState() async throws {
        let child = CandidateDetailBarrierChild()
        let model = makeWorkspaceDiscoveryModel(child: child)
        let candA = try makeSelectionCandidate(ref: "cand-A", pointKey: "pk-A")
        model.candidates = [candA]
        model.bindPlayerForTesting(AVPlayer(), to: .candidate("stale"))

        let task = try XCTUnwrap(model.select(candA))
        await task.value

        XCTAssertEqual(model.selectedCandidate?.candidate_ref, "cand-A")
        XCTAssertEqual(model.selectedCandidate?.point_key, "pk-A")
        XCTAssertNil(model.player)
        XCTAssertEqual(model.previewStatus, "Preview not requested.")
        XCTAssertFalse(model.isWorking)
        XCTAssertNil(model.activeDiscoveryOperationID)
    }

}
