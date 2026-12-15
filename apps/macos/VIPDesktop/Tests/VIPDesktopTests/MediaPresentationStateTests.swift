import XCTest
@testable import VIPDesktop

final class MediaPresentationStateTests: XCTestCase {
    private func hit(_ row: Int64, occurrence: String = "occ-0", revision: String = "rev-1", stream: Int = 0) throws -> PresentedMediaHit {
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
        scope["hit"] = keyObject
        object["scope"] = scope
        let keyData = try JSONSerialization.data(withJSONObject: keyObject)
        let key = try JSONDecoder().decode(HitKey.self, from: keyData)
        let sample = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: object["sample"]!))
        return PresentedMediaHit(key: key, sample: sample, title: "Hit \(row)", detail: "Occurrence \(occurrence)")
    }

    func testRawRankGroupingAndDisplayModesPreserveSelectionAndOrder() throws {
        let first = try hit(2), second = try hit(1), third = try hit(3, occurrence: "other"), fourth = try hit(4, revision: "rev-2"), fifth = try hit(5, stream: 1)
        var state = MediaPresentationState()
        let request = state.beginSearch(query: "turn", contextID: "ctx")
        XCTAssertTrue(state.apply(.success([first, second, third, fourth, fifth]), for: request))
        state.select(first.key)
        let selected = state.selectedHit
        XCTAssertEqual(state.hits.map(\.key), [first.key, second.key, third.key, fourth.key, fifth.key])
        XCTAssertEqual(state.groups.map(\.hits).map { $0.map(\.key) }, [[first.key, second.key], [third.key], [fourth.key], [fifth.key]])
        state.mode = .list
        XCTAssertEqual(state.visibleHits.map(\.key), [first.key, second.key, third.key, fourth.key, fifth.key])
        state.mode = .gallery
        XCTAssertEqual(state.visibleHits.map(\.key), [first.key, second.key, third.key, fourth.key, fifth.key])
        XCTAssertEqual(state.snapshot?.queryID, first.key.queryID)
        XCTAssertEqual(state.snapshot?.snapshotSHA256, first.key.snapshotSHA256)
        XCTAssertEqual(state.selectedHit, selected)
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
