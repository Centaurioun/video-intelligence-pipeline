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
}
