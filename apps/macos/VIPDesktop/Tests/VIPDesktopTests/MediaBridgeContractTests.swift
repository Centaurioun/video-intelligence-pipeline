import XCTest
@testable import VIPDesktop

final class MediaBridgeContractTests: XCTestCase {
    func testMediaOperationArgumentsAndPayload() throws {
        let scope: [String: Any] = ["kind": "SOURCE", "source": [
            "catalog_sha256": String(repeating: "a", count: 64), "occurrence_id": "occ",
            "source_revision_id": "rev", "source_sha256": String(repeating: "b", count: 64), "stream_index": 0,
        ]]
        let encoded = try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_image",
            arguments: ["scope": scope, "derivative_id": "d"])
        let request = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        XCTAssertEqual(request["operation"] as? String, "media_accept_image")
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_image",
            arguments: ["scope": scope, "derivative_id": "d", "authority": "client"] as [String: Any]))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_manifest",
            arguments: ["scope": scope, "limit": 1.0, "offset": 0]))

        let scopeJSON = String(data: try JSONSerialization.data(withJSONObject: scope, options: [.sortedKeys]), encoding: .utf8)!
        let sample: [String: Any] = [
            "sample_id": "sample", "pts": 0, "timebase_num": 1, "timebase_den": 1000,
            "timing_basis": "SOURCE_NATIVE_PTS", "requested_position": NSNull(), "media_state": "READY",
            "derivative_id": "d", "profile": "CARD", "artifact_sha256": String(repeating: "b", count: 64),
            "mime": "image/jpeg", "byte_length": 1, "width": 1, "height": 1,
            "parent_commitment_sha256": String(repeating: "c", count: 64),
        ]
        let sampleJSON = String(data: try JSONSerialization.data(withJSONObject: sample, options: [.sortedKeys]), encoding: .utf8)!
        let raw = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":\(scopeJSON),"sample":\(sampleJSON),"manifest_commitment_sha256":"\(String(repeating: "c", count: 64))","image_bytes_base64":"AQ==","image_byte_length":1}}
        """.utf8)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: raw)
        try BridgeResponseContract.validate(envelope, operation: .media_accept_image)

        let wrongScope = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":[],"sample":{},"manifest_commitment_sha256":"x","image_bytes_base64":"AQ==","image_byte_length":1}}
        """.utf8)
        let invalid = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: wrongScope)
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalid, operation: .media_accept_image))
        let multipleImages = Data("""
        {"protocol_version":1,"request_id":"r","status":"OK","result":{"status":"OK","scope":\(scopeJSON),"sample":\(sampleJSON),"manifest_commitment_sha256":"x","image_bytes_base64":"AQ==","image_byte_length":1,"images":[]}}
        """.utf8)
        let invalidMultiple = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: multipleImages)
        XCTAssertThrowsError(try BridgeResponseContract.validate(invalidMultiple, operation: .media_accept_image))
    }

    func testRejectContradictorySuccessAndWrongScope() throws {
        let malformed = Data("""
        {"protocol_version":1,"request_id":"r","status":"ERROR","result":{"status":"OK","scope":{},"samples":[],"manifest_commitment_sha256":"x"}}
        """.utf8)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: malformed)
        XCTAssertThrowsError(try BridgeResponseContract.validate(envelope, operation: .media_accept_manifest))
        XCTAssertThrowsError(try BridgeRequestContract.encode(requestID: "r", operation: "media_accept_catalog",
            arguments: ["scope": ["kind": "WINDOW"], "extra": true]))
    }
}
