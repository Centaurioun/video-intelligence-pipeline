import Foundation
import XCTest
@testable import VIPDesktop

final class PersonalCatalogWireTests: XCTestCase {
    func testPythonPersonalSurfaceCatalogAndStatus() throws {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<6 { root.deleteLastPathComponent() }
        let data = try Data(contentsOf: root.appendingPathComponent("tests/fixtures/personal_catalog_surface_v1.json"))
        let wire = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        for (key, operation) in [("status", BridgeOperation.media_status), ("catalog", .media_catalog)] {
            let payload = try JSONSerialization.data(withJSONObject: XCTUnwrap(wire[key]))
            let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: payload)
            XCTAssertNoThrow(try BridgeResponseContract.validate(envelope, operation: operation))
        }
    }
}
