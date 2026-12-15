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
