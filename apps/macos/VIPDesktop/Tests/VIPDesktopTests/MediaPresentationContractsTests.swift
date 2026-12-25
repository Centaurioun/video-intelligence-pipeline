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
        let encoded = try JSONEncoder().encode(sample)
        let roundTripped = try JSONDecoder().decode(MediaSample.self, from: encoded)
        XCTAssertEqual(roundTripped, sample)
        let encodedObject = try JSONSerialization.jsonObject(with: encoded) as! [String: Any]
        XCTAssertTrue(encodedObject.keys.contains("requested_position"))
    }

    func testProducerRowIDIsNonnegativeInt64() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let maximum = base.replacingOccurrences(of: "\"row_id\":1", with: "\"row_id\":9223372036854775807")
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: Data(maximum.utf8)).scope.kind, .window)
        for invalid in ["-1", "true", "\"1\"", "9223372036854775808"] {
            let json = base.replacingOccurrences(of: "\"row_id\":1", with: "\"row_id\":\(invalid)")
            XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(json.utf8)))
        }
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
        sampleJSON["pts"] = -1
        sampleJSON["timebase_num"] = 2
        let wrongTimebase = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleJSON))
        XCTAssertThrowsError(try wrongTimebase.validate(for: scope))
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

        let beyondBinary64 = "9007199254740993"
        let preciseTemporal = base
            .replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":\(beyondBinary64)")
            .replacingOccurrences(of: "\"expected_ordinal\":2", with: "\"expected_ordinal\":\(beyondBinary64)")
            .replacingOccurrences(of: "\"stream_index\":0", with: "\"stream_index\":\(beyondBinary64)")
        let preciseEnvelope = try JSONDecoder().decode(Envelope.self, from: Data(preciseTemporal.utf8))
        XCTAssertEqual(preciseEnvelope.sample.pts, 9_007_199_254_740_993)
        if case .window(let hit) = preciseEnvelope.scope {
            XCTAssertEqual(hit.expectedOrdinal, 9_007_199_254_740_993)
            XCTAssertEqual(hit.streamIndex, 9_007_199_254_740_993)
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
            base.replacingOccurrences(of: "\"pts\":-1", with: "\"pts\":0.99999999999999999999999999999999999999"),
            base.replacingOccurrences(of: "\"expected_ordinal\":2", with: "\"expected_ordinal\":1.25"),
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

    func testRequestedPositionKeepsFractionalStatusAndExactNestedIntegers() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let requested = """
        {"decimal":1.0,"exponent":1e0,"fraction":0.1,"ordinary_fraction":0.125,"fractional_exponent":1.25e1,"ordinary_fraction_exponent":1.25e-1,"bool":true,"min":-9223372036854775808,"max":9223372036854775807,"beyond_binary64":9007199254740993,"beyond_binary64_decimal":9007199254740993.0,"nested":{"fraction":0.1}}
        """
        let json = base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":\(requested)")
        let sample = try JSONDecoder().decode(Envelope.self, from: Data(json.utf8)).sample
        XCTAssertEqual(sample.requestedPosition?["decimal"], .integer(1))
        XCTAssertEqual(sample.requestedPosition?["exponent"], .integer(1))
        XCTAssertEqual(sample.requestedPosition?["fractional_exponent"], .number(Decimal(string: "12.5")!))
        XCTAssertEqual(sample.requestedPosition?["bool"], .bool(true))
        XCTAssertEqual(sample.requestedPosition?["min"], .integer(Int64.min))
        XCTAssertEqual(sample.requestedPosition?["max"], .integer(Int64.max))
        XCTAssertEqual(sample.requestedPosition?["beyond_binary64"], .integer(9_007_199_254_740_993))
        XCTAssertEqual(sample.requestedPosition?["beyond_binary64_decimal"], .integer(9_007_199_254_740_993))
        XCTAssertEqual(sample.requestedPosition?["fraction"], .number(Decimal(string: "0.1")!))
        XCTAssertEqual(sample.requestedPosition?["ordinary_fraction"], .number(Decimal(string: "0.125")!))
        XCTAssertEqual(sample.requestedPosition?["ordinary_fraction_exponent"], .number(Decimal(string: "0.125")!))
        XCTAssertEqual(sample.requestedPosition?["nested"], .object(["fraction": .number(Decimal(string: "0.1")!)]))
        let encodedPosition = try JSONEncoder().encode(sample.requestedPosition)
        let decodedPosition = try JSONDecoder().decode([String: JSONValue].self, from: encodedPosition)
        XCTAssertEqual(decodedPosition, sample.requestedPosition)

        let lossyFractions = [
            "0.123456789012345678901",
            "0.999999999999999999",
        ]
        for token in lossyFractions {
            let lossy = base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"n\":\(token)}")
            XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(lossy.utf8)))
        }
        let encoded = try JSONEncoder().encode(sample.requestedPosition)
        let encodedText = String(decoding: encoded, as: UTF8.self)
        XCTAssertTrue(encodedText.contains("\"decimal\":1"))
        XCTAssertTrue(encodedText.contains("\"bool\":true"))

        let unsafe = [
            base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"v\":9223372036854775808}"),
            base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"v\":-9223372036854775809}"),
            base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"v\":1e400}"),
            base.replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"v\":1e-400}"),
        ]
        for value in unsafe {
            XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(value.utf8)))
        }
    }

    func testFoundationDecimalPrecisionLimitRequiresTransportPrevalidation() throws {
        let token = "1.000000000000000000000000000000000000001"
        let value = try JSONDecoder().decode(Decimal.self, from: Data(token.utf8))
        XCTAssertEqual(value, Decimal(1), "Foundation Decimal rounds tokens beyond its precision; the Bridge transport edge must validate raw tokens before Codable decoding")
    }

    func testNullableFieldsRemainExplicitForReadyAndNonReadyRoundTrips() throws {
        let ready = try JSONDecoder().decode(Envelope.self, from: fixture("ui04_media_manifest_ready.json"))
        let readyWire = try JSONEncoder().encode(ready)
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: readyWire).sample, ready.sample)
        let readyObject = try JSONSerialization.jsonObject(with: readyWire) as! [String: Any]
        let readySample = readyObject["sample"] as! [String: Any]
        XCTAssertTrue(readySample.keys.contains("requested_position"))

        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let withheld = base.replacingOccurrences(of: "\"media_state\":\"READY\"", with: "\"media_state\":\"WITHHELD\"")
            .replacingOccurrences(of: "\"derivative_id\":\"deriv-1\"", with: "\"derivative_id\":null")
            .replacingOccurrences(of: "\"artifact_sha256\":\"1111111111111111111111111111111111111111111111111111111111111111\"", with: "\"artifact_sha256\":null")
            .replacingOccurrences(of: "\"mime\":\"image/png\"", with: "\"mime\":null")
            .replacingOccurrences(of: "\"byte_length\":100", with: "\"byte_length\":null")
            .replacingOccurrences(of: "\"width\":10", with: "\"width\":null")
            .replacingOccurrences(of: "\"height\":10", with: "\"height\":null")
        let first = try JSONDecoder().decode(Envelope.self, from: Data(withheld.utf8))
        let secondWire = try JSONEncoder().encode(first)
        let secondObject = try JSONSerialization.jsonObject(with: secondWire) as! [String: Any]
        let secondSample = secondObject["sample"] as! [String: Any]
        for key in ["requested_position", "derivative_id", "artifact_sha256", "mime", "byte_length", "width", "height"] {
            XCTAssertTrue(secondSample.keys.contains(key), "missing explicit nullable field \(key)")
        }
        XCTAssertEqual(try JSONDecoder().decode(Envelope.self, from: secondWire).sample, first.sample)
    }

    func testRequestedPositionLimitAppliesToNonReadyStates() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let huge = String(repeating: "x", count: 1100)
        let invalid = base.replacingOccurrences(of: "\"media_state\":\"READY\"", with: "\"media_state\":\"WITHHELD\"")
            .replacingOccurrences(of: "\"derivative_id\":\"deriv-1\"", with: "\"derivative_id\":null")
            .replacingOccurrences(of: "\"artifact_sha256\":\"1111111111111111111111111111111111111111111111111111111111111111\"", with: "\"artifact_sha256\":null")
            .replacingOccurrences(of: "\"mime\":\"image/png\"", with: "\"mime\":null")
            .replacingOccurrences(of: "\"byte_length\":100", with: "\"byte_length\":null")
            .replacingOccurrences(of: "\"width\":10", with: "\"width\":null")
            .replacingOccurrences(of: "\"height\":10", with: "\"height\":null")
            .replacingOccurrences(of: "\"requested_position\":null", with: "\"requested_position\":{\"value\":\"\(huge)\"}")
        XCTAssertThrowsError(try JSONDecoder().decode(Envelope.self, from: Data(invalid.utf8)))
    }

    func testRetainedWindowCannotBeValidatedBeforeT9() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let object = try JSONSerialization.jsonObject(with: Data(base.utf8)) as! [String: Any]
        let sample = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: object["sample"]!))
        let retained = try JSONDecoder().decode(MediaScope.self, from: Data("{\"kind\":\"RETAINED_WINDOW\",\"selection_id\":\"selection-1\"}".utf8))
        XCTAssertThrowsError(try sample.validate(for: retained))
    }

    func testRequestedOffsetsTimingBasisRequiresRequestedPositionAndIsRejectedForWindowAndSource() throws {
        let base = String(decoding: try fixture("ui04_media_manifest_ready.json"), as: UTF8.self)
        let fixtureObject = try JSONSerialization.jsonObject(with: Data(base.utf8)) as! [String: Any]
        let windowScope = try JSONDecoder().decode(MediaScope.self, from: JSONSerialization.data(withJSONObject: fixtureObject["scope"]!))
        let sourceScope = try JSONDecoder().decode(
            MediaScope.self,
            from: Data("{\"kind\":\"SOURCE\",\"source\":{\"catalog_sha256\":\"\(String(repeating: "a", count: 64))\",\"occurrence_id\":\"occ\",\"source_revision_id\":\"rev\",\"source_sha256\":\"\(String(repeating: "b", count: 64))\",\"stream_index\":0}}".utf8)
        )

        var sampleJSON = fixtureObject["sample"] as! [String: Any]
        sampleJSON["timing_basis"] = "REQUESTED_OFFSETS_NOT_NATIVE_PTS"
        sampleJSON["requested_position"] = NSNull()
        XCTAssertThrowsError(try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleJSON)))

        sampleJSON["requested_position"] = ["requested_start_pts": 0, "requested_seek_seconds": 0.5]
        let requestedSample = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleJSON))
        XCTAssertEqual(requestedSample.timingBasis, "REQUESTED_OFFSETS_NOT_NATIVE_PTS")
        XCTAssertThrowsError(try requestedSample.validate(for: windowScope))
        XCTAssertThrowsError(try requestedSample.validate(for: sourceScope))
    }

    private struct Envelope: Codable {
        let scope: MediaScope
        let sample: MediaSample
    }
}
