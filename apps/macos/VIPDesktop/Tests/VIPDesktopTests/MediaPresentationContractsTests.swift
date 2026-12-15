import Foundation
import XCTest
@testable import VIPDesktop

final class MediaPresentationContractsTests: XCTestCase {
    private func fixture(_ name: String) throws -> Data {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        return try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/\(name)"))
    }

    func testSameFixtureDecodes() throws {
        let object = try JSONSerialization.jsonObject(with: fixture("ui04_media_manifest_ready.json")) as! [String: Any]
        let decoder = JSONDecoder()
        let scope = try decoder.decode(MediaScope.self, from: JSONSerialization.data(withJSONObject: object["scope"]!))
        let sample = try decoder.decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: object["sample"]!))
        XCTAssertEqual(scope.kind, .window)
        XCTAssertEqual(sample.pts, -1)
    }

    func testInvalidScopeRefused() throws {
        XCTAssertThrowsError(try JSONDecoder().decode(MediaScope.self, from: fixture("ui04_media_scope_invalid.json")))
    }

    func testLimits() {
        XCTAssertEqual(MediaPresentationLimits.maximumBytes, 40_960)
        XCTAssertEqual(MediaPresentationLimits.maximumPixels, 1_000_000)
    }

    func testNativePTSAndScopeIdentity() throws {
        let fixtureObject = try JSONSerialization.jsonObject(with: fixture("ui04_media_manifest_ready.json")) as! [String: Any]
        let scopeData = try JSONSerialization.data(withJSONObject: fixtureObject["scope"]!)
        let scope = try JSONDecoder().decode(MediaScope.self, from: scopeData)
        guard case .window(let hit) = scope else { return XCTFail("expected window") }
        XCTAssertEqual(hit.startPTS, -4)
        var changed = hit
        changed.streamIndex += 1
        XCTAssertNotEqual(hit, changed)
        var scopeJSON = try JSONSerialization.jsonObject(with: JSONSerialization.data(withJSONObject: fixtureObject["scope"]!)) as! [String: Any]
        var hitJSON = scopeJSON["hit"] as! [String: Any]
        hitJSON["window_fingerprint"] = String(repeating: "9", count: 64)
        scopeJSON["hit"] = hitJSON
        let other = try JSONDecoder().decode(MediaScope.self, from: JSONSerialization.data(withJSONObject: scopeJSON))
        if case .window(let otherHit) = other { XCTAssertNotEqual(hit, otherHit) } else { XCTFail("expected window") }
        var sampleJSON = fixtureObject["sample"] as! [String: Any]
        sampleJSON["pts"] = 10
        let atEnd = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleJSON))
        XCTAssertThrowsError(try atEnd.validate(for: scope))
    }

    func testSignedInt64BoundariesAndNestedRequestedPosition() throws {
        let minimum = "-9223372036854775808"
        let maximum = "9223372036854775807"
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let minSample = base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":\(minimum)")
        let maxSample = base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":\(maximum)")
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: Data(minSample.utf8)).sample.pts, Int64.min)
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: Data(maxSample.utf8)).sample.pts, Int64.max)

        let nested = base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"numerator\":\(minimum),\"denominator\":\(maximum)}")
        let parsedNested = try JSONDecoder().decode(Envelope.self, from: Data(nested.utf8)).sample
        XCTAssertEqual(parsedNested.requestedPosition?["numerator"], .integer(Int64.min))
        XCTAssertEqual(parsedNested.requestedPosition?["denominator"], .integer(Int64.max))

        let hitMin = base.replacingOccurrences(of: "\"start_pts\":-4,\"end_pts_exclusive\":10", with: "\"start_pts\":\(minimum),\"end_pts_exclusive\":0")
        let hitMax = base.replacingOccurrences(of: "\"start_pts\":-4,\"end_pts_exclusive\":10", with: "\"start_pts\":9223372036854775806,\"end_pts_exclusive\":\(maximum)")
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: Data(hitMin.utf8)).scope.kind, .window)
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: Data(hitMax.utf8)).scope.kind, .window)

        let identityMax = base
            .replacingOccurrences(of: "\"expected_ordinal\":2", with: "\"expected_ordinal\":\(maximum)")
            .replacingOccurrences(of: "\"stream_index\":0", with: "\"stream_index\":\(maximum)")
            .replacingOccurrences(of: "\"timebase_num\":1", with: "\"timebase_num\":\(maximum)")
            .replacingOccurrences(of: "\"timebase_den\":1000", with: "\"timebase_den\":\(maximum)")
        let maxEnvelope = try JSONDecoder().decode(Envelope.self, from: Data(identityMax.utf8))
        XCTAssertEqual(maxEnvelope.sample.timebaseNum, Int64.max)
        if case .window(let hit) = maxEnvelope.scope {
            XCTAssertEqual(hit.expectedOrdinal, Int64.max)
            XCTAssertEqual(hit.streamIndex, Int64.max)
            XCTAssertEqual(hit.timebaseDen, Int64.max)
        } else { XCTFail("expected window scope") }

        let source = "{\"catalog_sha256\":\"\(String(repeating: "a", count: 64))\",\"occurrence_id\":\"occ\",\"source_revision_id\":\"rev\",\"source_sha256\":\"\(String(repeating: "b", count: 64))\",\"stream_index\":\(maximum)}"
        XCTAssertEqual(try JSONDecoder().decode(SourceKey.self, from: Data(source.utf8)).streamIndex, Int64.max)
    }

    func testOutOfRangeIntegersAndInvalidWindowsAreRejected() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let invalidSamples = [
            base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":9223372036854775808"),
            base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":-9223372036854775809"),
            base.replacingOccurrences(of: "\"timebase_den\":1000", with: "\"timebase_den\":0"),
            base.replacingOccurrences(of: "\"timebase_den\":1000", with: "\"timebase_den\":-1"),
            base.replacingOccurrences(of: "\"timebase_den\":1000", with: "\"timebase_den\":9223372036854775808"),
            base.replacingOccurrences(of: "\"timebase_num\":1", with: "\"timebase_num\":0"),
            base.replacingOccurrences(of: "\"timebase_num\":1", with: "\"timebase_num\":-1"),
            base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":true"),
            base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"numerator\":9223372036854775808}"),
            base.replacingOccurrences(of: "\"byte_length\":100", with: "\"byte_length\":9223372036854775808"),
            base.replacingOccurrences(of: "\"width\":10", with: "\"width\":9223372036854775808"),
            base.replacingOccurrences(of: "\"height\":10", with: "\"height\":9223372036854775808"),
            base.replacingOccurrences(of: "\"width\":10,\"height\":10", with: "\"width\":9223372036854775807,\"height\":9223372036854775807"),
        ]
        for json in invalidSamples {
            XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(json.utf8)))
        }

        let invalidHit = base.replacingOccurrences(of: "\"start_pts\":-4,\"end_pts_exclusive\":10", with: "\"start_pts\":10,\"end_pts_exclusive\":10")
        XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(invalidHit.utf8)))
        let reversedHit = base.replacingOccurrences(of: "\"start_pts\":-4,\"end_pts_exclusive\":10", with: "\"start_pts\":11,\"end_pts_exclusive\":10")
        XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(reversedHit.utf8)))
        let invalidOrdinal = base.replacingOccurrences(of: "\"expected_ordinal\":2", with: "\"expected_ordinal\":9223372036854775808")
        XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(invalidOrdinal.utf8)))
        let invalidStream = base.replacingOccurrences(of: "\"stream_index\":0", with: "\"stream_index\":9223372036854775808")
        XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(invalidStream.utf8)))
    }

    private struct Envelope: Decodable {
        let scope: MediaScope
        let sample: MediaSample
    }
}
