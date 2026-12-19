import XCTest
@testable import VIPDesktop

final class MediaPresentationStateTests: XCTestCase {
    private func hit(_ row: Int64, occurrence: String = "occ-0", revision: String = "rev-1", stream: Int = 0, querySHA: String = String(repeating: "c", count: 64)) throws -> PresentedMediaHit {
        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let data = try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/ui04_media_manifest_ready.json"))
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        var scope = try XCTUnwrap(object["scope"] as? [String: Any])
        var keyObject = try XCTUnwrap(scope["hit"] as? [String: Any])
        keyObject["row_id"] = row
        keyObject["expected_ordinal"] = row
        keyObject["occurrence_id"] = occurrence
        keyObject["source_revision_id"] = revision
        keyObject["stream_index"] = stream
        keyObject["query_sha256"] = querySHA
        scope["hit"] = keyObject
        object["scope"] = scope
        let keyData = try JSONSerialization.data(withJSONObject: keyObject)
        let key = try JSONDecoder().decode(HitKey.self, from: keyData)
        let sample = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: object["sample"]!))
        return PresentedMediaHit(key: key, sample: sample, title: "Hit \(row)", detail: "Occurrence \(occurrence)", rank: Int(row + 1), score: 1.0 / Double(row + 1))
    }

    func testRawRankGroupingAndDisplayModesPreserveSelectionAndOrder() throws {
        let first = try hit(2), second = try hit(1), third = try hit(3, occurrence: "other"), fourth = try hit(4, revision: "rev-2"), fifth = try hit(5, stream: 1)
        var state = MediaPresentationState()
        let request = state.beginSearch(query: "turn", contextID: "ctx")
        let ranked = [first, second, third, fourth, fifth].enumerated().map { offset, hit in
            PresentedMediaHit(key: hit.key, sample: hit.sample, title: hit.title, detail: hit.detail, rank: offset + 1, score: 1.0 - Double(offset) / 10)
        }
        XCTAssertTrue(state.apply(.success(ranked), for: request))
        state.select(first.key)
        let selected = state.selectedHit
        XCTAssertEqual(state.hits.map(\.key), ranked.map(\.key))
        XCTAssertEqual(state.visibleHits.map(\.rank), [1, 2, 3, 4, 5])
        XCTAssertEqual(state.visibleHits.map(\.score), [1.0, 0.9, 0.8, 0.7, 0.6])
        XCTAssertEqual(state.groups.map(\.hits).map { $0.map(\.key) }, [[first.key, second.key], [third.key], [fourth.key], [fifth.key]])
        for grouping in MediaResultGrouping.allCases {
            state.grouping = grouping
            for mode in [MediaPresentationMode.gallery, .list] {
                state.mode = mode
                XCTAssertEqual(state.visibleHits.map(\.key), ranked.map(\.key))
                XCTAssertEqual(state.visibleHits.first?.key, ranked.first?.key)
                XCTAssertEqual(state.selectedKey, first.key)
                XCTAssertEqual(state.visibleGroups.isEmpty, grouping == .raw)
                let projection = MediaPresentationProjection(state: state)
                XCTAssertEqual(projection.displayMode, mode)
                XCTAssertEqual(projection.grouping, grouping)
                XCTAssertEqual(projection.rawRankedHits.map(\.key), ranked.map(\.key))
                XCTAssertEqual(projection.selectedKey, first.key)
                XCTAssertEqual(projection.groups.isEmpty, grouping == .raw)
            }
        }
        XCTAssertEqual(state.snapshot?.queryID, first.key.queryID)
        XCTAssertEqual(state.snapshot?.querySHA256, first.key.querySHA256)
        XCTAssertEqual(state.snapshot?.compatibilitySHA256, first.key.compatibilitySHA256)
        XCTAssertEqual(state.snapshot?.generationID, first.key.generationID)
        XCTAssertEqual(state.snapshot?.snapshotSHA256, first.key.snapshotSHA256)
        XCTAssertEqual(state.selectedHit, selected)
    }

    func testUnavailableImageRetainsValidRankedHit() throws {
        let valid = try hit(0)
        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let fixture = try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/ui04_media_manifest_ready.json"))
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture) as? [String: Any])
        var sampleObject = try XCTUnwrap(object["sample"] as? [String: Any])
        sampleObject["sample_id"] = "no-image"
        sampleObject["media_state"] = "MISSING"
        for field in ["derivative_id", "artifact_sha256", "mime", "byte_length", "width", "height"] { sampleObject[field] = NSNull() }
        object["sample"] = sampleObject
        let unavailable = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleObject))
        let hitWithoutImage = PresentedMediaHit(key: valid.key, sample: unavailable, title: "Valid result", detail: "Image missing", rank: 7, score: 0.25)
        var state = MediaPresentationState()
        let request = state.beginSearch(query: "x", contextID: "ctx")
        XCTAssertTrue(state.apply(.success([hitWithoutImage]), for: request))
        XCTAssertEqual(state.visibleHits.first?.rank, 7)
        XCTAssertEqual(state.visibleHits.first?.score, 0.25)
        XCTAssertEqual(state.selectedHit, nil)
    }

    func testFailureAndLateResponseRetainAcceptedSnapshotAndCurrentNoMatchClears() throws {
        let prior = try hit(0)
        var state = MediaPresentationState()
        let first = state.beginSearch(query: "one", contextID: "ctx")
        XCTAssertTrue(state.apply(.success([prior]), for: first))
        let current = state.beginSearch(query: "two", contextID: "ctx")
        XCTAssertFalse(state.apply(.success([]), for: first))
        XCTAssertEqual(state.hits, [prior])
        XCTAssertTrue(state.apply(.failure("offline"), for: current))
        XCTAssertEqual(state.hits, [prior])
        let invalid = state.beginSearch(query: "bad", contextID: "ctx")
        XCTAssertTrue(state.apply(.invalid("invalid response"), for: invalid))
        XCTAssertEqual(state.hits, [prior])
        let noMatch = state.beginSearch(query: "three", contextID: "ctx")
        XCTAssertTrue(state.apply(.success([]), for: noMatch))
        XCTAssertTrue(state.hits.isEmpty)
    }

    func testMixedAcceptedQueryIdentityIsRejectedWithoutReplacingPriorSnapshot() throws {
        let prior = try hit(0)
        let mismatched = try hit(1, querySHA: String(repeating: "9", count: 64))
        var state = MediaPresentationState()
        let initial = state.beginSearch(query: "prior", contextID: "ctx")
        XCTAssertTrue(state.apply(.success([prior]), for: initial))
        let next = state.beginSearch(query: "next", contextID: "ctx")
        XCTAssertFalse(state.apply(.success([prior, mismatched]), for: next))
        XCTAssertEqual(state.snapshot?.query, "prior")
        XCTAssertEqual(state.hits, [prior])
    }

    func testSelectionAndHoverAreIndependent() throws {
        let a = try hit(0), b = try hit(1)
        var state = MediaPresentationState()
        let request = state.beginSearch(query: "x", contextID: "c")
        _ = state.apply(.success([a, b]), for: request)
        state.select(a.key)
        let active = state.activeSearch
        state.hover(b.key)
        XCTAssertEqual(state.selectedHit, a)
        XCTAssertEqual(state.hoveredHit?.key, b.key)
        XCTAssertEqual(state.activeSearch, active)
    }
}
