import XCTest
@testable import VIPDesktop

@MainActor
final class PersonalLocalDiscoveryTests: XCTestCase {
    private final class StubClient: PersonalLocalDiscoveryClient {
        var response: PersonalLocalSearchResponse
        var calls: [(String, Int)] = []
        var playbackResponse = PersonalLocalPlaybackResponse(
            status: "UNAVAILABLE", availability: "UNAVAILABLE", source_locator: nil,
            playback_identity_continuity: "NOT_ESTABLISHED", error_code: "SOURCE_PLAYBACK_UNAVAILABLE"
        )
        var playbackCalls: [String] = []

        init(response: PersonalLocalSearchResponse) { self.response = response }

        func searchPersonalLocal(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
            calls.append((query, topK))
            return response
        }

        func playOriginalSource(occurrenceID: String) async throws -> PersonalLocalPlaybackResponse {
            playbackCalls.append(occurrenceID)
            return playbackResponse
        }
    }

    private func hit(bindingEligible: Bool = false) -> PersonalLocalSearchHit {
        PersonalLocalSearchHit(
            rank: 1, score: 0.91, generation_id: "generation-1", revision_id: "revision-1",
            video_space_id: "space-1", vector_row_id: 2, expected_ordinal: 2,
            window_fingerprint: "window-2", source_sha256: String(repeating: "a", count: 64),
            stream_index: 3, start_pts: 9001, end_pts_exclusive: 18001,
            timebase_num: 1001, timebase_den: 30000, occurrence_ids: ["occurrence-1"],
            evidence_class: "MATCHED", binding_eligible: bindingEligible, playback_state: "NOT_REQUESTED"
        )
    }

    func testPersistentModelKeepsQueryAndDisplaysNativeSourceTiming() async {
        let result = hit()
        let client = StubClient(response: PersonalLocalSearchResponse(
            status: "OK", error_code: nil, query: "turn", hits: [result]
        ))
        let model = PersonalLocalDiscoveryModel()
        model.query = "turn"
        model.topK = 7

        await model.search(using: client)

        XCTAssertEqual(model.query, "turn")
        XCTAssertEqual(model.hits, [result])
        XCTAssertEqual(model.hits.first?.timingSummary, "PTS 9001..<18001 · 1001/30000 s · stream 3")
        XCTAssertEqual(model.status, "Found 1 source-attributed result(s).")
        XCTAssertEqual(client.calls.map { $0.0 }, ["turn"])
        XCTAssertEqual(client.calls.map { $0.1 }, [7])
    }

    func testUnavailableAndNoMatchStatesArePreserved() async {
        let model = PersonalLocalDiscoveryModel()
        model.query = "query"
        let unavailable = StubClient(response: PersonalLocalSearchResponse(
            status: "UNAVAILABLE", error_code: "PERSONAL_LOCAL_SESSION_UNAVAILABLE", query: nil, hits: []
        ))
        await model.search(using: unavailable)
        XCTAssertEqual(model.status, "PERSONAL_LOCAL_SESSION_UNAVAILABLE")

        let noMatch = StubClient(response: PersonalLocalSearchResponse(
            status: "NO_MATCH", error_code: nil, query: "query", hits: []
        ))
        await model.search(using: noMatch)
        XCTAssertEqual(model.status, "No matching moments were found.")
    }

    func testPlaybackRefusesUnboundResultBeforeCallingIdentityResolver() async {
        let client = StubClient(response: PersonalLocalSearchResponse(
            status: "OK", error_code: nil, query: "turn", hits: [hit()]
        ))
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: hit(), using: client)

        XCTAssertTrue(client.playbackCalls.isEmpty)
        XCTAssertEqual(model.playbackStatus, "Original playback is unavailable because source binding is not eligible.")
        XCTAssertNil(model.player)
    }

    func testEligiblePlaybackUsesExistingOccurrenceIdentityMappingAndPreservesUnavailableState() async {
        let eligibleHit = hit(bindingEligible: true)
        let client = StubClient(response: PersonalLocalSearchResponse(
            status: "OK", error_code: nil, query: "turn", hits: [eligibleHit]
        ))
        let model = PersonalLocalDiscoveryModel()

        await model.playOriginalSource(for: eligibleHit, using: client)

        XCTAssertEqual(client.playbackCalls, ["occurrence-1"])
        XCTAssertEqual(model.playbackStatus, "SOURCE_PLAYBACK_UNAVAILABLE")
        XCTAssertNil(model.player)
    }
}
